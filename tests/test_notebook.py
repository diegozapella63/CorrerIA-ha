"""CorrerIA 1.123.0 (o dono: "Faz a integração Gemini notebook no CorrerIA, sei que ele ainda não lê as coisas de lá, mas
uma hora vai"): o notebook.py contra um Google de mentira (o login OAuth, criar e listar notebooks, mandar texto e arquivo,
o 429, as frases do 403 e do 404, o mesmo conteúdo que não vai duas vezes, o limite de fontes, a pasta de entrada dos apps
no formato do MemorIA 1.106.0 e a conferência dos métodos novos). Nenhum token de verdade: tudo inventado."""
import json
import os
import re
import unittest
import urllib.parse
from datetime import datetime

from tests.base import ServidorFalso, pasta_temp
import notebook as N

CID = "123456789012-abcdefghijklmnopqrstuvwxyz012345.apps.googleusercontent.com"
SEGREDO = "GOCSPX-segredo_de_teste_inventado"
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$")


class GoogleFalso(ServidorFalso):
    """O OAuth (/token), a API (/v1/notebooks…), o envio de arquivo (/upload/v1/…) e a descoberta, de mentira."""

    def __init__(self):
        super().__init__()
        self.notebooks = {"nb1": "Casa"}
        self.fontes = {}       # id -> {nb, nome, tipo, conteudo, estado}
        self.erros = []        # (status, corpo) a devolver antes do próximo pedido da API
        self.metodos = sorted(N.CONHECIDOS)
        self.refresh = "rt-inventado-1"
        dono = self

        class Rotas(dict):
            def get(self, caminho, padrao=None):
                return dono.responder
        self.rotas = Rotas()

    def responder(self, h, corpo):
        caminho, _, busca = h.path.partition("?")
        q = urllib.parse.parse_qs(busca)
        if caminho == "/token":
            f = urllib.parse.parse_qs(corpo.decode() if isinstance(corpo, bytes) else "")
            if f.get("grant_type") == ["authorization_code"]:
                if f.get("code") != ["codigo-bom"]:
                    return 400, {"error": "invalid_grant"}
                return 200, {"access_token": "at-1", "expires_in": 3600, "refresh_token": self.refresh}
            if f.get("refresh_token") == [self.refresh]:
                return 200, {"access_token": "at-2", "expires_in": 3600}
            return 400, {"error": "invalid_grant"}
        if caminho == "/discovery":
            return 200, {"resources": {"notebooks": {"methods": {m.split(".")[-1]: {"id": m} for m in self.metodos if m.count(".") == 1},
                                                     "resources": {"sources": {"methods": {m.split(".")[-1]: {"id": m} for m in self.metodos if m.count(".") == 2}}}}}}
        if not str(h.headers.get("Authorization") or "").startswith("Bearer at-"):
            return 401, {"error": {"message": "sem token"}}
        if self.erros:
            return self.erros.pop(0)
        if caminho == "/v1/notebooks" and h.command == "GET":
            return 200, {"notebooks": [{"name": f"notebooks/{k}", "displayName": v} for k, v in self.notebooks.items()]}
        if caminho == "/v1/notebooks" and h.command == "POST":
            k = f"nb{len(self.notebooks) + 1}"
            self.notebooks[k] = corpo["display_name"]
            return 200, {"name": f"notebooks/{k}", "displayName": corpo["display_name"]}
        m = re.fullmatch(r"/v1/notebooks/(\w+)/sources", caminho)
        if m and h.command == "GET":
            return 200, {"sources": [{"name": f"notebooks/{m[1]}/sources/{k}", "state": f["estado"]} for k, f in self.fontes.items() if f["nb"] == m[1]]}
        if m and h.command == "POST":
            return 200, self._fonte(m[1], corpo["display_name"], corpo["mime_type"], corpo["text_content"]["content"])
        m = re.fullmatch(r"/upload/v1/notebooks/(\w+)/sources:upload", caminho)
        if m:
            assert q.get("uploadType") == ["media"]
            return 200, self._fonte(m[1], q["source.displayName"][0], h.headers.get("Content-Type"), corpo)
        m = re.fullmatch(r"/v1/notebooks/(\w+)/sources/(\w+)", caminho)
        if m:
            f = self.fontes[m[2]]
            st, f["estado"] = f["estado"], ("ACTIVE" if f["estado"] == "PROCESSING" and not f["nome"].startswith("Falha") else
                                            "FAILED" if f["nome"].startswith("Falha") else f["estado"])
            return 200, {"name": f"notebooks/{m[1]}/sources/{m[2]}", "state": st}
        return 404, {"error": {"message": "não achei"}}

    def _fonte(self, nb, nome, tipo, conteudo):
        k = f"s{len(self.fontes) + 1}"
        self.fontes[k] = {"nb": nb, "nome": nome, "tipo": tipo, "conteudo": conteudo, "estado": "PROCESSING"}
        return {"name": f"notebooks/{nb}/sources/{k}", "state": "PROCESSING"}


