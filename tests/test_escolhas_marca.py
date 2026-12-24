"""1.90.0, dois padrões da família (o PADROES.md), lidos no app.js e no styles.css:

- «Escolhas em botões» (o dono: "colocar os botões no modelo padrão… esse jeito sem borda não fica bom"; "Em todo lugar"):
  o Tema e o Quem recebe são botões com a borda, a marcada cheia na cor do app; as pessoas, duas por linha.
- «O alto das telas» (o dono: "quando eu clicar no ícone (vale para todos apps) ir para a janela inicial"): o ícone e o
  nome do app, no alto e na barra lateral, são o botão que leva ao início (a Conversa ou, sem a IA, os Gráficos).

1.159.0: nenhum CSS esconde o ícone de um botão (o dono: "Botões devem ter ícone"); se ele não cabe, quem mede e decide é o
semcorte.js.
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


def icones_escondidos(css):
    """Os seletores com display: none que terminam num ícone (o svg do ic(): a classe ic ou ic-s)."""
    fora = r"(?![^()]*\))"  # a vírgula e o espaço de dentro de um :is(…) não separam
    achados = []
    for seletores, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
        if re.search(r"(^|;)\s*display:\s*none", corpo):
            for s in re.split("," + fora, seletores):
                if re.search(r"(^svg|\.ic(-s)?)(?![\w-])", re.split(r"[\s>+~]+" + fora, s.strip())[-1]):
                    achados.append(s.strip())
    return achados


class Icones(unittest.TestCase):
    def test_nenhum_css_esconde_o_icone_de_um_botao(self):
        """O Tema até 380 px e o Agrupar por do Uso da IA até 559 px ficavam sem ícone mesmo com lugar."""
        self.assertEqual(icones_escondidos(CSS), [])
        self.assertEqual(icones_escondidos(" ".join(re.findall(r"<style[^>]*>(.*?)</style>", ler("index.html"), re.S))), [])
        self.assertIn(".temas > button", re.search(r"semCorte\.observar\(document, \{ botoes: '([^']+)'", APP).group(1), "o Tema também é medido")

    def test_a_procura_acha_os_dois_que_havia(self):
        self.assertEqual(icones_escondidos("@media (max-width: 380px) { .temas button .ic { display: none; } }"), [".temas button .ic"])
        self.assertEqual(icones_escondidos(".a{color:red}.uso-por .chip > .ic-s { flex: none; display: none } .b { }"), [".uso-por .chip > .ic-s"])
        self.assertEqual(icones_escondidos(".a, .b > svg:first-child, .c :is(.ic, .ic-s) { display:none!important; }"), [".b > svg:first-child", ".c :is(.ic, .ic-s)"])
        self.assertEqual(icones_escondidos("/* .ic { display: none; } */ .icone, .ic + span, .x[hidden] { display: none; } .ic { display: block; }"), [])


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
