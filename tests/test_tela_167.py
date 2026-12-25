"""A tela da 1.167.0, com o servidor de verdade: a Ronda do Filtros em botões, os Gráficos com tudo escondido, o arrastar da
Ordem dos cartões, o app que parou (CO-R46), o modelo novo de IA (CO-R47), o mais novo (CO-R48) e o melhor custo-benefício
(CO-R49). Pessoas, modelos e números inventados."""
import json
import os
import unittest
from unittest import mock

from tests import test_central as TC
from tests import test_rondas as R
from tests import test_tela_estados as TE
from tests import test_tela_166 as T166
from tests.test_modelos_novos import FLASH_4, SONNET_57, no_dia
from tests.test_tela_estados import S, T
import provedores as P


class Base(TE.Base):
    """O caminho até cada tela, o do tests/test_tela_166.py."""
    arrastar, ir, com_relatorio = T.Tela.arrastar, T166.Tela166.ir, T166.Tela166.com_relatorio
    casa, ligar = R.Base.casa, R.Base.ligar


class Achados(Base):
    # ------------------------------------------------------------------------------------------------ Relatório › Filtros › Ronda
    def com_rondas(self, n):
        """O relatório com n rondas para escolher, uma com um nome comprido criada pela casa."""
        self.com_relatorio()
        ops = ([{"id": k, "nome": r["nome"]} for k, r in S.rondas.RONDAS.items() if not r.get("minha")][:n - 1] + [{"id": "minha-1", "nome": "Garagem, quintal e churrasqueira"}])[:n]
        orig = S.relatorio_rondas_dados
        p = mock.patch.object(S, "relatorio_rondas_dados", lambda *a, **k: {**orig(*a, **k), "opcoes": ops})
        p.start()
        self.addCleanup(p.stop)
        return ops

    def filtros(self, largura, altura=844):
        self.abrir(largura=largura, altura=altura)
        self.pg.evaluate("localStorage.setItem('correria.relFiltrosFechado', '0')")
        self.ir("relatorio")
        self.pg.wait_for_selector("#rel-resumo")

    CHIPS = """() => [...document.querySelectorAll('#rel-ronda .chip')].map(b => { const r = b.getBoundingClientRect(), g = document.createRange(); g.selectNodeContents(b.querySelector('span'));
        const t = g.getBoundingClientRect(); return { nome: b.textContent, x: Math.round(r.left), d: Math.round(r.right), y: Math.round(r.top), h: Math.round(r.height), dentro: t.left >= r.left + 4 && t.right <= r.right - 4 && t.bottom <= r.bottom, ic: !!b.querySelector('svg').getClientRects().length, letra: getComputedStyle(b).fontSize }; })"""

    def test_a_ronda_em_botoes_todas_a_vista(self):
        ops = self.com_rondas(15)
        for larg in (390, 320, 1280):
            with self.subTest(largura=larg):
                self.filtros(larg)
                self.assertEqual(self.pg.locator(".rel-tools select").count(), 0, "nenhuma caixa fechada")
                cx, per = self.pg.evaluate(self.CHIPS), self.pg.evaluate("() => { const g = document.querySelector('#rel-periodo').getBoundingClientRect(), b = document.querySelector('#rel-periodo .chip').getBoundingClientRect(); return [g.left, g.right, b.width].map(Math.round); }")
                self.assertEqual([c["nome"] for c in cx], ["Todas"] + [o["nome"] for o in ops], "Todas na frente e a ordem de antes")
                self.assertTrue(all(c["dentro"] and c["ic"] and c["letra"] == "14px" for c in cx), "o nome inteiro, com o ícone e a letra de sempre")
                self.assertGreaterEqual(min(c["h"] for c in cx), 50)
                linhas = {}
                for c in cx:
                    linhas.setdefault(c["y"], []).append(c)
                self.assertEqual({len(v) for v in linhas.values()}, {4} if larg == 1280 else {2}, "a grade do Período")
                self.assertEqual({(v[0]["x"], v[-1]["d"]) for v in linhas.values()}, {(per[0], per[1])}, "cada linha enche a largura")
                self.assertEqual(cx[0]["d"] - cx[0]["x"], per[2], "o tamanho dos botões do Período")
                self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_as_que_sobram_enchem_a_linha(self):
        for n, no_fim in ((5, 2), (6, 3), (8, 1)):
            with self.subTest(rondas=n):
                with mock.patch.object(S, "relatorio_rondas_dados", S.relatorio_rondas_dados):
                    self.com_rondas(n)
                    self.filtros(1000, 800)
                    cx = self.pg.evaluate(self.CHIPS)
                    fim = [c for c in cx if c["y"] == cx[-1]["y"]]
                    self.assertEqual((len(fim), fim[0]["x"], fim[-1]["d"]), (no_fim, cx[0]["x"], cx[3]["d"]))
                self.doCleanups()
                self.setUp()

    def test_escolher_a_ronda(self):
        self.com_rondas(4)
        self.filtros(390)
        marcada = lambda: self.pg.locator("#rel-ronda [aria-checked=true]").inner_text().strip()
        self.assertEqual((marcada(), self.pg.get_attribute("#rel-ronda", "role")), ("Todas", "radiogroup"))
        self.pg.click('#rel-ronda [data-v="casa"]')
        self.pg.wait_for_function("() => document.querySelector('.rel-meta').textContent.startsWith('Ronda da casa · ')")
        self.assertEqual(marcada(), "Ronda da casa")
        self.assertIn("ronda=casa", self.pg.get_attribute(".rel-tools a.btn.pri", "href"), "o PDF também")
        # a mesma de novo não pede nada
        pedidos = []
        self.pg.on("request", lambda r: pedidos.append(r.url) if "/api/relatorio?" in r.url else None)
        self.pg.click('#rel-ronda [data-v="casa"]')
        self.pg.wait_for_timeout(200)
        self.assertEqual(pedidos, [])
        # pelo teclado, as setas andam nas escolhas
        self.pg.focus('#rel-ronda [data-v="casa"]')
        self.pg.keyboard.press("ArrowLeft")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_function("() => document.querySelector('#rel-ronda [aria-checked=true]').dataset.v === ''")
        # fechado, o Filtros diz a ronda escolhida
        self.pg.click('#rel-ronda [data-v="compras"]')
        self.pg.click("#rel-filtros")
        self.assertEqual(self.texto("#rel-filtros .agrupar-val"), "· Últimos 30 dias, Ronda de compras")
        self.contraste("#rel-filtros .agrupar-val")

    def test_com_uma_ronda_so_nao_ha_o_que_escolher(self):
        self.com_rondas(1)
        self.filtros(390)
        self.assertEqual((self.pg.locator("#rel-ronda").count(), self.pg.locator("#rel-periodo").count()), (0, 1))

    # ------------------------------------------------------------------------------------------------ Gráficos com tudo escondido
    def test_graficos_com_tudo_escondido(self):
        self.com_relatorio()
        S.salvar_config({"graficos_ocultos": ["hoje", "cotas", "uso_ia", "casa:saude_da_casa", "casa:acaba_14_dias"], "quadros_on": False})
        self.abrir()
        self.ir("agora")
        self.pg.wait_for_selector("#ag-nada")
        self.assertEqual(self.texto("#ag-nada"), "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.")
        self.assertEqual((self.pg.locator(".ag-vazio").count(), self.pg.locator(".ordem-fim").count()), (0, 1))
        self.pg.click(".ordem-fim")
        self.pg.click(".janela .gr-linha[data-cartao='casa:saude_da_casa'] .sw")
        self.pg.wait_for_selector("#cg-saude_da_casa")
        self.assertEqual(self.pg.locator("#ag-nada").count(), 0)

    # ------------------------------------------------------------------------------------------------ Ordem dos cartões: arrastar
    LINHAS = "[...document.querySelectorAll('.janela .gr-linha')].map(l => l.dataset.cartao)"

    def ordem(self, largura=390, altura=844):
        self.com_relatorio()
        self.abrir(largura=largura, altura=altura)
        self.ir("relatorio")
        self.pg.wait_for_selector("#cg-saude_da_casa")
        self.pg.click(".ordem-fim")
        self.pg.wait_for_selector(".janela .gr-ordem")
        self.pg.wait_for_timeout(300)  # a janela sobe

    def pegar(self, cartao):
        a = self.pg.locator(f".janela .gr-linha[data-cartao='{cartao}'] .grip").bounding_box()
        x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
        self.pg.mouse.move(x, y)
        self.pg.mouse.down()
        return x, y

    def test_a_ultima_linha_vai_ao_alto_num_gesto_so(self):
        """Com a lista maior do que a janela: perto da borda ela rola sozinha, sem crescer com a linha levada."""
        self.ordem(altura=420)
        rola = lambda: self.pg.evaluate("(() => { const j = document.querySelector('.janela'); return [j.scrollTop, j.scrollHeight - j.clientHeight].map(Math.round); })()")
        self.pg.evaluate("(() => { const j = document.querySelector('.janela'); j.scrollTop = j.scrollHeight; })()")
        no_fim, maximo = rola()
        self.assertGreater(maximo, 100, "a lista não cabe na janela")
        self.assertEqual(no_fim, maximo)
        x, y = self.pegar("historico")
        self.pg.wait_for_timeout(300)
        self.assertEqual(rola(), [maximo, maximo], "pegar a linha que já está na borda não rola nada")
        self.pg.mouse.move(x, y + 60, steps=3)
        self.pg.wait_for_timeout(200)
        self.assertEqual(rola()[0], maximo, "a linha que passa do fim não faz a janela crescer")
        alto = self.pg.locator(".janela").bounding_box()["y"]
        self.pg.mouse.move(x, alto + 8, steps=6)
        self.pg.wait_for_function("() => document.querySelector('.janela').scrollTop === 0")
        self.pg.mouse.up()
        self.pg.wait_for_function(f"() => {self.LINHAS}[0] === 'historico'")
        self.assertEqual(S.ler_config()["relatorio_ordem"][0], "historico")

    def test_os_vizinhos_abrem_o_espaco_da_linha_levada(self):
        """A linha de um nome só (menor) por cima das de duas linhas, e o contrário: nada encosta em nada."""
        self.ordem()
        alturas = self.pg.evaluate("Object.fromEntries([...document.querySelectorAll('.janela .gr-linha')].map(l => [l.dataset.cartao, l.getBoundingClientRect().height]))")
        self.assertNotEqual(alturas["resumo"], alturas["atrasadas"], "a das duas linhas é mais alta")
        for leva, sobre in (("resumo", ("atrasadas", "rondas")), ("rondas", ("resumo", "atrasadas"))):
            antes = {c: self.pg.evaluate("c => document.querySelector(`.janela .gr-linha[data-cartao='${c}']`).getBoundingClientRect().top", c) for c in sobre}
            x, y = self.pegar(leva)
            alvo = self.pg.locator(f".janela .gr-linha[data-cartao='{sobre[1] if leva == 'resumo' else sobre[0]}']").bounding_box()
            self.pg.mouse.move(x, alvo["y"] + (alvo["height"] - 3 if leva == "resumo" else 3), steps=8)
            self.pg.wait_for_timeout(260)  # o .abrindo
            foi = {c: self.pg.evaluate("c => document.querySelector(`.janela .gr-linha[data-cartao='${c}']`).getBoundingClientRect().top", c) - antes[c] for c in sobre}
            for c, d in foi.items():
                self.assertAlmostEqual(abs(d), alturas[leva], delta=1, msg=f"{leva} por cima de {c}")
            self.pg.mouse.move(x, y, steps=4)
            self.pg.mouse.up()
            self.pg.wait_for_timeout(260)  # cada uma volta ao lugar dela
        self.assertEqual(S.ler_config()["relatorio_ordem"], [], "de volta ao lugar: nada muda")

    def test_o_cartao_que_nao_aparece_guarda_o_lugar(self):
        """Os gráficos da casa que não vieram desta vez continuam onde estavam quando outro é arrastado."""
        self.com_relatorio()
        S.salvar_config({"relatorio_ordem": ["resumo", "casa:saude_da_casa", "rondas", "comodos", "casa:acaba_14_dias", "pessoas", "atrasadas", "historico"]})
        with mock.patch.object(S, "casa_graficos", return_value={"graficos": [], "em": ""}):
            self.abrir()
            self.ir("relatorio")
            self.pg.wait_for_selector("#rel-pessoas")
            self.pg.click(".ordem-fim")
            self.pg.wait_for_selector(".janela .gr-ordem")
            self.assertEqual(self.pg.evaluate(self.LINHAS), ["resumo", "rondas", "comodos", "pessoas", "atrasadas", "historico"])
            self.arrastar(".janela .gr-linha[data-cartao='pessoas'] .grip", ".janela .gr-linha[data-cartao='resumo']")
            self.pg.wait_for_function(f"() => {self.LINHAS}[0] === 'pessoas'")
            self.assertEqual(S.ler_config()["relatorio_ordem"], ["pessoas", "resumo", "casa:saude_da_casa", "rondas", "comodos", "casa:acaba_14_dias", "atrasadas", "historico"])
            # e a primeira para o fim: os dois ausentes ficam no lugar deles, não vão atrás dela
            self.arrastar(".janela .gr-linha[data-cartao='comodos'] .grip", ".janela .gr-linha[data-cartao='historico']", acima=False)
            self.pg.wait_for_function(f"() => {self.LINHAS}.at(-1) === 'comodos'")
            self.assertEqual(S.ler_config()["relatorio_ordem"], ["pessoas", "resumo", "casa:saude_da_casa", "rondas", "casa:acaba_14_dias", "atrasadas", "historico", "comodos"])


