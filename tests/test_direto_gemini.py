"""1.133.0: a Conversa pelo Gemini direto (direto.Gemini) e as ferramentas pelo sentido (direto.Sentido): as
functionDeclarations, o functionCall e o functionResponse, o que volta igual (o thoughtSignature), a mudança que vira o
pedido do sim, a recusa, o corte, a pesquisa na internet pelo buscar (a Busca do Google numa chamada à parte) e os vetores
guardados em /data. Sem rede: um Google de mentira. Dados inventados (Ana)."""
import json
import os
import unittest
from datetime import datetime
from unittest import mock

from tests.base import AppFalso, ServidorFalso, pasta_temp, importar_servidor, FERRAMENTAS_FALSAS
import apps as A
import direto as D
import escopo as E
import ferramentas as F
import ia as I
import provedores as P

ANA = {"id": "person.ana", "nome": "Ana"}
AGORA = datetime(2026, 12, 14, 9, 30)
GEMINI = "teste-chave-do-gemini_" + "g" * 17  # 39 letras, como a do AI Studio
USO = {"promptTokenCount": 800, "candidatesTokenCount": 60, "thoughtsTokenCount": 40, "cachedContentTokenCount": 500}
PROCURAR = {"nome": "procurar", "titulo": "Procurar", "descricao": "Procura um gasto pelo nome.", "grava": False, "apaga": False,
            "entrada": {"type": "object", "properties": {"texto": {"type": "string"}}, "additionalProperties": False}}
PALAVRAS = {"procur": 5, "padaria": 5, "resumo": 7, "contas": 7}
ROTA = "/models/gemini-3.8-flash:generateContent"
ROTA_VETOR = f"/models/{P.VETOR_MODELO}:batchEmbedContents"


def vetor(t):
    """O vetor de mentira: um 1 na posição de cada palavra conhecida (e um pouco na 0, para nenhum ficar zerado)."""
    v = [0.0] * P.DIM
    v[0] = 0.1
    for p, i in PALAVRAS.items():
        if p in t.lower():
            v[i] = 1.0
    return v


def resposta(*partes, parada="STOP", **extra):
    return dict({"candidates": [{"content": {"role": "model", "parts": list(partes)}, "finishReason": parada}], "usageMetadata": USO}, **extra)


def chamada(nome, args=None, i="c1", **extra):
    return dict({"functionCall": dict({"name": nome, "args": args or {}}, **({"id": i} if i else {}))}, **extra)


class Google(ServidorFalso):
    """O Google de mentira: os vetores e o generateContent (a fila; a busca com fonte responde sozinha)."""

    def __init__(self, *fila):
        self.fila, self.buscas, self.vetores = list(fila), [], []

        def gerar(h, c):
            if any("google_search" in t for t in c.get("tools") or []):
                self.buscas.append(c)
                return 200, {"candidates": [{"content": {"parts": [{"text": "O pão está R$ 10,00 na Padaria Exemplo."}]}, "groundingMetadata": {
                    "webSearchQueries": ["preço do pão"], "groundingChunks": [{"web": {"uri": "https://padaria-exemplo.com.br/pao", "title": "Padaria Exemplo"}}]}}],
                    "usageMetadata": {"promptTokenCount": 30, "candidatesTokenCount": 10}}
            x = self.fila.pop(0)
            return x if isinstance(x, tuple) else (200, x)

        def embed(h, c):
            self.vetores.append([(r["taskType"], r["content"]["parts"][0]["text"]) for r in c["requests"]])
            return 200, {"embeddings": [{"values": vetor(r["content"]["parts"][0]["text"])} for r in c["requests"]]}
        super().__init__({ROTA: gerar, ROTA_VETOR: embed})

    def corpos(self):
        return [p[3] for p in self.pedidos if p[1] == ROTA and not any("google_search" in t for t in p[3].get("tools") or [])]


