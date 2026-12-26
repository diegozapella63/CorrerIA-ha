"""1.159.0, na tela, o que o dono pediu para os 8 apps: o Outro nas escolhas de tempo e no Período ("todos esses casos deve ter
uma opção 'Outros' para que a pessoa tenha a libverdade total de indicar a cada quantos dias ela quer fazer/ quantas horas";
"filtros por data também precisam de um Outro"), os botões na largura toda ("botões devem ocupar a largura inteira da tela"), o
nome em primeiro e sem fechar ("os nomes principais de algo nunca podem ser retraidos"; "deixar o nome por primeiro") e as chaves
de uma janela em Opções, no fim ("colocar em um retraivel Opções no final da tela"). O servidor é o de verdade, com as conversas
e as rondas inventadas (Ana, Beto)."""
import json
import os
import unittest
import urllib.parse
from datetime import datetime, timedelta
from unittest import mock

from tests import test_tela as T
from tests import test_tela_estados as E

S = T.S
# em cada fileira de escolhas à vista, quanto sobra da largura em cada linha (o normal: 0)
SOBRAS = """() => [...document.querySelectorAll('.chips-tempo')].filter(g => g.getClientRects().length).map(g => {
  const largura = g.getBoundingClientRect().width, linhas = {};
  for (const b of g.querySelectorAll(':scope > .chip')) { const r = b.getBoundingClientRect(); (linhas[Math.round(r.top)] ||= []).push(r); }
  return [g.getAttribute('aria-label'), Object.values(linhas).map(l => l.length), Math.max(...Object.values(linhas).map(l =>
    Math.round(largura - (Math.max(...l.map(r => r.right)) - Math.min(...l.map(r => r.left))))))]; })"""


