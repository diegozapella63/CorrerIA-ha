"""1.154.0 (o dono: "igual fizemos nas cores dos comodos, também termos cores para as pessoas e pets e os botões se entenderem
nessas cores em todos os apps"; a regra: "o tema é o que prevalece… serve somente para o botão"): no Quem recebe (o Resumo
do dia em Configurações › Opções), a pessoa com a cor da CronologIA (a `cor` que o servidor põe, achada pelo nome) tem o
pontinho no lugar do ícone e, marcada, o fundo com 18% da cor e a borda na cor; a sem cor fica como antes. A régua contra a
pessoa sem cor (o mesmo papel); a cor do app não muda; 390 e 1280 px, escuro e claro. Pessoas inventadas (Ana, Beto)."""
import os
import unittest
from unittest import mock

from tests import test_tela as T
from tests.test_tela_estados import Base

S = T.S
ROSA = "rgb(255, 119, 169)"
GENTE = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True, "cor": "rosa"},
                     {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}]}
ANA, BETO = '#resumo-aviso [data-v="person.ana"]', '#resumo-aviso [data-v="person.beto"]'
BOTAO = """(sel) => { const e = document.querySelector(sel), d = e.querySelector('.pdot'), s = getComputedStyle(e);
  return { ponto: d ? getComputedStyle(d).backgroundColor : '', icone: !!e.querySelector('svg'), fundo: s.backgroundColor, borda: s.borderTopColor }; }"""
TINTA = """([cor, perto]) => { const t = document.createElement('span'); t.style.cssText = `display:block;border-top:1px solid ${cor};background:color-mix(in srgb, ${cor} 18%, var(--card))`;
  document.querySelector(perto).append(t); const s = getComputedStyle(t), o = [s.borderTopColor, s.backgroundColor]; t.remove(); return o; }"""
DO_APP = "(perto) => { const t = document.createElement('span'); t.style.cssText = 'display:block;background:var(--accent)'; document.querySelector(perto).append(t); const c = getComputedStyle(t).backgroundColor; t.remove(); return c; }"
REGUA = """([novo, ref]) => {
  const P = ['font-size', 'font-weight', 'line-height', 'font-family', 'text-transform', 'letter-spacing', 'padding-top',
    'padding-bottom', 'border-top-width', 'border-top-left-radius', 'column-gap', 'flex-direction'];
  const med = (e) => { const c = getComputedStyle(e), o = {}; for (const p of P) o[p] = c.getPropertyValue(p);
    o.altura = Math.round(e.getBoundingClientRect().height); return o; };
  const A = med(document.querySelector(novo)), B = med(document.querySelector(ref));
  return Object.keys(A).filter(k => A[k] !== B[k]).map(k => `${k}: ${A[k]} ≠ ${B[k]} (referência)`);
}"""
APP_COR = "() => getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()"


class PessoasCor(Base):
    def setUp(self):
        Base.setUp(self)
        self.publicar_app()  # o Resumo do dia só com a IA (um app com ferramentas)
        p = mock.patch.object(S, "pessoas_do_aviso", lambda u: GENTE)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(S.salvar_config, {"resumo": False, "resumo_semana": False, "resumo_para": []})
        S.salvar_config({"resumo": True, "resumo_para": []})

    def test_quem_recebe(self):
        for largura, tema in ((390, "dark"), (390, "light"), (1280, "dark")):
            with self.subTest(largura=largura, tema=tema):
                S.salvar_config({"resumo_para": []})
                self.abrir(largura=largura, altura=900, antes=lambda pg: pg.emulate_media(color_scheme=tema))
                if largura < 1000:
                    self.opcoes("opcoes")
                else:  # no computador, Configurações fica na barra lateral
                    self.pg.click('#lado [data-a="lado-ir"][data-v="mais"]')
                    self.pg.click('.mais-menu [data-a="opcoes"]')
                    self.pg.click('.abas [data-v="opcoes"]')
                    self.pg.wait_for_selector('.abas [data-v="opcoes"].on')
                self.pg.wait_for_selector(ANA)
                cor0 = self.pg.evaluate(APP_COR)
                a, b = self.pg.evaluate(BOTAO, ANA), self.pg.evaluate(BOTAO, BETO)
                self.assertEqual([a["ponto"], a["icone"], b["ponto"], b["icone"]], [ROSA, False, "", True], "a Ana com o pontinho rosa; o Beto com o ícone")
                self.assertEqual(self.pg.evaluate(REGUA, [ANA, BETO]), [], "a pessoa com cor igual à sem cor (o mesmo papel)")
                self.pg.click(ANA)
                self.pg.wait_for_selector(ANA + '[aria-pressed="true"]')
                a = self.pg.evaluate(BOTAO, ANA)
                self.assertEqual([a["borda"], a["fundo"]], self.pg.evaluate(TINTA, [ROSA, "#resumo-aviso"]), "a Ana marcada no fundo e na borda rosa")
                self.pg.click(BETO)
                self.pg.wait_for_selector(BETO + '[aria-pressed="true"]')
                self.assertEqual(self.pg.evaluate(BOTAO, BETO)["fundo"], self.pg.evaluate(DO_APP, "#resumo-aviso"), "o Beto, sem cor, marcado na cor do app como antes")
                self.assertEqual(self.pg.evaluate(REGUA, [ANA, BETO]), [], "as duas marcadas, iguais")
                self.assertEqual(self.pg.evaluate(APP_COR), cor0, "a cor do app não muda")
                self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada passa da largura")
                if os.environ.get("CORRERIA_PRINTS"):  # os prints para conferir a olho
                    self.pg.locator("#resumo-aviso").scroll_into_view_if_needed()
                    self.pg.screenshot(path=os.path.join(os.environ["CORRERIA_PRINTS"], f"correria-pessoas-cor-{tema}-{largura}.png"))
                self.pg.close()


if __name__ == "__main__":
    unittest.main()
