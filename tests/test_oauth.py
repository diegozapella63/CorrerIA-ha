"""oauth.py: o login do Claude e do Gemini (OAuth 2.1 com PKCE e registro dinâmico), com a aprovação no painel, o
token, a renovação, desconectar e os erros. Com um relógio de mentira para os prazos."""
import base64
import hashlib
import json
import os
import secrets
import unittest
import urllib.parse
from unittest import mock

from tests.base import pasta_temp
import oauth as O

BASE = "https://casa-exemplo.duckdns.org:8443"
VOLTA = "https://claude.ai/api/mcp/auth_callback"
ANA = {"id": "person.ana", "nome": "Ana"}


def gravar(caminho, texto):
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def pkce():
    v = secrets.token_urlsafe(48)
    return v, base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


class Relogio:
    def __init__(self):
        self.t = 1_800_000_000.0

    def __call__(self):
        return self.t


class TestOAuth(unittest.TestCase):
    def setUp(self):
        self.arq = os.path.join(pasta_temp(self), "mcp.json")
        self.avisos = []
        self.rel = Relogio()
        self.a = O.Autorizacao(self.arq, gravar, lambda *x: None, ao_pedir=self.avisos.append, relogio=self.rel)

    def cliente(self, **extra):
        return self.a.registrar({"client_name": "Claude", "redirect_uris": [VOLTA], "token_endpoint_auth_method": "none", **extra})

    def pedir(self, cid, desafio, ip="", **extra):
        q = {"response_type": "code", "client_id": cid, "redirect_uri": VOLTA, "code_challenge": desafio, "code_challenge_method": "S256",
             "state": "xyz", "scope": "casa", "resource": BASE + "/mcp", **extra}
        return self.a.pedir({k: [v] for k, v in q.items()}, BASE, ip=ip)

    def conectar(self):
        c = self.cliente()
        v, d = pkce()
        p = self.pedir(c["client_id"], d)
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        return c, self.a.trocar({"grant_type": "authorization_code", "code": code, "redirect_uri": VOLTA, "client_id": c["client_id"], "code_verifier": v})

    def test_metadados(self):
        self.assertEqual(O.Autorizacao.recurso(BASE)["resource"], BASE + "/mcp")
        self.assertEqual(O.Autorizacao.recurso(BASE)["authorization_servers"], [BASE])
        s = O.Autorizacao.servidor(BASE)
        self.assertEqual((s["issuer"], s["authorization_endpoint"], s["token_endpoint"], s["registration_endpoint"]),
                         (BASE, BASE + "/autorizar", BASE + "/token", BASE + "/registrar"))
        self.assertEqual(s["code_challenge_methods_supported"], ["S256"])
        self.assertIn("none", s["token_endpoint_auth_methods_supported"])

    def test_caminho_todo(self):
        c = self.cliente()
        self.assertTrue(c["client_id"].startswith("c-"))
        self.assertNotIn("client_secret", c, "cliente público")
        v, d = pkce()
        p = self.pedir(c["client_id"], d)
        self.assertRegex(p["codigo"], r"^\d{4}$")
        self.assertEqual(self.avisos, [p], "avisa no Home Assistant")
        self.assertEqual([(x["nome"], x["host"], x["codigo"]) for x in self.a.abertos()], [("Claude", "claude.ai", p["codigo"])])
        self.assertEqual(self.a.situacao(p["id"]), {"estado": "esperando"})
        self.a.decidir(p["id"], True, ANA)
        self.assertEqual(self.a.abertos(), [])
        s = self.a.situacao(p["id"])
        u = urllib.parse.urlparse(s["ir"])
        q = urllib.parse.parse_qs(u.query)
        self.assertEqual((s["estado"], f"{u.scheme}://{u.netloc}{u.path}", q["state"]), ("aprovado", VOLTA, ["xyz"]))
        tok = self.a.trocar({"grant_type": "authorization_code", "code": q["code"][0], "redirect_uri": VOLTA, "client_id": c["client_id"], "code_verifier": v})
        self.assertEqual((tok["token_type"], tok["expires_in"], tok["scope"]), ("Bearer", 3600, "casa"))
        con = self.a.conexao(tok["access_token"])
        self.assertEqual((con["nome"], con["pessoa"]), ("Claude", ANA))
        self.assertEqual([(x["nome"], x["pessoa"]) for x in self.a.conexoes()], [("Claude", "Ana")])
        with open(self.arq) as f:
            self.assertNotIn(tok["access_token"], f.read(), "os tokens ficam só como hash")
        with self.assertRaisesRegex(O.ErroOAuth, "inválido ou vencido"):
            self.a.trocar({"grant_type": "authorization_code", "code": q["code"][0], "redirect_uri": VOLTA, "client_id": c["client_id"], "code_verifier": v})

    def test_renovar_e_desconectar(self):
        c, tok = self.conectar()
        novo = self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": c["client_id"]})
        self.assertIsNone(self.a.conexao(tok["access_token"]), "o de antes não vale mais")
        self.assertTrue(self.a.conexao(novo["access_token"]))
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"]})
        self.assertEqual(e.exception.erro, "invalid_grant", "o de renovar também gira")
        self.rel.t += 3601
        self.assertIsNone(self.a.conexao(novo["access_token"]), "o de acesso vence em 1 hora")
        mais = self.a.trocar({"grant_type": "refresh_token", "refresh_token": novo["refresh_token"]})
        self.assertTrue(self.a.conexao(mais["access_token"]))
        self.a.desconectar(self.a.conexoes()[0]["id"])
        self.assertIsNone(self.a.conexao(mais["access_token"]))
        self.assertEqual(self.a.conexoes(), [])
        with self.assertRaises(LookupError):
            self.a.desconectar("x")

    def test_quem_saiu_da_casa_nao_entra_mais(self):
        # 1.158.0: a conexão seguia valendo depois que a pessoa saía do Home Assistant
        fora = []
        self.a.saiu = lambda p: bool(p) and p["id"] in fora
        c, tok = self.conectar()
        self.assertTrue(self.a.conexao(tok["access_token"]))
        self.assertNotIn("saiu", self.a.conexoes()[0])
        fora.append(ANA["id"])
        self.assertIsNone(self.a.conexao(tok["access_token"]), "a chave não entra")
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": c["client_id"]})
        self.assertEqual((e.exception.erro, str(e.exception)), ("invalid_grant", "Quem aprovou esta conexão não está mais no Home Assistant. Conecte de novo."))
        self.assertTrue(self.a.conexoes()[0]["saiu"], "a tela mostra, com o Desconectar")
        fora.clear()
        self.assertTrue(self.a.conexao(tok["access_token"]), "voltou para a casa: a mesma conexão vale")
        self.assertTrue(self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"]})["access_token"])
        # desconectada enquanto a casa respondia
        c, tok = self.conectar()
        self.a.saiu = lambda p: [self.a.desconectar(x) for x in list(self.a._ler()["conexoes"])] and False
        self.assertIsNone(self.a.conexao(tok["access_token"]))

    def test_recusar_e_vencer(self):
        c = self.cliente()
        _, d = pkce()
        p = self.pedir(c["client_id"], d)
        self.a.decidir(p["id"], False, ANA)
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)
        self.assertEqual((q["error"], q["state"]), (["access_denied"], ["xyz"]))
        p = self.pedir(c["client_id"], d)
        self.rel.t += 601
        self.assertEqual(self.a.situacao(p["id"]), {"estado": "vencido"})
        self.assertEqual(self.a.abertos(), [])
        with self.assertRaises(LookupError):
            self.a.decidir(p["id"], True, ANA)

    def test_erros_do_pedido(self):
        c = self.cliente()
        _, d = pkce()
        with self.assertRaises(O.ErroOAuth) as e:
            self.pedir("c-nao-existe", d)
        self.assertIsNone(e.exception.ir, "cliente desconhecido: mostra o erro, sem voltar")
        with self.assertRaises(O.ErroOAuth) as e:
            self.pedir(c["client_id"], d, redirect_uri="https://outro.exemplo/volta")
        self.assertIsNone(e.exception.ir, "endereço de retorno diferente: não volta para ele")
        for extra, erro in (({"code_challenge_method": "plain"}, "invalid_request"), ({"code_challenge": ""}, "invalid_request"),
                            ({"response_type": "token"}, "unsupported_response_type"), ({"resource": BASE + "/outro"}, "invalid_target")):
            with self.assertRaises(O.ErroOAuth) as e:
                self.pedir(c["client_id"], d, **extra)
            self.assertEqual(e.exception.erro, erro)
            self.assertTrue(e.exception.ir.startswith(VOLTA + "?error=" + erro), "volta para o Claude com o erro")
        # a revisão: no máximo 2 esperando de um mesmo endereço; os outros endereços continuam pedindo (antes, 5 pedidos de
        # qualquer um travavam o conector do dono por 10 minutos)
        for _ in range(2):
            self.pedir(c["client_id"], d, ip="203.0.113.9")
        with self.assertRaises(O.ErroOAuth) as e:
            self.pedir(c["client_id"], d, ip="203.0.113.9")
        self.assertEqual(e.exception.erro, "temporarily_unavailable", "no máximo 2 do mesmo endereço")
        self.assertEqual(self.pedir(c["client_id"], d, ip="198.51.100.4")["ip"], "198.51.100.4")
        for _ in range(O.MAX_PEDIDOS - 3):
            self.pedir(c["client_id"], d)
        with self.assertRaises(O.ErroOAuth) as e:
            self.pedir(c["client_id"], d, ip="198.51.100.77")
        self.assertEqual(e.exception.erro, "temporarily_unavailable", f"no máximo {O.MAX_PEDIDOS} esperando")

    def test_erros_do_token(self):
        c = self.cliente()
        v, d = pkce()
        p = self.pedir(c["client_id"], d)
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        base = {"grant_type": "authorization_code", "code": code, "redirect_uri": VOLTA, "client_id": c["client_id"], "code_verifier": v}
        with self.assertRaisesRegex(O.ErroOAuth, "code_verifier"):
            self.a.trocar(dict(base, code_verifier=pkce()[0]))
        p = self.pedir(c["client_id"], d)
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        outro = self.cliente()
        with self.assertRaisesRegex(O.ErroOAuth, "não é deste cliente"):
            self.a.trocar(dict(base, code=code, client_id=outro["client_id"]))
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.trocar({"grant_type": "password"})
        self.assertEqual(e.exception.erro, "unsupported_grant_type")
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.trocar({"grant_type": "authorization_code", "client_id": "c-x"})
        self.assertEqual((e.exception.erro, e.exception.status), ("invalid_client", 401))
        p = self.pedir(c["client_id"], d)
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        self.rel.t += 301
        with self.assertRaisesRegex(O.ErroOAuth, "vencido"):
            self.a.trocar(dict(base, code=code))

    def test_cliente_com_segredo_e_localhost(self):
        c = self.a.registrar({"client_name": "Gemini", "redirect_uris": ["http://localhost:7777/callback"], "token_endpoint_auth_method": "client_secret_basic"})
        self.assertTrue(c["client_secret"])
        v, d = pkce()
        p = self.a.pedir({"response_type": ["code"], "client_id": [c["client_id"]], "redirect_uri": ["http://localhost:51234/callback"],
                          "code_challenge": [d], "code_challenge_method": ["S256"]}, BASE)
        self.assertEqual(p["host"], "localhost", "no localhost, a porta pode mudar")
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        basic = "Basic " + base64.b64encode(f"{c['client_id']}:errado".encode()).decode()
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.trocar({"grant_type": "authorization_code", "code": code, "code_verifier": v}, basic)
        self.assertEqual(e.exception.status, 401)
        basic = "Basic " + base64.b64encode(f"{c['client_id']}:{c['client_secret']}".encode()).decode()
        p = self.a.pedir({"response_type": ["code"], "client_id": [c["client_id"]], "code_challenge": [d], "code_challenge_method": ["S256"]}, BASE)
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        tok = self.a.trocar({"grant_type": "authorization_code", "code": code, "code_verifier": v}, basic)
        self.assertEqual(self.a.conexao(tok["access_token"])["nome"], "Gemini")
        # a revisão: sem o segredo (ou sem o client_id), o código e a renovação do cliente confidencial não valem
        for sem in ({"client_id": c["client_id"]}, {}):
            with self.assertRaises(O.ErroOAuth) as e:
                self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], **sem})
            self.assertEqual((e.exception.erro, e.exception.status), ("invalid_client", 401), sem)
            p = self.a.pedir({"response_type": ["code"], "client_id": [c["client_id"]], "code_challenge": [d], "code_challenge_method": ["S256"]}, BASE)
            self.a.decidir(p["id"], True, ANA)
            code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
            with self.assertRaises(O.ErroOAuth) as e:
                self.a.trocar({"grant_type": "authorization_code", "code": code, "code_verifier": v, **sem})
            self.assertEqual(e.exception.status, 401, sem)
        tok = self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_secret": c["client_secret"]})
        self.assertEqual(self.a.conexao(tok["access_token"])["nome"], "Gemini", "com o segredo, a renovação vale")

    def test_registro_valida_e_tem_limite(self):
        for corpo in ({}, {"redirect_uris": []}, {"redirect_uris": ["http://claude.ai/volta"]}, {"redirect_uris": ["https://x/#y"]},
                      {"redirect_uris": [VOLTA], "token_endpoint_auth_method": "private_key_jwt"}, {"redirect_uris": [VOLTA], "grant_types": ["implicit"]}):
            with self.assertRaises(O.ErroOAuth):
                self.a.registrar(corpo)
        self.assertEqual(self.a.registrar({"redirect_uris": [VOLTA], "client_name": "<b>X</b>"})["client_name"], "bX/b")
        self.assertEqual(self.a.registrar({"redirect_uris": [VOLTA]})["client_name"], "claude.ai", "sem nome: o endereço de volta")
        self.conectar()
        for _ in range(60):
            self.cliente()
        with open(self.arq) as f:
            d = json.load(f)
        self.assertEqual(len(d["clientes"]), 50)
        self.assertEqual(len(self.a.conexoes()), 1, "o cliente com conexão fica")

    def test_1_158_dez_registros_por_minuto_de_cada_endereco(self):
        """CO-F10: para se registrar não precisa de login: até 10 por minuto de cada endereço, e o dos outros não conta."""
        corpo = {"client_name": "Claude", "redirect_uris": [VOLTA]}
        for _ in range(10):
            self.a.registrar(corpo, ip="203.0.113.7")
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.registrar(corpo, ip="203.0.113.7")
        self.assertEqual((e.exception.status, e.exception.erro), (429, "temporarily_unavailable"))
        self.assertIn("Espere um minuto", e.exception.descricao)
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.registrar({}, ip="203.0.113.7")
        self.assertEqual(e.exception.erro, "invalid_redirect_uri", "o pedido errado continua com a frase dele")
        self.a.registrar(corpo, ip="198.51.100.9")
        self.rel.t += 61
        self.a.registrar(corpo, ip="203.0.113.7")
        self.assertEqual(list(self.a.registros), ["203.0.113.7"], "o endereço parado sai da memória")

    def test_1_158_o_pedido_a_espera_nao_cai_com_os_registros_dos_outros(self):
        """CO-F10: 60 registros seguidos tiravam da lista o cliente de quem esperava a aprovação, e a conexão não terminava."""
        muitos = lambda: [self.cliente(redirect_uris=["https://mal.exemplo.net/volta"]) for _ in range(60)]  # noqa: E731
        c = self.cliente()
        v, d = pkce()
        p = self.pedir(c["client_id"], d)
        muitos()
        self.assertEqual([x["nome"] for x in self.a.abertos()], ["Claude"])
        self.a.decidir(p["id"], True, ANA)
        muitos()  # aprovado, com o código por trocar
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        tok = self.a.trocar({"grant_type": "authorization_code", "code": code, "redirect_uri": VOLTA, "client_id": c["client_id"], "code_verifier": v})
        self.assertEqual(self.a.conexao(tok["access_token"])["nome"], "Claude")
        # o recusado não segura o lugar
        r = self.cliente()
        self.a.decidir(self.pedir(r["client_id"], d)["id"], False, ANA)
        muitos()
        with open(self.arq, encoding="utf-8") as f:
            clientes = json.load(f)["clientes"]
        self.assertEqual((len(clientes), c["client_id"] in clientes, r["client_id"] in clientes), (O.MAX_CLIENTES, True, False))

    def test_1_158_o_endereco_de_quem_pede_em_letras_comuns(self):
        """CO-F10: o endereço é o que a pessoa confere: um claude.ai com o «a» de outro alfabeto não pode parecer o de verdade."""
        falso = "https://cl\u0430ude.ai/volta"
        c = self.cliente(redirect_uris=[falso])
        self.assertEqual(self.pedir(c["client_id"], pkce()[1], redirect_uri=falso)["host"], "xn--clude-5ve.ai")
        self.assertEqual([x["host"] for x in self.a.abertos()], ["xn--clude-5ve.ai"], "e na tela também")
        for u, host in ((VOLTA, "claude.ai"), ("http://localhost:7777/x", "localhost"), ("http://[::1]:7777/x", "::1"),
                        ("https://a..b/x", "a..b"), ("https://\u0430..b/x", "\\u0430..b")):
            self.assertEqual(O._host(u), host, u)

    def test_limites_e_casos_raros(self):
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.registrar(["não é um objeto"])
        self.assertEqual(e.exception.erro, "invalid_client_metadata")
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.registrar({"redirect_uris": ["https://[::1/volta"]})
        self.assertEqual(e.exception.erro, "invalid_redirect_uri", "endereço que nem se lê")
        self.assertEqual(self.a.situacao("nao-existe"), {"estado": "vencido"})
        # localhost: a porta pode mudar, o caminho não
        c = self.a.registrar({"client_name": "Local", "redirect_uris": ["http://localhost:7777/callback"]})
        _, d = pkce()
        with self.assertRaises(O.ErroOAuth) as e:
            self.a.pedir({"response_type": ["code"], "client_id": [c["client_id"]], "redirect_uri": ["http://localhost:7777/outro"],
                          "code_challenge": [d], "code_challenge_method": ["S256"]}, BASE)
        self.assertIsNone(e.exception.ir)
        # Basic quebrado: base64 sem o fim ou que não é texto
        for basic in ("Basic YQ", "Basic //4="):
            with self.assertRaises(O.ErroOAuth) as e:
                self.a.trocar({"grant_type": "authorization_code"}, basic)
            self.assertEqual((e.exception.erro, e.exception.status), ("invalid_client", 401), basic)
        # o aviso no Home Assistant que falha não impede o pedido
        log = []
        a = O.Autorizacao(os.path.join(pasta_temp(self), "mcp.json"), gravar, lambda *x: log.append(x), ao_pedir=lambda p: 1 / 0, relogio=self.rel)
        cli = a.registrar({"redirect_uris": [VOLTA]})
        p = a.pedir({"response_type": ["code"], "client_id": [cli["client_id"]], "redirect_uri": [VOLTA], "code_challenge": [d],
                     "code_challenge_method": ["S256"]}, BASE)
        self.assertEqual(a.situacao(p["id"]), {"estado": "esperando"})
        self.assertTrue(any("Não consegui avisar" in x[0] for x in log))

    def test_limpa_pedidos_e_codigos_velhos(self):
        c = self.cliente()
        _, d = pkce()
        velho = self.pedir(c["client_id"], d)
        aprovado = self.pedir(c["client_id"], d)
        self.a.decidir(aprovado["id"], True, ANA)
        self.assertEqual(len(self.a.codigos), 1)
        self.rel.t += O.PEDIDO_VALE + 121
        self.assertEqual(self.a.abertos(), [])
        self.assertNotIn(velho["id"], self.a.pedidos, "o pedido velho sai da memória")
        self.assertEqual(self.a.codigos, {}, "e o código vencido também")

    def test_limite_de_clientes_e_de_conexoes(self):
        from unittest import mock
        with mock.patch.object(O, "MAX_CLIENTES", 2):
            self.conectar()
            self.conectar()
            with self.assertRaises(O.ErroOAuth) as e:
                self.cliente()
            self.assertEqual((e.exception.erro, e.exception.status), ("temporarily_unavailable", 503), "todos com conexão: não tira nenhum")
        with mock.patch.object(O, "MAX_CONEXOES", 2):
            self.rel.t += 10
            _, tok = self.conectar()
            ids = [x["id"] for x in self.a.conexoes()]
            self.assertEqual(len(ids), 2, "fica nas mais usadas")
            self.assertTrue(self.a.conexao(tok["access_token"]), "a nova fica")

    def test_esquecer_tudo(self):
        _, tok = self.conectar()
        self.a.esquecer_tudo()
        self.assertIsNone(self.a.conexao(tok["access_token"]))

    def test_pagina(self):
        h = O.pagina("Conectar", "<h1>Oi</h1>")
        self.assertIn("<title>Conectar · CorrerIA</title>", h)
        self.assertIn('lang="pt-BR"', h)



