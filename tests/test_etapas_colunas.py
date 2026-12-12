"""CorrerIA 1.112.0 (o dono, com o print do Adicionar etapa: "essas opções no adicionar etapa em telas grandes podem ficar em
2 colunas"): na janela larga, as etapas prontas de cada app em duas colunas, com a linha em pé no meio até o fim e a deitada
entre uma linha e outra.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "correria/app/www/styles.css").read_text(encoding="utf-8"))


class TestEtapasColunas(unittest.TestCase):
    def bloco(self):
        i = CSS.index("#janela .janela.larga .sub-box.rd-lista {")
        ini = CSS.rindex("@media (min-width: 1000px) {", 0, i)
        return CSS[ini:CSS.index(" } }", i) + 4]

    def test_duas_colunas_na_janela_larga(self):
        b = self.bloco()
        self.assertIn("display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", b)
        self.assertIn("background-image: linear-gradient(var(--line), var(--line)); background-size: 1px 100%; background-position: center;", b)

    def test_a_linha_deitada_sem_a_de_cima(self):
        b = self.bloco()
        self.assertIn(".btn.rd-pronta { border-top: 1px solid var(--line); margin-top: -1px; }", b)
        self.assertIn("padding: 0 14px; overflow: hidden;", b)

    def test_1_112_1_as_linhas_se_juntam_no_meio(self):
        """1.112.1 (o dono: "as linhas ali devem se juntar para nao ficar esse espaço em branco estranho entre as linhas"): sem
        o vão entre as colunas, a deitada de cada etapa chega até a em pé; o respiro do meio fica dentro da etapa."""
        b = self.bloco()
        self.assertIn("column-gap: 0; padding: 0 14px;", b)
        self.assertNotIn("column-gap: 28px", b)
        self.assertIn(".btn.rd-pronta:nth-child(odd of .btn.rd-pronta:not([hidden])) { padding-right: 14px; }", b)
        self.assertIn(".btn.rd-pronta:nth-child(even of .btn.rd-pronta:not([hidden])) { padding-left: 14px; }", b)


if __name__ == "__main__":
    unittest.main()
