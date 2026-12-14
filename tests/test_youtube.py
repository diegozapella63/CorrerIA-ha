"""1.120.0: o YouTube da Tela cheia (youtube.py) e o Chrome virtual (navegia.py, o app NavegIA ligado pelo Supervisor),
com a API do YouTube, o oEmbed e o Supervisor de mentira; e as rotas, a CSP, a opção e o youtube_tocar no server.py.
Vídeos e títulos inventados."""
import json
import os
import shutil
import threading
import time
import unittest
import urllib.parse
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor, ServidorFalso
from tests.test_servidor import pedir, esperar
S = importar_servidor()
import ferramentas  # noqa: E402
import navegia  # noqa: E402
import youtube as Y  # noqa: E402

CHAVE = "AIzaChaveDeTeste_" + "x" * 22
V1, V2 = "AbCdEfGhI_1", "ZyXwVuTsR-2"


def youtube_falso(chave=CHAVE, itens=None):
    """A API do YouTube (search e videos) e o oEmbed: a chave certa responde; o vídeo V2 não deixa tocar fora do YouTube."""
    itens = itens if itens is not None else [
        {"id": {"videoId": V1}, "snippet": {"title": "Pão caseiro &amp; fácil", "channelTitle": "Cozinha da Ana",
                                            "thumbnails": {"medium": {"url": f"https://i.ytimg.com/vi/{V1}/mqdefault.jpg"}}}},
        {"id": {"videoId": V2}, "snippet": {"title": "Pão de fermentação natural", "channelTitle": "Padaria do Beto",
                                            "thumbnails": {"medium": {"url": "https://outro.site/capa.jpg"}}}},
        {"id": {"playlistId": "PLxxxxxxxxxx"}, "snippet": {"title": "uma lista"}}]

    def api(h, c):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query)
        k = (q.get("key") or [""])[0]
        if k == "cota":
            return 403, {"error": {"errors": [{"reason": "quotaExceeded"}]}}
        if k == "desligada" + "x" * 20:
            return 403, {"error": {"errors": [{"reason": "accessNotConfigured"}]}}
        if k == "quebrada" + "x" * 20:
            return 500, b"erro"
        if k != chave:
            return 400, {"error": {"errors": [{"reason": "keyInvalid"}]}}
        if h.path.startswith("/search"):
            return 200, {"items": itens}
        return 200, {"items": [{"id": Y.TESTE_ID}]}

    def oembed(h, c):
        u = (urllib.parse.parse_qs(urllib.parse.urlparse(h.path).query).get("url") or [""])[0]
        if V2 in u:
            return 401, b"Unauthorized"
        if "naoexiste" in u or "Q0000000000" in u:
            return 404, b"Not Found"
        return 200, {"title": "Vídeo de teste da Ana", "author_name": "Canal da Ana"}
    return ServidorFalso({"/search": api, "/videos": api, "/oembed": oembed})


class TestLink(unittest.TestCase):
    def test_links(self):
        casos = {
            V1: (V1, "", 0),
            f"https://www.youtube.com/watch?v={V1}": (V1, "", 0),
            f"youtube.com/watch?v={V1}&list=PL1234567890ab&t=1m30s": (V1, "PL1234567890ab", 90),
            f"https://youtu.be/{V1}?t=75": (V1, "", 75),
            f"https://m.youtube.com/shorts/{V1}": (V1, "", 0),
            f"https://www.youtube.com/embed/{V1}?start=12": (V1, "", 12),
            f"https://www.youtube.com/live/{V1}": (V1, "", 0),
            f"https://music.youtube.com/watch?v={V1}&t=1h2m3s": (V1, "", 3723),
            "https://www.youtube.com/playlist?list=PL1234567890ab": ("", "PL1234567890ab", 0),
            "https://www.youtube.com/embed/videoseries?list=PL1234567890ab": ("", "PL1234567890ab", 0),
            f"https://youtu.be/{V1}?t=xyz": (V1, "", 0),
        }
        for link, (vid, lista, ini) in casos.items():
            v = Y.ler_link(link)
            self.assertEqual((v["id"], v["lista"], v["inicio"]), (vid, lista, ini), link)
        for ruim in ("", "receita de pão", "https://vimeo.com/123", "https://www.youtube.com/watch?v=curto", "https://www.youtube.com/@canal",
                     "https://www.youtube.com/watch", "http://[::1", "https://www.youtube.com/playlist?list=x"):
            self.assertIsNone(Y.ler_link(ruim), ruim)
        self.assertEqual(Y.endereco({"id": V1, "lista": "PL1234567890ab"}), f"https://www.youtube.com/watch?v={V1}&list=PL1234567890ab")
        self.assertEqual(Y.endereco({"id": "", "lista": "PL1234567890ab"}), "https://www.youtube.com/playlist?list=PL1234567890ab")


