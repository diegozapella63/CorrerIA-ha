"""1.47.0: o Quadro da Tela cheia (quadro.py): as listas de sensores do Home Assistant que se alternam no painel. As duas
prontas (a energia de agora e por cômodo) e as da pessoa; as rotas da tela e as ferramentas da IA. Sensores inventados."""
import json
import unittest

from tests.test_rondas import Base, S
from tests.test_servidor import pedir
import quadro as Q

W = {"device_class": "power", "unit_of_measurement": "W"}
ESTADOS = [
    {"entity_id": "sensor.geladeira", "state": "92", "attributes": dict(W, friendly_name="Geladeira")},
    {"entity_id": "sensor.chuveiro", "state": "1.2", "attributes": {"friendly_name": "Chuveiro", "device_class": "power", "unit_of_measurement": "kW"}},
    {"entity_id": "sensor.tomada", "state": "0", "attributes": dict(W, friendly_name="Tomada")},
    {"entity_id": "sensor.caido", "state": "unavailable", "attributes": dict(W, friendly_name="Caído")},
    {"entity_id": "sensor.clientes", "state": "12", "attributes": {"friendly_name": "Total de clientes"}},
    {"entity_id": "sensor.cpu", "state": "20.0", "attributes": {"friendly_name": "Uso do CPU", "unit_of_measurement": "%"}},
    {"entity_id": "sensor.temp", "state": "23.46", "attributes": {"friendly_name": "Temperatura da sala", "unit_of_measurement": "°C"}},
    {"entity_id": "binary_sensor.porta", "state": "off", "attributes": {"friendly_name": "Porta da frente"}},
    {"entity_id": "person.ana", "state": "home", "attributes": {"friendly_name": "Ana"}},
    "lixo",
]
AREAS = {"sensor.geladeira": "Cozinha", "sensor.chuveiro": "Banheiro", "sensor.temp": "Sala"}


