"""O uma_vez.py: um pedido que demora (a IA) acontece uma vez só, mesmo que a tela mande de novo. Igual nos apps que têm o arquivo."""
import glob
import importlib.util
import os
import threading
import time
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ARQ = glob.glob(os.path.join(RAIZ, "*", "app", "uma_vez.py"))[0]
spec = importlib.util.spec_from_file_location("uma_vez_teste", ARQ)
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)


class TestUmaVez(unittest.TestCase):
    def setUp(self):
        self.feitas = []
        self.u = U.UmaVez(espera=20)

    def pedir(self, numero, quem="ana", valor="oi", u=None):
        return (u or self.u).fazer(quem, numero, lambda: self.feitas.append(valor) or "feito", lambda: f"agora {len(self.feitas)}")

    def test_o_mesmo_numero_so_faz_uma_vez(self):
        self.assertEqual(self.pedir("n1"), "feito")
        self.assertEqual([self.pedir("n1"), self.pedir("n1")], ["agora 1", "agora 1"])
        self.assertEqual(self.feitas, ["oi"])

    def test_numeros_e_pessoas_diferentes_sao_pedidos_diferentes(self):
        self.assertEqual([self.pedir("n1"), self.pedir("n2"), self.pedir("n1", quem="beto")], ["feito"] * 3)
        self.assertEqual(len(self.feitas), 3)

    def test_sem_numero_faz_sempre(self):
        self.assertEqual([self.pedir(None), self.pedir(""), self.pedir(None)], ["feito"] * 3)

    def test_o_segundo_espera_o_primeiro_acabar(self):
        comecou, solta, respostas = threading.Event(), threading.Event(), []

        def demora():
            comecou.set()
            solta.wait(20)
            self.feitas.append("oi")
            return "feito"
        t1 = threading.Thread(target=lambda: respostas.append(self.u.fazer("ana", "n1", demora, lambda: "agora")))
        t1.start()
        self.assertTrue(comecou.wait(20))
        t2 = threading.Thread(target=lambda: respostas.append(self.u.fazer("ana", "n1", demora, lambda: f"agora {len(self.feitas)}")))
        t2.start()
        time.sleep(0.1)
        self.assertEqual(respostas, [])  # nenhum dos dois respondeu antes da hora
        solta.set()
        t1.join(20)
        t2.join(20)
        self.assertEqual((sorted(respostas), self.feitas), (["agora 1", "feito"], ["oi"]))

    def test_o_erro_vale_para_os_dois_e_da_para_tentar_de_novo(self):
        comecou, solta, erros = threading.Event(), threading.Event(), []

        def quebra():
            comecou.set()
            solta.wait(20)
            raise ValueError("A IA está fora do ar.")

        def tentar():
            try:
                self.u.fazer("ana", "n1", quebra, lambda: "agora")
            except ValueError as e:
                erros.append(str(e))
        t1 = threading.Thread(target=tentar)
        t1.start()
        self.assertTrue(comecou.wait(20))
        t2 = threading.Thread(target=tentar)
        t2.start()
        time.sleep(0.1)
        solta.set()
        t1.join(20)
        t2.join(20)
        self.assertEqual(erros, ["A IA está fora do ar."] * 2)
        self.assertEqual(self.pedir("n1"), "feito")  # o mesmo número, outra vez: faz

    def test_quem_espera_demais_le_o_que_fazer(self):
        u, solta = U.UmaVez(espera=0.05), threading.Event()
        t = threading.Thread(target=lambda: u.fazer("ana", "n1", lambda: solta.wait(20), lambda: "agora"))
        t.start()
        try:
            while not u._pedidos:
                time.sleep(0.01)
            with self.assertRaisesRegex(ValueError, "demorando"):
                self.pedir("n1", u=u)
        finally:
            solta.set()
            t.join(20)
        self.assertEqual(self.feitas, [])

    def test_o_que_acabou_ha_muito_tempo_sai_da_memoria(self):
        hora = [0.0]
        u = U.UmaVez(guarda=100, relogio=lambda: hora[0])
        self.pedir("n1", u=u)
        hora[0] = 99
        self.assertEqual(self.pedir("n1", u=u), "agora 1")
        hora[0] = 101
        self.assertEqual(self.pedir("n2", u=u), "feito")
        self.assertEqual(list(u._pedidos), [("ana", "n2")])


if __name__ == "__main__":
    unittest.main()
