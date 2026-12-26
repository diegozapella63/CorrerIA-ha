"""CorrerIA 1.169.0: a conta do Google (google_conta.py) contra um Google de mentira: o login com o PKCE e o state, a permissão que
faltou, o ID e a chave secreta do Gemini Notebook, o login que venceu, e a frase de cada recusa das APIs. 1.170.0: a permissão do Gmail,
que a pessoa pode não dar. Nada de verdade: nenhum token, conta ou e-mail."""
import http.client
import io
import json
import os
import stat
import unittest
import urllib.error
import urllib.parse
from unittest import mock

from tests.base import pasta_temp
from tests.google_falso import CID, DESLIGADA, EMAIL, GMAIL, LER_GMAIL, SEGREDO, GoogleFalso, erro
import emails_gov  # noqa: E402
import google_conta as G


class Base(unittest.TestCase):
    def setUp(self):
        self.g = GoogleFalso()
        self.addCleanup(self.g.fechar)
        self.arq = os.path.join(pasta_temp(self), "google.json")
        self.t, self.dormidas, self.registro = [1_800_000_000.0], [], []
        self.do_nb = ["", ""]
        self.c = G.Conta(self.arq, lambda: tuple(self.do_nb), log=lambda *a: self.registro.append(" ".join(map(str, a))), agora=lambda: self.t[0],
                         dormir=self.dormidas.append, token=self.g.url + "/token")

    def entrar(self):
        self.c.salvar_cliente(CID, SEGREDO)
        self.g.entrar(self.c)

    def recusa(self, trecho, f, *a, **k):
        with self.assertRaises(ValueError) as e:
            f(*a, **k)
        self.assertIn(trecho, str(e.exception))
        return e.exception

    def pedir(self, metodo="GET", caminho="/drive/v3/files/x"):
        return self.c.pedir(metodo, self.g.url + caminho)