class TestQuadro(unittest.TestCase):
    def test_de_inicio_as_duas_prontas(self):
        q = Q.limpar(None)
        self.assertEqual((q["ligado"], q["segundos"], [(l["id"], l["nome"], l["ligada"]) for l in q["listas"]]),
                         (True, 60, [("energia", "Energia agora", True), ("comodos", "Energia por cômodo", True)]))
        p = Q.paginas(q, ESTADOS, AREAS)
        self.assertEqual([x["titulo"] for x in p], ["Energia agora", "Energia por cômodo"])
        self.assertEqual(p[0]["linhas"], [{"nome": "Agora", "valor": "1,29 kW", "destaque": True}, {"nome": "Chuveiro", "valor": "1,20 kW"}, {"nome": "Geladeira", "valor": "92 W"}])
        self.assertEqual(p[1]["linhas"], [{"nome": "Banheiro", "valor": "1,20 kW"}, {"nome": "Cozinha", "valor": "92 W"}, {"nome": "Outros", "valor": "0 W"}])

    def test_sem_o_que_mostrar_a_lista_nao_vira_pagina(self):
        so = [e for e in ESTADOS if isinstance(e, dict) and e["entity_id"] in ("sensor.cpu", "person.ana")]
        self.assertEqual(Q.paginas(None, so, {}), [], "sem sensor de potência, nenhuma das prontas")
        self.assertEqual([p["id"] for p in Q.paginas(None, ESTADOS, {})], ["energia"], "sem áreas, só o total")
        self.assertEqual(Q.paginas({"ligado": False}, ESTADOS, AREAS), [], "desligado")

    def test_a_lista_da_pessoa(self):
        q = Q.conferir({"segundos": 30, "listas": [{"id": "energia", "pronta": "energia", "ligada": False},
                                                    {"id": "q1", "nome": "  Rede  ", "sensores": ["sensor.clientes", {"id": "sensor.cpu", "nome": "CPU"}, "sensor.temp", "binary_sensor.porta", "sensor.caido", "sensor.sumiu"]}]})
        self.assertEqual((q["segundos"], [l["id"] for l in q["listas"]]), (30, ["energia", "q1", "comodos"]), "a pronta que faltava volta")
        p = Q.paginas(q, ESTADOS, {})
        self.assertEqual([x["id"] for x in p], ["q1"])
        self.assertEqual(p[0]["linhas"], [
            {"nome": "Total de clientes", "valor": "12"}, {"nome": "CPU", "valor": "20%"}, {"nome": "Temperatura da sala", "valor": "23,5 °C"},
            {"nome": "Porta da frente", "valor": Q.estado_txt(ESTADOS[7])}, {"nome": "Caído", "valor": "sem resposta"}, {"nome": "sensor.sumiu", "valor": "não existe mais"}])

    def test_o_que_nao_vale(self):
        for q, parte in (("x", "formato"), ({"listas": "x"}, "listas"), ({"segundos": 7, "listas": []}, "15 s"), ({"segundos": True, "listas": []}, "15 s"),
                         ({"listas": [{"nome": "", "sensores": ["sensor.a"]}]}, "nome"), ({"listas": [{"nome": "A", "sensores": []}]}, "pelo menos um"),
                         ({"listas": [{"nome": "A", "sensores": ["Sensor X"]}]}, "não é um sensor"), ({"listas": [1]}, "formato"),
                         ({"listas": [{"nome": "A", "sensores": [f"sensor.s{i}" for i in range(9)]}]}, "Até 8"),
                         ({"listas": [{"id": "a", "nome": "Rede", "sensores": ["sensor.a"]}, {"id": "b", "nome": "rede", "sensores": ["sensor.a"]}]}, "Já há"),
                         ({"listas": [{"nome": "A", "sensores": ["sensor.a"]}] * 13}, "Até 12")):
            with self.assertRaises(ValueError) as cm:
                Q.conferir(q)
            self.assertIn(parte, str(cm.exception))
        # o limpar tira calado: id repetido, id de uma pronta numa lista comum, sensor repetido, nome vazio
        q = Q.limpar({"segundos": 99, "listas": [{"id": "q1", "nome": "A", "sensores": ["sensor.a", "sensor.a", 5, "X"]}, {"id": "q1", "nome": "B"}, {"id": "energia", "nome": "C"},
                                                 {"id": "q2", "nome": " "}, {"id": "Q 3", "nome": "D"}, "x"]})
        self.assertEqual((q["segundos"], [(l["id"], l["nome"], l["sensores"]) for l in q["listas"]]),
                         (60, [("q1", "A", [{"id": "sensor.a"}]), ("energia", "Energia agora", []), ("comodos", "Energia por cômodo", [])]))

    def test_os_sensores_para_escolher(self):
        todos = Q.sensores(ESTADOS, "", AREAS)
        self.assertNotIn("person.ana", [s["id"] for s in todos], "as pessoas ficam de fora")
        self.assertEqual(todos[-1]["id"], "binary_sensor.porta", "os sensores primeiro")
        self.assertEqual([s["id"] for s in Q.sensores(ESTADOS, "cozinha", AREAS)], ["sensor.geladeira"], "pela área")
        self.assertEqual(Q.sensores(ESTADOS, "Uso do cpu", AREAS), [{"id": "sensor.cpu", "nome": "Uso do CPU", "valor": "20%", "area": ""}])
        self.assertEqual(len(Q.sensores(ESTADOS, "", AREAS, limite=2)), 2)
        self.assertEqual(Q.sensores(ESTADOS, "nada disso"), [])

    def test_mudar_pela_ia(self):
        q, t = Q.mudar(None, {"lista": "Rede", "sensores": ["Uso do CPU", "sensor.clientes", "sensor.cpu"]}, ESTADOS)
        rede = q["listas"][-1]
        self.assertEqual((rede["nome"], [s["id"] for s in rede["sensores"]], rede["ligada"]), ("Rede", ["sensor.cpu", "sensor.clientes"], True))
        self.assertEqual(t, "Quadro da Tela cheia: lista «Rede» criada; «Rede» com 2 sensores.")
        q, t = Q.mudar(q, {"lista": "rede", "novo_nome": "Internet", "ligada": False, "segundos": 15, "ligado": False}, ESTADOS)
        self.assertEqual((q["ligado"], q["segundos"], q["listas"][-1]["nome"], q["listas"][-1]["ligada"]), (False, 15, "Internet", False))
        self.assertIn("quadro desligado; troca a cada 15 s; agora se chama «Internet»; «Internet» desligada", t)
        txt = Q.texto(q, ESTADOS, AREAS)
        self.assertIn("desligado; troca de lista a cada 15 s.", txt)
        self.assertIn("- Internet (desligada): Uso do CPU 20%; Total de clientes 12", txt)
        self.assertIn("- Energia agora (pronta): Agora 1,29 kW", txt)
        self.assertIn("a cada 2 min", Q.texto({"segundos": 120}, [], {}))
        self.assertIn("nada para mostrar agora", Q.texto(None, [], {}))
        q, t = Q.mudar(q, {"lista": "energia", "ligada": False}, ESTADOS)
        self.assertFalse(q["listas"][0]["ligada"])
        q, t = Q.mudar(q, {"lista": "Internet", "apagar": True}, ESTADOS)
        self.assertEqual(([l["id"] for l in q["listas"]], t), (["energia", "comodos"], "Quadro da Tela cheia: lista «Internet» apagada."))
        for args, parte in (({}, "Nada a mudar"), ({"sensores": ["sensor.cpu"]}, "Falta a lista"), ({"lista": "Nova"}, "mande os sensores"),
                            ({"lista": "Nova", "apagar": True}, "Não há a lista"), ({"lista": "energia", "apagar": True}, "não se apaga"),
                            ({"lista": "energia", "sensores": ["sensor.cpu"]}, "sozinha"), ({"lista": "energia", "novo_nome": "X"}, "não muda de nome"),
                            ({"segundos": 45}, "segundos"), ({"lista": "Nova", "sensores": ["sensor"]}, "Mais de um sensor"),
                            ({"lista": "Nova", "sensores": ["não existe"]}, "Não achei"), ({"lista": "Nova", "sensores": "x"}, "De 1 a 8")):
            with self.assertRaises(ValueError) as cm:
                Q.mudar(q, args, ESTADOS)
            self.assertIn(parte, str(cm.exception), args)
        cheio = Q.limpar({"listas": [{"id": f"q{i}", "nome": f"L{i}", "sensores": ["sensor.cpu"]} for i in range(10)]})
        with self.assertRaises(ValueError) as cm:
            Q.mudar(cheio, {"lista": "Mais uma", "sensores": ["sensor.cpu"]}, ESTADOS)
        self.assertIn("Já há 12", str(cm.exception))
        q2, _ = Q.mudar(Q.mudar(None, {"lista": "A", "sensores": ["sensor.cpu"]}, ESTADOS)[0], {"lista": "B", "sensores": ["sensor.cpu"]}, ESTADOS)
        with self.assertRaises(ValueError) as cm:
            Q.mudar(q2, {"lista": "B", "novo_nome": "a"}, ESTADOS)
        self.assertIn("Já há uma lista", str(cm.exception))