class Base(unittest.TestCase):
    def setUp(self):
        self.share, self.dados = pasta_temp(self), pasta_temp(self)
        self.app = AppFalso("GerencIA", ferramentas=FERRAMENTAS_FALSAS + [PROCURAR])
        self.addCleanup(self.app.fechar)
        self.app.publicar(self.share, "gerencia")
        self.ferr = F.Ferramentas(A.Apps(self.share, print, cache=0), print)
        self.registros, self.logs = [], []
        self.arq = os.path.join(self.dados, "vetores_ferramentas.json")
        P.SO_O_BASICO.clear()

    def google(self, *fila):
        self.srv = Google(*fila)
        self.addCleanup(self.srv.fechar)
        p = mock.patch.object(P, "GEMINI_API", self.srv.url)
        p.start()
        self.addCleanup(p.stop)
        return self.srv

    def sentido(self, **kw):
        return D.Sentido(GEMINI, self.arq, log=self.logs.append, registrar=lambda *a: self.registros.append(a), **kw)

    def motor(self, sentido=None):
        return D.Gemini(GEMINI, "gemini-3.8-flash", sentido=sentido, registrar=lambda *a: self.registros.append(a), log=self.logs.append)

    def responder(self, texto_, canal="correria", historico=None, motor=None, pesquisar=None):
        self.m = motor or self.motor()
        ag = I.Agente(self.ferr, lambda instr: self.fail("a IA do Home Assistant não devia ser chamada"), print, pesquisar=pesquisar)
        hist = (historico or [{"papel": "eu", "texto": "oi"}, {"papel": "ia", "texto": "Oi, Ana!"}]) + [{"papel": "eu", "texto": texto_}]
        return ag.responder(hist, ANA, canal=canal, cliente="CorrerIA", agora=AGORA, motor=self.m)


