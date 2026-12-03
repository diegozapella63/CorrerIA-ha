"""1.90.0, dois padrões da família (o PADROES.md), lidos no app.js e no styles.css:

- «Escolhas em botões» (o dono: "colocar os botões no modelo padrão… esse jeito sem borda não fica bom"; "Em todo lugar"):
  o Tema e o Quem recebe são botões com a borda, a marcada cheia na cor do app; as pessoas, duas por linha.
- «O alto das telas» (o dono: "quando eu clicar no ícone (vale para todos apps) ir para a janela inicial"): o ícone e o
  nome do app, no alto e na barra lateral, são o botão que leva ao início (a Conversa ou, sem a IA, os Gráficos).
"""
import os
import re
import unittest

WWW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "correria", "app", "www")


def ler(nome):
    with open(os.path.join(WWW, nome), encoding="utf-8") as f:
        return f.read()


CSS = ler("styles.css")
APP = ler("app.js")


def regra(sel):
    m = re.search(r"^" + re.escape(sel) + r"\s*\{([^}]*)\}", CSS, re.M)
    assert m, sel
    return m.group(1)


class Escolhas(unittest.TestCase):
    def test_o_tema_sem_fundo_cinza(self):
        r = regra(".temas")
        self.assertNotIn("background", r)
        self.assertNotIn("padding", r)
        self.assertIn("border: 1px solid var(--line-2)", regra(".temas button"))
        on = regra(".temas button.on")
        self.assertIn("background: var(--accent)", on)
        self.assertIn("color: var(--on-accent)", on)
        self.assertNotIn("box-shadow", on)
        self.assertNotIn(':root[data-theme="dark"] .temas button.on', CSS)

    def test_as_pessoas_duas_por_linha_e_a_marcada_cheia(self):
        self.assertIn("repeat(2, minmax(0, 1fr))", regra(".quem"))
        on = regra(".quem-p.on")
        self.assertIn("background: var(--accent)", on)
        self.assertIn("color: var(--on-accent)", on)


class Marca(unittest.TestCase):
    def test_o_alto_e_a_barra_lateral_levam_ao_inicio(self):
        attrs = 'data-a="lado-ir" data-v="" tabindex="-1" aria-label="Ir para o início" title="Início">'
        # 1.91.0 (o dono: "quando eu clico em mais, ele some o cabeçalho do correria, nunca deve sumir"): o alto do app
        # num lugar só, o eyebrowApp, nos Gráficos de início (sem a IA), na Conversa e em toda tela (topoTela)
        self.assertEqual(APP.count('<button type="button" class="brand ir-inicio" ' + attrs + '${ICONE_APP}Correr<span>IA</span></button>'), 1)
        self.assertEqual(APP.count("${eyebrowApp()}"), 3, "os Gráficos de início, a Conversa e o topoTela")
        self.assertIn('<button type="button" class="side-brand ir-inicio" ' + attrs + '<span class="side-raio"', APP)
        self.assertNotIn('<span class="brand">', APP)
        self.assertNotIn('<div class="side-brand">', APP)
        self.assertNotIn('brand marca', APP, "a .marca é a do Sobre (flex em coluna): o nome quebrava em duas linhas")
        self.assertIn("} else if (a === 'lado-ir') {", APP)

    def test_o_botao_nao_muda_o_desenho(self):
        self.assertNotIn("font", regra("button.ir-inicio"))
        self.assertIn("width: 100%", regra("button.side-brand.ir-inicio"))


if __name__ == "__main__":
    unittest.main()