class TestLogin(Base):
    def test_entrar_com_o_pkce_e_nenhum_segredo_na_tela(self):
        self.c.salvar_cliente(f"  {CID} ", SEGREDO)
        url = self.c.endereco_login()
        q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(url).query).items()}
        self.assertTrue(url.startswith("https://accounts.google.com/o/oauth2/v2/auth?"))
        self.assertEqual(q["scope"], "https://www.googleapis.com/auth/drive.file openid email")
        self.assertEqual((q["access_type"], q["prompt"], q["redirect_uri"], q["code_challenge_method"]), ("offline", "consent", "http://127.0.0.1:8765", "S256"))
        self.assertNotIn(self.c.ler()["verificador"], url)
        self.c.concluir_login(self.g.consentir(url))
        p = self.c.publico()
        self.assertEqual((p["conectado"], p["email"], p["vencido"], p["cliente"], p["do_notebook"]), (True, "a…@exemplo.com", "", "••••tado", False))
        guardado = json.dumps(p, ensure_ascii=False)
        for segredo in (SEGREDO, CID, EMAIL, self.g.refresh, self.g.acesso):
            self.assertNotIn(segredo, guardado)
        self.assertNotIn("verificador", self.c.ler())
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.stat(self.arq).st_mode), 0o600)
        self.assertEqual(self.registro, [])

    def test_o_id_e_a_chave_do_gemini_notebook(self):
        self.assertEqual(self.c.publico()["cliente"], "")
        self.recusa("Primeiro o ID", self.c.endereco_login)
        self.do_nb[:] = [CID, SEGREDO]
        self.assertEqual((self.c.publico()["do_notebook"], self.c.publico()["tem_notebook"]), (True, True))
        self.g.entrar(self.c)
        self.do_nb[:] = ["", ""]  # saiu de lá: o login daqui continua
        self.t[0] += 7200
        self.assertEqual(self.c.acesso(), self.g.acesso)
        self.assertEqual(self.c.cliente(), (CID, SEGREDO, True))
        # sair da conta só esquece o login
        self.c.sair()
        p = self.c.publico()
        self.assertEqual((p["conectado"], p["email"], p["cliente"], p["do_notebook"]), (False, "", "••••tado", True))
        self.recusa("Entre com o Google em Mais", self.c.acesso)

    def test_usar_outro_id_no_lugar_do_dele(self):
        self.do_nb[:] = [CID.replace("1234", "9999", 1), SEGREDO]
        self.c.usar_outro(True)
        self.assertEqual((self.c.publico()["cliente"], self.c.publico()["tem_notebook"]), ("", True))
        self.recusa("Primeiro o ID", self.c.endereco_login)
        self.c.salvar_cliente(CID, SEGREDO)
        self.assertEqual(self.c.cliente(), (CID, SEGREDO, False))
        self.c.usar_outro(False)
        self.assertEqual(self.c.cliente()[2], True)
        # com o login feito pelo ID de lá, voltar a ele não tira o login
        self.do_nb[:] = [CID, SEGREDO]
        self.g.entrar(self.c)
        self.c.usar_outro(True)
        self.c.usar_outro(False)
        self.assertTrue(self.c.conectado())

    def test_outro_id_tira_o_login_de_antes(self):
        self.entrar()
        self.c.salvar_cliente(CID, SEGREDO)
        self.assertTrue(self.c.conectado())
        self.c.salvar_cliente(CID.replace("1234", "9999", 1), SEGREDO)
        self.assertFalse(self.c.conectado())
        self.recusa("termina em .apps.googleusercontent.com", self.c.salvar_cliente, "x", SEGREDO)
        self.recusa("chave secreta do cliente não parece certa", self.c.salvar_cliente, CID, "x")

    def test_os_enderecos_que_nao_servem(self):
        self.c.salvar_cliente(CID, SEGREDO)
        bom = self.g.consentir(self.c.endereco_login())
        for ruim in ("", None, "codigo-bom", "http://127.0.0.1:8765/?state=x"):
            self.recusa("Cole o endereço inteiro", self.c.concluir_login, ruim)
        self.recusa("de um login antigo", self.c.concluir_login, bom.replace("state=", "state=x"))
        estado = self.c.ler()["estado"]
        self.recusa("não deu a permissão", self.c.concluir_login, f"http://127.0.0.1:8765/?error=access_denied&state={estado}")
        self.recusa("de um login antigo", self.c.concluir_login, "http://127.0.0.1:8765/?error=access_denied")
        self.recusa("já foi usado ou venceu", self.c.concluir_login, bom.replace("codigo-bom", "codigo-velho"))
        self.assertFalse(self.c.publico()["vencido"])
        self.c.concluir_login(bom)
        self.assertTrue(self.c.conectado())
        self.recusa("de um login antigo", self.c.concluir_login, bom)  # vale uma vez só

    def test_sem_o_id_no_meio_do_login(self):
        self.do_nb[:] = [CID, SEGREDO]
        bom = self.g.consentir(self.c.endereco_login())
        self.do_nb[:] = ["", ""]
        self.recusa("Primeiro o ID", self.c.concluir_login, bom)

    def test_a_permissao_que_faltou(self):
        self.c.salvar_cliente(CID, SEGREDO)
        certo = self.g.escopos
        self.g.escopos = "openid https://www.googleapis.com/auth/userinfo.email"
        self.recusa("Faltou a permissão de criar planilhas", self.g.entrar, self.c)
        self.g.escopos = "openid https://www.googleapis.com/auth/drive.file"
        self.recusa("Faltou a permissão de ver o seu e-mail", self.g.entrar, self.c)
        self.assertFalse(self.c.conectado())
        self.g.escopos = certo
        self.g.refresh = ""
        self.recusa("não mandou o acesso duradouro", self.g.entrar, self.c)
        self.g.refresh, self.g.escopos = "rt-inventado-2", ""  # sem o scope na resposta, é o que foi pedido
        self.g.entrar(self.c)
        self.assertTrue(self.c.conectado())

    def test_o_id_que_o_google_nao_conhece(self):
        self.c.salvar_cliente(CID, SEGREDO + "x")
        self.recusa("não reconheceu o cliente", self.g.entrar, self.c)

    def test_quem_entrou(self):
        self.assertEqual(self.c.quem(), "")
        self.entrar()
        ana = self.c.quem()
        self.g.sub = "2002"
        self.g.entrar(self.c)
        self.assertNotEqual(self.c.quem(), ana)
        self.assertNotIn("1001", ana)
        for jwt in (None, "", "sem-pontos", "a.%%%.c", "a.W10.c"):
            self.assertEqual(G._miolo(jwt), {})
        self.assertEqual((G.mascarar(""), G.mascarar("sem-arroba")), ("", ""))

    def test_esquecer_tudo(self):
        self.entrar()
        self.c.esquecer()
        self.assertFalse(os.path.exists(self.arq))
        self.c.esquecer()  # de novo, sem nada
        with open(self.arq, "w", encoding="utf-8") as f:
            f.write("[1")
        self.assertEqual(self.c.ler(), {})