class Outro(E.Base):
    def com_cronologia(self):
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.99.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)

    def escrever(self, campo, texto):
        """Como a pessoa: o toque no campo, o que havia sai e o número entra, tecla por tecla."""
        self.pg.locator(campo).scroll_into_view_if_needed()
        self.pg.click(campo)
        self.pg.keyboard.press("Control+a")
        self.pg.keyboard.press("Delete")
        if texto:
            self.pg.keyboard.type(texto)
        self.assertEqual(self.pg.input_value(campo), texto)

    def salvar(self, k, *avisos):
        self.pg.evaluate("() => { window.__avisos = []; }")
        self.pg.click(f"#tempo-{k}-ok")
        for a in avisos:
            self.viu(a)

    def marcada(self, onde):
        return self.pg.locator(f'{onde} .chip[aria-checked="true"]').all_inner_texts()

    def redesenhar(self):
        self.pg.evaluate("() => window.CORRERIA_TESTE.render()")

    def largura(self, px):
        self.pg.set_viewport_size({"width": px, "height": 900})
        self.pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 120))))")

    # ------------------------------------------------------------------------------------------------ as conversas
    def test_guardar_as_conversas(self):
        """Guardar as conversas por: o Outro (o último, com o lápis) abre o número embaixo; nenhuma conversa sai antes do Salvar,
        nem com um número que não vale; o guardado fora das prontas abre com ele marcado, e um das prontas o fecha."""
        velha = (datetime.now() - timedelta(days=20)).isoformat(timespec="seconds")
        S._gravar_conversas({"tela": {"_": {"atual": "c-velha", "lista": [{"id": "c-velha", "titulo": "Velha", "criada": velha, "atualizada": velha,
                                                                         "mensagens": [{"papel": "eu", "texto": "oi", "em": velha}]}]}}, "conversas": {}})
        self.addCleanup(S.salvar_config, {"apagar_dias": 30})

        def como_esta():
            return S.ler_config()["apagar_dias"], [x["id"] for x in (S.ler_json(S.CONVERSAS_ARQ)["tela"].get("_") or {}).get("lista", [])]

        cartao, campo = "#conversas-velhas", "#tempo-apagar_dias"
        self.abrir()
        self.aba("opcoes")
        self.assertEqual(self.pg.locator(f"{cartao} .chip").all_inner_texts(), ["7 dias", "30 dias", "90 dias", "Sempre", "Outro"])
        self.assertEqual((self.marcada(cartao), self.pg.locator(campo).count()), (["30 dias"], 0), "com uma das prontas, sem o campo")
        icones = self.pg.evaluate("c => [...document.querySelectorAll(c + ' .chip svg')].map(x => x.innerHTML)", cartao)
        self.assertNotIn(icones[4], icones[:4], "o Outro com o ícone dele (o lápis)")
        self.pg.click(f'{cartao} [data-v="outro"]')
        self.assertEqual((self.marcada(cartao), self.pg.input_value(campo), self.pg.evaluate("document.activeElement.id")), (["Outro"], "", campo[1:]))
        self.assertEqual(self.pg.evaluate("c => [document.querySelector(c).inputMode, document.querySelector(c).getAttribute('aria-label')]", campo), ["numeric", "Dias"])
        self.ve(cartao, "De 1 a 3650 dias.")
        self.assertEqual(como_esta(), (30, ["c-velha"]), "abrir o Outro não muda nada")
        for v in ("", "0", "9999"):
            self.escrever(campo, v)
            self.salvar("apagar_dias", "De 1 a 3650 dias.")
            self.assertEqual((self.pg.get_attribute(campo, "aria-invalid"), self.pg.input_value(campo), como_esta()), ("true", v, (30, ["c-velha"])), f"{v!r} não vale")
        self.escrever(campo, "15")
        self.assertIsNone(self.pg.get_attribute(campo, "aria-invalid"), "a borda vermelha sai assim que se escreve")
        self.redesenhar()
        self.assertEqual((self.pg.input_value(campo), self.marcada(cartao)), ("15", ["Outro"]), "a tela se desenha sozinha de tempos em tempos: o escrito fica")
        self.pg.focus(campo)
        self.pg.keyboard.press("Tab")
        self.pg.wait_for_timeout(250)
        self.assertEqual(como_esta(), (30, ["c-velha"]), "sair do campo não salva: nenhuma conversa sai antes do Salvar")
        self.escrever(campo, "45")
        self.pg.focus(campo)
        self.pg.keyboard.press("Enter")  # 1.169.0: o mesmo que o Salvar
        self.viu("As conversas sem uso por 45 dias saem sozinhas")
        self.assertEqual((como_esta(), self.marcada(cartao), self.pg.input_value(campo)), ((45, ["c-velha"]), ["Outro"], "45"))
        self.recarregar()
        self.aba("opcoes")
        self.assertEqual((self.marcada(cartao), self.pg.input_value(campo)), (["Outro"], "45"), "o guardado fora das prontas abre com o Outro")
        self.escrever(campo, "15")
        self.salvar("apagar_dias", "As conversas sem uso por 15 dias saem sozinhas")
        self.assertEqual(como_esta(), (15, []), "salvo: a de 20 dias saiu")
        self.escrever(campo, "90")
        self.salvar("apagar_dias", "As conversas sem uso por 90 dias saem sozinhas")
        self.pg.wait_for_selector(f'{cartao} [data-v="90"][aria-checked="true"]')
        self.assertEqual((self.marcada(cartao), self.pg.locator(campo).count()), (["90 dias"], 0), "um das prontas: o Outro fecha")
        self.pg.click(f'{cartao} [data-v="outro"]')
        self.assertEqual(self.pg.input_value(campo), "", "aberto de novo, sem o número de antes")
        self.escrever(campo, "1")
        self.salvar("apagar_dias", "As conversas sem uso por 1 dia saem sozinhas")
        self.pg.click(f'{cartao} [data-v="0"]')
        self.viu("As conversas ficam guardadas")
        self.assertEqual((S.ler_config()["apagar_dias"], self.marcada(cartao), self.pg.locator(campo).count()), (0, ["Sempre"], 0))

    def test_sem_conexao_o_escrito_fica_e_sair_desiste(self):
        """Não gravou: o número continua no campo, para tentar de novo; a outra aba e a outra tela fecham o Outro não salvo."""
        self.addCleanup(S.salvar_config, {"apagar_dias": 30})
        cartao, campo = "#conversas-velhas", "#tempo-apagar_dias"
        self.abrir()
        self.aba("opcoes")
        self.pg.click(f'{cartao} [data-v="outro"]')
        self.escrever(campo, "45")
        self.falhar("**/api/config", "O servidor caiu.")
        self.salvar("apagar_dias", "O servidor caiu.")
        self.redesenhar()
        self.assertEqual((self.pg.input_value(campo), self.marcada(cartao), S.ler_config()["apagar_dias"]), ("45", ["Outro"], 30))
        self.pg.unroute("**/api/config")
        for sair, voltar in (('.abas [data-v="aparencia"]', '.abas [data-v="opcoes"]'), (None, None)):
            if sair:
                self.pg.click(sair)
                self.pg.wait_for_selector(cartao, state="detached")
                self.pg.click(voltar)
            else:
                self.pg.go_back()  # as Configurações voltam ao Mais
                self.pg.wait_for_selector(cartao, state="detached")
                self.pg.click('.mais-menu [data-a="opcoes"]')
                self.pg.click('.abas [data-v="opcoes"]')
            self.pg.wait_for_selector(cartao)
            self.assertEqual((self.marcada(cartao), self.pg.locator(campo).count()), (["30 dias"], 0), "o que não foi salvo não fica marcado")
            self.pg.click(f'{cartao} [data-v="outro"]')
            self.assertEqual(self.pg.input_value(campo), "")
            self.escrever(campo, "12")
        self.assertEqual(S.ler_config()["apagar_dias"], 30)

    # ------------------------------------------------------------------------------------------------ o Recolher
    def test_recolher_a_conversa(self):
        """Recolher a Conversa sozinha: o Outro vai de 1 a 120 minutos, e a Tela cheia recolhe nesse tempo; ao painel da
        CronologIA vai no máximo uma hora (é até onde ela aceita; com mais, as Anotações sairiam nos 3 minutos dela)."""
        self.addCleanup(S.salvar_config, {"recolher": 3})
        self.publicar_app()
        self.com_cronologia()
        self.abrir()
        self.aba("opcoes")
        campo = "#tempo-recolher"
        self.assertEqual(self.marcada("#recolher"), ["3 min"])
        self.pg.click('#recolher [data-v="outro"]')
        self.ve("#recolher", "De 1 a 120 minutos.")
        for v in ("", "0", "121"):
            self.escrever(campo, v)
            self.salvar("recolher", "De 1 a 120 minutos.")
            self.assertEqual((self.pg.get_attribute(campo, "aria-invalid"), S.ler_config()["recolher"]), ("true", 3), v)
        self.escrever(campo, "25")
        self.salvar("recolher", "Recolhe depois de 25 minutos sem uso")
        self.assertEqual((S.ler_config()["recolher"], self.marcada("#recolher")), (25, ["Outro"]))
        # na Tela cheia, o relógio adiantado: aberta até os 25 minutos
        self.pg.set_viewport_size({"width": 1440, "height": 900})
        self.pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=T.Tela.PAINEL_FALSO, content_type="text/html"))
        self.pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.pg.clock.install()
        self.recarregar()
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia.recolhida #painel", state="attached")
        fr = T.Tela.frame_do_painel(self)
        fr.wait_for_function("() => window.__c.length && window.__c.at(-1).recolher_ms === 25 * 60000")
        self.pg.evaluate("() => { window.CORRERIA_TESTE.S.e.recolher = 90; window.CORRERIA_TESTE.render(); }")
        self.pg.frame_locator("#painel").locator("#conv").click()
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        fr.wait_for_function("() => window.__c.at(-1).recolher_ms === 3600000")
        self.pg.evaluate("() => { window.CORRERIA_TESTE.S.e.recolher = 25; window.CORRERIA_TESTE.render(); }")
        self.pg.click("#ch-txt")  # usar conta o tempo de novo
        self.pg.clock.fast_forward("24:00")
        self.assertEqual(self.pg.locator("body.recolhida").count(), 0, "24 minutos: continua aberta")
        self.pg.clock.fast_forward("01:10")
        self.pg.wait_for_selector("body.recolhida", state="attached")

    # ------------------------------------------------------------------------------------------------ onde o Outro já existia
    def test_o_escrito_fica_nas_rondas_e_nos_quadros(self):
        """O prazo de uma ronda e o Trocar a cada dos Quadros já tinham o Outro: o que se escreve também fica quando a tela se
        desenha de novo (o campo voltava ao número guardado), e o Salvar grava esse número."""
        self.publicar_app()
        self.com_cronologia()
        self.abrir(antes=lambda pg: self.api("**/api/rondas", get=E.RONDAS, pg=pg))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-casa")
        self.carregou("api/rondas", "api/rondas/editor")
        self.escrever("#ronda-outro-casa", "20")
        self.redesenhar()
        self.assertEqual(self.pg.input_value("#ronda-outro-casa"), "20")
        self.pg.click('[data-a="ronda-outro"][data-r="casa"]')
        self.viu("Aviso depois de 20 dias sem ronda")
        self.assertEqual(S.ler_config()["ronda_prazos"].get("casa"), 20)
        icone = "s => document.querySelector(s + ' svg').innerHTML"
        lapis = self.pg.evaluate(icone, '#ronda-casa [data-a="ronda-dias"][data-v="outro"]')
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")
        self.pg.click('.mais-menu [data-a="tela-quadros"]')
        self.pg.click('[data-a="qd-tempo-outro"][data-b="esq_baixo"]')
        self.escrever("#qd-outro-esq_baixo", "45")
        self.redesenhar()
        self.assertEqual(self.pg.input_value("#qd-outro-esq_baixo"), "45")
        self.pg.click('[data-a="qd-tempo-salvar"][data-b="esq_baixo"]')
        self.pg.wait_for_function("() => (window.__avisos || []).some(t => t.startsWith('Troca a cada 45'))")
        self.assertEqual(S.ler_config()["quadro"]["trocas"]["esq_baixo"], 45)
        self.assertEqual(self.pg.evaluate(icone, '[data-a="qd-tempo-outro"]'), lapis, "o Outro com o mesmo ícone nas duas telas (o lápis)")

    # ------------------------------------------------------------------------------------------------ o Período do Relatório
    def relatorio(self):
        """O Relatório aberto num dia fixo, 10/03/2026 (aqui e no servidor), com quatro rondas feitas."""
        dia = datetime(2026, 3, 10, 9, 0)

        class Relogio(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 3, 10, 9, 0)

        feitas = [{"ronda": "casa", "onde": o, "em": f"{d}T18:00:00", "pessoa": "Ana", "perguntas": 2}
                  for d, o in (("2025-11-01", "Sala"), ("2025-12-20", "Cozinha"), ("2026-01-20", "Quarto"), ("2026-03-08", "Sala"))]
        for p in (mock.patch.object(S, "historico_rondas", return_value=feitas), mock.patch.object(S.relatorio, "datetime", Relogio)):
            p.start()
            self.addCleanup(p.stop)
        self.publicar_app()  # sem nenhum app ligado, o Mais não tem o Relatório
        self.abrir(antes=lambda pg: pg.clock.set_fixed_time(dia))
        self.pedidos = []
        self.pg.on("request", lambda r: self.pedidos.append(dict(urllib.parse.parse_qsl(urllib.parse.urlparse(r.url).query))) if "/api/relatorio?" in r.url else None)
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-relatorio"]')
        self.pg.wait_for_selector(".rel-cab")
        if self.pg.get_attribute("#rel-filtros", "aria-expanded") == "false":  # 1.160.4: no celular, o Filtros do Relatório começa fechado
            self.pg.click("#rel-filtros")

    def cabecalho(self, *comeco):
        """A linha do cabeçalho do relatório já com o que se espera (o de antes fica apagado até o novo chegar)."""
        t = " · ".join(comeco)
        self.pg.wait_for_function("t => !document.querySelector('.rel-cab.lendo') && (document.querySelector('.rel-meta') || {}).textContent?.startsWith(t)", arg=t)

    def datas(self):
        return [self.texto("#rel-de").replace("\n", " "), self.texto("#rel-ate").replace("\n", " ")]

    def test_o_periodo_e_o_outro(self):
        """O Período em botões, com os nomes da família na ordem dela e o Outro no fim; ele abre o De e o Até com as datas que
        estão na tela, e os números continuam os mesmos; o mês abre embaixo do que foi tocado, com as setas e, pelo nome do mês,
        os meses do ano; depois de hoje, nada se escolhe; o outro lado acompanha; e o PDF sai das mesmas datas."""
        self.relatorio()
        self.assertEqual(self.pg.locator("#rel-periodo .chip").all_inner_texts(),
                         ["Últimos 7 dias", "Este mês", "Mês passado", "Últimos 30 dias", "Últimos 3 meses", "Tudo", "Outro"])
        self.cabecalho("1 ronda feita", "Últimos 30 dias", "09/02/2026 a 10/03/2026")
        self.assertEqual((self.marcada("#rel-periodo"), self.pg.locator("#rel-de, #rel-ate, .tcal").count()), (["Últimos 30 dias"], 0))
        for v, *diz in (("7d", "1 ronda feita", "Últimos 7 dias", "04/03/2026 a 10/03/2026"), ("mes", "1 ronda feita", "Este mês", "01/03/2026 a 10/03/2026"),
                        ("mes-passado", "0 rondas feitas", "Mês passado", "01/02/2026 a 28/02/2026"), ("90d", "3 rondas feitas", "Últimos 3 meses", "11/12/2025 a 10/03/2026")):
            self.pg.click(f'#rel-periodo [data-v="{v}"]')
            self.cabecalho(*diz)
            self.assertEqual(self.marcada("#rel-periodo"), [diz[1]])
        # o Outro com as datas da tela
        self.pg.click('#rel-periodo [data-v="outro"]')
        self.cabecalho("3 rondas feitas", "11/12/2025 a 10/03/2026")
        self.assertEqual((self.datas(), self.pg.locator(".tcal").count()), (["De 11/12/2025", "Até 10/03/2026"], 0))
        self.assertEqual({k: self.pedidos[-1].get(k) for k in ("periodo", "de", "ate")}, {"periodo": "outro", "de": "2025-12-11", "ate": "2026-03-10"})
        # o De: o mês dele aberto; outro toque fecha
        self.pg.click("#rel-de")
        self.assertEqual([self.pg.get_attribute(s, "aria-expanded") for s in ("#rel-de", "#rel-ate")], ["true", "false"])
        self.assertEqual((self.texto(".tcal-t"), self.pg.locator(".tcal-d").count(), self.pg.locator(".tcal-d.on").inner_text()), ("Dezembro de 2025", 31, "11"))
        self.assertEqual(self.pg.evaluate("[...document.querySelector('.tcal-g').children].slice(7).findIndex(x => x.matches('.tcal-d'))"), 1, "1º de dezembro de 2025 é segunda")
        self.pg.click("#rel-de")
        self.assertEqual(self.pg.locator(".tcal").count(), 0)
        self.pg.click("#rel-de")
        self.pg.click('.tcal [aria-label="Mês anterior"]')
        self.assertEqual((self.texto(".tcal-t"), self.pg.locator(".tcal-d").count(), self.pg.locator(".tcal-d.on").count()), ("Novembro de 2025", 30, 0))
        self.pg.click('.tcal-d[data-v="2025-11-01"]')
        self.cabecalho("4 rondas feitas", "01/11/2025 a 10/03/2026")
        self.assertEqual((self.datas(), self.pg.locator(".tcal").count(), self.pg.evaluate("document.activeElement.id")), (["De 01/11/2025", "Até 10/03/2026"], 0, "rel-de"))
        # o Até: hoje é o último dia; pelo nome do mês, os meses do ano
        self.pg.click("#rel-ate")
        dias = self.pg.evaluate("[...document.querySelectorAll('.tcal-d')].map(b => [b.textContent, b.disabled, b.classList.contains('hoje')])")
        self.assertEqual(([d for d, inativo, _ in dias if not inativo], [d for d, _, hoje in dias if hoje]), ([str(n) for n in range(1, 11)], ["10"]), "depois de hoje, nada")
        self.assertTrue(self.pg.is_disabled('.tcal [aria-label="Próximo mês"]'))
        self.pg.click(".tcal-t")
        meses = lambda: self.pg.evaluate("[...document.querySelectorAll('.tcal-mes')].filter(b => !b.disabled).map(b => b.textContent)")  # noqa: E731
        self.assertEqual((self.texto(".tcal-t"), meses(), self.pg.is_disabled('.tcal [aria-label="Próximo ano"]')), ("2026", ["jan", "fev", "mar"], True))
        self.pg.click('.tcal [aria-label="Ano anterior"]')
        self.assertEqual((self.texto(".tcal-t"), len(meses())), ("2025", 12))
        self.pg.click('.tcal-mes[data-v="2025-12"]')
        self.assertEqual(self.texto(".tcal-t"), "Dezembro de 2025")
        self.pg.click('.tcal-d[data-v="2025-12-31"]')
        self.cabecalho("2 rondas feitas", "01/11/2025 a 31/12/2025")
        # o De depois do Até: o Até acompanha, e o período fica de um dia
        self.pg.click("#rel-de")
        for _ in range(2):
            self.pg.click('.tcal [aria-label="Próximo mês"]')
        self.pg.click('.tcal-d[data-v="2026-01-20"]')
        self.cabecalho("1 ronda feita", "20/01/2026", "10/03/2026 às 09:00")
        self.assertEqual(self.datas(), ["De 20/01/2026", "Até 20/01/2026"])
        # e o Até antes do De: o De acompanha
        self.pg.click("#rel-ate")
        self.pg.click('.tcal [aria-label="Mês anterior"]')
        self.pg.click('.tcal-d[data-v="2025-12-20"]')
        self.cabecalho("1 ronda feita", "20/12/2025", "10/03/2026")
        self.assertEqual(self.datas(), ["De 20/12/2025", "Até 20/12/2025"])
        # o PDF das mesmas datas
        href = self.pg.get_attribute(".rel-tools a.btn.pri", "href")
        self.assertIn("periodo=outro&de=2025-12-20&ate=2025-12-20", href)
        self.assertEqual(self.pg.evaluate("h => fetch(h).then(r => r.arrayBuffer().then(b => [r.status, new TextDecoder('latin1').decode(b.slice(0, 5))]))", href), [200, "%PDF-"])
        # do Tudo para o Outro: o De é o dia da primeira ronda; e uma pronta fecha o Outro
        self.pg.click('#rel-periodo [data-v="tudo"]')
        self.cabecalho("4 rondas feitas", "Tudo", "10/03/2026")
        self.assertEqual(self.pg.locator("#rel-de, #rel-ate").count(), 0)
        self.pg.click('#rel-periodo [data-v="outro"]')
        self.cabecalho("4 rondas feitas", "01/11/2025 a 10/03/2026")
        self.assertEqual(self.datas(), ["De 01/11/2025", "Até 10/03/2026"])

    def test_o_periodo_pelo_teclado(self):
        """No computador, pelas teclas: escolhido o mês, ou na seta que parou (não há mês depois de hoje), o foco fica no título do
        calendário; escolhido o dia, volta ao De ou ao Até."""
        self.relatorio()
        self.largura(1280)
        foco = lambda: self.pg.evaluate("(e => e.id || e.getAttribute('aria-label') || e.className)(document.activeElement)")  # noqa: E731
        self.pg.click('#rel-periodo [data-v="outro"]')
        self.cabecalho("1 ronda feita", "09/02/2026")
        self.pg.focus("#rel-de")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector(".tcal.de")
        self.assertEqual(foco(), "rel-de")
        self.pg.focus('.tcal [aria-label="Próximo mês"]')
        self.pg.keyboard.press("Enter")
        self.assertEqual((self.texto(".tcal-t"), foco()), ("Março de 2026", "Março de 2026: escolher o mês e o ano"), "a seta parou: o foco no título")
        self.pg.keyboard.press("Enter")
        self.pg.focus('.tcal-mes[data-v="2026-01"]')
        self.pg.keyboard.press("Enter")
        self.assertEqual(foco(), "Janeiro de 2026: escolher o mês e o ano")
        self.pg.focus('.tcal-d[data-v="2026-01-20"]')
        self.pg.keyboard.press("Enter")
        self.cabecalho("2 rondas feitas", "20/01/2026 a 10/03/2026")
        self.assertEqual(foco(), "rel-de")

    # ------------------------------------------------------------------------------------------------ na largura toda
    def test_as_escolhas_na_largura_toda(self):
        """Em 320, 390, 1000 e 1280 px, nenhuma linha de uma fileira de escolhas termina antes do fim (a última sozinha ocupa a linha
        toda; no computador, o Período em duas linhas), com o Outro aberto e fechado, e nada sai da tela."""
        self.publicar_app()
        self.com_cronologia()
        self.relatorio()

        def conferir(onde, *nomes):
            for px in (320, 390, 1000, 1280):
                self.largura(px)
                fileiras = self.pg.evaluate(SOBRAS)
                for n in nomes:
                    self.assertIn(n, [f[0] for f in fileiras], f"{onde} em {px} px")
                self.assertEqual([f for f in fileiras if abs(f[2]) > 1], [], f"{onde} em {px} px: (a fileira, quantos em cada linha, a sobra)")
                self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), f"{onde} em {px} px")
                if "Período" in nomes:
                    self.assertEqual(next(f[1] for f in fileiras if f[0] == "Período"), [2, 2, 2, 1] if px < 1000 else [4, 3], f"{px} px")
            self.largura(390)

        conferir("o Relatório", "Período")
        self.pg.click('#rel-periodo [data-v="outro"]')
        self.pg.click("#rel-ate")
        conferir("o Relatório no Outro", "Período", "As datas do período")
        # no computador, o mês embaixo do botão dele
        self.largura(1280)
        lado = """s => { const m = document.querySelector('.tcal').getBoundingClientRect(), b = document.querySelector(s).getBoundingClientRect(); return [Math.round(m.left - b.left), Math.round(m.right - b.right), m.top >= b.bottom]; }"""
        self.assertEqual(self.pg.evaluate(lado, "#rel-ate"), [0, 0, True])
        self.pg.click("#rel-de")
        self.assertEqual(self.pg.evaluate(lado, "#rel-de"), [0, 0, True])
        self.largura(390)
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector("#recolher")
        conferir("as Opções", "Guardar as conversas por", "Recolher a Conversa sozinha")
        self.pg.click('#conversas-velhas [data-v="outro"]')
        self.pg.click('#recolher [data-v="outro"]')
        conferir("as Opções no Outro", "Guardar as conversas por", "Recolher a Conversa sozinha")

    # ------------------------------------------------------------------------------------------------ o nome e as Opções
    def test_o_nome_da_ronda_e_as_opcoes(self):
        """Editar ronda e Nova ronda: o Nome em primeiro, sem o título que fechava (nem numa casa que o deixou fechado, nem com o
        Fechar tudo); o Por cômodo em Opções, o último antes dos botões, que fecha e diz no título o que está ligado."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(antes=lambda pg: (pg.add_init_script("if (!localStorage.getItem('correria-fechadas')) localStorage.setItem('correria-fechadas', '[\"Ronda\"]');"),
                                     self.api("**/api/rondas", get=E.RONDAS, pg=pg), self.api("**/api/rondas/editor", get=E.editor(False), pg=pg)))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.click('[data-a="rd-editar"][data-v="casa"]')
        self.pg.wait_for_selector("#janela #rd-etapas")
        partes = "[...document.querySelectorAll('#janela section.card, #janela #rd-acoes')].map(x => x.id)"
        self.assertEqual(self.pg.evaluate(partes), ["rd-ronda", "rd-etapas", "rd-opcoes", "rd-acoes"])
        campos = "[...document.querySelectorAll('#janela .campo > label')].slice(0, 2).map(l => l.innerText.trim())"
        self.assertEqual((self.pg.evaluate(campos), self.pg.locator("#rd-ronda [data-dobra], #rd-ronda .dobra-ic").count()), (["Nome", "Objetivo"], 0))
        self.assertTrue(self.pg.is_visible("#rd-nome"), "o «Ronda» fechado de antes não esconde o Nome")
        titulo, chave = "#rd-opcoes > .rot", '#rd-opcoes [data-a="rd-onde"]'
        self.assertEqual((self.texto(titulo), self.pg.is_visible(chave), self.pg.get_attribute(chave, "aria-checked")), ("Opções", True, "true"), "aberta: só o nome")
        tudo = "#janela .jn-cab > .dobrar-tudo.dt-cab"
        self.pg.click(tudo)
        self.pg.wait_for_selector("#rd-opcoes.fechada")
        self.assertEqual((self.texto(titulo), self.pg.is_visible(chave), self.pg.is_visible("#rd-nome")), ("Opções · Por cômodo", False, True), "o Fechar tudo não fecha o Nome")
        self.assertEqual(self.pg.get_attribute(titulo, "aria-expanded"), "false")
        self.pg.click(titulo)
        self.pg.click(chave)
        self.pg.wait_for_selector(chave + '[aria-checked="false"]')
        self.pg.click(titulo)
        self.assertEqual(self.texto(titulo), "Opções · Nenhuma")
        self.pg.click(titulo)
        # a Nova ronda: as mesmas partes, com o Adicionar etapa antes das Opções
        self.pg.click(chave)  # como estava: nada a salvar
        self.pg.click('#janela [data-a="janela-fechar"]')
        self.pg.wait_for_selector("#janela", state="detached")
        self.pg.click('#app .cab-bts [data-a="adicionar"]')
        self.pg.wait_for_selector("#janela #rd-catalogo")
        self.assertEqual(self.pg.evaluate(partes), ["rd-ronda", "rd-etapas", "rd-catalogo", "rd-opcoes", "rd-acoes"])

    def test_o_nome_do_quadro_em_primeiro(self):
        """Novo quadro: o Nome do quadro antes do O que mostrar, sem fechar; as Colunas, três na mesma linha, na largura toda."""
        self.abrir()
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        y = "s => document.querySelector(s).getBoundingClientRect().top"
        self.assertLess(self.pg.evaluate(y, "#qd-nome"), self.pg.evaluate(y, "#qd-pronto"))
        self.assertEqual(self.pg.evaluate("document.querySelector('#qd-editor .campo label').innerText.trim()"), "Nome do quadro")
        self.pg.click("#janela .jn-cab > .dobrar-tudo.dt-cab")
        self.pg.wait_for_function("() => document.querySelector('#janela .dt-cab').getAttribute('aria-label') === 'Abrir tudo'")
        self.assertTrue(self.pg.is_visible("#qd-nome"), "o Fechar tudo não fecha o Nome")
        self.pg.click("#janela .jn-cab > .dobrar-tudo.dt-cab")
        self.pg.click('#qd-pronto [data-a="qd-modelo"][data-v=""]')
        self.pg.wait_for_selector('[data-a="qd-colunas"]')
        self.assertLess(self.pg.evaluate(y, "#qd-nome"), self.pg.evaluate(y, "#qd-pronto"), "com o escolhido, também")
        for px in (320, 390, 1000, 1280):
            self.largura(px)
            fileiras = {f[0]: f[1:] for f in self.pg.evaluate(SOBRAS)}
            self.assertEqual(fileiras["Colunas"][0], [3], f"{px} px")
            self.assertEqual({k: v for k, v in fileiras.items() if abs(v[1]) > 1}, {}, f"{px} px")


if __name__ == "__main__":
    unittest.main()