class ComIAs(Base):
    """As chaves do Google e da Anthropic de mentira, com a lista de modelos já lida (dezembro de 2026)."""

    def com_ias(self, gemini="gemini-3.8-flash", claude="claude-sonnet-5-6", **mais):
        self.f = TC.Falsos()
        self.addCleanup(self.f.fechar)
        dia = no_dia(2026, 12, 25)
        dia.start()
        self.addCleanup(dia.stop)
        for k, v in (("GEMINI_API", self.f.google.url), ("CLAUDE_API", self.f.claude.url), ("dormir", lambda s: None)):
            p = mock.patch.object(P, k, v)
            p.start()
            self.addCleanup(p.stop)
        S.gravar_config(dict(S.ler_config(), gemini_chave=TC.GEMINI, claude_chave=TC.CLAUDE, gemini_modelo=gemini, claude_modelo=claude, **mais))
        S.conferir_modelos(ao_ligar=True)
        self.publicar_app()

    def saiu(self, *mais):
        for m in mais:
            (self.f.modelos_claude if m.get("type") == "model" else self.f.modelos_google).insert(0, m)
        S.conferir_modelos(ao_ligar=True)

    def lista(self, prov):
        """Abre a lista de modelos com um toque no campo (o selectsheet.js recebe o toque por cima do <select>)."""
        campo = self.pg.locator(f"#f-ch-{prov}-modelo")
        campo.evaluate("s => s.scrollIntoView({ block: 'center' })")
        b = campo.bounding_box()
        self.pg.mouse.click(b["x"] + 60, b["y"] + b["height"] / 2)
        self.pg.wait_for_selector(f'.ss-wrap.in .ss-sheet[aria-label="Modelo do {prov.capitalize()}"]')

    def fechar_lista(self):
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector(".ss-wrap", state="detached")

    OPCOES = """() => [...document.querySelectorAll('.ss-wrap .ss-opt')].map(o => {
        const r = o.getBoundingClientRect(), s = o.querySelector('.ss-selo'), f = o.querySelector('.ss-frase'), v = o.querySelector('svg').getBoundingClientRect();
        const cabe = x => { const b = x.getBoundingClientRect(); return b.left >= r.left && b.right <= v.left && b.top >= r.top && b.bottom <= r.bottom; };
        return { nome: o.querySelector('span').firstChild.textContent.trim(), frase: f ? f.textContent : '', selo: s ? s.textContent : '', cabe: [s, f].filter(Boolean).every(cabe),
                 linhas: s ? Math.round(s.getBoundingClientRect().height / 21) : 0, on: o.getAttribute('aria-selected') === 'true' }; })"""

    def nomes(self):
        return [o["nome"] for o in self.pg.evaluate(self.OPCOES)]


