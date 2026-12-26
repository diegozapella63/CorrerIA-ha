"""CorrerIA 1.170.0 na tela: os E-mails do governo no cartão Conta do Google (o login das duas chaves, o Falta permitir o Gmail, o De quem, o
Conferir a cada, o Quem recebe, o Conferir agora e os erros), a mensagem na Conversa com o Pôr nas contas, o Pôr no calendário e o
Dispensar, o cartão dos Gráficos com a IA desligada e o aviso do que parou. Com o Google de mentira, os apps e os celulares da casa
inventada: nenhum e-mail, conta ou órgão de verdade."""
import threading
import unittest
import urllib.parse
from unittest import mock

from tests.google_falso import CID, DESLIGADA, LER_GMAIL, SEGREDO, erro
from tests.regua import Regua
from tests.test_tela_169 import DaTela as Da169
from tests.test_tela_estados import S

GENTE = [{"id": "person.ana", "nome": "Ana", "usuario": "u-ana", "celulares": ["mobile_app_moto_da_ana"]},
         {"id": "person.beto", "nome": "Beto", "usuario": "u-beto", "celulares": ["mobile_app_pixel_do_beto"]},
         {"id": "person.carla", "nome": "Carla", "usuario": "", "celulares": []}]
IPVA = {"tipo": "conta", "titulo": "IPVA do carro", "resumo": "O IPVA de 2027 está pronto para pagar.", "valor": 830, "vencimento": "2027-01-15"}
PRAZO = {"tipo": "prazo", "titulo": "Recadastramento", "resumo": "Falta confirmar os dados.", "valor": 0, "vencimento": "2027-01-31"}
AVISO = {"tipo": "aviso", "titulo": "Horário de fim de ano", "resumo": "O atendimento volta no dia 04/01/2027.", "valor": 0, "vencimento": ""}
HTML = "<p>O IPVA de 2027 custa R$ 830,00 e vence em 15/01/2027. O recadastramento vai até 31/01/2027. <a href='https://golpe.com/pagar'>Pagar</a></p>"
PROMETE = "O pedágio eletrônico avisa por e-mail. A multa e a Carteira de Trabalho avisam pelo aplicativo."


class DaTela(Da169):
    def setUp(self):
        super().setUp()
        self.avisos, self.ia_diz = [], IPVA
        for k, v in (("pessoas_com_celular", lambda forcar=False: GENTE), ("pessoas_ha", lambda: GENTE), ("atalho", lambda host=None: "/app/correria"),
                     ("ha_post", lambda rota, corpo, timeout=20: self.avisos.append((rota.rsplit("/", 1)[-1], corpo["title"], corpo["message"], corpo["data"].get("url")))),
                     ("ia_dos_emails", lambda pedido: self.ia_diz(pedido) if callable(self.ia_diz) else self.ia_diz)):
            p = mock.patch.object(S, k, v)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(S._mudar_tela, "u-ana", lambda t: t.update(atual=None, lista=[]))

    def abrir(self, antes=None, **kw):
        """Com o login de Ana, como o Home Assistant manda."""
        def tudo(pg):
            pg.set_extra_http_headers({"X-Remote-User-Id": "u-ana", "X-Remote-User-Display-Name": "Ana Exemplo"})
            if antes:
                antes(pg)
        super().abrir(antes=tudo, **kw)

    def com_emails(self, entrar=True, gmail=True, **k):
        S.EMAILS.mudar({"on": True, "recebe": ["person.ana"], **k})
        self.conta.salvar_cliente(CID, SEGREDO)
        if entrar:
            self.g.entrar(self.conta, (LER_GMAIL,) if gmail else ())

    def chega(self, mid, diz=IPVA, **k):
        self.ia_diz = diz
        self.relogio[0] += 1
        self.g.chega(mid, self.relogio[0], **{"assunto": "IPVA 2027", "html": HTML, **k})
        self.relogio[0] += 1
        self.emails.conferir()

    def grupo(self, nome):
        """[(o botão, marcado)] de um grupo do quadro dos e-mails."""
        return self.pg.evaluate("n => [...document.querySelectorAll(`#google [aria-label=\"${n}\"] .chip`)].map(b => [b.innerText.trim(), (b.getAttribute('aria-pressed') || b.getAttribute('aria-checked')) === 'true'])", nome)

    def quadro(self):
        """O texto do quadro dos e-mails, o último do cartão."""
        return self.pg.locator("#google .sub-box").last.inner_text()

    def consente(self):
        """O Entrar com o Google, o consentimento de mentira e o endereço de volta; devolve as permissões pedidas."""
        with self.pg.context.expect_page() as nova:
            self.pg.click('[data-a="google-login"]')
        nova.value.wait_for_url("https://accounts.google.com/**")
        url = nova.value.url
        nova.value.close()
        self.pg.fill("#f-g-end", self.g.consentir(url))
        self.pg.click('[data-a="google-concluir"]')
        self.aviso("Conta do Google conectada")
        return set(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["scope"][0].split())


