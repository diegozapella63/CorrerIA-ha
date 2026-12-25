"""1.169.0: no GitHub, os testes rodam em cinco máquinas ao mesmo tempo (tools/cobertura.py --parte). Nenhum pode ficar de fora, nem
rodar em duas, e as cinco somadas dão a cobertura inteira."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "tools"))
import cobertura  # noqa: E402


class Partes(unittest.TestCase):
    def test_cada_teste_em_uma_parte_so(self):
        todos = unittest.defaultTestLoader.discover(os.path.join(RAIZ, "tests"), top_level_dir=RAIZ)
        ids = sorted(t.id() for t in cobertura.testes(todos))
        self.assertGreater(len(ids), 1000)
        partes = [[t.id() for t in cobertura.testes(cobertura.da_parte(todos, n, 5))] for n in range(1, 6)]
        self.assertEqual(sorted(i for p in partes for i in p), ids)
        # um arquivo inteiro numa parte só: os que dividem o servidor (setUpClass) não se separam
        de = [{i.rsplit(".", 2)[0] for i in p} for p in partes]
        self.assertEqual(sum(map(len, de)), len(set().union(*de)))
        self.assertTrue(all(len(p) > 40 for p in partes), [len(p) for p in partes])

    def test_o_arquivo_que_nem_abre_reprova_todas(self):
        quebrado = unittest.defaultTestLoader.loadTestsFromName("tests.nao_existe")
        bom = unittest.defaultTestLoader.loadTestsFromTestCase(Partes)
        suite = unittest.TestSuite([bom, quebrado])
        for n in (1, 2):
            ids = [t.id() for t in cobertura.testes(cobertura.da_parte(suite, n, 2))]
            self.assertTrue(any("nao_existe" in i for i in ids), ids)

    def test_juntar_soma_as_linhas_e_acusa_a_que_falta(self):
        nomes = sorted(os.path.basename(c) for c in cobertura.ALVOS)
        with tempfile.TemporaryDirectory() as d:
            for n, linhas in ((1, [1, 2]), (2, [2, 3])):
                os.makedirs(os.path.join(d, f"medidas-{n}"))
                with open(os.path.join(d, f"medidas-{n}", f"linhas-{n}.json"), "w", encoding="utf-8") as f:
                    json.dump({"testes": 10 * n, "linhas": {x: linhas for x in nomes}}, f)
            quantos, vistas = cobertura.junta(argparse.Namespace(juntar=d, partes=2))
            self.assertEqual(quantos, 30)
            self.assertEqual({tuple(sorted(v)) for v in vistas.values()}, {(1, 2, 3)})
            with self.assertRaises(SystemExit) as e:
                cobertura.junta(argparse.Namespace(juntar=d, partes=3))
            self.assertIn("Faltou a parte 3 de 3", str(e.exception))

    def test_uma_parte_guarda_o_que_mediu(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "cobertura.py"), "--padrao", "test_escolha*.py", "--parte", "1", "--partes", "1",
                                "--guardar", d], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", timeout=120)
            with open(os.path.join(d, "linhas-1.json"), encoding="utf-8") as f:
                guardado = json.load(f)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(set(guardado["linhas"]), {os.path.basename(c) for c in cobertura.ALVOS})

    def test_o_github_roda_e_soma_as_mesmas_partes(self):
        with open(os.path.join(RAIZ, ".github", "workflows", "testes.yml"), encoding="utf-8") as f:
            t = f.read()
        partes = [int(x) for x in re.search(r"parte: \[([\d, ]+)\]", t)[1].split(",")]
        self.assertEqual(partes, list(range(1, len(partes) + 1)))
        self.assertIn(f"--juntar partes --partes {len(partes)} ", t)


if __name__ == "__main__":
    unittest.main()