DOC = "https://ia-exemplo.com/oauth/cliente.json"


class TestCIMD(unittest.TestCase):
    """1.11.0: o client_id que é um endereço (Client ID Metadata Document): o CorrerIA lê o documento do cliente nele, sem
    registro; o resto (o código, a aprovação, o token) é igual."""

    def setUp(self):
        self.arq = os.path.join(pasta_temp(self), "mcp.json")
        self.rel = Relogio()
        self.lidos, self.log = [], []
        self.doc = {"client_id": DOC, "client_name": "IA de exemplo", "redirect_uris": [VOLTA], "token_endpoint_auth_method": "none"}
        self.a = O.Autorizacao(self.arq, gravar, lambda *x: self.log.append(x), relogio=self.rel, buscar=self.buscar)

    def buscar(self, url):
        self.lidos.append(url)
        if isinstance(self.doc, Exception):
            raise self.doc
        return self.doc if isinstance(self.doc, bytes) else json.dumps(self.doc).encode()

    def pedir(self, cid=DOC, **extra):
        v, d = pkce()
        q = {"response_type": "code", "client_id": cid, "redirect_uri": VOLTA, "code_challenge": d, "code_challenge_method": "S256",
             "state": "s1", **extra}
        return v, self.a.pedir({k: [x] for k, x in q.items()}, BASE)

    def test_o_servidor_diz_que_aceita(self):
        self.assertIs(O.Autorizacao.servidor(BASE)["client_id_metadata_document_supported"], True)

    def test_caminho_todo_sem_registro(self):
        v, p = self.pedir()
        self.assertEqual((p["nome"], p["host"]), ("IA de exemplo", "claude.ai"))
        self.assertEqual(self.lidos, [DOC])
        self.a.decidir(p["id"], True, ANA)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        tok = self.a.trocar({"grant_type": "authorization_code", "code": code, "redirect_uri": VOLTA, "client_id": DOC, "code_verifier": v})
        self.assertEqual(self.a.conexao(tok["access_token"])["nome"], "IA de exemplo")
        ren = self.a.trocar({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"], "client_id": DOC})
        self.assertIsNotNone(self.a.conexao(ren["access_token"]), "renova pelo mesmo endereço")

    def test_1_158_o_documento_novo_conta_como_um_registro(self):
        """CO-F10: cada endereço novo é um cliente novo, e o CorrerIA sai para a internet para ler: conta no limite."""
        def ler(n):
            cid = f"https://ia.exemplo.com/{n}.json"
            self.doc = {**self.doc, "client_id": cid}
            _, d = pkce()
            q = {"response_type": "code", "client_id": cid, "redirect_uri": VOLTA, "code_challenge": d, "code_challenge_method": "S256"}
            return self.a.pedir(q, BASE, ip="203.0.113.7")
        for n in range(10):
            p = ler(n)
            self.a.decidir(p["id"], False, ANA)
        with self.assertRaises(O.ErroOAuth) as e:
            ler("mais")
        self.assertEqual((e.exception.status, len(self.lidos)), (429, 10), "e nem lê o documento")
        self.assertEqual(ler(0)["nome"], "IA de exemplo", "o que já foi lido não conta")

    def test_le_de_novo_depois_de_um_dia(self):
        self.pedir()
        self.pedir()
        self.assertEqual(len(self.lidos), 1, "no mesmo dia, o que já foi lido")
        self.rel.t += O.CIMD_VALE + 1
        self.doc["client_name"] = "IA de exemplo 2"
        _, p = self.pedir()
        self.assertEqual((len(self.lidos), p["nome"]), (2, "IA de exemplo 2"))
        self.rel.t += O.CIMD_VALE + 1
        self.doc = O.ErroOAuth("invalid_client", "Não consegui ler o documento do cliente.")
        _, p = self.pedir()
        self.assertEqual(p["nome"], "IA de exemplo 2", "sem conseguir ler de novo, vale o que já foi lido")
        self.assertTrue(any("não consegui ler de novo" in " ".join(map(str, x)) for x in self.log))

    def test_documentos_que_nao_valem(self):
        casos = [
            ({**self.doc, "client_id": "https://outro.com/x.json"}, "não é deste endereço"),
            ({**self.doc, "token_endpoint_auth_method": "client_secret_post"}, "só cliente público"),
            ({**self.doc, "client_secret": "abc"}, "só cliente público"),
            ({**self.doc, "redirect_uris": ["http://golpe.com/volta"]}, "redirect_uris"),
            ({**self.doc, "redirect_uris": []}, "redirect_uris"),
            ([DOC], "não é deste endereço"),
            (b"<html>", "não é um JSON"),
            (O.ErroOAuth("invalid_client", "Não consegui ler o documento do cliente."), "Não consegui ler"),
        ]
        for doc, erro in casos:
            with self.subTest(erro=erro):
                self.doc = doc
                with self.assertRaisesRegex(O.ErroOAuth, erro):
                    self.pedir()
        self.doc = {**self.doc_bom(), "redirect_uris": ["https://claude.ai/outra"]}
        with self.assertRaisesRegex(O.ErroOAuth, "diferente do registrado"):
            self.pedir()

    def doc_bom(self):
        return {"client_id": DOC, "client_name": "", "redirect_uris": [VOLTA]}

    def test_so_endereco_de_verdade_vira_documento(self):
        for cid in ("http://ia-exemplo.com/c.json", "https://ia-exemplo.com", "https://ia-exemplo.com/", "https://ia-exemplo.com/a/../b",
                    "https://ia-exemplo.com/c.json#x", "https://eu:senha@ia-exemplo.com/c.json", "c-qualquer"):
            with self.subTest(cid=cid), self.assertRaisesRegex(O.ErroOAuth, "não está registrado"):
                self.pedir(cid)
        self.assertEqual(self.lidos, [], "nada foi baixado")
        self.doc = self.doc_bom()
        _, p = self.pedir()
        self.assertEqual(p["nome"], "ia-exemplo.com", "sem nome, o do endereço")


class Resposta:
    def __init__(self, corpo):
        self.corpo = corpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self, n):
        return self.corpo[:n]


class TestBuscarCIMD(unittest.TestCase):
    """buscar_cimd: só um endereço da internet (nada da rede da casa), até 5 KB, sem redirecionar."""

    def ips(self, *ips):
        return mock.patch.object(O.socket, "getaddrinfo", return_value=[(2, 1, 6, "", (ip, 443)) for ip in ips])

    def test_le_o_documento(self):
        with self.ips("93.184.216.34"), mock.patch.object(O.urllib.request.OpenerDirector, "open", return_value=Resposta(b'{"a": 1}')) as ab:
            self.assertEqual(O.buscar_cimd(DOC), b'{"a": 1}')
        self.assertEqual(ab.call_args.kwargs["timeout"], 5)

    def test_nada_da_rede_da_casa(self):
        for ip in ("127.0.0.1", "192.168.0.10", "10.0.0.2", "169.254.169.254", "::1", "fe80::1%eth0"):
            with self.subTest(ip=ip), self.ips("93.184.216.34", ip), self.assertRaisesRegex(O.ErroOAuth, "não é da internet"):
                O.buscar_cimd(DOC)

    def test_erros(self):
        with mock.patch.object(O.socket, "getaddrinfo", side_effect=OSError("sem nome")), self.assertRaisesRegex(O.ErroOAuth, "Não achei"):
            O.buscar_cimd(DOC)
        with self.ips("93.184.216.34"), mock.patch.object(O.urllib.request.OpenerDirector, "open", side_effect=OSError("recusou")), \
                self.assertRaisesRegex(O.ErroOAuth, "Não consegui ler"):
            O.buscar_cimd(DOC)
        with self.ips("93.184.216.34"), mock.patch.object(O.urllib.request.OpenerDirector, "open", return_value=Resposta(b"x" * (O.CIMD_MAX + 9))), \
                self.assertRaisesRegex(O.ErroOAuth, "grande demais"):
            O.buscar_cimd(DOC)

    def test_conecta_no_ip_conferido_e_so_na_443(self):
        """A revisão: o pedido vai ao IP que foi conferido, sem perguntar o nome de novo (DNS rebinding); outra porta, não."""
        with self.ips("93.184.216.34"), mock.patch.object(O.socket, "create_connection", side_effect=OSError("recusou")) as cc, \
                self.assertRaisesRegex(O.ErroOAuth, "Não consegui ler"):
            O.buscar_cimd(DOC)
        self.assertEqual(cc.call_args.args[0], ("93.184.216.34", 443))
        with self.assertRaisesRegex(O.ErroOAuth, "porta 443"):
            O.buscar_cimd("https://cliente.exemplo:8443/cimd.json")

    def test_tenta_cada_endereco_conferido(self):
        """1.160.0: numa casa sem IPv6, o primeiro endereço não liga; o segundo, sim (antes, só o primeiro)."""
        ligou = []

        def liga(end, *r):
            ligou.append(end)
            raise OSError("sem rota")
        with self.ips("2606:2800:220:1::1", "93.184.216.34"), mock.patch.object(O.socket, "create_connection", side_effect=liga), \
                self.assertRaisesRegex(O.ErroOAuth, "Não consegui ler"):
            O.buscar_cimd(DOC)
        self.assertEqual(ligou, [("2606:2800:220:1::1", 443), ("93.184.216.34", 443)])
        with mock.patch.object(O.socket, "create_connection", side_effect=[OSError("sem rota"), "ligado"]) as cc:
            self.assertEqual(O._ligar(["2606:2800:220:1::1", "93.184.216.34"], 443, 5), "ligado")
        self.assertEqual(cc.call_args.args, (("93.184.216.34", 443), 5))

    def test_nao_redireciona(self):
        self.assertIsNone(O._SemRedirecionar().redirect_request(None, None, 302, "Found", {}, "https://outro.com"))


if __name__ == "__main__":
    unittest.main()