class Base(unittest.TestCase):
    def setUp(self):
        self.g = GoogleFalso()
        self.addCleanup(self.g.fechar)
        self.dir, self.share = pasta_temp(self), pasta_temp(self)
        self.t = [1_800_000_000.0]
        self.dormidas = []
        self.nb = N.Notebook(os.path.join(self.dir, "notebook.json"), self.share, log=lambda *a: None, agora=lambda: self.t[0],
                             dormir=self.dormidas.append, api=self.g.url + "/v1", upload=self.g.url + "/upload/v1",
                             token=self.g.url + "/token", descoberta=self.g.url + "/discovery")

    def conectar(self, escolher=True):
        self.nb.salvar_cliente(CID, SEGREDO)
        estado = urllib.parse.parse_qs(urllib.parse.urlparse(self.nb.endereco_login()).query)["state"][0]
        self.nb.concluir_login(f"http://127.0.0.1:8765/?state={estado}&code=codigo-bom&scope=x")
        if escolher:
            self.nb.escolher("nb1")

    def pedidos_api(self, metodo, trecho):
        return [p for p in self.g.pedidos if p[0] == metodo and trecho in p[1]]


class TestLogin(Base):
    def test_o_login_e_os_segredos(self):
        with self.assertRaises(N.ErroNotebook):
            self.nb.salvar_cliente("nao-e-um-id", SEGREDO)
        with self.assertRaises(N.ErroNotebook):
            self.nb.salvar_cliente(CID, "curto")
        with self.assertRaises(N.ErroNotebook):
            self.nb.endereco_login()
        self.nb.salvar_cliente(CID, SEGREDO)
        url = self.nb.endereco_login()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertTrue(url.startswith(N.AUTORIZAR))
        self.assertEqual((q["access_type"], q["prompt"], q["redirect_uri"], q["scope"]), (["offline"], ["consent"], [N.RETORNO], [N.ESCOPO]))
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.concluir_login("http://127.0.0.1:8765/?state=outro&code=codigo-bom")
        self.assertIn("login antigo", str(e.exception))
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.concluir_login("http://127.0.0.1:8765/?error=access_denied")
        self.assertIn("não deu a permissão", str(e.exception))
        with self.assertRaises(N.ErroNotebook):
            self.nb.concluir_login("um texto qualquer")
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.concluir_login(f"http://127.0.0.1:8765/?state={q['state'][0]}&code=codigo-ruim")
        self.assertIn("venceu ou foi tirado", str(e.exception))
        self.nb.concluir_login("codigo-bom")  # só o código, como no Mercado Livre do EconomIA
        self.assertEqual(self.nb.ler()["refresh_token"], "rt-inventado-1")
        with self.assertRaises(N.ErroNotebook):
            self.nb.concluir_login(f"http://127.0.0.1:8765/?state={q['state'][0]}&code=codigo-bom")  # o login já foi
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.nb.endereco_login()).query)
        self.nb.concluir_login(f"http://127.0.0.1:8765/?state={q['state'][0]}&code=codigo-bom")
        d = self.nb.ler()
        self.assertEqual(d["refresh_token"], "rt-inventado-1")
        if os.name != "nt":
            self.assertEqual(os.stat(self.nb.arquivo).st_mode & 0o777, 0o600)
        p = self.nb.publico()
        self.assertEqual((p["conectado"], p["cliente"], p["tem_segredo"]), (True, "••••.com", True))
        texto = json.dumps(p)
        for segredo in (SEGREDO, "rt-inventado-1", "at-1", CID):
            self.assertNotIn(segredo, texto, "nenhum segredo volta para a tela")
        # o token de acesso vencido é trocado pelo refresh
        self.t[0] += 4000
        self.assertEqual(self.nb.notebooks(), [{"id": "nb1", "nome": "Casa"}])
        self.assertEqual(self.nb.ler()["access_token"], "at-2")
        self.nb.desconectar()
        self.assertFalse(self.nb.publico()["conectado"])
        self.assertEqual(self.nb.ler()["client_id"], CID, "o cliente fica para entrar de novo")
        self.nb.esquecer_cliente()
        self.assertEqual(self.nb.publico()["cliente"], "")


