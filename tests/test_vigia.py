"""1.167.0 (CO-R46, a ideia que o dono aprovou: «Avisar quando um app da família para de responder»): meia hora seguida sem resposta
de um app que respondia → um aviso no sino do Home Assistant, que sai quando o app volta. O relógio é o do teste, e o Home
Assistant é de mentira. Casa inventada (Ana)."""
import json
import os
import threading
import unittest
import urllib.error
from datetime import datetime, timedelta
from unittest import mock

from tests.base import AppFalso, pasta_temp
from tests.test_rondas import Base, S
import vigia

COMECO = datetime(2026, 12, 25, 14, 0)
GER = "O GerencIA não responde desde as 14:10. Abra Configurações › Aplicativos e veja se está ligado."


class Sino:
    """O sino do Home Assistant de mentira: o que está nele agora, e tudo o que passou por ele. aceita = False: fora do ar."""

    def __init__(self):
        self.agora, self.tudo, self.aceita = {}, [], True

    def criar(self, app, texto):
        self.tudo.append(("criar", app))
        if self.aceita:
            self.agora[app] = texto
        return self.aceita

    def tirar(self, app):
        self.tudo.append(("tirar", app))
        if self.aceita:
            self.agora.pop(app, None)
        return self.aceita


class TestVigia(unittest.TestCase):
    def setUp(self):
        self.arq = os.path.join(pasta_temp(self), "apps_parados.json")
        self.min, self.logs, self.sino = 0, [], Sino()
        self.v = self.nova()

    def nova(self):
        """Outra vez que o CorrerIA abriu: a conta é só da memória, e o arquivo é o mesmo."""
        return vigia.Vigia(self.arq, lambda *a: self.logs.append(" ".join(str(x) for x in a)), relogio=lambda: self.min * 60.0, agora=lambda: COMECO + timedelta(minutes=self.min))

    def ate(self, minuto, **quem):
        """De 5 em 5 minutos, da hora de agora até o minuto: quem respondeu (True) e quem não (False)."""
        nomes = {"gerencia": "GerencIA", "memoria": "MemorIA"}
        while self.min <= minuto:
            self.v.conferir({a: (nomes[a], r) for a, r in quem.items()}, self.sino.criar, self.sino.tirar)
            self.min += 5

    def test_meia_hora_seguida_avisa_uma_vez_com_a_hora_em_que_parou(self):
        self.ate(5, gerencia=True, memoria=True)
        self.ate(35, gerencia=False, memoria=True)
        self.assertEqual(self.sino.agora, {}, "14:35: faltam 5 minutos")
        self.ate(40, gerencia=False, memoria=True)
        self.assertEqual(self.sino.agora, {"gerencia": GER})
        self.ate(600, gerencia=False, memoria=True)
        self.assertEqual(self.sino.tudo, [("criar", "gerencia")], "um aviso por parada")
        self.assertIn("GerencIA: sem resposta desde 14:10, avisado no sino", self.logs)

    def test_voltou_antes_da_meia_hora_recomeca_a_conta(self):
        self.ate(0, gerencia=True)
        for _ in range(4):  # reiniciar, atualizar, o backup que para o app: volta em minutos
            self.ate(self.min + 20, gerencia=False)
            self.ate(self.min, gerencia=True)
        self.assertEqual(self.sino.tudo, [])

    def test_voltou_o_aviso_sai_e_outra_parada_avisa_de_novo(self):
        self.ate(5, gerencia=True)
        self.ate(40, gerencia=False)
        self.assertEqual(list(self.sino.agora), ["gerencia"])
        self.ate(50, gerencia=True)
        self.assertEqual((self.sino.agora, self.sino.tudo), ({}, [("criar", "gerencia"), ("tirar", "gerencia")]), "tirado uma vez só")
        self.assertIn("GerencIA: voltou a responder", self.logs)
        self.ate(85, gerencia=False)
        self.assertEqual(self.sino.agora, {"gerencia": GER.replace("14:10", "14:55")})

    def test_dois_apps_um_aviso_cada(self):
        self.ate(5, gerencia=True, memoria=True)
        self.ate(40, gerencia=False, memoria=False)
        self.assertEqual(sorted(self.sino.agora), ["gerencia", "memoria"])
        self.ate(45, gerencia=True, memoria=False)
        self.assertEqual(self.sino.agora, {"memoria": GER.replace("GerencIA", "MemorIA")})

    def test_um_app_que_nunca_respondeu_nao_avisa(self):
        self.ate(120, gerencia=False)
        self.assertEqual(self.sino.tudo, [])
        self.ate(125, gerencia=True)
        self.ate(160, gerencia=False)
        self.assertEqual(self.sino.agora, {"gerencia": GER.replace("14:10", "16:10")}, "respondeu uma vez: daqui em diante, avisa")

    def test_abrir_o_correria_de_novo_recomeca_a_conta_e_nao_repete_o_aviso(self):
        self.ate(5, gerencia=True)
        self.ate(30, gerencia=False)
        self.v = self.nova()
        self.ate(60, gerencia=False)
        self.assertEqual(self.sino.tudo, [], "25 minutos de antes não contam")
        self.ate(65, gerencia=False)
        self.assertEqual(self.sino.agora, {"gerencia": GER.replace("14:10", "14:35")}, "o arquivo lembra que ele respondia")
        self.v = self.nova()
        self.ate(130, gerencia=False)
        self.assertEqual(self.sino.tudo, [("criar", "gerencia")], "a mesma parada")
        self.v = self.nova()
        self.ate(135, gerencia=True)
        self.assertEqual(self.sino.agora, {}, "voltou com o CorrerIA recém-aberto: o aviso sai")

    def test_a_opcao_correria_desligada_no_app_tira_da_vigia(self):
        self.ate(5, gerencia=True, memoria=True)
        self.ate(40, gerencia=False, memoria=True)
        self.ate(45, memoria=True)
        self.assertEqual(self.sino.agora, {})
        self.ate(120, gerencia=False, memoria=True)
        self.assertEqual(self.sino.agora, {}, "ligada de novo, primeiro ele responde")

    def test_o_home_assistant_fora_do_ar_fica_para_a_proxima_volta(self):
        self.ate(5, gerencia=True, memoria=True)
        self.sino.aceita = False
        self.ate(50, gerencia=False, memoria=False)
        self.assertEqual((self.sino.agora, self.sino.tudo.count(("criar", "gerencia"))), ({}, 3), "tentou às 14:40, 14:45 e 14:50")
        self.sino.aceita = True
        self.ate(55, gerencia=False, memoria=False)
        self.assertEqual(self.sino.agora["gerencia"], GER, "com a hora em que parou")
        self.sino.aceita = False
        self.ate(60, gerencia=True)
        self.assertEqual(sorted(self.sino.agora), ["gerencia", "memoria"], "não saíram")
        self.sino.aceita = True
        self.ate(65, gerencia=True)
        self.assertEqual(self.sino.agora, {}, "saíram os dois: o que voltou e o que saiu da vigia")

    def test_desligar_a_chave_tira_os_avisos_e_ligar_recomeca(self):
        self.ate(5, gerencia=True, memoria=True)
        self.ate(40, gerencia=False, memoria=False)
        self.sino.aceita = False
        self.v.parar(self.sino.tirar)
        self.assertEqual(len(self.sino.agora), 2)
        self.sino.aceita = True
        self.v.parar(self.sino.tirar)
        self.assertEqual(self.sino.agora, {})
        self.sino.tudo.clear()
        self.v.parar(self.sino.tirar)
        self.assertEqual(self.sino.tudo, [], "nada mais a tirar")
        self.ate(70, gerencia=False, memoria=False)
        self.assertEqual(self.sino.agora, {}, "a conta recomeça às 14:45")
        self.ate(75, gerencia=False, memoria=False)
        self.assertEqual(len(self.sino.agora), 2)

    def test_so_grava_quando_muda(self):
        with mock.patch.object(vigia.C, "_gravar_json", side_effect=vigia.C._gravar_json) as gravou:
            self.ate(60, gerencia=True)
            self.assertEqual(gravou.call_count, 1)
            self.ate(130, gerencia=False)
            self.assertEqual(gravou.call_count, 2, "o aviso")
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"ligados": ["gerencia"], "avisados": {"gerencia": "15:05"}})

    def test_o_arquivo_estragado_ou_o_disco_cheio_nao_param_a_vigia(self):
        for torto in ("{", "[1]", '{"ligados": 3, "avisados": ["x"]}', '{"ligados": [1, null, "gerencia"], "avisados": 7}'):
            with open(self.arq, "w", encoding="utf-8") as f:
                f.write(torto)
            self.v, self.min, self.sino = self.nova(), 0, Sino()
            self.ate(5, gerencia=True)
            self.ate(40, gerencia=False)
            self.assertEqual(self.sino.agora, {"gerencia": GER}, torto)
        os.remove(self.arq)
        self.v, self.min = self.nova(), 0
        with mock.patch.object(vigia.C, "_gravar_json", side_effect=OSError("disco cheio")):
            self.ate(5, gerencia=True)
        self.assertIn("Apps parados: não consegui guardar: disco cheio", self.logs)

    def test_a_hora_no_texto(self):
        self.assertTrue(vigia.texto("GerencIA", "01:05").startswith("O GerencIA não responde desde a 01:05. "))
        self.assertTrue(vigia.texto("GerencIA", "00:05").startswith("O GerencIA não responde desde as 00:05. "))


