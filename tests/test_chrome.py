"""1.122.0 (o dono: «2 tudo dentro do correria»): o Chrome virtual dentro do CorrerIA (chrome.py): desligado, nada liga;
ligado, liga quando a Tela cheia pede e desliga sozinho; a tela do neko pelo ingress daqui (também o WebSocket); fora do
amd64, não existe; a imagem (o Dockerfile.amd64 e o build.yaml) e o config.yaml. O neko, o supervisord e o Supervisor são de
mentira (não há Docker aqui); os nomes e os endereços, inventados."""
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor, pasta_temp, ServidorFalso
from tests.test_servidor import esperar
S = importar_servidor()
import chrome  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ler(*p):
    with open(os.path.join(RAIZ, *p), encoding="utf-8") as f:
        return f.read()


class ProcFalso:
    """O supervisord de mentira: roda até terminate (ou kill)."""

    def __init__(self, preso=False):
        self.vivo, self.preso, self.parou = True, preso, []

    def poll(self):
        return None if self.vivo else 0

    def terminate(self):
        self.parou.append("terminate")
        if not self.preso:
            self.vivo = False

    def wait(self, timeout=None):
        if self.vivo:
            raise subprocess.TimeoutExpired("supervisord", timeout)
        return 0

    def kill(self):
        self.parou.append("kill")
        self.vivo = False


class NekoFalso:
    """O neko de mentira (só socket): /health, o login, a página, um POST e o WebSocket (devolve o que chega)."""

    def __init__(self, login=200):
        self.login, self.pedidos, self.saude = login, [], 200
        self.tela = []          # 1.136.0: as respostas do POST /api/room/screen, na ordem (vazio: 200)
        self.modos = [{"width": 1920, "height": 1080, "rate": 30}, {"width": 1280, "height": 720, "rate": 30},
                      {"width": 800, "height": 1600, "rate": 30}, {"width": 800, "height": 1600, "rate": 25}]
        self.pagina = b"<!doctype html><title>neko</title><p>Chrome de mentira</p>"
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(16)
        self.end = self.srv.getsockname()
        threading.Thread(target=self._aceitar, daemon=True).start()

    def fechar(self):
        self.srv.close()

    def _aceitar(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self._atender, args=(c,), daemon=True).start()

    def _atender(self, c):
        with c:
            dados = b""
            while b"\r\n\r\n" not in dados:
                d = c.recv(4096)
                if not d:
                    return
                dados += d
            cab, _, resto = dados.partition(b"\r\n\r\n")
            linhas = cab.decode("latin-1").split("\r\n")
            metodo, caminho, _ = linhas[0].split(" ", 2)
            h = {k.strip().lower(): v.strip() for k, _, v in (x.partition(":") for x in linhas[1:])}
            n = int(h.get("content-length") or 0)
            while len(resto) < n:
                resto += c.recv(4096)
            self.pedidos.append((metodo, caminho, h, resto))
            if caminho.startswith("/api/ws"):
                c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
                while True:
                    d = c.recv(4096)
                    if not d:
                        return
                    c.sendall(d)
            if caminho == "/health":
                st, corpo = self.saude, b"true"
            elif caminho == "/api/login":
                st, corpo = self.login, json.dumps({"id": "x1", "token": "tok-de-mentira"}).encode() if self.login == 200 else b"{}"
            elif caminho.startswith("/?") and re.search(r"[?&]token=", caminho):
                st, corpo = 200, self.pagina
            elif caminho == "/api/room/screen" and metodo == "POST":
                st, corpo = (self.tela.pop(0) if self.tela else 200), b"{}"
            elif caminho == "/api/room/screen/configurations":
                st, corpo = 200, json.dumps(self.modos).encode()
            else:
                st, corpo = 200, json.dumps({"caminho": caminho, "corpo": resto.decode()}).encode()
            c.sendall(f"HTTP/1.1 {st} OK\r\nContent-Type: text/html\r\nContent-Length: {len(corpo)}\r\nConnection: close\r\n\r\n".encode() + corpo)


class Relogio:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


def supervisor_falso(test, ip="192.168.10.20/24"):
    sup = ServidorFalso()
    test.addCleanup(sup.fechar)
    sup.rotas["/network/info"] = (200, {"result": "ok", "data": {"interfaces": [
        {"interface": "eth1", "primary": False, "ipv4": {"address": ["10.9.9.9/8"]}},
        {"interface": "eth0", "primary": True, "ipv4": {"address": [ip]}}]}})
    return sup


