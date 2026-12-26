"""1.171.0: a pilha de cada aparelho (do InventarIA) no quadro Baterias fracas."""
import json
import unittest
from unittest import mock

from tests.test_rondas import S

import ferramentas
import quadro as Q


def bat(eid, valor, nome):
    return {"entity_id": eid, "state": str(valor), "attributes": {"device_class": "battery", "unit_of_measurement": "%", "friendly_name": nome}}


CASA = [bat("sensor.porta_bat", 12, "Porta"), bat("sensor.controle_bat", 9, "Controle"), bat("sensor.janela_bat", 80, "Janela")]


def do_inventario(*linhas):
    return {"inventario:pilhas": json.dumps({"aparelhos": list(linhas)})}


class ATela(unittest.TestCase):
    def linhas(self, extras=None):
        return [(l["nome"], l["valor"], (l.get("cartao") or {}).get("pequeno")) for l in Q.linhas_modelo("baterias", CASA, {}, extras)][1:]

    def test_a_pilha_ao_lado_do_que_falta(self):
        r = self.linhas(do_inventario({"nome": "Sensor da porta", "pilha": "2 CR2032", "sensores": ["sensor.porta_bat"]}, {"nome": "Janela", "pilha": "AA", "sensores": ["sensor.janela_bat"]}))
        self.assertEqual(r, [("Controle", "9%", None), ("Porta", "12% · 2 CR2032", "2 CR2032")], "a que o InventarIA não conhece fica como antes")

    def test_sem_o_inventario_fica_como_antes(self):
        antes = [("Controle", "9%", None), ("Porta", "12%", None)]
        for extras in (None, {}, {"inventario:pilhas": ""}, {"inventario:pilhas": "não é json"}, {"inventario:pilhas": "[]"}, {"inventario:pilhas": '{"aparelhos": [1]}'},
                       do_inventario({"nome": "x", "pilha": "", "sensores": ["sensor.porta_bat"]}, {"nome": "y", "pilha": "AA"})):
            self.assertEqual(self.linhas(extras), antes, extras)

    def test_na_previa(self):
        self.assertIn("CR2032", S.QUADRO_EXTRAS_EXEMPLO["inventario:pilhas"])


class QuemPergunta(unittest.TestCase):
    """O quadro é da casa: um InventarIA de antes, ou com a opção desligada, não recebe o pedido."""

    def pede(self, dele):
        chamadas = []
        lista = mock.Mock(side_effect=dele) if isinstance(dele, Exception) else mock.Mock(return_value={"ferramentas": [{"nome": n} for n in dele]})
        S._extras_cache.clear()
        self.addCleanup(S._extras_cache.clear)
        with mock.patch.object(S.APPS, "lista", lambda: [{"app": "inventario", "nome": "InventarIA"}]), mock.patch.object(S.APPS, "ferramentas", lista), \
                mock.patch.object(S, "TOKEN", "x"), mock.patch.object(S.APPS, "usar", side_effect=lambda a, nome, *r, **k: chamadas.append(nome) or "{}"):
            r = S.quadro_extras(["baterias"])
        return r, chamadas

    def test_so_com_a_ferramenta(self):
        self.assertEqual(self.pede(["resumo", "pilhas"]), ({"inventario:pilhas": "{}"}, ["pilhas"]))
        self.assertEqual(self.pede(["resumo"]), ({}, []))
        self.assertEqual(self.pede(OSError("fora do ar")), ({}, []))

    def test_o_nome_do_recurso(self):
        self.assertEqual(ferramentas.SO_COM["inventario"]["pilhas"], "aparelhos")
        self.assertEqual(Q.EXTRAS["baterias"], (("inventario", "pilhas", {}),))


if __name__ == "__main__":
    unittest.main()