class TestAcesso(Base):
    def test_o_acesso_renova_sozinho(self):
        self.entrar()
        self.g.arquivos["x"] = {"trashed": False}
        self.pedir()
        self.assertEqual(self.g.trocas, 0)
        self.t[0] += 3600
        self.pedir()
        self.assertEqual(self.g.trocas, 1)
        self.g.acesso = "at-inventado-2"  # o Google trocou antes da hora: o 401 renova uma vez
        self.pedir()
        self.assertEqual(self.g.trocas, 2)

    def test_o_login_que_venceu_para_de_tentar(self):
        self.entrar()
        self.g.refresh = "outro"
        self.t[0] += 3600
        e = self.recusa("O login do Google venceu", self.pedir)
        self.assertTrue(e.login)
        n = len(self.g.pedidos)
        e = self.recusa("O login do Google venceu", self.pedir)
        self.assertTrue(e.login)
        self.assertEqual(len(self.g.pedidos), n)
        p = self.c.publico()
        self.assertEqual((p["conectado"], p["vencido"], p["email"]), (False, G.VENCEU, "a…@exemplo.com"))
        self.g.refresh = "rt-inventado-3"
        self.g.entrar(self.c)
        self.assertEqual((self.c.conectado(), self.c.publico()["vencido"]), (True, ""))

    def test_a_chave_secreta_trocada_no_gemini_notebook(self):
        """A pessoa trocou a chave secreta no Google Cloud e colou a nova no Gemini Notebook: vale ela, sem entrar de novo."""
        self.do_nb[:] = [CID, SEGREDO]
        self.g.entrar(self.c)
        self.g.arquivos["x"] = {"trashed": False}
        self.do_nb[1] = self.g.segredo = "GOCSPX-a_nova_inventada"
        self.t[0] += 3600
        self.pedir()
        self.assertEqual((self.g.trocas, self.c.ler()["client_secret"], self.c.conectado()), (1, self.do_nb[1], True))
        # nenhuma das duas serve: diz onde conferir, e não tenta mais até ela entrar de novo
        self.g.segredo = "GOCSPX-outra_inventada"
        self.t[0] += 3600
        frase = "O Google não reconheceu o cliente. Confira o cartão do Gemini Notebook e entre com o Google de novo."
        self.assertTrue(self.recusa(frase, self.pedir).login)
        n = len(self.g.pedidos)
        self.recusa(frase, self.pedir)
        self.assertEqual((len(self.g.pedidos), self.c.publico()["vencido"], self.c.conectado()), (n, frase, False))
        self.do_nb[1] = self.g.segredo
        self.g.entrar(self.c)
        self.assertEqual((self.c.conectado(), self.c.publico()["vencido"]), (True, ""))

    def test_o_cliente_apagado_no_google(self):
        frase = "O Google não reconheceu o cliente. Toque em Apagar o ID do cliente e cole o ID e a chave secreta do Google Cloud."
        for erro_ in ("deleted_client", "disabled_client", "unauthorized_client", "invalid_client"):
            self.g.sem_cliente = ""
            self.entrar()
            self.g.sem_cliente = erro_
            self.t[0] += 3600
            self.assertTrue(self.recusa(frase, self.pedir).login, erro_)
            self.assertEqual((self.c.conectado(), self.c.publico()["vencido"]), (False, frase), erro_)
            self.c.esquecer()

    def test_a_conta_dentro_e_o_cliente_trocado(self):
        """1.170.0: falta só permitir o Gmail, e a tela não mostra o Apagar o ID do cliente: ele aparece depois do Sair da conta."""
        self.entrar()
        self.g.segredo = "GOCSPX-outra_inventada"
        self.recusa("O Google não reconheceu o cliente. Toque em Sair da conta, depois em Apagar o ID do cliente, e cole o ID e a chave secreta do Google Cloud.",
                    lambda: self.g.entrar(self.c))
        self.assertTrue(self.c.conectado(), "o que já valia continua valendo")

    def test_o_google_fora_do_ar_na_hora_de_renovar(self):
        """Sem resposta, o login continua valendo: não é a chave secreta."""
        self.do_nb[:] = [CID, SEGREDO]
        self.g.entrar(self.c)
        self.do_nb[1] = "GOCSPX-a_nova_inventada"
        self.t[0] += 3600
        with mock.patch.object(self.g, "_token", return_value=(503, {})):
            self.assertTrue(self.recusa("O Google não respondeu agora", self.pedir).depois)
        self.assertEqual((self.c.conectado(), self.c.ler()["client_secret"]), (True, SEGREDO))

    def test_dois_401_seguidos_e_login_vencido(self):
        self.entrar()
        self.g.erros = [erro(401), erro(401)]
        self.assertTrue(self.recusa("O login do Google venceu", self.pedir).login)
        self.assertFalse(self.c.conectado())

    def test_a_permissao_tirada_depois_pede_o_login(self):
        self.entrar()
        self.g.erros = [erro(403, "insufficientPermissions")]
        self.assertTrue(self.recusa("Faltou a permissão", self.pedir).login)
        self.assertEqual((self.c.conectado(), self.c.publico()["vencido"]), (False, G.FALTOU))
        self.recusa("Faltou a permissão", self.pedir)

    def test_o_google_fora_do_ar_no_login(self):
        self.entrar()
        self.t[0] += 3600
        for resposta, trecho, depois in (((503, {}), "não respondeu agora", True), ((429, {}), "não respondeu agora", True), ((400, {"error": "outra"}), "recusou o login (400)", False),
                                         ((400, "isto não é json"), "recusou o login (400)", False)):
            self.g._token = lambda f, r=resposta: r
            self.assertEqual(self.recusa(trecho, self.pedir).depois, depois)
        self.assertTrue(self.c.conectado())
        self.c.token_url = "http://127.0.0.1:9/token"
        self.c.abrir = lambda *a, **k: (_ for _ in ()).throw(urllib.error.URLError("sem rede"))
        self.assertTrue(self.recusa("Não consegui falar com o Google", self.pedir).depois)


