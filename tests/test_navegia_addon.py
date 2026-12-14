"""0.1.0 do NavegIA (o Chrome virtual do YouTube da Tela cheia do CorrerIA): o config.yaml do app (as opções e o schema,
as traduções, o que ele pede ao Home Assistant), o preparar (as opções, as senhas em /data, a codificação pela Intel ou
pelo processador, o endereço da casa, o programa do Chrome) e o porteiro (só o ingress entra, o login no neko, /saude, o
WebSocket e o desligar sozinho). O neko, o vainfo e o Supervisor são de mentira; o Docker não roda aqui."""
import importlib.util
import json
import os
import re
import shlex
import socket
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from tests.base import ServidorFalso

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NV = os.path.join(RAIZ, "navegia")
_spec = importlib.util.spec_from_file_location("porteiro", os.path.join(NV, "rootfs", "opt", "navegia", "porteiro.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)


def ler(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def bloco(yaml, nome):
    """As chaves de um bloco do YAML (as linhas com dois espaços embaixo de `nome:`)."""
    m = re.search(rf"^{nome}:\n((?:  .*\n)+)", yaml, re.M)
    return dict(re.findall(r"^  ([a-z_]+):\s*(.*)$", m.group(1), re.M)) if m else {}


class Config(unittest.TestCase):
    def test_config_yaml(self):
        y = ler(NV, "config.yaml")
        for linha in ('name: NavegIA', 'version: "0.1.0"', 'slug: navegia', 'boot: manual', 'ingress: true', 'ingress_port: 0',
                      'hassio_api: true', 'host_network: true', 'video: true'):
            self.assertIn(f"\n{linha}\n", "\n" + y, linha)
        self.assertEqual(re.search(r"^arch:\n((?:  - .*\n)+)", y, re.M).group(1), "  - amd64\n", "só amd64 (as imagens da Intel do neko)")
        self.assertNotIn("hassio_role", y, "ele mesmo só se desliga (/addons/self/stop, que todo app pode)")
        self.assertNotRegex(y, r"(?m)^ports:", "a porta do WebRTC é da rede do servidor (host_network), pelas opções")
        op, sc = bloco(y, "options"), bloco(y, "schema")
        self.assertEqual(set(op), set(sc) - {"endereco_na_rede"})
        self.assertEqual(sc["endereco_na_rede"], "str?", "opcional")
        self.assertEqual({k: (int(v) if v.isdigit() else v) for k, v in op.items()}, {k: v for k, v in P.PADRAO.items() if k != "endereco_na_rede"},
                         "o padrão do config.yaml é o do porteiro")
        for k, v in op.items():  # cada padrão vale no schema
            s = sc[k]
            if s.startswith("list("):
                self.assertIn(v, s[5:-1].split("|"), k)
            elif s.startswith("int("):
                lo, hi = map(int, s[4:-1].split(","))
                self.assertTrue(lo <= int(v) <= hi, k)
        for lang in ("pt-BR", "en"):
            t = ler(NV, "translations", f"{lang}.yaml")
            self.assertEqual(set(re.findall(r"^  ([a-z_]+):$", t, re.M)), set(sc), lang)
        d = ler(NV, "Dockerfile")
        self.assertIn("FROM ghcr.io/m1k1o/neko/intel-google-chrome:3.2.0", d)
        self.assertIn("NEKO_SERVER_BIND=127.0.0.1:48080", d)
        for arq in ("icon.png", "logo.png", "CHANGELOG.md", "DOCS.md", "README.md"):
            self.assertTrue(os.path.exists(os.path.join(NV, arq)), arq)
        self.assertIn('## 0.1.0\n', ler(NV, "CHANGELOG.md"))
        pol = json.loads(ler(NV, "rootfs", "etc", "opt", "chrome", "policies", "managed", "policies.json"))
        self.assertEqual((pol["PasswordManagerEnabled"], pol["DownloadRestrictions"]), (False, 3), "nenhuma senha guardada no Chrome")
        self.assertNotIn("ExtensionInstallForcelist", pol)
        for sh in ("navegia-iniciar", "navegia-neko"):
            self.assertTrue(ler(NV, "rootfs", "usr", "local", "bin", sh).startswith("#!/bin/bash\n"))
        self.assertIn("/usr/local/bin/navegia-neko", ler(NV, "rootfs", "etc", "neko", "supervisord.conf"))

    def test_o_correria_pode_ligar(self):
        """O CorrerIA liga o NavegIA pelo Supervisor (POST /addons/<slug>/start), que pede o hassio_role manager."""
        y = ler(RAIZ, "correria", "config.yaml")
        self.assertIn("\nhassio_role: manager\n", y)
        self.assertIn("\nhassio_api: true\n", y)
        self.assertIn("navegia", ler(RAIZ, "README.md").lower())


class Preparar(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp().replace("\\", "/")  # como no contêiner (/data/...)
        p = mock.patch.object(P, "DATA", self.d)
        p.start()
        self.addCleanup(p.stop)

    def opcoes(self, o):
        with open(os.path.join(self.d, "options.json"), "w") as f:
            json.dump(o, f)
        return P.ler_opcoes()

    def test_opcoes(self):
        self.assertEqual(P.ler_opcoes(), P.PADRAO, "sem o arquivo")
        self.assertEqual(self.opcoes({"pagina_inicial": "youtube_tv", "minutos_parado": 45, "porta_webrtc": 53000, "codificacao": "processador",
                                      "resolucao": "1280x720", "endereco_na_rede": " 192.168.0.10 "}),
                         {"pagina_inicial": "youtube_tv", "minutos_parado": 45, "porta_webrtc": 53000, "codificacao": "processador",
                          "resolucao": "1280x720", "endereco_na_rede": "192.168.0.10"})
        self.assertEqual(self.opcoes({"pagina_inicial": "netflix", "minutos_parado": 2, "porta_webrtc": 80, "codificacao": "x",
                                      "resolucao": "4k", "endereco_na_rede": "999.1.1.1"}), P.PADRAO, "o estranho fica no padrão")
        self.assertEqual(self.opcoes([1]), P.PADRAO)

    def test_senhas(self):
        a = P.senha("admin")
        self.assertGreaterEqual(len(a), 24)
        self.assertEqual(P.senha("admin"), a, "criada uma vez")
        self.assertNotEqual(P.senha("usuario"), a)
        if os.name != "nt":
            self.assertEqual(os.stat(os.path.join(self.d, "neko-admin")).st_mode & 0o777, 0o600)
        with open(os.path.join(self.d, "neko-admin"), "w") as f:
            f.write("curta")
        self.assertNotEqual(P.senha("admin"), "curta", "a curta é trocada")

    def test_endereco_e_porta_pelo_supervisor(self):
        sup = ServidorFalso({"/network/info": (200, {"data": {"interfaces": [
            {"interface": "hassio", "primary": False, "ipv4": {"address": ["172.30.32.1/23"]}},
            {"interface": "enp1s0", "primary": True, "ipv4": {"address": ["fe80::1/64", "192.168.0.10/24"]}}]}}),
            "/addons/self/info": (200, {"data": {"ingress_port": 63123}})})
        self.addCleanup(sup.fechar)
        with mock.patch.object(P, "SUPERVISOR", sup.url), mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "tok"}):
            self.assertEqual(P.ip_da_casa(dict(P.PADRAO)), "192.168.0.10")
            self.assertEqual(P.ip_da_casa(dict(P.PADRAO, endereco_na_rede="10.0.0.5")), "10.0.0.5", "o das opções vale")
            self.assertEqual(P.porta_ingress(), 63123)
            self.assertEqual(sup.pedidos[0][2]["Authorization"], "Bearer tok")
        with mock.patch.object(P, "SUPERVISOR", "http://127.0.0.1:9"):
            self.assertEqual((P.ip_da_casa(dict(P.PADRAO)), P.porta_ingress()), ("", 0), "fora do Home Assistant")

    def test_vaapi(self):
        class R:
            def __init__(self, out):
                self.stdout, self.stderr = out, ""
        intel = "VAProfileH264Main               :	VAEntrypointVLD\nVAProfileH264Main               :	VAEntrypointEncSlice\n"
        so_decodifica = "VAProfileH264Main               :	VAEntrypointVLD\n"
        achar = lambda p: ["/dev/dri/renderD129", "/dev/dri/renderD128"]  # noqa: E731
        vistos = []

        def rodar(cmd, **kw):
            vistos.append(cmd[-1])
            return R(intel if cmd[-1].endswith("129") else so_decodifica)
        self.assertEqual(P.tem_vaapi(rodar, achar), "/dev/dri/renderD129")
        self.assertEqual(vistos, ["/dev/dri/renderD128", "/dev/dri/renderD129"])
        self.assertEqual(P.tem_vaapi(lambda c, **k: R(so_decodifica), achar), "", "só decodifica: pelo processador")
        self.assertEqual(P.tem_vaapi(lambda c, **k: (_ for _ in ()).throw(OSError("sem vainfo")), achar), "")
        self.assertEqual(P.tem_vaapi(rodar, lambda p: []), "", "sem a placa no contêiner")

    def test_preparar(self):
        conf = os.path.join(self.d, "google-chrome.conf")
        saida = P.preparar(dict(P.PADRAO), "192.168.0.10", "/dev/dri/renderD128", 63123, chrome_conf=conf)
        env = dict(x.split("=", 1) for x in shlex.split(saida.replace("export ", "")))
        self.assertEqual({k: env[k] for k in ("NEKO_HWENC", "NEKO_CAPTURE_VIDEO_CODEC", "NEKO_WEBRTC_UDPMUX", "NEKO_WEBRTC_TCPMUX", "NEKO_WEBRTC_NAT1TO1",
                                              "NEKO_DESKTOP_SCREEN", "NEKO_MEMBER_PROVIDER", "NEKO_SESSION_COOKIE_ENABLED", "NAVEGIA_PORTA", "NAVEGIA_MINUTOS",
                                              "NEKO_SERVER_BIND")},
                         {"NEKO_HWENC": "vaapi", "NEKO_CAPTURE_VIDEO_CODEC": "h264", "NEKO_WEBRTC_UDPMUX": "52000", "NEKO_WEBRTC_TCPMUX": "52000",
                          "NEKO_WEBRTC_NAT1TO1": "192.168.0.10", "NEKO_DESKTOP_SCREEN": "1920x1080@30", "NEKO_MEMBER_PROVIDER": "multiuser",
                          "NEKO_SESSION_COOKIE_ENABLED": "false", "NAVEGIA_PORTA": "63123", "NAVEGIA_MINUTOS": "20", "NEKO_SERVER_BIND": "127.0.0.1:48080"})
        self.assertEqual(env["NEKO_MEMBER_MULTIUSER_USER_PASSWORD"], P.senha("usuario"))
        self.assertNotEqual(env["NEKO_MEMBER_MULTIUSER_ADMIN_PASSWORD"], "admin", "nunca a senha de fábrica do neko")
        c = ler(conf)
        cmd = shlex.split(re.search(r"^command=(.*)$", c, re.M).group(1))
        for a in ("--no-sandbox", "--disable-dev-shm-usage", f"--user-data-dir={self.d}/chrome", "--display=%(ENV_DISPLAY)s"):
            self.assertIn(a, cmd)
        self.assertEqual(cmd[-1], "https://www.youtube.com/")
        self.assertFalse(any(a.startswith("--user-agent") or a == "--kiosk" for a in cmd))
        self.assertIn("[program:porteiro]", c)
        # o YouTube na TV, pelo processador, sem o endereço
        saida = P.preparar(dict(P.PADRAO, pagina_inicial="youtube_tv", resolucao="1280x720"), "", "", 0, chrome_conf=conf)
        env = dict(x.split("=", 1) for x in shlex.split(saida.replace("export ", "")))
        self.assertEqual((env["NEKO_HWENC"], env["NAVEGIA_PORTA"], env["NEKO_DESKTOP_SCREEN"]), ("none", "8099", "1280x720@30"))
        self.assertNotIn("NEKO_WEBRTC_NAT1TO1", env)
        cmd = shlex.split(re.search(r"^command=(.*)$", ler(conf), re.M).group(1))
        self.assertEqual((cmd[-1], f"--user-agent={P.UA_TV}" in cmd, "--kiosk" in cmd), ("https://www.youtube.com/tv", True, True))
        # o que ele descobre sozinho
        with mock.patch.object(P, "tem_vaapi", return_value=""), mock.patch.object(P, "ip_da_casa", return_value=""), \
                mock.patch.object(P, "porta_ingress", return_value=62001), mock.patch.object(P, "ler_opcoes", return_value=dict(P.PADRAO, codificacao="intel")):
            self.assertIn("export NEKO_HWENC=none", P.preparar(chrome_conf=conf))
        with mock.patch.object(P, "tem_vaapi") as tv, mock.patch.object(P, "ip_da_casa", return_value=""), mock.patch.object(P, "porta_ingress", return_value=1):
            P.preparar(dict(P.PADRAO, codificacao="processador"), chrome_conf=conf)
            tv.assert_not_called()
        with mock.patch.object(P, "preparar", return_value="export A=1\n"), mock.patch("sys.stdout") as so:
            self.assertEqual(P.principal(["porteiro.py", "preparar"]), 0)
            so.write.assert_called_with("export A=1\n")


class NekoFalso(BaseHTTPRequestHandler):
    """O neko de mentira: /health, o login (guarda quem entrou), uma página e o WebSocket (devolve o que recebe)."""
    protocol_version = "HTTP/1.1"
    logins, cabecas, saudavel = [], [], [True]

    def log_message(self, *a):
        pass

    def _enviar(self, status, corpo, tipo="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        NekoFalso.cabecas.append((self.path, dict(self.headers)))
        if self.path == "/health":
            return self._enviar(200 if NekoFalso.saudavel[0] else 503, b"true")
        if self.path == "/api/ws?token=t1":
            self.send_response(101, "Switching Protocols")
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.end_headers()
            self.wfile.flush()
            while True:
                d = self.connection.recv(1024)
                if not d:
                    break
                self.connection.sendall(d)
            self.close_connection = True
            return None
        return self._enviar(200, b"<!doctype html><title>neko</title>", "text/html")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        corpo = json.loads(self.rfile.read(n) or b"{}")
        NekoFalso.cabecas.append((self.path, dict(self.headers)))
        if self.path == "/api/login":
            NekoFalso.logins.append(corpo)
            if corpo.get("password") != "senha-do-usuario":
                return self._enviar(401, b"{}")
            return self._enviar(200, json.dumps({"id": corpo["username"], "token": f"tok-{len(NekoFalso.logins)}"}).encode())
        return self._enviar(200, json.dumps({"eco": corpo}).encode())


class PorteiroTeste(unittest.TestCase):
    def setUp(self):
        NekoFalso.logins.clear()
        NekoFalso.cabecas.clear()
        NekoFalso.saudavel[0] = True
        self.neko = ThreadingHTTPServer(("127.0.0.1", 0), NekoFalso)
        self.neko.daemon_threads = True
        threading.Thread(target=self.neko.serve_forever, daemon=True).start()
        self.addCleanup(self.neko.server_close)
        self.addCleanup(self.neko.shutdown)
        self.t = [1000.0]
        self.paradas = []
        self.p = P.Porteiro(0, 20, "senha-do-usuario", neko=self.neko.server_address, parar=lambda: self.paradas.append(1),
                            agora=lambda: self.t[0], verificar=0.05)
        threading.Thread(target=self.p.servir, kwargs={"host": "127.0.0.1"}, daemon=True).start()
        self.addCleanup(self.p.fechar)
        for _ in range(100):
            if self.p.porta:
                break
            time.sleep(0.02)

    def pedir(self, texto):
        s = socket.create_connection(("127.0.0.1", self.p.porta), timeout=5)
        s.sendall(texto.encode())
        dados = b""
        while True:
            d = s.recv(65536)
            if not d:
                break
            dados += d
        s.close()
        return dados.decode("utf-8", "replace")

    def test_login_saude_e_o_resto_para_o_neko(self):
        r = self.pedir("GET / HTTP/1.1\r\nHost: x\r\n\r\n")
        self.assertTrue(r.startswith("HTTP/1.1 302"), r)
        self.assertIn("\r\nLocation: ./?token=tok-1\r\n", r)
        self.assertIn("\r\nCache-Control: no-store\r\n", r)
        self.assertEqual(NekoFalso.logins[0]["password"], "senha-do-usuario", "a senha de usuário (não a de admin)")
        self.assertRegex(NekoFalso.logins[0]["username"], r"^casa-[0-9a-f]{6}$")
        self.pedir("GET /index.html HTTP/1.1\r\n\r\n")
        self.assertNotEqual(NekoFalso.logins[0]["username"], NekoFalso.logins[1]["username"], "um nome por vez (o mesmo conectado recusa)")
        # com o token: vai para o neko, uma conexão por pedido
        r = self.pedir("GET /?token=tok-1 HTTP/1.1\r\nHost: x\r\nConnection: keep-alive\r\nKeep-Alive: timeout=5\r\n\r\n")
        self.assertIn("<title>neko</title>", r)
        cab = NekoFalso.cabecas[-1][1]
        self.assertEqual((cab.get("Connection"), cab.get("Keep-Alive")), ("close", None))
        corpo = json.dumps({"a": 1})
        r = self.pedir(f"POST /api/room/settings HTTP/1.1\r\nContent-Type: application/json\r\nContent-Length: {len(corpo)}\r\n\r\n{corpo}")
        self.assertIn('{"eco": {"a": 1}}', r)
        # /saude: o neko respondendo, ou não
        self.assertTrue(self.pedir("GET /saude HTTP/1.1\r\n\r\n").startswith("HTTP/1.1 200"))
        NekoFalso.saudavel[0] = False
        self.assertTrue(self.pedir("GET /saude HTTP/1.1\r\n\r\n").startswith("HTTP/1.1 503"))
        # o neko ainda não aceita o login: a página de espera, que tenta de novo
        self.p.senha = "errada"
        r = self.pedir("GET / HTTP/1.1\r\n\r\n")
        self.assertTrue(r.startswith("HTTP/1.1 503"))
        self.assertIn('http-equiv="refresh"', r)
        self.assertIn("O Chrome virtual está abrindo", r)
        self.assertTrue(self.pedir("lixo\r\n\r\n").startswith("HTTP/1.1 400"))

    def test_cabeca_que_nao_chega_ou_grande_demais(self):
        s = socket.create_connection(("127.0.0.1", self.p.porta), timeout=5)
        s.close()  # conectou e fechou sem mandar nada
        s = socket.create_connection(("127.0.0.1", self.p.porta), timeout=5)
        try:
            s.sendall(b"GET / HTTP/1.1\r\nX: " + b"a" * (P.MAX_CABECA + 10))
        except OSError:
            pass
        try:
            self.assertEqual(s.recv(100), b"", "fecha sem responder")
        except OSError:
            pass  # no Windows, o fechar com dados sem ler vira um reset
        s.close()
        self.assertEqual(NekoFalso.cabecas, [], "nada chegou no neko")

    def test_principal_serve_o_porteiro(self):
        com = {}

        def servir(porteiro, host="0.0.0.0"):
            com.update(porta=porteiro.porta, minutos=porteiro.minutos, senha=porteiro.senha)

        with tempfile.TemporaryDirectory() as d, mock.patch.object(P, "DATA", d), \
                mock.patch.dict(os.environ, {"NAVEGIA_PORTA": "8123", "NAVEGIA_MINUTOS": "7"}), \
                mock.patch.object(P.Porteiro, "servir", servir):
            self.assertEqual(P.principal(["porteiro.py"]), 0)
            with open(os.path.join(d, "neko-usuario"), encoding="utf-8") as f:
                self.assertEqual(com, {"porta": 8123, "minutos": 7, "senha": f.read().strip()})

    def test_so_o_ingress_entra(self):
        self.p.permitidos = ("172.30.32.2",)
        self.assertTrue(self.pedir("GET /?token=x HTTP/1.1\r\n\r\n").startswith("HTTP/1.1 403"))
        self.assertEqual(NekoFalso.cabecas, [], "nada chegou no neko")

    def test_websocket_e_desligar_sozinho(self):
        s = socket.create_connection(("127.0.0.1", self.p.porta), timeout=5)
        s.sendall(b"GET /api/ws?token=t1 HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n\r\n")
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += s.recv(1024)
        self.assertTrue(resp.startswith(b"HTTP/1.1 101"))
        self.assertEqual(NekoFalso.cabecas[-1][1].get("Connection"), "Upgrade", "o WebSocket segue aberto")
        s.sendall(b"oi neko")
        self.assertEqual(s.recv(1024), b"oi neko")
        self.assertEqual(self.p.ativos, 1)
        self.t[0] += 3600
        self.assertFalse(self.p.parado(), "com alguém vendo, não desliga")
        time.sleep(0.2)
        self.assertEqual(self.paradas, [])
        s.close()
        for _ in range(100):
            if self.p.ativos == 0:
                break
            time.sleep(0.02)
        self.assertEqual(self.p.ativos, 0)
        self.t[0] += 19 * 60
        self.assertFalse(self.p.parado())
        self.t[0] += 60
        self.assertTrue(self.p.parado(), "20 minutos sem ninguém")
        for _ in range(100):
            if self.paradas:
                break
            time.sleep(0.02)
        time.sleep(0.2)
        self.assertEqual(self.paradas, [1], "pede para desligar uma vez")

    def test_desligar_que_falha_tenta_de_novo(self):
        vezes = []

        def parar():
            vezes.append(1)
            raise OSError("o Supervisor não respondeu")
        self.p.parar = parar
        self.t[0] += 21 * 60
        for _ in range(100):
            if len(vezes) >= 2:
                break
            time.sleep(0.02)
        self.assertGreaterEqual(len(vezes), 2)
        self.assertFalse(self.p.parou)

    def test_o_desligar_pelo_supervisor(self):
        sup = ServidorFalso({"/addons/self/stop": (200, {"result": "ok", "data": {}})})
        self.addCleanup(sup.fechar)
        p = P.Porteiro(0, 20, "x")
        with mock.patch.object(P, "SUPERVISOR", sup.url), mock.patch.dict(os.environ, {"SUPERVISOR_TOKEN": "tok"}):
            p.parar()
        self.assertEqual(sup.pedidos[-1][:2], ("POST", "/addons/self/stop"))
        self.assertEqual(sup.pedidos[-1][2]["Authorization"], "Bearer tok")


if __name__ == "__main__":
    unittest.main()
