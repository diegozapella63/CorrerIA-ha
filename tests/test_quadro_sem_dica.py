"""CorrerIA 1.112.1 (o dono, no Como mostrar da janela do quadro: «O desenho feito para este quadro.»: "tirar esse
comentário"): o Próprio não tem a frase embaixo; o nome do botão basta (o PADROES.md, «Menos é mais»)."""
import unittest
from pathlib import Path

APP = (Path(__file__).resolve().parent.parent / "correria" / "app" / "www" / "app.js").read_text(encoding="utf-8")


class ComoMostrarSemFrase(unittest.TestCase):
    def test_o_proprio_sem_a_frase_embaixo(self):
        self.assertNotIn("O desenho feito para este quadro", APP)
        i = APP.index('aria-label="Como mostrar"')
        trecho = APP[i:APP.index("\n", i)]
        self.assertIn("['proprio', 'Próprio', 'sparkles']", trecho, "o Próprio continua nas escolhas")
        self.assertNotIn('class="dica"', trecho)


if __name__ == "__main__":
    unittest.main()