class TestRecusas(Base):
    def setUp(self):
        super().setUp()
        self.entrar()
        self.g.arquivos["x"] = {"trashed": False}

    def test_o_429_espera_e_tenta_de_novo(self):
        self.g.erros = [(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}), erro(403, "userRateLimitExceeded")]
        self.assertEqual(self.pedir()["id"], "x")
        self.assertEqual(self.dormidas, [5, 10])
        self.g.erros = [(429, {})] * 3
        e = self.recusa("pediu para esperar", self.pedir)
        self.assertEqual((e.depois, len(self.dormidas)), (True, 4))

    def test_cada_recusa_com_o_proximo_passo(self):
        casos = (((403, DESLIGADA), "/v4/spreadsheets/x", "Falta ativar a API do Google Planilhas", False, "sheets.googleapis.com"),
                 (erro(403, "accessNotConfigured"), "/drive/v3/files/x", "Falta ativar a API do Google Drive", False, "drive.googleapis.com"),
                 (erro(403, "storageQuotaExceeded"), "/drive/v3/files/x", "Drive está cheio", False, ""),
                 (erro(403, "insufficientFilePermissions"), "/drive/v3/files/x", "não deixou mudar este arquivo. Confira no Google Drive se você pode editar e toque em Atualizar agora.", False, ""),
                 (erro(413), "/drive/v3/files/x", "grande demais para o Google: desmarque esta lista ou este bloco.", False, ""),
                 (erro(400, "badRequest"), "/drive/v3/files/x", "recusou (400). Toque em Atualizar agora para tentar de novo.", False, ""),
                 ((502, "<html>"), "/drive/v3/files/x", "não respondeu agora", True, ""), ((500, {"error": "texto"}), "/drive/v3/files/x", "não respondeu agora", True, ""))
        for resposta, caminho, trecho, depois, api in casos:
            self.g.erros = [resposta]
            e = self.recusa(trecho, self.pedir, caminho=caminho)
            self.assertEqual((e.depois, e.login), (depois, False), trecho)
            self.assertEqual(e.link, ("Ativar a API", G.ATIVAR + api) if api else None, trecho)
        self.assertEqual(self.recusa("recusou (404)", self.pedir, caminho="/drive/v3/files/y").codigo, 404)
        self.assertNotIn(EMAIL, " ".join(self.registro))

    def test_sem_rede(self):
        self.c.abrir = lambda *a, **k: (_ for _ in ()).throw(TimeoutError("demorou"))
        self.assertTrue(self.recusa("Não consegui falar com o Google", self.pedir).depois)

    def test_a_resposta_cortada_no_meio(self):
        """O IncompleteRead do Python não é OSError: sem tratar, passava por tudo e a tela mostrava um erro sem frase."""
        class Cortada(io.BytesIO):
            def read(self, *a):
                raise http.client.IncompleteRead(b'{"id"')

        def recusada(req, **k):
            raise urllib.error.HTTPError(req.full_url, 503, "fora", {}, Cortada())
        for renova in (False, True):  # no pedido e no acesso que se renova
            self.t[0] += 3600 if renova else 0
            self.c.abrir = lambda *a, **k: Cortada()
            self.assertTrue(self.recusa("Não consegui falar com o Google", self.pedir).depois)
            self.c.abrir = recusada
            self.assertTrue(self.recusa("não respondeu agora", self.pedir).depois)
        self.assertTrue(self.c.conectado())