class ListaDeModelos(ComIAs):
    """O mais novo no alto (CO-R48) e a etiqueta Melhor custo-benefício (CO-R49)."""
    CLAUDE = ["O mais novo", "Fable 5.2 · o mais capaz", "Opus 5.6", "Sonnet 5.6", "Haiku 5.5 · o mais barato"]
    GEMINI = ["O mais novo", "Helium", "4 Neon", "4 Carbon · o mais capaz", "3.8 Flash", "3.5 Flash-Lite · o mais barato"]

    def test_a_frase_e_a_etiqueta_cabem_em_toda_largura(self):
        self.com_ias()
        for larg, alt in ((320, 700), (390, 844), (1280, 800)):
            with self.subTest(largura=larg):
                self.abrir(largura=larg, altura=alt)
                self.ir("opcoes", "apps")
                for prov, nomes, indicado in (("claude", self.CLAUDE, "Sonnet 5.6"), ("gemini", self.GEMINI, "3.8 Flash")):
                    self.lista(prov)
                    o = self.pg.evaluate(self.OPCOES)
                    self.assertEqual([x["nome"] for x in o], nomes)
                    self.assertEqual([x["frase"] for x in o if x["frase"]], ["Troca sozinho quando sai um novo do mesmo tipo."])
                    self.assertTrue(o[0]["frase"])
                    self.assertEqual([(x["nome"], x["selo"], x["linhas"], x["on"]) for x in o if x["selo"]], [(indicado, "Melhor custo-benefício", 1, True)])
                    self.assertTrue(all(x["cabe"] for x in o), "dentro da linha, sem encostar no ✓")
                    self.contraste(".ss-selo", ".ss-frase", ".ss-opt span")
                    self.fechar_lista()
                self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # fora da linha escolhida, a etiqueta e a frase também se leem
        S.gravar_config(dict(S.ler_config(), claude_novo=True))
        self.recarregar()
        self.ir("opcoes", "apps")
        self.lista("claude")
        self.assertEqual([x["nome"] for x in self.pg.evaluate(self.OPCOES) if x["on"]], ["O mais novo"])
        self.contraste(".ss-selo", ".ss-frase")

    def test_a_etiqueta_do_gemini_muda_de_dono_em_2027(self):
        self.com_ias()
        self.abrir()
        self.opcoes()
        with no_dia(2027, 1, 1):
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
            self.lista("gemini")
            self.assertEqual([x["nome"] for x in self.pg.evaluate(self.OPCOES) if x["selo"]], ["Helium"])

    def test_escolher_o_mais_novo_e_voltar(self):
        self.com_ias(claude="claude-opus-5-5")
        self.abrir()
        self.opcoes()
        campo, dica = "#f-ch-claude-modelo", "#ch-claude .campo:has(select) .dica"
        fechado = lambda: self.pg.eval_on_selector(campo, "s => s.selectedOptions[0].textContent")
        self.assertEqual((fechado(), self.pg.locator(dica).count()), ("Opus 5.5", 0))
        self.lista("claude")
        self.pg.click(".ss-opt >> nth=0")
        self.viu("Modelo: Claude Opus 5.6, o mais novo")
        self.pg.wait_for_selector(".ss-wrap", state="detached")
        self.pg.wait_for_selector(campo + ":enabled")
        self.assertEqual((fechado(), self.texto(dica)), ("Opus 5.6 · o mais novo", "Troca sozinho quando sai um novo do mesmo tipo."))
        self.assertEqual((S.ler_config()["claude_modelo"], S.ler_config()["claude_novo"]), ("claude-opus-5-6", True))
        self.assertEqual(self.pg.evaluate("s => { const g = document.querySelector(s).getBoundingClientRect(), c = document.querySelector('#f-ch-claude-modelo').getBoundingClientRect(); return Math.round(g.top - c.bottom); }", dica), 8, "a dica a 8 px do campo")
        self.contraste(dica)
        self.lista("claude")
        self.pg.click(".ss-opt >> text=Sonnet 5.6")
        self.viu("Modelo: Claude Sonnet 5.6")
        self.pg.wait_for_selector(campo + ":enabled")
        self.assertEqual((fechado(), self.pg.locator(dica).count(), S.ler_config()["claude_novo"]), ("Sonnet 5.6", 0, False))

    def test_o_mais_novo_que_nao_responde(self):
        self.com_ias(claude="claude-opus-5-5")
        self.f.claude.rotas["/v1/messages"] = (404, {"error": {"type": "not_found_error"}})
        self.abrir()
        self.opcoes()
        self.lista("claude")
        self.pg.click(".ss-opt >> nth=0")
        self.viu("O Claude Opus 5.6 não funcionou com esta chave. Continua o Claude Opus 5.5.")
        self.pg.wait_for_selector("#f-ch-claude-modelo:enabled")
        self.assertEqual((self.pg.input_value("#f-ch-claude-modelo"), S.ler_config()["claude_novo"]), ("claude-opus-5-5", False))

    def test_a_escolha_vale_com_a_tela_recebendo_dados_por_baixo(self):
        """A leitura de cada poucos segundos refazia a tela com a caixa aberta, e a escolha ia para o campo que já tinha saído."""
        self.com_ias()
        self.abrir()
        self.opcoes()
        self.assertEqual(self.pg.input_value("#f-lim-gerar"), "200")
        self.lista("claude")
        S.salvar_config({"central_limites": {"gerar": 100}})
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_function("() => CORRERIA_TESTE.S.e.central.limites.gerar === 100")
        self.assertEqual(self.pg.input_value("#f-lim-gerar"), "200", "a tela espera a caixa fechar")
        self.pg.click(".ss-opt >> text=Haiku 5.5")
        self.viu("Modelo: Claude Haiku 5.5")
        self.assertEqual(S.ler_config()["claude_modelo"], "claude-haiku-5-5")
        self.pg.wait_for_function("() => document.querySelector('#f-lim-gerar').value === '100'")
        # sem escolher nada, a tela é refeita quando a caixa fecha
        self.lista("claude")
        S.salvar_config({"central_limites": {"gerar": 500}})
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_function("() => CORRERIA_TESTE.S.e.central.limites.gerar === 500")
        self.fechar_lista()
        self.pg.wait_for_function("() => document.querySelector('#f-lim-gerar').value === '500'")


