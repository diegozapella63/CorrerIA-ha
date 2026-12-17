"""1.146.0: novas etapas de rondas (voos, preco_mercado, cotas, gostos) e novos quadros (atencao, amados)."""
import json
import os
import sys
import unittest

APP = os.path.join(os.path.dirname(__file__), "..", "correria", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

import quadro  # noqa: E402
import rondas  # noqa: E402


class TestRondas146(unittest.TestCase):
    def test_quatro_etapas_novas_no_catalogo_e_nas_rondas(self):
        por_id = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        for eid in ("voos", "preco_mercado", "cotas", "gostos"):
            self.assertIn(eid, por_id)
            self.assertIn(por_id[eid]["grupo"], rondas.VAZIO)
        self.assertEqual(rondas.precisa_todas(por_id["voos"]), ("cronologia_voos",))
        self.assertEqual(rondas.precisa_todas(por_id["preco_mercado"]), ("inventario_preco_mercado", "inventario_vendas", "inventario_buscar_itens"))
        self.assertEqual(rondas.precisa_todas(por_id["cotas"]), ("correria_cotas",))
        self.assertEqual(rondas.precisa_todas(por_id["gostos"]), ("inventario_gosto_consumivel", "inventario_amados_e_odiados"))

        p = {rid: [e["id"] for e in r["etapas"]] for rid, r in rondas.PADRAO.items()}
        self.assertEqual(p["viagem"][p["viagem"].index("ferias") + 1], "voos")
        self.assertEqual(p["patrimonio"][p["patrimonio"].index("a_venda") + 1], "preco_mercado")
        self.assertEqual(p["revisao"][-1], "cotas")
        self.assertEqual(p["chegada"][p["chegada"].index("consumivel") + 1], "gostos")

        self.assertEqual(rondas.vazio("revisao", "cotas", 0), "Todas as cotas gratuitas estão folgadas.")
        self.assertEqual(rondas.vazio("viagem", "voos", 0), "Nenhum voo acompanhado.")
        self.assertEqual(rondas.vazio("chegada", "gostos", 0), "Nenhum item amado ou odiado ainda.")
        self.assertEqual(rondas.vazio("patrimonio", "preco_mercado", 0), "Nenhum item para pesquisar preço de mercado.")


class TestQuadros146(unittest.TestCase):
    def test_catalogo_vis_ic_e_so_com(self):
        self.assertIn("atencao", quadro.MODELO)
        self.assertIn("amados", quadro.MODELO)
        self.assertEqual(quadro.VIS["atencao"], "lista")
        self.assertEqual(quadro.VIS["amados"], "estado")
        self.assertEqual(quadro.IC_PAGINA["atencao"], "aviso")
        self.assertEqual(quadro.IC_PAGINA["amados"], "consumivel")
        self.assertEqual(quadro.SO_COM["amados"], "inventario.consumiveis")
        self.assertEqual(quadro.EXTRAS["amados"], (("inventario", "amados_e_odiados", {}),))
        self.assertLessEqual(len(quadro.MODELOS) + len(quadro.PRONTAS), quadro.MAX_LISTAS)

    def test_atencao_agrega_atrasados_dos_apps(self):
        self.assertEqual(quadro._atencao({}), [])
        apps_ok = {
            "cronologia": {"linhas": [{"texto": "Vitamina D", "detalhe": "20:00", "tom": "hoje", "tipo": "remedio"}], "total": 1},
            "resolvia": {"linhas": [], "total": 0},
        }
        self.assertEqual(quadro._atencao(apps_ok), [quadro._nada("Tudo em dia agora")])

        apps_atras = {
            "cronologia": {"linhas": [
                {"texto": "Losartana", "detalhe": "08:00", "tom": "atrasado", "tipo": "remedio"},
                {"texto": "Regar plantas", "detalhe": "ontem", "tom": "atrasado", "tipo": "rotina"},
                {"texto": "Dentista", "detalhe": "16:00", "tom": "hoje", "tipo": "evento"},
            ], "total": 3},
            "gerencia": {"linhas": [{"texto": "Conta de água", "detalhe": "venceu há 2 dias", "tom": "atrasado", "tipo": "conta"}], "total": 1},
            "resolvia": {"linhas": [{"texto": "Trocar filtro", "detalhe": "há 3 dias", "tom": "atrasado", "tipo": "tarefa"}], "total": 1},
        }
        ls = quadro._atencao(apps_atras)
        self.assertTrue(ls[0]["destaque"])
        self.assertEqual(ls[0]["valor"], "4 atrasados")
        self.assertEqual(ls[0]["tom"], "atrasado")
        self.assertEqual([x["nome"] for x in ls[1:]], ["Losartana", "Regar plantas", "Conta de água", "Trocar filtro"])
        self.assertEqual(ls[1]["cartao"]["ic"], "remedio")
        self.assertIn("CronologIA", ls[1]["valor"])

    def test_amados_e_odiados(self):
        self.assertEqual(quadro._amados(None), [])
        self.assertEqual(quadro._amados(json.dumps({"amados": [], "odiados": []})), [quadro._nada("Nenhum item amado ou odiado ainda")])
        bruto = json.dumps({
            "amados": [
                {"nome": "Café Especial", "por_que": "aroma forte"},
                {"nome": "Sabão Antigo", "arquivado": True},
            ],
            "odiados": [{"nome": "Detergente X", "por_que": "muito ralo"}],
            "marcas_e_produtos_amados": [{"tipo": "marca", "nome": "Marca Boa"}],
            "marcas_e_produtos_odiados": [{"tipo": "marca", "nome": "Marca Ruim"}],
        })
        ls = quadro._amados(bruto)
        self.assertEqual(ls[0], {"nome": "Gostos da casa", "valor": "2 amados · 2 odiados", "destaque": True})
        nomes = [x["nome"] for x in ls[1:]]
        self.assertEqual(nomes, ["Café Especial", "Marca Boa", "Detergente X", "Marca Ruim"])
        self.assertEqual(ls[1]["tom"], "hoje")
        self.assertEqual(ls[3]["tom"], "atrasado")

    def test_paginas_renderiza_atencao_e_amados(self):
        q = {"ligado": True, "listas": [
            {"id": "atencao", "nome": "Atenção agora", "pronta": "atencao", "bloco": "esq_baixo", "ligada": True, "sensores": []},
            {"id": "amados", "nome": "Amados e odiados", "pronta": "amados", "bloco": "dir_baixo", "ligada": True, "sensores": []},
        ]}
        apps = {
            "cronologia": {"linhas": [{"texto": "Losartana", "detalhe": "08:00", "tom": "atrasado", "tipo": "remedio"}], "total": 1},
            "inventario:amados_e_odiados": json.dumps({"amados": [{"nome": "Café"}], "odiados": [{"nome": "Sabão"}]}),
        }
        pags = {p["id"]: p for p in quadro.paginas(q, [], apps=apps)}
        self.assertEqual((pags["atencao"]["vis"], pags["atencao"]["ic"]), ("lista", "aviso"))
        self.assertEqual((pags["amados"]["vis"], pags["amados"]["ic"]), ("estado", "consumivel"))

    def test_cotas_notebook_periodo_total(self):
        ls = quadro._cotas([{"app": "CorrerIA", "apis": [
            {"nome": "Gemini Notebook", "periodo": "total", "usadas": 42, "limite": 50, "restam": 8, "real": False},
            {"nome": "Chaves apps · Pesquisas (EconomIA)", "periodo": "dia", "usadas": 12, "limite": 30, "restam": 18, "real": True},
        ]}])
        self.assertEqual(ls[1]["nome"], "Gemini Notebook · CorrerIA")
        self.assertIn("42 de 50 · restam 8 · fontes", ls[1]["valor"])
        self.assertEqual(ls[1]["tom"], "atrasado")
        self.assertEqual(ls[2]["nome"], "Chaves apps · Pesquisas (EconomIA) · CorrerIA")
        self.assertIn("12 de 30 · restam 18 · dia", ls[2]["valor"])


if __name__ == "__main__":
    unittest.main()