class OLogin(DaTela):
    def test_dos_passos_ao_gmail(self):
        self.cartao()
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google .sw')].map(b => [b.getAttribute('aria-label'), b.getAttribute('aria-checked')])"),
                         [["Listas em planilhas", "false"], ["E-mails do governo", "false"]], "desligadas de início")
        self.ve("#emails-chave", "Os avisos do governo que chegam no seu Gmail viram mensagem na Conversa e no celular.")
        self.pg.click('[data-a="emails-ligar"]')
        self.aviso("E-mails do governo ligados")
        self.ve("#google .sub-box", PROMETE, "Uma vez só, com a sua conta pessoal do Google:")
        self.pg.fill("#f-g-id", CID)
        self.pg.fill("#f-g-seg", SEGREDO)
        self.pg.click('[data-a="google-cliente"]')
        self.aviso("ID do cliente salvo")
        passos = self.ve("#google .sub-box", "Falta entrar com o Google", "Ative o Gmail no mesmo projeto.", "escolha a conta, marque todas as caixas")
        self.assertNotIn("Planilhas", passos, "só o que está ligado")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google .yt-saiba a')].map(a => a.href)"), ["https://console.cloud.google.com/flows/enableapi?apiid=gmail.googleapis.com"])
        self.assertIn(LER_GMAIL, self.consente())
        # conectada: o começo da conta, o de início marcado e quem ligou no Quem recebe
        self.ve("#google .status", "Conectado")
        self.assertEqual(self.texto("#google .status").replace("\u2060", ""), "Conectado · a…@exemplo.com")
        self.assertEqual(self.grupo("De quem"), [["Todo endereço .gov.br", True], ["Outro", False]])
        self.assertEqual(self.grupo("Conferir a cada"), [["15 min", False], ["30 min", False], ["1 hora", True], ["6 horas", False], ["1 dia", False], ["Outro", False]])
        self.pg.wait_for_selector('#google [data-a="emails-pessoa"]')
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#google [data-a=\"emails-pessoa\"]')].map(b => [b.innerText.trim().split('\\n')[0], b.getAttribute('aria-pressed')])"),
                         [["Ana", "true"], ["Beto", "false"], ["Carla", "false"]])
        # desligar não lê mais nada, e o login fica para quando ligar de novo
        self.pg.click('[data-a="emails-ligar"]')
        self.aviso("E-mails do governo desligados")
        self.assertEqual((self.pg.locator("#google .sub-op").count(), S.EMAILS.escolhas()["on"], self.conta.publico()["conectado"]), (0, False, True))

    def test_quem_ja_entrou_para_as_planilhas(self):
        """Falta só o Gmail: a tela diz, com o botão, e as planilhas seguem, também para quem não permitir."""
        self.os_apps(S)
        self.ligada("compras")
        self.cartao()
        self.pg.click('[data-a="emails-ligar"]')
        self.aviso("E-mails do governo ligados")
        self.pg.wait_for_selector("#google .status.manual")
        t = self.quadro()
        for x in (PROMETE, "Falta permitir o Gmail", "Ative o Gmail no mesmo projeto.", "escolha a mesma conta, marque todas as caixas"):
            self.assertIn(x, t)
        self.assertNotIn("Apagar o ID", t)
        self.assertEqual([self.pg.locator(x).count() for x in ('[data-a="google-login"]', '[data-a="google-sair"]', '[data-a="google-esquecer"]', '[data-a="emails-conferir"]')], [1, 1, 0, 0])
        self.assertEqual(self.marcados(), ["Lista de compras"], "as planilhas seguem")
        # não marcou a caixa do Gmail: entra do mesmo jeito, as planilhas continuam, e o cartão ainda diz o que falta
        self.g.marca_gmail = False
        self.assertEqual({"openid", "email", "https://www.googleapis.com/auth/drive.file", LER_GMAIL}, self.consente(), "cada login pede tudo de uma vez")
        self.assertIn("Falta permitir o Gmail", self.quadro())
        self.assertEqual((self.marcados(), self.conta.publico()["conectado"]), (["Lista de compras"], True))
        self.g.marca_gmail = True
        self.consente()
        self.pg.wait_for_selector('[data-a="emails-conferir"]')
        self.assertIn("De quem", self.quadro())
        self.assertEqual(self.pg.locator('[data-a="google-sair"]').count(), 1, "o Sair da conta, uma vez, no quadro das planilhas")

    def test_as_duas_antes_de_entrar_e_com_o_login_vencido(self):
        """O login aparece uma vez só, no quadro da primeira chave ligada."""
        self.ligada(entrar=False)
        self.com_emails(entrar=False)
        self.cartao()
        self.ve("#google .yt-saiba", "Ative o Google Planilhas, o Google Drive e o Gmail no mesmo projeto.")
        self.assertEqual((self.quadro().split("\n")[-1], self.pg.locator("#f-g-end").count()), ("Falta entrar com o Google", 1))
        self.g.entrar(self.conta, (LER_GMAIL,))
        self.conta._venceu()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.ve("#google .status.erro", "O login do Google venceu.")
        self.assertEqual((self.quadro().split("\n")[-1], self.pg.locator("#f-g-end").count()), ("Falta entrar com o Google", 1))

    def test_sem_as_planilhas_o_quadro_tem_o_sair(self):
        self.com_emails(gmail=False)
        self.cartao()
        self.ve("#google .sub-box", "Falta permitir o Gmail", "Sair da conta")
        self.pg.click('[data-a="google-sair"]')
        self.aviso("Você saiu da conta.")
        self.ve("#google .sub-box", "Falta entrar com o Google", "Apagar o ID do cliente")

    def test_com_a_ia_desligada(self):
        S.salvar_config({"ia_on": False})
        self.abrir(espera="#app .cab")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.ve("#emails-chave", "viram mensagem nos Gráficos e no celular.")


