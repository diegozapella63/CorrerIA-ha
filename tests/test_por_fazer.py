"""CorrerIA 1.168.0 (CO-R50): o quadro pronto «InventarIA: por fazer», com as notas por lançar e as novidades para ler (os dois
números que o agora do InventarIA manda desde a 1.215.0 dele). Sem eles, o quadro não aparece para escolher. Tudo inventado."""
import json
import os
import unittest
from unittest import mock

from tests import base

S = base.importar_servidor()
import quadro as Q  # noqa: E402

AGORA_F = [{"nome": "agora", "titulo": "Agora", "descricao": "O que precisa de atenção.", "grava": False, "apaga": False,
            "entrada": {"type": "object", "properties": {}, "additionalProperties": False}}]


def agora(notas=0, novas=0, recall=False, cons=0):
    """A resposta do agora do InventarIA, na ordem dele: os recalls, os consumíveis (até 40), as notas (até 4) e as novidades (até 4)."""
    ler = [{"texto": n, "detalhe": "novidade: som novo", "tipo": "novidade"} for n in ("Televisão", "Aspirador", "Geladeira", "Notebook")][:novas]
    if recall:
        ler[0] = {"texto": "Televisão", "detalhe": "Recall da fonte", "tom": "atrasado", "tipo": "recall"}
    papel = [{"texto": n, "detalhe": "nota por lançar · 24/12/2026", "tipo": "nota"} for n in ("Mercado Sol", "Farmácia Lua", "Padaria Exemplo", "Posto Exemplo")][:notas]
    linhas = ler[:1] * recall + [{"texto": f"Consumível {i}", "detalhe": "acaba amanhã", "tipo": "consumivel"} for i in range(min(40, cons))]
    return {"linhas": linhas + papel + ler[recall:], "total": cons + notas + novas, **({"notas_por_lancar": notas} if notas else {}),
            **({"novidades_para_ler": novas} if novas else {})}


def linhas(**k):
    return Q.linhas_modelo("por_fazer", [], {}, {"inventario": S.limpar_agora(agora(**k))})


class TestPorFazer(unittest.TestCase):
    def test_no_catalogo_no_fim_e_com_o_icone(self):
        self.assertEqual(Q.MODELOS[-1], ("por_fazer", "InventarIA: por fazer", "As notas por lançar e as novidades para ler.", "inventario"))
        self.assertEqual((Q.VIS["por_fazer"], Q.IC_PAGINA["por_fazer"]), ("numeros", "tarefa"))
        self.assertLessEqual(len(Q.MODELOS) + len(Q.PRONTAS), Q.MAX_LISTAS)
        with open(os.path.join(os.path.dirname(Q.__file__), "www", "app.js"), encoding="utf-8") as f:
            self.assertIn("por_fazer: 'list-checks'", f.read())

    def test_os_dois_numeros_com_os_nomes(self):
        self.assertEqual(linhas(notas=2, novas=1), [
            {"nome": "Notas por lançar", "valor": "2 · Mercado Sol e Farmácia Lua",
             "cartao": {"ic": "nota", "grande": "2", "pequeno": "Mercado Sol e Farmácia Lua"}},
            {"nome": "Novidades", "valor": "1 · Televisão", "cartao": {"ic": "novidade", "grande": "1", "pequeno": "Televisão"}}])
        self.assertEqual([l["valor"] for l in linhas(notas=3)], ["3 · Mercado Sol, Farmácia Lua e mais\u00a01"], "sem novidades, só as notas")
        self.assertEqual(linhas(), [{"nome": "Notas e novidades", "valor": "Em dia", "nada": True}], "o InventarIA em dia")
        self.assertEqual(Q.linhas_modelo("por_fazer", [], {}, {}), [], "o InventarIA fora: sem o quadro")

    def test_o_recall_em_vermelho(self):
        l = linhas(novas=2, recall=True)[0]
        self.assertEqual((l["tom"], l["cartao"]["ic"], l["valor"]), ("atrasado", "recall", "2 · Televisão e Aspirador"))

    def test_os_nomes_vem_tambem_das_linhas_que_nao_cabem(self):
        """Com muitos consumíveis na frente, as notas e as novidades podem passar das AGORA_LINHAS que o CorrerIA guarda (1.170.1: eram 8)."""
        with mock.patch.object(S, "AGORA_LINHAS", 8):
            v = S.limpar_agora(agora(notas=2, novas=2, cons=12))
        self.assertEqual({l["tipo"] for l in v["linhas"]}, {"consumivel"})
        self.assertEqual([l["valor"] for l in Q.linhas_modelo("por_fazer", [], {}, {"inventario": v})],
                         ["2 · Mercado Sol e Farmácia Lua", "2 · Televisão e Aspirador"])
        so_o_numero = S.limpar_agora({"linhas": [{"tipo": "nota"}, "lixo"], "total": 3, "notas_por_lancar": 3})
        self.assertEqual(Q._por_fazer(so_o_numero), [{"nome": "Notas por lançar", "valor": "3", "cartao": {"ic": "nota", "grande": "3"}}], "sem os nomes, só o número")

    def test_a_pagina_no_desenho_dos_numeros(self):
        q = {"ligado": True, "listas": [{"id": "por_fazer", "pronta": "por_fazer", "bloco": "dir_baixo", "ligada": True}]}
        p = next(x for x in Q.paginas(q, [], {}, apps={"inventario": S.limpar_agora(agora(notas=1))}) if x["id"] == "por_fazer")
        self.assertEqual((p["titulo"], p["bloco"], p["estilo"], p["vis"], p["ic"]), ("InventarIA: por fazer", "dir_baixo", "proprio", "numeros", "tarefa"))