class TestMandar(Base):
    def test_criar_escolher_e_mandar_texto(self):
        self.conectar(escolher=False)
        nb = self.nb.criar_notebook("  Casa   2 ")
        self.assertEqual(nb, {"id": "nb2", "nome": "Casa 2"})
        self.nb.escolher("nb1")
        with self.assertRaises(N.ErroNotebook):
            self.nb.escolher("nb9")
        r = self.nb.mandar("Ideias", "# Ideias\n\nParque com a Ana.\nIMEI 123456789012345\nTelefone: (11) 98888-7777")
        self.assertEqual(r["estado"], "enviado")
        self.assertTrue(ISO_RE.match(r["em"]), r["em"])
        f = self.g.fontes["s1"]
        self.assertEqual((f["nome"], f["tipo"]), ("Ideias", "text/markdown"))
        self.assertIn("Parque com a Ana.", f["conteudo"])
        self.assertNotIn("123456789012345", f["conteudo"], "nunca o IMEI")
        self.assertNotIn("98888", f["conteudo"], "nem o telefone")
        self.assertTrue(self.pedidos_api("GET", "/sources/s1"), "espera a fonte ficar pronta")
        # o mesmo conteúdo com o mesmo título não vai de novo
        antes = len(self.pedidos_api("POST", "/sources"))
        self.assertEqual(self.nb.mandar("Ideias", "# Ideias\n\nParque com a Ana.\nIMEI 123456789012345\nTelefone: (11) 98888-7777")["estado"], "repetido")
        self.assertEqual(len(self.pedidos_api("POST", "/sources")), antes)
        self.assertEqual(self.nb.mandar("Ideias", "Outro texto")["estado"], "enviado")
        self.assertEqual(self.nb.mandar("Falha de leitura", "x")["estado"], "erro", "o Google não leu (FAILED)")
        self.assertEqual(self.nb.publico()["fontes"], 3)
        self.assertEqual(self.nb.contar_fontes(), 3)
        with self.assertRaises(N.ErroNotebook):
            self.nb.mandar("Vazio", "   ")

    def test_so_o_numero_sai_do_texto(self):
        """1.169.0: o telefone sem o DDD entre parênteses e a metade de um emoji, que o corte de um app deixa no fim de um título."""
        self.conectar()
        self.assertEqual(self.nb.mandar("Ana 98888-7777", "- Dentista 11 98888-7777.\n- Encanador 3333-4444, às 9 h\n- Geladeira, série ABC12345\n- Festa da Ana \ud83c")["estado"], "enviado")
        f = self.g.fontes["s1"]
        self.assertEqual((f["nome"], f["conteudo"]), ("Ana •••", "- Dentista •••.\n- Encanador •••, às 9 h\n- Geladeira, série •••\n- Festa da Ana"))

    def test_mandar_arquivo_pelo_upload(self):
        self.conectar()
        pdf = b"%PDF-1.4 inventado"
        self.assertEqual(self.nb.mandar("Nota", pdf, "application/pdf")["estado"], "enviado")
        self.assertEqual(self.nb.mandar("Foto", b"\x89PNG inventado", "image/png")["estado"], "enviado")
        ped = self.pedidos_api("POST", "/upload/v1/notebooks/nb1/sources:upload")
        self.assertEqual(len(ped), 2)
        self.assertIn("source.displayName=Nota", ped[0][1])
        self.assertEqual((ped[0][2]["Content-Type"], ped[1][2]["Content-Type"]), ("application/pdf", "image/png"))
        self.assertEqual(self.g.fontes["s1"]["conteudo"], pdf)
        with self.assertRaises(N.ErroNotebook):
            self.nb.mandar("Vazio", b"")

    def test_429_frases_e_limite(self):
        self.conectar()
        self.g.erros = [(429, {"error": {"status": "RESOURCE_EXHAUSTED"}})] * 2
        self.assertEqual(self.nb.mandar("A", "a")["estado"], "enviado")
        self.assertEqual(self.dormidas[:2], [5, 10], "espera mais a cada 429")
        self.g.erros = [(429, {"error": {"status": "RESOURCE_EXHAUSTED"}})] * 3
        with self.assertRaises(N.ErroDeNovo):
            self.nb.mandar("B", "b")
        self.g.erros = [(403, {"error": {"status": "PERMISSION_DENIED", "details": [{"reason": "WORKSPACE_ACCOUNT_NOT_SUPPORTED"}]}})]
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.notebooks()
        self.assertIn("conta pessoal", str(e.exception))
        self.g.erros = [(404, {"error": {"message": "Account not found"}})]
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.criar_notebook()
        self.assertIn("Abra o notebook.google.com uma vez", str(e.exception))
        self.g.erros = [(403, {"error": {"message": "API not enabled"}})]
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.notebooks()
        self.assertIn("API do Gemini Notebook está ativada", str(e.exception))
        self.g.erros = [(500, {})]
        with self.assertRaises(N.ErroDeNovo):
            self.nb.notebooks()
        self.g.erros = [(400, {"error": {"message": "Pedido ruim"}})]
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.notebooks()
        self.assertIn("Pedido ruim", str(e.exception))
        self.g.erros = [(401, {})]
        with self.assertRaises(N.ErroNotebook):
            self.nb.notebooks()

    def test_cheio_quem_diz_e_o_google(self):
        # 1.130.0: sem o plano; quem diz que está cheio é o Google, e o cartão guarda com quantas fontes foi
        self.conectar()
        antes = dict(self.nb.ler(), plano="plus")  # o arquivo de antes, com o plano
        with open(self.nb.arquivo, "w", encoding="utf-8") as f:
            json.dump(antes, f)
        p = self.nb.publico()
        for k in ("plano", "planos", "limite", "aviso"):
            self.assertNotIn(k, p)
        self.nb.mudar(fontes=50)
        self.assertNotIn("plano", self.nb.ler(), "o plano de antes some na próxima gravação")
        p = self.nb.publico()
        self.assertEqual((p["cheio"], p["cheio_em"], p["fontes"]), (False, 0, 50))
        self.g.erros = [(400, {"error": {"code": 400, "status": "FAILED_PRECONDITION", "message": "The notebook has reached the maximum number of sources."}})]
        with self.assertRaises(N.ErroCheio) as e:
            self.nb.mandar("C", "c")
        self.assertEqual(str(e.exception), N.CHEIO)
        self.assertEqual((self.nb.publico()["cheio"], self.nb.publico()["cheio_em"]), (True, 50))
        self.g.erros = [(400, {"error": {"status": "INVALID_ARGUMENT", "message": "Invalid source display name."}})]
        with self.assertRaises(N.ErroNotebook) as e:
            self.nb.mandar("D", "d")
        self.assertNotIsInstance(e.exception, N.ErroCheio, "outro 400 sobre a fonte não é o cheio")
        self.g.erros = [(429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "Too many sources created per minute."}})] * 3
        with self.assertRaises(N.ErroDeNovo):
            self.nb.mandar("E", "e")
        self.assertEqual(self.nb.mandar("F", "f")["estado"], "enviado", "o Google aceitou (apagaram fontes)")
        self.assertEqual((self.nb.publico()["cheio"], self.nb.publico()["fontes"]), (False, 51), "deu certo: não está mais cheio")

    def test_20_por_minuto(self):
        self.conectar()
        self.nb._criados = [self.t[0] - 1] * 20
        self.t[0] += 0  # cheio agora: espera a vez
        self.dormidas.clear()

        def dormir(s):
            self.dormidas.append(s)
            self.t[0] += s
        self.nb.dormir = dormir
        self.nb.mandar("D", "d")
        self.assertGreaterEqual(self.dormidas[0], 59)


