"""CorrerIA 1.92.0 (o dono: "quero que a tela inteira se adeque a tela do notebook, igual o correria faz"; "os outros ficam presos e sobram os lados"): no computador, a tela na largura toda ao lado da barra lateral, como a Conversa do
CorrerIA; nada de largura máxima.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "correria/app/www/styles.css").read_text(encoding="utf-8"))


class TestLarguraToda(unittest.TestCase):
    def test_a_tela_na_largura_toda(self):
        self.assertIn("body.lado #app { max-width: none; padding: 28px 40px 72px; }", CSS)
        self.assertNotIn("body.lado #app { max-width: 960px;", CSS)

    def test_os_botoes_do_alto_com_a_mesma_altura(self):
        """1.92.1 (o dono: "os botoes tem tamanhos diferentes (altura diferente)"): 50 px, também redondos."""
        regra = "@media (min-width: 1000px) { body:not(.cheia) .cab-bts .bt-icone { height: 50px; min-width: 50px; } }"
        i = CSS.rindex(regra)
        self.assertNotRegex(CSS[i + len(regra):], r"\.cab-bts [^{]*\.bt-icone[^{]*\{[^}]*height: 4\d")


if __name__ == "__main__":
    unittest.main()
