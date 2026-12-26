"""1.166.0: a IA conectada em Só ver (CO-R41), que lê e não muda nada por nenhum caminho (a lista, a chamada, a lista de pedidos,
o vídeo na TV, a pergunta à IA de um app, o token renovado), e o Desconectar todas (CO-R42). Os apps, o Home Assistant e as
pessoas são de mentira (Ana administra, Beto não)."""
import json
import os
import unittest
import urllib.parse
from unittest import mock

from tests import test_oauth as TO, test_servidor as TS
from tests.base import AppFalso, ServidorFalso, FERRAMENTAS_FALSAS, diz_quem_administra, pasta_temp
from tests.test_mcp import rpc
import apps as A
import ferramentas as F
import mcp as M

S = TS.S
VER = {"pessoa": {"id": "person.ana", "nome": "Ana"}, "cliente": "Claude", "so_ver": True}
MUDAR = {**VER, "so_ver": False}
SEM_DIZER = {"nome": "arrumar", "titulo": "Arrumar", "descricao": "Arruma a casa.", "entrada": {"type": "object", "properties": {}}}


class NoProtocolo(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.app = AppFalso("GerencIA", FERRAMENTAS_FALSAS + [SEM_DIZER])
        self.addCleanup(self.app.fechar)
        self.app.publicar(self.share, "gerencia")
        self.antigo = ServidorFalso({"/api/integracao/conversa": (200, {"resposta": "Anotado."})})  # um app que só conversa
        self.addCleanup(self.antigo.fechar)
        self.publicar_antigo()
        self.gravados = []
        self.s = M.Servidor(F.Ferramentas(A.Apps(self.share, print, cache=0), print), "1.166.0", "Base.", ao_gravar=lambda *a: self.gravados.append(a))

    def publicar_antigo(self):
        os.makedirs(os.path.join(self.share, "memoria"))
        with open(os.path.join(self.share, "memoria", "correria.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "memoria", "nome": "MemorIA", "assunto": "as notas", "url": self.antigo.url, "chave": "chave-" + "x" * 30, "versao": "1.0.0",
                       "rota": "/api/integracao/conversa"}, f)

    def nomes(self, quem):
        return [t["name"] for t in self.s.tratar(rpc("tools/list"), quem)["result"]["tools"]]

    def chamar(self, quem, nome, **args):
        return self.s.tratar(rpc("tools/call", {"name": nome, "arguments": args}), quem)["result"]

    def test_a_lista_so_com_as_que_leem(self):
        self.assertEqual(self.nomes(MUDAR), ["gerencia_resumo", "gerencia_lancar", "gerencia_apagar", "gerencia_arrumar", "memoria_perguntar"])
        self.assertEqual(self.nomes(VER), ["gerencia_resumo"], "sem a que não diz se grava e sem a pergunta à IA do app, que pode gravar lá")
        self.assertEqual(self.nomes({**VER, "so_ver": "sim"}), self.nomes(MUDAR), "só o verdadeiro liga o Só ver")

    def test_a_chamada_direta_para_aqui(self):
        """A IA guardou a lista de antes da troca e chama do mesmo jeito: nada chega ao app, e ela sabe o que dizer."""
        for nome, args in (("gerencia_lancar", {"descricao": "Feira", "valor": 12}), ("gerencia_apagar", {"id": "l1"}), ("gerencia_arrumar", {}),
                           ("memoria_perguntar", {"pergunta": "Anota o leite"})):
            r = self.chamar(VER, nome, **args)
            self.assertEqual(r, {"content": [{"type": "text", "text": M.SO_VER}], "isError": True}, nome)
        self.assertEqual((self.app.feitos, self.antigo.pedidos), ([], []), "nada chegou aos apps")
        self.assertEqual([g[1]["id"] for g in self.gravados], ["gerencia_lancar", "gerencia_apagar", "gerencia_arrumar", "memoria_perguntar"], "o registro guarda o que ela tentou")
        for diz in ("lê e não muda nada", "na Conversa do CorrerIA", "Configurações › MCP"):
            self.assertIn(diz, M.SO_VER)
        self.assertEqual(self.chamar(VER, "gerencia_resumo")["isError"], False)
        self.assertEqual(self.chamar(MUDAR, "gerencia_lancar", descricao="Feira", valor=12)["isError"], False)

    def test_uma_lista_de_pedidos(self):
        pedidos = [rpc("tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Feira", "valor": 12}}, 1),
                   rpc("tools/call", {"name": "gerencia_resumo"}, 2), rpc("tools/list", mid=3),
                   rpc("tools/call", {"name": "gerencia_apagar", "arguments": {"id": "l1"}}, None)]
        st, r = self.s.http(json.dumps(pedidos).encode(), VER)
        self.assertEqual((st, [x["id"] for x in r]), (200, [1, 2, 3]))
        self.assertEqual((r[0]["result"]["isError"], r[1]["result"]["isError"], [t["name"] for t in r[2]["result"]["tools"]]), (True, False, ["gerencia_resumo"]))
        self.assertEqual([c["nome"] for c in self.app.feitos], ["resumo"], "nem a que veio sem id, que não tem resposta")

    def test_o_inicio_diz_que_e_so_ver(self):
        inicio = lambda quem: self.s.tratar(rpc("initialize"), quem)["result"]["instructions"]
        self.assertTrue(inicio(VER).startswith("Esta conexão é de Só ver"))
        self.assertIn("Base.", inicio(VER))
        self.assertNotIn("Só ver", inicio(MUDAR))