class TestChrome(unittest.TestCase):
    def setUp(self):
        self.d = os.path.join(S.DATA_DIR, "chrome-teste")
        shutil.rmtree(self.d, ignore_errors=True)
        os.makedirs(self.d)
        self.logs = []
        self.neko = NekoFalso()
        self.addCleanup(self.neko.fechar)
        self.sup = supervisor_falso(self)
        self.abertos = []
        self.ligado = True
        self.relogio = Relogio()
        self.perfis = []

    def criar(self, **k):
        def abrir(cmd, env):
            self.abertos.append((cmd, env))
            self.proc = ProcFalso()
            return self.proc
        base = dict(supervisor=self.sup.url, token="tok", ligado=lambda: self.ligado, disponivel=True, abrir=abrir,
                    vaapi=lambda: "/dev/dri/renderD128", agora=self.relogio, neko=self.neko.end,
                    chrome_conf=os.path.join(self.d, "google-chrome.conf"), verificar=0.02,
                    preparar_perfil=lambda p, v: self.perfis.append((p, v)))
        base.update(k)
        c = chrome.Chrome(self.d, lambda *a: self.logs.append(" ".join(str(x) for x in a)), **base)
        self.addCleanup(c.fim.set)
        self.addCleanup(c.parar)
        return c

    def test_1_136_tamanho_da_tela(self):
        """O tamanho da tela virtual: o formato do lugar, o lado maior até 1920, os lados em múltiplos de 8."""
        T = chrome.tamanho_tela
        self.assertEqual(T(696, 846), (696, 840))
        self.assertEqual(T("700.6", 850), (696, 848))
        self.assertEqual(T(3840, 2160), (1920, 1080), "a TV 4K: a metade")
        self.assertEqual(T(1000, 4000), (480, 1920), "em pé e alto: o lado maior até 1920")
        self.assertEqual(T(120, 110), (320, 240), "o mínimo")
        for l, a in ((50, 500), (500, 99), (None, 500), ("x", 500), (float("nan"), 500), (500, 30000), ([1], 2)):
            with self.assertRaisesRegex(ValueError, "O tamanho da tela não vale."):
                T(l, a)

    def test_1_136_perfil_sem_o_restaurar_paginas(self):
        """O Chrome desligado sem avisar não pergunta «Restaurar páginas?»: o perfil diz que ele fechou direito."""
        perfil = os.path.join(self.d, "perfil")
        self.assertFalse(chrome.perfil_limpo(perfil), "sem o perfil: nada")
        os.makedirs(os.path.join(perfil, "Default"))
        arq = os.path.join(perfil, "Default", "Preferences")
        for conteudo in ("{x", "[1]"):
            with open(arq, "w", encoding="utf-8") as f:
                f.write(conteudo)
            self.assertFalse(chrome.perfil_limpo(perfil), conteudo)
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"profile": {"exit_type": "Crashed", "exited_cleanly": False, "name": "Ana"}, "outra": 1}, f)
        self.assertTrue(chrome.perfil_limpo(perfil))
        with open(arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"profile": {"exit_type": "Normal", "exited_cleanly": True, "name": "Ana"}, "outra": 1})
        self.assertFalse(chrome.perfil_limpo(perfil), "já está limpo: não grava de novo")

    def test_1_136_a_tela_no_formato_do_lugar(self):
        """A tela virtual no formato do lugar: o CorrerIA entra no neko como admin e pede o tamanho; o mesmo tamanho não pede
        de novo; o login vencido entra de novo; o neko que recusa o tamanho: o modo pronto de formato mais parecido."""
        c = self.criar()
        self.assertEqual(c.tela(696, 846), {"ok": False}, "desligado: nada")
        self.assertEqual(self.neko.pedidos, [])
        c.proc, c.pronto = ProcFalso(), True
        self.assertEqual(c.tela(696, 846), {"ok": True, "largura": 696, "altura": 840})
        login, tela = self.neko.pedidos[-2:]
        self.assertEqual((login[1], json.loads(login[3])["password"]), ("/api/login", c.senha("admin")), "o admin muda a tela")
        self.assertTrue(json.loads(login[3])["username"].startswith("correria-"))
        self.assertEqual((tela[0], tela[1], tela[2]["authorization"], json.loads(tela[3])),
                         ("POST", "/api/room/screen", "Bearer tok-de-mentira", {"width": 696, "height": 840, "rate": 30}))
        n = len(self.neko.pedidos)
        self.assertEqual(c.tela(699, 847), {"ok": True, "largura": 696, "altura": 840})
        self.assertEqual(len(self.neko.pedidos), n, "o mesmo tamanho: não pede de novo")
        # o login vencido (401): entra de novo e pede de novo
        self.neko.tela = [401]
        self.assertEqual(c.tela(1280, 720), {"ok": True, "largura": 1280, "altura": 720})
        self.assertEqual([p[1] for p in self.neko.pedidos[n:]], ["/api/room/screen", "/api/login", "/api/room/screen"])
        # o neko que não cria o modo: o pronto de formato mais parecido (em pé: o 800 x 1600)
        self.neko.tela = [422]
        n = len(self.neko.pedidos)
        self.assertEqual(c.tela(700, 1300), {"ok": True, "largura": 800, "altura": 1600})
        self.assertEqual([p[1] for p in self.neko.pedidos[n:]], ["/api/room/screen", "/api/room/screen/configurations", "/api/room/screen"])
        self.assertEqual(json.loads(self.neko.pedidos[-1][3]), {"width": 800, "height": 1600, "rate": 30})
        # sem modo nenhum, ou recusando tudo: fica como está, com o motivo no log
        for modos, tela in (([], [422]), ([{"width": "x"}], [422]), ({"a": 1}, [422]), (self.neko.modos, [422, 500])):
            self.neko.modos, self.neko.tela = modos, list(tela)
            self.assertEqual(c.tela(500, 500), {"ok": False})
            c._tela = None
        self.neko.tela = [403]
        self.neko.modos = []
        self.assertEqual(c.tela(600, 600), {"ok": False})
        self.assertIn("Chrome virtual: o neko não mudou a tela: o neko não tem outro tamanho", "\n".join(self.logs))
        # a lista que o neko recusa e o login recusado
        c._tela = None
        self.neko.tela = [422]
        with mock.patch.object(c, "_como_admin", side_effect=[(422, b""), (500, b"")]):
            self.assertEqual(c.tela(640, 640), {"ok": False})
        self.assertIn("o neko respondeu 500", self.logs[-1])
        c._token_admin = ""
        self.neko.login = 500
        self.assertEqual(c.tela(512, 512), {"ok": False})
        self.assertIn("o neko respondeu 500 ao login", self.logs[-1])
        self.neko.login = 200
        with mock.patch.object(c, "_neko", return_value=(200, b'{"token": ""}')):
            self.assertEqual(c.tela(520, 520), {"ok": False})
        self.assertIn("o neko não mandou o token", self.logs[-1])
        # desligou: esquece o tamanho e o login (o neko volta à tela de sempre)
        c._tela, c._token_admin = ((1, 1), (1, 1)), "x"
        c.parar()
        self.assertEqual((c._tela, c._token_admin), (None, ""))

    def test_desligado_nada_liga(self):
        c = self.criar()
        self.ligado = False
        with self.assertRaisesRegex(ValueError, "Configurações › Opções › Tela cheia"):
            c.ligar()
        self.assertEqual(self.abertos, [], "a opção desligada não liga nada")
        self.assertEqual(c.estado(), {"disponivel": True, "ligado": False, "rodando": False, "pronto": False, "ligando": False,
                                      "erro": "", "motivo": "", "minutos": 20})
        self.assertFalse(c.conferir(), "nada rodando, nada a desligar")
        self.assertFalse(c.parar())

    def test_fora_do_amd64(self):
        c = self.criar(disponivel=lambda: False)
        self.assertEqual(c.estado()["motivo"], "O Chrome virtual só existe em computadores Intel/AMD.")
        self.assertFalse(c.estado()["ligado"], "a opção ligada não vale sem o neko")
        with self.assertRaisesRegex(ValueError, "Intel/AMD"):
            c.ligar()
        self.assertEqual(self.abertos, [])
        # sem o disponivel: o neko e o supervisord na imagem (aqui, não há)
        with mock.patch.object(chrome.os.path, "exists", lambda p: p in (chrome.NEKO_BIN, chrome.SUPERVISORD)):
            self.assertTrue(chrome.Chrome(self.d, print).disponivel())
        self.assertFalse(chrome.Chrome(self.d, print).disponivel())

    def test_liga_quando_pede_e_desliga_parado(self):
        c = self.criar()
        e = c.ligar()
        self.assertTrue(e["ligando"])
        self.assertTrue(esperar(lambda: c.estado()["pronto"]), self.logs)
        self.assertEqual(c.ligar()["pronto"], True, "ligado: não liga de novo")
        self.assertEqual(len(self.abertos), 1)
        cmd, env = self.abertos[0]
        self.assertEqual(cmd, [chrome.SUPERVISORD, "-c", chrome.CONF])
        self.assertEqual((env["NEKO_SERVER_BIND"], env["NEKO_WEBRTC_UDPMUX"], env["NEKO_WEBRTC_TCPMUX"], env["NEKO_WEBRTC_NAT1TO1"],
                          env["NEKO_HWENC"], env["CORRERIA_VAAPI"]),
                         (f"127.0.0.1:{self.neko.end[1]}", "52000", "52000", "192.168.10.20", "vaapi", "/dev/dri/renderD128"))
        self.assertEqual(self.perfis, [(os.path.join(self.d, "chrome"), "/dev/dri/renderD128")])
        with open(os.path.join(self.d, "google-chrome.conf"), encoding="utf-8") as f:
            conf = f.read()
        self.assertIn(f"--user-data-dir={os.path.join(self.d, 'chrome')}", conf)
        self.assertIn("[program:openbox]", conf)
        log = "\n".join(self.logs)
        self.assertIn("codificação: Intel (VAAPI, /dev/dri/renderD128)", log)
        self.assertIn("WebRTC na porta 52000 (192.168.10.20)", log)
        for nome in ("admin", "usuario"):
            self.assertNotIn(c.senha(nome), log + json.dumps(c.estado()), "a senha do neko nunca aparece")
        # alguém vendo (um WebSocket aberto): não desliga
        self.relogio.t += 25 * 60
        c.ativos = 1
        self.assertFalse(c.conferir())
        c.tocar()
        c.ativos = 0
        self.relogio.t += 19 * 60
        self.assertFalse(c.conferir(), "19 minutos: ainda não")
        self.relogio.t += 60
        self.assertTrue(esperar(lambda: not c.rodando()), "20 minutos sem ninguém: a vigia desliga")
        self.assertEqual(self.proc.parou, ["terminate"])
        self.assertIn("20 minutos sem ninguém: desligando", "\n".join(self.logs))
        self.assertEqual(c.estado()["pronto"], False)
        # pede de novo: liga de novo
        c.ligar()
        self.assertTrue(esperar(lambda: c.estado()["pronto"]))
        self.assertEqual(len(self.abertos), 2)
        # a opção desligada: a vigia desliga
        self.ligado = False
        self.assertTrue(esperar(lambda: not c.rodando()))
        self.assertIn("a opção foi desligada: desligando", "\n".join(self.logs))

    def test_sem_a_placa_e_sem_o_endereco(self):
        self.sup.rotas["/network/info"] = (500, {})
        c = self.criar(vaapi=lambda: "")
        c.ligar()
        self.assertTrue(esperar(lambda: c.estado()["pronto"]))
        env = self.abertos[0][1]
        self.assertEqual(env["NEKO_HWENC"], "none")
        self.assertNotIn("NEKO_WEBRTC_NAT1TO1", env)
        log = "\n".join(self.logs)
        self.assertIn("codificação: processador", log)
        self.assertIn("(sem o endereço da casa)", log)
        self.assertIn("não consegui o endereço da casa no Supervisor", log)

    def test_o_neko_que_nao_responde(self):
        self.neko.saude = 503
        c = self.criar(dormir=lambda s: setattr(self.relogio, "t", self.relogio.t + s))
        c.ligar()
        self.assertTrue(esperar(lambda: not c.estado()["ligando"]))
        self.assertGreaterEqual(len([p for p in self.neko.pedidos if p[1] == "/health"]), 100, "perguntou por 2 minutos")
        self.assertEqual(c.estado()["erro"], "O Chrome virtual não respondeu.")
        self.assertEqual(self.proc.parou, ["terminate"])
        # o supervisord que não para no terminate: kill
        c2 = self.criar()
        c2.proc = ProcFalso(preso=True)
        self.assertTrue(c2.parar("teste"))
        self.assertEqual(c2.proc, None)

    def test_o_supervisord_que_nao_liga(self):
        def abrir(cmd, env):
            raise OSError("sem o supervisord")
        c = self.criar(abrir=abrir)
        c.ligar()
        self.assertTrue(esperar(lambda: not c.estado()["ligando"]))
        self.assertEqual(c.estado()["erro"], "O Chrome virtual não ligou.")
        self.assertIn("não ligou: sem o supervisord", "\n".join(self.logs))
        # o supervisord que cai logo: não ligou
        c2 = self.criar(abrir=lambda cmd, env: mock.Mock(poll=lambda: 1))
        c2.ligar()
        self.assertTrue(esperar(lambda: not c2.estado()["ligando"]))
        self.assertEqual(c2.estado()["erro"], "O Chrome virtual não ligou.")

    def test_senhas(self):
        c = self.criar()
        a = c.senha("admin")
        self.assertGreaterEqual(len(a), 24)
        self.assertEqual(c.senha("admin"), a, "criada uma vez")
        self.assertNotEqual(c.senha("usuario"), a)
        if os.name != "nt":
            self.assertEqual(os.stat(os.path.join(self.d, "neko-admin")).st_mode & 0o777, 0o600)
        with open(os.path.join(self.d, "neko-admin"), "w") as f:
            f.write("curta")
        self.assertNotEqual(c.senha("admin"), "curta", "a curta demais é trocada")

    def test_vaapi_e_ip(self):
        class R:
            def __init__(self, out):
                self.stdout, self.stderr = out, ""

        def rodar(cmd, **k):
            if cmd[-1].endswith("128"):
                raise OSError("sem acesso")
            return R("VAProfileH264Main            :\tVAEntrypointEncSlice" if cmd[-1].endswith("130") else "VAProfileH264Main : VAEntrypointVLD")
        achar = lambda p: ["/dev/dri/renderD130", "/dev/dri/renderD129", "/dev/dri/renderD128"]  # noqa: E731
        self.assertEqual(chrome.tem_vaapi(rodar, achar), "/dev/dri/renderD130")
        self.assertEqual(chrome.tem_vaapi(rodar, lambda p: ["/dev/dri/renderD129"]), "")
        self.assertTrue(chrome.ip_valido("192.168.10.20"))
        self.assertFalse(chrome.ip_valido("192.168.10.300"))
        self.assertFalse(chrome.ip_valido("casa"))
        self.assertEqual(self.criar().ip_da_casa(), "192.168.10.20")
        self.sup.rotas["/network/info"] = (200, {"data": {"interfaces": [{"primary": True, "ipv4": {"address": ["fe80::1/64"]}}]}})
        self.assertEqual(self.criar().ip_da_casa(), "")

    def test_preparar_o_perfil(self):
        c = chrome.Chrome(self.d, print)
        perfil = os.path.join(self.d, "chrome")
        os.makedirs(perfil)
        open(os.path.join(perfil, "SingletonLock"), "w").close()
        rodou = []
        placa = os.path.join(self.d, "renderD128")  # a placa de mentira: o grupo dela vai para o neko
        open(placa, "w").close()
        with mock.patch.object(chrome.subprocess, "run", lambda cmd, **k: rodou.append((cmd, k.get("env", {}).get("RENDER_GID")))):
            c._perfil(perfil, placa)
            c._perfil(perfil, "")
        self.assertFalse(os.path.exists(os.path.join(perfil, "SingletonLock")), "a trava de outro contêiner sai")
        self.assertEqual(rodou, [(["chown", "-R", "neko:neko", perfil], None), (["/usr/bin/add-render-group.sh"], str(os.stat(placa).st_gid)),
                                 (["chown", "-R", "neko:neko", perfil], None)])