class TestApi(unittest.TestCase):
    def setUp(self):
        self.yt = youtube_falso()
        self.addCleanup(self.yt.fechar)
        for k, v in (("API", self.yt.url), ("OEMBED", self.yt.url + "/oembed")):
            p = mock.patch.object(Y, k, v)
            p.start()
            self.addCleanup(p.stop)

    def test_buscar(self):
        r = Y.buscar(CHAVE, "  pão   caseiro ")
        self.assertEqual([(x["id"], x["titulo"], x["canal"]) for x in r], [(V1, "Pão caseiro & fácil", "Cozinha da Ana"), (V2, "Pão de fermentação natural", "Padaria do Beto")],
                         "só os vídeos, com o texto limpo")
        self.assertEqual(r[1]["imagem"], f"https://i.ytimg.com/vi/{V2}/mqdefault.jpg", "a capa só do i.ytimg.com (a CSP)")
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.yt.pedidos[-1][1]).query)
        self.assertEqual((q["q"], q["type"], q["regionCode"]), (["pão caseiro"], ["video"], ["BR"]))
        self.assertEqual(Y.buscar(CHAVE, "   "), [])
        with self.assertRaisesRegex(Y.ErroYouTube, "Integrações › YouTube"):
            Y.buscar("", "pão")
        for chave, motivo in (("errada" + "x" * 20, "não vale"), ("cota", "cota do dia"), ("desligada" + "x" * 20, "não está ativada"),
                              ("quebrada" + "x" * 20, "erro 500")):
            with self.assertRaisesRegex(Y.ErroYouTube, motivo):
                Y.buscar(chave, "pão")
        with mock.patch.object(Y, "API", "http://127.0.0.1:9"), self.assertRaisesRegex(Y.ErroYouTube, "não respondeu"):
            Y.buscar(CHAVE, "pão")

    def test_testar_chave(self):
        self.assertEqual(Y.testar_chave(f"  {CHAVE} "), CHAVE)
        self.assertIn(f"id={Y.TESTE_ID}", self.yt.pedidos[-1][1], "o videos.list (1 da cota), não a busca (100)")
        for ruim, motivo in (("curta", "incompleta"), ("errada" + "x" * 20, "não vale")):
            with self.assertRaisesRegex(ValueError, motivo):
                Y.testar_chave(ruim)
        with mock.patch.object(Y, "API", "http://127.0.0.1:9"), self.assertRaisesRegex(ValueError, "não respondeu"):
            Y.testar_chave(CHAVE)

    def test_titulo_pelo_oembed(self):
        self.assertEqual(Y.titulo({"id": V1, "lista": ""}), {"titulo": "Vídeo de teste da Ana", "canal": "Canal da Ana", "embutivel": True})
        self.assertFalse(Y.titulo({"id": V2, "lista": ""})["embutivel"], "401: não deixa tocar fora do YouTube")
        self.assertTrue(Y.titulo({"id": "Q0000000000", "lista": ""})["embutivel"], "404: deixa o player dizer")
        with mock.patch.object(Y, "OEMBED", "http://127.0.0.1:9"):
            self.assertEqual(Y.titulo({"id": V1, "lista": ""}), {"titulo": "", "canal": "", "embutivel": True})

    def test_recentes_abrir_e_a_ia(self):
        d = os.path.join(S.DATA_DIR, "yt-teste")
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        yt = Y.YouTube(os.path.join(d, "youtube.json"), S.gravar_arquivo, S.log)
        self.assertEqual(yt.recentes(), [])
        v = yt.abrir({"link": f"https://youtu.be/{V1}"}, "2026-12-01T10:00:00")
        self.assertEqual((v["titulo"], v["canal"], v["embutivel"], v["link"]), ("Vídeo de teste da Ana", "Canal da Ana", True, f"https://www.youtube.com/watch?v={V1}"))
        v2 = yt.abrir({"id": V2, "titulo": "Pão <b>natural</b>", "canal": "Padaria"}, "2026-12-01T11:00:00")
        self.assertTrue(v2["embutivel"], "com o título da busca, sem perguntar ao oEmbed")
        yt.abrir({"id": "", "link": "https://www.youtube.com/playlist?list=PL1234567890ab"}, "2026-12-01T12:00:00")
        yt.abrir({"id": V1, "lista": "PL1234567890ab", "titulo": "Com a lista"}, "2026-12-01T12:30:00")
        yt.abrir({"link": f"https://youtu.be/{V1}"}, "2026-12-01T13:00:00")
        self.assertEqual([(x["id"], x["lista"]) for x in yt.recentes()], [(V1, ""), (V1, "PL1234567890ab"), ("", "PL1234567890ab"), (V2, "")],
                         "o último no alto, sem repetir")
        self.assertEqual(yt.recentes()[2]["titulo"], "Vídeo de teste da Ana")
        if os.name != "nt":
            self.assertEqual(os.stat(os.path.join(d, "youtube.json")).st_mode & 0o777, 0o600)
        self.assertEqual(len(yt.esquecer(V2)), 3)
        for i in range(25):
            yt.lembrar({"id": f"Q{i:010d}", "lista": ""}, "2026-12-02T10:00:00")
        self.assertEqual(len(yt.recentes()), Y.MAX_RECENTES)
        with open(yt.arquivo, "w") as f:
            f.write("[1, 2]")
        self.assertEqual(yt.recentes(), [], "o arquivo estragado não derruba")
        with open(yt.arquivo, "w") as f:
            json.dump({"recentes": [{"id": "curto"}, "x", {"id": V1, "titulo": "Ok"}]}, f)
        self.assertEqual([x["id"] for x in yt.recentes()], [V1])
        with self.assertRaisesRegex(ValueError, "não é de um vídeo"):
            yt.abrir({"link": "https://vimeo.com/1"}, "2026-12-01T10:00:00")
        # o youtube_tocar: o link, a busca (o primeiro), nada (só abre) e os erros; o pedido vale 2 minutos
        self.assertEqual(yt.pedido_de(), {"n": 0, "abrir": False, "video": None})
        texto = yt.usar({"busca": "pão caseiro"}, CHAVE, "2026-12-03T10:00:00")
        self.assertEqual(texto, "Abri «Pão caseiro & fácil», de Cozinha da Ana no YouTube da Tela cheia.", "a Tela cheia acabou de perguntar")
        p = yt.pedido_de()
        self.assertEqual((p["n"], p["abrir"], p["video"]["id"]), (1, True, V1))
        self.assertEqual(yt.pedido_de(time.time() + Y.PEDIDO_VALE + 1)["video"], None, "depois de 2 minutos, não abre mais")
        yt.tela_em = 0
        self.assertIn("A Tela cheia não está aberta agora", yt.usar({"link": f"https://youtu.be/{V2}"}, "", "2026-12-03T10:00:00"))
        self.assertEqual(yt.pedido["video"]["embutivel"], False)
        self.assertIn("A Tela cheia não está aberta agora", yt.usar({}, "", "2026-12-03T10:00:00"))
        yt.pedido_de()
        self.assertEqual(yt.usar(None, "", "2026-12-03T10:00:00"), "Abri o YouTube na Tela cheia.")
        self.assertEqual(yt.pedido_de()["video"], None, "só abre a escolha")
        for args, chave, motivo in (({"link": "https://vimeo.com/1"}, CHAVE, "não é de um vídeo"), ({"busca": "pão"}, "", "chave do YouTube"),
                                    ({"busca": "nada"}, CHAVE, "Não achei nada")):
            if motivo == "Não achei nada":
                self.yt.rotas["/search"] = lambda h, c: (200, {"items": []})
            with self.assertRaisesRegex(Y.ErroYouTube, motivo):
                yt.usar(args, chave, "2026-12-03T10:00:00")


