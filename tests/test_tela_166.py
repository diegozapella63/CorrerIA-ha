"""A tela da 1.166.0, com o servidor de verdade: o Só ver no pedido e nos Conectados (CO-R41), o Desconectar todas (CO-R42), o
Criar backup sozinho (CO-R43), a ronda que continua depois de o app reiniciar (CO-R45), a Ordem dos cartões do Relatório e as
Novidades da versão. Pessoas, IAs e números inventados."""
import os
import unittest
import urllib.parse
from datetime import datetime, timedelta
from unittest import mock

from tests import test_rondas as R
from tests.test_oauth import pkce
from tests.test_tela_estados import Base, S, T

CASA = [{"id": "saude_da_casa", "titulo": "Saúde da casa", "sinal": "ruim", "frase": "Uma coisa pede atenção.", "nota": 90, "apps": [{"nome": "GerencIA", "total": 5, "ruins": 1}],
         "linhas": [{"titulo": "Contas atrasadas", "nome": "GerencIA", "valor": "1"}]},
        {"id": "acaba_14_dias", "titulo": "O que acaba em 14 dias", "sinal": "neutro", "frase": "Uma coisa acaba.", "linhas": [{"titulo": "Arroz", "nome": "EconomIA", "valor": "em 2 dias"}]}]


