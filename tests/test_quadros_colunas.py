"""CorrerIA 1.111.0 (o dono, com o print de Mais › Quadros no computador: "separar em 2 colunas em telas grandes"): os
blocos dos Quadros em duas colunas a partir de 1000 px, com a linha fina em pé entre elas e o Novo quadro na largura toda.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "correria/app/www/styles.css").read_text(encoding="utf-8"))


class TestQuadrosColunas(unittest.TestCase):
    def bloco(self):
        i = CSS.index("body.lado #quadro-listas:has(> .qd-bloco)")
        ini = CSS.rindex("@media (min-width: 1000px) {", 0, i)
        return CSS[ini:CSS.index(" } }", i) + 4]

    def test_duas_colunas_no_computador(self):
        b = self.bloco()
        self.assertIn("body.lado #quadro-listas:has(> .qd-bloco) { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", b)
        self.assertIn("body.lado .qd-sem-blocos { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", b)

    def test_a_linha_entre_as_colunas_e_o_novo_na_largura_toda(self):
        b = self.bloco()
        self.assertIn(".qd-bloco:nth-of-type(odd) { padding-right: 18px; box-shadow: inset -1px 0 0 var(--line); }", b)
        self.assertIn("body.lado #quadro-listas > :not(.qd-bloco) { grid-column: 1 / -1; }", b)

    def test_1_111_1_a_linha_vai_ate_o_fim_sem_cortes(self):
        # o dono: "nos quadros veja que a linha nao esta fechando"; "aqui a linha deveria ir até no final...": a linha fica no
        # bloco da esquerda (que acompanha também o último, sozinho) e a grade não tem vão entre as linhas (o vão cortava a linha)
        b = self.bloco()
        self.assertIn("column-gap: 0; row-gap: 0; }", b)
        self.assertIn("body.lado #quadro-listas > .qd-bloco { margin-top: 0; padding-bottom: 6px; }", b)
        self.assertIn(".qd-bloco:nth-of-type(even) { padding-left: 18px; }", b)
        self.assertNotIn("inset 1px 0 0", b)


if __name__ == "__main__":
    unittest.main()
