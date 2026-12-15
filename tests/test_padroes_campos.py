"""CorrerIA 1.80.0, três padrões da família (o PADROES.md), conferidos no código da tela (sem navegador; o que só se vê
desenhado fica no tests/test_tela.py):

- «Toda busca igual» (o dono: "o buscar deve ser aquele com fundo mais cinza, isso vale para todos os apps"; "o padrão pode
  ser sempre procurar, não precisa ser procurar XXXXX"): todas as buscas são o campoBusca (o visual do Procurar das
  Configurações, também na barra lateral); dentro, só «Procurar», e o nome para o leitor de tela diz o quê.
- «Campo obrigatório» (o dono: "campos obrigatórios deve ter talvez uma borda diferente"; "o foco deve ir para o campo
  obrigatório quando rodado em desktop, no celular nunca ir para o campo automático"): o nome da ronda e o do quadro.
- O Tab não para no Abrir tudo e no Fechar tudo, no X da janela (o Esc fecha), na alça nem na lixeira de uma linha.
"""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
WWW = RAIZ / "correria" / "app" / "www"
APP = (WWW / "app.js").read_text(encoding="utf-8")
CSS = (WWW / "styles.css").read_text(encoding="utf-8")


def node(js):
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stdout + r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])


class Busca(unittest.TestCase):
    def test_so_procurar_dentro(self):
        buscas = re.findall(r'<input[^>]*type="search"[^>]*>', APP)
        self.assertEqual(len(buscas), 1, "toda busca é o campoBusca")
        self.assertIn('placeholder="Procurar" aria-label="${ph}"', buscas[0])
        self.assertIn("campoBusca('conv', 'Procurar nas conversas')}</div>", APP, "a da barra lateral diz o quê")
        for ph in re.findall(r"campoBusca\('\w+', '([^']+)'", APP):
            self.assertTrue(ph.startswith("Procurar"), ph)


class Obrigatorio(unittest.TestCase):
    def test_o_nome_da_ronda_e_do_quadro(self):
        self.assertIn('''<textarea id="rd-nome" class="inp umalinha" rows="1" maxlength="40" aria-required="true"${ed.falta ? ' aria-invalid="true"' : ''}''', APP)
        self.assertIn('''<input id="qd-nome" class="inp" maxlength="40" aria-required="true"${qd.falta ? ' aria-invalid="true"' : ''}''', APP)
        self.assertIn("if (salvar && ed && !String(ed.nome || '').trim()) { ed.falta = true; toast('Dê um nome à ronda.'); render(); recusar($('#rd-nome')); return; }", APP)
        self.assertIn("if (a !== 'qd-apagar' && !qd.pronta && !String(qd.nome || '').trim()) { qd.falta = true; toast('Dê um nome ao quadro.'); render(); recusar($('#qd-nome')); return; }", APP)
        self.assertIn("{ S.qd.nome = el.value; S.qd.falta = false; }", APP, "escrever tira o vermelho")
        self.assertIn("{ S.ed.nome = el.value; S.ed.falta = false; }", APP)
        self.assertIn('.inp[aria-required="true"] { border-color: color-mix(in srgb, var(--accent) 55%, var(--line-2)); }', CSS)
        self.assertIn('.inp[aria-invalid="true"], .inp[aria-invalid="true"]:focus { border-color: var(--danger); }', CSS)

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_recusar_o_foco_so_no_computador(self):
        m = re.search(r"^  function recusar\(.*?^  \}", APP, re.M | re.S)
        js = m.group(0) + """
const campo = (top, bottom) => { const feito = [], attrs = {}, ouv = {}; return { feito, attrs, ouv, setAttribute: (k, v) => (attrs[k] = v), removeAttribute: (k) => delete attrs[k], addEventListener: (n, f) => (ouv[n] = f), focus: (o) => feito.push(['foco', o]), scrollIntoView: (o) => feito.push(['rolou', o]), getBoundingClientRect: () => ({ top, bottom }) }; };
const win = (fino) => ({ innerHeight: 800, matchMedia: (q) => ({ matches: q === '(hover: hover) and (pointer: fine)' && fino }) });
const pc = campo(100, 150), cel = campo(100, 150), fora = campo(900, 950);
const r = [recusar(pc, win(true)), recusar(cel, win(false)), recusar(fora, win(false))];
const antes = pc.attrs['aria-invalid']; pc.ouv.input();
console.log(JSON.stringify({ r, pc: pc.feito, cel: cel.feito, fora: fora.feito, antes, depois: pc.attrs['aria-invalid'] || null }));
"""
        o = node(js)
        self.assertEqual(o["r"], ["foco", "", "rolou"])
        self.assertEqual(o["pc"], [["foco", {"preventScroll": True}], ["rolou", {"block": "center"}]])
        self.assertEqual(o["cel"], [], "no celular, à vista: nem o foco")
        self.assertEqual(o["fora"], [["rolou", {"block": "center"}]])
        self.assertEqual((o["antes"], o["depois"]), ("true", None), "escrever tira o vermelho")


class Tab(unittest.TestCase):
    def test_fora_do_tab(self):
        self.assertIn('<button class="bt-icone" data-a="janela-fechar" tabindex="-1" aria-label="Fechar">', APP)
        for b in ('data-a="lembrar-apagar" data-v="${esc(x.id)}" tabindex="-1"', 'data-a="rd-tira" data-i="${i}" tabindex="-1"',
                  'class="bt-icone peq perigo" data-a="conv-apagar" data-v="${esc(x.id)}" tabindex="-1"',
                  'class="side-x" data-a="conv-apagar" data-v="${esc(x.id)}" tabindex="-1"', 'class="bt-icone grip" data-arrasta="${grupo}" tabindex="-1"'):
            self.assertIn(b, APP)

    def test_o_esc_fecha_a_janela(self):
        self.assertRegex(APP, r"if \(ev\.key === 'Escape' && document\.getElementById\('janela'\) && !CAM[^\n]*\) \{\s*ev\.preventDefault\(\);\s*if \(S\.sair\) \{ S\.sair = false; render\(\); \} else if \(S\.qdVer\) \{ S\.qdVer = false; render\(\); \} else fecharJanela\(\);")

    @unittest.skipUnless(shutil.which("node"), "sem o Node")
    def test_o_abrir_tudo_e_o_fechar_tudo(self):
        js = "const vm = require('vm'); const ctx = { window: { requestAnimationFrame: (f) => f() } };\n"
        js += "vm.runInNewContext(require('fs').readFileSync(%s, 'utf8'), ctx);\n" % json.dumps(str(WWW / "dobrartudo.js"))
        js += """const attrs = {};
const b = { classList: { contains: () => false }, hidden: true, title: '', innerHTML: '', getAttribute: (k) => (k in attrs ? attrs[k] : null), setAttribute: (k, v) => (attrs[k] = String(v)), hasAttribute: (k) => k in attrs };
const h = { getAttribute: () => 'true', hasAttribute: () => true, getClientRects: () => [1] };
ctx.window.dobrarTudo.rotular({ querySelectorAll: (sel) => (sel === '.dobrar-tudo' ? [b] : [h, h]) });
console.log(JSON.stringify({ tab: attrs.tabindex }));
"""
        self.assertEqual(node(js), {"tab": "-1"})


if __name__ == "__main__":
    unittest.main()
