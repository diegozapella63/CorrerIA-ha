"""1.126.0: o filtro das ferramentas de cada pergunta (escopo.py) com as 25 perguntas de teste (tests/ia/perguntas.json) e a
família de mentira com os nomes de verdade (tests/ia/familia.py): cada pergunta leva as ferramentas que precisa, e nunca
todas. E o ia.Agente: traz o app que faltou, pela ferramenta de trazer ou pelo nome; a continuação leva as ferramentas da
resposta anterior; o tamanho de cada rodada fica no info."""
import json
import os
import sys
import unittest
from datetime import datetime

from tests.base import importar_servidor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ia"))
import familia  # noqa: E402
import escopo as E  # noqa: E402
import ia as I  # noqa: E402
import rondas  # noqa: E402

ANA = {"id": "person.ana", "nome": "Ana"}
AGORA = datetime(2026, 12, 14, 9, 30)


class IAFalsa:
    def __init__(self, *respostas):
        self.fila, self.pedidos = list(respostas), []

    def __call__(self, instrucoes):
        self.pedidos.append(instrucoes)
        return self.fila.pop(0)


class TestPerguntas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S = importar_servidor()
        cls.proprias = [(p[0], lambda a, pe: "ok (teste)") for p in S.FERR.proprias]
        cls.lista = familia.perguntas()

    def ferr(self, q=None):
        q = q or {}
        return familia.ferramentas(desligados=q.get("desligados", ()), fora_do_ar=q.get("fora_do_ar", ()), proprias=self.proprias)

    def test_sao_as_25_com_o_esperado(self):
        self.assertEqual([q["n"] for q in self.lista], list(range(1, 26)))
        for q in self.lista:
            self.assertTrue(q["pergunta"] and isinstance(q["apps"], list) and isinstance(q["ferramentas"], list) and q["errado"], q["n"])

    def test_o_filtro_leva_o_que_cada_pergunta_precisa_e_nunca_tudo(self):
        """A guarda principal do filtro: para cada pergunta, as ferramentas esperadas vão na primeira rodada, e não vai tudo."""
        partes = []
        for q in self.lista:
            if q.get("sem_ia"):
                continue
            with self.subTest(n=q["n"], pergunta=q["pergunta"]):
                ferr = self.ferr(q)
                todas = familia.todas_do_agente(ferr)
                hist, anexo, foco = familia.montar(q, ferr)
                esc = E.escolher(todas, hist, anexo=anexo, foco=foco)
                self.assertEqual(set(q["ferramentas"]) - esc["ids"], set(), esc["motivo"])
                for a in q["apps"]:
                    self.assertTrue(any(i.split("_", 1)[0] == a for i in esc["ids"]), (a, esc["motivo"]))
                self.assertTrue(esc["filtrou"])
                vai = sum(E.tamanho(f) for f in todas if f["id"] in esc["ids"])
                partes.append(vai / sum(E.tamanho(f) for f in todas))
        self.assertLess(max(partes), 0.6, "nenhuma pergunta leva mais que 60% do catálogo")
        self.assertLess(sum(partes) / len(partes), 0.35, "na média, um terço do catálogo ou menos")

    def test_cada_etapa_das_rondas_leva_as_ferramentas_dela(self):
        """O pedido de cada etapa pronta cita as ferramentas que ela usa («Use resolvia_tarefas»): todas vão, com o app da etapa."""
        ferr = self.ferr()
        todas = familia.todas_do_agente(ferr)
        ids = {f["id"] for f in todas}
        n = 0
        for rid, r in rondas.RONDAS.items():
            for e in r["etapas"]:
                ped = rondas.pedido(rid, e["id"], "Sala" if r.get("por_comodo") else "", ferr.todas(), 1, 3)
                if not ped:
                    continue
                with self.subTest(ronda=rid, etapa=e["id"]):
                    esc = E.escolher(todas, [{"papel": "eu", "texto": ped}], foco={e["app"]})
                    citadas = {m.group(0) for m in E.ID_RE.finditer(ped)} & ids
                    self.assertEqual((citadas | ({e["precisa"]} & ids)) - esc["ids"], set())
                    n += 1
        self.assertGreater(n, 20)

    def test_largo_ou_sem_pista_vai_o_resumo_de_cada_app(self):
        todas = familia.todas_do_agente(self.ferr())
        esc = E.escolher(todas, [{"papel": "eu", "texto": "oi, tudo bem?"}])
        self.assertIn("o resumo de cada app", esc["motivo"])
        self.assertTrue({"gerencia_resumo", "economia_lista", "inventario_resumo", "odisseia_resumo", "memoria_resumo"} <= esc["ids"])
        self.assertNotIn("gerencia_lancar", esc["ids"], "nunca tudo")
        self.assertEqual(esc["apps"], set())

    def test_continuacao_e_conversa_de_antes(self):
        todas = familia.todas_do_agente(self.ferr())
        hist = [{"papel": "eu", "texto": "Quais filmes a Ana quer ver?"}, {"papel": "ia", "app": "OdisseIA", "texto": "Dois filmes."},
                {"papel": "eu", "texto": "e o Beto?"}]
        self.assertIn("odisseia", E.escolher(todas, hist)["apps"], "a resposta anterior, pelo nome do app embaixo dela")
        hist[1] = {"papel": "ia", "texto": "Dois filmes."}
        hist[-1]["texto"] = "Tem alguma coisa nova sobre isso que vocês sabem dizer para a gente hoje à noite?"
        esc = E.escolher(todas, hist)
        self.assertIn("conversa: odisseia", esc["motivo"], "sem pista nesta: as mensagens de antes da pessoa")

    def test_as_de_mudar_o_correria_vem_quando_pedidas(self):
        """O núcleo leva as de ler do CorrerIA e a de lembrar; as de mudar o quadro, as rondas e as opções, só quando a pergunta fala delas."""
        todas = familia.todas_do_agente(self.ferr())
        esc = E.escolher(todas, [{"papel": "eu", "texto": "Quanto tenho de saldo?"}])
        self.assertTrue({"correria_quadro", "correria_rondas", "correria_lembrar", "correria_indicadores_da_casa"} <= esc["ids"])
        self.assertFalse({"correria_mudar_quadro", "correria_editar_ronda", "correria_mudar_opcoes"} & esc["ids"])
        esc = E.escolher(todas, [{"papel": "eu", "texto": "Põe o quadro da energia no bloco de cima"}])
        self.assertIn("correria_mudar_quadro", esc["ids"])
        esc = E.escolher(todas, [{"papel": "eu", "texto": "Use correria_rondas e correria_mudar_opcoes."}])
        self.assertIn("correria_mudar_opcoes", esc["ids"], "citada pelo nome: só ela")
        self.assertNotIn("correria_editar_ronda", esc["ids"])

    def test_catalogo_pequeno_vai_inteiro(self):
        cat = familia.catalogo_de_teste()
        so = {"resolvia": dict(cat["resolvia"], ferramentas=cat["resolvia"]["ferramentas"][:5])}
        ferr = familia.ferramentas(catalogo=so)
        todas = familia.todas_do_agente(ferr)
        esc = E.escolher(todas, [{"papel": "eu", "texto": "oi"}])
        self.assertEqual((esc["filtrou"], esc["ids"]), (False, {f["id"] for f in todas}))