class ModeloNovo(ComIAs):
    """CO-R47: a linha do que saiu, no alto da Conversa e dos Gráficos, até alguém abrir a lista."""
    LINHAS = "() => [...document.querySelectorAll('#app .aviso-topo.novo')].map(b => b.textContent.replace(/\\u00a0/g, ' '))"

    def test_a_linha_o_toque_e_o_sumico(self):
        self.com_ias()
        self.saiu(FLASH_4, SONNET_57)
        gem, cla = "Saiu o Gemini 4 Flash.", "Saiu o Claude Sonnet 5.7."
        for larg in (390, 1280):
            with self.subTest(largura=larg):
                self.abrir(largura=larg, altura=844)
                self.assertEqual(self.pg.evaluate(self.LINHAS), [gem, cla], "na Conversa, a tela em que o app abre")
                self.contraste(".aviso-topo.novo span")
                self.ir("agora")
                self.pg.wait_for_selector(".aviso-topo.novo")
                self.assertEqual(self.pg.evaluate(self.LINHAS), [gem, cla])
                self.assertEqual(self.pg.evaluate("() => document.querySelectorAll('.ag-grade .aviso-topo').length"), 0, "fora dos cartões: dentro deles nada se clica")
                self.assertFalse(self.pg.evaluate("() => [...document.querySelectorAll('.selo, .mk-n, .side-n, .lado-n')].some(x => x.getClientRects().length && /\\d/.test(x.textContent))"), "não entra em número nenhum")
        self.pg.click(".aviso-topo.novo >> nth=0")
        self.pg.wait_for_selector('.ss-wrap.in .ss-sheet[aria-label="Modelo do Gemini"]')
        self.assertIn("4 Flash", self.nomes(), "o que saiu está na lista")
        self.assertEqual(self.pg.locator('.abas [data-v="apps"].on').count(), 1)
        self.quando(lambda: "linhas" not in S.estado()["central"]["gemini"])
        self.fechar_lista()
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "f-ch-gemini-modelo")
        self.ir("agora")
        self.pg.wait_for_function("() => document.querySelectorAll('#app .aviso-topo.novo').length === 1")
        self.assertEqual(self.pg.evaluate(self.LINHAS), [cla], "a do Claude fica até abrir a lista dele")

    def test_a_linha_fica_onde_a_conversa_abre(self):
        """Sem mensagens, a Conversa abre no começo, com a linha e a saudação à vista. Com mensagens, que abrem no fim, a linha
        fica embaixo da última."""
        a_vista = """s => { const b = document.querySelector(s).getBoundingClientRect(), cab = document.querySelector('#app > .cab').getBoundingClientRect(),
            pe = document.querySelector('.ch-pe').getBoundingClientRect(); return b.height > 0 && b.top >= cab.bottom - 1 && b.bottom <= pe.top; }"""
        fim = "() => Math.round(document.body.scrollHeight - innerHeight - scrollY)"
        self.com_ias()
        self.saiu(FLASH_4)
        for larg, alt in ((320, 640), (390, 844), (1280, 800)):
            with self.subTest(largura=larg):
                S._gravar_tela("_", [])
                self.abrir(largura=larg, altura=alt, espera=".ch-vazio")
                self.assertTrue(self.pg.evaluate(a_vista, ".aviso-topo.novo"), "sem mensagens: a linha")
                self.assertTrue(self.pg.evaluate(a_vista, ".ch-vazio > p"), "e a saudação")
                if larg == 320:
                    self.assertGreater(self.pg.evaluate(fim), 40, "as perguntas prontas não cabem na tela")
                    self.pg.evaluate("() => { scrollTo(0, 60); CORRERIA_TESTE.render(); }")
                    self.assertEqual(self.pg.evaluate("() => scrollY"), 60, "a leitura de tempos em tempos não tira a pessoa do lugar")
                self.assertEqual(self.pg.get_attribute(".mwg-topo", "aria-label"), "Ir para o começo", "sem mensagens, a seta do fim cobria uma pergunta pronta")
                S._gravar_tela("_", [{"papel": p, "texto": f"{t} {i}", "em": S.agora_iso()} for i in range(12) for p, t in (("eu", "Quanto gastei?"), ("ia", "Você gastou R$ 10,00."))])
                self.recarregar()
                self.pg.wait_for_selector("#ch-lista > .aviso-topo.novo:last-child")
                self.assertLess(self.pg.evaluate(fim), 2, "com mensagens, a tela abre no fim")
                self.assertTrue(self.pg.evaluate(a_vista, ".aviso-topo.novo"), "e a linha fica embaixo da última")
                self.pg.wait_for_selector('.mwg-topo[aria-label="Ir para o fim"]', state="attached")
                self.pg.click('[data-a="ch-nova"]:visible')
                self.pg.wait_for_selector(".ch-vazio")
                self.assertEqual(self.pg.evaluate("() => scrollY"), 0, "a conversa nova começa no alto")

    def test_a_leitura_que_saiu_antes_nao_volta_atras(self):
        """A leitura de cada poucos segundos que saiu antes de uma mudança e chegou depois: a linha voltava, e a chave também."""
        self.com_ias()
        self.saiu(FLASH_4)
        self.abrir()
        segura = []

        def rota(route):
            if segura:
                return route.continue_()
            segura.append((route, route.fetch()))

        def com_a_leitura_no_caminho(mudar):
            """A leitura sai, a pessoa muda algo, e só então a resposta de antes chega."""
            segura.clear()
            self.pg.route("**/api/estado", rota)
            self.pg.evaluate("() => { CORRERIA_TESTE.carregar(); }")
            self.quando(lambda: segura)
            mudar()
            with self.pg.expect_response("**/api/estado"):
                segura[0][0].fulfill(response=segura[0][1])
            with self.pg.expect_response("**/api/estado"):  # e a tela lê de novo
                pass
            self.pg.unroute("**/api/estado")

        def ver():
            self.pg.click(".aviso-topo.novo")
            self.pg.wait_for_function("() => !CORRERIA_TESTE.S.e.central.gemini.linhas")
        com_a_leitura_no_caminho(ver)
        self.assertIsNone(self.pg.evaluate("() => CORRERIA_TESTE.S.e.central.gemini.linhas || null"))
        self.fechar_lista()
        self.pg.click('.abas [data-v="opcoes"]')

        def desligar():
            self.pg.click('#avisos [data-a="aviso-parado"]')
            self.pg.wait_for_selector('#avisos [data-a="aviso-parado"][aria-checked="false"]')
        with mock.patch.object(S, "vigiar_apps", lambda: None):
            com_a_leitura_no_caminho(desligar)
        self.assertEqual(self.pg.get_attribute('#avisos [data-a="aviso-parado"]', "aria-checked"), "false")

    def test_com_o_cartao_fechado_a_lista_abre(self):
        self.com_ias()
        self.saiu(SONNET_57)
        self.abrir()
        self.opcoes()
        self.pg.click("#ch-claude > .rot")
        self.pg.wait_for_selector('#ch-claude > .rot[aria-expanded="false"]')
        self.recarregar()
        self.pg.wait_for_selector(".aviso-topo.novo")
        self.pg.click(".aviso-topo.novo")
        self.pg.wait_for_selector('.ss-wrap.in .ss-sheet[aria-label="Modelo do Claude"]')
        self.pg.click(".ss-opt >> text=Sonnet 5.7")
        self.viu("Modelo: Claude Sonnet 5.7")

    def test_o_que_entrou_sozinho_com_o_preco(self):
        self.com_ias(claude_novo=True)
        with mock.patch.dict(P.PRECOS, {"claude-sonnet-5-7": (3.0, 15.0, 0, 0)}):
            self.saiu(SONNET_57)
            self.abrir(largura=320, altura=700)
            self.assertEqual(self.pg.evaluate(self.LINHAS), ["O Claude Sonnet 5.7 entrou no lugar do Sonnet 5.6. O preço mudou: entrada de US$ 2 para US$ 3 e saída de US$ 10 para US$ 15, por milhão de tokens."])
            self.assertEqual(self.valores_soltos(), [])
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_nada_na_tela_cheia_nem_sem_novidade(self):
        """O painel da parede não leva às Configurações: a linha fica para quem abre o app."""
        self.com_ias()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "CronologIA", "nome": "CronologIA", "versao": "1.95.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir(largura=1440, altura=900, antes=lambda pg: pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body="<p>painel</p>", content_type="text/html")))
        self.assertEqual(self.pg.locator(".aviso-topo.novo").count(), 0)
        self.saiu(FLASH_4)
        self.recarregar()
        self.pg.wait_for_selector(".aviso-topo.novo")
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.recolhida .trilho")
        self.pg.click('[data-a="conversa-abrir"]')
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.assertEqual(self.pg.locator(".aviso-topo.novo").count(), 0)

    def test_o_toque_no_aviso_do_celular_abre_a_lista(self):
        """O endereço do aviso (/app/<slug>/modelos/claude) chega pelo painel do Home Assistant."""
        self.com_ias()
        self.abrir(espera=None, antes=lambda pg: pg.route("**/casa-falsa.html", lambda r: r.fulfill(body=TE.QuadroDoHomeAssistant.CASA, content_type="text/html")))
        for caminho, nome in (("/modelos/claude", "Claude"), ("/modelos/gemini", "Gemini"), ("/modelos", "Gemini")):
            with self.subTest(caminho=caminho):
                self.pg.goto(self.url + "casa-falsa.html")
                fr = self.pg.frame_locator("#app")
                fr.locator("#ch-txt").wait_for()
                self.pg.evaluate("p => document.querySelector('#app').contentWindow.postMessage({type: 'home-assistant/properties', route: {path: p}}, '*')", caminho)
                fr.locator(f'.ss-wrap.in .ss-sheet[aria-label="Modelo do {nome}"]').wait_for()

    def test_sem_as_chaves_o_caminho_nao_quebra(self):
        self.publicar_app()
        self.abrir()
        self.pg.evaluate("() => { const b = document.createElement('button'); b.dataset.a = 'ir-modelos'; document.body.append(b); b.click(); }")
        self.pg.wait_for_selector('.abas [data-v="apps"].on')
        self.assertEqual(self.pg.locator(".ss-wrap").count(), 0)


