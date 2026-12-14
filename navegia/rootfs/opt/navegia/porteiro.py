"""NavegIA: o porteiro entre o ingress do Home Assistant e o neko (o Chrome virtual).

Dois trabalhos, só com a biblioteca padrão (o python3 já vem na imagem do neko, pelo supervisor):

- `porteiro.py preparar`: antes de tudo ligar, lê as opções (/data/options.json), cria as senhas do neko (aleatórias,
  em /data, 600, nunca mostradas), descobre a codificação (a Intel pelo VAAPI, ou o processador), o endereço da casa
  (para o WebRTC) e a porta do ingress, escreve o programa do Chrome e devolve as variáveis para o shell (export ...).
- `porteiro.py`: o porteiro. Só o Supervisor (o ingress, 172.30.32.2) entra; o resto vai para o neko (127.0.0.1:48080),
  com o WebSocket. A entrada sem o token faz o login no neko (um nome novo por vez, com a senha de usuário) e volta para
  ./?token=…, que o cliente do neko usa. /saude diz se o neko já responde (o CorrerIA espera por ela). Sem ninguém
  conectado por `minutos_parado`, pede ao Supervisor para desligar o próprio app (POST /addons/self/stop).
"""
import glob
import json
import os
import re
import secrets
import shlex
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

DATA = os.environ.get("NAVEGIA_DATA", "/data")
SUPERVISOR = os.environ.get("NAVEGIA_SUPERVISOR", "http://supervisor")
NEKO = ("127.0.0.1", int(os.environ.get("NAVEGIA_NEKO_PORTA", "48080")))
PERMITIDOS = ("172.30.32.2", "127.0.0.1")  # o ingress do Home Assistant (e o próprio contêiner)
CHROME_CONF = "/etc/neko/supervisord/google-chrome.conf"
PADRAO = {"pagina_inicial": "youtube", "minutos_parado": 20, "porta_webrtc": 52000, "codificacao": "automatica",
          "resolucao": "1920x1080", "endereco_na_rede": ""}
PAGINAS = {"youtube": "https://www.youtube.com/", "youtube_tv": "https://www.youtube.com/tv"}
# o YouTube na TV (youtube.com/tv) só abre para um navegador de TV; com o de computador, volta para o youtube.com
UA_TV = "Mozilla/5.0 (SMART-TV; LINUX; Tizen 6.5) AppleWebKit/537.36 (KHTML, like Gecko) 85.0.4183.93/6.5 TV Safari/537.36"
IP_RE = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$")
MAX_CABECA = 64 * 1024