class TestNavegIA(unittest.TestCase):
    def supervisor(self, estado="stopped", instalado=True, start=None, meu="a1b2c3d4_correria"):
        self.sup = ServidorFalso()
        self.addCleanup(self.sup.fechar)
        self.sup.rotas["/addons/self/info"] = (200, {"result": "ok", "data": {"slug": meu}})
        info = {"version": "0.1.0", "state": estado, "ingress_url": "/api/hassio_ingress/NaVeG123abc/"}
        self.sup.rotas["/addons/a1b2c3d4_navegia/info"] = (200, {"result": "ok", "data": info}) if instalado else (400, {"result": "error", "message": "App is not installed"})

        def ligar(h, c):
            info["state"] = "started"
            return start or (200, {"result": "ok", "data": {}})
        self.sup.rotas["/addons/a1b2c3d4_navegia/start"] = ligar
        return info

    def test_slug_estado_e_ligar(self):
        self.supervisor()
        n = navegia.NavegIA(self.sup.url, "tok", S.log)
        self.assertEqual(n.slug(), "a1b2c3d4_navegia", "o mesmo começo do CorrerIA (o mesmo repositório)")
        e = n.estado()
        self.assertEqual((e["instalado"], e["estado"], e["tela"]), (True, "stopped", "/api/hassio_ingress/NaVeG123abc/"))
        self.assertEqual(self.sup.pedidos[-1][2]["Authorization"], "Bearer tok")
        antes = len(self.sup.pedidos)
        n.estado()
        self.assertEqual(len(self.sup.pedidos), antes, "guardado uns segundos")
        r = n.ligar()
        self.assertTrue(r["ligando"])
        self.assertTrue(esperar(lambda: not n.ligando))
        self.assertTrue(any(m == "POST" and p.endswith("/start") for m, p, *_ in self.sup.pedidos))
        self.assertEqual(n.estado()["estado"], "started")
        self.assertEqual(n.ligar()["estado"], "started", "já ligado: nada")

    def test_nao_instalado_e_erros(self):
        self.supervisor(instalado=False)
        n = navegia.NavegIA(self.sup.url, "tok", S.log)
        self.assertFalse(n.estado()["instalado"])
        with self.assertRaisesRegex(ValueError, "não está instalado"):
            n.ligar()
        self.assertEqual(navegia.NavegIA(self.sup.url, None, S.log).estado()["instalado"], False, "fora do Home Assistant")
        self.assertEqual(navegia.NavegIA("http://127.0.0.1:9", "tok", S.log).slug(), "", "o Supervisor fora do ar")
        self.assertFalse(navegia.NavegIA("http://127.0.0.1:9", "tok", S.log, slug="a1b2c3d4_navegia").estado()["instalado"])
        self.supervisor(meu="outro")
        self.assertEqual(navegia.NavegIA(self.sup.url, "tok", S.log).slug(), "")
        self.supervisor()
        self.sup.rotas["/addons/a1b2c3d4_navegia/info"] = (500, {"result": "error"})
        self.assertFalse(navegia.NavegIA(self.sup.url, "tok", S.log).estado()["instalado"])

    def test_ligar_sem_permissao(self):
        for status, motivo in ((403, "não deixou"), (500, "erro 500")):
            self.supervisor(start=(status, {"result": "error"}))
            n = navegia.NavegIA(self.sup.url, "tok", S.log)
            n.ligar()
            self.assertTrue(esperar(lambda: not n.ligando))
            self.assertIn(motivo, n.estado(forcar=True)["erro"])
        n = navegia.NavegIA(self.sup.url, "tok", S.log)
        self.sup.rotas["/addons/a1b2c3d4_navegia/info"] = (200, {"data": {"version": "0.1.0", "state": "stopped", "ingress_url": "/x"}})
        with mock.patch.object(n, "_pedir", side_effect=[{"slug": "a1b2c3d4_correria"}, {"version": "0.1.0", "state": "stopped", "ingress_url": "/x"}, OSError("caiu")]):
            n.ligar()
            self.assertTrue(esperar(lambda: not n.ligando))
        self.assertEqual(n.erro, "Não consegui ligar o NavegIA.")
        self.assertEqual(n._cache, (0.0, None))