class Avisos(ComIAs):
    """Configurações › Opções › Avisos: o App parado (CO-R46) e o Modelo novo de IA (CO-R47)."""
    GENTE = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": True, "eu": False}]}

    def gente(self):
        self.testes = []
        for nome, v in (("pessoas_do_aviso", lambda u: self.GENTE), ("testar_aviso_modelo", lambda u: self.testes.append(u) or {"ok": True, "celulares": 1}), ("vigiar_apps", lambda: None)):
            p = mock.patch.object(S, nome, v)
            p.start()
            self.addCleanup(p.stop)

    def test_as_duas_chaves(self):
        self.gente()
        self.com_ias()
        self.abrir()
        self.opcoes("opcoes")
        self.pg.wait_for_function("() => CORRERIA_TESTE.S.avisoPessoas")
        self.assertEqual(self.pg.locator("#avisos .sw").evaluate_all("s => s.map(x => [x.getAttribute('aria-label'), x.getAttribute('aria-checked')])"),
                         [["Aviso de app parado", "true"], ["Aviso de modelo novo de IA", "false"]], "o que avisa defeito começa ligado; o do celular, desligado")
        self.ve("#avisos", "Depois de 30 minutos sem resposta de um app, avisa no sino do Home Assistant.", "Quando sai um modelo do Claude ou do Gemini, avisa no celular quem você escolher.")
        self.assertEqual(self.pg.locator("#modelo-aviso").count(), 0)
        self.pg.click('#avisos [data-a="aviso-parado"]')
        self.viu("Aviso de app parado desligado")
        self.assertFalse(S.ler_config()["avisa_parado"])
        self.pg.click('#avisos [data-a="aviso-parado"][aria-checked="false"]')
        self.viu("Aviso de app parado ligado")
        # o do celular: ligar começa com quem está na tela; o Quem recebe e o Testar são os de sempre
        self.pg.click('#avisos [data-a="aviso-modelo"]')
        self.viu("Aviso de modelo novo ligado")
        self.pg.wait_for_selector("#modelo-aviso .quem-p.on")
        self.assertEqual((S.ler_config()["modelo_aviso"], S.ler_config()["modelo_para"]), (True, ["person.ana"]))
        self.assertEqual(self.pg.locator("#modelo-aviso .quem-p b").all_inner_texts(), ["Ana", "Beto"])
        self.pg.click('#modelo-aviso .quem-p >> text=Beto')
        self.pg.wait_for_function("() => document.querySelectorAll('#modelo-aviso .quem-p.on').length === 2")
        self.pg.click('#modelo-aviso .quem-p >> text=Ana')
        self.pg.wait_for_function("() => document.querySelectorAll('#modelo-aviso .quem-p.on').length === 1")
        self.assertEqual(S.ler_config()["modelo_para"], ["person.beto"])
        self.pg.click('#modelo-aviso [data-a="modelo-testar"]')
        self.viu("Aviso enviado para o seu celular.")
        self.assertEqual(len(self.testes), 1)
        self.contraste("#avisos .linha-sw span", "#avisos .linha-sw b")
        self.pg.click('#avisos [data-a="aviso-modelo"]')
        self.viu("Aviso de modelo novo desligado")
        self.pg.click('#avisos [data-a="aviso-modelo"][aria-checked="false"]')
        self.pg.wait_for_selector("#modelo-aviso .quem-p.on")
        self.assertEqual(S.ler_config()["modelo_para"], ["person.beto"], "ligado de novo, com quem já estava escolhido")

    def test_cada_chave_so_com_o_que_ela_olha(self):
        self.gente()
        self.abrir()
        self.opcoes("opcoes")
        self.assertEqual(self.pg.locator("#avisos").count(), 0, "sem app ligado e sem chave de IA")
        self.publicar_app()
        self.recarregar()
        self.opcoes("opcoes")
        self.assertEqual(self.pg.locator("#avisos .linha-sw b").all_inner_texts(), ["App parado"])
        T.apagar_pasta(S.SHARE_DIR)
        self.com_ias()
        S.gravar_config(dict(S.ler_config(), gemini_chave=""))
        T.apagar_pasta(S.SHARE_DIR)
        self.recarregar()
        self.opcoes("opcoes")
        self.assertEqual(self.pg.locator("#avisos .linha-sw b").all_inner_texts(), ["Modelo novo de IA"])
        self.ve("#avisos", "Quando sai um modelo do Claude, avisa no celular quem você escolher.")

    def test_o_erro_do_testar(self):
        self.gente()
        self.com_ias(modelo_aviso=True, modelo_para=["person.ana"])
        self.abrir()
        self.falhar("**/api/modelo/testar", "O Home Assistant não aceitou o aviso.", status=400)
        self.opcoes("opcoes")
        self.pg.click('#modelo-aviso [data-a="modelo-testar"]')
        self.viu("O Home Assistant não aceitou o aviso.")


if __name__ == "__main__":
    unittest.main()
