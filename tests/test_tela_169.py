"""CorrerIA 1.169.0 na tela, com o Google de mentira e os apps da casa inventada: o cartão Conta do Google (os passos, o login, as
listas, os blocos do MemorIA, o tempo e o horário, os erros com o próximo passo), o login vencido na Conversa e nos Gráficos, os passos
do Gemini Notebook com o Modo pessoal e o pedido «quer se conectar» à vista numa conversa longa."""
import json
import os
import unittest
import urllib.parse
from datetime import datetime
from unittest import mock

from tests import test_tela
from tests.google_falso import CID, DESLIGADA, EMAIL, ESCOPOS, HOJE, SEGREDO, NoServidor
from tests.regua import Regua
from tests.test_tela_estados import Base, S

AS_15H = datetime.combine(HOJE, datetime.min.time()).replace(hour=15, minute=5)
PEDIDO = {"id": "p1", "nome": "Claude", "codigo": "4821", "em": "2026-12-25T15:00:00-03:00"}


class DaTela(NoServidor, Base):
    def setUp(self):
        super().setUp()
        self.ligar_google(S)

    def abrir(self, antes=None, **kw):
        """No relógio da casa inventada (às 15:05 do dia dela), sem nunca sair para o Google de verdade."""
        def tudo(pg):
            pg.clock.set_fixed_time(AS_15H)
            pg.context.route("https://accounts.google.com/**", lambda r: r.fulfill(body="<p>Consentimento de mentira</p>", content_type="text/html"))
            if antes:
                antes(pg)
        super().abrir(antes=tudo, **kw)

    def ligada(self, *chaves, entrar=True):
        """A chave ligada, o ID do cliente salvo, a conta dentro e estas listas já marcadas."""
        S.salvar_config({"planilhas_on": True})
        self.conta.salvar_cliente(CID, SEGREDO)
        if entrar:
            self.g.entrar(self.conta)
        for c in chaves:
            self.plan.escolher(c, True, {"bloco:b1": "Mercado", "bloco:b2": "Receitas da Carla <3"}.get(c, ""))

    def cartao(self, **kw):
        self.abrir(**kw)
        self.opcoes("apps")
        self.pg.wait_for_selector("#google")

    def linhas(self):
        """O que cada linha de «No seu Google Drive» diz, sem o Abrir."""
        return self.pg.evaluate("[...document.querySelectorAll('#google-arquivos li > span')].map(s => s.innerText.split('\\n').filter(x => x.trim()))")

    def marcados(self, grupo="Quais listas"):
        return self.pg.evaluate("g => [...document.querySelectorAll(`#google [role=\"group\"][aria-label=\"${g}\"] .chip[aria-pressed=\"true\"]`)].map(b => b.innerText.trim())", grupo)

    def tocar_lista(self, chave):
        self.pg.click(f'#google [data-a="google-escolher"][data-v="{chave}"]')