class TestServidor(unittest.TestCase):
    def setUp(self):
        for arq in (S.CONFIG_ARQ, S.YT.arquivo):
            if os.path.exists(arq):
                os.remove(arq)
        shutil.rmtree(S.SHARE_DIR, ignore_errors=True)
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"))
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "versao": "1.190.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.yt = youtube_falso()
        self.addCleanup(self.yt.fechar)
        for alvo, k, v in ((Y, "API", self.yt.url), (Y, "OEMBED", self.yt.url + "/oembed")):
            p = mock.patch.object(alvo, k, v)
            p.start()
            self.addCleanup(p.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        S.YT.pedido = {"n": 0, "video": None, "em": 0.0}

    def get(self, rota):
        st, corpo = pedir(self.url + rota)
        return st, json.loads(corpo)

    def post(self, rota, corpo):
        st, r = pedir(self.url + rota, "POST", corpo)
        return st, json.loads(r)

    def test_desligado_de_inicio(self):
        S.gravar_config({"cheia": True})
        e = S.estado()
        self.assertEqual(e["youtube"], {"ligado": False, "chave": ""})
        self.assertFalse(S.youtube_ligado())
        st, r = self.get("/api/youtube")
        self.assertEqual((st, r["erro"]), (400, "O YouTube da Tela cheia está desligado."))
        self.assertEqual(self.post("/api/youtube/abrir", {"link": V1})[0], 400)
        self.assertNotIn("youtube_tocar", [f["id"] for f in S.FERR.todas()], "opção desligada some de tudo")
        S.salvar_config({"youtube_on": True})
        self.assertTrue(S.youtube_ligado())
        S.salvar_config({"cheia": False})
        self.assertFalse(S.youtube_ligado(), "sem a Tela cheia, não há onde tocar")
        S.salvar_config({"cheia": True})
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "versao": "1.96.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.assertFalse(S.youtube_ligado(), "a CronologIA sem os botões no alto do painel")
        with self.assertRaisesRegex(ValueError, "Ligado ou desligado"):
            S.salvar_config({"youtube_on": "sim"})

    def test_rotas_e_a_chave(self):
        S.gravar_config({"cheia": True, "youtube_on": True})
        st, r = self.get("/api/youtube")
        self.assertEqual((st, r["recentes"], r["chave"], r["navegia"]["instalado"]), (200, [], False, False))
        st, r = self.get("/api/youtube/buscar?q=p%C3%A3o")
        self.assertEqual(st, 400)
        self.assertIn("Integrações › YouTube", r["erro"])
        # a chave: confere com o YouTube e só o fim volta
        st, r = self.post("/api/youtube/chave", {"chave": "errada" + "x" * 20})
        self.assertEqual((st, r["erro"]), (400, "A chave do YouTube não vale. Confira em Configurações › Integrações › YouTube."))
        st, e = self.post("/api/youtube/chave", {"chave": CHAVE})
        self.assertEqual((st, e["youtube"]["chave"]), (200, "••••" + CHAVE[-4:]))
        st, corpo = pedir(self.url + "/api/estado")
        self.assertNotIn(CHAVE, corpo.decode(), "a chave nunca volta para a tela")
        self.assertEqual(S.ler_config()["youtube_chave"], CHAVE)
        with self.assertRaisesRegex(ValueError, "incompleta"):
            S.salvar_config({"youtube_chave": "curta"})
        st, r = self.get("/api/youtube/buscar?q=p%C3%A3o")
        self.assertEqual([x["id"] for x in r["resultados"]], [V1, V2])
        st, r = self.post("/api/youtube/abrir", {"link": f"https://youtu.be/{V2}"})
        self.assertEqual((st, r["video"]["embutivel"], r["video"]["link"]), (200, False, f"https://www.youtube.com/watch?v={V2}"))
        st, r = self.post("/api/youtube/abrir", {"id": V1, "titulo": "Pão caseiro", "canal": "Cozinha da Ana"})
        self.assertEqual([x["id"] for x in r["recentes"]], [V1, V2])
        st, r = self.post("/api/youtube/esquecer", {"id": V2})
        self.assertEqual([x["id"] for x in r["recentes"]], [V1])
        self.assertEqual(self.post("/api/youtube/abrir", {"link": "pão"})[1]["erro"], "Esse link não é de um vídeo do YouTube.")
        self.assertEqual(self.post("/api/youtube/nada", {})[0], 400)
        self.assertEqual(self.get("/api/youtube/nada")[0], 400)
        self.assertEqual(self.get("/api/youtube/pedido")[1], {"n": 0, "abrir": False, "video": None})
        self.assertFalse(self.get("/api/navegia")[1]["instalado"])
        self.assertEqual(self.post("/api/navegia/ligar", {})[1]["erro"], "O NavegIA não está instalado.")
        st, e = self.post("/api/youtube/chave", {"chave": ""})
        self.assertEqual((e["youtube"]["chave"], S.ler_config()["youtube_chave"]), ("", ""), "vazio apaga")
        self.assertIn("youtube.json", S.copias.ARQUIVOS, "os Recentes vão no backup")

    def test_csp_deixa_o_player(self):
        import urllib.request
        with urllib.request.urlopen(self.url + "/") as r:
            csp = r.headers["Content-Security-Policy"]
        self.assertIn("frame-src 'self' https://www.youtube.com", csp)
        self.assertIn("img-src 'self' blob: data: https://i.ytimg.com", csp)
        self.assertIn("default-src 'self'", csp)

    def test_a_ferramenta_e_as_opcoes(self):
        S.gravar_config({"cheia": True, "youtube_on": True, "youtube_chave": CHAVE})
        f = S.FERR.achar("youtube_tocar")
        self.assertEqual((f["app"]["nome"], f["grava"]), ("YouTube", False))
        self.assertIn("youtube_tocar", S.FERR.instrucoes())
        self.assertTrue(S.FERR.tem())
        S.YT.tela_em = time.time()
        texto, erro = S.FERR.usar(f, {"busca": "receita de pão"}, {"id": "person.ana", "nome": "Ana"}, "CorrerIA")
        self.assertEqual((texto, erro), ("Abri «Pão caseiro & fácil», de Cozinha da Ana no YouTube da Tela cheia.", False))
        st, p = self.get("/api/youtube/pedido")
        self.assertEqual((p["n"], p["video"]["id"]), (1, V1))
        texto, erro = S.FERR.usar(f, {"link": "https://vimeo.com/1"}, None, "CorrerIA")
        self.assertEqual((texto, erro), ("Esse link não é de um vídeo do YouTube.", True))
        with mock.patch.object(S, "youtube_ligado", return_value=False):
            self.assertEqual(S.FERR.usar(f, {"busca": "x"}, None, "CorrerIA"), ("O YouTube da Tela cheia está desligado no CorrerIA.", True))
        self.assertTrue(json.loads(S.texto_opcoes())["youtube"])
        self.assertEqual(S.mudar_opcoes({"youtube": False}), "Opções mudadas: o YouTube da Tela cheia desligado.")
        self.assertFalse(S.ler_config()["youtube_on"])
        self.assertIn("youtube", S.MUDAR_OPCOES_F["entrada"]["properties"])

    def test_navegia_pelo_servidor(self):
        S.gravar_config({"cheia": True, "youtube_on": True})
        sup = ServidorFalso()
        self.addCleanup(sup.fechar)
        info = {"version": "0.1.0", "state": "stopped", "ingress_url": "/api/hassio_ingress/NaVeG123abc/"}
        sup.rotas["/addons/a1b2c3d4_navegia/info"] = (200, {"data": info})
        sup.rotas["/addons/a1b2c3d4_navegia/start"] = lambda h, c: (info.update(state="started"), (200, {"data": {}}))[1]
        with mock.patch.object(S, "NAVEG", navegia.NavegIA(sup.url, "tok", S.log, slug="a1b2c3d4_navegia")):
            self.assertTrue(self.get("/api/youtube")[1]["navegia"]["instalado"])
            st, r = self.post("/api/navegia/ligar", {})
            self.assertEqual((st, r["ligando"]), (200, True))
            self.assertTrue(esperar(lambda: self.get("/api/navegia")[1]["estado"] == "started"))


class TestFerramentasSemServidor(unittest.TestCase):
    def test_sem_youtube(self):
        fr = ferramentas.Ferramentas(lambda: S.APPS, S.log)
        self.assertIsNone(fr.youtube)
        self.assertNotIn("youtube_tocar", [f["id"] for f in fr.todas()])


if __name__ == "__main__":
    unittest.main()
