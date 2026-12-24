"""1.132.0: a Conversa pelo Claude direto (direto.py com o ia.Agente): o tool use de verdade, a busca de ferramentas, o
pause_turn, a recusa, o 429 com o retry-after, a mudança que vira o pedido do sim, as fontes da busca na web, a volta para
a IA do Home Assistant e o que nunca vai (temperatura, top_p, top_k, thinking). Sem rede: uma Anthropic de mentira.
Dados inventados (Ana, Beto)."""
import json
import unittest
from datetime import datetime
from unittest import mock

from tests.base import AppFalso, ServidorFalso, pasta_temp, importar_servidor, FERRAMENTAS_FALSAS
import apps as A
import direto as D
import ferramentas as F
import ia as I
import provedores as P

ANA = {"id": "person.ana", "nome": "Ana"}
AGORA = datetime(2026, 12, 14, 9, 30)
CHAVE = "sk-ant-api03-chave-de-teste-" + "d" * 30
USO = {"input_tokens": 900, "output_tokens": 120, "cache_read_input_tokens": 700, "cache_creation_input_tokens": 50}
PROCURAR = {"nome": "procurar", "titulo": "Procurar", "descricao": "Procura um gasto.", "grava": False, "apaga": False,
            "entrada": {"type": "object", "properties": {"texto": {"type": "string"}}, "additionalProperties": False}}


def resposta(*conteudo, parada="end_turn", **extra):
    return dict({"model": "claude-opus-5-6", "stop_reason": parada, "usage": USO, "content": list(conteudo)}, **extra)


def texto(t, **extra):
    return dict({"type": "text", "text": t}, **extra)


def chamada(nome, args=None, i="toolu_1"):
    return {"type": "tool_use", "id": i, "name": nome, "input": args or {}}


PENSOU = {"type": "thinking", "thinking": "", "signature": "assinatura-de-mentira"}


class Anthropic(ServidorFalso):
    """A Anthropic de mentira: devolve as respostas da fila (um dict é 200; uma tupla, (status, corpo, cabeçalhos))."""

    def __init__(self, *fila):
        self.fila = list(fila)
        super().__init__({"/v1/messages": lambda h, c: (lambda x: x if isinstance(x, tuple) else (200, x))(self.fila.pop(0))})

    def corpos(self):
        return [p[3] for p in self.pedidos]