class TestAgenteComFiltro(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        S = importar_servidor()
        cls.proprias = [(p[0], lambda a, pe: "ok (teste)") for p in S.FERR.proprias]

    def agente(self, *respostas, **k):
        self.ferr = familia.ferramentas(proprias=self.proprias, **k)
        self.ia = IAFalsa(*respostas)
        return I.Agente(self.ferr, self.ia, print, pesquisar=lambda q: "achei (teste)", lembrancas=lambda: [])

    def test_traz_o_app_que_faltou_e_ganha_uma_rodada(self):
        ag = self.agente({"chamar": [{"ferramenta": "gerencia_resumo", "argumentos": {}}]},
                         {"chamar": [{"ferramenta": I.MAIS_ID, "argumentos": {"app": "OdisseIA"}}]},
                         {"chamar": [{"ferramenta": I.MAIS_ID, "argumentos": {"app": "xadrez"}}]},
                         {"chamar": [{"ferramenta": "odisseia_buscar", "argumentos": {"texto": "Duna"}}]},
                         {"resposta": "A Ana quer ver Duna."})
        info = {}
        r = ag.responder([{"papel": "eu", "texto": "Quanto tenho de saldo? E aquela outra coisa da Ana?"}], ANA, "correria", "CorrerIA", AGORA, info=info)
        self.assertEqual(r["resposta"], "A Ana quer ver Duna.")
        p1, p2, p3, p4, p5 = self.ia.pedidos
        self.assertNotIn("odisseia_buscar |", p1, "a OdisseIA não veio na primeira")
        self.assertIn(f"{I.MAIS_ID} | lê | CorrerIA: Traz todas as ferramentas de um app", p1)
        self.assertIn("chame correria_mais_ferramentas com o app", p1)
        self.assertIn("- OdisseIA (filmes, séries, jogos e livros", p1, "os apps de fora vão com o nome e o assunto")
        self.assertIn("Pronto: as ferramentas do OdisseIA estão na lista agora.", p3)
        self.assertIn("odisseia_buscar |", p3)
        self.assertIn("ERRO: esse app não está entre os que faltam", p4)
        self.assertEqual(len(info["letras"]), 5, "uma rodada a mais, depois de trazer um app")
        self.assertLess(info["letras"][0], info["letras"][2], "o pedido cresce com o app que veio")
        self.assertEqual([u["ferramenta"] for u in info["usou"]], ["gerencia_resumo", "odisseia_buscar"])
        self.assertIn("OdisseIA", info["apps"])
        self.assertLess(info["ferramentas"], info["todas"])

    def test_chamar_pelo_nome_traz_o_app(self):
        ag = self.agente({"chamar": [{"ferramenta": "memoria_buscar", "argumentos": {"texto": "senha do wi-fi"}}]}, {"resposta": "Está na folha Casa."})
        info = {}
        ag.responder([{"papel": "eu", "texto": "Quanto tenho de saldo?"}], ANA, "correria", "CorrerIA", AGORA, info=info)
        self.assertIn(("memoria_buscar", {"texto": "senha do wi-fi"}), self.ferr.apps.chamadas, "a chamada vale")
        self.assertIn("memoria_nova_folha |", self.ia.pedidos[1], "e o app veio inteiro")

    def test_a_continuacao_leva_as_ferramentas_de_antes(self):
        ag = self.agente({"resposta": "R$ 690,10."})
        hist = [{"papel": "eu", "texto": "Estou gastando mais com mercado este mês?"},
                {"papel": "ia", "app": "GerencIA", "texto": "Sim: R$ 812,40.", "usou": [{"ferramenta": "gerencia_comparar_meses", "argumentos": {"mes": "2026-12"}}]},
                {"papel": "eu", "texto": "E no mês passado?"}]
        ag.responder(hist, ANA, "correria", "CorrerIA", AGORA)
        p = self.ia.pedidos[0]
        self.assertIn('IA (GerencIA) [usou: gerencia_comparar_meses {"mes":"2026-12"}]: Sim: R$ 812,40.', p)
        self.assertIn("Numa continuação curta («e no mês passado?», «e a Carla?»", p)
        self.assertIn("gerencia_comparar_meses |", p)
        self.assertIn("Pedido de análise («análise», «como estamos», «o que piorou»", p)
        self.assertIn("chame primeiro correria_indicadores_da_casa", p)

    def test_o_arquivo_lido_traz_as_de_gravar_do_app(self):
        ag = self.agente({"chamar": [{"ferramenta": "economia_ler_arquivo", "argumentos": {"nota": True}}]}, {"resposta": "Li a nota."})
        foto = [{"tipo": "image/jpeg", "nome": "nota.jpg", "b64": "data:image/jpeg;base64,/9j/"}]
        ag.responder([{"papel": "eu", "texto": "Mandei uma foto."}], ANA, "correria", "CorrerIA", AGORA, foto="foto JPG", anexo=foto)
        p1, p2 = self.ia.pedidos
        self.assertNotIn("economia_comprei |", p1)
        self.assertIn("economia_ler_arquivo com nota true", p1, "a regra da nota cita as que vêm depois da leitura")
        self.assertIn("o gasto no gerencia_lancar", p1)
        self.assertIn("economia_comprei |", p2, "leu o arquivo: as de gravar do EconomIA vêm")

    def test_usou_curto(self):
        longo = {"texto": "x" * 300, "lista": list(range(9)), "sub": {"a": "y" * 90}}
        u = I.usou_curto([{"ferramenta": "memoria_nova_folha", "argumentos": longo}, {"ferramenta": "memoria_nova_folha", "argumentos": longo},
                          {"ferramenta": I.MAIS_ID, "argumentos": {"app": "memoria"}}, "lixo", {"ferramenta": ""},
                          {"ferramenta": "a_1", "argumentos": "nao"}, {"ferramenta": "a_2"}, {"ferramenta": "a_3"}, {"ferramenta": "a_4"}])
        self.assertEqual(u[0], {"ferramenta": "memoria_nova_folha", "argumentos": {"texto": "x" * 80, "lista": [0, 1, 2, 3, 4], "sub": {"a": "y" * 80}}})
        self.assertEqual([x["ferramenta"] for x in u], ["memoria_nova_folha", "a_1", "a_2", "a_3"], "sem repetir e sem a de trazer apps, até 4")
        self.assertEqual(u[1]["argumentos"], {})

    def test_app_pedido(self):
        nomes = {"inventario": "InventarIA", "odisseia": "OdisseIA", "casa": "Casa"}
        faltam = list(nomes)
        for pedido, esperado in (("inventário", "inventario"), ("InventarIA", "inventario"), ("odisseia", "odisseia"), ("Casa", "casa"),
                                 ("xa", None), ("gerencia", None), (3, None)):
            self.assertEqual(I.app_pedido({"app": pedido}, faltam, nomes), esperado, pedido)
        self.assertIsNone(I.app_pedido("nada", faltam, nomes))


if __name__ == "__main__":
    unittest.main()
