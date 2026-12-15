"""CorrerIA 1.111.0 (o dono: "acho que em telas maiores essas telas de adicionar de todos os apps poderiam ter largura
pelo menos o dobro maior, até para ter mais espaço para os botões, isso vale para TODOS os APPS"; o PADROES.md, «Janelas
largas»): a partir de 1000 px, as janelas de editar a ronda e o quadro vão até 1280 px, sem passar da tela ao lado da
barra lateral; os Backups e as Versões ficam com os 640 px.
"""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CSS = re.sub(r"\s+", " ", (RAIZ / "correria/app/www/styles.css").read_text(encoding="utf-8"))
JS = (RAIZ / "correria/app/www/app.js").read_text(encoding="utf-8")
LARGA = "max-width: min(1280px, calc(100vw - var(--side-w, 0px) - 48px));"


class TestJanelasLargas(unittest.TestCase):
    def test_a_regra_so_no_computador(self):
        i = CSS.index(".janela.larga {")
        ini = CSS.rindex("@media (min-width: 1000px) {", 0, i)
        self.assertNotIn("} }", CSS[ini:i], "dentro do bloco de 1000 px")
        self.assertIn(".janela.larga { " + LARGA + " }", CSS)
        self.assertIn(".janela { width: 100%; max-width: 640px;", CSS)

    def test_a_janela_do_quadro_com_a_previa_tambem(self):
        # 1.137.1 (o dono: "nao gostei da previa ao lado ali"): a Prévia saiu do lado e abre na janelinha do olho
        self.assertNotIn("com-previa", CSS)
        self.assertIn(".qd-ver-caixa", CSS)
        self.assertNotIn("1120px", CSS)

    def test_so_as_de_editar_sao_largas(self):
        self.assertIn("class=\"janela${j.larga ? ' larga' : ''}\"", JS)
        self.assertEqual(JS.count("return { larga: true, titulo:"), 2)
        self.assertIn("if (S.tela === 'ronda-editor' && S.ed) return { larga: true,", JS)
        self.assertIn("if (S.qd && S.tela === 'quadros') return { larga: true,", JS)
        self.assertIn("if (S.janela === 'backups') return { titulo:", JS)
        self.assertIn("if (S.janela === 'versoes') return { titulo:", JS)


if __name__ == "__main__":
    unittest.main()