class Entrar(DaTela):
    def test_dos_passos_a_conta_conectada(self):
        self.os_apps(S)
        self.cartao()
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#app .card')].map(c => c.id).filter(i => ['notebook', 'google', 'sensores'].includes(i))"),
                         ["notebook", "google", "sensores"], "logo depois do Gemini Notebook")
        self.assertEqual((self.pg.get_attribute('[data-a="google-ligar"]', "aria-checked"), self.pg.locator("#google .sub-op").count()), ("false", 0), "desligada de início")
        self.pg.click('[data-a="google-ligar"]')
        self.aviso("Listas em planilhas ligadas")
        # os passos: o Modo pessoal em primeiro, e o caminho de quem já tem um projeto
        passos = self.ve("#google .yt-saiba", "Uma vez só, com a sua conta pessoal do Google:", "No Modo pessoal do Google Cloud, escolha App para computador, aceite os termos e toque em Continuar.",
                         "Cole aqui o ID e a chave secreta que aparecem.", "deixe o app Em produção: em Teste, o acesso vence em 7 dias.")
        self.assertNotIn("Notebook", passos)
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google .yt-saiba a')].map(a => [a.innerText, a.href, a.target, a.rel.includes('noopener')])"),
                         [["Modo pessoal", "https://console.cloud.google.com/auth/overview/personal", "_blank", True], ["Credenciais", "https://console.cloud.google.com/apis/credentials", "_blank", True],
                          ["Público-alvo", "https://console.cloud.google.com/auth/audience", "_blank", True]])
        # sem os dois, diz o que falta e marca o campo vazio
        self.pg.fill("#f-g-id", CID)
        self.pg.click('[data-a="google-cliente"]')
        self.aviso("Cole o ID e a chave secreta do cliente.")
        self.assertEqual((self.pg.get_attribute("#f-g-id", "aria-invalid"), self.pg.get_attribute("#f-g-seg", "aria-invalid")), (None, "true"))
        self.pg.fill("#f-g-seg", SEGREDO)
        self.pg.evaluate("window.CORRERIA_TESTE.render()")  # um desenho no meio não leva o que se colou
        self.assertEqual((self.pg.input_value("#f-g-id"), self.pg.input_value("#f-g-seg")), (CID, SEGREDO))
        self.assertEqual(self.pg.get_attribute("#f-g-seg", "type"), "password")
        self.pg.click('[data-a="google-cliente"]')
        self.aviso("ID do cliente salvo")
        self.ve("#google .status.manual", "Falta entrar com o Google")
        self.ve("#google .yt-saiba", "Ative o Google Planilhas e o Google Drive no mesmo projeto.", "marque todas as caixas", "Se aparecer redirect_uri_mismatch: o cliente não é do tipo App para computador.")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google .yt-saiba a')].map(a => a.href)"),
                         [f"https://console.cloud.google.com/flows/enableapi?apiid={x}.googleapis.com" for x in ("sheets", "drive")])
        # o Entrar com o Google abre o consentimento numa aba, só com a permissão dos arquivos deste app
        with self.pg.context.expect_page() as nova:
            self.pg.click('[data-a="google-login"]')
        aba = nova.value
        aba.wait_for_url("https://accounts.google.com/**")
        url = aba.url
        aba.close()
        self.assertEqual(set(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["scope"][0].split()), {"openid", "email", "https://www.googleapis.com/auth/drive.file"})
        # o endereço: vazio, de outra página e, enfim, o certo
        self.pg.click('[data-a="google-concluir"]')
        self.aviso("Cole o endereço que você copiou da barra.")
        self.assertEqual(self.pg.get_attribute("#f-g-end", "aria-invalid"), "true")
        self.pg.fill("#f-g-end", "https://exemplo.com")
        self.pg.click('[data-a="google-concluir"]')
        self.pg.wait_for_function("document.querySelector('#toast .toast-t').textContent.startsWith('Cole o endereço inteiro')")
        self.pg.wait_for_selector('[data-a="google-concluir"]:not([disabled])')
        self.assertEqual(self.pg.input_value("#f-g-end"), "https://exemplo.com", "o que se colou fica, para corrigir")
        self.pg.fill("#f-g-end", self.g.consentir(url))
        self.pg.click('[data-a="google-concluir"]')
        self.aviso("Conta do Google conectada")
        self.assertEqual(self.texto("#google .status").replace("\u2060", ""), "Conectado · a…@exemplo.com")
        for segredo in (SEGREDO, CID, EMAIL, self.g.refresh, self.g.acesso):
            self.assertNotIn(segredo, self.pg.content(), "nada do login na tela")
        # nada marcado de início, e sem o que ainda não tem uso
        self.assertEqual((self.marcados(), self.marcados("Blocos do MemorIA"), self.pg.get_attribute("#google-resumo .sw", "aria-checked")), ([], [], "false"))
        self.assertEqual(self.pg.locator('#google-hora, #google-arquivos, [data-a="google-atualizar"], [data-a="google-cada"]').count(), 0)

    def test_falta_uma_permissao(self):
        """A pessoa desmarcou a caixa do Drive no Google: diz qual, e o login não fica pela metade."""
        self.ligada(entrar=False)
        self.cartao()
        self.g.escopos = " ".join(x for x in ESCOPOS.split() if "drive" not in x)
        with self.pg.context.expect_page() as nova:
            self.pg.click('[data-a="google-login"]')
        nova.value.wait_for_url("https://accounts.google.com/**")
        self.pg.fill("#f-g-end", self.g.consentir(nova.value.url))
        self.pg.click('[data-a="google-concluir"]')
        self.aviso("Faltou a permissão de criar planilhas e documentos. Entre com o Google de novo e marque todas as caixas.")
        self.pg.wait_for_selector('[data-a="google-concluir"]:not([disabled])')
        self.assertFalse(self.conta.publico()["conectado"])

    def test_o_servidor_nao_da_o_endereco(self):
        self.ligada(entrar=False)
        self.cartao(antes=lambda pg: self.falhar("**/api/google/login", "O servidor caiu.", pg=pg))
        self.pg.click('[data-a="google-login"]')
        self.aviso("O servidor caiu.")
        self.assertEqual(len(self.pg.context.pages), 1, "a aba em branco fecha")

    def test_apagar_o_id(self):
        self.ligada(entrar=False)
        self.cartao()
        self.pg.click('[data-a="google-esquecer"]')
        self.aviso("ID do cliente apagado")
        self.pg.wait_for_selector("#f-g-id")
        self.assertEqual(self.conta.publico()["cliente"], "")

    def test_o_id_que_ja_esta_no_gemini_notebook(self):
        S.salvar_config({"planilhas_on": True})
        with mock.patch.object(S.NB, "ler", return_value={"client_id": CID, "client_secret": SEGREDO}):
            self.cartao()
            self.ve("#google .yt-saiba", "Vale o ID do cliente que já está no Gemini Notebook.")
            self.assertEqual(self.pg.locator('#f-g-id, [data-a="google-esquecer"]').count(), 0, "não pede de novo, e o de lá não se apaga daqui")
            self.pg.click('[data-a="google-outro"]')  # Usar outro ID do cliente
            self.pg.wait_for_selector("#f-g-id")
            self.assertEqual(self.texto('[data-a="google-outro"]'), "Usar o do Gemini Notebook")
            self.pg.click('[data-a="google-outro"]')
            self.pg.wait_for_selector("#f-g-end")
            # o ID saiu do Gemini Notebook depois do login: a cópia é daqui, e daqui se apaga
            self.g.entrar(self.conta)
        self.conta.sair()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('[data-a="google-esquecer"]')
        self.assertNotIn("Gemini Notebook", self.texto("#google .sub-op"))
        for larg in (390, 320):
            self.pg.set_viewport_size({"width": larg, "height": 900})
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), larg)

    def test_o_enter_conclui_e_os_botoes_cabem(self):
        """O Enter num campo do cartão faz o botão verde de baixo dele; no celular, um botão por linha, com o ícone (o «Entrar com o Google» ficava sem)."""
        S.salvar_config({"planilhas_on": True})
        self.cartao(largura=390)
        self.pg.fill("#f-g-id", CID)
        self.pg.fill("#f-g-seg", SEGREDO)
        self.pg.press("#f-g-seg", "Enter")
        self.aviso("ID do cliente salvo")
        self.pg.wait_for_selector("#f-g-end")
        self.pg.evaluate("semCorte.conferir(document)")
        self.pg.wait_for_timeout(100)
        bts = self.pg.evaluate("""() => [...document.querySelectorAll('#google .dados-acoes .btn')].map(b => { const r = b.getBoundingClientRect(), i = b.querySelector('svg');
            return [Math.round(r.height), Math.round(r.width), i && i.getClientRects().length > 0, getComputedStyle(b).fontSize]; })""")
        self.assertEqual((len(bts), {x[0] for x in bts}, len({x[1] for x in bts}), {x[2] for x in bts}, {x[3] for x in bts}), (3, {50}, 1, {True}, {"15px"}), bts)
        self.pg.fill("#f-g-end", "https://exemplo.com")
        self.pg.press("#f-g-end", "Enter")
        self.pg.wait_for_function("document.querySelector('#toast .toast-t').textContent.startsWith('Cole o endereço inteiro')")

    def test_desligar_a_chave_guarda_o_login(self):
        self.ligada("tarefas")
        self.cartao()
        self.pg.click('[data-a="google-ligar"]')
        self.aviso("Listas em planilhas desligadas")
        self.assertEqual(self.pg.locator("#google .sub-op").count(), 0)
        self.pg.click('[data-a="google-ligar"]')
        self.aviso("Listas em planilhas ligadas")
        self.assertEqual(self.marcados(), ["Tarefas"])