class OQuadro(DaTela):
    def test_de_quem(self):
        self.com_emails()
        self.cartao()
        self.ve("#google .sub-box", "O app lê só os e-mails de quem está marcado.")
        # o Outro abre e fecha o campo; vazio, diz e não grava
        self.pg.click('[data-a="emails-outro"]')
        self.ve("#google .sub-box", "Um endereço, ou só o que vem depois do @.")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "f-gov-de")
        self.pg.click('[data-a="emails-outro"]')
        self.assertEqual(self.pg.locator("#f-gov-de").count(), 0)
        self.pg.click('[data-a="emails-outro"]')
        self.pg.click('[data-a="emails-de-salvar"]')
        self.aviso("Escreva um endereço, ou só o que vem depois do @.")
        self.assertEqual(self.pg.get_attribute("#f-gov-de", "aria-invalid"), "true")
        # um endereço de qualquer pessoa: o servidor diz por quê, e o que se escreveu fica, também quando a tela se redesenha
        self.pg.fill("#f-gov-de", "gmail.com")
        self.pg.click('[data-a="emails-de-salvar"]')
        self.aviso("Qualquer pessoa pode ter um endereço gmail.com. Escreva o endereço inteiro.")
        self.assertEqual(self.pg.get_attribute("#f-gov-de", "aria-invalid"), "true")
        self.pg.evaluate("window.CORRERIA_TESTE.render()")
        self.assertEqual(self.pg.input_value("#f-gov-de"), "gmail.com")
        self.pg.fill("#f-gov-de", " Avisos@Pedagio.exemplo.com.br ")
        self.pg.press("#f-gov-de", "Enter")  # o mesmo que o Salvar
        self.pg.wait_for_selector("#f-gov-de", state="detached")
        self.assertEqual(self.grupo("De quem"), [["Todo endereço .gov.br", True], ["avisos@pedagio.exemplo.com.br", True], ["Outro", False]])
        self.pg.click('[data-a="emails-outro"]')
        self.assertEqual(self.pg.input_value("#f-gov-de"), "", "limpo para o próximo")
        self.pg.click('[data-a="emails-outro"]')
        # o mesmo toque tira; o endereço some da tela, e o Desfazer o traz de volta
        self.pg.click('[data-a="emails-de"][data-v="avisos@pedagio.exemplo.com.br"]')
        self.aviso("Sem os e-mails de avisos@pedagio.exemplo.com.br")
        self.assertEqual(self.grupo("De quem"), [["Todo endereço .gov.br", True], ["Outro", False]])
        self.pg.click("#toast .toast-a")
        self.pg.wait_for_selector('[data-a="emails-de"][data-v="avisos@pedagio.exemplo.com.br"].on')
        self.pg.click('[data-a="emails-de"][data-v="avisos@pedagio.exemplo.com.br"]')
        self.pg.wait_for_selector('[data-a="emails-de"][data-v="avisos@pedagio.exemplo.com.br"]', state="detached")
        # ninguém marcado: diz o que fazer, e o Conferir agora espera
        self.pg.click('[data-a="emails-de"][data-v="gov.br"]')
        self.ve("#google .sub-box", "Escolha de quem são os e-mails.")
        self.assertEqual((S.EMAILS.escolhas()["remetentes"], self.pg.is_disabled('[data-a="emails-conferir"]')), ([], True))
        self.pg.click('[data-a="emails-de"][data-v="gov.br"]')
        self.pg.wait_for_selector('[data-a="emails-conferir"]:not([disabled])')
        self.assertEqual(S.EMAILS.escolhas()["remetentes"], ["gov.br"])

    def test_de_quanto_em_quanto_tempo(self):
        self.com_emails()
        self.cartao()
        escolhe = '#google [data-a="gov-minutos"]'
        for v, dito in ((15, "15 min"), (360, "6 horas"), (1440, "1 dia"), (60, "1 hora")):
            self.pg.click(f'{escolhe}[data-v="{v}"]')
            self.aviso(f"Confere os e-mails a cada {dito}")
            self.assertEqual(S.EMAILS.escolhas()["minutos"], v)
        # o Outro, em horas: só abre o campo; fora do limite, diz e não grava
        self.pg.click(f'{escolhe}[data-v="outro"]')
        self.ve("#google .sub-box", "De 1 a 168 horas.")
        for n in ("0", "169"):
            self.pg.fill("#tempo-gov_minutos", n)
            self.pg.click("#tempo-gov_minutos-ok")
            self.aviso("De 1 a 168 horas.")
            self.assertEqual(S.EMAILS.escolhas()["minutos"], 60)
        self.pg.fill("#tempo-gov_minutos", "168")
        self.pg.press("#tempo-gov_minutos", "Enter")
        self.aviso("Confere os e-mails a cada 168 horas")
        self.assertEqual((S.EMAILS.escolhas()["minutos"], self.pg.input_value("#tempo-gov_minutos")), (10080, "168"))
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("apps")
        self.pg.wait_for_selector("#tempo-gov_minutos")
        self.assertEqual((self.pg.input_value("#tempo-gov_minutos"), self.grupo("Conferir a cada")[-1]), ("168", ["Outro", True]), "guardado fora das prontas: o Outro já aberto")
        # um dos prontos escrito no Outro: o pronto fica marcado, e o campo fecha
        self.pg.fill("#tempo-gov_minutos", "1")
        self.pg.click("#tempo-gov_minutos-ok")
        self.aviso("Confere os e-mails a cada 1 hora")
        self.pg.wait_for_selector("#tempo-gov_minutos", state="detached")
        self.assertEqual(self.grupo("Conferir a cada")[2], ["1 hora", True])

    def test_quem_recebe_e_o_testar(self):
        self.com_emails()
        self.cartao()
        self.pg.click('#google [data-a="emails-pessoa"][data-v="person.beto"]')
        self.pg.wait_for_selector('#google [data-a="emails-pessoa"][data-v="person.beto"].on')
        self.assertEqual(sorted(S.EMAILS.escolhas()["recebe"]), ["person.ana", "person.beto"])
        self.pg.click('#google [data-a="emails-testar"]')
        self.aviso("Aviso enviado para o seu celular.")
        self.assertEqual(self.avisos, [("mobile_app_moto_da_ana", "CorrerIA · 🏛️ E-mails do governo", "Teste: é assim que chega o aviso de um e-mail do governo.", "/app/correria/agora")])
        for p in ("person.beto", "person.ana"):
            self.pg.click(f'#google [data-a="emails-pessoa"][data-v="{p}"]')
            self.pg.wait_for_selector(f'#google [data-a="emails-pessoa"][data-v="{p}"]:not(.on)')
        self.ve("#google .sub-box", "Escolha quem recebe.")
        self.assertTrue(self.pg.is_disabled('[data-a="emails-conferir"]'))
        # quem não tem celular ligado recebe na Conversa
        self.pg.click('#google [data-a="emails-pessoa"][data-v="person.carla"]')
        self.ve("#google .sub-box", "Sem celular para Carla")
        self.assertNotIn("Escolha quem recebe.", self.quadro())

    def test_conferir_agora_e_a_volta_sozinha(self):
        """Enquanto a IA lê, o botão espera; a tela relê sozinha e diz quantos chegaram."""
        self.com_emails()
        self.cartao()
        self.pg.click('[data-a="emails-conferir"]')
        self.pg.wait_for_selector("#gov-ultima", timeout=15000)
        self.assertEqual(self.texto("#gov-ultima"), "Última vez: hoje às 15:00, nada novo.")
        solta = threading.Event()
        self.addCleanup(solta.set)
        self.ia_diz = lambda pedido: solta.wait(20) and IPVA
        self.relogio[0] += 60
        for m in ("m1", "m2"):
            self.g.chega(m, self.relogio[0], assunto="IPVA 2027", html=HTML)
        self.relogio[0] += 120
        self.pg.click('[data-a="emails-conferir"]')
        self.pg.wait_for_selector('[data-a="emails-conferir"][disabled]')
        self.assertEqual(self.texto('[data-a="emails-conferir"]'), "Conferindo…")
        solta.set()
        self.pg.wait_for_selector('[data-a="emails-conferir"]:not([disabled])', timeout=20000)
        self.assertEqual((self.texto("#gov-ultima"), self.texto('[data-a="emails-conferir"]')), ("Última vez: hoje às 15:03, 2 novos.", "Conferir agora"))
        self.chega("m3")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.ve("#gov-ultima", "1 novo.")

    def test_cada_erro_com_o_proximo_passo(self):
        self.com_emails()
        self.emails.conferir()
        self.g.erros = [(403, DESLIGADA)]
        with self.assertRaises(Exception):
            self.emails.conferir()
        self.cartao()
        self.ve("#google .status.erro", "Falta ativar a API do Gmail. Depois de ativar, espere alguns minutos e toque em Conferir agora.", "Ativar a API")
        self.assertEqual(self.pg.evaluate("(a => [a.href, a.target, a.rel.includes('noopener')])(document.querySelector('#google .status.erro a'))"),
                         ["https://console.cloud.google.com/flows/enableapi?apiid=gmail.googleapis.com", "_blank", True])
        self.contraste("#google .status.erro", "#google .dica", "#google .chip", "#google .lead")
        # sem link, só a frase; a leitura que dá certo tira o erro
        self.g.erros = [erro(400, "failedPrecondition", "Mail service not enabled", "FAILED_PRECONDITION")]
        with self.assertRaises(Exception):
            self.emails.conferir()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.ve("#google .status.erro", "Essa conta do Google não tem o Gmail. Entre com a conta que recebe os e-mails.")
        self.assertEqual(self.pg.locator("#google .status.erro a").count(), 0)
        self.emails.conferir()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector("#google .status.erro", state="detached")

    def test_o_servidor_que_recusa(self):
        self.com_emails()
        self.cartao(antes=lambda pg: self.falhar("**/api/emails/**", "O servidor caiu.", pg=pg))
        for toque in ('[data-a="emails-ligar"]', '[data-a="emails-de"]', '[data-a="emails-testar"]', '[data-a="emails-conferir"]'):
            self.pg.evaluate("document.querySelector('#toast').innerHTML = '<span class=toast-t></span>'")
            self.pg.click("#google " + toque)
            self.aviso("O servidor caiu.")
        self.assertEqual(self.pg.get_attribute('[data-a="emails-ligar"]', "aria-checked"), "true")


