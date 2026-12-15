"""1.122.0 (o dono: «2 tudo dentro do correria»): o Chrome virtual dentro do CorrerIA, no lugar do app NavegIA.

O Chrome do neko (github.com/m1k1o/neko, Apache-2.0; a imagem com a codificação de vídeo da Intel, só amd64) vem na
imagem do CorrerIA no amd64. Com a opção «Chrome virtual» desligada (o padrão), nada dele roda: nem a tela virtual (X),
nem o som (PulseAudio), nem o Chrome, nem o neko. Ligada, a Tela cheia pede (`ligar`) e o CorrerIA liga tudo pelo
supervisord do neko (um processo filho, com /etc/correria/chrome/supervisord.conf); depois de `MINUTOS` sem ninguém vendo
(nenhum WebSocket do neko aberto), desliga tudo de novo.

O neko escuta só na própria máquina (127.0.0.1:48080). A tela dele passa pelo ingress do CorrerIA: o servidor da tela manda
tudo o que começa com /chrome/ para cá (`encaminhar`, também o WebSocket). A entrada sem o token faz o login no neko (um
nome novo por vez, com a senha de usuário) e volta para ./?token=…, que o cliente do neko usa. O vídeo vai pelo WebRTC numa
porta só (`PORTA_WEBRTC`, UDP e TCP, o mux do neko), com o endereço do servidor na rede de casa (o /network/info do
Supervisor). As senhas do neko são aleatórias, em /data (600), e nunca aparecem. O perfil do Chrome (o login do Google, que
a pessoa digita lá dentro) fica em /data/chrome (700). Só biblioteca padrão."""
import glob
import json
import math
import os
import re
import secrets
import shlex
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request

NEKO = ("127.0.0.1", 48080)
PORTA_WEBRTC = 52000   # a mesma no config.yaml (52000/udp e 52000/tcp): não mude a porta do lado do servidor
MINUTOS = 20           # sem ninguém vendo, desliga
ESPERA_PRONTO = 120    # segundos para o neko responder depois de ligar
NEKO_BIN = "/usr/bin/neko"
SUPERVISORD = "/usr/bin/supervisord"
CONF = "/etc/correria/chrome/supervisord.conf"
CHROME_CONF = "/etc/neko/supervisord/google-chrome.conf"
PAGINA = "https://www.youtube.com/"
MAX_CABECA = 64 * 1024
IP_RE = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$")
# os cabeçalhos de uma conexão só (o pedido vai ao neko com Connection: close, menos o WebSocket)
SALTO = ("connection", "keep-alive", "proxy-connection", "transfer-encoding", "te", "trailer", "upgrade")
ESPERA = ('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="2"><title>Chrome virtual</title>'
          '<body style="margin:0;display:grid;place-items:center;height:100vh;background:#202124;color:#e8eaed;'
          'font:16px system-ui,sans-serif">O Chrome virtual está abrindo…</body>').encode()
SO_AMD64 = "O Chrome virtual só existe em computadores Intel/AMD."
# 1.136.0 (o dono: "não tem como o chrome ficar na tela cheia ali?", "ou seja, ocupar o card do chrome virtual inteiro?"): a tela virtual no formato do
# lugar do Chrome na Tela cheia; o lado maior até TELA_MAX (o vídeo da Intel e o WebRTC), os lados em múltiplos de 8
TELA_MAX = 1920
TELA_MIN = (320, 240)
TELA_ERRO = "O tamanho da tela não vale."