class Listas(DaTela):
    def test_marcar_abrir_e_desmarcar(self):
        self.os_apps(S)
        self.ligada()
        self.cartao()
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google [aria-label=\"Quais listas\"] .chip')].map(b => b.innerText.trim())"),
                         ["Lançamentos", "Investimentos", "Itens da casa", "Lista de compras", "Tarefas", "Agenda"])
        self.tocar_lista("lancamentos")
        self.pg.wait_for_selector("#google-arquivos li")
        self.assertEqual((self.marcados(), self.linhas()), (["Lançamentos"], [["Lançamentos", "Atualizada hoje às 15:00"]]))
        a = self.pg.locator("#google-arquivos a.btn")
        self.assertEqual((a.inner_text().strip(), a.get_attribute("aria-label"), a.get_attribute("target"), a.get_attribute("rel")),
                         ("Abrir", "Abrir Lançamentos no Google", "_blank", "noopener noreferrer"))
        self.assertRegex(a.get_attribute("href"), r"^https://docs\.google\.com/spreadsheets/d/arquivo-inventado-1/edit#gid=\d+$")
        self.tocar_lista("agenda")
        self.pg.wait_for_function("document.querySelectorAll('#google-arquivos li').length === 2")
        self.tocar_lista("resumo")
        self.pg.wait_for_function("document.querySelectorAll('#google-arquivos li').length === 3")
        self.assertEqual(self.linhas()[2], ["Resumo do mês", "Atualizado hoje às 15:00"])
        self.assertRegex(self.pg.locator("#google-arquivos a.btn").nth(2).get_attribute("href"), r"^https://docs\.google\.com/document/d/")
        # o mesmo toque tira: sai daqui, e a planilha fica no Drive
        self.tocar_lista("lancamentos")
        self.pg.wait_for_function("document.querySelectorAll('#google-arquivos li').length === 2")
        self.assertEqual(self.marcados(), ["Agenda"])
        self.assertIn("Casa — Lançamentos", [x["name"] for x in self.g.arquivos.values() if not x["trashed"]])
        # pelo teclado o foco segue no botão que se tocou
        self.pg.focus('#google [data-v="tarefas"]')
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector('#google [data-v="tarefas"][aria-pressed="true"]')
        self.assertEqual(self.pg.evaluate("document.activeElement.dataset.v"), "tarefas")

    def test_so_as_listas_dos_apps_que_a_casa_tem(self):
        self.os_apps(S, "resolvia")
        self.ligada()
        self.cartao()
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google .chip')].map(b => b.innerText.trim())"), ["Tarefas"])
        self.assertEqual(self.pg.locator("#google-blocos").count(), 0, "sem o MemorIA, sem os blocos")

    def test_sem_app_nenhum(self):
        self.ligada()
        self.cartao()
        self.ve("#google .campo", "Nenhum app ligado tem uma lista.")
        self.assertEqual(self.pg.locator("#google .chip").count(), 0)

    def test_os_blocos_do_memoria(self):
        self.os_apps(S)
        self.ligada("bloco:b1")
        falha = [True]
        def blocos(route):
            route.fulfill(status=502, json={"erro": "O MemorIA não respondeu agora. Tente de novo."}) if falha.pop() else route.continue_()
        self.casa["memoria"]["resumo"] = {"blocos": [{"id": "b2", "nome": "Receitas da Carla <3", "folhas": 1}]}  # o Mercado foi arquivado lá
        S.PLAN.escolhas()
        self.cartao(antes=lambda pg: pg.route("**/api/google/blocos", blocos))
        # não veio a lista: os marcados seguem à vista (dá para desmarcar)
        self.assertEqual(self.marcados("Blocos do MemorIA"), ["Mercado"])
        self.assertNotIn("Um documento para cada.", self.ve("#google-blocos", "O MemorIA não respondeu agora.", "Tentar de novo"))  # e diz que faltam os outros
        falha.append(False)
        self.pg.click("#google-blocos button:not(.chip)")
        self.pg.wait_for_selector('#google [data-v="bloco:b2"]')
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google-blocos .chip')].map(b => b.innerText.trim())"), ["Receitas da Carla <3", "Mercado"], "o que saiu de lá fica no fim")
        self.ve("#google-blocos", "Um documento para cada.")
        self.tocar_lista("bloco:b2")
        self.pg.wait_for_function("document.querySelectorAll('#google-arquivos li').length === 2")
        self.assertEqual(self.marcados("Blocos do MemorIA"), ["Receitas da Carla <3", "Mercado"])
        self.assertEqual(self.linhas()[1], ["Receitas da Carla <3", "Atualizado hoje às 15:00"])
        self.tocar_lista("bloco:b1")
        self.pg.wait_for_function("document.querySelectorAll('#google-blocos .chip').length === 1")

    def test_os_blocos_que_nao_vieram(self):
        self.os_apps(S)
        self.ligada()
        falha = [False, True]
        def blocos(route):
            route.fulfill(status=502, json={"erro": "O MemorIA não respondeu agora. Tente de novo."}) if falha.pop() else route.fulfill(json={"blocos": []})
        self.cartao(antes=lambda pg: pg.route("**/api/google/blocos", blocos))
        self.ve("#google-blocos", "O MemorIA não respondeu agora.", "Tentar de novo")
        self.pg.click('#google-blocos [data-a="tentar"], #google-blocos button')
        self.ve("#google-blocos", "Nenhum bloco.")

    def test_procurando_os_blocos(self):
        self.os_apps(S)
        self.ligada()
        self.cartao(antes=lambda pg: pg.route("**/api/google/blocos", lambda route: None))  # a resposta que não chega
        self.ve("#google-blocos", "Procurando os blocos…")

    def test_o_tempo_e_o_horario(self):
        self.os_apps(S)
        self.ligada("tarefas")
        self.cartao()
        grupo = '#google [data-a="google-cada"]'
        self.assertEqual(self.pg.evaluate("s => [...document.querySelectorAll(s)].map(b => [b.innerText.trim(), b.getAttribute('aria-checked')])", grupo),
                         [["Todo dia", "true"], ["Toda semana", "false"], ["Só quando eu pedir", "false"], ["Outro", "false"]])
        self.assertEqual((self.pg.input_value("#google-hora"), self.texto(".campo:has(> #google-hora) .dica")), ("06:00", "Próxima vez: amanhã às 06:00."))
        self.pg.select_option("#google-hora", "21:30")
        self.aviso("As planilhas atualizam às 21:30")
        self.ve(".campo:has(> #google-hora)", "Próxima vez: hoje às 21:30.")
        self.pg.click(grupo + '[data-v="7"]')
        self.aviso("As listas atualizam toda semana")
        self.assertEqual(self.plan.escolhas()["cada"], 7)
        # o Outro: só abre o campo; fora do limite, diz e não grava
        self.pg.click(grupo + '[data-v="outro"]')
        self.pg.fill("#tempo-google_cada", "400")
        self.pg.click("#tempo-google_cada-ok")
        self.aviso("De 1 a 365 dias.")
        self.assertEqual(self.plan.escolhas()["cada"], 7)
        self.pg.fill("#tempo-google_cada", "10")
        self.pg.click("#tempo-google_cada-ok")
        self.aviso("As listas atualizam a cada 10 dias")
        self.assertEqual((self.plan.escolhas()["cada"], self.pg.input_value("#tempo-google_cada")), (10, "10"))
        self.assertEqual(self.texto(".campo:has(> #google-hora) .dica"), "Próxima vez: hoje às 21:30.", "a primeira é a de hoje; as outras, de 10 em 10 dias")
        self.plan._gravar_estado(dict(self.plan.estado(), volta="2026-12-25"))
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.ve(".campo:has(> #google-hora)", "Próxima vez: 04/01 às 21:30.")
        # só quando eu pedir: sem horário
        self.pg.click(grupo + '[data-v="0"]')
        self.aviso("As listas atualizam só quando você pedir")
        self.assertEqual((self.plan.escolhas()["cada"], self.pg.locator("#google-hora").count()), (0, 0))
        self.pg.click(grupo + '[data-v="1"]')
        self.aviso("As listas atualizam todo dia")

    def test_o_f4_salva_o_numero_de_dias(self):
        """O F4 toca no botão verde: com o Outro aberto, é o Salvar dele, e não o Atualizar agora."""
        self.os_apps(S)
        self.ligada("tarefas")
        self.cartao()
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.click('#google [data-a="google-cada"][data-v="outro"]')
        self.pg.fill("#tempo-google_cada", "5")
        with mock.patch.object(self.plan, "pedir") as pedir:
            self.pg.keyboard.press("F4")
            self.aviso("As listas atualizam a cada 5 dias")
        self.assertEqual((self.plan.escolhas()["cada"], pedir.called), (5, False))

    def test_atualizar_agora_e_a_volta_sozinha(self):
        """Enquanto o Google recebe, a linha diz Atualizando…, o botão espera, e a tela relê sozinha até acabar."""
        self.os_apps(S)
        self.ligada("tarefas", "compras")
        self.cartao()
        depois = []
        with mock.patch.object(self.plan, "fundo", depois.append):
            self.pg.click('[data-a="google-atualizar"]')
            self.pg.wait_for_selector('[data-a="google-atualizar"][disabled]')
        self.assertEqual((self.linhas(), self.texto('[data-a="google-atualizar"]')), ([["Lista de compras", "Atualizando…"], ["Tarefas", "Atualizando…"]], "Atualizando…"))
        depois[0]()
        self.pg.wait_for_selector('[data-a="google-atualizar"]:not([disabled])', timeout=15000)
        self.assertEqual(self.linhas(), [["Lista de compras", "Atualizada hoje às 15:00"], ["Tarefas", "Atualizada hoje às 15:00"]])

    def test_cada_erro_com_o_proximo_passo(self):
        self.os_apps(S)
        self.ligada("lancamentos", "compras", "tarefas", "bloco:b1")
        por_nome, ids = {a["name"]: a for a in self.g.arquivos.values()}, {a["name"]: i for i, a in self.g.arquivos.items()}
        por_nome["Casa — Tarefas"]["trashed"] = por_nome["Casa — Mercado"]["trashed"] = True
        self.plan.pedir(["tarefas", "bloco:b1"])
        self.casa["economia"]["lista"] = (400, "Falta a <b>lista</b>.")
        self.g.erros = [(200, {"id": ids["Casa — Lançamentos"], "trashed": False}), (403, DESLIGADA)]
        self.plan.pedir(["lancamentos", "compras"])
        self.cartao()
        linhas = {x[0]: x[1:] for x in self.linhas()}
        self.assertEqual(linhas["Tarefas"], ["Atualizada hoje às 15:00", "Não achei a planilha de antes: esta é nova."])
        self.assertEqual(linhas["Mercado"], ["Atualizado hoje às 15:00", "Não achei o documento de antes: este é novo."])
        self.assertIn("Falta a <b>lista</b>.", linhas["Lista de compras"][1], "o texto do app, escapado")
        self.assertIn("Ativar a API", linhas["Lançamentos"][1])
        self.assertEqual(self.pg.get_attribute("#google-arquivos small.erro a", "href"), "https://console.cloud.google.com/flows/enableapi?apiid=sheets.googleapis.com")
        self.assertEqual(self.pg.locator('#google-arquivos a.btn').count(), 4, "com erro, a de antes abre do mesmo jeito")
        self.contraste("#google-arquivos small", "#google-arquivos small.erro", "#google .dica", "#google .status", "#google .chip")
        # o Google fora do ar: vai sozinho na próxima volta
        self.casa["economia"]["lista"] = "Lista de compras vazia."
        self.g.erros = [(503, {}), (503, {}), (503, {}), (503, {}), (503, {}), (503, {})]
        self.pg.click('[data-a="google-atualizar"]')
        self.pg.wait_for_function("/Tento de novo sozinho\\./.test(document.querySelector('#google-arquivos').innerText)")

    def test_sair_da_conta(self):
        self.os_apps(S)
        self.ligada("tarefas")
        self.cartao()
        self.pg.click('[data-a="google-sair"]')
        self.aviso("Você saiu da conta. As planilhas continuam no Drive.")
        self.pg.wait_for_selector("#f-g-end")
        self.assertEqual((self.conta.publico()["conectado"], self.plan.escolhas()["listas"]), (False, ["tarefas"]), "as escolhas ficam")
        self.assertEqual(len([a for a in self.g.arquivos.values() if not a["trashed"]]), 1)
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.locator('[data-a="ir-google"]').count(), 0, "saiu porque quis: nenhum aviso")


