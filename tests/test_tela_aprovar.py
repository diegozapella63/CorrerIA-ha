"""1.168.0 (CO-R44): Configurações › Opções › IAs conectadas: a chave Aprovar no celular, Quem aprova e o Testar no meu celular,
com o servidor de verdade. As pessoas da casa são inventadas."""
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.regua import Regua
from tests.test_tela_estados import Base, S

ANA = {"id": "person.ana", "nome": "Ana", "celular": True, "eu": True, "cor": "azul"}
BETO = {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}
DAVI = {"id": "person.davi", "nome": "Davi", "celular": True, "eu": False, "sem_login": True}


class Aprovar(Base):
    @classmethod
    def setUpClass(cls):
        # com a fila do servidor do app: a régua abre três larguras juntas, e a de 5 do Python recusa conexão no Windows
        with mock.patch.object(ThreadingHTTPServer, "request_queue_size", S._ServidorTela.request_queue_size):
            super().setUpClass()

    def setUp(self):
        super().setUp()
        self.casa({"pessoas": [ANA, BETO, DAVI]})

    def casa(self, gente):
        p = mock.patch.object(S, "pessoas_do_aviso", lambda usuario: gente)
        p.start()
        self.addCleanup(p.stop)

    def ligar(self, **mais):
        S.salvar_config({"mcp": True, "aprovar": True, **mais})

    def na_aba(self, **k):
        """Configurações › Opções, pelo Mais do alto (no celular) ou pelo da barra do lado (no computador)."""
        self.abrir(**k)
        self.pg.locator('#lado [data-a="lado-ir"][data-v="mais"], .cab-bts [data-a="mais"]').locator("visible=true").first.click()
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.click('.abas [data-v="opcoes"]')

    def marcados(self):
        return self.pg.locator('#aprovar .quem-p[aria-pressed="true"] b').all_inner_texts()

    def test_so_com_o_conector_e_a_casa(self):
        """Sem IA de fora ou sem a Casa, não há o que aprovar, e o cartão não aparece."""
        for mcp, casa, quer in ((False, True, 0), (True, False, 0), (True, True, 1)):
            S.salvar_config({"mcp": mcp, "casa": casa})
            self.na_aba()
            self.assertEqual(self.pg.locator("#aprovar").count(), quer, (mcp, casa))
        self.assertEqual(self.ve("#aprovar", "IAs conectadas", "Aprovar no celular").split("\n")[-1], "Quando uma IA conectada pede para abrir uma porta ou mexer no alarme, o celular pergunta: Sim ou Não.")
        self.assertEqual((self.pg.get_attribute("#aprovar .sw", "aria-checked"), self.pg.locator("#aprovar-quem").count()), ("false", 0), "desligado de início, e só a chave")

    def test_ligar_e_escolher_quem_aprova(self):
        S.salvar_config({"mcp": True})
        self.na_aba()
        self.pg.click('#aprovar [data-a="aprovar-ligar"]')
        self.viu("Aprovar no celular ligado")
        self.pg.wait_for_selector("#aprovar-quem .quem-p")
        self.assertEqual((S.ler_config()["aprovar"], S.ler_config()["aprovar_para"]), (True, []))
        self.assertEqual([t.replace("\n", " · ") for t in self.pg.locator("#aprovar .quem-p").all_inner_texts()], ["Quem conectou a IA", "Ana", "Beto · sem celular", "Davi · sem login"])
        self.assertEqual(self.marcados(), ["Quem conectou a IA"], "sem escolha, quem conectou a IA que pede")
        for toque, marcados, guardado in (("Beto", ["Beto"], ["person.beto"]), ("Davi", ["Beto", "Davi"], ["person.beto", "person.davi"]), ("Beto", ["Davi"], ["person.davi"]),
                                          ("Davi", ["Quem conectou a IA"], []), ("Ana", ["Ana"], ["person.ana"]), ("Quem conectou a IA", ["Quem conectou a IA"], [])):
            self.pg.click(f'#aprovar .quem-p:has-text("{toque}")')
            self.pg.wait_for_function("q => [...document.querySelectorAll('#aprovar .quem-p[aria-pressed=true] b')].map(b => b.textContent).join() === q", arg=",".join(marcados))
            self.assertEqual(S.ler_config()["aprovar_para"], guardado, toque)
        self.pg.click('#aprovar [data-a="aprovar-ligar"]')
        self.viu("Aprovar no celular desligado")
        self.pg.wait_for_selector("#aprovar-quem", state="detached")
        self.assertFalse(S.ler_config()["aprovar"])

    def test_o_que_falta_para_quem_aprova(self):
        """A dica só fala de quem vai receber: as pessoas marcadas ou, sem nenhuma, quem conectou uma IA que muda os apps."""
        self.ligar(aprovar_para=["person.beto", "person.davi", "person.ana"])
        self.na_aba()
        dicas = lambda: self.pg.locator("#aprovar .campo .dica").all_inner_texts()
        self.pg.wait_for_selector("#aprovar .quem-p")
        self.assertEqual(dicas(), ["Sem login para Davi: ligue um usuário à pessoa no Home Assistant, em Configurações › Pessoas.", "Sem celular para Beto: ligue o celular à pessoa no Home Assistant."])
        S.salvar_config({"aprovar_para": []})
        con = {"id": "x1", "nome": "Claude", "criado": "", "usado": "", "pessoa": "Beto"}
        for mais, quer in (({}, 1), ({"so_ver": True}, 0), ({"saiu": True}, 0), ({"pessoa": "Ana"}, 0)):
            self.com_estado(lambda j, mais=mais: j["mcp"].update(conexoes=[dict(con, **mais)]))
            self.opcoes("opcoes")
            self.pg.wait_for_selector("#aprovar .quem-p")
            self.assertEqual(len(dicas()), quer, mais)

    def test_quem_aprovava_saiu_da_casa(self):
        """A pessoa escolhida saiu do Home Assistant: ninguém fica no lugar dela sem você escolher, e a dica diz o que fazer."""
        self.ligar(aprovar_para=["person.zeca"])
        self.na_aba()
        self.ve("#aprovar-quem", "Quem aprovava saiu do Home Assistant. Escolha outra pessoa.")
        self.assertEqual(self.marcados(), [])
        self.pg.click('#aprovar .quem-p:has-text("Ana")')
        self.pg.wait_for_selector('#aprovar .quem-p.on:has-text("Ana")')
        self.assertEqual(S.ler_config()["aprovar_para"], ["person.ana"])
        self.assertNotIn("saiu", self.pg.inner_text("#aprovar-quem"))

    def test_testar_no_meu_celular(self):
        self.ligar()
        idos = []
        with mock.patch.object(S, "testar_aprovar", lambda u: idos.append(u) or {"ok": True, "celulares": 1}):
            self.na_aba()
            self.pg.wait_for_selector("#aprovar .quem-p")
            self.pg.click('#aprovar [data-a="aprovar-testar"]')
            self.viu("Aviso enviado para o seu celular.")
        self.assertEqual(len(idos), 1)
        self.pg.click('#aprovar [data-a="aprovar-testar"]')  # o servidor de verdade: aqui não há Home Assistant
        self.viu("Você não é uma pessoa da casa no Home Assistant.")
        self.pg.wait_for_selector('#aprovar [data-a="aprovar-testar"]:not([disabled])')

    def test_quando_nao_da_para_testar(self):
        self.ligar()
        for gente, porque in (([dict(ANA, eu=False)], "Sua conta não está ligada a uma pessoa no Home Assistant (Configurações › Pessoas)."), ([dict(ANA, celular=False)], "Nenhum celular ligado a você no Home Assistant.")):
            self.casa({"pessoas": gente})
            self.na_aba()
            self.pg.wait_for_selector("#aprovar .quem-p")
            self.assertEqual((self.pg.is_disabled('#aprovar [data-a="aprovar-testar"]'), self.pg.inner_text("#aprovar .op-porque")), (True, porque))
        self.casa({"erro": "Não consegui ver as pessoas da casa."})
        self.na_aba()
        self.ve("#aprovar-quem", "Não consegui ver as pessoas da casa.")
        self.assertEqual((self.pg.locator("#aprovar .quem").count(), self.pg.is_disabled('#aprovar [data-a="aprovar-testar"]')), (0, True))

    def test_com_a_ia_do_app_desligada(self):
        """O conector é das IAs de fora: vale também sem a IA do CorrerIA, e as pessoas da casa aparecem."""
        self.ligar(ia_on=False)
        self.abrir(espera=".cab-bts, #lado")
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#aprovar .quem-p")
        self.assertEqual(self.pg.locator("#rondas").count(), 0)

    def test_na_busca_e_no_abrir_tudo(self):
        self.ligar()
        self.na_aba()
        self.pg.click('[data-todas]')  # o Fechar tudo de Configurações
        self.pg.wait_for_function("() => !document.querySelector('#aprovar .sw') || !document.querySelector('#aprovar .sw').getClientRects().length")
        self.pg.click('[data-todas]')
        self.pg.wait_for_function("() => document.querySelector('#aprovar .sw').getClientRects().length > 0")
        self.pg.fill("#busca-config", "aprovar no celular")
        self.pg.wait_for_function("() => [...document.querySelectorAll('.cfg-grade > .card')].filter(c => c.getClientRects().length).map(c => c.id).join() === 'aprovar'")

    def test_as_medidas(self):
        """390, 320 e 1280 px: os botões com o tamanho dos outros, nada passa da tela, e a letra com contraste nos dois temas."""
        self.ligar(aprovar_para=["person.ana", "person.beto"])
        for larg in (390, 320, 1280):
            self.na_aba(largura=larg)
            # o semcorte.js: no celular, a terceira pessoa fica sozinha na linha dela; no computador, as três cabem numa linha só
            self.pg.wait_for_selector("#aprovar .quem.sc-linha" if larg == 1280 else "#aprovar .quem-p.sc-so")
            m = self.pg.evaluate("""() => { const r = s => [...document.querySelectorAll('#aprovar ' + s)].map(e => e.getBoundingClientRect()), q = r('.quem-p'), box = r('.sub-box')[0], t = r('.op-testar')[0], g = r('.quem')[0];
                return { menor: Math.min(...q.map(x => x.height)), maior: Math.max(...q.map(x => x.height)), larguras: q.map(x => Math.round(x.width / g.width * 6)), testar: Math.round(t.width - g.width), vao: Math.round(t.top - Math.max(...r('.campo').map(x => x.bottom))),
                    dentro: q.every(x => x.left >= box.left && x.right <= box.right), passa: document.documentElement.scrollWidth > innerWidth }; }""")
            self.assertGreaterEqual(m["menor"], 50, larg)
            self.assertLess(m["maior"], 60, "nenhum nome quebra")
            self.assertGreaterEqual(m["vao"], 12, larg)
            self.assertEqual((m["larguras"], m["testar"], m["dentro"], m["passa"]), ([6, 2, 2, 2] if larg == 1280 else [6, 3, 3, 6], 0, True, False), (larg, "Quem conectou a IA na largura toda, em cima das pessoas"))
        self.contraste("#aprovar .quem-p b", "#aprovar .quem-p span", "#aprovar .dica", "#aprovar .linha-sw span", "#aprovar .op-testar")

    def test_a_regua(self):
        """A régua da família com a chave ligada e nomes compridos."""
        self.casa({"pessoas": [ANA, BETO, dict(DAVI, nome="Maria Aparecida")]})
        self.ligar(aprovar_para=["person.ana", "person.beto", "person.davi"])

        def tela(pg):
            pg.evaluate("() => { const C = window.CORRERIA_TESTE; C.S.tela = 'opcoes'; C.S.aba = 'opcoes'; C.render(); scrollTo(0, 0); }")
            pg.wait_for_selector("#aprovar .quem-p")
        erros = Regua(self.url, [("Opções com o Aprovar no celular", tela)], pronto="#app .cab-bts, #lado", fora=["Ana", "Beto", "Maria Aparecida"], erro=False).medir()
        self.assertEqual(erros, [], "\n" + "\n".join(erros))


if __name__ == "__main__":
    unittest.main()