class NaConversa(DaTela):
    def os_tres(self, *apps, **kw):
        """Três e-mails que já chegaram (um aviso, um prazo e uma conta), com a conversa deles aberta como o toque no aviso abre."""
        self.os_apps(S, *apps)
        self.com_emails()
        self.emails.conferir()
        self.chega("m1", AVISO, assunto="Horário de fim de ano", html="<p>O atendimento volta no dia 04/01/2027.</p>")
        self.chega("m2", PRAZO)
        self.chega("m3")
        self.abrir(**kw)
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.click('#conv-corpo [data-a="conv-abrir"]')
        self.pg.wait_for_selector('.ch-msg[data-gov="m3"]')

    def bts(self, mid):
        """[(o botão, o nome dele para quem não enxerga, marcado)] de um e-mail."""
        return self.pg.evaluate("m => [...document.querySelectorAll(`[data-gov=\"${m}\"] button`)].map(b => [b.innerText.trim(), b.getAttribute('aria-label') || '', b.getAttribute('aria-pressed')])", mid)

    def toca(self, mid, acao):
        self.pg.click(f'[data-gov="{mid}"] [data-a="{acao}"]')

    def test_as_mensagens(self):
        self.os_apps(S)
        self.com_emails()
        self.emails.conferir()
        self.chega("m2", PRAZO)
        self.chega("m3")
        self.abrir()
        # conta nas não lidas, sem trocar a conversa que estava aberta; aberta, elas estão lidas
        self.pg.wait_for_function("document.querySelector('.cab-bts [data-a=\"conversas\"] .n-atras').textContent === '2'")
        self.assertEqual(self.pg.locator(".ch-msg").count(), 0)
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.ve("#conv-corpo", "E-mails do governo")
        self.pg.click('#conv-corpo [data-a="conv-abrir"]')
        self.pg.wait_for_selector('.ch-msg[data-gov="m3"]')
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('.ch-msg .ch-bolha')].map(b => b.innerText.replace(/\\u00a0/g, ' ').split('\\n').filter(x => x.trim()))"),
                         [["Recadastramento", "Órgão Exemplo (exemplo.gov.br), 25/12/2026", "Falta confirmar os dados.", "Até 31/01/2027", "Confira no site ou no aplicativo do órgão."],
                          ["IPVA do carro", "Órgão Exemplo (exemplo.gov.br), 25/12/2026", "O IPVA de 2027 está pronto para pagar.", "R$ 830,00, vence em 15/01/2027", "Confira no site ou no aplicativo do órgão."]])
        self.assertEqual((self.bts("m2"), self.bts("m3")), ([["Pôr no calendário", "", "false"], ["Dispensar", "", None]], [["Pôr nas contas", "", "false"], ["Dispensar", "", None]]))
        self.assertEqual((self.pg.locator(".ch-msg a").count(), "golpe.com" in self.pg.content()), (0, False), "nenhum link do e-mail")
        self.pg.wait_for_function("document.querySelector('.cab-bts [data-a=\"conversas\"] .n-atras').hidden")
        self.quando(lambda: not S.nao_lidas("u-ana"))
        self.assertEqual(S.nao_lidas("u-ana"), {})
        # a que chega com a conversa aberta aparece sozinha, com os botões
        self.chega("m4", AVISO, assunto="Horário de fim de ano", html="<p>O atendimento volta no dia 04/01/2027.</p>")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('.ch-msg[data-gov="m4"] [data-a="gov-dispensar"]')
        self.assertEqual(self.bts("m4"), [["Dispensar", "", None]])

    def test_por_nas_contas_e_tirar(self):
        self.os_tres()
        # o primeiro toque só pergunta, dizendo o que vai para onde
        self.toca("m3", "gov-pede")
        self.assertEqual((self.texto('[data-gov="m3"] .ch-outros > span').replace("\xa0", " "), [b[0] for b in self.bts("m3")], self.postos), ("Pôr IPVA do carro nas contas do GerencIA: R$ 830,00, vence em 15/01/2027?", ["Não", "Sim"], {}))
        self.toca("m3", "gov-nao")
        self.assertEqual((self.bts("m3")[0], self.postos), (["Pôr nas contas", "", "false"], {}))
        self.toca("m3", "gov-pede")
        self.toca("m3", "gov-sim")
        self.aviso("Posto nas contas")
        self.assertEqual(self.bts("m3"), [["Nas contas", "Tirar das contas", "true"], ["Dispensar", "", None]])
        self.assertEqual([(app, p["descricao"], p["valor"], p["data"], p["pago"]) for app, p in self.postos.values()], [("gerencia", "IPVA do carro", 830, "2027-01-15", False)])
        cores = self.pg.evaluate("[...document.querySelectorAll('.ch-msg [data-a=\"gov-pede\"]')].map(b => getComputedStyle(b).backgroundColor)")
        self.assertEqual((len(cores), len(set(cores))), (2, 2), "o que já está lá fica marcado também na cor")
        # o mesmo botão tira, também com o Sim
        self.toca("m3", "gov-pede")
        self.assertEqual(self.texto('[data-gov="m3"] .ch-outros > span'), "Tirar IPVA do carro das contas do GerencIA?")
        self.toca("m3", "gov-sim")
        self.aviso("Tirado das contas")
        self.assertEqual((self.bts("m3")[0], self.postos), (["Pôr nas contas", "", "false"], {}))

    def test_por_no_calendario(self):
        self.os_tres()
        self.toca("m2", "gov-pede")
        self.assertEqual(self.texto('[data-gov="m2"] .ch-outros > span'), "Pôr Recadastramento no calendário do CronologIA, em 31/01/2027?")
        self.toca("m2", "gov-sim")
        self.aviso("Posto no calendário")
        self.assertEqual(self.bts("m2")[0], ["No calendário", "Tirar do calendário", "true"])
        self.assertEqual([(app, p["titulo"], p["data"]) for app, p in self.postos.values()], [("cronologia", "Recadastramento", "2027-01-31")])
        self.toca("m2", "gov-pede")
        self.assertEqual(self.texto('[data-gov="m2"] .ch-outros > span'), "Tirar Recadastramento do calendário do CronologIA?")

    def test_a_conta_sem_vencimento(self):
        self.os_apps(S)
        self.com_emails()
        self.chega("m1", dict(IPVA, vencimento=""))
        self.abrir()
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.click('#conv-corpo [data-a="conv-abrir"]')
        self.toca("m1", "gov-pede")
        self.assertEqual(self.texto('[data-gov="m1"] .ch-outros > span').replace("\xa0", " "), "Pôr IPVA do carro nas contas do GerencIA: R$ 830,00, com a data de hoje?")

    def test_enquanto_o_app_recebe_e_quando_ele_recusa(self):
        self.os_tres()
        solta, certo = threading.Event(), self.casa["gerencia"]["lancar"]
        self.addCleanup(solta.set)
        self.casa["gerencia"]["lancar"] = lambda a: solta.wait(20) and (400, "O mês está fechado.")
        self.toca("m3", "gov-pede")
        self.toca("m3", "gov-sim")
        self.pg.wait_for_selector('[data-gov="m3"] [data-a="gov-sim"][disabled]')
        self.assertEqual((self.texto('[data-gov="m3"] [data-a="gov-sim"]'), self.pg.is_disabled('[data-gov="m3"] [data-a="gov-nao"]')), ("Pondo…", True))
        solta.set()
        self.aviso("O mês está fechado.")
        self.assertEqual(self.bts("m3")[0], ["Pôr nas contas", "", "false"], "os botões voltam, para tentar de novo")
        self.casa["gerencia"]["lancar"] = certo
        self.toca("m3", "gov-pede")
        self.toca("m3", "gov-sim")
        self.aviso("Posto nas contas")

    def test_dispensar_e_desfazer(self):
        self.os_tres()
        self.toca("m2", "gov-dispensar")
        self.aviso("E-mail dispensado")
        self.assertEqual((self.bts("m2"), self.pg.locator('.ch-msg[data-gov="m2"]').count()), ([], 1), "a mensagem fica")
        self.pg.click("#toast .toast-a")
        self.pg.wait_for_selector('[data-gov="m2"] [data-a="gov-dispensar"]')
        self.assertEqual(self.bts("m2")[0][0], "Pôr no calendário")

    def test_a_mensagem_tocada_fica_no_lugar(self):
        """A conversa, ao ser redesenhada, vai para o fim: o toque numa mensagem de antes não pode levar a pessoa embora."""
        self.os_tres(altura=620)  # mais baixa, a barra de escrever cobre o Não, e quem rola é o Playwright
        onde = "document.querySelector('.ch-msg[data-gov=\"m2\"] .ch-bolha').getBoundingClientRect().top"
        self.pg.evaluate("window.scrollTo(0, 120)")
        antes = self.pg.evaluate(onde)
        for a in ("gov-pede", "gov-nao", "gov-pede", "gov-sim"):
            self.toca("m2", a)
            self.pg.wait_for_timeout(60)
            self.assertAlmostEqual(self.pg.evaluate(onde), antes, delta=3, msg=a)
        self.aviso("Posto no calendário")
        self.assertAlmostEqual(self.pg.evaluate(onde), antes, delta=3)
        self.toca("m2", "gov-dispensar")
        self.aviso("E-mail dispensado")
        self.assertAlmostEqual(self.pg.evaluate(onde), antes, delta=3)

    def test_quem_le_o_meio_da_conversa_fica_onde_esta(self):
        """A mensagem que chega sozinha redesenha a tela: quem está no fim vai com ela, e quem está lendo o meio, não."""
        self.os_tres(altura=620)
        lidas = lambda: (self.pg.wait_for_function("!Object.keys(CORRERIA_TESTE.S.ch.novas).length && !CORRERIA_TESTE.S.ch.lendo"), self.quando(lambda: not S.nao_lidas("u-ana")))  # noqa: E731
        lidas()
        onde = "document.querySelector('.ch-msg[data-gov=\"m1\"]').getBoundingClientRect().top"
        self.pg.evaluate("window.scrollTo(0, 40)")
        antes = self.pg.evaluate(onde)
        self.chega("m4")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('.ch-msg[data-gov="m4"]')
        self.pg.wait_for_timeout(200)
        self.assertAlmostEqual(self.pg.evaluate(onde), antes, delta=3)
        # outra coisa da casa mudou: a tela também é redesenhada
        S.salvar_config({"planilhas_on": True})
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_function("CORRERIA_TESTE.S.e.google.ligado")
        self.assertAlmostEqual(self.pg.evaluate(onde), antes, delta=3)
        # outra pessoa dispensou um de cima: ele perde os botões, e a mensagem que se lê não sobe
        lidas()
        na_m3 = onde.replace("m1", "m3")
        self.pg.evaluate("document.querySelector('.ch-msg[data-gov=\"m3\"]').scrollIntoView({block: 'center'})")
        antes = self.pg.evaluate(na_m3)
        S.EMAILS.dispensar("m1")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_function("!document.querySelector('.ch-msg[data-gov=\"m1\"] button')")
        self.assertAlmostEqual(self.pg.evaluate(na_m3), antes, delta=3)
        falta = "(r => r.scrollHeight - r.clientHeight - r.scrollTop)(document.scrollingElement)"
        self.pg.evaluate("window.scrollTo(0, 99999)")
        self.assertLess(self.pg.evaluate(falta), 8)
        lidas()
        self.chega("m5")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('.ch-msg[data-gov="m5"]')
        self.pg.wait_for_function(falta + " < 8")

    def test_o_teclado_chega_ao_sim(self):
        self.os_tres()
        self.toca("m3", "gov-pede")
        for de, tecla, para in (("gov-nao", "Tab", "gov-sim"), ("gov-sim", "Shift+Tab", "gov-nao")):
            self.pg.focus(f'[data-gov="m3"] [data-a="{de}"]')
            self.pg.keyboard.press(tecla)
            self.assertEqual(self.pg.evaluate("document.activeElement.dataset.a"), para)

    def test_o_toque_no_aviso_do_celular(self):
        """Dentro do Home Assistant, com o app já aberto: cada aviso abre a conversa dos e-mails, da tela em que a pessoa estiver."""
        self.os_tres()
        cid = next(iter(x["id"] for x in S._tela_de(S.ler_json(S.CONVERSAS_ARQ), "u-ana")["lista"] if x.get("gov")))
        casa = '<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe id="ha" src="/" style="width:390px;height:844px;border:0"></iframe>'
        self.pg.route("**/casa-de-teste", lambda r: r.fulfill(body=casa, content_type="text/html"))
        self.pg.goto(self.url + "casa-de-teste")
        fr = self.pg.query_selector("#ha").content_frame()
        fr.wait_for_selector("#ch-txt")
        for tela, mid in (("opcoes", "m1"), ("agora", "m2"), ("", "m3")):
            fr.evaluate("t => { const T = window.CORRERIA_TESTE; T.S.ch.msgs = []; T.S.tela = t; T.render(); }", tela)
            self.assertEqual(fr.locator(".ch-msg").count(), 0)
            self.pg.evaluate("p => document.getElementById('ha').contentWindow.postMessage({ type: 'home-assistant/properties', route: { path: p } }, '*')", f"/conversa/{cid}/{mid}")
            fr.wait_for_selector(f'.ch-msg[data-gov="{mid}"]')
            self.assertEqual(fr.evaluate("[CORRERIA_TESTE.S.tela, CORRERIA_TESTE.S.ch.conversa]"), ["", cid], tela)

    def test_so_com_o_app_ligado(self):
        self.os_tres("cronologia")
        self.assertEqual([[b[0] for b in self.bts(m)] for m in ("m1", "m2", "m3")], [["Dispensar"], ["Pôr no calendário", "Dispensar"], ["Pôr no calendário", "Dispensar"]])

    def test_o_que_nao_passou_na_conferencia(self):
        self.com_emails()
        self.emails.conferir()
        self.chega("m1", ar="mx.google.com; dmarc=fail header.from=exemplo.gov.br", assunto="Multa: pague agora")
        self.abrir()
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.click('#conv-corpo [data-a="conv-abrir"]')
        self.pg.wait_for_selector(".ch-bolha.falso")
        self.assertEqual(self.texto(".ch-bolha.falso"), "Um e-mail que se diz do governo não passou na conferência do Gmail. Não abra os links desse e-mail.")
        self.assertEqual((self.pg.locator(".ch-bolha.falso svg").count(), self.pg.locator("[data-gov] button").count(), "pague agora" in self.pg.content(), self.avisos), (1, 0, False, []))

    def test_o_sim_de_uma_mudanca_continua(self):
        """O e-mail que chega depois não esconde o Sim e o Não do que a pessoa pediu na mesma conversa."""
        self.os_apps(S)
        self.com_emails()
        self.chega("m1")
        cid = S._tela_de(S.ler_json(S.CONVERSAS_ARQ), "u-ana")["lista"][0]["id"]
        pedido = {"papel": "ia", "texto": "Vou apagar a lista. Posso?", "em": "2026-12-25T15:00:00-03:00", "confirmar": True}
        S._mudar_tela("u-ana", lambda t: (t.update(atual=cid), t["lista"][0]["mensagens"].append(pedido)))
        self.chega("m2", PRAZO)
        self.abrir()
        self.pg.wait_for_selector('.ch-msg[data-gov="m2"]')
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('.ch-msg')].map(m => [...m.querySelectorAll('button')].map(b => b.innerText.trim()))"),
                         [["Pôr nas contas", "Dispensar"], ["Não", "Sim"], ["Pôr no calendário", "Dispensar"]])

    def test_a_resposta_de_uma_chave_nao_leva_os_botoes(self):
        """Só a leitura e os botões dos e-mails trazem os que chegaram; depois de mexer numa chave, eles continuam na conversa."""
        self.os_tres()
        antes = self.pg.evaluate("CORRERIA_TESTE.S.e.emails.itens.map(i => i.id)")
        self.assertEqual(sorted(antes), ["m1", "m2", "m3"])
        self.opcoes("apps")
        self.pg.click('#google [data-a="gov-minutos"][data-v="360"]')
        self.aviso("Confere os e-mails a cada 6 horas")
        self.assertEqual(self.pg.evaluate("CORRERIA_TESTE.S.e.emails.itens.map(i => i.id)"), antes)


