"""1.144.0: quadros prontos Cotas das integrações (todos os apps) e Próximo voo (AirLabs, cartão de embarque)."""
import datetime
import json
import os
import sys
import unittest

APP = os.path.join(os.path.dirname(__file__), "..", "correria", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

import quadro  # noqa: E402


class TestQuadroCotasEVoo(unittest.TestCase):
    def test_modelos_vis_e_extras(self):
        self.assertIn("cotas", quadro.MODELO)
        self.assertIn("voo", quadro.MODELO)
        self.assertEqual(quadro.VIS["cotas"], "barras")
        self.assertEqual(quadro.VIS["voo"], "voo")
        self.assertEqual(quadro.IC_PAGINA["voo"], "voo")
        self.assertIn("voo", quadro.EXTRAS)

    def test_cotas_ordena_por_uso_e_alerta_80_por_cento(self):
        dados = [
            {"app": "EconomIA", "apis": [
                {"nome": "SerpApi", "periodo": "mes", "usadas": 210, "limite": 250, "restam": 40, "real": True},
                {"nome": "Google (Places/Routes)", "periodo": "mes", "usadas": 15, "limite": None, "restam": None, "real": False},
            ]},
            {"app": "CronologIA", "apis": [
                {"nome": "AirLabs", "periodo": "mes", "usadas": 35, "limite": 1000, "restam": 965, "real": False},
            ]},
            {"app": "CorrerIA", "apis": [
                {"nome": "YouTube", "periodo": "dia", "usadas": 5, "limite": 100, "restam": 95, "real": False},
            ]},
        ]
        ls = quadro._cotas(dados)
        self.assertTrue(ls[0]["destaque"])
        self.assertEqual((ls[0]["nome"], ls[0]["valor"]), ("1 integração perto do limite", ""), "1.158.0: o título já diz integrações")
        self.assertEqual(ls[0]["tom"], "atrasado")
        # SerpApi (84%) vem primeiro e em vermelho
        self.assertEqual(ls[1]["nome"], "SerpApi · EconomIA")
        self.assertEqual(ls[1]["tom"], "atrasado")
        self.assertEqual(ls[1]["n"], 210)
        self.assertEqual(ls[1]["de"], 250)
        # YouTube (5%) antes de AirLabs (3.5%)
        self.assertEqual(ls[2]["nome"], "YouTube · CorrerIA")
        self.assertEqual(ls[3]["nome"], "AirLabs · CronologIA")
        # Google sem limite vai no fim sem barra
        self.assertEqual(ls[4]["nome"], "Google (Places/Routes) · EconomIA")
        self.assertEqual(ls[4]["valor"], "15 consultas neste mês")
        # 1.158.0: quanto falta em frase, não «restam 95 · dia»
        self.assertEqual([x["valor"] for x in ls[1:4]], ["210 de 250 · restam 40 neste mês", "5 de 100 · restam 95 hoje", "35 de 1.000 · restam 965 neste mês"])
        self.assertEqual([x["cartao"]["pequeno"] for x in ls[1:]], ["Restam 40 neste mês", "Restam 95 hoje", "Restam 965 neste mês", "consultas neste mês"])
        usou = lambda usadas, periodo: quadro._cotas([{"app": "CorrerIA", "apis": [{"nome": "X", "periodo": periodo, "usadas": usadas, "limite": 50}]}])[1]["valor"]  # noqa: E731
        self.assertEqual([usou(49, "dia"), usou(50, "dia"), usou(50, "mes"), usou(49, "total"), usou(50, "total")],
                         ["49 de 50 · resta 1 hoje", "50 de 50 · acabou hoje", "50 de 50 · acabou neste mês", "49 de 50 fontes · resta 1", "50 de 50 fontes · cheio"])

    def test_cotas_vazio_e_sem_consulta(self):
        self.assertEqual(quadro._cotas([]), [quadro._nada("Nenhuma integração com chave configurada")])
        ls = quadro._cotas([{"app": "InventarIA", "apis": [{"nome": "SerpApi", "periodo": "mes", "usadas": None, "limite": None, "restam": None}]}])
        self.assertEqual((ls[0]["nome"], ls[0]["valor"]), ("1 integração em 1 app", ""))
        self.assertEqual(ls[1]["valor"], "Sem consulta ainda")

    def test_voo_contagem_rota_atraso_e_proximos(self):
        agora = datetime.datetime(2026, 12, 20, 11, 0)
        bruto = json.dumps({
            "tem_chave": True,
            "voos": [
                {"id": "old", "codigo": "LA1000", "data": "2026-12-10", "status": {"situacao": "landed"}},
                {"id": "v1", "codigo": "LA3021", "data": "2026-12-20", "nota": "Ida", "status": {
                    "situacao": "scheduled", "situacao_txt": "Programado", "origem": "JOI", "destino": "GRU",
                    "partida_prev": "2026-12-20 14:30", "chegada_prev": "2026-12-20 15:45",
                    "terminal_partida": "1", "portao_partida": "A4", "atraso_min": 0,
                }},
                {"id": "v2", "codigo": "LA3022", "data": "2026-12-26", "nota": "Volta", "status": None},
            ],
        })
        ls = quadro._voo(bruto, agora=agora)
        self.assertEqual(len(ls), 2)
        v1 = ls[0]["voo"]
        self.assertEqual(v1["codigo"], "LA3021")
        self.assertEqual(v1["origem"], "JOI")
        self.assertEqual(v1["origem_nome"], "Joinville")
        self.assertEqual(v1["destino"], "GRU")
        self.assertEqual(v1["destino_nome"], "São Paulo")
        self.assertEqual(v1["falta"], "Em 3h 30min")
        self.assertEqual(v1["portao"], "A4")
        self.assertEqual(ls[0]["tom"], "hoje")
        self.assertEqual(ls[1]["voo"]["falta"], "Faltam 6 dias")

    def test_voo_estados_especiais(self):
        agora = datetime.datetime(2026, 12, 20, 11, 0)
        # Cancelado, em voo, atrasado, sem voos
        bruto = json.dumps({
            "tem_chave": True,
            "voos": [
                {"id": "c1", "codigo": "G31234", "data": "2026-12-20", "status": {
                    "situacao": "scheduled", "origem": "FLN", "destino": "MCO",
                    "partida_prev": "2026-12-20 11:45", "atraso_min": 25,
                }},
                {"id": "c2", "codigo": "AD4001", "data": "2026-12-20", "status": {
                    "situacao": "active", "origem": "GRU", "destino": "LIS",
                    "chegada_est": "2026-12-20 13:10",
                }},
                {"id": "c3", "codigo": "LA9999", "data": "2026-12-21", "status": {"situacao": "cancelled"}},
            ],
        })
        ls = quadro._voo(bruto, agora=agora)
        # Voo em andamento vem primeiro; atrasado e cancelado ficam em vermelho
        self.assertEqual(ls[0]["voo"]["codigo"], "AD4001")
        self.assertIn("pouso em 2h 10min", ls[0]["voo"]["falta"].lower())
        self.assertEqual(ls[1]["voo"]["codigo"], "G31234")
        self.assertEqual(ls[1]["tom"], "atrasado")
        self.assertEqual(ls[1]["voo"]["situacao"], "Atrasado 25 min")
        self.assertEqual(ls[1]["voo"]["destino_nome"], "Orlando")
        self.assertEqual(ls[2]["voo"]["falta"], "Cancelado")
        self.assertEqual(ls[2]["tom"], "atrasado")

        vazio = quadro._voo(json.dumps({"tem_chave": False, "voos": []}), agora=agora)
        self.assertEqual(vazio, [quadro._nada("Configure a AirLabs no CronologIA")])

    def test_paginas_renderiza_cotas_e_voo(self):
        q = {"ligado": True, "listas": [
            {"id": "cotas", "nome": "Cotas das integrações", "pronta": "cotas", "bloco": "esq_baixo", "ligada": True, "sensores": []},
            {"id": "voo", "nome": "Próximo voo", "pronta": "voo", "bloco": "dir_baixo", "ligada": True, "sensores": []},
        ]}
        apps = {
            "correria:cotas": [{"app": "CronologIA", "apis": [{"nome": "AirLabs", "periodo": "mes", "usadas": 10, "limite": 1000, "restam": 990}]}],
            "cronologia:voos": json.dumps({"tem_chave": True, "voos": [{"id": "v1", "codigo": "LA3021", "data": "2099-01-10", "nota": "Ida"}]}),
        }
        pags = {p["id"]: p for p in quadro.paginas(q, [], apps=apps)}
        self.assertEqual(pags["cotas"]["vis"], "barras")
        self.assertEqual(pags["voo"]["vis"], "voo")
        self.assertEqual(pags["voo"]["ic"], "voo")

    def test_cotas_direto_nos_graficos_e_ordem_dos_cartoes(self):
        from unittest import mock
        import server as S  # noqa: E402
        self.assertIsNotNone(S.CARTAO_RE.match("cotas"))
        fake_cotas = [{"app": "CorrerIA", "apis": [{"nome": "YouTube", "periodo": "dia", "usadas": 12, "limite": 100, "restam": 88}]}]
        with mock.patch.object(S, "quadro_cotas", return_value=fake_cotas), \
             mock.patch.object(S, "agora_apps", return_value=([], None)), \
             mock.patch.object(S, "quadro_estados", return_value=([], {})):
            ag = S.agora_dados(None, forcar=True)
        self.assertIn("cotas", ag)
        self.assertEqual(ag["cotas"]["id"], "cotas")
        self.assertEqual(ag["cotas"]["vis"], "barras")
        self.assertEqual(ag["cotas"]["estilo"], "proprio")
        self.assertEqual(ag["cotas"]["linhas"][0]["nome"], "1 integração em 1 app")
        self.assertEqual(ag["cotas"]["linhas"][1]["nome"], "YouTube · CorrerIA")

    def test_1_150_1_o_cartao_aparece_sem_cota_e_tenta_de_novo_em_1_minuto(self):
        """O dono, com o print dos Gráficos sem o cartão: "as cotas não aparecem aqui"."""
        from unittest import mock
        import server as S  # noqa: E402
        app = {"app": "odisseia", "nome": "OdisseIA", "ferramentas": "/api/integracao/ferramentas"}
        with mock.patch.object(S, "quadro_cotas", return_value=[]), \
             mock.patch.object(S, "agora_apps", return_value=([], None)), \
             mock.patch.object(S, "quadro_estados", return_value=([], {})), \
             mock.patch.object(S.APPS, "lista", return_value=[app]), \
             mock.patch.dict(S._cotas_cache, {"t": 0.0, "v": [], "indo": False}):
            ag = S.agora_dados(None, forcar=True)
            self.assertEqual(ag["cotas"]["linhas"], [{"nome": "Nenhum app mandou as cotas", "valor": "", "nada": True}])
            with mock.patch.dict(S._cotas_cache, {"v": None}):
                self.assertEqual(S.agora_dados(None, forcar=True)["cotas"]["linhas"][0]["nome"], "Lendo as cotas dos apps…")
        with mock.patch.object(S, "quadro_cotas", return_value=[]), \
             mock.patch.object(S, "agora_apps", return_value=([], None)), \
             mock.patch.object(S, "quadro_estados", return_value=([], {})), \
             mock.patch.object(S.APPS, "lista", return_value=[]):
            self.assertNotIn("cotas", S.agora_dados(None, forcar=True), "sem nenhum app, a tela vazia leva aos Quadros")
        # vazio, lê de novo em 1 minuto (com cotas, em 10)
        chamadas = []
        with mock.patch.object(S, "TOKEN", "x"), mock.patch.object(S, "_buscar_cotas", side_effect=lambda forcar=False: chamadas.append(1)), \
             mock.patch.object(S.threading, "Thread", side_effect=lambda target, daemon: mock.Mock(start=lambda: target())), \
             mock.patch.dict(S._cotas_cache, {"t": S.time.time() - 61, "v": [], "indo": False}):
            S.quadro_cotas()
            self.assertEqual(len(chamadas), 1)
        with mock.patch.object(S, "TOKEN", "x"), mock.patch.object(S, "_buscar_cotas", side_effect=lambda forcar=False: chamadas.append(1)), \
             mock.patch.dict(S._cotas_cache, {"t": S.time.time() - 61, "v": [{"app": "OdisseIA", "apis": []}], "indo": False}):
            S.quadro_cotas()
            self.assertEqual(len(chamadas), 1, "com cotas, espera os 10 minutos")

    def test_1_150_1_o_registro_diz_qual_app_nao_mandou(self):
        from unittest import mock
        import server as S  # noqa: E402
        import apps as A  # noqa: E402
        app = {"app": "odisseia", "nome": "OdisseIA", "ferramentas": "/api/integracao/ferramentas"}
        ditos = []
        with mock.patch.object(S, "ler_config", return_value={}), mock.patch.object(S, "log", side_effect=ditos.append), \
             mock.patch.object(S.APPS, "lista", return_value=[app]), \
             mock.patch.object(S.APPS, "ferramentas", side_effect=A.ErroApp("sem resposta")):
            self.assertEqual(json.loads(S.texto_cotas())["apps"], [])
        self.assertEqual(ditos, ["Cotas: o OdisseIA não mandou as ferramentas (sem resposta)"])
        ditos.clear()
        with mock.patch.object(S, "ler_config", return_value={}), mock.patch.object(S, "log", side_effect=ditos.append), \
             mock.patch.object(S.APPS, "lista", return_value=[app]), \
             mock.patch.object(S.APPS, "ferramentas", return_value={"ferramentas": [{"nome": "cotas"}]}), \
             mock.patch.object(S.APPS, "usar", side_effect=A.ErroApp("demorou")):
            S.texto_cotas()
        self.assertEqual(ditos, ["Cotas: o OdisseIA não mandou as cotas (demorou)"])

    def test_texto_cotas_real_com_youtube_notebook_e_chaves(self):
        from unittest import mock
        import server as S  # noqa: E402
        cfg = {
            "youtube_chave": "AIzaSyExemploChaveYoutube1234567890",
            "notebook_on": True,
            "central_apps": True,
            "gemini_chave": "AIzaSyExemploChaveGemini1234567890",
            "claude_chave": "",
            "central_limites": {"gerar": 200, "buscar": 50, "embeddings": 60},
        }
        with mock.patch.object(S, "ler_config", return_value=cfg), \
             mock.patch.object(S.NB, "pronto", return_value=True), \
             mock.patch.object(S.NB, "publico", return_value={"fontes": 12, "cheio": False, "cheio_em": 0}), \
             mock.patch.object(S.CENTRAL, "usado", return_value=[{"app": "economia", "nome": "EconomIA", "servico": "buscar", "hoje": 7}]), \
             mock.patch.object(S.APPS, "lista", return_value=[]):
            dado = json.loads(S.texto_cotas())
        nomes = [a["nome"] for a in dado["apps"][0]["apis"]]
        self.assertIn("YouTube", nomes)
        self.assertIn("Gemini Notebook", nomes)
        self.assertTrue(any("Perguntas" in n for n in nomes))
        self.assertTrue(any("Pesquisas (EconomIA)" in n for n in nomes))

    def test_texto_cotas_inclui_airlabs_da_cronologia(self):
        from unittest import mock
        import server as S  # noqa: E402
        self.assertIn("AirLabs", S.COTAS_F["descricao"])
        self.assertIn("CronologIA", S.COTAS_F["descricao"])
        crono_app = {"app": "cronologia", "nome": "CronologIA", "ferramentas": "/api/integracao/ferramentas"}
        airlabs_resp = json.dumps({
            "app": "CronologIA",
            "apis": [{"nome": "AirLabs", "periodo": "mes", "usadas": 12, "limite": 1000, "restam": 988, "real": False}],
        })
        with mock.patch.object(S, "ler_config", return_value={}), \
             mock.patch.object(S.APPS, "lista", return_value=[crono_app]), \
             mock.patch.object(S.APPS, "ferramentas", return_value={"ferramentas": [{"nome": "cotas"}]}), \
             mock.patch.object(S.APPS, "usar", return_value=airlabs_resp):
            dado = json.loads(S.texto_cotas(forcar=True))
        self.assertEqual(len(dado["apps"]), 1)
        self.assertEqual(dado["apps"][0]["app"], "CronologIA")
        self.assertEqual(dado["apps"][0]["apis"][0]["nome"], "AirLabs")
        self.assertEqual(dado["apps"][0]["apis"][0]["usadas"], 12)


if __name__ == "__main__":
    unittest.main()