class TestGemini(Base):
    def test_1_159_o_esforco_vai_escrito_e_sai_no_modelo_que_nao_aceita(self):
        """Sem o thinkingLevel, cada modelo do Gemini tem o seu (os novos, o máximo). O que não aceita responde 400: vai de novo sem
        ele, e as mensagens seguintes já vão sem."""
        recusou = (400, {"error": {"status": "INVALID_ARGUMENT", "message": "Unknown field: thinkingLevel"}})
        srv = self.google(resposta({"text": "Oi, Ana."}), recusou, resposta({"text": "Tudo bem."}), resposta({"text": "Até mais."}))
        esperado = {"maxOutputTokens": 16000, "thinkingConfig": {"thinkingLevel": "medium"}}
        self.assertEqual(self.responder("oi de novo")["resposta"], "Oi, Ana.")
        self.assertEqual(self.responder("tudo bem?")["resposta"], "Tudo bem.")
        self.assertEqual(self.responder("tchau")["resposta"], "Até mais.")
        self.assertEqual([c["generationConfig"] for c in srv.corpos()], [esperado, esperado, {"maxOutputTokens": 16000}, {"maxOutputTokens": 16000}])
        self.assertEqual(len(self.registros), 3, "a recusa que se resolveu não conta como um pedido com erro")

    def test_chama_a_funcao_e_devolve_o_resultado(self):
        pensou = {"text": "", "thought": True, "thoughtSignature": "assinatura-de-mentira"}
        srv = self.google(resposta(pensou, chamada("gerencia__resumo", thoughtSignature="sig-2")), resposta({"text": "Hoje são 3 contas."}))
        r = self.responder("quanto tenho de contas hoje?")
        self.assertEqual(r["resposta"], "Hoje são 3 contas.")
        self.assertEqual(self.app.feitos[-1]["nome"], "resumo")
        c1, c2 = srv.corpos()
        for k in ("temperature", "topP", "topK"):
            self.assertNotIn(k, c1["generationConfig"])
        decl = c1["tools"][0]["functionDeclarations"]
        nomes = [d["name"] for d in decl]
        self.assertEqual(nomes, sorted(nomes))
        self.assertIn("gerencia__procurar", nomes)
        lancar = next(d for d in decl if d["name"] == "gerencia__lancar")
        self.assertEqual(lancar["parameters"]["type"], "OBJECT")
        self.assertIn(D.RESUMO, lancar["parameters"]["properties"])
        self.assertTrue(lancar["description"].startswith("[grava"))
        sistema = c1["systemInstruction"]["parts"][0]["text"]
        self.assertNotIn("tool_search_tool_bm25", sistema)
        self.assertIn("mais ferramentas", sistema)
        self.assertEqual([m["role"] for m in c1["contents"]], ["user", "model", "user"])
        self.assertIn("Ana", c1["contents"][-1]["parts"][0]["text"])
        # o que o Gemini devolveu volta igual (as assinaturas) e o resultado no functionResponse, com o id
        self.assertEqual(c2["contents"][-2], {"role": "model", "parts": [pensou, chamada("gerencia__resumo", thoughtSignature="sig-2")]})
        fr = c2["contents"][-1]["parts"][0]["functionResponse"]
        self.assertEqual((fr["name"], fr["id"]), ("gerencia__resumo", "c1"))
        self.assertIn("3 contas", fr["response"]["resultado"])
        self.assertEqual(self.registros[0][0], "conversa:gemini")
        self.assertEqual(self.registros[0][2], {"entrada": 800, "saida": 100})
        self.assertTrue(any("500 do cache" in x for x in self.logs))

    def test_erro_do_app_e_chamada_sem_id(self):
        srv = self.google(resposta(chamada("gerencia__resumo", i=None), chamada("nada__disso", i=None)),
                          resposta({"text": "Pronto."}))
        self.responder("procura a feira")
        partes = srv.corpos()[1]["contents"][-1]["parts"]
        self.assertEqual([("id" in p["functionResponse"], list(p["functionResponse"]["response"])) for p in partes[:2]],
                         [(False, ["resultado"]), (False, ["erro"])])

    def test_gravar_vira_o_pedido_do_sim(self):
        srv = self.google(resposta(chamada("gerencia__lancar", {"descricao": "Padaria", "valor": 25, D.RESUMO: "Lançar R$ 25,00 de Padaria"})))
        r = self.responder("lança 25 de padaria")
        self.assertEqual(len(srv.corpos()), 1)
        self.assertEqual(r["pendente"][0]["resumo"], "Lançar R$ 25,00 de Padaria")
        self.assertEqual(r["pendente"][0]["argumentos"], {"descricao": "Padaria", "valor": 25})
        self.assertEqual(self.app.feitos, [])

    def test_recusa_e_corte(self):
        self.google({"promptFeedback": {"blockReason": "SAFETY"}, "usageMetadata": USO})
        self.assertIn("não quis responder", self.responder("algo proibido")["resposta"])
        self.assertTrue(any("recusou (SAFETY)" in x for x in self.logs))
        self.google(resposta({"text": "Começo"}, chamada("gerencia__resumo"), parada="MAX_TOKENS"))
        r = self.responder("conta tudo")
        self.assertIn("cortada", r["resposta"])
        self.assertEqual(self.app.feitos, [])

    def test_pesquisa_na_internet_pelo_buscar(self):
        nome = D.nome_claude(I.PESQUISA)
        srv = self.google(resposta(chamada(nome, {"pesquisa": "preço do pão hoje"})), resposta({"text": "Está R$ 10,00."}))
        r = self.responder("quanto está o pão?")
        self.assertEqual(r["resposta"], "Está R$ 10,00.")
        self.assertEqual(len(srv.buscas), 1)
        self.assertEqual(srv.buscas[0]["tools"], [{"google_search": {}}])
        self.assertEqual(self.m.fontes, [{"titulo": "Padaria Exemplo", "url": "https://padaria-exemplo.com.br/pao"}])
        self.assertIn("R$ 10,00", srv.corpos()[1]["contents"][-1]["parts"][0]["functionResponse"]["response"]["resultado"])
        self.assertIn(("pesquisa:gemini"), [x[0] for x in self.registros])

    def test_whatsapp_sem_pesquisa(self):
        srv = self.google(resposta({"text": "Oi."}))
        self.responder("oi", canal="whatsapp")
        self.assertNotIn(D.nome_claude(I.PESQUISA), [d["name"] for d in srv.corpos()[0]["tools"][0]["functionDeclarations"]])

    def test_erro_do_google_sobe_e_a_pesquisa_que_falha_vira_erro(self):
        self.google((500, {"error": {"message": "interno"}}))
        with self.assertRaises(P.ErroProvedor):
            self.responder("oi?")
        self.assertTrue(self.registros[-1][4])
        m = self.motor()
        with mock.patch.object(P, "buscar", side_effect=P.ErroProvedor(503, "O Google não respondeu agora.")), self.assertRaises(I.ErroIA):
            m.pesquisar("pão")