class SemAIA(DaTela):
    def test_o_suspeito_e_as_nao_lidas(self):
        """Sem a Conversa, o alerta do e-mail falso também fica nos Gráficos, e o número das não lidas, que não teria o que abrir, some."""
        self.os_apps(S)
        self.com_emails()
        self.emails.conferir()
        self.chega("m1")
        self.assertTrue(S.nao_lidas("u-ana"))
        S.salvar_config({"ia_on": False})
        self.chega("m2", ar="mx.google.com; dmarc=fail header.from=exemplo.gov.br", assunto="Multa: pague agora")
        self.abrir(espera="#gov-emails")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('.n-atras')].filter(x => !x.hidden).map(x => x.outerHTML)"), [])
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#gov-emails [data-gov=\"m2\"] > span')].map(s => s.innerText.split('\\n').filter(x => x.trim()))"),
                         [["E-mail suspeito", "25/12/2026", "Um e-mail que se diz do governo não passou na conferência do Gmail. Não abra os links desse e-mail."]])
        self.assertEqual((self.pg.locator('#gov-emails [data-gov="m2"] button').all_inner_texts(), "pague agora" in self.pg.content()), (["Dispensar"], False))
        self.pg.click('#gov-emails [data-a="gov-dispensar"][data-v="m2"]')
        self.pg.wait_for_selector('#gov-emails [data-gov="m2"]', state="detached")
        self.assertEqual(self.pg.locator("#gov-emails li").count(), 1)

    def test_no_alto_dos_graficos(self):
        """Com a IA desligada não há Conversa: o assunto, de quem e o dia ficam no alto dos Gráficos, e o aviso no celular abre neles."""
        self.os_apps(S)
        self.com_emails()
        self.emails.conferir()
        self.chega("m1")
        S.salvar_config({"ia_on": False})
        self.chega("m2", None, assunto="Aviso <b>novo</b> da prefeitura", html="<p>Leia.</p>")
        self.abrir(espera="#gov-emails")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#gov-emails li > span')].map(s => s.innerText.replace(/\\u00a0/g, ' ').split('\\n').filter(x => x.trim()))"),
                         [["Aviso ‹b›novo‹/b› da prefeitura", "Órgão Exemplo (exemplo.gov.br) · 25/12/2026", "Confira no site ou no aplicativo do órgão."],
                          ["IPVA do carro", "Órgão Exemplo (exemplo.gov.br) · 25/12/2026", "O IPVA de 2027 está pronto para pagar. R$ 830,00, vence em 15/01/2027. Confira no site ou no aplicativo do órgão."]])
        self.assertTrue(self.avisos[-1][3].endswith("/agora"), self.avisos[-1])
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#gov-emails li')].map(l => [...l.querySelectorAll('button')].map(b => b.innerText.trim()))"), [["Dispensar"], ["Pôr nas contas", "Dispensar"]])
        self.pg.click('#gov-emails [data-a="gov-pede"]')
        self.pg.click('#gov-emails [data-a="gov-sim"]')
        self.aviso("Posto nas contas")
        self.assertEqual([app for app, _ in self.postos.values()], ["gerencia"])
        for m in ("m1", "m2"):
            self.pg.click(f'#gov-emails [data-a="gov-dispensar"][data-v="{m}"]')
            self.pg.wait_for_selector(f'#gov-emails [data-gov="{m}"]', state="detached")
        self.assertEqual(self.pg.locator("#gov-emails").count(), 0, "sem nenhum, sem o cartão")
        # com a IA, eles são da Conversa
        S.EMAILS.dispensar("m1", False)
        S.salvar_config({"ia_on": True})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = 'agora'; T.render(); }")
        self.assertEqual((self.pg.locator("#gov-emails").count(), self.pg.evaluate("CORRERIA_TESTE.S.e.emails.itens.length")), (0, 1))