class TestCasa(Base):
    """O servidor: quem responde, o sino do Home Assistant e a chave App parado."""

    def setUp(self):
        super().setUp()
        self.idos, self.recusa = [], False
        self.min = 0

        def ha_post(rota, corpo):
            if self.recusa:
                raise urllib.error.URLError("fora do ar")
            self.idos.append((rota.rsplit("/", 1)[-1], corpo))
        arq = os.path.join(pasta_temp(self), "apps_parados.json")
        for k, v in (("TOKEN", "t"), ("ha_post", ha_post), ("ha_get", mock.Mock(side_effect=OSError("fora do ar"))),
                     ("VIGIA", vigia.Vigia(arq, S.log, relogio=lambda: self.min * 60.0, agora=lambda: COMECO + timedelta(minutes=self.min)))):
            p = mock.patch.object(S, k, v)
            p.start()
            self.addCleanup(p.stop)

    def app(self, app="gerencia", nome="GerencIA"):
        a = AppFalso(nome)
        a.publicar(S.SHARE_DIR, app)
        return a

    def volta(self, minutos=0, responde=None):
        """Uma volta do laço, sem o que o CorrerIA guardou da última leitura dos apps (nos 5 minutos entre duas, vence). responde:
        o que o GerencIA faz, sem perguntar a ele (no Windows, uma porta fechada leva 2 segundos)."""
        self.min += minutos
        S.APPS = S.apps.Apps(S.SHARE_DIR, S.log, cache=0)
        with mock.patch.object(S.FERR, "respondem", S.FERR.respondem if responde is None else lambda: {"gerencia": ("GerencIA", responde)}):
            S.vigiar_apps()

    def test_parou_avisa_no_sino_e_voltou_o_aviso_sai(self):
        a = self.app()
        self.volta()
        a.fechar()
        self.volta(10)
        self.volta(25)
        self.assertEqual(self.idos, [])
        self.volta(5)
        self.assertEqual(self.idos, [("create", {"notification_id": "correria_parado_gerencia", "title": "CorrerIA", "message": GER})])
        self.volta(30)
        self.assertEqual(len(self.idos), 1)
        a = self.app()
        self.addCleanup(a.fechar)
        self.volta(5)
        self.assertEqual(self.idos[1:], [("dismiss", {"notification_id": "correria_parado_gerencia"})])

    def test_quem_responde_com_erro_esta_no_ar(self):
        a, b = self.app(), self.app("memoria", "MemorIA")
        self.addCleanup(a.fechar)
        self.addCleanup(b.fechar)
        a.rotas["/api/integracao/ferramentas"] = lambda h, c: (500, {"erro": "interno"})
        c = self.app("economia", "EconomIA")
        c.fechar()
        d = self.app("cronologia", "CronologIA")
        d.fechar()
        arq = os.path.join(S.SHARE_DIR, "cronologia", "correria.json")
        with open(arq, encoding="utf-8") as f:
            sem = json.load(f)
        del sem["ferramentas"]
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(sem, f)
        S.APPS = S.apps.Apps(S.SHARE_DIR, S.log, cache=0)
        self.assertEqual(S.FERR.respondem(), {"gerencia": ("GerencIA", True), "memoria": ("MemorIA", True), "economia": ("EconomIA", False)}, "quem não publica ferramentas não é perguntado")

    def test_sem_o_home_assistant_nada(self):
        with mock.patch.object(S, "TOKEN", ""), mock.patch.object(S.FERR, "respondem") as perguntou:
            self.assertIsNone(S.vigiar_apps())
        perguntou.assert_not_called()

    def test_a_chave_comeca_ligada_e_desligar_tira_o_aviso_na_hora(self):
        self.assertIs(S._config_de({})["avisa_parado"], True)
        self.volta(0, True)
        self.volta(5, False)
        self.volta(30, False)
        self.assertEqual([s for s, _ in self.idos], ["create"])
        fim = threading.Event()
        vigiar = S.vigiar_apps
        with mock.patch.object(S, "vigiar_apps", lambda: (vigiar(), fim.set())):
            st, r = self.j("/api/config", {"avisa_parado": False})
            self.assertEqual((st, r["avisos"]["parado"]), (200, False))
            self.assertTrue(fim.wait(10))
        self.assertEqual(self.idos[1:], [("dismiss", {"notification_id": "correria_parado_gerencia"})])
        self.volta(60, False)
        self.volta(60, False)
        self.assertEqual(len(self.idos), 2, "desligada, não avisa")
        self.assertEqual(self.j("/api/config", {"avisa_parado": "sim"}), (400, {"erro": "Ligado ou desligado."}))

    def test_desligada_enquanto_os_apps_respondiam(self):
        def respondem():
            S.gravar_config(dict(S.ler_config(), avisa_parado=False))
            return {"gerencia": ("GerencIA", False)}
        with mock.patch.object(S.FERR, "respondem", respondem), mock.patch.object(S.VIGIA, "conferir") as conferiu, mock.patch.object(S.VIGIA, "parar") as parou:
            S.vigiar_apps()
        conferiu.assert_not_called()
        parou.assert_called_once()

    def test_o_home_assistant_fora_do_ar_e_um_erro_qualquer_nao_param_o_laco(self):
        self.volta(0, True)
        self.volta(5, False)
        self.recusa = True
        self.volta(30, False)
        self.recusa = False
        self.volta(5, False)
        self.assertEqual([s for s, _ in self.idos], ["create"], "o que não foi aceito vai na volta seguinte")
        logs = []
        with mock.patch.object(S.FERR, "respondem", side_effect=RuntimeError("torto")), mock.patch.object(S, "log", lambda *x: logs.append(" ".join(str(y) for y in x))):
            S.vigiar_apps()
        self.assertEqual(logs, ["Apps parados: torto"])

    def test_o_laco_pergunta_de_5_em_5_minutos(self):
        class Fim(Exception):
            pass
        voltas, perguntas, veio = [], [], threading.Semaphore(0)

        def dormir(s):
            voltas.append(s)
            if len(voltas) == 11:
                raise Fim

        def vigiar():
            perguntas.append(1)
            veio.release()
        nada = lambda *a, **k: None  # noqa: E731
        with mock.patch.multiple(S, rodada_sensores=nada, avisar_rondas=nada, avisar_resumo=nada, conferir_rondas=nada, limpar_conversas_velhas=nada, conferir_modelos=nada, backup_sozinho=nada, vigiar_apps=vigiar), \
                mock.patch.object(S.time, "sleep", dormir), self.assertRaises(Fim):
            S.laco_sensores()
        for _ in range(3):
            self.assertTrue(veio.acquire(timeout=5))
        self.assertEqual(len(perguntas), 3, "ao abrir, aos 5 e aos 10 minutos")

    def test_as_ferramentas_mostram_e_mudam(self):
        self.assertIs(json.loads(S.texto_opcoes())["aviso_app_parado"], True)
        with mock.patch.object(S, "vigiar_apps"):
            self.assertEqual(S.mudar_opcoes({"aviso_app_parado": False}), "Opções mudadas: o aviso de app parado desligado.")
        self.assertIs(json.loads(S.texto_opcoes())["aviso_app_parado"], False)

    def test_o_arquivo_fica_fora_do_backup(self):
        """É do aparelho: restaurado noutro, avisaria de uma parada de antes."""
        self.assertNotIn("apps_parados.json", S.copias.ARQUIVOS)


if __name__ == "__main__":
    unittest.main()
