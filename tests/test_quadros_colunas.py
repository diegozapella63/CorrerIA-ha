"""CorrerIA 1.111.0 (o dono, com o print de Mais › Quadros no computador: "separar em 2 colunas em telas grandes") e 1.113.0
(o dono, com o print do cartão Listas: "tirar o card 'listas' e jogar os itens abaixo direto dentro da parte de quadros,
criando cards para cada uma delas, para deixar mais organizado, bem no padrão rondas"): cada bloco é um cartão, e os cartões
ficam em duas colunas a partir de 1000 px, como as Rondas, com o Novo quadro na largura toda.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "correria/app/www/styles.css").read_text(encoding="utf-8"))
APP = (RAIZ / "correria/app/www/app.js").read_text(encoding="utf-8")


class TestQuadrosColunas(unittest.TestCase):
    def bloco(self):
        i = CSS.index("body.lado #quadro-listas.qd-blocos {")
        ini = CSS.rindex("@media (min-width: 1000px) {", 0, i)
        return CSS[ini:CSS.index(" } }", i) + 4]

    def test_duas_colunas_no_computador(self):
        b = self.bloco()
        self.assertIn("body.lado #quadro-listas.qd-blocos { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; align-items: stretch; }", b)
        self.assertIn("body.lado #quadro-listas.qd-blocos > .card.fechada { align-self: start; }", b)
        self.assertIn("body.lado .qd-sem-blocos { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));", b)

    def test_o_novo_na_largura_toda(self):
        self.assertIn("body.lado #quadro-listas.qd-blocos > :not(.card) { grid-column: 1 / -1; }", self.bloco())

    def test_1_113_um_cartao_por_bloco_sem_o_cartao_listas(self):
        self.assertIn("""<section class="card qd-bloco" id="qd-${b}" data-bq-grupo="quadros">${cab('lugar_' + b, nome, '', k)}""", APP)  # 1.158.0: o ícone marca o lugar do bloco
        self.assertNotIn("cab('layers', 'Listas'", APP)
        self.assertNotIn("qd-bloco-dobra", APP, "o cartão fecha pelo cab, como os outros")
        self.assertNotIn(".qd-bloco-h", CSS)
        # o Abrir tudo e o Fechar tudo valem para os cartões dos blocos
        self.assertIn("dobrarTudoB('.card > .rot', '#quadro-listas')", APP)
        self.assertIn("dobrarTudoBt('.card > .rot', '#quadro-listas')", APP)
        # procurando, o cartão fechado com o que casa abre, só com os quadros
        self.assertIn(".card.qd-bloco.fechada.buscando > .qd-bloco-corpo { display: block !important; }", CSS)


if __name__ == "__main__":
    unittest.main()