class Base(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.app = AppFalso("GerencIA", ferramentas=FERRAMENTAS_FALSAS + [PROCURAR])
        self.addCleanup(self.app.fechar)
        self.app.publicar(self.share, "gerencia")
        self.ferr = F.Ferramentas(A.Apps(self.share, print, cache=0), print)
        self.dormidas, self.registros, self.logs = [], [], []
        p = mock.patch.object(P, "dormir", self.dormidas.append)
        p.start()
        self.addCleanup(p.stop)

    def anthropic(self, *fila):
        self.srv = Anthropic(*fila)
        self.addCleanup(self.srv.fechar)
        p = mock.patch.object(P, "CLAUDE_API", self.srv.url)
        p.start()
        self.addCleanup(p.stop)
        return self.srv

    def motor(self, modelo="claude-opus-5-6"):
        return D.Claude(CHAVE, modelo, registrar=lambda *a: self.registros.append(a), log=self.logs.append, tipo="conversa:claude")

    def responder(self, texto_, canal="correria", historico=None, motor=None, **kw):
        self.m = motor or self.motor()
        ag = I.Agente(self.ferr, lambda instr: self.fail("a IA do Home Assistant não devia ser chamada"), print, **kw)
        hist = (historico or [{"papel": "eu", "texto": "oi"}, {"papel": "ia", "texto": "Oi, Ana!"}]) + [{"papel": "eu", "texto": texto_}]
        return ag.responder(hist, ANA, canal=canal, cliente="CorrerIA", agora=AGORA, motor=self.m)


class TestPedido(Base):
    def test_le_com_tool_use_e_responde_com_o_resultado(self):
        srv = self.anthropic(resposta(PENSOU, chamada("gerencia__resumo"), parada="tool_use"), resposta(texto("Hoje são 3 contas, R$ 120,00.")))
        r = self.responder("quanto tenho de contas hoje?")
        self.assertEqual(r["resposta"], "Hoje são 3 contas, R$ 120,00.")
        self.assertEqual(r["pendente"], [])
        self.assertEqual(self.app.feitos[-1]["nome"], "resumo")
        c1, c2 = srv.corpos()
        # nada de temperatura, top_p, top_k nem thinking; o effort escrito; 16000 tokens; sem stream
        for k in ("temperature", "top_p", "top_k", "thinking", "stream", "tool_choice"):
            self.assertNotIn(k, c1)
        self.assertEqual(c1["output_config"], {"effort": "medium"})
        self.assertEqual(c1["max_tokens"], 16000)
        self.assertEqual(c1["fallbacks"], "default")
        cab = {k.lower(): v for k, v in srv.pedidos[0][2].items()}
        self.assertEqual(cab.get("anthropic-version"), "2026-10-21")
        self.assertEqual(cab.get("anthropic-beta"), "server-side-fallback-2026-07-01")
        # as ferramentas: a busca de ferramentas, a busca na web (tela), uma à vista com o cache e as outras escondidas, em ordem
        tools = c1["tools"]
        self.assertEqual(tools[0], D.BUSCA_FERRAMENTAS)
        self.assertEqual(tools[1], D.BUSCA_WEB)
        apps_ = tools[2:]
        nomes = [t["name"] for t in apps_]
        self.assertEqual(nomes[0], "gerencia__resumo")
        self.assertEqual(nomes[1:], sorted(nomes[1:]))
        self.assertTrue(all(D.NOME_RE.match(n) for n in nomes) if hasattr(D, "NOME_RE") else all(len(n) <= 64 for n in nomes))
        self.assertNotIn("defer_loading", apps_[0])
        self.assertEqual(apps_[0]["cache_control"], {"type": "ephemeral"})
        self.assertTrue(all(t.get("defer_loading") is True and "cache_control" not in t for t in apps_[1:]))
        self.assertTrue(all("strict" not in t for t in apps_))
        lancar = next(t for t in apps_ if t["name"] == "gerencia__lancar")
        self.assertTrue(lancar["description"].startswith("[grava"))
        self.assertIn(D.RESUMO, lancar["input_schema"]["properties"])
        self.assertEqual(c1["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertNotIn('"chamar"', c1["system"][0]["text"])
        self.assertIn("tool_search_tool_bm25", c1["system"][0]["text"])
        # a conversa de antes só em texto; a nota (quem fala, a hora) junto da pergunta, com o cache no fim
        self.assertEqual([m["role"] for m in c1["messages"]], ["user", "assistant", "user"])
        ultima = c1["messages"][-1]["content"]
        self.assertIn("Ana", ultima[0]["text"])
        self.assertIn("14/12/2026 09:30", ultima[0]["text"])
        self.assertEqual(ultima[-1]["cache_control"], {"type": "ephemeral"})
        # a rodada 2: o que o Claude devolveu volta igual (com o thinking) e o resultado num tool_result
        self.assertEqual(c2["messages"][-2], {"role": "assistant", "content": [PENSOU, chamada("gerencia__resumo")]})
        res = c2["messages"][-1]["content"]
        self.assertEqual(res[0]["type"], "tool_result")
        self.assertEqual(res[0]["tool_use_id"], "toolu_1")
        self.assertIn("3 contas", res[0]["content"])
        self.assertFalse(res[0]["is_error"])
        self.assertEqual(c2["tools"], c1["tools"])
        self.assertEqual(c2["system"], c1["system"])
        # o uso de verdade (com o cache) e a linha do registro
        self.assertEqual(len(self.registros), 2)
        self.assertEqual(self.registros[0][2]["cache_lida"], 700)
        self.assertTrue(any("700 lidos do cache" in x for x in self.logs))

    def test_whatsapp_sem_a_busca_na_web_e_o_haiku_com_o_fallback(self):
        """1.159.0: o fallback do servidor vale para todos os modelos, o Haiku também."""
        srv = self.anthropic(resposta(texto("Oi, Ana.")))
        r = self.responder("oi de novo", canal="whatsapp", motor=self.motor("claude-haiku-5-5"))
        self.assertEqual(r["resposta"], "Oi, Ana.")
        c = srv.corpos()[0]
        self.assertNotIn(D.BUSCA_WEB, c["tools"])
        self.assertEqual((c["model"], c["fallbacks"]), ("claude-haiku-5-5", "default"))
        self.assertEqual({k.lower(): v for k, v in srv.pedidos[0][2].items()}["anthropic-beta"], P.FALLBACK_BETA)
        self.assertIn("pelo WhatsApp", c["system"][0]["text"])

    def test_varias_leituras_voltam_numa_mensagem_so_e_o_erro_com_is_error(self):
        srv = self.anthropic(resposta(chamada("gerencia__resumo", i="t1"), chamada("gerencia__procurar", {"texto": "padaria"}, i="t2"),
                                      chamada("nada__disso", i="t3"), parada="tool_use"),
                             resposta(texto("Pronto.")))
        self.responder("procura a padaria e o resumo")
        res = srv.corpos()[1]["messages"][-1]["content"]
        self.assertEqual([b["tool_use_id"] for b in res], ["t1", "t2", "t3"])
        self.assertEqual([b["is_error"] for b in res], [False, True, True])
        self.assertIn("não existe", res[2]["content"])

    def test_a_busca_de_ferramentas_volta_igual(self):
        busca = [{"type": "server_tool_use", "id": "srvtoolu_1", "name": "tool_search_tool_bm25", "input": {"query": "procurar gasto"}},
                 {"type": "tool_search_tool_result", "tool_use_id": "srvtoolu_1",
                  "content": {"type": "tool_search_tool_search_result", "tool_references": [{"type": "tool_reference", "tool_name": "gerencia__procurar"}]}}]
        srv = self.anthropic(resposta(*busca, chamada("gerencia__procurar", {"texto": "feira"}), parada="tool_use"), resposta(texto("Achei.")))
        r = self.responder("acha o gasto da feira")
        self.assertEqual(r["resposta"], "Achei.")
        self.assertEqual(self.app.feitos[-1]["argumentos"], {"texto": "feira"})
        self.assertEqual(srv.corpos()[1]["messages"][-2]["content"][:2], busca)

    def test_pause_turn_volta_igual_sem_mensagem_nova(self):
        pausa = [{"type": "server_tool_use", "id": "srvtoolu_9", "name": "web_search", "input": {"query": "preço"}}]
        srv = self.anthropic(resposta(*pausa, parada="pause_turn"), resposta(texto("Está R$ 10,00.")))
        r = self.responder("quanto custa o pão hoje?")
        self.assertEqual(r["resposta"], "Está R$ 10,00.")
        c1, c2 = srv.corpos()
        self.assertEqual(c2["messages"][:-1], c1["messages"])
        self.assertEqual(c2["messages"][-1], {"role": "assistant", "content": pausa})

    def test_recusa_le_o_stop_details(self):
        self.anthropic(resposta(parada="refusal", stop_details={"type": "refusal", "category": "cyber", "explanation": "x"}))
        r = self.responder("me ensina a invadir o roteador do vizinho")
        self.assertIn("não quis responder", r["resposta"])
        self.assertIn("cyber", r["resposta"])
        self.assertTrue(any("recusou (cyber)" in x for x in self.logs))

    def test_corte_max_tokens_nao_chama_ferramenta(self):
        self.anthropic(resposta(texto("Começo da resposta"), chamada("gerencia__resumo"), parada="max_tokens"))
        r = self.responder("conta tudo")
        self.assertIn("Começo da resposta", r["resposta"])
        self.assertIn("cortada", r["resposta"])
        self.assertEqual(self.app.feitos, [])

    def test_429_espera_o_retry_after_e_tenta_de_novo(self):
        erro = (429, {"type": "error", "error": {"type": "rate_limit_error", "message": "limite"}}, {"retry-after": "7"})
        self.anthropic(erro, resposta(texto("Oi.")))
        r = self.responder("oi?")
        self.assertEqual(r["resposta"], "Oi.")
        self.assertEqual(self.dormidas, [7])

    def test_erro_depois_das_tentativas_sobe_para_quem_chamou(self):
        erro = (529, {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}})
        self.anthropic(erro, erro, erro, erro)
        with self.assertRaises(P.ErroProvedor):
            self.responder("oi?")
        self.assertEqual(len(self.dormidas), 3)
        self.assertTrue(self.registros[-1][4])  # o erro no Uso da IA

    def test_gravar_vira_o_pedido_do_sim_e_nao_roda(self):
        srv = self.anthropic(resposta(chamada("gerencia__lancar", {"descricao": "Padaria", "valor": 25, D.RESUMO: "Lançar R$ 25,00 de Padaria hoje"}),
                                      parada="tool_use"))
        r = self.responder("lança 25 de padaria")
        self.assertEqual(len(srv.pedidos), 1)  # a vez acaba no pedido do sim
        self.assertEqual(r["pendente"], [{"ferramenta": "gerencia_lancar", "argumentos": {"descricao": "Padaria", "valor": 25},
                                          "resumo": "Lançar R$ 25,00 de Padaria hoje", "app": "GerencIA"}])
        self.assertIn("Toque em *Sim*", r["resposta"])
        self.assertEqual(self.app.feitos, [])

    def test_gravar_com_argumento_errado_volta_como_erro_no_tool_result(self):
        srv = self.anthropic(resposta(chamada("gerencia__lancar", {"descricao": "Padaria"}, i="w1"), chamada("gerencia__resumo", i="r1"), parada="tool_use"),
                             resposta(chamada("gerencia__lancar", {"descricao": "Padaria", "valor": 9}, i="w2"), parada="tool_use"))
        r = self.responder("lança a padaria de 9 reais")
        self.assertEqual(r["pendente"][0]["argumentos"], {"descricao": "Padaria", "valor": 9})
        res = srv.corpos()[1]["messages"][-1]["content"]
        self.assertEqual([(b["tool_use_id"], b["is_error"]) for b in res], [("w1", True), ("r1", True)])
        self.assertIn("falta valor", res[0]["content"])
        self.assertEqual(res[1]["content"], D.NAO_FEITA)

    def test_texto_que_pede_o_sim_sem_ferramenta_volta_como_nota(self):
        srv = self.anthropic(resposta(texto("Vou fazer isto: lançar. Toque em Sim.")), resposta(texto("Qual o valor?")))
        r = self.responder("lança a padaria")
        self.assertEqual(r["resposta"], "Qual o valor?")
        nota = srv.corpos()[1]["messages"][-1]
        self.assertEqual(nota["role"], "user")
        self.assertIn("não chamou nenhuma ferramenta", nota["content"][0]["text"])

    def test_fontes_da_busca_na_web_e_o_erro_da_busca(self):
        cit = [{"type": "web_search_result_location", "url": "https://padaria-exemplo.com.br/pao", "title": "Padaria Exemplo", "cited_text": "R$ 10"},
               {"type": "web_search_result_location", "url": "javascript:alert(1)", "title": "ruim"}]
        self.anthropic(resposta({"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {"query": "pão"}},
                                {"type": "web_search_tool_result", "tool_use_id": "s1", "content": {"type": "web_search_tool_result_error", "error_code": "max_uses_exceeded"}},
                                texto("O pão está "), texto("R$ 10,00", citations=cit), texto(".")))
        r = self.responder("quanto está o pão na padaria?")
        self.assertEqual(r["resposta"], "O pão está R$ 10,00.")
        self.assertEqual(self.m.fontes, [{"titulo": "Padaria Exemplo", "url": "https://padaria-exemplo.com.br/pao"}])
        self.assertTrue(any("max_uses_exceeded" in x for x in self.logs))

    def test_a_conversa_de_antes_vai_so_em_texto_sem_o_pedido_do_sim(self):
        srv = self.anthropic(resposta(texto("Feito.")))
        hist = [{"papel": "ia", "texto": "Bom dia!"}, {"papel": "eu", "texto": "lança 25 de padaria"},
                {"papel": "ia", "texto": "Vou fazer isto:\n- Lançar R$ 25,00\n\nToque em *Sim* para confirmar.", "usou": [{"ferramenta": "gerencia_lancar", "argumentos": {"valor": 25}}]},
                {"papel": "eu", "texto": "e o resumo?", "anexo": "Foto"}]
        self.responder("e agora?", historico=hist)
        msgs = srv.corpos()[0]["messages"]
        self.assertEqual(msgs[0]["role"], "user")  # a IA no começo não vai
        self.assertEqual(msgs[1]["content"], [{"type": "text", "text": "(O app mostrou esta mudança, com os botões Sim e Não:\n- Lançar R$ 25,00)"}])
        self.assertTrue(all(b["type"] == "text" for m in msgs for b in m["content"]))
        ult = msgs[-1]["content"]
        self.assertIn("gerencia__lancar", ult[0]["text"])  # a nota diz o que a resposta anterior usou, com o nome do Claude
        self.assertTrue(ult[1]["text"].startswith("[anexou Foto]"))


class TestPartes(unittest.TestCase):
    def test_nomes_e_a_volta(self):
        f = {"id": "economia_ofertas", "nome": "ofertas", "app": {"app": "economia", "nome": "EconomIA"}, "grava": False, "descricao": "As ofertas."}
        g = dict(f, id="economia_of.ertas", nome="of.ertas")
        tools, de, para = D.ferramentas([f, g])
        self.assertEqual(para["economia_ofertas"], "economia__ofertas")
        self.assertEqual(de[para["economia_of.ertas"]], "economia_of.ertas")
        self.assertNotEqual(para["economia_of.ertas"], para["economia_ofertas"])
        self.assertEqual(len([t for t in tools if not t.get("defer_loading")]), 2)  # a busca de ferramentas e uma à vista

    def test_mensagens_sem_historico(self):
        m = D.mensagens([], "(nota)")
        self.assertEqual(m, [{"role": "user", "content": [{"type": "text", "text": "(nota)"}, {"type": "text", "text": "(sem texto)"}]}])

    def test_sem_nada_a_devolver_pede_texto(self):
        c = D.Claude(CHAVE, "claude-opus-5-6")
        self.assertEqual(c._resultados([], False), [{"type": "text", "text": D.SEM_TEXTO}])
        self.assertEqual(c.trocar("x"), "x")


BUSCA = {"type": "server_tool_use", "id": "srv_1", "name": "web_search", "input": {"query": "preço do pão"}}
ACHOU = {"type": "web_search_tool_result", "tool_use_id": "srv_1", "content": [{"type": "web_search_result", "url": "https://padaria-exemplo.com.br", "title": "Padaria"}]}


class TestBuscaAberta(Base):
    """1.159.0: o Claude pede uma ferramenta daqui com uma busca dele ainda sem o resultado (o Opus 5.6 faz isso mais vezes). Até
    o resultado chegar, a mensagem da pessoa só pode ter resultados de ferramentas: com um texto junto, a Anthropic recusa."""

    def comecar(self, *fila):
        srv = self.anthropic(*fila)
        self.m = self.motor()
        self.m.comecar(self.ferr.todas(), [{"papel": "eu", "texto": "quanto está o pão?"}], "sistema", "(nota)")
        return srv

    def test_na_conversa_inteira(self):
        srv = self.anthropic(resposta(PENSOU, BUSCA, chamada("gerencia__resumo"), parada="tool_use"), resposta(ACHOU, texto("São 3 contas, e o pão está R$ 10,00.")))
        r = self.responder("as contas de hoje e o preço do pão")
        self.assertEqual(r["resposta"], "São 3 contas, e o pão está R$ 10,00.")
        self.assertEqual([b["type"] for b in srv.corpos()[1]["messages"][-1]["content"]], ["tool_result"])

    def test_o_texto_espera_a_busca_e_vai_na_rodada_seguinte(self):
        srv = self.comecar(resposta(BUSCA, chamada("gerencia__resumo"), parada="tool_use"), resposta(ACHOU, chamada("gerencia__resumo", i="t2"), parada="tool_use"),
                           resposta(texto("O pão está R$ 10,00.")))
        c = self.m.rodada([], False)["chamar"][0]
        r = self.m.rodada([(c, "3 contas", False), (None, "ERRO: confira o gerencia_resumo.", True)], False)
        ultima = srv.corpos()[1]["messages"][-1]
        self.assertEqual((ultima["role"], [b["type"] for b in ultima["content"]]), ("user", ["tool_result"]))
        self.assertEqual(ultima["content"][0]["content"], "3 contas")
        self.m.rodada([(r["chamar"][0], "3 contas de novo", False)], False)
        ultima = srv.corpos()[2]["messages"][-1]["content"]
        self.assertEqual([b["type"] for b in ultima], ["tool_result", "text"], "a busca respondeu: a nota vai junto do resultado")
        self.assertEqual(ultima[1]["text"], "ERRO: confira o gerencia__resumo.")

    def test_na_ultima_rodada_o_pedido_de_fechar_ainda_chega(self):
        srv = self.comecar(resposta(BUSCA, chamada("gerencia__resumo"), parada="tool_use"), resposta(ACHOU, texto("Vou ver mais."), chamada("gerencia__resumo", i="t2"), parada="tool_use"),
                           resposta(texto("O pão está R$ 10,00.")))
        c = self.m.rodada([], False)["chamar"][0]
        r = self.m.rodada([(c, "3 contas", False)], True)
        self.assertEqual(r, {"chamar": [], "resposta": "O pão está R$ 10,00."})
        ultima = srv.corpos()[2]["messages"][-1]["content"]
        self.assertEqual([b["type"] for b in ultima], ["tool_result", "text"])
        self.assertEqual((ultima[0]["tool_use_id"], ultima[0]["content"], ultima[1]["text"]), ("t2", D.NAO_FEITA, D.ULTIMA))

    def test_na_ultima_rodada_uma_gravacao_nao_se_perde(self):
        srv = self.comecar(resposta(BUSCA, chamada("gerencia__resumo"), parada="tool_use"),
                           resposta(ACHOU, chamada("gerencia__lancar", {"descricao": "Pão", "valor": 10}, i="t2"), parada="tool_use"))
        c = self.m.rodada([], False)["chamar"][0]
        r = self.m.rodada([(c, "3 contas", False)], True)
        self.assertEqual([x["ferramenta"] for x in r["chamar"]], ["gerencia_lancar"], "a gravação segue para o pedido do sim")
        self.assertEqual(len(srv.corpos()), 2)

    def test_so_a_busca_aberta_vai_sem_mensagem_nova(self):
        srv = self.comecar(*[resposta(texto("Procurando."), BUSCA, parada="pause_turn")] * (D.MAX_PAUSAS + 1), resposta(ACHOU, texto("Está R$ 10,00.")))
        self.assertEqual(self.m.rodada([], False)["chamar"], [])
        r = self.m.rodada([(None, "ERRO: diga o preço.", True)], False)
        self.assertEqual(r["resposta"], "Está R$ 10,00.")
        self.assertEqual(srv.corpos()[-1]["messages"][-1]["role"], "assistant", "volta como estava, sem mensagem da pessoa")

    def test_cortada_no_meio_da_busca_fica_fora_da_conversa(self):
        srv = self.comecar(resposta(texto("O pão"), BUSCA, parada="max_tokens"), resposta(texto("Está R$ 10,00.")))
        self.assertIn("cortada", self.m.rodada([], False)["resposta"])
        self.m.rodada([(None, "ERRO: responda de novo.", True)], False)
        self.assertEqual([m["role"] for m in srv.corpos()[1]["messages"]], ["user", "user"], "a resposta pela metade não volta")


S = importar_servidor()


class TestServidor(unittest.TestCase):
    def setUp(self):
        self.antes = S.ler_config()
        self.addCleanup(lambda: S.gravar_config(self.antes))

    def test_quem_responde_so_com_a_chave(self):
        S.salvar_config({"claude_chave": ""})
        with self.assertRaises(ValueError):
            S.salvar_config({"conversa_ia": "claude"})
        with self.assertRaises(ValueError):
            S.salvar_config({"conversa_ia": "outra"})
        self.assertEqual([o["id"] for o in S.estado()["conversa_ia"]["opcoes"]], ["ha"])
        S.salvar_config({"claude_chave": CHAVE, "conversa_ia": "claude"})
        e = S.estado()["conversa_ia"]
        self.assertEqual(e["escolhida"], "claude")
        self.assertEqual(e["opcoes"][1], {"id": "claude", "nome": "Claude API", "modelo": "Claude Opus 5.6"})
        self.assertIsInstance(S.motor_conversa("whatsapp"), D.Claude)
        self.assertEqual(S.motor_conversa("whatsapp").tipo, "whatsapp:claude")
        S.salvar_config({"claude_chave": ""})  # sem a chave, volta para a IA do Home Assistant
        self.assertEqual(S.quem_responde(), "ha")
        self.assertIsNone(S.motor_conversa("correria"))

    def test_o_claude_fora_do_ar_diz_o_erro_sem_a_ia_do_home_assistant(self):
        """1.135.0 (o dono: «elas não podem ficar de reserva, se eu digo que uso direto, então elas devem sumir»)."""
        S.salvar_config({"claude_chave": CHAVE, "conversa_ia": "claude"})
        vistos = []

        class Agente:
            def responder(self, hist, pessoa, canal, cliente, info=None, motor=None, **kw):
                vistos.append(motor)
                if motor:
                    raise P.ErroProvedor(503, "A Anthropic não respondeu agora.", tecnico="A Anthropic respondeu 529: Overloaded")
                return {"resposta": "pela IA do Home Assistant", "pendente": [], "apps": []}
        with mock.patch.object(S, "AGENTE", Agente()), mock.patch.object(S, "log") as log:
            with self.assertRaises(S.ErroDireto) as cm:
                S.agente_responder([{"papel": "eu", "texto": "oi"}], ANA, "correria", "CorrerIA", {})
            self.assertEqual(str(cm.exception), "A IA não respondeu. Tente de novo.", "1.158.0: a frase da família")
            self.assertEqual(cm.exception.tecnico, "o Claude API não respondeu: A Anthropic respondeu 529: Overloaded")
            self.assertEqual(len(vistos), 1, "a IA do Home Assistant não é chamada")
            self.assertIsInstance(vistos[0], D.Claude)
            with mock.patch.object(S.FERR, "tem", return_value=True), mock.patch.object(S, "fotos_de", return_value=[]):
                r = S.responder_ia("tela:x", "oi", [], ANA, "correria", "CorrerIA")
        self.assertEqual(r[0], "A IA não respondeu. Tente de novo.")
        self.assertIn("Overloaded", " ".join(str(x) for x in log.call_args.args), "o que o provedor disse, só no registro")

    def test_1_158_a_frase_de_cada_erro_do_provedor(self):
        """1.158.0: o limite e o que passa, com as frases da família; o que a pessoa arruma (a chave, o arquivo) vai como está."""
        for e, frase in ((P.ErroProvedor(429, "A Anthropic pediu para esperar (o limite da chave do Claude)."), "A IA chegou ao limite de uso por agora. Tente de novo mais tarde."),
                         (P.ErroProvedor(502, "O Google não aceitou o pedido.", tecnico="O Google recusou o pedido (400): Invalid JSON payload"), "A IA não respondeu. Tente de novo."),
                         (P.ErroProvedor(503, "A Anthropic recusou a chave do Claude: confira em Configurações › Integrações › Claude."),
                          "A Anthropic recusou a chave do Claude: confira em Configurações › Integrações › Claude."),
                         (P.ErroProvedor(400, "O arquivo é grande demais."), "O arquivo é grande demais."),
                         (P.ErroProvedor(502, P.recusa({"stop_reason": "refusal"})), "O Claude não quis responder a este pedido.")):
            self.assertEqual(D.frase(e), frase)

    def test_o_resumo_vai_pelo_direto(self):
        S.salvar_config({"claude_chave": CHAVE, "conversa_ia": "claude"})
        vistos = []

        class Agente:
            def responder(self, hist, pessoa, canal, cliente, info=None, motor=None, **kw):
                vistos.append(motor)
                return {"resposta": "Hoje: nada atrasado.", "pendente": [], "apps": []}
        with mock.patch.object(S, "AGENTE", Agente()), mock.patch.object(S.FERR, "tem", return_value=True):
            S.gerar_resumo(next(iter(S.PEDIDOS_RESUMO)))
            self.assertIsInstance(vistos[0], D.Claude)
            self.assertEqual(vistos[0].tipo, "resumo:claude", "o Uso da IA: Resumo (Claude API)")
            S.salvar_config({"conversa_ia": "ha"})
            S.gerar_resumo(next(iter(S.PEDIDOS_RESUMO)))
            self.assertIsNone(vistos[1], "com a IA do Home Assistant, sem motor")

            class Cai(Agente):
                def responder(self, *a, **kw):
                    raise P.ErroProvedor(503, "fora")
            S.salvar_config({"conversa_ia": "claude"})
            with mock.patch.object(S, "AGENTE", Cai()), mock.patch.object(S, "log"):
                self.assertIsNone(S.gerar_resumo(next(iter(S.PEDIDOS_RESUMO))), "o direto fora do ar: sem resumo, sem erro")

    def test_as_fontes_ficam_no_canal(self):
        S.salvar_config({"claude_chave": CHAVE, "conversa_ia": "claude"})

        class Agente:
            def responder(self, hist, pessoa, canal, cliente, info=None, motor=None, **kw):
                motor.fontes.append({"titulo": "Loja Exemplo", "url": "https://loja-exemplo.com.br"})
                return {"resposta": "ok", "pendente": [], "apps": []}
        with mock.patch.object(S, "AGENTE", Agente()):
            S.agente_responder([{"papel": "eu", "texto": "oi"}], ANA, "correria", "CorrerIA", {})
        self.assertEqual(S.CANAL.fontes, [{"titulo": "Loja Exemplo", "url": "https://loja-exemplo.com.br"}])


if __name__ == "__main__":
    unittest.main()