class OsOutrosTextos(DaTela):
    def test_o_que_parou(self):
        """O aviso do alto diz o que parou e leva ao cartão."""
        self.com_emails()
        self.emails.conferir()
        self.abrir()
        self.assertEqual(self.pg.locator('[data-a="ir-google"]').count(), 0)

        def diz(esperado):
            self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
            self.ve("#app", esperado)
            self.assertEqual(self.texto('[data-a="ir-google"]'), esperado)
        # só a permissão do Gmail saiu: param os e-mails, e as planilhas não
        S.salvar_config({"planilhas_on": True})
        self.g.erros = [erro(403, "insufficientPermissions", "Request had insufficient authentication scopes.", "PERMISSION_DENIED")]
        with self.assertRaises(Exception):
            self.emails.conferir()
        diz("Os e-mails do governo pararam: entre com o Google de novo.")
        self.conta._venceu()
        diz("As planilhas do Google e os e-mails do governo pararam: entre com o Google de novo.")
        S.salvar_config({"planilhas_on": False})
        diz("Os e-mails do governo pararam: entre com o Google de novo.")
        self.pg.click('[data-a="ir-google"]')
        self.ve("#google .status.erro", "O login do Google venceu.")
        # quem nunca permitiu o Gmail vê no cartão, e não no alto da tela
        S.EMAILS.mudar({"on": False})
        S.EMAILS.mudar({"on": True})
        self.g.entrar(self.conta)
        self.pg.evaluate("history.back()")
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.pg.wait_for_selector('[data-a="ir-google"]', state="detached")

    def test_o_comecar_do_zero(self):
        self.com_emails()
        self.abrir()
        self.opcoes("dados")
        t = self.ve("#app", "A Conta do Google sai. Os E-mails do governo desligam. Antes, o app guarda uma cópia")
        self.assertNotIn("planilhas continuam", t)
        S.salvar_config({"planilhas_on": True})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("dados")
        self.ve("#app", "A Conta do Google sai, e as planilhas continuam no seu Drive. Os E-mails do governo desligam.")

    def test_o_nome_no_uso_da_ia(self):
        self.abrir()
        tipos = [{"tipo": k, "ia": i, "usd": 0.02, "entrada": 900, "saida": 80, "chamadas": 1} for k, i in (("email:claude", "claude"), ("email:gemini", "gemini"))]
        self.trocar("**/api/estado", lambda e: e.update(custo_ia={"mes": 0.04, "hoje": 0.04, "ontem": 0, "tipos": tipos}))
        self.pg.evaluate("window.CORRERIA_TESTE.carregar()")
        self.opcoes("apps")
        for por, linhas in (("linha", ["CorrerIA: Resumir os e-mails do governo (Claude API)", "CorrerIA: Resumir os e-mails do governo (Gemini API)"]), ("tipo", ["Resumir os e-mails do governo"])):
            self.pg.evaluate("p => { const T = window.CORRERIA_TESTE; T.S.usoPor = p; T.render(); }", por)
            for x in linhas:
                self.ve("#uso", x)

    def test_a_regua(self):
        """O cartão em cada estado e os botões na Conversa e nos Gráficos, com nomes de 60 letras, em 320, 390 e 1280 px, nos dois temas."""
        self.os_apps(S)
        self.ligada("compras", entrar=False)
        self.com_emails(minutos=5000)
        for r in ("avisos@pedagio-da-estrada-inteira.exemplo.com.br", "exemplo.org.br"):
            S.EMAILS.mudar({"remetente": r, "marca": True})
        self.emails.conferir()
        self.g.erros = [(403, DESLIGADA)]
        with self.assertRaises(Exception):
            self.emails.conferir()
        cartao = """(m) => { const C = window.CORRERIA_TESTE, S = C.S; S.tela = 'opcoes'; S.aba = 'apps'; S.outro.gov = true; Object.assign(S.e.emails, m); S.e.google.ligado = !m.so; C.render(); document.querySelector('#google').scrollIntoView(); }"""
        item = [{"id": "m1", "tipo": "conta", "titulo": "Imposto do carro", "resumo": "O imposto de 2027 está pronto.", "de": "Fazenda", "dia": "2026-12-25", "valor": 830, "vencimento": "2027-01-15",
                 "onde": "Confira no site ou no aplicativo do órgão.", "feito": ["calendario"], "botoes": ["contas", "calendario"]}]
        conversa = """([itens, ia, pede]) => { const C = window.CORRERIA_TESTE, S = C.S; S.tela = ''; S.e.ia_on = ia; S.e.emails.itens = itens; S.govPede = pede ? { id: 'm1', onde: 'contas', por: true } : null;
            S.ch.msgs = [{ papel: 'ia', texto: '*Imposto do carro*\\nFazenda, 25/12/2026\\nR$ 830,00, vence em 15/01/2027', app: 'CorrerIA', gov: 'm1' }, { papel: 'ia', texto: 'Um e-mail que se diz do governo não passou na conferência do Gmail.', app: 'CorrerIA', gov: 'm2', falso: true }]; C.render(); }"""
        telas = [(nome, lambda pg, m=m: (pg.evaluate(cartao, m), pg.wait_for_selector("#google .sub-op"))) for nome, m in (("as duas chaves", {}), ("só os e-mails", {"so": True}), ("falta permitir", {"permitido": False}))]
        telas += [(nome, lambda pg, a=a, s=s: (pg.evaluate(conversa, [item, *a]), pg.wait_for_selector(s))) for nome, a, s in (("na conversa", (True, False), ".ch-msg [data-a=gov-pede]"), ("a pergunta", (True, True), "[data-a=gov-sim]"),
                                                                                                                            ("sem a IA", (False, False), "#gov-emails"))]
        erros = Regua(self.url, telas, pronto="#app .cab-bts, #lado", fora=["Ana", "Beto", "Carla"], erro=False,
                      aceitos=[(r"^toque: .*uso-bar", "as 7 barras do Uso da IA dividem a largura do celular de 320 px")]).medir()
        self.assertEqual(erros, [], "\n" + "\n".join(erros))


if __name__ == "__main__":
    unittest.main()