class NaAutorizacao(unittest.TestCase):
    """No mcp.json: a escolha vai do pedido ao token e fica na conexão, também quando o token renova."""
    setUp, cliente, pedir = TO.TestOAuth.setUp, TO.TestOAuth.cliente, TO.TestOAuth.pedir

    def conectar_com(self, **escolha):
        c = self.cliente()
        v, d = TO.pkce()
        p = self.pedir(c["client_id"], d)
        self.a.decidir(p["id"], True, TO.ANA, **escolha)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(self.a.situacao(p["id"])["ir"]).query)["code"][0]
        return self.a.trocar({"grant_type": "authorization_code", "code": code, "redirect_uri": TO.VOLTA, "client_id": c["client_id"], "code_verifier": v})

    def so_ver(self, tok):
        return self.a.conexao(tok["access_token"]).get("so_ver") is True

    def test_do_pedido_ao_token_renovado(self):
        ver, mudar = self.conectar_com(so_ver=True), self.conectar_com()
        self.assertEqual((self.so_ver(ver), self.so_ver(mudar)), (True, False), "sem escolher, Ver e mudar")
        self.rel.t += 3601
        novo = self.a.trocar({"grant_type": "refresh_token", "refresh_token": ver["refresh_token"]})
        self.assertTrue(self.so_ver(novo), "o token renovado continua em Só ver")
        self.assertEqual(sorted(c.get("so_ver", False) for c in self.a.conexoes()), [False, True])

    def test_trocar_a_escolha_de_uma_conectada(self):
        tok = self.conectar_com()
        cid = self.a.conexoes()[0]["id"]
        self.a.escolher(cid, True)
        self.assertTrue(self.so_ver(tok), "vale no pedido seguinte, com o mesmo token")
        with mock.patch.object(self.a, "_salvar") as salvar:
            self.a.escolher(cid, True)
            self.assertFalse(salvar.called, "a mesma escolha não grava de novo")
        self.a.escolher(cid, False)
        self.assertFalse(self.so_ver(tok))
        with open(self.arq, encoding="utf-8") as f:
            self.assertNotIn("so_ver", f.read(), "Ver e mudar é a conexão de sempre, sem o campo")
        with self.assertRaisesRegex(LookupError, "não existe mais"):
            self.a.escolher("x-nada", True)

    def test_esquecer_tudo_diz_quantas_eram(self):
        a, b = self.conectar_com(), self.conectar_com(so_ver=True)
        p = self.pedir(self.cliente()["client_id"], TO.pkce()[1])
        self.assertEqual(self.a.esquecer_tudo(), 2)
        self.assertEqual((self.a.conexoes(), self.a.abertos(), self.a.conexao(a["access_token"]), self.a.conexao(b["access_token"])), ([], [], None, None))
        self.assertNotEqual(self.a.situacao(p["id"]).get("estado"), "esperando", "o pedido em aberto sai junto")
        self.assertEqual(self.a.esquecer_tudo(), 0)


