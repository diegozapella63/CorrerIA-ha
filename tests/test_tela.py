"""A tela do CorrerIA num Chromium (Playwright), com o servidor de verdade e a Meta e o GerencIA de mentira: configurar
o WhatsApp (o token nunca volta para a tela), o webhook, quem conversa, os apps, Conversar com a IA, as últimas mensagens,
o Sobre, o tema e o celular (390 px). Pessoas e números inventados (Ana, Beto)."""
import base64
import hashlib
import json
import os
import re
import secrets
import urllib.parse
import shutil
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from playwright.sync_api import sync_playwright

from tests.base import importar_servidor, AppFalso, MetaFalsa, ServidorFalso, ANA, apagar_pasta, remover, esperar_quadro
S = importar_servidor()
import rondas  # noqa: E402
import apps  # noqa: E402

TOKEN = "EAAtoken-de-teste-0000-1234"
RESPOSTA = ".ch-msg.ia .ch-bolha:not(.ch-pensando)"  # a resposta (o "pensando" também é uma bolha da IA)
# os botões do alto que ficam por cima do texto do título
NO_TITULO = """() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('.cab h1')); const t = r.getBoundingClientRect();
  return [...document.querySelectorAll('.cab-bts button')].filter(b => { const q = b.getBoundingClientRect();
    return q.width && q.left < t.right && q.right > t.left && q.top < t.bottom - 1 && q.bottom > t.top + 1; }).map(b => b.dataset.a); }"""


def sem_csp(nav):
    """Os testes de comportamento abrem as páginas sem a CSP do app (o bypass_csp do Playwright): o wait_for_function monta
    a espera dentro da página com o new Function, que o script-src 'self' recusa (1.107.10). Quem passa bypass_csp=False
    tem a CSP valendo: o test_a_csp_nao_recusa_nada abre as telas assim."""
    for nome in ("new_page", "new_context"):
        orig = getattr(nav, nome)
        setattr(nav, nome, lambda *a, _o=orig, **kw: _o(*a, **{"bypass_csp": True, **kw}))
    return nav


# 1.10.0: as 6 perguntas prontas com o GerencIA ligado
G6 = ["Quanto gastei este mês?", "O que vence esta semana?", "Qual é o meu patrimônio hoje?", "Quais contas faltam pagar este mês?", "Quanto sobrou este mês?", "Quanto rende a carteira por mês?"]


class Tela(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # cada coisa aberta sai no fim, na ordem contrária, também quando uma das seguintes falha ao abrir (addClassCleanup):
        # o navegador fechado leva a pasta temporária do perfil dele
        cls.meta = MetaFalsa()
        cls.addClassCleanup(cls.meta.fechar)
        cls.app = ServidorFalso({"/api/integracao/conversa": lambda h, c: (200, {"resposta": f"Você gastou **R$ 123,45**, {c['pessoa']['nome']}.\n\n- Mercado: R$ 100,00\n- Farmácia: R$ 23,45"})})
        cls.addClassCleanup(cls.app.fechar)
        cls.patches = [mock.patch.object(S, "GRAPH", cls.meta.url), mock.patch.object(S, "APPS", apps.Apps(S.SHARE_DIR, S.log, cache=0))]
        for p in cls.patches:
            p.start()
            cls.addClassCleanup(p.stop)
        # a fila do app (128): com a de fábrica (5), a página que pede muitos arquivos juntos levava uma conexão recusada no Windows
        with mock.patch.object(ThreadingHTTPServer, "request_queue_size", S._ServidorTela.request_queue_size):
            cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        cls.srv.daemon_threads = True
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.srv.server_close)
        cls.addClassCleanup(cls.srv.shutdown)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/"
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.nav = sem_csp(cls.pw.chromium.launch())
        cls.addClassCleanup(cls.nav.close)

    def setUp(self):
        for arq in (S.CONFIG_ARQ, S.CONVERSAS_ARQ, S.MCP_ARQ, S.USO.arquivo, S.CENTRAL.arq, S.CUSTOS.arq, S.MODELOS.arq):  # 1.131.0: a central e o custo
            remover(arq)  # o servidor de um teste anterior ainda pode tê-lo aberto (WinError 32)
        S.AUT.pedidos.clear()
        S.AUT.codigos.clear()
        S.PEDIDOS_IA.clear()  # 1.126.0: o Tamanho do pedido do Uso da IA, como o arquivo do uso
        apagar_pasta(S.SHARE_DIR)
        os.makedirs(S.SHARE_DIR)
        S.ESTADO.update(ultimo_webhook=None, assinatura_errada=None, verificado_em=None, conta=None, conta_em=None)
        S.FORA.update(em=None, ok=None, erro="", via="")
        S.TUNEL["em"] = None
        self.meta.pedidos.clear()
        self.app.pedidos.clear()
        self.erros = []
        S._gravar_tela("_", [])
        # 1.50.0: a Tela cheia e as Rondas começam desligadas (test_1_50_*); nos testes de antes, ligadas, como numa casa que já usava
        S.gravar_config({"cheia": True, "rondas_on": True, "quadros_on": True})  # 1.60.0: e os Quadros

    def abrir(self, tema="dark", espera="#ch-txt"):
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme=tema)
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.set_default_timeout(5000)
        self.pg.goto(self.url)
        self.pg.wait_for_selector(espera)  # abre na conversa (1.52.0: sem a IA, no Agora)
        self.addCleanup(lambda: self.assertEqual(self.erros, [], "nenhum erro na página"))

    def recarregar(self):
        """Recarrega a página. A entrada do histórico de um painel que acabou de fechar sai sozinha, um instante depois
        (1.31.3); recarregar nesse instante é cortado pelo navegador: tenta de novo."""
        for vez in range(3):
            try:
                return self.pg.reload()
            except Exception as e:  # noqa: BLE001
                if "ERR_ABORTED" not in str(e) or vez == 2:
                    raise
                self.pg.wait_for_timeout(150)

    def opcoes(self, aba=None):
        """O Mais (os três pontos no alto da conversa) e, nele, Configurações; aba: apps, whatsapp, mcp, dados ou aparencia."""
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.wait_for_selector(".abas")
        if aba:
            self.pg.click(f'.abas [data-v="{aba}"]')
            self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')

    def quadros(self):
        """1.60.0: Mais › Quadros (os quadros têm a tela deles, como as Rondas)."""
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-quadros"]')
        self.pg.wait_for_selector("#quadro-listas")

    def texto(self, sel):
        return self.pg.inner_text(sel).strip()

    def caixa(self, sel, pg=None):
        """A caixa do elemento ({x, y, width, height}), esperando ele estar na tela e medindo de uma vez: um desenho que
        chega depois troca o elemento, e o bounding_box no meio da troca vinha None (com a suíte inteira)."""
        return (pg or self.pg).wait_for_function("""(s) => { const e = document.querySelector(s); if (!e) return null;
            const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && { x: b.x, y: b.y, width: b.width, height: b.height }; }""", arg=sel).json_value()

    def arrastar(self, alca, ate, acima=True):
        """1.68.0 (PADROES.md, «Mudar a ordem é arrastar e soltar»): segura a alça (o .grip) e solta na borda de cima (ou de
        baixo) da linha `ate`, pelo mouse (o ponteiro, como o dedo)."""
        self.pg.locator(ate).scroll_into_view_if_needed()  # o mouse só alcança o que está à vista
        self.pg.locator(alca).scroll_into_view_if_needed()
        a, b = self.pg.locator(alca).bounding_box(), self.pg.locator(ate).bounding_box()
        x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] / 2
        self.pg.mouse.move(x, y)
        self.pg.mouse.down()
        self.pg.mouse.move(x, b["y"] + 2 if acima else b["y"] + b["height"] - 2, steps=8)
        self.pg.mouse.up()

    def frame_do_painel(self):
        """O quadro do painel da CronologIA de mentira, já carregado (ele chega um pouco depois do body.cheia)."""
        self.pg.frame_locator("#painel").locator("body").wait_for(state="attached")
        return esperar_quadro(self.pg, lambda u: "hassio_ingress" in u)

    def aviso(self, esperado):
        self.pg.wait_for_function("t => document.querySelector('#toast').classList.contains('on') && document.querySelector('#toast .toast-t').textContent === t", arg=esperado)

    def publicar_app(self):
        os.makedirs(os.path.join(S.SHARE_DIR, "gerencia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w") as f:
            json.dump({"app": "gerencia", "nome": "GerencIA", "assunto": "finanças da casa", "rota": "/api/integracao/conversa",
                       "url": self.app.url, "chave": "chave-" + "x" * 30, "versao": "1.37.0", "anexos": ["application/pdf", "image/jpeg", "image/png"]}, f)

    # ------------------------------------------------------------------------------------------------
    def test_vamos_comecar_sem_ia(self):
        """1.162.0: sem nenhuma IA, o passo é ela: o Escolher a IA leva ao cartão dela, também com um app ligado."""
        self.abrir()
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.e.ias = { lista: [] }; T.S.e.ia = { simulada: false }; T.render(); }")
        self.assertEqual([self.texto("#comeco h2"), self.texto("#comeco .lead"), self.texto("#comeco .btn.pri")], ["Vamos começar", "Escolha a IA que vai responder aqui.", "Escolher a IA"])
        self.assertEqual(self.pg.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
        self.pg.click("#comeco .btn.pri")
        self.assertEqual(self.pg.evaluate("[window.CORRERIA_TESTE.S.tela, window.CORRERIA_TESTE.S.aba]"), ["opcoes", "apps"])

    def test_comeca_pedindo_a_configuracao(self):
        self.abrir()
        self.assertEqual(self.texto(".cab h1"), "Conversa")
        # 1.158.0: os passos (o botão Configurações abria as do próprio CorrerIA, onde não há o que ligar), e a caixa de
        # pergunta apagada: sem nenhum app nem a casa, ninguém responde
        # 1.162.0 (o começo igual nos 8 apps): no cartão «Vamos começar», que não dobra
        self.assertEqual([self.texto("#comeco h2"), self.texto("#comeco .lead")], ["Vamos começar", "Ligue um app da família para perguntar e pedir por aqui:"])
        self.assertEqual(self.pg.locator("#comeco .passos li").all_inner_texts(), ["Abra o app.", "Vá em Mais › Configurações › Integrações.", "Ligue o CorrerIA."])
        self.assertEqual(self.pg.locator("#comeco button, #comeco [data-dobra]").count(), 0)
        self.assertTrue(self.pg.is_disabled("#ch-txt") and self.pg.is_disabled("#ch-pri"))
        self.assertEqual(self.pg.get_attribute("#ch-txt", "placeholder"), "Ligue um app para perguntar")
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.e.casa = { ligado: true, disponivel: true }; T.render(); }")
        self.assertFalse(self.pg.is_disabled("#ch-txt") or self.pg.is_disabled("#ch-pri"), "com a casa ligada, a Conversa responde sem nenhum app")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.wait_for_selector(".abas")
        self.assertEqual(self.texto(".cab-tela h1"), "Configurações")
        self.assertEqual(self.pg.locator(".abas button").all_inner_texts(), ["Integrações", "WhatsApp", "MCP", "Dados", "Aparência", "Opções"])
        self.assertEqual(self.texto(".abas .on"), "Integrações", "começa em Integrações (1.14.0: antes, Apps)")
        self.pg.click('.abas [data-v="whatsapp"]')
        self.assertEqual(self.pg.locator(".sync").count(), 0, "0.16.1: sem o \"Falta terminar a configuração\" no alto (o cartão já diz)")
        # 0.17.0: o WhatsApp liga e desliga como o conector MCP; desligado de início (nada configurado), só a chave
        self.assertIn("As pessoas da casa conversam com os apps pelo WhatsApp.", self.texto("#whatsapp"))  # 1.54.0: o que faz, sem «Desligado»
        self.assertNotRegex(self.texto("#whatsapp"), "Ligad|Desligad")
        self.assertEqual(self.pg.locator("#f-numero, #webhook, #pessoas, #mensagens").count(), 0, "desligado: sem os campos nem as outras seções")
        self.pg.click('[data-a="whatsapp"]')
        self.aviso("WhatsApp ligado")
        self.assertTrue(S.ler_config()["whatsapp"])
        self.assertEqual(self.pg.locator("#whatsapp .sub-box #f-numero").count(), 1, "ligado: os campos no quadro embaixo da chave")
        self.assertEqual(self.pg.locator('[data-a="salvar"]').count(), 0, "0.17.0: sem o botão Salvar (cada campo se salva sozinho)")
        self.assertEqual(self.texto("#whatsapp .status"), "Falta configurar: o ID do número, o token e a chave secreta.")
        self.assertTrue(self.pg.is_disabled('[data-a="conferir"]'), "sem configurar, nada a conferir")
        self.assertEqual(self.pg.locator('[data-a="ligado"]').count(), 0)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela no celular")

    def test_salvar_confere_com_a_meta_e_o_token_nao_volta(self):
        S.salvar_config({"whatsapp": True})
        self.abrir()
        self.opcoes("whatsapp")
        # 0.17.0: cada campo se salva ao sair dele; com os três, confere com a Meta sozinho
        self.pg.fill("#f-numero", MetaFalsa.NUMERO_ID)
        self.pg.press("#f-numero", "Tab")
        self.aviso("Salvo")
        self.pg.fill("#f-token", TOKEN)
        self.pg.press("#f-token", "Tab")
        self.aviso("Salvo")
        self.pg.fill("#f-segredo", "segredo-do-app-123")
        self.pg.press("#f-segredo", "Tab")
        self.aviso("Conferido com a Meta")
        self.assertEqual(self.texto("#whatsapp .status"), "+55 11 4000-0000 · CorrerIA Code")
        self.assertEqual(self.pg.input_value("#f-token"), "", "o campo volta vazio")
        self.assertEqual(self.pg.get_attribute("#f-token", "placeholder"), "••••1234 · cole outro para trocar")
        self.assertNotIn(TOKEN, self.pg.content(), "o token nunca aparece")
        self.assertEqual(S.ler_config()["token"], TOKEN)
        self.assertEqual(self.pg.get_attribute("#f-token", "type"), "password")

    def test_erro_da_meta_aparece(self):
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": "segredo-do-app-123"})
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}"] = (401, {"error": {"code": 190, "message": "x"}})
        self.addCleanup(self.meta.rotas.__setitem__, f"/{MetaFalsa.NUMERO_ID}", (200, {"display_phone_number": "+55 11 4000-0000", "verified_name": "CorrerIA Code"}))
        self.abrir()
        self.opcoes("whatsapp")
        self.assertEqual(self.texto("#whatsapp .status"), "Configurado. Toque em Conferir para testar com a Meta.")
        self.pg.click('[data-a="conferir"]')
        self.aviso("O token do WhatsApp venceu ou está errado. Gere um token que não vence (Usuário do sistema) e cole de novo.")

    def test_pausar(self):
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": "segredo-do-app-123"})
        self.abrir()
        self.opcoes("whatsapp")
        self.pg.click('[data-a="ligado"]')
        self.aviso("Respostas pausadas")
        self.assertFalse(S.ler_config()["ligado"])
        self.assertIn("A IA responde as mensagens que chegam.", self.texto("#whatsapp .sub-box .linha-sw"))
        self.assertEqual(self.pg.get_attribute('[data-a="ligado"]', "aria-checked"), "false")
        self.pg.click('[data-a="ligado"]')
        self.aviso("Respondendo")
        self.assertTrue(S.ler_config()["ligado"])

    def test_webhook_endereco_e_copiar(self):
        S.salvar_config({"whatsapp": True})
        self.abrir()
        self.opcoes("whatsapp")
        self.assertEqual(self.pg.locator("#f-url").count(), 0, "sem o endereço, nada para colar na Meta")
        v = S.ler_config()["verificacao"]
        self.assertEqual(self.pg.input_value("#f-verif"), v)
        self.pg.fill("#f-endereco", "casa-exemplo.duckdns.org:8443/webhook")
        self.pg.press("#f-endereco", "Tab")
        self.aviso("Endereço salvo")
        self.assertEqual(self.pg.input_value("#f-url"), "https://casa-exemplo.duckdns.org:8443/webhook")
        self.assertEqual(self.pg.input_value("#f-endereco"), "https://casa-exemplo.duckdns.org:8443")
        self.pg.click('[data-a="copiar"][data-v="f-url"]')
        self.pg.wait_for_function("['Copiado', 'Toque e segure no texto para copiar'].includes(document.querySelector('#toast').textContent)")
        self.assertIn("Sem certificado", self.texto("#webhook"))
        self.assertIn("A Meta não confirmou o endereço.", self.texto("#webhook"))
        self.pg.fill("#f-endereco", "https:// nada")
        self.pg.press("#f-endereco", "Tab")
        self.aviso("Endereço inválido. Ex.: https://casa-exemplo.duckdns.org:8443")

    def test_quem_conversa(self):
        S.salvar_config({"whatsapp": True})
        self.abrir()
        self.opcoes("whatsapp")
        self.assertEqual(self.pg.locator("#pessoas .pessoa b").all_inner_texts(), ["Ana", "Beto"])
        self.pg.fill('[data-pessoa="person.ana"]', "(11) 98765-0001")
        self.pg.press('[data-pessoa="person.ana"]', "Tab")
        self.aviso("Número salvo")
        self.assertEqual(self.pg.input_value('[data-pessoa="person.ana"]'), "+55 11 98765-0001")
        self.assertEqual(S.ler_config()["pessoas"], {"person.ana": ANA})
        self.pg.fill('[data-pessoa="person.beto"]', "123")
        self.pg.press('[data-pessoa="person.beto"]', "Tab")
        self.aviso("Número inválido. Use o código do país e o DDD: 55 11 99999-0000.")
        self.pg.fill('[data-pessoa="person.ana"]', "")
        self.pg.press('[data-pessoa="person.ana"]', "Tab")
        self.aviso("Número tirado")
        self.assertEqual(S.ler_config()["pessoas"], {})

    def test_audio_sem_fala_para_texto(self):
        """0.15.0: o áudio do WhatsApp na aba do WhatsApp, escrito por extenso (antes: "Áudio: ouve pela fala para texto")."""
        self.publicar_app()
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": "segredo-do-app-123"})
        with mock.patch.object(S.FALA, "status", return_value={"pronta": False, "sem_motor": True, "motivo": "O Home Assistant não tem fala para texto (Configurações › Assistentes de voz)."}):
            self.abrir()
            self.opcoes("apps")
            # 1.38.0: o Falar diz, no cartão dele (no dos apps, não mais), com o Como configurar; 1.137.1: só manda ver abaixo
            self.assertEqual(self.texto("#falar .status"), "Sem fala para texto · Veja abaixo como ligar.")
            self.assertIn("instale o app Whisper e aceite a integração", self.texto("#falar"))
            self.assertEqual(self.pg.locator("#apps .status").count(), 0)
            self.assertEqual(self.texto("#falar .como"), "Como configurar")
            self.pg.click('.abas [data-v="whatsapp"]')
            st = self.pg.locator("#whatsapp .status.manual").all_inner_texts()
            self.assertIn("Áudios do WhatsApp não viram texto. O Home Assistant não tem fala para texto (Configurações › Assistentes de voz).", st)

    def test_sem_app_explica(self):
        self.abrir()
        self.assertEqual(self.pg.locator(".ch-sug").count(), 0, "sem app, sem sugestões")
        self.opcoes("apps")
        self.assertIn("Nenhum app ligado. Em cada app, ligue Mais › Configurações › Integrações › CorrerIA.", self.texto("#apps"))
        # 1.15.0: todos os apps da família aparecem, cada um dizendo que está com a integração desligada
        nomes = [t.strip() for t in self.pg.locator("#apps .app-l.off b").all_inner_texts()]
        self.assertEqual(nomes, ["CronologIA", "EconomIA", "GerencIA", "InventarIA", "MemorIA", "OdisseIA", "ResolvIA"])
        # 1.50.0 (o dono: "não está muito evidente o que está ativo ou não"): Desligado ao lado do nome, embaixo de Desligados (7)
        self.assertEqual(set(self.pg.locator("#apps .app-l.off .app-st").all_inner_texts()), {"Desligado"})
        self.assertEqual(self.texto("#apps .apps-off-t"), "Desligados (7)", "o como ligar já está no aviso de cima")
        self.assertEqual(self.pg.locator("#apps .app-l.off .rot-ic svg").count(), 7, "cada um com o ícone")
        self.assertTrue(self.pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_apps_que_respondem(self):
        self.publicar_app()
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.texto("#apps .app-l b"), "GerencIA")
        self.assertEqual(self.texto("#apps h2"), "Apps")
        self.assertEqual(self.texto("#apps .app-l .le"), "A Conversa faz perguntas e manda fotos e PDF.")
        # 1.15.0: o ligado primeiro; os outros da família depois, desligados; 1.50.0: Ligado ou Desligado ao lado do nome
        linhas = self.pg.evaluate("[...document.querySelectorAll('#apps .app-l')].map(l => [l.querySelector('b').textContent, l.classList.contains('off'), l.querySelector('.app-st').textContent])")
        self.assertEqual([x[:2] for x in linhas], [["GerencIA", False], ["CronologIA", True], ["EconomIA", True], ["InventarIA", True], ["MemorIA", True], ["OdisseIA", True], ["ResolvIA", True]])
        self.assertEqual((linhas[0][2], {x[2] for x in linhas[1:]}), ("Ligado", {"Desligado"}))
        self.assertEqual(self.texto("#apps .apps-off-t"), "Desligados (6)\nLigue no app: Mais › Configurações › Integrações › CorrerIA.")
        ver = self.pg.evaluate("[...document.querySelectorAll('#apps .app-l')].map(l => [getComputedStyle(l.querySelector('.rot-ic')).opacity, getComputedStyle(l.querySelector('b')).color])")
        self.assertEqual((ver[0][0], {x[0] for x in ver[1:]}), ("1", {"0.55"}), "os desligados, com o ícone apagado")
        self.assertEqual(len({x[1] for x in ver[1:]} - {ver[0][1]}), 1, "1.165.0: e o nome em cinza, que dá para ler")
        self.assertEqual(self.pg.locator("#apps .status").count(), 0, "0.15.0: o áudio é do WhatsApp, fica na aba dele")
        self.assertEqual(self.pg.locator(".sync").count(), 0, "o estado do WhatsApp só na aba dele")

    def test_apps_com_ferramentas(self):
        app = AppFalso("CronologIA")
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "cronologia")
        self.abrir("light")
        self.opcoes("apps")
        self.assertEqual(self.texto("#apps .app-l .le"), "A Conversa consulta e muda.")
        self.assertEqual(self.pg.locator("#ia .status").all_inner_texts()[0], "Pronta para conversar · Usando a IA padrão do Home Assistant (simulada, fora do Home Assistant).", "0.16.0: na seção da IA")
        app.chave = "outra"
        S.APPS._ferr.clear()
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes()
        self.assertEqual(self.texto(".abas .on"), "Integrações", "a aba fica guardada")
        self.assertEqual(self.texto("#apps .app-l .le"), "O CronologIA recusou a chave. Confira se a opção do CorrerIA está ligada nele.")

    def test_falar_em_integracoes(self):
        """1.38.0 (o padrão da família): o cartão Falar depois da Memória da IA: Pronto para ouvir, a Fala para texto
        (Automático: nome) e o Verificar de novo; a Casa, integração própria, depois do Uso da IA."""
        app = AppFalso("CronologIA")
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "cronologia")
        S.salvar_config({"mcp": True})  # 1.56.0: com o conector MCP, o sensor do certificado vale e o cartão Sensores aparece
        self.abrir()
        self.opcoes("apps")
        ordem = self.pg.evaluate("[...document.querySelectorAll('#app section.card')].map(c => c.id)")
        self.assertEqual([x for x in ordem if x in ("apps", "ia", "memoria-ia", "falar", "uso", "casa", "sensores")],
                         ["apps", "ia", "memoria-ia", "falar", "uso", "casa", "sensores"], ordem)
        self.assertEqual(self.texto("#falar .status b"), "Pronto para ouvir")
        self.assertIn("Transcreve com Fala simulada (teste).", self.texto("#falar .status"))
        self.assertEqual([t.strip() for t in self.pg.locator("#f-fala option").all_inner_texts()],
                         ["Automático: Fala simulada (teste)", "Fala simulada (teste)", "Outra fala simulada"])
        self.assertEqual(self.pg.locator("#falar .como").count(), 0, "pronta: sem o Como configurar")
        self.pg.locator("#f-fala").evaluate("s => { s.value = 'stt.outra_simulada'; s.dispatchEvent(new Event('change', { bubbles: true })); }")
        self.pg.wait_for_function("document.querySelector('#falar .status') && document.querySelector('#falar .status').textContent.includes('Outra fala simulada')")
        self.assertEqual(S.ler_config()["fala"], "stt.outra_simulada")
        self.pg.locator("#falar [data-a='fala-verificar']").click()
        self.aviso("Pronto para ouvir")  # 1.137.0: o aviso diz o resultado
        S.salvar_config({"fala": ""})

    def test_falar_pelo_gemini(self):
        """1.164.0: com a chave do Gemini, ele entra na Fala para texto; escolhido, a tela diz para onde vai o áudio."""
        app = AppFalso("CronologIA")
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "cronologia")
        c = S.ler_config()
        S.gravar_config(dict(c, gemini_chave="teste-gemini-chave-de-mentira_" + "x" * 14))
        self.addCleanup(lambda: S.gravar_config(dict(S.ler_config(), gemini_chave="", fala="")))
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.pg.locator("#f-fala option").last.inner_text().strip(), "Gemini API")
        self.assertEqual(self.pg.locator("#falar .campo .dica").count(), 0)
        self.pg.locator("#f-fala").evaluate("s => { s.value = 'correria.gemini'; s.dispatchEvent(new Event('change', { bubbles: true })); }")
        self.pg.wait_for_selector("#falar .campo .dica")
        self.assertIn("Transcreve com Gemini API.", self.texto("#falar .status"))
        self.assertEqual(self.texto("#falar .campo .dica"), "O áudio vai para o Google. No nível grátis, o Google usa o áudio para melhorar os produtos dele.")
        self.assertEqual(self.pg.locator("#f-lim-transcrever").input_value(), "100")
        self.assertEqual(self.pg.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)

    # ---- 0.16.0: a IA para conversar, como nos outros apps (fora do Home Assistant, duas de exemplo)
    def test_ia_para_conversar(self):
        """0.16.1: no padrão dos outros apps: o estado (verde quando está tudo certo), a caixa de seleção (a janela do app,
        selectsheet.js) e o Verificar de novo."""
        app = AppFalso("CronologIA")
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "cronologia")
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.texto("#ia h2"), "IA", "1.6.0: só IA, como nos outros apps")
        ordem = self.pg.evaluate("[...document.querySelectorAll('#app section.card')].map(c => c.id)")
        self.assertEqual(ordem.index("ia"), ordem.index("apps") + 1, f"logo depois dos apps, como nos outros: {ordem}")
        self.assertEqual(self.pg.evaluate("[getComputedStyle(document.querySelector('#ia .status'), '::before').backgroundColor, getComputedStyle(document.documentElement).getPropertyValue('--good').trim()]")[0] != "", True)
        self.assertEqual(self.pg.get_attribute("#ia .status", "class"), "status", "verde: tudo certo")
        self.assertEqual([t.strip() for t in self.pg.locator("#ia .campo > label").all_inner_texts()], ["Para conversar", "Para ler fotos e PDFs", "Para pesquisar na internet"])
        # 1.142.0: a de fotos só com as que leem foto (as outras, apagadas); a nota da pesquisa pela IA do Home Assistant
        self.assertEqual([t.strip() for t in self.pg.locator("#f-ia-fotos option").all_inner_texts()], ["Igual à de conversar", "IA de exemplo", "Outra IA (só texto)"])
        self.assertTrue(self.pg.locator('#f-ia-fotos option[value="ai_task.outra_ia"]').is_disabled())
        self.assertIn("Para pesquisar, a IA precisa da busca na web ligada no Home Assistant.", self.texto("#ia"))
        self.assertEqual([t.strip() for t in self.pg.locator("#f-ia-pesquisa option").all_inner_texts()], ["Igual à de conversar", "IA de exemplo", "Outra IA"])
        self.assertEqual([t.strip() for t in self.pg.locator("#f-ia option").all_inner_texts()], ["Padrão do Home Assistant", "IA de exemplo", "Outra IA"])
        self.assertEqual(self.pg.locator("#f-ia").evaluate("s => getComputedStyle(s).pointerEvents"), "none", "a janela do celular não abre: a do app")
        self.pg.locator("#f-ia").scroll_into_view_if_needed()  # 1.15.0: com todos os apps na lista, a IA fica mais abaixo
        bx = self.pg.locator("#f-ia").bounding_box()
        self.pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        self.pg.wait_for_selector(".ss-wrap.in .ss-sheet")
        self.assertEqual(self.texto(".ss-head b"), "IA para conversar")
        self.pg.click(".ss-opt >> text=Outra IA")
        self.pg.wait_for_function("document.querySelector('#f-ia') && document.querySelector('#f-ia').value === 'ai_task.outra_ia'")
        self.pg.wait_for_function("!document.querySelector('.ss-wrap')")
        self.assertEqual(S.ler_config()["ia_entidade"], "ai_task.outra_ia")
        self.assertIn("Usando Outra IA", self.texto("#ia .status"))
        bx = self.pg.locator("#f-ia-pesquisa").bounding_box()  # 1.6.0: a IA para pesquisar na internet
        self.pg.mouse.click(bx["x"] + bx["width"] / 2, bx["y"] + bx["height"] / 2)
        self.pg.wait_for_selector(".ss-wrap.in .ss-sheet")
        self.assertEqual(self.texto(".ss-head b"), "IA para pesquisar na internet")
        self.pg.click(".ss-opt >> text=IA de exemplo")
        self.pg.wait_for_function("document.querySelector('#f-ia-pesquisa') && document.querySelector('#f-ia-pesquisa').value === 'ai_task.ia_de_exemplo'")
        self.pg.wait_for_function("!document.querySelector('.ss-wrap')")
        self.assertEqual([S.ler_config()["ia_entidade"], S.ler_config()["ia_pesquisa"]], ["ai_task.outra_ia", "ai_task.ia_de_exemplo"])
        S.ESTADO["ia"] = {"ok": False, "erro": "A IA chegou ao limite de uso por agora. Tente de novo mais tarde.", "em": None, "nome": "Outra IA"}
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector("#ia .status.erro")
        self.assertEqual(self.texto("#ia .status"), "Outra IA · A IA chegou ao limite de uso por agora. Tente de novo mais tarde.", "1.158.0: qual IA e a frase")
        self.pg.click('#ia [data-a="ia-verificar"]')
        self.pg.wait_for_selector("#ia .status:not(.erro)")
        self.assertIsNone(S.ESTADO["ia"], "Verificar de novo esquece o erro da última chamada")
        S.salvar_config({"ia_entidade": "", "ia_pesquisa": ""})

    # ---- 0.17.0 (padrão da família): toda seção contrai e expande no cabeçalho; o aparelho lembra
    def test_secoes_contraem(self):
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.pg.get_attribute("#apps .rot", "aria-expanded"), "true")
        self.assertEqual(self.pg.locator("#apps .rot .dobra-ic svg").count(), 1, "a seta no canto")
        self.pg.click("#apps .rot h2")
        self.pg.wait_for_selector("#apps.fechada")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#apps > :not(.rot)')].filter(e => e.getClientRects().length).length"), 0, "fechada: só o cabeçalho")
        self.assertEqual(self.pg.get_attribute("#apps .rot", "aria-expanded"), "false")
        # 1.155.0 (o dono: "os cards devem ter uma altura padrão em TODOS os APPS"): fechado, 78 px por dentro mais a borda
        self.assertTrue(78 <= self.pg.evaluate("document.querySelector('#apps').getBoundingClientRect().height") <= 80.5)
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("apps")
        self.assertEqual(self.pg.locator("#apps.fechada").count(), 1, "o aparelho lembra")
        self.pg.click("#apps .rot")
        self.pg.wait_for_selector("#apps:not(.fechada)")

    # ---- 0.16.0 (padrão da família): ícones nas seções, nas linhas, nos campos, nos botões, nas abas e nos títulos
    def test_icones_em_tudo(self):
        self.publicar_app()
        S.salvar_config({"numero_id": "109876543210", "token": TOKEN, "segredo": "segredo-de-teste-1234", "endereco": "https://casa-exemplo.duckdns.org:8443", "mcp": True})
        self.abrir()
        # o Fechar tudo ganha o ícone e o nome do dobrartudo.js no quadro seguinte ao desenho (antes de pintar): confere depois dele
        confere = """async () => { await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
          const vis = e => e && e.getClientRects().length, ruins = [];
          for (const b of document.querySelectorAll('#app button, #app a.btn')) {
            if (!vis(b) || !b.textContent.trim() || b.querySelector('svg') || b.matches('.conv-abrir, .linha, .uso-bar, .tsw')) continue;
            ruins.push('botão sem ícone: ' + b.textContent.trim().slice(0, 30)); }
          for (const t of document.querySelectorAll('#app .linha-sw b, #app .campo > label, #app .lbl, #app section.card > .rot h2, #app h1'))
            if (vis(t) && !(t.querySelector('svg') || t.parentElement.querySelector(':scope > .rot-ic svg'))) ruins.push('título sem ícone: ' + t.textContent.trim().slice(0, 30));
          return ruins; }"""
        self.assertEqual(self.pg.evaluate(confere), [], "a conversa")
        self.opcoes()
        for aba in ("apps", "whatsapp", "mcp", "dados", "aparencia"):
            self.pg.click(f'.abas [data-v="{aba}"]')
            self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')
            self.assertEqual(self.pg.evaluate(confere), [], aba)
        self.assertEqual(self.pg.locator(".abas button svg").count(), self.pg.locator(".abas button").count(), "as abas com o ícone")
        # 1.155.0 (o dono, com o print das abas do InventarIA: "Abas sem icone"): o ícone também no celular
        self.assertNotEqual(self.pg.evaluate("getComputedStyle(document.querySelector('.abas button svg')).display"), "none", "no celular também")
        # 0.16.1: no celular, dentro do Home Assistant (com Opções), as abas não cabem; a ponta de onde há mais some aos
        # poucos, com uma seta
        self.addCleanup(mock.patch.dict(os.environ, {"CORRERIA_HOST": "a1b2c3d4-correria"}).stop)
        mock.patch.dict(os.environ, {"CORRERIA_HOST": "a1b2c3d4-correria"}).start()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('.abas [data-v="opcoes"]')
        self.pg.click('.abas [data-v="apps"]')
        self.pg.wait_for_selector('.abas [data-v="apps"].on')
        self.pg.evaluate("document.querySelector('.abas').scrollLeft = 0")
        self.pg.wait_for_timeout(150)
        pontas = "[...document.querySelector('.abas-wrap').classList].filter(c => c.startsWith('tem-')).sort()"
        self.assertEqual(self.pg.evaluate(pontas), ["tem-dir"], "no começo: há mais à direita")
        self.assertTrue(self.pg.is_visible(".abas-fim.dir svg") and not self.pg.is_visible(".abas-fim.esq"))
        # 0.16.2: a seta fica por cima das abas (antes, as abas cobriam a seta)
        self.assertTrue(self.pg.evaluate("""(() => { const f = document.querySelector('.abas-fim.dir'), r = f.getBoundingClientRect(); f.style.pointerEvents = 'auto';
          const e = document.elementFromPoint(r.right - 6, (r.top + r.bottom) / 2); f.style.pointerEvents = ''; return !!(e && e.closest('.abas-fim.dir')); })()"""), "a seta à vista, por cima das abas")
        self.pg.evaluate("(n => n.scrollLeft = n.scrollWidth)(document.querySelector('.abas'))")
        self.pg.wait_for_timeout(150)
        self.assertEqual(self.pg.evaluate(pontas), ["tem-esq"], "no fim: há mais à esquerda")
        self.pg.set_viewport_size({"width": 1100, "height": 900})
        self.pg.wait_for_timeout(200)
        self.assertEqual(self.pg.evaluate(pontas), [], "no computador, cabem todas: sem a seta")

    # ---- o conector MCP (qualquer IA: na tela, sem nome de marca)
    def pedido(self):
        cli = S.AUT.registrar({"client_name": "Claude", "redirect_uris": ["https://claude.ai/api/mcp/auth_callback"], "token_endpoint_auth_method": "none"})
        v = secrets.token_urlsafe(48)
        d = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
        p = S.AUT.pedir({"response_type": ["code"], "client_id": [cli["client_id"]], "code_challenge": [d], "code_challenge_method": ["S256"]}, "https://x")
        return cli, v, p

    def test_o_caminho_de_fora(self):
        """1.11.0: no MCP e no Webhook, de que endereço é o certificado, a porta que falta no endereço e a última conexão de
        fora, para saber se o que falta é o Duck DNS, o roteador ou o certificado."""
        from datetime import datetime, timezone
        cc = ("/ssl/fullchain.pem", "/ssl/privkey.pem")
        vence = datetime(2027, 1, 1, tzinfo=timezone.utc)
        S.salvar_config({"mcp": True, "whatsapp": True, "endereco": "https://casa-exemplo.duckdns.org", "endereco_mcp": "https://casa-exemplo.duckdns.org"})
        with mock.patch.object(S, "certificado", return_value=cc), mock.patch.object(S, "validade_certificado", return_value=(vence, "outra-casa.duckdns.org")):
            self.abrir()
            self.opcoes("mcp")
            t = self.texto("#mcp")
            self.assertIn("O certificado é de outra-casa.duckdns.org · No app Duck DNS, confira o domínio; depois reinicie o CorrerIA.", t)
            self.assertIn("No roteador, mande a porta 443 para a 8443: o endereço não tem o :8443 no fim.", t)
            self.assertIn("Nenhuma conexão de fora desde que o app abriu · Pelo 5G, abra o endereço do conector.", t)
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        S.salvar_config({"endereco": "https://casa-exemplo.duckdns.org:8443", "endereco_mcp": "https://casa-exemplo.duckdns.org:8443"})
        S.FORA.update(em=S.agora_iso(), ok=False, erro="o aparelho recusou o certificado")
        with mock.patch.object(S, "certificado", return_value=cc), mock.patch.object(S, "validade_certificado", return_value=(vence, "casa-exemplo.duckdns.org")):
            self.recarregar()
            self.opcoes("mcp")
            t = self.texto("#mcp")
            self.assertIn("Certificado de casa-exemplo.duckdns.org · porta 8443", t)
            self.assertNotIn(":8443 no fim", t)
            self.assertRegex(self.texto("#mcp [data-fora]"), r"^Chegou de fora hoje às \d\d:\d\d, mas não abriu · o aparelho recusou o certificado\.$")
            S.FORA.update(ok=True, erro="")
            self.recarregar()
            self.opcoes("whatsapp")
            self.assertRegex(self.texto("#webhook [data-fora]"), r"^Chegou uma conexão de fora hoje às \d\d:\d\d\.$", "no Webhook também")
            self.assertIn("Certificado de casa-exemplo.duckdns.org · porta 8443", self.texto("#webhook"))

    def test_o_tunel_da_cloudflare(self):
        """1.13.0: no MCP, Pelo túnel da Cloudflare (para quando a operadora bloqueia a 443): ligado, o que vai no app
        Cloudflared, pronto para copiar (o endereço público e a porta do túnel), e a última conexão que chegou por ele;
        sem as linhas do certificado e da porta. Com outra porta no endereço, o aviso de que as IAs só usam a 443."""
        S.salvar_config({"mcp": True, "whatsapp": True, "endereco": "https://casa-exemplo.duckdns.org:8443", "endereco_mcp": "https://casa-exemplo.duckdns.org:8443"})
        self.addCleanup(S.ligar_tunel, False)
        self.abrir()
        self.opcoes("mcp")
        self.assertIn("As IAs só conectam na porta 443 · Tire o :8443 do endereço e, no roteador, mande a 443 para a 8443 (ou use o túnel da Cloudflare).", self.texto("#mcp"))
        self.assertEqual(self.pg.get_attribute('[data-a="tunel"]', "aria-checked"), "false")
        self.assertEqual(self.pg.locator("#f-tunel").count(), 0, "desligado: nada do túnel")
        S.salvar_config({"endereco_mcp": "https://correria.casa-exemplo.com.br"})
        with mock.patch.object(S, "PORTA_TUNEL", 0):
            self.recarregar()
            self.opcoes("mcp")
            self.pg.click('[data-a="tunel"]')
            self.aviso("Túnel ligado")
        self.assertTrue(S.ler_config()["tunel"])
        self.assertIsNotNone(S.SERVIDOR_TUNEL["s"], "a porta abriu")
        yaml = self.pg.input_value("#f-tunel")
        self.assertEqual(yaml, "- hostname: correria.casa-exemplo.com.br\n  service: http://127.0.0.1:8444")
        # 1.139.0: dentro do Home Assistant, o IP que o Supervisor sabe (aberto pelo nome, era «IP-do-Home-Assistant»)
        with mock.patch.object(S, "ip_ha", return_value="192.168.0.10"):
            self.recarregar()
            self.opcoes("mcp")
            self.assertEqual(self.pg.input_value("#f-tunel"), "- hostname: correria.casa-exemplo.com.br\n  service: http://192.168.0.10:8444")
        t = self.texto("#mcp")
        self.assertIn("Nada chegou pelo túnel desde que o app abriu · Confira o app Cloudflared e abra o endereço do conector.", t)
        self.assertNotIn("Certificado", t, "pelo túnel, o certificado é o da Cloudflare")
        self.assertNotIn("porta 443 para", t)
        self.assertEqual(self.pg.locator('[data-a="copiar"][data-v="f-tunel"]').count(), 1)
        S.TUNEL["em"] = S.agora_iso()
        self.recarregar()
        self.opcoes("mcp")
        self.assertRegex(self.texto("#mcp [data-fora]"), r"^Chegou uma conexão pelo túnel hoje às \d\d:\d\d\.$")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # 1.14.0: o túnel é do conector; o webhook, com outro endereço (o do Duck DNS), continua com o caminho dele
        self.pg.click('.abas [data-v="whatsapp"]')
        t = self.texto("#webhook")
        self.assertNotIn("túnel", t)
        self.assertIn("Sem certificado: instale o app Duck DNS", t)
        self.assertIn("No roteador, mande a porta 8443 para o Home Assistant.", self.texto("#webhook .lead"))
        S.salvar_config({"endereco": "https://correria.casa-exemplo.com.br"})
        self.recarregar()
        self.opcoes("whatsapp")
        self.assertRegex(self.texto("#webhook [data-fora]"), r"^Chegou uma conexão pelo túnel hoje às \d\d:\d\d\.$", "o mesmo endereço: o webhook também vem pelo túnel")
        # 1.139.0: pelo túnel, o texto de cima não manda abrir porta no roteador
        self.assertEqual(self.texto("#webhook .lead"), "O endereço que recebe as mensagens da Meta. Elas chegam pelo túnel da Cloudflare, como as do conector.")
        self.pg.click('.abas [data-v="mcp"]')
        self.pg.click('[data-a="tunel"]')
        self.aviso("Túnel desligado")
        self.assertIsNone(S.SERVIDOR_TUNEL["s"], "desligado, a porta fecha")
        self.assertEqual(self.erros, [])

    def test_claude_e_gemini(self):
        S.salvar_config({"whatsapp": True})
        self.abrir()
        self.opcoes("mcp")
        self.assertEqual(self.texto("#mcp h2"), "Conector MCP")
        self.assertNotRegex(self.texto("#mcp"), "Claude|Gemini|ChatGPT", "termos genéricos, sem marcas")
        self.assertIn("As IAs que você aprovar leem os apps e, se você deixar, mudam.", self.texto("#mcp"))
        self.assertEqual(self.pg.locator("#f-mcp").count(), 0)
        self.pg.click('[data-a="mcp"]')
        self.aviso("Conector ligado")
        self.assertTrue(S.ler_config()["mcp"])
        # 0.15.0: o endereço público e o certificado na própria aba (antes: "Escreva o endereço público na aba WhatsApp")
        self.assertNotIn("aba WhatsApp", self.texto("#mcp"))
        self.assertEqual(self.texto("#mcp .status"), "Sem certificado: instale o app Duck DNS com o Let's Encrypt (as IAs só conectam por https), ou use o túnel da Cloudflare.")
        self.assertIn("O endereço, como o do Duck DNS, precisa abrir de fora, na porta 443. No roteador, mande a 443 para a 8443, ou ligue o túnel da Cloudflare.", self.texto("#mcp .lead"))
        self.assertEqual(self.pg.locator("#f-mcp").count(), 0)
        self.pg.fill("#f-endereco-mcp", "casa-exemplo.duckdns.org:8443")
        self.pg.press("#f-endereco-mcp", "Tab")
        self.aviso("Endereço salvo")
        self.assertEqual(self.texto(".abas .on"), "MCP", "salva sem sair da aba")
        self.assertEqual(self.pg.input_value("#f-endereco-mcp"), "https://casa-exemplo.duckdns.org:8443")
        self.assertEqual(self.pg.input_value("#f-mcp"), "https://casa-exemplo.duckdns.org:8443/mcp")
        # 1.14.0: o endereço do conector é dele: o do webhook não muda junto (e o contrário)
        self.assertEqual(self.texto('label[for="f-endereco-mcp"]'), "Endereço da casa na internet")
        self.pg.click('.abas [data-v="whatsapp"]')
        self.assertEqual(self.pg.input_value("#f-endereco"), "", "o do webhook é outro campo")
        self.pg.fill("#f-endereco", "outra-casa.duckdns.org:8443")
        self.pg.press("#f-endereco", "Tab")
        self.aviso("Endereço salvo")
        for _ in range(100):  # o aviso pode ainda ser o do primeiro «Endereço salvo»: espera o segundo chegar ao arquivo
            if S.ler_config()["endereco"]:
                break
            self.pg.wait_for_timeout(100)
        self.pg.click('.abas [data-v="mcp"]')
        self.assertEqual(self.pg.input_value("#f-endereco-mcp"), "https://casa-exemplo.duckdns.org:8443")
        self.assertEqual(self.pg.input_value("#f-mcp"), "https://casa-exemplo.duckdns.org:8443/mcp")
        self.assertEqual((S.ler_config()["endereco"], S.ler_config()["endereco_mcp"]), ("https://outra-casa.duckdns.org:8443", "https://casa-exemplo.duckdns.org:8443"))
        self.assertEqual(self.texto("#mcp .passos"), "Toque em Copiar.\nNa IA, em Conectores, adicione um conector personalizado e cole o endereço que termina em /mcp.\n"
                         "Ao entrar, abre uma página com um código: aprove aqui o pedido com o mesmo código.")
        self.assertNotRegex(self.texto("#mcp"), "Claude|Gemini|ChatGPT")
        cli, v, p = self.pedido()
        self.pg.wait_for_selector(".pedido", timeout=8000)  # aparece sozinho (a tela confere a cada 4 segundos)
        self.assertEqual(self.pg.locator(".aviso-topo").count(), 0, "na aba MCP, o pedido já está à vista")
        self.assertEqual(self.texto(".pedido .pedido-t"), f"Claude quer se conectar\nCódigo {p['codigo']} · claude.ai")
        larg = self.pg.evaluate("[...document.querySelectorAll('.pedido .btns .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertEqual(len(set(larg)), 1, "Recusar e Aprovar do mesmo tamanho")
        self.pg.click('[data-a="mcp-aprovar"]')
        self.aviso("Aprovado: volte para a IA")
        self.assertEqual(S.AUT.situacao(p["id"])["estado"], "aprovado")
        self.assertEqual(self.pg.locator(".pedido").count(), 0)
        code = urllib.parse.parse_qs(urllib.parse.urlparse(S.AUT.situacao(p["id"])["ir"]).query)["code"][0]
        S.AUT.trocar({"grant_type": "authorization_code", "code": code, "client_id": cli["client_id"], "code_verifier": v})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes()
        self.pg.wait_for_selector(".conexao")
        self.assertRegex(self.texto(".conexao-t"), r"^Claude\nVocê · usou hoje às \d\d:\d\d$")
        self.assertEqual(self.pg.locator("#mcp .passos").count(), 0, "conectado, sem o passo a passo")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.click('[data-a="mcp-desconectar"]')
        self.aviso("Desconectado")
        self.assertEqual(S.AUT.conexoes(), [])

    def test_1_109_1_o_pedido_aparece_com_o_foco_no_procurar(self):
        """1.109.1: no computador, o clique numa aba das Configurações põe o foco no Procurar (1.108.0); a tela, que se
        atualiza sozinha a cada 4 s, não esperava por ele vazio, e o pedido de conexão do MCP não aparecia. Com algo
        escrito no Procurar, ela continua esperando."""
        S.salvar_config({"mcp": True})
        self.abrir()
        self.opcoes("apps")
        self.pg.click('.abas [data-v="mcp"]')
        self.pg.wait_for_function("document.activeElement && document.activeElement.id === 'busca-config'")
        _, _, p = self.pedido()
        self.pg.wait_for_selector(".pedido", timeout=8000)
        self.assertIn(p["codigo"], self.texto(".pedido .pedido-t"))
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "busca-config", "o foco continua no Procurar")
        self.pg.fill("#busca-config", "conector")
        n = self.pg.evaluate("window.CORRERIA_TESTE.S.e.mcp.pedidos.length")
        self.pedido()
        self.pg.wait_for_timeout(5000)
        self.assertEqual(self.pg.evaluate("window.CORRERIA_TESTE.S.e.mcp.pedidos.length"), n, "escrevendo, a tela espera")
        self.assertEqual(self.pg.input_value("#busca-config"), "conector")

    def test_recusar_pelo_aviso_no_alto_da_conversa(self):
        S.salvar_config({"mcp": True})
        _, _, p = self.pedido()
        self.abrir("light")
        self.assertEqual(self.texto(".aviso-topo"), "Claude quer se conectar", "na conversa, onde o app abre")
        self.pg.click(".aviso-topo")
        self.pg.wait_for_selector(".pedido")
        self.assertEqual(self.texto(".abas .on"), "MCP")
        self.pg.click('[data-a="mcp-recusar"]')
        self.aviso("Recusado")
        self.assertEqual(S.AUT.situacao(p["id"])["estado"], "recusado")
        self.pg.go_back()
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.locator(".aviso-topo").count(), 0)

    # ---- Conversar com a IA
    def test_cantos_e_chave_iguais_nos_8(self):
        """"Igualar nos 8": o cartão com 20 px de canto (o painel da Tela cheia também); o botão, a escolha e o campo com 12;
        a chave de ligar 50×30, com a bolinha branca de 24."""
        medir = """() => { const um = (s) => [...document.querySelectorAll(s)].filter(e => e.offsetParent);
            const r = (s) => um(s).map(e => getComputedStyle(e).borderTopLeftRadius);
            return [r('#app .card'), r('#app .btn'), r('#app .temas button, #app .escolha, #app .seg button'), r('#app input.inp, #app select.inp'),
              um('#app .sw').map(sw => { const b = getComputedStyle(sw, '::after');
                return [sw.offsetWidth, sw.offsetHeight, b.width, b.height, b.top, b.left, b.backgroundColor].join(' '); })]; }"""
        self.publicar_app()
        for tema in ("light", "dark"):
            self.abrir(tema=tema)
            self.opcoes()
            vistos = [set(), set(), set(), set(), set()]
            for aba in ("apps", "whatsapp", "mcp", "dados", "aparencia"):
                self.pg.click(f'.abas [data-v="{aba}"]')
                self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')
                for i, v in enumerate(self.pg.evaluate(medir)):
                    vistos[i].update(v)
            self.assertEqual(vistos, [{"20px"}, {"12px"}, {"12px"}, {"12px"}, {"50 30 24px 24px 3px 3px rgb(255, 255, 255)"}],
                             f"{tema}: cartão, botão, escolha, campo e chave")
            painel = self.pg.evaluate("""() => { document.body.classList.add('cheia', 'cab-painel');
                return getComputedStyle(document.querySelector('#app')).borderTopLeftRadius; }""")
            self.assertEqual(painel, "20px", f"{tema}: o painel da Tela cheia")

    def abrir_conversa(self):
        self.publicar_app()
        self.abrir()

    def test_ola_no_alto(self):
        self.publicar_app()
        self.abrir()
        self.pg.wait_for_selector(".ch-sug .chip")
        self.assertEqual(self.texto(".cab .eyebrow"), "CorrerIA", "sem o login, só o nome do app (sem \"Olá, Você\")")
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, extra_http_headers={"X-Remote-User-Id": "u-ana", "X-Remote-User-Display-Name": "Ana Exemplo"})
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.goto(self.url)
        self.pg.wait_for_function("() => /Olá/.test((document.querySelector('.cab .eyebrow') || {}).textContent)")  # antes do estado, o «Abrindo…»
        self.assertEqual(self.pg.text_content(".cab .eyebrow"), "CorrerIA · Olá, Ana", "como nos outros apps: o primeiro nome da pessoa")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-ola.png"))
        # 1.158.0: com os cinco botões ao lado, o ícone, o nome e o «Olá» numa linha só: o que não cabe não aparece (vinha
        # cortado, «Olá, A…», ou em duas linhas, com o título por baixo dos botões)
        self.pg.evaluate("""() => { const T = window.CORRERIA_TESTE; T.S.ch.msgs = [{ papel: 'eu', texto: 'Oi', em: new Date().toISOString() }];
            T.S.e.rondas = { ...T.S.e.rondas, ligado: true, escolha: true }; T.S.e.apps[0].novos = [{ tipo: 'gasto', nome: 'Gasto', ic: 'banknote' }]; T.render(); }""")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('.cab-bts button')].map(b => b.dataset.a)"), ["conversas", "ch-nova", "rondas", "adicionar", "mais"])
        for largura, nome, ola in ((320, False, False), (360, True, False), (375, True, False), (390, True, False), (412, True, False), (430, True, True)):
            self.pg.set_viewport_size({"width": largura, "height": 844})
            m = self.pg.evaluate("""() => { const q = (s) => document.querySelector(s).getBoundingClientRect(), e = q('.cab .eyebrow'), o = q('.cab .ola'), b = q('.cab .brand'), ia = q('.cab .brand > span:last-of-type');
                return { nome: ia.bottom <= b.bottom + 2, nomeInteiro: b.right <= e.right + .5, ola: o.top < e.bottom - 2, olaInteiro: o.top >= e.bottom - 2 || o.right <= e.right + .5, olaAlto: Math.round(o.height) }; }""")
            self.assertEqual((m["nome"], m["nomeInteiro"], m["ola"]), (nome, True, ola), (largura, m))
            self.assertTrue(m["olaInteiro"] and m["olaAlto"] < 24, ("o «Olá» numa linha só, inteiro ou nada", largura, m))
            self.assertEqual(self.pg.evaluate(NO_TITULO), [], ("o título livre dos botões", largura))

    def test_tela_cheia_com_o_painel_da_cronologia(self):
        """1.2.0: numa tela grande, com a CronologIA 1.95.0 (o endereço dela no navegador em share/cronologia/integracao.json),
        a Tela cheia põe o painel dela à esquerda e a Conversa à direita; sai pelo botão e pelo Esc (1.137.2: o Voltar não sai). 1.3.0: a
        Conversa começa recolhida (uma faixa fina), abre num toque, recolhe sozinha em 5 minutos sem uso ou no Recolher;
        fixada (guardado no aparelho), fica aberta e nunca recolhe."""
        self.publicar_app()
        self.abrir()
        self.pg.set_viewport_size({"width": 1440, "height": 900})
        self.pg.wait_for_timeout(200)
        self.assertEqual(self.pg.locator('[data-a="cheia"]').count(), 0, "sem a CronologIA: sem o botão")
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "CronologIA", "nome": "CronologIA", "versao": "1.95.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        # o monitor todo do navegador fica de mentira (o Chromium dos testes não muda de tamanho nele): só conta os pedidos
        self.pg.add_init_script("window.__fs = 0; Element.prototype.requestFullscreen = function () { window.__fs++; return Promise.resolve(); };")
        self.pg.clock.install()
        self.recarregar()
        self.pg.wait_for_selector('[data-a="cheia"]')
        self.assertEqual(self.pg.get_attribute('[data-a="cheia"]', "aria-label"), "Tela cheia")
        # 1.69.1 (o dono: "no modo tela grande, o maximizar ali pode colocar o label, tela cheia"): o nome ao lado do ícone
        self.assertEqual(self.texto('[data-a="cheia"]'), "Tela cheia")
        self.assertGreater(self.caixa('[data-a="cheia"]')["width"], 100, "o botão cresce com o nome")
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia #painel")
        self.assertEqual(self.pg.get_attribute("#painel", "src"), "/api/hassio_ingress/AbC123_-xyz/?painel=1")
        self.assertEqual(self.pg.evaluate("window.__fs"), 1, "pede o monitor todo")
        caixa = self.caixa
        # recolhida de início: a faixa fina à direita, o painel com quase a tela toda
        self.pg.wait_for_selector("body.recolhida .trilho")
        painel, faixa = caixa("#painel"), caixa(".trilho")
        self.assertLessEqual(faixa["width"], 80)
        self.assertGreater(painel["width"], 1440 - 90, "o painel com quase a tela toda")
        self.assertEqual(self.pg.locator("#ch-txt").count(), 0, "a caixa de escrever só com a Conversa aberta")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-tela-cheia-recolhida.png"))
        # aberta: a Conversa à direita do painel
        self.pg.click('[data-a="conversa-abrir"]')
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        painel, app, pe = caixa("#painel"), caixa("#app"), caixa(".ch-pe")
        self.assertEqual(painel["x"], 0)
        self.assertGreater(painel["width"], 900, "o painel com a maior parte da tela")
        self.assertAlmostEqual(app["x"], painel["width"], delta=2, msg="a Conversa logo à direita do painel")
        self.assertAlmostEqual(pe["x"], app["x"], delta=2, msg="a caixa de escrever na coluna da Conversa")
        self.assertEqual(self.pg.locator('.cab-bts [data-a="cheia"]').get_attribute("aria-label"), "Sair da tela cheia")
        # a conversa continua funcionando ao lado do painel, sem redesenhar o painel
        self.pg.evaluate("document.querySelector('#painel').dataset.marca = '1'")
        self.pg.fill("#ch-txt", "Quanto gastei?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(".ch-msg.ia .ch-bolha p")
        self.assertEqual(self.pg.get_attribute("#painel", "data-marca"), "1", "o painel não recarrega com a conversa")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-tela-cheia.png"))
        # 3 minutos sem uso (1.5.0; antes, 5): recolhe sozinha (usar antes conta o tempo de novo)
        self.pg.clock.fast_forward("02:00")
        self.pg.click("#ch-txt")
        self.pg.clock.fast_forward("02:00")
        self.assertEqual(self.pg.locator("body.recolhida").count(), 0, "usada há 2 minutos: continua aberta")
        self.pg.clock.fast_forward("01:05")
        self.pg.wait_for_selector("body.recolhida .trilho")
        self.assertEqual(self.pg.get_attribute("#painel", "data-marca"), "1", "recolher não recarrega o painel")
        # o Recolher
        self.pg.click('[data-a="conversa-abrir"]')
        self.pg.click('[data-a="conversa-recolher"]')
        self.pg.wait_for_selector("body.recolhida .trilho")
        # fixada: aberta, sem o Recolher, e não recolhe mais (nem na próxima vez)
        self.pg.click('[data-a="conversa-abrir"]')
        self.pg.click('[data-a="conversa-fixar"]')
        self.assertEqual(self.pg.get_attribute('[data-a="conversa-fixar"]', "aria-pressed"), "true")
        self.assertEqual(self.pg.locator('[data-a="conversa-recolher"]').count(), 0)
        self.pg.clock.fast_forward("10:00")
        self.assertEqual(self.pg.locator("body.recolhida").count(), 0, "fixada: não recolhe")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_function("() => !document.body.classList.contains('cheia') && !document.querySelector('#painel')")
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.pg.click('[data-a="conversa-fixar"]')  # solta
        self.assertEqual(self.pg.get_attribute('[data-a="conversa-fixar"]', "aria-pressed"), "false")
        # 1.137.2 (o dono: "o botão voltar não deveria sair da tela cheia, só o esc, pq dai aperto o mouse o botão voltar e ele
        # sai da tela cheia"): o Voltar fica na Tela cheia, quantas vezes for; numa tela estreita, o botão some e ela termina
        for _ in range(2):
            self.pg.go_back()
            self.pg.wait_for_timeout(300)
            self.assertEqual((self.pg.locator("body.cheia").count(), self.pg.locator("#painel").count()), (1, 1), "o Voltar não sai")
        self.pg.set_viewport_size({"width": 900, "height": 900})
        self.pg.wait_for_function("() => !document.body.classList.contains('cheia') && !document.querySelector('[data-a=\\'cheia\\']')")

    def test_opcoes_tela_cheia_e_casa(self):
        """1.5.0: Configurações › Opções › Tela cheia (com a CronologIA): em quanto tempo a Conversa recolhe sozinha, 3
        minutos de início; Configurações › Integrações › Casa: mexer na casa pelo Assist, ligado de início."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.99.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir()
        self.opcoes()
        self.assertEqual(self.pg.locator("#casa .sw").get_attribute("aria-checked"), "true")
        self.assertIn("Só dentro do Home Assistant.", self.texto("#casa"))
        # 1.46.0: o preço do kWh não é escrito aqui: vem da Conta de luz do GerencIA (o correria.json dele); 1.50.0 (o dono:
        # "não precisa dessa info do preço kWh"): nem aparece
        self.assertEqual(self.pg.locator("#kwh, #kwh-preco, #kwh-onde, [data-a=kwh-buscar]").count(), 0)
        self.assertNotIn("kWh", self.texto("#casa"))
        self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), self.pg.viewport_size["width"])
        self.pg.click("#casa .sw")
        self.pg.wait_for_selector('#casa .sw[aria-checked="false"]')
        self.assertFalse(S.ler_config()["casa"])
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#tela-cheia")
        # 1.50.0: a Tela cheia é uma chave (aqui ligada, como numa casa que já usava); desligada, o resto do cartão some
        self.assertEqual(self.pg.get_attribute("#cheia-chave .sw", "aria-checked"), "true")
        self.assertEqual(self.pg.locator("#recolher .chip").all_inner_texts(), ["1 min", "3 min", "5 min", "10 min", "Outro"])  # 1.159.0: e o Outro
        self.assertEqual(self.pg.locator('#recolher .chip[aria-checked="true"]').inner_text(), "3 min")
        self.pg.click('#recolher .chip[data-v="5"]')
        self.pg.wait_for_selector('#recolher .chip[data-v="5"][aria-checked="true"]')
        self.assertEqual(S.ler_config()["recolher"], 5)
        caixas = self.pg.evaluate("[...document.querySelectorAll('#recolher .chip')].map((b) => Math.round(b.getBoundingClientRect().width))")
        self.assertEqual((len(set(caixas[:4])), caixas[4] > 2 * caixas[0]), (1, True), f"os quatro do mesmo tamanho, e o Outro na linha toda ({caixas})")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # 1.6.1: o ícone na mesma linha do título; os tempos em duas linhas, cada um numa linha só
        tit = self.pg.evaluate("""(() => { const b = document.querySelector('#recolher > b'), i = b.querySelector('svg').getBoundingClientRect();
          const r = document.createRange(); r.selectNodeContents(b.lastChild); const t = r.getBoundingClientRect();
          return Math.abs((i.top + i.bottom) / 2 - (t.top + t.bottom) / 2) < 6; })()""")
        self.assertTrue(tit, "o ícone ao lado do título")
        linhas = self.pg.evaluate("[...document.querySelectorAll('#recolher .chip')].map((b) => Math.round(b.getBoundingClientRect().top))")
        self.assertEqual((linhas[0] == linhas[1], linhas[2] == linhas[3], linhas[4] > linhas[2] > linhas[0]), (True, True, True), f"duas linhas, e o Outro embaixo ({linhas})")
        alturas = self.pg.evaluate("[...document.querySelectorAll('#recolher .chip')].map((b) => Math.round(b.getBoundingClientRect().height))")
        self.assertEqual(len(set(alturas)), 1, f"o 10 min não quebra ({alturas})")
        self.pg.locator("#tela-cheia").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-opcoes-tela-cheia.png"))
        self.pg.click("#cheia-chave .sw")
        self.pg.wait_for_selector('#cheia-chave .sw[aria-checked="false"]')
        self.assertFalse(S.ler_config()["cheia"])
        self.assertEqual(self.pg.locator("#recolher, #quadro-cheia").count(), 0, "desligada, o Recolher e o Quadro no painel somem")
        self.assertEqual(self.pg.get_attribute("#quadros-chave .sw", "aria-checked"), "true", "1.60.0: o cartão Quadros fica, só com a chave")

    def test_1_108_as_opcoes_dizem_para_que_servem(self):
        """1.108.0 (o dono: "não seria melhor explicar os benefícios de ativar as opções?… parece que elas se justificam";
        "não é melhor dizer acima qual a função da opção?"; "pode tirar esse comentário inutil"): em todas as abas, a frase
        de cada chave diz o que ela faz (nunca «Ligado» nem «Desligado»; cada frase com até 20 palavras); nas Conversas, o
        que a opção faz vem no alto do cartão, e nem ali nem no Recolher há a dica embaixo."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.124.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir()
        self.opcoes()
        frases = {}
        for aba in self.pg.locator(".abas [data-v]").evaluate_all("(l) => l.map((b) => b.dataset.v)"):
            self.pg.click(f'.abas [data-v="{aba}"]')
            self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')
            for t, f in self.pg.evaluate("""[...document.querySelectorAll('.linha-sw')].map((l) =>
                [l.querySelector('b, .tit')?.textContent.trim() || l.textContent.trim().slice(0, 20), l.querySelector(':scope > div > span')?.textContent.trim() || ''])"""):
                frases[f"{aba}: {t}"] = f
        self.assertIn("opcoes: Usar a Tela cheia", frases)
        for onde, f in frases.items():
            self.assertNotRegex(f, r"^(Ligad|Desligad)", onde)
            self.assertGreaterEqual(len(f.split()), 5, f"{onde}: diz o que faz ({f!r})")
            for frase in re.split(r"(?<=[.!?])\s+", f):
                self.assertLessEqual(len(frase.split()), 20, f"{onde}: uma ideia por frase ({frase!r})")
        self.assertIn("se revezam", frases.get("opcoes: Quadro no painel", ""), "o Quadro no painel diz o que se ganha")
        # as Conversas: a função em cima, sem a dica embaixo; o Recolher sem a dica
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#conversas-velhas")
        self.assertIn("Apaga sozinho as conversas paradas", self.texto("#conversas-velhas > .lead"))
        acima = self.pg.evaluate("""(() => { const l = document.querySelector('#conversas-velhas > .lead'), c = document.querySelector('#conversas-velhas .campo');
          return l.getBoundingClientRect().bottom <= c.getBoundingClientRect().top; })()""")
        self.assertTrue(acima, "o que a opção faz vem antes do campo")
        self.assertEqual(self.pg.locator("#conversas-velhas .dica, #recolher .dica").count(), 0)
        self.assertNotIn("Fixada (o alfinete)", self.texto("#tela-cheia"))
        # a Casa não diz mais que toda mudança espera o sim (desde a 1.69.0, a casa faz na hora)
        self.pg.click('.abas [data-v="apps"]')
        self.pg.wait_for_selector("#casa")
        if self.pg.get_attribute("#casa .sw", "aria-checked") == "true":
            self.assertIn("Trancas, alarme e portões esperam", self.texto("#casa"))
        self.assertNotIn("Cada mudança espera", self.texto("#casa"))

    def test_1_50_de_inicio_o_basico_e_a_ia_desligada(self):
        """1.50.0 (o dono: "por padrão o básico deve funcionar, qualquer coisa acima do básico precisa ser ativado"): a Tela cheia
        e as Rondas começam desligadas (sem o botão, sem Mais › Rondas); ligadas pela chave, aparecem. E a chave Usar IA:
        desligada, a Conversa fica sem a caixa, e somem a Memória da IA, o Falar, o Uso da IA, o Resumo e as Rondas."""
        from tests.test_rondas import AppDaRonda, ferr
        a = AppDaRonda("EconomIA", [ferr("lista")], {"lista": "Na lista: Café."})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "economia")
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.124.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        os.remove(S.CONFIG_ARQ)
        self.abrir()
        self.assertEqual(self.pg.locator('[data-a="rondas"]').count(), 0, "as Rondas desligadas: sem o botão")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.assertEqual(self.pg.locator(".mais-menu .linha b").all_inner_texts(), ["Gráficos", "Configurações", "Sobre"], "1.60.0: sem os Quadros também")
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#rondas-chave")
        self.assertEqual((self.pg.get_attribute("#rondas-chave .sw", "aria-checked"), self.pg.get_attribute("#cheia-chave .sw", "aria-checked")), ("false", "false"))
        self.assertEqual(self.pg.locator("#rondas .rd-av, #ronda-aviso, #recolher, #quadro-cheia, #qd-esq_baixo").count(), 0, "desligadas, só a chave")
        self.assertEqual(self.pg.get_attribute("#quadros-chave .sw", "aria-checked"), "false", "1.60.0: os Quadros também começam desligados")
        self.pg.click("#quadros-chave .sw")
        self.pg.wait_for_selector('#quadros-chave .sw[aria-checked="true"]')
        self.assertTrue(S.ler_config()["quadros_on"])
        self.pg.click("#rondas-chave .sw")
        self.pg.wait_for_selector('#rondas-chave .sw[aria-checked="true"]')
        self.pg.click("#cheia-chave .sw")
        self.pg.wait_for_selector('#cheia-chave .sw[aria-checked="true"]')
        self.assertEqual((S.ler_config()["rondas_on"], S.ler_config()["cheia"]), (True, True))
        self.pg.wait_for_selector("#recolher")
        self.pg.wait_for_selector("#quadro-cheia")
        # a IA desligada
        self.pg.click('.abas [data-v="apps"]')
        self.pg.wait_for_selector("#ia-chave")
        self.assertEqual(self.pg.locator("#memoria-ia, #falar, #uso").count(), 3)
        self.pg.click("#ia-chave .sw")
        self.pg.wait_for_selector('#ia-chave .sw[aria-checked="false"]')
        self.assertFalse(S.ler_config()["ia_on"])
        self.assertEqual(self.pg.locator("#memoria-ia, #falar, #uso, #f-ia").count(), 0, "o que é da IA some")
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#tela-cheia")
        self.assertEqual(self.pg.locator("#rondas, #resumo, #conversas-velhas").count(), 0, "as Rondas, o Resumo e as Conversas dependem da IA")
        self.pg.click('[data-a="voltar"]')
        self.assertEqual(self.texto(".cab-tela .voltar"), "Gráficos", "1.52.0: sem a IA, o Mais volta para o Agora")
        self.pg.click('[data-a="voltar"]')
        self.pg.wait_for_selector("body[data-tela='agora'] .cab h1")
        self.assertEqual(self.pg.locator("#ch-txt, #ch-lista, [data-a='rondas'], [data-a='ch-falar'], [data-a='conversas']").count(), 0, "sem a Conversa, sem as Rondas, sem o Falar")
        self.assertEqual(self.texto(".cab h1"), "Gráficos")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.click('.abas [data-v="apps"]')
        self.pg.wait_for_selector("#ia-chave")
        self.pg.click("#ia-chave .sw")
        self.pg.wait_for_selector('#ia-chave .sw[aria-checked="true"]')
        self.assertTrue(S.ler_config()["ia_on"])
        self.assertEqual(self.erros, [])

    def test_1_79_hoje_nos_apps_em_duas_colunas(self):
        """1.79.0 (o dono: "hoje nos apps quebrar em duas colunas quando tela grande"): no computador, o Hoje nos apps ocupa a
        largura da grade e os apps ficam lado a lado; no celular, um embaixo do outro."""
        from tests.test_rondas import AppDaRonda, ferr
        for nome, app in (("CronologIA", "cronologia"), ("ResolvIA", "resolvia"), ("InventarIA", "inventario")):
            a = AppDaRonda(nome, [ferr("agora")], {"agora": {"linhas": [{"texto": "Tirar o lixo", "tom": "hoje"}], "total": 1}})
            self.addCleanup(a.fechar)
            a.publicar(S.SHARE_DIR, app)
        # os apps de mentira deste teste: a lista e as ferramentas guardadas de um teste de antes (os mesmos apps, noutras
        # portas, já fechados) deixariam um deles de fora do Hoje nos apps
        S.APPS.lista(forcar=True)
        S.APPS._ferr.clear()
        S._agora_cache.update(t=0.0, v=None)
        self.addCleanup(S._agora_cache.update, t=0.0, v=None)
        self.addCleanup(S.APPS._ferr.clear)
        S.salvar_config({"ia_on": False})
        self.abrir(espera="#ag-apps .ag-app")
        self.pg.wait_for_function("document.querySelectorAll('#ag-apps .ag-app').length === 3")
        xs = "[...document.querySelectorAll('#ag-apps .ag-app')].map(e => Math.round(e.getBoundingClientRect().left))"
        self.assertEqual(len(set(self.pg.evaluate(xs))), 1, "no celular, uma coluna")
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        # a barra lateral e o mosaico, desenhados depois da troca de tamanho
        self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('.ag-grade.mosaico') && document.querySelectorAll('#ag-apps .ag-app').length === 3")
        esq = self.pg.evaluate(xs)
        self.assertEqual((len(esq), esq[0] == esq[2], esq[0] < esq[1]), (3, True, True), "dois por linha")
        larg = "Math.round(document.querySelector('#ag-apps').getBoundingClientRect().width)"
        self.assertEqual(self.pg.evaluate(larg), self.pg.evaluate("Math.round(document.querySelector('.ag-grade').getBoundingClientRect().width)"))
        # o mosaico (o dono: "veja o espaço vazio do lado do energia agora… inteligente para saber como montar"): cada cartão na
        # coluna mais curta e, no fim, as duas colunas terminam juntas
        self.pg.reload()
        self.pg.wait_for_selector(".ag-grade.mosaico")
        cols = self.pg.evaluate("""(() => { const g = document.querySelector('.ag-grade'), L = g.getBoundingClientRect().width, m = {};
            for (const c of g.children) { const r = c.getBoundingClientRect(); if (r.width > L * 0.75) continue;
              const x = Math.round(r.left); m[x] = Math.max(m[x] || 0, Math.round(r.bottom)); } return Object.values(m); })()""")
        if len(cols) == 2:
            self.assertLessEqual(abs(cols[0] - cols[1]), 2, "as duas colunas terminam juntas")

    def test_1_140_a_ordem_dos_cartoes(self):
        """1.140.0 (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na aba lá embaixo num botão
        ordem dos cards»; «Tem que ficar na aba no botão lá debaixo»; à pergunta se o CorrerIA também ganha: «sim»): no fim dos
        Gráficos, o botão Ordem dos cartões; a janela com a alça e a chave de cada cartão, a ordem para a casa toda."""
        from tests.test_rondas import AppDaRonda, com_painel, ferr
        a = AppDaRonda("CronologIA", [ferr("agora"), ferr("placar")], {
            "agora": {"linhas": [{"texto": "Tirar o lixo", "detalhe": "rotina · até 20:00", "tom": "hoje", "tipo": "rotina"}], "total": 1,
                      "placar": {"periodo": {"nome": "23 a 29 de nov"}, "pontos": {"Ana": 42, "Beto": 30}, "lider": "Ana", "premio": "Pizza"}}})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "cronologia")
        com_painel("cronologia", "/app/abc_cronologia")
        S._agora_cache.update(t=0.0, v=None)
        self.addCleanup(S._agora_cache.update, t=0.0, v=None)
        self.addCleanup(S.APPS._ferr.clear)
        S.salvar_config({"ia_on": False})
        self.abrir(espera="#ag-apps .ag-app")
        cards = lambda: self.pg.evaluate("[...document.querySelectorAll('.ag-grade > .card')].map(c => c.id).filter(i => !i.startsWith('cg-'))")  # noqa: E731
        self.assertEqual(cards(), ["ag-apps", "ag-tempo", "ag-energia", "ag-comodos", "ag-placar", "ag-cotas"], "a ordem de sempre (1.147.0: as Cotas no fim)")
        ultimo = self.pg.evaluate("(() => { const b = document.querySelector('.ordem-fim'); return b && !b.nextElementSibling && b.textContent.trim(); })()")
        self.assertEqual(ultimo, "Ordem dos cartões", "o botão é o último da aba")
        self.pg.click(".ordem-fim")
        self.pg.wait_for_selector(".janela .gr-ordem")
        self.assertEqual(self.texto(".janela .jn-cab h2"), "Ordem dos cartões")
        self.assertIn("A ordem dos Gráficos e quais cartões aparecem, para todos da casa.", self.texto(".janela"))
        ids = lambda: self.pg.evaluate("[...document.querySelectorAll('.janela .gr-linha')].map(l => l.dataset.cartao)").__getitem__(slice(0, 5))  # noqa: E731
        self.assertEqual(ids(), ["hoje", "q:tempo", "q:energia", "q:comodos", "q:placar"])
        self.assertEqual(self.pg.locator(".janela .gr-linha .grip[data-arrasta=gr]").count(), self.pg.locator(".janela .gr-linha").count(), "uma alça por cartão")
        self.assertTrue(self.pg.is_disabled(".janela .gr-voltar"), "1.140.2: na ordem de sempre, o Voltar à vista e apagado")
        # arrastar o Placar para o alto: a ordem vale para a casa toda (no config) e a aba muda
        self.arrastar(".janela .gr-linha[data-cartao='q:placar'] .grip", ".janela .gr-linha[data-cartao='hoje']")
        self.pg.wait_for_function("() => document.querySelector('.janela .gr-linha').dataset.cartao === 'q:placar'")
        self.assertEqual(S.ler_config()["graficos_ordem"][:2], ["q:placar", "hoje"])
        self.pg.wait_for_function("() => document.querySelector('.ag-grade > .card').id === 'ag-placar'")
        # a chave de Hoje nos apps esconde só nos Gráficos; a de um quadro é a dele nos Quadros
        self.pg.click(".janela .gr-linha[data-cartao='hoje'] .sw")
        self.pg.wait_for_selector(".janela .gr-linha[data-cartao='hoje'].off")
        self.assertEqual(S.ler_config()["graficos_ocultos"], ["hoje"])
        self.assertEqual(self.pg.locator("#ag-apps").count(), 0)
        self.pg.click(".janela .gr-linha[data-cartao='q:tempo'] .sw")
        self.pg.wait_for_selector(".janela .gr-linha[data-cartao='q:tempo'].off")
        self.assertFalse(next(l for l in S.ler_config()["quadro"]["listas"] if l["id"] == "tempo")["ligada"])
        self.pg.wait_for_function("() => !document.querySelector('#ag-tempo')")
        self.assertEqual(self.pg.get_attribute(".janela .gr-linha[data-cartao='q:tempo'] .sw", "aria-checked"), "false")
        # Voltar à ordem de sempre
        self.assertTrue(self.pg.is_enabled(".janela .gr-voltar"))
        self.pg.click(".janela .gr-voltar")
        self.pg.wait_for_function("() => document.querySelector('.janela .gr-linha').dataset.cartao === 'hoje'")
        self.assertEqual(S.ler_config()["graficos_ordem"], [])
        self.assertEqual(cards()[:3], ["ag-energia", "ag-comodos", "ag-placar"], "sem os escondidos, na ordem de sempre")
        self.pg.wait_for_selector(".janela .gr-voltar[disabled]")
        self.pg.locator(".janela").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-ordem-cartoes.png"))
        self.pg.click(".janela [data-a='janela-fechar']")
        self.pg.wait_for_selector(".janela", state="detached")
        # de volta: o Hoje nos apps e o Tempo à vista
        self.pg.click(".ordem-fim")
        self.pg.click(".janela .gr-linha[data-cartao='hoje'] .sw")
        self.pg.wait_for_selector("#ag-apps")
        self.assertEqual(S.ler_config()["graficos_ocultos"], [])

    def test_1_52_a_tela_agora(self):
        """1.52.0 (o dono: "tirar fora a parte de conversas se não usar IA, colocar algumas coisas do tipo agora com os dados da
        tela cheia, para que o correria vire uma centralzinha de infos"): sem a IA, o app abre no Agora (sem a Conversa e sem o
        botão das conversas); com ela, o Agora é a primeira linha do Mais. Hoje nos apps no alto, depois as listas do Quadro."""
        from tests.test_rondas import AppDaRonda, com_painel, ferr
        a = AppDaRonda("CronologIA", [ferr("agora"), ferr("placar")], {
            "agora": {"linhas": [{"texto": "Vitamina D", "detalhe": "atrasado 2 h · Ana", "tom": "atrasado", "tipo": "remedio"}, {"texto": "Tirar o lixo", "detalhe": "rotina · até 20:00", "tom": "hoje", "tipo": "rotina"},
                                 {"texto": "Dentista", "detalhe": "amanhã às 09:30"}], "total": 5,
                      "placar": {"periodo": {"nome": "23 a 29 de nov"}, "pontos": {"Ana": 42, "Beto": 30}, "lider": "Ana", "premio": "Pizza no sábado"}}})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "cronologia")
        com_painel("cronologia", "/app/abc_cronologia")
        b = AppDaRonda("GerencIA", [ferr("agora")], {"agora": {"linhas": []}})
        self.addCleanup(b.fechar)
        b.publicar(S.SHARE_DIR, "gerencia")
        S._agora_cache.update(t=0.0, v=None)
        self.addCleanup(S._agora_cache.update, t=0.0, v=None)
        self.addCleanup(S.APPS._ferr.clear)  # as ferramentas guardadas destes apps de mentira não valem para os testes seguintes
        S.salvar_config({"ia_on": False})
        self.abrir(espera="#ag-apps .ag-app")
        self.assertEqual((self.texto(".cab h1"), self.pg.locator("#ch-lista, #ch-txt, [data-a='conversas']").count()), ("Gráficos", 0), "abre no Agora, sem a Conversa")
        self.assertEqual(self.pg.get_attribute("body", "data-tela"), "agora")
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#ag-apps .ag-linhas li").all_inner_texts()], ["Vitamina D", "Tirar o lixo", "Dentista"])
        self.assertEqual(self.pg.get_attribute("#ag-apps .ag-linhas li:first-child", "class"), "atrasado")
        self.assertEqual(self.texto("#ag-apps .ag-mais"), "e mais 2")
        self.assertEqual(self.pg.locator("#ag-apps .ag-em-dia").count(), 0, "1.137.0: sem o Em dia")
        soltos = "[...document.querySelectorAll('.ag-grade .card')].flatMap(c => [...c.querySelectorAll('a, button, input, [data-a], [role=button]')].filter(e => !e.closest('.rot')).map(e => c.id + ': ' + e.outerHTML.slice(0, 80)))"
        self.assertEqual(self.pg.evaluate(soltos), [], "1.160.4: nada para clicar dentro dos gráficos")
        self.assertEqual([self.texto(f"#ag-{i} .rot h2") for i in ("tempo", "energia", "comodos", "placar")], ["Tempo", "Energia agora", "Energia por cômodo", "Placar"])
        # 1.53.0: o ícone de cada linha pelo tipo (sem o tipo, o do app); o Tempo com cara de previsão
        ics = self.pg.evaluate("[...document.querySelectorAll('#ag-apps .ag-linhas .ag-l-ic svg')].map(s => s.innerHTML)")
        self.assertEqual(len(ics), 3)
        self.assertIn("m10.5 20.5", ics[0], "o remédio")
        self.assertEqual(ics[2], self.pg.evaluate("document.querySelector('#ag-apps .ag-app-h .rot-ic svg').innerHTML"), "sem o tipo, o ícone do app")
        self.assertEqual(self.pg.evaluate("getComputedStyle(document.querySelector('#ag-apps .ag-linhas li.atrasado .ag-l-ic')).color"),
                         self.pg.evaluate("getComputedStyle(document.querySelector('#ag-apps .ag-linhas li.atrasado small')).color"), "o atrasado em vermelho")
        self.assertEqual((self.texto("#ag-tempo .tp-num b"), self.texto("#ag-tempo .tp-num > span")), ("23°C", "Parcialmente nublado"))
        self.assertEqual(self.texto("#ag-tempo .tp-extra"), "Umidade 61%")
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#ag-tempo .tp-dias li").all_inner_texts()][:2], ["Hoje", self.pg.evaluate("['Dom','Seg','Ter','Qua','Qui','Sex','Sáb'][(new Date(Date.now() + 864e5)).getDay()]")])
        self.assertEqual(self.pg.locator("#ag-tempo .tp-dias li").count(), 5, "cinco dias lado a lado")
        self.assertEqual(self.pg.locator("#ag-tempo .tp-dias li.chove").count(), 2, "os de chuva forte em azul")
        # 1.55.0 (o dono: "capricha em um estilo mais bonito de mostrar a distribuição da energia"): a rosca com o total no meio
        # e a legenda (a cor, os watts e a porcentagem do total); o que não coube vira Outros
        leg = [t.split("\n") for t in self.pg.locator("#ag-energia .en-leg li").all_inner_texts()]
        self.assertGreaterEqual(len(leg), 2, leg)
        self.assertEqual(self.pg.locator("#ag-energia .en-rosca circle").count(), len(leg) + 1, "um arco por parte, mais o trilho")
        self.assertEqual(self.texto("#ag-energia .en-centro b").replace("\n", ""), self.texto("#ag-energia .en-centro b"))
        self.assertTrue(self.texto("#ag-energia .en-centro b").endswith("W"), self.texto("#ag-energia .en-centro b"))
        pcts = [float(x[-1].rstrip("%").replace(",", ".")) for x in leg]
        self.assertAlmostEqual(sum(pcts), 100, delta=1.5, msg=f"as partes somam o total ({leg})")
        cores = self.pg.evaluate("[...document.querySelectorAll('#ag-energia .en-leg li > i')].map(i => getComputedStyle(i).backgroundColor)")
        self.assertEqual(len(set(cores)), len(cores), "uma cor por parte")
        self.pg.locator("#ag-energia").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-energia.png"))
        # 1.137.0 (o dono: "deixa o placar naquele modelo padrão bonitão"): o duelo da CronologIA, a coroa em quem está na frente
        self.assertEqual(self.pg.locator("#ag-placar .pl-nome").all_inner_texts(), ["Ana", "Beto"])
        self.assertEqual(self.pg.locator("#ag-placar .pl-lado .pl-pts").all_inner_texts(), ["42", "30"])
        self.assertEqual(self.pg.locator("#ag-placar .pl-lado.lider .pl-coroa").count(), 1)
        self.assertEqual(self.texto("#ag-placar .pl-lado.lider .pl-nome"), "Ana")
        self.assertEqual(self.pg.get_attribute("#ag-placar .pl-cabo", "aria-label"), "Ana 42 pontos, Beto 30 pontos")
        self.assertEqual(self.pg.get_attribute("#ag-placar .pl-cabo > span", "style"), "width:58.3%")
        self.assertEqual((self.texto("#ag-placar .pl-pe"), self.texto("#ag-placar .ag-premio")), ("Ana na frente por 12 pontos", "Pizza no sábado"))
        self.pg.locator("#ag-placar").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-placar.png"))
        for larg in (390, 320):
            self.pg.set_viewport_size({"width": larg, "height": 900})
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{larg} px: nada sai da tela")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-agora.png"), full_page=True)
        # um cartão fecha e o aparelho lembra
        self.pg.click('#ag-tempo .rot')
        self.pg.wait_for_selector("#ag-tempo.fechada")
        # sem a IA, o Mais volta para o Agora e não tem a linha dele
        self.pg.set_viewport_size({"width": 390, "height": 900})
        self.pg.click('.cab-bts [data-a="mais"]')
        self.assertEqual((self.texto(".cab-tela .voltar"), self.pg.locator(".mais-menu .linha b").all_inner_texts()), ("Gráficos", ["Quadros", "Configurações", "Sobre"]))
        # com a IA: abre na Conversa, e o Agora é a primeira linha do Mais (o ‹ volta para o Mais)
        S.salvar_config({"ia_on": True})
        self.recarregar()
        self.pg.wait_for_selector("#ch-lista")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector("#ag-placar")
        self.assertEqual((self.texto(".cab-tela h1"), self.texto(".cab-tela .voltar")), ("Gráficos", "Mais"))
        self.assertTrue(self.pg.locator("#ag-tempo").evaluate("el => el.classList.contains('fechada')"), "o Tempo continua fechado")
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")
        # no computador, o Agora na barra lateral, e os cartões em duas colunas
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.click('#lado [data-a="lado-ir"][data-v="agora"]')
        self.pg.wait_for_selector("#ag-energia")
        self.assertEqual(self.pg.get_attribute('#lado [data-v="agora"]', "aria-current"), "page")
        # 1.97.4 (o dono: "pq o gráfico mostra o mais, se ele não veio da sessão mais?"): pela barra lateral, sem o ‹ Mais; o Mais também sem o ‹
        self.assertEqual(self.pg.locator(".cab-tela .voltar").count(), 0)
        self.pg.click('#lado [data-a="lado-ir"][data-v="mais"]')
        self.pg.wait_for_selector(".mais-menu")
        self.assertEqual(self.pg.locator(".cab-tela .voltar").count(), 0)
        self.pg.click('#lado [data-a="lado-ir"][data-v="agora"]')
        self.pg.wait_for_selector("#ag-energia")
        ys = self.pg.evaluate("[...document.querySelectorAll('.ag-grade > .card')].slice(0, 2).map((c) => Math.round(c.getBoundingClientRect().top))")
        self.assertEqual(ys[0], ys[1], "duas colunas")
        self.pg.locator("#ag-energia").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-energia-pc.png"))
        # 1.55.2 (o dono: "energia por cômodo era para deixar como estava, só o energia agora era para mudar"): as barras
        # 1.97.0: o desenho próprio da Energia por cômodo são as barras (vis barras)
        self.assertEqual((self.pg.locator("#ag-comodos .en-rosca").count(), self.pg.locator("#ag-comodos .vis-bar .vis-b-t").count() > 0), (0, True))
        # com os quadros desligados e as Cotas escondidas: 1.167.0, a frase da família e o caminho para a Ordem dos cartões (o botão
        # Quadros, de quando não há dado nenhum, está no test_sem_nada_sem_apps_e_quando_falha)
        q = S.ler_config()["quadro"]
        # 1.150.1: as Cotas aparecem com algum app ligado; escondidas na Ordem dos cartões, a tela fica vazia (1.170.1: o Hoje nos apps
        # também escondido: com os apps fechados, ele fica e diz quem não respondeu)
        S.salvar_config({"quadro": dict(q, listas=[dict(l, ligada=False) for l in q["listas"]]), "graficos_ocultos": ["cotas", "hoje"]})
        a.fechar(); b.fechar()
        S._agora_cache.update(t=0.0, v=None)
        self.recarregar()
        self.pg.click('#lado [data-a="lado-ir"][data-v="agora"]')
        self.pg.wait_for_selector("#ag-nada")
        self.assertEqual(self.texto("#ag-nada"), "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões.")
        self.pg.click("#app .ordem-fim")
        self.pg.wait_for_selector(".janela .gr-linha")
        self.assertEqual(self.pg.locator(".janela .gr-linha .sw.on").count(), 0, "todos desligados, e cada um liga ali")
        self.assertEqual(self.erros, [])

    def test_1_79_a_janela_do_quadro_nao_pula(self):
        """1.79.0 (o dono, na janela do quadro: "conforme vou clicando nos botões o scroll vai se alterando loucamente e a tela
        vai se movendo sozinha"): a janela é desenhada de novo a cada toque; o Fechar tudo nasce à vista e a rolagem volta depois
        dele, então o botão tocado fica no mesmo lugar, também no fim da rolagem."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir()
        self.quadros()
        self.pg.click('.qd-lista[data-qd="energia"] [data-a="qd-editar"]')
        self.pg.wait_for_selector("#qd-onde .qd-grade")
        # o que chega depois de abrir (os sensores do Automático) já chegou (1.137.1: a Prévia saiu da janela, é uma janelinha)
        self.pg.wait_for_selector("#qd-modo .qd-esc li")
        # 1.82.2 (o dono: "sub opções devem estar com recuo maior"): a grade do Bloco no quadro recuado do PADROES.md
        self.assertEqual(self.pg.locator("#qd-onde > .sub-op > .sub-box > .qd-grade").count(), 1)
        recuo = self.pg.evaluate("(() => { const t = document.querySelector('#qd-onde > .dobra-campo').getBoundingClientRect(), b = document.querySelector('#qd-onde .sub-box').getBoundingClientRect(); return Math.round(b.left - t.left); })()")
        self.assertGreaterEqual(recuo, 20, "recuado até depois do ícone do título")
        self.pg.set_viewport_size({"width": 390, "height": 520})
        rolagem = "document.querySelector('#janela .janela').scrollTop"
        self.pg.evaluate(rolagem + " = 99999")
        self.assertGreater(self.pg.evaluate(rolagem), 0, "a janela rola")
        for v in ("esq_cima", "meio_meio", "dir_baixo", "esq_baixo"):
            bt = f'#qd-onde [data-a="qd-bloco"][data-v="{v}"]'
            self.pg.locator(bt).wait_for(state="visible")  # a janela pode estar sendo desenhada de novo (o estado que chega)
            self.pg.locator(bt).scroll_into_view_if_needed()  # o clique rolaria até ele antes de tocar
            antes, topo = self.pg.evaluate(rolagem), self.pg.locator(bt).bounding_box()["y"]
            self.pg.click(bt)
            self.pg.wait_for_selector(bt + '[aria-checked="true"]')
            self.pg.wait_for_timeout(100)
            self.assertEqual((self.pg.evaluate(rolagem), self.pg.locator(bt).bounding_box()["y"]), (antes, topo), v)

    def test_1_88_a_previa_pede_de_novo_com_o_tempo(self):
        """1.88.0 (a sobra da 1.83.0: "a Prévia não se atualiza sozinha com o tempo"): com a janela do quadro aberta e nada
        mudando, a Prévia pede de novo a cada PREVIA_VIVA_MS (30 s; aqui, 400 ms); fechada a janela, para."""
        pedidos = []
        self.pg = None
        self.abrir(tema="light")
        self.pg.add_init_script("window.CORRERIA_PREVIA_VIVA = 400")
        self.recarregar()
        self.pg.on("request", lambda r: pedidos.append(1) if r.url.endswith("/api/quadro/previa") else None)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.click('#qd-pronto [data-a="qd-ver"][data-v=""]')
        self.pg.wait_for_selector("#qd-previa-corpo.exemplo")
        self.pg.wait_for_timeout(1500)
        self.assertGreaterEqual(len(pedidos), 3, f"a Prévia pediu de novo, sem mudança ({len(pedidos)})")
        self.pg.keyboard.press("Escape")  # 1.137.1: fecha só a Prévia, e ela para
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.pg.wait_for_timeout(500)
        n = len(pedidos)
        self.pg.wait_for_timeout(1000)
        self.assertEqual(len(pedidos), n, "fechada a Prévia, para")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#janela .janela", state="detached")

    def test_1_83_a_previa_do_item_na_janela_do_quadro(self):
        """1.83.0 (o dono: "como podemos criar um modo de prévisualização dos itens dos quadros? pq hoje para cada alteração que
        faço nos quadros, preciso fechar tudo e ir para tela cheia…"; "como ele é em modo linha, como é em modo card?"): a
        Prévia do item, com o que está escolhido agora, sem salvar. 1.137.1 (o dono, com o print do Novo quadro: "nao gostei da
        previa ao lado ali, coloca em cada botão do quadro no lado direito a opção de abrir a prévia e dai abre uma telinha com
        a prévia (lembrar de ter nessa telinha a opção 'Como Mostrar'…)"; "deve aparecer lá também"): o olho à direita de cada
        opção de O que mostrar escolhe a opção e abre a Prévia numa janelinha por cima, com o Como mostrar e as Colunas, que
        continuam no editor; num quadro que já existe, o Ver prévia no alto. O X, o Esc e o toque fora fecham só a janelinha."""
        from tests.test_rondas import AppDaRonda, ferr
        a = AppDaRonda("CronologIA", [ferr("agora")], {"agora": {"linhas": [], "placar": {"periodo": {"nome": "23 a 29 de nov"}, "pontos": {"Ana": 42, "Beto": 30}, "lider": "Ana", "premio": "Pizza no sábado"}}})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "cronologia")
        self.addCleanup(S.APPS._ferr.clear)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:  # a CronologIA dos nove blocos (os fixos dela)
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        antes = json.dumps(S.ler_config()["quadro"], sort_keys=True)
        pedidos = []
        self.abrir(tema="light")
        self.pg.on("request", lambda r: pedidos.append(json.loads(r.post_data)["lista"]) if r.url.endswith("/api/quadro/previa") else None)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-pronto .qd-pr-op")
        self.assertEqual(self.pg.locator("#qd-previa").count(), 0, "sem a Prévia ao lado")
        self.pg.wait_for_timeout(300)
        self.assertEqual(pedidos, [], "fechada, a Prévia não pede nada")
        # 1.98.1: o Novo quadro grava com o Adicionar; um quadro que já existe, com o Salvar (abaixo)
        self.assertEqual(self.pg.locator('#janela [data-a="qd-salvar"]').inner_text().strip(), "Adicionar")
        caixa = lambda s: self.pg.locator(s).bounding_box()  # noqa: E731
        op, olho = caixa("#qd-pronto .qd-escolha > .qd-prontos .rd-pronta"), caixa("#qd-pronto .qd-escolha > .qd-prontos .qd-ver-ic")
        self.assertLess(abs(op["x"] + op["width"] - 9 - (olho["x"] + olho["width"])), 2, "o olho à direita, dentro da opção")
        # 1.139.0 (o dono: "As bordas do olho ali ficaram muito próximas a borda do card"): folga em cima e embaixo
        self.assertGreaterEqual(min(olho["y"] - op["y"], op["y"] + op["height"] - olho["y"] - olho["height"]), 8)
        self.assertEqual(self.pg.get_attribute('#qd-pronto [data-a="qd-ver"][data-v=""]', "aria-label"), "Prévia de Meus sensores")
        self.pg.click('#qd-pronto [data-a="qd-ver"][data-v=""]')
        self.pg.wait_for_selector("#qd-ver #qd-previa-corpo.exemplo")
        self.assertEqual(self.texto("#qd-ver-t"), "Prévia")
        # 1.138.0 (o dono: "a opção como mostrar e colunas deve ficar acima e a prévia em si embaixo")
        ordem = self.pg.evaluate("[...document.querySelector('.qd-ver-caixa').children].map(c => c.id || c.className)")
        self.assertGreater(ordem.index("qd-ver-previa"), ordem.index("qd-ver-colunas"), ordem)
        # 1.89.0 (o dono: "você pode montar dados ficticios, para a prévia é o melhor do que só dizer que não tem nada")
        # 1.119.0 (o dono: "Tira aquele texto: exemplo ainda não há nada"): o exemplo, sem o aviso em cima
        self.assertEqual((self.pg.locator("#qd-previa .qp-exemplo").count(), self.texto("#qd-previa .rot h2")), (0, "Novo quadro"),
                         "o Novo quadro, ainda sem sensores: o exemplo, sem o aviso")
        self.assertGreater(self.pg.locator("#qd-previa dl.ag-qd dt").count(), 0, "com os sensores da casa inventada")
        self.assertEqual(self.pg.locator("#qd-ver-estilo .chip").all_inner_texts(), ["Linhas", "Cartões"], "o Como mostrar na janelinha")
        # 1.139.0 (o dono: "A tela deve ficar no padrão de retrair e lá embaixo antes da prévia deve ter um título chamado
        # Prévia retraível"): cada campo da janelinha fecha pelo título, a Prévia também, e o Abrir tudo e o Fechar tudo no alto
        self.assertEqual(self.pg.locator("#qd-ver .dobra-campo").all_inner_texts(), ["Como mostrar", "Colunas", "Prévia"])
        dt = lambda: self.pg.locator("#qd-ver .jn-cab .dt-cab .dt-l").text_content().strip()  # noqa: E731
        self.assertEqual(dt(), "Fechar tudo")
        self.pg.click("#qd-ver-previa > .dobra-campo")
        self.pg.wait_for_selector("#qd-ver-previa.fechado")
        self.assertFalse(self.pg.locator("#qd-previa-corpo").is_visible())
        self.pg.click("#qd-ver .jn-cab .dt-cab")
        self.pg.wait_for_function("document.querySelectorAll('#qd-ver .campo.fechado').length === 3")
        self.assertIn("· Linhas", self.texto("#qd-ver-estilo > .dobra-campo"), "fechado, o escolhido ao lado")
        self.pg.wait_for_function("document.querySelector('#qd-ver .dt-cab .dt-l').textContent.trim() === 'Abrir tudo'")
        self.pg.click("#qd-ver .jn-cab .dt-cab")
        self.pg.wait_for_function("!document.querySelector('#qd-ver .campo.fechado')")
        self.assertTrue(self.pg.locator("#qd-previa-corpo").is_visible())
        self.assertEqual(self.pg.locator("#qd-ver").count(), 1, "abrir e fechar não fecha a janelinha")
        # o Esc fecha só a Prévia
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.pg.wait_for_selector("#janela #qd-pronto")
        # um quadro pronto pelo olho: escolhe e abre a Prévia dele, o cartão dos Gráficos no desenho próprio (1.97.0)
        self.pg.click('#qd-pronto [data-a="qd-ver"][data-v="clima"]')
        self.pg.wait_for_function("(document.querySelector('#qd-previa .rot h2') || {}).textContent === 'Clima da casa' && !!document.querySelector('#qd-previa .vis-num')")
        self.assertEqual(self.pg.get_attribute('#qd-pronto [data-a="qd-modelo"][data-v="clima"]', "aria-checked"), "true", "o olho também escolhe")
        self.assertEqual((self.texto("#qd-previa .rot h2"), self.pg.locator("#qd-previa .vis-n-t span").first.inner_text()), ("Clima da casa", "Sala"))
        self.assertEqual(self.pg.locator("#qd-previa .rot[data-dobra], #qd-previa .dobra-ic").count(), 0, "o título do cartão não fecha: é só para ver")
        self.assertTrue(self.pg.evaluate("document.getElementById('qd-previa-corpo').inert"), "o Tab e o toque passam pela Prévia")
        # Linhas › Cartões e as Colunas, na janelinha: a prévia muda, e o editor atrás junto
        self.pg.click('#qd-ver-estilo [data-v="cartoes"]')
        self.pg.wait_for_selector("#qd-previa .qd-cards .qd-card")
        self.pg.wait_for_selector("#qd-previa-corpo:not(.lendo)")
        self.assertEqual((self.pg.locator("#qd-previa dl.ag-qd").count(), self.pg.get_attribute("#qd-previa .qd-cards", "style").split(";")[0]), (0, "--c:2"))
        self.assertEqual(self.pg.get_attribute('#qd-estilo [data-v="cartoes"]', "aria-checked"), "true", "o mesmo Como mostrar do editor")
        self.pg.click('#qd-ver-colunas [data-v="3"]')
        self.pg.wait_for_selector('#qd-previa .qd-cards[style^="--c:3;"]')
        self.assertEqual(pedidos[-1], {"nome": "Clima da casa", "pronta": "clima", "sensores": [], "estilo": "cartoes", "colunas": 3}, "o que a janela tem agora, sem salvar")
        # 1.91.1 (o dono: "pq quando coloco uma coluna, mostra 2?"): cartões numa coluna, uma coluna na Prévia
        self.pg.click('#qd-ver-colunas [data-v="1"]')
        self.pg.wait_for_selector('#qd-previa .qd-cards[style^="--c:1;"]')
        # o X fecha; o Como mostrar do editor vale na Prévia aberta depois
        self.pg.click('#qd-ver [data-a="qd-ver-fechar"]')
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.pg.click('#qd-pronto [data-a="qd-modelo"][data-v="saldo"]')
        self.pg.click('#qd-estilo [data-v="cartoes"]')
        self.pg.click('#qd-editor .qd-ver-linha [data-a="qd-ver"]')  # 1.158.0: escolhido, a lista fecha e fica o Ver prévia
        self.pg.wait_for_selector("#qd-previa .qd-c-resumo")
        self.pg.wait_for_selector("#qd-previa-corpo:not(.lendo)")
        self.assertEqual(self.texto("#qd-previa .rot h2"), "Saldo e mês")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela no celular")
        self.pg.wait_for_timeout(300)  # o fim do esmaecer
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-previa-celular.png"))
        # o toque fora fecha
        self.pg.mouse.click(8, 8)
        self.pg.wait_for_selector("#qd-ver", state="detached")
        # Meus sensores: com a Prévia fechada, escrever não pede nada; aberta, o que está escrito agora
        self.pg.click("#qd-pronto > .dobra-campo")  # 1.158.0: a lista fechou com o escolhido; o título abre de novo
        self.pg.click('#qd-pronto [data-a="qd-modelo"][data-v=""]')
        n = len(pedidos)
        self.pg.type("#qd-nome", "Cozinha", delay=20)
        self.pg.fill("#qd-busca", "roteador")
        self.pg.wait_for_function("document.querySelectorAll('#qd-achados .btn').length === 2")
        self.pg.click('#qd-achados [data-v="sensor.roteador_cpu"]')
        self.pg.wait_for_timeout(300)
        self.assertEqual(len(pedidos), n, "fechada, a Prévia não pede nada")
        self.pg.click('#qd-editor .qd-ver-linha [data-a="qd-ver"]')
        self.pg.wait_for_function("(document.querySelector('#qd-previa .rot h2') || {}).textContent === 'Cozinha' && !!document.querySelector('#qd-previa dl.ag-qd') && !document.querySelector('#qd-previa-corpo.exemplo')")
        self.assertEqual(self.texto("#qd-previa dl.ag-qd"), "Roteador Uso do CPU\n20%")
        self.assertLessEqual(len(pedidos) - n, 2, f"um pedido ao abrir ({pedidos[n:]})")
        self.assertEqual(json.dumps(S.ler_config()["quadro"], sort_keys=True), antes, "a Prévia não grava nada")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        # no computador: a janela larga da família e a janelinha no meio, por cima
        self.pg.set_viewport_size({"width": 1280, "height": 800})
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.click('#qd-pronto [data-a="qd-modelo"][data-v="saldo"]')
        self.pg.click('#qd-estilo [data-v="cartoes"]')
        self.pg.click('#qd-editor .qd-ver-linha [data-a="qd-ver"]')
        self.pg.wait_for_selector("#qd-previa .qd-c-resumo")
        self.pg.wait_for_selector("#qd-previa-corpo:not(.lendo)")
        self.pg.wait_for_selector("#qd-ver .qd-ver-caixa", state="visible")  # no CI, a janelinha às vezes ainda não tinha caixa
        # 1.152.2: no CI, a janela de trás às vezes ainda era refeita (o bounding_box dela vinha None): as duas caixas medidas de
        # uma vez, no mesmo quadro, depois de as duas estarem na tela
        medir = """() => { const j = document.querySelector('#janela .janela'), v = document.querySelector('#qd-ver .qd-ver-caixa');
          if (!j || !v) return null; const a = j.getBoundingClientRect(), b = v.getBoundingClientRect();
          if (!(a.width > 0 && b.width > 0 && Math.abs(b.x + b.width / 2 - 640) < 2)) return null;
          return [{ x: a.x, width: a.width }, { x: b.x, width: b.width }]; }"""
        self.pg.wait_for_function(f"({medir})()")
        jn, pv = self.pg.evaluate(medir)
        # 1.111.0 (o PADROES.md, «Janelas largas»): até 1280 px, sem passar da tela ao lado da barra lateral (272 + 48)
        self.assertAlmostEqual(jn["width"], min(1280, 1280 - 272 - 48), delta=1, msg="a janela larga da família")
        self.assertLessEqual(pv["width"], 560)
        self.assertLess(abs(pv["x"] + pv["width"] / 2 - 640), 2, "a janelinha no meio")
        self.pg.wait_for_timeout(300)
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-previa-computador.png"))
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        # o Placar, pela CronologIA: num quadro que já existe, o Ver prévia no alto; na janelinha, Confortável e Compacto
        self.pg.click('.qd-lista[data-qd="placar"] [data-a="qd-editar"]')
        self.assertEqual(self.texto("#qd-editor .qd-ver-linha .btn"), "Ver prévia")
        self.pg.click('#qd-editor [data-a="qd-ver"]')
        self.pg.wait_for_selector("#qd-previa .pl-duelo")
        self.assertEqual((self.pg.locator("#qd-previa .pl-nome").all_inner_texts(), self.texto("#qd-previa .ag-premio")), (["Ana", "Beto"], "Pizza no sábado"))
        self.pg.click('#qd-ver-tamanho [data-v="compacto"]')
        self.pg.wait_for_selector("#qd-previa .ag-pag.compacto")
        self.assertEqual(self.pg.locator("#qd-previa .ag-premio").count(), 0, "o compacto sem o prêmio")
        self.assertEqual((self.pg.locator("#qd-previa .pl-rank .pl-m b").all_inner_texts(), self.pg.locator("#qd-previa .pl-rank .pl-pts").all_inner_texts()),
                         (["Ana", "Beto"], ["42", "30"]), "o compacto: o ranking")
        self.assertEqual(self.pg.locator("#qd-previa .pl-pe").count(), 0, "o compacto sem a linha de baixo")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        # o que só a Tela cheia da CronologIA desenha: 1.98.0, um exemplo inventado e a frase do que é, sem pedir ao servidor
        n = len(pedidos)
        self.pg.click('.qd-lista[data-qd="aseguir"] [data-a="qd-editar"]')
        self.pg.click('#qd-editor [data-a="qd-ver"]')
        self.pg.wait_for_selector("#qd-previa .ag-qd")
        self.assertEqual((self.texto("#qd-previa .rot h2"), self.texto("#qd-previa .qp-exemplo")), ("A seguir", "Exemplo. O próximo compromisso do CronologIA."))
        self.assertEqual(self.pg.locator("#qd-previa .ag-qd dt").first.inner_text(), "Dentista do Beto")
        self.assertEqual(self.pg.locator("#qd-previa .qp-nada").count(), 0)
        self.assertEqual(self.pg.locator("#qd-ver .campo:not(#qd-ver-previa)").count(), 0, "sem o Como mostrar, que esse quadro não tem; só o da Prévia (1.139.0)")
        self.assertEqual(self.pg.locator('#janela [data-a="qd-salvar"]').inner_text().strip(), "Salvar")
        self.pg.wait_for_timeout(400)
        self.assertEqual(len(pedidos), n)
        self.assertEqual(json.dumps(S.ler_config()["quadro"], sort_keys=True), antes)
        # 1.84.0: o Acontecendo agora, um fixo da CronologIA à parte do A seguir, com a frase dele
        self.pg.keyboard.press("Escape")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        self.pg.click('.qd-lista[data-qd="agora"] [data-a="qd-editar"]')
        self.pg.click('#qd-editor [data-a="qd-ver"]')
        self.pg.wait_for_selector("#qd-previa .ag-qd")
        self.assertEqual((self.texto("#qd-previa .rot h2"), self.texto("#qd-previa .qp-exemplo")),
                         ("Acontecendo agora", "Exemplo. O que está acontecendo agora, do CronologIA. Aparece só quando há algo."))
        self.assertEqual(self.pg.locator("#qd-previa .ag-qd .big dt").inner_text(), "Aula de natação da Ana")
        self.pg.wait_for_timeout(400)
        self.assertEqual(len(pedidos), n)
        # o servidor recusa: o erro no lugar da Prévia
        self.pg.keyboard.press("Escape")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        self.pg.route("**/api/quadro/previa", lambda r: r.fulfill(status=400, content_type="application/json", body=json.dumps({"erro": "Colunas: 1, 2 ou 3."})))
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.click('#qd-pronto [data-a="qd-ver"][data-v=""]')
        self.pg.wait_for_selector("#qd-previa .qp-erro")
        self.assertEqual(self.texto("#qd-previa .qp-erro"), "Colunas: 1, 2 ou 3.")

    def test_1_118_adicionar_e_abrir_outro(self):
        """1.118.0 (o dono, com o Novo investimento do GerencIA: "Esse adicionar e abrir outro é muito legal, faz para todos os
        apps"): no Novo quadro, o Adicionar e abrir outro (com contorno, ao lado do Adicionar) adiciona e deixa a janela aberta,
        com um quadro novo, limpo; editando, não aparece."""
        self.publicar_app()
        self.abrir()
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#quadro")
        self.pg.go_back()
        self.pg.click('.mais-menu [data-a="tela-quadros"]')
        self.pg.wait_for_selector("#quadro-listas")
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-achados .btn")
        self.assertEqual([x.strip() for x in self.pg.locator("#janela .dados-acoes .btn").all_inner_texts()], ["Adicionar e abrir outro", "Adicionar"])
        larg = self.pg.evaluate("[...document.querySelectorAll('#janela .dados-acoes .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertLessEqual(abs(larg[0] - larg[1]), 1, f"do mesmo tamanho ({larg})")
        self.pg.fill("#qd-nome", "Rede de casa")
        self.pg.fill("#qd-busca", "roteador")
        self.pg.wait_for_function("document.querySelectorAll('#qd-achados .btn').length === 2")
        self.pg.click('#qd-achados [data-v="sensor.roteador_cpu"]')
        self.pg.click('#janela [data-a="qd-outro"]')
        self.aviso("Adicionado. Pode adicionar o próximo.")
        self.assertIn("Rede de casa", [l["nome"] for l in S.ler_config()["quadro"]["listas"]])
        self.assertEqual((self.pg.locator("#janela").count(), self.pg.input_value("#qd-nome"), self.pg.locator(".qd-esc li").count()), (1, "", 0),
                         "a janela fica, com um quadro novo, limpo")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        self.pg.click('.qd-lista:has-text("Rede de casa") .qd-abre')
        self.pg.wait_for_selector("#janela [data-a='qd-salvar']")
        self.assertEqual(self.pg.locator("#janela [data-a='qd-outro']").count(), 0, "editando: sem o Adicionar e abrir outro")

    def test_1_47_quadro_de_sensores_da_tela_cheia(self):
        """1.47.0: Configurações › Opções › Tela cheia › Quadro de sensores: as duas listas prontas, o tempo de troca e uma lista
        da pessoa, com os sensores do Home Assistant que ela escolhe (aqui, os de exemplo). Na Tela cheia, a lista da vez vai para
        o painel da CronologIA."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.121.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir()
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#quadro")
        self.assertEqual(self.pg.get_attribute("#quadro-cheia .sw", "aria-checked"), "true", "1.52.0: o Quadro no painel, no cartão da Tela cheia")
        # 1.60.0 (o dono: "nas configs a parte de quadro deve só indicar se usa ou não"): nas Opções, só a chave
        self.assertEqual((self.pg.locator("#quadro .sw").count(), self.pg.locator("#quadro-listas").count()), (1, 0))
        self.assertEqual(self.pg.get_attribute("#quadros-chave .sw", "aria-checked"), "true")
        self.pg.go_back()
        self.pg.click('.mais-menu [data-a="tela-quadros"]')
        self.pg.wait_for_selector("#quadro-listas")
        self.assertEqual(self.texto(".cab-tela h1"), "Quadros")
        # 1.113.0 (o dono: "tirar o card 'listas'… criando cards para cada uma delas… bem no padrão rondas"): um cartão por bloco
        self.assertEqual(self.pg.locator("#quadro-listas > section.card.qd-bloco").count(), 9)
        self.assertEqual(self.pg.locator("#quadro, .qd-lead").count(), 0, "sem o cartão Listas")
        # 1.52.0: o Tempo (aqui, desligado para o resto do teste)
        self.assertEqual(self.texto('.qd-lista[data-qd="tempo"] .qd-abre span'), "A previsão do Home Assistant.")
        self.pg.click('.qd-lista[data-qd="tempo"] .sw')
        self.pg.wait_for_selector('.qd-lista[data-qd="tempo"] .sw[aria-checked="false"]')
        # 1.50.0: dois blocos, cada um com o seu tempo e as suas listas; o Placar no do meio
        self.assertEqual(self.pg.locator("#qd-esq_baixo .chips-tempo .chip").all_inner_texts(), ["15 s", "30 s", "1 min", "2 min", "5 min", "Outro"])
        self.assertEqual(self.pg.locator('#qd-esq_baixo .chip[aria-checked="true"]').inner_text(), "1 min")
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#qd-esq_baixo .qd-lista").all_inner_texts()], ["Tempo", "Energia agora", "Energia por cômodo"])
        self.assertEqual(self.pg.locator("#qd-esq_baixo > .qd-bloco-corpo > .qd-lista").count(), 3, "1.113.0: os quadros direto no cartão")
        # 1.59.0 (o dono: "ali no tempo ter botão de colocar outro tempo"): o Outro abre o campo dos segundos
        self.pg.click('#qd-esq_baixo [data-a="qd-tempo-outro"]')
        self.pg.fill("#qd-outro-esq_baixo", "90")
        self.pg.click('#qd-esq_baixo [data-a="qd-tempo-salvar"]')
        self.pg.wait_for_function("document.querySelector('#qd-esq_baixo .qd-vis').textContent.endsWith('1 min 30 s')")
        self.assertEqual(S.ler_config()["quadro"]["trocas"]["esq_baixo"], 90)
        self.assertEqual(self.pg.locator('#qd-esq_baixo .chip[aria-checked="true"]').inner_text(), "Outro")
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#qd-meio_baixo .qd-lista").all_inner_texts()], ["Placar"])
        self.assertEqual(self.texto('.qd-lista[data-qd="energia"] .qd-abre span'), "Automático: a Energia do Home Assistant.")
        self.assertEqual(self.pg.locator('.qd-lista[data-qd="energia"] .abre-sep').count(), 1, "a linha em pé entre o nome e a chave")
        self.assertEqual(self.pg.locator("#qd-meio_baixo .chip").count(), 0, "1.158.0: com um quadro só, nada troca: sem o Trocar a cada")
        self.pg.click('#qd-esq_baixo .chip[data-v="15"]')
        self.pg.wait_for_selector('#qd-esq_baixo .chip[data-v="15"][aria-checked="true"]')
        self.assertEqual(S.ler_config()["quadro"]["trocas"]["esq_baixo"], 15)
        # 1.113.0: o bloco é um cartão com o cabeçalho da família (o ícone num quadrado de 38 px e o título), quantos aparecem e
        # o tempo embaixo; fecha pelo título, e o aparelho lembra
        h = self.pg.locator("#qd-esq_baixo > .rot")
        # 1.76.0: nove blocos, com o nome do lugar na tela («Inferior esquerdo» é o de baixo da esquerda, o de antes)
        self.assertEqual(h.locator("h2").inner_text(), "Inferior esquerdo")
        self.assertRegex(self.texto("#qd-esq_baixo > .qd-vis"), r"^\d+ de \d+ à vista · 15 s$")
        self.assertEqual(round(self.pg.evaluate("document.querySelector('#qd-esq_baixo > .rot .rot-ic').getBoundingClientRect().width")), 38)
        h.click()
        self.pg.wait_for_selector("#qd-esq_baixo.fechada")
        # 1.93.0: fechado, o corpo continua no lugar (a busca procura nele), só escondido
        self.assertEqual((self.pg.locator("#qd-esq_baixo .chip:visible").count(), self.pg.get_attribute("#qd-esq_baixo > .rot", "aria-expanded")), (0, "false"))
        self.assertIn("qd-bloco-esq_baixo", self.pg.evaluate("localStorage.getItem('correria-fechadas')"))
        self.pg.locator("#qd-esq_baixo > .rot").click()
        self.pg.wait_for_selector("#qd-esq_baixo:not(.fechada) .chip")
        self.pg.click('.qd-lista[data-qd="comodos"] .sw')
        self.pg.wait_for_selector('.qd-lista[data-qd="comodos"] .sw[aria-checked="false"]')
        self.assertFalse(next(l for l in S.ler_config()["quadro"]["listas"] if l["id"] == "comodos")["ligada"])
        # 1.84.0 (o dono: "separar o agora e o depois em itens separados para ser adicionado em diferentes quadros"): o
        # Acontecendo agora é um quadro à parte, no bloco Centro, desligado de início; ligado aqui para o resto do teste
        ag = self.pg.locator('#qd-meio_meio .qd-lista[data-qd="agora"]')
        self.assertEqual((ag.count(), self.texto('.qd-lista[data-qd="agora"] .qd-abre b'), self.texto('.qd-lista[data-qd="agora"] .qd-abre span')),
                         (1, "Acontecendo agora", "O que está acontecendo agora, do CronologIA. Aparece só quando há algo."))
        self.assertEqual(ag.locator(".sw").get_attribute("aria-checked"), "false")
        self.assertTrue(ag.locator(".qd-abre b svg.ic-s path").get_attribute("d").startswith("M22 12h-2.48"), "o ícone do pulso, como no painel da CronologIA")
        ag.locator(".sw").click()
        self.pg.wait_for_selector('.qd-lista[data-qd="agora"] .sw[aria-checked="true"]')
        self.assertTrue(next(l for l in S.ler_config()["quadro"]["listas"] if l["id"] == "agora")["ligada"])
        # uma lista nova: o nome, a busca e os sensores escolhidos
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-achados .btn")
        # 1.54.0 (o dono: "abrir em nova janela, ficou feio abrindo na mesma"): o editor numa janela; o Voltar fecha
        self.assertEqual((self.pg.locator("#janela #qd-editor").count(), self.texto("#janela .jn-cab h2")), (1, "Novo quadro"))
        self.assertEqual(self.pg.locator("#app #qd-editor").count(), 0)
        # 1.56.0 (o dono: "faltando opção de retrair nos sensores ali, não colocamos o retrair como padrão?"): cada campo fecha
        # pelo título (o nome não); fechado, o escolhido ao lado, e o aparelho lembra
        # 1.73.0: o Como mostrar (linhas ou cartões) e as Colunas
        self.assertEqual(self.pg.locator("#qd-editor .dobra-campo").all_inner_texts(), ["O que mostrar", "Bloco na Tela cheia", "Como mostrar", "Colunas", "Sensores (0 de 8)", "Adicionar sensor"])
        self.assertEqual(self.pg.locator('#qd-editor .dobra-campo[data-campo="Nome do quadro"]').count(), 0, "o nome não fecha")
        self.pg.click('#qd-editor .dobra-campo[data-campo="Sensores"]')
        self.pg.wait_for_selector('#qd-editor .campo.fechado > .dobra-campo[data-campo="Sensores"]')
        self.assertIn("· Nenhum", self.texto('#qd-editor .campo.fechado > .dobra-campo'))
        self.assertFalse(self.pg.locator("#qd-editor .campo.fechado .vazio").is_visible())
        self.assertIn("Sensores", self.pg.evaluate("localStorage.getItem('correria-campos')"))
        self.pg.click('#qd-editor .dobra-campo[data-campo="Sensores"]')
        self.pg.wait_for_selector('#qd-editor .campo:not(.fechado) > .dobra-campo[data-campo="Sensores"]')
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-editor-quadro.png"))
        self.pg.go_back()
        self.pg.wait_for_function("!document.getElementById('janela')")
        # 1.60.0 (o dono: "se eu altero algo e clico em fechar ou voltar, deve perguntar se quero mesmo descartar sem salvar
        # ou salvar as alterações"): com um nome escrito, o Voltar pergunta; 1.66.0 (o PADROES.md; o dono: "O voltar deve fechar
        # a tela"): o Voltar de novo, com a pergunta aberta, fecha a janela sem salvar
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-achados .btn")
        self.pg.fill("#qd-nome", "Cozinha")
        self.pg.go_back()
        self.pg.wait_for_selector("#sair .sair-caixa")
        self.assertEqual(self.texto("#sair h2"), "Salvar as mudanças?")
        self.assertEqual(self.pg.locator("#sair .btn").all_inner_texts(), ["Descartar", "Salvar"])
        self.pg.go_back()
        self.pg.wait_for_function("!document.getElementById('sair') && !document.getElementById('janela')")
        self.assertNotIn("Cozinha", [l["nome"] for l in S.ler_config()["quadro"]["listas"]], "sem salvar")
        # o X com mudança também pergunta; o Descartar fecha sem salvar
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-achados .btn")
        self.pg.fill("#qd-nome", "Cozinha")
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.wait_for_selector("#sair")
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_function("!document.getElementById('janela')")
        self.assertNotIn("Cozinha", [l["nome"] for l in S.ler_config()["quadro"]["listas"]])
        self.pg.wait_for_selector("#quadro-listas")
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-achados .btn")
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Dê um nome ao quadro.")
        # 1.80.0 (o PADROES.md, «Campo obrigatório»): o nome recusado fica vermelho e, no computador, com o cursor; escrever tira
        self.assertEqual((self.pg.get_attribute("#qd-nome", "aria-required"), self.pg.get_attribute("#qd-nome", "aria-invalid")), ("true", "true"))
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "qd-nome", "no computador, o cursor no nome")
        self.pg.fill("#qd-nome", "Rede")
        self.assertIsNone(self.pg.get_attribute("#qd-nome", "aria-invalid"), "escreveu: sai o vermelho")
        self.pg.fill("#qd-busca", "roteador")
        self.pg.wait_for_function("document.querySelectorAll('#qd-achados .btn').length === 2")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "qd-busca", "o foco continua na busca")
        self.assertIn("Roteador Uso do CPU", self.texto("#qd-achados"))
        self.pg.click('#qd-achados [data-v="sensor.roteador_clientes"]')
        self.pg.click('#qd-achados [data-v="sensor.roteador_cpu"]')
        self.assertEqual(self.pg.locator(".qd-esc li").count(), 2)
        self.assertEqual(self.pg.locator("#qd-achados .btn").count(), 0, "o escolhido sai dos achados")
        self.assertEqual(self.pg.locator('.qd-esc [aria-label="Subir"]').count(), 0, "1.68.0: arrastar, sem o Subir")
        self.arrastar('.qd-esc li:nth-child(2) .grip', '.qd-esc li:nth-child(1)')
        self.pg.wait_for_function("document.querySelector('.qd-esc li').innerText.includes('Uso do CPU')")
        self.assertEqual(self.pg.input_value("#qd-nome"), "Rede", "o nome fica enquanto a tela é refeita")
        self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), self.pg.viewport_size["width"])
        self.pg.locator("#quadro-listas").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-quadro-editor.png"))
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Quadro salvo")
        q = S.ler_config()["quadro"]
        self.assertEqual((q["listas"][-1]["nome"], [x["id"] for x in q["listas"][-1]["sensores"]]), ("Rede", ["sensor.roteador_cpu", "sensor.roteador_clientes"]))
        self.pg.wait_for_selector(f'.qd-lista[data-qd="{q["listas"][-1]["id"]}"]')
        # a Energia agora: os aparelhos da Energia do Home Assistant (Automático) ou os escolhidos; e o bloco
        self.pg.click('.qd-lista[data-qd="energia"] .qd-abre')
        self.pg.wait_for_selector("#qd-modo .qd-esc li")
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#qd-modo .qd-esc li").all_inner_texts()], ["Chuveiro", "Geladeira", "TV da sala"])
        self.assertEqual(self.pg.locator("#qd-nome, #qd-busca").count(), 0, "a pronta não muda de nome; no Automático, sem busca")
        self.assertEqual(self.pg.locator("#qd-editor .sub-tit").count(), 0, "1.55.0: o nome da pronta só no título da janela, uma vez")
        self.pg.click('#qd-modo [data-v="escolher"]')
        self.pg.wait_for_selector("#qd-busca")
        self.assertEqual(self.pg.locator("#qd-editor .qd-campos > .campo .qd-esc li").count(), 3, "começa pelos do Automático")
        self.pg.click('#qd-editor .qd-campos > .campo .qd-esc [data-a="qd-tirar"][data-v="2"]')
        self.pg.wait_for_function("document.querySelectorAll('#qd-achados .btn').length >= 1")
        self.assertNotIn("Roteador", self.texto("#qd-achados"), "só os sensores de potência")
        self.pg.click('#qd-onde [data-v="meio_baixo"]')
        self.pg.evaluate("document.querySelector('#toast').classList.remove('on')")  # o «Quadro salvo» de antes ainda à vista
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Quadro salvo")
        e = next(l for l in S.ler_config()["quadro"]["listas"] if l["id"] == "energia")
        self.assertEqual((e["bloco"], [x["id"] for x in e["sensores"]]), ("meio_baixo", ["sensor.chuveiro_potencia", "sensor.geladeira_potencia"]))
        self.pg.wait_for_selector('#qd-meio_baixo .qd-lista[data-qd="energia"]')
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#qd-meio_baixo .qd-lista").all_inner_texts()], ["Energia agora", "Placar"])
        self.pg.click('#qd-meio_baixo .chip[data-v="30"]')  # com dois no bloco, o tempo de um para o outro
        self.pg.wait_for_selector('#qd-meio_baixo .chip[data-v="30"][aria-checked="true"]')
        self.assertEqual(S.ler_config()["quadro"]["trocas"]["meio_baixo"], 30)
        # 1.68.0 (o dono: "essa opção de subir e descer é muito ruim… arrastar e soltar"): a alça em cada quadro, sem o Subir
        self.assertEqual(self.pg.locator('.qd-lista [data-a="qd-mover"]').count(), 0)
        self.arrastar('#qd-meio_baixo .qd-lista[data-qd="placar"] .grip', '#qd-meio_baixo .qd-lista[data-qd="energia"]')
        self.pg.wait_for_function("document.querySelector('#qd-meio_baixo .qd-lista').dataset.qd === 'placar'")
        self.assertEqual([l["id"] for l in S.ler_config()["quadro"]["listas"] if l["bloco"] == "meio_baixo"], ["placar", "energia"], "foi para cima no bloco")
        self.assertIn("2 sensores.", self.texto(f'.qd-lista[data-qd="{q["listas"][-1]["id"]}"]'))
        # 1.68.0 (o dono: "analisar nossos apps e deixar mais opções prontas para adicionar nos quadros"): no Novo quadro, os
        # quadros prontos; um toque escolhe (sem nome nem sensores), o Salvar põe no quadro, e ele sai da escolha
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector('#qd-pronto [data-a="qd-modelo"][data-v="luzes"]')
        # 1.82.3 (o dono, com o print de «O que mostrar · Meus sensoresOs sensores que você escolher.»): ao lado do título,
        # só o nome do escolhido, sem a linha de explicação colada
        self.assertEqual(self.pg.locator("#qd-pronto .fl-val").text_content().strip(), "· Meus sensores")
        self.pg.click('#qd-pronto [data-v="luzes"]')
        self.pg.wait_for_selector("#qd-pronto.fechado")  # 1.158.0: escolhido, a lista fecha
        self.assertEqual(self.pg.locator("#qd-pronto .fl-val").inner_text().strip(), "· Luzes acesas")
        self.assertEqual(self.pg.locator("#qd-nome, #qd-busca").count(), 0, "um quadro pronto não tem nome nem sensores para escolher")
        self.pg.evaluate("document.querySelector('#toast').classList.remove('on')")
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Quadro salvo")
        self.assertEqual([(l["id"], l["nome"]) for l in S.ler_config()["quadro"]["listas"] if l.get("pronta") == "luzes"], [("luzes", "Luzes acesas")])
        self.pg.wait_for_selector('.qd-lista[data-qd="luzes"]')
        self.assertIn("As luzes acesas agora", self.texto('.qd-lista[data-qd="luzes"]'))
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-pronto")
        self.assertEqual(self.pg.locator('#qd-pronto [data-v="luzes"]').count(), 0, "o que já está no quadro sai da escolha")
        self.pg.go_back()
        self.pg.wait_for_function("!document.getElementById('janela')")
        self.pg.locator("#quadro-listas").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-quadro.png"))
        # na Tela cheia, a lista da vez vai para o painel
        self.pg.set_viewport_size({"width": 1440, "height": 900})
        self.pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=self.PAINEL_FALSO, content_type="text/html"))
        self.pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.recarregar()
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia #painel", state="attached")
        fr = self.frame_do_painel()
        fr.evaluate("window.__q = []; addEventListener('message', (e) => { if (e.data && 'quadro' in e.data) __q.push(e.data.quadro); }); parent.postMessage({painel: 'pronto'}, location.origin);")
        fr.wait_for_function("() => window.__q.some((q) => q && q.titulo)")
        visto = fr.evaluate("window.__q.filter(Boolean).at(-1)")
        self.assertEqual((visto["titulo"], visto["n"], visto["de"]), ("Rede", 1, 1), "uma CronologIA de antes: só o bloco da esquerda, sem o Placar")
        # 1.50.0: a CronologIA 1.124.0 diz que tem os dois blocos: vão os dois, e as setas passam de lista
        fr.evaluate("window.__b = []; addEventListener('message', (e) => { if (e.data && 'blocos' in e.data) __b.push(e.data.blocos); }); parent.postMessage({painel: 'pronto', blocos: 2, placar: true}, location.origin);")
        fr.wait_for_function("() => window.__b.some((b) => b && b.meio)")
        b = fr.evaluate("window.__b.filter(Boolean).at(-1)")
        self.assertEqual((b["esquerda"]["titulo"], b["meio"], b["meio"]["de"]), ("Rede", {"titulo": "Placar", "placar": True, "n": 1, "de": 2}, 2), "o Placar primeiro no meio")
        fr.evaluate("parent.postMessage({painel: 'quadro', bloco: 'meio', passo: 1}, location.origin)")
        fr.wait_for_function("() => { const b = window.__b.filter(Boolean).at(-1); return b.meio && b.meio.titulo === 'Energia agora'; }")
        b = fr.evaluate("window.__b.filter(Boolean).at(-1)")
        self.assertEqual(b["meio"]["linhas"][0], {"nome": "Agora", "valor": "1,29 kW", "destaque": True}, "os escolhidos (o chuveiro e a geladeira)")
        self.assertEqual([l.get("n") for l in b["meio"]["linhas"][1:]], [1200.0, 92.0], "o número das barras")
        fr.evaluate("parent.postMessage({painel: 'placar', tem: false}, location.origin)")
        fr.wait_for_function("() => { const b = window.__b.filter(Boolean).at(-1); return b.meio && b.meio.titulo === 'Energia agora' && b.meio.de === 1; }")
        # 1.76.0 (o dono: "quero que tudo da parte de tela cheia vire blocos"): a CronologIA 1.145.0 diz {blocos: 9}: vão os nove,
        # com os fixos dela no lugar de hoje; a folha só quando ela diz que tem uma agora
        fr.evaluate("parent.postMessage({painel: 'pronto', blocos: 9, placar: true, tem: {folha: false}}, location.origin)")
        fr.wait_for_function("() => window.__b.some((b) => b && 'dir_baixo' in b)")
        b = fr.evaluate("window.__b.filter(Boolean).at(-1)")
        self.assertEqual(sorted(b), sorted(["esq_cima", "esq_meio", "esq_baixo", "meio_cima", "meio_meio", "meio_baixo", "dir_cima", "dir_meio", "dir_baixo"]))
        self.assertEqual((b["esq_cima"]["fixo"], b["esq_meio"]["fixo"], b["meio_cima"]["fixo"], b["dir_cima"], b["esq_baixo"]["titulo"]),
                         ("aseguir", "depois", "tarefasdia", None, "Rede"), "a folha fica de fora até a CronologIA ter uma")
        fr.evaluate("parent.postMessage({painel: 'fixos', tem: {folha: true}}, location.origin)")
        fr.wait_for_function("() => { const b = window.__b.filter(Boolean).at(-1); return b.dir_cima && b.dir_cima.fixo === 'folha'; }")
        # 1.84.0: o Acontecendo agora (ligado acima) só vai com a CronologIA 1.148.0 dizendo que há algo agora; uma de antes não
        # diz (tem sem o agora), e o bloco ficaria vazio
        self.assertIsNone(fr.evaluate("window.__b.filter(Boolean).at(-1).meio_meio"), "a CronologIA de antes: sem o bloco")
        fr.evaluate("parent.postMessage({painel: 'fixos', tem: {folha: true, agora: true}}, location.origin)")
        fr.wait_for_function("() => { const b = window.__b.filter(Boolean).at(-1); return b.meio_meio && b.meio_meio.fixo === 'agora'; }")
        self.assertEqual(fr.evaluate("window.__b.filter(Boolean).at(-1).meio_meio"), {"titulo": "Acontecendo agora", "fixo": "agora", "n": 1, "de": 1})
        fr.evaluate("parent.postMessage({painel: 'fixos', tem: {folha: true, agora: false}}, location.origin)")
        fr.wait_for_function("() => { const b = window.__b.filter(Boolean).at(-1); return b.meio_meio === null && b.dir_cima && b.dir_cima.fixo === 'folha'; }")
        # editar e apagar a lista (1.138.0: o Voltar não sai mais da Tela cheia; o Esc sai)
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("body:not(.cheia)")
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.recarregar()
        self.quadros()
        rede = next(l["id"] for l in S.ler_config()["quadro"]["listas"] if l["nome"] == "Rede")  # a última é a das Luzes acesas
        self.pg.click(f'.qd-lista[data-qd="{rede}"] [data-a="qd-editar"]')
        self.pg.wait_for_selector("#qd-editor")
        self.assertEqual(self.pg.input_value("#qd-nome"), "Rede")
        self.pg.click('#qd-acoes [data-a="dados-pedir"]')
        self.pg.click('#qd-acoes [data-a="qd-apagar"]')
        self.aviso("Quadro apagado")
        # as prontas de sempre, os fixos da CronologIA (1.76.0) e as Luzes acesas, posta acima: a Rede saiu
        FICAM = ["agora", "aseguir", "comodos", "depois", "energia", "folha", "luzes", "placar", "tarefasdia", "tempo"]
        self.assertEqual(sorted(l["id"] for l in S.ler_config()["quadro"]["listas"]), FICAM)
        # a janela fechou pelo botão: a entrada dela sai do histórico logo depois (o acertarHistorico); o Voltar vem depois disso
        self.pg.wait_for_function("!(history.state && history.state.painel)")
        self.pg.go_back()
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.click("#quadro-cheia .sw")
        self.pg.wait_for_selector('#quadro-cheia .sw[aria-checked="false"]')
        self.pg.go_back()
        self.pg.click('.mais-menu [data-a="tela-quadros"]')
        self.pg.wait_for_selector("#quadro-listas")
        self.assertEqual((self.pg.locator("#quadro-listas").count(), self.pg.locator("#qd-esq_baixo, #qd-meio_baixo").count()), (1, 0),
                         "fora do painel, as listas ficam (são as do Agora), sem os blocos")
        self.assertEqual(self.texto("#quadro > .rot h2"), "Nos Gráficos", "1.113.0: sem os blocos, um cartão só")
        self.assertEqual(self.pg.locator('.qd-lista[data-qd="placar"]').count(), 0,
                         "1.55.0: sem os blocos e sem a CronologIA ligada aqui, o Placar não aparece (o Agora não tem de onde ler)")
        self.assertEqual(sorted(l["id"] for l in S.ler_config()["quadro"]["listas"]), FICAM, "a lista fica guardada")
        self.assertEqual(self.erros, [])

    PAINEL_FALSO = """<!doctype html><body style="margin:0">
<button id="conv" onclick="parent.postMessage({painel: 'conversa'}, location.origin)">Conversa</button>
<button id="sair" onclick="parent.postMessage({painel: 'sair'}, location.origin)">Sair</button>
<button id="add" onclick="parent.postMessage({painel: 'adicionar', x: 1200, y: 10, w: 120, h: 44}, location.origin)">Adicionar</button>
<div id="folha" style="position: absolute; left: 900px; top: 70px; width: 500px; height: 780px">Folha</div>
<script>
window.__c = [];
addEventListener('message', (e) => {
  if (!e.data || !e.data.conversa) return;
  __c.push(e.data.conversa);
  const a = e.data.conversa.aberta;
  document.getElementById('folha').style.display = a ? 'none' : '';
  parent.postMessage(a ? {painel: 'lugar', x: 900, y: 70, w: 500, h: 780} : {painel: 'lugar', x: 0, y: 0, w: 0, h: 0}, location.origin);
});
parent.postMessage({painel: 'pronto'}, location.origin);
</script></body>"""

    def test_tela_cheia_com_os_botoes_no_painel(self):
        """1.4.0: com a CronologIA 1.97.0 ou mais nova (&conversa=1), os botões da Conversa e do Sair ficam no alto do painel
        dela, sem a faixa daqui: o painel com a tela toda, e a Conversa aberta no lugar da folha (o painel diz onde). Aqui se
        conta ao painel se ela está aberta; Ctrl+Espaço abre e recolhe. Mensagens de outra janela não valem."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.97.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir()
        self.pg.set_viewport_size({"width": 1440, "height": 900})
        self.pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=self.PAINEL_FALSO, content_type="text/html"))
        self.pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.recarregar()
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia.cab-painel.recolhida #painel", state="attached")
        self.assertEqual(self.pg.get_attribute("#painel", "src"), "/api/hassio_ingress/AbC123_-xyz/?painel=1&conversa=1")
        quadro = self.pg.frame_locator("#painel")
        fr = self.frame_do_painel()
        fr.wait_for_function("() => window.__c.length >= 1")
        self.assertEqual(fr.evaluate("window.__c.at(-1)"), {"aberta": False, "novidade": False, "novas": 0, "pedir": True, "recolher_ms": 180000, "adicionar": True,
                                                                "fixa": False, "youtube": False, "youtube_aberto": False},
                         "conta ao painel: recolhida; 1.51.0: a linha de pedido vale; 1.85.0: o Recolher (3 minutos de início), para as Anotações; "
                         "1.120.0: o YouTube (desligado de início)")
        caixa = lambda sel: self.pg.locator(sel).bounding_box()
        self.assertEqual(self.pg.locator(".trilho").count(), 0, "sem a faixa")
        self.assertEqual(caixa("#painel")["width"], 1440, "o painel com a tela toda")
        self.assertFalse(self.pg.locator("#app").is_visible())
        # o botão do painel abre a Conversa no lugar da folha
        quadro.locator("#conv").click()
        self.pg.wait_for_selector("body.cab-painel:not(.recolhida):not(.espera-lugar) #ch-txt")
        app, pe = caixa("#app"), caixa(".ch-pe")
        for k, v in (("x", 900), ("y", 70), ("width", 500), ("height", 780)):
            self.assertAlmostEqual(app[k], v, delta=1, msg=f"no lugar da folha ({k})")
        self.assertTrue(pe["x"] >= 900 and pe["y"] + pe["height"] <= 70 + 780 + 1, "a caixa de escrever dentro do quadro")
        self.assertEqual(fr.evaluate("window.__c.at(-1).aberta"), True)
        # 1.114.0: o Fixar conta ao painel (fixa), para as Anotações abrirem embaixo dela, sem fechá-la (a CronologIA 1.184.0)
        self.pg.click('[data-a="conversa-fixar"]')
        fr.wait_for_function("() => window.__c.at(-1).fixa === true")
        self.pg.click('[data-a="conversa-fixar"]')
        fr.wait_for_function("() => window.__c.at(-1).fixa === false")
        self.assertEqual(self.pg.locator('.cab-bts [data-a="cheia"]').count(), 0, "o Sair fica no painel")
        self.assertEqual(self.pg.locator('.cab-bts [data-a="mais"]').count(), 0, "1.63.6: na Tela cheia, sem o Mais")
        self.pg.fill("#ch-txt", "Quanto gastei?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(".ch-msg.ia .ch-bolha p")
        self.assertAlmostEqual(caixa("#app")["y"], 70, delta=1, msg="a conversa rola dentro do quadro, que não sai do lugar")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-tela-cheia-no-lugar-da-folha.png"))
        # 1.158.0: numa folha estreita (a tela de 1.120 px), o título fica embaixo dos botões; o primeiro cobria o fim dele
        lw = self.pg.evaluate("() => { const v = document.body.style.getPropertyValue('--lw'); document.body.style.setProperty('--lw', '380px'); return v; }")
        self.assertGreaterEqual(self.pg.locator(".cab-bts button").count(), 4)
        self.assertEqual(self.pg.evaluate(NO_TITULO), [])
        self.pg.evaluate("(v) => document.body.style.setProperty('--lw', v)", lw)
        # Ctrl+Espaço: recolhe e abre de novo
        self.pg.keyboard.press("Control+Space")
        self.pg.wait_for_selector("body.cab-painel.recolhida", state="attached")
        fr.wait_for_function("() => window.__c.at(-1).aberta === false")
        # 1.51.0: a linha de pedido rápido do painel: o pedido vai para a Conversa sem abrir, e a resposta volta ao painel
        fr.evaluate("window.__p = []; addEventListener('message', (e) => { if (e.data && e.data.pedido) __p.push(e.data.pedido); }); parent.postMessage({painel: 'pedir', texto: 'E a farmácia?'}, location.origin);")
        fr.wait_for_function("() => window.__p.some((p) => !p.enviando)")
        p = fr.evaluate("window.__p")
        self.assertEqual((p[0]["enviando"], p[0]["texto"]), (True, "E a farmácia?"))
        self.assertTrue(p[-1]["resposta"].startswith("Você gastou *R$ 123,45*"), p[-1])
        self.assertEqual((p[-1]["confirmar"], self.pg.locator("body.recolhida").count()), (False, 1), "a Conversa continua recolhida")
        self.assertEqual(self.app.pedidos[-1][3]["texto"], "E a farmácia?", "foi para o app, como na Conversa")
        self.assertTrue(quadro.locator("#folha").is_visible(), "a folha volta")
        self.pg.keyboard.press("Control+Space")
        self.pg.wait_for_selector("body.cab-painel:not(.recolhida) #ch-txt")
        # só as mensagens do quadro valem
        self.pg.evaluate("postMessage({painel: 'sair'}, location.origin)")
        self.pg.wait_for_timeout(200)
        self.assertEqual(self.pg.locator("body.cheia").count(), 1, "de outra janela: nada")
        quadro.locator("#sair").click()
        self.pg.wait_for_function("() => !document.body.classList.contains('cheia') && !document.querySelector('#painel')")
        self.assertEqual(self.pg.evaluate("document.body.style.getPropertyValue('--lx')"), "", "saindo, o lugar some")

    def test_1_87_o_adicionar_na_tela_cheia(self):
        """1.87.0 (o dono: "o adicionar ficou lindo, deixa esse botão na tela cheia também"): o painel da CronologIA 1.152.0 tem o
        Adicionar no alto; o toque manda o lugar do botão, e o menu dos apps abre embaixo dele, por cima do painel. Outro toque
        fecha, o Esc também; saindo da Tela cheia, o menu some."""
        self.apps_do_adicionar()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.152.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir_adicionar(1440, 900)
        self.pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia.cab-painel #painel", state="attached")
        fr = self.frame_do_painel()
        fr.wait_for_function("() => window.__c.length >= 1 && window.__c.at(-1).adicionar === true")
        self.pg.frame_locator("#painel").locator("#add").click()
        self.pg.wait_for_selector("#nv-menu .nv-caixa")
        c = self.pg.locator("#nv-menu .nv-caixa").bounding_box()
        self.assertAlmostEqual(c["y"], 10 + 44 + 8, delta=1, msg="embaixo do botão do painel")
        self.assertAlmostEqual(c["x"] + c["width"], 1200 + 120, delta=2, msg="alinhado pela direita com ele")
        self.assertEqual([" ".join(t.split()) for t in self.pg.locator("#nv-menu .nv-app").all_inner_texts()][:2], ["InventarIA", "ResolvIA"])
        self.assertTrue(self.pg.evaluate("history.state && history.state.painel"), "o menu ocupa uma entrada (o Voltar fecha)")
        self.pg.hover('#nv-menu .nv-app[data-v="inventario"]')
        self.pg.wait_for_selector("#nv-sub-inventario:not([hidden])")
        self.pg.screenshot(path=self.prints("adicionar-tela-cheia.png"))
        # outro toque no botão fecha; o Esc também
        self.pg.frame_locator("#painel").locator("#add").click(force=True)
        self.pg.wait_for_selector("#nv-menu", state="detached")
        self.pg.frame_locator("#painel").locator("#add").click()
        self.pg.wait_for_selector("#nv-menu .nv-caixa")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-menu", state="detached")
        # 1.89.1 (o dono: "no conversa do modo full screen… mostra o + para adicionar de outros apps, o que não faz sentido"):
        # com a Conversa aberta por cima do painel, o Adicionar é só o do alto do painel
        self.frame_do_painel().evaluate("parent.postMessage({painel: 'conversa'}, location.origin)")
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.assertEqual(self.pg.locator('#app [data-a="adicionar"]').count(), 0, "sem o + na Conversa da Tela cheia")
        self.frame_do_painel().evaluate("parent.postMessage({painel: 'conversa'}, location.origin)")
        self.pg.wait_for_selector("body.cheia.recolhida", state="attached")
        # 1.135.0 (o dono: "no tela cheia quando clico em conversar ele aparece isso, deve sempre aparecer o chat"): a tela que
        # ficou no painel (o Mais, o Relatório) não volta no Conversar, recolhida ou aberta
        for aberta in (False, True):
            self.pg.evaluate(f"() => {{ const T = window.CORRERIA_TESTE; T.S.tela = 'mais'; T.S.aberta = {str(aberta).lower()}; T.render(); }}")
            self.frame_do_painel().evaluate("parent.postMessage({painel: 'conversa'}, location.origin)")
            self.pg.wait_for_function("() => window.CORRERIA_TESTE.S.tela === '' && !!document.querySelector('body.cheia:not(.recolhida) #ch-txt')")
        self.frame_do_painel().evaluate("parent.postMessage({painel: 'conversa'}, location.origin)")
        self.pg.wait_for_selector("body.cheia.recolhida", state="attached")
        # 1.136.0: o F3 abre a coluna da Conversa e, aberta, recolhe; noutra tela dela, mostra o chat
        self.pg.keyboard.press("F3")
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_selector("body.cheia.recolhida", state="attached")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = 'mais'; T.render(); }")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("() => window.CORRERIA_TESTE.S.tela === '' && !!document.querySelector('body.cheia:not(.recolhida) #ch-txt')")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_selector("body.cheia.recolhida", state="attached")
        # saindo da Tela cheia com o menu aberto (o Sair do painel, pela mensagem), ele some
        self.pg.frame_locator("#painel").locator("#add").click()
        self.pg.wait_for_selector("#nv-menu .nv-caixa")
        self.frame_do_painel().evaluate("parent.postMessage({painel: 'sair'}, location.origin)")
        self.pg.wait_for_selector("#nv-menu", state="detached")
        self.assertEqual(self.pg.locator("body.cheia").count(), 0)

    def test_conversar_com_a_ia(self):
        self.abrir_conversa()
        self.assertEqual(self.texto(".cab h1"), "Conversa")
        self.pg.wait_for_selector(".ch-sug .chip")  # as sugestões aparecem quando a conversa guardada chega
        self.assertEqual(self.pg.locator(".ch-sug .chip").all_inner_texts(), G6)
        self.assertEqual(self.pg.get_attribute("#ch-pri", "aria-label"), "Falar", "vazio: o botão é o microfone")
        # 1.16.2: a caixa vazia não rola nem corta o texto de exemplo (ele quebrava em duas linhas, com uma barra de rolagem)
        self.assertEqual(self.pg.get_attribute("#ch-txt", "placeholder"), "Sua pergunta")
        for larg in (390, 320):
            self.pg.set_viewport_size({"width": larg, "height": 800})
            cx = self.pg.evaluate("""() => { const t = document.querySelector('#ch-txt'), c = document.createElement('canvas').getContext('2d'), s = getComputedStyle(t);
                c.font = s.fontWeight + ' ' + s.fontSize + ' ' + s.fontFamily;
                return [t.scrollHeight <= t.clientHeight + 1, s.overflowY, c.measureText(t.placeholder).width, t.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight)]; }""")
            self.assertTrue(cx[0] and cx[1] == "hidden" and cx[2] <= cx[3], f"{larg} px: sem rolagem e o texto de exemplo inteiro ({cx})")
        self.pg.set_viewport_size({"width": 390, "height": 800})
        self.assertEqual(self.app.pedidos, [])
        self.pg.fill("#ch-txt", "Quanto gastei?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(".ch-msg.ia .ch-bolha p")
        self.assertEqual(self.texto(".ch-msg.eu .ch-bolha"), "Quanto gastei?")
        self.assertEqual(self.pg.inner_html(".ch-msg.ia .ch-bolha"), "<p>Você gastou <b>R$&nbsp;123,45</b>, Você.</p><ul><li>Mercado: R$&nbsp;100,00</li><li>Farmácia: R$&nbsp;23,45</li></ul>",  # 1.158.0: o espaço que não quebra
                         "negrito e lista do jeito do WhatsApp")
        self.assertEqual(self.texto(".ch-app"), "GerencIA")
        self.assertEqual(self.pg.input_value("#ch-txt"), "")
        self.assertEqual(self.app.pedidos[0][3]["canal"], "correria")
        self.assertEqual(self.meta.pedidos, [], "não passa pela Meta")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_sim_e_nao_para_tocar(self):
        """1.10.0: a mudança que espera o sim (a última mensagem, com confirmar) mostra o Sim e o Não, do mesmo tamanho e
        lado a lado; um toque manda a resposta; depois os botões somem. Uma mensagem de antes com confirmar não tem botões."""
        import json as _json
        espera = [{"papel": "eu", "texto": "lança 32,50 de feira", "em": "2026-11-18T10:00:00"},
                  {"papel": "ia", "texto": "Vou fazer isto:\n- Lançar R$ 32,50 de Feira hoje\n\nToque em *Sim* para confirmar.", "em": "2026-11-18T10:00:01",
                   "confirmar": True, "mudanca": "1a2b3c4d", "app": "GerencIA", "app_id": "_ia"}]
        feito = espera + [{"papel": "eu", "texto": "Sim", "em": "2026-11-18T10:00:05"},
                          {"papel": "ia", "texto": "Feito!\n- Lançado: Feira", "em": "2026-11-18T10:00:06", "app": "GerencIA", "app_id": "_ia"}]
        enviados = []

        def conversa(route):
            if route.request.method == "POST":
                enviados.append(_json.loads(route.request.post_data or "{}"))
                return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": feito, "conversa": "c1"}))
            return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": espera, "pessoa": "Ana", "ola": "", "conversa": "c1"}))
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.route("**/api/conversa", conversa)
        self.pg.goto(self.url)
        self.pg.wait_for_selector(".ch-sim .btn")
        self.assertEqual(self.pg.locator(".ch-sim .btn").all_inner_texts(), ["Não", "Sim"])
        caixas = self.pg.evaluate("[...document.querySelectorAll('.ch-sim .btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.top)]; })")
        self.assertEqual(caixas[0], caixas[1], "do mesmo tamanho, lado a lado")
        self.pg.click('.ch-sim [data-v="Sim"]')
        self.pg.wait_for_selector(".ch-msg.ia >> text=Feito!")
        self.assertEqual([{k: v for k, v in q.items() if k != "pedido"} for q in enviados], [{"texto": "Sim", "mudanca": "1a2b3c4d"}], "1.158.0: o Sim diz de qual mudança é")
        self.assertEqual(self.pg.locator(".ch-sim").count(), 0, "respondido: sem os botões")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_o_sim_fica_a_vista_no_meio_de_uma_ronda(self):
        """1.22.1 (o dono, numa ronda: "Cadê o sim?"): a mudança que espera o sim, com a faixa da ronda em cima da caixa:
        os botões Sim e Não ficam à vista, acima do pé."""
        import json as _json
        longa = [{"papel": "eu" if k % 2 == 0 else "ia", "texto": f"Mensagem {k} " + "bla " * 30, "em": "2026-11-18T10:00:00", **({"app": "InventarIA", "app_id": "_ia"} if k % 2 else {})} for k in range(8)]
        espera = longa + [{"papel": "eu", "texto": "adiciona desinfetante duração 15 dias", "em": "2026-11-18T10:00:00"},
                          {"papel": "ia", "texto": "Vou cadastrar o Desinfetante nos consumíveis (duração: 15 dias, categoria Limpeza, usado no Banheiro). Pode confirmar?\n\nVou fazer isto:\n- Cadastrar consumível Desinfetante no InventarIA.\n\nToque em *Sim* para confirmar.",
                           "em": "2026-11-18T10:00:01", "confirmar": True, "app": "InventarIA", "app_id": "_ia"}]
        ronda = {"ativa": {"id": "casa", "nome": "Ronda da casa", "onde": "Banheiro de visitas", "n": 9, "total": 12, "etapa": "Novo", "grupo": "Consumíveis", "app": "InventarIA"}, "feitos": []}
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)

        def conversa(route):
            if route.request.method == "POST":
                return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": espera, "conversa": "c1"}))
            return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": espera[:-2], "pessoa": "Ana", "ola": "", "conversa": "c1", "ronda": ronda}))
        self.pg.route("**/api/conversa", conversa)
        self.pg.goto(self.url)
        self.pg.wait_for_selector(".ch-ronda")
        self.pg.fill("#ch-txt", "adiciona desinfetante duração 15 dias")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(".ch-sim .btn")
        self.pg.wait_for_timeout(300)
        sim, pe, alto = self.pg.evaluate("[document.querySelector('.ch-sim').getBoundingClientRect().bottom, document.querySelector('.ch-pe').getBoundingClientRect().top, document.querySelector('.ch-sim').getBoundingClientRect().top]")
        self.pg.screenshot(path="/tmp/sim.png")
        self.assertLessEqual(sim, pe, "o Sim e o Não acima do pé")
        self.assertGreaterEqual(alto, 0)

    def test_editor_das_rondas(self):
        """1.30.0: Mais › Rondas: Editar em cada ronda, Nova ronda e o Modo avançado (com o que ele muda dito na tela); no editor,
        o nome, por cômodo, as etapas (subir, descer, tirar, a pergunta) e as etapas prontas para adicionar."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        etapa = lambda de, app, grupo, titulo, pergunta, le=True: {"id": de.split(".")[1], "de": de, "app": app, "grupo": grupo, "titulo": titulo, "pergunta": pergunta, "pedido": "", "le": le, "ligada": True}
        ed = {"avancado": False, "leituras": [], "max": {"etapas": 30, "pergunta": 160, "pedido": 600, "quando": 160}, "comodos": ["Sala", "Quarto", "Quarto de hóspedes"],
              "rondas": [{"id": "casa", "nome": "Ronda da casa", "onde": True, "minha": False, "mudada": False,
                          "etapas": [etapa("casa.feita", "ResolvIA", "Tarefas", "Concluir", "Alguma dessas tarefas já foi feita?"), etapa("casa.item_novo", "InventarIA", "Itens", "Novo", "Chegou algum item novo?")]}],
              "catalogo": [{"de": "casa.feita", "app": "resolvia", "nome_app": "ResolvIA", "grupo": "Tarefas", "titulo": "Concluir", "pergunta": "Alguma dessas tarefas já foi feita?", "le": True, "precisa": "resolvia_tarefas", "ronda": "Ronda da casa", "ligada": True},
                           {"de": "casa.item_novo", "app": "inventario", "nome_app": "InventarIA", "grupo": "Itens", "titulo": "Novo", "pergunta": "Chegou algum item novo?", "le": True, "precisa": "inventario_buscar_itens", "ronda": "Ronda da casa", "ligada": True},
                           {"de": "mes.contas", "app": "gerencia", "nome_app": "GerencIA", "grupo": "Finanças", "titulo": "Contas a pagar", "pergunta": "Alguma dessas contas já foi paga?", "le": True, "precisa": "gerencia_contas_a_pagar", "ronda": "Ronda do mês", "ligada": False}]}
        posts = []

        def editor(route):
            if route.request.method == "POST":
                c = route.request.post_data_json
                posts.append(c)
                if c["acao"] == "avancado":
                    ed["avancado"] = c["liga"]
                    ed["leituras"] = [{"id": "economia_lista", "app": "economia", "nome_app": "EconomIA", "titulo": "Lista de compras"}] if c["liga"] else []
            route.fulfill(status=200, content_type="application/json", body=_json.dumps(ed))
        self.pg.route("**/api/rondas/editor", editor)
        self.pg.route("**/api/rondas", lambda r: r.fulfill(status=200, content_type="application/json", body=_json.dumps(
            {"ativa": None, "feitos": [], "aviso": {"pessoas": []}, "rondas": [{"id": "casa", "nome": "Ronda da casa", "resumo": "Um cômodo de cada vez.", "onde": ["Sala"], "livre": False, "sem_onde": False, "opcoes": [],
                                                                              "etapas": [{"id": "feita", "titulo": "Concluir", "grupo": "Tarefas", "app": "ResolvIA"}]}]})))
        self.pg.goto(self.url)
        self.pg.locator("[data-a='mais']").first.click()
        self.pg.locator("[data-a='tela-rondas']").click()
        self.pg.wait_for_selector("#ronda-casa [data-a='rd-editar']")
        caixas = self.pg.evaluate("[...document.querySelectorAll('#ronda-casa .dados-acoes .btn')].map(b => { const r = b.getBoundingClientRect(); return [b.textContent.trim(), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        self.assertEqual([c[0] for c in caixas], ["Editar"], "1.137.1 (o dono: \"tirar o botão começar daqui\"): só o Editar")
        # 1.109.0 (o dono: "se eu estar em rondas, o botão novo ronda deve sumir e o adicionar deve abrir para criar nova ronda"):
        # a Nova ronda é o Adicionar do alto, em laranja (o PADROES.md, «Nova e Adicionar em laranja»), sem o botão do fim
        nova = self.pg.locator("#app .cab-bts [data-a='adicionar']")
        self.assertEqual((nova.get_attribute("data-aqui"), nova.get_attribute("aria-label")), ("rd-editar", "Adicionar: nova ronda"))
        self.em_laranja()
        self.assertEqual(self.pg.locator("#ronda-suas").count(), 0, "a Nova ronda do fim sumiu")
        self.assertEqual(self.pg.locator("[data-a='rd-avancado']").count(), 0, "1.36.0: o Modo avançado fica em Configurações › Opções")

        def avancado(ligado):  # Mais › Configurações › Opções › Rondas › Modo avançado, e de volta às Rondas
            self.pg.go_back()
            self.pg.locator("[data-a='opcoes']").click()
            self.pg.locator("[data-a='aba'][data-v='opcoes']").click()
            self.pg.wait_for_selector("#rondas [data-a='rd-avancado']")
            self.assertNotIn("Uma instrução mal escrita", self.pg.locator("#rondas .rd-av").inner_text(), "1.137.0: o aviso óbvio saiu")
            self.assertEqual(self.pg.locator("[data-a='rd-avancado']").get_attribute("aria-checked"), "false" if ligado else "true")
            self.pg.locator("[data-a='rd-avancado']").click()
            self.pg.wait_for_function(f"document.querySelector(\"[data-a='rd-avancado']\").getAttribute('aria-checked') === '{'true' if ligado else 'false'}'")
            self.pg.go_back()
            self.pg.locator("[data-a='tela-rondas']").click()
            self.pg.wait_for_selector("#ronda-casa")
        # editar a Ronda da casa
        self.pg.locator("#ronda-casa [data-a='rd-editar']").click()
        self.pg.wait_for_selector("#rd-etapas .rd-etapa")
        # 1.54.0 (o dono: "abrir em nova janela, ficou feio abrindo na mesma, mesma coisa para a ronda"): o editor numa janela
        self.assertEqual(self.pg.locator("#janela .jn-cab h2").inner_text().strip(), "Editar ronda")
        # 1.159.0: o cartão do Nome sem título que feche, e as Opções no fim (o tests/test_outro.py)
        self.assertEqual([t.strip() for t in self.pg.locator("#janela section.card h2").all_inner_texts()], ["Etapas (2)", "Opções"])
        self.assertEqual(self.pg.locator("#app #rd-etapas").count(), 0, "a tela das Rondas continua embaixo")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-editor-ronda.png"))
        self.assertEqual([t.strip() for t in self.pg.locator(".rd-cab b").all_inner_texts()], ["ResolvIA · Tarefas: Concluir", "InventarIA · Itens: Novo"])
        self.assertEqual(self.pg.locator("[data-rd-l]").count(), 0, "no modo simples não se escreve o que a IA lê")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#janela .btn')].filter(b => !b.querySelector('svg')).length"), 0, "todo botão com ícone")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#janela .campo label')].filter(l => !l.querySelector('svg')).length"), 0, "todo campo com ícone")
        self.pg.fill("#rd-nome", "Ronda da minha casa")
        self.assertEqual(self.pg.locator("[data-a='rd-desce'], [data-a='rd-sobe']").count(), 0, "1.68.0: arrastar, sem o Subir e o Descer")
        self.arrastar(".rd-etapa >> nth=0 >> .grip", ".rd-etapa >> nth=1", acima=False)
        self.pg.wait_for_function("document.querySelector('.rd-cab b').textContent.includes('InventarIA')")
        self.assertEqual([t.strip() for t in self.pg.locator(".rd-cab b").all_inner_texts()], ["InventarIA · Itens: Novo", "ResolvIA · Tarefas: Concluir"])
        self.assertEqual(self.pg.input_value("#rd-nome"), "Ronda da minha casa", "o que se escreveu fica")
        self.assertEqual(self.pg.locator("#rd-etapas textarea").count(), 0, "1.158.0: cada etapa é uma linha, que abre os campos no toque")
        self.pg.locator("[data-a='rd-etapa'][data-i='0']").click()
        self.pg.fill("[data-rd-p='0']", "Tem coisa nova aqui?")
        self.pg.locator("[data-a='rd-tira'][data-i='1']").click()
        self.pg.locator("[data-a='rd-abrir-add']").click()
        self.assertEqual([b.inner_text().split("\n")[0].strip() for b in self.pg.locator(".rd-pronta").all()],
                         ["Tarefas: Concluir", "Itens: Novo"], "1.59.3: a de um app desligado não aparece")
        self.assertEqual(self.pg.locator("#rd-livre").count(), 0)
        # 1.60.0 (o dono: "e opção de retrair ali no app"): cada app é um grupo que fecha pelo nome; o ícone ao lado do nome
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator(".rd-app-h b").all_inner_texts()], ["ResolvIA", "InventarIA"])
        self.assertTrue(self.pg.evaluate("[...document.querySelectorAll('.rd-app-h')].every(h => { const s = h.querySelector('.rd-app-ic').getBoundingClientRect(), t = h.querySelector('b').getBoundingClientRect(); return s.right <= t.left + 1 && Math.abs((s.top + s.bottom) / 2 - (t.top + t.bottom) / 2) < 6; })"), "o ícone e o nome lado a lado")
        self.pg.click('[data-a="rd-app-dobra"][data-v="ResolvIA"]')
        self.pg.wait_for_selector('.rd-app.fechado [data-v="ResolvIA"]')
        self.assertEqual([b.is_visible() for b in self.pg.locator(".rd-pronta").all()], [False, True])
        self.assertIn("ResolvIA", self.pg.evaluate("localStorage.getItem('correria-rd-apps')"))
        # 1.60.0 (o dono: "pesquisa rápida aqui também"), 1.61.0 (o campo sempre no alto): a busca filtra as etapas de todos
        # os apps, também dos fechados
        self.pg.click("#busca-catalogo")
        self.pg.keyboard.type("tarefas")
        self.pg.wait_for_function("document.querySelectorAll('.rd-pronta:not([hidden])').length === 1")
        self.assertEqual([b.is_visible() for b in self.pg.locator(".rd-pronta").all()], [True, False])
        self.pg.keyboard.type("zz")
        self.pg.wait_for_selector('[data-bq-vazio="catalogo"]:not([hidden])')
        self.pg.fill("#busca-catalogo", "concluir TAREFAS")  # 1.160.1: as palavras em qualquer ordem
        self.pg.wait_for_selector('[data-bq-vazio="catalogo"]', state="hidden")
        self.assertEqual([b.is_visible() for b in self.pg.locator(".rd-pronta").all()], [True, False])
        self.pg.click('[data-a="busca-limpar"][data-v="catalogo"]')
        self.pg.wait_for_function("document.getElementById('busca-catalogo').value === '' && document.querySelectorAll('.rd-pronta:not([hidden])').length === 2")
        self.assertTrue(self.pg.locator('.busca-x[data-v="catalogo"]').is_hidden(), "o X só com algo escrito")
        self.pg.click('[data-a="rd-app-dobra"][data-v="ResolvIA"]')
        self.pg.wait_for_selector('.rd-app:not(.fechado) [data-v="ResolvIA"]')
        self.assertEqual(len(set(self.pg.evaluate("[...document.querySelectorAll('.rd-pronta svg')].map(x => Math.round(x.getBoundingClientRect().left))"))), 1, "as etapas prontas alinhadas")
        # o campo de uma linha cresce com o texto: nada de rolagem dentro dele
        self.pg.fill("[data-rd-p='0']", "Tem alguma coisa nova neste cômodo que ainda não está no inventário da casa e que vale a pena cadastrar agora?")
        self.assertTrue(self.pg.evaluate("[...document.querySelectorAll('textarea.umalinha')].every(t => t.scrollHeight <= t.clientHeight + 1)"), "sem rolagem dentro do campo")
        self.assertGreater(self.pg.evaluate("document.querySelector(\"[data-rd-p='0']\").offsetHeight"), 60)
        self.assertEqual(self.pg.evaluate("document.querySelector('#rd-nome').offsetHeight"), 50, "uma linha tem a altura da família")
        self.pg.fill("[data-rd-p='0']", "Tem coisa nova aqui?")
        # 1.32.0: o Quando perguntar de cada etapa (só numa ronda por cômodo), com o que foi entendido embaixo do campo
        if self.pg.get_attribute('[data-a="rd-onde"]', "aria-checked") != "true":
            self.pg.click('[data-a="rd-onde"]')
        self.assertEqual(self.pg.locator("[data-rd-q]").count(), self.pg.locator("[data-rd-p]").count())
        self.assertEqual(self.pg.locator("label[for='rd-q-0']").inner_text().strip(), "Quando perguntar")
        self.assertFalse(self.pg.locator("[data-rd-diz='0']").is_visible(), "vazio: sempre, sem nada embaixo")
        for frase, diz in (("não perguntar no quarto", "Não pergunta em: Quarto."), ("só na sala e no quarto de hospedes", "Só pergunta em: Sala, Quarto de hóspedes."),
                           ("de vez em quando", "Nenhum cômodo reconhecido."), ("Não perguntar no Quarto de hóspedes", "Não pergunta em: Quarto de hóspedes.")):
            self.pg.fill("[data-rd-q='0']", frase)
            self.assertEqual(self.texto("[data-rd-diz='0']"), diz, frase)
        self.assertEqual(self.pg.evaluate("document.querySelector(\"[data-rd-q='0']\").offsetHeight"), 50)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.locator(".rd-pronta").first.click()
        self.assertEqual(self.pg.locator(".rd-etapa").count(), 2)
        # 1.61.3 (o dono: "deve deixar eu selecionar várias etapas para adicionar"): o Adicionar etapa fica aberto; a que
        # entrou fica com o ✓, e um toque nela tira
        self.assertEqual(self.pg.locator("#rd-catalogo").count(), 1, "o Adicionar etapa continua aberto")
        self.assertEqual(self.pg.locator(".rd-pronta").first.get_attribute("aria-pressed"), "true")
        self.pg.locator(".rd-pronta").first.click()
        self.assertEqual((self.pg.locator(".rd-etapa").count(), self.pg.locator(".rd-pronta").first.get_attribute("aria-pressed")), (1, "false"), "outro toque tira")
        self.pg.locator(".rd-pronta").first.click()
        self.assertEqual(self.pg.locator(".rd-etapa").count(), 2, "e põe de novo, sem abrir o Adicionar etapa de novo")
        # 1.60.0 (o dono: "opção de pesquisa rápida de uma etapa"): a busca das Etapas
        self.pg.click("#busca-etapas")
        self.pg.keyboard.type("concluir")
        self.pg.wait_for_function("document.querySelectorAll('.rd-etapa:not([hidden])').length === 1")
        self.pg.click('[data-a="busca-limpar"][data-v="etapas"]')
        self.pg.wait_for_function("document.querySelectorAll('.rd-etapa:not([hidden])').length === 2")
        # 1.60.0 (o dono: "se eu altero algo e clico em fechar ou voltar, deve perguntar"): mudou, o X pergunta; o toque fora
        # da pergunta continua editando
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.wait_for_selector("#sair .sair-caixa")
        # 1.63.4 (o dono, com o Descartar fora da caixa no computador: "Tudo bugado"): os dois botões dentro da caixa,
        # do mesmo tamanho, também no computador
        tam = self.pg.viewport_size
        self.pg.set_viewport_size({"width": 1280, "height": 800})
        self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('#sair .sair-caixa')")
        # a troca de tamanho desenha a tela de novo mais de uma vez (a barra lateral, a Tela cheia): mede a caixa e os dois
        # botões de uma vez, quando os três estão na tela (medidos um por um, um deles às vezes saía no meio de um desenho: None)
        cx, *bts = self.pg.wait_for_function("""() => { const c = document.querySelector('#sair .sair-caixa'), bs = [...document.querySelectorAll('#sair .btn')];
            const r = (e) => { const b = e.getBoundingClientRect(); return { x: b.x, width: b.width }; };
            const m = c && bs.length >= 2 ? [c, ...bs.slice(0, 2)].map(r) : null; return m && m.every((b) => b.width > 0) && m; }""").json_value()
        for b in bts:
            self.assertTrue(b["x"] >= cx["x"] and b["x"] + b["width"] <= cx["x"] + cx["width"], f"o botão dentro da caixa ({b}, {cx})")
        self.assertEqual(round(bts[0]["width"]), round(bts[1]["width"]))
        self.pg.set_viewport_size(tam)
        self.pg.wait_for_function("!document.body.classList.contains('lado') && !!document.querySelector('#sair .sair-caixa')")
        self.pg.locator("#sair").click(position={"x": 5, "y": 5})
        self.pg.wait_for_function("!document.getElementById('sair') && !!document.getElementById('rd-etapas')")
        self.assertTrue(self.pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "nada sai da tela")
        # 1.33.0: o Salvar solto no fim, fora de cartão (um cartão fecha); 1.59.0 (o dono: "tirar o botão cancelar"): sem o
        # Cancelar (o X e o Voltar fecham)
        self.assertEqual(self.pg.evaluate("[document.querySelector('#rd-acoes').tagName, !!document.querySelector('#rd-acoes').closest('.card'), document.querySelectorAll('#rd-acoes h2, #rd-acoes [data-dobra]').length]"), ["DIV", False, 0])
        self.assertEqual(self.pg.locator("#rd-acoes .btn").all_inner_texts(), ["Salvar"])
        self.assertEqual(self.pg.evaluate("Math.round(document.querySelector('#rd-acoes .btn').getBoundingClientRect().height)"), 50)
        self.pg.locator("[data-a='rd-salvar']").click()
        self.pg.wait_for_function("!document.getElementById('janela') && !!document.getElementById('ronda-casa')")  # a tela das Rondas fica embaixo da janela
        self.assertEqual(posts[-1], {"acao": "salvar", "ronda": {"id": "casa", "nome": "Ronda da minha casa", "resumo": "", "onde": True, "etapas": [
            {"id": "item_novo", "de": "casa.item_novo", "titulo": "Novo", "pergunta": "Tem coisa nova aqui?", "pedido": "", "quando": "Não perguntar no Quarto de hóspedes"},
            {"de": "casa.feita", "titulo": "Concluir", "pergunta": "Alguma dessas tarefas já foi feita?", "pedido": ""}]}})
        # o modo avançado (o modo simples é o de início): o que a IA lê e a etapa livre; uma ronda nova
        avancado(True)
        self.pg.locator("#app [data-aqui='rd-editar']").click()
        self.pg.wait_for_selector("#rd-catalogo")
        self.assertEqual(self.pg.locator("#janela .jn-cab h2").inner_text().strip(), "Nova ronda")
        # 1.98.1 (o dono: "os botões verdes de gravar, devem mostrar Adicionar, se de fato estou adicionando"): na nova, Adicionar
        self.assertEqual(self.pg.locator("[data-a='rd-salvar']").inner_text().strip(), "Adicionar")
        # 1.118.0 (o dono: "Esse adicionar e abrir outro é muito legal, faz para todos os apps"): e, ao lado, o Adicionar e abrir outro
        self.assertEqual(self.pg.locator("[data-a='rd-outro']").inner_text().strip(), "Adicionar e abrir outro")
        self.pg.locator("[data-a='rd-add-livre']").click()
        self.pg.wait_for_selector("[data-rd-l='0']")
        self.assertEqual(self.pg.locator(".rd-cab b").inner_text().strip(), "EconomIA · Lista de compras")
        self.pg.fill("#rd-nome", "Garagem")
        self.pg.fill("[data-rd-p='0']", "Falta alguma coisa?")
        self.pg.fill("[data-rd-l='0']", "Diga só os 3 primeiros.")
        self.pg.locator("[data-a='rd-onde']").click()
        self.pg.locator("[data-a='rd-salvar']").click()
        self.pg.wait_for_function("!document.getElementById('janela') && !!document.getElementById('ronda-casa')")  # a tela das Rondas fica embaixo da janela
        self.assertEqual(posts[-1], {"acao": "salvar", "ronda": {"id": "", "nome": "Garagem", "resumo": "", "onde": True, "etapas": [
            {"ferramenta": "economia_lista", "titulo": "Lista de compras", "pergunta": "Falta alguma coisa?", "pedido": "Diga só os 3 primeiros."}]}})
        # uma ronda mudada tem o Voltar ao original, com a confirmação no lugar
        ed["rondas"][0]["mudada"] = True
        avancado(False)
        self.pg.locator("#ronda-casa [data-a='rd-editar']").click()
        self.pg.wait_for_selector(".rd-fim .btn")
        # 1.60.0: sem mudança, o Voltar fecha direto; com mudança, pergunta, e o Salvar da pergunta salva
        self.pg.go_back()
        self.pg.wait_for_function("!document.getElementById('janela') && !!document.getElementById('ronda-casa')")
        self.pg.locator("#ronda-casa [data-a='rd-editar']").click()
        self.pg.wait_for_selector("#rd-objetivo")
        self.pg.fill("#rd-objetivo", "Um cômodo de cada vez, com calma.")
        self.pg.go_back()
        self.pg.wait_for_selector("#sair .sair-caixa")
        n = len(posts)
        self.pg.click('[data-a="sair-salvar"]')
        self.pg.wait_for_function("!document.getElementById('janela') && !!document.getElementById('ronda-casa')")
        self.assertEqual((len(posts), posts[-1]["ronda"]["resumo"]), (n + 1, "Um cômodo de cada vez, com calma."))
        self.pg.locator("#ronda-casa [data-a='rd-editar']").click()
        self.pg.wait_for_selector(".rd-fim .btn")
        self.assertEqual(self.pg.locator(".rd-fim .btn").inner_text().strip(), "Voltar ao original")
        self.pg.locator(".rd-fim .btn").click()
        self.assertEqual(self.pg.locator("#rd-acoes .dados-conf p").inner_text().strip(), "Voltar esta ronda ao que era?")
        self.pg.locator("[data-a='rd-apagar']").click()
        self.pg.wait_for_function("!document.getElementById('janela') && !!document.getElementById('ronda-casa')")  # a tela das Rondas fica embaixo da janela
        self.assertEqual(posts[-1], {"acao": "restaurar", "id": "casa"})

    def test_1_60_busca_rapida(self):
        """1.60.0 (o dono: "botões de busca rápida"), 1.61.0 (o dono: "deixar o buscar igual os outros apps, direto num campo em
        cima"): o campo no alto das Rondas, das Configurações (todas as abas), da Memória da IA, das Conversas (também dentro das
        mensagens) e da escolha da ronda filtra enquanto se escreve, sem acento nem maiúscula; o X limpa e a lista volta."""
        import json as _json
        self.publicar_app()
        S.lembrar("Creme é sempre Higiene")
        S.lembrar("O mercado da casa é o da esquina")
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        r = lambda i, nome, resumo: {"id": i, "nome": nome, "resumo": resumo, "onde": [], "livre": False, "sem_onde": True, "opcoes": [], "etapas": [{"id": "x", "titulo": "Luzes", "grupo": "Casa", "app": "Casa"}]}
        casa = dict(r("casa", "Ronda da casa", "Um cômodo de cada vez."), onde=["Sala", "Cozinha", "Quarto"], sem_onde=False)
        self.pg.route("**/api/rondas", lambda x: x.fulfill(status=200, content_type="application/json", body=_json.dumps(
            {"ativa": None, "feitos": [], "aviso": {"pessoas": []}, "rondas": [casa, r("noite", "Ronda da noite", "Antes de dormir."), r("mes", "Ronda do mês", "As contas e os gastos.")]})))
        self.pg.goto(self.url)
        self.pg.locator("[data-a='mais']").first.click()
        self.pg.locator("[data-a='tela-rondas']").click()
        self.pg.wait_for_selector("#ronda-mes")
        campo = self.pg.locator("#busca-rondas")
        self.assertEqual((campo.get_attribute("placeholder"), campo.get_attribute("aria-label"), campo.evaluate("i => i.offsetHeight")), ("Procurar", "Procurar ronda", 50), "1.80.0: só Procurar dentro, o nome diz o quê")
        self.assertLess(campo.evaluate("i => i.getBoundingClientRect().top"), self.pg.locator("#ronda-casa").evaluate("c => c.getBoundingClientRect().top"), "o campo no alto da lista")
        self.assertTrue(self.pg.locator('.busca-x[data-v="rondas"]').is_hidden(), "sem nada escrito, sem o X")
        campo.click()
        self.pg.keyboard.type("MES")
        self.pg.wait_for_function("document.querySelectorAll('.ronda-card:not([hidden])').length === 1")
        self.assertTrue(self.pg.locator("#ronda-mes").is_visible())
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "busca-rondas", "o teclado fica aberto")
        self.pg.click('[data-a="busca-limpar"][data-v="rondas"]')
        self.pg.wait_for_function("document.querySelectorAll('.ronda-card:not([hidden])').length === 3")
        self.assertEqual(campo.input_value(), "")
        self.pg.go_back()
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.wait_for_selector(".abas")
        self.pg.click("#busca-config")
        self.pg.keyboard.type("t")
        self.pg.wait_for_function("!document.querySelector('.abas')")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "busca-config", "o cursor fica no campo quando a tela troca para todas as abas")
        self.pg.keyboard.type("ema")
        self.pg.wait_for_function("[...document.querySelectorAll('#app > .cfg-grade > section.card')].filter(c => !c.hidden).length >= 1")
        self.assertEqual(self.pg.locator("#busca-config").input_value(), "tema")
        self.assertIn("Tema", [t.strip() for t in self.pg.locator("#app > .cfg-grade > section.card:not([hidden]) > .rot h2").all_inner_texts()])
        self.assertNotIn("Memória da IA", [t.strip() for t in self.pg.locator("#app > .cfg-grade > section.card:not([hidden]) > .rot h2").all_inner_texts()])
        self.pg.fill("#busca-config", "xyzw")
        self.pg.wait_for_selector('[data-bq-vazio="config"]:not([hidden])')
        self.pg.click('[data-a="busca-limpar"][data-v="config"]')
        self.pg.wait_for_selector(".abas")
        # a Memória da IA: o campo filtra as frases
        self.pg.click('.abas [data-v="apps"]')
        self.pg.wait_for_selector("#memoria-ia .lembrancas li")
        self.pg.click("#busca-mem")
        self.pg.keyboard.type("mercado")
        self.pg.wait_for_function("document.querySelectorAll('#memoria-ia .lembrancas li:not([hidden])').length === 1")
        self.assertIn("esquina", self.texto("#memoria-ia .lembrancas li:not([hidden])"))
        self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), 390)
        # 1.61.0 (o dono: "opção de busca aqui também"): a escolha da ronda procura pelo nome da ronda e do cômodo
        self.pg.goto(self.url)
        self.pg.locator("[data-a='rondas']").first.click()
        self.pg.wait_for_selector("#busca-escolha")
        self.pg.click("#busca-escolha")
        self.pg.keyboard.type("cozinha")
        self.pg.wait_for_function("[...document.querySelectorAll('[data-a=ronda-ir]')].filter(b => b.offsetParent).length === 1")
        self.assertEqual(self.pg.locator("[data-a=ronda-ir]:visible").inner_text().strip(), "Cozinha")
        self.assertEqual(self.texto("#esc-noite .ch-ronda-obj"), "Antes de dormir.", "1.61.4: o objetivo de cada ronda também na escolha")
        self.pg.fill("#busca-escolha", "noite")
        self.pg.wait_for_function("[...document.querySelectorAll('.ch-ronda-op')].filter(c => !c.hidden).map(c => c.id).join() === 'esc-noite'")
        self.assertEqual(self.erros, [])

    def test_1_61_buscar_nas_conversas(self):
        """1.61.0 (o dono: "opção de buscar aqui também para encontrar algum chat que foi discutido sobre algum tema"): o campo
        no alto das Conversas procura no nome e dentro das mensagens, e mostra o trecho achado."""
        self.publicar_app()
        S._mudar_tela("_", lambda t: t.update({"atual": None, "lista": [
            {"id": "c1", "titulo": "Quanto gastei no mercado?", "criada": "2026-11-28T10:00:00-03:00", "atualizada": "2026-11-28T10:00:00-03:00",
             "mensagens": [{"papel": "eu", "texto": "Quanto gastei no mercado?"}, {"papel": "ia", "texto": "Foram R$ 812,40 neste mês."}]},
            {"id": "c2", "titulo": "Tarefas da semana", "criada": "2026-11-28T09:00:00-03:00", "atualizada": "2026-11-28T09:00:00-03:00",
             "mensagens": [{"papel": "eu", "texto": "Tarefas da semana"}, {"papel": "ia", "texto": "Trocar o filtro da geladeira e lavar o carro."}]}]}))
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.goto(self.url)
        self.pg.locator("[data-a='conversas']").first.click()
        self.pg.wait_for_selector(".conv-lista .conv")
        self.assertEqual(self.pg.locator(".conv-lista .conv").count(), 2)
        self.pg.click("#busca-conv")
        self.pg.keyboard.type("GELADEIRA")
        self.pg.wait_for_selector(".conv-trecho")
        self.assertEqual(self.pg.locator(".conv-lista .conv").count(), 1)
        self.assertIn("filtro da geladeira", self.texto(".conv-trecho"))
        self.assertIn("Tarefas da semana", self.texto(".conv-lista .conv b"))
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "busca-conv", "o teclado fica aberto")
        self.assertEqual(self.pg.locator(".conv-todas").count(), 0, "procurando, sem o Apagar todas")
        self.pg.fill("#busca-conv", "nada disso")
        self.pg.wait_for_selector("#conv-corpo >> text=Nada com esse nome. Tente outra palavra.")
        self.pg.click('[data-a="busca-limpar"][data-v="conv"]')
        self.pg.wait_for_function("document.querySelectorAll('.conv-lista .conv').length === 2")
        self.assertEqual(self.erros, [])

    def test_1_63_teclado_no_computador(self):
        """1.63.0 (o dono: "fui tentando usar tab, mas o tab foca em expandir/retrair, quando nunca deveria… muda da tela
        atrás, focando nas opções da barra lateral"): no computador, com uma janela aberta, o Tab fica nela; os títulos que
        fecham e abrem ficam fora do Tab."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 1280, "height": 900})
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        est = {"backups": [{"nome": "correria-2026-11-20-101500.zip", "em": "2026-11-20T10:15:00", "tamanho": 20480, "motivo": ""},
                           {"nome": "correria-2026-11-19-101500.zip", "em": "2026-11-19T10:15:00", "tamanho": 20480, "motivo": ""}], "versoes": []}
        self.pg.route("**/api/dados", lambda r: r.fulfill(status=200, content_type="application/json", body=_json.dumps(est)))
        self.pg.goto(self.url)
        self.pg.evaluate("localStorage.setItem('correria-aba', 'dados')")
        self.recarregar()
        self.pg.locator("#lado [data-v='mais']").click()
        self.pg.locator("[data-a='opcoes']").click()
        self.pg.wait_for_selector("#zerar")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('.rot[data-dobra]')].filter(r => r.tabIndex >= 0).length"), 0, "os títulos fora do Tab")
        self.pg.locator("[data-a='janela'][data-v='backups']").click()
        self.pg.wait_for_selector("#janela ul.zips li")
        dentro = []
        for _ in range(8):
            self.pg.keyboard.press("Tab")
            dentro.append(self.pg.evaluate("!!(document.activeElement && document.activeElement.closest('#janela'))"))
        self.assertEqual(dentro, [True] * 8, "o Tab não sai da janela")
        self.pg.keyboard.press("Shift+Tab")
        self.assertTrue(self.pg.evaluate("!!document.activeElement.closest('#janela')"))

    def test_1_115_configuracoes_em_duas_colunas(self):
        """1.115.0 (o dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na config."): no computador, os
        cartões de cada aba das Configurações em duas colunas; 1.115.1 (o dono: "deixar os cards sempre alinhados igual fizemos
        no ronda… eles sempre 'encerram' junto"): em linhas de dois, como as Rondas, os dois de cada linha com o mesmo alto e o
        mesmo fim; no celular, um embaixo do outro."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 1280, "height": 900})
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        est = {"backups": [], "versoes": []}
        self.pg.route("**/api/dados", lambda r: r.fulfill(status=200, content_type="application/json", body=_json.dumps(est)))
        self.pg.goto(self.url)
        self.pg.evaluate("localStorage.setItem('correria-aba', 'dados')")
        self.recarregar()
        self.pg.locator("#lado [data-v='mais']").click()
        self.pg.locator("[data-a='opcoes']").click()
        self.pg.wait_for_selector("#zerar")
        # as colunas, se toda linha tem no máximo dois, se os dois de cada linha (abertos) terminam juntos e se há uma linha de dois
        mede = """() => { const g = document.querySelector('#app .cfg-grade'), cs = [...g.children].filter(c => !c.hidden && c.getClientRects().length)
            .map(c => ({r: c.getBoundingClientRect(), f: c.classList.contains('fechada')}));
          const xs = new Set(cs.map(c => Math.round(c.r.left))).size, ls = {};
          cs.forEach(c => (ls[Math.round(c.r.top)] = ls[Math.round(c.r.top)] || []).push(c));
          const pares = Object.values(ls).filter(l => l.length === 2);
          return [xs, Object.values(ls).every(l => l.length <= 2), pares.filter(l => !l[0].f && !l[1].f).every(l => Math.abs(l[0].r.bottom - l[1].r.bottom) <= 1), pares.length > 0]; }"""
        # nenhum botão sai do cartão dele (o cartão tem meia largura)
        fora = """() => { const f = []; for (const p of document.querySelectorAll('#app .cfg-grade > section.card')) { const r = p.getBoundingClientRect(); if (!r.width) continue;
          for (const b of p.querySelectorAll('.btn, button.pri, button.sec')) { const q = b.getBoundingClientRect(); if (q.width && (q.left < r.left - 1 || q.right > r.right + 1)) f.push((b.textContent || '').trim()); } } return f; }"""
        self.pg.wait_for_timeout(500)
        self.assertEqual(self.pg.evaluate(mede), [2, True, True, True], "Dados: em linhas de dois, cada par terminando junto")
        self.assertEqual(self.pg.evaluate(fora), [], "Dados: os botões dentro dos cartões")
        for aba in ("apps", "whatsapp", "mcp", "aparencia", "opcoes"):
            self.pg.click(f'[data-a="aba"][data-v="{aba}"]')
            self.pg.wait_for_timeout(500)
            self.assertEqual(self.pg.evaluate(fora), [], f"{aba}: os botões dentro dos cartões")
            if aba in ("apps", "opcoes"):
                self.assertEqual(self.pg.evaluate(mede)[1:3], [True, True], f"{aba}: cada par terminando junto")
            if os.environ.get("CORRERIA_SHOTS"):
                self.pg.screenshot(path=os.path.join(os.environ["CORRERIA_SHOTS"], f"cfg-{aba}.png"), full_page=True)
        self.pg.click('[data-a="aba"][data-v="dados"]')
        self.pg.wait_for_timeout(500)
        if os.environ.get("CORRERIA_SHOTS"):
            self.pg.screenshot(path=os.path.join(os.environ["CORRERIA_SHOTS"], "cfg-dados.png"), full_page=True)
        # a busca deixa um cartão só: ele usa a largura toda
        self.pg.fill("#busca-config", "tema")
        self.pg.wait_for_function("document.querySelector('#app .cfg-grade.mos-um')")
        larg = self.pg.evaluate("[document.querySelector('#app .cfg-grade > section.card:not([hidden])').getBoundingClientRect().width, document.querySelector('#app .cfg-grade').getBoundingClientRect().width]")
        self.assertAlmostEqual(larg[0], larg[1], delta=1, msg="um cartão só, na largura toda")
        self.pg.click('[data-a="busca-limpar"][data-v="config"]')
        # no celular, uma coluna
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.pg.wait_for_timeout(500)
        self.assertEqual(self.pg.evaluate(mede)[0], 1, "no celular, uma coluna")

    def test_1_63_5_setas_sobem_e_descem_a_linha(self):
        """1.63.5 (o dono: "No teclado tecla para cima e para baixo deveria de fato subir e descer a linha, vale para todos os
        apps"): o teclas.js (igual em todos): numa grade de escolhas, para baixo vai à opção da linha de baixo, na mesma
        coluna; para cima, à de cima; sem linha ali, o campo seguinte (ou o de antes), sem dar a volta."""
        pg = self.nav.new_page(viewport={"width": 1280, "height": 900})
        pg.set_default_timeout(8000)
        self.addCleanup(pg.close)
        pg.set_content("""<style>.g{display:grid;grid-template-columns:repeat(3,120px);gap:8px} button{height:40px}</style>
          <div class="jan"><input id="antes"><div class="g" role="group">""" + "".join(f'<button id="b{i}">{i}</button>' for i in range(1, 8))
                       + """</div><input id="depois"></div>""")
        pg.add_script_tag(path=os.path.join(os.path.dirname(__file__), "..", "correria", "app", "www", "teclas.js"))
        # o void: o tecladoComputador devolve a função que desliga (1.107.11), e o evaluate do Playwright chama a função que
        # um texto devolve; sem ele, as teclas eram desligadas logo depois de ligar
        pg.evaluate("void tecladoComputador({raiz: () => document, janelas: '.jan', grupos: '.g'})")
        foco = lambda: pg.evaluate("document.activeElement.id")
        pg.focus("#b2")
        passos = []
        for tecla in ("ArrowDown", "ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "ArrowUp", "ArrowUp"):
            pg.keyboard.press(tecla)
            passos.append(foco())
        # a grade: 1 2 3 / 4 5 6 / 7; na linha de baixo só há o 7, então o 5 desce para ele, e o 7 sobe para o 4
        self.assertEqual(passos, ["b5", "b7", "b4", "b5", "b4", "b1", "antes"], "para baixo e para cima, a opção mais perto na linha; no alto, o campo de antes")
        pg.focus("#b7")
        pg.keyboard.press("ArrowDown")
        self.assertEqual(foco(), "depois", "na última linha, para baixo vai ao campo seguinte")
        pg.keyboard.press("ArrowDown")
        self.assertEqual(foco(), "depois", "num campo de texto, as setas são do texto")

    def test_1_63_6_f2_adiciona_e_f4_salva(self):
        """1.63.6 (o dono: "se eu apertar f2 ele abrir o adicionar, f4 ele clica no salvar"): o teclas.js (igual em todos): o F2
        toca no Adicionar sem janela aberta; o F4 no botão verde da janela de cima (com o que foi escrito no campo), ou, sem
        janela, no do cartão onde está o foco; passando o mouse, o botão diz a tecla."""
        pg = self.nav.new_page(viewport={"width": 1280, "height": 900})
        pg.set_default_timeout(8000)
        self.addCleanup(pg.close)
        pg.set_content("""<style>.pri{background:#1a7f37;color:#fff} .out{background:#fff}</style>
          <button id="mais" class="add" onclick="window.feito.push('mais')">+</button>
          <section class="card"><input id="frase"><button class="btn out" onclick="window.feito.push('cancelar')">Cancelar</button>
            <button class="btn pri" onclick="window.feito.push('memoria')">Adicionar na memória</button></section>
          <div class="jan" hidden><input id="nome" onchange="window.mudou = this.value"><button class="btn out" onclick="window.feito.push('fechar')">Fechar</button>
            <button class="btn pri" onclick="window.feito.push('salvar:' + window.mudou)">Salvar</button></div>""")
        pg.evaluate("window.feito = []")
        pg.add_script_tag(path=os.path.join(os.path.dirname(__file__), "..", "correria", "app", "www", "teclas.js"))
        pg.evaluate("void tecladoComputador({raiz: () => document, janelas: '.jan:not([hidden])', adicionar: '#mais'})")
        feito = lambda: pg.evaluate("window.feito")
        pg.keyboard.press("F2")
        self.assertEqual(feito(), ["mais"], "o F2 toca no Adicionar")
        pg.focus("#frase")
        pg.keyboard.press("F4")
        pg.wait_for_function("window.feito.length === 2")
        self.assertEqual(feito()[-1], "memoria", "sem janela, o botão verde do cartão do foco")
        pg.evaluate("document.querySelector('.jan').hidden = false")
        pg.focus("#nome")
        pg.keyboard.type("Ana")
        pg.keyboard.press("F2")
        pg.keyboard.press("F4")
        pg.wait_for_function("window.feito.length === 3")
        self.assertEqual(feito(), ["mais", "memoria", "salvar:Ana"], "com a janela, o F2 não abre nada e o F4 salva com o que foi escrito")
        pg.hover(".jan .pri")
        self.assertEqual(pg.get_attribute(".jan .pri", "title"), "Salvar (F4)")
        pg.evaluate("document.querySelector('.jan').hidden = true")
        pg.hover("#mais")
        self.assertEqual(pg.get_attribute("#mais", "title"), "+ (F2)")

    def test_dados_exportar_backup_importar_e_zerar(self):
        """1.29.0: Configurações › Dados na ordem da família; restaurar, importar e começar do zero pedem a confirmação no lugar."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        est = {"backups": [{"nome": "correria-2026-11-20-101500.zip", "em": "2026-11-20T10:15:00", "tamanho": 20480, "motivo": ""}],
               "versoes": [{"nome": "correria-2026-11-21-090000-importar.zip", "em": "2026-11-21T09:00:00", "tamanho": 2097152, "motivo": "antes de importar"}]}
        posts = []

        def dados(route):
            if route.request.method == "POST":
                posts.append([route.request.url.split("/api/")[1], route.request.post_data_json])
            route.fulfill(status=200, content_type="application/json", body=_json.dumps(est))
        self.pg.route("**/api/dados", dados)
        self.pg.route("**/api/dados/*", dados)
        self.pg.goto(self.url)
        self.pg.evaluate("localStorage.setItem('correria-aba', 'dados')")
        self.recarregar()
        self.pg.locator("[data-a='mais']").first.click()
        self.pg.locator("[data-a='opcoes']").click()
        self.pg.wait_for_selector("#zerar")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#app section.card')].map(s => s.id)"), ["exportar", "backup", "importar", "versoes", "onde", "zerar"])
        self.assertEqual([t.strip() for t in self.pg.locator("#app section.card h2").all_inner_texts()],
                         ["Exportar", "Backup na pasta share", "Importar", "Versões anteriores", "Onde ficam os dados", "Começar do zero"])
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#app section.card .btn')].filter(b => !b.querySelector('svg')).length"), 0, "todo botão com ícone")
        # 1.54.0 (PADROES.md): os nomes da família e a cor só no botão principal; o Apagar tudo em vermelho
        botoes = self.pg.evaluate("[...document.querySelectorAll('#app section.card .btn')].map(b => [b.textContent.trim(), b.className.replace('btn ', '')])")
        self.assertEqual(botoes, [["Baixar ZIP", "out"], ["Criar backup", "pri"], ["Ver backups", "out"], ["Escolher arquivo", "out"], ["Ver versões", "out"], ["Apagar tudo", "perigo"]])
        cor = self.pg.evaluate("getComputedStyle(document.querySelector('#importar .btn')).color === getComputedStyle(document.body).color")
        self.assertTrue(cor, "o contorno sem a cor do app")
        baixar = self.pg.locator("#exportar a.btn")
        self.assertEqual((baixar.get_attribute("href"), baixar.get_attribute("download") is not None), ("api/dados/exportar", True))
        self.assertEqual(self.pg.locator("#app ul.zips").count(), 0, "os backups numa janela")
        self.pg.locator("[data-a='dados-backup']").click()
        self.pg.wait_for_function("document.querySelector('#toast').textContent === 'Backup criado'")
        # Ver backups: a janela, com a data às hora, o tamanho e o arquivo; o Voltar fecha
        self.pg.locator("[data-a='janela'][data-v='backups']").click()
        self.pg.wait_for_selector("#janela .janela ul.zips li")
        self.assertEqual(self.pg.locator("#janela .jn-cab h2").inner_text().strip(), "Backups")
        li = self.pg.locator("#janela ul.zips li").inner_text()
        self.assertIn("20/11/2026 às 10:15", li)
        self.assertIn("20 KB · correria-2026-11-20-101500.zip", li)
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-backups.png"))
        self.pg.go_back()
        self.pg.wait_for_function("!document.getElementById('janela')")
        # restaurar: Cancelar e Restaurar lado a lado, do mesmo tamanho
        self.pg.locator("[data-a='janela'][data-v='backups']").click()
        self.pg.locator("#janela [data-a='dados-pedir']").click()
        caixas = self.pg.evaluate("[...document.querySelectorAll('#janela .dados-conf .btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        self.assertEqual((len(caixas), caixas[0]), (2, caixas[1]))
        self.pg.locator("[data-a='dados-cancelar']").click()
        self.assertEqual(self.pg.locator(".dados-conf").count(), 0)
        self.pg.locator("#janela [data-a='janela-fechar']").click()
        self.pg.wait_for_function("!document.getElementById('janela')")
        self.pg.locator("[data-a='janela'][data-v='versoes']").click()
        self.pg.wait_for_selector("#janela ul.zips li")
        self.assertIn("2,0 MB · antes de importar", self.pg.locator("#janela ul.zips li").inner_text())
        self.pg.locator("#janela [data-a='dados-pedir']").click()
        self.pg.locator("[data-a='dados-restaurar']").click()
        self.pg.wait_for_function("document.querySelector('#toast').textContent === 'Restaurado'")
        self.pg.wait_for_function("!document.getElementById('janela')")
        # importar: escolher o arquivo, confirmar
        self.pg.set_input_files("#dados-arquivo", {"name": "meu-backup.zip", "mimeType": "application/zip", "buffer": b"PK-inventado"})
        self.pg.wait_for_selector("#importar .dados-conf")
        self.assertIn("Trocar tudo pelo arquivo meu-backup.zip?", self.pg.locator("#importar .dados-conf p").inner_text())
        self.pg.locator("[data-a='dados-importar']").click()
        self.pg.wait_for_function("document.querySelector('#toast').textContent === 'Importado'")
        # começar do zero
        self.pg.locator("#zerar [data-a='dados-pedir']").click()
        self.assertEqual(self.pg.locator("#zerar .dados-conf p").inner_text().strip(), "Apagar tudo, menos as configurações?")
        self.assertEqual(self.pg.locator("#zerar .dados-conf .btn.perigo").inner_text().strip(), "Apagar tudo", "o Apagar da confirmação em vermelho")
        self.pg.locator("[data-a='dados-zerar']").click()
        self.pg.wait_for_function("document.querySelector('#toast').textContent === 'Começou do zero'")
        self.assertEqual([p[0] for p in posts], ["dados/backup", "dados/restaurar", "dados/importar", "dados/zerar"])
        self.assertEqual(posts[1][1], {"origem": "versao", "nome": "correria-2026-11-21-090000-importar.zip"})
        self.assertTrue(posts[2][1]["zip"].startswith("data:application/zip;base64,"))
        self.assertEqual(posts[3][1], {"confirmar": True})
        self.assertTrue(self.pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "nada sai da tela")

    def test_lembrancas_desfazer_e_o_passo(self):
        """1.27.0: Mais › Lembranças (escrever, a lista, apagar); o Desfazer embaixo do Feito; o passo de agora ao lado dos pontos."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        agora = self.pg.evaluate("new Date().toISOString()")
        msgs = [{"papel": "eu", "texto": "Sim", "em": agora}, {"papel": "ia", "texto": "Feito!\n- Lançado: Feira", "em": agora, "app": "GerencIA", "desfazer": True}]
        pedidos, presas = [], []

        def conversa(route):
            if route.request.method == "POST":
                pedidos.append(route.request.post_data_json)
                return presas.append(route)  # a resposta fica presa até o passo aparecer
            return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": msgs, "pessoa": "Ana", "ola": "", "conversa": "c1", "ronda": {"ativa": None, "feitos": []}}))
        self.pg.route("**/api/conversa", conversa)
        self.pg.route("**/api/conversa/passo", lambda r: r.fulfill(status=200, content_type="application/json", body='{"passo": "Consultando o GerencIA…"}'))
        self.pg.goto(self.url)
        self.pg.wait_for_selector(".ch-desfazer .btn")
        self.assertEqual(self.pg.locator(".ch-desfazer .btn").inner_text().strip(), "Desfazer")
        self.assertEqual(self.pg.locator(".ch-desfazer .btn svg").count(), 1)
        self.pg.locator(".ch-desfazer .btn").click()
        self.pg.wait_for_function("document.querySelector('#ch-passo') && document.querySelector('#ch-passo').textContent === 'Consultando o GerencIA…'")
        presas[0].fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": msgs[:1] + [{"papel": "ia", "texto": "Vou fazer isto:\n- Apagar a Feira", "em": agora, "confirmar": True}], "conversa": "c1"}))
        self.pg.wait_for_selector(".ch-sim")
        self.assertEqual([{k: v for k, v in q.items() if k != "pedido"} for q in pedidos], [{"texto": "Desfazer", "desfazer": True}])
        self.assertEqual(self.pg.locator(".ch-desfazer").count(), 0)
        # um Feito de mais de 10 minutos atrás não tem o Desfazer
        msgs[1]["em"] = "2026-01-01T10:00:00"
        self.recarregar()
        self.pg.wait_for_selector(".ch-msg.ia")
        self.assertEqual(self.pg.locator(".ch-desfazer").count(), 0)
        # Mais › Lembranças
        lista = [{"id": "a1", "texto": "Creme é sempre Higiene", "em": "2026-11-18T10:00:00", "quem": "Ana"}]
        posts = []

        def lemb(route):
            if route.request.method == "POST":
                c = route.request.post_data_json
                posts.append(c)
                if c["acao"] == "nova":
                    lista.append({"id": "b2", "texto": c["texto"], "em": "2026-11-18T11:00:00", "quem": "Ana"})
                else:
                    lista[:] = [x for x in lista if x["id"] != c["id"]]
            route.fulfill(status=200, content_type="application/json", body=_json.dumps({"lembrancas": lista, "max": 60}))
        self.pg.route("**/api/lembrancas", lemb)
        # 1.28.0: fica em Configurações › Integrações, o cartão Memória da IA, logo depois do IA
        self.pg.evaluate("localStorage.setItem('correria-aba', 'apps')")
        self.recarregar()
        self.pg.wait_for_selector(".ch-msg.ia")
        self.pg.locator("[data-a='mais']").first.click()
        self.assertEqual(self.pg.locator("[data-a='tela-lembrancas']").count(), 0, "não é mais uma linha do Mais")
        self.pg.locator("[data-a='opcoes']").click()
        self.pg.wait_for_selector("#memoria-ia .lembrancas li button")
        self.assertEqual(self.pg.locator("#memoria-ia h2").inner_text().strip(), "Memória da IA")
        self.assertEqual((self.pg.locator("#memoria-ia .rot-ic svg").count(), self.pg.locator("#memoria-ia label svg").count()), (1, 1))
        ids = self.pg.evaluate("[...document.querySelectorAll('#app section.card')].map(s => s.id)")
        self.assertEqual(ids.index("memoria-ia"), ids.index("ia") + 1, ids)
        self.assertIn("Creme é sempre Higiene", self.pg.locator(".lembrancas li").first.inner_text())
        self.pg.fill("#lembrar-texto", "A feira é no sábado")
        self.pg.locator("[data-a='lembrar-nova']").click()
        self.pg.wait_for_function("document.querySelectorAll('.lembrancas li button').length === 2")
        self.pg.locator("[data-a='lembrar-apagar']").first.click()
        self.pg.wait_for_function("document.querySelectorAll('.lembrancas li button').length === 1")
        self.assertEqual(posts, [{"acao": "nova", "texto": "A feira é no sábado"}, {"acao": "apagar", "id": "a1"}])
        # 1.56.0 (o dono: "esse salvar fora do padrão e esse nada ainda totalmente solto ali? Tirar ele"): o Salvar na largura
        # do cartão, como os outros botões; sem nenhuma frase, nada embaixo dele
        larg = self.pg.evaluate("(() => { const b = document.querySelector('[data-a=lembrar-nova]').getBoundingClientRect(), t = document.querySelector('#lembrar-texto').getBoundingClientRect(); return [Math.round(b.width), Math.round(t.width), Math.round(b.height)]; })()")
        self.assertEqual(larg[0], larg[1], larg)
        self.assertGreaterEqual(larg[2], 50, larg)
        self.pg.locator("[data-a='lembrar-apagar']").first.click()
        self.pg.wait_for_function("!document.querySelector('#memoria-ia .lembrancas')")
        self.assertNotIn("Nada ainda", self.pg.locator("#memoria-ia").inner_text())
        self.assertTrue(self.pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "nada sai da tela")

    def test_a_miniatura_da_foto_na_conversa(self):
        """1.26.0: a foto mandada aparece em miniatura na mensagem e embaixo da resposta que veio da leitura dela; a tela faz a
        miniatura (96 px) e manda junto."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        mini = self.pg.evaluate("(() => { const c = document.createElement('canvas'); c.width = 8; c.height = 8; c.getContext('2d').fillRect(0, 0, 8, 8); return c.toDataURL('image/jpeg'); })()")
        msgs = [{"papel": "eu", "texto": "olha", "anexo": "Foto 15:00", "mini": mini, "em": "2026-11-18T10:00:00"},
                {"papel": "ia", "texto": "Há 2 cremes.", "em": "2026-11-18T10:00:01", "app": "InventarIA", "app_id": "_ia", "arquivo": "Foto 15:00"},
                {"papel": "eu", "texto": "", "anexo": "conta.pdf", "em": "2026-11-18T10:01:00"},
                {"papel": "ia", "texto": "É uma conta.", "em": "2026-11-18T10:01:01", "arquivo": "conta.pdf"}]
        pedidos = []

        def conversa(route):
            if route.request.method == "POST":
                pedidos.append(route.request.post_data_json)
                return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": msgs, "conversa": "c1"}))
            return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": msgs, "pessoa": "Ana", "ola": "", "conversa": "c1", "ronda": {"ativa": None, "feitos": []}}))
        self.pg.route("**/api/conversa", conversa)
        self.pg.goto(self.url)
        self.pg.wait_for_selector(".ch-leu")
        self.assertEqual(self.pg.locator(".ch-msg.eu .ch-anexo img.ch-mini").count(), 1, "a foto com a miniatura; o PDF com o clipe")
        self.assertEqual([t.strip() for t in self.pg.locator(".ch-leu").all_inner_texts()], ["Foto 15:00", "conta.pdf"])
        self.assertEqual((self.pg.locator(".ch-leu img.ch-mini").count(), self.pg.locator(".ch-leu svg").count()), (1, 1))
        self.assertTrue(self.pg.evaluate("[...document.querySelectorAll('img.ch-mini')].every(i => i.complete && i.naturalWidth > 0 && i.getBoundingClientRect().width <= 40)"))
        # ao mandar uma foto, a tela faz a miniatura e manda junto
        grande = self.pg.evaluate("(() => { const c = document.createElement('canvas'); c.width = 400; c.height = 200; c.getContext('2d').fillRect(0, 0, 400, 200); return c.toDataURL('image/jpeg'); })()")
        self.pg.set_input_files("input[type=file]", {"name": "f.jpg", "mimeType": "image/jpeg", "buffer": __import__("base64").b64decode(grande.split(",")[1])})
        self.pg.wait_for_selector("[data-a='ch-enviar']:not([disabled])")
        self.pg.locator("[data-a='ch-enviar']").click()
        for _ in range(50):
            if pedidos:
                break
            self.pg.wait_for_timeout(100)
        m = pedidos[0]["anexo"]["mini"]
        self.assertTrue(m.startswith("data:image/jpeg;base64,") and len(m) < 16000)
        self.assertEqual(self.pg.evaluate("src => new Promise(ok => { const i = new Image(); i.onload = () => ok([i.naturalWidth, i.naturalHeight]); i.src = src; })", m), [96, 48])

    def test_era_para_outro_app_embaixo_da_resposta_de_quem_leu(self):
        """1.25.0: a resposta do app que leu o arquivo leva um botão por outro app que o recebe; o toque manda `para`."""
        import json as _json
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="dark")
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        msgs = [{"papel": "eu", "texto": "olha isso", "anexo": "Foto 15:00", "em": "2026-11-18T10:00:00"},
                {"papel": "ia", "texto": "Não encontrei gastos nem recebimentos na foto.", "em": "2026-11-18T10:00:01", "app": "GerencIA", "app_id": "gerencia",
                 "outros": [{"app": "inventario", "nome": "InventarIA"}, {"app": "resolvia", "nome": "ResolvIA"}]}]
        pedidos = []

        def conversa(route):
            if route.request.method == "POST":
                pedidos.append(route.request.post_data_json)
                return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": msgs[:1] + [{"papel": "ia", "texto": "Vou cadastrar.", "em": "x", "app": "InventarIA", "app_id": "_ia"}], "conversa": "c1"}))
            return route.fulfill(status=200, content_type="application/json", body=_json.dumps({"mensagens": msgs, "pessoa": "Ana", "ola": "", "conversa": "c1", "ronda": {"ativa": None, "feitos": []}}))
        self.pg.route("**/api/conversa", conversa)
        self.pg.goto(self.url)
        self.pg.wait_for_selector(".ch-outros .btn")
        self.assertEqual(self.pg.locator(".ch-outros > span").inner_text().strip(), "Era para outro app?")
        self.assertEqual([t.strip() for t in self.pg.locator(".ch-outros .btn").all_inner_texts()], ["InventarIA", "ResolvIA"])
        self.assertEqual(self.pg.locator(".ch-outros .btn svg").count(), 2, "todo botão com ícone")
        caixas = self.pg.evaluate("[...document.querySelectorAll('.ch-outros .btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        self.assertEqual(caixas[0], caixas[1], "lado a lado, do mesmo tamanho")
        self.pg.locator(".ch-outros .btn").first.click()
        self.pg.wait_for_function("!document.querySelector('.ch-outros')")
        self.assertEqual([{k: v for k, v in q.items() if k != "pedido"} for q in pedidos], [{"texto": "É para o InventarIA.", "para": "inventario"}])

    def test_ronda_da_casa(self):
        """1.18.0: o botão Rondas no alto da Conversa abre a escolha (a ronda e os cômodos do InventarIA); o cômodo começa a
        ronda: a etapa entra na conversa e a faixa em cima da caixa tem Voltar e Próxima, do mesmo tamanho; na última,
        Concluir, e a escolha volta com o cômodo feito marcado. Nada passa da largura no celular."""
        from tests.test_rondas import AppDaRonda, ferr, COM_COMODO
        feitos = []
        for app, nome, lista, resp in (
                ("resolvia", "ResolvIA", [ferr("tarefas", COM_COMODO)], {"tarefas": "1 tarefa: Trocar a lâmpada (hoje)."}),
                ("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                 {"resumo": {"comodos": [{"nome": "Sala de jantar"}, {"nome": "Cozinha"}], "opcoes": {"consumiveis": False}}, "buscar_itens": "2 itens: Mesa, Cadeira."})):
            a = AppDaRonda(nome, lista, resp)
            self.addCleanup(a.fechar)
            a.publicar(S.SHARE_DIR, app)
            feitos.append(a)
        from tests.test_rondas import com_painel
        com_painel("resolvia", "/app/x_resolvia")
        self.addCleanup(S.RONDAS_ATIVAS.clear)
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        self.addCleanup(S._gravar_tela, "_", [])
        self.abrir()
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector(".ch-ronda-onde .btn")
        # 1.50.0 (o dono: "não gostei da ideia da ronda abrir na mesma tela do chat"): a escolha é uma tela, Roteiros, com o Voltar
        self.assertEqual((self.texto("h1"), self.texto(".cab-tela .voltar")), ("Roteiros", "Conversa"))
        self.assertEqual(self.pg.locator("#ch-txt").count(), 0, "fora da Conversa")
        # 1.57.0 (o dono: "pq esse espaço em branco ali?"): a lista inteira na tela, sem a caixa que rola por dentro
        self.assertEqual(self.pg.evaluate("(e => [getComputedStyle(e).maxHeight, getComputedStyle(e).overflowY, getComputedStyle(e).borderTopWidth])(document.querySelector('.ch-ronda-esc.tela'))"),
                         ["none", "visible", "0px"])
        self.assertEqual(self.texto(".ch-ronda-op:first-of-type h2"), "Ronda da casa")
        self.assertEqual(self.pg.locator(".ch-ronda-op:first-of-type .rot-ic svg").count(), 1, "o ícone antes do título")
        self.assertEqual(self.texto(".ch-ronda-op:first-of-type .ch-ronda-res"), "Tarefas › Itens · 6 perguntas", "só as etapas dos apps ligados")
        self.assertEqual(self.pg.locator(".ch-ronda-op:first-of-type .ch-ronda-onde .btn").all_inner_texts(), ["Sala de jantar", "Cozinha"])
        # 1.31.3: o Voltar do celular fecha a escolha (ela ocupa uma entrada do histórico), em vez de sair do app
        self.assertEqual(self.pg.evaluate("history.state && history.state.tela"), "ronda-escolha", "a escolha aberta tem a entrada dela")
        endereco = self.pg.url
        self.pg.go_back()
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual((self.pg.url, self.pg.locator(".ch-ronda-onde").count()), (endereco, 0), "o Voltar fechou a escolha e ficou no app")
        # 1.97.3 (o dono: "quando clico em rondas e fecho ele fica com a cor do ícone como se estivesse com foco ainda"): depois do
        # Voltar, o botão das Rondas apagado e nenhuma entrada vazia no histórico
        self.pg.wait_for_function("!document.querySelector('[data-a=\"rondas\"]').classList.contains('on')")
        self.pg.wait_for_timeout(150)
        self.assertFalse(self.pg.evaluate("!!(history.state && history.state.painel)"), "nenhuma entrada de painel sobrando")
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector(".ch-ronda-onde .btn")
        self.pg.click('[data-a="voltar"]')
        self.pg.wait_for_selector("#ch-txt")
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector(".ch-ronda-onde .btn")
        self.pg.click(".ch-ronda-onde .btn >> text=Sala de jantar")
        self.pg.wait_for_selector(".ch-msg.ia >> text=Alguma dessas tarefas já foi feita?")
        self.assertFalse(self.pg.evaluate("!!(history.state && history.state.tela)"), "escolhida a ronda, a Conversa; a entrada da escolha saiu")
        self.assertEqual(self.texto(".ch-msg.eu.ronda .ch-bolha"), "Sala de jantar · Tarefas: Concluir (1 de 6)", "o cômodo uma vez só, sem o nome da ronda")
        self.assertEqual(self.pg.locator(".ch-msg.ia").last.inner_text().count("Sala de jantar"), 0, "a pergunta não repete o cômodo")
        # 1.22.0: o link do app da etapa, embaixo da mensagem (um botão com ícone, que abre o ResolvIA no cômodo)
        link = self.pg.locator(".ch-msg.ia").last.locator("a.ch-abrir")
        self.assertEqual(link.inner_text().strip(), "Abrir no ResolvIA")
        self.assertEqual(link.get_attribute("href"), "/app/x_resolvia/buscar/comodo/Sala%20de%20jantar?aba=buscar&comodo=Sala%20de%20jantar")
        self.assertEqual(link.get_attribute("target"), "_top")
        self.assertEqual(link.locator("svg").count(), 1)
        self.assertEqual(self.texto(".ch-ronda-t > b"), "Sala de jantar")  # o > deixa de fora o «1/6» do anel (1.111.0)
        self.assertEqual(self.texto(".ch-ronda-t > span:not(.anel)"), "Tarefas: Concluir")
        self.assertEqual(self.pg.get_attribute(".ch-ronda-t .anel", "aria-label"), "1 de 6", "o anel diz a etapa")
        self.assertEqual(self.texto(".ch-ronda-t .anel b"), "1/6")
        # 1.158.0: o anel inteiro (o «1/6» virava «…», cortado pela regra do nome da etapa) e a etapa embaixo do cômodo, sem corte
        self.assertEqual(self.pg.evaluate("""() => { const q = (s) => document.querySelector(s), a = q('.ch-ronda-t .anel').getBoundingClientRect(),
            b = q('.ch-ronda-t > b').getBoundingClientRect(), e = q('.ch-ronda-t > span:not(.anel)'), r = e.getBoundingClientRect(), n = q('.ch-ronda-t .anel b');
            return { anel: [a.width, a.height], numero: n.scrollWidth <= n.clientWidth + 1 && getComputedStyle(q('.ch-ronda-t .anel')).overflow,
                     embaixo: r.top >= b.bottom - 1 && Math.abs(r.left - b.left) < 1, inteira: e.scrollWidth <= e.clientWidth }; }"""),
                         {"anel": [44, 44], "numero": "visible", "embaixo": True, "inteira": True})
        self.assertEqual(self.pg.locator(".ch-ronda-bts .btn").all_inner_texts(), ["Voltar", "Próxima"])
        self.assertTrue(self.pg.locator('[data-a="ronda-voltar"]').is_disabled(), "na primeira etapa, sem voltar")
        caixas = self.pg.evaluate("[...document.querySelectorAll('.ch-ronda-bts .btn')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.top)]; })")
        self.assertEqual(caixas[0], caixas[1], "do mesmo tamanho, lado a lado")
        self.assertEqual(self.pg.locator(".ch-ronda-bts .btn svg").count(), 2, "todo botão com texto tem ícone")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        for fim in ("Tem algo novo para arrumar?", "Chegou algum item novo?", "Algum item foi descartado?", "Algum item foi transferido de cômodo?",
                    "Quer mandar a foto de algum desses itens?"):
            self.pg.click('[data-a="ronda-proxima"]:not([disabled])')
            self.pg.wait_for_selector(f".ch-msg.ia >> text={fim}")
        self.assertEqual(self.pg.locator(".ch-msg.ia .ch-bolha b").last.inner_text(), "Quer mandar a foto de algum desses itens?", "a pergunta à parte, em negrito")
        # a última mensagem fica toda à vista, acima do pé (a faixa da ronda aumenta o pé)
        fim, pe = self.pg.evaluate("[[...document.querySelectorAll('.ch-msg')].pop().getBoundingClientRect().bottom, document.querySelector('.ch-pe').getBoundingClientRect().top]")
        self.assertLessEqual(fim, pe, "nada atrás da faixa da ronda")
        self.assertEqual(self.pg.locator(".ch-ronda-bts .btn").all_inner_texts(), ["Voltar", "Concluir"])
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.click('[data-a="ronda-proxima"]:not([disabled])')
        self.pg.wait_for_selector(".ch-msg.ia >> text=concluída")
        self.assertEqual(self.pg.locator(".ch-ronda-bts").count(), 0)
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector(".ch-ronda-onde .btn.feito")
        self.assertEqual(self.pg.locator(".ch-ronda-onde .btn.feito").all_inner_texts(), ["Sala de jantar\nfeita hoje"], "o cômodo feito fica marcado")
        cores = self.pg.evaluate("[...document.querySelectorAll('.ch-ronda-op:first-of-type .ch-ronda-onde .btn')].map(b => getComputedStyle(b).borderTopColor)")
        self.assertEqual(cores[0], "rgb(46, 158, 91)", "o feito em verde")
        self.assertNotEqual(cores[0], cores[1], "numa cor diferente dos outros")
        self.pg.click(".ch-ronda-onde .btn >> text=Cozinha")
        self.pg.wait_for_selector(".ch-ronda-t > b >> text=Cozinha")
        self.pg.click('[data-a="ronda-sair"]')
        self.pg.wait_for_selector(".ch-ronda", state="detached")
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.locator(".ch-ronda").count(), 0)

    def test_resumo_do_dia_e_da_semana(self):
        """1.42.0: Configurações › Opções › Resumo: as duas chaves (desligadas de início) e, com uma ligada, o Horário, o Quem
        recebe e o Testar no meu celular num quadro recuado."""
        from tests.test_rondas import AppDaRonda, ferr
        a = AppDaRonda("ResolvIA", [ferr("tarefas")], {"tarefas": "1 tarefa."})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "resolvia")
        gente = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}]}
        testes = []
        for nome, v in (("pessoas_do_aviso", lambda u: gente), ("testar_resumo", lambda u: testes.append(u) or {"ok": True, "celulares": 1, "texto": "x"})):
            p = mock.patch.object(S, nome, v)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(S.salvar_config, {"resumo": False, "resumo_semana": False, "resumo_para": [], "resumo_hora": "07:30"})
        self.abrir()
        self.pg.set_default_timeout(30000)  # só o limite de um defeito: com o computador cheio, a resposta passa de 5 s
        self.pg.click('[data-a="mais"]')
        self.pg.click('[data-a="opcoes"]')
        self.pg.click('[data-a="aba"][data-v="opcoes"]')
        self.pg.wait_for_selector("#resumo")
        # os cartões da aba leem as rondas e desenham a tela de novo: um toque no meio disso cai no botão que saiu
        self.pg.wait_for_function("() => CORRERIA_TESTE.S.rondas && CORRERIA_TESTE.S.editor")
        self.assertEqual(self.pg.locator("#resumo .linha-sw b, #resumo .linha-sw .tit-l").first.inner_text().strip(), "Resumo do dia")
        self.assertEqual(self.pg.locator("#resumo .sw.on").count(), 0, "desligados de início")
        self.assertEqual(self.pg.locator("#resumo-aviso").count(), 0)
        self.pg.click('[data-a="resumo-dia"]')
        self.pg.wait_for_selector("#resumo-aviso #resumo-hora")
        self.assertTrue(S.ler_config()["resumo"])
        self.assertEqual(self.pg.input_value("#resumo-hora"), "07:30")
        self.assertEqual(self.pg.locator("#resumo-aviso .quem-p b").all_inner_texts(), ["Ana", "Beto"])
        # 1.108.0 (o dono: "cade os padroes de espaçamento?"): do título de cada campo ao que vem embaixo, o mesmo vão (o
        # Horário e o Quem recebe), e um vão só antes do Testar no meu celular
        v = self.pg.evaluate("""() => { const cs = [...document.querySelectorAll('#resumo-aviso .campo')];
            const vao = (c) => { const t = c.firstElementChild, d = t.nextElementSibling; return Math.round(d.getBoundingClientRect().top - t.getBoundingClientRect().bottom); };
            const t = document.querySelector('#resumo-aviso .op-testar'), q = t.previousElementSibling;
            const f = (el) => { const s = getComputedStyle(el); return s.fontSize + ' ' + s.fontWeight; };
            return {vaos: cs.map(vao), testar: Math.round(t.getBoundingClientRect().top - q.getBoundingClientRect().bottom),
                    fontes: cs.map(c => f(c.firstElementChild))}; }""")
        self.assertEqual(len(set(v["vaos"])), 1, f"o mesmo vão do título ao campo: {v}")
        self.assertEqual(v["vaos"][0], 7)
        self.assertEqual(len(set(v["fontes"])), 1, f"os títulos com a mesma letra: {v}")
        self.assertEqual(v["testar"], 18, f"um vão só antes do Testar (1.153.0: 18 px, o de um campo ao outro): {v}")
        self.pg.click('#resumo-aviso [data-a="resumo-pessoa"][data-v="person.ana"]')
        self.pg.wait_for_selector("#resumo-aviso .quem-p.on")
        self.assertEqual(S.ler_config()["resumo_para"], ["person.ana"])
        self.assertEqual(S.ler_config()["ronda_para"], [], "o Quem recebe do resumo não mexe no das rondas")
        self.pg.evaluate("(() => { const s = document.querySelector('#resumo-hora'); s.value = '06:30'; s.dispatchEvent(new Event('change', { bubbles: true })); })()")
        self.aviso("Resumo às 06:30")  # o servidor guardou
        self.assertEqual((self.pg.input_value("#resumo-hora"), S.ler_config()["resumo_hora"]), ("06:30", "06:30"))
        self.pg.click('[data-a="resumo-testar"]')
        self.pg.wait_for_function("document.body.innerText.includes('Resumo enviado para o seu celular')")
        self.assertEqual(len(testes), 1)
        self.pg.click('[data-a="resumo-semana"]')
        self.pg.wait_for_selector('[data-a="resumo-semana"].on')
        self.assertTrue(S.ler_config()["resumo_semana"])
        caixa = self.pg.locator("#resumo-aviso .op-testar").bounding_box()
        self.assertEqual(round(caixa["height"]), 50)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_1_108_relatorio_no_padrao_da_familia(self):
        """1.108.0 (o dono: "e o relatório do correria que parece estar mais fora do padrão"; o PADROES.md, «Relatórios»):
        o cabeçalho dos relatórios dos apps (a faixa, o ícone, Correr**IA** · o que é, o título, a contagem e quando), os
        números e, no fim, a marca da CorrerIA Code como no Sobre."""
        from datetime import datetime, timedelta
        from tests.test_rondas import AppDaRonda, ferr, COM_COMODO
        a = AppDaRonda("InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                       {"resumo": {"comodos": [{"nome": "Sala"}, {"nome": "Cozinha"}], "opcoes": {"consumiveis": False}}, "buscar_itens": "2 itens."})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "inventario")
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        for onde, d in (("Sala", 2), ("Cozinha", 1)):
            with mock.patch.object(S, "agora_iso", lambda d=d: (datetime.now() - timedelta(days=d)).isoformat(timespec="seconds")):
                S.anotar_ronda("casa", onde, {"nome": "Ana"}, 3)
        self.abrir()
        self.pg.click('.cab-bts [data-a="mais"]')
        self.assertIn("Relatório", self.pg.locator(".mais-menu .linha b").all_inner_texts())
        self.pg.click('.mais-menu [data-a="tela-relatorio"]')
        self.pg.wait_for_selector(".rel-cab")
        self.assertEqual(self.texto(".cab-tela h1"), "Relatório")
        self.assertEqual(self.pg.locator(".rel-cab .app-ic").count(), 1, "o ícone do app")
        self.assertEqual(self.texto(".rel-app"), "CorrerIA · os apps na Conversa, no WhatsApp e em outras IAs")
        self.assertEqual(self.texto(".rel-tit"), "Relatório")
        self.assertRegex(self.texto(".rel-meta"), r"^2 rondas feitas · Últimos 30 dias · \d\d/\d\d/\d{4} a \d\d/\d\d/\d{4} · \d\d/\d\d/\d{4} às \d\d:\d\d$")
        faixa = self.pg.evaluate("getComputedStyle(document.querySelector('.rel-cab')).borderLeftWidth")
        self.assertEqual(faixa, "6px", "a faixa na cor do app")
        self.assertEqual(self.pg.locator(".rel-eyebrow, .rel-hero").count(), 0, "o cabeçalho de antes saiu")
        self.assertEqual(self.pg.evaluate("getComputedStyle(document.querySelector('.rel-tools a.btn')).textDecorationLine"), "none", "o Baixar PDF sem sublinhado")
        self.assertEqual(self.pg.locator(".rel-kpi").count(), 4)
        # 1.111.0 (o dono: "o mesmo vale para resumos dos relatórios, para todos os apps"): cada número com o seu ícone, o
        # nome em cima e o número embaixo; o «Em dia» com o anel de quantos de quantos (todas em dia, nenhuma atrasada)
        self.assertEqual(self.pg.locator(".rel-kpi > .rel-kpi-ic svg").count(), 4, "um ícone em cada número")
        self.assertEqual(self.pg.locator(".rel-kpi > span:not(.rel-kpi-ic, .anel)").all_inner_texts(), ["Rondas feitas", "Atrasadas", "Em dia", "Cômodos"])
        anel = self.pg.locator(".rel-kpi.com-anel > .anel")
        self.assertEqual(anel.count(), 1, "o anel só no Em dia")
        em_dia = self.texto(".rel-kpi.com-anel > b")
        self.assertEqual(anel.get_attribute("aria-label"), f"{em_dia} de {em_dia}")
        self.assertEqual(self.texto(".rel-kpi.com-anel > small"), f"de {em_dia} com prazo", "1.158.0: só as que têm prazo")
        self.assertIn("ok", anel.get_attribute("class"), "todas em dia: o anel verde")
        cx = self.pg.evaluate("""() => { const k = document.querySelector('.rel-kpi.com-anel'), b = k.querySelector(':scope > b').getBoundingClientRect(),
            a = k.querySelector(':scope > .anel').getBoundingClientRect(), t = k.querySelector(':scope > span:not(.rel-kpi-ic, .anel)').getBoundingClientRect();
            return [a.left > b.left, a.top >= t.bottom - 1, getComputedStyle(k.querySelector('.anel b')).fontSize]; }""")
        self.assertEqual(cx, [True, True, "13px"], "o anel ao lado do número, abaixo do nome, com a letra dele")
        # 1.110.0 (o dono: "adicionar num grupo 'resumo' igual nos outros apps"): os números no cartão Resumo. 1.142.0 (o dono:
        # «Tirar opção de retrair, relatório não deve ter essa opção»): nenhum cartão do Relatório fecha, nem o que estava fechado
        self.assertEqual(self.pg.locator("#rel-resumo > .rot h2").inner_text(), "Resumo")
        self.assertEqual(self.pg.locator("#rel-resumo .rel-kpi").count(), 4)
        self.assertEqual(self.pg.locator("#app section.card > .rot[data-dobra], #app section.card .dobra-ic, #app section.card.fechada").count(), 0, "o Relatório sem a seta")
        self.pg.click("#rel-resumo > .rot")
        self.assertTrue(self.pg.locator("#rel-resumo .rel-kpis").is_visible(), "o toque no título não fecha")
        # 1.160.4 (o dono: "cade opção de retrair? só dos filtros no caso dos relatórios"; "e o baixar pdf deve estar fora do
        # retrair"): o que se escolhe no Filtros, que fecha pelo título (no celular, começa fechado); o Baixar PDF fora, embaixo
        fil = lambda: self.pg.evaluate("""() => { const q = s => document.querySelector(s), c = q('.rel-tools > .alto-card').getBoundingClientRect(), p = q('.rel-tools > .btn').getBoundingClientRect();
            return [q('#rel-filtros').innerText.replace(/\\s+/g, ' ').trim(), q('#rel-filtros').getAttribute('aria-expanded'), !!q('#rel-periodo'), Math.round(p.top - c.bottom), Math.round(p.width - c.width), Math.round(p.height)]; }""")  # noqa: E731
        self.assertEqual(fil(), ["Filtros · Últimos 30 dias", "false", False, 18, 0, 50])
        self.pg.click("#rel-filtros")
        self.pg.wait_for_selector("#rel-periodo")
        self.assertEqual(fil(), ["Filtros", "true", True, 18, 0, 50])
        self.assertEqual(self.pg.evaluate("localStorage.getItem('correria.relFiltrosFechado')"), "0", "o aparelho lembra")
        # 1.110.0 (o dono: "opção de mostrar histórico, desmarcado por padrão"): a chave em botão no Filtros; desligada, a tela
        # e o PDF sem o Histórico
        sw = self.pg.locator('.rel-tools [data-a="rel-hist"]')
        self.assertEqual(sw.get_attribute("aria-checked"), "false", "desligado de início")
        self.assertEqual(self.pg.locator("#rel-hist").count(), 0, "sem o Histórico")
        self.assertIn("historico=0", self.pg.get_attribute(".rel-tools a.btn.pri", "href"))
        # 1.158.0: os botões da mesma altura; e nada dobra. 1.159.0: o período em botões, com os nomes da família e o Outro (o
        # tests/test_outro.py); 1.167.0: a ronda também, nenhuma caixa fechada num filtro (o tests/test_tela_167.py)
        alt = self.pg.evaluate("[...document.querySelectorAll('.rel-tools .btn')].map(e => Math.round(e.getBoundingClientRect().height))")
        self.assertEqual(alt, [50, 50], "os botões da mesma altura")
        self.assertEqual(self.pg.locator(".rel-tools select").count(), 0)
        self.assertEqual([t.strip() for t in self.pg.locator(".rel-fil .campo > .tit-l, .rel-fil .campo > b, .rel-fil .campo > label").all_inner_texts()], ["Período", "Ronda"])
        self.assertEqual(self.texto('#rel-periodo .chip[aria-checked="true"]'), "Últimos 30 dias")
        self.assertEqual(self.pg.locator(".rel-tools .dobra-campo").count(), 0)
        sw.click()
        self.pg.wait_for_selector("#rel-hist")
        self.assertEqual(self.pg.locator('.rel-tools [data-a="rel-hist"]').get_attribute("aria-checked"), "true")
        self.assertIn("historico=1", self.pg.get_attribute(".rel-tools a.btn.pri", "href"))
        self.assertEqual(self.pg.evaluate("localStorage.getItem('correria.relHistorico')"), "1", "o aparelho guarda")
        self.pg.click('.rel-tools [data-a="rel-hist"]')
        self.pg.wait_for_function("() => !document.querySelector('#rel-hist')")
        # o servidor: historico=0 sem o Histórico (o PDF também); sem o parâmetro, como antes
        n = lambda q: self.pg.evaluate(f"fetch('api/relatorio{q}').then(r => r.json()).then(j => j.historico.length)")
        self.assertEqual([n("?historico=0"), n("?historico=1"), n("")], [0, 2, 2])
        # no fim, a marca da CorrerIA Code (o raio no quadrado inclinado, Correr**IA** Code, desenvolvimento de softwares)
        marca = self.pg.locator("#app > .rel-marca")
        self.assertEqual(marca.count(), 1)
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#app > *')].slice(-2).map(e => e.className)"), ["rel-marca", "ordem-fim"], "a marca e, 1.166.0, a Ordem dos cartões")
        self.assertEqual(self.texto(".rel-marca .sb-wm"), "CorrerIA Code")
        self.assertEqual(self.texto(".rel-marca small").upper(), "DESENVOLVIMENTO DE SOFTWARES")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # uma ronda escolhida: o nome dela antes da contagem
        self.pg.click('#rel-ronda [data-v="casa"]')
        self.pg.wait_for_function("() => (document.querySelector('.rel-meta') || {}).textContent?.startsWith('Ronda da casa · 2 rondas feitas')")
        # 1.111.0 (o dono: "conforme eu vou mudando os filtros ele vai pipocando a tela"): ao filtrar, o relatório de antes
        # fica à vista, apagado (.lendo, aria-busy), até o novo chegar; o esqueleto, só na primeira vez
        presos = []
        rota = re.compile(r"/api/relatorio\?")
        self.pg.route(rota, lambda r: presos.append(r))
        self.pg.click('#rel-periodo [data-v="7d"]')
        self.pg.wait_for_selector(".rel-cab.lendo")
        self.assertEqual(self.pg.locator(".skeleton").count(), 0, "sem o esqueleto ao filtrar")
        for sel in ("header.rel-cab", "#rel-resumo", "footer.rel-marca"):
            self.assertEqual(self.pg.get_attribute(f"#app > {sel}", "aria-busy"), "true", sel)
        self.assertEqual(self.pg.evaluate("getComputedStyle(document.querySelector('.rel-tools')).opacity"), "1", "os filtros não apagam")
        self.pg.wait_for_function("() => getComputedStyle(document.querySelector('#rel-resumo')).opacity < 0.9", timeout=3000)
        for r in presos:
            r.continue_()
        self.pg.unroute(rota)
        self.pg.wait_for_function("() => !document.querySelector('#app > .lendo') && document.querySelector('#rel-resumo')")
        self.assertEqual(self.pg.evaluate("document.querySelector('#app').lastElementChild.className"), "ordem-fim")

    def test_rondas_historico_e_aviso(self):
        """1.20.0: Mais › Rondas: o aviso de cômodo sem ronda (uma chave e o prazo: 15, 30, 45 ou Outro) e as últimas
        rondas; o cômodo atrasado ganha o ponto no botão das Rondas e a marca na escolha, com há quantos dias foi."""
        from datetime import datetime, timedelta
        from tests.test_rondas import AppDaRonda, ferr, COM_COMODO
        a = AppDaRonda("InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                       {"resumo": {"comodos": [{"nome": "Sala"}, {"nome": "Cozinha"}], "opcoes": {"consumiveis": False}}, "buscar_itens": "2 itens."})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "inventario")
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        self.addCleanup(S.ESTADO.update, {"rondas_atrasadas": None})
        for onde, d in (("Sala", 40), ("Cozinha", 3)):
            with mock.patch.object(S, "agora_iso", lambda d=d: (datetime.now() - timedelta(days=d)).isoformat(timespec="seconds")):
                S.anotar_ronda("casa", onde, {"nome": "Ana"}, 3)
        S.conferir_rondas()
        # 1.21.0: as pessoas da casa (a Ana é quem está na tela; o Beto sem celular) e o Testar no meu celular
        gente = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": False, "eu": False}]}
        testes = []
        for nome, v in (("pessoas_do_aviso", lambda u: gente), ("testar_aviso_ronda", lambda u: testes.append(u) or {"ok": True, "celulares": 1})):
            p = mock.patch.object(S, nome, v)
            p.start()
            self.addCleanup(p.stop)
        self.abrir()
        self.assertEqual(self.pg.get_attribute('[data-a="rondas"]', "aria-label"), "Roteiros: 1 ronda atrasada")
        # 1.137.1 (o dono: "deixa igual ao agora do resolvia que mostra a quantidade"): o número, não um ponto
        self.assertEqual(self.pg.inner_text('[data-a="rondas"] .n-atras'), "1")
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector(".ch-ronda-onde .btn")
        self.assertEqual((self.texto(".cab-tela h1"), self.texto(".cab-tela .voltar")), ("Roteiros", "Conversa"), "1.158.0: o nome da barra lateral também no celular")
        # e no cartão da ronda (o dono: "deveria mostrar também no card para eu saber qual deles está atrasado")
        self.assertEqual(self.pg.get_attribute("#ronda-casa .rot .n-atras, .ch-ronda-op:first-of-type .rot .n-atras", "aria-label"), "1 cômodo atrasado")
        self.assertEqual(self.pg.locator(".ch-ronda-op .rot .n-atras").count(), 1, "só a ronda atrasada")
        self.assertEqual([t.replace("\n", " · ") for t in self.pg.locator(".ch-ronda-op:first-of-type .ch-ronda-onde .btn").all_inner_texts()], ["Sala · feita há 40 dias", "Cozinha · feita há 3 dias"])
        self.assertEqual(self.pg.locator(".ch-ronda-onde .btn.atrasado").all_inner_texts()[0].split("\n")[0], "Sala")
        # 1.158.0: o atrasado em vermelho (o ícone e a linha); parecia um botão desligado
        self.assertEqual(self.pg.evaluate("""() => { const p = document.createElement('i'); p.style.color = 'var(--danger)'; document.body.append(p);
            const v = getComputedStyle(p).color, b = document.querySelector('.ch-ronda-onde .btn.atrasado'); p.remove();
            return [...b.querySelectorAll('svg, small')].map(x => getComputedStyle(x).color === v); }"""), [True, True])
        # 1.31.5: a Cozinha, feita há 3 dias num prazo de 30, está em dia: verde; a Sala, atrasada, não
        self.assertEqual([t.split("\n")[0] for t in self.pg.locator(".ch-ronda-onde .btn.feito").all_inner_texts()], ["Cozinha"])
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        # 1.20.0: Mais › Rondas (antes de Configurações e do Sobre): as rondas, o aviso (uma chave) e as últimas rondas
        self.pg.click('[data-a="voltar"]')
        self.pg.wait_for_selector("#ch-txt")
        self.pg.click('[data-a="mais"]')
        self.assertEqual(self.pg.locator(".mais-menu .linha b").all_inner_texts(), ["Gráficos", "Rondas", "Relatório", "Quadros", "Configurações", "Sobre"])
        self.pg.click('[data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-casa")
        self.assertEqual(self.texto("h1"), "Rondas")
        self.assertEqual(self.texto("#ronda-casa h2"), "Ronda da casa")
        self.assertEqual(self.texto("#ronda-casa .ronda-grupos"), "Itens · 4 perguntas")
        self.assertEqual(self.pg.locator("#ronda-casa .btn.pri").count(), 0, "1.137.1: o Começar fica em Roteiros")
        # 1.32.0 (o dono: "os dias de avisos devem estar configurados em cada ronda, dentro do grupo da ronda"): a chave e o
        # prazo ficam no cartão de cada ronda; o cartão Aviso fica com o que vale para todas (o horário, quem recebe, o Testar)
        sw = '#ronda-casa [data-a="ronda-aviso"]'
        self.assertEqual(self.pg.get_attribute(sw, "aria-checked"), "true")
        self.assertEqual(self.texto("#ronda-casa .ronda-av b"), "Lembrar de cada cômodo")
        self.assertEqual(self.texto("#ronda-casa .ronda-av span"), "Avisa quando passa do prazo.")
        self.assertEqual(self.pg.locator("#ronda-casa .sub-box .chip").all_inner_texts(), ["15 dias", "30 dias", "45 dias", "Outro"], "sem o Nunca: quem desliga é a chave")
        self.assertEqual(self.pg.locator('#ronda-casa .chip[aria-checked="true"]').all_inner_texts(), ["30 dias"])
        # 1.36.0 (o dono: "aviso e última ronda deve ficar em configurações, na parte de opções"): aqui ficam as rondas, a
        # chave e o prazo de cada uma
        self.assertEqual(self.pg.locator("#ronda-aviso, #ronda-hist, #rondas").count(), 0)
        self.assertTrue(self.pg.evaluate("[...document.querySelectorAll('#app section.card')].every(c => c.firstElementChild.querySelector('svg') && c.firstElementChild.querySelector('h2'))"), "todo cartão com o ícone no título")
        self.pg.click('#ronda-casa [data-a="ronda-dias"][data-v="45"]')
        self.pg.wait_for_selector('#ronda-casa .chip.on >> text=45 dias')
        self.assertEqual(S.ler_config()["ronda_prazos"], {"casa": 45})
        self.pg.click('#ronda-casa [data-a="ronda-dias"][data-v="outro"]')
        self.pg.wait_for_selector("#ronda-outro-casa")
        self.pg.click('#ronda-casa [data-a="ronda-outro"]')
        self.aviso("Escreva de 1 a 365 dias.")
        self.pg.fill("#ronda-outro-casa", "20")
        self.pg.click('#ronda-casa [data-a="ronda-outro"]')
        self.pg.wait_for_function("document.querySelector('#ronda-outro-casa') && document.querySelector('#ronda-outro-casa').value === '20'")
        # o campo já diz 20 antes de o servidor guardar: espera o aviso, que é a tela já com o guardado (1.166.0: só o arquivo não
        # bastava: com o computador cheio, a chave ainda guardava o prazo de antes, o 45)
        self.aviso("Aviso depois de 20 dias sem ronda")
        self.assertEqual(S.ler_config()["ronda_dias"], 20)
        self.assertEqual(self.pg.locator('#ronda-casa .chip[aria-checked="true"]').all_inner_texts(), ["Outro"], "um prazo fora dos prontos é o Outro")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.click(sw)  # desliga: o prazo some; liga de novo com o prazo de antes
        self.pg.wait_for_function("document.querySelectorAll('#ronda-casa .sub-box').length === 0")
        self.assertEqual(S.ler_config()["ronda_dias"], 0)
        self.pg.click(sw)
        self.pg.wait_for_selector("#ronda-casa .sub-box")
        self.assertEqual(S.ler_config()["ronda_dias"], 20)
        # 1.137.1 (o dono: "tirar o botão começar daqui, para isto tem a outra aba"): aqui só o Editar; começar é em Roteiros
        self.assertEqual(self.pg.locator("#ronda-casa .dados-acoes .btn").all_inner_texts(), ["Editar"])
        # Configurações › Opções › Rondas: o Modo avançado, o aviso (o horário, quem recebe e o Testar, como nos outros
        # apps) e as Últimas rondas, recolhidas, no tamanho das Últimas chamadas do Uso da IA
        self.pg.go_back()
        self.pg.click('[data-a="opcoes"]')
        self.pg.click('[data-a="aba"][data-v="opcoes"]')
        self.pg.wait_for_selector("#rondas #ronda-celular")
        self.assertEqual(self.texto("#rondas h2"), "Rondas")
        self.assertEqual(self.pg.locator("#rondas [data-a='rd-avancado']").count(), 1)
        # 1.57.1 (o dono: "atrasados rondas do mês? na tela de config isso não interessa"; "a parte de avisos deve ser uma
        # opção, igual os outros apps"): sem os atrasados; o Avisar no celular é uma chave, desligada de início, e o horário, quem
        # recebe e o Testar ficam no quadro recuado embaixo dela
        self.assertNotIn("Atrasados", self.texto("#rondas"))
        self.assertEqual(self.pg.locator("#ronda-aviso").count(), 0, "desligado: só a chave")
        self.assertEqual(self.texto("#ronda-celular span"), "Quando uma ronda passa do prazo dela, avisa quem você escolher.")
        self.pg.click('[data-a="ronda-celular"]')
        self.pg.wait_for_selector("#rondas .sub-op > #ronda-aviso.sub-box .quem-p")
        self.assertTrue(S.ler_config()["ronda_aviso"])
        self.assertEqual(S.ler_config()["ronda_para"], ["person.ana"], "ligar sem ninguém escolhido começa com você")
        self.pg.click('#ronda-aviso .quem-p >> text=Ana')
        self.pg.wait_for_function("!document.querySelector('#ronda-aviso .quem-p.on')")
        self.assertEqual(self.texto("#rondas .ronda-ult summary"), "Últimas rondas (2)")
        self.assertFalse(self.pg.locator("#rondas .ronda-ult").evaluate("d => d.open"), "recolhidas de início")
        self.pg.click("#rondas .ronda-ult summary")
        self.assertEqual(self.pg.locator("#rondas .ronda-ult li b").all_inner_texts(), ["Cozinha", "Sala"], "a mais nova primeiro")
        self.assertEqual(self.pg.evaluate("getComputedStyle(document.querySelector('#rondas .ronda-ult li')).fontSize"), "14px", "o tamanho dos Últimos pedidos")
        self.assertTrue(self.pg.evaluate("[...document.querySelectorAll('#app section.card')].every(c => c.firstElementChild.querySelector('svg') && c.firstElementChild.querySelector('h2'))"), "todo cartão com o ícone no título")
        self.assertEqual(self.pg.locator("#ronda-aviso .campo > b, #ronda-aviso .campo > label").all_inner_texts(), ["Horário", "Quem recebe"])
        self.assertEqual(self.pg.evaluate("[document.querySelector('#ronda-hora').value, document.querySelector('#ronda-hora').options.length, document.querySelector('#ronda-hora').options[19].value]"), ["09:00", 48, "09:30"])
        self.assertEqual([t.replace("\n", " ") for t in self.pg.locator("#ronda-aviso .quem-p").all_inner_texts()], ["Ana", "Beto sem celular"])
        self.assertEqual(self.pg.locator("#ronda-aviso .quem + .dica").count(), 0, "ninguém escolhido: sem a frase óbvia")
        self.assertTrue(self.pg.evaluate("[...document.querySelectorAll('#ronda-aviso .quem-p b')].every(b => b.scrollWidth <= b.clientWidth + 1 && b.clientWidth > 20)"), "o nome inteiro, com o sem celular embaixo")
        self.pg.select_option("#ronda-hora", "07:30")
        self.aviso("Aviso às 07:30")
        self.assertEqual(S.ler_config()["ronda_hora"], "07:30")
        self.pg.click('#ronda-aviso .quem-p >> text=Ana')
        self.pg.wait_for_selector('#ronda-aviso .quem-p.on[aria-pressed="true"]')
        self.assertEqual(S.ler_config()["ronda_para"], ["person.ana"])
        self.assertEqual(self.pg.locator("#ronda-aviso .quem + .dica").count(), 0)
        self.pg.click('#ronda-aviso .quem-p >> text=Beto')
        self.pg.wait_for_function("document.querySelectorAll('#ronda-aviso .quem-p.on').length === 2")
        self.assertEqual(self.texto("#ronda-aviso .quem + .dica"), "Sem celular para Beto: ligue o celular à pessoa no Home Assistant.")
        self.assertEqual(self.texto('[data-a="ronda-testar"]'), "Testar no meu celular")
        self.assertEqual(self.pg.locator('[data-a="ronda-testar"] svg').count(), 1)
        self.pg.click('[data-a="ronda-testar"]')
        self.aviso("Aviso enviado para o seu celular.")
        larg = self.pg.evaluate("[document.querySelector('[data-a=\"ronda-testar\"]').getBoundingClientRect().width, document.querySelector('#ronda-aviso .quem').getBoundingClientRect().width]")
        self.assertAlmostEqual(larg[0], larg[1], delta=1, msg="o Testar na largura do quadro")
        self.assertTrue(self.pg.locator("#rondas .ronda-ult").evaluate("d => d.open"), "aberta, continua aberta quando a tela se redesenha")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.screenshot(path="/tmp/tela-rondas.png", full_page=True)

    def test_ronda_sem_comodo_comeca_direto(self):
        """1.20.0: uma ronda sem cômodo (a de compras): o Começar da tela Rondas vai para a Conversa e já faz a primeira pergunta;
        na escolha da Conversa, ela tem o botão Começar."""
        from tests.test_rondas import AppDaRonda, ferr
        a = AppDaRonda("EconomIA", [ferr("lista"), ferr("roteiro")], {"lista": "Na lista: Café.", "roteiro": "Mercado Exemplo."})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "economia")
        self.addCleanup(S.RONDAS_ATIVAS.clear)
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        self.addCleanup(S._gravar_tela, "_", [])
        self.abrir()
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector('.ch-ronda-op [data-sem]')
        self.assertEqual(self.pg.locator(".ch-ronda-op h2").all_inner_texts(), ["Ronda da casa", "Ronda de compras"])
        self.assertEqual(self.texto('.ch-ronda-op [data-sem]'), "Começar")
        self.pg.click('.ch-ronda-op [data-sem]')  # 1.137.1: começa daqui (o Começar de Mais › Rondas saiu)
        self.pg.wait_for_selector(".ch-msg.ia >> text=Falta algo na lista de compras?")
        self.assertEqual(self.texto(".ch-ronda-t > b"), "compras", "sem cômodo, a faixa diz a ronda")
        self.assertEqual(self.texto(".ch-ronda-t > span:not(.anel)"), "Lista: O que falta")
        self.assertEqual(self.texto(".ch-ronda-t .anel b"), "1/2")
        self.pg.click('[data-a="ronda-proxima"]:not([disabled])')
        self.pg.wait_for_selector(".ch-msg.ia >> text=Vai comprar nessa loja?")
        self.pg.click('[data-a="ronda-proxima"]:not([disabled])')
        self.pg.wait_for_selector(".ch-msg.ia >> text=Ronda de compras concluída.")
        self.assertEqual(self.pg.locator(".ch-ronda, .ch-ronda-esc").count(), 0, "concluída: sem faixa e sem escolha")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_ronda_sem_apps_nao_tem_botao(self):
        self.abrir()
        self.assertEqual(self.pg.locator('[data-a="rondas"]').count(), 0)

    def test_enter_envia(self):
        """1.4.1: com teclado, o Enter envia e o Shift+Enter quebra a linha (como no WhatsApp Web); no celular, o Enter do
        teclado da tela quebra a linha, até chegar uma tecla de um teclado de verdade."""
        self.abrir_conversa()
        self.pg.click("#ch-txt")
        self.pg.keyboard.type("Quanto")
        self.pg.keyboard.press("Shift+Enter")
        self.pg.keyboard.type("gastei?")
        self.assertEqual(self.pg.input_value("#ch-txt"), "Quanto\ngastei?", "Shift+Enter: outra linha")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector(".ch-msg.ia .ch-bolha p")
        self.assertEqual(self.texto(".ch-msg.eu .ch-bolha"), "Quanto\ngastei?")
        self.assertEqual(self.pg.input_value("#ch-txt"), "")
        # um celular (sem mouse): o Enter quebra a linha; uma tecla de verdade (um teclado ligado) e ele passa a enviar
        ctx = self.nav.new_context(viewport={"width": 390, "height": 760}, is_mobile=True, has_touch=True)
        ctx.set_default_timeout(8000)
        self.addCleanup(ctx.close)
        pg = ctx.new_page()
        pg.goto(self.pg.url)
        pg.wait_for_selector(".ch-msg.ia")  # a conversa de antes (a mesma da tela)
        pg.wait_for_load_state("networkidle")  # um desenho que chega depois trocava a caixa e o Enter se perdia
        n = pg.locator(".ch-msg.eu").count()
        self.assertFalse(pg.evaluate("matchMedia('(any-hover: hover), (any-pointer: fine)').matches"))
        # 1.86.3: no celular, o foco num campo só vem do toque nele (o tecladoCalmo): a pessoa toca e escreve
        pg.tap("#ch-txt")
        pg.fill("#ch-txt", "Oi")
        pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'ch-txt'")
        pg.press("#ch-txt", "Enter")
        self.assertEqual(pg.input_value("#ch-txt"), "Oi\n", "teclado da tela: outra linha")
        self.assertEqual(pg.locator(".ch-msg.eu").count(), n)
        pg.keyboard.type("x")
        pg.keyboard.press("Enter")
        pg.wait_for_function(f"() => document.querySelectorAll('.ch-msg.eu').length > {n}")
        self.assertEqual(pg.input_value("#ch-txt"), "")

    def test_falar(self):
        """O microfone da conversa (um microfone de mentira do Chromium): com a caixa vazia, o botão redondo é o Falar;
        ouvindo, fica vermelho com o Pronto e o Cancelar no lugar da câmera; o Pronto manda o que foi entendido."""
        nav = sem_csp(self.pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]))
        self.addCleanup(nav.close)
        self.publicar_app()
        for tema, w in (("dark", 390), ("light", 320)):
            self.pg = nav.new_page(viewport={"width": w, "height": 760}, color_scheme=tema)
            self.addCleanup(self.pg.close)
            self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
            self.pg.set_default_timeout(8000)
            self.pg.goto(self.url)
            self.pg.wait_for_selector('.ch-sug .chip')
            self.assertEqual(self.pg.get_attribute("#ch-pri", "data-a"), "ch-falar", f"{tema}: a caixa vazia mostra o microfone")
            # escrever troca o microfone pelo Enviar; apagar volta
            self.pg.fill("#ch-txt", "oi")
            self.assertEqual(self.pg.get_attribute("#ch-pri", "data-a"), "ch-enviar")
            self.pg.fill("#ch-txt", "")
            self.assertEqual(self.pg.get_attribute("#ch-pri", "data-a"), "ch-falar")
            # ouvindo: o Pronto, o Cancelar e a caixa parada
            self.pg.click("#ch-pri")
            self.pg.wait_for_selector("#ch-pri.gravando:not([disabled])")
            self.assertEqual(self.pg.get_attribute("#ch-pri", "aria-label"), "Pronto: enviar o que falei")
            self.assertEqual(self.pg.get_attribute("#ch-txt", "placeholder"), "Ouvindo…")
            self.assertTrue(self.pg.is_disabled("#ch-txt"))
            self.assertEqual(self.pg.locator('[data-a="ch-camera"]').count(), 0, "o Cancelar fica no lugar da câmera")
            larg = self.pg.evaluate("[...document.querySelectorAll('.ch-barra .ch-bt')].map(b => Math.round(b.getBoundingClientRect().width))")
            self.assertEqual(larg, [46, 46], f"{tema}: Cancelar e Pronto do mesmo tamanho")
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{tema}: nada passa da largura")
            self.pg.screenshot(path=os.path.join(S.DATA_DIR, f"falar-{tema}-{w}.png"))
            # Cancelar: nada é mandado
            self.pg.click('[data-a="ch-falar-x"]')
            self.pg.wait_for_selector('#ch-pri[data-a="ch-falar"]')
            self.assertEqual(self.app.pedidos, [])
            self.assertFalse(self.pg.is_disabled("#ch-txt"))
        # Pronto: o áudio vira texto (a fala simulada) e vai como a pergunta
        self.pg.click("#ch-pri")
        self.pg.wait_for_selector("#ch-pri.gravando:not([disabled])")
        self.pg.wait_for_timeout(900)
        self.pg.click("#ch-pri")
        self.pg.wait_for_selector(RESPOSTA)
        self.assertEqual(self.texto(".ch-msg.eu .ch-bolha"), "O que tem na agenda amanhã?")
        self.assertEqual(self.app.pedidos[-1][3]["texto"], "O que tem na agenda amanhã?")
        self.assertEqual(self.pg.get_attribute("#ch-pri", "data-a"), "ch-falar", "depois, o microfone de novo")
        self.assertEqual(self.erros, [])

    def test_falar_sem_microfone_ou_sem_fala_para_texto(self):
        self.publicar_app()
        self.abrir()
        self.pg.wait_for_selector('.ch-sug .chip')
        # sem microfone, o mesmo no Linux e no Windows (lá o Chromium de teste dava «Not supported»): explica e volta ao microfone
        self.pg.evaluate("() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('sem microfone', 'NotFoundError')); }")
        self.pg.click("#ch-pri")
        self.pg.wait_for_function("() => document.querySelector('#toast').classList.contains('on')")
        self.assertEqual(self.texto("#toast"), "Não achei um microfone neste aparelho.")
        self.pg.wait_for_selector('#ch-pri[data-a="ch-falar"]:not(.gravando)')
        self.assertFalse(self.pg.is_disabled("#ch-txt"))
        # sem fala para texto no Home Assistant: o botão é só o Enviar, e as Opções dizem por quê
        motivo = {"pronta": False, "motivo": "O Home Assistant não tem fala para texto (Configurações › Assistentes de voz)."}
        with mock.patch.object(S.FALA, "status", side_effect=lambda *a: motivo):
            self.recarregar()
            self.pg.wait_for_selector('.ch-sug .chip')
            self.assertEqual(self.pg.get_attribute("#ch-pri", "data-a"), "ch-enviar")
            self.opcoes("apps")
            self.assertIn("O Home Assistant não tem fala para texto (Configurações › Assistentes de voz).", self.texto("#falar"))

    def test_sugestao_e_conversa_guardada(self):
        self.abrir_conversa()
        self.pg.click('[data-a="ch-sug"] >> nth=1')
        self.pg.wait_for_selector(RESPOSTA)
        self.assertEqual(self.app.pedidos[0][3]["texto"], "O que vence esta semana?")
        self.recarregar()
        self.pg.wait_for_selector(RESPOSTA)
        self.assertEqual(self.pg.locator(".ch-msg").count(), 2, "fechou, abre de onde parou")
        self.pg.click('.cab-bts [data-a="ch-nova"]')  # nova conversa, no alto
        self.pg.wait_for_selector(".ch-vazio")
        self.assertEqual(self.pg.locator('.cab-bts [data-a="ch-nova"]').count(), 0, "vazia: sem o Nova conversa")
        self.pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'ch-txt'")  # pronto para escrever

    def test_lista_de_conversas(self):
        self.abrir_conversa()
        self.pg.click('.cab-bts [data-a="conversas"]')
        # depois do Carregando…; 1.74.1: o Procurar fica à vista também sem conversas, com o «Nada encontrado.» escondido antes
        self.pg.wait_for_function("() => (document.querySelector('.vazio:not([hidden])') || {}).textContent === 'Nenhuma conversa.'")
        self.assertTrue(self.pg.is_visible("#busca-conv"), "o Procurar sempre à vista")
        self.assertEqual(self.texto(".cab-tela h1"), "Conversas")
        self.pg.go_back()
        self.pg.wait_for_selector("#ch-txt")
        for pergunta in ("Quanto gastei no mercado?", "O que vence esta semana?"):
            self.pg.fill("#ch-txt", pergunta)
            self.pg.click('[data-a="ch-enviar"]')
            self.pg.wait_for_function("n => document.querySelectorAll('.ch-msg.ia .ch-bolha:not(.ch-pensando)').length === n", arg=1)
            self.pg.click('.cab-bts [data-a="ch-nova"]')
            self.pg.wait_for_selector(".ch-vazio")
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector(".conv")
        self.assertEqual(self.pg.locator(".conv-abrir b").all_inner_texts(), ["O que vence esta semana?", "Quanto gastei no mercado?"], "a mais recente primeiro")
        self.assertIn("hoje às", self.texto(".conv-abrir span"))
        self.assertIn("2 mensagens", self.texto(".conv-abrir span"))
        self.pg.click('.conv-abrir >> nth=1')  # abre a primeira conversa e volta para ela
        self.pg.wait_for_selector(RESPOSTA)
        self.assertEqual(self.texto(".ch-msg.eu .ch-bolha"), "Quanto gastei no mercado?")
        self.assertEqual(self.pg.evaluate("history.state"), None, "abrir volta um passo (o Voltar do celular não cai na lista)")
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector(".conv.aberta")
        self.assertEqual(self.texto(".conv.aberta .conv-abrir b"), "Quanto gastei no mercado?")
        # 1.59.0 (PADROES.md, «Apagar sempre em vermelho»; o dono: "o botão apagar individual deve ficar em vermelho")
        cores = self.pg.evaluate("""() => { const b = getComputedStyle(document.querySelector('.conv [data-a="conv-apagar"]'));
          const p = getComputedStyle(document.querySelector('.conv-todas .btn.perigo')); return [b.color, p.color]; }""")
        self.assertEqual(cores[0], cores[1], "o Apagar de cada conversa na cor do Apagar todas")
        self.pg.click('.conv.aberta [data-a="conv-apagar"]')
        self.aviso("Conversa apagada")
        self.assertEqual(self.pg.locator(".conv-abrir b").all_inner_texts(), ["O que vence esta semana?"])
        # 1.158.0: o aviso tem o Desfazer: a conversa volta para a lista, aberta como estava, com as mensagens
        self.pg.click("#toast.com-acao .toast-a:has-text('Desfazer')")
        self.pg.wait_for_selector(".conv.aberta")
        self.assertEqual(self.pg.locator(".conv-abrir b").all_inner_texts(), ["O que vence esta semana?", "Quanto gastei no mercado?"])
        self.assertEqual(self.texto(".conv.aberta .conv-abrir b"), "Quanto gastei no mercado?")
        self.assertEqual(self.pg.evaluate("window.CORRERIA_TESTE.S.ch.msgs.length"), 2)
        self.assertEqual(self.pg.locator("#toast.on").count(), 0, "o aviso sai com o toque")
        self.pg.click('.conv.aberta [data-a="conv-apagar"]')
        self.aviso("Conversa apagada")
        # o Apagar todas, no fim da lista, pede a confirmação antes; o Voltar fecha a confirmação
        self.pg.click('.conv-todas [data-a="dados-pedir"]')
        self.assertEqual(self.texto(".conv-pag .dados-conf p"), "Apagar a conversa?")
        self.pg.go_back()
        self.pg.wait_for_selector(".conv-todas .btn.perigo")
        self.assertEqual(self.pg.locator(".conv-abrir b").count(), 1, "o Voltar fecha só a confirmação")
        self.pg.click('.conv-todas [data-a="dados-pedir"]')
        self.pg.click('[data-a="conv-apagar-todas"]')
        self.aviso("Conversas apagadas")
        self.assertEqual((self.pg.locator(".conv-abrir").count(), self.pg.locator(".conv-todas").count()), (0, 0), "nenhuma conversa, e sem o botão")
        self.assertEqual(self.pg.locator('.conv-pag [data-a="ch-nova"]').count(), 0, "1.142.0: sem o botão Nova conversa; o + do alto faz")
        self.pg.click('#app [data-a="adicionar"][data-aqui="ch-nova"]')
        self.pg.wait_for_selector(".ch-vazio")
        self.assertEqual(self.pg.evaluate("history.state"), None)

    def deslizar(self, dx, x=None, alvo="#ch-lista"):
        """Um dedo arrastado dx pixels para o lado (negativo: para a esquerda), como no celular."""
        x = (300 if dx < 0 else 90) if x is None else x
        self.pg.evaluate("""([alvo, x, dx]) => {
          const el = document.querySelector(alvo), y = 420, toque = cx => new Touch({identifier: 1, target: el, clientX: cx, clientY: y});
          el.dispatchEvent(new TouchEvent('touchstart', {touches: [toque(x)], changedTouches: [toque(x)], bubbles: true}));
          el.dispatchEvent(new TouchEvent('touchend', {touches: [], changedTouches: [toque(x + dx)], bubbles: true}));
        }""", [alvo, x, dx])
        self.pg.wait_for_timeout(500)

    def pergunta(self):
        return self.texto(".ch-msg.eu .ch-bolha") if self.pg.locator(".ch-msg.eu").count() else ""

    def test_arrastar_troca_de_conversa(self):
        self.abrir_conversa()
        self.pg.wait_for_selector(".ch-vazio")
        self.deslizar(-150)
        self.assertEqual(self.pergunta(), "", "sem conversas guardadas, nada muda")
        perguntas = ("Quanto gastei no mercado?", "O que vence esta semana?", "Quanto gastei na farmácia?")
        for n, pergunta in enumerate(perguntas):
            if n:
                self.pg.click('.cab-bts [data-a="ch-nova"]')
                self.pg.wait_for_selector(".ch-vazio")
            self.pg.fill("#ch-txt", pergunta)
            self.pg.click('[data-a="ch-enviar"]')
            self.pg.wait_for_selector(RESPOSTA)
        # na mais recente: dedo para a esquerda, as mais antigas, uma a uma; no fim da lista, fica
        for esperado in ("O que vence esta semana?", "Quanto gastei no mercado?", "Quanto gastei no mercado?"):
            self.deslizar(-150)
            self.assertEqual(self.pergunta(), esperado)
        self.deslizar(160)
        self.assertEqual(self.pergunta(), "O que vence esta semana?", "dedo para a direita: a mais nova")
        self.assertEqual(S.conversas_tela("_")[1]["aberta"], True, "fica aberta, como pela lista")
        self.assertEqual(self.pg.evaluate("history.state"), None, "o Voltar do celular não passa pelas conversas")
        # o que não troca: começar na borda (o Voltar do celular), no campo, um arraste mais para baixo que para o lado, pouco
        self.deslizar(-150, x=380)
        self.deslizar(-150, alvo="#ch-txt")
        self.deslizar(-50)
        self.pg.evaluate("""() => { const el = document.querySelector('#ch-lista'), t = (x, y) => new Touch({identifier: 1, target: el, clientX: x, clientY: y});
          el.dispatchEvent(new TouchEvent('touchstart', {touches: [t(300, 200)], changedTouches: [t(300, 200)], bubbles: true}));
          el.dispatchEvent(new TouchEvent('touchend', {touches: [], changedTouches: [t(200, 500)], bubbles: true})); }""")
        self.pg.wait_for_timeout(400)
        self.assertEqual(self.pergunta(), "O que vence esta semana?")
        # da conversa nova (vazia), dedo para a esquerda: a mais recente; para a direita, nada
        self.pg.click('.cab-bts [data-a="ch-nova"]')
        self.pg.wait_for_selector(".ch-vazio")
        self.deslizar(160)
        self.assertEqual(self.pergunta(), "")
        self.deslizar(-150)
        self.assertEqual(self.pergunta(), "Quanto gastei na farmácia?")
        # fora da conversa (na lista), arrastar não troca nada
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector(".conv.aberta")
        self.deslizar(-150, alvo=".conv-pag")
        self.assertEqual(self.texto(".conv.aberta .conv-abrir b"), "Quanto gastei na farmácia?")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_tirar_foto(self):
        nav = sem_csp(self.pw.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]))
        self.addCleanup(nav.close)
        self.publicar_app()
        self.pg = nav.new_page(viewport={"width": 390, "height": 844})
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.set_default_timeout(8000)
        self.pg.goto(self.url)
        self.pg.wait_for_selector('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.pg.wait_for_selector("#camera .cam-disparo:not([disabled])")
        self.assertEqual(self.texto("#camera .cam-titulo"), "Tirar foto")
        self.pg.wait_for_function("() => document.querySelector('#camera video').videoWidth > 0")
        self.pg.click("#camera .cam-disparo")
        self.pg.wait_for_selector(".ch-prev img")
        # 1.100.0: a câmera fica aberta para a próxima foto; o Pronto fecha
        self.assertEqual(self.pg.locator("#camera .cam-n").inner_text().strip(), "1")
        self.pg.click("#camera .cam-pronto")
        self.pg.wait_for_function("() => !document.querySelector('#camera')")
        self.assertTrue(self.texto(".ch-prev span").startswith("Foto "))
        self.assertEqual(self.pg.evaluate("history.state"), None, "a câmera não deixa entrada no histórico")
        self.pg.fill("#ch-txt", "Quanto deu?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(RESPOSTA)
        self.assertEqual(self.app.pedidos[0][3]["anexo"]["tipo"], "image/jpeg")
        # o Voltar do celular fecha a câmera
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.pg.wait_for_selector("#camera")
        self.pg.go_back()
        self.pg.wait_for_function("() => !document.querySelector('#camera')")
        self.assertEqual(self.pg.locator("#ch-txt").count(), 1)
        self.assertEqual(self.erros, [])

    def test_sem_camera_escolhe_a_foto(self):
        self.publicar_app()
        self.pg = self.nav.new_page(viewport={"width": 390, "height": 844})
        self.pg.set_default_timeout(8000)
        self.addCleanup(self.pg.close)
        self.pg.add_init_script("Object.defineProperty(navigator, 'mediaDevices', { value: undefined })")
        self.pg.goto(self.url)
        self.pg.wait_for_selector('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.pg.wait_for_selector("#camera .cam-msg")
        self.assertIn("Dá para tirar a foto pelo celular e escolher.", self.texto("#camera .cam-msg p"))
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('#camera [data-a="cam-galeria"]')
        self.assertEqual(self.pg.locator("#camera").count(), 0)
        fc.value.set_files(files=[{"name": "nota.jpg", "mimeType": "image/jpeg", "buffer": b"\xff\xd8\xff\xe0foto"}])
        self.pg.wait_for_selector(".ch-prev")
        self.assertEqual(self.texto(".ch-prev span"), "nota.jpg")

    def test_anexar_tirar_foto_escolher_fotos_ou_arquivo(self):
        """1.1.0: um botão só (Anexar) abre Tirar foto, Escolher fotos (a galeria) e Escolher arquivo (foto ou PDF)."""
        self.abrir_conversa()
        self.assertEqual(self.pg.locator(".ch-menu").count(), 0)
        self.pg.click('[data-a="ch-menu"]')
        self.assertEqual(self.pg.locator(".ch-menu .ch-op").all_inner_texts(), ["Tirar foto", "Escolher fotos", "Escolher arquivo"])
        self.assertEqual(self.pg.locator(".ch-menu .ch-op svg").count(), 3, "cada opção com o seu ícone")
        self.assertEqual(self.pg.get_attribute("#ch-galeria", "accept"), "image/*")
        self.assertIsNone(self.pg.get_attribute("#ch-galeria", "capture"), "a galeria, não a câmera")
        self.assertEqual(self.pg.get_attribute("#ch-arquivo", "accept"), "image/*,application/pdf")
        larg = self.pg.evaluate("[...document.querySelectorAll('.ch-barra .ch-bt')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertTrue(all(w == 46 for w in larg), f"os botões redondos do mesmo tamanho ({larg})")
        self.pg.screenshot(path=os.path.join(S.DATA_DIR, "anexar.png"))
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-galeria"]')
        self.assertEqual(self.pg.locator(".ch-menu").count(), 0, "escolher fecha o menu")
        fc.value.set_files(files=[{"name": "recibo.jpg", "mimeType": "image/jpeg", "buffer": b"\xff\xd8\xff\xe0foto"}])
        self.pg.wait_for_selector(".ch-prev")
        self.assertEqual(self.texto(".ch-prev span"), "recibo.jpg")
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-menu"]')
        self.assertEqual(self.pg.locator(".ch-menu").count(), 0, "o mesmo botão fecha o menu")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))

    def test_perguntas_prontas(self):
        """1.1.0: as perguntas da conversa vazia viram da pessoa (Editar perguntas, no aparelho) e o ✨ abre a qualquer momento."""
        self.abrir_conversa()
        self.pg.wait_for_selector('[data-a="ch-ed-abrir"]')
        self.pg.click('[data-a="ch-ed-abrir"]')
        # 1.61.1 (o dono: "quando clico em editar perguntas ele vai lá para o final; não deveria abrir no começo?")
        self.assertGreaterEqual(self.pg.evaluate("document.querySelector('.ch-ed').getBoundingClientRect().top - document.querySelector('#app > .cab').getBoundingClientRect().bottom"), 0,
                                "abre no começo, embaixo do alto da tela")
        lin = ".ch-ed-lin:not(.ch-ed-modelo) > .ch-ed-txt"
        self.assertEqual(self.pg.locator(lin).evaluate_all('els => els.map(e => e.value)'), G6)
        # 1.10.0: os modelos: as outras perguntas dos apps ligados (aqui só o GerencIA) e as de todos os apps
        self.assertEqual(self.pg.locator(".ch-ed-modelo > span:first-child").all_inner_texts(), ["Resume o meu dia", "O que eu tenho para fazer hoje?", "O que vence nos próximos dias, em todos os apps?",
                                                                                                "Faz uma análise da casa: como estamos?", "O que piorou neste mês?"])  # 1.124.0: as análises
        self.pg.click('.ch-ed-modelo >> nth=0')
        self.assertEqual(self.pg.locator(lin).evaluate_all('els => els.map(e => e.value)')[-1], "Resume o meu dia", "um toque põe o modelo na lista")
        self.assertEqual(self.pg.locator(".ch-ed-modelo").count(), 4)  # 1.124.0: + as duas análises
        self.pg.click('[data-a="ch-ed-tirar"] >> nth=6')
        self.pg.click('[data-a="ch-ed-tirar"] >> nth=0')
        self.pg.fill("#ch-ed-txt", "Quanto sobrou no mês?")
        self.pg.click('[data-a="ch-ed-add"]')
        self.assertEqual(self.pg.input_value("#ch-ed-txt"), "", "Adicionar limpa a caixa")
        self.pg.fill("#ch-ed-txt", "Qual a maior despesa?")
        self.pg.press("#ch-ed-txt", "Enter")
        self.assertEqual(self.pg.locator(lin).evaluate_all('els => els.map(e => e.value)'), G6[1:] + ["Quanto sobrou no mês?", "Qual a maior despesa?"])
        larg = self.pg.evaluate("[...document.querySelectorAll('.ch-ed-bts .btn')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertEqual(len(set(larg)), 1, f"Padrão e Pronto do mesmo tamanho ({larg})")
        self.pg.screenshot(path=os.path.join(S.DATA_DIR, "perguntas.png"))
        self.pg.click('[data-a="ch-ed-pronto"]')
        self.assertEqual(self.pg.locator(".ch-sug .chip").all_inner_texts(), G6[1:] + ["Quanto sobrou no mês?", "Qual a maior despesa?"])
        self.recarregar()
        self.pg.wait_for_selector(".ch-sug .chip")
        self.assertEqual(self.pg.locator(".ch-sug .chip").count(), 7, "guardadas no aparelho")
        # com a conversa andando: o ✨ ao lado da caixa abre as mesmas
        self.assertEqual(self.pg.locator('[data-a="ch-rapidas"]').count(), 0, "vazia: as perguntas já estão à vista")
        self.pg.click('[data-a="ch-sug"] >> nth=5')
        self.pg.wait_for_selector(RESPOSTA)
        self.assertEqual(self.app.pedidos[-1][3]["texto"], "Quanto sobrou no mês?")
        self.pg.click('[data-a="ch-rapidas"]')
        self.assertEqual(self.pg.locator(".ch-rapidas .chip").count(), 7)
        self.assertEqual(self.pg.get_attribute('[data-a="ch-rapidas"]', "aria-expanded"), "true")

        self.pg.click('.ch-rapidas [data-a="ch-sug"] >> nth=2')
        self.pg.wait_for_function("() => document.querySelectorAll('.ch-msg.eu').length === 2")
        self.assertEqual(self.pg.locator(".ch-rapidas").count(), 0, "perguntar fecha as perguntas")
        # Padrão volta às dos apps
        self.pg.click('[data-a="ch-rapidas"]')
        self.pg.click('.ch-rapidas [data-a="ch-ed-abrir"]')
        self.pg.click('[data-a="ch-ed-padrao"]')
        self.pg.click('[data-a="ch-ed-pronto"]')
        self.assertEqual(self.pg.locator(".ch-rapidas .chip").all_inner_texts(), G6)
        self.assertIsNone(self.pg.evaluate("localStorage.getItem('correria-perguntas')"), "as dos apps: nada guardado")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.assertEqual(self.erros, [])


    def test_mudar_uma_pergunta(self):
        """1.12.0: em Editar perguntas, um toque numa pergunta muda o texto dela (o Enter só termina); o Pronto guarda como
        ficou e uma apagada até ficar vazia sai."""
        self.abrir_conversa()
        self.pg.click('[data-a="ch-ed-abrir"]')
        # 1.31.4: sair e voltar para a Conversa: ela abre no chat, sem o Editar perguntas que ficou aberto
        self.pg.locator("[data-a='mais']").first.click()
        self.pg.wait_for_selector("[data-a='tela-rondas'], [data-a='tela-config']")
        self.pg.go_back()
        self.pg.wait_for_selector('[data-a="ch-ed-abrir"]')
        self.assertEqual(self.pg.locator('[data-a="ch-ed-pronto"]').count(), 0, "a Conversa abre no chat")
        self.pg.click('[data-a="ch-ed-abrir"]')
        q = ".ch-ed-lin:not(.ch-ed-modelo) > .ch-ed-txt"
        self.pg.locator(q).nth(1).fill(G6[1] + " Hoje")
        self.pg.locator(q).nth(1).press("Enter")
        self.assertEqual(self.pg.locator(q).nth(1).input_value(), G6[1] + " Hoje", "o Enter não quebra a linha")
        self.assertFalse(self.pg.evaluate("document.activeElement.classList.contains('ch-ed-txt')"), "o Enter termina")
        self.pg.locator(q).nth(2).fill("")
        self.pg.click('[data-a="ch-ed-pronto"]')
        self.assertEqual(self.pg.locator(".ch-sug .chip").all_inner_texts(), [G6[0], G6[1] + " Hoje"] + G6[3:])
        self.assertEqual(self.erros, [])

    def test_recolher_as_perguntas(self):
        """1.11.0: em Editar perguntas, Perguntas prontas e Mais perguntas fecham num toque no título (a seta no canto) e o
        aparelho lembra; de início, as duas abertas, com a contagem."""
        self.abrir_conversa()
        self.pg.click('[data-a="ch-ed-abrir"]')
        cabs = '[data-a="ch-ed-dobra"]'
        self.assertEqual([t.strip() for t in self.pg.locator(cabs).all_inner_texts()], ["Perguntas prontas (6)", "Mais perguntas (5)"])  # 1.124.0: + as duas análises
        self.assertEqual(self.pg.locator(f'{cabs}[aria-expanded="true"]').count(), 2, "de início, abertas")
        self.pg.click(f'{cabs}[data-v="mais"]')
        self.assertEqual(self.pg.get_attribute(f'{cabs}[data-v="mais"]', "aria-expanded"), "false")
        self.assertEqual(self.pg.locator(".ch-ed-modelo").count(), 0, "fechada, sem os modelos")
        self.assertEqual(self.pg.locator(".ch-ed-lin:not(.ch-ed-modelo)").count(), 6, "as prontas continuam")
        self.pg.click(f'{cabs}[data-v="prontas"]')
        self.assertEqual((self.pg.locator(".ch-ed-lin").count(), self.pg.locator("#ch-ed-txt").count()), (0, 0), "as duas fechadas")
        self.assertEqual(self.pg.locator(".ch-ed-bts .btn").count(), 2, "Padrão e Pronto ficam")
        girada = self.pg.evaluate("getComputedStyle(document.querySelector('[data-v=\"mais\"] .dobra-ic')).transform")
        self.assertEqual(girada, "none", "fechada, a seta deitada")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.recarregar()
        self.pg.wait_for_selector('[data-a="ch-ed-abrir"]')
        self.pg.click('[data-a="ch-ed-abrir"]')
        self.assertEqual(self.pg.locator(f'{cabs}[aria-expanded="false"]').count(), 2, "o aparelho lembra")
        self.pg.click(f'{cabs}[data-v="prontas"]')
        self.pg.click(f'{cabs}[data-v="mais"]')
        self.assertEqual((self.pg.locator(".ch-ed-lin:not(.ch-ed-modelo)").count(), self.pg.locator(".ch-ed-modelo").count()), (6, 5))
        # 1.158.0 (o dono: "se tem expandir, o abrir tudo e fechar DEVE APARECER SEMPRE"): aqui também
        for nome, abertas in (("Fechar tudo", 0), ("Abrir tudo", 2)):
            self.pg.wait_for_selector(f".ch-ed .dobrar-tudo >> text={nome}")
            self.pg.click(".ch-ed .dobrar-tudo")
            self.pg.wait_for_function("([s, n]) => document.querySelectorAll(s).length === n", arg=[f'{cabs}[aria-expanded="true"]', abertas])

    def test_mandar_uma_foto(self):
        self.abrir_conversa()
        self.pg.click('[data-a="ch-menu"]')
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-anexar"]')
        fc.value.set_files(files=[{"name": "nota.jpg", "mimeType": "image/jpeg", "buffer": b"\xff\xd8\xff\xe0foto"}])
        self.pg.wait_for_selector(".ch-prev")
        self.assertEqual(self.texto(".ch-prev span"), "nota.jpg")
        self.pg.fill("#ch-txt", "Quanto deu?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(RESPOSTA)
        c = self.app.pedidos[0][3]
        self.assertEqual((c["texto"], c["anexo"]["tipo"], c["anexo"]["nome"]), ("Quanto deu?", "image/jpeg", "nota.jpg"))
        self.assertEqual(self.texto(".ch-msg.eu .ch-anexo"), "nota.jpg")
        self.assertEqual(self.pg.locator(".ch-prev").count(), 0)

    def test_voltar_do_celular_volta_um_passo(self):
        self.abrir_conversa()
        self.opcoes()
        self.assertEqual(self.texto(".voltar"), "Mais")
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")
        self.pg.click('.mais-menu [data-a="sobre"]')
        self.pg.wait_for_selector(".sobre-topo")
        self.assertEqual(self.texto(".voltar"), "Mais")
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")
        self.assertEqual(self.texto(".voltar"), "Conversa")
        self.pg.go_back()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes()
        self.pg.click('[data-a="voltar"]')
        self.pg.wait_for_selector(".mais-menu")
        self.pg.click('[data-a="voltar"]')
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.evaluate("history.state"), None)

    # ---- Sobre
    def test_sobre(self):
        self.abrir()
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="sobre"]')
        self.pg.wait_for_selector(".sobre-topo")
        self.assertEqual(self.texto(".sb-nome"), "CorrerIA Code")
        apps = self.pg.locator(".sb-app b").all_inner_texts()
        self.assertEqual([a.split("\n")[0].replace("Este app · v" + S.VERSAO, "").strip() for a in apps],
                         ["CronologIA", "ResolvIA", "GerencIA", "InventarIA", "EconomIA", "MemorIA", "OdisseIA", "CorrerIA"])
        self.assertEqual(self.texto(".sb-app.aqui .sb-aqui"), "Este app · v" + S.VERSAO)
        self.assertEqual(self.pg.locator(".sb-app.aqui .mb > span").inner_text().strip(), "Pergunte e peça a qualquer app, na Conversa ou no WhatsApp.",
                         "0.7.2: o chat com qualquer app, não só o WhatsApp")
        self.assertEqual(self.pg.get_attribute(".sb-app.aqui", "href"), "https://github.com/diegozapella63/CorrerIA-ha")
        self.assertEqual(self.pg.get_attribute(".sb-github", "target"), "_blank")
        # 1.160.4: os cartões do Sobre fecham pelo título, com a seta e o Fechar tudo no alto. 1.166.0: são três, com as Novidades da versão
        self.pg.wait_for_selector("#novidades")
        self.assertEqual((self.pg.locator("#app .card > .rot[aria-expanded=true]").count(), self.texto("#app .dobrar-tudo")), (3, "Fechar tudo"))
        titulo = "#app .card:has(.sb-txt) > .rot"
        self.pg.click(titulo)
        self.assertFalse(self.pg.locator(".sb-txt").is_visible())
        self.pg.click(titulo)
        self.assertTrue(self.pg.locator(".sb-txt").is_visible())
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")

    def test_ultimas_mensagens(self):
        """0.15.0: as Últimas mensagens ficam na aba WhatsApp; o que as IAs conectadas mudaram, na aba MCP."""
        S.salvar_config({"whatsapp": True})
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.pg.locator("#mensagens").count(), 0, "não fica mais em Apps")
        self.pg.click('.abas [data-v="whatsapp"]')
        ids = self.pg.evaluate("[...document.querySelectorAll('.card')].map(c => c.id)")
        self.assertEqual(ids[-2:], ["pessoas", "mensagens"], "depois de Quem conversa")
        self.assertEqual(self.texto("#mensagens .vazio"), "Nenhuma mensagem.")
        S.registrar("bloqueada", "Desconhecido", "Olá")
        S.registrar("recebida", "Ana", "Quanto gastei?")
        S.registrar("enviada", "Ana", "Você gastou *R$ 123,45*.")
        S.registrar("erro", "WhatsApp", "O token venceu.")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector("#mensagens .msg")
        linhas = self.pg.evaluate("[...document.querySelectorAll('#mensagens .msg')].map(m => [m.className.replace('msg ', ''), m.querySelector('b').textContent, m.querySelector('p').textContent])")
        self.assertEqual(linhas, [["erro", "WhatsApp", "O token venceu."], ["enviada", "Ana", "Você gastou *R$ 123,45*."],
                                  ["recebida", "Ana", "Quanto gastei?"], ["bloqueada", "Desconhecido · sem cadastro", "Olá"]])
        S.registrar("mcp", "Claude · Ana", "Lançado: Feira · R$ 12", "GerencIA", canal="mcp")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_timeout(200)
        self.assertEqual(self.pg.locator("#mensagens .msg").count(), 4, "a mudança de uma IA não entra nas mensagens do WhatsApp")
        self.pg.click('#mensagens [data-a="limpar"]')
        self.aviso("Mensagens apagadas")
        self.assertEqual(self.texto("#mensagens .vazio"), "Nenhuma mensagem.")
        self.pg.click('.abas [data-v="mcp"]')
        self.assertEqual(self.pg.locator("#mudancas").count(), 0, "0.16.3: com o conector desligado, nada dele (as Últimas mudanças dependem dele)")
        S.salvar_config({"mcp": True})
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector("#mcp .sub-box #mudancas")
        self.assertEqual(self.texto("#mcp .sub-box #mudancas summary"), "Últimas mudanças (1)", "0.16.3: no quadro do Conector MCP, embaixo de Ligar o conector")
        self.assertFalse(self.pg.evaluate("document.querySelector('#mudancas').open"), "0.17.0: recolhidas de início")
        self.pg.click("#mudancas summary")
        self.assertEqual(self.pg.locator("section#mudancas").count(), 0, "sem um cartão à parte")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#mcp .sub-box .msg')].map(m => [m.querySelector('b').textContent, m.querySelector('p').textContent])"),
                         [["Claude · Ana", "Lançado: Feira · R$ 12 · GerencIA"]])
        self.pg.click('#mcp [data-a="limpar"]')
        self.aviso("Mudanças apagadas")
        self.assertEqual(self.texto("#mcp .sub-box .vazio"), "Nenhuma mudança.")
        S.salvar_config({"mcp": False})

    def test_tudo_pronto(self):
        self.publicar_app()
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": "segredo-do-app-123", "endereco": "casa-exemplo.duckdns.org:8443"})
        S.salvar_pessoa("person.ana", ANA)
        S.ESTADO["verificado_em"] = S.agora_iso()
        with mock.patch.object(S, "certificado", return_value=("/ssl/fullchain.pem", "/ssl/privkey.pem")):
            self.abrir()
            self.opcoes("whatsapp")
            self.assertEqual(self.pg.locator(".sync").count(), 0, "0.16.1: o estado fica só no cartão do WhatsApp")
            self.assertIn("Áudios do WhatsApp viram texto pelo Fala simulada (teste).", self.pg.locator("#whatsapp .status").all_inner_texts(),
                          "0.15.0: o áudio na aba do WhatsApp, escrito por extenso")
            self.assertIn("Certificado fullchain.pem · porta 8443", self.texto("#webhook"))
            self.assertRegex(self.texto("#webhook"), r"A Meta confirmou o endereço hoje às \d\d:\d\d\.")

    def test_a_csp_nao_recusa_nada(self):
        """A CSP do app valendo (os outros testes abrem sem ela, sem_csp): a Conversa, o Mais e cada aba das Configurações
        abrem sem nenhum script, estilo ou pedido recusado (o securitypolicyviolation) e sem erro na página."""
        self.publicar_app()
        pg = self.nav.new_page(viewport={"width": 390, "height": 844}, bypass_csp=False)
        self.addCleanup(pg.close)
        pg.set_default_timeout(8000)
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and "Content Security Policy" in m.text and erros.append(m.text))
        pg.add_init_script("window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI), true)")
        r = pg.goto(self.url)
        self.assertIn("script-src 'self'", r.headers.get("content-security-policy", ""), "a página tem a CSP")
        pg.wait_for_selector("#ch-txt")
        self.pg = pg
        self.opcoes()
        abas = pg.eval_on_selector_all(".abas [data-v]", "bs => bs.map((b) => b.dataset.v)")
        self.assertGreaterEqual(len(abas), 4)
        for aba in abas:
            pg.click(f'.abas [data-v="{aba}"]')
            pg.wait_for_selector(f'.abas [data-v="{aba}"].on')
        self.assertEqual(pg.evaluate("window.__csp"), [], "nada recusado pela CSP")
        self.assertEqual(erros, [], "nenhum erro na página")

    def test_tema_claro_e_escuro(self):
        self.abrir("light")
        self.assertEqual(self.pg.evaluate("document.documentElement.dataset.theme"), "light")
        fundo_claro = self.pg.evaluate("getComputedStyle(document.body).backgroundColor")
        self.pg.emulate_media(color_scheme="dark")
        self.pg.wait_for_function("document.documentElement.dataset.theme === 'dark'")
        self.assertNotEqual(self.pg.evaluate("getComputedStyle(document.body).backgroundColor"), fundo_claro, "troca na hora")

    def test_mais_menu_configuracoes_e_sobre_no_fim(self):
        """1.0.0: como nos outros apps, o Mais (três pontos) é um menu: Configurações e, por último, o Sobre, à parte."""
        self.abrir()
        self.assertEqual(self.pg.locator('.cab-bts [data-a="mais"] circle').count(), 3, "os três pontos")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.wait_for_selector(".mais-menu")
        self.assertEqual(self.texto(".cab-tela h1"), "Mais")
        # 1.91.0 (o dono: "quando eu clico em mais, ele some o cabeçalho do correria, nunca deve sumir"): o alto do app
        # (o ícone e o nome, como na Conversa) também no Mais, com o título e o ícone dele
        self.assertTrue(self.pg.locator(".cab-sub .eyebrow .brand").is_visible(), "o ícone e o nome do app no Mais")
        self.assertEqual(self.pg.locator(".cab-sub h1 .tela-ic").count(), 1, "o título com o ícone")
        self.assertEqual([t.strip() for t in self.pg.locator(".mais-menu .linha-t b").all_inner_texts()], ["Gráficos", "Quadros", "Configurações", "Sobre"], "1.52.0: o Agora primeiro")
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.wait_for_selector(".abas")
        self.assertEqual(self.pg.locator('#app [data-a="sobre"]').count(), 0, "o Sobre não fica dentro de Configurações")

    def test_dados_onde_ficam(self):
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": "segredo-do-app-123"})
        self.abrir()
        self.opcoes("dados")
        t = self.texto("#onde")
        # 1.158.0: só a pasta, como nos outros apps (a lista de arquivos ficou para trás)
        self.assertEqual([x.strip() for x in t.split("\n") if x.strip()], ["Onde ficam os dados", "Na pasta /data do app, que entra no backup do Home Assistant.",
                                                                           "A Memória da IA é de todos os apps e fica na pasta share (share/familia/memoria_ia.json)."])
        self.assertNotIn(TOKEN, self.pg.content(), "o token nunca vai para a tela")

    def test_aparencia_tema_no_aparelho_e_cor_da_casa(self):
        self.abrir("light")
        self.opcoes("aparencia")
        self.assertEqual(self.pg.locator(".temas button").all_inner_texts(), ["Sistema", "Claro", "Escuro"])
        self.assertEqual(self.texto(".temas .on"), "Sistema", "começa em Sistema")
        # 1.14.1: os textos de cima iguais aos dos outros apps
        self.assertEqual(self.texto("#tema .lead"), "Cada aparelho guarda a sua escolha. Sistema segue o do Home Assistant.")
        self.assertEqual(self.texto("#cor .lead"), "Vale para todos os aparelhos.")
        self.assertEqual(self.pg.evaluate("document.documentElement.dataset.theme"), "light")
        self.pg.click('.temas [data-v="escuro"]')
        self.assertEqual(self.pg.evaluate("document.documentElement.dataset.theme"), "dark")
        nomes = [t.strip() for t in self.pg.locator(".cores .tsw span").all_inner_texts()]
        self.assertEqual(nomes, ["Vermelho", "Coral", "Laranja", "Ouro", "Verde", "Menta", "Turquesa", "Azul", "Índigo", "Lilás", "Rosa", "Grafite"])
        dia = self.pg.evaluate("""() => { const L = ['vermelho','coral','laranja','ouro','verde','menta','turquesa','azul','indigo','lilas','rosa'], d = new Date();
            return L[Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 864e5) % 11]; }""")
        self.assertEqual(self.pg.get_attribute('.sw[data-a="cor-dia"]', "aria-checked"), "true", "Cor do dia ligada de início")
        self.assertEqual(self.pg.get_attribute(".cores .tsw.on", "data-v"), dia, "a cor do dia, a mesma de todos os apps")
        outra = "azul" if dia != "azul" else "verde"
        self.pg.click(f'.cores [data-v="{outra}"]')
        self.aviso("Cor do app: " + ("Azul" if outra == "azul" else "Verde"))
        self.assertEqual(self.pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()"), "#62B5FF" if outra == "azul" else "#8BD45F")
        c = S.ler_config()
        self.assertEqual((c["cor"], c["cor_dia"]), (outra, False), "a cor vale para a casa toda (no servidor)")
        self.assertEqual(self.pg.get_attribute('.sw[data-a="cor-dia"]', "aria-checked"), "false", "escolher uma cor desliga a Cor do dia")
        # outro aparelho: a cor da casa; o tema, o dele (Sistema)
        outro = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme="light")
        outro.set_default_timeout(8000)
        self.addCleanup(outro.close)
        outro.goto(self.url)
        outro.wait_for_selector("#ch-txt")
        self.assertEqual(outro.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()"), "#62B5FF" if outra == "azul" else "#8BD45F")
        self.assertEqual(outro.evaluate("document.documentElement.dataset.theme"), "light")
        self.pg.click('.sw[data-a="cor-dia"]')
        self.aviso("Cor do dia ligada")
        self.assertTrue(S.ler_config()["cor_dia"])
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_apagar_as_conversas_velhas(self):
        """1.7.0: Configurações › Opções › Conversas: as paradas há mais de 7, 30 ou 90 dias (30 de início) saem sozinhas, ou
        nunca; os quatro do mesmo tamanho, em duas linhas. 1.159.0: e o Outro, embaixo (o tests/test_outro.py)."""
        self.abrir()
        self.opcoes()
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#conversas-velhas")
        self.assertEqual(self.texto("#conversas-velhas h2"), "Conversas")
        chips = [t.strip() for t in self.pg.locator("#conversas-velhas .chip").all_inner_texts()]
        self.assertEqual(chips, ["7 dias", "30 dias", "90 dias", "Sempre", "Outro"])
        self.assertEqual(self.texto("#conversas-velhas .campo > b"), "Guardar as conversas por")
        self.assertEqual(self.texto('#conversas-velhas .chip[aria-checked="true"]'), "30 dias", "30 de início")
        self.pg.click('#conversas-velhas [data-v="0"]')
        self.pg.wait_for_selector('#conversas-velhas [data-v="0"][aria-checked="true"]')
        self.assertEqual(S.ler_config()["apagar_dias"], 0)
        self.pg.click('#conversas-velhas [data-v="7"]')
        self.pg.wait_for_selector('#conversas-velhas [data-v="7"][aria-checked="true"]')
        self.assertEqual(S.ler_config()["apagar_dias"], 7)
        caixas = self.pg.evaluate("[...document.querySelectorAll('#conversas-velhas .chip')].map(b => { const r = b.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
        self.assertEqual(len(set(map(tuple, caixas[:4]))), 1, f"os quatro do mesmo tamanho ({caixas})")
        S.salvar_config({"apagar_dias": 30})

    def test_o_fundo_e_os_cartoes_do_tema_do_home_assistant(self):
        """1.9.0: o fundo e os cartões são os do tema do Home Assistant (hatema.js, o mesmo arquivo em todos os apps), para
        todos os apps terem o mesmo fundo. Dentro de um Home Assistant de mentira (a mesma origem, como no Ingress), com um
        tema dele, claro e depois escuro com o app aberto: o fundo e o cartão dele. Sozinho, os do tema padrão."""
        ha = """<!doctype html><html style="--primary-background-color:#eef3fb;--card-background-color:#fcfdff"><body style="margin:0">
<home-assistant></home-assistant><iframe id="app" src="/app/" style="position:fixed;inset:0;width:100%;height:100%;border:0"></iframe>
<script>document.querySelector("home-assistant").hass = { themes: { darkMode: false } };
window.modo = (dark, bg, card) => { document.querySelector("home-assistant").hass = { themes: { darkMode: dark } };
  document.documentElement.style.setProperty("--primary-background-color", bg); document.documentElement.style.setProperty("--card-background-color", card); };</script></body></html>"""
        base = self.url.rstrip("/")

        def servir(route):
            u = route.request.url
            if u.rstrip("/") == "http://ha.test":
                route.fulfill(body=ha, content_type="text/html")
            elif u.startswith("http://ha.test/app/"):
                route.fulfill(response=route.fetch(url=base + "/" + u[len("http://ha.test/app/"):]))  # como o Ingress
            else:
                route.fulfill(status=404, body="")

        cores = "() => ['--ha-bg-light', '--ha-card-light', '--ha-bg-dark', '--ha-card-dark'].map((v) => document.documentElement.style.getPropertyValue(v))"
        fundo = "() => getComputedStyle(document.body).backgroundColor"
        cartao = "() => { const d = document.createElement('div'); d.style.background = 'var(--card)'; document.body.append(d); const c = getComputedStyle(d).backgroundColor; d.remove(); return c; }"
        ctx = self.nav.new_context(viewport={"width": 390, "height": 844}, color_scheme="light")
        ctx.set_default_timeout(8000)
        self.addCleanup(ctx.close)
        ctx.route("http://ha.test/**", servir)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: self.erros.append(str(e)))
        pg.goto("http://ha.test/")
        fr = pg.frames[1]
        fr.wait_for_selector("#ch-txt")
        pg.wait_for_timeout(500)
        self.assertEqual(fr.evaluate("() => window.__haTema.doHA"), "light")
        self.assertEqual(fr.evaluate(cores), ["#eef3fb", "#fcfdff", "#111111", "#1c1c1c"])
        self.assertEqual(fr.evaluate("() => document.documentElement.dataset.theme"), "light", "o claro do Home Assistant")
        self.assertEqual(fr.evaluate(fundo), "rgb(238, 243, 251)", "o fundo do tema claro")
        self.assertEqual(fr.evaluate(cartao), "rgb(252, 253, 255)", "o cartão do tema claro")
        pg.emulate_media(color_scheme="dark")
        pg.evaluate("() => window.modo(true, '#0d1a26', '#172636')")
        # o app confere o modo do Home Assistant a cada 2 s: espera ele trocar (no GitHub, com a máquina mais lenta, 900 ms não bastavam)
        fr.wait_for_function("() => document.documentElement.dataset.theme === 'dark' && window.__haTema.doHA === 'dark'", timeout=5000)
        self.assertEqual(fr.evaluate("() => window.__haTema.doHA"), "dark")
        self.assertEqual(fr.evaluate(cores), ["#fafafa", "#ffffff", "#0d1a26", "#172636"])
        self.assertEqual(fr.evaluate(fundo), "rgb(13, 26, 38)", "o fundo do tema escuro")
        self.assertEqual(fr.evaluate(cartao), "rgb(23, 38, 54)", "o cartão do tema escuro")
        # sozinho (fora do Home Assistant): as cores do tema padrão do Home Assistant
        for tema, f, c in (("light", "rgb(250, 250, 250)", "rgb(255, 255, 255)"), ("dark", "rgb(17, 17, 17)", "rgb(28, 28, 28)")):
            p2 = self.nav.new_page(viewport={"width": 390, "height": 844}, color_scheme=tema)
            p2.set_default_timeout(8000)
            self.addCleanup(p2.close)
            p2.goto(self.url)
            p2.wait_for_selector("#ch-txt")
            self.assertIsNone(p2.evaluate("() => window.__haTema.doHA"), tema)
            self.assertEqual((p2.evaluate(fundo), p2.evaluate(cartao)), (f, c), tema)

    def test_1_62_rondas_e_conversas_na_lateral(self):
        """1.62.0 (o dono: "o ronda que é para deixar na lateral em telas grandes é esse aqui"; "não seria interessante em
        telas grandes criar 2 colunas"; "em tela cheia o apagar todas abriu a tela de conversas… só perguntar se quer apagar,
        e o campo de procurar nas conversas deve estar direto no [bloco] da esquerda"): no computador, as Rondas na lateral
        abrem a escolha da ronda, em duas colunas; o Apagar todas pergunta ali mesmo; a busca das conversas fica na lateral."""
        from tests.test_rondas import AppDaRonda, ferr, COM_COMODO
        for app, nome, lista, resp in (
                ("resolvia", "ResolvIA", [ferr("tarefas", COM_COMODO)], {"tarefas": "1 tarefa: Trocar a lâmpada (hoje)."}),
                ("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                 {"resumo": {"comodos": [{"nome": "Sala"}, {"nome": "Cozinha"}], "opcoes": {"consumiveis": False}}, "buscar_itens": "2 itens."})):
            a = AppDaRonda(nome, lista, resp)
            self.addCleanup(a.fechar)
            a.publicar(S.SHARE_DIR, app)
        self.addCleanup(S._gravar_tela, "_", [])
        self.abrir()
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.wait_for_selector("#lado .side-nav")
        for n, t in enumerate(("lâmpada da sala", "itens da cozinha"), 1):
            # a resposta da Nova conversa limpa a caixa e põe o foco nela (60 ms depois): escrever antes perdia o texto
            with self.pg.expect_response(lambda r: "/api/conversa/nova" in r.url):
                self.pg.click('#lado [data-a="ch-nova"]')
            self.pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'ch-txt'")
            self.pg.fill("#ch-txt", t)
            self.pg.press("#ch-txt", "Enter")
            self.pg.wait_for_function("(t) => [...document.querySelectorAll('#lado .sl-nome')].some(e => e.textContent === t)", arg=t)
            # 1.74.1 (o dono: "a opção de busca aqui deve estar sempre visivel"): já com uma conversa só
            self.assertEqual(self.pg.locator("#lado #busca-conv").count(), 1, f"o Procurar com {n} conversa(s)")
        # a busca na lateral, sem a tela das Conversas
        self.assertEqual(self.pg.locator("#lado #busca-conv").count(), 1, "o campo de procurar na lateral")
        self.pg.fill("#lado #busca-conv", "cozinha")
        self.pg.wait_for_function("document.querySelectorAll('#lado .side-conv').length === 1")
        self.assertEqual(self.texto("#lado .side-conv .sl-nome"), "itens da cozinha")
        self.pg.click('#lado [data-a="busca-limpar"]')
        self.pg.wait_for_function("document.querySelectorAll('#lado .side-conv').length === 2")
        # o Apagar todas pergunta ali mesmo; o Cancelar volta
        self.pg.click('#lado [data-a="conv-todas-lado"]')
        self.pg.wait_for_selector("#lado .side-conf")
        self.assertEqual(self.pg.locator("#ch-txt").count(), 1, "continua na Conversa")
        self.assertEqual(self.texto("#lado .side-conf p"), "Apagar as 2 conversas?")
        self.pg.click('#lado [data-a="lado-todas-nao"]')
        self.assertEqual(self.pg.locator("#lado .side-conf").count(), 0)
        self.pg.click('#lado [data-a="conv-todas-lado"]')
        self.pg.click('#lado .side-conf [data-a="conv-apagar-todas"]')
        self.pg.wait_for_selector("#lado .side-vazio")
        # as Rondas da lateral: a escolha da ronda, em duas colunas, sem o Voltar
        self.pg.click('#lado [data-a="rondas-lado"]')
        self.pg.wait_for_selector(".ch-ronda-onde .btn")
        self.assertEqual(self.texto('#lado .side-link[aria-current="page"]'), "Roteiros")  # 1.137.1: antes Minhas rondas
        self.assertEqual((self.texto("h1"), self.pg.locator(".cab-tela .voltar").count()), ("Roteiros", 0))  # 1.73.0
        # 1.91.0 (o dono: "minhas rondas perdeu icone, não aparece cabeçalho"): o ícone no título e o alto da tela (no
        # computador, o «Olá» e o Adicionar; o ícone e o nome do app ficam na barra lateral)
        self.assertEqual(self.pg.locator(".cab-sub h1 .tela-ic").count(), 1, "o ícone de Minhas rondas")
        self.assertEqual(self.pg.locator(".cab-sub .eyebrow").count(), 1, "o alto da tela")
        # 1.63.1 (o dono: "quando uma ronda usar cômodos ela fica em uma coluna só, caso contrário pode usar duas colunas")
        esc = self.pg.locator(".ch-ronda-esc.tela").bounding_box()
        com = self.pg.locator(".ch-ronda-esc.tela > .ch-ronda-op.com-onde")
        for i in range(com.count()):
            self.assertAlmostEqual(com.nth(i).bounding_box()["width"], esc["width"], delta=1, msg="a ronda com cômodos na largura toda")
        sem = self.pg.locator(".ch-ronda-esc.tela > .ch-ronda-op:not(.com-onde)")
        if sem.count() > 1:
            a, b = sem.nth(0).bounding_box(), sem.nth(1).bounding_box()
            self.assertEqual((round(a["y"]), round(a["width"])), (round(b["y"]), round(b["width"])), "as sem cômodo em duas colunas, do mesmo tamanho")
            # 1.63.4 (o dono: "a borda do card da direita do mesmo tamanho do da esquerda… respeitando quem é maior")
            self.assertEqual(round(a["height"]), round(b["height"]), "as duas da linha com a altura da maior")
            # 1.137.1 (o dono: "não deve ficar ancorado embaixo, deve ficar anchorado em cima, só aumentando a borda mesmo"):
            # nas duas, o Começar fica logo depois do texto; no cartão mais baixo, só a borda estica
            vaos = sem.evaluate_all("""els => els.slice(0, 2).map(c => { const o = c.querySelector('.ch-ronda-onde, .ch-ed-nova'),
                a = o && o.previousElementSibling; return o && a ? Math.round(o.getBoundingClientRect().top - a.getBoundingClientRect().bottom) : null; })""")
            self.assertEqual(vaos[0], vaos[1], "o mesmo vão entre o texto e o Começar nas duas")
            self.assertLess(vaos[0], 30, "o Começar logo depois do texto, não embaixo do cartão")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-rondas-lateral.png"), full_page=True)
        self.pg.click('.ch-ronda-onde .btn >> text=Sala')
        self.pg.wait_for_selector(".ch-ronda")
        self.assertEqual(self.texto('#lado .side-link[aria-current="page"]'), "Conversa")

    def test_no_computador_a_barra_lateral(self):
        """1.8.0: no computador (1000 px ou mais), a barra lateral da família em todas as telas: o app, Conversa e Mais, as
        conversas (a aberta marcada, a Nova conversa no +) e a versão; a Conversa com o resto da tela, as outras no meio. No
        celular, como antes."""
        self.publicar_app()
        self.abrir()
        self.pg.set_viewport_size({"width": 1280, "height": 800})
        self.pg.wait_for_selector("#lado .side-nav")
        self.assertEqual(self.texto("#lado .side-brand"), "CorrerIA")
        self.assertEqual([t.strip() for t in self.pg.locator("#lado .side-link").all_inner_texts()], ["Conversa", "Roteiros", "Gráficos", "Relatório", "Mais"])  # 1.110.0: as rondas acima dos Gráficos
        # 1.70.0 (o dono: "em modo tela cheia pode colocar os labels nos botões, isso vale para todos os apps"): a barra da
        # Conversa larga, com o nome em cada botão; no celular, só o ícone
        self.pg.wait_for_selector("#ch-pri")
        self.assertTrue(self.pg.locator("#ch-pri .ch-bt-n").is_visible(), "o nome do botão de enviar ou falar")
        self.assertIn(self.texto("#ch-pri"), ("Enviar", "Falar"))
        self.pg.set_viewport_size({"width": 390, "height": 800})
        self.assertFalse(self.pg.locator("#ch-pri .ch-bt-n").is_visible(), "no celular, só o ícone")
        self.pg.set_viewport_size({"width": 1280, "height": 800})
        self.assertEqual(self.texto('#lado .side-link[aria-current="page"]'), "Conversa")
        for bt in ("conversas", "ch-nova", "mais"):
            self.assertEqual(self.pg.locator(f'.cab-bts [data-a="{bt}"]').count(), 0, f"sem o {bt} no alto: está na lateral")
        self.pg.fill("#ch-txt", "quanto gastei?")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector("#lado .side-conv.on")
        self.assertEqual(self.texto("#lado .side-conv.on .sl-nome"), "quanto gastei?")
        lado, app, pe = (self.pg.locator(x).bounding_box() for x in ("#lado", "#app", ".ch-pe"))
        self.assertEqual((round(lado["x"]), round(lado["width"])), (0, 272), "a lateral na esquerda")
        self.assertEqual((round(app["x"]), round(app["x"] + app["width"])), (272, 1280), "a Conversa com o resto da tela")
        self.assertEqual((round(pe["x"]), round(pe["x"] + pe["width"])), (272, 1280), "a caixa de escrever também")
        self.assertIn("CorrerIA ", self.texto("#lado .side-foot"))
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-computador.png"))
        # Mais, Configurações e Sobre: no meio do resto da tela, com a lateral (o Mais marcado)
        self.pg.click('#lado [data-v="mais"]')
        self.pg.wait_for_selector(".mais-menu")
        self.assertEqual(self.texto('#lado .side-link[aria-current="page"]'), "Mais")
        # 1.68.0 (o dono: "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais"): no computador, o
        # Mais sem o que está na barra lateral (os Gráficos). 1.73.0 (o dono: "renomear para minhas rondas… a aba rondas, que é
        # onde configura as rondas"): a barra tem as Minhas rondas (a escolha) e o Mais, as Rondas (a configuração)
        lado = [t.strip() for t in self.pg.locator("#lado .side-nav .side-link span").all_inner_texts()]
        mais = [t.strip() for t in self.pg.locator(".mais-menu .linha-t b").all_inner_texts()]
        self.assertFalse(set(lado) & set(mais), f"{lado} {mais}")
        self.assertIn("Roteiros", lado)
        self.assertIn("Rondas", mais)
        self.assertEqual(mais[-2:], ["Configurações", "Sobre"])
        # o título longo de uma conversa não faz a barra lateral rolar para o lado
        self.assertLessEqual(self.pg.evaluate("document.getElementById('lado').scrollWidth - document.getElementById('lado').clientWidth"), 0)
        self.pg.click('.mais-menu [data-a="sobre"]')
        self.pg.wait_for_selector(".sobre-topo")
        app = self.pg.locator("#app").bounding_box()
        # 1.92.0 (o dono: "quero que a tela inteira se adeque a tela do notebook, igual o correria faz"): a largura toda
        self.assertEqual((round(app["width"]), round(app["x"] - 272), round(1280 - app["x"] - app["width"])), (1008, 0, 0), "a largura toda, sem sobrar os lados")
        self.pg.screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-computador-sobre.png"))
        # a Nova conversa da lateral volta para a Conversa
        self.pg.click('#lado [data-a="ch-nova"]')
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.texto('#lado .side-link[aria-current="page"]'), "Conversa")
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.pg.wait_for_selector('.cab-bts [data-a="conversas"]')
        self.assertEqual(self.pg.locator("#lado").count(), 0, "no celular, sem a lateral")
        self.assertFalse(self.pg.evaluate("document.body.classList.contains('lado')"))

    def test_atalho_no_celular(self):
        # Opções › Atalho no celular (0.13.0; antes em Aparência): o caminho do app no Home Assistant e o Copiar; fora do
        # Home Assistant, nem a aba
        self.abrir()
        self.opcoes()
        # 1.7.0: a aba Opções sempre (as Conversas valem em qualquer lugar); fora do Home Assistant, sem o Atalho
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#conversas-velhas")
        self.assertEqual(self.pg.locator("#atalho").count(), 0, "fora do Home Assistant, sem o Atalho")
        with mock.patch.dict(os.environ, {"CORRERIA_HOST": "a1b2c3d4-correria"}):
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
            self.pg.wait_for_selector('.abas [data-v="opcoes"]')
            self.assertEqual(self.pg.eval_on_selector_all(".abas button", "bs => bs.map(b => b.textContent.trim())"), ["Integrações", "WhatsApp", "MCP", "Dados", "Aparência", "Opções"], "Opções por último")
            self.pg.click('.abas [data-v="aparencia"]')
            self.assertEqual(self.pg.locator("#atalho").count(), 0, "fora da Aparência")
            self.pg.click('.abas [data-v="opcoes"]')
            self.pg.wait_for_selector("#atalho")
            # 0.13.1: no celular estreito as abas rolam para o lado: a escolhida (a última) fica à vista
            self.pg.set_viewport_size({"width": 360, "height": 800})
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
            self.pg.wait_for_selector('.abas [data-v="opcoes"].on')
            self.assertTrue(self.pg.eval_on_selector('.abas [data-v="opcoes"]', "(b) => { const n = b.parentElement.getBoundingClientRect(), r = b.getBoundingClientRect(); return r.left >= n.left - 1 && r.right <= n.right + 1; }"), "Opções à vista")
            self.assertEqual(self.pg.input_value("#f-atalho"), "/app/a1b2c3d4_correria")
            self.assertIn("Gerenciar atalhos", self.texto("#atalho .passos"))
            self.pg.click('#atalho [data-a="copiar"]')
            self.aviso("Toque e segure no texto para copiar")  # em http, sem área de transferência: o texto fica selecionado
            self.assertEqual(self.pg.evaluate("document.activeElement.id"), "f-atalho")
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
            for w in (390, 320):  # o caminho inteiro à vista, sem cortar
                self.pg.set_viewport_size({"width": w, "height": 844})
                self.assertTrue(self.pg.eval_on_selector("#f-atalho", "(e) => e.scrollWidth <= e.clientWidth"), f"{w} px: o caminho cortado")
            self.pg.locator("#atalho").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-atalho.png"))

    def test_uso_da_ia(self):
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.pg.eval_on_selector("#uso .uso-ult li", "e => e.textContent"), "Nenhum pedido.")
        self.assertEqual(self.texto("#uso .lead"), "Quantas vezes o app usou a IA, dia a dia.", "1.14.1: o texto dos outros apps")
        self.assertEqual(self.pg.locator("#uso .uso-cap").count(), 0, "1.158.0: os números de hoje já estão no quadrinho")
        S.USO.registrar("whatsapp", 4000, 400, 3.2)
        S.USO.registrar("conversa", 800, 0, 1.0, "HTTP 429 Too Many Requests")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_function("() => (document.querySelector('#uso .uso-t b') || {}).textContent === '2'")
        tiles = [" ".join(t.split()) for t in self.pg.locator("#uso .uso-t").all_inner_texts()]
        self.assertEqual(tiles[0], "Hoje 2 1 recusado pelo limite")  # 1.153.0: sem maiúsculas
        # 0.15.0: no padrão dos outros apps: uma barra por dia que mostra o dia, os tipos em etiquetas e as Últimas chamadas recolhidas
        self.assertEqual(self.pg.locator("#uso .uso-bar").count(), 7)
        self.assertEqual(self.pg.locator("#uso .uso-cap").count(), 0)
        self.pg.click("#uso .uso-bar >> nth=0")
        self.assertRegex(self.texto("#uso .uso-cap"), r"^[A-Z][a-zá]{2}, \d\d/\d\d: 0 pedidos\.$")
        self.assertEqual(self.pg.locator('#uso .uso-bar[aria-pressed="true"]').count(), 1)
        # 1.142.3 (o Uso da IA no visual do InventarIA): os quadros com a borda e no tom do cartão; as barras cinza, a do dia
        # escolhido na cor do app, sem transparência
        vis = self.pg.evaluate("""() => { const t = getComputedStyle(document.querySelector('#uso .uso-t')), c = getComputedStyle(document.querySelector('#uso'));
            const b = [...document.querySelectorAll('#uso .uso-bar')].map(x => [x.getAttribute('aria-pressed'), getComputedStyle(x.querySelector('i')).backgroundColor, getComputedStyle(x.querySelector('i')).opacity]);
            const ac = document.createElement('i'); ac.style.color = 'var(--accent)'; document.querySelector('#uso').append(ac); const cor = getComputedStyle(ac).color; ac.remove();
            return [t.borderTopWidth, t.backgroundColor === c.backgroundColor, b, cor]; }""")
        self.assertEqual(vis[:2], ["1px", True], "o quadro com a borda, no tom do cartão")
        escolhida = [x for x in vis[2] if x[0] == "true"][0]
        outras = {x[1] for x in vis[2] if x[0] != "true"}
        self.assertEqual((escolhida[1], escolhida[2]), (vis[3], "1"), "a escolhida na cor do app")
        self.assertEqual(len(outras), 1, "as outras, todas do mesmo cinza")
        self.assertNotIn(vis[3], outras)
        self.assertEqual(self.pg.locator("#uso .uso-tipos").count(), 0, "1.152.0: sem o Em 7 dias (o custo e os Últimos pedidos já mostram)")
        self.assertFalse(self.pg.eval_on_selector("#uso .uso-ult", "d => d.open"), "Últimos pedidos começa recolhido")
        self.assertEqual(self.texto("#uso .uso-ult summary"), "Últimos pedidos (2)", "0.17.1: com quantas são (Nome (n))")
        self.pg.click("#uso .uso-ult summary")
        ult = self.pg.locator("#uso .uso-ult li").all_inner_texts()
        self.assertTrue(ult[0].startswith("CorrerIA: Conversa") and "recusado pelo limite" in ult[0] and ult[1].startswith("CorrerIA: Responder no WhatsApp"), ult)
        self.assertIn("HTTP 429 Too Many Requests", ult[0], "o motivo embaixo")
        self.assertRegex(ult[1], r"3,2 s · ≈ 1,1 mil tokens · hoje \d\d:\d\d$")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_timeout(200)
        self.assertTrue(self.pg.eval_on_selector("#uso .uso-ult", "d => d.open"), "aberta, continua aberta quando a tela se redesenha")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
        # 1.156.0 (o dono: "Uso da IA nas configurações deixar em uma linha só ela inteira separando histórico e consultas em 2
        # colunas"): no celular, um embaixo do outro; no computador, o cartão na largura toda, o histórico à esquerda e os
        # Últimos pedidos à direita, abertos de início
        LAY = """() => { const c = document.querySelector('#uso'), g = c.parentElement.getBoundingClientRect(), b = c.getBoundingClientRect();
          const h = c.querySelector('.uso-hist').getBoundingClientRect(), u = c.querySelector('.uso-cons').getBoundingClientRect();
          return [Math.round(b.width - g.width), Math.round(u.left - h.right), Math.round(h.top - u.top), Math.abs(h.width - u.width) <= 1, c.querySelector('.uso-ult').open]; }"""
        self.assertLess(self.pg.evaluate(LAY)[2], 0, "no celular, os Últimos pedidos embaixo do histórico")
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.evaluate("window.CORRERIA_TESTE.S.usoAberto = undefined")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_timeout(300)
        self.assertEqual(self.pg.evaluate(LAY), [0, 18, 0, True, True], "no computador, o Uso da IA na largura toda, em duas colunas, os Últimos pedidos abertos")
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.pg.evaluate("window.CORRERIA_TESTE.carregar().then(window.CORRERIA_TESTE.render)")
        self.pg.wait_for_function("() => !document.querySelector('#uso .uso-ult').open")  # 1.158.0: nascer aberta não é um toque da pessoa
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.evaluate("window.CORRERIA_TESTE.render()")
        self.pg.click("#uso .uso-ult summary")  # fechada pela pessoa no computador, continua fechada
        self.pg.evaluate("window.CORRERIA_TESTE.render()")
        self.assertFalse(self.pg.eval_on_selector("#uso .uso-ult", "d => d.open"))
        self.pg.set_viewport_size({"width": 390, "height": 844})

    def test_uso_da_ia_o_consumo_de_cada_ia_em_uso(self):
        """1.14.0: no fim do Uso da IA, uma linha para cada IA em uso (a de conversar e a de pesquisar), com o site do
        consumo e do saldo, como nos outros apps; sem saber qual é o provedor, só onde fica."""
        ias = [{"id": "ai_task.google_ai_task", "nome": "Google AI Task"}, {"id": "ai_task.claude_ai_task", "nome": "Claude AI Task"}, {"id": "ai_task.casa", "nome": "IA da casa"}]
        with mock.patch.object(S, "ias_ha", return_value=ias):
            S.salvar_config({"ia_entidade": "ai_task.google_ai_task", "ia_pesquisa": "ai_task.claude_ai_task"})
            self.abrir()
            self.opcoes("apps")
            notas = self.pg.locator("#uso .uso-nota")
            # 1.152.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil"): na dobra Onde ver, fechada de início
            self.assertFalse(self.pg.eval_on_selector("#uso .uso-onde", "d => d.open"))
            self.assertEqual(self.pg.text_content("#uso .uso-onde summary").strip(), "Onde ver o consumo e o saldo")
            self.assertEqual(notas.all_text_contents(), ["Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing.",
                                                      "Claude: veja o consumo e o custo no Claude Console. O saldo fica em Billing."])
            links = self.pg.eval_on_selector_all("#uso .uso-nota a", "els => els.map(a => [a.textContent, a.href, a.target, a.rel])")
            self.assertEqual(links, [["Google AI Studio", "https://aistudio.google.com/", "_blank", "noopener noreferrer"],
                                     ["Claude Console", "https://platform.claude.com/usage", "_blank", "noopener noreferrer"],
                                     ["Billing", "https://platform.claude.com/settings/billing", "_blank", "noopener noreferrer"]])
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
            S.salvar_config({"ia_entidade": "ai_task.casa", "ia_pesquisa": ""})
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
            self.pg.wait_for_function("document.querySelectorAll('#uso .uso-nota').length === 0")
            self.assertNotIn("O consumo exato", self.texto("#uso"), "1.137.0 (T5): sem a nota que não diz onde")
        # na padrão do Home Assistant, com as IAs de lá de um provedor só: o dele
        with mock.patch.object(S, "ias_ha", return_value=ias[:1]):
            S.salvar_config({"ia_entidade": ""})
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
            self.pg.wait_for_function("document.querySelector('#uso .uso-nota a')")
            self.assertEqual(self.pg.locator("#uso .uso-nota").all_text_contents(), ["Gemini: veja o consumo e o limite no Google AI Studio, em Dashboard › Usage. O saldo fica em Billing."])

    def test_1_139_o_endereco_e_a_assinatura(self):
        """1.139.0: o caminho de fora avisa do app Duck DNS e do endereço que leva a outro IP; o laranja da porta some
        quando uma conexão de fora abriu; o Webhook avisa da mensagem com a assinatura que não confere."""
        S.salvar_config({"mcp": True, "whatsapp": True, "endereco": "https://casa-exemplo.duckdns.org", "endereco_mcp": "https://casa-exemplo.duckdns.org"})
        sd = {"casa-exemplo.duckdns.org": {"duck": "parado", "existe": True, "casa": "203.0.113.7", "leva": "198.51.100.4"}}
        with mock.patch.object(S, "saudes", return_value=sd):
            self.abrir()
            self.opcoes("mcp")
            t = self.texto("#mcp")
            self.assertIn("O app Duck DNS está parado · Em Configurações › Aplicativos › Duck DNS, toque em Iniciar.", t)
            self.assertIn("O endereço leva a outro IP · A casa está no 203.0.113.7, e o endereço leva ao 198.51.100.4. Reinicie o app Duck DNS e confira o domínio e o token dele.", t)
            self.assertIn("No roteador, mande a porta 443 para a 8443", t)
            self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
            sd["casa-exemplo.duckdns.org"] = {"duck": "sem_dominio", "existe": False, "casa": "", "leva": ""}
            S.FORA.update(em=S.agora_iso(), ok=True, erro="", via="porta")
            self.recarregar()
            self.opcoes("mcp")
            t = self.texto("#mcp")
            self.assertIn("O app Duck DNS está sem domínio · Na Configuração do app Duck DNS, ponha o domínio deste endereço e reinicie o app.", t)
            self.assertIn("O endereço não existe na internet · Confira o nome aqui e no app Duck DNS.", t)
            self.assertNotIn("No roteador, mande a porta 443", t, "a conexão de fora abriu: a porta já chega")
            self.pg.click('.abas [data-v="whatsapp"]')
            self.assertIn("O app Duck DNS está sem domínio", self.texto("#webhook"), "o mesmo endereço no Webhook")
        S.ESTADO.update(assinatura_errada=S.agora_iso(), ultimo_webhook=None)
        self.recarregar()
        self.opcoes("whatsapp")
        self.assertEqual(self.texto("#webhook [data-assinatura]"), "Chegou uma mensagem, mas a assinatura não confere · Copie de novo a chave secreta na Meta, em Configurações do app › Básico.")
        S.ESTADO.update(assinatura_errada="2026-01-01T08:00:00-03:00", ultimo_webhook=S.agora_iso())
        self.recarregar()
        self.opcoes("whatsapp")
        self.assertEqual(self.pg.locator("#webhook [data-assinatura]").count(), 0, "depois veio uma que conferiu")
        self.assertIn("Última mensagem da Meta", self.texto("#webhook"))

    def test_os_sites_abrem_num_toque(self):
        """1.14.0: onde a tela fala de um site (o painel da Meta, a Cloudflare), o nome abre o site."""
        S.salvar_config({"whatsapp": True, "mcp": True, "endereco": "casa-exemplo.duckdns.org:8443"})
        self.abrir()
        self.opcoes("whatsapp")
        meta = "https://business.facebook.com/business/loginpage/?next=https%3A%2F%2Fdevelopers.facebook.com%2Fapps%2F"  # 1.139.0
        self.assertEqual(self.texto("#whatsapp .lead"), "A conta do WhatsApp Business, criada no painel da Meta.")
        duck, nuvem = ["Duck DNS", "https://www.duckdns.org/", "_blank"], ["Cloudflare", "https://dash.cloudflare.com/", "_blank"]
        self.assertEqual(self.pg.eval_on_selector_all("#whatsapp .lead a, #webhook .passos a", "els => els.map(a => [a.textContent, a.href, a.target])"),
                         [["painel da Meta", meta, "_blank"], ["Meta", meta, "_blank"]])
        # 1.14.2: o texto de cima do Webhook também (a Meta e o Duck DNS), e os avisos de sem certificado
        self.assertEqual(self.texto("#webhook .lead"), "O endereço que recebe as mensagens da Meta, como o do Duck DNS. No roteador, mande a porta 8443 para o Home Assistant.")
        self.assertEqual(self.pg.eval_on_selector_all("#webhook .lead a", "els => els.map(a => [a.textContent, a.href, a.target])"), [["Meta", meta, "_blank"], duck])
        self.assertEqual(self.pg.eval_on_selector_all("#webhook .status a", "els => els.map(a => [a.textContent, a.href, a.target])"), [duck, ["Meta", meta, "_blank"]], "sem certificado: o Duck DNS e a Meta")
        self.pg.click('.abas [data-v="mcp"]')
        self.assertEqual(self.pg.eval_on_selector_all("#mcp .lead a", "els => els.map(a => [a.textContent, a.href, a.target])"), [duck, nuvem])
        self.assertEqual(self.pg.eval_on_selector_all("#mcp .status a", "els => els.map(a => [a.textContent, a.href, a.target])")[:2], [duck, nuvem], "sem certificado: o Duck DNS e a Cloudflare")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('a[target=_blank]')].filter(a => !/noopener/.test(a.rel)).length"), 0)
        S.salvar_config({"whatsapp": False})
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.click('.abas [data-v="whatsapp"]')
        self.pg.wait_for_function("!document.querySelector('#webhook')")
        self.assertEqual(self.pg.eval_on_selector("#whatsapp .lead a", "a => a.href"), meta, "desligado também")

    def test_1_57_o_alto_e_os_cabecalhos(self):
        """1.57.0 (o PADROES.md: o alto das telas e o cabeçalho das seções): o ícone do app ao lado do nome; os botões do
        alto em círculos de 44 px na cor do app clarinha, com o ícone de 22 px e 8 px entre eles; o título da tela com 34 px;
        o cabeçalho das seções com 23 px, peso 700 e o ícone num quadrado de 38 px."""
        self.abrir()
        self.assertEqual(self.pg.locator(".cab .eyebrow .brand svg.app-ic").count(), 1, "o ícone do app ao lado do nome")
        bts = self.pg.evaluate("""[...document.querySelectorAll('.cab-bts .bt-icone')].map(b => { const r = b.getBoundingClientRect(), c = getComputedStyle(b);
            return [Math.round(r.width), Math.round(r.height), Math.round(b.querySelector('svg').getBoundingClientRect().width), c.borderTopWidth, c.backgroundColor !== getComputedStyle(document.body).backgroundColor, Math.round(r.left)]; })""")
        self.assertTrue(len(bts) >= 2 and all(b[:4] == [44, 44, 22, "0px"] and b[4] for b in bts), bts)
        self.assertEqual({bts[i + 1][5] - bts[i][5] - 44 for i in range(len(bts) - 1)}, {8}, "8 px entre eles")
        self.assertEqual(self.pg.evaluate("getComputedStyle(document.querySelector('.cab h1')).fontSize"), "34px")
        self.opcoes("apps")
        cab = self.pg.evaluate("(() => { const h = document.querySelector('.card .rot h2'), c = getComputedStyle(h); return [c.fontSize, c.fontWeight, Math.round(h.parentElement.querySelector('.rot-ic').getBoundingClientRect().width)]; })()")
        self.assertEqual(cab, ["23px", "700", 38])

    def test_sensores(self):
        """0.14.0: Sensores no Home Assistant, por último (1.38.0: depois do Uso da IA e da Casa, a integração própria)."""
        # 1.56.0 (o dono: "sensor de whats não pode aparecer aqui se a integração whats era desligada"): sem o WhatsApp nem o
        # conector MCP, nenhum sensor vale, e o cartão some
        self.abrir()
        self.opcoes("apps")
        self.assertEqual(self.pg.locator("#sensores").count(), 0)
        S.salvar_config({"mcp": True})
        self.recarregar()
        self.opcoes("apps")
        ids = self.pg.evaluate("[...document.querySelectorAll('.card')].map(c => c.id)")
        self.assertEqual(ids[-1], "sensores", ids)
        self.assertIn("O que o CorrerIA acompanha aparece no Home Assistant, para usar em painéis e automações.", self.texto("#sensores"))
        self.pg.click('#sensores [data-a="sensores"]')
        self.pg.wait_for_selector('#sensores .sw.on')
        self.assertTrue(S.ler_config()["sensores"])
        # 0.17.1: como no ResolvIA, Criar sensores e, num quadro embaixo da chave, cada sensor numa linha
        codigos = self.pg.evaluate("[...document.querySelectorAll('#sensores > .sub-op > .sub-box.sensor-list .sensor-row code')].map(c => c.textContent)")
        self.assertEqual(codigos, S.estado()["sensores"]["lista"], "1.56.0: só os que valem agora")
        self.assertEqual(codigos, ["sensor.correria_certificado"], "sem o WhatsApp, nada dele")
        self.assertIn("Criar sensores", self.texto("#sensores"))
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
        self.pg.click('#sensores [data-a="sensores"]')
        self.pg.wait_for_selector('#sensores .sw:not(.on)')
        self.assertFalse(S.ler_config()["sensores"])


    def test_abas_numa_linha_e_guardadas(self):
        self.abrir()
        self.opcoes("whatsapp")
        self.assertEqual(self.pg.locator("#whatsapp").count(), 1)
        self.assertEqual(self.pg.locator("#mcp").count(), 0, "uma aba de cada vez")
        tops = self.pg.evaluate("[...document.querySelectorAll('.abas button')].map(b => Math.round(b.getBoundingClientRect().top))")
        self.assertEqual(len(set(tops)), 1, "as cinco abas numa linha")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.set_viewport_size({"width": 320, "height": 700})
        # 1.7.0: com a aba Opções sempre, as seis não cabem em 320 px: rolam, com a seta na ponta de onde há mais
        self.pg.wait_for_function("document.querySelector('.abas-wrap').classList.contains('tem-dir') || document.querySelector('.abas-wrap').classList.contains('tem-esq')")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "a página não passa da largura")
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes()
        self.assertEqual(self.texto(".abas .on"), "WhatsApp", "a aba fica guardada")

    def test_uma_altura_so(self):
        """0.11.0: botões, campos e botões de escolha (as abas, o Tema) com a altura da família (50 px), a mesma dos
        outros apps, no celular e no estreito; ficam de fora os botões só com ícone e a caixa da conversa."""
        self.abrir()
        medir = """() => [...document.querySelectorAll('.btn, .inp, .abas, .temas')].filter(e => e.offsetParent && e.getBoundingClientRect().width > 4 && !e.closest('.ch-barra'))
            .map(e => [e.offsetHeight, e.className + ' ' + (e.textContent || e.placeholder || '').trim().slice(0, 24)])"""
        for largura in (390, 320):
            self.pg.set_viewport_size({"width": largura, "height": 760})
            self.recarregar()
            self.pg.wait_for_selector("#ch-txt")
            self.opcoes()
            for aba in ("apps", "whatsapp", "mcp", "dados", "aparencia"):
                self.pg.click(f'.abas [data-v="{aba}"]')
                self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')
                hs = self.pg.evaluate(medir)
                self.assertTrue(hs, aba)
                self.assertEqual([x for x in hs if x[0] != 50], [], f"{largura} px › {aba}: tudo com 50 px")

    def test_cabecalho_fica_no_alto_ao_rolar(self):
        """1.13.1: na Conversa, o cabeçalho (CorrerIA › Conversa e os botões) fica no alto quando as mensagens rolam,
        no celular e no computador com a barra lateral; na Tela cheia ele já fica preso dentro do painel."""
        self.abrir()
        for largura in (390, 1280):
            self.pg.set_viewport_size({"width": largura, "height": 760})
            self.pg.wait_for_timeout(200)  # a largura nova desenha a Conversa de novo
            self.pg.evaluate("document.querySelector('#ch-lista').insertAdjacentHTML('beforeend', '<p style=\"height:3000px\">mensagem</p>')")
            self.pg.evaluate("window.scrollTo(0, 900)")
            self.pg.wait_for_timeout(100)
            topo = self.pg.evaluate("() => { const r = document.querySelector('.cab').getBoundingClientRect(); return [r.top, r.bottom]; }")
            self.assertLess(abs(topo[0]), 1, f"{largura} px: o cabeçalho cola no alto da tela")
            self.assertGreater(topo[1], 40, f"{largura} px: o cabeçalho continua aparecendo")
            self.assertTrue(self.pg.is_visible('.cab [data-a="mais"], .cab h1'), f"{largura} px: os botões e o título continuam visíveis")
            self.pg.evaluate("window.scrollTo(0, 0)")

    def test_1_108_na_conversa_a_seta_vai_para_o_fim(self):
        """1.108.0 (o dono: "não faz sentido a seta de subir em conversas com a IA… o certo é ao contrário, sempre vale
        para baixo se eu subi"): na Conversa, o botão do teclas.js é o Ir para o fim, com a seta para baixo; aparece só
        quando a pessoa sobe, fica acima da caixa de escrever e leva à última mensagem. Nas outras telas, o de sempre."""
        self.publicar_app()  # 1.158.0: sem nenhum app, a caixa de escrever fica apagada
        S._gravar_tela("_", [{"papel": "eu", "texto": "Quanto gastei?", "em": S.agora_iso()}])  # 1.167.0: sem mensagens, o de sempre
        self.abrir()
        btn = ".mwg-topo"
        # no celular rola a página; no computador, a lista da Conversa rola dentro dela
        ROLA = "(() => { const l = document.querySelector('#ch-lista'); return l.scrollHeight > l.clientHeight + 1 && /auto|scroll/.test(getComputedStyle(l).overflowY) ? l : document.scrollingElement; })()"
        for largura in (390, 1280):
            self.pg.set_viewport_size({"width": largura, "height": 760})
            self.pg.wait_for_timeout(200)  # a largura nova desenha a Conversa de novo
            self.pg.evaluate("document.querySelector('#ch-lista').insertAdjacentHTML('beforeend', '<p style=\"height:3000px\">mensagem</p>')")
            self.pg.evaluate(f"{ROLA}.scrollTop = 1e6")
            self.pg.wait_for_function("document.documentElement.dataset.longe === '0'")
            self.pg.wait_for_timeout(300)  # o visibility muda no fim da transição (0,22 s)
            self.assertEqual(self.pg.get_attribute(btn, "aria-label"), "Ir para o fim")
            self.assertFalse(self.pg.is_visible(btn), f"{largura} px: no fim, escondido")
            self.pg.evaluate(f"{ROLA}.scrollTop = 400")
            self.pg.wait_for_function("document.documentElement.dataset.longe === '1'")
            self.pg.wait_for_timeout(300)
            self.assertTrue(self.pg.is_visible(btn), f"{largura} px: subiu, aparece")
            r = self.pg.evaluate("""() => { const b = document.querySelector('.mwg-topo').getBoundingClientRect(),
                pe = document.querySelector('.ch-pe').getBoundingClientRect(), l = document.querySelector('#ch-lista').getBoundingClientRect();
                return {fundo: b.bottom, pe: pe.top, meio: b.left + b.width / 2, lista: l.left + l.width / 2,
                        seta: document.querySelector('.mwg-topo path').getAttribute('d')}; }""")
            self.assertLessEqual(r["fundo"], r["pe"] - 8, f"{largura} px: acima da caixa de escrever")
            self.assertLess(abs(r["meio"] - r["lista"]), 2, f"{largura} px: no meio da lista")
            self.assertEqual(r["seta"], "M12 5v14M19 12l-7 7-7-7", "a seta para baixo")
            self.pg.click(btn)
            self.pg.wait_for_function(f"(e => e.scrollTop + e.clientHeight >= e.scrollHeight - 2)({ROLA})")
            self.pg.wait_for_function("document.documentElement.dataset.longe === '0'")
        self.pg.click('#lado [data-a="lado-ir"][data-v="mais"]')  # no computador, o Mais fica na barra lateral
        self.pg.wait_for_function("document.querySelector('.mwg-topo').getAttribute('aria-label') === 'Ir para o começo'")
        self.assertIsNone(self.pg.evaluate("document.documentElement.getAttribute('data-rolagem-modo')"))
        # o F3 (o dono: "em todos os apps o F3 deve abrir a conversa"): aqui a Conversa é uma tela, com o foco na caixa
        self.pg.keyboard.press("F3")
        self.pg.wait_for_selector("#ch-txt")
        self.assertEqual(self.pg.evaluate("document.activeElement && document.activeElement.id"), "ch-txt")
        # 1.136.0 (o dono: "quando aperto f3 de novo ele não fecha a conversa, ajustar, para todos os apps"): de novo, volta
        # para a tela de onde o F3 veio (o Mais); na Conversa de início, ela fica
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("window.CORRERIA_TESTE.S.tela === 'mais'")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_function("window.CORRERIA_TESTE.S.tela === ''")
        self.pg.go_back()
        self.pg.wait_for_function("window.CORRERIA_TESTE.S.tela === 'mais'")
        self.pg.go_back()
        self.pg.wait_for_function("window.CORRERIA_TESTE.S.tela === ''")
        self.pg.keyboard.press("F3")
        self.pg.wait_for_timeout(300)
        self.assertEqual(self.pg.evaluate("window.CORRERIA_TESTE.S.tela"), "", "a Conversa de início: fica")

    def test_1_116_1_o_ir_para_o_comeco_fica_no_fim_da_tela(self):
        """1.116.1 (o dono, com o print dos Quadros rolados até o fim: "O voltar proctop sempre deve ficar bem no finalzinho"):
        sem uma barra embaixo, o Ir para o começo fica a 16 px do fim da tela (era 78 px, o lugar da barra de baixo dos
        outros apps); com uma barra fixa que encosta no fim, 12 px acima dela; no computador, 24 px do fim."""
        ALTO = "document.body.insertAdjacentHTML('beforeend', '<p class=\"alto\" style=\"height:3000px;margin:0\"></p>')"
        FUNDO = "() => innerHeight - document.querySelector('.mwg-topo').getBoundingClientRect().bottom"
        self.abrir()
        self.opcoes()
        self.pg.evaluate(ALTO)
        self.pg.evaluate("document.scrollingElement.style.scrollBehavior = 'auto'; document.scrollingElement.scrollTop = 1e6")
        self.pg.wait_for_timeout(400)  # o visibility muda no fim da transição
        self.assertTrue(self.pg.is_visible(".mwg-topo"))
        self.assertAlmostEqual(self.pg.evaluate(FUNDO), 16, delta=1, msg="sem barra, no fim da tela")
        # uma barra fixa embaixo (a dos outros apps): o botão logo acima dela
        self.pg.evaluate("document.body.insertAdjacentHTML('beforeend', '<div id=\"barra\" style=\"position:fixed;left:0;right:0;bottom:0;height:64px;z-index:20;background:#333\"></div>')")
        self.pg.evaluate("window.dispatchEvent(new Event('resize'))")
        self.pg.wait_for_function(f"({FUNDO})() > 70")
        self.assertAlmostEqual(self.pg.evaluate(FUNDO), 64 + 12, delta=1, msg="com a barra, 12 px acima dela")
        self.pg.evaluate("document.getElementById('barra').remove(); window.dispatchEvent(new Event('resize'))")
        self.pg.wait_for_function(f"({FUNDO})() < 20")
        # no computador, 24 px do fim
        self.pg.set_viewport_size({"width": 1280, "height": 760})
        self.pg.wait_for_timeout(300)  # a largura nova desenha a tela de novo
        self.pg.evaluate(ALTO)
        self.pg.evaluate("document.scrollingElement.scrollTop = 1e6")
        self.pg.wait_for_timeout(400)
        self.assertTrue(self.pg.is_visible(".mwg-topo"))
        self.assertAlmostEqual(self.pg.evaluate(FUNDO), 24, delta=1, msg="no computador, 24 px do fim")

    # ------------------------------------------------------------------------------------------------
    # 1.86.0 (o dono, com o print do Tela cheia: "do lado do tela cheia quero um adicionar (ele deve abrir um popup para mostrar
    # todos os apps ativos, o app que estiver ativo ele mostra habilitado, eu passo com o mouse nesse popup e abre do lado o que
    # pode inserir desse app…) mas não queria escrever as telas do zero no correria para inserir, ele deveria abrir a tela do
    # próprio app"): o Adicionar pelo CorrerIA. O app de mentira é a janela de cadastro de um app no modo ?novo=<tipo>&janela=1,
    # com os avisos do contrato (o AGENTS.md, «Como os apps conversam»): pronto ao desenhar, salvo no Salvar, fechou no X e na
    # ordem fechar (com algo escrito, pergunta antes; com a pergunta aberta, fecha). As ordens que chegam ficam no __ordens da
    # página do CorrerIA. O consumível é um app que não responde (nem o pronto); o bem, um tipo que o app não tem.
    APP_FALSO = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<style>body{margin:0;font:16px/1.4 system-ui,sans-serif;background:#f6f7f9;color:#1d1f23}.j{padding:22px 22px 28px}
h2{display:flex;align-items:center;gap:12px;margin:0 0 20px;font-size:24px}h2 i{width:38px;height:38px;border-radius:12px;background:#e3ecfb}
h2 span{flex:1}#x{width:40px;height:40px;border:0;border-radius:50%;background:#e9ebef;font-size:18px}
label{display:block;margin:14px 0 6px;color:#5b616b;font-size:14px}input{width:100%;height:50px;box-sizing:border-box;padding:0 14px;
border:1px solid #cfd4dc;border-radius:12px;font:inherit;background:#fff}.chips{display:flex;gap:8px;flex-wrap:wrap}.chips b{padding:12px 16px;
border:1px solid #cfd4dc;border-radius:12px;font-weight:500}.chips b.on{background:#2f6fd8;border-color:#2f6fd8;color:#fff}
#salvar{margin-top:26px;width:100%;height:50px;border:0;border-radius:12px;background:#1a7f37;color:#fff;font:600 16px system-ui,sans-serif}
#pergunta{display:none;margin:16px 0 0;font-weight:600}</style></head><body><div class="j">
<h2><i></i><span id="titulo">Novo item</span><button id="x" aria-label="Fechar">✕</button></h2>
<label for="nome">Nome</label><input id="nome" placeholder="O que é">
<label>Cômodo</label><div class="chips"><b class="on">Garagem</b><b>Cozinha</b><b>Sala</b><b>Escritório</b></div>
<label for="valor">Valor</label><input id="valor" placeholder="R$ 0,00">
<button id="outro">Adicionar e abrir outro</button><button id="salvar">Salvar</button><p id="pergunta">Salvar as mudanças?</p></div>
<script>
const tipo = new URLSearchParams(location.search).get('novo');
const diz = (m) => parent.postMessage(Object.assign({tipo}, m), location.origin);
if (tipo !== 'consumivel') {
  let perguntando = false;
  addEventListener('message', (e) => {
    if (e.source !== parent || e.origin !== location.origin) return;
    (parent.__ordens = parent.__ordens || []).push(e.data);
    if (e.data.novo !== 'fechar') return;
    if (!nome.value || perguntando) diz({novo: 'fechou'});
    else { perguntando = true; pergunta.style.display = 'block'; }
  });
  salvar.onclick = () => diz({novo: 'salvo', nome: nome.value});
  // 1.119.0: o Adicionar e abrir outro do app (o botão #outro): grava, limpa e fica aberta
  outro.onclick = () => { diz({novo: 'adicionado', nome: nome.value}); nome.value = ''; };
  x.onclick = () => diz({novo: 'fechou'});
  if (tipo === 'bem') diz({novo: 'fechou', erro: 'tipo'});
  else diz({novo: 'pronto'});
}
</script></body></html>"""

    def apps_do_adicionar(self):
        """A casa inventada do Adicionar: o InventarIA com a tela (o endereço dele no navegador), o ResolvIA sem ela (ainda não
        foi aberto desde que instalou: o clique leva ao app), o EconomIA fora do Home Assistant (sem a tela nem o painel), o
        MemorIA de antes (sem os novos) e os outros três desligados."""
        def publicar(app, nome, **campos):
            os.makedirs(os.path.join(S.SHARE_DIR, app), exist_ok=True)
            with open(os.path.join(S.SHARE_DIR, app, "correria.json"), "w", encoding="utf-8") as f:
                json.dump({"app": app, "nome": nome, "assunto": "um assunto", "url": self.app.url, "chave": "chave-" + "x" * 30, "versao": "9.9.9", **campos}, f)
        publicar("inventario", "InventarIA", tela="/api/hassio_ingress/Inv_TOKEN-1", painel="/app/a1b2c3d4_inventario",
                 novos=[{"tipo": "item", "nome": "Item", "ic": "package"}, {"tipo": "consumivel", "nome": "Consumível", "ic": "spray-can"},
                        {"tipo": "bem", "nome": "Bem", "ic": "um-icone-que-nao-ha"}])
        publicar("resolvia", "ResolvIA", painel="/app/a1b2c3d4_resolvia", novos=[{"tipo": "tarefa", "nome": "Tarefa", "ic": "list-checks"}])
        publicar("economia", "EconomIA", novos=[{"tipo": "item", "nome": "Item", "ic": "cart"}])
        publicar("memoria", "MemorIA")

    def abrir_adicionar(self, largura, altura, url=None, espera="#ch-txt"):
        """A tela num tamanho (o computador, 1280×800, ou o celular), no tema claro, com o app de mentira no endereço do ingress."""
        self.pg = self.nav.new_page(viewport={"width": largura, "height": altura}, color_scheme="light")
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.set_default_timeout(5000)
        self.pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=self.APP_FALSO if "novo=" in r.request.url else self.PAINEL_FALSO, content_type="text/html"))
        self.pg.goto(url or self.url)
        if espera:
            self.pg.wait_for_selector(espera)
            self.pg.wait_for_function("window.CORRERIA_TESTE.S.ch.msgs !== null")  # a conversa chegou: a tela parou de se desenhar
        self.addCleanup(lambda: self.assertEqual(self.erros, [], "nenhum erro na página"))

    def prints(self, nome):
        return os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), nome)

    def janela_do_app(self):
        """O quadro da janela do app de mentira (o iframe dentro do #nv-janela), já desenhado."""
        self.pg.frame_locator("#nv-janela iframe").locator("#nome").wait_for()
        return esperar_quadro(self.pg, lambda u: "novo=" in u)

    def abrir_novo(self, app, v, espera=True):
        self.pg.click('#app [data-a="adicionar"]')
        self.pg.hover(f'#nv-menu .nv-app[data-v="{app}"]')
        self.pg.click(f'#nv-menu [data-a="ad-novo"][data-v="{v}"]')
        if espera:
            self.pg.wait_for_selector("#nv-janela")

    def volta_ao_menu(self, app="inventario"):
        """1.97.3 (o dono: "quando eu clico ali em folha por exemplo e eu abro a tela e fecho pelo voltar ele não volta para esse
        menu"): a janela fechada sem salvar volta ao menu, com o mesmo app aberto, na entrada dele; o Esc fecha o menu."""
        self.pg.wait_for_selector(f"#nv-menu #nv-sub-{app}:not([hidden])")
        self.pg.wait_for_function("history.state && history.state.painel")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-menu", state="detached")
        self.pg.wait_for_function("!(history.state && history.state.painel)")

    def em_laranja(self):
        """1.109.0 (o dono: "padroniza o adicionar igual nos outros apps, cor em vermelho"): o Adicionar do alto em laranja, o
        #c83c0a do Nova e do Adicionar de todos os apps, com o texto branco (a tela pode se desenhar de novo no meio: espera o
        botão de agora)."""
        self.pg.wait_for_function("""() => { const b = document.querySelector('#app [data-a="adicionar"]');
            const cs = b && getComputedStyle(b);
            return !!cs && cs.backgroundColor === 'rgb(200, 60, 10)' && cs.color === 'rgb(255, 255, 255)'; }""")

    def test_1_138_pular_a_ronda_que_vence_hoje(self):
        """1.138.0 (o dono: "ter a opção de pular uma ronda quando ela vence no dia de hoje"): o Pular só no cômodo que vence
        hoje; pulado, o cômodo diz «pulada hoje» e o botão some."""
        from datetime import datetime, timedelta
        from tests.test_rondas import AppDaRonda, ferr, COM_COMODO
        a = AppDaRonda("InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                       {"resumo": {"comodos": [{"nome": "Sala"}, {"nome": "Cozinha"}], "opcoes": {"consumiveis": False}}, "buscar_itens": "2 itens."})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, "inventario")
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        self.addCleanup(lambda: os.path.exists(S.PULOS_ARQ) and os.remove(S.PULOS_ARQ))
        self.addCleanup(S.ESTADO.update, {"rondas_atrasadas": None})
        S.salvar_config({"ronda_prazo": {"ronda": "casa", "dias": 30}})
        for onde, d in (("Sala", 30), ("Cozinha", 3)):
            with mock.patch.object(S, "agora_iso", lambda d=d: (datetime.now() - timedelta(days=d)).isoformat(timespec="seconds")):
                S.anotar_ronda("casa", onde, {"nome": "Ana"}, 3)
        self.abrir()
        self.pg.click('[data-a="rondas"]')
        self.pg.wait_for_selector("#esc-casa .ch-ronda-onde .btn")
        pular = self.pg.locator('#esc-casa [data-a="ronda-pular"]')
        self.assertEqual(pular.inner_text().strip(), "Pular Sala desta vez")
        pular.click()
        self.pg.wait_for_selector("text=Pulada: vence de novo em 30 dias")
        self.pg.wait_for_selector('#esc-casa [data-a="ronda-pular"]', state="detached")
        self.assertIn("pulada hoje", self.pg.locator('#esc-casa [data-onde="Sala"]').inner_text())
        self.assertIn("feita há 3 dias", self.pg.locator('#esc-casa [data-onde="Cozinha"]').inner_text())
        self.assertEqual(self.erros, [])

    def test_1_138_o_correria_no_adicionar(self):
        """1.138.0 (o dono: "faltou no adicionar no correria o proprio correria, faltou adicionar quadro e adicionar ronda"): o
        CorrerIA primeiro no menu, com o Quadro e a Ronda, que abrem o Novo quadro e a Nova ronda."""
        self.apps_do_adicionar()
        antes = {k: S.ler_config()[k] for k in ("rondas_on", "ia_on")}
        self.addCleanup(S.salvar_config, antes)
        S.salvar_config({"rondas_on": True, "ia_on": True})  # as Rondas ligadas: a Ronda no menu
        self.abrir_adicionar(1280, 800)
        bt = self.pg.locator('#app .cab-bts [data-a="adicionar"]')
        bt.click()
        self.pg.wait_for_selector("#nv-menu .nv-caixa")
        self.assertEqual(" ".join(self.pg.locator("#nv-menu .nv-app").first.inner_text().split()), "CorrerIA")
        self.pg.hover('#nv-menu .nv-app[data-v="correria"]')
        sub = self.pg.locator("#nv-sub-correria")
        sub.wait_for()
        ops = sub.locator(".nv-op").all_inner_texts()
        self.assertEqual(ops, ["Quadro", "Ronda"])
        sub.locator(".nv-op", has_text="Quadro").click()
        self.pg.wait_for_selector("#qd-editor")
        self.assertEqual(self.pg.locator("#nv-menu .nv-caixa").count(), 0, "o menu fechou")
        self.assertEqual(self.pg.evaluate("history.state && history.state.tela"), "quadros", "a tela Quadros no lugar da entrada do menu")
        if "Ronda" in ops:
            # de volta à Conversa (em Quadros, o Adicionar abre direto o Novo quadro, sem o menu)
            self.pg.reload()
            self.pg.wait_for_selector("#ch-txt")
            bt.click()
            self.pg.hover('#nv-menu .nv-app[data-v="correria"]')
            self.pg.locator('#nv-sub-correria .nv-op', has_text="Ronda").click()
            self.pg.wait_for_selector("#janela .jn-cab h2")
            self.assertEqual(self.pg.locator("#janela .jn-cab h2").inner_text().strip(), "Nova ronda")
            self.assertEqual(self.pg.locator("#nv-menu .nv-caixa").count(), 0, "o menu fechou")
        self.assertEqual(self.erros, [])

    def test_1_86_o_menu_do_adicionar(self):
        """O Adicionar ao lado do Tela cheia, em laranja e com o nome no computador; o menu com os apps da família (os que podem
        criar, habilitados; os outros apagados, com o porquê); passar o mouse num app mostra ao lado o que dá para criar nele; o
        teclado anda pelas setas; o Esc, o Voltar e o toque fora fecham."""
        self.apps_do_adicionar()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:  # o Tela cheia (a CronologIA não está ligada aqui)
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.95.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir_adicionar(1280, 800)
        bt, cheia = self.pg.locator('#app .cab-bts [data-a="adicionar"]'), self.pg.locator('#app .cab-bts [data-a="cheia"]')
        self.assertEqual((self.texto('#app [data-a="adicionar"]'), bt.get_attribute("aria-expanded")), ("Adicionar", "false"))
        self.em_laranja()
        b, c = bt.bounding_box(), cheia.bounding_box()
        self.assertGreater(b["x"], c["x"] + c["width"], "logo depois do Tela cheia, à direita")
        self.assertAlmostEqual(b["y"], c["y"], delta=1)
        self.assertEqual((b["height"], c["height"]), (50, 50), "1.92.1: os do alto com 50 px no computador")
        bt.click()
        self.pg.wait_for_selector("#nv-menu .nv-caixa")
        self.assertEqual(bt.get_attribute("aria-expanded"), "true")
        self.assertTrue(self.pg.evaluate("history.state && history.state.painel"), "o menu ocupa uma entrada (o Voltar fecha)")
        apps_ = self.pg.locator("#nv-menu .nv-app")
        self.assertEqual([" ".join(t.split()) for t in apps_.all_inner_texts()],
                         ["CorrerIA", "InventarIA", "ResolvIA", "CronologIA Integração desligada", "EconomIA Abra pelo Home Assistant",
                          "GerencIA Integração desligada", "MemorIA Atualize o app", "OdisseIA Integração desligada"],
                         "1.138.0: o próprio CorrerIA primeiro; depois os que podem criar; os outros apagados, na ordem da família, com o porquê")
        self.assertEqual(apps_.evaluate_all("bs => bs.map(b => b.disabled)"), [False, False, False, True, True, True, True, True])
        caixa = self.pg.locator("#nv-menu .nv-caixa").bounding_box()
        self.assertGreaterEqual(caixa["y"], b["y"] + b["height"])
        self.assertAlmostEqual(caixa["x"] + caixa["width"], b["x"] + b["width"], delta=2, msg="embaixo do botão, alinhado pela direita")
        self.assertEqual(self.pg.locator("#nv-menu .nv-sub:not([hidden])").count(), 0, "nada aberto ao lado antes de escolher um app")
        # passar o mouse: ao lado, o que dá para criar no app; outro app troca; um apagado não muda nada
        self.pg.hover('#nv-menu .nv-app[data-v="inventario"]')
        sub = self.pg.locator("#nv-sub-inventario")
        sub.wait_for()
        self.assertEqual(sub.locator(".nv-op").all_inner_texts(), ["Item", "Consumível", "Bem"])
        s, linha = sub.bounding_box(), self.pg.locator('#nv-menu .nv-app[data-v="inventario"]').bounding_box()
        self.assertLessEqual(s["x"] + s["width"], caixa["x"], "ao lado, à esquerda do menu")
        self.assertAlmostEqual(s["y"], linha["y"] - 6, delta=8, msg="na altura do app")
        icones = sub.locator(".nv-op svg").evaluate_all("ss => ss.map(s => s.innerHTML)")
        app_ic = self.pg.locator('#nv-menu .nv-app[data-v="inventario"] .nv-ic svg').inner_html()
        self.assertEqual((icones[0] == app_ic, icones[1] != app_ic, icones[2] == app_ic), (True, True, True),
                         "cada um com o ícone que o app diz; um ícone que não há aqui vira o do app")
        self.pg.screenshot(path=self.prints("adicionar-menu.png"))
        self.pg.hover('#nv-menu .nv-app[data-v="resolvia"]')
        self.pg.wait_for_selector("#nv-sub-resolvia:not([hidden])")
        self.assertTrue(self.pg.locator("#nv-sub-inventario").is_hidden())
        self.assertEqual(self.pg.locator('#nv-menu .nv-app.on').get_attribute("data-v"), "resolvia")
        self.pg.hover('#nv-menu .nv-app[data-v="gerencia"]', force=True)
        self.assertTrue(self.pg.locator("#nv-sub-resolvia").is_visible(), "o apagado não abre nada")
        # o Esc fecha (o foco volta ao botão) e a entrada do histórico sai
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-menu", state="detached")
        self.pg.wait_for_function("!(history.state && history.state.painel)")
        self.assertEqual(self.pg.evaluate("document.activeElement.dataset.a"), "adicionar")
        # o teclado: o Enter abre no primeiro app; para cima e para baixo, os apps (o teclas.js); para o lado, entra e sai do
        # que criar nele
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector("#nv-sub-correria:not([hidden])")
        ativo = lambda: self.pg.evaluate("[document.activeElement.dataset.a, document.activeElement.dataset.v]")
        self.assertEqual(ativo(), ["nv-app", "correria"], "1.138.0: o primeiro é o próprio CorrerIA")
        self.pg.keyboard.press("ArrowDown")
        self.pg.wait_for_selector("#nv-sub-inventario:not([hidden])")
        self.assertEqual(ativo(), ["nv-app", "inventario"])
        self.pg.keyboard.press("ArrowDown")
        self.assertEqual(ativo(), ["nv-app", "resolvia"])
        self.pg.wait_for_selector("#nv-sub-resolvia:not([hidden])")
        self.pg.keyboard.press("ArrowDown")
        self.assertEqual(ativo(), ["ad-novo", "resolvia:tarefa"], "os apagados ficam de fora: embaixo do último, o que criar nele")
        self.pg.keyboard.press("ArrowLeft")
        self.assertEqual(ativo(), ["nv-app", "resolvia"])
        self.pg.keyboard.press("ArrowRight")
        self.assertEqual(ativo(), ["ad-novo", "resolvia:tarefa"])
        self.pg.keyboard.press("ArrowLeft")
        self.assertEqual(ativo(), ["nv-app", "resolvia"])
        self.pg.keyboard.press("ArrowUp")
        self.pg.keyboard.press("ArrowLeft")
        self.assertEqual(ativo(), ["ad-novo", "inventario:item"])
        self.pg.keyboard.press("ArrowDown")
        self.assertEqual(ativo(), ["ad-novo", "inventario:consumivel"])
        self.pg.keyboard.press("Enter")  # o Enter no que criar abre a janela
        self.pg.wait_for_selector("#nv-janela")
        self.assertEqual(self.pg.get_attribute("#nv-janela iframe", "src"), "/api/hassio_ingress/Inv_TOKEN-1/?novo=consumivel&janela=1")
        self.assertEqual(self.pg.evaluate("document.activeElement.className"), "nv-quadro", "o foco do teclado na janela")
        # o consumível é um app que não responde: o «Abrindo…» fica, e o Esc fecha em 3 s
        self.pg.wait_for_timeout(300)
        self.assertTrue(self.pg.locator("#nv-janela .nv-abrindo").is_visible())
        self.assertEqual(self.texto("#nv-janela .nv-abrindo"), "Abrindo…")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_timeout(1500)
        self.assertEqual(self.pg.locator("#nv-janela").count(), 1, "espera a resposta")
        self.pg.wait_for_selector("#nv-janela", state="detached", timeout=4000)
        self.volta_ao_menu()
        # o Voltar e o toque fora fecham o menu
        bt.click()
        self.pg.wait_for_selector("#nv-menu")
        self.pg.go_back()
        self.pg.wait_for_selector("#nv-menu", state="detached")
        bt.click()
        self.pg.wait_for_selector("#nv-menu")
        self.pg.mouse.click(40, 700)
        self.pg.wait_for_selector("#nv-menu", state="detached")
        self.pg.wait_for_function("!(history.state && history.state.painel)")

    def test_1_86_a_janela_do_app(self):
        """O clique no que criar abre a janela do próprio app num quadro grande no meio (`<tela>/?novo=<tipo>&janela=1`): o
        «Abrindo…» até o pronto; o salvo fecha com «Salvo no InventarIA»; o fechou (o X do app) fecha; o Esc, o Voltar e o
        toque fora mandam o fechar e esperam o app (que pergunta antes, se algo foi escrito); só o quadro e a mesma origem
        valem; um tipo que o app não tem avisa."""
        self.apps_do_adicionar()
        self.abrir_adicionar(1280, 800)
        self.abrir_novo("inventario", "inventario:item")
        self.assertEqual(self.pg.get_attribute("#nv-janela iframe", "src"), "/api/hassio_ingress/Inv_TOKEN-1/?novo=item&janela=1")
        self.assertEqual(self.pg.locator("#nv-menu").count(), 0, "o menu fecha")
        self.pg.wait_for_selector("#nv-janela.pronto")
        self.assertTrue(self.pg.locator("#nv-janela .nv-abrindo").is_hidden(), "o pronto tira o «Abrindo…»")
        q = self.pg.locator("#nv-janela .nv-quadro").bounding_box()
        self.assertEqual((q["width"], q["height"]), (1216, 736), "um quadro grande (1.112.1: a largura das janelas largas)")
        self.assertAlmostEqual(q["x"] + q["width"] / 2, 640, delta=1, msg="no meio")
        self.assertTrue(self.pg.evaluate("document.body.classList.contains('com-novo') && history.state.painel === 1"), "uma entrada só (a do menu)")
        fr = self.janela_do_app()
        fr.fill("#nome", "Furadeira")
        fr.fill("#valor", "R$ 389,90")
        self.pg.screenshot(path=self.prints("adicionar-janela.png"))
        # só o quadro e a mesma origem: o aviso de outro lugar não vale
        self.pg.evaluate("postMessage({novo: 'salvo', tipo: 'item'}, location.origin)")
        self.pg.wait_for_timeout(200)
        self.assertEqual(self.pg.locator("#nv-janela").count(), 1)
        # 1.119.0 (o dono: "Cadê os adicionar e abrir outra?"): o adicionado avisa e a janela fica, para o próximo
        fr.click("#outro")
        self.aviso("Adicionado no InventarIA")
        self.assertEqual(self.pg.locator("#nv-janela.pronto").count(), 1, "o adicionado não fecha a janela")
        self.assertTrue(self.pg.evaluate("history.state.painel === 1"), "nenhuma entrada nova")
        fr.fill("#nome", "Furadeira")
        fr.click("#salvar")
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.aviso("Salvo no InventarIA")
        self.pg.wait_for_function("!(history.state && history.state.painel)")
        self.assertFalse(self.pg.evaluate("document.body.classList.contains('com-novo')"))
        # o X do próprio app: fechou
        self.abrir_novo("inventario", "inventario:item")
        self.janela_do_app().click("#x")
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.volta_ao_menu()
        # o Esc (na página do CorrerIA) manda o fechar: nada escrito, o app fecha
        self.pg.evaluate("window.__ordens = []")
        self.abrir_novo("inventario", "inventario:item")
        self.janela_do_app()
        self.pg.evaluate("document.activeElement.blur()")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.assertEqual(self.pg.evaluate("window.__ordens"), [{"novo": "fechar"}])
        self.volta_ao_menu()
        # o Voltar com algo escrito: o app pergunta, a janela fica (com a entrada de volta); o Voltar de novo fecha sem salvar
        self.abrir_novo("inventario", "inventario:item")
        fr = self.janela_do_app()
        fr.fill("#nome", "Parafusadeira")
        self.pg.evaluate("document.querySelector('#toast').classList.remove('on')")  # o «Salvo» de antes
        self.pg.go_back()
        fr.wait_for_selector("#pergunta", state="visible")
        self.pg.wait_for_function("history.state && history.state.painel === 1")
        self.assertEqual(self.pg.locator("#nv-janela").count(), 1)
        self.pg.go_back()
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.assertEqual(self.pg.evaluate("window.__ordens"), [{"novo": "fechar"}] * 3)
        self.assertEqual(self.pg.locator("#toast.on").count(), 0, "fechou sem salvar: nada de aviso")
        self.volta_ao_menu()
        # o toque fora do quadro
        self.abrir_novo("inventario", "inventario:item")
        self.janela_do_app()
        self.pg.mouse.click(30, 400)
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.assertEqual(len(self.pg.evaluate("window.__ordens")), 4)
        self.volta_ao_menu()
        # um tipo que o app não tem
        self.abrir_novo("inventario", "inventario:bem", espera=False)  # o app responde na hora: a janela nem chega a aparecer
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.aviso("O InventarIA não tem esse cadastro. Atualize o app.")

    def test_1_112_1_o_quadro_na_altura_do_que_ha_dentro(self):
        """1.112.1 (o dono, com a janela de uma tarefa: "pq esse espaço gigante aqui?"; "percebi que isso ocorre no correria
        também ao clicar nos botoes do ADICIONAR"): no computador, o quadro fica com a altura da .sheet do app (a dos apps em
        Lit, que ocupa a página toda) e cresce quando lá dentro cresce; uma página sem .sheet fica como o CSS diz."""
        self.apps_do_adicionar()
        self.abrir_adicionar(1280, 800)
        self.abrir_novo("inventario", "inventario:item")
        self.pg.wait_for_selector("#nv-janela.pronto")
        alt = "() => Math.round(document.querySelector('#nv-janela .nv-quadro').getBoundingClientRect().height)"
        self.assertEqual(self.pg.evaluate(alt), 736, "sem .sheet, a altura do CSS")
        fr = self.janela_do_app()
        fr.evaluate("""() => { document.body.innerHTML = '<div class="sheet" style="position:fixed;inset:0;margin:0;overflow-y:auto;padding:18px 20px 22px;box-sizing:border-box">'
          + '<h2 style="margin:0;height:40px">Novo item</h2><div id="corpo" style="height:160px"></div></div>'; }""")
        self.pg.wait_for_function(f"() => Math.abs(({alt})() - 240) <= 3", timeout=4000)
        fr.evaluate("document.getElementById('corpo').style.height = '360px'")
        self.pg.wait_for_function(f"() => Math.abs(({alt})() - 440) <= 3", timeout=4000)
        fr.evaluate("document.getElementById('corpo').style.height = '2000px'")
        self.pg.wait_for_function(f"() => ({alt})() === 736", timeout=4000)

    def test_1_86_na_tela_cheia(self):
        """A janela do app abre por cima da Tela cheia, que continua aberta embaixo; o Esc fecha a janela, não a Tela cheia."""
        self.apps_do_adicionar()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.95.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir_adicionar(1440, 900)
        self.pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.recarregar()
        self.pg.click('[data-a="cheia"]')
        self.pg.click('[data-a="conversa-abrir"]')
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.assertEqual(self.texto('#app [data-a="adicionar"]'), "", "na coluna da Conversa, só o +")
        self.abrir_novo("inventario", "inventario:item")
        self.pg.wait_for_selector("#nv-janela.pronto")
        self.assertTrue(self.pg.evaluate("document.body.classList.contains('cheia') && !!document.querySelector('#painel')"), "a Tela cheia continua embaixo")
        self.assertTrue(self.pg.evaluate("!!document.elementFromPoint(720, 450).closest('#nv-janela')"), "a janela por cima")
        self.pg.evaluate("document.activeElement.blur()")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.pg.wait_for_timeout(200)
        self.assertTrue(self.pg.evaluate("document.body.classList.contains('cheia')"), "o Esc fechou a janela, não a Tela cheia")

    def test_1_89_2_o_adicionar_nao_mexe_na_conversa(self):
        """1.89.2 (o dono: "pq ao clicar no adicionar do correria o scroll da conversa é alterado?"): com a Conversa rolada
        para cima, abrir e fechar o menu do Adicionar (o toque no botão, o toque fora, o Esc e o Voltar) não leva a lista até
        a última mensagem."""
        self.apps_do_adicionar()
        for largura, altura in ((1280, 800), (390, 760)):
            with self.subTest(largura=largura):
                self.abrir_adicionar(largura, altura)
                self.pg.evaluate("""() => { const T = window.CORRERIA_TESTE;
                    T.S.ch.msgs = Array.from({length: 40}, (_, i) => ({papel: i % 2 ? 'ia' : 'eu', texto: 'Mensagem de exemplo ' + i}));
                    T.render(); window.scrollTo(0, 300); }""")
                self.pg.wait_for_timeout(100)
                y = self.pg.evaluate("window.scrollY")
                self.assertGreater(self.pg.evaluate("document.body.scrollHeight - innerHeight"), y + 500, "rolada para cima")
                bt = self.pg.locator('#app [data-a="adicionar"]')
                bt.click()
                self.pg.wait_for_selector("#nv-menu .nv-caixa")
                self.assertEqual((self.pg.evaluate("window.scrollY"), bt.get_attribute("aria-expanded")), (y, "true"), "abrir não rola")
                self.pg.click("#nv-menu", position={"x": 5, "y": altura - 5})
                self.pg.wait_for_selector("#nv-menu", state="detached")
                self.assertEqual((self.pg.evaluate("window.scrollY"), bt.get_attribute("aria-expanded")), (y, "false"), "o toque fora não rola")
                bt.click()
                self.pg.wait_for_selector("#nv-menu .nv-caixa")
                self.pg.keyboard.press("Escape")
                self.pg.wait_for_selector("#nv-menu", state="detached")
                self.assertEqual(self.pg.evaluate("window.scrollY"), y, "o Esc não rola")
                self.pg.wait_for_function("!(history.state && history.state.painel)")
                bt.click()
                self.pg.wait_for_selector("#nv-menu .nv-caixa")
                self.pg.wait_for_function("history.state && history.state.painel")
                self.pg.go_back()
                self.pg.wait_for_selector("#nv-menu", state="detached")
                self.assertEqual((self.pg.evaluate("window.scrollY"), bt.get_attribute("aria-expanded")), (y, "false"), "o Voltar não rola")
                bt.click()  # depois do Voltar, abre de novo
                self.pg.wait_for_selector("#nv-menu .nv-caixa")
                self.pg.close()

    def test_1_105_o_adicionar_numa_linha_do_hoje_nos_apps(self):
        """1.105.0 (o dono: "também criar no agora do correria a opção de colocar as horas trabalhadas"): a linha do Hoje nos apps
        com o novo (as Horas do GerencIA) ganhava o Adicionar; 1.137.0 (o dono: "gráfico só deve mostrar e não dar opção de
        alterar algo"): a linha fica, sem o botão."""
        from tests.test_rondas import AppDaRonda, ferr
        linhas = {"agora": {"linhas": [{"texto": "Horas de dezembro", "detalhe": "hoje sem horas · 30 h lançadas", "tom": "hoje", "tipo": "horas", "novo": "horas"},
                                       {"texto": "Luz", "detalhe": "vence amanhã", "tipo": "conta", "novo": "despesa"}]}}
        g = AppDaRonda("GerencIA", [ferr("agora")], linhas)
        self.addCleanup(g.fechar)
        g.publicar(S.SHARE_DIR, "gerencia")
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), encoding="utf-8") as f:
            pub = json.load(f)
        pub.update(tela="/api/hassio_ingress/Ger_TOKEN-1", painel="/app/a1b2c3d4_gerencia", novos=[{"tipo": "horas", "nome": "Horas trabalhadas", "ic": "clock"}])
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w", encoding="utf-8") as f:
            json.dump(pub, f)
        S._agora_cache.update(t=0.0, v=None)
        self.addCleanup(S._agora_cache.update, t=0.0, v=None)
        self.addCleanup(S.APPS._ferr.clear)
        S.salvar_config({"ia_on": False})
        self.abrir_adicionar(390, 844, espera=None)
        self.pg.wait_for_selector("#ag-apps .ag-app")
        # 1.137.0 (o dono: "gráfico só deve mostrar e não dar opção de alterar algo"): a linha fica, sem o Adicionar
        self.assertEqual(self.pg.locator("#ag-apps .ag-l-bt").count(), 0)
        self.assertEqual(self.pg.locator("#ag-apps .ag-linhas li").first.inner_text().split("\n")[0], "Horas de dezembro")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_1_86_no_celular_e_sem_a_tela(self):
        """No celular: sem nenhum app ligado, sem o Adicionar; com eles, só o ícone no alto (também sem a Tela cheia), o menu
        na largura da tela, o que criar embaixo do app e a janela na tela toda. Sem a tela do app, o clique leva ao app
        (`/app/<slug>/novo/<tipo>`): dentro do Home Assistant, pela página em volta, sem recarregar."""
        self.abrir_adicionar(390, 844)
        self.assertEqual(self.pg.locator('[data-a="adicionar"]').count(), 0, "nenhum app ligado: sem o Adicionar")
        self.apps_do_adicionar()
        self.recarregar()
        self.pg.wait_for_function("window.CORRERIA_TESTE && window.CORRERIA_TESTE.S.ch.msgs !== null")
        bt = self.pg.locator('#app [data-a="adicionar"]')
        bt.wait_for()
        self.assertEqual((self.texto('#app [data-a="adicionar"]'), self.pg.locator('[data-a="cheia"]').count()), ("", 0), "só o ícone, sem a Tela cheia")
        self.em_laranja()
        bt.click()
        caixa = self.pg.locator("#nv-menu .nv-caixa").bounding_box()
        self.assertEqual((caixa["x"], caixa["x"] + caixa["width"]), (12, 378), "na largura da tela")
        self.pg.click('#nv-menu .nv-app[data-v="inventario"]')
        sub, linha = self.pg.locator("#nv-sub-inventario"), self.pg.locator('#nv-menu .nv-app[data-v="inventario"]').bounding_box()
        sub.wait_for()
        s = sub.bounding_box()
        self.assertGreaterEqual(s["y"], linha["y"] + linha["height"], "embaixo do app")
        self.assertGreater(s["x"], linha["x"] + 30, "recuado")
        # 1.97.2 (o dono: "Quando clico ele expande, quando clico de novo ele não retrai"): o segundo toque no mesmo app fecha, a
        # seta gira de volta; o terceiro abre de novo
        gira = lambda: self.pg.evaluate("getComputedStyle(document.querySelector('#nv-menu .nv-app[data-v=\"inventario\"] .nv-seta')).transform")
        # (a seta gira em .15 s: espera a volta acabar; no GitHub, lido logo depois do toque, ainda estava no começo)
        self.pg.wait_for_function("(t => t !== 'none' && t !== 'matrix(1, 0, 0, 1, 0, 0)')(getComputedStyle(document.querySelector('#nv-menu .nv-app[data-v=\"inventario\"] .nv-seta')).transform)", timeout=2000)
        self.assertNotIn(gira(), ("none", "matrix(1, 0, 0, 1, 0, 0)"), "aberto: a seta para baixo")
        self.pg.click('#nv-menu .nv-app[data-v="inventario"]')
        sub.wait_for(state="hidden")
        self.assertEqual(self.pg.get_attribute('#nv-menu .nv-app[data-v="inventario"]', "aria-expanded"), "false")
        self.pg.click('#nv-menu .nv-app[data-v="inventario"]')
        sub.wait_for()
        self.pg.click('#nv-menu [data-v="inventario:item"]')
        self.pg.wait_for_selector("#nv-janela.pronto")
        self.assertEqual(self.pg.locator("#nv-janela .nv-quadro").bounding_box(), {"x": 0, "y": 0, "width": 390, "height": 844}, "a tela toda")
        self.pg.go_back()
        self.pg.wait_for_selector("#nv-janela", state="detached")
        # sem a tela, fora do Home Assistant: o endereço do app na própria página
        self.pg.route("**/app/**", lambda r: r.fulfill(body="<p>ResolvIA</p>", content_type="text/html"))
        self.pg.wait_for_selector("#nv-menu #nv-sub-inventario:not([hidden])")  # 1.97.3: o Voltar volta ao menu, no mesmo app
        self.pg.click('#nv-menu .nv-app[data-v="resolvia"]')
        self.pg.click('#nv-menu [data-v="resolvia:tarefa"]')
        self.pg.wait_for_url("**/app/a1b2c3d4_resolvia/novo/tarefa")
        # dentro do Home Assistant (a página em volta, como o painel do app): pushState e location-changed lá, sem recarregar; a
        # entrada do menu sai antes (senão o history.back() dela levaria a página em volta de volta)
        casa = ('<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe id="ha" src="/" style="width:390px;height:844px;border:0"></iframe>'
                "<script>window.__ev = []; addEventListener('location-changed', (e) => __ev.push([location.pathname, e.detail.replace]));</script>")
        self.pg.route("**/casa-de-teste", lambda r: r.fulfill(body=casa, content_type="text/html"))
        self.pg.goto(self.url + "casa-de-teste")
        ha = self.pg.frame_locator("#ha")
        ha.locator("#ch-txt").wait_for()
        ha.locator('#app [data-a="adicionar"]').click()
        ha.locator('#nv-menu .nv-app[data-v="resolvia"]').click()
        ha.locator('#nv-menu [data-v="resolvia:tarefa"]').click()
        self.pg.wait_for_function("window.__ev.length > 0")
        self.pg.wait_for_timeout(300)
        self.assertEqual(self.pg.evaluate("[window.__ev, location.pathname]"), [[["/app/a1b2c3d4_resolvia/novo/tarefa", False]], "/app/a1b2c3d4_resolvia/novo/tarefa"])
        dentro = esperar_quadro(self.pg, lambda u: u.rstrip("/").endswith(str(self.srv.server_address[1])))
        self.assertEqual(dentro.evaluate("[!!document.querySelector('#nv-menu'), !!(history.state && history.state.painel)]"), [False, False])
        # 1.155.0: o app vai no mesmo toque, sem um Voltar antes (que o Chrome pulava); o Voltar dele volta ao CorrerIA
        self.pg.go_back()
        self.pg.wait_for_function("location.pathname.endsWith('casa-de-teste')")
        self.assertTrue(esperar_quadro(self.pg, lambda u: u.rstrip("/").endswith(str(self.srv.server_address[1]))).evaluate("!!document.querySelector('#app')"), "no CorrerIA")


# 1.17.2: o teclado do celular não deixa a página em volta do app (a do Home Assistant) rolada: o app dentro de um quadro,
# numa página rolada, e um campo de texto recebe o foco
QUADRO_TECLADO = """async (alvo) => {
  const f = document.createElement('iframe');
  f.src = location.href; f.style.cssText = 'display:block;width:320px;height:320px';
  const alto = document.createElement('div'); alto.style.height = '3000px';
  document.documentElement.style.cssText = 'height:auto;overflow:visible';
  document.body.style.cssText = 'height:auto;overflow:visible;display:block';
  document.body.append(f, alto);
  await new Promise((r) => (f.onload = r));
  await new Promise((r) => setTimeout(r, 400));
  window.scrollTo(0, 80);
  const antes = window.scrollY;
  const d = f.contentDocument, el = d.createElement(alvo);
  d.body.appendChild(el);
  el.dispatchEvent(new f.contentWindow.FocusEvent('focusin', { bubbles: true, composed: true }));
  await new Promise((r) => setTimeout(r, 200));
  const depois = window.scrollY;
  f.remove(); alto.remove();
  return [antes, depois];
}"""


def _teclado(self):
    self.abrir()
    self.assertTrue(self.pg.evaluate("window.__tecladoCalmo === true"))
    self.assertEqual(self.pg.evaluate(QUADRO_TECLADO, "button"), [80, 80], "um botão não mexe na página de fora")
    self.assertEqual(self.pg.evaluate(QUADRO_TECLADO, "textarea"), [80, 0], "um campo de texto põe a página de fora no começo")


Tela.test_o_foco_num_campo_poe_a_pagina_de_fora_no_comeco = _teclado



# ---------------------------------------------------------------------------------------------------------------------
# 1.120.0 (o dono: "Deixa as duas opções funcionais, o embutido e com o Chrome virtual"): o YouTube da Tela cheia. O player
# do YouTube, as capas, a API do YouTube e o neko (o Chrome virtual, 1.122.0: dentro do CorrerIA) são de mentira; vídeos e
# títulos inventados.
import time  # noqa: E402

import chrome  # noqa: E402
import youtube as Y  # noqa: E402
from tests.test_servidor import esperar  # noqa: E402
from tests.test_youtube import youtube_falso, CHAVE as YT_CHAVE, V1 as YT_V1, V2 as YT_V2  # noqa: E402
from tests.test_chrome import NekoFalso, ProcFalso  # noqa: E402

YT_ERRO = "ErroErro150"  # o player de mentira manda o erro 150 (não deixa tocar fora do YouTube) para este
YT_PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=")
# a CronologIA com o botão do YouTube no alto do painel: diz no pronto (youtube: true) e abre o lugar com qualquer um dos dois
YT_PAINEL = """<!doctype html><body style="margin:0">
<button id="conv" onclick="parent.postMessage({painel: 'conversa'}, location.origin)">Conversa</button>
<button id="yt" onclick="parent.postMessage({painel: 'youtube'}, location.origin)">YouTube</button>
<button id="sair" onclick="parent.postMessage({painel: 'sair'}, location.origin)">Sair</button>
<div id="folha" style="position: absolute; left: 900px; top: 70px; width: 500px; height: 780px">Folha</div>
<script>
window.__c = [];
addEventListener('message', (e) => {
  if (!e.data || !e.data.conversa) return;
  const c = e.data.conversa, a = c.aberta || c.youtube_aberto;
  __c.push(c);
  document.getElementById('folha').style.display = a ? 'none' : '';
  parent.postMessage(a ? {painel: 'lugar', x: 900, y: 70, w: 500, h: 780} : {painel: 'lugar', x: 0, y: 0, w: 0, h: 0}, location.origin);
});
parent.postMessage({painel: 'pronto', youtube: true}, location.origin);
</script></body>"""
# o player do YouTube de mentira: responde ao "listening" (a API do iframe, por postMessage) e tem um botão de tela toda
YT_PLAYER = """<!doctype html><meta charset="utf-8"><body style="margin:0;background:#111;color:#fff;font:16px sans-serif">
<p>Player de mentira</p>
<button id="fs" onclick="document.documentElement.requestFullscreen().then(() => (window.__fs = 'ok'), (e) => (window.__fs = String(e)))">Tela toda</button>
<script>
window.__ouvindo = 0; window.__cmds = [];
addEventListener('message', (e) => {
  let d = e.data;
  try { d = JSON.parse(d); } catch (x) { /* objeto */ }
  if (d && d.event === 'command') {  // 1.157.0: a Próxima; o player diz o vídeo da vez e o lugar na fila
    __cmds.push(d.func);
    const fila = new URLSearchParams(location.search).get('playlist');
    if (d.func === 'nextVideo' && fila) parent.postMessage(JSON.stringify({event: 'infoDelivery', id: 1, info: {videoData: {title: 'O segundo da fila'}, playlist: [location.pathname.split('/').pop(), ...fila.split(',')], playlistIndex: 1, playerState: 1}}), '*');
    return;
  }
  if (!d || d.event !== 'listening') return;
  __ouvindo++;
  parent.postMessage(JSON.stringify({event: 'initialDelivery', id: 1, info: {}}), '*');
  if (location.pathname.includes('ErroErro150')) parent.postMessage(JSON.stringify({event: 'onError', id: 1, info: 150}), '*');
});
</script></body>"""
# a página do neko de mentira (o Chrome virtual): conta as teclas e os cliques que chegam nela
NEKO_FALSO = """<!doctype html><meta charset="utf-8"><body style="margin:0;background:#202124;color:#fff;font:16px sans-serif">
<div style="position:absolute;inset:0;display:grid;place-items:center">Chrome virtual de mentira</div>
<script>window.__teclas = []; window.__cliques = 0;
addEventListener('keydown', (e) => __teclas.push(e.key)); addEventListener('mousedown', () => __cliques++);</script></body>"""


def _yt_print(nome):
    return os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), nome)


def _yt_preparar(self, versao="1.190.0", painel=YT_PAINEL, chave="", chrome_on=False, chrome_abrir=None, ligado=True, pagina=True):
    """A CronologIA (a versão diz se tem os botões no alto do painel), o YouTube ligado, a API e o oEmbed de mentira e o
    Chrome virtual (1.122.0: chrome_on liga a opção; o supervisord e o neko de mentira, pelo encaminhar de verdade). Abre a
    tela num computador (1440 x 900), com as rotas."""
    self.publicar_app()
    os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
    with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
        json.dump({"app": "cronologia", "nome": "CronologIA", "versao": versao, "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
    S.gravar_config({"cheia": True, "rondas_on": True, "quadros_on": True, "youtube_on": ligado, "chrome_on": chrome_on,
                     **({"youtube_chave": chave} if chave else {})})
    if os.path.exists(S.YT.arquivo):
        os.remove(S.YT.arquivo)
    S.YT.pedido = {"n": 0, "video": None, "em": 0.0}
    self.ytf = youtube_falso()
    self.addCleanup(self.ytf.fechar)
    self.neko = NekoFalso()
    self.neko.pagina = NEKO_FALSO.encode()
    self.addCleanup(self.neko.fechar)
    self.chrome_abertos = []

    def abrir(cmd, env):
        self.chrome_abertos.append(cmd)
        return chrome_abrir(cmd, env) if chrome_abrir else ProcFalso()
    ch = chrome.Chrome(S.DATA_DIR, S.log, "http://127.0.0.1:9", "", ligado=lambda: S.ler_config()["chrome_on"], disponivel=True,
                       abrir=abrir, vaapi=lambda: "", neko=self.neko.end, chrome_conf=os.path.join(S.DATA_DIR, "google-chrome.conf"),
                       preparar_perfil=lambda p, v: None)
    self.addCleanup(ch.fim.set)
    self.addCleanup(ch.parar)
    for alvo, k, v in ((Y, "API", self.ytf.url), (Y, "OEMBED", self.ytf.url + "/oembed"), (S, "CHROME", ch)):
        p = mock.patch.object(alvo, k, v)
        p.start()
        self.addCleanup(p.stop)
    if not pagina:
        return
    self.abrir()
    self.pg.set_viewport_size({"width": 1440, "height": 900})
    _yt_rotas(self, self.pg, painel)
    self.recarregar()


def _yt_rotas(self, pg, painel=YT_PAINEL):
    self.yt_pedidos = []

    def player(r):
        self.yt_pedidos.append((r.request.url, r.request.headers.get("referer", "")))
        r.fulfill(body=YT_PLAYER, content_type="text/html")
    pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=painel, content_type="text/html"))
    pg.route("https://www.youtube.com/embed/**", player)
    pg.route("https://i.ytimg.com/**", lambda r: r.fulfill(body=YT_PNG, content_type="image/png"))
    # o requestFullscreen do CorrerIA não muda a janela do teste; o do player de mentira é o de verdade
    pg.add_init_script("if (location.hostname !== 'www.youtube.com') Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")


def _yt_cheia(self):
    self.pg.click('[data-a="cheia"]')
    self.pg.wait_for_selector("body.cheia.cab-painel #painel", state="attached")
    fr = self.frame_do_painel()
    fr.wait_for_function("() => window.__c.length >= 1")
    return fr


def _yt_caixa(self, sel):
    b = self.caixa(sel)
    return [round(b[k]) for k in ("x", "y", "width", "height")]


def _yt_embutido(self):
    """O botão do YouTube no alto do painel abre o YouTube no lugar da Conversa. Sem a chave: colar o link (com o Saiba mais
    da chave e do Chrome virtual); o player normal do YouTube (www.youtube.com/embed), com a origem no Referer; o player
    conta o erro (150) e o vídeo que não deixa tocar fora do YouTube mostra o Assistir no YouTube; os Recentes; o Ampliar
    (a tela toda) volta pelo Esc, pelo Voltar do navegador e pelo Voltar discreto; o Fixar deixa a Conversa abrir embaixo."""
    _yt_preparar(self)
    fr = _yt_cheia(self)
    quadro = self.pg.frame_locator("#painel")
    fr.wait_for_function("() => window.__c.at(-1).youtube === true && window.__c.at(-1).youtube_aberto === false")
    quadro.locator("#yt").click()
    self.pg.wait_for_selector("body.yt-on:not(.espera-lugar) #yt-q")
    self.assertEqual(_yt_caixa(self, "#yt"), [900, 70, 500, 780], "no lugar da Conversa (a folha do painel)")
    fr.wait_for_function("() => window.__c.at(-1).youtube_aberto === true")
    self.assertEqual({k: fr.evaluate("window.__c.at(-1)")[k] for k in ("aberta", "fixa", "youtube_aberto")}, {"aberta": False, "fixa": False, "youtube_aberto": True},
                     "a CronologIA nova abre o lugar com o youtube_aberto (a Conversa continua fechada)")
    self.assertEqual(self.pg.get_attribute("#yt-q", "placeholder"), "Cole o link do vídeo")
    self.assertEqual(self.texto("#yt-ir-n"), "Abrir")
    self.assertEqual(self.pg.locator('#yt [data-a="yt-modo"]').count(), 0, "com o Chrome virtual desligado, sem o botão dele")
    self.assertEqual(self.texto("#yt .yt-escolha > .vazio"), "Os vídeos que você abrir aqui ficam em Recentes.")
    # o Saiba mais da chave e o do Chrome virtual
    self.pg.click('#yt [data-a="yt-saiba"][data-v="chave"]')
    self.assertIn("YouTube Data API v3", self.texto("#yt .yt-saiba"))
    self.assertIn("Restrições de API", self.texto("#yt .yt-saiba"), "1.130.0: os mesmos passos do cartão")
    self.assertIn("fora da Tela cheia, e toque em Salvar e testar.", self.texto("#yt .yt-saiba"))
    self.pg.click('#yt [data-a="yt-saiba"][data-v="nv"]')
    self.assertIn("Configurações › Opções › Tela cheia", self.texto("#yt .yt-saiba"))
    self.assertIn("Netflix, Prime Video e Disney+ não tocam nele", self.texto("#yt .yt-saiba"))
    self.pg.click('#yt [data-a="yt-saiba"][data-v="nv"]')
    self.assertEqual(self.pg.locator("#yt .yt-saiba").count(), 0)
    self.pg.screenshot(path=_yt_print("correria-youtube-escolha.png"))
    # o link colado (com o tempo) e o Enter
    self.pg.fill("#yt-q", f"https://youtu.be/{YT_V1}?t=75")
    self.pg.press("#yt-q", "Enter")
    self.pg.wait_for_selector('#yt .yt-tela iframe[title="YouTube"]')
    src = self.pg.get_attribute("#yt .yt-tela iframe", "src")
    u = urllib.parse.urlsplit(src)
    q = dict(urllib.parse.parse_qsl(u.query))
    origem = self.url.rstrip("/")
    self.assertEqual((u.netloc, u.path), ("www.youtube.com", f"/embed/{YT_V1}"), "o player normal, não o nocookie")
    self.assertEqual({k: q.get(k) for k in ("autoplay", "enablejsapi", "origin", "start", "fs", "rel")},
                     {"autoplay": "1", "enablejsapi": "1", "origin": origem, "start": "75", "fs": "1", "rel": "0"})
    ifr = self.pg.locator("#yt .yt-tela iframe")
    self.assertEqual((ifr.get_attribute("referrerpolicy"), ifr.get_attribute("allowfullscreen")), ("strict-origin-when-cross-origin", ""))
    self.assertEqual(ifr.get_attribute("sandbox"), "allow-scripts allow-same-origin allow-presentation",
                     "1.157.0: o quadro fechado (o título e o logo do player não abrem o navegador)")
    self.assertNotIn("playlist", q, "o link colado não tem fila")
    self.assertEqual(self.pg.locator('#yt [data-a="yt-proxima"]').count(), 0, "sem fila, sem a Próxima")
    self.assertIn("fullscreen", ifr.get_attribute("allow"))
    self.assertTrue(esperar(lambda: self.yt_pedidos))
    self.assertEqual(self.yt_pedidos[-1][1], origem + "/", "o Referer com a origem (sem ele, o YouTube recusa: erro 153)")
    self.assertEqual(self.texto("#yt .yt-tit"), "Vídeo de teste da Ana", "o título pelo oEmbed")
    player = esperar_quadro(self.pg, lambda x: "youtube.com/embed" in x)
    player.wait_for_function("() => window.__ouvindo > 0")
    self.assertEqual(_yt_caixa(self, "#yt .yt-tela iframe")[2], 498, "o vídeo na largura do lugar")
    self.pg.screenshot(path=_yt_print("correria-youtube.png"))
    # o Ampliar: a tela toda; o Esc, o Voltar do navegador e o Voltar discreto voltam (a Tela cheia continua)
    for volta in ("esc", "voltar-do-navegador", "voltar"):
        self.pg.click('#yt [data-a="yt-amplo"]')
        self.pg.wait_for_selector("body.yt-amplo", state="attached")
        self.assertEqual(_yt_caixa(self, "#yt"), [0, 0, 1440, 900], "a tela toda")
        self.assertFalse(self.pg.locator("#yt .yt-cab").is_visible())
        if volta == "esc":
            self.pg.keyboard.press("Escape")
        elif volta == "voltar-do-navegador":
            self.pg.go_back()
        else:
            self.pg.hover("#yt .yt-voltar")
            self.pg.click("#yt .yt-voltar")
        self.pg.wait_for_selector("body.yt-on:not(.yt-amplo)", state="attached")
        self.assertEqual((self.pg.locator("body.cheia").count(), _yt_caixa(self, "#yt")), (1, [900, 70, 500, 780]), volta)
    self.assertEqual(self.pg.locator("#yt .yt-tela iframe").count(), 1, "o mesmo player (não recarrega)")
    # o erro do player (150): 1.157.0, sem o Assistir no YouTube (abria o navegador); o Outro vídeo
    self.pg.click('#yt [data-a="yt-outro"]')
    self.pg.wait_for_selector("#yt-q")
    self.assertEqual(self.pg.locator("#yt .yt-lista .yt-txt b").all_inner_texts(), ["Vídeo de teste da Ana"], "nos Recentes")
    self.pg.fill("#yt-q", f"https://www.youtube.com/watch?v={YT_ERRO}")
    self.pg.click('#yt [data-a="yt-ir"]')
    self.pg.wait_for_selector("#yt .yt-erro:not([hidden])")
    self.assertEqual(self.texto("#yt .yt-erro p"), "Este vídeo não toca fora do YouTube.")
    self.assertEqual(self.pg.locator("#yt a[target=_blank]").count(), 0, "nenhum link para fora da Tela cheia")
    self.assertEqual(self.pg.locator("#yt .yt-erro .btn").all_inner_texts(), ["Outro vídeo"])
    self.assertEqual(self.pg.locator('#yt [data-a="yt-proxima"]').count(), 0)
    # o que o oEmbed já diz que não toca fora do YouTube (401): o aviso na hora
    self.pg.click('#yt .yt-erro [data-a="yt-outro"]')
    self.pg.fill("#yt-q", YT_V2)
    self.pg.click('#yt [data-a="yt-ir"]')
    self.pg.wait_for_function("v => !document.querySelector('#yt .yt-erro').hidden && (document.querySelector('#yt .yt-tela iframe') || {src: ''}).src.includes(v)", arg=YT_V2)
    self.pg.screenshot(path=_yt_print("correria-youtube-erro.png"))
    # um dos Recentes
    self.pg.click('#yt [data-a="yt-outro"]')
    self.pg.click(f'#yt .yt-ir[data-id="{YT_V1}"]')
    self.pg.wait_for_function("v => (document.querySelector('#yt .yt-tela iframe') || {src: ''}).src.includes(v)", arg=YT_V1)
    self.assertTrue(self.pg.locator("#yt .yt-erro").is_hidden())
    # Fixado: a Conversa abre embaixo dele (os dois); sem o Fixar, abrir a Conversa fecha o YouTube
    self.pg.click('#yt [data-a="yt-fixar"]')
    self.assertEqual(self.pg.evaluate("localStorage.getItem('correria-youtube-fixo')"), "1")
    quadro.locator("#conv").click()
    self.pg.wait_for_selector("body.yt-on.yt-junto:not(.recolhida) #ch-txt")
    yt, app = _yt_caixa(self, "#yt"), _yt_caixa(self, "#app")
    self.assertEqual(yt[:3], [900, 70, 500], "o YouTube em cima")
    self.assertEqual(yt[3], round(500 * 9 / 16 + 66), "o vídeo inteiro na largura")
    self.assertEqual((app[0], app[1], app[2], app[1] + app[3]), (900, 70 + yt[3] + 12, 500, 850), "a Conversa embaixo, até o fim do lugar")
    self.assertEqual(self.pg.locator('.cab-bts [data-a="yt-abrir"]').count(), 0, "o botão do YouTube está no painel")
    self.pg.screenshot(path=_yt_print("correria-youtube-e-conversa.png"))
    quadro.locator("#conv").click()  # recolhe a Conversa: o YouTube fica com o lugar
    self.pg.wait_for_selector("body.yt-on.recolhida:not(.yt-junto)", state="attached")
    self.assertEqual(_yt_caixa(self, "#yt"), [900, 70, 500, 780])
    self.pg.click('#yt [data-a="yt-fixar"]')
    quadro.locator("#conv").click()
    self.pg.wait_for_selector("body:not(.yt-on):not(.recolhida) #ch-txt")
    fr.wait_for_function("() => window.__c.at(-1).youtube_aberto === false && window.__c.at(-1).aberta === true")
    # de novo pelo botão do painel (a Conversa fecha) e o X
    quadro.locator("#yt").click()
    self.pg.wait_for_selector("body.yt-on.recolhida #yt-q")
    self.pg.click('#yt [data-a="yt-fechar"]')
    self.pg.wait_for_selector("body:not(.yt-on)", state="attached")
    fr.wait_for_function("() => window.__c.at(-1).youtube_aberto === false && window.__c.at(-1).aberta === false")
    self.assertTrue(quadro.locator("#folha").is_visible(), "a folha volta")
    # fixado, abre junto com a Tela cheia; saindo, fecha
    self.pg.evaluate("localStorage.setItem('correria-youtube-fixo', '1')")
    quadro.locator("#sair").click()
    self.pg.wait_for_function("() => !document.body.classList.contains('cheia') && !document.querySelector('#yt')")
    self.pg.click('[data-a="cheia"]')
    self.pg.wait_for_selector("body.cheia.yt-on #yt-q")
    self.assertEqual([x["id"] for x in S.YT.recentes()], [YT_V1, YT_V2, YT_ERRO], "os Recentes ficam no servidor")


def _yt_busca(self):
    """Com a chave (Integrações › YouTube): o campo também procura; os resultados com a capa; um toque abre; os Recentes
    saem pelo X."""
    _yt_preparar(self, chave=YT_CHAVE)
    _yt_cheia(self)
    self.pg.frame_locator("#painel").locator("#yt").click()
    # o campo aparece na hora; o "procure" vem com o api/youtube (que diz se há a chave)
    self.pg.wait_for_selector('#yt-q[placeholder="Cole o link ou procure"]')
    self.assertEqual(self.pg.locator("#yt .dica:not(.yt-nv-dica)").count(), 0, "com a chave, sem o aviso dela")
    self.pg.fill("#yt-q", "pão caseiro")
    self.assertEqual(self.texto("#yt-ir-n"), "Procurar")
    self.pg.press("#yt-q", "Enter")
    self.pg.wait_for_selector("#yt .yt-lista .yt-ir")
    self.assertEqual(self.pg.locator("#yt .yt-lista .yt-txt b").all_inner_texts(), ["Pão caseiro & fácil", "Pão de fermentação natural"])
    self.assertEqual(self.pg.locator("#yt .yt-lista .yt-txt small").all_inner_texts(), ["Cozinha da Ana", "Padaria do Beto"])
    self.assertEqual(self.pg.get_attribute("#yt .yt-lista img", "src"), f"https://i.ytimg.com/vi/{YT_V1}/mqdefault.jpg")
    self.pg.wait_for_function("() => [...document.querySelectorAll('#yt .yt-lista img')].every((i) => i.complete && i.naturalWidth > 0)")
    self.pg.screenshot(path=_yt_print("correria-youtube-busca.png"))
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.ytf.pedidos[-1][1]).query)
    self.assertEqual(q["q"], ["pão caseiro"])
    self.pg.click(f'#yt .yt-ir[data-id="{YT_V1}"]')
    self.pg.wait_for_selector('#yt .yt-tela iframe')
    self.assertEqual(self.texto("#yt .yt-tit"), "Pão caseiro & fácil")
    # 1.157.0 (o dono: «ele tem como ir para a próxima musica»): os resultados de baixo na fila do player (a lista fica de
    # fora); a Próxima avança o mesmo player, o título acompanha e, no fim da fila, a Próxima sai
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.pg.get_attribute("#yt .yt-tela iframe", "src")).query))
    self.assertEqual(q.get("playlist"), YT_V2)
    player = esperar_quadro(self.pg, lambda x: "youtube.com/embed" in x)
    player.wait_for_function("() => window.__ouvindo > 0")
    self.assertEqual(self.pg.get_attribute('#yt [data-a="yt-proxima"]', "aria-label"), "Próxima")
    self.pg.click('#yt [data-a="yt-proxima"]')
    self.pg.wait_for_function("() => document.querySelector('#yt .yt-tit').textContent.trim() === 'O segundo da fila'")
    self.assertEqual(player.evaluate("window.__cmds"), ["nextVideo"])
    self.assertEqual(self.pg.locator("#yt .yt-tela iframe").count(), 1, "o mesmo player (não recarrega)")
    self.assertEqual(self.pg.locator('#yt [data-a="yt-proxima"]').count(), 0, "no fim da fila")
    self.pg.click('#yt [data-a="yt-outro"]')
    self.pg.wait_for_selector('#yt [data-a="yt-esquecer"]')
    self.assertEqual(self.pg.locator("#yt .yt-lista .yt-ir").count(), 1, "só os Recentes (os resultados saem)")
    self.pg.click('#yt [data-a="yt-esquecer"]')
    self.pg.wait_for_selector("#yt .yt-escolha > .vazio")
    self.assertEqual(S.YT.recentes(), [])
    # o que a busca não acha, e o erro da chave
    self.ytf.rotas["/search"] = lambda h, c: (200, {"items": []})
    self.pg.fill("#yt-q", "nada")
    self.pg.press("#yt-q", "Enter")
    self.pg.wait_for_function("() => (document.querySelector('#yt .yt-msg') || {textContent: ''}).textContent === 'Nada com esse nome no YouTube.'")
    self.ytf.rotas["/search"] = lambda h, c: (403, {"error": {"errors": [{"reason": "quotaExceeded"}]}})
    self.pg.click('#yt [data-a="yt-ir"]')
    self.pg.wait_for_function("() => (document.querySelector('#yt .yt-msg') || {textContent: ''}).textContent.startsWith('A cota do dia')")
    self.pg.click('#yt [data-a="yt-limpar"]')
    self.assertEqual((self.pg.input_value("#yt-q"), self.pg.locator("#yt .yt-msg").count()), ("", 0))


def _yt_cronologia_de_antes_e_a_ia(self):
    """Com a CronologIA sem o botão do YouTube (o pronto sem youtube): o botão fica no alto da Conversa; aberto, o YouTube
    conta como a Conversa aberta e fixada (a CronologIA de antes abre o lugar e as Anotações abrem embaixo). E o
    youtube_tocar da IA (o Pedir algo, a voz): a Tela cheia abre o vídeo sozinha."""
    _yt_preparar(self, versao="1.184.0", painel=self.PAINEL_FALSO)
    fr = _yt_cheia(self)
    quadro = self.pg.frame_locator("#painel")
    quadro.locator("#conv").click()
    self.pg.wait_for_selector('body:not(.recolhida) .cab-bts [data-a="yt-abrir"]')
    self.pg.click('.cab-bts [data-a="yt-abrir"]')
    self.pg.wait_for_selector("body.yt-on.recolhida:not(.espera-lugar) #yt-q")
    self.assertEqual(_yt_caixa(self, "#yt"), [900, 70, 500, 780])
    fr.wait_for_function("() => window.__c.at(-1).youtube_aberto === true")
    self.assertEqual({k: fr.evaluate("window.__c.at(-1)")[k] for k in ("aberta", "fixa", "youtube", "youtube_aberto")},
                     {"aberta": True, "fixa": True, "youtube": True, "youtube_aberto": True})
    self.assertFalse(quadro.locator("#folha").is_visible())
    self.pg.click('#yt [data-a="yt-fechar"]')
    fr.wait_for_function("() => window.__c.at(-1).aberta === false && window.__c.at(-1).fixa === false")
    self.assertTrue(quadro.locator("#folha").is_visible())
    # a IA pede (youtube_tocar): a Tela cheia, que pergunta a cada 3 segundos, abre o vídeo
    f = S.FERR.achar("youtube_tocar")
    self.assertTrue(esperar(lambda: S.YT.tela_aberta(), 5))
    texto, erro = S.FERR.usar(f, {"link": f"https://youtu.be/{YT_V1}"}, {"id": "person.ana", "nome": "Ana"}, "CorrerIA")
    self.assertEqual((texto, erro), ("Abri «Vídeo de teste da Ana», de Canal da Ana no YouTube da Tela cheia.", False))
    self.pg.wait_for_selector('#yt .yt-tela iframe[title="YouTube"]', timeout=6000)
    self.assertIn(f"/embed/{YT_V1}?", self.pg.get_attribute("#yt .yt-tela iframe", "src"))
    # «abre o YouTube» (sem busca nem link): só a escolha
    self.pg.click('#yt [data-a="yt-fechar"]')
    self.assertEqual(S.FERR.usar(f, {}, None, "CorrerIA"), ("Abri o YouTube na Tela cheia.", False))
    self.pg.wait_for_selector("body.yt-on #yt-q", timeout=6000)


def _yt_chrome_virtual(self):
    """Com a opção Chrome virtual ligada (1.122.0: dentro do CorrerIA): a escolha Embutido ou Chrome virtual; o Chrome
    virtual liga o neko (com o Ligando enquanto isso), espera ficar pronto e abre a tela dele (chrome/, pelo CorrerIA, com o
    login) no mesmo lugar, com o teclado e o mouse chegando nela; a escolha fica guardada no aparelho; numa TV (1920 x 1080)
    cabe no lugar da Conversa."""
    def abrir(cmd, env):
        time.sleep(1)
        return ProcFalso()
    _yt_preparar(self, chrome_on=True, chrome_abrir=abrir)
    _yt_cheia(self)
    self.pg.frame_locator("#painel").locator("#yt").click()
    # 1.137.0 (o dono: "botão embuttido ou chrome deixa no cabeçalho ao lado do pin, da tela cheia e do pesquisar, o botão X
    # troca pelo mesmo botão de retrair do conversar"): um botão no alto, ao lado do alfinete, e o fechar com o ícone do recolher
    bt = self.pg.locator('#yt .yt-cab [data-a="yt-modo"]')
    bt.wait_for()
    self.assertEqual((bt.get_attribute("data-v"), bt.get_attribute("aria-pressed"), bt.get_attribute("aria-label")),
                     ("chrome", "false", "Assistir no Chrome virtual"))
    bs = self.pg.locator("#yt .yt-cab .bt-icone").evaluate_all("bs => bs.map(b => b.dataset.a)")
    self.assertEqual((bs[0], bs[-1]), ("yt-modo", "yt-fechar"), bs)
    self.assertIn("yt-fixar", bs)
    self.assertEqual(self.pg.locator("#yt .chips-tempo").count(), 0, "sem o Embutido e o Chrome virtual de baixo")
    self.assertEqual(self.pg.get_attribute('#yt [data-a="yt-fechar"]', "aria-label"), "Recolher o YouTube")
    self.assertIn('d="m8 9 3 3-3 3"', self.pg.locator('#yt [data-a="yt-fechar"] svg').inner_html(), "o ícone do Recolher a Conversa")
    self.assertEqual(self.pg.locator("#yt .yt-nv-dica").count(), 0, "ligado: sem o Saiba mais dele")
    self.pg.click('#yt [data-v="chrome"]')
    self.pg.wait_for_selector("#yt .yt-carrega")
    self.assertEqual(self.texto("#yt .yt-carrega p"), "Ligando o Chrome virtual…")
    self.pg.screenshot(path=_yt_print("correria-youtube-ligando.png"))
    self.pg.wait_for_selector('#yt .yt-tela iframe[title="Chrome virtual"]', timeout=12000)
    self.assertEqual(self.pg.get_attribute("#yt .yt-tela iframe", "src"), "chrome/?embed=1", "1.136.0: o neko sem a barra dele")
    self.assertEqual(self.chrome_abertos, [[chrome.SUPERVISORD, "-c", chrome.CONF]], "ligou o neko")
    self.assertTrue(any(p[1] == "/api/login" for p in self.neko.pedidos), "o login no neko, pelo CorrerIA")
    self.assertEqual(self.texto("#yt .yt-tit"), "Chrome virtual")
    neko_fr = esperar_quadro(self.pg, lambda x: "/chrome/?embed=1&token=tok-de-mentira" in x)  # o login do neko leva o quadro a outro endereço
    neko_fr.wait_for_function("() => document.hasFocus()")
    self.pg.keyboard.type("Ana")
    self.pg.keyboard.press("Enter")
    caixa = self.pg.locator("#yt .yt-tela iframe").bounding_box()
    self.pg.mouse.click(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
    neko_fr.wait_for_function("() => window.__cliques === 1")
    self.assertEqual(neko_fr.evaluate("window.__teclas"), ["A", "n", "a", "Enter"], "o teclado chega no Chrome virtual")
    self.pg.screenshot(path=_yt_print("correria-youtube-chrome-virtual.png"))
    # 1.136.0 (o dono: "ocupar o card do chrome virtual inteiro?"): a tela virtual no formato do quadro, pedida ao neko (pelo
    # admin) com o tamanho dele e de novo quando ele muda
    telas = lambda: [json.loads(p[3]) for p in self.neko.pedidos if p[1] == "/api/room/screen"]
    _, _, w, h = _yt_caixa(self, "#yt .yt-tela iframe")
    esperar(lambda: telas(), 8)
    self.assertEqual(telas()[-1], {"width": w // 8 * 8, "height": h // 8 * 8, "rate": 30})
    self.pg.set_viewport_size({"width": 1920, "height": 1080})
    self.pg.wait_for_timeout(200)
    x, y, w, h = _yt_caixa(self, "#yt")
    self.assertTrue(x >= 0 and y >= 0 and x + w <= 1920 and y + h <= 1080, (x, y, w, h))
    self.assertEqual(self.pg.evaluate("document.documentElement.scrollWidth"), 1920)
    self.pg.screenshot(path=_yt_print("correria-youtube-chrome-virtual-tv.png"))
    self.pg.set_viewport_size({"width": 1440, "height": 900})
    # o Ampliar (o Voltar discreto: o teclado está no Chrome virtual)
    self.pg.click('#yt [data-a="yt-amplo"]')
    self.pg.wait_for_selector("body.yt-amplo", state="attached")
    self.assertEqual(_yt_caixa(self, "#yt .yt-tela iframe"), [0, 0, 1440, 900])
    esperar(lambda: telas()[-1] == {"width": 1440, "height": 896, "rate": 30}, 8)
    self.assertEqual(telas()[-1], {"width": 1440, "height": 896, "rate": 30}, "o Ampliar: a tela toda")
    self.pg.click("#yt .yt-voltar")
    self.pg.wait_for_selector("body.yt-on:not(.yt-amplo)", state="attached")
    self.assertEqual(self.pg.evaluate("localStorage.getItem('correria-youtube-modo')"), "chrome")
    # fechar e abrir de novo: direto no Chrome virtual (já ligado)
    self.pg.click('#yt [data-a="yt-fechar"]')
    self.pg.frame_locator("#painel").locator("#yt").click()
    self.pg.wait_for_selector('#yt .yt-tela iframe[title="Chrome virtual"]', timeout=8000)
    self.assertEqual(len(self.chrome_abertos), 1, "não liga de novo")
    # 1.155.0 (o dono: "o chrome virtual ocupa CPU… retrair automaticamente… se ngm está mexendo"; "caso eu tenha dockado e
    # fixado essa aba, depois de X tempo sem uso deveria voltar a aba do youtube"): 20 minutos sem mexer, o fixado volta ao
    # player do YouTube e o servidor desliga na hora
    self.pg.click('#yt [data-a="yt-fixar"]')
    self.pg.evaluate("(() => { const t = Date.now() + 21 * 60000; Date.now = () => t; })()")
    self.pg.wait_for_selector("#yt-q", timeout=40000)
    self.assertEqual(self.pg.locator("#yt .yt-tela iframe").count(), 0)
    self.assertTrue(self.pg.locator("body.yt-on").count(), "fixado: o YouTube fica aberto, no player")
    self.assertEqual(self.pg.evaluate("localStorage.getItem('correria-youtube-modo')"), "embutido")
    self.assertEqual(self.pg.evaluate("document.querySelector('#toast').textContent"), "Chrome virtual fechado depois de 20 minutos sem uso.")
    self.assertTrue(esperar(lambda: not S.CHROME.rodando(), 5), "o servidor desliga na hora")
    self.pg.click('#yt [data-a="yt-fixar"]')


def _yt_chrome_virtual_que_nao_liga(self):
    """O neko não liga: o erro dito na tela e o Tentar de novo."""
    def abrir(cmd, env):
        raise OSError("sem o supervisord")
    _yt_preparar(self, chrome_on=True, chrome_abrir=abrir)
    self.pg.evaluate("localStorage.setItem('correria-youtube-modo', 'chrome')")
    self.recarregar()
    _yt_cheia(self)
    self.pg.frame_locator("#painel").locator("#yt").click()
    self.pg.wait_for_selector('#yt [data-a="yt-nv-tentar"]', timeout=8000)
    self.assertEqual(self.texto("#yt .yt-carrega p"), "O Chrome virtual não ligou.")
    self.pg.click('#yt [data-a="yt-nv-tentar"]')
    self.pg.wait_for_selector('#yt .yt-carrega p >> text="Ligando o Chrome virtual…"')
    self.pg.wait_for_selector('#yt [data-a="yt-nv-tentar"]', timeout=8000)
    self.assertEqual(len(self.chrome_abertos), 2)


def _yt_opcoes_e_chave(self):
    """Configurações › Opções › Tela cheia: o YouTube começa desligado (só com a CronologIA dos botões no alto); ligado,
    Integrações › YouTube guarda a chave depois de conferir com o YouTube, e só o fim dela volta para a tela."""
    _yt_preparar(self, ligado=False, pagina=False)
    self.abrir()
    self.opcoes()
    self.assertEqual(self.pg.locator("#youtube").count(), 0, "desligado: sem o cartão em Integrações")
    self.pg.click('.abas [data-v="opcoes"]')
    self.pg.wait_for_selector('#yt-op [data-a="yt-ligar"][aria-checked="false"]')
    self.assertEqual(self.texto("#yt-op b"), "YouTube")
    self.assertEqual(self.pg.locator("#chrome-op").count(), 0, "o YouTube desligado: sem o Chrome virtual")
    self.pg.click('[data-a="yt-ligar"]')
    self.aviso("YouTube ligado")
    self.assertTrue(S.ler_config()["youtube_on"])
    # 1.122.0: o Chrome virtual, embaixo do YouTube, desligado de início
    self.pg.wait_for_selector('#chrome-op [data-a="chrome-ligar"][aria-checked="false"]')
    self.assertEqual(self.texto("#chrome-op b"), "Chrome virtual")
    self.assertIn("Veja o YouTube com a sua conta", self.texto("#chrome-op span"))
    self.pg.click('[data-a="chrome-ligar"]')
    self.aviso("Chrome virtual ligado")
    self.assertTrue(S.ler_config()["chrome_on"])
    self.pg.wait_for_selector('#chrome-op [data-a="chrome-ligar"][aria-checked="true"]')
    self.pg.locator("#tela-cheia").screenshot(path=_yt_print("correria-opcoes-youtube.png"))
    self.pg.click('[data-a="chrome-ligar"]')
    self.aviso("Chrome virtual desligado")
    self.assertFalse(S.ler_config()["chrome_on"])
    # fora do amd64: a linha diz o porquê, sem a chave (no celular, 390 px)
    S.CHROME._disp = False
    self.recarregar()
    self.pg.wait_for_selector("#ch-txt")
    self.opcoes("opcoes")
    self.pg.wait_for_selector("#yt-op")
    self.assertEqual(self.pg.locator("#chrome-op").count(), 0, "1.137.0 (o dono: «ok, pode seguir»): onde nunca funciona, a linha some")
    self.assertEqual(self.pg.locator("#chrome-op .sw").count(), 0)
    self.assertLessEqual(self.pg.evaluate("document.documentElement.scrollWidth"), 390)
    self.pg.locator("#tela-cheia").screenshot(path=_yt_print("correria-opcoes-chrome-390.png"))
    S.CHROME._disp = True
    self.recarregar()
    self.pg.wait_for_selector("#ch-txt")
    self.opcoes("apps")
    self.pg.wait_for_selector("#youtube #f-yt-chave")
    self.assertEqual(self.pg.locator("#youtube .status").count(), 0)
    self.assertEqual(self.pg.locator("#youtube .yt-como").count(), 0, "sem a chave, os passos abertos, sem a dobra")
    self.assertIn("Cole aqui e toque em Salvar e testar.", self.texto("#youtube .yt-saiba"))
    self.pg.fill("#f-yt-chave", "errada" + "x" * 20)
    self.pg.click('[data-a="yt-chave-salvar"]')
    self.aviso("A chave do YouTube não vale. Confira em Configurações › Integrações › YouTube.")
    self.assertEqual(S.ler_config()["youtube_chave"], "")
    self.pg.fill("#f-yt-chave", YT_CHAVE)
    self.pg.click('[data-a="yt-chave-salvar"]')
    self.aviso("Chave do YouTube funcionando")
    self.pg.wait_for_selector("#youtube .status")
    self.assertEqual(self.texto("#youtube .status"), f"Chave ••••{YT_CHAVE[-4:]} · funcionando")
    # 1.130.0 (o dono: «colocar aqui igual os outros, orientações e links para criação da chave»): com a chave, os passos
    # numa dobra fechada, com os mesmos links; aberta, continua aberta quando a tela se redesenha
    self.assertEqual(self.texto("#youtube .yt-como summary"), "Como criar outra chave")
    self.assertFalse(self.pg.eval_on_selector("#youtube .yt-como", "d => d.open"), "fechada com a chave")
    self.pg.click("#youtube .yt-como summary")
    passos = self.texto("#youtube .yt-como .yt-saiba")
    for t in ("vale até 100 buscas por dia", "o mesmo do Gemini Notebook", "Criar credenciais › Chave de API",
              "Editar chave de API › Restrições de API", "A restrição de aplicativo não precisa.", "Cole aqui e toque em Salvar e testar."):
        self.assertIn(t, passos)
    links = self.pg.eval_on_selector_all("#youtube .yt-como a", "els => els.map(a => [a.textContent, a.href, a.target])")
    self.assertEqual(links, [["Google Cloud", "https://console.cloud.google.com/projectcreate", "_blank"],
                             ["YouTube Data API v3", "https://console.cloud.google.com/apis/library/youtube.googleapis.com", "_blank"],
                             ["Credenciais", "https://console.cloud.google.com/apis/credentials", "_blank"]])
    self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
    self.pg.wait_for_timeout(200)
    self.assertTrue(self.pg.eval_on_selector("#youtube .yt-como", "d => d.open"), "aberta, continua aberta")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
    self.assertEqual(self.pg.input_value("#f-yt-chave"), "")
    self.assertNotIn(YT_CHAVE, self.pg.content(), "a chave nunca volta para a tela")
    self.assertEqual(S.ler_config()["youtube_chave"], YT_CHAVE)
    self.pg.locator("#youtube").screenshot(path=_yt_print("correria-integracoes-youtube.png"))
    self.pg.click('[data-a="yt-chave-apagar"]')
    self.aviso("Chave do YouTube apagada")
    self.assertEqual(S.ler_config()["youtube_chave"], "")
    # sem a CronologIA dos botões no alto, a opção não aparece
    with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
        json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.90.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
    self.recarregar()
    self.pg.wait_for_selector("#ch-txt")
    self.opcoes("opcoes")
    self.pg.wait_for_selector("#tela-cheia")
    self.assertEqual(self.pg.locator("#yt-op").count(), 0)


def _yt_csp(self):
    """Com a CSP do app valendo: o player do YouTube (frame-src) e as capas (img-src) abrem, sem nada recusado."""
    _yt_preparar(self, chave=YT_CHAVE, pagina=False)
    pg = self.nav.new_page(viewport={"width": 1440, "height": 900}, bypass_csp=False)
    self.addCleanup(pg.close)
    pg.set_default_timeout(8000)
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.add_init_script("window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI), true)")
    _yt_rotas(self, pg)
    pg.goto(self.url)
    pg.wait_for_selector("#ch-txt")
    pg.click('[data-a="cheia"]')
    pg.frame_locator("#painel").locator("#yt").click()
    pg.wait_for_selector('#yt-q[placeholder="Cole o link ou procure"]')  # o campo chega antes do api/youtube dizer que há a chave
    pg.fill("#yt-q", "pão")
    pg.press("#yt-q", "Enter")
    pg.wait_for_selector("#yt .yt-lista img")
    pg.click(f'#yt .yt-ir[data-id="{YT_V1}"]')
    pg.wait_for_selector('#yt .yt-tela iframe[title="YouTube"]')
    pg.frame_locator("#yt .yt-tela iframe").locator("#fs").wait_for()
    pg.wait_for_timeout(300)
    self.assertEqual(pg.evaluate("window.__csp"), [], "nada recusado pela CSP")
    self.assertEqual(erros, [])


def _yt_sair_da_tela_toda_do_video(self):
    """1.135.0 (o dono: "se eu entro em tela cheia no youtube quando aperto para sair da tela cheia ou aperto esc ele sai da
    tela cheia do correria"): a saída da tela toda do vídeo (o botão do player ou o Esc, que tira as duas no navegador) não
    sai da Tela cheia: o monitor todo volta na hora ou, sem o toque, no próximo toque; a saída de verdade continua saindo."""
    _yt_preparar(self)
    fr = _yt_cheia(self)
    fr.wait_for_function("() => window.__c.at(-1).youtube === true")
    self.pg.frame_locator("#painel").locator("#yt").click()
    self.pg.wait_for_selector("body.yt-on:not(.espera-lugar) #yt-q")
    passos = self.pg.evaluate("""async () => {
      let fs = document.documentElement, nega = false;
      window.__rf = 0;
      Element.prototype.requestFullscreen = function () { window.__rf++; return nega ? Promise.reject(new Error('sem toque')) : Promise.resolve(); };
      Object.defineProperty(document, 'fullscreenElement', { configurable: true, get: () => fs });
      const ev = () => document.dispatchEvent(new Event('fullscreenchange'));
      const vez = () => new Promise(r => setTimeout(r, 30));
      const out = [];
      ev();                                                  // a Tela cheia no monitor todo
      fs = document.querySelector('#yt-q'); ev();            // o vídeo em tela toda
      fs = null; ev(); await vez();                          // o botão do player: volta na hora
      out.push([document.body.classList.contains('cheia'), window.__rf]);
      fs = document.documentElement; ev();
      fs = document.querySelector('#yt-q'); ev();
      nega = true; fs = null; ev(); await vez();             // o Esc: o navegador não deixa sem um toque
      out.push([document.body.classList.contains('cheia'), window.__rf]);
      nega = false; document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); await vez();
      out.push(window.__rf);                                 // o próximo toque volta ao monitor todo
      fs = document.documentElement; ev();
      fs = null; ev(); await vez();                          // a saída da Tela cheia de verdade (o Esc dela)
      out.push(document.body.classList.contains('cheia'));
      return out;
    }""")
    self.assertEqual(passos, [[True, 1], [True, 2], 3, False])


def _yt_tela_toda_do_player(self):
    """O botão de tela toda do player dentro do quadro do Home Assistant (a mesma origem, sem allow, como o painel do app
    no Home Assistant): o quadro deixa (o padrão 'self'), o player ganha o allowfullscreen e a tela toda funciona. Num quadro
    que não deixa (allow="fullscreen 'none'"), o player vem com fs=0 (o Ampliar faz o papel)."""
    _yt_preparar(self, pagina=False)
    for allow, pode in (("", True), ("fullscreen 'none'", False)):
        pg = self.nav.new_page(viewport={"width": 1440, "height": 900})
        pg.set_default_timeout(8000)
        _yt_rotas(self, pg)
        atr = f'allow="{allow}" ' if allow else ""
        casa = ('<!doctype html><meta charset="utf-8"><body style="margin:0">'
                f'<iframe id="ha" src="/" {atr}style="width:1440px;height:900px;border:0;display:block"></iframe>')
        pg.route("**/casa-yt", (lambda c: lambda r: r.fulfill(body=c, content_type="text/html"))(casa))
        pg.goto(self.url + "casa-yt")
        ha = pg.frame_locator("#ha")
        ha.locator("#ch-txt").wait_for()
        dentro = esperar_quadro(pg, lambda u: u.rstrip("/").endswith(str(self.srv.server_address[1])))
        self.assertEqual(dentro.evaluate("document.fullscreenEnabled"), pode, allow)
        ha.locator('[data-a="cheia"]').click()
        ha.frame_locator("#painel").locator("#yt").click()
        ha.locator("#yt-q").fill(YT_V1)
        ha.locator("#yt-q").press("Enter")
        ifr = ha.locator("#yt .yt-tela iframe")
        ifr.wait_for()
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(ifr.get_attribute("src")).query))
        self.assertEqual((q["fs"], ifr.get_attribute("allowfullscreen")), ("1", "") if pode else ("0", None), allow)
        if pode:
            ha.frame_locator("#yt .yt-tela iframe").locator("#fs").click()
            fr = esperar_quadro(pg, lambda u: "youtube.com/embed" in u)
            fr.wait_for_function("() => window.__fs !== undefined")
            self.assertEqual(fr.evaluate("[window.__fs, !!document.fullscreenElement]"), ["ok", True], "a tela toda do player, de dentro do quadro")
        pg.close()


for _n, _f in (("test_1_120_youtube_embutido", _yt_embutido), ("test_1_120_youtube_busca", _yt_busca),
               ("test_1_120_youtube_cronologia_de_antes_e_a_ia", _yt_cronologia_de_antes_e_a_ia),
               ("test_1_122_youtube_chrome_virtual", _yt_chrome_virtual), ("test_1_122_youtube_chrome_virtual_que_nao_liga", _yt_chrome_virtual_que_nao_liga),
               ("test_1_120_youtube_opcoes_e_chave", _yt_opcoes_e_chave), ("test_1_120_youtube_com_a_csp", _yt_csp),
               ("test_1_120_youtube_tela_toda_do_player", _yt_tela_toda_do_player),
               ("test_1_135_youtube_sair_da_tela_toda_do_video", _yt_sair_da_tela_toda_do_video)):
    setattr(Tela, _n, _f)


def _nb_cartao(self):
    """1.123.0 (o dono: "Faz a integração Gemini notebook no CorrerIA, sei que ele ainda não lê as coisas de lá, mas uma hora
    vai"): Integrações › Gemini Notebook, a 390 e a 1280 px, contra um Google de mentira. Desligado de início; ligado, os
    passos (o «Em produção» e o notebook.google.com), o cliente (só o fim volta), o Entrar com o Google, o endereço do fim
    colado, o notebook, as chaves (1.130.0: sem o plano), o cheio com o Criar notebook novo, os Últimos envios, a novidade e o Desconectar."""
    from tests.test_notebook import GoogleFalso, CID, SEGREDO
    from tests.base import pasta_temp
    import notebook as N
    g = GoogleFalso()
    self.addCleanup(g.fechar)
    nb = N.Notebook(os.path.join(pasta_temp(self), "notebook.json"), S.SHARE_DIR, log=lambda *a: None, dormir=lambda s: None,
                    api=g.url + "/v1", upload=g.url + "/upload/v1", token=g.url + "/token", descoberta=g.url + "/discovery",
                    ligado=lambda: S.ler_config()["notebook_on"])
    p = mock.patch.object(S, "NB", nb)
    p.start()
    self.addCleanup(p.stop)
    self.publicar_app()
    self.abrir()
    self.pg.context.route("https://accounts.google.com/**", lambda r: r.fulfill(body="<p>Consentimento de mentira</p>", content_type="text/html"))
    self.opcoes()
    self.pg.wait_for_selector('#notebook [data-a="nb-ligar"][aria-checked="false"]')
    self.assertEqual(self.pg.locator("#notebook .sub-op").count(), 0, "desligado de início")
    self.assertNotIn("servidores do Google", self.texto("#nb-chave"), "1.137.0 (o dono: \"info inutil, tirar\")")
    self.pg.click('[data-a="nb-ligar"]')
    self.aviso("Gemini Notebook ligado")
    self.pg.wait_for_selector("#f-nb-id")
    passos = self.texto("#notebook .yt-saiba")
    # 1.169.0: o Modo pessoal em primeiro (uma página só), e o caminho de quem já tem um projeto numa frase embaixo
    for t in ("notebook.google.com", "No Modo pessoal do Google Cloud, escolha App para computador", "Já tem um projeto?", "Em produção", "7 dias", "um ID do cliente OAuth do tipo App para computador"):
        self.assertIn(t, passos)
    self.assertNotIn("redirect_uri_mismatch", passos, "1.137.0 (CO4): o aviso do erro só nos passos de entrar")  # 1.127.0: o cliente da Web dá «Erro 400: redirect_uri_mismatch»
    self.pg.click('[data-a="nb-cliente"]')
    self.aviso("Cole o ID e a chave secreta do cliente.")
    self.pg.fill("#f-nb-id", CID)
    self.pg.fill("#f-nb-seg", SEGREDO)
    self.pg.click('[data-a="nb-cliente"]')
    self.aviso("ID do cliente salvo")
    self.pg.wait_for_selector("#f-nb-end")
    self.assertEqual(self.texto("#notebook .status"), "Falta entrar com o Google")
    self.assertIn("Se aparecer redirect_uri_mismatch: o cliente não é do tipo App para computador. Toque em Apagar o ID do cliente",
                  self.texto("#notebook .yt-saiba"), "1.127.0: na hora de entrar, o que fazer com o erro do cliente da Web")
    for larg in (390, 320):
        self.pg.set_viewport_size({"width": larg, "height": 900})
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{larg} px: nada sai da tela")
    self.pg.set_viewport_size({"width": 390, "height": 900})
    self.pg.locator("#notebook").screenshot(path=_yt_print("correria-notebook-entrar.png"))
    # o Entrar com o Google abre o consentimento numa aba (access_type=offline, prompt=consent, o retorno no aparelho)
    with self.pg.context.expect_page() as nova:
        self.pg.click('[data-a="nb-login"]')
    aba = nova.value
    aba.wait_for_url("https://accounts.google.com/**")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(aba.url).query)
    self.assertEqual((q["access_type"], q["prompt"], q["redirect_uri"]), (["offline"], ["consent"], [N.RETORNO]))
    aba.close()
    self.pg.fill("#f-nb-end", f"http://127.0.0.1:8765/?state={q['state'][0]}&code=codigo-ruim")
    self.pg.click('[data-a="nb-concluir"]')
    self.aviso("O login do Google venceu ou foi tirado. Entre com o Google de novo (com o app «Em produção», ele não vence em 7 dias).")
    self.pg.fill("#f-nb-end", f"http://127.0.0.1:8765/?state={q['state'][0]}&code=codigo-bom&scope=x")
    self.pg.click('[data-a="nb-concluir"]')
    self.aviso("Gemini Notebook conectado")
    self.pg.wait_for_selector('#notebook [data-a="nb-desconectar"]')
    self.assertEqual(self.texto("#notebook .status"), "Conectado · Casa · 0 fontes")
    for segredo in (SEGREDO, "rt-inventado-1", "at-1", CID):
        self.assertNotIn(segredo, self.pg.content(), "nenhum segredo na tela")
    # as chaves (1.130.0: o Plano do Google saiu, nada de botões que parecem comprar)
    self.assertEqual(self.pg.locator('#nb-plano, [data-a="nb-plano"]').count(), 0)
    self.assertNotIn("Plano do Google", self.texto("#notebook"))
    self.pg.click('[data-a="nb-enviar"][data-v="resumo"]')
    self.pg.wait_for_selector('[data-a="nb-enviar"][data-v="resumo"][aria-checked="false"]')
    self.assertFalse(nb.enviar_on("resumo"))
    # um envio, a novidade do Google e o cheio
    nb.mandar("Ideias para o fim de semana", "Parque com o Rex.", origem="memoria/b-7f3a-20261213")
    nb.mudar(fontes=50, cheio_em=50, novidades=["notebooks.query"])
    self.recarregar()
    self.pg.wait_for_selector("#ch-txt")
    self.opcoes()
    self.pg.wait_for_selector("#notebook .status.erro")
    self.assertEqual(self.texto("#notebook .status.erro"),
                     "O notebook está cheio com 50 fontes: apague fontes antigas em notebook.google.com ou crie um notebook novo.")
    self.assertEqual(self.texto("#notebook .status"), "Conectado · Casa · 50 fontes")
    self.assertEqual(self.pg.locator("#nb-novidade").count(), 0, "1.137.0: os métodos novos só no registro")
    self.pg.click("#notebook .nb-ult summary")
    self.assertIn("Ideias para o fim de semana", self.texto("#notebook .nb-ult li"))
    self.assertIn("memoria", self.texto("#notebook .nb-ult li"))
    self.pg.set_viewport_size({"width": 1280, "height": 900})
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
    for vez in range(3):  # mudar a largura redesenha a tela: o cartão pode ser trocado no meio da captura
        try:
            self.pg.locator("#notebook").screenshot(path=_yt_print("correria-notebook-1280.png"))
            break
        except Exception:  # noqa: BLE001
            if vez == 2:
                raise
            self.pg.wait_for_timeout(300)
    self.pg.set_viewport_size({"width": 390, "height": 900})
    self.pg.click('[data-a="nb-criar"][data-v="Casa 2"]')
    self.aviso("Notebook «Casa 2» criado")
    self.pg.wait_for_function("() => document.querySelector('#notebook .status').textContent === 'Conectado · Casa 2 · 0 fontes'")
    self.assertTrue(self.pg.evaluate("document.querySelector('#notebook .nb-ult').open"), "os Últimos envios lembram que estavam abertos")
    self.pg.locator("#notebook").screenshot(path=_yt_print("correria-notebook-390.png"))
    # trocar de notebook
    self.pg.click('[data-a="nb-lista"]')
    self.pg.wait_for_selector('[data-a="nb-escolher"][data-v="nb1"]')
    self.pg.click('[data-a="nb-escolher"][data-v="nb1"]')
    self.aviso("Notebook escolhido")
    self.pg.wait_for_selector('[data-a="nb-escolher"]', state="detached")
    self.assertEqual(nb.ler()["notebook"]["nome"], "Casa")
    self.pg.click('[data-a="nb-desconectar"]')
    self.aviso("Gemini Notebook desconectado")
    self.pg.wait_for_selector("#f-nb-end")
    self.pg.click('[data-a="nb-esquecer"]')
    self.aviso("Cliente apagado")
    self.pg.wait_for_selector("#f-nb-id")
    self.pg.click('[data-a="nb-ligar"]')
    self.aviso("Gemini Notebook desligado")
    self.pg.wait_for_selector("#notebook .sub-op", state="detached")


def _nb_sem_notebook(self):
    """1.123.0: conectado numa conta sem notebook: o Ver os meus (vazio) e o Criar notebook («Casa»)."""
    from tests.test_notebook import GoogleFalso, CID, SEGREDO
    from tests.base import pasta_temp
    import notebook as N
    g = GoogleFalso()
    g.notebooks = {}
    self.addCleanup(g.fechar)
    nb = N.Notebook(os.path.join(pasta_temp(self), "notebook.json"), S.SHARE_DIR, log=lambda *a: None, dormir=lambda s: None,
                    api=g.url + "/v1", upload=g.url + "/upload/v1", token=g.url + "/token", descoberta=g.url + "/discovery")
    nb.salvar_cliente(CID, SEGREDO)
    nb.mudar(refresh_token="rt-inventado-1")
    p = mock.patch.object(S, "NB", nb)
    p.start()
    self.addCleanup(p.stop)
    S.salvar_config({"notebook_on": True})
    self.publicar_app()
    self.abrir()
    self.opcoes()
    self.pg.wait_for_selector('#notebook .btn.nova[data-a="nb-criar"][data-v="Casa"]')  # o Criar, em laranja (Nova e Adicionar)
    self.assertEqual(self.texto("#notebook .status"), "Conectado · escolha o notebook")
    self.pg.click('#notebook [data-a="nb-lista"]')
    self.pg.wait_for_selector("#nb-lista .uso-nota")
    self.assertEqual(self.texto("#nb-lista .uso-nota"), "Nenhum notebook seu.")
    g.erros = [(404, {"error": {"message": "Account not found"}})]
    self.pg.click('[data-a="nb-criar"]')
    self.aviso("Abra o notebook.google.com uma vez com essa conta do Google e tente de novo.")
    self.pg.click('[data-a="nb-criar"]')
    self.aviso("Notebook «Casa» criado")
    self.pg.wait_for_selector('#notebook [data-a="nb-desconectar"]')


for _n, _f in (("test_1_123_notebook_o_cartao", _nb_cartao), ("test_1_123_notebook_sem_notebook", _nb_sem_notebook)):
    setattr(Tela, _n, _f)


def _casa_preparar(self, com_numeros=True):
    """Os apps de mentira com a ferramenta indicadores (os números do tests/test_indicadores.py; tudo inventado: Ana, Beto,
    Carla, Davi, o Banco Sol) e o InventarIA de antes, sem ela."""
    from tests.test_rondas import AppDaRonda, com_painel, ferr
    from tests.test_indicadores import IND_F, gerencia, cronologia, odisseia
    for app, nome, dados in (("gerencia", "GerencIA", gerencia()), ("cronologia", "CronologIA", cronologia()), ("odisseia", "OdisseIA", odisseia())):
        a = AppDaRonda(nome, [IND_F] if com_numeros else [ferr("resumo")], {"indicadores": dados})
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, app)
    b = AppDaRonda("InventarIA", [ferr("resumo")], {"resumo": "3 itens."})
    self.addCleanup(b.fechar)
    b.publicar(S.SHARE_DIR, "inventario")
    com_painel("gerencia", "/app/abc_gerencia")
    S.APPS.lista(forcar=True)
    S.APPS._ferr.clear()
    S.IND._guardado.clear()
    S._agora_cache.update(t=0.0, v=None)
    self.addCleanup(S._agora_cache.update, t=0.0, v=None)
    self.addCleanup(S.APPS._ferr.clear)
    self.addCleanup(S.IND._guardado.clear)
    S.salvar_config({"ia_on": False})


def _casa_graficos(self):
    """1.124.0 (o dono: «Gostei de todas as sugestões, faça todas»): os gráficos da casa no fim dos Gráficos, a 390 e a 1280 px:
    a Saúde da casa (a nota, cada app e o que pede atenção), a Carga por pessoa, O que piorou no mês, o Orçamento × realizado e
    O que acaba em 14 dias, cada um com a frase na cor do sinal e o Abrir do app; o InventarIA de antes diz por que falta."""
    _casa_preparar(self)
    self.abrir(espera="#cg-saude_da_casa")
    self.pg.wait_for_selector("#cg-acaba_14_dias")
    ids = self.pg.evaluate("[...document.querySelectorAll('.ag-grade > .ag-casa')].map(c => c.id)")
    self.assertEqual(ids, ["cg-saude_da_casa", "cg-carga_por_pessoa", "cg-o_que_piorou", "cg-orcamento_realizado", "cg-acaba_14_dias"])
    self.assertEqual(self.texto("#cg-saude_da_casa .cg-nota b"), "62")  # 3 ruins em 8 números
    self.assertEqual(self.texto("#cg-saude_da_casa .cg-frase"), "3 números pedem atenção, 2 no GerencIA.")  # 1.158.0: a nota só no número grande
    self.assertEqual(self.pg.get_attribute("#cg-saude_da_casa .cg-frase", "class"), "cg-frase s-neutro")  # de 60 a 79
    self.assertNotEqual(self.pg.evaluate("getComputedStyle(document.querySelector('#cg-saude_da_casa .cg-frase i')).backgroundColor"),
                     self.pg.evaluate("getComputedStyle(document.querySelector('#cg-saude_da_casa li.ruim .cg-v')).color"), "a bolinha do neutro não é a do ruim")
    self.assertEqual([t.split("\n")[0] for t in self.pg.locator("#cg-saude_da_casa .cg-lin .cg-t b").all_inner_texts()],
                     ["Renda comprometida", "Fim do mês", "Rotinas atrasadas"])
    self.assertEqual(self.texto("#cg-saude_da_casa .cg-falta"), "Atualize o InventarIA para ver os números dele.")
    self.assertEqual(self.pg.locator(".ag-casa a, .ag-casa .ag-abrir").count(), 0, "1.160.4: sem o Abrir")
    self.assertEqual(self.texto("#cg-carga_por_pessoa .cg-frase"), "Ana fez 83% do que foi feito em 30 dias: dá para dividir melhor.")
    self.assertEqual(self.pg.locator("#cg-carga_por_pessoa .cg-pn").all_inner_texts(), ["Ana", "Beto", "Carla", "Davi"])
    self.assertEqual(self.pg.locator("#cg-carga_por_pessoa li small").all_inner_texts(),
                     ["Em 30 dias: 30 feitas e 120 pontos.", "Em 30 dias: 6 feitas e 20 pontos.", "4 na fila e 2 em andamento.", "3 na fila."], "1.158.0")
    self.assertEqual(self.pg.locator("#cg-saude_da_casa .cg-apps small").all_inner_texts(), ["1 de 3 pede atenção", "2 de 3 pedem atenção", "tudo bem"], "1.158.0")
    self.assertIn("62% → 70%", self.texto("#cg-o_que_piorou"))
    self.assertEqual(self.pg.get_attribute("#cg-orcamento_realizado .cg-orc li:first-child", "class"), "ruim")
    self.assertEqual(self.texto("#cg-orcamento_realizado .cg-orc li:first-child small"), "R$\u00a01.300 de R$\u00a0950")
    self.assertEqual(self.texto("#cg-acaba_14_dias .cg-frase"), "2 coisas acontecem nos próximos 14 dias.")
    self.assertEqual(self.texto("#cg-acaba_14_dias .cg-falta"), "Atualize o InventarIA para ver os números dele.")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    self.pg.locator("#cg-saude_da_casa").screenshot(path=_yt_print("correria-casa-saude.png"))
    self.pg.screenshot(path=_yt_print("correria-graficos-casa.png"), full_page=True)
    # o título fecha o cartão (como os outros dos Gráficos)
    self.pg.click("#cg-carga_por_pessoa .rot")
    self.pg.wait_for_selector("#cg-carga_por_pessoa.fechada")
    self.pg.click("#cg-carga_por_pessoa .rot")
    self.pg.wait_for_selector("#cg-carga_por_pessoa:not(.fechada)")
    # no computador, em duas colunas (o mosaico)
    self.pg.set_viewport_size({"width": 1280, "height": 900})
    self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('.ag-grade.mosaico')")
    xs = self.pg.evaluate("[...document.querySelectorAll('.ag-grade > .ag-casa')].map(c => Math.round(c.getBoundingClientRect().left))")
    self.assertEqual(len(set(xs)), 2, "duas colunas")
    self.pg.screenshot(path=_yt_print("correria-graficos-casa-pc.png"), full_page=True)


def _casa_sem_numeros(self):
    """1.124.0: nenhum app manda os números ainda (todos de antes): um cartão só, Gráficos da casa, com quem falta; e a Saúde
    da casa que está nos quadros não aparece duas vezes."""
    _casa_preparar(self, com_numeros=False)
    self.abrir(espera="#cg-graficos_da_casa")
    self.assertEqual(self.pg.locator(".ag-casa").count(), 1)
    self.assertEqual(self.pg.locator("#cg-graficos_da_casa .cg-vazio").all_inner_texts(),
                     ["Atualize CronologIA, GerencIA, InventarIA e OdisseIA para ver os números deles."], "1.158.0: numa linha só")
    self.pg.locator("#cg-graficos_da_casa").screenshot(path=_yt_print("correria-casa-sem-numeros.png"))
    _casa_preparar(self)
    q = S.ler_config()["quadro"]
    q["listas"].append({"nome": "Saúde da casa", "pronta": "saude", "ligada": True, "sensores": []})
    S.salvar_config({"quadro": q})
    S._casa_quadro.update(t=0.0, v=None, indo=False)
    self.addCleanup(S._casa_quadro.update, t=0.0, v=None, indo=False)
    S.quadro_saude(esperar=True)
    S._agora_cache.update(t=0.0, v=None)
    self.recarregar()
    self.pg.wait_for_selector("#cg-carga_por_pessoa")
    self.assertEqual(self.pg.locator("#cg-saude_da_casa").count(), 0, "a do quadro já está nos Gráficos")
    self.assertEqual(self.pg.locator("#ag-saude").count(), 1)


for _n, _f in (("test_1_124_graficos_da_casa", _casa_graficos), ("test_1_124_graficos_da_casa_sem_numeros", _casa_sem_numeros)):
    setattr(Tela, _n, _f)


def _quadros_125(self):
    """1.125.0 (o dono: «Já está na fila… de novos templates de quadros?»): os quadros novos nos Gráficos, a 390 px e numa TV
    (1920 x 1080), cada um com as linhas da casa inventada (os exemplos do servidor: Regar as plantas, Jogo Exemplo…)."""
    from unittest import mock
    novos = ("saude", "piorou", "acaba", "orcamento", "pendencias", "paradas_mem", "puladas", "novidades_jogos")
    for alvo, v in (("quadro_casa", S.QUADRO_CASA_EXEMPLO), ("quadro_extras", S.QUADRO_EXTRAS_EXEMPLO), ("quadro_saude", S.QUADRO_SAUDE_EXEMPLO)):
        p = mock.patch.object(S, alvo, return_value=v)
        p.start()
        self.addCleanup(p.stop)
    q = S.ler_config()["quadro"]
    q["listas"] = [dict(l, ligada=False) for l in q["listas"]] + [{"nome": S.quadro.MODELO[t][1], "pronta": t, "ligada": True, "sensores": []} for t in novos]
    S.salvar_config({"quadro": q, "ia_on": False})
    S._agora_cache.update(t=0.0, v=None)
    self.addCleanup(S._agora_cache.update, t=0.0, v=None)
    self.abrir(espera="#ag-novidades_jogos")
    ids = self.pg.evaluate("[...document.querySelectorAll('.ag-grade > section')].map(c => c.id)")
    self.assertEqual([i for i in ids if i[3:] in novos], [f"ag-{t}" for t in novos])
    for sel, txt in (("#ag-pendencias", "Atrasadas"), ("#ag-puladas", "Regar as plantas"), ("#ag-novidades_jogos", "Temporada 5 começa"),
                     ("#ag-orcamento", "R$\u00a01.300 de R$\u00a0950"), ("#ag-acaba", "Caixa negativo"), ("#ag-piorou", "2 → 5"), ("#ag-paradas_mem", "Dias sem escrever")):
        self.assertIn(txt, self.texto(sel), sel)
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    self.pg.screenshot(path=_yt_print("correria-quadros-125.png"), full_page=True)
    self.pg.set_viewport_size({"width": 1920, "height": 1080})
    self.pg.wait_for_timeout(300)
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "TV: nada sai da tela")
    caixas = [self.pg.locator(f"#ag-{t}").bounding_box() for t in novos]
    self.assertTrue(all(b["x"] >= 0 and b["x"] + b["width"] <= 1920 for b in caixas))
    self.assertGreaterEqual(len({round(b["x"]) for b in caixas}), 2, "na TV, o mosaico em colunas")
    self.pg.screenshot(path=_yt_print("correria-quadros-125-tv.png"))


Tela.test_1_125_quadros_novos = _quadros_125


def _relatorio_casa(self):
    """1.127.0 (o dono, à análise das IAs: «pode fazer o 1, 2, 3, 4, 5, 6»): os gráficos da casa também no Relatório, os mesmos
    dos Gráficos (a api/casa/graficos), depois do Por pessoa e antes da marca; o período não lê de novo, e nada sai da tela."""
    _casa_preparar(self)
    S.salvar_config({"ia_on": True, "rondas_on": True})
    self.abrir()
    self.pg.click('.cab-bts [data-a="mais"]')
    self.pg.click('.mais-menu [data-a="tela-relatorio"]')
    self.pg.wait_for_selector("#rel-graficos #cg-acaba_14_dias")
    ids = self.pg.evaluate("[...document.querySelectorAll('.ag-casa')].map(c => c.id)")
    self.assertEqual(ids, ["cg-saude_da_casa", "cg-carga_por_pessoa", "cg-o_que_piorou", "cg-orcamento_realizado", "cg-acaba_14_dias"], "os cinco")
    # 1.137.0 (o dono: "trirar esse texto perdido aqui"): sem a nota «Gráficos da casa»
    self.assertEqual(self.pg.locator("#rel-casa").count(), 0)
    self.assertNotIn("o período e a ronda", self.texto("#app"))
    self.assertEqual(self.texto("#cg-saude_da_casa .cg-nota b"), "62")
    self.assertIn("62% → 70%", self.texto("#cg-o_que_piorou"))
    self.assertEqual(self.texto("#cg-orcamento_realizado .cg-orc li:first-child small"), "R$\u00a01.300 de R$\u00a0950")
    ordem = self.pg.evaluate("[...document.querySelectorAll('#rel-resumo, #rel-graficos, #rel-graficos > .card, .rel-marca')].map(e => e.id || e.className)")
    self.assertEqual((ordem[0], ordem[1], ordem[-1]), ("rel-resumo", "rel-graficos", "rel-marca"))
    self.assertEqual(self.pg.locator("#rel-graficos > .ag-casa").count(), 5, "os da casa na grade")
    self.assertEqual(self.pg.locator("#app > #rel-rondas, #app > #rel-comodos, #app > #rel-pessoas").count(), 0, "os do Relatório também")
    lidos = []
    self.pg.on("request", lambda r: lidos.append(r.url) if "casa/graficos" in r.url else None)
    with self.pg.expect_response(lambda r: "/api/relatorio?" in r.url):
        if not self.pg.locator('#rel-periodo').count():  # 1.160.4: os Filtros do Relatório dobram
            self.pg.click('#rel-filtros')
        self.pg.click('#rel-periodo [data-v="7d"]')
    self.pg.wait_for_function("() => !document.querySelector('#app > .lendo') && document.querySelector('#rel-resumo')")
    self.assertEqual((lidos, self.pg.locator(".ag-casa").count()), ([], 5), "trocar o período não lê de novo os gráficos da casa")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    self.pg.screenshot(path=_yt_print("correria-relatorio-casa.png"), full_page=True)
    # 1.137.0 (o dono: "não está otimizado para 2 colunas igual os outros apps"): no computador, em duas colunas
    self.pg.set_viewport_size({"width": 1280, "height": 900})
    self.pg.wait_for_function("new Set([...document.querySelectorAll('#rel-graficos > .card')].map(c => Math.round(c.getBoundingClientRect().left))).size === 2")
    self.pg.screenshot(path=_yt_print("correria-relatorio-1280.png"), full_page=True)


Tela.test_1_127_relatorio_com_os_graficos_da_casa = _relatorio_casa


def _quadros_128(self):
    """1.128.0 (o dono, à análise das IAs: «pode fazer o 1, 2, 3, 4, 5, 6»): os quatro quadros novos nos Gráficos, com as linhas
    dos exemplos do servidor; o que caiu e o feriado longo em verde, o que subiu em vermelho."""
    from unittest import mock
    novos = ("subiram", "precos", "compras_semana", "feriados")
    p = mock.patch.object(S, "quadro_extras", return_value=S.QUADRO_EXTRAS_EXEMPLO)
    p.start()
    self.addCleanup(p.stop)
    q = S.ler_config()["quadro"]
    q["listas"] = [dict(l, ligada=False) for l in q["listas"]] + [{"nome": S.quadro.MODELO[t][1], "pronta": t, "ligada": True, "sensores": []} for t in novos]
    S.salvar_config({"quadro": q, "ia_on": False})
    S._agora_cache.update(t=0.0, v=None)
    self.addCleanup(S._agora_cache.update, t=0.0, v=None)
    self.abrir(espera="#ag-feriados")
    for sel, txt in (("#ag-subiram", "Mercado"), ("#ag-subiram", "+R$\u00a0200,00"), ("#ag-precos", "Arroz 5 kg"), ("#ag-compras_semana", "Mais barato: Mercado Sol"),
                     ("#ag-compras_semana", "Café em pó"), ("#ag-feriados", "Feriado Exemplo")):
        self.assertIn(txt, self.texto(sel), sel)
    self.assertEqual((self.pg.locator("#ag-precos li.ok").count(), self.pg.locator("#ag-precos li.alerta").count()), (1, 1), "caiu em verde, subiu em vermelho")
    self.assertEqual(self.pg.locator("#ag-subiram li.atrasado").count(), 2, "as que subiram em vermelho")
    self.assertEqual(self.pg.locator("#ag-compras_semana li.atrasado").count(), 1, "o que está na hora de repor")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    self.pg.screenshot(path=_yt_print("correria-quadros-128.png"), full_page=True)


Tela.test_1_128_quadros_novos = _quadros_128


def _central_cartoes(self):
    """1.131.0 (o dono: «Claude direto e Gemini direto»; «o correria seja a central dessa configuração»): Integrações ›
    Gemini, Claude e Chaves para os apps, a 390 px, contra um Google e uma Anthropic de mentira: sem a chave, os passos
    abertos e nada da central; Salvar e testar (a errada não fica), só o fim volta, o modelo numa caixa de seleção, os
    limites, quem usou, o Uso da IA com o nome do app e o custo, a chave que desliga e o Apagar."""
    from tests import test_central as TC
    import provedores as P
    import central as C
    f = TC.Falsos()
    self.addCleanup(f.fechar)
    for k, v in (("GEMINI_API", f.google.url), ("CLAUDE_API", f.claude.url), ("dormir", lambda s: None)):
        p = mock.patch.object(P, k, v)
        p.start()
        self.addCleanup(p.stop)
    self.publicar_app()
    self.abrir()
    self.opcoes()
    self.pg.wait_for_selector("#ch-gemini #f-ch-gemini")
    ordem = self.pg.eval_on_selector_all("section.card", "els => els.map(e => e.id).filter(Boolean)")
    self.assertEqual(ordem[:5], ["apps", "ia", "memoria-ia", "falar", "uso"], "a ordem da família: a IA, a Memória, o Falar e o Uso")
    self.assertEqual(ordem[5], "ch-gemini", "as integrações daqui começam pelo Gemini")
    self.assertEqual(ordem[ordem.index("ch-gemini") + 1], "ch-claude", "o Claude logo depois do Gemini")
    self.assertEqual(self.pg.locator("#central").count(), 0, "sem chave nenhuma, sem as Chaves para os apps")
    self.assertEqual(self.pg.locator("#ch-gemini .status, #ch-gemini .ch-como, #ch-gemini select").count(), 0, "sem a chave, os passos abertos")
    self.assertEqual(self.pg.locator("#ch-gemini .uso-nota, #ch-claude .uso-nota").count(), 0, "sem as notas que não ajudam (1.135.0)")
    links = self.pg.eval_on_selector_all("#ch-gemini .yt-saiba a", "els => els.map(a => [a.textContent, a.href, a.target])")
    self.assertEqual(links[0], ["Google AI Studio", "https://aistudio.google.com/apikey", "_blank"])
    self.assertIn(["API Keys", "https://platform.claude.com/settings/keys", "_blank"],
                  self.pg.eval_on_selector_all("#ch-claude .yt-saiba a", "els => els.map(a => [a.textContent, a.href, a.target])"))
    # a errada não fica
    self.pg.fill("#f-ch-gemini", "teste-outra-chave-que-nao-vale_" + "x" * 14)
    self.pg.click('[data-a="ch-salvar"][data-v="gemini"]')
    self.pg.wait_for_function("() => document.querySelector('#toast').textContent.includes('recusou a chave do Gemini')")
    self.assertEqual(S.ler_config()["gemini_chave"], "")
    self.pg.fill("#f-ch-gemini", TC.GEMINI)
    self.pg.click('[data-a="ch-salvar"][data-v="gemini"]')
    self.aviso("Chave do Gemini funcionando")
    self.pg.wait_for_selector("#ch-gemini .status")
    self.assertEqual(self.texto("#ch-gemini .status"), f"Chave ••••{TC.GEMINI[-4:]} · funcionando")
    self.assertFalse(self.pg.eval_on_selector("#ch-gemini .ch-como", "d => d.open"), "com a chave, os passos na dobra fechada")
    self.assertEqual(self.pg.eval_on_selector_all("#f-ch-gemini-modelo option", "os => os.map(o => o.textContent)"),
                     ["O mais novo", "Helium", "4 Neon", "4 Carbon · o mais capaz", "3.8 Flash", "3.5 Flash-Lite · o mais barato"], "1.158.0: sem o nome da IA, que está no cartão")
    self.assertEqual(self.pg.input_value("#f-ch-gemini-modelo"), "gemini-helium")
    self.pg.select_option("#f-ch-gemini-modelo", "gemini-4-carbon")
    self.aviso("Modelo: Gemini 4 Carbon")
    self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-4-carbon")
    self.pg.fill("#f-ch-claude", TC.CLAUDE)
    self.pg.click('[data-a="ch-salvar"][data-v="claude"]')
    self.aviso("Chave do Claude funcionando")
    self.pg.wait_for_selector("#f-ch-claude-modelo")
    self.assertEqual(self.pg.eval_on_selector_all("#f-ch-claude-modelo option", "os => os.map(o => o.textContent)"),
                     ["O mais novo", "Fable 5.2 · o mais capaz", "Opus 5.6", "Sonnet 5.6", "Haiku 5.5 · o mais barato"])
    self.assertEqual(self.pg.input_value("#f-ch-claude-modelo"), "claude-opus-5-6")
    # as Chaves para os apps: ligada de início, os limites e quem usou
    self.pg.wait_for_selector('#central [data-a="central-ligar"][aria-checked="true"]')
    self.pg.select_option("#f-lim-buscar", "10")
    self.aviso("Limite salvo")
    self.assertEqual(S.ler_config()["central_limites"]["buscar"], 10)
    self.assertFalse(self.pg.eval_on_selector("#central details.ch-usado", "d => d.open"), "1.137.1: o Quem usou começa recolhido")
    self.assertEqual(self.texto("#central .ch-usado summary"), "Quem usou")
    self.assertEqual(self.texto("#central .sub-box .como"), "Limite de cada app")
    self.pg.click("#central .ch-usado summary")
    self.assertIn("Nenhum app usou.", self.texto("#central .ch-usado"))
    os.makedirs(os.path.join(S.SHARE_DIR, "economia"), exist_ok=True)
    with open(os.path.join(S.SHARE_DIR, "economia", "correria.json"), "w") as arq:
        json.dump({"app": "economia", "nome": "EconomIA", "url": "http://127.0.0.1:9", "chave": TC.CHAVE_APP}, arq)
    cab = {"X-App": "economia", "Authorization": "Bearer " + TC.CHAVE_APP}
    self.assertEqual(S.CENTRAL.atender("/api/central/buscar", cab, {"pergunta": "preço do café"}, S.ler_config())[0], 200)
    self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
    self.pg.wait_for_function("() => document.querySelector('#central .ch-usado').textContent.includes('EconomIA')")
    self.assertEqual(self.pg.eval_on_selector("#central .ch-usado li", "li => [...li.children].map(x => x.textContent).slice(0, 2)"), ["EconomIA", "pesquisa na internet"])
    self.assertIn("1 vez hoje", self.texto("#central .ch-usado"))
    self.assertEqual(self.texto("#central .ch-usado summary"), "Quem usou (1)")
    self.assertIn("EconomIA: pesquisa na internet", self.texto("#uso"))
    self.assertIn("Custo do mês do Claude API e do Gemini API", self.texto("#uso"))
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    conteudo = self.pg.content()
    self.assertNotIn(TC.GEMINI, conteudo, "a chave nunca volta para a tela")
    self.assertNotIn(TC.CLAUDE, conteudo)
    self.pg.locator("#ch-gemini").screenshot(path=_yt_print("correria-integracoes-gemini.png"))
    self.pg.locator("#central").screenshot(path=_yt_print("correria-integracoes-central.png"))
    # desligada, os apps não usam; o Apagar tira a chave
    self.pg.click('[data-a="central-ligar"]')
    self.aviso("Os outros apps não usam mais as chaves daqui")
    self.assertFalse(S.ler_config()["central_apps"])
    self.assertEqual(self.pg.locator("#central .sub-op").count(), 0)
    self.assertEqual(S.CENTRAL.atender("/api/central/buscar", cab, {"pergunta": "preço do café"}, S.ler_config())[0], 403)
    self.pg.click('[data-a="ch-apagar"][data-v="claude"]')
    self.aviso("Chave do Claude apagada")
    self.assertEqual(S.ler_config()["claude_chave"], "")
    self.assertEqual(C.Central.info(S.ler_config(), "u", None), {"versao": 1, "url": "u", "ip_url": None})


Tela.test_1_131_claude_e_gemini_direto = _central_cartoes

if __name__ == "__main__":
    unittest.main()


def _claude_na_conversa(self):
    """1.132.0 (o dono: «Claude direto e Gemini direto»; «tem que ter como configurar os dois»): Integrações › IA, a 390 px:
    «Quem responde na Conversa» é uma caixa de seleção de verdade, com o Claude direto só com a chave dele; escolhido, o
    estado diz quem responde; e as fontes da busca na web aparecem em links embaixo da resposta."""
    from tests import test_central as TC
    self.publicar_app()
    self.abrir()
    self.opcoes()
    self.pg.wait_for_selector("#ia")
    self.assertNotIn("Claude API", self.pg.eval_on_selector_all("#f-ia option", "os => os.map(o => o.textContent.trim())"), "sem a chave do Claude, sem ele na escolha")
    S.salvar_config({"claude_chave": TC.CLAUDE})
    self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
    self.pg.wait_for_selector('#f-ia option[value="claude"]', state="attached")
    # 1.142.0 (o dono: «Primeiro vamos separar em conversas, imagens, internet igual dos outros apps»): o Claude API nas três escolhas
    self.assertEqual(self.pg.locator("select#f-ia.inp").count(), 1, "uma caixa de seleção de verdade (o selectsheet)")
    self.assertEqual(self.texto('label[for="f-ia"]'), "Para conversar")
    self.assertEqual(self.pg.eval_on_selector_all("#f-ia option", "os => os.map(o => o.textContent.trim())"), ["Padrão do Home Assistant", "IA de exemplo", "Outra IA", "Claude API"])
    self.assertEqual(self.pg.eval_on_selector_all("#f-ia-fotos option", "os => os.map(o => o.textContent.trim())"), ["Igual à de conversar", "IA de exemplo", "Outra IA (só texto)", "Claude API"])
    self.assertEqual(self.pg.eval_on_selector_all("#f-ia-pesquisa option", "os => os.map(o => o.textContent.trim())"), ["Igual à de conversar", "IA de exemplo", "Outra IA", "Claude API"])
    self.pg.select_option("#f-ia", "claude")
    self.aviso("IA para conversar: Claude API")
    self.assertEqual(S.ler_config()["conversa_ia"], "claude")
    self.pg.wait_for_function("() => document.querySelector('#ia .status').textContent.includes('Claude API')")
    self.assertNotIn("IA do Home Assistant", self.texto("#ia .status"), "1.135.0: sem reserva")
    self.assertEqual(self.pg.locator("#f-ia-fotos, #f-ia-pesquisa").count(), 2, "1.142.0: as três escolhas ficam, como nos outros apps")
    self.assertNotIn("busca na web ligada", self.texto("#ia"), "a pesquisa igual à de conversar, pelo Claude: sem a nota do Home Assistant")
    self.pg.select_option("#f-ia-fotos", "claude")
    self.aviso("IA para ler fotos e PDFs: Claude API")
    self.pg.select_option("#f-ia-pesquisa", "ai_task.ia_de_exemplo")
    self.aviso("IA para pesquisar na internet: IA de exemplo")
    self.assertEqual((S.ler_config()["ia_fotos"], S.ler_config()["ia_pesquisa"]), ("claude", "ai_task.ia_de_exemplo"))
    self.pg.wait_for_function("() => document.querySelector('#ia').textContent.includes('busca na web ligada')")
    self.assertIn("o Claude pode responder na Conversa", self.texto("#ch-claude .lead"))
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    self.assertNotIn(TC.CLAUDE, self.pg.content(), "a chave nunca volta para a tela")
    self.pg.locator("#ia").screenshot(path=_yt_print("correria-ia-quem-responde.png"))
    S.salvar_config({"ia_fotos": "", "ia_pesquisa": ""})
    # as fontes da busca na web, embaixo da resposta, em links que abrem fora
    S._gravar_tela("_", [{"papel": "eu", "texto": "Quanto está o pão na Padaria Exemplo?", "em": S.agora_iso()},
                         {"papel": "ia", "texto": "Está R$ 10,00.", "em": S.agora_iso(), "app": "CorrerIA",
                          "fontes": [{"titulo": "Padaria Exemplo", "url": "https://padaria-exemplo.com.br/pao"}, {"titulo": "ruim", "url": "javascript:alert(1)"},
                                     {"titulo": "Preço do pão francês na cidade, semana a semana, no Jornal Exemplo", "url": "https://jornal-exemplo.com.br/pao"}]}])
    self.pg.goto(self.url)
    self.pg.wait_for_selector(".ch-fontes a")
    self.assertEqual(self.pg.eval_on_selector_all(".ch-fontes a", "els => els.map(a => [a.textContent, a.href, a.target])"),
                     [["Padaria Exemplo", "https://padaria-exemplo.com.br/pao", "_blank"],
                      ["Preço do pão francês na cidade, semana a semana, no Jornal Exemplo", "https://jornal-exemplo.com.br/pao", "_blank"]])
    # 1.158.0: uma fonte por linha, cada uma com o globo ao lado (vinham em escada: o globo numa linha, cada link num lugar)
    f = self.pg.evaluate("""() => [...document.querySelectorAll('.ch-fontes a')].map(a => { const g = a.parentNode.querySelector('svg'), r = a.getBoundingClientRect(), q = g && g.getBoundingClientRect();
        return [Math.round(r.left), Math.round(r.top), !!q && q.right <= r.left && q.top >= r.top - 3 && q.top < r.top + 12]; })""")
    self.assertEqual((f[0][0], f[0][2], f[1][2]), (f[1][0], True, True), f)
    self.assertGreater(f[1][1], f[0][1], "uma embaixo da outra")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))


Tela.test_1_132_claude_direto_na_conversa = _claude_na_conversa


def _gemini_na_conversa(self):
    """1.133.0 (o dono: «Claude direto e Gemini direto»; «tem que ter como configurar os dois»): com as duas chaves, «Quem
    responde na Conversa» tem as três opções; o Gemini direto escolhido, o estado diz quem responde e com que modelo."""
    from tests import test_central as TC
    S.salvar_config({"claude_chave": TC.CLAUDE, "gemini_chave": TC.GEMINI})
    self.publicar_app()
    self.abrir()
    self.opcoes()
    self.pg.wait_for_selector('#f-ia option[value="gemini"]', state="attached")
    self.assertEqual(self.pg.eval_on_selector_all("#f-ia option", "os => os.map(o => o.textContent.trim())"),
                     ["Padrão do Home Assistant", "IA de exemplo", "Outra IA", "Claude API", "Gemini API"])
    self.pg.select_option("#f-ia", "gemini")
    self.aviso("IA para conversar: Gemini API")
    self.assertEqual(S.ler_config()["conversa_ia"], "gemini")
    self.pg.wait_for_function("() => document.querySelector('#ia .status').textContent.includes('Gemini API, com o Gemini Helium')")
    self.assertIn("o Gemini pode responder na Conversa", self.texto("#ch-gemini .lead"))
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    conteudo = self.pg.content()
    self.assertNotIn(TC.GEMINI, conteudo, "a chave nunca volta para a tela")
    self.assertNotIn(TC.CLAUDE, conteudo)


Tela.test_1_133_gemini_direto_na_conversa = _gemini_na_conversa


def _campo_modelo(self):
    """1.159.0 (o dono, ao campo Modelo: «já não tem modelos novos aqui?»; «não tem como ser dinamico? pq tipo em cada troca de
    agente vamos ter que codar aqui?»): um modelo que o app não conhece aparece sozinho; o escolhido só fica depois de responder
    a um teste (o campo espera, também quando a tela se redesenha); sem resposta, volta o de antes; o que saiu do ar diz quem
    entrou no lugar, até a pessoa escolher; e o Uso da IA diz de qual modelo o custo não está somado."""
    from tests import test_central as TC
    import provedores as P
    f = TC.Falsos()
    self.addCleanup(f.fechar)
    f.modelos_google.append(TC.modelo_gemini("gemini-xenon"))
    for k, v in (("GEMINI_API", f.google.url), ("CLAUDE_API", f.claude.url), ("dormir", lambda s: None)):
        p = mock.patch.object(P, k, v)
        p.start()
        self.addCleanup(p.stop)
    S.gravar_config(dict(S.ler_config(), gemini_chave=TC.GEMINI, claude_chave=TC.CLAUDE, gemini_modelo="gemini-3.8-flash", claude_modelo="claude-opus-5-5"))
    S.conferir_modelos(ao_ligar=True)
    self.publicar_app()
    self.abrir()
    self.pg.set_viewport_size({"width": 320, "height": 800})
    self.opcoes()
    campo, dica = "#f-ch-gemini-modelo", "#ch-gemini .campo:has(select) .dica"
    opcoes = lambda prov: self.pg.eval_on_selector_all(f"#f-ch-{prov}-modelo option", "os => os.map(o => o.textContent)")  # noqa: E731
    self.pg.wait_for_selector(campo)
    self.assertEqual(opcoes("gemini"), ["O mais novo", "Xenon", "Helium", "4 Neon", "4 Carbon", "3.8 Flash", "3.5 Flash-Lite"], "com um que o app não conhece, sem a comparação")
    self.assertEqual(opcoes("claude"), ["O mais novo", "Fable 5.2 · o mais capaz", "Opus 5.6", "Opus 5.5", "Sonnet 5.6", "Haiku 5.5 · o mais barato"], "o escolhido de antes continua na lista")
    self.assertEqual((self.pg.input_value(campo), self.pg.input_value("#f-ch-claude-modelo")), ("gemini-3.8-flash", "claude-opus-5-5"))
    self.assertEqual(self.pg.locator(dica).count(), 0)
    # escolheu: o campo espera o teste, com o escolhido à vista
    solta, verdade = threading.Event(), f.google.rotas["/models/gemini-xenon:generateContent"]
    self.addCleanup(solta.set)
    f.google.rotas["/models/gemini-xenon:generateContent"] = lambda h, c: (solta.wait(10), verdade(h, c))[1]
    self.pg.focus(campo)
    self.pg.select_option(campo, "gemini-xenon")
    self.pg.wait_for_selector(campo + ":disabled")
    for _ in range(2):
        self.assertEqual((self.texto(dica), self.pg.input_value(campo), self.pg.is_disabled(campo)), ("Testando o Gemini Xenon…", "gemini-xenon", True))
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")  # a leitura de cada poucos segundos, no meio do teste
    self.assertFalse(self.pg.is_disabled("#f-ch-claude-modelo"), "só o campo que está testando")
    self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "ainda não ficou")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "320 px: nada sai da tela")
    solta.set()
    self.aviso("Modelo: Gemini Xenon")
    self.pg.wait_for_selector(campo + ":enabled")
    self.assertEqual((self.pg.input_value(campo), self.pg.locator(dica).count(), S.ler_config()["gemini_modelo"]), ("gemini-xenon", 0, "gemini-xenon"))
    self.assertEqual(self.pg.evaluate("document.activeElement.id"), campo[1:], "o foco do teclado volta para o campo")
    # não respondeu: volta o de antes, e o aviso diz
    f.modo["gemini"] = 403
    self.pg.select_option(campo, "gemini-4-neon")
    self.pg.wait_for_function("() => document.querySelector('#toast .toast-t').textContent.endsWith('Continua o Gemini Xenon.')")
    self.pg.wait_for_selector(campo + ":enabled")
    self.assertEqual((self.pg.input_value(campo), S.ler_config()["gemini_modelo"]), ("gemini-xenon", "gemini-xenon"))
    f.modo["gemini"] = None
    # o custo do que não está na tabela
    self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
    self.pg.wait_for_selector("#uso .uso-custo")
    self.assertEqual(self.texto("#uso .uso-ts + .uso-nota"), "Sem preço na tabela: Gemini Xenon. O custo dele não está somado.")
    self.assertEqual(self.pg.evaluate("() => { const b = s => document.querySelector(s).getBoundingClientRect(), n = b('#uso .uso-ts + .uso-nota'); return [Math.round(n.top - b('#uso .uso-ts:has(+ .uso-nota)').bottom), Math.round(b('#uso .uso-agrupar').top - n.bottom)]; }"),
                     [12, 12], "o mesmo respiro em cima e embaixo")
    self.assertIn("CorrerIA: Testar o modelo escolhido (Gemini API)", self.texto("#uso .uso-custo"))
    self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.e.custo_ia.sem_preco = ['Gemini Argônio', 'Gemini Xenon', 'Claude Lince']; T.S.usoPor = 'tipo'; T.render(); }")
    self.assertEqual(self.texto("#uso .uso-ts + .uso-nota"), "Sem preço na tabela: Gemini Argônio, Gemini Xenon e Claude Lince. O custo deles não está somado.")
    self.assertIn("Testar o modelo escolhido", self.texto("#uso .uso-custo"))
    # saiu do ar
    f.modelos_google[:] = [m for m in f.modelos_google if m["name"] != "models/gemini-xenon"]
    S.conferir_modelos(ao_ligar=True)
    self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
    self.pg.wait_for_selector(dica)
    self.assertEqual(self.texto(dica), "O Gemini Xenon saiu do ar, e o Gemini Helium entrou no lugar.")
    self.assertEqual(self.pg.input_value(campo), "gemini-helium")
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "320 px: nada sai da tela")
    self.pg.select_option(campo, "gemini-4-neon")
    self.aviso("Modelo: Gemini 4 Neon")
    self.assertEqual(self.pg.locator(dica).count(), 0, "a pessoa escolheu: a frase sai")
    conteudo = self.pg.content()
    self.assertNotIn(TC.GEMINI, conteudo)
    self.assertNotIn(TC.CLAUDE, conteudo)


Tela.test_1_159_o_campo_modelo = _campo_modelo


def _sentido_na_ia_do_ha(self):
    """1.134.0: com a chave do Gemini e a IA do Home Assistant respondendo, a chave «Escolher as ferramentas pelo sentido
    (a pergunta vai ao Google)» no cartão IA; de início desligada (a Conversa não usa o Google); com o Gemini direto, some."""
    from tests import test_central as TC
    self.publicar_app()
    self.abrir()
    self.opcoes()
    self.pg.wait_for_selector("#ia")
    self.assertEqual(self.pg.locator("#ia-sentido").count(), 0, "sem a chave do Gemini, sem a chave do sentido")
    S.salvar_config({"gemini_chave": TC.GEMINI})
    self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
    self.pg.wait_for_selector('#ia-sentido [data-a="ia-sentido"][aria-checked="false"]')
    self.assertIn("Entender de qual app é cada pergunta", self.texto("#ia-sentido"))  # 1.152.1: o nome novo
    self.pg.click('[data-a="ia-sentido"]')
    self.aviso("Ajuda do Gemini ligada")
    self.assertTrue(S.ler_config()["sentido"])
    self.pg.wait_for_selector('#ia-sentido [aria-checked="true"]')
    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
    self.pg.locator("#ia").screenshot(path=_yt_print("correria-ia-sentido.png"))
    self.pg.select_option("#f-ia", "gemini")
    self.aviso("IA para conversar: Gemini API")
    self.pg.wait_for_selector("#ia-sentido", state="detached")


Tela.test_1_134_ferramentas_pelo_sentido = _sentido_na_ia_do_ha