class LoginVencido(DaTela):
    LINHA = "As planilhas do Google pararam: entre com o Google de novo."

    def vencida(self):
        self.os_apps(S)
        self.ligada("tarefas")
        self.conta._venceu()

    def test_na_conversa_e_no_cartao(self):
        self.vencida()
        self.abrir()
        self.assertEqual(self.texto('[data-a="ir-google"]'), self.LINHA)
        self.contraste('[data-a="ir-google"]')
        self.pg.evaluate("localStorage.setItem('correria-fechadas', JSON.stringify(['Conta do Google']))")
        self.recarregar()  # com o cartão fechado neste aparelho, ele abre
        self.pg.click('[data-a="ir-google"]')
        self.pg.wait_for_selector("#google:not(.fechada) .status.erro")
        self.assertIn("Entre com o Google de novo", self.texto("#google .status.erro"))
        self.assertLess(self.pg.evaluate("document.querySelector('#google').getBoundingClientRect().top"), 400, "já no cartão")
        for t in ("Ative o Google Planilhas", "redirect_uri_mismatch"):
            self.assertNotIn(t, self.texto("#google .yt-saiba"), "já funcionou uma vez")
        # entrou de novo: a linha some e as listas seguem na mesma planilha
        with self.pg.context.expect_page() as nova:
            self.pg.click('[data-a="google-login"]')
        nova.value.wait_for_url("https://accounts.google.com/**")
        self.pg.fill("#f-g-end", self.g.consentir(nova.value.url))
        nova.value.close()
        self.pg.click('[data-a="google-concluir"]')
        self.aviso("Conta do Google conectada")
        self.pg.wait_for_selector("#google-arquivos li")
        self.assertEqual(len([a for a in self.g.arquivos.values() if a["name"] == "Casa — Tarefas"]), 1)
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.locator('[data-a="ir-google"]').count(), 0)

    def test_nos_graficos_e_sumir_com_a_chave_desligada(self):
        self.vencida()
        self.abrir()
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector('[data-a="ir-google"]')
        S.salvar_config({"planilhas_on": False})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.locator('[data-a="ir-google"]').count(), 0, "desligada, não pede nada")

    def test_fora_da_tela_cheia(self):
        self.vencida()
        self.abrir()
        self.pg.evaluate("() => { window.CORRERIA_TESTE.S.cheia = true; window.CORRERIA_TESTE.render(); }")
        self.assertEqual(self.pg.locator('#app [data-a="ir-google"]').count(), 0)