class PelaPorta(TS.Base):
    """Pelo caminho inteiro: o pedido, a aprovação na tela, o token e o /mcp, com todas as ferramentas ligadas."""
    j, conectar, mcp = TS.TestMcpHttp.j, TS.TestMcpHttp.conectar, TS.TestMcpHttp.mcp

    def setUp(self):
        super().setUp()
        S._pessoas_cache.update(t=0, v=None)  # as pessoas da casa valem 60 s: as deste teste não passam para o seguinte
        self.addCleanup(S._pessoas_cache.update, t=0, v=None)
        for classe, nome in ((S.Webhook, "url"), (S.Tela, "url_tela")):
            srv = S.ServidorWebhook(("127.0.0.1", 0), classe)
            TS.threading.Thread(target=srv.serve_forever, daemon=True).start()
            self.addCleanup(srv.server_close)
            self.addCleanup(srv.shutdown)
            setattr(self, nome, f"http://127.0.0.1:{srv.server_address[1]}")
        self.app = AppFalso("GerencIA")
        self.addCleanup(self.app.fechar)
        self.app.publicar(S.SHARE_DIR, "gerencia")
        S.salvar_config({"mcp": True, "rondas_on": True, "quadros_on": True})
        ana = {"entity_id": "person.ana", "state": "home", "attributes": {"friendly_name": "Ana", "user_id": "u-ana"}}
        self.ha = ServidorFalso({"/api/states": (200, [ana]), "/api/conversation/process": (200, {"response": {"response_type": "action_done"}})})
        self.addCleanup(self.ha.fechar)
        # a casa (o Home Assistant), o YouTube e o Gemini Notebook ligados: as ferramentas deles também entram
        for alvo, nome, valor in ((S, "TOKEN", "t"), (S, "HA_API", self.ha.url + "/api"), (S, "youtube_ligado", lambda *a: True), (S, "notebook_ligado", lambda *a: True),
                                  (S.NB, "enviar_on", lambda *a: True)):
            p = mock.patch.object(alvo, nome, valor)
            p.start()
            self.addCleanup(p.stop)
        diz_quem_administra(self, S)

    def post(self, rota, corpo, quem="u-ana"):
        return self.j(self.url_tela + rota, "POST", corpo, {"X-Remote-User-Id": quem})

    def nomes(self, tok):
        st, r = self.mcp(tok, "tools/list")
        self.assertEqual(st, 200, r)
        return [t["name"] for t in r["result"]["tools"]]

    def test_todas_as_que_mudam_ficam_de_fora(self):
        """A lista do Só ver é a inteira sem as que mudam, e cada uma dessas, chamada direto, nem começa."""
        tok = self.conectar(so_ver=True)
        todas = S.FERR.todas()
        mudam = [f for f in todas if M.muda(f)]
        self.assertEqual({f["id"] for f in mudam}, {"gerencia_lancar", "gerencia_apagar", "casa_comando", "casa_avisar", "youtube_tocar", "correria_esquecer", "correria_mudar_quadro",
                                                   "correria_mudar_opcoes", "correria_editar_ronda", "correria_fazer_backup", "correria_notebook_guardar"},
                         "uma ferramenta nova que muda algo entra aqui (o grava, o apaga ou o age dela)")
        nomes = self.nomes(tok)
        self.assertEqual(nomes, [f["id"] for f in todas if f not in mudam])
        self.assertGreaterEqual(set(nomes), {"gerencia_resumo", "casa_estado", "correria_rondas", "correria_quadro", "correria_opcoes"})
        with mock.patch.object(S.FERR, "usar", side_effect=AssertionError("não devia chegar aqui")):
            for f in mudam:
                st, r = self.mcp(tok, "tools/call", {"name": f["id"], "arguments": {}})
                self.assertEqual((st, r["result"]["isError"], r["result"]["content"][0]["text"]), (200, True, M.SO_VER), f["id"])
        self.assertEqual(self.app.feitos, [])
        reg = [x for x in self.registro() if x[2].endswith("Não fiz: está em Só ver")]
        self.assertEqual(len(reg), len(mudam), "as Últimas mudanças guardam cada tentativa")
        self.assertIn(("erro", "Claude · Ana", "Lançar gasto · Não fiz: está em Só ver"), reg)
        self.assertEqual(self.mcp(tok, "tools/call", {"name": "gerencia_resumo", "arguments": {}})[1]["result"]["isError"], False, "ler continua")

    def test_a_escolha_na_tela_vale_na_hora(self):
        tok = self.conectar()
        con = S.estado()["mcp"]["conexoes"][0]
        self.assertNotIn("so_ver", con, "aprovada sem escolher: Ver e mudar, como sempre foi")
        self.assertIn("gerencia_lancar", self.nomes(tok))
        st, e = self.post("/api/mcp/escolher", {"id": con["id"], "so_ver": True})
        self.assertEqual((st, e["mcp"]["conexoes"][0]["so_ver"]), (200, True))
        self.assertNotIn("gerencia_lancar", self.nomes(tok))
        self.assertTrue(self.mcp(tok, "tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Feira", "valor": 12}})[1]["result"]["isError"])
        corpo = urllib.parse.urlencode({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"]}).encode()
        st, novo = self.j(self.url + "/token", "POST", corpo, {"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual((st, "gerencia_lancar" in self.nomes(novo)), (200, False), "o token renovado continua em Só ver")
        self.assertEqual(self.post("/api/mcp/escolher", {"id": con["id"], "so_ver": False})[0], 200, "1.169.0: só quem administra (o de quem não administra está no teste de baixo)")
        self.assertIn("gerencia_lancar", self.nomes(novo))
        self.assertEqual(self.post("/api/mcp/escolher", {"id": con["id"], "so_ver": "sim"}), (400, {"erro": "Escolha Ver e mudar ou Só ver."}))
        self.assertEqual(self.post("/api/mcp/escolher", {"id": "x-nada", "so_ver": True}), (400, {"erro": "Essa conexão não existe mais."}))

    def test_a_conexao_de_antes_continua_em_ver_e_mudar(self):
        """O mcp.json da 1.165.1 não tem o campo."""
        tok = self.conectar()
        with open(S.MCP_ARQ, encoding="utf-8") as f:
            self.assertNotIn("so_ver", f.read())
        self.assertIn("gerencia_lancar", self.nomes(tok))

    def test_so_quem_administra_deixa_uma_ia_entrar(self):
        """1.169.0: quem não administra não aprova pelo endereço do app, nem passa de Só ver para Ver e mudar uma IA que já entrou."""
        self.conectar(so_ver=True)
        con = S.AUT.conexoes()[0]
        cli = S.AUT.registrar({"client_name": "ChatGPT", "redirect_uris": ["https://chatgpt.com/volta"], "token_endpoint_auth_method": "none"})
        p = S.AUT.pedir({"response_type": ["code"], "client_id": [cli["client_id"]], "code_challenge": [TO.pkce()[1]], "code_challenge_method": ["S256"]}, "https://x")
        self.assertEqual(self.post("/api/mcp/decidir", {"id": p["id"], "aprovar": True}, "u-beto"), (403, {"erro": "Só quem administra o Home Assistant deixa uma IA se conectar."}))
        self.assertEqual(self.post("/api/mcp/escolher", {"id": con["id"], "so_ver": False}, "u-beto"), (403, {"erro": "Só quem administra o Home Assistant muda o que uma IA conectada pode fazer."}))
        self.assertTrue(S.AUT.conexoes()[0]["so_ver"])
        self.assertEqual([x["id"] for x in S.estado()["mcp"]["pedidos"]], [p["id"]], "o pedido continua esperando")
        self.assertEqual(self.post("/api/mcp/decidir", {"id": p["id"], "aprovar": True})[0], 200, "quem administra aprova")

    def test_desconectar_todas(self):
        """CO-R42: só quem administra; as IAs, o pedido em aberto e o aviso dele saem, e cada uma pede para conectar de novo."""
        a, b = self.conectar(), self.conectar(so_ver=True)
        cli = S.AUT.registrar({"client_name": "ChatGPT", "redirect_uris": ["https://chatgpt.com/volta"], "token_endpoint_auth_method": "none"})
        S.AUT.pedir({"response_type": ["code"], "client_id": [cli["client_id"]], "code_challenge": [TO.pkce()[1]], "code_challenge_method": ["S256"]}, "https://x")
        self.assertEqual(self.post("/api/mcp/desconectar-todas", {}, "u-beto"), (403, {"erro": "Só quem administra o Home Assistant desconecta todas as IAs."}))
        with mock.patch.object(S, "DEV", False):
            self.assertEqual(self.post("/api/mcp/desconectar-todas", {}, "")[0], 403, "sem o login do Home Assistant")
        with mock.patch.object(S.haws, "comando", side_effect=OSError("fora do ar")):
            st, r = self.post("/api/mcp/desconectar-todas", {})
            self.assertEqual((st, r["erro"]), (503, S.administra.NAO_SEI))
        self.assertEqual(len(S.AUT.conexoes()), 2, "nenhuma saiu")
        with mock.patch.object(S, "ha_post") as dispensa:
            st, e = self.post("/api/mcp/desconectar-todas", {})
            self.assertEqual((st, e["mcp"]["conexoes"], e["mcp"]["pedidos"]), (200, [], []))
            for _ in range(100):
                if dispensa.called:
                    break
                TS.time.sleep(0.02)
        self.assertEqual(dispensa.call_args.args, ("/services/persistent_notification/dismiss", {"notification_id": "correria_conectar"}), "o aviso do sino sai com o pedido")
        self.assertEqual((self.mcp(a, "tools/list")[0], self.mcp(b, "tools/list")[0]), (401, 401))
        self.assertIn("gerencia_lancar", self.nomes(self.conectar()), "conectar de novo funciona")


if __name__ == "__main__":
    unittest.main()