class TestSentido(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch.object(E, "CABE_TUDO", 0)  # o catálogo de teste é pequeno: faz o escopo filtrar («padaria» não é de app nenhum)
        p.start()
        self.addCleanup(p.stop)

    def test_soma_as_mais_perto_e_guarda_os_vetores(self):
        srv = self.google(resposta({"text": "Achei."}), resposta({"text": "De novo."}))
        s = self.sentido(k=1)
        self.responder("acha a padaria", motor=self.motor(sentido=s))
        nomes = [d["name"] for d in srv.corpos()[0]["tools"][0]["functionDeclarations"]]
        self.assertIn("gerencia__procurar", nomes)
        tipos = [t for lote in srv.vetores for t, _ in lote]
        self.assertEqual(tipos.count("RETRIEVAL_QUERY"), 1)
        self.assertGreater(tipos.count("RETRIEVAL_DOCUMENT"), 1)
        with open(self.arq, encoding="utf-8") as f:
            guardado = json.load(f)
        self.assertTrue(all(len(k) == 64 and len(v) == P.DIM for k, v in guardado.items()))
        self.assertTrue(any("ferramentas pelo sentido" in x for x in self.logs))
        # a segunda vez, só a pergunta vai ao Google
        srv.vetores.clear()
        self.responder("acha a padaria", motor=self.motor(sentido=s))
        self.assertEqual([t for lote in srv.vetores for t, _ in lote], ["RETRIEVAL_QUERY"])

    def test_sem_esperar_os_vetores_vem_em_segundo_plano(self):
        srv = self.google()
        s = self.sentido(esperar=False)
        todas = self.ferr.todas()
        hist = [{"papel": "eu", "texto": "acha a padaria"}]
        base = E.escolher(todas, hist)
        self.assertEqual(s.escolher(todas, hist), base)  # desta vez, o escopo sozinho
        s.fio.join(5)
        self.assertTrue(os.path.exists(self.arq))
        self.assertTrue(any("as ferramentas pelo sentido não vieram" in x for x in self.logs))
        self.assertNotEqual(s.escolher(todas, hist)["ids"], set())
        self.assertIsNotNone(s.tamanhos)
        self.assertTrue(srv.vetores)

    def test_erro_do_google_fica_o_escopo(self):
        self.google()
        s = D.Sentido(GEMINI, self.arq, log=self.logs.append)
        todas = self.ferr.todas()
        hist = [{"papel": "eu", "texto": "acha a padaria"}]
        with mock.patch.object(P, "vetores", side_effect=P.ErroProvedor(503, "O Google não respondeu agora.")):
            self.assertEqual(s.escolher(todas, hist), E.escolher(todas, hist))
        self.assertEqual(s.melhores(todas, [{"papel": "eu", "texto": ""}]), [])

    def test_tudo_cabe_nada_vai_ao_google(self):
        srv = self.google()
        todas = self.ferr.todas()
        with mock.patch.object(E, "CABE_TUDO", 10 ** 9):
            self.assertFalse(self.sentido().escolher(todas, [{"papel": "eu", "texto": "oi"}])["filtrou"])
        self.assertEqual(srv.pedidos, [])


class TestPartes(unittest.TestCase):
    def test_esquema_gemini(self):
        s = {"type": "object", "required": ["a", "z"], "properties": {
            "a": {"type": ["string", "null"], "enum": ["x", "y"], "description": "um"},
            "b": {"anyOf": [{"type": "null"}, {"type": "integer"}]},
            "c": {"type": "array", "items": {"type": "object", "properties": {"d": {"type": "number"}}}},
            "e": {"type": "integer", "enum": [1, 2]}, "f": "torto"}}
        g = D.esquema_gemini(s)
        self.assertEqual(g["required"], ["a"])
        self.assertEqual(g["properties"]["a"], {"type": "STRING", "description": "um", "nullable": True, "enum": ["x", "y"]})
        self.assertEqual(g["properties"]["b"], {"type": "INTEGER", "nullable": True})
        self.assertEqual(g["properties"]["c"]["items"]["properties"]["d"], {"type": "NUMBER"})
        self.assertEqual(g["properties"]["e"], {"type": "INTEGER"})
        self.assertEqual(g["properties"]["f"], {"type": "STRING"})
        f = {"id": "x_y", "nome": "y", "app": {"app": "x", "nome": "X"}, "grava": False, "descricao": "Lê."}
        self.assertNotIn("parameters", D.declaracoes([f], {"x_y": "x__y"})[0])

    def test_pergunta_e_resposta_anterior(self):
        hist = [{"papel": "eu", "texto": "antes"}, {"papel": "ia", "texto": "ok", "usou": [{"ferramenta": "a_b"}, {"ferramenta": "nao_existe"}]},
                {"papel": "eu", "texto": "IMEI 356938035643809 do celular"}]
        self.assertNotIn("356938035643809", D.pergunta_de(hist))
        self.assertEqual(D.da_resposta_anterior(hist, [{"id": "a_b"}]), {"a_b"})


S = importar_servidor()


class TestServidor(unittest.TestCase):
    def setUp(self):
        self.antes = S.ler_config()
        self.addCleanup(lambda: S.gravar_config(self.antes))

    def test_gemini_direto_so_com_a_chave(self):
        S.salvar_config({"gemini_chave": ""})
        with self.assertRaises(ValueError):
            S.salvar_config({"conversa_ia": "gemini"})
        S.salvar_config({"gemini_chave": GEMINI, "conversa_ia": "gemini"})
        e = S.estado()["conversa_ia"]
        self.assertEqual(e["escolhida"], "gemini")
        self.assertIn({"id": "gemini", "nome": "Gemini API", "modelo": "Gemini Helium"}, e["opcoes"])
        m = S.motor_conversa("whatsapp")
        self.assertIsInstance(m, D.Gemini)
        self.assertEqual(m.tipo, "whatsapp:gemini")
        self.assertIsInstance(m.sentido, D.Sentido)
        self.assertTrue(m.sentido.esperar)


class TestSentidoNaIADoHomeAssistant(Base):
    """1.134.0: na IA do Home Assistant, com a chave do Gemini e a chave «Escolher as ferramentas pelo sentido» ligada, as
    ferramentas do sentido se juntam às do escopo; sem os vetores, o escopo sozinho (e eles vêm em segundo plano)."""

    def setUp(self):
        super().setUp()
        p = mock.patch.object(E, "CABE_TUDO", 0)
        p.start()
        self.addCleanup(p.stop)

    def pedidos(self, sentido=None):
        vistos = []
        ag = I.Agente(self.ferr, lambda instr: vistos.append(instr) or {"chamar": [], "resposta": "Ok."}, print)
        ag.responder([{"papel": "eu", "texto": "acha a padaria"}], ANA, canal="correria", cliente="CorrerIA", agora=AGORA, sentido=sentido)
        return vistos

    def test_a_ia_do_home_assistant_recebe_as_do_sentido(self):
        srv = self.google()
        self.sentido().documentos(self.ferr.todas())  # os vetores já guardados
        s = self.sentido(timeout=3, esperar=False)
        self.assertIn("gerencia_procurar", self.pedidos(s)[0])
        self.assertNotIn("gerencia_procurar", self.pedidos()[0])
        self.assertTrue(any("ferramentas pelo sentido: " in x and "letras" in x for x in self.logs))
        self.assertEqual(srv.vetores[-1][0][0], "RETRIEVAL_QUERY")


class TestServidorSentido(unittest.TestCase):
    def setUp(self):
        self.antes = S.ler_config()
        self.addCleanup(lambda: S.gravar_config(self.antes))

    def test_o_padrao_segue_o_google_da_conversa(self):
        S.salvar_config({"gemini_chave": "", "conversa_ia": "ha"})
        self.assertEqual(S.estado()["conversa_ia"]["sentido"], {"pode": False, "ligado": False})
        self.assertIsNone(S.sentido_ha(S.ler_config()))
        S.salvar_config({"gemini_chave": GEMINI})
        self.assertIsNone(S.ler_config()["sentido"])
        with mock.patch.object(S, "nome_da_ia", return_value="Google AI Task"):
            self.assertTrue(S.sentido_ligado(S.ler_config()))
            s = S.sentido_ha(S.ler_config())
            self.assertEqual((type(s), s.timeout, s.esperar), (D.Sentido, 3, False))
        with mock.patch.object(S, "nome_da_ia", return_value="Outra IA"):
            self.assertFalse(S.sentido_ligado(S.ler_config()))
            S.salvar_config({"sentido": True})
            self.assertTrue(S.sentido_ligado(S.ler_config()))
        S.salvar_config({"sentido": False})
        with mock.patch.object(S, "nome_da_ia", return_value="Google AI Task"):
            self.assertFalse(S.sentido_ligado(S.ler_config()))

    def test_agente_responder_passa_o_sentido_para_a_ia_do_home_assistant(self):
        S.salvar_config({"gemini_chave": GEMINI, "sentido": True, "conversa_ia": "ha"})
        vistos = []

        class Agente:
            def responder(self, hist, pessoa, canal, cliente, info=None, motor=None, sentido=None, **kw):
                vistos.append((motor, sentido))
                return {"resposta": "ok", "pendente": [], "apps": []}
        with mock.patch.object(S, "AGENTE", Agente()):
            S.agente_responder([{"papel": "eu", "texto": "oi"}], ANA, "correria", "CorrerIA", {})
        self.assertIsNone(vistos[0][0])
        self.assertIsInstance(vistos[0][1], D.Sentido)


if __name__ == "__main__":
    unittest.main()