class TestComOApp(unittest.TestCase):
    """O InventarIA de mentira, com a versão e o que está ligado nele."""
    def setUp(self):
        self.app = base.AppFalso("InventarIA", AGORA_F)
        self.addCleanup(self.app.fechar)
        self.app.rotas["/api/integracao/ferramentas"] = lambda h, c: (200, {"instrucoes": "", "ferramentas": AGORA_F}) if h.command == "GET" else \
            (200, {"texto": json.dumps(self.diz)})
        self.diz = agora(notas=2, novas=3, cons=9)
        self.share = base.pasta_temp(self)
        for p in (mock.patch.object(S.APPS, "share_dir", self.share), mock.patch.object(S, "TOKEN", "x"), mock.patch.dict(S.APPS._ferr, clear=True),
                  mock.patch.dict(S.APPS._falhas, clear=True), mock.patch.dict(S._apps_cache, t=0.0, v=None, indo=False)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(lambda: S.APPS.lista(forcar=True))

    def publicar(self, versao="1.215.0", **recursos):
        self.app.publicar(self.share, "inventario", recursos=recursos or None)
        arq = os.path.join(self.share, "inventario", "correria.json")
        with open(arq, encoding="utf-8") as f:
            d = json.load(f)
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(dict(d, versao=versao), f)
        S.APPS.lista(forcar=True)

    def modelo(self):
        return next(m for m in S.quadro_modelos() if m["tipo"] == "por_fazer")

    def test_aparece_para_escolher_so_com_os_numeros(self):
        S.APPS.lista(forcar=True)
        self.assertEqual((self.modelo()["disponivel"], self.modelo()["fora"]), (False, True), "sem o InventarIA")
        self.publicar()
        m = self.modelo()
        self.assertEqual((m["disponivel"], m["porque"], "fora" in m), (True, "", False))
        self.assertFalse(S.quadro_desligado("por_fazer"))
        self.publicar(versao="1.214.3")
        self.assertEqual((self.modelo()["porque"], self.modelo()["fora"]), ("Atualize o InventarIA.", True), "a versão de antes não manda os números")
        self.publicar(versao="1.222.3", areas=False, consumiveis=False, novidades=False)
        self.assertEqual((self.modelo()["porque"], self.modelo()["fora"]), ("Desligado no InventarIA.", True))
        for liga in ("areas", "consumiveis", "novidades"):  # as notas são dos itens da casa e dos consumíveis; as novidades, delas
            self.publicar(**{k: k == liga for k in ("areas", "consumiveis", "novidades")})
            self.assertTrue(self.modelo()["disponivel"], liga)
        # os outros quadros prontos do InventarIA seguem à vista, com o porquê, como sempre
        self.assertNotIn("fora", next(x for x in S.quadro_modelos() if x["tipo"] == "garantias"))

    def test_o_quadro_de_ponta_a_ponta(self):
        """1.168.0: o outros se perdia no guardado, e o «E mais» do Consumíveis e garantias contava as notas e as novidades."""
        self.publicar()
        q = S.quadro.limpar({"ligado": True, "listas": [{"id": t, "pronta": t, "ligada": True} for t in ("por_fazer", "estoque")]})
        pags = {p["id"]: [l["nome"] + ": " + l["valor"] for l in p["linhas"]] for p in S._quadro_de(q, [], {}) if "linhas" in p}
        self.assertEqual(pags["por_fazer"], ["Notas por lançar: 2 · Mercado Sol e Farmácia Lua", "Novidades: 3 · Televisão, Aspirador e mais\u00a01"])
        self.assertEqual(pags["estoque"][-1], "E mais 2: ", "9 consumíveis: 7 e mais 2, sem as 2 notas e as 3 novidades na conta")
        self.publicar(versao="1.200.0")
        self.assertNotIn("por_fazer", {p["id"] for p in S._quadro_de(q, [], {})}, "um InventarIA de antes: sem a página")

    def test_a_ia_so_oferece_com_os_numeros(self):
        with mock.patch.object(S, "quadro_estados", lambda: ([], {})), mock.patch.object(S, "assist_expostos", lambda: None), \
                mock.patch.object(S, "quadro_energia", lambda est: []), mock.patch.object(S, "tempo_previsao", lambda est: None), \
                mock.patch.object(S, "ler_config", lambda: dict(S._config_de({}), quadros_on=True)):
            self.publicar()
            self.assertIn("InventarIA: por fazer (As notas por lançar", S.quadro_texto())
            self.publicar(versao="1.200.0")
            self.assertNotIn("InventarIA: por fazer", S.quadro_texto())


class TestPrevia(unittest.TestCase):
    def test_sem_nada_mostra_o_exemplo(self):
        p = S.quadro_exemplo({"id": "por_fazer", "pronta": "por_fazer", "ligada": True}, "por_fazer")
        self.assertEqual([(l["nome"], l["valor"]) for l in p["linhas"]], [("Notas por lançar", "2 · Mercado Exemplo e Farmácia Exemplo"),
                                                                       ("Novidades", "4 · Televisão, Aspirador e mais\u00a02")])
        self.assertTrue(p["exemplo"])


if __name__ == "__main__":
    unittest.main()
