"""mcp.py: o protocolo MCP (JSON-RPC 2.0 pelo POST /mcp): initialize, ping, tools/list e tools/call com as ferramentas
dos apps (de mentira: AppFalso), notificações, listas de pedidos e erros."""
import json
import unittest
from types import SimpleNamespace

from tests.base import AppFalso, pasta_temp, porta_livre
import apps as A
import ferramentas as F
import mcp as M

QUEM = {"pessoa": {"id": "person.ana", "nome": "Ana"}, "cliente": "Claude"}


def rpc(metodo, params=None, mid=1):
    m = {"jsonrpc": "2.0", "method": metodo, **({"params": params} if params is not None else {})}
    if mid is not None:
        m["id"] = mid
    return m


class TestMcp(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.app = AppFalso("GerencIA")
        self.addCleanup(self.app.fechar)
        self.app.publicar(self.share, "gerencia")
        self.gravados = []
        self.s = M.Servidor(F.Ferramentas(A.Apps(self.share, print, cache=0), print), "0.4.0", "Base.",
                            ao_gravar=lambda *a: self.gravados.append(a))

    def test_initialize(self):
        r = self.s.tratar(rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "claude-ai"}}), QUEM)
        res = r["result"]
        self.assertEqual((r["id"], res["protocolVersion"], res["serverInfo"]["name"], res["serverInfo"]["version"]), (1, "2025-06-18", "correria", "0.4.0"))
        self.assertEqual(res["capabilities"], {"tools": {"listChanged": False}})
        self.assertIn("Base.", res["instructions"])
        self.assertIn("- GerencIA (um assunto): GerencIA: dicas.", res["instructions"])
        r = self.s.tratar(rpc("initialize", {"protocolVersion": "2099-01-01"}), QUEM)
        self.assertEqual(r["result"]["protocolVersion"], "2025-06-18", "versão desconhecida: a nossa")
        self.assertEqual(self.s.tratar(rpc("initialize", {"protocolVersion": "2025-03-26"}), QUEM)["result"]["protocolVersion"], "2025-03-26")

    def test_lista(self):
        tools = self.s.tratar(rpc("tools/list"), QUEM)["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["gerencia_resumo", "gerencia_lancar", "gerencia_apagar"])
        t = tools[1]
        self.assertEqual((t["title"], t["description"]), ("Lançar gasto (GerencIA)", "GerencIA: Lança um gasto."))
        self.assertEqual(t["inputSchema"]["required"], ["descricao", "valor"])
        self.assertEqual({k: tools[0]["annotations"][k] for k in ("readOnlyHint", "destructiveHint")}, {"readOnlyHint": True, "destructiveHint": False})
        self.assertEqual({k: tools[2]["annotations"][k] for k in ("readOnlyHint", "destructiveHint")}, {"readOnlyHint": False, "destructiveHint": True})

    def test_chamar(self):
        r = self.s.tratar(rpc("tools/call", {"name": "gerencia_resumo", "arguments": {}}), QUEM)["result"]
        self.assertEqual(r, {"content": [{"type": "text", "text": "Hoje no GerencIA: 3 contas, R$ 120,00."}], "isError": False})
        self.assertEqual(self.gravados, [], "ler não vai para o registro")
        r = self.s.tratar(rpc("tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Feira", "valor": 12}}), QUEM)["result"]
        self.assertFalse(r["isError"])
        self.assertEqual(self.app.feitos[-1]["pessoa"], {"id": "person.ana", "nome": "Ana"}, "quem aprovou a conexão")
        self.assertEqual(self.app.feitos[-1]["cliente"], "Claude")
        self.assertEqual(len(self.gravados), 1)
        r = self.s.tratar(rpc("tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Feira"}}), QUEM)["result"]
        self.assertEqual(r, {"content": [{"type": "text", "text": "Falta o valor."}], "isError": True}, "a IA vê o erro e tenta de novo")
        r = self.s.tratar(rpc("tools/call", {"name": "gerencia_sacar"}), QUEM)
        self.assertEqual(r["error"]["code"], -32602)
        r = self.s.tratar(rpc("tools/call", {"name": "gerencia_resumo", "arguments": [1]}), QUEM)
        self.assertEqual(r["error"]["code"], -32602)

    def test_o_app_que_nao_respondeu(self):
        """1.170.1: com o app fechado há mais de um minuto, a ferramenta dele não está na lista: a IA lia «Ferramenta desconhecida» e
        dizia que não existe. Agora ela sabe qual app não respondeu; voltando, a chamada seguinte já funciona."""
        chamar = lambda nome: self.s.tratar(rpc("tools/call", {"name": nome, "arguments": {}}), QUEM)  # noqa: E731
        no_ar = self.app.url
        self.app.url = f"http://127.0.0.1:{porta_livre()}"
        self.app.publicar(self.share, "gerencia")
        diz = {"content": [{"type": "text", "text": "O GerencIA não respondeu agora."}], "isError": True}
        self.assertEqual(chamar("gerencia_resumo")["result"], diz)
        self.assertEqual(self.gravados, [])
        self.assertEqual(chamar("odisseia_adicionar")["error"]["code"], -32602, "um app que não está ligado")
        self.app.url = no_ar
        self.app.publicar(self.share, "gerencia")
        self.assertFalse(chamar("gerencia_resumo")["result"]["isError"])
        self.assertEqual(chamar("gerencia_sacar")["error"]["message"], "Ferramenta desconhecida: gerencia_sacar.", "o app está no ar: ela não existe mesmo")

    def test_o_que_espera_o_sim_nao_e_feito_por_aqui(self):
        # 1.158.0 (o dono, na 1.74.0: abrir, destrancar e o alarme esperam o sim «também no Claude»): a ferramenta nem é chamada, a
        # IA recebe o que dizer e o registro guarda o pedido
        ditos = []
        self.s.espera_sim = lambda f, a: ditos.append((f["id"], a)) or a.get("descricao") == "Portão"
        r = self.s.tratar(rpc("tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Portão", "valor": 1}}), QUEM)["result"]
        self.assertEqual(r, {"content": [{"type": "text", "text": M.SO_NA_CONVERSA}], "isError": True})
        self.assertIn("Peça na Conversa do CorrerIA.", M.SO_NA_CONVERSA)
        self.assertEqual(self.app.feitos, [], "não chegou ao app")
        quem, f, args, texto, erro = self.gravados[-1]
        self.assertEqual((f["id"], args["descricao"], texto, erro), ("gerencia_lancar", "Portão", M.SO_NA_CONVERSA, True))
        self.assertFalse(self.s.tratar(rpc("tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Feira", "valor": 1}}), QUEM)["result"]["isError"])
        self.assertEqual((ditos[-1], len(self.app.feitos)), (("gerencia_lancar", {"descricao": "Feira", "valor": 1}), 1))

    def test_notificacoes_ping_e_desconhecidos(self):
        self.assertIsNone(self.s.tratar(rpc("notifications/initialized", mid=None), QUEM))
        self.assertEqual(self.s.tratar(rpc("ping", mid="a"), QUEM), {"jsonrpc": "2.0", "id": "a", "result": {}})
        self.assertEqual(self.s.tratar(rpc("sampling/x"), QUEM)["error"]["code"], -32601)
        self.assertEqual(self.s.tratar(rpc("prompts/list"), QUEM)["result"], {"prompts": []})
        self.assertEqual(self.s.tratar({"id": 3, "method": "ping"}, QUEM)["error"]["code"], -32600)
        self.assertIsNone(self.s.tratar({"jsonrpc": "2.0", "id": 9, "result": {}}, QUEM), "resposta do cliente: ignora")

    def test_http(self):
        self.assertEqual(self.s.http(b"{x", QUEM)[0], 400)
        self.assertEqual(self.s.http(json.dumps(rpc("notifications/initialized", mid=None)).encode(), QUEM), (202, None))
        st, r = self.s.http(json.dumps([rpc("ping", mid=1), rpc("notifications/initialized", mid=None), rpc("tools/list", mid=2)]).encode(), QUEM)
        self.assertEqual((st, [x["id"] for x in r]), (200, [1, 2]))
        self.assertEqual(self.s.http(b"[]", QUEM)[0], 400)