def log(*a):
    print("NavegIA:", *a, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- preparar
def ler_opcoes(arq=None):
    """As opções do app (o Supervisor escreve /data/options.json), com o padrão no que faltar ou vier estranho."""
    try:
        with open(arq or os.path.join(DATA, "options.json"), encoding="utf-8") as f:
            o = json.load(f)
    except (OSError, ValueError):
        o = {}
    o = o if isinstance(o, dict) else {}
    out = dict(PADRAO)
    if o.get("pagina_inicial") in PAGINAS:
        out["pagina_inicial"] = o["pagina_inicial"]
    if isinstance(o.get("minutos_parado"), int) and 5 <= o["minutos_parado"] <= 240:
        out["minutos_parado"] = o["minutos_parado"]
    if isinstance(o.get("porta_webrtc"), int) and 1024 <= o["porta_webrtc"] <= 65535:
        out["porta_webrtc"] = o["porta_webrtc"]
    if o.get("codificacao") in ("automatica", "intel", "processador"):
        out["codificacao"] = o["codificacao"]
    if o.get("resolucao") in ("1920x1080", "1280x720"):
        out["resolucao"] = o["resolucao"]
    if ip_valido(o.get("endereco_na_rede")):
        out["endereco_na_rede"] = o["endereco_na_rede"].strip()
    return out


def ip_valido(t):
    m = IP_RE.match(str(t or "").strip())
    return bool(m) and all(int(x) <= 255 for x in m.groups())


def senha(nome):
    """A senha do neko (admin ou usuario): criada uma vez, aleatória, só em /data (600). Nunca vai para a tela nem para o log."""
    arq = os.path.join(DATA, f"neko-{nome}")
    try:
        with open(arq, encoding="utf-8") as f:
            s = f.read().strip()
        if len(s) >= 24:
            return s
    except OSError:
        pass
    s = secrets.token_urlsafe(24)
    fd = os.open(arq, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(s)
    os.chmod(arq, 0o600)
    return s


def supervisor(caminho, metodo="GET", timeout=10):
    """O Supervisor (o token vem no SUPERVISOR_TOKEN do contêiner): o data da resposta, ou {}."""
    token = os.environ.get("SUPERVISOR_TOKEN") or ""
    req = urllib.request.Request(SUPERVISOR + caminho, method=metodo, data=b"" if metodo == "POST" else None,
                                 headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read() or b"{}")
    return d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) else {}


def ip_da_casa(opcoes):
    """O endereço do servidor na rede de casa, que vai no WebRTC (o vídeo vai direto para a TV): o das opções ou o da
    interface principal do Home Assistant."""
    if opcoes.get("endereco_na_rede"):
        return opcoes["endereco_na_rede"]
    try:
        for i in supervisor("/network/info").get("interfaces") or []:
            if not i.get("primary"):
                continue
            for a in ((i.get("ipv4") or {}).get("address") or []):
                ip = str(a).split("/")[0]
                if ip_valido(ip):
                    return ip
    except (urllib.error.URLError, OSError, ValueError) as e:
        log("não consegui o endereço da casa no Supervisor:", e)
    return ""


def porta_ingress():
    try:
        p = supervisor("/addons/self/info").get("ingress_port")
        return int(p) if p else 0
    except (urllib.error.URLError, OSError, ValueError, TypeError) as e:
        log("não consegui a porta do ingress no Supervisor:", e)
        return 0


def tem_vaapi(rodar=subprocess.run, achar=glob.glob):
    """A Intel codifica H.264 (VAEntrypointEncSlice no vainfo de algum /dev/dri/renderD*)?"""
    for dev in sorted(achar("/dev/dri/renderD*")):
        try:
            r = rodar(["vainfo", "--display", "drm", "--device", dev], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            continue
        saida = (r.stdout or "") + (r.stderr or "")
        if re.search(r"VAProfileH264\w*\s*:\s*VAEntrypointEncSlice", saida):
            return dev
    return ""


def ambiente(opcoes, ip, vaapi_dev):
    """As variáveis do neko (v3) e do porteiro."""
    w, h = opcoes["resolucao"].split("x")
    e = {
        "NEKO_SERVER_BIND": f"{NEKO[0]}:{NEKO[1]}",
        "NEKO_DESKTOP_SCREEN": f"{w}x{h}@30",
        "NEKO_MEMBER_PROVIDER": "multiuser",
        "NEKO_MEMBER_MULTIUSER_ADMIN_PASSWORD": senha("admin"),
        "NEKO_MEMBER_MULTIUSER_USER_PASSWORD": senha("usuario"),
        "NEKO_SESSION_IMPLICIT_HOSTING": "true",
        "NEKO_SESSION_COOKIE_ENABLED": "false",  # o login devolve o token (o porteiro passa para o cliente)
        "NEKO_SESSION_MERCIFUL_RECONNECT": "true",
        "NEKO_WEBRTC_UDPMUX": str(opcoes["porta_webrtc"]),
        "NEKO_WEBRTC_TCPMUX": str(opcoes["porta_webrtc"]),
        "NEKO_WEBRTC_ICELITE": "true",
        "NEKO_CAPTURE_VIDEO_CODEC": "h264",  # a Intel 12ª codifica H.264 (o VP8 não tem mais na placa)
        "NEKO_VIDEO_BITRATE": "6000" if h == "1080" else "3500",
        "NEKO_MAX_FPS": "30",
        "NEKO_HWENC": "vaapi" if vaapi_dev else "none",
        "NAVEGIA_VAAPI": vaapi_dev,
        "NAVEGIA_MINUTOS": str(opcoes["minutos_parado"]),
    }
    if ip:
        e["NEKO_WEBRTC_NAT1TO1"] = ip
    return e


def conf_chrome(opcoes):
    """O programa do Chrome no supervisord do neko: o perfil em /data/chrome (o login do Google fica), sem o sandbox (no
    contêiner), sem o /dev/shm (pequeno), a página inicial e, no YouTube na TV, o navegador de TV."""
    args = ["/usr/bin/google-chrome", "--no-sandbox", "--disable-dev-shm-usage", "--window-position=0,0",
            "--display=%(ENV_DISPLAY)s", f"--user-data-dir={DATA}/chrome", "--no-first-run", "--no-default-browser-check",
            "--start-maximized", *(["--kiosk"] if opcoes["pagina_inicial"] == "youtube_tv" else []),
            "--disable-gpu", "--disable-software-rasterizer", "--autoplay-policy=no-user-gesture-required",
            "--password-store=basic", "--lang=pt-BR"]
    if opcoes["pagina_inicial"] == "youtube_tv":
        args.append(f"--user-agent={UA_TV}")
    args.append(PAGINAS[opcoes["pagina_inicial"]])
    cmd = " ".join(shlex.quote(a) if " " in a else a for a in args)
    return f"""[program:google-chrome]
environment=HOME="/home/%(ENV_USER)s",USER="%(ENV_USER)s",DISPLAY="%(ENV_DISPLAY)s"
command={cmd}
stopsignal=INT
autorestart=true
priority=800
user=%(ENV_USER)s
stdout_logfile=/var/log/neko/google-chrome.log
stdout_logfile_maxbytes=10MB
stdout_logfile_backups=2
redirect_stderr=true

[program:openbox]
environment=HOME="/home/%(ENV_USER)s",USER="%(ENV_USER)s",DISPLAY="%(ENV_DISPLAY)s"
command=/usr/bin/openbox --config-file /etc/neko/openbox.xml
autorestart=true
priority=300
user=%(ENV_USER)s
stdout_logfile=/var/log/neko/openbox.log
stdout_logfile_maxbytes=10MB
stdout_logfile_backups=2
redirect_stderr=true

[program:porteiro]
command=/usr/bin/python3 /opt/navegia/porteiro.py
autorestart=true
priority=900
user=root
stdout_logfile=/dev/stdout
stdout_logfile_maxbytes=0
redirect_stderr=true
"""


def preparar(opcoes=None, ip=None, vaapi_dev=None, porta=None, chrome_conf=CHROME_CONF):
    """Tudo o que o navegia-iniciar precisa: escreve o programa do Chrome e devolve os export para o shell."""
    opcoes = opcoes or ler_opcoes()
    if vaapi_dev is None:
        vaapi_dev = "" if opcoes["codificacao"] == "processador" else tem_vaapi()
        if opcoes["codificacao"] == "intel" and not vaapi_dev:
            log("a codificação pela Intel foi pedida, mas o VAAPI não respondeu: vai pelo processador")
    ip = ip_da_casa(opcoes) if ip is None else ip
    porta = porta_ingress() if porta is None else porta
    e = ambiente(opcoes, ip, vaapi_dev)
    e["NAVEGIA_PORTA"] = str(porta or 8099)
    with open(chrome_conf, "w", encoding="utf-8") as f:
        f.write(conf_chrome(opcoes))
    log(f"codificação: {'Intel (VAAPI, ' + vaapi_dev + ')' if vaapi_dev else 'processador'}; WebRTC na porta {opcoes['porta_webrtc']}"
        f"{' (' + ip + ')' if ip else ''}; desliga depois de {opcoes['minutos_parado']} min sem ninguém")
    return "\n".join(f"export {k}={shlex.quote(v)}" for k, v in e.items()) + "\n"


# ---------------------------------------------------------------- o porteiro
def _ler_cabeca(conn):
    dados = b""
    while b"\r\n\r\n" not in dados:
        parte = conn.recv(8192)
        if not parte:
            return None, b""
        dados += parte
        if len(dados) > MAX_CABECA:
            return None, b""
    cab, resto = dados.split(b"\r\n\r\n", 1)
    return cab.decode("latin-1"), resto


def _resposta(conn, status, corpo=b"", extra=()):
    motivo = {200: "OK", 302: "Found", 400: "Bad Request", 403: "Forbidden", 503: "Service Unavailable"}.get(status, "OK")
    linhas = [f"HTTP/1.1 {status} {motivo}", f"Content-Length: {len(corpo)}", "Cache-Control: no-store", "Connection: close", *extra]
    conn.sendall(("\r\n".join(linhas) + "\r\n\r\n").encode("latin-1") + corpo)


ESPERA = ('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="2"><title>NavegIA</title>'
          '<body style="margin:0;display:grid;place-items:center;height:100vh;background:#202124;color:#e8eaed;'
          'font:16px system-ui,sans-serif">O Chrome virtual está abrindo…</body>').encode()


class Porteiro:
    def __init__(self, porta, minutos, senha_usuario, neko=NEKO, permitidos=PERMITIDOS, parar=None, agora=time.time, verificar=30):
        self.porta, self.minutos, self.senha, self.neko, self.permitidos = porta, minutos, senha_usuario, neko, permitidos
        self.parar = parar or (lambda: supervisor("/addons/self/stop", "POST"))
        self.agora, self.verificar = agora, verificar
        self.ativos = 0  # os WebSocket do neko abertos agora (gente vendo)
        self.ultimo = agora()
        self.trava = threading.Lock()
        self.fim = threading.Event()
        self.parou = False
        self.sock = None

    # -- o neko
    def _neko(self, metodo, caminho, corpo=None, timeout=5):
        req = urllib.request.Request(f"http://{self.neko[0]}:{self.neko[1]}{caminho}", method=metodo,
                                     data=json.dumps(corpo).encode() if corpo is not None else None,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()

    def saudavel(self):
        try:
            return self._neko("GET", "/health")[0] == 200
        except (urllib.error.URLError, OSError, ValueError):
            return False

    def entrar(self):
        """O login no neko com a senha de usuário (um nome novo por vez: o mesmo nome conectado em outra tela recusa)."""
        nome = "casa-" + secrets.token_hex(3)
        st, corpo = self._neko("POST", "/api/login", {"username": nome, "password": self.senha})
        return str(json.loads(corpo).get("token") or "")

    # -- cada conexão
    def atender(self, conn, endereco):
        try:
            conn.settimeout(30)
            cab, resto = _ler_cabeca(conn)
            if not cab:
                return None
            if endereco[0] not in self.permitidos:  # só o ingress do Home Assistant
                return _resposta(conn, 403, b"")
            linha, *linhas = cab.split("\r\n")
            partes = linha.split(" ")
            if len(partes) != 3:
                return _resposta(conn, 400)
            metodo, alvo, versao = partes
            caminho, _, busca = alvo.partition("?")
            self.tocar()
            if caminho == "/saude":
                ok = self.saudavel()
                return _resposta(conn, 200 if ok else 503, b"ok" if ok else b"")
            if metodo == "GET" and caminho in ("/", "/index.html") and not re.search(r"(^|&)token=", busca):
                try:
                    token = self.entrar()
                except (urllib.error.URLError, OSError, ValueError) as e:
                    log("o neko ainda não aceitou o login:", e)
                    token = ""
                if not token:
                    return _resposta(conn, 503, ESPERA, ("Content-Type: text/html; charset=utf-8",))
                return _resposta(conn, 302, b"", (f"Location: ./?token={token}",))
            cabecas = [x for x in linhas if x]
            nomes = {x.split(":", 1)[0].strip().lower(): x.split(":", 1)[1].strip() for x in cabecas if ":" in x}
            ws = "websocket" in nomes.get("upgrade", "").lower()
            if not ws:  # uma conexão por pedido: o fim da resposta é o fim da conexão
                cabecas = [x for x in cabecas if x.split(":", 1)[0].strip().lower() not in ("connection", "keep-alive")]
                cabecas.append("Connection: close")
            destino = socket.create_connection(self.neko, timeout=10)
            destino.sendall((linha + "\r\n" + "\r\n".join(cabecas) + "\r\n\r\n").encode("latin-1") + resto)
            vendo = ws and caminho.endswith("/api/ws")
            if vendo:
                with self.trava:
                    self.ativos += 1
            try:
                conn.settimeout(None)
                destino.settimeout(None)
                self._canos(conn, destino)
            finally:
                if vendo:
                    with self.trava:
                        self.ativos -= 1
                self.tocar()
                destino.close()
        except OSError:
            return None
        finally:
            try:
                conn.close()
            except OSError:
                pass

    @staticmethod
    def _canos(cliente, neko):
        """Os dois sentidos. O neko fechou (a resposta acabou, ou o WebSocket): fecha o cliente também; o cliente fechou:
        avisa o neko (que fecha do lado dele)."""
        def cano(de, para, como):
            try:
                while True:
                    d = de.recv(65536)
                    if not d:
                        break
                    para.sendall(d)
            except OSError:
                pass
            try:
                para.shutdown(como)
            except OSError:
                pass
        t = threading.Thread(target=cano, args=(neko, cliente, socket.SHUT_RDWR), daemon=True)
        t.start()
        cano(cliente, neko, socket.SHUT_WR)
        t.join()

    def tocar(self):
        self.ultimo = self.agora()

    def parado(self):
        """Ninguém conectado há `minutos`?"""
        return self.ativos == 0 and self.agora() - self.ultimo >= self.minutos * 60

    def vigiar(self):
        while not self.fim.wait(self.verificar):
            if self.parado() and not self.parou:
                log(f"{self.minutos} minutos sem ninguém: desligando")
                try:
                    self.parar()
                    self.parou = True
                except (urllib.error.URLError, OSError, ValueError) as e:
                    log("não consegui desligar pelo Supervisor:", e)

    def servir(self, host="0.0.0.0"):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, self.porta))
        self.porta = self.sock.getsockname()[1]
        self.sock.listen(64)
        threading.Thread(target=self.vigiar, daemon=True).start()
        while not self.fim.is_set():
            try:
                conn, end = self.sock.accept()
            except OSError:
                break
            threading.Thread(target=self.atender, args=(conn, end), daemon=True).start()

    def fechar(self):
        self.fim.set()
        if self.sock:
            self.sock.close()


def principal(argv):
    if argv[1:2] == ["preparar"]:
        sys.stdout.write(preparar())
        return 0
    p = Porteiro(int(os.environ.get("NAVEGIA_PORTA") or 8099), int(os.environ.get("NAVEGIA_MINUTOS") or 20), senha("usuario"))
    log(f"porteiro na porta {p.porta}")
    p.servir()
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv))