class TestNaTela(unittest.TestCase):
    """O CorrerIA no meio: /chrome/ vai para o neko (com o login), o WebSocket fica aberto; as rotas e a opção."""

    def setUp(self):
        if os.path.exists(S.CONFIG_ARQ):
            os.remove(S.CONFIG_ARQ)
        self.neko = NekoFalso()
        self.addCleanup(self.neko.fechar)
        self.d = os.path.join(S.DATA_DIR, "chrome-tela")
        shutil.rmtree(self.d, ignore_errors=True)
        os.makedirs(self.d)
        self.disp = True
        self.c = chrome.Chrome(self.d, S.log, "http://127.0.0.1:9", "", ligado=lambda: S.ler_config()["chrome_on"],
                               disponivel=lambda: self.disp, neko=self.neko.end, abrir=lambda cmd, env: ProcFalso(),
                               vaapi=lambda: "", chrome_conf=os.path.join(self.d, "g.conf"), preparar_perfil=lambda p, v: None)
        self.addCleanup(self.c.fim.set)
        p = mock.patch.object(S, "CHROME", self.c)
        p.start()
        self.addCleanup(p.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.porta = self.srv.server_address[1]

    def pedir(self, metodo, caminho, corpo=None, cab=None):
        h = http.client.HTTPConnection("127.0.0.1", self.porta, timeout=10)
        h.request(metodo, caminho, body=corpo, headers=cab or {})
        r = h.getresponse()
        out = (r.status, dict(r.getheaders()), r.read())
        h.close()
        return out

    def j(self, metodo, caminho, corpo=None):
        st, _, r = self.pedir(metodo, caminho, json.dumps(corpo).encode() if corpo is not None else None,
                              {"Content-Type": "application/json"})
        return st, json.loads(r)

    def test_desligado_nao_existe(self):
        self.assertEqual(self.pedir("GET", "/chrome/")[0], 404, "a opção desligada: a tela do neko não existe")
        st, e = self.j("GET", "/api/estado")
        self.assertEqual((e["chrome"]["disponivel"], e["chrome"]["ligado"]), (True, False))
        self.assertEqual(self.j("POST", "/api/chrome/ligar", {}),
                         (400, {"erro": "Ligue o Chrome virtual em Mais › Configurações › Opções › Tela cheia."}))
        self.assertFalse(self.j("GET", "/api/chrome")[1]["rodando"])
        self.assertEqual(self.neko.pedidos, [], "nada chegou no neko")
        # fora do amd64: a opção ligada também não existe
        S.salvar_config({"chrome_on": True})
        self.disp = False
        self.assertEqual(self.pedir("GET", "/chrome/")[0], 404)
        e = self.j("GET", "/api/estado")[1]["chrome"]
        self.assertEqual((e["ligado"], e["motivo"]), (False, "O Chrome virtual só existe em computadores Intel/AMD."))
        with self.assertRaisesRegex(ValueError, "Ligado ou desligado"):
            S.salvar_config({"chrome_on": "sim"})

    def test_a_tela_do_neko_pelo_correria(self):
        S.salvar_config({"chrome_on": True})
        self.assertEqual(self.pedir("GET", "/chrome/")[0], 503, "sem o neko rodando: a espera")
        self.assertIn("está abrindo", self.pedir("GET", "/chrome/")[2].decode())
        st, r = self.j("POST", "/api/chrome/ligar", {})
        self.assertEqual(st, 200)
        self.assertTrue(esperar(lambda: self.j("GET", "/api/chrome")[1]["pronto"]))
        st, cab, _ = self.pedir("GET", "/chrome")
        self.assertEqual((st, cab["Location"]), (302, "chrome/"))
        st, cab, _ = self.pedir("GET", "/chrome/")
        self.assertEqual((st, cab["Location"]), (302, "./?token=tok-de-mentira"), "o login no neko")
        login = [p for p in self.neko.pedidos if p[1] == "/api/login"][-1]
        dados = json.loads(login[3])
        self.assertEqual(dados["password"], self.c.senha("usuario"))
        self.assertTrue(dados["username"].startswith("casa-"))
        # 1.136.0: o embed (o neko sem a barra dele) passa pelo login; o resto do endereço não
        st, cab, _ = self.pedir("GET", "/chrome/?embed=1&x=%0d")
        self.assertEqual((st, cab["Location"]), (302, "./?embed=1&token=tok-de-mentira"))
        st, r = self.j("POST", "/api/chrome/tela", {"largura": 696, "altura": 846})
        self.assertEqual((st, r), (200, {"ok": True, "largura": 696, "altura": 840}))
        self.assertEqual(json.loads(self.neko.pedidos[-1][3]), {"width": 696, "height": 840, "rate": 30})
        self.assertEqual(self.j("POST", "/api/chrome/tela", {"largura": "x"}), (400, {"erro": "O tamanho da tela não vale."}))
        st, cab, corpo = self.pedir("GET", "/chrome/?token=tok-de-mentira")
        self.assertEqual((st, corpo), (200, b"<!doctype html><title>neko</title><p>Chrome de mentira</p>"))
        st, _, corpo = self.pedir("POST", "/chrome/api/room/clipboard", b'{"text":"Ana"}', {"Content-Type": "application/json", "Connection": "keep-alive"})
        self.assertEqual(json.loads(corpo), {"caminho": "/api/room/clipboard", "corpo": '{"text":"Ana"}'})
        metodo, caminho, h, _ = self.neko.pedidos[-1]
        self.assertEqual((metodo, h["connection"]), ("POST", "close"))
        # o WebSocket: fica aberto nos dois sentidos e conta quem está vendo
        s = socket.create_connection(("127.0.0.1", self.porta), timeout=10)
        s.sendall(b"GET /chrome/api/ws?token=tok-de-mentira HTTP/1.1\r\nHost: casa\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                  b"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n")
        resp = b""
        while b"\r\n\r\n" not in resp:
            resp += s.recv(4096)
        self.assertTrue(resp.startswith(b"HTTP/1.1 101"), resp)
        self.assertTrue(esperar(lambda: self.c.ativos == 1))
        time.sleep(0.2)
        s.sendall(b"ola do Beto")
        eco = b""
        while len(eco) < 11:
            eco += s.recv(4096)
        self.assertEqual(eco, b"ola do Beto")
        h = self.neko.pedidos[-1][2]
        self.assertEqual((h["upgrade"], h["connection"]), ("websocket", "Upgrade"))
        s.close()
        self.assertTrue(esperar(lambda: self.c.ativos == 0), "fechou: ninguém vendo")
        # 1.155.0 (o dono: "o chrome virtual ocupa CPU… retrair automaticamente… se ngm está mexendo"): antes de fechar, a tela
        # pergunta se um vídeo toca (as abas pelo CDP); sem uso, o api/chrome/parar desliga na hora
        self.assertEqual(self.j("GET", "/api/chrome")[1]["minutos"], 20)
        self.assertNotIn("tocando", self.j("GET", "/api/chrome")[1], "só quando a tela pergunta")
        abas = [{"type": "page", "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/page/a"}, {"type": "page", "webSocketDebuggerUrl": "ws://127.0.0.1:9222/devtools/page/b"}]
        tocando = {"a": False, "b": False}
        def cdp(ws, metodo, params=None, timeout=12):
            self.assertEqual((metodo, params["returnByValue"]), ("Runtime.evaluate", True))
            self.assertIn("!m.paused", params["expression"])
            if ws.endswith("/b") and tocando["b"] is None:
                raise OSError("fechou")
            return {"result": {"type": "boolean", "value": tocando[ws[-1]]}}
        with mock.patch.object(self.c, "abas", return_value=abas), mock.patch.object(chrome, "_cdp_comando", cdp):
            self.assertFalse(self.j("GET", "/api/chrome?tocando=1")[1]["tocando"])
            tocando["b"] = True
            self.assertTrue(self.j("GET", "/api/chrome?tocando=1")[1]["tocando"], "um vídeo numa aba qualquer conta como uso")
            tocando["b"] = None
            self.assertFalse(self.j("GET", "/api/chrome?tocando=1")[1]["tocando"], "a aba que não responde: não toca")
        with mock.patch.object(self.c, "abas", side_effect=ValueError("O Chrome virtual ainda não está pronto.")):
            self.assertFalse(self.c.tocando())
        logs = []
        with mock.patch.object(self.c, "log", lambda *a: logs.append(" ".join(map(str, a)))):
            st, r = self.j("POST", "/api/chrome/parar", {})
        self.assertEqual((st, r["rodando"], r["pronto"]), (200, False, False))
        self.assertIn("Chrome virtual: 20 minutos sem uso na tela: desligando", logs)
        self.j("POST", "/api/chrome/ligar", {})
        self.assertTrue(esperar(lambda: self.j("GET", "/api/chrome")[1]["pronto"]), "de novo, liga de novo")
        # desligar a opção desliga o Chrome virtual na hora
        S.salvar_config({"chrome_on": False})
        self.assertFalse(self.c.rodando())
        self.assertEqual(self.pedir("GET", "/chrome/")[0], 404)

    def test_o_neko_que_recusa(self):
        S.salvar_config({"chrome_on": True})
        self.c.proc = ProcFalso()
        self.neko.login = 500
        logs = []
        self.c.log = lambda *a: logs.append(" ".join(str(x) for x in a))
        self.assertEqual(self.pedir("GET", "/chrome/")[0], 503, "o login recusado: a espera (a página tenta de novo)")
        self.assertIn("o neko ainda não aceitou o login: o neko respondeu 500", "\n".join(logs))
        self.neko.fechar()
        self.c.neko = ("127.0.0.1", 9)
        self.assertEqual(self.pedir("GET", "/chrome/assets/x.js")[0], 503, "sem o neko: a espera")

    def test_youtube_e_o_chrome(self):
        """O /api/youtube diz o Chrome virtual; o embutido continua igual (as rotas do NavegIA saíram)."""
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "versao": "1.190.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        S.salvar_config({"cheia": True, "youtube_on": True, "chrome_on": True})
        st, r = self.j("GET", "/api/youtube")
        self.assertEqual((st, r["chrome"]["ligado"], "navegia" in r), (200, True, False))
        self.assertEqual(self.j("GET", "/api/navegia")[0], 404)
        self.assertEqual(self.j("POST", "/api/navegia/ligar", {})[0], 404)


class TestOEnderecoDaTela(unittest.TestCase):
    """O endereço da tela no navegador, que o ingress manda a cada pedido e vai para o chrome.json."""

    def test_o_cabecalho_novo_do_home_assistant(self):
        """1.169.0: o X-Forwarded-Prefix (só ele no Home Assistant 2027.12) vale quando o X-Ingress-Path não vem."""
        ana, outro = "/api/hassio_ingress/CasaDaAna_123", "/api/hassio_ingress/OutroToken_456"
        arq = os.path.join(pasta_temp(), "tela.txt")
        with mock.patch.object(S, "TELA_ARQ", arq), mock.patch.object(S, "_TELA_SELF", ""), mock.patch.object(S, "publicar_chrome") as pub:
            S.notar_tela({"X-Forwarded-Prefix": ana + "/"})
            self.assertEqual(S.tela_correria(), ana)
            with open(arq, encoding="utf-8") as f:
                self.assertEqual(f.read(), ana)
            S.notar_tela({"X-Ingress-Path": ana, "X-Forwarded-Prefix": outro})
            S.notar_tela({"X-Forwarded-Prefix": "/outro/lugar"})
            S.notar_tela(None)
            self.assertEqual((S.tela_correria(), pub.call_count), (ana, 1), "com os dois, o de sempre; o resto não vale")


class TestImagem(unittest.TestCase):
    """Sem o Docker aqui: o que dá para conferir da imagem, lendo."""

    def test_dockerfile_amd64(self):
        d = ler("correria", "Dockerfile.amd64")
        self.assertRegex(d, r"\nFROM ghcr\.io/m1k1o/neko/intel-google-chrome:3\.2\.0\n")
        self.assertEqual(len(re.findall(r"^FROM ", d, re.M)), 1, "o Python do próprio Debian da imagem (o trixie: o 3.13)")
        self.assertIn("apt-get install -y --no-install-recommends python3 tzdata ca-certificates", d)
        self.assertIn("assert sys.version_info >= (3, 12)", d)
        # 1.125.3: com o HEALTHCHECK NONE, o Supervisor deixava o app em «The app is starting» para sempre
        self.assertNotRegex(d, r"(?m)^HEALTHCHECK NONE")
        self.assertIn("HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3", d)
        self.assertIn("CMD python3 -c \"import socket; socket.create_connection(('127.0.0.1', 8099), 4).close()\"", d,
                      "o teste pergunta ao CorrerIA, na porta da tela (não ao neko, na 8080)")
        self.assertNotIn("HEALTHCHECK", ler("correria", "Dockerfile"), "nos outros computadores, sem teste: «started» na hora")
        self.assertIn("rm -f /etc/neko/supervisord/supervisord.rendergroup.conf", d)
        # 1.169.0: o Chrome da imagem do neko é o do dia em que ela saiu; o número da versão de hoje, no ADD, refaz a camada que o põe em dia
        em_dia = d.index("ADD https://googlechromelabs.github.io/chrome-for-testing/LATEST_RELEASE_STABLE ")
        self.assertLess(em_dia, d.index("apt-get install -y --no-install-recommends --only-upgrade google-chrome-stable"))
        self.assertLess(em_dia, d.index("COPY app/ /app/"), "antes do app: com o mesmo Chrome, a camada não baixa de novo")
        self.assertIn("COPY chrome/ /etc/correria/chrome/", d)
        self.assertIn("COPY chrome/policies.json /etc/opt/chrome/policies/managed/policies.json", d)
        self.assertIn("COPY config.yaml /app/config.yaml", d)
        self.assertTrue(d.rstrip().endswith('CMD ["python3", "/app/server.py"]'), "o CorrerIA é o processo principal, não o neko")
        self.assertIn("FROM python:3.12-alpine", ler("correria", "Dockerfile"), "nos outros computadores, como antes")
        for n in ("supervisord.conf", "neko.sh", "policies.json"):
            self.assertTrue(os.path.exists(os.path.join(RAIZ, "correria", "chrome", n)), n)
        conf = ler("correria", "chrome", "supervisord.conf")
        self.assertIn("command=/etc/correria/chrome/neko.sh", conf)
        self.assertIn("files=/etc/neko/supervisord/*.conf", conf)
        self.assertIn("exec /usr/bin/neko serve --server.static /var/www", ler("correria", "chrome", "neko.sh"))
        pol = json.loads(ler("correria", "chrome", "policies.json"))
        self.assertFalse(pol["PasswordManagerEnabled"])
        self.assertFalse(os.path.exists(os.path.join(RAIZ, "navegia")), "o NavegIA saiu do repositório")

    def test_como_o_supervisor_escolhe_a_imagem(self):
        """1.125.2 (o dono: «The update could not be started: Error updating CorrerIA: An unknown error occurred while trying to
        build the image»): o Supervisor (supervisor/apps/build.py) recusa um build.yaml com uma imagem sem o «dono/»
        (RE_DOCKER_IMAGE_BUILD), passa a base dele (ghcr.io/home-assistant/base, o Alpine) no BUILD_FROM e o apt-get do
        Dockerfile.amd64 não existe lá. Sem o build.yaml ele não passa o BUILD_FROM: vale o FROM escrito em cada Dockerfile,
        o Dockerfile.<arq> antes do Dockerfile."""
        for n in ("build.yaml", "build.yml", "build.json"):
            self.assertFalse(os.path.exists(os.path.join(RAIZ, "correria", n)), f"sem o {n}: o Supervisor o chama de obsoleto")
        esperado = {"amd64": "ghcr.io/m1k1o/neko/intel-google-chrome:3.2.0", "aarch64": "python:3.12-alpine"}
        arqs = re.findall(r"^  - (\w+)$", ler("correria", "config.yaml").split("\narch:", 1)[1], re.M)
        self.assertEqual(sorted(arqs), sorted(esperado), "as arquiteturas do config.yaml")
        for arq in arqs:
            nome = f"Dockerfile.{arq}" if os.path.exists(os.path.join(RAIZ, "correria", f"Dockerfile.{arq}")) else "Dockerfile"
            froms = re.findall(r"^FROM\s+(\S+)", ler("correria", nome), re.M)
            self.assertEqual(froms, [esperado[arq]], f"{arq}: {nome} com a imagem escrita, sem variável")
            codigo = "\n".join(x for x in ler("correria", nome).splitlines() if not x.lstrip().startswith("#"))
            self.assertNotIn("BUILD_FROM", codigo, f"{arq}: {nome} sem o BUILD_FROM")

    def test_o_github_monta_as_imagens(self):
        """1.123.0: o GitHub monta as duas imagens e roda o Python da do amd64 (aqui não há o Docker)."""
        w = ler(".github", "workflows", "testes.yml")
        self.assertIn("docker build -f correria/Dockerfile.amd64 -t correria-amd64 correria", w)
        self.assertIn('docker run --rm correria-amd64 python3 -c "import sys, ssl, sqlite3, zoneinfo;', w)
        self.assertIn("docker build -t correria-python correria", w)

    def test_config_yaml(self):
        c = ler("correria", "config.yaml")
        self.assertNotIn("hassio_role", c, "sem o NavegIA, o papel padrão basta (o /network/info e o /addons/<app>/info)")
        self.assertRegex(c, r"\nvideo: true\n")
        self.assertIn("  52000/udp: 52000\n  52000/tcp: 52000\n", c)
        self.assertEqual(re.findall(r"^  52000/(udp|tcp): O vídeo do Chrome virtual", c, re.M), ["udp", "tcp"])
        self.assertIn('  - "**/chrome/**/Cache/**"', c)
        self.assertEqual(str(chrome.PORTA_WEBRTC), "52000")