CAMPOS = {"nome": {"type": "string"}, "valor": {"type": "number"}, "parcelas": {"type": "integer"}, "pago": {"type": "boolean"},
          "comodos": {"type": "array", "items": {"type": "string"}}, "tipo": {"type": "string", "enum": ["despesa", "receita"]},
          "quando": {"type": "string", "enum": ["dia", "fim_de_semana"]}, "livre": {"type": "object"},
          "itens": {"type": "array", "items": {"type": "object", "properties": {"nome": {"type": "string"}, "valor": {"type": "number"}}, "additionalProperties": False}}}


class TestConferir(unittest.TestCase):
    """1.170.1: os argumentos que uma IA de fora manda: o que só tem um jeito de ler chega certo ao app, o que não serve volta com o que
    mandar (dava erro 500) e o que era ignorado calado é dito. O que os apps já aceitavam continua a passar."""

    def setUp(self):
        share = pasta_temp(self)
        entrada = {"type": "object", "properties": CAMPOS, "additionalProperties": False}
        self.app = AppFalso("GerencIA", [{"nome": "editar_tarefa", "titulo": "Editar", "descricao": "Edita.", "entrada": entrada, "grava": True, "apaga": False},
                                         {"nome": "resumo", "titulo": "Resumo", "descricao": "O que tem.", "entrada": entrada, "grava": False, "apaga": False}])
        self.addCleanup(self.app.fechar)
        self.app.publicar(share, "gerencia")
        self.da_casa, self.gravados = [], []
        casa = SimpleNamespace(usar=lambda nome, args, pessoa: self.da_casa.append((nome, args)) or f"Feito: {nome}.")
        ferr = F.Ferramentas(A.Apps(share, print, cache=0), print, casa=lambda: casa)
        self.s = M.Servidor(ferr, "1.170.1", "Base.", ao_gravar=lambda *a: self.gravados.append(a))

    def chamar(self, nome, args):
        r = self.s.tratar(rpc("tools/call", {"name": nome, "arguments": args}), QUEM)["result"]
        return r["content"][0]["text"], r["isError"]

    def test_o_que_so_tem_um_jeito_de_ler(self):
        for campo, veio, vai in (("pago", "false", False), ("pago", "TRUE", True), ("pago", "não", False), ("pago", 1, True), ("pago", "yes", True), ("pago", "No", False),
                                 ("parcelas", "3", 3), ("parcelas", 3.0, 3),
                                 ("valor", "12,50", 12.5), ("valor", " 12.5 ", 12.5), ("nome", ["Ana", "Beto"], "Ana, Beto"), ("tipo", "Despesa", "despesa"),
                                 ("quando", "fim de semana", "fim_de_semana"), ("itens", [{"nome": "Arroz", "valor": "3"}], [{"nome": "Arroz", "valor": 3}])):
            with self.subTest(campo, veio=veio):
                self.assertEqual(self.chamar("gerencia_editar_tarefa", {campo: veio}), ("Tarefa mudada.", False))
                chegou = self.app.feitos[-1]["argumentos"][campo]
                self.assertEqual((chegou, type(chegou)), (vai, type(vai)))

    def test_o_que_os_apps_ja_aceitavam_vai_como_veio(self):
        for campo, v in (("valor", "R$ 1.234,56"), ("valor", "1.234"), ("valor", -5), ("nome", 7), ("nome", ""), ("nome", None), ("pago", None), ("parcelas", ""),
                         ("comodos", "Sala; Cozinha"), ("itens", ["Arroz"]), ("tipo", ""), ("livre", {"a": 1}), ("inventado", {"a": 1})):
            with self.subTest(campo, v=v):
                self.assertEqual(self.chamar("gerencia_editar_tarefa", {campo: v}), ("Tarefa mudada.", False))
                self.assertEqual(self.app.feitos[-1]["argumentos"], {campo: v}, "o campo que não existe, o app recusa com a frase dele")

    def test_o_que_nao_serve_volta_com_o_que_mandar(self):
        for args, diz in (({"nome": {"a": 1}}, "nome tem de ser um texto"), ({"nome": [{"a": 1}]}, "nome tem de ser um texto"),
                          ({"valor": "doze"}, "valor tem de ser um número"), ({"valor": True}, "valor tem de ser um número"),
                          ({"parcelas": "3x"}, "parcelas tem de ser um número inteiro"), ({"pago": "talvez"}, "pago tem de ser true ou false"),
                          ({"comodos": {"a": 1}}, "comodos tem de ser uma lista"), ({"itens": 5}, "itens tem de ser uma lista"),
                          ({"itens": [{"nome": {"a": 1}}, 5]}, "itens[1].nome tem de ser um texto; itens[2] tem de ser um objeto")):
            with self.subTest(args=args):
                self.assertEqual(self.chamar("gerencia_editar_tarefa", args), (f"Não fiz: {diz}.", True))
        self.assertEqual((self.app.feitos, self.gravados), ([], []), "nem chegou ao app, nem foi para as Últimas mudanças")

    def test_a_opcao_que_nao_existe_e_dita(self):
        """O app aceita mais do que declara em alguns campos e ignora calado em outros: a resposta dele vem, com o aviso na frente."""
        self.assertEqual(self.chamar("gerencia_resumo", {"tipo": "gasto"}),
                         ("Atenção: tipo não tem a opção «gasto» (tem: despesa, receita). Se a resposta não levou isso em conta, chame de novo com o que vale."
                          "\n\nHoje no GerencIA: 3 contas, R$ 120,00.", False))
        texto, erro = self.chamar("gerencia_editar_tarefa", {"tipo": "gasto"})
        self.assertEqual((texto, erro), ("Atenção: tipo não tem a opção «gasto» (tem: despesa, receita). Já foi feito assim: se ficou errado, corrija o que "
                                         "foi feito, sem fazer outro.\n\nTarefa mudada.", False), "numa que muda, chamar de novo faria duas")
        self.assertEqual([c["argumentos"] for c in self.app.feitos], [{"tipo": "gasto"}] * 2)
        self.assertEqual(self.gravados[-1][3], "Tarefa mudada.", "nas Últimas mudanças, só o que o app disse")

    def test_nas_daqui_o_campo_que_nao_existe_nao_passa_calado(self):
        self.assertEqual(self.chamar("casa_tempo", {"dias": "2", "diaz": 3}),
                         ("Atenção: diaz não existe nesta ferramenta (os campos: dias). Se a resposta não levou isso em conta, chame de novo com o que vale."
                          "\n\nFeito: tempo.", False))
        self.assertEqual(self.da_casa.pop(), ("tempo", {"dias": 2, "diaz": 3}))
        self.assertEqual(self.chamar("casa_manutencao", {"x": 1})[0].split(". ")[0], "Atenção: x não existe nesta ferramenta (os campos: nenhum)")
        self.da_casa.clear()
        self.assertEqual(self.chamar("casa_avisar", {"para": "Ana", "mensagem": "Oi", "quando": "18:00"}),
                         ("Não fiz: quando não existe nesta ferramenta (os campos: para, mensagem).", True), "o recado iria agora, e não às 18:00")
        self.assertEqual(self.da_casa, [])
        self.assertEqual(self.chamar("casa_estado", {"busca": None, "ligados": "", "comodo": ["Sala"], "tipo": "luz", "x": None}), ("Feito: estado.", False))
        self.assertEqual(self.da_casa, [("estado", {"comodo": "Sala", "tipo": "luz"})], "o null e o vazio são o mesmo que não mandar; a opção, a casa confere")


if __name__ == "__main__":
    unittest.main()