class TestNoServidor(Base):
    def get(self, caminho):
        st, corpo = pedir(self.url + caminho, cab=self.CAB)
        return st, json.loads(corpo)

    def post(self, caminho, corpo):
        st, r = pedir(self.url + caminho, "POST", corpo, cab=self.CAB)
        return st, json.loads(r)

    def test_rotas_do_quadro(self):
        st, e = self.get("/api/estado")
        self.assertEqual((e["quadro"]["ligado"], e["quadro"]["segundos"], e["quadro"]["disponivel"], e["quadro"]["tempos"], e["quadro"]["max_sensores"]), (True, 60, True, [15, 30, 60, 120, 300], 8))
        st, r = self.get("/api/quadro")
        self.assertEqual((st, r["segundos"], [p["titulo"] for p in r["paginas"]]), (200, 60, ["Energia agora", "Energia por cômodo"]), "no computador, os sensores de exemplo")
        st, r = self.get("/api/quadro/sensores?q=roteador")
        self.assertEqual([s["id"] for s in r["sensores"]], ["sensor.roteador_clientes", "sensor.roteador_cpu"])
        q = dict(e["quadro"], segundos=15, listas=e["quadro"]["listas"] + [{"id": "q1", "nome": "Rede", "ligada": True, "sensores": [{"id": "sensor.roteador_cpu", "nome": "CPU"}]}])
        st, e = self.post("/api/config", {"quadro": q})
        self.assertEqual((st, e["quadro"]["segundos"], e["quadro"]["listas"][-1]["sensores"]), (200, 15, [{"id": "sensor.roteador_cpu", "nome": "CPU"}]))
        self.assertEqual(self.get("/api/quadro")[1]["paginas"][-1], {"id": "q1", "titulo": "Rede", "linhas": [{"nome": "CPU", "valor": "20%"}]})
        st, r = self.post("/api/config", {"quadro": dict(q, listas=[{"nome": "Vazia", "sensores": []}])})
        self.assertEqual(st, 400)
        self.assertIn("pelo menos um sensor", r["erro"])
        st, e = self.post("/api/config", {"quadro": dict(q, ligado=False)})
        self.assertEqual(self.get("/api/quadro")[1], {"ligado": False, "segundos": 15, "paginas": []})

    def test_ferramentas_da_ia(self):
        self.assertIn("- Energia agora (pronta): Agora 1,35 kW", S.quadro_texto())
        self.assertEqual(S.quadro_mudar({"lista": "Rede", "sensores": ["Roteador Uso do CPU"]}), "Quadro da Tela cheia: lista «Rede» criada; «Rede» com 1 sensor.")
        self.assertEqual(S.ler_config()["quadro"]["listas"][-1]["sensores"], [{"id": "sensor.roteador_cpu"}])
        with self.assertRaises(ValueError):
            S.quadro_mudar("x")
        nomes = [d["nome"] for d, _ in S.FERR.proprias]
        self.assertEqual(nomes[3:5], ["quadro", "mudar_quadro"])
        fn = dict((d["nome"], f) for d, f in S.FERR.proprias)
        self.assertIn("- Rede: Roteador Uso do CPU 20%", fn["quadro"]({}, None))
        self.assertIn("apagada", fn["mudar_quadro"]({"lista": "Rede", "apagar": True}, None))

    def test_dentro_do_home_assistant(self):
        """Os estados ficam guardados uns segundos; sem resposta, vale o que havia (ou nada)."""
        from unittest import mock
        chamadas = []

        def ha(caminho, timeout=10):
            chamadas.append(caminho)
            if len(chamadas) > 1:
                raise OSError("fora do ar")
            return ESTADOS
        S._quadro_cache.update(t=0.0, estados=None, ta=0.0, areas=None)
        self.addCleanup(S._quadro_cache.update, t=0.0, estados=None, ta=0.0, areas=None)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "ha_get", ha), mock.patch.object(S.CASA, "areas", lambda: AREAS):
            est, mapa = S.quadro_estados()
            self.assertEqual((len(est), mapa), (9, AREAS))
            S.quadro_estados()
            self.assertEqual(len(chamadas), 1, "guardado por uns segundos")
            S._quadro_cache["t"] = 0.0
            self.assertEqual(len(S.quadro_estados()[0]), 9, "sem resposta, o que havia")
            S._quadro_cache.update(t=0.0, estados=None)
            self.assertEqual(S.quadro_estados()[0], [])
        with mock.patch.object(S, "DEV", False):
            self.assertEqual(S.quadro_estados(), ([], {}))