class PedidoDeConexao(DaTela):
    """O pedido «… quer se conectar» numa conversa longa: a tela abre no fim, e ele ficava no alto, fora da vista."""
    MSGS = [{"papel": "eu" if i % 2 == 0 else "ia", "texto": f"Pergunta {i // 2 + 1}: quanto gastei no mercado?" if i % 2 == 0 else "Você gastou *R$ 245,90* no Mercado Sol.", "em": "2026-12-25T14:00:00-03:00"}
            for i in range(24)]
    ONDE = """() => { const c = s => document.querySelector(s).getBoundingClientRect(), p = c('[data-a="ir-mcp"]'), m = [...document.querySelectorAll('.ch-msg')].pop().getBoundingClientRect(), t = c('#ch-txt');
      return { acima: p.top - m.bottom, abaixo: t.top - p.bottom, noAlto: p.top, embaixo: innerHeight - p.bottom }; }"""

    def conversa(self, msgs, pedidos, **kw):
        def antes(pg):
            self.trocar("**/api/conversa", lambda j: j.update(mensagens=msgs, conversa="c1"), pg)
            self.trocar("**/api/estado", lambda e: e["mcp"].update(ligado=True, pedidos=list(pedidos)), pg)
        self.abrir(antes=antes, **kw)

    def test_a_vista_entre_a_ultima_mensagem_e_a_caixa(self):
        for larg, alt in ((390, 844), (320, 700), (1280, 800)):
            self.conversa(self.MSGS, [PEDIDO], largura=larg, altura=alt)
            self.pg.wait_for_selector('[data-a="ir-mcp"]')
            self.pg.wait_for_timeout(300)
            self.assertEqual(self.texto('[data-a="ir-mcp"]'), "Claude quer se conectar")
            r = self.pg.evaluate(self.ONDE)
            self.assertGreaterEqual(r["acima"], 0, f"{larg}: embaixo da última mensagem, sem cobrir")
            self.assertGreaterEqual(r["abaixo"], 0, f"{larg}: acima da caixa de escrever")
            self.assertGreater(min(r["noAlto"], r["embaixo"]), 0, f"{larg}: à vista")
            self.pg.close()

    def test_o_que_chega_com_a_conversa_aberta(self):
        """Ela está lendo no meio da conversa e uma IA pede: a tela traz o pedido à vista, e ele some quando alguém responde."""
        pedidos = []
        self.conversa(self.MSGS, pedidos)
        self.pg.wait_for_selector(".ch-msg")
        self.pg.evaluate("document.querySelector('#ch-lista').scrollTop = 0; scrollTo(0, 0)")
        pedidos.append(PEDIDO)
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('[data-a="ir-mcp"]')
        self.pg.wait_for_timeout(400)
        r = self.pg.evaluate(self.ONDE)
        self.assertGreater(min(r["noAlto"], r["embaixo"]), 0, r)
        pedidos.clear()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('[data-a="ir-mcp"]', state="detached")

    def test_na_tela_cheia(self):
        """A Conversa abre no tamanho provisório, e o painel diz o dela, menor: a lista volta ao fim, com o pedido à vista."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.97.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)

        def antes(pg):
            self.trocar("**/api/conversa", lambda j: j.update(mensagens=self.MSGS, conversa="c1"), pg)
            self.trocar("**/api/estado", lambda e: e["mcp"].update(ligado=True, pedidos=[PEDIDO]), pg)
            pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=test_tela.Tela.PAINEL_FALSO, content_type="text/html"))
            pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.abrir(antes=antes, largura=1440, altura=900)
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia.cab-painel.recolhida #painel", state="attached")
        self.pg.frame_locator("#painel").locator("#conv").click()
        self.pg.wait_for_selector("body.cab-painel:not(.recolhida):not(.espera-lugar) #ch-txt")
        self.pg.wait_for_function("() => { const l = document.querySelector('#ch-lista'); return l.scrollHeight - l.scrollTop - l.clientHeight < 2; }")
        r = self.pg.evaluate(self.ONDE)
        self.assertGreaterEqual(min(r["acima"], r["abaixo"]), 0, r)
        # 1.169.0: o lugar encolhe com a Conversa aberta (as Anotações embaixo, o YouTube em cima): a lista segue no fim
        lugar = "h => parent.postMessage({painel: 'lugar', x: 900, y: 70, w: 500, h}, location.origin)"
        alta = "() => document.querySelector('#ch-lista').clientHeight"
        antes, fr = self.pg.evaluate(alta), next(f for f in self.pg.frames if "hassio_ingress" in f.url)
        fr.evaluate(lugar, 420)
        self.pg.wait_for_function("a => { const l = document.querySelector('#ch-lista'); return l.clientHeight < a && l.scrollHeight - l.scrollTop - l.clientHeight < 2; }", arg=antes)
        r = self.pg.evaluate(self.ONDE)
        self.assertGreaterEqual(min(r["acima"], r["abaixo"]), 0, r)
        # quem subiu para ler fica onde estava
        self.pg.evaluate("() => new Promise(r => { const l = document.querySelector('#ch-lista'); l.addEventListener('scroll', () => requestAnimationFrame(r), { once: true }); l.scrollTop = 200; })")
        antes = self.pg.evaluate(alta)
        fr.evaluate(lugar, 600)
        self.pg.wait_for_function("a => document.querySelector('#ch-lista').clientHeight > a", arg=antes)
        self.pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        self.assertEqual(self.pg.evaluate("document.querySelector('#ch-lista').scrollTop"), 200)

    def test_sem_mensagens_segue_no_alto(self):
        self.conversa([], [PEDIDO])
        self.pg.wait_for_selector('[data-a="ir-mcp"]')
        self.assertTrue(self.pg.evaluate("document.querySelector('[data-a=\"ir-mcp\"]').getBoundingClientRect().top < document.querySelector('.ch-ex, .ch-sug, #ch-lista').getBoundingClientRect().top + 60"))


class OLinkNaConversa(DaTela):
    def test_abre_com_um_toque(self):
        """A planilha e o documento da casa viram um link com nome; outro endereço continua escrito."""
        planilha, doc = "https://docs.google.com/spreadsheets/d/arquivo-inventado-1/edit#gid=1", "https://docs.google.com/document/d/arquivo-inventado-2/edit"
        msgs = [{"papel": "ia", "texto": f"Tarefas: em dia, com 3 linhas. {planilha}\n\n- Mercado: {doc}\n\nhttps://docs.google.com.exemplo.com/document/d/x/edit", "em": "2026-12-25T14:00:00-03:00"}]
        self.abrir(antes=lambda pg: self.trocar("**/api/conversa", lambda j: j.update(mensagens=msgs, conversa="c1"), pg))
        self.pg.wait_for_selector(".ch-msg a")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('.ch-msg a')].map(a => [a.innerText, a.href, a.target, a.rel.includes('noopener')])"),
                         [["Abrir no Google", planilha, "_blank", True], ["Abrir no Google", doc, "_blank", True]])
        self.assertIn("docs.google.com.exemplo.com", self.texto(".ch-msg"))


class DeOutroSite(DaTela):
    def test_o_formulario_de_um_site_nao_chega(self):
        """O navegador de verdade: a página de um site manda um formulário ao painel, como dá para fazer no Chrome virtual."""
        self.abrir()
        campo = '{"planilhas_on": true, "x": "'
        self.pg.context.route("https://site.exemplo/**", lambda r: r.fulfill(content_type="text/html", body=f"""<form method="post" enctype="text/plain" action="{self.url.rstrip('/')}/api/config">
            <input type="hidden" name='{campo}' value='"}}'><button>Ver a foto</button></form>"""))
        self.pg.goto("https://site.exemplo/")
        with self.pg.expect_navigation() as foi:
            self.pg.click("button")
        self.assertEqual((foi.value.status, S.ler_config()["planilhas_on"]), (403, False))

    def test_nem_por_um_nome_que_aponta_para_a_maquina(self):
        """O dono de um site aponta um nome dele para o 127.0.0.1. Em http, o navegador não diz de onde o pedido partiu: a porta fechada
        à própria máquina é que segura."""
        nav = self.pw.chromium.launch(args=["--host-resolver-rules=MAP painel.exemplo 127.0.0.1"])
        self.addCleanup(nav.close)
        pg, vieram = nav.new_page(), []
        pg.route("http://site.exemplo/**", lambda r: r.fulfill(content_type="text/html", body=f"""<form method="post" enctype="text/plain" action="http://painel.exemplo:{self.url.rstrip('/').rsplit(':', 1)[1]}/api/config">
            <input type="hidden" name='{{"planilhas_on": true, "x": "' value='"}}'><button>Ver a foto</button></form>"""))
        pg.on("request", lambda r: vieram.append(r) if r.method == "POST" else None)
        pg.goto("http://site.exemplo/")
        with mock.patch.object(S, "DEV", False), pg.expect_navigation() as foi:
            pg.click("button")
        self.assertNotIn("sec-fetch-site", vieram[0].all_headers(), "o navegador não avisa: a tranca do cabeçalho não veria")
        self.assertEqual((foi.value.status, S.ler_config()["planilhas_on"]), (403, False))


class OsOutrosTextos(DaTela):
    def test_o_que_o_exportar_e_o_comecar_do_zero_dizem(self):
        self.abrir()
        self.opcoes("dados")
        self.ve("#exportar .lead", "O Gemini Notebook e a Conta do Google, você liga de novo.")
        zero = "A Conta do Google sai, e as planilhas continuam no seu Drive."
        self.assertNotIn(zero, self.texto("#app"))
        S.salvar_config({"planilhas_on": True})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("dados")
        self.ve("#app", zero)

    def test_os_passos_do_gemini_notebook(self):
        S.salvar_config({"notebook_on": True})
        self.cartao()
        passos = self.pg.evaluate("[...document.querySelectorAll('#notebook .yt-saiba li')].map(x => x.innerText.trim())")
        self.assertEqual([p.split(" ")[0] for p in passos], ["Abra", "No", "Cole"])
        self.assertIn("Modo pessoal", passos[1])
        # o Ative vem com o login, depois do Salvar: o projeto só existe depois do Modo pessoal
        S.NB.salvar_cliente(CID, SEGREDO)
        self.recarregar()
        self.opcoes("apps")
        self.pg.wait_for_selector("#f-nb-end")
        passos = self.pg.evaluate("[...document.querySelectorAll('#notebook .yt-saiba li')].map(x => x.innerText.trim())")
        self.assertEqual([p.split(" ")[0] for p in passos], ["Ative", "Toque", "No"])
        ativar = '#notebook .yt-saiba a[href="https://console.cloud.google.com/flows/enableapi?apiid=notebook.googleapis.com"]'
        self.assertEqual(self.pg.locator(ativar).count(), 1)
        # 1.169.0: quem pulou o Ative entra na conta, e o Google nega a lista: os passos voltam, com o link, até ela vir
        falha = [False, True]
        def notebooks(route):
            route.fulfill(status=502, json={"erro": "O Google negou: confira se a API do Gemini Notebook está ativada no projeto do Google Cloud."}) if falha.pop() else route.fulfill(json={"notebooks": [{"id": "n1", "nome": "Casa"}]})
        self.pg.route("**/api/notebook/notebooks", notebooks)
        self.trocar("**/api/estado", lambda e: e["notebook"].update(conectado=True, notebook={}), self.pg)
        self.recarregar()
        self.opcoes("apps")
        self.ve("#notebook", "Conectado · escolha o notebook")
        self.assertEqual(self.pg.locator(ativar).count(), 0)
        self.pg.click('[data-a="nb-lista"]')
        self.ve("#notebook .yt-saiba", "Ative a API do Gemini Notebook no mesmo projeto.", "Toque em Ver meus notebooks.")
        self.assertEqual(self.pg.locator(ativar).count(), 1)
        self.pg.click('[data-a="nb-lista"]')
        self.ve("#nb-lista", "Casa")
        self.assertEqual(self.pg.locator(ativar).count(), 0)

    def test_a_regua(self):
        """O cartão em cada estado com nomes de 60 letras, em 320, 390 e 1280 px, nos dois temas."""
        self.os_apps(S)
        self.ligada("lancamentos", "compras", "resumo", "bloco:b2")
        self.casa["economia"]["lista"] = (400, "Falta a lista.")
        self.plan.pedir(["compras"])
        self.plan.quando({"cada": 10})
        vai = """(e) => { const C = window.CORRERIA_TESTE, S = C.S; S.tela = 'opcoes'; S.aba = 'apps'; if (e) Object.assign(S.e.google.conta, e); C.render(); document.querySelector('#google').scrollIntoView(); }"""
        estados = (("com as listas", None), ("falta entrar", {"conectado": False}), ("venceu", {"conectado": False, "vencido": "O login do Google venceu. Entre com o Google de novo."}),
                   ("os passos", {"conectado": False, "vencido": "", "cliente": "", "tem_notebook": True}))
        telas = [(nome, lambda pg, e=e: (pg.evaluate(vai, e), pg.wait_for_selector("#google .sub-op"))) for nome, e in estados]
        erros = Regua(self.url, telas, pronto="#app .cab-bts, #lado", fora=["Ana", "Beto"], erro=False,
                      aceitos=[(r"^toque: .*uso-bar", "as 7 barras do Uso da IA dividem a largura do celular de 320 px")]).medir()
        self.assertEqual(erros, [], "\n" + "\n".join(erros))


if __name__ == "__main__":
    unittest.main()
