"""CorrerIA 1.104.0 (o dono, com os prints do Lançamentos e do Recebimento cortados no celular: "os textos nunca devem cortar
nos botões, em todos os apps, coloca no padrão"): o semcorte.js (igual em todos os apps) confere os botões quando a tela
muda. Uma fileira que não cabe (a letra maior do celular) leva o nome para a linha de baixo, diminui a letra e só então
perde o ícone (1.119.0, o dono: "Botões devem ter ícone"): nenhum botão corta o texto; com a largura de volta, os botões voltam ao de sempre."""
import unittest

from tests import test_tela_estados as E

SEL = ".seg > button, .btn, .chip, .quem-p"
CORTADOS = """(sel) => [...document.querySelectorAll(sel)].filter(b => b.offsetParent && b.textContent.trim()
  && window.semCorte.corta(b)).map(b => b.textContent.replace(/\\s+/g, ' ').trim())"""
FILEIRA = """() => { const d = document.createElement('div'); d.className = 'seg'; d.id = 'sc-teste';
  d.style.cssText = 'display:flex;gap:6px;width:300px;margin:10px';
  d.innerHTML = ['Lançamentos', 'Recebimento', 'Categorias'].map(t => `<button type="button" style="flex:1 1 0;min-width:0;white-space:nowrap;overflow:hidden;font-size:15px;padding:0 6px;display:flex;align-items:center;gap:5px"><svg width="18" height="18"></svg>${t}</button>`).join('');
  document.body.prepend(d); }"""


class SemCorte(E.Base):
    def test_nenhum_botao_corta(self):
        self.abrir(largura=320, altura=740)
        self.assertEqual(self.pg.evaluate("() => typeof window.semCorte"), "object")
        self.assertEqual(self.pg.evaluate(CORTADOS, SEL), [], "a Conversa: nenhum botão corta")
        self.pg.evaluate(FILEIRA)
        self.pg.wait_for_function("() => [...document.querySelectorAll('#sc-teste > button')].every(b => b.classList.contains('sc-quebra'))")
        self.assertEqual(self.pg.evaluate(CORTADOS, "#sc-teste > button"), [], "a fileira estreita: nenhum botão corta")
        self.assertTrue(self.pg.evaluate("() => [...document.querySelectorAll('#sc-teste > button')].every(b => parseFloat(b.style.fontSize) < 15 && (!b.classList.contains('sc-sem-ic') || parseFloat(b.style.fontSize) <= 12.01))"),
                        "a letra diminui primeiro; o ícone sai só com ela em 80%")
        # mais largura: confere do começo, e os botões voltam com o ícone
        self.pg.evaluate("() => { document.getElementById('sc-teste').style.width = '600px'; window.semCorte.conferir(document); }")
        self.assertEqual(self.pg.evaluate("() => document.querySelectorAll('#sc-teste .sc-sem-ic').length"), 0, "com lugar, o ícone volta")


if __name__ == "__main__":
    unittest.main()