def tamanho_tela(largura, altura, maximo=TELA_MAX):
    """O tamanho da tela virtual para um lugar de largura x altura (px da tela): o mesmo formato, o lado maior até `maximo`
    e os lados em múltiplos de 8 (o neko arredonda a largura; o H.264 quer os dois pares)."""
    try:
        l, a = float(largura), float(altura)
    except (TypeError, ValueError):
        raise ValueError(TELA_ERRO) from None
    if not (100 <= l <= 20000 and 100 <= a <= 20000):  # o NaN também não passa
        raise ValueError(TELA_ERRO)
    f = min(1.0, maximo / max(l, a))
    return max(TELA_MIN[0], int(l * f) // 8 * 8), max(TELA_MIN[1], int(a * f) // 8 * 8)


def perfil_limpo(perfil):
    """1.136.0: o Chrome desligado pelo CorrerIA (sem ninguém vendo) fecha sem avisar e, na volta, pergunta «Restaurar
    páginas?». Antes de ligar, o perfil diz que ele fechou direito (o Default/Preferences)."""
    arq = os.path.join(perfil, "Default", "Preferences")
    try:
        with open(arq, encoding="utf-8") as f:
            pref = json.load(f)
    except (OSError, ValueError):
        return False
    if not isinstance(pref, dict):
        return False
    p = pref.get("profile") if isinstance(pref.get("profile"), dict) else {}
    if p.get("exit_type") == "Normal" and p.get("exited_cleanly") is True:
        return False
    pref["profile"] = {**p, "exit_type": "Normal", "exited_cleanly": True}
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(pref, f, ensure_ascii=False)
    return True


def ip_valido(t):
    m = IP_RE.match(str(t or "").strip())
    return bool(m) and all(int(x) <= 255 for x in m.groups())


def tem_vaapi(rodar=subprocess.run, achar=glob.glob):
    """A Intel codifica H.264 (VAEntrypointEncSlice no vainfo de algum /dev/dri/renderD*)? O dispositivo, ou ""."""
    for dev in sorted(achar("/dev/dri/renderD*")):
        try:
            r = rodar(["vainfo", "--display", "drm", "--device", dev], capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            continue
        if re.search(r"VAProfileH264\w*\s*:\s*VAEntrypointEncSlice", (r.stdout or "") + (r.stderr or "")):
            return dev
    return ""


def conf_chrome(perfil):
    """O programa do Chrome (e do openbox) no supervisord do neko: o perfil em /data/chrome, sem o sandbox (no contêiner),
    sem o /dev/shm (pequeno), o YouTube na abertura."""
    args = ["/usr/bin/google-chrome", "--no-sandbox", "--disable-dev-shm-usage", "--window-position=0,0",
            "--display=%(ENV_DISPLAY)s", f"--user-data-dir={perfil}", "--no-first-run", "--no-default-browser-check",
            "--start-maximized", "--disable-gpu", "--disable-software-rasterizer", "--autoplay-policy=no-user-gesture-required",
            "--password-store=basic", "--lang=pt-BR", PAGINA]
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
"""


class Chrome:
    def __init__(self, data_dir, log, supervisor="http://supervisor", token="", ligado=None, disponivel=None, abrir=None,
                 vaapi=None, agora=time.time, neko=NEKO, conf=CONF, chrome_conf=CHROME_CONF, minutos=MINUTOS, verificar=30,
                 preparar_perfil=None, dormir=time.sleep):
        self.data, self.log, self.sup, self.token = data_dir, log, supervisor, token
        self.ligado = ligado or (lambda: False)       # a opção «Chrome virtual» (o chrome_on do config)
        self._disp = disponivel                       # None: o neko e o supervisord na imagem (só no amd64)
        self.abrir = abrir or subprocess.Popen        # liga o supervisord (os testes trocam)
        self.vaapi = vaapi if vaapi is not None else tem_vaapi
        self.agora, self.neko, self.conf, self.chrome_conf = agora, neko, conf, chrome_conf
        self.minutos, self.verificar, self.dormir = minutos, verificar, dormir
        self.preparar_perfil = preparar_perfil or self._perfil
        self.proc = None
        self.pronto = False
        self.ligando = False
        self.erro = ""
        self.ativos = 0          # os WebSocket do neko abertos agora (gente vendo)
        self.ultimo = agora()
        self.trava = threading.RLock()
        self.trava_tela = threading.Lock()
        self._tela = None        # 1.136.0: o último tamanho pedido ao neko (com ele ligado)
        self._token_admin = ""   # o login de admin no neko (só o admin muda a tela)
        self.fim = threading.Event()
        self._vigia = None

    # ---- o que a tela vê
    def disponivel(self):
        if self._disp is not None:
            return bool(self._disp() if callable(self._disp) else self._disp)
        return os.path.exists(NEKO_BIN) and os.path.exists(SUPERVISORD)

    def rodando(self):
        return self.proc is not None and self.proc.poll() is None

    def estado(self):
        """{disponivel, ligado (a opção), rodando, pronto, ligando, erro, motivo (sem o amd64)}."""
        d = self.disponivel()
        return {"disponivel": d, "ligado": bool(self.ligado()) and d, "rodando": self.rodando(), "pronto": self.pronto and self.rodando(),
                "ligando": self.ligando, "erro": self.erro, "motivo": "" if d else SO_AMD64}

    # ---- ligar
    def senha(self, nome):
        """A senha do neko (admin ou usuario): criada uma vez, aleatória, só em /data (600). Nunca vai para a tela nem para o log."""
        arq = os.path.join(self.data, f"neko-{nome}")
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

    def _supervisor(self, caminho, timeout=10):
        req = urllib.request.Request(self.sup + caminho, headers={"Authorization": f"Bearer {self.token}"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            e.close()
            raise ValueError(f"o Supervisor respondeu {e.code}") from None
        return d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) else {}

    def ip_da_casa(self):
        """O endereço do servidor na rede de casa, que vai no WebRTC (o vídeo vai direto para a TV): o da interface principal
        do Home Assistant (o /network/info, que o papel padrão do app já lê)."""
        try:
            for i in self._supervisor("/network/info").get("interfaces") or []:
                if not i.get("primary"):
                    continue
                for a in ((i.get("ipv4") or {}).get("address") or []):
                    ip = str(a).split("/")[0]
                    if ip_valido(ip):
                        return ip
        except (urllib.error.URLError, OSError, ValueError) as e:
            self.log("Chrome virtual: não consegui o endereço da casa no Supervisor:", e)
        return ""

    def ambiente(self, ip, vaapi_dev):
        """As variáveis do neko (v3)."""
        e = {
            "NEKO_SERVER_BIND": f"{self.neko[0]}:{self.neko[1]}",
            "NEKO_DESKTOP_SCREEN": "1920x1080@30",
            "NEKO_MEMBER_PROVIDER": "multiuser",
            "NEKO_MEMBER_MULTIUSER_ADMIN_PASSWORD": self.senha("admin"),
            "NEKO_MEMBER_MULTIUSER_USER_PASSWORD": self.senha("usuario"),
            "NEKO_SESSION_IMPLICIT_HOSTING": "true",
            "NEKO_SESSION_COOKIE_ENABLED": "false",  # o login devolve o token (o encaminhar passa para o cliente)
            "NEKO_SESSION_MERCIFUL_RECONNECT": "true",
            "NEKO_WEBRTC_UDPMUX": str(PORTA_WEBRTC),
            "NEKO_WEBRTC_TCPMUX": str(PORTA_WEBRTC),
            "NEKO_WEBRTC_ICELITE": "true",
            "NEKO_CAPTURE_VIDEO_CODEC": "h264",  # a Intel 12ª codifica H.264
            "NEKO_VIDEO_BITRATE": "6000",
            "NEKO_MAX_FPS": "30",
            "NEKO_HWENC": "vaapi" if vaapi_dev else "none",
            "LIBVA_DRIVER_NAME": "iHD",
            "CORRERIA_VAAPI": vaapi_dev,
        }
        if ip:
            e["NEKO_WEBRTC_NAT1TO1"] = ip
        return e

    def _perfil(self, perfil, vaapi_dev):
        """O perfil do Chrome (700, do usuário do neko, sem a trava de outro contêiner) e o neko no grupo da placa."""
        os.makedirs(perfil, mode=0o700, exist_ok=True)
        os.chmod(perfil, 0o700)
        for x in ("SingletonLock", "SingletonSocket", "SingletonCookie"):
            try:
                os.remove(os.path.join(perfil, x))
            except OSError:
                pass
        perfil_limpo(perfil)
        subprocess.run(["chown", "-R", "neko:neko", perfil], check=False, timeout=120)
        if vaapi_dev:  # o usuário do neko entra no grupo da placa (o número do /dev/dri/renderD* do servidor)
            gid = str(os.stat(vaapi_dev).st_gid)
            subprocess.run(["/usr/bin/add-render-group.sh"], env=dict(os.environ, RENDER_GID=gid), check=False, timeout=30)

    def ligar(self):
        """Liga o Chrome virtual (se não está). Devolve o estado; a tela pergunta até ficar pronto."""
        if not self.disponivel():
            raise ValueError(SO_AMD64)
        if not self.ligado():
            raise ValueError("O Chrome virtual está desligado em Configurações › Opções › Tela cheia.")
        with self.trava:
            self.tocar()
            if self.rodando() or self.ligando:
                return self.estado()
            self.ligando, self.pronto, self.erro = True, False, ""
        threading.Thread(target=self._ligar, daemon=True).start()
        return self.estado()

    def _ligar(self):
        try:
            vaapi_dev = self.vaapi()
            ip = self.ip_da_casa()
            perfil = os.path.join(self.data, "chrome")
            self.preparar_perfil(perfil, vaapi_dev)
            with open(self.chrome_conf, "w", encoding="utf-8") as f:
                f.write(conf_chrome(perfil))
            env = dict(os.environ, **self.ambiente(ip, vaapi_dev))
            self.log(f"Chrome virtual: codificação: {'Intel (VAAPI, ' + vaapi_dev + ')' if vaapi_dev else 'processador'}; "
                     f"WebRTC na porta {PORTA_WEBRTC}{' (' + ip + ')' if ip else ' (sem o endereço da casa)'}; desliga depois de {self.minutos} min sem ninguém")
            with self.trava:
                self.proc = self.abrir([SUPERVISORD, "-c", self.conf], env=env)
            self._vigiar()
            ate = self.agora() + ESPERA_PRONTO
            while self.agora() < ate and self.rodando():
                if self.saudavel():
                    self.pronto = True
                    return
                self.dormir(1)
            self.erro = "O Chrome virtual não respondeu." if self.rodando() else "O Chrome virtual não ligou."
            self.log("Chrome virtual:", self.erro)
            self.parar()
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.erro = "O Chrome virtual não ligou."
            self.log("Chrome virtual: não ligou:", e)
        finally:
            self.ligando = False

    def parar(self, motivo=""):
        """Desliga tudo (o supervisord desliga o neko, o Chrome, o som e a tela virtual)."""
        with self.trava:
            p, self.proc, self.pronto = self.proc, None, False
            self._tela, self._token_admin = None, ""  # o neko de novo volta à tela de sempre e esquece os logins
        if p is None or p.poll() is not None:
            return False
        if motivo:
            self.log(f"Chrome virtual: {motivo}")
        p.terminate()
        try:
            p.wait(timeout=20)
        except subprocess.TimeoutExpired:
            p.kill()
        return True

    # ---- quem está vendo
    def tocar(self):
        self.ultimo = self.agora()

    def parado(self):
        return self.ativos == 0 and self.agora() - self.ultimo >= self.minutos * 60

    def conferir(self):
        """Uma volta da vigia: a opção desligada, ou ninguém vendo há `minutos`, desliga."""
        if not self.rodando():
            return False
        if not self.ligado():
            return self.parar("a opção foi desligada: desligando")
        if self.parado():
            return self.parar(f"{self.minutos} minutos sem ninguém: desligando")
        return False

    def _vigiar(self):
        if self._vigia and self._vigia.is_alive():
            return

        def vigia():
            while not self.fim.wait(self.verificar):
                try:
                    self.conferir()
                except Exception as e:  # noqa: BLE001
                    self.log("Chrome virtual:", e)
                if not self.rodando():
                    return
        self._vigia = threading.Thread(target=vigia, daemon=True)
        self._vigia.start()

    # ---- o neko
    def _neko(self, metodo, caminho, corpo=None, timeout=5, token=""):
        cab = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
        req = urllib.request.Request(f"http://{self.neko[0]}:{self.neko[1]}{caminho}", method=metodo,
                                     data=json.dumps(corpo).encode() if corpo is not None else None, headers=cab)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.read()
            finally:
                e.close()

    def saudavel(self):
        try:
            return self._neko("GET", "/health")[0] == 200
        except (urllib.error.URLError, OSError, ValueError):
            return False

    # ---- 1.136.0 (o dono: "não tem como o chrome ficar na tela cheia ali?", "ou seja, ocupar o card do chrome virtual inteiro?"): a tela no formato do lugar
    def tela(self, largura, altura):
        """A tela virtual no formato do lugar do Chrome na Tela cheia (a tela daqui manda o tamanho do quadro e de novo
        quando ele muda). Só o admin do neko muda a tela: o CorrerIA entra como admin (a senha só ele sabe) e pede o tamanho
        (POST /api/room/screen); o neko cria o modo que não tem. Recusou: o modo pronto de formato mais parecido."""
        alvo = tamanho_tela(largura, altura)
        if not (self.rodando() and self.pronto):
            return {"ok": False}
        with self.trava_tela:
            if self._tela and self._tela[0] == alvo:
                return {"ok": True, "largura": self._tela[1][0], "altura": self._tela[1][1]}
            try:
                feito = self._pedir_tela(alvo)
            except (urllib.error.URLError, OSError, ValueError) as e:
                self.log("Chrome virtual: o neko não mudou a tela:", e)
                return {"ok": False}
            self._tela = (alvo, feito)
        return {"ok": True, "largura": feito[0], "altura": feito[1]}

    def _admin(self, novo=False):
        if novo or not self._token_admin:
            st, corpo = self._neko("POST", "/api/login", {"username": "correria-" + secrets.token_hex(3), "password": self.senha("admin")})
            if st != 200:
                raise ValueError(f"o neko respondeu {st} ao login")
            self._token_admin = str(json.loads(corpo).get("token") or "")
            if not self._token_admin:
                raise ValueError("o neko não mandou o token")
        return self._token_admin

    def _como_admin(self, metodo, caminho, corpo=None):
        st, r = self._neko(metodo, caminho, corpo, token=self._admin())
        if st == 401:  # o login venceu: entra de novo
            st, r = self._neko(metodo, caminho, corpo, token=self._admin(novo=True))
        return st, r

    def _pedir_tela(self, alvo):
        st, _ = self._como_admin("POST", "/api/room/screen", {"width": alvo[0], "height": alvo[1], "rate": 30})
        if st == 200:
            return alvo
        st, r = self._como_admin("GET", "/api/room/screen/configurations")
        if st != 200:
            raise ValueError(f"o neko respondeu {st}")
        modos = json.loads(r or b"[]")
        modos = [m for m in modos if isinstance(m, dict) and isinstance(m.get("width"), int) and isinstance(m.get("height"), int)
                 and m["width"] > 0 and m["height"] > 0] if isinstance(modos, list) else []
        if not modos:
            raise ValueError("o neko não tem outro tamanho")
        formato = alvo[0] / alvo[1]
        m = min(modos, key=lambda m: (round(abs(math.log(m["width"] / m["height"] / formato)), 3), abs(m["width"] - alvo[0])))
        st, _ = self._como_admin("POST", "/api/room/screen", {"width": m["width"], "height": m["height"], "rate": m.get("rate") or 30})
        if st != 200:
            raise ValueError(f"o neko respondeu {st}")
        return m["width"], m["height"]

    def entrar(self):
        """O login no neko com a senha de usuário (um nome novo por vez: o mesmo nome conectado em outra tela recusa)."""
        st, corpo = self._neko("POST", "/api/login", {"username": "casa-" + secrets.token_hex(3), "password": self.senha("usuario")})
        if st != 200:
            raise ValueError(f"o neko respondeu {st}")
        return str(json.loads(corpo).get("token") or "")

    def encaminhar(self, h, prefixo="/chrome"):
        """O pedido da tela (h: o BaseHTTPRequestHandler do servidor da tela) para o neko, sem o prefixo; o WebSocket fica
        aberto nos dois sentidos. A conexão fecha no fim (uma por pedido)."""
        h.close_connection = True
        alvo = h.path[len(prefixo):] or "/"  # o Tela.chrome só manda o /chrome/…
        caminho, _, busca = alvo.partition("?")
        self.tocar()
        if not self.rodando():
            return _resposta(h, 503, ESPERA, ("Content-Type: text/html; charset=utf-8",))
        if h.command == "GET" and caminho in ("/", "/index.html") and not re.search(r"(^|&)token=", busca):
            try:
                token = self.entrar()
            except (urllib.error.URLError, OSError, ValueError) as e:
                self.log("Chrome virtual: o neko ainda não aceitou o login:", e)
                token = ""
            if not token:
                return _resposta(h, 503, ESPERA, ("Content-Type: text/html; charset=utf-8",))
            embed = "embed=1&" if re.search(r"(^|&)embed=1(&|$)", busca) else ""  # 1.136.0: o neko sem a barra dele
            return _resposta(h, 302, b"", (f"Location: ./?{embed}token={token}",))
        ws = "websocket" in str(h.headers.get("Upgrade") or "").lower()
        cab = [f"{k}: {v}" for k, v in h.headers.items() if k.lower() not in SALTO]
        if ws:
            cab += ["Connection: Upgrade", f"Upgrade: {h.headers.get('Upgrade')}"]
        else:
            cab.append("Connection: close")
        n = int(h.headers.get("Content-Length") or 0) if not ws else 0
        corpo = h.rfile.read(n) if n > 0 else b""
        try:
            destino = socket.create_connection(self.neko, timeout=10)
        except OSError:
            return _resposta(h, 503, ESPERA, ("Content-Type: text/html; charset=utf-8",))
        vendo = ws and caminho.endswith("/api/ws")
        if vendo:
            with self.trava:
                self.ativos += 1
        try:
            destino.sendall((f"{h.command} {alvo} HTTP/1.1\r\n" + "\r\n".join(cab) + "\r\n\r\n").encode("latin-1") + corpo)
            h.connection.settimeout(None)
            destino.settimeout(None)
            _canos(h, destino)
        except OSError:
            pass
        finally:
            if vendo:
                with self.trava:
                    self.ativos -= 1
            self.tocar()
            destino.close()


def _resposta(h, status, corpo=b"", extra=()):
    motivo = {200: "OK", 302: "Found", 404: "Not Found", 503: "Service Unavailable"}.get(status, "OK")
    linhas = [f"HTTP/1.1 {status} {motivo}", f"Content-Length: {len(corpo)}", "Cache-Control: no-store", "Connection: close", *extra]
    try:
        h.connection.sendall(("\r\n".join(linhas) + "\r\n\r\n").encode("latin-1") + corpo)
    except OSError:
        pass


def _canos(h, neko):
    """Os dois sentidos. O neko fechou (a resposta acabou, ou o WebSocket): fecha o cliente também; o cliente fechou: avisa
    o neko. Do cliente, lê pelo rfile (o que já veio junto com o pedido está guardado nele)."""
    def do_neko():
        try:
            while True:
                d = neko.recv(65536)
                if not d:
                    break
                h.connection.sendall(d)
        except OSError:
            pass
        try:
            h.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
    t = threading.Thread(target=do_neko, daemon=True)
    t.start()
    try:
        while True:
            d = h.rfile.read1(65536)
            if not d:
                break
            neko.sendall(d)
    except (OSError, ValueError):
        pass
    try:
        neko.shutdown(socket.SHUT_WR)
    except OSError:
        pass
    t.join(10)
    if t.is_alive():  # o neko não fechou do lado dele: fecha os dois sentidos
        try:
            neko.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        t.join()