class TestPastaDeEntrada(Base):
    def entrada(self, app):
        p = os.path.join(self.share, app, "notebook", "entrada")
        os.makedirs(p, exist_ok=True)
        return p

    def test_o_arquivo_do_memoria(self):
        """O formato do MemorIA 1.106.0: <bloco-id>-<aaaammdd>.md e o .json com {titulo, app, pedido_em}."""
        self.assertEqual(self.nb.varrer(["memoria"]), 0, "sem conectar, nada")
        self.conectar()
        p = self.entrada("memoria")
        with open(os.path.join(p, "b-7f3a-20261213.md"), "w", encoding="utf-8") as f:
            f.write("# Ideias para o fim de semana\n\nParque com o Rex.")
        with open(os.path.join(p, "b-7f3a-20261213.json"), "w", encoding="utf-8") as f:
            json.dump({"titulo": "Ideias para o fim de semana", "app": "memoria", "pedido_em": "2026-12-13T21:40:00-03:00"}, f)
        with open(os.path.join(self.entrada("inventario"), "nota.pdf"), "wb") as f:
            f.write(b"%PDF-1.4 nota inventada")
        with open(os.path.join(p, "foto.png"), "wb") as f:
            f.write(b"\x89PNG inventado")
        with open(os.path.join(p, "ignorado.exe"), "wb") as f:
            f.write(b"MZ")
        self.assertEqual(self.nb.varrer(["memoria"]), 2, "o InventarIA não está na lista dos ligados")
        self.assertEqual(sorted(os.listdir(p)), ["ignorado.exe"], "o mandado sai da pasta (o app guarda a cópia dele)")
        self.assertTrue(os.path.exists(os.path.join(self.share, "inventario", "notebook", "entrada", "nota.pdf")))
        self.assertEqual(self.g.fontes["s1"]["nome"], "Ideias para o fim de semana")
        self.assertEqual(self.g.fontes["s2"]["tipo"], "image/png")
        with open(os.path.join(self.share, "correria", "notebook", "estado.json"), encoding="utf-8") as f:
            est = json.load(f)
        self.assertEqual((est["conectado"], est["notebook"], est["fontes_usadas"], est["cheio"]), (True, "Casa", 2, False))
        self.assertNotIn("limite", est)
        u = est["ultimo"]["memoria/b-7f3a-20261213"]
        self.assertEqual((u["estado"], u["fonte_id"], u["motivo"]), ("enviado", "s1", ""))
        self.assertTrue(ISO_RE.match(u["em"]), u["em"])
        # o mesmo de novo: repetido, e sai da pasta
        with open(os.path.join(p, "b-7f3a-20261213.md"), "w", encoding="utf-8") as f:
            f.write("# Ideias para o fim de semana\n\nParque com o Rex.")
        with open(os.path.join(p, "b-7f3a-20261213.json"), "w", encoding="utf-8") as f:
            json.dump({"titulo": "Ideias para o fim de semana", "app": "memoria", "pedido_em": "2026-12-13T21:41:00-03:00"}, f)
        self.assertEqual(self.nb.varrer(["memoria"]), 0)
        self.assertFalse(os.path.exists(os.path.join(p, "b-7f3a-20261213.md")))
        with open(os.path.join(self.share, "correria", "notebook", "estado.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["ultimo"]["memoria/b-7f3a-20261213"]["estado"], "repetido")
        # o Google fora: fica para a próxima
        with open(os.path.join(p, "outro.md"), "w", encoding="utf-8") as f:
            f.write("Outro bloco.")
        self.g.erros = [(503, {})]
        self.assertEqual(self.nb.varrer(["memoria"]), 0)
        self.assertTrue(os.path.exists(os.path.join(p, "outro.md")), "fica na pasta")
        self.assertEqual(self.nb.varrer(["memoria"]), 1)
        # a Pasta dos apps desligada no cartão: nada
        with open(os.path.join(p, "mais.md"), "w", encoding="utf-8") as f:
            f.write("Mais um.")
        self.nb.ligar("pasta", False)
        self.assertEqual(self.nb.varrer(["memoria"]), 0)
        self.assertTrue(os.path.exists(os.path.join(p, "mais.md")))
        with self.assertRaises(N.ErroNotebook):
            self.nb.ligar("outra", True)

    def test_cheio_fica_na_pasta(self):
        self.conectar()
        p = self.entrada("memoria")
        with open(os.path.join(p, "a.md"), "w", encoding="utf-8") as f:
            f.write("A.")
        self.nb.mudar(fontes=50)
        self.g.erros = [(400, {"error": {"code": 400, "status": "FAILED_PRECONDITION", "message": "The notebook has reached the maximum number of sources."}})]
        self.assertEqual(self.nb.varrer(["memoria"]), 0)
        self.assertTrue(os.path.exists(os.path.join(p, "a.md")))
        with open(os.path.join(self.share, "correria", "notebook", "estado.json"), encoding="utf-8") as f:
            est = json.load(f)
        self.assertEqual((est["ultimo"]["memoria/a"]["motivo"], est["cheio"]), (N.CHEIO, True))
        # 1.130.0: cheio, a pasta espera meia hora; depois tenta, e o que deu certo tira o cheio
        self.t[0] += 60
        self.assertEqual((self.nb.varrer(["memoria"]), len(self.g.fontes)), (0, 0), "dentro da meia hora, nem pergunta")
        self.t[0] += N.CHEIO_DE_NOVO
        self.assertEqual(self.nb.varrer(["memoria"]), 1)
        self.assertFalse(os.path.exists(os.path.join(p, "a.md")))
        self.assertEqual((self.nb.publico()["cheio"], self.nb.publico()["cheio_em"]), (False, 0))


class TestResumoEDescoberta(Base):
    def test_o_resumo_do_mes_na_hora(self):
        self.assertIsNone(self.nb.resumo_na_hora(datetime(2026, 12, 1, 6, 0)), "sem conectar")
        self.conectar()
        self.assertEqual(self.nb.resumo_na_hora(datetime(2026, 12, 1, 6, 0)), "Casa — novembro de 2026")
        self.assertEqual(self.nb.resumo_na_hora(datetime(2027, 1, 1, 7, 0)), "Casa — dezembro de 2026")
        self.assertIsNone(self.nb.resumo_na_hora(datetime(2026, 12, 1, 5, 59)))
        self.assertIsNone(self.nb.resumo_na_hora(datetime(2026, 12, 2, 6, 0)))
        self.nb.resumo_feito(datetime(2026, 12, 1, 6, 0))
        self.assertIsNone(self.nb.resumo_na_hora(datetime(2026, 12, 1, 9, 0)), "uma vez por mês")
        self.nb.ligar("resumo", False)
        self.assertIsNone(self.nb.resumo_na_hora(datetime(2027, 1, 1, 6, 0)))

    def test_o_google_liberou_coisas_novas(self):
        self.assertEqual(self.nb.descobrir(), [])
        self.assertNotIn("aviso_novidade", self.nb.publico(), "1.137.0: o recado para quem programa saiu da tela")
        self.g.metodos = sorted(N.CONHECIDOS | {"notebooks.query", "notebooks.sources.delete"})
        self.assertEqual(self.nb.descobrir(), [], "uma vez por dia")
        self.t[0] += 86401
        self.assertEqual(self.nb.descobrir(), ["notebooks.query", "notebooks.sources.delete"])
        self.assertEqual(self.nb.publico()["novidades"], ["notebooks.query", "notebooks.sources.delete"], "os métodos novos ficam no estado e no registro")

    def test_o_guardar_da_conversa(self):
        self.conectar()
        self.assertIn("Guardado no notebook «Casa» como «Lista do mercado»", self.nb.guardar("Lista do mercado", "Café, ração."))
        self.assertIn("já está no notebook", self.nb.guardar("Lista do mercado", "Café, ração."))
        self.nb.ligar("guardar", False)
        with self.assertRaises(N.ErroNotebook):
            self.nb.guardar("X", "y")

    def test_json_para_md_e_o_sensivel(self):
        md = N.json_para_md({"renda": {"comprometida": 41, "sinal": "ruim"}, "meses": [1, 2]})
        self.assertIn("- renda:\n  - comprometida: 41", md)
        self.assertIn("- meses:\n  - 1", md)
        self.assertEqual(N.sem_sensivel("Geladeira\nNúmero de série: X1\nSala"), "Geladeira\nSala")
        self.assertEqual(N.fim("abcd"), "••••")
        self.assertEqual(N.fim(""), "")


# ---------------------------------------------------------------- no servidor (o cartão, a ferramenta, o Resumo do mês, a pasta)
from unittest import mock  # noqa: E402

from tests.test_rondas import Base as RBase, S, ferr  # noqa: E402
import rondas  # noqa: E402


class TestNoServidor(RBase):
    def setUp(self):
        super().setUp()
        self.g = GoogleFalso()
        self.addCleanup(self.g.fechar)
        self.dir = pasta_temp(self)
        self.nb = N.Notebook(os.path.join(self.dir, "notebook.json"), S.SHARE_DIR, log=lambda *a: None, dormir=lambda s: None,
                             api=self.g.url + "/v1", upload=self.g.url + "/upload/v1", token=self.g.url + "/token", descoberta=self.g.url + "/discovery",
                             ligado=lambda: S.ler_config()["notebook_on"])
        p = mock.patch.object(S, "NB", self.nb)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(S.APPS._ferr.clear)

    def ligado(self):
        st, e = self.j("/api/config", {"notebook_on": True})
        self.assertEqual(st, 200)
        return e

    def conectar(self):
        self.ligado()
        self.assertEqual(self.j("/api/notebook/cliente", {"client_id": CID, "client_secret": SEGREDO})[0], 200)
        st, r = self.j("/api/notebook/login", {})
        estado = urllib.parse.parse_qs(urllib.parse.urlparse(r["url"]).query)["state"][0]
        st, e = self.j("/api/notebook/concluir", {"endereco": f"http://127.0.0.1:8765/?state={estado}&code=codigo-bom"})
        self.assertEqual(st, 200)
        return e

    def test_o_cartao_pela_tela(self):
        st, e = self.j("/api/estado")
        self.assertEqual((e["notebook"]["ligado"], e["notebook"]["conectado"], e["notebook"]["cliente"]), (False, False, ""))
        st, r = self.j("/api/notebook/cliente", {"client_id": CID, "client_secret": SEGREDO})
        self.assertEqual((st, r["erro"]), (400, "O Gemini Notebook está desligado."))
        self.assertEqual(self.j("/api/notebook/notebooks")[0], 400)
        self.ligado()
        st, r = self.j("/api/notebook/cliente", {"client_id": "x", "client_secret": SEGREDO})
        self.assertEqual(st, 400)
        self.assertIn(".apps.googleusercontent.com", r["erro"])
        e = self.conectar()
        n = e["notebook"]
        self.assertEqual((n["conectado"], n["notebook"]["nome"], n["fontes"], n["cheio"], n["cliente"]), (True, "Casa", 0, False, "••••.com"),
                         "o único notebook da conta já fica escolhido")
        self.assertFalse({"plano", "planos", "limite", "aviso"} & set(n), "1.130.0: sem o Plano do Google")
        for segredo in (SEGREDO, "rt-inventado-1", "at-1", CID):
            self.assertNotIn(segredo, json.dumps(e), "nenhum segredo volta para a tela")
        self.assertEqual(self.j("/api/notebook/notebooks")[1], {"notebooks": [{"id": "nb1", "nome": "Casa"}]})
        n = self.j("/api/notebook/criar", {"nome": "Casa 2"})[1]["notebook"]
        self.assertEqual(n["notebook"], {"id": "nb2", "nome": "Casa 2"})
        self.assertEqual(self.j("/api/notebook/escolher", {"id": "nb1"})[1]["notebook"]["notebook"]["nome"], "Casa")
        self.assertEqual(self.j("/api/notebook/plano", {"plano": "pro"})[0], 400, "1.130.0: a rota do plano saiu")
        self.assertEqual(self.j("/api/notebook/enviar", {"item": "resumo", "on": "sim"})[0], 400)
        self.assertFalse(self.j("/api/notebook/enviar", {"item": "resumo", "on": False})[1]["notebook"]["enviar"]["resumo"])
        self.assertEqual(self.j("/api/notebook/contar", {})[1]["notebook"]["fontes"], 0)
        self.assertEqual(self.j("/api/notebook/outra", {})[0], 400)
        self.assertEqual(self.j("/api/notebook/outra")[0], 400)
        self.g.erros = [(403, {"error": {"details": [{"reason": "WORKSPACE_ACCOUNT_NOT_SUPPORTED"}]}})]
        st, r = self.j("/api/notebook/notebooks")
        self.assertEqual(st, 400)
        self.assertIn("conta pessoal", r["erro"])
        self.assertFalse(self.j("/api/notebook/desconectar", {})[1]["notebook"]["conectado"])
        self.assertEqual(self.j("/api/notebook/esquecer", {})[1]["notebook"]["cliente"], "")

    def test_o_login_sem_notebook_na_conta(self):
        self.g.notebooks = {}
        n = self.conectar()["notebook"]
        self.assertEqual((n["conectado"], n["notebook"]["id"]), (True, ""), "sem notebook: o cartão oferece o Criar")

    def test_a_ferramenta_da_conversa(self):
        self.ligar("gerencia", "GerencIA", [ferr("agora")], {"agora": {"linhas": []}})
        S.APPS.lista(forcar=True)
        nomes = lambda: [f["id"] for f in S.FERR.todas()]  # noqa: E731
        self.assertNotIn("correria_notebook_guardar", nomes(), "desconectado: a IA nem vê")
        self.conectar()
        self.assertIn("correria_notebook_guardar", nomes())
        f = next(f for f in S.FERR.todas() if f["id"] == "correria_notebook_guardar")
        self.assertEqual(S.FERR.usar(f, {"titulo": "Lista do mercado", "texto": "Café, ração."}, {"nome": "Ana"}, "tela"),
                         ("Guardado no notebook «Casa» como «Lista do mercado».", False))
        self.assertEqual(self.nb.ler()["ultimos"][0]["origem"], "conversa Ana")
        self.j("/api/notebook/enviar", {"item": "guardar", "on": False})
        self.assertNotIn("correria_notebook_guardar", nomes(), "o Guardar pela Conversa desligado no cartão")
        self.j("/api/config", {"notebook_on": False})
        self.assertNotIn("correria_notebook_guardar", nomes())

    def test_o_resumo_do_mes(self):
        self.ligar("gerencia", "GerencIA", [ferr("indicadores"), ferr("agora")],
                   {"indicadores": {"itens": [{"id": "renda_comprometida_pct", "titulo": "Renda comprometida", "valor": 41, "unidade": "%", "sinal": "ruim",
                                               "detalhe": "Telefone: (11) 98888-7777"}], "mensal": [{"mes": "2026-12", "parcial": True, "mercado": 5}]},
                    "agora": {"linhas": []}})
        self.ligar("odisseia", "OdisseIA", [ferr("agora")], {"agora": {"linhas": [{"nome": "Série de Exemplo", "valor": "ep. 3"}, {"nome": "Festa da Ana \ud83c", "valor": "11 98888-7777."}]}})
        self.ligar("memoria", "MemorIA", [ferr("buscar")], {"buscar": "nada"})
        S.APPS.lista(forcar=True)
        rid = next(iter(rondas.RONDAS))
        S.gravar_arquivo(S.RONDAS_ARQ, json.dumps({"historico": [{"ronda": rid, "onde": "", "em": "2026-11-20T10:00:00-03:00", "pessoa": "Ana", "perguntas": 3},
                                                                 {"ronda": rid, "onde": "", "em": "2026-10-20T10:00:00-03:00", "pessoa": "Beto", "perguntas": 1}]}))
        S.rodada_notebook(datetime(2026, 12, 1, 6, 0))
        self.assertEqual(self.g.fontes, {}, "desligado: nada")
        self.conectar()
        self.g.erros = [(503, {})]
        S.rodada_notebook(datetime(2026, 12, 1, 6, 0))
        self.assertEqual(self.g.fontes, {}, "o Google fora: fica para o próximo minuto")
        S.rodada_notebook(datetime(2026, 12, 1, 6, 1))
        f = self.g.fontes["s1"]
        self.assertEqual(f["nome"], "Casa — novembro de 2026")
        md = f["conteudo"]
        self.assertIn("## GerencIA", md)
        self.assertIn("## GerencIA\n\n### No dia 01/12/2026\n\n- Renda comprometida: 41%\n\n", md, "1.170.1: em frase, com o dia; o detalhe com o telefone sai sozinho")
        self.assertIn("## OdisseIA\n\n### No dia 01/12/2026\n\n- linhas:", md, "o app de antes, sem o indicadores: o agora dele")
        self.assertNotIn("## MemorIA", md, "sem indicadores, resumo nem agora")
        self.assertNotIn("98888", md, "nunca o telefone")
        self.assertIn(f"Rondas feitas: {rondas.RONDAS[rid]['nome']} (1)", md)
        self.assertIn("Uso da IA:", md)
        self.assertIn("Apps ligados: GerencIA, MemorIA, OdisseIA", md)
        S.rodada_notebook(datetime(2026, 12, 1, 9, 0))
        self.assertEqual(len(self.g.fontes), 1, "uma vez por mês")
        # cheio no dia 1 de janeiro (o Google recusa): fica dito no cartão e não tenta de novo
        self.nb.mudar(fontes=50)
        self.g.erros = [(400, {"error": {"code": 400, "status": "FAILED_PRECONDITION", "message": "The notebook has reached the maximum number of sources."}})]
        S.rodada_notebook(datetime(2027, 1, 1, 6, 0))
        u = self.j("/api/estado")[1]["notebook"]["ultimos"][0]
        self.assertEqual((u["titulo"], u["estado"], u["motivo"], u["origem"]), ("Casa — dezembro de 2026", "erro", N.CHEIO, "resumo"))
        self.assertIsNone(self.nb.resumo_na_hora(datetime(2027, 1, 1, 7, 0)))
        # sem as Rondas e sem a IA, o resumo não fala delas
        S.salvar_config({"rondas_on": False, "ia_on": False})
        md = S.resumo_do_mes(datetime(2027, 2, 1, 6, 0))
        self.assertNotIn("Rondas feitas", md)
        self.assertNotIn("Uso da IA", md)

    def test_a_pasta_dos_apps(self):
        self.ligar("memoria", "MemorIA", [ferr("agora")], {"agora": {"linhas": []}})
        inv = self.ligar("inventario", "InventarIA", [ferr("agora")], {"agora": {"linhas": []}})
        inv.publicar(S.SHARE_DIR, "inventario", recursos={"notebook": False})
        S.APPS.lista(forcar=True)
        self.assertEqual(S.apps_do_notebook(), ["memoria"], "o InventarIA desligou o notebook nele")
        for app in ("memoria", "inventario", "economia"):  # o EconomIA não está ligado ao CorrerIA
            p = os.path.join(S.SHARE_DIR, app, "notebook", "entrada")
            os.makedirs(p)
            with open(os.path.join(p, "b-7f3a-20261213.md"), "w", encoding="utf-8") as f:
                f.write(f"# Do {app}\n\nUm bloco de exemplo.")
        with open(os.path.join(S.SHARE_DIR, "memoria", "notebook", "entrada", "b-7f3a-20261213.json"), "w", encoding="utf-8") as f:
            json.dump({"titulo": "Ideias para o fim de semana", "app": "memoria", "pedido_em": "2026-12-13T21:40:00-03:00"}, f)
        self.conectar()
        S.rodada_notebook(datetime(2026, 12, 13, 21, 41))
        self.assertEqual([f["nome"] for f in self.g.fontes.values()], ["Ideias para o fim de semana"])
        for app in ("inventario", "economia"):
            self.assertTrue(os.path.exists(os.path.join(S.SHARE_DIR, app, "notebook", "entrada", "b-7f3a-20261213.md")), app)
        with open(os.path.join(S.SHARE_DIR, "correria", "notebook", "estado.json"), encoding="utf-8") as f:
            est = json.load(f)
        self.assertEqual(est["ultimo"]["memoria/b-7f3a-20261213"]["estado"], "enviado")
        self.assertTrue(ISO_RE.match(est["ultimo"]["memoria/b-7f3a-20261213"]["em"]))
        # desligado no cartão: nada mais vai, e o estado diz que não está conectado
        self.j("/api/config", {"notebook_on": False})
        S.rodada_notebook(datetime(2026, 12, 13, 21, 42))
        self.assertEqual(len(self.g.fontes), 1)
        with open(os.path.join(S.SHARE_DIR, "correria", "notebook", "estado.json"), encoding="utf-8") as f:
            self.assertFalse(json.load(f)["conectado"], "os apps tiram o Mandar ao Gemini Notebook")

    def test_a_ferramenta_do_memoria_segue_o_notebook_dele(self):
        """O mandar_ao_notebook do MemorIA tem o recurso notebook (sem o so_com, pela tabela)."""
        self.ligar("memoria", "MemorIA", [ferr("buscar"), ferr("mandar_ao_notebook", grava=True)], {"buscar": "nada"})
        S.APPS.lista(forcar=True)
        self.assertIn("memoria_mandar_ao_notebook", [f["id"] for f in S.FERR.todas()])
        a = self.ligar("memoria", "MemorIA", [ferr("buscar"), ferr("mandar_ao_notebook", grava=True)], {"buscar": "nada"})
        a.publicar(S.SHARE_DIR, "memoria", recursos={"notebook": False})
        S.APPS.lista(forcar=True)
        S.APPS._ferr.clear()
        ids = [f["id"] for f in S.FERR.todas()]
        self.assertNotIn("memoria_mandar_ao_notebook", ids)
        self.assertIn("memoria_buscar", ids)

    def test_o_laco(self):
        voltas = []
        with mock.patch.object(S, "rodada_notebook", side_effect=[None, RuntimeError("caiu")]), \
                mock.patch.object(S.time, "sleep", side_effect=lambda s: voltas.append(s) if len(voltas) < 1 else (_ for _ in ()).throw(StopIteration)):
            with self.assertRaises(StopIteration):
                S.laco_notebook()
        self.assertEqual(voltas, [60])