class Tela166(Base):
    pedido = T.Tela.pedido
    arrastar = T.Tela.arrastar
    ligar = R.Base.ligar
    casa = R.Base.casa

    def ir(self, tela, aba=None):
        """A uma tela do Mais (no computador, pelo lado quando ela está lá) e, nas Configurações, à aba."""
        lado = self.pg.locator(f'#lado [data-a="lado-ir"][data-v="{tela}"]')
        if lado.count() and lado.is_visible():
            lado.click()
        else:
            self.pg.locator('#lado [data-a="lado-ir"][data-v="mais"], .cab-bts [data-a="mais"]').locator("visible=true").first.click()
            self.pg.locator(f'.mais-menu [data-a="{tela}"], .mais-menu [data-a="tela-{tela}"]').click()
        if aba:
            self.pg.click(f'.abas [data-v="{aba}"]')
            self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')

    def conectar(self, nome="Claude", pessoa="Ana", so_ver=False):
        cli = S.AUT.registrar({"client_name": nome, "redirect_uris": ["https://ia-exemplo.com/volta"], "token_endpoint_auth_method": "none"})
        v, d = pkce()
        p = S.AUT.pedir({"response_type": ["code"], "client_id": [cli["client_id"]], "code_challenge": [d], "code_challenge_method": ["S256"]}, "https://x")
        S.AUT.decidir(p["id"], True, {"id": "person." + pessoa.lower(), "nome": pessoa}, so_ver=so_ver)
        self.trocar_codigo(cli, v, p)

    def trocar_codigo(self, cli, v, p):
        code = urllib.parse.parse_qs(urllib.parse.urlparse(S.AUT.situacao(p["id"])["ir"]).query)["code"][0]
        return S.AUT.trocar({"grant_type": "authorization_code", "code": code, "client_id": cli["client_id"], "code_verifier": v})

    def marcada(self, onde):
        return self.pg.locator(f"{onde} [role=radio][aria-checked=true]").inner_text().strip()

    # ------------------------------------------------------------------------------------------------ CO-R41
    def test_a_escolha_no_pedido(self):
        S.salvar_config({"mcp": True})
        for larg in (390, 1280):
            cli, v, p = self.pedido()
            self.abrir(largura=larg)
            self.ir("opcoes", "mcp")
            self.pg.wait_for_selector(".pedido")
            grupo = '.pedido [role=radiogroup][aria-label="O que Claude pode fazer"]'
            self.assertEqual([t.strip() for t in self.pg.locator(grupo + " [role=radio]").all_inner_texts()], ["Ver e mudar", "Só ver"])
            self.assertEqual(self.marcada(".pedido"), "Ver e mudar", "como sempre foi, para quem já usa")
            diz = self.pg.evaluate("g => [...document.querySelectorAll(g + ' [role=radio]')].map(b => document.getElementById(b.getAttribute('aria-describedby')).textContent)", grupo)
            self.assertEqual(diz, ["Lê os apps e faz o que você pedir.", "Só lê os apps. Não muda nada."])
            # os dois botões de escolha na mesma linha e do mesmo tamanho, alinhados com o Recusar e o Aprovar; cada frase embaixo do dela
            cx = self.pg.evaluate("""() => { const c = s => [...document.querySelectorAll('.pedido ' + s)].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom].map(Math.round); });
                return { chips: c('[role=radio]'), diz: c('.mcp-pode .dica'), fim: c('.btns .btn') }; }""")
            (a, b), (da, db), (fa, fb) = cx["chips"], cx["diz"], cx["fim"]
            self.assertEqual((a[2], a[3] - a[2], b[3] - b[2]), (b[2], 50, 50), cx)
            for de, ate in ((a, fa), (b, fb), (a, da), (b, db)):
                self.assertLessEqual(abs(de[0] - ate[0]), 1, cx)
            self.assertGreaterEqual(min(da[2] - a[3], db[2] - b[3], fa[2] - max(da[3], db[3])), 6, "nada encostado")
            self.pg.click('.pedido [data-pode="ver"]')
            self.assertEqual(self.marcada(".pedido"), "Só ver")
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")  # a tela se atualiza sozinha: a escolha fica
            self.carregou("api/estado")
            self.assertEqual(self.marcada(".pedido"), "Só ver")
            self.contraste(".pedido .mcp-pode .dica", ".pedido .chip.on")
            self.pg.click('[data-a="mcp-aprovar"]')
            self.aviso("Aprovado: volte para a IA")
            self.assertTrue(S.AUT.conexao(self.trocar_codigo(cli, v, p)["access_token"])["so_ver"])
            self.recarregar()
            self.pg.wait_for_selector("#ch-txt")
            self.ir("opcoes", "mcp")
            self.pg.wait_for_selector(".conexao")
            self.assertEqual(self.marcada(".conexao"), "Só ver", "nos Conectados, a escolha dela")
            S.AUT.esquecer_tudo()

    def test_sem_escolher_a_ia_ve_e_muda(self):
        S.salvar_config({"mcp": True})
        cli, v, p = self.pedido()
        self.abrir()
        self.ir("opcoes", "mcp")
        self.pg.click('[data-a="mcp-aprovar"]')
        self.aviso("Aprovado: volte para a IA")
        self.assertNotIn("so_ver", S.AUT.conexao(self.trocar_codigo(cli, v, p)["access_token"]))

    def test_trocar_nos_conectados(self):
        S.salvar_config({"mcp": True})
        self.conectar("Claude")
        self.conectar("ChatGPT", so_ver=True)
        self.abrir()
        self.ir("opcoes", "mcp")
        self.pg.wait_for_selector(".conexao")
        da = lambda nome: f'.conexao:has(b:text-is("{nome}"))'
        self.assertEqual((self.marcada(da("Claude")), self.marcada(da("ChatGPT"))), ("Ver e mudar", "Só ver"))
        self.assertEqual(self.pg.locator(".conexao .dica").count(), 0, "a explicação fica só no pedido")
        self.pg.click(da("Claude") + ' [data-pode="ver"]')
        self.aviso("Claude agora só vê os apps")
        self.assertEqual(self.marcada(da("Claude")), "Só ver")
        self.assertEqual({c["nome"]: c.get("so_ver", False) for c in S.AUT.conexoes()}, {"Claude": True, "ChatGPT": True})
        self.pg.click(da("ChatGPT") + ' [data-pode=""]')
        self.aviso("ChatGPT agora vê e muda os apps")
        self.assertEqual({c["nome"]: c.get("so_ver", False) for c in S.AUT.conexoes()}, {"Claude": True, "ChatGPT": False})
        # a mesma escolha de novo não pede nada ao servidor
        pedidos = []
        self.pg.on("request", lambda r: pedidos.append(r.url) if r.url.endswith("/api/mcp/escolher") else None)
        self.pg.click(da("ChatGPT") + ' [data-pode=""]')
        self.pg.wait_for_timeout(200)
        self.assertEqual(pedidos, [])
        # pelo teclado: as setas andam nas duas e o Tab segue
        self.pg.focus(da("Claude") + ' [data-pode="ver"]')
        self.pg.keyboard.press("ArrowLeft")
        self.assertEqual(self.pg.evaluate("document.activeElement.dataset.pode"), "")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_a_de_quem_saiu_so_se_desconecta(self):
        S.salvar_config({"mcp": True})
        saiu = {"id": "k1", "nome": "Claude", "pessoa": "Carla", "criado": "2026-12-01T10:00:00", "usado": "2026-12-20T10:00:00", "saiu": True}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", lambda e: e["mcp"].update(conexoes=[saiu]), pg))
        self.ir("opcoes", "mcp")
        self.pg.wait_for_selector(".conexao .saiu")
        self.assertEqual((self.pg.locator(".conexao [role=radio]").count(), self.pg.locator('.conexao [data-a="mcp-desconectar"]').count()), (0, 1))

    # ------------------------------------------------------------------------------------------------ CO-R42
    def test_desconectar_todas(self):
        S.salvar_config({"mcp": True, "endereco_mcp": "https://correria.casa-exemplo.com.br"})
        self.conectar("Claude")
        self.abrir()
        self.ir("opcoes", "mcp")
        self.pg.wait_for_selector(".conexao")
        todas = '[data-a="dados-pedir"][data-v="mcp-todas"]'
        self.assertEqual(self.pg.locator(todas).count(), 0, "com uma só, basta o Desconectar dela")
        self.conectar("ChatGPT", "Beto")
        self.conectar("Gemini")
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.ir("opcoes", "mcp")
        self.pg.click(todas)
        self.assertEqual(self.texto("#mcp .dados-conf p"), "Desconectar as 3 IAs? Cada uma vai pedir para conectar de novo.")
        botoes = "#mcp .dados-conf .btn"
        self.assertEqual([t.strip() for t in self.pg.locator(botoes).all_inner_texts()], ["Cancelar", "Desconectar todas"])
        self.assertIn("perigo", self.pg.locator(botoes).nth(1).get_attribute("class"), "de contorno vermelho, sem nenhum botão cheio")
        self.pg.click(botoes + " >> nth=0")
        self.pg.wait_for_selector(todas)
        self.assertEqual(len(S.AUT.conexoes()), 3, "Cancelar não muda nada")
        self.pg.click(todas)
        self.pg.click('[data-a="mcp-desconectar-todas"]')
        self.aviso("IAs desconectadas")
        self.assertEqual((S.AUT.conexoes(), self.pg.locator(".conexao").count(), self.pg.locator("#mcp .dados-conf").count()), ([], 0, 0))
        self.assertEqual(self.pg.locator("#mcp .passos").count(), 1, "de volta aos passos para conectar")

    def test_desconectar_todas_so_para_quem_administra(self):
        """O Beto não vê o botão; e, com a tela sem saber quem é, o servidor recusa e a frase dele aparece."""
        S.salvar_config({"mcp": True})
        self.conectar("Claude")
        self.conectar("ChatGPT")
        casa = """<!doctype html><home-assistant></home-assistant><iframe id="app" src="/"></iframe>
            <script>document.querySelector('home-assistant').hass = { user: { id: 'u-beto', is_admin: false } };</script>"""
        self.abrir(espera=None, antes=lambda pg: pg.route("**/casa-falsa.html", lambda r: r.fulfill(body=casa, content_type="text/html")))
        self.pg.goto(self.url + "casa-falsa.html")
        fr = self.pg.frame_locator("#app")
        fr.locator('.cab-bts [data-a="mais"]').click()
        fr.locator('.mais-menu [data-a="opcoes"]').click()
        fr.locator('.abas [data-v="mcp"]').click()
        fr.locator(".conexao").nth(1).wait_for()
        self.assertEqual(fr.locator('[data-v="mcp-todas"]').count(), 0)
        self.assertEqual(fr.locator('[data-a="mcp-desconectar"]').count(), 2, "uma a uma, continua de qualquer pessoa da casa")
        # 1.169.0: aprovar e trocar o que a IA pode também são de quem administra
        self.assertEqual(fr.locator('[data-a="mcp-escolher"]').count(), 0)
        self.pedido()
        fr.locator(".pedido").wait_for(timeout=20000)
        self.assertIn("Quem administra o Home Assistant aprova.", fr.locator(".pedido").inner_text())
        self.assertEqual(fr.locator('[data-a="mcp-aprovar"], [data-a="mcp-recusar"], [data-a="mcp-pode"]').count(), 0)
        self.abrir()
        self.falhar("**/api/mcp/desconectar-todas", "Só quem administra o Home Assistant desconecta todas as IAs.", 403)
        self.ir("opcoes", "mcp")
        self.pg.click('[data-v="mcp-todas"]')
        self.pg.click('[data-a="mcp-desconectar-todas"]')
        self.viu("Só quem administra o Home Assistant desconecta todas as IAs.")
        self.assertEqual(self.pg.locator(".conexao").count(), 2)

    # ------------------------------------------------------------------------------------------------ CO-R43
    def test_criar_backup_sozinho(self):
        for larg in (390, 1280):
            S.salvar_config({"backup_auto": True})
            self.abrir(largura=larg)
            self.ir("opcoes", "dados")
            chave = '#backup [data-a="backup-auto"]'
            self.pg.wait_for_selector(chave)
            self.assertEqual(self.texto("#backup .linha-sw > div").split("\n"), ["Criar backup sozinho", "Um por semana. Ficam os 10 últimos."])
            self.assertEqual(self.pg.get_attribute(chave, "aria-checked"), "true", "ligado de início")
            vao = self.pg.evaluate("Math.round(document.querySelector('#backup .linha-sw').getBoundingClientRect().top - document.querySelector('#backup .dados-acoes').getBoundingClientRect().bottom)")
            self.assertEqual(vao, 18, "dos botões até a chave")
            self.pg.click(chave)
            self.aviso("Criar backup sozinho desligado")
            self.assertFalse(S.ler_config()["backup_auto"])
            self.assertEqual(self.pg.get_attribute(chave, "aria-checked"), "false")
            self.pg.click(chave)
            self.aviso("Criar backup sozinho ligado")
            self.assertTrue(S.ler_config()["backup_auto"])
        self.com_estado(lambda e: e.update(dados={"nao_abriu": True}))
        self.pg.wait_for_selector("#ch-txt")
        self.ir("opcoes", "dados")
        self.assertTrue(self.pg.is_disabled(chave), "com os dados sem abrir, nada é gravado")

    def test_o_backup_sozinho_parado(self):
        """Com menos de 2 GB livres, o recado entre os botões e a chave, com 18 px dos dois lados; com a chave desligada, nada. Ao voltar à
        aba, a conta é de agora."""
        recado, chave = "#backup .status", '#backup [data-a="backup-auto"]'
        for larg in (320, 390, 1280):
            with self.subTest(largura=larg), mock.patch.object(S, "espaco_livre", return_value=1_999_999_999) as livre:
                S.salvar_config({"backup_auto": True})
                self.abrir(largura=larg)
                self.ir("opcoes", "dados")
                self.pg.wait_for_selector(recado)
                self.assertEqual(self.texto(recado), "O backup sozinho está parado: há menos de 2\u00a0GB livres no Home Assistant. Libere espaço.")
                self.assertEqual(self.pg.evaluate("""s => { const r = document.querySelector(s), c = e => e.getBoundingClientRect(), a = r.previousElementSibling, d = r.nextElementSibling;
                    return [a.classList[0], Math.round(c(r).top - c(a).bottom), d.className, Math.round(c(d).top - c(r).bottom), document.documentElement.scrollWidth <= innerWidth]; }""", recado),
                    ["dados-acoes", 18, "linha-sw", 18, True])
                self.assertTrue(self.pg.is_enabled('[data-a="dados-backup"]'), "o botão continua valendo")
                self.pg.click(chave)
                self.pg.wait_for_selector(chave + "[aria-checked=false]")
                self.assertEqual(self.pg.locator(recado).count(), 0, "desligado, nada a dizer")
                self.pg.click(chave)
                self.pg.wait_for_selector(recado)
                livre.return_value = 5_000_000_000  # a pessoa liberou espaço
                self.pg.click('.abas [data-v="aparencia"]')
                self.pg.click('.abas [data-v="dados"]')
                self.pg.wait_for_selector(recado, state="detached")

    def test_o_que_o_app_criou_sozinho_aparece(self):
        """O Ver backups aberto depois de um backup sozinho: a lista de antes já aparece, e a de agora entra em seguida."""
        S.salvar_config({"endereco": "https://casa-exemplo.duckdns.org:8443"})
        self.addCleanup(S.shutil.rmtree, S.BACKUPS_DIR, True)
        S.shutil.rmtree(S.BACKUPS_DIR, True)
        self.abrir()
        with self.pg.expect_response("**/api/dados"):
            self.ir("opcoes", "dados")
        self.pg.wait_for_timeout(200)
        nome = S.backup_sozinho()
        self.assertTrue(nome)
        self.pg.click('[data-a="janela"][data-v="backups"]')
        self.pg.wait_for_selector(f"#janela ul.zips li:has-text('{nome}')")

    # ------------------------------------------------------------------------------------------------ CO-R45
    def test_a_ronda_continua_depois_de_reiniciar(self):
        self.casa()
        self.addCleanup(S.acabar_rondas)
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        with mock.patch.object(S, "responder_ia", return_value=("TOTAL: 2\nVocê tem 2 tarefas.\n- Regar a planta", ["ResolvIA"], False)):
            chave = "_"
            S.ronda_passo({"acao": "iniciar", "ronda": "casa", "onde": "Sala"}, {"nome": "Ana"}, chave)
            S.ronda_passo({"acao": "proxima"}, {"nome": "Ana"}, chave)
            etapa = S.rondas_estado(chave)["ativa"]
            S.RONDAS_ATIVAS.clear()  # o app fechou
            S.voltar_rondas()        # e abriu de novo, na versão nova
            self.abrir(espera=".ch-ronda")
            self.assertEqual(self.texto(".ch-ronda-t").split("\n"), [f"{etapa['n']}/{etapa['total']}", "Sala", "Tarefas: Nova"])
            self.assertEqual(self.pg.locator(".ch-ronda-bts .btn").all_inner_texts(), ["Voltar", "Próxima"])
            self.pg.locator(".ch-ronda-bts .btn").nth(1).click()
            self.pg.wait_for_function("t => document.querySelector('.ch-ronda').innerText.includes(t)", arg=f"{etapa['n'] + 1}/")

    # ------------------------------------------------------------------------------------------------ a Ordem dos cartões do Relatório
    def com_relatorio(self):
        self.casa()
        agora = datetime.now()
        hist = [{"ronda": r, "onde": o, "em": (agora - timedelta(days=d, hours=1)).isoformat(timespec="seconds"), "pessoa": p, "perguntas": 3}
                for r, o, d, p in (("casa", "Sala", 1, "Ana"), ("casa", "Cozinha", 2, "Beto"), ("compras", "", 3, "Ana"))]
        for nome, valor in (("historico_rondas", hist), ("casa_graficos", {"graficos": CASA, "em": ""})):
            p = mock.patch.object(S, nome, return_value=valor)
            p.start()
            self.addCleanup(p.stop)

    CARTOES = """() => [...document.querySelectorAll('#app section.card > .rot h2')].map(h => h.textContent.replace(/ \\(\\d+\\)$/, '')).filter(t => t !== 'Filtros')"""

    def cartoes(self):
        return self.pg.evaluate(self.CARTOES)

    def no_pdf(self, pede=None):
        """Os títulos do PDF que o Baixar PDF da tela pede (ou o deste endereço), na ordem."""
        ditos, orig = [], S.relatorio.pdf.Documento.texto
        with mock.patch.object(S.relatorio.pdf.Documento, "texto", lambda doc, x, y, s, *a, **k: (ditos.append(s), orig(doc, x, y, s, *a, **k))[1]):
            r = self.pg.request.get(self.url + (pede or self.pg.get_attribute('.rel-tools a[href^="api/relatorio.pdf"]', "href")))
        self.assertEqual((r.status, r.body()[:4]), (200, b"%PDF"))
        nomes = {"Rondas feitas": "Resumo"}
        ditos = [nomes.get(s, "Histórico" if s.startswith("Histórico (") else s) for s in ditos]
        return [s for s in ditos if s in ("Resumo", "Por ronda", "Por cômodo", "Por pessoa", "Saúde da casa", "O que acaba em 14 dias", "Histórico")]

    def test_a_ordem_do_relatorio(self):
        self.com_relatorio()
        self.abrir()
        self.ir("relatorio")
        self.pg.wait_for_selector("#cg-saude_da_casa")
        sempre = ["Resumo", "Por ronda", "Por cômodo", "Por pessoa", "Saúde da casa", "O que acaba em 14 dias"]
        self.assertEqual((self.cartoes(), self.no_pdf()), (sempre, sempre))
        self.assertEqual(self.pg.evaluate("(() => { const a = document.querySelector('#app'), u = a.lastElementChild; return [u.className, u.textContent.trim(), u.previousElementSibling.className]; })()"),
                         ["ordem-fim", "Ordem dos cartões", "rel-marca"], "o último da tela, depois da marca")
        self.pg.click(".ordem-fim")
        self.pg.wait_for_selector(".janela .gr-ordem")
        self.assertIn("A ordem do Relatório e do PDF e quais cartões aparecem, para todos da casa.", self.texto(".janela"))
        linhas = lambda: self.pg.evaluate("[...document.querySelectorAll('.janela .gr-linha')].map(l => [l.dataset.cartao, (l.querySelector('small') || {}).textContent || ''])")
        self.assertEqual(linhas(), [["resumo", ""], ["atrasadas", "Sem nada neste período"], ["rondas", ""], ["comodos", ""], ["pessoas", ""], ["casa:saude_da_casa", ""],
                                    ["casa:acaba_14_dias", ""], ["historico", "Só neste aparelho"]])
        self.assertTrue(self.pg.is_disabled(".janela .gr-voltar"))
        # arrastar e esconder: a tela atrás e o PDF mudam na hora, e a ordem vale para a casa toda
        self.arrastar(".janela .gr-linha[data-cartao='pessoas'] .grip", ".janela .gr-linha[data-cartao='resumo']")
        self.pg.wait_for_function("() => document.querySelector('.janela .gr-linha').dataset.cartao === 'pessoas'")
        self.assertEqual(S.ler_config()["relatorio_ordem"][:2], ["pessoas", "resumo"])
        self.pg.click(".janela .gr-linha[data-cartao='comodos'] .sw")
        self.pg.wait_for_selector(".janela .gr-linha[data-cartao='comodos'].off")
        self.assertEqual((S.ler_config()["relatorio_ocultos"], S.ler_config()["graficos_ordem"], S.ler_config()["graficos_ocultos"]), (["comodos"], [], []))
        mudada = ["Por pessoa", "Resumo", "Por ronda", "Saúde da casa", "O que acaba em 14 dias"]
        self.assertEqual((self.cartoes(), self.no_pdf()), (mudada, mudada))
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.ir("relatorio")
        self.pg.wait_for_selector("#cg-saude_da_casa")
        self.assertEqual(self.cartoes(), mudada, "guardada")
        self.pg.click(".ordem-fim")
        self.pg.click(".janela .gr-linha[data-cartao='comodos'] .sw")
        self.pg.wait_for_selector(".janela .gr-linha[data-cartao='comodos']:not(.off)")
        self.pg.click(".janela .gr-voltar")
        self.aviso("Ordem de sempre")
        self.assertEqual((self.cartoes(), S.ler_config()["relatorio_ordem"]), (sempre, []))

    def test_no_computador_os_graficos_seguidos_na_mesma_grade(self):
        """Em duas colunas; um número ou uma lista no meio parte a grade, e o que fica sozinho usa a largura toda."""
        self.com_relatorio()
        S.salvar_config({"relatorio_ordem": ["pessoas", "rondas", "resumo", "comodos", "historico"], "relatorio_ocultos": ["casa:saude_da_casa", "casa:acaba_14_dias"]})
        self.abrir(largura=1280, altura=900)
        self.ir("relatorio")
        self.pg.wait_for_selector("#rel-pessoas")
        self.assertEqual(self.cartoes(), ["Por pessoa", "Por ronda", "Resumo", "Por cômodo"])
        cx = self.pg.evaluate("""() => Object.fromEntries(['pessoas', 'rondas', 'resumo', 'comodos'].map(i => { const r = document.querySelector('#rel-' + i).getBoundingClientRect();
            return [i, [r.left, r.right, r.top, r.bottom].map(Math.round)]; }))""")
        self.assertEqual((cx["pessoas"][2:], cx["pessoas"][0], cx["rondas"][1]), (cx["rondas"][2:], cx["resumo"][0], cx["resumo"][1]), cx)
        self.assertEqual(cx["comodos"][:2], cx["resumo"][:2], "sozinho, na largura toda")
        self.assertEqual((cx["resumo"][2] - cx["pessoas"][3], cx["comodos"][2] - cx["resumo"][3]), (18, 18), "o mesmo vão")

    def test_a_chave_do_historico_e_a_mesma_do_filtros(self):
        self.com_relatorio()
        self.abrir()
        self.ir("relatorio")
        self.pg.wait_for_selector("#cg-saude_da_casa")
        self.pg.click(".ordem-fim")
        chave = ".janela .gr-linha[data-cartao='historico'] .sw"
        self.assertEqual(self.pg.get_attribute(chave, "aria-checked"), "false", "desligado de início, como no Filtros")
        self.pg.click(chave)
        self.pg.wait_for_selector("#rel-hist")
        self.pg.wait_for_selector(chave + "[aria-checked=true]")
        self.assertEqual((S.ler_config()["relatorio_ocultos"], self.no_pdf()[-1]), ([], "Histórico"), "é deste aparelho: a casa toda não muda")
        self.arrastar(".janela .gr-linha[data-cartao='historico'] .grip", ".janela .gr-linha[data-cartao='resumo']")
        self.pg.wait_for_function("() => document.querySelector('.janela .gr-linha').dataset.cartao === 'historico'")
        self.assertEqual((self.cartoes()[0], self.no_pdf()[0]), ("Histórico", "Histórico"))
        self.pg.click('.janela [data-a="janela-fechar"]')
        self.pg.wait_for_selector(".janela", state="detached")
        self.pg.click("#rel-filtros")
        self.assertEqual(self.pg.get_attribute('[data-a="rel-hist"]', "aria-checked"), "true")
        self.pg.click('[data-a="rel-hist"]')
        self.pg.wait_for_selector("#rel-hist", state="detached")

    def test_tudo_escondido(self):
        self.com_relatorio()
        S.salvar_config({"relatorio_ocultos": ["resumo", "atrasadas", "rondas", "comodos", "pessoas", "casa:saude_da_casa", "casa:acaba_14_dias"]})
        self.abrir()
        self.ir("relatorio")
        self.pg.wait_for_selector("#rel-nada")
        self.assertEqual(self.texto("#rel-nada"), S.relatorio.SEM_CARTOES)
        self.assertEqual(self.no_pdf("api/relatorio.pdf?periodo=30d&historico=0"), [])
        self.assertTrue(self.pg.locator(".rel-cab").is_visible(), "o cabeçalho fica")
        baixar = self.pg.locator('.rel-tools a[href^="api/relatorio.pdf"]')
        self.assertEqual((baixar.count(), self.pg.locator(".rel-tools button.btn.pri:disabled").inner_text().strip()), (0, "Baixar PDF"), "1.167.0: o PDF sairia vazio")
        self.pg.click(".ordem-fim")
        self.pg.click(".janela .gr-linha[data-cartao='resumo'] .sw")
        self.pg.wait_for_selector("#rel-resumo")
        self.assertEqual((self.pg.locator("#rel-nada").count(), baixar.count()), (0, 1), "com um cartão, o PDF volta")

    # ------------------------------------------------------------------------------------------------ as Novidades da versão
    def test_novidades_da_versao(self):
        versoes = [{"versao": "1.166.0", "itens": ["**Só ver**: escolha se a IA só lê.", "Um ** sem par e um <b>texto</b> com sinais."]},
                   {"versao": "1.165.1", "itens": ["**Estreias de hoje**: a ronda conta também os filmes."]}, {"versao": "1.165.0", "itens": ["**Proteção do app**: só as pastas dele."]}]
        with mock.patch.object(S, "NOVIDADES", versoes):
            self.abrir()
            self.ir("sobre")
            self.pg.wait_for_selector("#novidades")
        self.assertEqual(self.pg.evaluate("document.querySelector('#novidades').previousElementSibling.classList.contains('sobre-topo')"), True, "logo depois do nome do app")
        self.assertEqual([t.strip() for t in self.pg.locator("#novidades > .nov-l li").all_inner_texts()], ["Só ver: escolha se a IA só lê.", "Um ** sem par e um <b>texto</b> com sinais."])
        self.assertEqual(self.pg.locator("#novidades > .nov-l li b").all_inner_texts(), ["Só ver"], "o nome em negrito; o resto sai como veio")
        self.assertEqual((self.texto("#novidades .nov-v"), self.pg.get_attribute("#nov-antes", "aria-expanded"), self.pg.locator("#novidades .nov-v").count()), ("Versão 1.166.0", "false", 1))
        self.pg.click("#nov-antes")
        self.assertEqual(self.pg.locator("#novidades .nov-v").all_inner_texts(), ["Versão 1.166.0", "Versão 1.165.1", "Versão 1.165.0"])
        self.assertEqual(self.pg.get_attribute("#nov-antes", "aria-expanded"), "true")
        self.contraste("#novidades .nov-v", "#novidades .nov-l li")
        self.pg.click("#nov-antes")
        self.assertEqual(self.pg.locator("#novidades .nov-v").count(), 1)

    def test_sem_as_novidades_o_sobre_continua(self):
        self.abrir(antes=lambda pg: self.falhar("**/api/novidades", pg=pg))
        self.ir("sobre")
        self.pg.wait_for_selector(".sobre-topo")
        self.pg.wait_for_timeout(300)
        self.assertEqual((self.pg.locator("#novidades").count(), self.pg.locator(".sb-txt").count()), (0, 1))

    # ------------------------------------------------------------------------------------------------ o Salvar à vista
    def test_o_aviso_nunca_cobre_os_botoes_da_janela(self):
        """O recado de uma janela aberta: no celular, no alto; no computador, embaixo dela."""
        for larg, alt in ((390, 844), (1280, 800)):
            self.abrir(largura=larg, altura=alt)
            self.ir("quadros")
            self.pg.click('#app [data-aqui="qd-nova"]')
            self.pg.wait_for_selector("#qd-acoes .btn")
            self.pg.click('[data-a="qd-salvar"]')
            self.pg.wait_for_selector("#toast.mostra, #toast.on, #toast:not(:empty)")
            cx = self.pg.evaluate("""() => { const r = e => document.querySelector(e).getBoundingClientRect(), t = r('#toast'), p = r('#qd-acoes .btn');
                return [Math.round(t.top), Math.round(t.bottom), Math.round(p.top), Math.round(p.bottom)]; }""")
            self.assertTrue(cx[1] <= cx[2] or cx[0] >= cx[3], f"{larg}: {cx}")
            if larg == 390:
                self.assertLess(cx[0], 40, "no alto")


if __name__ == "__main__":
    unittest.main()