class TestGmail(Base):
    """1.170.0: os e-mails do governo."""

    def test_so_pede_o_gmail_com_os_emails_ligados(self):
        self.c.salvar_cliente(CID, SEGREDO)
        pedido = lambda url: urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["scope"][0]  # noqa: E731
        self.assertEqual(pedido(self.c.endereco_login()), G.ESCOPO)
        self.assertEqual(pedido(self.c.endereco_login([emails_gov.LER])), f"{G.ESCOPO} {LER_GMAIL}")
        self.assertEqual(emails_gov.LER, LER_GMAIL)
        self.assertFalse(self.c.permite(G.DRIVE_FILE), "antes de entrar, nada")
        self.g.entrar(self.c, [emails_gov.LER])
        self.assertTrue(self.c.permite(LER_GMAIL) and self.c.permite(G.DRIVE_FILE))
        self.assertNotIn("pedido", self.c.ler())
        self.assertEqual(self.pedir(caminho=GMAIL + "?q=from:(gov.br)+after:1&maxResults=100"), {"resultSizeEstimate": 0})
        self.c.sair()
        self.assertFalse(self.c.permite(LER_GMAIL))

    def test_quem_desmarca_o_gmail_entra_assim_mesmo(self):
        self.g.marca_gmail = False
        self.c.salvar_cliente(CID, SEGREDO)
        self.g.entrar(self.c, [emails_gov.LER])
        self.assertEqual((self.c.conectado(), self.c.permite(G.DRIVE_FILE), self.c.permite(LER_GMAIL)), (True, True, False))
        # marcando depois, vale
        self.g.marca_gmail = True
        self.g.entrar(self.c, [emails_gov.LER])
        self.assertTrue(self.c.permite(LER_GMAIL))

    def test_o_login_da_1_169_so_tem_as_das_planilhas(self):
        self.entrar()
        d = self.c.ler()
        del d["escopos"]
        self.c.gravar(d)
        self.assertEqual((self.c.permite(G.DRIVE_FILE), self.c.permite(LER_GMAIL)), (True, False))
        # e continua valendo enquanto a pessoa não termina o login novo
        self.c.endereco_login([emails_gov.LER])
        self.assertEqual((self.c.conectado(), self.c.permite(G.DRIVE_FILE), self.c.permite(LER_GMAIL)), (True, True, False))

    def test_sem_o_scope_na_resposta_vale_o_que_foi_pedido(self):
        self.c.salvar_cliente(CID, SEGREDO)
        token = self.g._token
        self.g._token = lambda f: (200, {**token(f)[1], "scope": ""})
        self.g.entrar(self.c, [emails_gov.LER])
        self.assertTrue(self.c.permite(LER_GMAIL))
        self.g.entrar(self.c)
        self.assertFalse(self.c.permite(LER_GMAIL))

    def test_o_gmail_que_o_google_deixou_de_permitir(self):
        self.c.salvar_cliente(CID, SEGREDO)
        self.g.entrar(self.c, [emails_gov.LER])
        self.g.deu_gmail = False
        e = self.recusa(emails_gov.PERMITIR, self.pedir, caminho=GMAIL + "/m1?format=full")
        self.assertEqual((e.login, e.depois, e.codigo, e.link), (True, False, 403, None))
        # o login continua para as planilhas
        self.assertEqual((self.c.conectado(), self.c.permite(LER_GMAIL), self.c.permite(G.DRIVE_FILE), self.c.publico()["vencido"]), (True, False, True, ""))

    def test_cada_recusa_do_gmail(self):
        self.entrar()
        do_gmail = GMAIL + "?q=x"
        self.g.erros = [(403, DESLIGADA)]
        e = self.recusa("Falta ativar a API do Gmail. Depois de ativar, espere alguns minutos e toque em Conferir agora.", self.pedir, caminho=do_gmail)
        self.assertEqual(e.link, ("Ativar a API", "https://console.cloud.google.com/flows/enableapi?apiid=gmail.googleapis.com"))
        for resposta, frase in ((erro(403, "forbidden"), "O Google não deixou ler o Gmail. Toque em Conferir agora para tentar de novo."),
                                (erro(400, "failedPrecondition", "Mail service not enabled"), "Essa conta do Google não tem o Gmail. Entre com a conta que recebe os e-mails."),
                                (erro(400, "invalidArgument", "Invalid query"), "O Google recusou (400). Toque em Conferir agora para tentar de novo.")):
            self.g.erros = [resposta]
            e = self.recusa(frase, self.pedir, caminho=do_gmail)
            self.assertEqual((e.login, e.depois), (False, False))
        self.g.erros = [erro(403, "rateLimitExceeded")] * 3
        self.assertTrue(self.recusa("O Google pediu para esperar um pouco.", self.pedir, caminho=do_gmail).depois)

    def test_qual_e_a_api_do_endereco(self):
        for url, api in ((emails_gov.GMAIL + "?q=sheets", "Gmail"), ("https://sheets.googleapis.com/v4/spreadsheets/abc", "Google Planilhas"),
                         ("https://www.googleapis.com/drive/v3/files?q=name='gmail'", "Google Drive"), ("https://www.googleapis.com/upload/drive/v3/files", "Google Drive")):
            self.assertEqual(G.APIS[G._api(url)], api, url)


if __name__ == "__main__":
    unittest.main()
