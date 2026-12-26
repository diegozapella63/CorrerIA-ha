"""A tela do CorrerIA nos estados que a casa de teste não tem: as respostas do servidor trocadas no caminho (page.route),
como chegariam de outra casa, de um app de outra versão ou de um servidor com problema: o WhatsApp e o conector em cada
estado, os Gráficos com o tempo, a energia, o placar e os quadros, as falhas de cada pedido e o aparelho sem
armazenamento. Pessoas, números e valores inventados (Ana, Beto)."""
import base64
import json
import os
import time
import unittest
from unittest import mock
from datetime import datetime, timezone

from tests import test_tela as T
from tests.base import AppFalso

S = T.S
AGORA = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")  # agora, no fuso do aparelho


class Base(unittest.TestCase):
    """O servidor, a Meta e o GerencIA de mentira do tests/test_tela.py (as mesmas funções, sem repetir os testes de lá)."""
    setUpClass = classmethod(T.Tela.setUpClass.__func__)  # fecha tudo sozinho no fim (addClassCleanup)
    setUp = T.Tela.setUp
    opcoes = T.Tela.opcoes
    texto = T.Tela.texto
    aviso = T.Tela.aviso
    publicar_app = T.Tela.publicar_app
    recarregar = T.Tela.recarregar
    quadros = T.Tela.quadros

    def abrir(self, espera="#ch-txt", largura=390, altura=844, antes=None, **kw):
        """A página; antes(pg), antes de abrir (as rotas trocadas, os scripts de início)."""
        self.pg = self.nav.new_page(viewport={"width": largura, "height": altura}, color_scheme="dark", **kw)
        self.addCleanup(self.pg.close)
        self.pg.on("pageerror", lambda e: self.erros.append(str(e)))
        self.pg.set_default_timeout(5000)
        self.pg.set_default_navigation_timeout(20000)  # o /api/estado trocado no caminho passa pelo servidor de verdade antes
        # todos os avisos (o #toast), em ordem: dois que chegam juntos não se perdem
        self.pg.add_init_script("""addEventListener('DOMContentLoaded', () => { const t = document.querySelector('#toast'); window.__avisos = [];
            if (t) new MutationObserver(() => window.__avisos.push((t.querySelector('.toast-t') || t).textContent)).observe(t, { childList: true, characterData: true, subtree: true }); });""")
        if antes:
            antes(self.pg)
        self.pg.goto(self.url)
        if espera:
            self.pg.wait_for_selector(espera)
        self.addCleanup(lambda: self.assertEqual(self.erros, [], "nenhum erro na página"))

    def trocar(self, padrao, mudar, pg=None):
        """A resposta de verdade do servidor, mudada por mudar(j) (que muda j ou devolve outra)."""
        def rota(route):
            r = route.fetch()
            try:
                j = r.json()
            except Exception:  # noqa: BLE001
                return route.fulfill(response=r)
            novo = mudar(j)
            route.fulfill(response=r, json=j if novo is None else novo)
        (pg or self.pg).route(padrao, rota)

    def falhar(self, padrao, erro="O servidor caiu.", status=500, pg=None):
        (pg or self.pg).route(padrao, lambda route: route.fulfill(status=status, json={"erro": erro} if erro else None, body=None if erro else "x"))

    def responder(self, padrao, j, pg=None):
        (pg or self.pg).route(padrao, lambda route: route.fulfill(status=200, json=j))

    def api(self, padrao, get=None, post=None, pg=None):
        """O pedido trocado: get e post são o JSON da resposta, uma função do pedido que devolve o JSON, ou um erro (str);
        None deixa o pedido ir ao servidor."""
        def rota(route):
            r = route.request
            x = get if r.method == "GET" else post
            if x is None:
                return route.continue_()
            if callable(x):
                x = x(r)
            if isinstance(x, str):
                return route.fulfill(status=500, json={"erro": x})
            route.fulfill(json=x)
        (pg or self.pg).route(padrao, rota)

    def com_estado(self, mudar):
        """Troca o /api/estado e abre a página de novo."""
        self.pg.unroute("**/api/estado")
        self.trocar("**/api/estado", mudar)
        self.recarregar()

    def aba(self, aba):
        self.opcoes(aba)

    def carregou(self, *rotas):
        """Os pedidos da tela (rotas: o fim do caminho, como 'api/rondas/editor') já voltaram e a tela se desenhou com eles: um
        desenho que chega depois troca os campos, e o que foi escrito neles se perdia (com a suíte inteira)."""
        self.pg.wait_for_function("""(rs) => rs.every((r) => performance.getEntriesByType('resource')
            .some((e) => new URL(e.name).pathname.endsWith('/' + r) && e.responseEnd > 0))""", arg=list(rotas))
        self.pg.evaluate("new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")

    def viu(self, texto):
        """O aviso apareceu (agora ou antes, mesmo que outro tenha vindo logo depois)."""
        self.pg.wait_for_function("t => (window.__avisos || []).includes(t)", arg=texto)

    def quando(self, chegou, segundos=30):
        """Espera o que a tela muda no servidor (chegou diz se já mudou). O limite é só para um defeito de verdade: com o computador
        cheio, um pedido passa de 5 s."""
        fim = time.monotonic() + segundos
        while not chegou() and time.monotonic() < fim:
            self.pg.wait_for_timeout(50)

    # o menor contraste da letra com o fundo dela (os fundos transparentes, um sobre o outro), entre os elementos do seletor
    CONTRASTE = """s => {
      const x = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
      const L = c => [0.2126, 0.7152, 0.0722].reduce((t, k, i) => { const v = c[i] / 255; return t + k * (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); }, 0);
      const pinta = cores => { x.clearRect(0, 0, 1, 1); cores.forEach(c => { x.fillStyle = c; x.fillRect(0, 0, 1, 1); }); return [...x.getImageData(0, 0, 1, 1).data]; };
      const cs = [...document.querySelectorAll(s)].filter(e => e.getClientRects().length && e.textContent.trim()).map(e => {
        const fundos = []; for (let p = e; p; p = p.parentElement) fundos.unshift(getComputedStyle(p).backgroundColor);
        const f = L(pinta(fundos)), t = L(pinta([...fundos, getComputedStyle(e).color]));
        return (Math.max(f, t) + 0.05) / (Math.min(f, t) + 0.05);
      });
      return cs.length ? Math.round(Math.min(...cs) * 100) / 100 : 0;
    }"""

    def contraste(self, *seletores):
        """Nos dois temas, cada seletor com 4,5 ou mais (o texto pequeno)."""
        for tema in ("claro", "escuro"):
            self.pg.evaluate("t => { document.documentElement.dataset.theme = t === 'claro' ? 'light' : 'dark'; }", tema)
            for s in seletores:
                self.assertGreaterEqual(self.pg.evaluate(self.CONTRASTE, s), 4.5, f"{s} no {tema}")

    def valores_soltos(self):
        """1.158.0: os valores com o espaço comum depois do R$ ou do US$ (no fim da linha, o número ia para a de baixo)."""
        return self.pg.evaluate("(document.querySelector('#app').innerText.match(/(R|US)\\$ [\\d−-]\\S*/g) || [])")

    def ve(self, sel, *textos):
        """Os textos na parte da tela. A lista e a janela se desenham depois do aviso: espera até 5 s eles chegarem (sem
        esperar, o Falhas às vezes lia a lista ainda sem o «Nenhuma conversa.»)."""
        try:
            self.pg.wait_for_function("([s, ts]) => { const e = document.querySelector(s); return !!e && ts.every(t => e.innerText.includes(t)); }",
                                      arg=[sel, list(textos)], timeout=5000)
        except Exception:  # noqa: BLE001 - não chegaram: o assert de baixo mostra o que está na tela
            pass
        t = self.pg.inner_text(sel)
        for x in textos:
            self.assertIn(x, t)
        return t


class Configuracoes(Base):
    # o respiro de um cartão, em cima e embaixo: até o primeiro e o último que desenham algo (o texto, o fundo, a borda, o ícone)
    RESPIRO = """() => { const px = x => parseFloat(x) || 0;
      const liso = s => /rgba\\(0, 0, 0, 0\\)|transparent/.test(s.backgroundColor) && !(px(s.borderBottomWidth) && s.borderBottomStyle !== 'none');
      return [...document.querySelectorAll('#app .card')].filter(c => c.offsetParent).map(c => { const r = c.getBoundingClientRect(); let ini = r.bottom, fim = r.top;
        for (const e of c.querySelectorAll('*')) { const q = e.getBoundingClientRect(), d = e.closest('details:not([open])');
          if (!q.height || !q.width || (d && !e.closest('summary')) || (e.closest('svg') && e.tagName !== 'svg')) continue;
          if (liso(getComputedStyle(e)) && ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && !/^(svg|INPUT|TEXTAREA|SELECT)$/i.test(e.tagName)) continue;
          ini = Math.min(ini, q.top); fim = Math.max(fim, q.bottom); }
        return [c.id, Math.round(ini - r.top), Math.round(r.bottom - fim)]; }); }"""

    def test_o_respiro_dos_cartoes_igual_em_cima_e_embaixo(self):
        """1.158.0 (o PADROES.md, «Espaçamentos»): sobravam de 31 a 44 px embaixo do último de vários cartões, contra 21 em cima;
        e o Modo avançado e o Avisar no celular ficavam colados."""
        def casa(e):
            e["config"].update(whatsapp=True, endereco="https://casa-exemplo.duckdns.org:8443")
            e["mcp"].update(ligado=True, conexoes=[{"id": "1", "nome": "Claude", "pessoa": "Ana", "usado": AGORA}])
            e["registro"] = [{"tipo": "recebida", "quem": "Ana", "em": AGORA, "texto": "Quanto gastei?"}]
            e["rondas"].update(ligado=True, escolha=True, celular=True)
            e.update(cheia=True, painel="/app/cronologia-ha?conversa=1", painel_cabecalho=True)
            e["quadro"].update(usar=True)
        self.publicar_app()
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", casa, pg))
        visto = {}
        self.aba("apps")
        for aba in ("apps", "whatsapp", "mcp", "dados", "aparencia", "opcoes"):
            self.pg.click(f'.abas [data-v="{aba}"]')
            self.pg.wait_for_timeout(300)
            visto.update({i: (a, b) for i, a, b in self.pg.evaluate(self.RESPIRO)})
        self.assertGreaterEqual(set(visto), {"apps", "sensores", "whatsapp", "webhook", "pessoas", "mensagens", "mcp", "quadro", "rondas", "conversas-velhas", "tela-cheia", "onde"})
        self.assertEqual({i: v for i, v in visto.items() if abs(v[0] - v[1]) > 4}, {}, "(em cima, embaixo) de cada cartão, em px")
        vao = self.pg.evaluate("() => document.querySelector('#ronda-celular b').getBoundingClientRect().top - document.querySelector('#rondas .rd-av').getBoundingClientRect().bottom")
        self.assertGreaterEqual(vao, 14, "o Avisar no celular separado do Modo avançado")

    def test_1_158_a_setinha_e_a_palavra_achada(self):
        """1.158.0: uma caixa de escolha dentro de um quadro recuado tem a setinha, como as outras (parecia um campo de escrever);
        e, na busca das Configurações, a palavra achada num botão cheio fica na cor do texto (ficava branca sobre o lilás claro)."""
        def casa(e):
            e["ias"] = {"lista": [{"id": "ai_task.claude", "nome": "Claude"}, {"id": "ai_task.gemini", "nome": "Gemini"}]}
        self.publicar_app()
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", casa, pg))
        self.aba("apps")
        self.pg.wait_for_selector(".sub-box select.inp", state="attached")
        setas = self.pg.evaluate("[...document.querySelectorAll('select.inp')].map(e => [e.id, getComputedStyle(e).backgroundImage !== 'none'])")
        self.assertEqual([i for i, tem in setas if not tem], [])
        self.pg.fill("#busca-config", "backup")
        self.pg.wait_for_function("() => CSS.highlights && CSS.highlights.get('busca-rapida') && CSS.highlights.get('busca-rapida').size > 0")
        cores = self.pg.evaluate("""() => { const b = [...document.querySelectorAll('.btn.pri')].find(x => /backup/i.test(x.innerText)); return [getComputedStyle(b).color, getComputedStyle(b, '::highlight(busca-rapida)').color, getComputedStyle(document.body).color]; }""")
        self.assertNotEqual(cores[0], cores[2], "o botão cheio tem a letra de outra cor")
        self.assertEqual(cores[1], cores[2], "a palavra achada, na cor do texto")

    def test_1_158_a_marca_da_busca_volta_com_a_tela(self):
        """1.158.0 (teclas.js): a tela que se desenha de novo com uma palavra na busca (um dado que chega) continua com ela marcada; o
        campo vazio e outra tela tiram a marca, e a mesma palavra, escrita outra vez, marca de novo."""
        marcas = """() => { const h = window.CSS && CSS.highlights && CSS.highlights.get('busca-rapida');
            return h ? [...h].filter(r => r.startContainer.isConnected && r.toString()).map(r => r.toString().toLowerCase()) : []; }"""
        def espera(tem):
            self.pg.wait_for_function(f"() => (({marcas})().length > 0) === {'true' if tem else 'false'}")
        self.abrir()
        self.aba("dados")
        self.pg.fill("#busca-config", "backup")
        espera(True)
        for _ in range(3):
            self.pg.evaluate("window.CORRERIA_TESTE.render()")
            espera(True)
        self.assertEqual(set(self.pg.evaluate(marcas)), {"backup"})
        self.pg.fill("#busca-config", "")
        espera(False)
        self.pg.evaluate("window.CORRERIA_TESTE.render()")
        self.pg.wait_for_timeout(250)
        self.assertEqual(self.pg.evaluate(marcas), [], "o campo vazio não marca nada")
        self.pg.fill("#busca-config", "backup")
        espera(True)
        self.pg.evaluate("() => { const { S, render } = window.CORRERIA_TESTE; S.tela = 'mais'; render(); }")
        espera(False)

    def test_as_ias_conectadas(self):
        """1.158.0: a IA de quem saiu do Home Assistant diz que não entra mais; no celular, o Desconectar fica na linha de baixo,
        com o nome e o último uso inteiros (cortavam em «usou …»); o campo depois do quadro do túnel, separado dele."""
        def casa(e):
            e["mcp"].update(ligado=True, url="https://casa-exemplo.duckdns.org/mcp", conexoes=[{"id": "1", "nome": "Claude", "pessoa": "Ana", "usado": AGORA}, {"id": "2", "nome": "ChatGPT", "pessoa": "Beto", "usado": AGORA, "saiu": True}])
            e["webhook"]["tunel"] = {"ligado": True, "porta": 8444, "aberto": True, "em": None, "ip": "192.168.1.20"}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", casa, pg))
        self.aba("mcp")
        self.ve("#mcp .conexao", "Claude", "Ana · usou hoje às")
        self.assertEqual(self.pg.locator("#mcp .conexao-t .saiu").all_inner_texts(), ["Beto não está mais no Home Assistant, e esta IA não entra mais."])
        medidas = """() => [...document.querySelectorAll('#mcp .conexao')].map(c => { const t = c.querySelector('.conexao-t span'), a = c.querySelector('.conexao-t').getBoundingClientRect(),
          b = c.querySelector('.btn').getBoundingClientRect(); return [t.scrollWidth <= t.clientWidth, b.top >= a.bottom, Math.abs(b.width - c.clientWidth) < 2]; })"""
        self.assertEqual(self.pg.evaluate(medidas), [[True, True, True]] * 2, "o texto inteiro e o Desconectar embaixo, na largura toda")
        vao = self.pg.evaluate("() => document.querySelector('#f-mcp').closest('.campo').getBoundingClientRect().top - document.querySelector('#f-tunel').closest('.sub-op').getBoundingClientRect().bottom")
        self.assertGreaterEqual(vao, 16, "o Endereço do conector separado do quadro do túnel")
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.wait_for_timeout(200)
        self.assertEqual([m[1] for m in self.pg.evaluate(medidas)], [False, False], "no computador, ao lado")

    def test_restaurar_e_importar_dizem_o_que_acontece(self):
        """1.158.0: a pergunta com as palavras da família, e que as IAs conectadas ficam (a desconectada não volta)."""
        z = {"nome": "correria-2026-11-22-100000.zip", "em": "2026-11-22T10:00:00", "tamanho": 2048, "motivo": ""}
        for ficam, fim in ((True, ", menos as IAs conectadas"), (False, "")):
            self.abrir(antes=lambda pg: self.responder("**/api/dados", {"backups": [z], "versoes": [z], "ias_ficam": ficam}, pg))
            self.aba("dados")
            for v, pergunta in (("backups", "Restaurar este backup?"), ("versoes", "Restaurar esta versão?")):
                self.pg.click(f"[data-a='janela'][data-v='{v}']")
                self.pg.click("#janela [data-a='dados-pedir']")
                self.assertEqual(self.pg.inner_text("#janela .dados-conf p"), f"{pergunta} Troca tudo o que há agora{fim}.")
                self.pg.click("#janela [data-a='janela-fechar']")
                self.pg.wait_for_function("!document.getElementById('janela') && !(history.state || {}).painel")  # o Voltar também já chegou
            self.pg.set_input_files("#dados-arquivo", {"name": "meu.zip", "mimeType": "application/zip", "buffer": b"PK-inventado"})
            self.pg.wait_for_selector("#importar .dados-conf")
            self.assertEqual(self.pg.inner_text("#importar .dados-conf p"), f"Trocar tudo pelo arquivo meu.zip{fim}?")
        self.assertEqual(self.pg.inner_text("#exportar .lead"), "Leva as configurações, as conversas e as suas chaves (WhatsApp, Gemini, Claude e YouTube): guarde como uma senha. O Gemini Notebook e a Conta do Google, você liga de novo.")

    def test_o_limpar_no_fim_das_mensagens(self):
        """1.158.0: no cabeçalho, o Limpar deixava o título em duas linhas no celular; agora vem depois da última mensagem."""
        def casa(e):
            e["config"].update(whatsapp=True)
            e["registro"] = [{"tipo": "recebida", "quem": "Ana", "em": AGORA, "texto": f"Mensagem {n}"} for n in range(3)]
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", casa, pg))
        self.aba("whatsapp")
        self.assertEqual(self.pg.locator("#mensagens .rot .btn").count(), 0)
        ordem = self.pg.evaluate("() => { const b = document.querySelector('#mensagens [data-a=limpar]').getBoundingClientRect(); return [...document.querySelectorAll('#mensagens .msg')].every(m => m.getBoundingClientRect().bottom <= b.top); }")
        self.assertTrue(ordem)

    def test_whatsapp_webhook_e_pessoas_em_cada_estado(self):
        """O WhatsApp ligado, de outra casa: a fala que não serve sem dizer o porquê, o certificado de outro endereço, a conexão
        de fora que não abriu, a última mensagem da Meta, quem saiu do Home Assistant e um registro de um tipo novo."""
        def casa(e):
            e["config"].update(whatsapp=True, numero_id="109876543210", token="••••1234", segredo="••••abcd", endereco="https://casa-exemplo.duckdns.org:8443", webhook="https://casa-exemplo.duckdns.org:8443/webhook")
            e["pronto"], e["conta"], e["fala"] = True, {"numero": "+55 11 90000-0000"}, {"pronta": False}
            w = e.setdefault("webhook", {})
            w.update(https=True, cert_confere=False, cert_nome="outro.exemplo", porta=8443, ultimo=AGORA, fora={"em": AGORA, "ok": False, "erro": "Recusou a conexão"})
            e["pessoas"] = [{"id": "person.ana", "nome": "", "numero": "5511900000000", "fora": True}, {"id": "person.beto", "nome": "Beto", "numero": ""}]
            e["registro"] = [{"tipo": "outro", "quem": "Ana", "em": AGORA, "texto": "Um tipo novo"}, {"tipo": "mcp", "quem": "Beto", "em": "2026-11-20T10:00:00-03:00", "texto": "Mudou", "app": "GerencIA"}]
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", casa, pg))
        self.aba("whatsapp")
        self.ve("#whatsapp", "+55 11 90000-0000", "Falta a fala para texto no Home Assistant.")
        self.ve("#webhook", "O certificado é de outro.exemplo", "mas não abriu", "Recusou a conexão", "Última mensagem da Meta")
        self.ve("#pessoas", "Não está mais no Home Assistant")
        self.assertEqual(self.texto("#pessoas .pessoa .av"), "?", "sem nome, o ponto de interrogação")
        self.ve("#mensagens", "Um tipo novo", "Mudou")

        def verificado(e):
            casa(e)
            e["webhook"].update(ultimo=None, verificado_em=AGORA, cert_confere=True, cert_nome="", certificado="fullchain.pem", fora={"em": AGORA, "ok": True})
            e["config"]["endereco"] = "endereço sem https"
            e["pessoas"] = []
            e.pop("registro", None)
        self.com_estado(verificado)
        self.aba("whatsapp")
        self.ve("#webhook", "A Meta confirmou o endereço", "Certificado fullchain.pem", "Chegou uma conexão de fora")
        self.ve("#pessoas", "Nenhuma pessoa da casa no Home Assistant.")
        self.ve("#mensagens", "Nenhuma mensagem.")

    def test_conector_pelo_tunel_e_pela_porta(self):
        """O conector ligado em cada caminho: o túnel com a porta fechada, sem nada que chegou e com uma conexão; sem o túnel,
        uma porta no endereço (as IAs só conectam na 443) e um endereço que não é um endereço."""
        base = {"ligado": True, "endereco": "https://correria.exemplo.com.br", "url": "https://correria.exemplo.com.br/mcp",
                "pedidos": [{"id": "p1", "nome": "IA Um", "codigo": "1234", "host": "ia-um.exemplo"}, {"id": "p2", "nome": "IA Dois", "codigo": "5678", "host": "ia-dois.exemplo"}],
                "conexoes": [{"id": "c1", "nome": "", "pessoa": "Ana", "usado": AGORA}]}

        def tunel(**t):
            def mudar(e):
                e["mcp"] = dict(base)
                e.setdefault("webhook", {}).update(porta=8443, https=True, tunel={"ligado": True, **t})
                e["registro_mcp"] = [{"tipo": "mcp", "quem": "IA Um", "em": AGORA, "texto": "Lançou", "app": "GerencIA"}]
            return mudar
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", tunel(aberto=False, porta=8444), pg))
        self.ve(".aviso-topo", "2 pedidos para conectar")
        self.aba("mcp")
        self.ve("#mcp", "A porta 8444 não abriu", "IA Um quer se conectar", "IA Dois quer se conectar", "usou")
        self.assertIn("service: http://127.0.0.1:8444", self.pg.input_value("#f-tunel"), "o IP do Home Assistant no endereço")
        self.com_estado(tunel(aberto=True))
        self.aba("mcp")
        self.ve("#mcp", "Nada chegou pelo túnel")
        self.assertIn(":8444", self.pg.input_value("#f-tunel"), "sem a porta, a 8444")
        self.com_estado(tunel(aberto=True, em=AGORA))
        self.aba("mcp")
        self.ve("#mcp", "Chegou uma conexão pelo túnel")

        def porta(e):
            e["mcp"] = {**base, "endereco": "https://correria.exemplo.com.br:8443", "pedidos": [], "conexoes": []}
            e.setdefault("webhook", {}).update(porta=8443, https=True, tunel={"ligado": False})
        self.com_estado(porta)
        self.aba("mcp")
        self.ve("#mcp", "As IAs só conectam na porta 443")

        def torto(e):
            e["mcp"] = {"ligado": True, "endereco": "não é um endereço"}
            e.setdefault("webhook", {}).update(porta=8443, https=False, tunel={"ligado": True})
            e.pop("registro_mcp", None)
        self.com_estado(torto)
        self.aba("mcp")
        self.assertIn("correria.seu-dominio.com.br", self.pg.input_value("#f-tunel"), "o endereço torto não entra no túnel")
        self.assertIn("Nenhuma mudança.", self.pg.text_content("#mudancas"))

    def test_apps_ia_e_falar_em_cada_estado(self):
        """Os apps que recebem só fotos, só PDF, que só respondem e o que deu erro; a IA sem nenhuma no Home Assistant, a
        escolhida que saiu e a que respondeu; o Falar com o motor escolhido que sumiu e os áudios do WhatsApp que não servem."""
        def mudar(e):
            e["apps"] = [
                {"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "gravam": True, "anexos": ["image/jpeg"]},
                {"app": "inventario", "nome": "InventarIA", "assunto": "inventário", "ferramentas": True, "guarda": ["application/pdf"]},
                {"app": "memoria", "nome": "MemorIA", "assunto": "anotações", "conversa": True},
                {"app": "odisseia", "nome": "OdisseIA", "assunto": "filmes", "anexos": ["image/png"]},
                {"app": "economia", "nome": "EconomIA", "assunto": "compras", "erro": "Não respondeu"},
            ]
            e["apps_desligados"] = [{"app": "resolvia", "nome": "ResolvIA", "assunto": "tarefas"}]
            e["ias"] = {"lista": [], "escolhida": "", "pesquisa": ""}
            e["ia"] = {"ok": None}
            e["config"]["whatsapp"] = True
            e["fala_tela"] = {"pronta": True, "escolha_sumiu": True, "automatico": "Whisper", "opcoes": [{"id": "stt.whisper", "nome": "Whisper"}]}
            e["fala"] = {"pronta": False}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", mudar, pg))
        self.aba("apps")
        apps = self.ve("#apps", "A Conversa consulta, muda e manda fotos.", "A Conversa consulta e manda PDF.", "A Conversa só faz perguntas.", "A Conversa só manda fotos.", "Não respondeu", "Desligados (1)")
        self.assertIn("Ligue no app", apps)
        # 1.158.0: o assunto começa com maiúscula, e cada app tem o ícone dele (o do Sobre), também o desligado
        self.assertEqual(self.pg.locator("#apps .app-t > small:not(.le)").all_inner_texts(), ["Finanças", "Inventário", "Anotações", "Filmes", "Compras", "Tarefas"])
        icones = self.pg.evaluate("[...document.querySelectorAll('#apps .app-l .rot-ic svg')].map(s => s.innerHTML)")
        self.assertEqual((len(icones), len(set(icones))), (6, 6))
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = 'sobre'; T.render(); }")
        self.pg.wait_for_selector(".sb-apps")
        self.assertEqual([i for i in icones if i not in self.pg.evaluate("[...document.querySelectorAll('.sb-apps .rot-ic svg')].map(s => s.innerHTML)")], [], "o mesmo ícone do Sobre")
        self.recarregar()
        self.aba("apps")
        self.ve("#ia", "Nenhuma IA", "Cole a chave do Gemini ou do Claude mais abaixo")
        self.ve("#falar", "Transcreve com a fala para texto do Home Assistant", "O escolhido não foi encontrado", "Áudios do WhatsApp")
        self.assertEqual(self.pg.inner_text("#f-fala option[value='']"), "Automático: Whisper")

        def saiu(e):
            e["apps"] = []
            e["apps_desligados"] = [{"app": "resolvia", "nome": "ResolvIA", "assunto": "tarefas"}]
            e["ias"] = {"lista": [{"id": "ai_task.uma", "nome": "Uma IA"}], "escolhida": "ai_task.sumiu"}
            e["ia"] = {"ok": None}
            e.pop("fala_tela", None)
        self.com_estado(saiu)
        self.aba("apps")
        self.ve("#apps", "Nenhum app ligado", "Desligados (1)")
        self.ve("#ia", "A IA escolhida não está mais no Home Assistant", "Escolha outra abaixo.")
        self.ve("#falar", "Sem fala para texto", "Como configurar")
        # 1.160.0: o Home Assistant não respondeu: os passos de instalar não ajudam
        self.com_estado(lambda e: (saiu(e), e.update(fala_tela={"pronta": False, "sem_motor": False, "fora": True, "opcoes": [], "motivo": "Não consegui falar com o Home Assistant. Toque em Verificar de novo."}))[0])
        self.aba("apps")
        self.ve("#falar", "Sem fala para texto", "Não consegui falar com o Home Assistant. Toque em Verificar de novo.")
        self.assertEqual(self.pg.locator("#falar .como, #falar .passos").count(), 0)

        def respondeu(e):
            e["ias"] = {"lista": [{"id": "ai_task.uma", "nome": "Uma IA"}]}
            e["ia"] = {"ok": True, "em": AGORA}
        self.com_estado(respondeu)
        self.aba("apps")
        self.ve("#ia", "Usando Uma IA, que respondeu hoje às")

        def sem_nada(e):
            e["apps"], e["ias"] = [], {}
            e.pop("ia", None)
        self.com_estado(sem_nada)
        self.aba("apps")
        self.assertEqual(self.pg.locator("#ia").count(), 0, "sem app com ferramentas e sem IA, sem o cartão")

    def test_numero_de_rondas_atrasadas_no_menu(self):
        """1.137.1 (o dono, com o print do menu: "deixa igual ao agora do resolvia que mostra a quantidade, dai voce mostra a
        quantidade de rondas atrasadas"): no computador, o número fica no fim da linha Roteiros (antes Minhas rondas), no lugar do ponto."""
        def antes(pg):
            self.trocar("**/api/estado", lambda e: e.update(rondas={**(e.get("rondas") or {}), "ligado": True, "atrasados": ["Sala", "Quarto"],
                                                                    "atrasados_de": [{"ronda": "casa", "onde": "Sala"}, {"ronda": "casa", "onde": "Quarto"}]}), pg)
        self.publicar_app()
        self.abrir(largura=1280, altura=900, antes=antes)
        lk = '.side-link[data-a="rondas-lado"]'
        self.pg.wait_for_selector(lk + " .n-atras")
        self.assertEqual(self.pg.inner_text(lk + " .n-atras"), "2")
        self.assertEqual(self.pg.get_attribute(lk, "aria-label"), "Roteiros: 2 rondas atrasadas")
        fim = self.pg.eval_on_selector(lk, """b => { const a = b.getBoundingClientRect(), n = b.querySelector('.n-atras').getBoundingClientRect();
            return [Math.round(a.right - n.right), Math.round(n.top + n.height / 2 - (a.top + a.height / 2))]; }""")
        self.assertLess(fim[0], 20, "no fim da linha")
        self.assertLessEqual(abs(fim[1]), 1, "no meio da altura")
        self.assertEqual(self.pg.locator(lk + " .n-atras").count(), 1, "um número só, sem o ponto de antes")
        self.pg.locator("#lado").screenshot(path=os.path.join(os.environ.get("CORRERIA_PRINTS", "/tmp"), "correria-rondas-atrasadas-menu.png"))

    def test_uso_da_ia_organizado(self):
        """1.137.1 (o dono, com o print do Uso da IA: "organizar isso aqui, olha a zona"): cada parte com o título dela, na
        ordem: os números, as barras, Custo do mês do Claude API e do Gemini API (os três quadros e a lista do mês em linhas),
        as notas dos sites (1.152.0: numa dobra) e, no fim, os Últimos pedidos. 1.152.0: sem o Em 7 dias (o dono: "agora que
        tem o agrupar que mostra token e número de pedidos, isso aqui me pareceu desnecessário")."""
        dias = [{"dia": f"2026-12-{d:02d}", "chamadas": c} for d, c in zip(range(9, 16), (9, 3, 2, 7, 5, 9, 8))]

        def uso(e):
            e["ias"] = {"lista": [{"id": "ai_task.gemini", "nome": "Google Gemini"}], "escolhida": "ai_task.gemini", "pesquisa": ""}
            e["ia"] = {"ok": None}
            e["uso_ia"] = {"hoje": {"chamadas": 8, "tokens": 176800}, "semana": {"chamadas": 49, "erros": 1, "tipos": {
                "resumo": 23, "conversa": 22, "conversa:claude": 2, "direta:resolvia:gemini": 1, "direta:memoria:gemini": 1}},
                "mes": {"chamadas": 162, "erros": 1}, "dias": dias,
                "ultimas": [{"tipo": "conversa:claude", "resultado": "ok", "ia": "Claude Opus 5.5", "segundos": 4.2, "tokens": 13600, "quando": "2026-12-15T17:44:00-03:00"}]}
            e["custo_ia"] = {"hoje": 0.09, "semana": 0.09, "mes": 0.09, "precos_de": "2026-11", "tipos": [
                {"tipo": "conversa:claude", "usd": 0.08, "chamadas": 2, "entrada": 25000, "saida": 2300, "cache_lida": 0, "cache_gravada": 0, "buscas": 0},
                {"tipo": "direta:memoria:gemini", "usd": 0.004, "chamadas": 1, "entrada": 1700, "saida": 200, "cache_lida": 0, "cache_gravada": 0, "buscas": 0},
                {"tipo": "direta:resolvia:gemini", "usd": 0.004, "entrada": 1800, "saida": 200, "cache_lida": 0, "cache_gravada": 0, "buscas": 0}]}
            e["uso_pedido"] = {"perguntas": 12, "rodadas": 1.5, "letras": 18400, "tokens": 4600, "ferramentas": 31, "todas": 214}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", uso, pg))
        self.aba("apps")
        self.pg.wait_for_selector("#uso .uso-custo")
        # 1.156.0: as partes dentro das duas colunas (o histórico, depois os Últimos pedidos)
        ordem = self.pg.eval_on_selector("#uso", """s => [...s.children].flatMap(x => x.matches('.uso-cols') ? [...x.querySelector('.uso-hist').children, ...x.querySelector('.uso-cons').children] : [x]).map(x => x.matches('.como') ? 'titulo:' + x.textContent.trim()
            : x.className.split(' ')[0] || x.tagName.toLowerCase()).filter(c => !['card-cab', 'cab', 'lead'].includes(c))""")
        self.assertEqual([c for c in ordem if c.startswith("titulo:")], ["titulo:Custo do mês do Claude API e do Gemini API"])
        self.assertEqual(self.pg.locator("#uso .uso-tipos").count(), 0, "sem o Em 7 dias")
        self.assertTrue(self.pg.eval_on_selector("#uso", "s => s.querySelector('.uso-hist').lastElementChild.matches('.uso-onde') && s.querySelector('.uso-cons').firstElementChild.matches('.uso-ult')"),
                        "o Onde ver logo antes dos Últimos pedidos")
        self.assertEqual(ordem[-1], "uso-ult", "os Últimos pedidos no fim")
        self.assertEqual(self.pg.locator("#uso .uso-ts").count(), 2, "os quadros de cima e os do custo")
        self.assertEqual(self.pg.locator("#uso .uso-ts").nth(1).inner_text().split(), ["Hoje", "US$", "0,09", "7", "dias", "US$", "0,09", "Este", "mês", "US$", "0,09"])  # 1.153.0: sem maiúsculas
        linhas = self.pg.locator("#uso .uso-custo li")
        self.assertEqual(linhas.count(), 3)
        # 1.151.0 (o dono: "tem que ter sempre, tem que aparecer APP: Conversa"; "é o total de tokens agrupados isso?"): o
        # nome do app também no que é do CorrerIA, e quantos pedidos a linha do mês soma
        self.assertEqual(linhas.nth(0).locator("b").inner_text(), "CorrerIA: Conversa por chat (Claude API)")
        self.assertEqual(linhas.nth(0).locator(".t").inner_text(), "27,3 mil tokens · 2 pedidos")
        self.assertEqual(linhas.nth(1).locator(".t").inner_text(), "1,9 mil tokens · 1 pedido")
        self.assertEqual(linhas.nth(2).locator(".t").inner_text(), "2 mil tokens", "sem a quantidade, sem o pedido")
        # 1.151.0 (o dono: "criar agrupamentos, por Agente (Claude, Gemini), por Tipo e App e por Modelo Aplicado (Conversa,
        # Perguntas, Resumo)"): o Agrupar por soma as linhas do mês, e o aparelho guarda a escolha
        self.assertEqual(self.pg.locator("#uso .uso-por button").all_inner_texts(), ["App e tipo", "App", "IA", "Tipo"])
        self.assertEqual(self.pg.locator("#uso .uso-por button.on").inner_text(), "App e tipo", "começa como antes")
        nomes = lambda: self.pg.locator("#uso .uso-custo li b").all_inner_texts()
        self.pg.click("#uso .uso-por button[data-v=ia]")
        self.pg.wait_for_selector("#uso .uso-por button[data-v=ia].on")
        self.assertEqual(nomes(), ["Claude API", "Gemini API"])
        self.assertEqual(self.pg.locator("#uso .uso-custo li .t").nth(1).inner_text(), "3,9 mil tokens · 1 pedido", "as duas linhas do Gemini somadas")
        self.pg.click("#uso .uso-por button[data-v=tipo]")
        self.pg.wait_for_selector("#uso .uso-por button[data-v=tipo].on")
        self.assertEqual((nomes()[0], sorted(nomes()[1:])), ("Conversa por chat", ["Pedidos antigos sem descrição (MemorIA)", "Pedidos antigos sem descrição (ResolvIA)"]))
        self.pg.click("#uso .uso-por button[data-v=app]")
        self.pg.wait_for_selector("#uso .uso-por button[data-v=app].on")
        self.assertEqual(nomes(), ["CorrerIA", "MemorIA", "ResolvIA"])
        self.assertEqual(self.pg.evaluate("localStorage.getItem('correria-uso-por')"), "app")
        self.pg.click("#uso .uso-por button[data-v=linha]")
        self.pg.wait_for_selector("#uso .uso-por button[data-v=linha].on")
        self.assertEqual(linhas.count(), 3)
        # o dono: "deixa dentro de um card chamado Agrupar por, que já tem nos padrões": fecha e abre, e fechado diz o escolhido
        self.assertEqual(self.pg.locator("#uso .alto-card .agrupar-l").inner_text().strip(), "Agrupar por")
        self.pg.click("#uso .agrupar-l")
        self.pg.wait_for_selector("#uso .agrupar.fechado")
        self.assertEqual(self.pg.locator("#uso .agrupar-val").inner_text(), "· App e tipo")
        self.assertFalse(self.pg.locator("#uso .uso-por").is_visible())
        self.assertEqual(self.pg.evaluate("localStorage.getItem('correria-uso-por-fechado')"), "1", "o aparelho lembra")
        self.pg.click("#uso .agrupar-l")
        self.pg.wait_for_selector("#uso .agrupar:not(.fechado) .uso-por")
        self.assertEqual(linhas.nth(1).locator(".v").inner_text(), "menos de US$\u00a00,01")  # 1.158.0: o US$ não se separa do número
        self.assertNotIn("A lista é deste mês", self.pg.inner_text("#uso"), "1.151.0 (o dono: \"pode tirar fora esse comentário\")")
        # 1.152.0 (o dono: "coloca isso dentro de uma sessão de informação retrátil para não aparecer sempre sem necessidade")
        self.ve("#uso", "Cada pergunta gasta, em média", "Onde ver o consumo e o saldo")
        self.assertFalse(self.pg.locator("#uso .uso-onde").evaluate("d => d.open"), "fechada de início")
        self.assertFalse(self.pg.locator("#uso .uso-onde .uso-nota").first.is_visible())
        self.pg.click("#uso .uso-onde summary")
        self.ve("#uso .uso-onde", "Gemini: veja o consumo e o limite no Google AI Studio")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
        pasta = os.environ.get("CORRERIA_PRINTS", "/tmp")
        self.pg.locator("#uso").screenshot(path=os.path.join(pasta, "correria-uso-organizado-390.png"))
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('#uso .uso-custo')")
        self.pg.wait_for_timeout(400)  # a troca de tamanho desenha a tela de novo mais de uma vez
        self.pg.locator("#uso").screenshot(path=os.path.join(pasta, "correria-uso-organizado-1280.png"))

    def custo_rico(self, e, dias=None):
        """O custo do mês com vários apps e tipos (números inventados)."""
        z = {"cache_lida": 0, "cache_gravada": 0, "buscas": 0}
        e["custo_ia"] = {"hoje": 0.31, "semana": 1.9, "mes": 4.42, "precos_de": "2026-11", "dias": dias or [], "tipos": [
            dict(z, tipo="conversa:claude", usd=1.07, chamadas=40, entrada=500000, saida=89000, ia="claude"),
            dict(z, tipo="direta:economia:claude:sugestões", usd=1.5, chamadas=60, entrada=400000, saida=20000, ia="claude"),
            dict(z, tipo="direta:economia:gemini", usd=0.72, chamadas=30, entrada=180000, saida=4000, ia="gemini"),
            dict(z, tipo="direta:gerencia:gemini:ler holerite", usd=0.4, chamadas=12, entrada=150000, saida=6000, ia="gemini"),
            dict(z, tipo="direta:gerencia:gemini:conversa por chat", usd=0.48, chamadas=20, entrada=90000, saida=5000, ia="gemini"),
            dict(z, tipo="busca:inventario", usd=0.25, chamadas=3, entrada=40000, saida=1000, buscas=3),
            dict(z, tipo="sentido:economia", usd=0.001, chamadas=14, entrada=1700, saida=0, ia="gemini")]}

    def test_pedido_de_cada_app_e_agrupar_sem_pular(self):
        """1.152.0 (o dono: "conversa é conversar, e pergunta à IA não é conversar também?"): o pedido de cada app com o nome do
        que ele pediu, e a conversa do GerencIA junto da Conversa no Tipo. E (o dono: "quando clico no agrupar por ele fica
        mudando o scroll da tela e sobe pra cima"): trocar o agrupamento e fechar o Agrupar por não mexem na rolagem."""
        def uso(e):
            e["ias"] = {"lista": [{"id": "ai_task.gemini", "nome": "Google Gemini"}], "escolhida": "ai_task.gemini", "pesquisa": ""}
            e["ia"] = {"ok": None}
            dias = [{"dia": f"2026-12-{d:02d}", "chamadas": c} for d, c in zip(range(9, 16), (9, 3, 2, 7, 5, 9, 8))]
            e["uso_ia"] = {"hoje": {"chamadas": 8, "tokens": 176800}, "semana": {"chamadas": 49, "erros": 0, "tipos": {"conversa": 49}},
                           "mes": {"chamadas": 162, "erros": 0}, "dias": dias, "ultimas": []}
            self.custo_rico(e)
        for largura, altura in ((1280, 800), (390, 844)):
            with self.subTest(largura=largura):
                self.abrir(antes=lambda pg: self.trocar("**/api/estado", uso, pg))
                self.aba("apps")
                self.pg.wait_for_selector("#uso .uso-custo")
                if largura != 390:
                    self.pg.set_viewport_size({"width": largura, "height": altura})
                    self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('#uso .uso-custo')")
                    self.pg.wait_for_timeout(400)
                nomes = lambda: self.pg.locator("#uso .uso-custo li b").all_inner_texts()
                self.assertEqual(nomes()[:4], ["EconomIA: Sugestões (Claude)", "CorrerIA: Conversa por chat (Claude API)", "EconomIA: pedidos antigos sem descrição (Gemini)",
                                               "GerencIA: Conversa por chat (Gemini)"])
                # 1.152.1 (o dono: "acha parecidos o quê? não entendi"; "precisa ser claro o que é, estamos falando de custos")
                self.assertIn("EconomIA: reconhecer o mesmo produto nas lojas e ofertas", nomes())
                self.assertFalse([n for n in nomes() if "achar parecidos" in n or "pedidos do app" in n])
                self.assertIn("GerencIA: Ler holerite (Gemini)", nomes())
                self.pg.locator("#uso .uso-agrupar").evaluate("el => el.scrollIntoView({ block: 'center' })")
                self.pg.wait_for_timeout(200)
                topo = lambda: self.pg.locator("#uso .uso-agrupar").evaluate("el => Math.round(el.getBoundingClientRect().top)")
                antes = topo()
                self.assertGreater(self.pg.evaluate("scrollY"), 100, "a tela rolou até o Agrupar por")
                for v in ("tipo", "ia", "app", "linha"):
                    self.pg.click(f"#uso .uso-por button[data-v={v}]")
                    self.pg.wait_for_selector(f"#uso .uso-por button[data-v={v}].on")
                    self.assertLessEqual(abs(topo() - antes), 2, f"{largura}: o Agrupar por ficou no lugar ({v})")
                    if v == "tipo":
                        self.assertEqual(nomes()[:2], ["Conversa por chat", "Sugestões"], "a conversa do GerencIA junto da do CorrerIA")
                        self.assertIn("Pedidos antigos sem descrição (EconomIA)", nomes(), "1.152.3: o pedido sem nome (os de antes), com o app")
                self.pg.click("#uso .agrupar-l")
                self.pg.wait_for_selector("#uso .agrupar.fechado")
                self.assertLessEqual(abs(topo() - antes), 2, f"{largura}: fechar não mexe na rolagem")
                self.pg.click("#uso .agrupar-l")
                self.pg.wait_for_selector("#uso .agrupar:not(.fechado)")
                self.assertLessEqual(abs(topo() - antes), 2, f"{largura}: abrir não mexe na rolagem")
                self.pg.close()

    def test_uso_da_ia_em_cada_estado(self):
        """O Uso da IA com chamadas sem cota e com erro, os tipos dos últimos 7 dias e o provedor de cada IA em uso."""
        dias = [{"dia": f"2026-11-{d:02d}", "chamadas": d % 3, "erros": 1 if d == 26 else 0, "cota": 2 if d == 27 else 0} for d in range(25, 31)]
        dias.append({"dia": "2026-12-01", "chamadas": 5, "erros": 0, "cota": 0})

        def uso(e):
            e["ias"] = {"lista": [{"id": "ai_task.openai", "nome": "ChatGPT"}, {"id": "ai_task.gemini", "nome": "Google Gemini"}], "escolhida": "", "pesquisa": ""}
            e["ia"] = {"ok": None}
            e["uso_ia"] = {"hoje": {"chamadas": 5, "cota": 2}, "semana": {"chamadas": 9, "erros": 1, "tipos": {"conversa": 5, "nova": 2}}, "mes": {"chamadas": 1200, "tokens": 1234567},
                           "dias": dias, "ultimas": [{"tipo": "conversa", "resultado": "cota", "ia": "Uma IA", "segundos": 1.5, "tokens": 900, "quando": "data ruim", "erro": "Sem cota"},
                                                     {"tipo": "outro", "resultado": "ok", "segundos": 2, "tokens": 1500, "quando": "2026-11-20T10:00:00-03:00"}]}
            # 1.126.0: o tamanho dos últimos pedidos à IA
            e["uso_pedido"] = {"perguntas": 12, "rodadas": 1.5, "letras": 18400, "tokens": 4600, "ferramentas": 31, "todas": 214}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", uso, pg))
        self.aba("apps")
        t = self.ve("#uso", "2 recusados pelo limite", "1 com erro", "1234,6 mil")  # 1.152.0: sem o Em 7 dias
        self.assertEqual(self.pg.text_content("#uso .uso-pedido"),
                         "Cada pergunta gasta, em média, ≈ 6,9 mil tokens.")
        self.assertIn("Sem cota", self.pg.text_content("#uso details.uso-ult"), "o porquê, nos Últimos pedidos")
        self.assertNotIn("OpenAI", t, "duas IAs de provedores diferentes, nenhuma escolhida: o painel do provedor")
        self.pg.click('[data-a="uso-dia"][data-v="2026-11-26"]')
        self.ve(".uso-cap", "1 com erro")
        self.pg.click('[data-a="uso-dia"][data-v="2026-11-27"]')
        self.ve(".uso-cap", "2 recusados pelo limite")

        def um_provedor(e):
            uso(e)
            e["ias"] = {"lista": [{"id": "ai_task.claude", "nome": "Claude"}]}
            e["uso_ia"]["ultimas"] = []
            e["uso_ia"]["hoje"] = {"chamadas": 1, "cota": 1}
            e["uso_pedido"] = {"perguntas": 1, "rodadas": 1, "letras": 3000, "tokens": 750, "ferramentas": 20, "todas": 214}
        self.com_estado(um_provedor)
        self.aba("apps")
        self.ve("#uso", "Onde ver o consumo e o saldo", "1 recusado pelo limite")
        self.assertIn("Claude: veja o consumo e o custo", self.pg.text_content("#uso .uso-onde"), "1.152.0: a nota dentro da dobra")
        self.assertEqual(self.pg.text_content("#uso .uso-pedido"),
                         "Cada pergunta gasta, em média, ≈ 750 tokens.")
        self.assertIn("Nenhum pedido.", self.pg.text_content("#uso details.uso-ult"))


AGORA_RICO = {
    "em": AGORA, "em_dia": ["ResolvIA", "MemorIA"],
    "apps": [
        {"app": "gerencia", "nome": "GerencIA", "abrir": "/app/abc_gerencia", "total": 5, "linhas": [
            {"texto": "Conta de luz", "detalhe": "R$ 120,00", "tom": "hoje", "tipo": "conta"}, {"texto": "Um tipo novo", "tipo": "desconhecido"}]},
        {"app": "zzz", "nome": "OutroIA", "total": 1, "linhas": [{"texto": "Sem tipo"}]},
    ],
    "paginas": [
        {"id": "placar", "titulo": "Placar", "placar": {"pessoas": [{"nome": "Ana", "pontos": 10}, {"nome": "Beto", "pontos": 3}], "lider": "Ana", "periodo": "Esta semana", "premio": "Sorvete"}},
        {"id": "placar2", "titulo": "Placar pequeno", "tamanho": "compacto", "placar": {"pessoas": [{"nome": "Ana", "pontos": 0}, {"nome": "Beto", "pontos": 0}], "lider": "empate", "premio": "Pizza"}},
        {"id": "placar3", "titulo": "Placar vazio", "placar": {"pessoas": [{"nome": "Ana", "pontos": 0}], "lider": "ninguém"}},
        {"id": "placar4", "titulo": "Placar sem líder", "placar": {"pessoas": [{"nome": "Ana", "pontos": 2}]}},
        {"id": "tempo", "titulo": "Tempo", "linhas": [], "tempo": {"un": "°C", "agora": {"temp": 24, "sensacao": 27, "umidade": 60, "vento": 10, "cond": "rainy", "texto": "Chuva"},
                                                                  "dias": [{"nome": "Hoje", "curto": "Hoje", "cond": "sunny", "max": 30, "min": 18, "chuva": 60, "texto": "Sol"},
                                                                           {"nome": "Amanhã", "curto": "Qua", "cond": "uma-condição-nova", "max": None, "min": 17, "texto": "?"}]}},
        {"id": "tempo2", "titulo": "Tempo sem leitura", "linhas": [], "tempo": {"un": "°C", "agora": {"temp": None, "cond": "uma-condição-nova", "texto": "Sem leitura", "vento": 3, "vento_un": "m/s"}, "dias": [{"nome": "Ontem", "curto": "Ont", "cond": "sunny"}]}},
        {"id": "energia", "titulo": "Energia agora", "energia": {"total": 3000}, "linhas": [
            {"nome": "Agora", "valor": "3 kW", "destaque": True, "n": 3000}, {"nome": "Ar", "valor": "1,50 kW", "n": 1500}, {"nome": "Geladeira", "valor": "200 W", "n": 200}]},
        {"id": "energia2", "titulo": "Energia com outros", "energia": {"total": 1000, "valor": "1,00 kW"}, "linhas": [
            {"nome": "TV", "valor": "100 W", "n": 100}, {"nome": "Outros", "valor": "50 W", "n": 50}, {"nome": "Rádio", "valor": "5 W", "n": 5}]},
        {"id": "comodos", "titulo": "Energia por cômodo", "colunas": 2, "linhas": [{"nome": "Sala", "valor": "1 kW", "n": 1000}, {"nome": "Quarto", "valor": "desligado", "n": None}]},
        {"id": "ar", "titulo": "Ar-condicionado", "estilo": "cartoes", "ic": "frio", "linhas": [
            {"nome": "Resumo", "valor": "2 ligados", "destaque": True},
            {"nome": "Sala", "valor": "23°", "tom": "on", "cartao": {"ic": "frio", "grande": "23°", "titulo": "Frio", "pequeno": "automático"}},
            {"nome": "Quarto", "valor": "um valor que é bem comprido", "cartao": {"ic": "não-existe"}}]},
        {"id": "luzes", "titulo": "Luzes", "estilo": "cartoes", "linhas": [{"nome": "Sala", "valor": "acesa"}]},
        {"id": "clima", "titulo": "Clima da casa", "linhas": [{"nome": "Sala", "valor": "24° · 60%", "partes": [{"ic": "temperatura", "texto": "24°"}, {"ic": "umidade", "texto": "60%"}, {"ic": "outro", "texto": "x"}, None]},
                                                            {"nome": "Quarto", "valor": "22°", "partes": "não é uma lista"}]},
        {"id": "aseguir", "fixo": "aseguir", "titulo": "A seguir", "linhas": []},
    ],
}


class Graficos(Base):
    def graficos(self):
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector(".ag-grade")

    def test_tempo_energia_placar_e_quadros(self):
        """Os Gráficos com tudo o que os apps e o Home Assistant mandam: os apps de hoje (o link, o detalhe, o «e mais», os em dia),
        os placares (o líder, o empate, ninguém pontuou, o compacto sem o prêmio), o tempo (a sensação, a umidade, o vento, a
        condição que o app não conhece, a leitura que faltou), a energia (com os Outros), as colunas, os cartões e as partes."""
        self.abrir(antes=lambda pg: self.responder("**/api/agora*", AGORA_RICO, pg))
        self.graficos()
        t = self.ve("#ag-apps", "Conta de luz", "R$\u00a0120,00", "e mais 3", "OutroIA")
        self.assertNotIn("Em dia", t, "1.137.0: a linha Em dia saiu")
        self.assertEqual(self.pg.locator("#ag-apps a").count(), 0, "1.160.4: sem o Abrir")
        self.ve("#ag-placar", "Ana na frente por 7 pontos", "Sorvete", "Esta semana")  # 1.137.0: o desenho da CronologIA
        t = self.ve("#ag-placar2 .pl-rank", "Ana", "Beto")
        self.assertEqual(self.pg.locator("#ag-placar2 .pl-pe").count(), 0, "o compacto não tem a linha de baixo")
        self.assertNotIn("Pizza", t, "o compacto não tem o prêmio")
        self.ve("#ag-placar3", "Ninguém pontuou")
        self.assertEqual(self.pg.locator("#ag-placar4 .pl-pe").count(), 0, "sem líder, sem a linha")
        self.ve("#ag-tempo", "Sensação de 27°", "Umidade 60%", "Vento 10 km/h", "30°", "60%")
        self.ve("#ag-tempo2", "–", "Vento 3 m/s")
        self.ve("#ag-energia", "Ar", "Geladeira", "Outros", "3", "kW")
        self.ve("#ag-energia2", "Outros", "1,00")
        self.assertEqual(self.pg.locator("#ag-energia2 .en-leg li.outros").count(), 1, "os Outros de lá e o que faltou viram um só")
        self.assertIn("cols", self.pg.get_attribute("#ag-comodos dl", "class"))
        self.ve("#ag-ar", "2 ligados", "23°", "Frio", "automático", "um valor que é bem comprido")
        self.ve("#ag-luzes", "acesa")
        self.assertEqual(self.pg.locator("#ag-clima .qd-p").count(), 2, "só as partes que o app conhece")
        self.ve("#ag-clima", "22°")
        self.assertEqual(self.pg.locator("#ag-aseguir").count(), 0, "os fixos da CronologIA só na Tela cheia")
        self.assertEqual(self.valores_soltos(), [])
        self.ve("#app", "Atualizado às")

    def test_1_158_contraste_do_verde_e_do_azul(self):
        """1.158.0: a chance de chuva, o Ligado dos apps e as cotas das chaves se leem nos dois temas (no claro, o azul e o verde
        ficavam apagados)."""
        def mudar(e):
            e["apps"] = [{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "gravam": True}]
            e["central"] = {"gemini": {"chave": "••••abcd"}, "apps": True, "limites": {"gerar": 100, "buscar": 10}, "opcoes": {"gerar": [100], "buscar": [10]},
                            "usado": [{"nome": "EconomIA", "servico": "gerar", "hoje": 5, "quando": AGORA}, {"nome": "EconomIA", "servico": "buscar", "hoje": 8, "quando": AGORA}]}
        self.abrir(antes=lambda pg: (self.trocar("**/api/estado", mudar, pg), self.responder("**/api/agora*", AGORA_RICO, pg)))
        self.graficos()
        self.pg.wait_for_selector("#ag-tempo .tp-ch svg")
        self.contraste("#ag-tempo .tp-ch", "#ag-tempo .tp-hoje .ch")
        self.recarregar()
        self.aba("apps")
        self.pg.wait_for_selector("#central .yt-cota-k")
        self.contraste("#apps .app-st.on", "#central .yt-cota-k", "#central .yt-cota-r")

    def test_1_158_o_valor_numa_linha_so(self):
        """1.158.0: o R$ e o US$ não se separam do número: nos cartões da casa (o que vem pronto dos apps), no Relatório, na
        Conversa, na Prévia e no Uso da IA («previsão: US$» ficava numa linha e «5,96» na outra)."""
        casa = {"graficos": [{"id": "orcamento_realizado", "titulo": "Orçamento × realizado", "sinal": "ruim", "frase": "Passou R$ 350 do combinado.", "linhas": [
            {"titulo": "Mercado", "realizado": 1300, "orcamento": 950, "texto_realizado": "R$ 1.300", "texto_orcamento": "R$ 950", "acima": True}]}]}
        S._gravar_tela("_", [{"papel": "eu", "texto": "Quanto gastei?", "em": S.agora_iso()}, {"papel": "ia", "texto": "Você gastou *R$ 10,00* e −R$ 5,00.", "em": S.agora_iso()}])
        self.addCleanup(S._gravar_tela, "_", [])
        self.publicar_app()
        self.abrir(antes=lambda pg: (self.trocar("**/api/estado", lambda e: Configuracoes.custo_rico(self, e, []), pg), self.responder("**/api/agora*", AGORA_RICO, pg),
                                     self.responder("**/api/casa/graficos*", casa, pg)))
        self.assertIn("R$\u00a010,00", self.ve(".ch-msg.ia .ch-bolha", "Você gastou"))
        self.assertEqual(self.valores_soltos(), [], "a Conversa")
        self.graficos()
        self.pg.wait_for_selector("#cg-orcamento_realizado")
        self.assertIn("R$\u00a01.300 de R$\u00a0950", self.pg.inner_text("#cg-orcamento_realizado"))
        self.assertEqual(self.valores_soltos(), [], "os Gráficos")
        linhas = self.pg.evaluate("""() => { const ruins = []; for (const s of document.querySelectorAll('#cg-uso-ia .s')) { const n = s.firstChild, i = n.data.indexOf('US$'); if (i < 0) continue;
            const r = document.createRange(); r.setStart(n, i); r.setEnd(n, n.data.length); if (new Set([...r.getClientRects()].map(q => Math.round(q.top))).size > 1) ruins.push(n.data); } return ruins; }""")
        self.assertEqual(linhas, [], "a 390, a previsão e os 7 dias com o valor inteiro numa linha")
        self.recarregar()
        self.aba("apps")
        self.pg.wait_for_selector("#uso .uso-t")
        self.assertEqual(self.valores_soltos(), [], "o Uso da IA")

    def graficos_vazio(self):
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector(".ag-vazio")

    def test_sem_nada_sem_apps_e_quando_falha(self):
        """Sem nada para mostrar (com e sem os Quadros, com e sem apps), e o pedido que falha: o porquê, com o Tentar de novo."""
        vazio = {"em": AGORA, "apps": [], "em_dia": [], "paginas": []}
        self.publicar_app()
        self.abrir(antes=lambda pg: self.responder("**/api/agora*", vazio, pg))
        self.graficos_vazio()
        self.ve(".ag-vazio", "Escolha os quadros em Mais › Quadros.")
        self.pg.click('.ag-vazio [data-a="ir-quadro"]')
        self.pg.wait_for_selector("#quadro-listas")
        self.assertEqual(self.texto(".cab-tela h1"), "Quadros", "1.60.0: a tela dos Quadros")
        # os Quadros desligados: «Nada para mostrar.» e o botão leva às Configurações › Opções
        S.gravar_config({"quadros_on": False})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.graficos_vazio()
        self.assertEqual(self.texto(".ag-vazio p"), "Nada para mostrar.")
        self.pg.click('.ag-vazio [data-a="ir-quadro"]')
        self.pg.wait_for_selector('.abas [data-v="opcoes"].on')
        self.ve("#quadro", "Usar os Quadros")
        # o pedido que falha: o porquê no lugar dos cartões (1.158.0: um aviso que sumia, e a tela dizia «Nada para mostrar.»)
        self.pg.unroute("**/api/agora*")
        self.falhar("**/api/agora*", "Sem os apps agora.")
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.ve("#app .card", "Sem os apps agora.", "Tentar de novo")
        self.assertEqual(self.pg.locator(".ag-vazio").count(), 0)
        self.pg.unroute("**/api/agora*")
        self.responder("**/api/agora*", vazio)
        self.pg.click('#app [data-a="de-novo"]')
        self.pg.wait_for_selector(".ag-vazio")

    def test_uso_da_ia_nos_graficos(self):
        """1.152.0 (o dono: "nos gráficos quero um gráfico de uso das IAs também com o custo atual do mês e o total de tokens por
        Tipo, por app, pode ser um card de gráfico com vários gráficos dentro"; ao exemplo: "show, ficou excelente, pode fazer
        dessa maneira o card"): o cartão Uso da IA, com os três quadros, o custo por app, os tokens por tipo, o Claude e o
        Gemini e o custo por dia (hoje na cor do app); na Ordem dos cartões, e sem custo no mês, sem o cartão."""
        from datetime import date
        hoje = date.today()
        dias = [{"dia": hoje.replace(day=d).isoformat(), "usd": round(0.05 * (d % 5), 2)} for d in range(1, hoje.day + 1)]
        self.abrir(antes=lambda pg: (
            self.trocar("**/api/estado", lambda e: Configuracoes.custo_rico(self, e, dias), pg), self.responder("**/api/agora*", AGORA_RICO, pg)))
        self.graficos()
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('#cg-uso-ia')")
        self.pg.wait_for_timeout(400)
        c = self.pg.locator("#cg-uso-ia")
        self.assertEqual(c.locator(".uso-t .k").all_text_contents(), ["Custo do mês", "Tokens do mês", "Hoje"])
        # 1.153.0 (a skill padroes-tela, «Proibido»): o nome do quadro sem maiúsculas, 13 px cinza, como no OdisseIA
        self.assertEqual(self.pg.evaluate("""() => { const c = getComputedStyle(document.querySelector('.uso-t .k'));
            return [c.textTransform, c.fontSize, c.letterSpacing]; }"""), ["none", "13px", "normal"])
        self.assertEqual(c.locator(".uso-t b").all_inner_texts(), ["US$\u00a04,42", "1,5 mi", "US$\u00a00,31"])
        self.ve("#cg-uso-ia", "179 pedidos", "7 dias: US$\u00a01,90", "previsão: US$\u00a0")
        blocos = c.locator(".ia-b")
        # 1.152.1 (o dono, do Custo por dia: "pode tirar fora esse cara aqui")
        self.assertEqual(blocos.locator(".ia-st").all_inner_texts(), ["Custo por app", "Claude e Gemini", "Tokens por tipo"])
        # 1.152.2 (o dono: "tokens por tipo deixa sozinho abaixo dos dois para não cortar os nomes"): embaixo dos dois, na largura
        # do cartão, e nenhum nome cortado
        larg = self.pg.evaluate("""() => { const g = document.querySelector('#cg-uso-ia .ia-graf').getBoundingClientRect(), b = [...document.querySelectorAll('#cg-uso-ia .ia-b')].map(e => e.getBoundingClientRect());
          return [Math.abs(b[0].top - b[1].top) < 2 && Math.abs(b[0].width - b[1].width) < 2, b[2].top >= b[0].bottom, Math.round(b[2].width) === Math.round(g.width),
                  [...document.querySelectorAll('#cg-uso-ia .ia-larga .ia-n')].filter(n => n.scrollWidth > n.clientWidth + 1).length]; }""")
        self.assertEqual(larg, [True, True, True, 0])
        self.assertEqual(c.locator(".ia-dias").count(), 0)
        self.assertEqual(blocos.nth(0).locator(".ia-n").all_inner_texts(), ["EconomIA", "CorrerIA", "GerencIA", "InventarIA"])
        self.assertEqual(blocos.nth(0).locator(".ia-v").all_inner_texts(), ["US$\u00a02,22", "US$\u00a01,07", "US$\u00a00,88", "US$\u00a00,25"])
        self.assertEqual(blocos.nth(2).locator(".ia-n").all_inner_texts()[:3], ["Conversa por chat", "Sugestões", "Pedidos antigos sem descrição (EconomIA)"])
        self.assertEqual(blocos.nth(2).locator(".ia-v").first.inner_text(), "684 mil")
        self.assertEqual(blocos.nth(1).locator(".ia-leg li").all_inner_texts(),
                         [f"{x} · US$\u00a0{v}" for x, v in (("Claude API", "2,57 (58%)"), ("Gemini API", "1,60 (36%)"), ("Pedidos antigos, sem o nome da IA", "0,25 (6%)"))])
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")
        pasta = os.environ.get("CORRERIA_PRINTS", "/tmp")
        c.screenshot(path=os.path.join(pasta, "correria-graficos-uso-ia-1280.png"))
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.pg.wait_for_timeout(400)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "390 px: nada sai da tela")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#cg-uso-ia .ia-larga .ia-n')].filter(n => n.scrollWidth > n.clientWidth + 1).length"), 0,
                         "390 px: o nome do tipo em duas linhas, sem corte")
        self.assertFalse(self.pg.evaluate("[...document.querySelectorAll('#cg-uso-ia .ia-larga .cg-bar')].some(b => b.getBoundingClientRect().width < 60)"),
                         "390 px: e as barras continuam à vista")
        self.pg.locator("#cg-uso-ia").screenshot(path=os.path.join(pasta, "correria-graficos-uso-ia-390.png"))
        # a Ordem dos cartões tem o Uso da IA, que se esconde como os outros
        self.pg.click('[data-a="gr-ordem-abrir"]')
        self.ve("#janela", "Uso da IA")

    def test_abrir_um_cartao_fica_no_lugar(self):
        """1.152.2 (o dono: "se eu clico em expandir, o scroll sobe e some o uso da ia, tendo que ir no scroll de novo, pq? parece um
        bug geral nos apps"): abrir e fechar um cartão dos Gráficos lá embaixo deixa o título dele no mesmo lugar da tela."""
        from datetime import date
        hoje = date.today()
        dias = [{"dia": hoje.replace(day=d).isoformat(), "usd": round(0.05 * (d % 5), 2)} for d in range(1, hoje.day + 1)]
        self.abrir(antes=lambda pg: (
            self.trocar("**/api/estado", lambda e: Configuracoes.custo_rico(self, e, dias), pg), self.responder("**/api/agora*", AGORA_RICO, pg)))
        self.graficos()
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.wait_for_function("document.body.classList.contains('lado') && !!document.querySelector('#cg-uso-ia')")
        self.pg.wait_for_timeout(400)
        rot = '#cg-uso-ia > .rot[data-dobra]'
        topo = lambda: self.pg.evaluate(f"document.querySelector('{rot}').getBoundingClientRect().top")  # noqa: E731
        for vez in ("fechar", "abrir", "fechar de novo"):
            self.pg.evaluate(f"document.querySelector('{rot}').scrollIntoView({{ block: 'end' }})")
            self.pg.wait_for_timeout(200)
            y0 = topo()
            self.pg.click(rot)
            self.pg.wait_for_timeout(400)
            self.assertLess(abs(topo() - y0), 2, f"{vez}: o título do Uso da IA no mesmo lugar ({y0} → {topo()})")
        self.pg.click(rot)  # aberto de novo, para os outros testes

    def test_sem_custo_sem_o_cartao_de_ia(self):
        """1.152.0: sem custo neste mês, os Gráficos ficam sem o Uso da IA."""
        self.abrir(antes=lambda pg: (self.trocar("**/api/estado", lambda e: e.update(custo_ia={"hoje": 0, "semana": 0, "mes": 0, "tipos": [], "dias": []}), pg),
                                     self.responder("**/api/agora*", AGORA_RICO, pg)))
        self.graficos()
        self.assertEqual(self.pg.locator("#cg-uso-ia").count(), 0)

    def test_sem_a_ia_abre_nos_graficos(self):
        """Sem a IA, o app abre nos Gráficos, com o alto da Conversa (o olá) e o botão do Mais; sem apps, o que fazer."""
        self.abrir(espera=".ag-grade", antes=lambda pg: (self.trocar("**/api/estado", lambda e: e.update(ia_on=False), pg), self.responder("**/api/agora*", AGORA_RICO, pg)))
        self.assertEqual(self.pg.get_attribute("body", "data-tela"), "agora")
        self.ve("#app .cab", "Gráficos")
        self.pg.unroute("**/api/agora*")
        self.responder("**/api/agora*", {"em": AGORA, "apps": [], "em_dia": [], "paginas": []})
        self.recarregar()
        self.pg.wait_for_selector(".ag-vazio")
        self.ve(".ag-vazio", "Nenhum app ligado")
        self.pg.click('.ag-vazio [data-a="ir-quadro"]')
        self.pg.wait_for_selector("#apps")


class NumeroNoCartao(Base):
    def test_1_158_o_numero_cabe_no_cartao_do_quadro(self):
        """1.158.0: um quadro seu em Cartões, no celular: a letra acompanha o número mais comprido (como nos Números), e nada
        sai cortado («23,5 °C» em duas colunas virava «23,5…»); o que é em reais fica grande; a 320, uma coluna só."""
        def pagina(i, *valores):
            return {"id": f"q{i}", "titulo": f"Quadro {i}", "estilo": "cartoes", "ic": "sensor", "colunas": 2, "linhas": [{"nome": f"Sensor {n}", "valor": v} for n, v in enumerate(valores)]}
        quadros = [pagina(1, "23,5 °C", "21 °C"), pagina(2, "R$ 1.234,56", "R$ 5,79/L"), pagina(3, "0,35 kWh", "sem resposta"), pagina(4, "80%", "7")]
        self.abrir(antes=lambda pg: self.responder("**/api/agora*", {"em": AGORA, "apps": [], "em_dia": [], "paginas": quadros}, pg))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector(".qd-cards")
        medir = lambda: self.pg.evaluate("""() => [...document.querySelectorAll('.qd-c-g')].map(e => [e.textContent, e.scrollWidth > e.clientWidth, Math.round(parseFloat(getComputedStyle(e).fontSize))])""")  # noqa: E731
        m = medir()
        self.assertEqual([x[0] for x in m], ["23,5 °C", "21 °C", "R$\u00a01.234,56", "R$\u00a05,79/L", "0,35 kWh", "80%", "7"], "a palavra comprida fica no texto pequeno, como antes")
        self.assertEqual([x[0] for x in m if x[1]], [], "nenhum cortado a 390")
        self.assertEqual((m[0][2], m[5][2]), (m[1][2], 28), "todos do mesmo tamanho no quadro; o curto, no de sempre")
        self.pg.set_viewport_size({"width": 320, "height": 800})
        self.assertEqual([x for x in medir() if x[1] or x[2] != 28], [], "a 320, um por linha, no tamanho de sempre")


class Medidas(Base):
    """1.158.0: o celular estreito (320 px), o que se toca com o dedo, o que fica alinhado, a letra que se lê e as cotas em frase."""
    graficos = Graficos.graficos

    def respiro(self, sel, quantos, minimo=6):
        """O texto de cada caixa do seletor a pelo menos minimo px dos lados dela (com menos, encosta ou passa da borda)."""
        m = self.pg.evaluate("""s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length).map(e => {
          const b = e.getBoundingClientRect(), r = document.createRange(); r.selectNodeContents(e);
          return [e.innerText.replace(/\\s+/g, ' ').trim(), Math.round(Math.min(...[...r.getClientRects()].filter(q => q.width > 1).map(q => Math.min(q.left - b.left, b.right - q.right))))]; })""", sel)
        self.assertGreaterEqual(len(m), quantos, sel)
        self.assertEqual([x for x in m if x[1] < minimo], [], sel)

    def cortados(self, sel):
        self.pg.wait_for_selector(sel)
        return self.pg.evaluate("s => [...document.querySelectorAll(s)].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.innerText)", sel)

    def test_1_158_no_celular_de_320(self):
        """A 320 px nada encosta na borda nem se corta: um botão por linha onde dois não cabiam (o Salvar e testar), os
        quadrinhos do Uso da IA de dois em dois, os números do Relatório, os lugares da Tela cheia, o nome em Quem conversa (o
        campo do número vai para baixo) e o nome comprido de um quadro na janela dele. O Criar backup e o Ver backups cabem
        lado a lado e ficam assim (é do padrão)."""
        nome = "Temperatura e umidade dos quartos"
        q = S.ler_config()["quadro"]
        S.salvar_config({"rondas_on": True, "whatsapp": True, "quadro": dict(q, listas=q["listas"] + [{"id": "longo", "nome": nome, "ligada": True, "sensores": ["sensor.sala_temp"]}])})
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)  # com a Tela cheia, o quadro tem o lugar dele
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)

        def mudar(e):
            Configuracoes.custo_rico(self, e)
            e["custo_ia"].update(hoje=10.31, semana=101.9, mes=104.42)
            e["central"] = {"gemini": {"chave": "••••abcd", "modelo": "um", "modelos": [{"id": "um", "nome": "Gemini 3.8 Flash"}]}}
            e["config"]["whatsapp"] = True
            e["pessoas"] = [{"id": "person.ana", "nome": "Ana Beatriz", "numero": "5511900000000"}, {"id": "person.beto", "nome": "Carlos Eduardo", "numero": ""}]
        self.publicar_app()
        self.abrir(largura=320, altura=800, antes=lambda pg: (self.trocar("**/api/estado", mudar, pg), self.responder("**/api/quadro/sensores*", EditorDoQuadro.SENSORES, pg)))
        self.aba("apps")
        self.pg.wait_for_selector("#uso .uso-t.din")
        por_linha = lambda s: self.pg.evaluate("s => new Set([...document.querySelectorAll(s)].map(b => Math.round(b.getBoundingClientRect().top))).size", s)  # noqa: E731
        self.assertEqual(por_linha("#ch-gemini .dados-acoes .btn"), 2, "o Apagar numa linha, o Salvar e testar na outra")
        self.respiro("#ch-gemini .dados-acoes .btn", 2, 10)
        self.respiro("#uso .uso-t", 6)
        self.pg.click('.abas [data-v="whatsapp"]')
        self.assertEqual(self.cortados("#pessoas .pessoa b"), [])
        self.pg.click('.abas [data-v="dados"]')
        self.pg.wait_for_selector("#backup .dados-acoes.dois .btn")
        self.assertEqual(por_linha("#backup .dados-acoes.dois .btn"), 1)
        self.respiro("#backup .dados-acoes.dois .btn", 2)
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = 'mais'; T.render(); }")
        self.pg.click('.mais-menu [data-a="tela-relatorio"]')
        self.pg.wait_for_selector(".rel-kpi")
        self.respiro(".rel-kpi", 4, 8)
        self.assertEqual(self.cortados(".rel-kpi > span"), [])
        self.pg.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = 'mais'; T.render(); }")
        self.pg.click('.mais-menu [data-a="tela-quadros"]')
        self.pg.click('[data-a="qd-editar"][data-v="longo"]')
        self.pg.wait_for_selector("#janela .qd-grade")
        self.assertEqual((self.texto("#janela .jn-cab h2"), self.cortados("#janela .jn-cab h2")), (nome, []))
        self.respiro("#janela .qd-grade .chip", 9, 4)
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_1_158_o_que_se_toca_e_o_que_se_alinha(self):
        """O Editar perguntas da Conversa e o Abrir dos Gráficos com 40 px de altura (tinham 29 e 21), sem o cartão crescer; o «e
        mais 3» começa onde começam os textos de cima, e o ícone de cada linha fica no meio da primeira linha."""
        casa = {"graficos": [{"id": "orcamento_realizado", "titulo": "Orçamento × realizado", "frase": "Passou do combinado.", "link": {"href": "/app/abc_gerencia", "texto": "Abrir o GerencIA"},
                              "linhas": [{"titulo": "Mercado", "realizado": 1300, "orcamento": 950, "texto_realizado": "R$ 1.300", "texto_orcamento": "R$ 950", "acima": True}]}]}
        self.publicar_app()
        self.abrir(antes=lambda pg: (self.responder("**/api/agora*", AGORA_RICO, pg), self.responder("**/api/casa/graficos*", casa, pg)))
        alto = lambda s: self.pg.evaluate("s => [...document.querySelectorAll(s)].map(b => Math.round(b.getBoundingClientRect().height))", s)  # noqa: E731
        self.pg.wait_for_selector(".ch-ed-abrir")
        self.assertEqual(alto(".ch-ed-abrir"), [40])
        self.graficos()
        self.pg.wait_for_selector("#cg-orcamento_realizado .cg-orc li")
        m = self.pg.evaluate("""() => { const R = e => e.getBoundingClientRect(), T = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects()[0]; }, q = s => document.querySelector(s);
          const l = q('#ag-apps .ag-linhas > li'), i = R(l.querySelector('.ag-l-ic')), t = T(l.querySelector('.ag-t'));
          return [T(q('.ag-mais')).left - t.left, (i.top + i.bottom - t.top - t.bottom) / 2, R(q('#ag-apps .ag-app-h')).height]; }""")
        self.assertLessEqual(abs(m[0]), 1, "o «e mais» alinhado")
        self.assertLessEqual(abs(m[1]), 1, "o ícone no meio da primeira linha")
        self.assertEqual(round(m[2]), 32, "o alto do app não cresceu")

    def test_1_158_a_letra_do_mais_e_nenhuma_menor_que_12(self):
        """As linhas do Mais com a letra dos outros apps (17 px) e o voltar na cor do texto; e no styles.css nenhuma letra menor
        que 12 px, fora as duas marcas (Sobre e Relatório) e o anel com três algarismos, que são do padrão."""
        import re
        self.abrir()
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.wait_for_selector(".mais-menu .linha-t b")
        letra = "s => [...new Set([...document.querySelectorAll(s)].map(e => { const c = getComputedStyle(e); return [c.fontSize, c.fontWeight, c.fontFamily === getComputedStyle(document.body).fontFamily].join(' '); }))]"
        self.assertEqual(self.pg.evaluate(letra, ".mais-menu .linha-t b"), ["17px 600 true"])
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector(".voltar")
        cor = self.pg.evaluate("""() => { const p = document.createElement('i'); p.style.color = 'var(--text-2)'; document.body.append(p);
          const r = [getComputedStyle(document.querySelector('.voltar')).color, getComputedStyle(p).color]; p.remove(); return r; }""")
        self.assertEqual(cor[0], cor[1])
        with open(os.path.join(S.WWW, "styles.css"), encoding="utf-8") as f:
            css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
        menores = sorted({" ".join(s.split()) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
                          for n in re.findall(r"font(?:-size)?:[^;]*?(?<![\d.])(\d+(?:\.\d+)?)px", d) if float(n) < 12})
        self.assertEqual(menores, [".anel.longo b", ".marca small", ".rel-marca small"])

    def test_1_158_o_nome_do_logo_no_claro_e_no_escuro(self):
        """O logo.png (a página do app no Home Assistant) com o nome na cor do app: quase preto, sumia no tema escuro."""
        with open(os.path.join(S.WWW, "..", "..", "logo.png"), "rb") as f:
            png = "data:image/png;base64," + base64.b64encode(f.read()).decode()
        self.abrir()
        cor = self.pg.evaluate("""async png => { const i = new Image(); i.src = png; await i.decode();
          const c = document.createElement('canvas'), x = c.getContext('2d'), n = {}; c.width = i.width; c.height = i.height; x.drawImage(i, 0, 0);
          const d = x.getImageData(240, 0, 310, i.height).data;  // o «Correr»
          for (let k = 0; k < d.length; k += 4) if (d[k + 3] === 255) { const q = d.slice(k, k + 3).join(); n[q] = (n[q] || 0) + 1; }
          return Object.keys(n).sort((a, b) => n[b] - n[a])[0].split(',').map(Number); }""", png)
        luz = lambda rgb: sum(p * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for p, v in zip((.2126, .7152, .0722), (v / 255 for v in rgb)))  # noqa: E731
        for fundo in ((255, 255, 255), (28, 28, 28)):
            a, b = sorted((luz(cor), luz(fundo)))
            self.assertGreaterEqual((b + .05) / (a + .05), 3, f"{cor} em {fundo}")

    def test_1_158_as_cotas_em_frase(self):
        """Quanto falta de cada cota numa frase curta («Restam 88», «Resta 1», «Acabou», «Cheio»), e a opção do Modelo sem o nome
        da IA, que já é o do cartão."""
        def mudar(e):
            e["central"] = {"gemini": {"chave": "••••abcd", "modelo": "b", "modelos": [{"id": "a", "nome": "Gemini 3.8 Flash"}, {"id": "b", "nome": "Gemini 4 Carbon", "compara": "o mais capaz"}]},
                            "apps": True, "limites": {"gerar": 100, "buscar": 10}, "opcoes": {"gerar": [100], "buscar": [10]},
                            "usado": [{"nome": "EconomIA", "servico": "gerar", "hoje": 12, "quando": AGORA}, {"nome": "EconomIA", "servico": "buscar", "hoje": 9, "quando": AGORA}]}
            e["cheia"], e["youtube"] = True, {"ligado": True, "chave": "••••wxyz", "cota": {"usadas": 100, "limite": 100}}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", mudar, pg))
        self.aba("apps")
        self.pg.wait_for_selector("#central .yt-cota-r")
        self.assertEqual(self.pg.locator("#central .yt-cota-r").all_inner_texts(), ["Restam 88", "Resta 1"])
        self.assertEqual(self.pg.locator("#f-ch-gemini-modelo option").all_text_contents(), ["O mais novo", "3.8 Flash", "4 Carbon · o mais capaz"])
        self.assertEqual(self.texto("#youtube .yt-cota-r"), "Acabou")


class NomesInteiros(Base):
    """1.160.2 (o dono: "os nomes principais de algo nunca podem ser retraidos… revisar em todos os APPS"): o nome de cada linha
    sai inteiro, em até duas linhas, no celular de 390 e no de 320 px, também com a letra um pouco mais larga (a do iPhone)."""
    TAREFA, PESSOA, APARELHO = "Revisão do ar-condicionado da sala de estar", "Maria Aparecida dos Santos Oliveira", "Ar-condicionado do quarto das visitas"
    CASA = {"graficos": [
        {"id": "saude_da_casa", "titulo": "Saúde da casa", "frase": "Quase tudo em dia.", "nota": 80, "sinal": "atencao", "apps": [{"nome": "InventarIA", "total": 5, "ruins": 1}], "linhas": []},
        {"id": "carga_por_pessoa", "titulo": "Carga por pessoa", "frase": "Bem dividida.", "pessoas": [
            {"nome": PESSOA, "numeros": [{"id": "feitas_30_dias", "valor": 12}], "texto": "12 feitas em 30 dias"}]},
        {"id": "orcamento_realizado", "titulo": "Orçamento × realizado", "frase": "Passou do combinado.", "linhas": [
            {"titulo": "Manutenção da casa e do jardim", "realizado": 1300, "orcamento": 950, "texto_realizado": "R$ 1.300", "texto_orcamento": "R$ 950", "acima": True}]}]}
    DINHEIRO = [("Saldo nas contas", "R$ 14.759,50", "dinheiro"), ("Entrou no mês", "R$ 8.000,00", "entrada"), ("Saiu no mês", "R$ 4.759,50", "saida"), ("Gastos previstos no mês", "R$ 6.300,00", "dinheiro")]
    AGORA = {"em": AGORA, "em_dia": [], "apps": [{"app": "cronologia", "nome": "CronologIA", "abrir": "/app/abc_cronologia", "total": 1, "linhas": [{"texto": TAREFA, "detalhe": "amanhã às 08:30", "tipo": "conta"}]}],
             "paginas": [{"id": "portas", "titulo": "Portas e janelas", "linhas": [{"nome": "Janela grande da área de serviço", "valor": "fechada"}]},
                         {"id": "dinheiro", "titulo": "Dinheiro do mês", "estilo": "cartoes", "colunas": 2, "ic": "dinheiro", "linhas": [{"nome": n, "valor": v, "cartao": {"ic": i}} for n, v, i in DINHEIRO]},
                         {"id": "energia", "titulo": "Energia agora", "energia": {"total": 3000}, "linhas": [
                             {"nome": "Agora", "valor": "3 kW", "destaque": True, "n": 3000}, {"nome": APARELHO, "valor": "1,50 kW", "n": 1500}, {"nome": "Geladeira", "valor": "200 W", "n": 200}]}]}
    CORTADOS = """s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2))
      .map(e => `${e.className || e.tagName}: ${e.textContent.trim()}`)"""

    def larguras(self, sel, quantos):
        """Nada cortado e nada passando da tela a 390, 360 e 320 px, com a letra de costume e com a mais larga."""
        self.pg.wait_for_selector(sel.split(",")[0])
        self.assertGreaterEqual(self.pg.locator(sel).count(), quantos, sel)
        for larga in (False, True):
            if larga:
                self.pg.add_style_tag(content="* { letter-spacing: .3px !important }")
            for w in (390, 360, 320):
                with self.subTest(largura=w, larga=larga):
                    self.pg.set_viewport_size({"width": w, "height": 800})
                    self.pg.wait_for_timeout(120)
                    self.assertEqual(self.pg.evaluate(self.CORTADOS, sel), [])
                    self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "nada sai da tela")

    def test_nos_graficos_e_nos_quadros(self):
        self.publicar_app()
        self.abrir(antes=lambda pg: (self.responder("**/api/agora*", self.AGORA, pg), self.responder("**/api/casa/graficos*", self.CASA, pg)))
        Graficos.graficos(self)
        self.pg.wait_for_selector("#cg-carga_por_pessoa .cg-pn")
        self.larguras("#ag-apps .ag-t, dl.ag-qd dt, ul.en-leg .en-n, .cg-an, .cg-pn, .cg-on, .qd-c-n, .qd-c-g", 13)
        # dois cartões por linha no celular: o número embaixo do nome, na largura toda, com a letra que se lê
        self.pg.set_viewport_size({"width": 390, "height": 800})
        letra = self.pg.evaluate("() => [...document.querySelectorAll('.qd-c-g')].map(e => Math.round(parseFloat(getComputedStyle(e).fontSize)))")
        self.assertTrue(len(letra) == 4 and min(letra) >= 20, f"{letra}: ao lado do ícone, o número de cinco casas ficava com 12 px")
        # um cartão por linha: o respiro de baixo igual ao de cima (sobravam 18 px)
        self.pg.set_viewport_size({"width": 360, "height": 800})
        sobra = self.pg.evaluate("""() => [...document.querySelectorAll('.qd-card')].map(c => { const r = c.getBoundingClientRect(), f = [...c.children].map(e => e.getBoundingClientRect());
          return Math.round(r.bottom - Math.max(...f.map(q => q.bottom)) - (Math.min(...f.map(q => q.top)) - r.top)); })""")
        self.assertTrue(all(abs(n) <= 1 for n in sobra), f"{sobra}")

    def test_nas_configuracoes(self):
        self.publicar_app()

        def casa(e):
            e["config"]["whatsapp"] = True
            e["pessoas"] = [{"id": "person.maria", "nome": self.PESSOA, "numero": "5511900000000"}]
            e["mcp"].update(ligado=True, url="https://casa-exemplo.duckdns.org/mcp", conexoes=[{"id": "1", "nome": "Assistente de Programação do Trabalho", "pessoa": "Ana", "usado": AGORA}])
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", casa, pg))
        self.aba("whatsapp")
        self.larguras("#pessoas .pessoa b", 1)
        self.pg.click('.abas [data-v="mcp"]')
        self.larguras("#mcp .conexao-t b", 1)


class Falhas(Base):
    def test_cada_pedido_que_falha_avisa(self):
        """Cada leitura que falha diz o porquê e a tela continua: a conversa, a lista das conversas, os Dados, a Memória da IA,
        as Rondas e o editor delas. 1.158.0: a frase fica no lugar do que não carregou, com o Tentar de novo (era um aviso que
        sumia, e a tela dizia «Nenhuma conversa.», «Nenhum backup.»)."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(antes=lambda pg: self.falhar("**/api/conversa", "Falhou a conversa.", pg=pg))
        self.ve("#ch-lista .card", "Falhou a conversa.", "Tentar de novo")
        self.falhar("**/api/conversas", "Falhou a lista.")
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.ve("#conv-corpo", "Falhou a lista.", "Tentar de novo")
        self.assertNotIn("Nenhuma conversa.", self.texto("#app"))
        self.pg.click('[data-a="voltar"]')
        self.falhar("**/api/dados", "Falhou os dados.")
        self.falhar("**/api/lembrancas", "Falhou a memória.")
        self.opcoes("apps")
        self.ve("#memoria-ia", "Falhou a memória.", "Tentar de novo")
        self.pg.click('.abas [data-v="dados"]')
        self.pg.click('[data-a="janela"][data-v="versoes"]')
        self.ve("#janela", "Versões anteriores", "Falhou os dados.", "Tentar de novo")
        self.assertNotIn("Nenhuma versão", self.texto("#janela"))
        self.pg.click('[data-a="janela-fechar"]')
        self.pg.click('[data-a="janela"][data-v="backups"]')
        self.ve("#janela", "Falhou os dados.", "Tentar de novo")
        self.assertNotIn("Nenhum backup.", self.texto("#janela"))
        self.pg.unroute("**/api/dados")
        self.pg.click('#janela [data-a="de-novo"]')
        self.ve("#janela", "Nenhum backup. Toque em Criar backup.")
        self.pg.click('[data-a="janela-fechar"]')
        self.falhar("**/api/rondas", "Falhou as rondas.")
        self.falhar("**/api/rondas/editor", "Falhou o editor.")
        self.pg.click('[data-a="voltar"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.ve("#app .card", "Não consegui abrir as rondas. Falhou as rondas.", "Tentar de novo")
        self.pg.click('[data-a="rd-editar"][data-v=""]')
        self.viu("Falhou o editor.")

    def test_guardado_estragado_e_sem_armazenamento(self):
        """O que o aparelho guardou estragado (as seções fechadas, os campos, a cor, as perguntas) não trava a tela: vale o de
        início. Sem o armazenamento do aparelho (o modo privado), tudo funciona só nesta vez."""
        estragado = """for (const k of ['correria-fechadas', 'correria-campos', 'correria-rd-apps', 'correria-cor', 'correria-perguntas']) localStorage.setItem(k, '{estragado');"""
        self.publicar_app()
        self.abrir(antes=lambda pg: pg.add_init_script(estragado))
        self.pg.wait_for_selector(".ch-sug .chip")
        self.assertGreater(self.pg.locator(".ch-sug .chip").count(), 0, "as perguntas prontas dos apps")
        self.pg.click('[data-a="ch-ed-abrir"]')
        self.pg.wait_for_selector(".ch-ed")
        self.pg.click('[data-a="ch-ed-pronto"]')
        self.opcoes("apps")
        self.assertEqual(self.pg.locator("#app section.card.fechada").count(), 0, "as seções abertas")
        sem = """Object.defineProperty(window, 'localStorage', { configurable: true, get() { throw new Error('bloqueado'); } });"""
        self.abrir(antes=lambda pg: pg.add_init_script(sem))
        self.pg.click('[data-a="ch-ed-abrir"]')
        self.pg.fill("#ch-ed-txt", "Uma pergunta só desta vez")
        self.pg.click('[data-a="ch-ed-add"]')
        self.pg.click('[data-a="ch-ed-pronto"]')
        self.opcoes("aparencia")
        self.pg.click('[data-a="tema"][data-v="claro"]')
        self.assertEqual(self.pg.get_attribute("html", "data-theme"), "light", "o tema muda nesta vez")


class DuasTelas(Base):
    def test_o_sim_de_uma_mudanca_trocada_na_outra_tela(self):
        """1.158.0: o celular mostra a feira e, na TV, a mesma pessoa pediu o aluguel: o Sim do celular não faz nada; o aviso diz
        e a conversa passa a mostrar a mudança de agora, com o Sim dela."""
        app = AppFalso("GerencIA")
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "gerencia")
        S._gravar_tela("_", [])
        lancar = lambda d, v: {"chamar": [{"ferramenta": "gerencia_lancar", "argumentos": {"descricao": d, "valor": v}, "resumo": f"Lançar R$ {v} de {d}"}]}
        fila = [lancar("Feira", 32), lancar("Aluguel", 2500)]
        with mock.patch.object(S, "AGENTE", S.ia.Agente(S.FERR, lambda _: fila.pop(0), S.log)):
            self.abrir()
            self.pg.fill("#ch-txt", "lança 32 de feira")
            self.pg.press("#ch-txt", "Enter")
            self.pg.wait_for_selector('.ch-sim [data-v="Sim"]')
            S.conversar({"texto": "lança 2500 de aluguel"}, *S.pessoa_da_tela({}))
            self.assertNotIn("Aluguel", self.texto("#ch-lista"))
            self.pg.click('.ch-sim [data-v="Sim"]')
            self.viu("Essa mudança já foi trocada por outra. Confira a de agora.")
            self.ve("#ch-lista .ch-msg:last-of-type", "Lançar R$\u00a02500 de Aluguel")
            self.assertEqual(app.feitos, [])
            self.pg.click('.ch-sim [data-v="Sim"]')
            self.pg.wait_for_selector(".ch-msg.ia >> text=Feito!")
        self.assertEqual([f["argumentos"]["descricao"] for f in app.feitos], ["Aluguel"])


class SemConexao(Base):
    """1.158.0 (a revisão final): sem rede, a frase em português (era «Failed to fetch») e o Tentar de novo onde a tela não
    carregou; quando a conexão volta, tudo o que faltou carrega sozinho."""
    FRASE = "Sem conexão com o Home Assistant."

    def cair(self, pg=None):
        (pg or self.pg).route("**/api/**", lambda r: r.abort())

    def voltar(self):
        self.pg.unroute("**/api/**")
        self.pg.evaluate("dispatchEvent(new Event('online'))")

    def test_abre_sem_o_servidor_e_a_conversa_volta_inteira(self):
        self.publicar_app()
        S._gravar_tela("_", [{"papel": "eu", "texto": "Quanto gastei?", "em": S.agora_iso()}, {"papel": "ia", "texto": "Você gastou R$ 10,00.", "em": S.agora_iso()}])
        self.abrir(espera="div.boot", antes=self.cair)
        self.assertEqual(self.texto(".boot .lead"), self.FRASE)
        self.pg.click('.boot [data-a="de-novo"]')
        self.pg.wait_for_selector("div.boot")  # continua sem rede: a frase de novo
        self.voltar()
        self.pg.wait_for_selector(".ch-msg.ia")
        self.assertEqual(self.pg.locator(".ch-msg").count(), 2, "a Conversa também voltou (vinha vazia até recarregar)")
        self.assertEqual(self.pg.evaluate("(window.__avisos || []).length"), 0, "a frase está na tela: sem o aviso por cima")

    def test_o_app_reiniciando_responde_sem_corpo(self):
        """O Home Assistant responde 502, sem corpo, enquanto o app reinicia: a frase, em vez de «Erro 502», e a volta sozinha."""
        self.abrir(espera="div.boot", antes=lambda pg: pg.route("**/api/**", lambda r: r.fulfill(status=502, body="502: Bad Gateway")))
        self.assertEqual(self.texto(".boot .lead"), "O CorrerIA não respondeu.")
        self.pg.unroute("**/api/**")
        self.pg.wait_for_selector("#ch-txt", timeout=9000)  # lê de novo sozinha, a cada 4 s
        # 1.160.0: a frase inteira no aviso (o que fazer); a sessão do Home Assistant que acabou, em qualquer lugar da tela
        self.opcoes("aparencia")
        self.pg.route("**/api/**", lambda r: r.fulfill(status=502, body="502: Bad Gateway"))
        self.pg.click('#cor [data-a="cor"]:not(.on), [data-a="cor"][aria-checked="false"]')
        self.viu("O CorrerIA não respondeu. Espere um pouco e tente de novo.")
        self.pg.unroute("**/api/**")
        self.pg.route("**/api/**", lambda r: r.fulfill(status=401, content_type="text/plain", body="401: Unauthorized"))
        self.pg.click('.abas [data-v="dados"]')
        self.pg.click('[data-a="janela"][data-v="versoes"]')
        self.ve("#janela", "A sessão do Home Assistant expirou. Recarregue a página.", "Tentar de novo")

    def test_o_que_grava_diz_em_portugues(self):
        self.abrir()
        self.opcoes("aparencia")
        self.cair()
        self.pg.click('#cor [data-a="cor"]:not(.on), [data-a="cor"][aria-checked="false"]')
        self.viu("Sem conexão com o Home Assistant. Tente de novo.")

    def test_graficos_relatorio_e_rondas(self):
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir()
        self.cair()
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.ve("#app .card", "Não consegui abrir as rondas. " + self.FRASE, "Tentar de novo")
        self.pg.click('[data-a="voltar"]')
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.ve("#app .card", self.FRASE, "Tentar de novo")
        self.assertNotIn("Nada para mostrar", self.texto("#app"))
        self.pg.click('[data-a="voltar"]')
        self.pg.click('.mais-menu [data-a="tela-relatorio"]')
        self.ve("#app .card:last-of-type", self.FRASE, "Tentar de novo")
        self.voltar()
        self.pg.wait_for_selector("#rel-resumo")
        self.pg.click('[data-a="voltar"]')
        self.pg.click('.mais-menu [data-a="tela-agora"]')
        self.pg.wait_for_selector(".ag-grade, .ag-vazio")
        self.assertEqual(self.pg.locator('#app [data-a="de-novo"]').count(), 0, "os Gráficos também carregaram sozinhos")

    def test_sem_conexao_nada_pede_sem_parar(self):
        """1.158.0 (no OdisseIA eram 57 pedidos em 0,4 s): sem conexão, o que a tela desenhada pede vai uma vez e espera."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True, "quadros_on": True, "youtube_on": True, "notebook_on": True})
        for largura in (390, 1280):
            self.abrir(largura=largura, altura=900)
            self.cair()
            pedidos = []
            self.pg.on("request", lambda r: "/api/" in r.url and pedidos.append(r.url.split("/api/")[1]))
            for tela, aba in [(t, "") for t in ("agora", "rondas", "relatorio", "quadros", "conversas", "mais")] + [("opcoes", a) for a in ("apps", "whatsapp", "mcp", "dados", "opcoes")]:
                pedidos.clear()
                self.pg.evaluate("([t, a]) => { const { S, render } = window.CORRERIA_TESTE; S.tela = t; if (a) S.aba = a; render(); }", [tela, aba])
                self.pg.wait_for_timeout(300)
                vezes = {p: pedidos.count(p) for p in pedidos}
                self.assertLessEqual(max(vezes.values(), default=0), 1, f"{largura} {tela} {aba}: {vezes}")

    def test_no_computador_a_lista_da_barra_lateral(self):
        self.publicar_app()
        self.abrir(largura=1280, altura=900, antes=lambda pg: pg.route("**/api/conversas", lambda r: r.abort()))
        self.ve("#lado-corpo", self.FRASE, "Tentar de novo")
        self.assertNotIn("Nenhuma conversa", self.texto("#lado-corpo"))
        self.assertTrue(self.pg.evaluate("(() => { const b = document.querySelector('#lado-corpo .btn').getBoundingClientRect(), l = document.querySelector('#lado').getBoundingClientRect(); return b.left >= l.left && b.right <= l.right && b.height >= 40; })()"), "o botão cabe na barra")
        self.pg.unroute("**/api/conversas")
        self.pg.click('#lado-corpo [data-a="de-novo"]')
        self.ve("#lado-corpo", "Nenhuma conversa.")


class DadosQueNaoAbriram(Base):
    """1.158.0 (a revisão final): um arquivo dos dados estragado, com o servidor de verdade: o cartão de onde o app começa, o
    Entendi, o Ver versões e o Ver backups, e a aba Dados sem o Exportar nem o Criar backup enquanto os dados não abrem."""
    def setUp(self):
        T.Tela.setUp(self)
        self.limpar()
        self.addCleanup(self.limpar)

    def limpar(self):
        for pasta in (S.BACKUPS_DIR, S.VERSOES_DIR):
            T.apagar_pasta(pasta)
        for a in os.listdir(S.DATA_DIR):
            if a == "voltou.json" or ".ruim-" in a:
                T.remover(os.path.join(S.DATA_DIR, a))
        if S.NAO_ABRIU:
            for nome in list(S.NAO_ABRIU):
                T.remover(os.path.join(S.DATA_DIR, nome))
            S.NAO_ABRIU.clear()

    def estragar(self, caminho):
        with open(caminho, "r+b") as f:
            f.truncate(os.path.getsize(caminho) // 2)

    def versao(self):
        import time
        S.copias.guardar(S.VERSOES_DIR, S.exportar_zip(), 3, agora=time.mktime(time.strptime("2026-12-22-221000", "%Y-%m-%d-%H%M%S")))

    def test_voltou_a_versao_anterior(self):
        """Numa conversa com mensagens, o cartão fica embaixo da última, à vista; o Entendi tira o aviso para a casa toda."""
        self.publicar_app()
        S._gravar_tela("u-ana", [])
        S._gravar_tela("_", [{"papel": p, "texto": f"{t} {i}", "em": S.agora_iso()} for i in range(8) for p, t in (("eu", "Quanto gastei?"), ("ia", "Você gastou R$ 10,00."))])
        self.versao()
        self.estragar(S.CONVERSAS_ARQ)
        self.abrir()
        self.pg.wait_for_selector("#ch-lista > #dados-aviso:last-child")
        self.assertEqual(self.texto("#dados-aviso h2"), "Os dados não abriram")
        self.assertEqual(self.texto("#dados-aviso .lead"), "O arquivo das conversas estragou. Voltei à versão de 22/12/2026, 22:10. O que mudou depois dela se perdeu.")
        self.assertEqual(self.pg.locator("#dados-aviso .btn").all_inner_texts(), ["Entendi", "Ver versões"])
        self.assertEqual(self.pg.locator(".ch-msg").count(), 16, "as mensagens da versão voltaram")
        self.assertTrue(self.pg.evaluate("""() => { const b = document.querySelector('#dados-aviso').getBoundingClientRect(), pe = document.querySelector('.ch-pe').getBoundingClientRect();
            return b.top >= 0 && b.bottom <= pe.top; }"""), "o cartão à vista ao abrir, acima da caixa de pergunta")
        self.pg.click('#dados-aviso [data-v="versoes"]')
        self.ve("#janela", "Versões anteriores", "22/12/2026 às 22:10")
        self.pg.click('[data-a="janela-fechar"]')
        self.pg.click('[data-a="dados-entendi"]')
        self.pg.wait_for_selector("#dados-aviso", state="detached")
        self.assertEqual(S.dados_aviso(), {}, "para a casa toda")
        self.recarregar()
        self.pg.wait_for_selector(".ch-msg")
        self.assertEqual(self.pg.locator("#dados-aviso").count(), 0)

    def test_sem_versao_boa_restaura_um_backup(self):
        """Sem versão boa: o cartão no alto, o Exportar e o Criar backup apagados e o Restaurar, que traz tudo de volta."""
        S.salvar_config({"cor": "azul"})
        S.fazer_backup()
        self.estragar(S.CONFIG_ARQ)
        self.abrir()
        self.pg.wait_for_selector("#app > .cab + #dados-aviso")
        self.assertEqual(self.texto("#dados-aviso .lead"), "Não consegui abrir os dados guardados. Nada foi apagado. Restaure um backup ou importe um arquivo.")
        self.assertEqual(self.pg.locator("#dados-aviso .btn").all_inner_texts(), ["Ver backups"])
        self.opcoes("dados")
        self.ve("#nao-abriu", "Os dados não abriram", "Até lá, o Exportar e o Criar backup ficam desligados, para não guardar uma cópia vazia.")
        self.assertTrue(self.pg.is_disabled("#exportar .btn"))
        self.assertTrue(self.pg.is_disabled('[data-a="dados-backup"]'))
        self.assertEqual(self.pg.locator("#exportar a").count(), 0)
        self.pg.click('#backup [data-v="backups"]')
        self.pg.click('#janela [data-a="dados-pedir"]')
        self.pg.click('#janela [data-a="dados-restaurar"]')
        self.viu("Restaurado")
        self.pg.wait_for_selector("#nao-abriu", state="detached")
        self.assertFalse(self.pg.is_disabled('[data-a="dados-backup"]'))
        self.assertEqual(self.pg.locator("#exportar a[download]").count(), 1)
        self.assertEqual(S.ler_config()["cor"], "azul")

    def test_restaurar_no_computador(self):
        """1.158.0: com a barra lateral, restaurar (e importar) parava a tela com um erro: a lista das conversas ficava sem nada
        para desenhar até recarregar. Agora ela é lida de novo."""
        self.publicar_app()
        S._gravar_tela("_", [{"papel": "eu", "texto": "Quanto gastei?", "em": S.agora_iso()}, {"papel": "ia", "texto": "R$ 10,00.", "em": S.agora_iso()}])
        S.fazer_backup()
        self.abrir(largura=1280, altura=900)
        self.ve("#lado-corpo", "Quanto gastei?")
        self.pg.click('#lado [data-v="mais"]')
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.click('.abas [data-v="dados"]')
        self.pg.click('#backup [data-v="backups"]')
        self.pg.click('#janela [data-a="dados-pedir"]')
        self.pg.click('#janela [data-a="dados-restaurar"]')
        self.viu("Restaurado")
        self.ve("#lado-corpo", "Quanto gastei?")

    def test_sem_a_ia_o_cartao_fica_nos_graficos(self):
        """Com a IA desligada, o app começa nos Gráficos: o cartão fica no alto deles. Sem nenhum backup, o que fazer."""
        S.gravar_config({"ia_on": False})
        self.versao()
        self.estragar(S.CONFIG_ARQ)
        self.abrir(espera="#app > .cab + #dados-aviso")
        self.assertEqual(self.pg.get_attribute("body", "data-tela"), "agora")
        self.ve("#dados-aviso", "O arquivo das configurações estragou.")
        T.apagar_pasta(S.VERSOES_DIR)
        S.esquecer_volta()
        self.estragar(S.CONFIG_ARQ)
        self.recarregar()
        self.pg.wait_for_selector("#dados-aviso [data-v='backups']")
        self.pg.click("#dados-aviso [data-v='backups']")
        self.ve("#janela", "Nenhum backup. Importe um arquivo em Mais › Configurações › Dados.")


class QuadroDoHomeAssistant(Base):
    """O CorrerIA dentro do painel do Home Assistant (um quadro na mesma origem): o tema de lá, os links /app/<slug>/<caminho>
    que o painel passa por mensagem (home-assistant/properties) e o Abrir de um app, que muda o endereço de lá."""
    CASA = """<!doctype html><html><body style="margin:0"><home-assistant></home-assistant>
<iframe id="app" src="/" style="width:390px;height:800px;border:0"></iframe>
<script>document.querySelector('home-assistant').hass = { themes: { darkMode: false } }; window.__rotas = [];
addEventListener('location-changed', () => __rotas.push(location.pathname));</script></body></html>"""

    def test_links_do_painel_e_o_tema_de_la(self):
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(espera=None, antes=lambda pg: (pg.route("**/casa-falsa.html", lambda r: r.fulfill(body=self.CASA, content_type="text/html")),
                                                  self.responder("**/api/agora*", AGORA_RICO, pg)))
        self.pg.goto(self.url + "casa-falsa.html")
        fr = self.pg.frame_locator("#app")
        fr.locator("#ch-txt").wait_for()
        app = next(f for f in self.pg.frames if f != self.pg.main_frame)
        self.assertEqual(app.evaluate("document.documentElement.dataset.theme"), "light", "o tema do Home Assistant (claro)")
        mandar = lambda p: self.pg.evaluate("p => document.querySelector('#app').contentWindow.postMessage({type: 'home-assistant/properties', route: {path: p}}, '*')", p)
        mandar("/agora/")
        fr.locator(".ag-grade").wait_for()
        # 1.160.4: sem o Abrir nos Gráficos; o link de um app é o da etapa de uma ronda, na Conversa
        app.evaluate("() => { const a = document.createElement('a'); a.dataset.a = 'abrir-app'; a.href = '/app/abc_gerencia'; a.textContent = 'Abrir'; document.querySelector('.ag-grade').append(a); a.click(); }")
        self.pg.wait_for_function("() => window.__rotas.includes('/app/abc_gerencia')")
        mandar("/mais")
        fr.locator(".mais-menu").wait_for()
        mandar("/rondas")
        app.wait_for_function("() => document.body.dataset.tela === 'ronda-escolha'")
        with self.pg.expect_request("**/api/conversa/abrir") as pedido:
            mandar("/conversa/%ZZ")  # um id que não se decodifica: vai como veio
        self.assertEqual(json.loads(pedido.value.post_data), {"id": "%ZZ"})
        app.evaluate("postMessage({type: 'home-assistant/properties', route: {path: '/mais'}}, '*')")  # de outro lugar: nada
        self.pg.wait_for_timeout(200)
        self.assertEqual(fr.locator(".mais-menu").count(), 0, "só o painel em volta manda")


class SoQuemAdministra(Base):
    """1.160.0 (o combinado dos 8 apps; o dono: "sim para todos"): quem não administra o Home Assistant não vê o Importar, as Versões
    anteriores, o Começar do zero nem o Ver backups; sem saber quem é, tudo aparece (o servidor confere)."""
    TODOS = ["exportar", "backup", "importar", "versoes", "onde", "zerar"]

    def na_casa(self, usuario, largura=390, estado=None):
        """O CorrerIA dentro do Home Assistant, com essa pessoa; devolve o quadro do app já nas Configurações › Dados."""
        casa = QuadroDoHomeAssistant.CASA.replace("darkMode: false }", "darkMode: false }" + (f", user: {json.dumps(usuario)}" if usuario else "")).replace("width:390px", f"width:{largura}px")

        def antes(pg):
            pg.route("**/casa-falsa.html", lambda r: r.fulfill(body=casa, content_type="text/html"))
            pg.add_init_script("localStorage.setItem('correria-aba', 'dados')")
            if estado:
                self.trocar("**/api/estado", lambda e: e.update(dados=estado), pg)
        self.abrir(espera=None, largura=largura, antes=antes)
        self.pg.goto(self.url + "casa-falsa.html")
        fr = self.pg.frame_locator("#app")
        fr.locator('#lado [data-v="mais"]' if largura >= 1000 else "[data-a='mais']").first.click()
        fr.locator(".mais-menu [data-a='opcoes']").click()
        fr.locator("#exportar").wait_for()
        return fr, next(f for f in self.pg.frames if f != self.pg.main_frame)

    def cartoes(self, app):
        return app.evaluate("[...document.querySelectorAll('#app section.card')].map(s => s.id)")

    def test_quem_nao_administra(self):
        for largura in (320, 390, 1280):
            with self.subTest(largura=largura):
                fr, app = self.na_casa({"id": "u-beto", "is_admin": False}, largura)
                self.assertEqual(self.cartoes(app), ["exportar", "backup", "onde"])
                self.assertEqual([t.strip() for t in fr.locator("#app section.card .btn").all_inner_texts()], ["Baixar ZIP", "Criar backup"])
                bt, cartao = (app.evaluate(f"(() => {{ const r = document.querySelector('{s}').getBoundingClientRect(); return [r.left, r.width]; }})()") for s in ("[data-a=dados-backup]", "#backup"))
                self.assertAlmostEqual(bt[1], 280 if largura == 1280 else cartao[1] - 2 * (bt[0] - cartao[0]), delta=1.5, msg="sozinho, como os outros botões do cartão")
                self.assertTrue(app.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                # a busca das Configurações não acha o que não está na tela
                self.assertNotRegex(app.evaluate("document.querySelector('#app').textContent"), "Apagar tudo|Importar|Versões anteriores|Ver backups")

    def test_quem_administra_e_quem_nao_se_sabe(self):
        for usuario in ({"id": "u-ana", "is_admin": True}, {"id": "u-ana"}, None):
            with self.subTest(usuario=usuario):
                fr, app = self.na_casa(usuario)
                self.assertEqual(self.cartoes(app), self.TODOS)
                self.assertEqual(fr.locator("#backup .btn").count(), 2)

    def test_o_recado_dos_dados_que_nao_abriram(self):
        frase = "Não consegui abrir os dados guardados. Nada foi apagado. "
        for adm, fim, botoes in ((False, "Quem administra o Home Assistant pode restaurar uma versão.", []), (True, "Restaure um backup ou importe um arquivo.", ["Ver backups"])):
            with self.subTest(adm=adm):
                fr, app = self.na_casa({"id": "u-1", "is_admin": adm}, estado={"nao_abriu": True})
                self.assertEqual(fr.locator("#nao-abriu .lead").first.inner_text(), frase + fim)
                app.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = ''; T.render(); }")
                fr.locator("#dados-aviso").wait_for()
                self.assertEqual((fr.locator("#dados-aviso .lead").inner_text(), fr.locator("#dados-aviso .btn").all_inner_texts()), (frase + fim, botoes))
        for adm, botoes in ((False, ["Entendi"]), (True, ["Entendi", "Ver versões"])):
            with self.subTest(voltou=adm):
                fr, app = self.na_casa({"id": "u-1", "is_admin": adm}, estado={"voltou": "2026-12-22T22:10:00", "de": "das conversas"})
                app.evaluate("() => { const T = window.CORRERIA_TESTE; T.S.tela = ''; T.render(); }")
                fr.locator("#dados-aviso").wait_for()
                self.assertEqual(fr.locator("#dados-aviso .btn").all_inner_texts(), botoes)

    def test_a_recusa_do_servidor_aparece_inteira(self):
        """Sem saber quem é, os botões aparecem; o servidor recusa e a tela diz a frase dele, sem mais nada."""
        frase = "Só quem administra o Home Assistant apaga tudo."
        self.abrir()
        self.opcoes("dados")
        self.pg.route("**/api/dados/zerar", lambda r: r.fulfill(status=403, json={"erro": frase}))
        self.pg.click("#zerar [data-a='dados-pedir']")
        self.pg.click("[data-a='dados-zerar']")
        self.viu(frase)

    def test_o_agrupar_por_com_um_nome_comprido(self):
        """O valor comprido termina em «…» dentro da linha: a grade não cresce com ele."""
        self.abrir(largura=320)
        self.assertEqual(self.pg.evaluate("""() => { const d = document.createElement('div'); d.style.width = '280px'; document.body.append(d);
            d.innerHTML = '<div class="agrupar"><button class="agrupar-l"><span>Agrupar por</span><span class="agrupar-val">· Um nome comprido demais para caber numa linha só do celular</span></button></div>';
            const b = d.querySelector('.agrupar-l').getBoundingClientRect().width, v = d.querySelector('.agrupar-val'); const r = [b <= 280.5, v.scrollWidth > v.clientWidth]; d.remove(); return r; }"""), [True, True])


class QuadroDoHomeAssistant2(Base):
    CASA = QuadroDoHomeAssistant.CASA.replace('<body style="margin:0">', '<body style="margin:0;height:3000px">').replace(
        'style="width:390px;height:800px;border:0"', 'style="width:390px;height:800px;border:0;margin-top:400px"')

    def test_caminho_antes_do_estado_e_a_pagina_em_volta(self):
        """O caminho que o painel manda antes de o estado chegar espera por ele e abre a tela; o caminho vazio e o mesmo de
        novo não fazem nada; com o foco no Procurar das Configurações, a página em volta volta para o começo (o tecladoCalmo)."""
        self.publicar_app()
        presos = []
        self.abrir(espera=None, antes=lambda pg: (pg.route("**/casa-falsa.html", lambda r: r.fulfill(body=self.CASA, content_type="text/html")),
                                                  pg.route("**/api/estado", lambda r: presos.append(r))))
        self.pg.goto(self.url + "casa-falsa.html")
        self.pg.wait_for_function("() => document.querySelector('#app').contentDocument && document.querySelector('#app').contentDocument.readyState === 'complete'")
        while not presos:
            self.pg.wait_for_timeout(50)
        mandar = lambda c: self.pg.evaluate("c => document.querySelector('#app').contentWindow.postMessage({type: 'home-assistant/properties', route: c}, '*')", c)
        mandar({"path": "/mais"})  # o estado ainda não chegou
        self.pg.wait_for_timeout(400)
        self.pg.unroute("**/api/estado")
        for r in presos:
            r.continue_()
        fr = self.pg.frame_locator("#app")
        fr.locator(".mais-menu").wait_for()
        mandar({})
        mandar({"path": "/mais"})
        self.pg.wait_for_timeout(200)
        self.assertEqual(fr.locator(".mais-menu").count(), 1, "continua no Mais")
        fr.locator('.mais-menu [data-a="opcoes"]').click()
        fr.locator("#busca-config").wait_for()
        self.pg.evaluate("window.scrollTo(0, 300)")
        app = next(f for f in self.pg.frames if f != self.pg.main_frame)
        app.focus("#busca-config")
        self.pg.wait_for_function("() => window.scrollY === 0")


class EditorDoQuadro(Base):
    SENSORES = {"sensores": [{"id": "sensor.sala_temp", "nome": "Temperatura da sala", "valor": "23 °C", "area": "Sala"},
                             {"id": "sensor.quarto_temp", "nome": "Temperatura do quarto", "valor": "21 °C", "area": "Quarto"},
                             {"id": "sensor.porta", "nome": "Porta da frente", "valor": "", "area": ""}],
                "automatico": [{"id": "sensor.ar_w", "nome": "Ar", "valor": "900 W", "area": "Sala"}, {"id": "sensor.tv_w", "nome": "TV", "valor": "80 W", "area": ""}]}

    def sensores(self, pg):
        def r(route):
            q = route.request.url
            j = dict(self.SENSORES)
            if "tipo=potencia" not in q:
                j.pop("automatico")
            if "q=nada" in q:
                j = {"sensores": []}
            route.fulfill(json=j)
        pg.route("**/api/quadro/sensores*", r)

    def test_novo_quadro_meus_sensores_e_apagar(self):
        """Mais › Quadros › Novo quadro: um pronto ou Meus sensores; sem o nome, o aviso e a borda vermelha; procurar e pôr
        sensores, tirar um, Cartões e 3 colunas; salvo, aparece na lista; aberto de novo, Apagar quadro."""
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        self.pg.click('[data-a="qd-modelo"][data-v="clima"]')
        self.assertEqual(self.pg.locator("#qd-nome").count(), 0, "um quadro pronto não tem o nome")
        self.pg.click("#qd-pronto > .dobra-campo")  # 1.158.0: a lista fechou com o escolhido; o título abre de novo
        self.pg.click('[data-a="qd-modelo"][data-v=""]')
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Dê um nome ao quadro.")
        self.assertEqual(self.pg.get_attribute("#qd-nome", "aria-invalid"), "true")
        self.pg.fill("#qd-nome", "Temperaturas")
        self.pg.fill("#qd-busca", "nada")
        self.pg.wait_for_selector("#qd-achados >> text=Nada com esse nome. Tente outra palavra.")
        self.pg.click('#qd-achados [data-a="busca-limpar"]')  # 1.158.0: o Limpar traz a lista de volta
        self.pg.wait_for_selector('[data-a="qd-por"][data-v="sensor.sala_temp"]')
        self.assertEqual(self.pg.input_value("#qd-busca"), "")
        self.pg.fill("#qd-busca", "temp")
        self.pg.wait_for_selector('[data-a="qd-por"][data-v="sensor.sala_temp"]')
        self.pg.click('[data-a="qd-por"][data-v="sensor.sala_temp"]')
        self.pg.click('[data-a="qd-por"][data-v="sensor.quarto_temp"]')
        self.pg.click('[data-a="qd-por"][data-v="sensor.porta"]')
        self.assertEqual(self.pg.locator(".qd-esc li").count(), 3)
        self.pg.click('.qd-esc li:last-child [data-a="qd-tirar"]')
        self.assertEqual(self.pg.locator(".qd-esc li").count(), 2)
        self.pg.click('[data-a="qd-estilo"][data-v="cartoes"]')
        self.assertEqual(self.pg.get_attribute('[data-a="qd-colunas"][data-v="2"]', "aria-checked"), "true", "Cartões começam com 2 colunas")
        self.pg.click('[data-a="qd-colunas"][data-v="3"]')
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Quadro salvo")
        self.pg.wait_for_selector("#janela", state="detached")
        q = next(l for l in S.ler_config()["quadro"]["listas"] if l["nome"] == "Temperaturas")
        self.assertEqual(([s["id"] for s in q["sensores"]], q.get("estilo"), q.get("colunas")), (["sensor.sala_temp", "sensor.quarto_temp"], "cartoes", 3))
        self.pg.click(f'[data-a="qd-editar"][data-v="{q["id"]}"]')
        # 1.97.4 (o dono: "apagar quadro fora do padrão lá na esquerda sem lable"): só a lixeira, à esquerda do Salvar, na mesma linha
        self.pg.wait_for_selector('#janela [data-a="dados-pedir"][data-v="qd-fim"]')
        pe = self.pg.evaluate("""(v) => { const b = document.querySelector(`#janela [data-a="dados-pedir"][data-v="${v}"]`), s = b.parentElement.lastElementChild;
            const rb = b.getBoundingClientRect(), rs = s.getBoundingClientRect();
            return [b.textContent.trim(), b.getAttribute('aria-label'), b.classList.contains('so-ic'), b.parentElement.classList.contains('pe-apagar'), s.dataset.a, Math.round(rb.top) === Math.round(rs.top) && rb.right < rs.left]; }""", "qd-fim")
        self.assertEqual(pe, ["", "Apagar quadro", True, True, "qd-salvar", True])
        self.pg.click('[data-a="dados-pedir"][data-v="qd-fim"]')
        self.pg.click('[data-a="qd-apagar"]')
        self.aviso("Quadro apagado")
        self.assertNotIn("Temperaturas", [l["nome"] for l in S.ler_config()["quadro"]["listas"]])

    def test_duas_telas_nos_quadros(self):
        """1.158.0: com o Novo quadro aberto numa tela, o quadro que outra tela criou, escondeu ou mudou de lugar fica: a tela
        manda só a mudança dela (antes ia a lista inteira que ela tinha, e o quadro do outro sumia)."""
        S.gravar_config({"quadros_on": True})
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.fill("#qd-nome", "Quadro da Ana")
        self.pg.click('[data-a="qd-por"][data-v="sensor.sala_temp"]')
        q = S.ler_config()["quadro"]  # a outra tela, no meio
        S.salvar_config({"quadro": dict(q, trocas=dict(q["trocas"], dir_cima=15), listas=[dict(l, ligada=l["ligada"] and l["id"] != "placar") for l in q["listas"]]
                                        + [{"id": "qbeto", "nome": "Quadro do Beto", "sensores": ["sensor.quarto_temp"]}])})
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Quadro salvo")
        q = S.ler_config()["quadro"]
        self.assertEqual([l["nome"] for l in q["listas"]][-2:], ["Quadro do Beto", "Quadro da Ana"])
        self.assertEqual((q["trocas"]["dir_cima"], next(l["ligada"] for l in q["listas"] if l["id"] == "placar")), (15, False))
        self.ve("#quadro-listas", "Quadro do Beto", "Quadro da Ana")
        # a chave de um quadro que a outra tela acabou de renomear: só a chave muda
        S.salvar_config({"quadro_mudar": {"lista": {"id": "qbeto", "nome": "Temperaturas", "sensores": ["sensor.quarto_temp"]}}})
        self.pg.click('[data-a="qd-lista"][data-v="qbeto"]')
        self.aviso("Fora do quadro")
        self.assertEqual({k: v for l in S.ler_config()["quadro"]["listas"] if l["id"] == "qbeto" for k, v in l.items() if k in ("nome", "ligada")}, {"nome": "Temperaturas", "ligada": False})

    def test_linhas_depois_de_cartoes_a_pergunta_e_o_teclado(self):
        """No Novo quadro: Linhas depois de Cartões volta a 1 coluna; o título de um campo fecha e abre pelo Enter e pelo
        Espaço; mudou e o Esc pergunta; o Esc de novo fecha só a pergunta e continua editando; o Descartar fecha."""
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        self.pg.click('[data-a="qd-modelo"][data-v=""]')
        self.pg.click('[data-a="qd-estilo"][data-v="cartoes"]')
        self.pg.click('[data-a="qd-estilo"][data-v="linhas"]')
        self.assertEqual(self.pg.get_attribute('[data-a="qd-colunas"][data-v="1"]', "aria-checked"), "true", "Linhas voltam a 1 coluna")
        titulo = '#janela .dobra-campo[data-campo]:not([data-sem-valor]) >> nth=1'
        fechado = "#janela .campo.fechado:not(#qd-pronto)"  # 1.158.0: O que mostrar fecha com o escolhido
        self.pg.locator(titulo).focus()
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector(fechado)
        self.pg.locator(titulo).focus()
        self.pg.keyboard.press(" ")
        self.pg.wait_for_selector(fechado, state="detached")
        self.pg.fill("#qd-nome", "Na varanda")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#sair")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#sair", state="detached")
        self.assertEqual(self.pg.input_value("#qd-nome"), "Na varanda", "continua editando")
        self.pg.keyboard.press("Escape")
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_selector("#janela", state="detached")

    def test_energia_automatica_ou_escolhida_e_sair_sem_salvar(self):
        """A Energia agora: Automático mostra os aparelhos da Energia do Home Assistant; Escolher começa com eles; mudou e fechou,
        a pergunta de salvar, e Descartar fecha sem mudar."""
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.click('[data-a="qd-editar"][data-v="energia"]')
        self.pg.wait_for_selector("text=Os aparelhos da Energia do Home Assistant")
        self.pg.click('[data-a="qd-modo"][data-v="escolher"]')
        self.assertEqual(self.pg.locator(".qd-esc li").count(), 2, "começa com os aparelhos de agora")
        self.pg.click('[data-a="qd-modo"][data-v="auto"]')
        self.assertEqual(self.pg.locator('[data-a="qd-tirar"]').count(), 0, "no Automático, sem o Tirar")
        self.pg.click('[data-a="qd-modo"][data-v="escolher"]')
        self.pg.click('.qd-esc li:first-child [data-a="qd-tirar"]')
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#sair")
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_selector("#janela", state="detached")
        self.assertEqual(next(l for l in S.ler_config()["quadro"]["listas"] if l["id"] == "energia")["sensores"], [], "descartado: continua no Automático")

    def test_1_158_o_alto_da_janela(self):
        """1.158.0: o alto das janelas é o dos outros apps (o título em 22 px, o ícone num quadrado de 32 px, a linha embaixo) e fica à
        vista ao rolar: o X e o Fechar tudo subiam com o conteúdo."""
        self.abrir(antes=self.sensores)
        self.quadros()
        for largura in (390, 1280):
            self.pg.set_viewport_size({"width": largura, "height": 700})
            self.pg.click('[data-aqui="qd-nova"]')
            self.pg.wait_for_selector("#qd-editor #qd-pronto")
            m = self.pg.evaluate("""() => { const j = document.querySelector('#janela .janela'), c = j.querySelector('.jn-cab'), b = (s) => c.querySelector(s).getBoundingClientRect();
                const antes = c.getBoundingClientRect(), J = j.getBoundingClientRect(); j.scrollTop = 400; const rolou = j.scrollTop, depois = c.getBoundingClientRect(), x = b('[data-a="janela-fechar"]');
                const noX = document.elementFromPoint(x.x + x.width / 2, x.y + x.height / 2);
                return { letra: getComputedStyle(c.querySelector('h2')).fontSize, icone: b('.rot-ic').width, linha: getComputedStyle(c).borderBottomWidth, rolou, topo: [antes.top - J.top, depois.top - J.top],
                  larg: Math.round(J.width - antes.width), noX: !!noX && !!noX.closest('[data-a="janela-fechar"]') }; }""")
            self.assertEqual((m["letra"], m["icone"], m["linha"]), ("22px", 32, "1px"), largura)
            self.assertGreater(m["rolou"], 0, "a janela rola")
            self.assertEqual([round(v) for v in m["topo"]], [0, 0], "encostado no alto, antes e depois de rolar")
            self.assertLessEqual(m["larg"], 20, "de ponta a ponta (menos a barra de rolagem)")
            self.assertTrue(m["noX"], "o X fica por cima do conteúdo que passa")
            self.pg.keyboard.press("Escape")
            self.pg.wait_for_selector("#janela", state="detached")

    def test_1_113_1_abrir_tudo_no_cabecalho_da_janela(self):
        """1.113.1 (o dono, com as duas linhas no alto de uma janela: "gostei da ideia 1, pode seguir"): no Novo quadro, o
        Fechar tudo e o Abrir tudo ficam no cabeçalho, logo antes do X, sem a linha fina embaixo do título."""
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        b = "#janela .jn-cab > .dobrar-tudo.dt-cab"
        self.pg.wait_for_selector(b + ":not([hidden])")
        self.assertEqual(self.pg.evaluate(f"document.querySelector({b!r}).nextElementSibling.dataset.a"), "janela-fechar", "antes do X")
        self.assertEqual(self.pg.locator("#janela .dobrar-linha").count(), 0, "sem a linha fina embaixo do cabeçalho")
        self.assertEqual(self.pg.get_attribute(b, "tabindex"), "-1")
        dl = f"getComputedStyle(document.querySelector({(b + ' .dt-l')!r})).display"
        self.assertEqual(self.pg.evaluate(dl), "none", "no celular, só o ícone")
        self.assertEqual(self.pg.get_attribute(b, "aria-label"), "Fechar tudo")
        self.pg.click(b)
        self.pg.wait_for_function(f"() => document.querySelector({b!r}).getAttribute('aria-label') === 'Abrir tudo'")
        self.pg.click(b)
        self.pg.wait_for_function(f"() => document.querySelector({b!r}).getAttribute('aria-label') === 'Fechar tudo'")
        self.pg.set_viewport_size({"width": 1280, "height": 844})
        self.pg.wait_for_function(f"() => {dl} !== 'none'")

    def test_novo_quadro_em_grupos_que_fecham_com_o_escolhido(self):
        """1.158.0: os quadros prontos do Novo quadro em grupos (Casa, Agenda, Dinheiro, Compras e Lazer), que fecham pelo
        nome, com a busca no alto; da busca, a seta para baixo vai ao resultado. Escolhido um, a lista fecha, a busca fica
        limpa e o resto da janela aparece (eram dezenas de opções numa lista só, antes do nome, do lugar e do Adicionar); o
        título abre de novo, e o olho deixa a lista aberta. Um quadro novo começa com a lista aberta."""
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        grupos = self.pg.evaluate("""[...document.querySelectorAll('#qd-pronto .rd-app')].map(g => [g.querySelector('.rd-app-h b').textContent, Number(g.querySelector('.rd-app-h small').textContent),
            [...g.querySelectorAll('[data-a="qd-modelo"]')].map(b => b.dataset.v)])""")
        self.assertEqual([g[0] for g in grupos], ["Casa", "Agenda", "Dinheiro", "Compras", "Lazer"])
        self.assertEqual([g[1] for g in grupos], [len(g[2]) for g in grupos], "quantos há em cada grupo")
        de = {v: g[0] for g in grupos for v in g[2]}
        self.assertEqual([de[v] for v in ("luzes", "tarefas", "agenda", "anotacoes", "faturas", "lista_compras", "garantias", "quero_ler")],
                         ["Casa", "Agenda", "Agenda", "Agenda", "Dinheiro", "Compras", "Compras", "Lazer"])
        vis = lambda: self.pg.evaluate("[...document.querySelectorAll('#qd-pronto [data-a=\"qd-modelo\"]')].filter(b => b.getClientRects().length).map(b => b.dataset.v)")  # noqa: E731
        self.pg.click('#qd-pronto .rd-app-h:has-text("Dinheiro")')
        self.pg.wait_for_selector('#qd-pronto .rd-app.fechado .rd-app-h:has-text("Dinheiro")')
        self.assertNotIn("faturas", vis(), "o grupo fecha pelo nome")
        self.pg.fill("#busca-modelos", "FATURAS")
        self.assertEqual(vis(), ["faturas"], "a busca acha também no grupo fechado")
        self.pg.fill("#busca-modelos", "nada disso")
        self.ve('[data-bq-vazio="modelos"]', "Nada com esse nome. Tente outra palavra.")
        self.pg.click('[data-bq-vazio="modelos"] .btn')
        self.assertGreater(len(vis()), 20)
        # da busca ao resultado pela seta; o Enter escolhe
        self.pg.fill("#busca-modelos", "faturas")
        self.pg.focus("#busca-modelos")
        self.pg.keyboard.press("ArrowDown")
        self.assertEqual(self.pg.evaluate("document.activeElement.dataset.v"), "faturas")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector("#qd-pronto.fechado")
        self.assertEqual(self.texto("#qd-pronto .fl-val"), "· Faturas do cartão")
        self.assertEqual(vis(), [])
        self.assertLess(self.pg.evaluate("(j => j.scrollHeight - j.clientHeight)(document.querySelector('#janela .janela'))"), 200, "o resto da janela à vista")
        self.pg.keyboard.press("Tab")
        self.pg.evaluate("window.CORRERIA_TESTE.render()")
        self.assertEqual(self.pg.evaluate("document.activeElement.innerText.trim()"), "Ver prévia", "o Tab segue pelo resto da janela, também se ela se desenha de novo")
        # o título abre de novo, com a busca limpa e a escolhida marcada; o olho escolhe e deixa a lista aberta
        self.pg.click("#qd-pronto > .dobra-campo")
        self.pg.wait_for_selector("#qd-pronto:not(.fechado) .rd-app")
        self.assertEqual((self.pg.input_value("#busca-modelos"), self.pg.locator("#qd-pronto .rd-pronta.on").get_attribute("data-v")), ("", "faturas"))
        self.assertEqual(self.pg.locator("#qd-editor .qd-ver-linha").count(), 0, "aberta, o olho de cada opção é o Ver prévia")
        self.pg.click('#qd-pronto [data-a="qd-ver"][data-v="luzes"]')
        self.pg.wait_for_selector("#qd-ver")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#qd-ver", state="detached")
        self.assertIn("luzes", vis(), "o olho deixa a lista aberta")
        self.pg.click('#qd-pronto [data-a="qd-modelo"][data-v=""]')
        self.pg.wait_for_selector("#qd-pronto.fechado")
        self.pg.fill("#qd-nome", "Temperaturas")
        self.pg.click('[data-a="qd-por"][data-v="sensor.sala_temp"]')
        self.pg.click('[data-a="qd-outro"]')
        self.aviso("Adicionado. Pode adicionar o próximo.")
        self.pg.wait_for_selector("#qd-pronto:not(.fechado) .rd-app")
        self.assertNotIn("#qd-pronto", self.pg.evaluate("localStorage.getItem('correria-campos') || ''"), "não fica guardado no aparelho")

    def test_trocar_a_cada_so_com_dois_a_vista_e_o_lugar_no_icone(self):
        """1.158.0: nos nove blocos, o Trocar a cada e o tempo aparecem só com dois quadros ou mais à vista (o de um app
        desligado não conta); sem nenhum quadro, só a frase. Os três da coluna do meio têm nomes mais claros, e o ícone de
        cada bloco marca o lugar dele."""
        import os
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        fora = [False]

        def mudar(e):
            if fora[0]:
                e["quadro"]["placar_off"] = True
        self.abrir(antes=lambda pg: (self.sensores(pg), self.trocar("**/api/estado", mudar, pg)))
        self.quadros()
        self.pg.wait_for_selector("#qd-esq_cima")
        self.assertEqual(self.pg.locator(".qd-bloco > .rot h2").all_inner_texts(),
                         ["Superior esquerdo", "Meio esquerdo", "Inferior esquerdo", "No alto, no meio", "Centro", "Embaixo, no meio", "Superior direito", "Meio direito", "Inferior direito"])
        self.assertEqual(self.pg.evaluate("new Set([...document.querySelectorAll('.qd-bloco > .rot .rot-ic')].map(x => x.innerHTML)).size"), 9, "um desenho para cada lugar")
        bloco = lambda b: self.pg.evaluate("""b => { const c = document.getElementById('qd-' + b), v = c.querySelector('.qd-vis');
            return [v ? v.textContent.trim() : null, !!c.querySelector('[data-a="qd-tempo"]')]; }""", b)  # noqa: E731
        self.assertEqual(bloco("esq_baixo"), ["3 de 3 à vista · 1 min", True])
        self.assertEqual(bloco("esq_cima"), ["1 de 1 à vista", False])
        self.assertEqual(bloco("dir_meio"), [None, False])
        self.assertEqual(self.texto("#qd-dir_meio .qd-bloco-corpo"), "Nenhum quadro aqui.")
        for i, v in enumerate(("tempo", "energia")):
            self.pg.click(f'[data-a="qd-lista"][data-v="{v}"]')
            self.pg.wait_for_selector(f'[data-a="qd-lista"][data-v="{v}"][aria-checked="false"]')
            self.assertEqual(bloco("esq_baixo"), [["2 de 3 à vista · 1 min", True], ["1 de 3 à vista", False]][i])
        # o quadro de um app desligado não aparece: não conta
        q = S.ler_config()["quadro"]
        S.salvar_config({"quadro": dict(q, listas=[dict(l, bloco="esq_cima") if l["id"] == "placar" else l for l in q["listas"]])})
        self.recarregar()
        self.quadros()
        self.pg.wait_for_selector('#qd-esq_cima [data-qd="placar"]')
        self.assertEqual(bloco("esq_cima"), ["2 de 2 à vista · 1 min", True])
        fora[0] = True
        self.recarregar()
        self.quadros()
        self.pg.wait_for_selector('#qd-esq_cima [data-qd="placar"] .qd-porque')
        self.assertEqual(bloco("esq_cima"), ["1 de 2 à vista", False])
        self.pg.click('[data-a="qd-editar"][data-v="aseguir"]')
        self.pg.wait_for_selector("#qd-onde .chip")
        self.assertEqual(self.pg.evaluate("new Set([...document.querySelectorAll('#qd-onde .chip svg')].map(x => x.innerHTML)).size"), 9, "o mesmo desenho na escolha do bloco")

    def test_1_93_procurar_nos_quadros(self):
        """1.93.0 (o dono, com o print dos Quadros: "criar campo de busca aqui"): o Procurar filtra os quadros pelo nome, e o
        bloco fechado com o que casa abre enquanto se procura."""
        import os
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.wait_for_selector("#busca-quadros")
        bloco = self.pg.evaluate("document.querySelector('[data-qd=\"placar\"]').closest('.qd-bloco').id")
        self.pg.click(f'#{bloco} > .rot')
        self.pg.wait_for_selector(f"#{bloco}.fechada")
        self.assertFalse(self.pg.is_visible('[data-qd="placar"]'), "fechado")
        self.pg.fill("#busca-quadros", "PLACAR")
        vis = self.pg.evaluate("[...document.querySelectorAll('.qd-lista')].filter(x => x.offsetParent).map(x => x.dataset.qd)")
        self.assertEqual(vis, ["placar"])
        blocos = self.pg.evaluate("[...document.querySelectorAll('.qd-bloco')].filter(x => x.offsetParent).map(x => x.id)")
        self.assertEqual(blocos, [bloco], "só o bloco dele, aberto enquanto se procura")
        self.assertFalse(self.pg.is_visible(f"#{bloco} .qd-bloco-corpo > .campo"), "procurando, só os quadros")
        self.pg.fill("#busca-quadros", "nada disso")
        self.ve('[data-bq-vazio="quadros"]', "Nada com esse nome. Tente outra palavra.")
        self.pg.click('[data-bq-vazio="quadros"] .btn:has-text("Limpar")')  # 1.158.0: o Limpar embaixo da frase
        self.assertEqual(self.pg.input_value("#busca-quadros"), "")
        self.assertFalse(self.pg.is_visible('[data-qd="placar"]'), "sem a busca, o bloco volta fechado")
        self.pg.click(f'#{bloco} > .rot')
        self.pg.wait_for_selector(f"#{bloco}:not(.fechada)")

    def test_blocos_da_tela_cheia(self):
        """Com a Tela cheia e o Quadro no painel, os nove blocos: fechar um pelo título, o tempo de troca (um dos botões ou o
        Outro, de 5 a 3600 segundos), um bloco sem nenhum quadro, o Placar compacto, o bloco de cada quadro e o Mostrar."""
        import os
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.abrir(antes=self.sensores)
        self.quadros()
        self.pg.wait_for_selector("#qd-esq_cima")
        self.ve("#qd-dir_baixo", "Nenhum quadro aqui.")  # 1.84.0: o Acontecendo agora começa no do meio
        self.pg.click('#qd-dir_meio > .rot')
        self.pg.wait_for_selector("#qd-dir_meio.fechada")
        self.pg.click('#qd-esq_baixo [data-a="qd-tempo"][data-v="30"]')
        self.aviso("Salvo")
        self.pg.click('#qd-esq_baixo [data-a="qd-tempo-outro"]')
        self.pg.fill("#qd-outro-esq_baixo", "2")
        self.pg.click('[data-a="qd-tempo-salvar"][data-b="esq_baixo"]')
        self.aviso("Escolha de 5 a 3600 segundos.")
        self.pg.fill("#qd-outro-esq_baixo", "90")
        self.pg.click('[data-a="qd-tempo-salvar"][data-b="esq_baixo"]')
        self.aviso("Troca a cada 1 min 30 s")
        self.ve("#qd-esq_baixo", "1 min 30 s")
        self.pg.click('[data-a="qd-lista"][data-v="tempo"]')
        self.aviso("Fora do quadro")
        self.pg.click('[data-a="qd-editar"][data-v="placar"]')
        self.pg.click('[data-a="qd-tamanho"][data-v="compacto"]')
        self.pg.click('[data-a="qd-bloco"][data-v="dir_baixo"]')
        self.pg.click('[data-a="qd-salvar"]')
        self.aviso("Quadro salvo")
        p = next(l for l in S.ler_config()["quadro"]["listas"] if l["id"] == "placar")
        self.assertEqual((p.get("tamanho"), p["bloco"]), ("compacto", "dir_baixo"))
        self.pg.click('[data-a="qd-editar"][data-v="aseguir"]')
        self.pg.wait_for_selector("#qd-onde")
        self.assertEqual(self.pg.locator("#qd-estilo").count(), 0, "um fixo da CronologIA não tem o Como mostrar")
        self.pg.click('[data-a="janela-fechar"]')
        self.pg.wait_for_selector("#janela", state="detached")


def etapa(n, total=3):
    return {"nome": "Ronda da casa", "onde": "", "grupo": "Tarefas", "etapa": "Arrumar", "n": n, "total": total}


CONVERSA = {"pessoa": "Ana", "ola": "Ana", "conversa": "c1", "ronda": {"ativa": etapa(1), "feitos": []}, "mensagens": [
    {"papel": "eu", "texto": "A nota", "anexo": "nota.pdf"},
    {"papel": "ia", "texto": "Li o arquivo.", "arquivo": "nota.pdf", "app": "GerencIA"},
    {"papel": "eu", "texto": "Ronda", "ronda": True},
    {"papel": "ia", "texto": "Na sala, *tudo certo*?\n\n- um\n- dois", "abrir": {"texto": "Abrir o InventarIA", "href": "/app/abc_inventario/comodo/Sala"}},
    {"papel": "ia", "texto": "Um link que não é de um app.", "abrir": {"href": "javascript:alert(1)"}},
    {"papel": "ia", "texto": "Feito!", "desfazer": True, "em": AGORA, "outros": [{"app": "inventario", "nome": "InventarIA"}]},
]}


class Conversa(Base):
    def test_o_que_chega_na_conversa(self):
        """A conversa com o arquivo lido (sem a miniatura, o clipe), o link do app da etapa (só /app/<slug>), o Desfazer, o
        «Era para outro app?» e a faixa da ronda; o pedido que falha devolve o texto à caixa; a ronda anda, volta e sai."""
        # o Desfazer vale por 10 minutos: o «Feito!» com a hora de agora, não a da importação (a suíte toda passa de 10 minutos)
        CONVERSA["mensagens"][-1]["em"] = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
        self.publicar_app()
        respostas = []

        def post_conversa(r):
            corpo = json.loads(r.post_data)
            respostas.append(corpo)
            if corpo.get("desfazer"):
                return "Não deu para desfazer agora."
            return {"mensagens": CONVERSA["mensagens"][:2] + [{"papel": "eu", "texto": corpo["texto"]}, {"papel": "ia", "texto": "Mandei para o InventarIA."}], "conversa": "c1", "ronda": {"ativa": etapa(1)}}

        def post_ronda(r):
            corpo = json.loads(r.post_data)
            respostas.append(corpo)
            if corpo["acao"] == "voltar":
                return "A ronda não volta agora."
            ativa = None if corpo["acao"] == "sair" else etapa(3)
            return {"mensagens": [{"papel": "ia", "texto": f"Ronda: {corpo['acao']}"}], "conversa": "c1", "ronda": {"ativa": ativa, "feitos": ["Sala"]}}

        def antes(pg):
            self.trocar("**/api/estado", lambda e: e.update(rondas={**(e.get("rondas") or {}), "ligado": True, "atrasados": ["Sala", "Quarto"]}), pg)
            self.api("**/api/conversa", get=CONVERSA, post=post_conversa, pg=pg)
            self.api("**/api/ronda", post=post_ronda, pg=pg)
        self.abrir(antes=antes)
        self.pg.wait_for_selector(".ch-leu")
        self.assertEqual(self.pg.locator(".ch-leu img").count(), 0, "sem a miniatura, o clipe")
        self.ve(".ch-leu", "nota.pdf")
        self.assertEqual(self.pg.locator(".ch-abrir").count(), 1, "só o link de um app")
        self.assertEqual(self.pg.get_attribute(".ch-abrir", "href"), "/app/abc_inventario/comodo/Sala")
        self.ve(".ch-outros", "Era para outro app?", "InventarIA")
        self.assertEqual(self.pg.get_attribute('.cab-bts [data-a="rondas"]', "aria-label"), "Roteiros: 2 rondas atrasadas")
        self.ve(".ch-ronda", "casa", "Tarefas: Arrumar")
        self.assertTrue(self.pg.is_disabled('[data-a="ronda-voltar"]'), "na primeira etapa, sem o Voltar")
        self.pg.click('[data-a="ch-desfazer"]')
        self.viu("Não deu para desfazer agora.")
        self.assertEqual(self.pg.input_value("#ch-txt"), "Desfazer", "o pedido que falhou volta para a caixa")
        self.pg.fill("#ch-txt", "")
        self.pg.click('.ch-outros [data-a="ch-para"]')
        self.pg.wait_for_selector("text=Mandei para o InventarIA.")
        self.assertTrue(respostas[-1].pop("pedido"), "1.160.2: com o número, a resposta que se perde no caminho não dobra a mensagem")
        self.assertEqual(respostas[-1], {"texto": "É para o InventarIA.", "para": "inventario"})
        self.pg.click('[data-a="ronda-proxima"]')
        self.pg.wait_for_selector('[data-a="ronda-proxima"]:has-text("Concluir")')
        self.pg.click('[data-a="ronda-voltar"]')
        self.viu("A ronda não volta agora.")
        self.pg.click('[data-a="ronda-sair"]')
        self.pg.wait_for_selector(".ch-ronda", state="detached")
        self.assertEqual(respostas[-1]["acao"], "sair")

    def test_anexo_que_nao_e_foto_e_app_que_so_guarda_foto(self):
        """Um app que só guarda fotos: a conversa vazia diz «ou mande uma foto»; um PDF anexado aparece com o clipe e sai
        no X."""
        def antes(pg):
            self.trocar("**/api/estado", lambda e: e.update(apps=[{"app": "resolvia", "nome": "ResolvIA", "assunto": "tarefas", "ferramentas": True, "guarda": ["image/jpeg"]}]), pg)
            self.api("**/api/conversa", get={"mensagens": [], "pessoa": "Ana", "ola": "", "conversa": None}, pg=pg)
        self.abrir(antes=antes)
        self.pg.wait_for_selector(".ch-vazio")
        self.ve(".ch-vazio", "ou mande uma foto.")
        self.pg.click('[data-a="ch-menu"]')
        self.pg.set_input_files("#ch-arquivo", files=[{"name": "conta.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 inventado"}])
        self.pg.wait_for_selector(".ch-prev")
        self.assertEqual(self.pg.locator(".ch-prev img").count(), 0, "um PDF não tem a imagem")
        self.ve(".ch-prev", "conta.pdf")
        self.pg.click('[data-a="ch-anexo-rm"]')
        self.pg.wait_for_selector(".ch-prev", state="detached")


RONDAS = {"ativa": None, "feitos": [], "ultimas": {}, "prazos": {"casa": 3},
          "ultimas_de": {"casa": {"Sala": 0, "Quarto": 5, "Cozinha": None}, "compras": {"": 0}},
          "atrasados": ["Quarto"], "atrasados_de": [{"ronda": "casa", "onde": "Quarto"}],
          "rondas": [{"id": "casa", "nome": "Ronda da casa", "resumo": "Os cômodos, um por um", "onde": ["Sala", "Quarto", "Cozinha"],
                      "etapas": [{"grupo": "Tarefas", "titulo": "Arrumar"}, {"grupo": "Itens", "titulo": "Novo"}]},
                     {"id": "compras", "nome": "Compras", "sem_onde": True, "etapas": [{"grupo": "Compras", "titulo": "Mercado"}]},
                     {"id": "livre", "nome": "Ronda livre", "livre": True, "etapas": [{"grupo": "Livre", "titulo": "Uma"}]}],
          "sem_resposta": ["ResolvIA", "EconomIA"],
          "aviso": {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": False, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": False}]}}


class Rondas(Base):
    def antes_rondas(self, pg, rondas=RONDAS, estado=None, resumo=None):
        def mudar(e):
            e["rondas"] = {**(e.get("rondas") or {}), "ligado": True, "escolha": True, **(estado or {})}
            if resumo:
                e["resumo"] = resumo
        self.trocar("**/api/estado", mudar, pg)
        self.api("**/api/rondas", get=rondas, pg=pg)

    def test_escolha_da_ronda(self):
        """A escolha: os apps que não responderam (e o Tentar de novo), a busca com mais de três escolhas, o cômodo feito hoje,
        o atrasado, o nunca feito, a ronda sem cômodo feita hoje (Fazer de novo) e a livre, que pede o cômodo escrito."""
        self.publicar_app()
        comecou = []

        def ronda(r):
            comecou.append(json.loads(r.post_data))
            return {"mensagens": [{"papel": "ia", "texto": "Começou."}], "conversa": "c1", "ronda": {"ativa": etapa(1, 1)}}
        self.abrir(antes=lambda pg: (self.antes_rondas(pg), self.api("**/api/ronda", post=ronda, pg=pg)))
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.pg.wait_for_selector(".ch-ronda-esc")
        self.ve(".ronda-mudos", "ResolvIA e EconomIA não responderam agora")
        self.ve('[data-a="ronda-ir"][data-onde="Sala"]', "feita hoje")
        self.assertIn("feito", self.pg.get_attribute('[data-a="ronda-ir"][data-onde="Sala"]', "class"))
        self.ve('[data-a="ronda-ir"][data-onde="Quarto"]', "feita há 5 dias")
        self.assertIn("atrasado", self.pg.get_attribute('[data-a="ronda-ir"][data-onde="Quarto"]', "class"))
        self.ve('[data-a="ronda-ir"][data-onde="Cozinha"]', "nunca feita")
        self.ve('[data-a="ronda-ir"][data-v="compras"]', "Fazer de novo", "feita hoje")
        self.pg.fill("#busca-escolha", "quarto")
        self.assertTrue(self.pg.is_hidden('[data-a="ronda-ir"][data-onde="Sala"]'))
        self.pg.click('[data-a="busca-limpar"][data-v="escolha"]')
        self.pg.click('[data-a="rondas-de-novo"]')
        self.pg.wait_for_selector(".ronda-mudos")
        self.pg.click('[data-a="ronda-ir"][data-v="livre"]')
        self.viu("Escreva o cômodo.")
        self.pg.fill("#ch-ronda-onde", "Varanda")
        self.pg.click('[data-a="ronda-ir"][data-v="livre"]')
        self.pg.wait_for_selector("text=Começou.")
        self.assertTrue(comecou[-1].pop("pedido"), "1.160.2: com o número, a ronda não pula etapa")
        self.assertEqual(comecou[-1], {"acao": "iniciar", "ronda": "livre", "onde": "Varanda"})
        self.ve(".ch-ronda", "Concluir")

    def test_escolha_que_falha_e_ronda_que_nao_comeca(self):
        """A lista das rondas que não vem: o porquê e o Tentar de novo (1.158.0: a tela ficava só com o título); a ronda que não
        começa: o aviso e a conversa como estava."""
        self.publicar_app()
        self.abrir(antes=lambda pg: (self.antes_rondas(pg, rondas="Sem as rondas agora."), self.api("**/api/ronda", post="A ronda não começou.", pg=pg)))
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.ve("#app .card", "Não consegui abrir as rondas. Sem as rondas agora.", "Tentar de novo")
        self.pg.unroute("**/api/rondas")
        self.api("**/api/rondas", get=RONDAS)
        self.pg.click('[data-a="voltar"]')
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.pg.click('[data-a="ronda-ir"][data-v="compras"]')
        self.viu("A ronda não começou.")
        self.assertEqual(self.pg.locator(".ch-msg.ronda").count(), 0, "a etapa que não começou sai da conversa")

    def test_aviso_e_quem_recebe(self):
        """Configurações › Opções › Rondas com o aviso no celular: o horário, quem recebe (ninguém com celular: o Testar fica
        desligado, com o porquê), as últimas rondas (a de uma ronda que saiu diz o id); o Resumo do dia com o seu quem recebe;
        e as respostas do Home Assistant: o erro e nenhuma pessoa."""
        self.publicar_app()
        hist = [{"ronda": "casa", "onde": "", "em": AGORA, "pessoa": "Ana"}, {"ronda": "sumiu", "onde": "", "em": AGORA}]
        estado = {"celular": True, "hora": "09:00", "para": ["person.beto"], "prazos": {}, "historico": hist}

        def antes(pg):
            self.antes_rondas(pg, estado=estado, resumo={"dia": True, "semana": False, "hora": "07:00", "para": []})
            self.api("**/api/ronda/testar", post="Sem o celular.", pg=pg)
            self.api("**/api/resumo/testar", post={"ok": True}, pg=pg)
        self.abrir(antes=antes)
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#ronda-aviso .quem-p")
        self.ve("#ronda-aviso", "Sem celular para Beto")
        self.assertEqual(self.pg.text_content("#ronda-aviso .op-porque"), "Nenhum celular ligado a você no Home Assistant.", "1.137.0: o porquê na tela")
        self.assertIsNone(self.pg.get_attribute("#ronda-aviso .op-testar", "title"))
        self.assertTrue(self.pg.is_disabled("#ronda-aviso .op-testar"))
        self.assertIn("sumiu", self.pg.text_content(".ronda-ult"), "uma ronda que saiu: o id")
        self.assertNotIn("Escolha quem recebe", self.pg.text_content("#resumo-aviso"))
        self.pg.click('#resumo-aviso [data-a="resumo-pessoa"][data-v="person.ana"]')
        for _ in range(30):  # o servidor grava
            if S.ler_config().get("resumo_para"):
                break
            self.pg.wait_for_timeout(100)
        self.assertEqual(S.ler_config().get("resumo_para"), ["person.ana"])
        self.pg.unroute("**/api/rondas")
        self.api("**/api/rondas", get={**RONDAS, "aviso": {"erro": "O Home Assistant não respondeu."}})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#ronda-aviso >> text=O Home Assistant não respondeu.")
        self.pg.unroute("**/api/rondas")
        self.api("**/api/rondas", get={**RONDAS, "aviso": {"pessoas": []}})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#ronda-aviso >> text=Nenhuma pessoa da casa no Home Assistant.")

    def test_prazo_de_cada_ronda(self):
        """Mais › Rondas: o prazo fora dos botões abre no Outro, com o número; um número fora de 1 a 365 é recusado; o Outro
        de novo; e a chave do aviso desliga e liga de novo com o prazo de antes."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(antes=lambda pg: self.api("**/api/rondas", get=RONDAS, pg=pg))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-casa")
        self.carregou("api/rondas", "api/rondas/editor")  # o editor chega depois e desenha a tela de novo: o «400» se perdia
        self.assertEqual(self.pg.input_value("#ronda-outro-casa"), "3", "3 dias: no Outro")
        self.pg.fill("#ronda-outro-casa", "400")
        self.pg.click('[data-a="ronda-outro"][data-r="casa"]')
        self.viu("Escreva de 1 a 365 dias.")
        self.pg.fill("#ronda-outro-casa", "20")
        self.pg.click('[data-a="ronda-outro"][data-r="casa"]')
        self.viu("Aviso depois de 20 dias sem ronda")

    def test_1_158_lembrar_da_ronda(self):
        """1.158.0: a chave no pé do cartão diz o que faz: «Lembrar de cada cômodo» (a ronda por cômodo) ou «Lembrar desta
        ronda», com o sino e a frase; «Avisar sem esta ronda» parecia o contrário."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(antes=lambda pg: self.api("**/api/rondas", get=RONDAS, pg=pg))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-casa")
        pe = """id => { const l = document.querySelector('#ronda-' + id + ' .ronda-av'), s = l.querySelector('.sw');
            return [l.querySelector('b').innerText.trim(), l.querySelector('span:not(.sw)').innerText.trim(), s.getAttribute('aria-label'), l.querySelector('svg').innerHTML.includes('M6 8a6 6 0 0 1 12 0')]; }"""
        self.assertEqual(self.pg.evaluate(pe, "casa"), ["Lembrar de cada cômodo", "Avisa quando passa do prazo.", "Lembrar de cada cômodo", True])
        self.assertEqual(self.pg.evaluate(pe, "compras"), ["Lembrar desta ronda", "Avisa quando passa do prazo.", "Lembrar desta ronda", True])

    def test_rondas_no_padrao(self):
        """1.153.0 (a skill padroes-tela; o dono: "é raio de fonte que uma hora tá de um tamanho, do nada no botão de baixo
        de outro"): o botão de escolha dos dias em 500 14px, borda de 1,5 px e 50 px (600 o marcado); o Outro é o campo de
        texto do app (50 px, 16px), sem as setas do navegador, e o que não é número sai ao digitar; 18 px entre um campo e
        outro."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(antes=lambda pg: self.api("**/api/rondas", get=RONDAS, pg=pg))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-casa")
        self.carregou("api/rondas", "api/rondas/editor")
        self.pg.wait_for_selector("#ronda-outro-casa")
        med = """s => { const e = document.querySelector(s), c = getComputedStyle(e);
            return [c.fontSize, c.fontWeight, c.borderTopWidth, Math.round(e.getBoundingClientRect().height), c.textTransform]; }"""
        # a borda de 1,5 px: o Chromium arredonda conforme a tela, então vale a do campo do app (.inp, também 1,5 px)
        borda = self.pg.evaluate("() => getComputedStyle(document.querySelector('#ronda-outro-casa')).borderTopWidth")
        self.assertEqual(self.pg.evaluate(med, "#ronda-casa .chips-tempo .chip:not(.on)"), ["14px", "500", borda, 50, "none"])
        self.assertEqual(self.pg.evaluate(med, "#ronda-casa .chips-tempo .chip.on")[:2], ["14px", "600"])
        campo = self.pg.evaluate("""() => { const e = document.querySelector('#ronda-outro-casa'), c = getComputedStyle(e);
            return [e.type, e.inputMode, c.fontSize, Math.round(e.getBoundingClientRect().height)]; }""")
        self.assertEqual(campo, ["text", "numeric", "16px", 50])
        self.pg.fill("#ronda-outro-casa", "")
        self.pg.type("#ronda-outro-casa", "2a0")
        self.assertEqual(self.pg.input_value("#ronda-outro-casa"), "20", "o que não é número sai ao digitar")
        regra = """() => { for (const f of document.styleSheets) { let rs; try { rs = f.cssRules; } catch (e) { continue; }
            for (const r of rs) if (r.selectorText === '.campo') return r.style.marginBottom; } return null; }"""
        self.assertEqual(self.pg.evaluate(regra), "18px", "18 px entre um campo e outro")


def editor(avancado=True):
    etapa_ = lambda de, app, grupo, titulo, pergunta, ligada=True, **kw: {"de": de, "app": app, "nome_app": app, "grupo": grupo, "titulo": titulo, "pergunta": pergunta, "le": True, "ligada": ligada, **kw}
    return {"avancado": avancado, "comodos": ["Sala", "Quarto", "Quarto de hóspedes"], "max": {"etapas": 3, "pergunta": 120, "pedido": 400, "quando": 160},
            "rondas": [{"id": "casa", "nome": "Ronda da casa", "resumo": "Os cômodos", "onde": True, "minha": False, "mudada": True, "etapas": [
                dict(etapa_("casa.arrumar", "ResolvIA", "Tarefas", "Arrumar", "Algo para arrumar?"), id="e1", quando="", pedido=""),
                dict(etapa_("casa.velha", "EconomIA", "Compras", "Mercado", "Falta algo?", ligada=False), id="e2", quando="", pedido="")]}],
            "catalogo": [etapa_("casa.arrumar", "ResolvIA", "Tarefas", "Arrumar", "Algo para arrumar?"),
                         etapa_("mais.luzes", "Casa", "Luzes", "Acesas", "Alguma luz ficou acesa?"),
                         etapa_("mais.tempo", "Casa", "Tempo", "Hoje", "Vai chover hoje?"),
                         etapa_("mais.fora", "MemorIA", "Notas", "Velhas", "Alguma nota velha?", ligada=False)],
            "leituras": [{"id": "resolvia_tarefas", "nome_app": "ResolvIA", "titulo": "Tarefas"}]}


class EditorDaRonda(Base):
    def test_editar_uma_ronda_mudada(self):
        """Mais › Rondas › Editar: a etapa de um app desligado fica guardada sem aparecer; Por cômodo abre o Quando perguntar,
        que diz o que entendeu (só, não, nenhum cômodo); o Adicionar etapa põe e tira (até o máximo), um grupo fecha pelo
        nome, a Etapa livre do modo avançado entra; o Salvar recusa sem nome e mostra o erro do servidor em cima dele; a
        ronda mudada volta ao original."""
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        salvos = []

        def post(r):
            corpo = json.loads(r.post_data)
            salvos.append(corpo)
            if corpo["acao"] == "salvar" and len([x for x in salvos if x["acao"] == "salvar"]) == 1:
                return "Cada etapa precisa de uma pergunta."
            return editor()
        self.abrir(antes=lambda pg: (self.api("**/api/rondas", get=RONDAS, pg=pg), self.api("**/api/rondas/editor", get=editor(), post=post, pg=pg)))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.click('[data-a="rd-editar"][data-v="casa"]')
        self.pg.wait_for_selector("#janela #rd-etapas")
        self.assertEqual(self.pg.locator("#janela .rd-etapa").count(), 1, "a etapa do app desligado não aparece")
        self.pg.click("#rd-e-0")
        self.assertEqual(self.pg.locator("#janela [data-rd-q]").count(), 1, "Por cômodo: o Quando perguntar")
        self.pg.fill("#rd-q-0", "não perguntar no quarto de hóspedes")
        self.assertEqual(self.texto('[data-rd-diz="0"]'), "Não pergunta em: Quarto de hóspedes.")
        self.pg.fill("#rd-q-0", "só na sala")
        self.assertEqual(self.texto('[data-rd-diz="0"]'), "Só pergunta em: Sala.")
        self.pg.fill("#rd-q-0", "na varanda")
        self.assertEqual(self.texto('[data-rd-diz="0"]'), "Nenhum cômodo reconhecido.")
        self.pg.fill("#rd-l-0", "Conte as tarefas de arrumar")
        self.pg.click('#janela [data-a="rd-onde"]')
        self.assertEqual(self.pg.locator("#janela [data-rd-q]").count(), 0, "sem cômodo, sem o Quando perguntar")
        self.pg.click('#janela [data-a="rd-abrir-add"]')
        self.pg.click('#janela [data-a="rd-add"][data-v="mais.luzes"]')
        self.viu("Etapa adicionada")
        self.pg.click('#janela [data-a="rd-add"][data-v="mais.tempo"]')
        self.viu("Uma ronda tem até 3 etapas.")
        self.pg.click('#janela [data-a="rd-add"][data-v="mais.luzes"]')
        self.viu("Etapa tirada")
        self.pg.click('#janela [data-a="rd-app-dobra"][data-v="Casa"]')
        self.pg.wait_for_selector('#janela .rd-app.fechado')
        self.pg.click('#janela [data-a="rd-add-livre"]')
        self.assertEqual(self.pg.locator("#janela .rd-etapa").count(), 2, "a etapa livre entrou")
        self.pg.click('#janela .rd-etapa:last-child [data-a="rd-tira"]')
        self.assertEqual(self.pg.locator("#janela .rd-etapa").count(), 1)
        self.pg.fill("#rd-nome", "")
        self.pg.click('#janela [data-a="rd-salvar"]')
        self.viu("Dê um nome à ronda.")
        self.assertEqual(self.pg.get_attribute("#rd-nome", "aria-invalid"), "true")
        self.pg.fill("#rd-nome", "Ronda da casa toda")
        self.pg.click('#janela [data-a="rd-salvar"]')
        self.pg.wait_for_selector("#janela .rd-erro")
        self.ve("#janela .rd-erro", "Cada etapa precisa de uma pergunta.")
        self.assertEqual(salvos[-1]["ronda"]["etapas"][0]["pedido"], "Conte as tarefas de arrumar")
        self.assertEqual(len(salvos[-1]["ronda"]["etapas"]), 2, "a etapa escondida vai junto")
        self.pg.click('#janela [data-a="rd-salvar"]')
        self.viu("Ronda salva")
        self.pg.wait_for_selector("#janela", state="detached")
        self.pg.click('[data-a="rd-editar"][data-v="casa"]')
        self.pg.click('#janela [data-a="dados-pedir"][data-v="rd-fim"]')
        self.ve("#janela .dados-conf", "Voltar esta ronda ao que era?")
        self.pg.click('#janela [data-a="rd-apagar"]')
        self.viu("Ronda como era")
        self.assertEqual(salvos[-1], {"acao": "restaurar", "id": "casa"})

    def test_1_158_cada_etapa_numa_linha_que_abre(self):
        """1.158.0: o roteiro inteiro à vista. Cada etapa é uma linha, com o ícone do app dela na cor do app, o nome, a pergunta e
        o que o Quando perguntar quer dizer; o toque abre os campos, e o Abrir tudo, ao lado do Procurar, abre todas. A etapa
        livre nasce aberta, e a que o Salvar recusa abre sozinha, com o campo marcado."""
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        ed = editor()
        ed["max"]["etapas"] = 9
        ed["rondas"][0]["etapas"] = [dict(x, id=f"e{i}", quando="não perguntar no quarto" if i == 1 else "", pedido="") for i, x in enumerate(ed["catalogo"][:3])]
        respostas = ["Escreva a pergunta de cada etapa.", "Em «Quando perguntar» de Hoje, escreva o nome de um cômodo como está no InventarIA."]
        self.abrir(antes=lambda pg: (self.api("**/api/rondas", get=RONDAS, pg=pg),
                                     self.api("**/api/rondas/editor", get=ed, post=lambda r: respostas.pop(0) if respostas else ed, pg=pg)))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.click('[data-a="rd-editar"][data-v="casa"]')
        self.pg.wait_for_selector("#janela .rd-etapa")
        linhas = lambda: [t.split("\n") for t in self.pg.locator("#rd-etapas .rd-cab > button[aria-expanded] > span:not(.dobra-ic)").all_inner_texts()]
        self.assertEqual(linhas(), [["ResolvIA · Tarefas: Arrumar", "Algo para arrumar?"], ["Casa · Luzes: Acesas", "Alguma luz ficou acesa?", "Não pergunta em: Quarto."],
                                    ["Casa · Tempo: Hoje", "Vai chover hoje?"]])
        self.assertEqual(self.pg.locator("#rd-etapas textarea").count(), 0, "os campos só na etapa aberta")
        self.assertEqual([x for x in self.pg.evaluate("[...document.querySelectorAll('.rd-etapa')].map(x => Math.round(x.getBoundingClientRect().height))") if x > 100], [])
        # o ícone de cada app, na cor do app, igual ao do Adicionar etapa
        icone = "s => [...document.querySelectorAll(s)].map(x => [x.innerHTML, getComputedStyle(x).color])"
        a, b, c = self.pg.evaluate(icone, "#rd-etapas .rd-cab > button[aria-expanded] > svg")
        self.assertEqual((b, a == b), (c, False), "as duas da casa com o mesmo; a do ResolvIA, com o dele")
        self.assertEqual({x[1] for x in (a, b, c)}, set(self.pg.evaluate("[getComputedStyle(document.querySelector('#rd-etapas .rot-ic')).color]")))
        self.pg.click('#janela [data-a="rd-abrir-add"]')
        self.assertEqual([x[0] for x in self.pg.evaluate(icone, "#rd-catalogo .rd-app-h:not([data-v=' livre']) .rd-app-ic svg")], [a[0], b[0]])
        # abre, muda e fecha: a linha diz a pergunta de agora; o teclado fica na linha
        self.pg.click("#rd-e-0")
        self.assertEqual(self.pg.get_attribute("#rd-e-0", "aria-expanded"), "true")
        self.assertEqual(linhas()[0], ["ResolvIA · Tarefas: Arrumar"], "aberta, a pergunta está no campo")
        self.pg.fill("#rd-p-0", "Tem algo novo para arrumar?")
        self.pg.click("#rd-e-0")
        self.assertEqual(linhas()[0], ["ResolvIA · Tarefas: Arrumar", "Tem algo novo para arrumar?"])
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "rd-e-0")
        # o Abrir tudo ao lado do Procurar: só as etapas
        self.pg.wait_for_selector('#rd-etapas .busca-linha .dobrar-tudo[data-estado="abrir"]')
        self.pg.click("#rd-etapas .busca-linha .dobrar-tudo")
        self.pg.wait_for_function("document.querySelectorAll('#rd-etapas [data-rd-p]').length === 3")
        self.pg.click('#rd-etapas .busca-linha .dobrar-tudo[data-estado="fechar"]')
        self.pg.wait_for_function("document.querySelectorAll('#rd-etapas [data-rd-p]').length === 0")
        # a etapa livre nasce aberta; fechada sem a pergunta, a linha diz; o Salvar recusado abre a que falta
        self.pg.click('#janela [data-a="rd-add-livre"]')
        self.pg.wait_for_selector("#rd-p-3")
        self.pg.click("#rd-e-3")
        self.assertEqual(linhas()[3], ["ResolvIA · Tarefas", "Falta a pergunta."])
        self.pg.click('#janela [data-a="rd-salvar"]')
        self.ve("#janela .rd-erro", "Escreva a pergunta de cada etapa.")
        self.assertEqual(self.pg.evaluate("[...document.querySelectorAll('#rd-etapas [data-rd-p], #rd-etapas [data-rd-q]')].map(x => [x.id, x.getAttribute('aria-invalid')])"), [["rd-p-3", "true"], ["rd-q-3", None]])
        self.pg.fill("#rd-p-3", "Alguma tarefa pode sair?")
        self.assertIsNone(self.pg.get_attribute("#rd-p-3", "aria-invalid"))
        self.pg.click("#rd-e-2")
        self.pg.fill("#rd-q-2", "na varanda")
        self.pg.click("#rd-e-2")
        self.assertEqual(linhas()[2], ["Casa · Tempo: Hoje", "Vai chover hoje?", "Nenhum cômodo reconhecido."])
        self.pg.click('#janela [data-a="rd-salvar"]')
        self.ve("#janela .rd-erro", "Em «Quando perguntar» de Hoje")
        self.assertEqual((self.pg.get_attribute("#rd-e-2", "aria-expanded"), self.pg.get_attribute("#rd-q-2", "aria-invalid")), ("true", "true"))

    def test_nova_ronda_sem_nada_para_adicionar(self):
        """A Nova ronda sem nenhum app ligado: o Adicionar etapa diz «Nenhum app ligado.» (também na Etapa livre, que fecha
        e abre pelo nome); uma etapa que só pergunta tem o balão; o Quando perguntar vale sem o limite do servidor."""
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        ed = editor()
        ed.update(catalogo=[], leituras=[], max={"etapas": 3, "pergunta": 120, "pedido": 400})
        ed["rondas"][0]["etapas"][0]["le"] = False
        self.abrir(antes=lambda pg: (self.api("**/api/rondas", get=RONDAS, pg=pg), self.api("**/api/rondas/editor", get=ed, pg=pg)))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.click('[data-a="rd-editar"][data-v="casa"]')
        self.pg.click("#rd-e-0")
        self.pg.wait_for_selector("#janela [data-rd-q]")
        self.assertEqual(self.pg.get_attribute("#rd-q-0", "maxlength"), "160")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#janela", state="detached")
        self.pg.click('[data-aqui="rd-editar"]')  # 1.109.0: o Adicionar do alto
        self.pg.wait_for_selector("#janela #rd-nome")
        self.assertIn("Nova ronda", self.pg.inner_text("#janela .jn-cab"))
        if self.pg.locator('#janela [data-a="rd-abrir-add"]').count():  # a ronda nova já abre com o Adicionar etapa
            self.pg.click('#janela [data-a="rd-abrir-add"]')
        self.pg.wait_for_selector("#janela #rd-catalogo")
        self.assertIn("Nenhum app ligado.", self.pg.inner_text("#janela #rd-catalogo"))
        self.pg.click('#janela .rd-livre [data-a="rd-app-dobra"]')
        self.pg.wait_for_selector("#janela .rd-livre.fechado")
        self.pg.click('#janela .rd-livre [data-a="rd-app-dobra"]')
        self.pg.wait_for_selector("#janela .rd-livre:not(.fechado)")

    def test_modo_avancado_nas_opcoes(self):
        """Configurações › Opções › Rondas: o Modo avançado liga e desliga pelo servidor; a resposta que falha avisa."""
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        vezes = []

        def post(r):
            vezes.append(json.loads(r.post_data))
            return editor(avancado=json.loads(r.post_data).get("liga")) if len(vezes) == 1 else "O servidor recusou."
        self.abrir(antes=lambda pg: (self.api("**/api/rondas", get=RONDAS, pg=pg), self.api("**/api/rondas/editor", get=editor(avancado=False), post=post, pg=pg),
                                     self.trocar("**/api/estado", lambda e: e.update(rondas={**(e.get("rondas") or {}), "ligado": True, "escolha": True}), pg)))
        self.opcoes("opcoes")
        self.pg.click('[data-a="rd-avancado"]')
        self.viu("Modo avançado ligado")
        self.assertEqual(vezes[0], {"acao": "avancado", "liga": True})
        self.pg.click('[data-a="rd-avancado"]')
        self.viu("O servidor recusou.")


class Teclado(Base):
    def test_teclas_na_conversa_e_nos_titulos(self):
        """Ctrl+Espaço põe o cursor na caixa; o Enter e o Espaço num título fecham a seção; no Editar perguntas, o Enter na
        nova pergunta põe ela, e o Enter numa pergunta mudada sai do campo."""
        self.publicar_app()
        self.abrir()
        self.pg.locator("body").press("Control+Space")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "ch-txt")
        self.pg.click('[data-a="ch-ed-abrir"]')
        self.pg.fill("#ch-ed-txt", "Uma pergunta nova?")
        self.pg.press("#ch-ed-txt", "Enter")
        self.pg.wait_for_selector('.ch-ed-txt:has-text("Uma pergunta nova?")', state="attached")
        self.pg.focus("#ch-ed-q-0")
        self.pg.press("#ch-ed-q-0", "Enter")
        self.assertNotEqual(self.pg.evaluate("document.activeElement.id"), "ch-ed-q-0", "o Enter sai do campo")
        self.pg.click('[data-a="ch-ed-pronto"]')
        self.opcoes("aparencia")
        self.pg.focus("#tema .rot")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector("#tema.fechada")
        self.pg.keyboard.press(" ")
        self.pg.wait_for_selector("#tema:not(.fechada)")


class DaBuscaAosResultados(Base):
    """1.158.0 (o PADROES.md, «Teclado no computador»; o dono: "quando eu escrevo tipo balança e aperto para seta para baixo,
    deveria navegar entre os itens"): em toda tela com a busca e uma lista embaixo, a seta para baixo leva do campo ao
    primeiro resultado e anda entre eles; para cima, no primeiro, volta ao campo."""
    antes_rondas = Rondas.antes_rondas

    def anda(self, campo, *esperados):
        """Da busca, para baixo: o data-a e o data-v de cada resultado; depois, para cima até voltar ao campo."""
        self.pg.focus(campo)
        for x in esperados:
            self.pg.keyboard.press("ArrowDown")
            self.assertEqual(self.pg.evaluate("(a => [a.dataset.a, a.dataset.v || ''])(document.activeElement)"), list(x), campo)
        for _ in esperados:
            self.pg.keyboard.press("ArrowUp")
        self.assertEqual(self.pg.evaluate("'#' + document.activeElement.id"), campo)

    def test_quadros_rondas_e_roteiros(self):
        S.gravar_config({"rondas_on": True, "quadros_on": True})
        self.publicar_app()
        ed = editor()
        ed["rondas"][0]["etapas"].append(dict(ed["catalogo"][1], id="e3", quando="", pedido=""))
        self.abrir(antes=lambda pg: (self.antes_rondas(pg), self.api("**/api/rondas/editor", get=ed, pg=pg)))
        self.quadros()
        self.pg.wait_for_selector("#busca-quadros")
        ids = self.pg.evaluate("[...document.querySelectorAll('button.qd-abre')].map(b => b.dataset.v)")
        self.anda("#busca-quadros", ("qd-editar", ids[0]), ("qd-editar", ids[1]))
        self.pg.fill("#busca-quadros", "comodo")
        self.anda("#busca-quadros", ("qd-editar", "comodos"))
        # as Rondas (Mais › Rondas) e o Adicionar etapa da janela
        self.pg.go_back()
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#busca-rondas")
        self.anda("#busca-rondas", ("rd-editar", "casa"), ("rd-editar", "compras"))
        self.pg.click('[data-a="rd-editar"][data-v="casa"]')
        self.pg.wait_for_selector("#busca-etapas")
        self.anda("#busca-etapas", ("rd-etapa", ""), ("rd-etapa", ""))
        self.pg.keyboard.press("ArrowDown")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector("#rd-p-0")
        self.pg.keyboard.press("Tab")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "rd-p-0", "da linha aberta, o Tab vai para a pergunta")
        self.pg.click('#janela [data-a="rd-abrir-add"]')
        self.pg.wait_for_selector("#busca-catalogo")
        prontas = self.pg.evaluate("[...document.querySelectorAll('#rd-catalogo .rd-pronta')].map(b => b.dataset.v)")
        self.assertGreater(len(prontas), 1)
        self.anda("#busca-catalogo", *[("rd-add", v) for v in prontas])
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#janela", state="detached")
        # os Roteiros: os cômodos e as rondas sem cômodo, na ordem da tela
        self.recarregar()
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.pg.wait_for_selector("#busca-escolha")
        self.anda("#busca-escolha", ("ronda-ir", "casa"), ("ronda-ir", "casa"), ("ronda-ir", "casa"), ("ronda-ir", "compras"), ("ronda-ir", "livre"))

    def test_conversas_na_tela_e_na_barra_lateral(self):
        lista = [{"id": f"c{i}", "titulo": t, "atualizada": AGORA, "mensagens": 2} for i, t in enumerate(("Contas do mês", "Viagem", "Mercado"))]
        self.abrir(antes=lambda pg: self.api("**/api/conversas*", get=lambda r: {"conversas": lista if "q=" not in r.url else []}, pg=pg))
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector(".conv-lista")
        self.anda("#busca-conv", ("conv-abrir", "c0"), ("conv-abrir", "c1"), ("conv-abrir", "c2"))
        self.pg.set_viewport_size({"width": 1280, "height": 900})
        self.pg.wait_for_selector("#lado .side-item")
        self.anda("#busca-conv", ("conv-abrir", "c0"), ("conv-abrir", "c1"), ("conv-abrir", "c2"))
        # nenhuma: a frase da família e o Limpar, uma vez só
        self.pg.fill("#lado #busca-conv", "nada disso")
        self.ve("#lado-corpo", "Nada com esse nome. Tente outra palavra.", "Limpar")
        self.assertEqual(self.pg.locator("#lado >> text=Nada com esse nome").filter(visible=True).count(), 1)
        self.pg.click('#lado-corpo [data-a="busca-limpar"]')
        self.pg.wait_for_function("document.querySelectorAll('#lado .side-item').length === 3")
        self.assertEqual(self.pg.input_value("#lado #busca-conv"), "")


class CameraEMicrofone(Base):
    MIC = """window.__erro = '';
      if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = async (c) => {
        if (window.__erro === 'sem') throw Object.assign(new Error('sem'), { name: 'NoApi' });
        if (window.__erro) throw new DOMException('não deu', window.__erro);
        const ac = new AudioContext(), o = ac.createOscillator(), d = ac.createMediaStreamDestination(); o.connect(d); o.start(); return d.stream; };"""

    def test_cada_erro_do_microfone_e_da_camera(self):
        """O Falar da Conversa: cada erro do microfone vira o aviso dele; ouvindo, o Cancelar para. A câmera: sem permissão e
        outro erro dizem o porquê e oferecem escolher a foto; sem a câmera no navegador, também."""
        def antes(pg):
            pg.add_init_script(self.MIC)
            self.trocar("**/api/estado", lambda e: e.update(fala_tela={"pronta": True, "nome": "Whisper"}, apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "anexos": ["image/jpeg"]}]), pg)
        self.abrir(antes=antes)
        for nome, aviso in (("NotAllowedError", "O microfone está bloqueado para o Home Assistant."), ("NotFoundError", "Não achei um microfone neste aparelho."),
                            ("NotReadableError", "O microfone está sendo usado por outro app."), ("OutroErro", "Não consegui abrir o microfone. Tente de novo."),
                            ("sem", "Este navegador não deixa usar o microfone aqui.")):
            self.pg.evaluate("n => { window.__erro = n; window.__avisos = []; }", nome)
            self.pg.click('[data-a="ch-falar"]')
            self.pg.wait_for_function("t => (window.__avisos || []).some(a => a.startsWith(t))", arg=aviso)
        self.pg.evaluate("window.__erro = ''")
        self.pg.click('[data-a="ch-falar"]')
        self.pg.wait_for_selector('[data-a="ch-falar-x"]')
        self.pg.click('[data-a="ch-falar-x"]')
        self.pg.wait_for_selector('[data-a="ch-falar-x"]', state="detached")
        for nome, msg in (("NotAllowedError", "Sem permissão para usar a câmera."), ("OutroErro", "Não consegui abrir a câmera. Você pode escolher uma foto.")):
            self.pg.evaluate("n => { window.__erro = n; }", nome)
            self.pg.click('[data-a="ch-menu"]')
            self.pg.click('[data-a="ch-camera"]')
            self.pg.wait_for_selector("#camera .cam-msg")
            self.ve("#camera .cam-msg", msg)
            self.assertTrue(self.pg.evaluate("!!window.CORRERIA_TESTE.CAM"), "a câmera está aberta")
            self.pg.click('#camera [data-a="cam-fechar"]')
            self.pg.wait_for_selector("#camera", state="detached")
        self.pg.evaluate("Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: undefined })")
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.ve("#camera .cam-msg", "Este navegador não deixa usar a câmera aqui.")
        with self.pg.expect_file_chooser():
            self.pg.click('#camera [data-a="cam-galeria"]')
        self.pg.wait_for_selector("#camera", state="detached")


class FalarComOSomDeMentira(Base):
    # o som todo de mentira (o microfone e o AudioContext: só o webkitAudioContext, que recusa a taxa pedida, começa suspenso
    # e não fecha direito), que roda em qualquer máquina; o som chega pelo window.__falar(n), n pedaços de 4096 amostras
    SOM = """(() => {
      navigator.mediaDevices.getUserMedia = async () => ({ getTracks: () => [{ stop() {} }] });
      class Ctx {
        constructor(o) { if (o) throw new Error('sem essa taxa'); this.state = 'suspended'; this.sampleRate = 16000; this.destination = {}; }
        resume() { return Promise.reject(new Error('não')); }
        close() { return Promise.reject(new Error('não')); }
        createMediaStreamSource() { return { connect() {}, disconnect() { throw new Error('já fechado'); } }; }
        createScriptProcessor() { const no = { connect() {}, disconnect() {} }; window.__no = no; return no; }
      }
      window.AudioContext = undefined; window.webkitAudioContext = Ctx;
      window.__falar = n => { for (let i = 0; i < n; i++) window.__no.onaudioprocess({ inputBuffer: { getChannelData: () => new Float32Array(4096).fill(0.2) } }); };
    })();"""

    def test_pouco_som_fala_vazia_e_fala_que_falha(self):
        """O Falar da Conversa: pouco som, «Não ouvi nada»; a fala que volta vazia não vira pergunta; a fala que falha, o
        aviso dela."""
        falas = []

        def fala(r):
            falas.append(1)
            return r.fulfill(status=500, json={"erro": "A fala caiu."}) if len(falas) == 2 else r.fulfill(json={"texto": ""})

        def antes(pg):
            pg.add_init_script(self.SOM)
            pg.route("**/api/fala", fala)
            self.trocar("**/api/estado", lambda e: e.update(fala_tela={"pronta": True, "nome": "Whisper"}, apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True}]), pg)
        self.abrir(antes=antes)
        for n, aviso in ((1, "Não ouvi nada. Toque no microfone e fale."), (3, None), (3, "A fala caiu.")):
            self.pg.click('[data-a="ch-falar"]')
            self.pg.wait_for_selector('[data-a="ch-falar-x"]')
            self.pg.wait_for_function("() => !!window.__no")
            self.pg.evaluate("n => window.__falar(n)", n)
            self.pg.click('[data-a="ch-falar"]')
            if aviso:
                self.viu(aviso)
            else:
                self.pg.wait_for_function("() => !document.querySelector('[data-a=\"ch-falar-x\"]')")
            self.pg.wait_for_selector('[data-a="ch-falar-x"]', state="detached")
            self.pg.evaluate("window.__no = null")
        self.assertEqual(len(falas), 2, "o pouco som não vai ao servidor")
        self.assertEqual(self.pg.locator(".msg.eu, .ch-msg.eu").count(), 0, "a fala vazia não vira pergunta")


class Integracoes(Base):
    def test_voltar_ao_automatico_e_a_padrao(self):
        """Integrações com a IA e a fala escolhidas: voltar para a padrão do Home Assistant, a de pesquisar igual à de
        conversar e a fala para texto automática dizem o que ficou."""
        ias = {"lista": [{"id": "ai_task.gpt", "nome": "OpenAI GPT"}, {"id": "ai_task.gemini", "nome": "Gemini"}], "escolhida": "ai_task.gpt", "pesquisa": "ai_task.gemini"}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", lambda e: e.update(
            ias=ias, ia={"ok": True, "nome": "OpenAI GPT", "em": AGORA}, fala_escolha="stt.whisper",
            fala_tela={"pronta": True, "nome": "Whisper", "opcoes": [{"id": "stt.whisper", "nome": "Whisper"}], "automatico": "Whisper"},
            apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True}]), pg))
        self.opcoes("apps")
        self.pg.select_option("#f-ia", "")
        self.viu("IA para conversar: a padrão do Home Assistant")
        self.pg.select_option("#f-ia-pesquisa", "")
        self.viu("IA para pesquisar na internet: igual à de conversar")
        self.pg.select_option("#f-fala", "")
        self.viu("Fala para texto: automático")


class EstadoIncompleto(Base):
    FORA = ("webhook", "ia", "ias", "fala", "fala_tela", "casa", "resumo", "aparencia", "apps_desligados", "uso_ia", "sensores", "mcp", "rondas", "quadro", "versao")

    def test_cada_tela_sem_as_partes_que_faltam(self):
        """Um servidor que manda o estado sem várias partes (de outra versão ou com um problema): cada aba das
        Configurações, o Mais, as Rondas e os Gráficos abrem sem erro, com o que tem."""
        def mudar(e):
            for k in self.FORA:
                e.pop(k, None)
            e["apps"] = [{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "erro": "não respondeu"},
                         {"app": "resolvia", "nome": "ResolvIA", "assunto": "tarefas", "ferramentas": True, "anexos": ["image/jpeg"]}]
            e["recolher"] = 7
            e["painel"] = "/api/hassio_ingress/AbC123_-xyz/?painel=1"
            e["cheia"] = True
            e["apagar_dias"] = 12
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", mudar, pg))
        self.opcoes()
        for aba in ("apps", "whatsapp", "mcp", "dados", "aparencia", "opcoes"):
            if self.pg.locator(f'.abas [data-v="{aba}"]').count():
                self.pg.click(f'.abas [data-v="{aba}"]')
                self.pg.wait_for_selector(f'.abas [data-v="{aba}"].on')
        self.pg.click('.abas [data-v="apps"]')
        self.assertIn("ResolvIA", self.pg.inner_text("#app"))
        self.pg.go_back()
        self.pg.wait_for_selector(".mais-menu")
        self.assertIn("CorrerIA", self.pg.inner_text(".mais-ver"))
        self.pg.click('.mais-menu [data-a="opcoes"]')
        self.pg.wait_for_selector(".abas")
        # as chaves também valem sem a parte delas no estado (a resposta do servidor traz o estado inteiro)
        self.pg.click('.abas [data-v="aparencia"]')
        espera = self.pg.evaluate("(window.__avisos || []).length")
        self.pg.click('[data-a="cor-dia"]')
        self.pg.wait_for_function("n => (window.__avisos || []).length > n", arg=espera)
        self.pg.click('.abas [data-v="opcoes"]')
        if self.pg.locator('[data-a="resumo-dia"]').count():
            self.pg.click('[data-a="resumo-dia"]')
            self.viu("Resumo do dia ligado")
        self.assertEqual(self.erros, [])


class RondasMais(Base):
    def test_minha_ronda_o_aviso_e_os_testar_que_falham(self):
        """Uma ronda criada aqui: o Apagar pede a confirmação («Apagar esta ronda?») e apaga. O aviso no celular ligado: tirar
        quem recebia, o Testar que o servidor recusa e desligar; o Testar do Resumo que o servidor recusa."""
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        minha = {"id": "m123456", "nome": "Ronda do jardim", "resumo": "", "onde": False, "minha": True, "mudada": False,
                 "etapas": [{"id": "e1", "de": "mais.luzes", "app": "Casa", "nome_app": "Casa", "grupo": "Luzes", "titulo": "Acesas",
                             "pergunta": "Alguma luz ficou acesa?", "le": False, "ligada": True, "quando": "", "pedido": ""}]}
        ed = editor()
        ed["rondas"] = ed["rondas"] + [minha]
        rondas = dict(RONDAS, rondas=RONDAS["rondas"] + [{"id": "m123456", "nome": "Ronda do jardim", "sem_onde": True, "etapas": [{"grupo": "Luzes", "titulo": "Acesas"}]}],
                      aviso={"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}]})
        pedidos = []

        def post(r):
            pedidos.append(json.loads(r.post_data))
            return ed

        def mudar(e):
            e["rondas"] = {**(e.get("rondas") or {}), "ligado": True, "escolha": True, "celular": True, "para": ["person.ana"], "hora": "09:00"}
            e["resumo"] = {"dia": True, "semana": False, "hora": "07:30", "para": ["person.ana"]}

        def antes(pg):
            self.trocar("**/api/estado", mudar, pg)
            self.trocar("**/api/config", mudar, pg)
            self.api("**/api/rondas", get=rondas, pg=pg)
            self.api("**/api/rondas/editor", get=ed, post=post, pg=pg)
            self.falhar("**/api/ronda/testar", "O celular não respondeu.", pg=pg)
            self.falhar("**/api/resumo/testar", "O resumo não saiu.", pg=pg)
        self.abrir(antes=antes)
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.click('[data-a="rd-editar"][data-v="m123456"]')
        # 1.97.4 (o dono: "apagar quadro fora do padrão lá na esquerda sem lable"): só a lixeira, à esquerda do Salvar, na mesma linha
        self.pg.wait_for_selector('#janela [data-a="dados-pedir"][data-v="rd-fim"]')
        pe = self.pg.evaluate("""(v) => { const b = document.querySelector(`#janela [data-a="dados-pedir"][data-v="${v}"]`), s = b.parentElement.lastElementChild;
            const rb = b.getBoundingClientRect(), rs = s.getBoundingClientRect();
            return [b.textContent.trim(), b.getAttribute('aria-label'), b.classList.contains('so-ic'), b.parentElement.classList.contains('pe-apagar'), s.dataset.a, Math.round(rb.top) === Math.round(rs.top) && rb.right < rs.left]; }""", "rd-fim")
        self.assertEqual(pe, ["", "Apagar ronda", True, True, "rd-salvar", True])
        self.pg.click('#janela [data-a="dados-pedir"][data-v="rd-fim"]')
        self.ve("#janela .dados-conf", "Apagar esta ronda?")
        self.pg.click('#janela [data-a="rd-apagar"]')
        self.viu("Ronda apagada")
        self.assertEqual(pedidos[-1], {"acao": "apagar", "id": "m123456"})
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("opcoes")
        self.pg.click('#ronda-aviso [data-a="ronda-testar"]')
        self.viu("O celular não respondeu.")
        self.pg.click('#resumo-aviso [data-a="resumo-testar"]')
        self.viu("O resumo não saiu.")
        with self.pg.expect_request(lambda q: q.url.endswith("/api/config") and q.method == "POST") as pedido:
            self.pg.click('#ronda-aviso [data-a="ronda-pessoa"][data-v="person.ana"]')
        self.assertEqual(json.loads(pedido.value.post_data), {"ronda_para": []})
        with self.pg.expect_request(lambda q: q.url.endswith("/api/config") and q.method == "POST") as pedido:
            self.pg.click('#resumo-aviso [data-a="resumo-pessoa"][data-v="person.ana"]')
        self.assertEqual(json.loads(pedido.value.post_data), {"resumo_para": []})
        self.pg.click('[data-a="ronda-celular"]')
        self.viu("Aviso no celular desligado")


class NaoLidas(Base):
    """1.158.0 (o dono, com o print do menu do lado: "deve mostrar do lado em vermelho a quantidade de mensagens não lidas na
    conversa"): o número em vermelho ao lado da Conversa. A conversa que está na tela não conta."""
    PAINEL_FALSO = T.Tela.PAINEL_FALSO
    frame_do_painel = T.Tela.frame_do_painel
    MENU = '#lado .side-link[data-v=""] .n-atras'

    def setUp(self):
        super().setUp()
        limpar = lambda: os.path.exists(S.CONVERSAS_ARQ) and os.remove(S.CONVERSAS_ARQ)
        limpar()
        self.addCleanup(limpar)

    def conversa(self, titulo):
        """Uma conversa já lida, aberta; devolve o id dela."""
        em = S.agora_iso()
        S.nova_conversa("_")
        cid, _ = S._acrescentar_tela("_", None, [{"papel": "eu", "texto": titulo, "em": em}, {"papel": "ia", "texto": "R$ 10,00", "em": em, "app": "GerencIA"}])
        S.conversa_lida("_", cid, [m.get("nova") for m in S.conversa_tela("_")])
        return cid

    def chega(self, cid, *textos):
        """A IA escreve nesta conversa (o Resumo do dia, outro aparelho) e a tela lê o estado, como faz de tempos em tempos."""
        S._acrescentar_tela("_", cid, [{"papel": "ia", "texto": t, "em": S.agora_iso(), "app": "CorrerIA", "app_id": "_ia"} for t in textos])
        self.pg.evaluate("CORRERIA_TESTE.carregar()")

    def leu(self):
        """Espera o servidor saber que a tela mostrou as mensagens."""
        self.quando(lambda: not S.nao_lidas("_"))
        self.assertEqual(S.nao_lidas("_"), {}, "continuam não lidas")

    def numero(self, sel, n):
        self.pg.wait_for_function("([s, n]) => { const e = document.querySelector(s); return !!e && !e.hidden && e.textContent === n; }", arg=[sel, str(n)])
        self.assertEqual(self.pg.get_attribute(sel, "aria-label"), f"{n} mensagem não lida" if n == 1 else f"{n} mensagens não lidas")

    def sem_numero(self, sel):
        self.pg.wait_for_function("s => [...document.querySelectorAll(s)].every(e => !e.getClientRects().length)", arg=sel)

    def test_no_menu_do_lado(self):
        contas = self.conversa("Contas do mês")
        self.abrir(largura=1280, altura=900)
        self.pg.wait_for_selector(".ch-msg")
        self.sem_numero(".n-atras")
        self.pg.click('#lado [data-v="mais"]')
        self.pg.wait_for_selector('body[data-tela="mais"]')
        self.chega(contas, "A luz venceu ontem.", "A água vence hoje.")
        self.numero(self.MENU, 2)
        self.numero(".side-conv .n-atras", 2)  # e na linha da conversa
        vermelho = self.pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--danger').trim()")
        self.assertEqual(self.pg.eval_on_selector(self.MENU, "(e, c) => { const p = document.createElement('i'); p.style.color = c; e.append(p); const r = getComputedStyle(p).color === getComputedStyle(e).backgroundColor; p.remove(); return r; }", vermelho), True, "em vermelho")
        fim = self.pg.eval_on_selector(self.MENU, "e => { const n = e.getBoundingClientRect(), b = e.closest('button').getBoundingClientRect(); return [Math.round(b.right - n.right), Math.round(n.height)]; }")
        self.assertEqual(fim, [10, 20], "na ponta direita da linha, como o número do Agora dos outros apps")
        self.contraste(self.MENU, ".side-conv .n-atras")
        # abriu a Conversa: as duas estão na tela e o número sai
        self.pg.click('#lado .side-link[data-v=""]')
        self.ve("#ch-lista", "A luz venceu ontem.", "A água vence hoje.")
        self.sem_numero(".n-atras")
        self.leu()
        # com ela à vista, a que chega aparece sozinha e não vira número
        self.chega(contas, "O gás vence amanhã.")
        self.ve("#ch-lista", "O gás vence amanhã.")
        self.sem_numero(".n-atras")
        self.leu()

    def test_a_resposta_que_chega_com_a_pessoa_em_outra_tela(self):
        self.publicar_app()
        presas = []
        self.abrir(largura=1280, altura=900, antes=lambda pg: pg.route("**/api/conversa", lambda r: presas.append(r) if r.request.method == "POST" else r.continue_()))
        self.pg.fill("#ch-txt", "Quanto gastei?")
        self.pg.click('[data-a="ch-enviar"]')
        while not presas:
            self.pg.wait_for_timeout(50)
        self.pg.click('#lado [data-v="mais"]')
        self.pg.wait_for_selector('body[data-tela="mais"]')
        self.sem_numero(".n-atras")
        presas.pop().continue_()
        self.numero(self.MENU, 1)  # na hora, sem esperar a próxima leitura
        # numa conversa nova, o número continua, no menu e na linha da que ficou
        self.pg.click('#lado [data-a="ch-nova"]')
        self.pg.wait_for_selector("#ch-txt")
        self.numero(self.MENU, 1)
        self.numero(".side-conv .n-atras", 1)
        self.pg.click('.side-conv [data-a="conv-abrir"]')
        self.pg.wait_for_selector(".ch-msg.ia")
        self.sem_numero(".n-atras")
        self.leu()

    def test_a_resposta_que_se_perde_no_caminho(self):
        """1.160.2: o celular bloqueou com a IA pensando: a mensagem voltava para o campo como se não tivesse ido, e mandar de novo a
        punha em dobro. A tela manda de novo sozinha, com o mesmo número, e o servidor responde uma vez só."""
        self.publicar_app()
        foram, perde = [], [1]

        def caminho(r):
            if r.request.method != "POST":
                return r.continue_()
            foram.append(r.request.post_data_json["pedido"])
            if perde[0] > 0:  # o servidor fez, e a resposta não chegou
                perde[0] -= 1
                r.fetch()
                return r.abort()
            r.continue_()
        self.abrir(antes=lambda pg: pg.route("**/api/conversa", caminho))
        self.pg.fill("#ch-txt", "Quanto gastei?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector(".ch-msg.ia .ch-bolha:not(.ch-pensando)")
        self.assertEqual((len(foram), len(set(foram))), (2, 1), "o mesmo número nas duas")
        self.assertEqual((self.pg.input_value("#ch-txt"), self.pg.locator(".ch-msg.eu").count()), ("", 1))
        self.assertFalse(self.pg.locator("#toast.on").count(), "sem aviso nenhum: a resposta veio")
        # nenhuma volta: o texto fica no campo, com o aviso, e o Enviar leva o mesmo número; a mensagem não entra em dobro
        foram.clear()
        perde[0] = 4
        self.pg.fill("#ch-txt", "E ontem?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_function("document.querySelector('#ch-txt').value === 'E ontem?'", timeout=20000)
        self.pg.wait_for_selector("#toast.on >> text=Sem conexão com o Home Assistant.")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_function("document.querySelectorAll('.ch-msg.ia').length === 2 && document.querySelector('#ch-txt').value === ''")
        self.assertEqual((len(foram), len(set(foram)), self.pg.locator(".ch-msg.eu").count()), (5, 1, 2))

    def test_a_resposta_que_a_pessoa_viu_chegar_ja_esta_lida(self):
        """Perguntou, a resposta apareceu e ela saiu na hora: sem esperar o instante das outras, nenhum número."""
        self.publicar_app()
        self.abrir(largura=1280, altura=900)
        # a saída no mesmo instante em que a resposta entra na tela, como um toque rápido
        self.pg.evaluate("""() => new MutationObserver((m, o) => {
          if (!document.querySelector('.ch-msg.ia .ch-bolha:not(.ch-pensando)')) return;
          o.disconnect(); document.querySelector('#lado [data-v="mais"]').click();
        }).observe(document.body, { childList: true, subtree: true })""")
        self.pg.fill("#ch-txt", "Quanto gastei?")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_selector('body[data-tela="mais"]')
        self.leu()
        self.pg.evaluate("CORRERIA_TESTE.carregar()")
        self.sem_numero(".n-atras")

    def test_apagar_tira_o_numero(self):
        contas, viagem = self.conversa("Contas do mês"), self.conversa("Viagem")
        self.abrir(largura=1280, altura=900)
        self.pg.wait_for_selector(f'.side-conv [data-v="{contas}"]')
        self.chega(contas, "A luz venceu ontem.")
        self.numero(self.MENU, 1)
        self.assertEqual(S.conversa_aberta("_"), viagem)
        self.pg.hover(f'.side-conv:has([data-v="{contas}"])')
        self.pg.click(f'.side-conv [data-a="conv-apagar"][data-v="{contas}"]')
        self.viu("Conversa apagada")
        self.sem_numero(".n-atras")
        self.pg.click("#toast button")  # o Desfazer: ela volta, com o número
        self.pg.wait_for_selector(f'.side-conv [data-v="{contas}"]')
        self.pg.evaluate("CORRERIA_TESTE.carregar()")
        self.numero(self.MENU, 1)

    def test_no_celular(self):
        """Sem o menu do lado: no ‹ Conversa das outras telas, no botão Conversas e na linha da conversa."""
        contas = self.conversa("Contas do mês")
        self.abrir()
        self.pg.wait_for_selector(".ch-msg")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.wait_for_selector('body[data-tela="mais"]')
        self.chega(contas, "A luz venceu ontem.")
        self.numero(".voltar .n-atras", 1)
        self.contraste(".voltar .n-atras")
        self.pg.click(".voltar")
        self.ve("#ch-lista", "A luz venceu ontem.")
        self.sem_numero(".n-atras")
        self.leu()
        self.pg.click('.cab-bts [data-a="ch-nova"]')
        self.pg.wait_for_selector(".ch-msg", state="detached")
        self.chega(contas, "A água vence hoje.")
        self.numero('.cab-bts [data-a="conversas"] .n-atras', 1)
        self.assertEqual(self.pg.get_attribute('.cab-bts [data-a="conversas"]', "aria-label"), "Conversas: 1 mensagem não lida")
        self.contraste('.cab-bts [data-a="conversas"] .n-atras')
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.numero(".conv-lista .n-atras", 1)
        dentro = self.pg.eval_on_selector(".conv-lista .n-atras", "e => { const n = e.getBoundingClientRect(), b = e.closest('.conv').getBoundingClientRect(); return n.left > b.left && n.right <= b.right; }")
        self.assertTrue(dentro, "o número na linha da conversa, com o nome dela")
        self.pg.click('[data-a="conv-abrir"]')
        self.ve("#ch-lista", "A água vence hoje.")
        self.sem_numero(".n-atras")
        self.leu()

    def test_escondida_nao_conta_como_lida(self):
        """Com a tela apagada (ou em outra aba do navegador), a resposta espera; na volta, a conversa mostra e o número sai."""
        contas = self.conversa("Contas do mês")
        self.abrir(largura=1280, altura=900)
        self.pg.wait_for_selector(".ch-msg")
        esconde = "v => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => v }); document.dispatchEvent(new Event('visibilitychange')); }"
        self.pg.evaluate(esconde, True)
        self.chega(contas, "A luz venceu ontem.")
        self.numero(self.MENU, 1)
        self.pg.wait_for_timeout(1100)
        self.assertEqual(S.nao_lidas("_"), {contas: 1}, "ninguém viu")
        self.pg.evaluate(esconde, False)
        self.ve("#ch-lista", "A luz venceu ontem.")
        self.sem_numero(".n-atras")
        self.leu()

    def test_na_tela_cheia(self):
        """Recolhida, o número no botão de abrir; com os botões no alto do painel, a CronologIA recebe quantas são. A resposta de
        um pedido feito na linha do painel aparece nele: já está lida."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        contas = self.conversa("Contas do mês")
        for versao, no_painel in (("1.96.0", False), ("1.97.0", True)):
            with self.subTest(versao=versao):
                with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
                    json.dump({"app": "cronologia", "nome": "CronologIA", "versao": versao, "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
                self.abrir(largura=1440, altura=900, antes=lambda pg: (pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=self.PAINEL_FALSO, content_type="text/html")),
                                                                      pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")))
                self.pg.set_default_timeout(30000)  # só o limite de um defeito, como no quando()
                self.pg.click('[data-a="cheia"]')
                self.pg.wait_for_selector("body.cheia.recolhida #painel", state="attached")
                if no_painel:
                    fr = self.frame_do_painel()
                    fr.wait_for_function("() => window.__c && window.__c.length")
                    self.chega(contas, "A luz venceu ontem.", "A água vence hoje.")
                    fr.wait_for_function("() => { const c = window.__c.at(-1); return c.novas === 2 && c.novidade; }")
                    fr.evaluate("parent.postMessage({painel: 'pedir', texto: 'Quanto gastei?'}, location.origin)")
                    fr.wait_for_function("() => window.__c.length > 3 && window.__c.at(-1).novas === 2")
                    self.quando(lambda: len(S.conversa_tela("_")) >= 6 and sum(S.nao_lidas("_").values()) == 2)
                    self.assertEqual(sum(S.nao_lidas("_").values()), 2, "a resposta mostrada no painel não vira número")
                    fr.evaluate("parent.postMessage({painel: 'conversa'}, location.origin)")
                    fr.wait_for_function("() => window.__c.at(-1).aberta && !window.__c.at(-1).novas")
                else:
                    self.chega(contas, "A luz venceu ontem.")
                    self.numero('[data-a="conversa-abrir"] .n-atras', 1)
                    self.assertEqual(self.pg.get_attribute('[data-a="conversa-abrir"]', "aria-label"), "Abrir a Conversa: 1 mensagem não lida")
                    self.contraste('[data-a="conversa-abrir"] .n-atras')
                    self.pg.click('[data-a="conversa-abrir"]')
                    self.ve("#ch-lista", "A luz venceu ontem.")
                    self.sem_numero(".n-atras")
                self.leu()

    def test_sem_a_ia(self):
        """A Conversa some com a IA desligada: nenhum número aponta para ela."""
        contas = self.conversa("Contas do mês")
        self.abrir(espera="#app h1", largura=1280, altura=900, antes=lambda pg: self.trocar("**/api/estado", lambda e: e.update(ia_on=False), pg))
        self.chega(contas, "A luz venceu ontem.")
        self.pg.wait_for_timeout(1000)
        self.sem_numero(".n-atras")
        self.assertEqual(S.nao_lidas("_"), {contas: 1}, "e ninguém leu")


class PedidosDoPainel(Base):
    PAINEL_FALSO = T.Tela.PAINEL_FALSO
    frame_do_painel = T.Tela.frame_do_painel

    def test_pedidos_vazio_repetido_e_que_falha(self):
        """Na Tela cheia, a linha de pedido do painel: o pedido vazio não vai; um segundo pedido antes da resposta do
        primeiro volta com «Espere a resposta chegar.»; o pedido que o servidor recusa volta com o erro; a mensagem dos
        fixos sem o que mostrar não quebra nada."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.97.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        presos, vezes = [], []

        def conversa(r):
            if r.request.method != "POST":
                return r.continue_()
            vezes.append(1)
            if len(vezes) == 1:
                return presos.append(r)  # o primeiro espera
            r.fulfill(status=500, json={"erro": "A IA não respondeu."})
        self.abrir(largura=1440, altura=900, antes=lambda pg: (pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=self.PAINEL_FALSO, content_type="text/html")),
                                                              pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };"),
                                                              pg.route("**/api/conversa", conversa)))
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia #painel", state="attached")
        fr = self.frame_do_painel()
        fr.wait_for_function("() => window.__c && window.__c.length >= 1")
        fr.evaluate("""window.__p = []; addEventListener('message', (e) => { if (e.data && e.data.pedido) __p.push(e.data.pedido); });
          parent.postMessage({painel: 'pedir', texto: '   '}, location.origin);
          parent.postMessage({painel: 'fixos'}, location.origin);
          parent.postMessage({painel: 'pedir', texto: 'liga a luz'}, location.origin);""")
        fr.wait_for_function("() => window.__p.some(p => p.enviando)")
        fr.evaluate("parent.postMessage({painel: 'pedir', texto: 'e a cozinha?'}, location.origin)")
        fr.wait_for_function("() => window.__p.some(p => p.erro === 'Espere a resposta chegar.')")
        self.pg.unroute("**/api/conversa")
        self.pg.route("**/api/conversa", lambda r: r.fulfill(status=500, json={"erro": "A IA não respondeu."}) if r.request.method == "POST" else r.continue_())
        for r in presos:
            r.fulfill(status=500, json={"erro": "A IA não respondeu."})
        fr.wait_for_function("() => window.__p.some(p => p.erro === 'A IA não respondeu.')")
        self.assertFalse(any(p.get("texto") == "" for p in fr.evaluate("window.__p")), "o vazio não foi")


class DeslizarEntreConversas(Base):
    DESLIZA = """([dx, sel]) => { const alvo = document.querySelector(sel || '#ch-lista') || document.body;
      const t = x => new Touch({ identifier: 1, target: alvo, clientX: x, clientY: 300 });
      alvo.dispatchEvent(new TouchEvent('touchstart', { bubbles: true, touches: [t(200)], changedTouches: [t(200)] }));
      alvo.dispatchEvent(new TouchEvent('touchend', { bubbles: true, touches: [], changedTouches: [t(200 + dx)] })); }"""

    def test_deslizar_que_falha_que_espera_e_sem_animacao(self):
        """Deslizar o dedo para trocar de conversa (sem a animação, com o reduzir movimento): o abrir que o servidor recusa
        avisa e lê a lista de novo; um segundo deslize antes da resposta não faz nada; a resposta sem as partes vale; no fim
        da lista, nada; o deslize que começa numa faixa que rola para o lado e o toque cancelado não trocam."""
        self.publicar_app()
        abertos, presos = [], []
        lista = {"conversas": [{"id": "c1", "titulo": "Contas", "atualizada": AGORA, "mensagens": 1}, {"id": "c2", "titulo": "Viagem", "atualizada": AGORA, "mensagens": 2}]}

        def abrir(route):
            abertos.append(1)
            if len(abertos) == 1:
                return route.fulfill(status=500, json={"erro": "Essa conversa sumiu."})
            presos.append(route)
        self.abrir(has_touch=True, reduced_motion="reduce", antes=lambda pg: (self.responder("**/api/conversas*", lista, pg), pg.route("**/api/conversa/abrir", abrir)))
        self.pg.wait_for_selector("#ch-lista .ch-vazio")  # a conversa já veio: antes dela, o deslize não troca
        self.pg.evaluate(self.DESLIZA, [-120, None])
        self.viu("Essa conversa sumiu.")
        self.pg.evaluate(self.DESLIZA, [-120, None])
        while not presos:
            self.pg.wait_for_timeout(50)
        self.pg.evaluate(self.DESLIZA, [-120, None])  # ainda trocando: nada
        self.assertEqual(len(abertos), 2)
        presos.pop().fulfill(json={})
        self.pg.wait_for_timeout(200)
        self.pg.evaluate(self.DESLIZA, [120, None])  # para trás da primeira: o fim da lista
        self.pg.evaluate("""() => { const d = document.createElement('div'); d.id = 'faixa'; d.style.cssText = 'overflow-x:auto;width:100px';
            d.innerHTML = '<div style="width:600px;height:20px">faixa</div>'; document.querySelector('#app').appendChild(d); }""")
        self.pg.evaluate(self.DESLIZA, [-120, "#faixa > div"])
        self.pg.evaluate("document.dispatchEvent(new TouchEvent('touchcancel'))")
        self.pg.wait_for_timeout(200)
        self.assertEqual(len(abertos), 2, "a faixa que rola e o toque cancelado não trocam")
        self.assertEqual(self.erros, [])


class RecusasEArquivos(Base):
    RECUSA = ("dados/backup", "lembrancas", "conversa/nova", "conversa/apagar", "conversa/apagar-todas")

    def test_o_que_o_servidor_recusa_e_os_arquivos_grandes(self):
        """O servidor que recusa o Criar backup, a Memória da IA, a Nova conversa e o Apagar de uma conversa e de todas: o
        aviso de cada um, e nada muda. O arquivo grande demais para a Conversa (15 MB) e para o Importar (30 MB) é recusado
        antes de ir; o arquivo sem nome vira «Foto»."""
        def recusa(route):
            rota = route.request.url.split("/api/", 1)[1].split("?")[0]
            if route.request.method == "POST" and rota in self.RECUSA:
                return route.fulfill(status=500, json={"erro": f"Recusado: {rota}."})
            route.continue_()
        self.publicar_app()
        self.abrir(antes=lambda pg: pg.route("**/api/**", recusa))
        self.pg.fill("#ch-txt", "quanto gastei?")
        self.pg.keyboard.press("Enter")
        self.pg.wait_for_selector('.cab-bts [data-a="ch-nova"]')
        self.pg.click('.cab-bts [data-a="ch-nova"]')
        self.viu("Recusado: conversa/nova.")
        self.assertIn("quanto gastei?", self.pg.inner_text("#app"), "a conversa ficou")
        grande = b"x" * (15 * 1024 * 1024 + 10)
        self.pg.click('[data-a="ch-menu"]')
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-anexar"]')
        fc.value.set_files(files=[{"name": "nota.pdf", "mimeType": "application/pdf", "buffer": grande}], timeout=60000)
        self.viu("O arquivo passa de 15 MB: mande um menor.")
        self.pg.click('[data-a="ch-menu"]')
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-anexar"]')
        fc.value.set_files(files=[{"name": "", "mimeType": "image/png", "buffer": b"\x89PNG"}])
        self.pg.wait_for_selector("text=Foto")
        self.opcoes("apps")
        self.pg.fill("#lembrar-texto", "A Ana paga as contas")
        self.pg.click('[data-a="lembrar-nova"]')
        self.viu("Recusado: lembrancas.")
        self.pg.click('.abas [data-v="dados"]')
        self.pg.click('[data-a="dados-backup"]')
        self.viu("Recusado: dados/backup.")
        self.pg.set_input_files("#dados-arquivo", files=[{"name": "correria.zip", "mimeType": "application/zip", "buffer": b"x" * (30 * 1024 * 1024 + 10)}], timeout=60000)
        self.viu("O arquivo passa de 30 MB, o máximo para importar.")
        self.recarregar()
        self.pg.wait_for_selector('.cab-bts [data-a="conversas"]')
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector('[data-a="conv-apagar"]')
        self.pg.locator('[data-a="conv-apagar"]').first.click()
        self.viu("Recusado: conversa/apagar.")
        self.pg.click('[data-a="dados-pedir"][data-v="conv-todas"]')
        self.pg.click('[data-a="conv-apagar-todas"]')
        self.viu("Recusado: conversa/apagar-todas.")


class ArquivoComATelaRedesenhada(Base):
    def test_o_arquivo_escolhido_nao_se_perde(self):
        """1.158.0 (um defeito do OdisseIA): a tela se redesenha com a janela de escolher o arquivo aberta (lê o servidor a cada
        poucos segundos) e o campo sai da página: a foto, o PDF e o .zip do Importar chegam do mesmo jeito."""
        self.publicar_app()
        self.abrir()
        for n, (acao, nome, tipo) in enumerate((("ch-galeria", "foto.png", "image/png"), ("ch-anexar", "conta.pdf", "application/pdf")), 1):
            self.pg.click('[data-a="ch-menu"]')
            with self.pg.expect_file_chooser() as fc:
                self.pg.click(f'[data-a="{acao}"]')
            self.pg.evaluate("window.CORRERIA_TESTE.render()")
            fc.value.set_files(files=[{"name": nome, "mimeType": tipo, "buffer": b"arquivo inventado"}])
            self.pg.wait_for_function("n => window.CORRERIA_TESTE.S.ch.anexos.length === n", arg=n)
        self.ve(".ch-pe", "conta.pdf")
        self.opcoes("dados")
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="dados-escolher"]')
        self.pg.evaluate("window.CORRERIA_TESTE.render()")
        self.assertFalse(fc.value.element.evaluate("e => e.isConnected"), "o campo tocado saiu da página")
        fc.value.set_files(files=[{"name": "meu.zip", "mimeType": "application/zip", "buffer": b"PK-inventado"}])
        self.ve("#app", "meu.zip")
        self.pg.wait_for_selector('[data-a="dados-importar"]')


class CameraAoVivo(Base):
    CAM = """window.__lenta = 0; navigator.vibrate = () => { throw new Error('sem vibração'); };
      HTMLMediaElement.prototype.play = function () { return Promise.reject(new Error('sem som')); };
      navigator.mediaDevices.getUserMedia = async () => { if (window.__lenta) await new Promise(r => setTimeout(r, window.__lenta));
        const c = document.createElement('canvas'); c.width = 64; c.height = 48; c.getContext('2d').fillRect(0, 0, 64, 48); return c.captureStream(); };"""

    def test_fechar_antes_de_abrir_e_a_foto_sem_vibrar(self):
        """A câmera fechada antes de abrir não fica ligada; o vídeo que não toca sozinho e o celular sem vibração não impedem a
        foto: ela vai para a caixa da Conversa."""
        def antes(pg):
            pg.add_init_script(self.CAM)
            self.trocar("**/api/estado", lambda e: e.update(apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "anexos": ["image/jpeg"]}]), pg)
        self.abrir(antes=antes)
        self.pg.evaluate("window.__lenta = 500")
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.pg.wait_for_selector("#camera")
        self.pg.click('#camera [data-a="cam-fechar"]')
        self.pg.wait_for_selector("#camera", state="detached")
        self.pg.wait_for_timeout(700)
        self.assertEqual(self.pg.locator("#camera").count(), 0, "não abriu depois de fechada")
        self.pg.evaluate("window.__lenta = 0")
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.pg.wait_for_selector('#camera [data-a="cam-foto"]:not([disabled])')
        self.pg.evaluate("Object.defineProperty(document.querySelector('#camera video'), 'videoWidth', { configurable: true, get: () => 0 })")
        self.pg.click('#camera [data-a="cam-foto"]')  # sem o primeiro quadro do vídeo, ainda não fotografa
        self.assertEqual(self.pg.locator("#camera").count(), 1)
        self.pg.evaluate("Object.defineProperty(document.querySelector('#camera video'), 'videoWidth', { configurable: true, get: () => 64 }); Object.defineProperty(document.querySelector('#camera video'), 'videoHeight', { get: () => 48 })")
        self.pg.click('#camera [data-a="cam-foto"]')
        # 1.100.0 (o dono: "Não tem como no chat mandar várias fotos de uma vez?"): a câmera fica aberta para a próxima
        self.pg.wait_for_selector("#camera .cam-pronto")
        self.assertEqual(self.texto("#camera .cam-dica"), "1 foto. Tire outra ou toque em Pronto")
        self.assertEqual(self.texto("#camera .cam-n"), "1")
        self.pg.wait_for_timeout(1100)  # o nome é a hora com os segundos
        self.pg.click('#camera [data-a="cam-foto"]')
        self.pg.wait_for_function("document.querySelector('#camera .cam-n').textContent === '2'")
        self.assertEqual(self.texto("#camera .cam-dica"), "2 fotos. Tire outra ou toque em Pronto")
        self.pg.click('#camera .cam-pronto')
        self.pg.wait_for_selector("#camera", state="detached")
        self.assertEqual(self.pg.locator(".ch-prev").count(), 2, "as duas fotos na caixa")
        self.pg.wait_for_selector("text=Foto ")
        # o Adicionar mais abre a câmera de novo; a sexta foto fecha sozinha, com o aviso
        self.pg.evaluate("window.CORRERIA_TESTE.S.ch.anexos.push(...[1, 2, 3].map(i => ({ nome: 'f' + i + '.jpg', b64: 'data:image/jpeg;base64,AA==' }))); window.CORRERIA_TESTE.render()")
        self.pg.click('[data-a="ch-mais"]')
        self.pg.wait_for_selector('#camera [data-a="cam-foto"]:not([disabled])')
        self.pg.evaluate("Object.defineProperty(document.querySelector('#camera video'), 'videoWidth', { configurable: true, get: () => 64 }); Object.defineProperty(document.querySelector('#camera video'), 'videoHeight', { get: () => 48 })")
        self.pg.click('#camera [data-a="cam-foto"]')
        self.pg.wait_for_selector("#camera", state="detached")
        self.viu("Até 6 arquivos por mensagem.")
        self.assertEqual(self.pg.locator(".ch-prev").count(), 6)
        self.assertEqual(self.pg.locator('[data-a="ch-mais"]').count(), 0, "com 6, sem o Adicionar mais")
        # com as 6, a câmera aberta pelo clipe fecha na primeira, sem pôr a sétima
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.pg.wait_for_selector('#camera [data-a="cam-foto"]:not([disabled])')
        self.pg.evaluate("Object.defineProperty(document.querySelector('#camera video'), 'videoWidth', { configurable: true, get: () => 64 }); Object.defineProperty(document.querySelector('#camera video'), 'videoHeight', { get: () => 48 })")
        self.pg.click('#camera [data-a="cam-foto"]')
        self.pg.wait_for_selector("#camera", state="detached")
        self.assertEqual(self.pg.locator(".ch-prev").count(), 6)


class VariosArquivosEFalar(Base):
    """1.100.0 (o dono: "Não tem como no chat mandar várias fotos de uma vez? E tem como no chat se eu coloco uma foto mesmo
    assim puder mandar um áudio junto?"; "Mesma coisa pode enviar vários arquivos de uma vez e não só um por um")."""
    SOM = FalarComOSomDeMentira.SOM

    def test_varios_arquivos_o_adicionar_mais_e_falar_com_eles(self):
        pedidos = []

        def conversa(r):
            pedidos.append(r.post_data_json)
            return {"mensagens": [{"papel": "eu", "texto": "Lança as duas", "anexo": "3 arquivos"}, {"papel": "ia", "texto": "Li as três."}], "conversa": "c1"}

        def antes(pg):
            pg.add_init_script(self.SOM)
            pg.route("**/api/fala", lambda r: r.fulfill(json={"texto": "Lança as duas"}))
            self.api("**/api/conversa", post=conversa, pg=pg)
            self.trocar("**/api/estado", lambda e: e.update(fala_tela={"pronta": True, "nome": "Whisper"}, apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "anexos": ["image/jpeg", "application/pdf"]}]), pg)
        self.abrir(antes=antes)
        self.assertEqual(self.pg.get_attribute("#ch-arquivo", "multiple"), "", "Escolher arquivo: vários de uma vez")
        self.assertEqual(self.pg.get_attribute("#ch-galeria", "multiple"), "")
        self.pg.click('[data-a="ch-menu"]')
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-anexar"]')
        self.assertTrue(fc.value.is_multiple())
        fc.value.set_files(files=[{"name": "conta.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 inventado"},
                                  {"name": "nota.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 inventado 2"}])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 2")
        self.assertEqual(self.pg.locator(".ch-prev span").all_inner_texts(), ["conta.pdf", "nota.pdf"])
        # o Adicionar mais abre o mesmo seletor de antes
        self.assertEqual(self.texto('[data-a="ch-mais"]'), "Adicionar mais")
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-mais"]')
        self.assertEqual(fc.value.element.get_attribute("id"), "ch-arquivo")
        fc.value.set_files(files=[{"name": "recibo.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 inventado 3"}])
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 3")
        # com os anexos e sem texto: o Falar ao lado do Enviar, sem as perguntas prontas
        self.assertEqual(self.pg.get_attribute("#ch-pri", "data-a"), "ch-enviar")
        self.assertEqual(self.pg.locator(".ch-falar2").count(), 1)
        self.assertEqual(self.pg.locator('[data-a="ch-rapidas"]').count(), 0)
        larg = self.pg.evaluate("[...document.querySelectorAll('.ch-barra .ch-bt')].map(b => Math.round(b.getBoundingClientRect().width))")
        self.assertTrue(all(w == 46 for w in larg), f"os botões redondos do mesmo tamanho ({larg})")
        self.assertFalse(self.pg.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.pg.click(".ch-falar2")
        self.pg.wait_for_selector('[data-a="ch-falar-x"]')
        self.assertEqual(self.pg.locator(".ch-falar2").count(), 0, "ouvindo: só o Pronto")
        self.pg.wait_for_function("() => !!window.__no")
        self.pg.evaluate("window.__falar(3)")
        self.pg.click('[data-a="ch-falar"]')
        self.pg.wait_for_selector("text=Li as três.")
        self.assertEqual(len(pedidos), 1)
        self.assertEqual(pedidos[0]["texto"], "Lança as duas", "o que falou vai com os arquivos")
        self.assertEqual([a["nome"] for a in pedidos[0]["anexos"]], ["conta.pdf", "nota.pdf", "recibo.pdf"])
        self.assertEqual(self.pg.locator(".ch-prev").count(), 0)
        # escrevendo, o Falar some (o Enviar manda o texto)
        self.pg.set_input_files("#ch-galeria", files=[{"name": "foto.jpg", "mimeType": "image/jpeg", "buffer": b"\xff\xd8\xff\xe0foto"}])
        self.pg.wait_for_selector(".ch-falar2")
        self.pg.fill("#ch-txt", "Essa também")
        self.pg.wait_for_selector(".ch-falar2", state="detached")
        self.pg.fill("#ch-txt", "")
        self.pg.wait_for_selector(".ch-falar2")

    def test_no_app_do_android_de_um_em_um(self):
        """No app do Home Assistant no Android, escolhendo vários, nada chega: os dois seletores de um em um, com o Adicionar
        mais embaixo."""
        self.abrir(user_agent="Mozilla/5.0 (Linux; Android 14) Home Assistant/2026.11.0", antes=lambda pg: self.trocar("**/api/estado", lambda e: e.update(apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "anexos": ["image/jpeg"]}]), pg))
        self.assertIsNone(self.pg.get_attribute("#ch-arquivo", "multiple"))
        self.assertIsNone(self.pg.get_attribute("#ch-galeria", "multiple"))
        self.pg.set_input_files("#ch-galeria", files=[{"name": "a.jpg", "mimeType": "image/jpeg", "buffer": b"\xff\xd8\xff\xe0foto"}])
        self.pg.wait_for_selector('[data-a="ch-mais"]')
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-mais"]')
        self.assertEqual(fc.value.element.get_attribute("id"), "ch-galeria", "sem uma escolha antes, a galeria")


    def test_1_103_colar_a_foto(self):
        """1.103.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): o Ctrl+V com uma foto
        ou um PDF na área de transferência anexa como o clipe; o texto colado continua indo para a caixa."""
        pedidos = []

        def conversa(r):
            pedidos.append(r.post_data_json)
            return {"mensagens": [{"papel": "eu", "texto": "Essa", "anexo": "2 arquivos"}, {"papel": "ia", "texto": "Li as duas."}], "conversa": "c1"}

        def antes(pg):
            self.api("**/api/conversa", post=conversa, pg=pg)
            self.trocar("**/api/estado", lambda e: e.update(apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "anexos": ["image/jpeg", "application/pdf"]}]), pg)
        self.abrir(antes=antes)
        colar = """async tipos => {
          const c = document.createElement('canvas'); c.width = c.height = 8; c.getContext('2d').fillRect(0, 0, 8, 8);
          const png = await new Promise(r => c.toBlob(r, 'image/png'));
          const dt = new DataTransfer();
          for (const t of tipos) {
            if (t === 'texto') dt.setData('text/plain', 'oi');
            else dt.items.add(t === 'pdf' ? new File(['%PDF-1.4 x'], 'conta.pdf', {type: 'application/pdf'}) : new File([png], 'image.png', {type: 'image/png'}));
          }
          const ev = new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true});
          document.querySelector('#ch-txt').dispatchEvent(ev);
          return ev.defaultPrevented;
        }"""
        self.assertFalse(self.pg.evaluate(colar, ["texto"]), "só texto: a caixa recebe")
        self.assertEqual(self.pg.locator(".ch-prev").count(), 0)
        self.assertTrue(self.pg.evaluate(colar, ["foto", "pdf"]), "uma foto e um PDF de uma vez")
        self.pg.wait_for_function("document.querySelectorAll('.ch-prev').length === 2")
        self.assertEqual(self.pg.locator(".ch-prev img").count(), 1, "a foto com a miniatura")
        self.assertEqual(self.pg.locator('[data-a="ch-mais"]').count(), 1)
        with self.pg.expect_file_chooser() as fc:
            self.pg.click('[data-a="ch-mais"]')
        self.assertEqual(fc.value.element.get_attribute("id"), "ch-arquivo", "o Adicionar mais abre os arquivos")
        fc.value.set_files(files=[])
        self.pg.fill("#ch-txt", "Essa")
        self.pg.click("#ch-pri")
        self.pg.wait_for_selector("text=Li as duas.")
        self.assertEqual([a["nome"] for a in pedidos[0]["anexos"]], ["image.png", "conta.pdf"])
        self.assertTrue(pedidos[0]["anexos"][0]["b64"].startswith("data:image/jpeg"), "a foto colada vai em JPEG, como a da galeria")


class Conversas(Base):
    def test_procurar_apagar_e_apagar_todas(self):
        """A lista das conversas: procurar acha no servidor (o trecho da mensagem), uma achada sai pela lixeira, nenhuma com
        isso diz; o Apagar todas pede a confirmação; abrir uma que sumiu avisa e lê a lista de novo."""
        lista = [{"id": "c1", "titulo": "Contas do mês", "atualizada": AGORA, "mensagens": 1, "aberta": True},
                 {"id": "c2", "titulo": "Viagem", "atualizada": "2026-11-20T10:00:00-03:00", "mensagens": 3}]

        def conversas(r):
            q = (r.url.split("q=") + [""])[1]
            if q == "nada":
                return {"conversas": []}
            if q:
                return {"conversas": [dict(lista[1], trecho="…passagem de ônibus…")]}
            return {"conversas": lista}
        self.abrir(antes=lambda pg: (self.api("**/api/conversas*", get=conversas, pg=pg), self.api("**/api/conversa/apagar", post={"mensagens": [], "conversa": "c1", "conversas": lista[:1]}, pg=pg),
                                     self.api("**/api/conversa/abrir", post="Essa conversa não existe mais.", pg=pg), self.api("**/api/conversa/apagar-todas", post={"mensagens": [], "conversas": []}, pg=pg)))
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector(".conv-lista")
        self.ve(".conv-lista", "Contas do mês", "1 mensagem · aberta", "Viagem", "3 mensagens")
        self.pg.fill("#busca-conv", "nada")
        self.pg.wait_for_selector("#conv-corpo >> text=Nada com esse nome. Tente outra palavra.")
        self.pg.fill("#busca-conv", "onibus")
        self.pg.wait_for_selector(".conv-trecho")
        self.pg.click('[data-a="conv-apagar"][data-v="c2"]')
        self.viu("Conversa apagada")
        self.pg.wait_for_selector(".conv-trecho", state="detached")
        self.pg.click('[data-a="busca-limpar"][data-v="conv"]')
        self.pg.click('[data-a="conv-abrir"][data-v="c1"]')
        self.viu("Essa conversa não existe mais.")
        self.pg.click('[data-a="dados-pedir"][data-v="conv-todas"]')
        self.ve(".dados-conf", "Apagar as 2 conversas?")  # a lista lida de novo, depois do abrir que falhou
        self.pg.click('[data-a="conv-apagar-todas"]')
        self.viu("Conversas apagadas")


class Celular(Base):
    def test_nada_abre_o_teclado_sozinho(self):
        """No celular (o dedo, sem mouse): o toque na caixa põe o foco; logo depois de sair dela, o app ainda pode pôr o foco
        de volta; passado o tempo, o foco que o app põe num campo não vale (o teclado não abre sozinho), como o do Outro
        tempo de um quadro; o toque no rótulo de um campo vale."""
        import os
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:  # os blocos da Tela cheia
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.145.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.publicar_app()  # 1.158.0: sem nenhum app, a caixa fica apagada
        self.abrir(has_touch=True, is_mobile=True)
        self.assertTrue(self.pg.evaluate("matchMedia('(hover: none) and (pointer: coarse)').matches"))
        self.pg.tap("#ch-txt")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "ch-txt", "o toque põe o foco")
        self.pg.evaluate("document.activeElement.blur(); document.querySelector('#ch-txt').focus()")
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "ch-txt", "logo depois de sair, o app pode voltar o foco")
        self.pg.evaluate("document.activeElement.blur()")
        self.pg.wait_for_timeout(1700)
        self.pg.evaluate("document.querySelector('#ch-txt').focus()")
        self.assertNotEqual(self.pg.evaluate("document.activeElement.id"), "ch-txt", "o foco que o app põe sozinho não vale")
        self.pg.tap('.cab-bts [data-a="mais"]')
        self.pg.tap('.mais-menu [data-a="opcoes"]')
        self.pg.tap('.abas [data-v="whatsapp"]')
        self.pg.tap('[data-a="whatsapp"]')
        self.pg.wait_for_selector('label[for="f-numero"]')
        self.pg.tap('label[for="f-numero"]')
        self.assertEqual(self.pg.evaluate("document.activeElement.id"), "f-numero", "o toque no rótulo vale")
        self.pg.evaluate("document.activeElement.blur()")
        self.pg.wait_for_timeout(1700)
        self.pg.tap('[data-a="voltar"]')
        self.pg.tap('.mais-menu [data-a="tela-quadros"]')
        self.pg.tap('#qd-esq_baixo [data-a="qd-tempo-outro"]')
        self.pg.wait_for_selector("#qd-outro-esq_baixo")
        self.pg.wait_for_timeout(200)
        self.assertNotEqual(self.pg.evaluate("document.activeElement.tagName"), "INPUT", "o campo dos segundos não pega o foco sozinho")


RONDAS_EU = {**RONDAS, "aviso": {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}, {"id": "person.beto", "nome": "Beto", "celular": True}]}}


class Rondas2(Base):
    def antes(self, pg, estado=None):
        self.trocar("**/api/estado", lambda e: e.update(rondas={**(e.get("rondas") or {}), "ligado": True, "escolha": True, **(estado or {})}), pg)
        self.api("**/api/rondas", get=RONDAS_EU, pg=pg)
        self.api("**/api/ronda", post={"mensagens": [{"papel": "ia", "texto": "Na sala?"}], "conversa": "c1", "ronda": {"ativa": etapa(1)}}, pg=pg)
        self.api("**/api/ronda/testar", post={"ok": True}, pg=pg)

    def test_comecar_pelo_mais_e_o_aviso_de_cada_ronda(self):
        """As rondas: escolhido o cômodo, a Conversa com a ronda (1.137.1: o Começar de Mais › Rondas saiu, começa-se pelas
        rondas); em Mais › Rondas, a chave do aviso de uma ronda desliga e liga de novo com o prazo de antes."""
        self.publicar_app()
        S.gravar_config({"rondas_on": True})
        self.abrir(antes=self.antes)
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.pg.wait_for_selector('[data-a="ronda-ir"][data-onde="Sala"]')
        self.pg.click('[data-a="ronda-ir"][data-onde="Sala"]')
        self.pg.wait_for_selector(".ch-ronda")
        self.assertEqual(self.pg.get_attribute("body", "data-tela"), "conversa")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.click('[data-a="ronda-aviso"][data-r="casa"]')
        self.viu("Aviso de ronda desligado")
        self.pg.click('[data-a="ronda-aviso"][data-r="casa"]')
        self.viu("Aviso de ronda ligado")
        self.assertEqual(S.ler_config()["ronda_prazos"]["casa"], 3, "volta com o prazo de antes")

    def test_aviso_no_celular_quem_recebe_e_testar(self):
        """Configurações › Opções › Rondas: ligar o Avisar no celular sem ninguém começa com você; o Horário; Quem recebe põe e
        tira; o Testar no meu celular manda o aviso."""
        self.publicar_app()
        self.abrir(antes=lambda pg: self.antes(pg, {"celular": False, "para": []}))
        self.opcoes("opcoes")
        self.pg.click('[data-a="ronda-celular"]')
        self.viu("Aviso no celular ligado")
        self.assertEqual(S.ler_config().get("ronda_para"), ["person.ana"], "começa com você")
        self.pg.unroute("**/api/estado")
        self.trocar("**/api/estado", lambda e: e.update(rondas={**(e.get("rondas") or {}), "ligado": True, "escolha": True, "celular": True, "para": ["person.ana"], "hora": "09:00"}))
        self.recarregar()
        self.pg.wait_for_selector("#ch-txt")
        self.opcoes("opcoes")
        self.pg.wait_for_selector("#ronda-aviso .quem-p")
        self.pg.select_option("#ronda-hora", "08:30")
        self.viu("Aviso às 08:30")
        self.pg.click('#ronda-aviso [data-a="ronda-pessoa"][data-v="person.beto"]')
        for _ in range(30):
            if "person.beto" in (S.ler_config().get("ronda_para") or []):
                break
            self.pg.wait_for_timeout(100)
        self.assertIn("person.beto", S.ler_config()["ronda_para"])
        self.pg.click('#ronda-aviso [data-a="ronda-testar"]')
        self.viu("Aviso enviado para o seu celular.")


class EditorSemSalvar(Base):
    def test_a_pergunta_de_salvar_no_editor_da_ronda(self):
        """A Nova ronda com um nome escrito: o Esc pergunta «Salvar as mudanças?»; tocar fora continua; Descartar fecha sem
        salvar; e, de novo, o Salvar da pergunta salva."""
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        salvos = []
        self.abrir(antes=lambda pg: (self.api("**/api/rondas", get=RONDAS, pg=pg),
                                     self.api("**/api/rondas/editor", get=editor(), post=lambda r: (salvos.append(json.loads(r.post_data)), editor())[1], pg=pg)))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.keyboard.press("F2")  # a Nova ronda da tela
        self.pg.wait_for_selector("#janela #rd-nome")
        self.pg.fill("#rd-nome", "Ronda do quintal")
        self.pg.click('#janela [data-a="rd-add"][data-v="mais.luzes"]')
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#sair")
        self.pg.click("#sair", position={"x": 5, "y": 5})
        self.pg.wait_for_selector("#sair", state="detached")
        self.pg.keyboard.press("Escape")
        self.pg.click('[data-a="sair-descartar"]')
        self.pg.wait_for_selector("#janela", state="detached")
        self.assertEqual(salvos, [])
        self.pg.click('[data-aqui="rd-editar"]')
        self.pg.fill("#rd-nome", "Ronda do quintal")
        self.pg.click('#janela [data-a="rd-add"][data-v="mais.luzes"]')
        self.pg.keyboard.press("Escape")
        self.pg.click('[data-a="sair-salvar"]')
        self.viu("Ronda salva")
        self.assertEqual(salvos[-1]["ronda"]["nome"], "Ronda do quintal")


class AdicionarDaTela(Base):
    """1.109.0 (o dono: "no correria padroniza o adicionar igual nos outros apps, cor em vermelho, e o adicionar deve ser o
    principal, então se eu estar em rondas, o botão novo ronda deve sumir e o adicionar deve abrir para criar nova ronda";
    "mesma coisa o botão novo quadro, deve sumir lá de baixo e o adicionar deve abrir ela")."""
    SENSORES = EditorDoQuadro.SENSORES
    sensores = EditorDoQuadro.sensores

    def botao(self):
        """O Adicionar do alto (de uma vez só: a tela pode se desenhar de novo no meio)."""
        return self.pg.evaluate("""() => { const b = document.querySelector('#app .cab-bts [data-a="adicionar"]'); const c = getComputedStyle(b);
            return [b.getAttribute('data-aqui'), b.getAttribute('aria-label'), b.getAttribute('aria-haspopup'), c.backgroundColor, c.color]; }""")

    def test_1_109_nas_rondas_o_adicionar_e_a_nova_ronda(self):
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        self.abrir(antes=lambda pg: (self.api("**/api/rondas", get=RONDAS, pg=pg), self.api("**/api/rondas/editor", get=editor(), pg=pg)))
        b = self.botao()
        self.assertEqual(b[:3], [None, "Adicionar", "true"], "na Conversa, o menu dos apps")
        self.assertEqual(b[3:], ["rgb(200, 60, 10)", "rgb(255, 255, 255)"], "em laranja, como o Nova e o Adicionar dos outros apps")
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-casa")
        self.assertEqual(self.botao(), ["rd-editar", "Adicionar: nova ronda", None, "rgb(200, 60, 10)", "rgb(255, 255, 255)"])
        self.assertEqual(self.pg.locator("#ronda-suas, #app .nova-fim").count(), 0, "a Nova ronda do fim sumiu")
        self.pg.click('#app [data-a="adicionar"]')
        self.pg.wait_for_selector("#janela #rd-nome")
        self.assertEqual(self.texto("#janela .jn-cab h2"), "Nova ronda")
        self.assertEqual(self.pg.locator("#nv-menu").count(), 0, "não abre o menu dos apps")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#janela", state="detached")
        self.pg.keyboard.press("F2")  # o F2 é o mesmo Adicionar
        self.pg.wait_for_selector("#janela #rd-nome")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#janela", state="detached")
        # fora das Rondas, o menu dos apps de novo
        self.pg.click('[data-a="voltar"]')
        self.pg.wait_for_selector(".mais-menu")
        self.assertEqual(self.botao()[:3], [None, "Adicionar", "true"])
        # 1.150.1 (o dono: "no correria o F2 deve abrir o Adicionar"): o F2 também abre o menu dos apps
        self.pg.keyboard.press("F2")
        self.pg.wait_for_selector("#nv-menu .nv-caixa")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-menu", state="detached")

    def test_1_109_sem_nenhuma_ronda_o_botao_do_fim_fica(self):
        S.gravar_config({"rondas_on": True})
        self.publicar_app()
        self.abrir(antes=lambda pg: self.api("**/api/rondas", get={**RONDAS, "rondas": []}, pg=pg))
        self.pg.click('.cab-bts [data-a="mais"]')
        self.pg.click('.mais-menu [data-a="tela-rondas"]')
        self.pg.wait_for_selector("#ronda-suas")
        self.assertEqual(self.texto("#ronda-suas .btn"), "Nova ronda", "com a lista vazia, a Nova ronda do fim continua")
        self.assertEqual(self.pg.locator('#app .cab-bts [data-aqui="rd-editar"]').count(), 1)

    def test_1_109_nos_quadros_o_adicionar_e_o_novo_quadro(self):
        self.abrir(antes=self.sensores)  # nenhum app ligado: o Adicionar aparece pelos Quadros
        self.assertEqual(self.pg.locator('#app [data-a="adicionar"]').count(), 0, "na Conversa, sem app ligado, sem o Adicionar")
        self.quadros()
        self.assertEqual(self.botao(), ["qd-nova", "Adicionar: novo quadro", None, "rgb(200, 60, 10)", "rgb(255, 255, 255)"])
        self.pg.set_viewport_size({"width": 1280, "height": 800})
        self.pg.wait_for_function("""() => (document.querySelector('#app .cab-bts [data-a="adicionar"]') || {}).textContent === 'Adicionar'""")  # no computador, com o nome
        self.assertEqual(self.pg.locator("#quadro-listas .nova-fim").count(), 0, "o Novo quadro do fim sumiu")
        self.pg.click('#app [data-a="adicionar"]')
        self.pg.wait_for_selector("#janela #qd-editor")
        self.assertEqual((self.texto("#janela .jn-cab h2"), self.pg.locator("#nv-menu").count()), ("Novo quadro", 0))
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#janela", state="detached")
        self.pg.keyboard.press("F2")
        self.pg.wait_for_selector("#janela #qd-editor")


class Varios(Base):
    def test_o_app_que_nao_abre(self):
        """Sem a resposta do servidor ao abrir, a tela diz que não conseguiu abrir e o porquê, com o Tentar de novo (1.158.0)."""
        self.abrir(espera="div.boot", antes=lambda pg: self.falhar("**/api/estado", "O servidor caiu.", pg=pg))
        self.assertEqual(self.texto(".boot .lead"), "Não consegui abrir o CorrerIA. O servidor caiu.")
        self.pg.unroute("**/api/estado")
        self.pg.click('.boot [data-a="de-novo"]')
        self.pg.wait_for_selector("#ch-txt")

    def test_copiar_com_a_area_de_transferencia(self):
        """Com a área de transferência (https), o Copiar copia e diz Copiado."""
        self.abrir(permissions=["clipboard-read", "clipboard-write"])
        self.opcoes("whatsapp")
        self.pg.click('[data-a="whatsapp"]')
        self.pg.click('[data-a="copiar"][data-v="f-verif"]')
        self.viu("Copiado")
        self.assertEqual(self.pg.evaluate("navigator.clipboard.readText()"), self.pg.input_value("#f-verif"))

    def test_na_barra_lateral_apagar_todas(self):
        """No computador, o Apagar todas da barra lateral pergunta ali mesmo; o Cancelar volta."""
        self.publicar_app()
        self.abrir(largura=1280, altura=900, antes=lambda pg: self.api("**/api/conversas*", get={"conversas": [{"id": "c1", "titulo": "Contas", "atualizada": AGORA, "mensagens": 1}]}, pg=pg))
        self.pg.click('#lado [data-a="conv-todas-lado"]')
        self.ve("#lado .side-conf", "Apagar a conversa?")
        self.pg.focus('#lado [data-a="lado-todas-nao"]')
        self.pg.keyboard.press("Tab")  # 1.170.0: num grupo de escolhas o Tab pulava o segundo botão da pergunta
        self.assertEqual(self.pg.evaluate("document.activeElement.dataset.a"), "conv-apagar-todas")
        self.pg.click('#lado [data-a="lado-todas-nao"]')
        self.pg.wait_for_selector("#lado .side-conf", state="detached")

    def test_fechar_tudo_vale_para_todas_as_abas(self):
        """Configurações: o Fechar tudo ao lado da busca fecha os cartões de todas as abas, e o Abrir tudo abre de novo
        (1.86.1: o botão tinha ficado sem o data-todas e só fechava a aba aberta)."""
        self.abrir()
        self.opcoes("apps")
        self.assertIsNotNone(self.pg.get_attribute(".busca-linha .dobrar-tudo", "data-todas"))
        self.pg.click(".busca-linha .dobrar-tudo")
        self.pg.wait_for_function("() => JSON.parse(localStorage.getItem('correria-fechadas') || '[]').includes('Tema')")
        self.pg.click('.abas [data-v="aparencia"]')
        self.pg.wait_for_selector("#tema.fechada")
        self.pg.click(".busca-linha .dobrar-tudo")
        self.pg.wait_for_selector("#tema:not(.fechada)")


class Chaves(Base):
    def duas(self, sel, *avisos):
        """Toca na chave uma vez por aviso esperado (liga e desliga, ou o contrário)."""
        for a in avisos:
            self.pg.click(sel)
            self.viu(a)

    def vezes(self, sel, n):
        """Toca n vezes, cada uma esperando o aviso seguinte."""
        for _ in range(n):
            antes = self.pg.evaluate("(window.__avisos || []).length")
            self.pg.click(sel)
            self.pg.wait_for_function("n => (window.__avisos || []).length > n", arg=antes)

    def test_cada_chave_liga_e_desliga(self):
        """Cada chave das Configurações liga e desliga de novo, com o aviso de cada vez: a Casa, o WhatsApp, o conector, o
        Resumo do dia e o da semana (com quem recebe), as Rondas, os Quadros, a
        Tela cheia e o Quadro no painel."""
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w") as f:
            json.dump({"app": "CronologIA", "nome": "CronologIA", "versao": "1.95.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        gente = {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True}]}
        p = mock.patch.object(S, "pessoas_do_aviso", lambda u: gente)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(S.salvar_config, {"resumo": False, "resumo_semana": False, "resumo_para": [], "ronda_para": [], "ronda_aviso": False, "rondas_on": False, "cheia": False, "quadros_on": False, "casa": True, "whatsapp": False, "mcp": False})
        self.abrir()
        self.opcoes("apps")
        self.duas('[data-a="casa"]', "Casa desligada", "Casa ligada")
        self.pg.click('.abas [data-v="whatsapp"]')
        self.duas('[data-a="whatsapp"]', "WhatsApp ligado", "WhatsApp desligado")
        self.pg.click('.abas [data-v="mcp"]')
        self.duas('[data-a="mcp"]', "Conector ligado", "Conector desligado")
        self.pg.click('.abas [data-v="opcoes"]')
        self.pg.wait_for_selector('.abas [data-v="opcoes"].on')
        self.duas('[data-a="resumo-dia"]', "Resumo do dia ligado")
        self.duas('[data-a="resumo-semana"]', "Resumo da semana ligado", "Resumo da semana desligado")
        p = '#resumo-aviso [data-a="resumo-pessoa"]'
        self.pg.click(p)
        self.pg.wait_for_selector(p + '[aria-pressed="true"]')
        self.pg.click(p)
        self.pg.wait_for_selector(p + '[aria-pressed="false"]')
        self.duas('[data-a="resumo-dia"]', "Resumo do dia desligado")
        self.vezes('[data-a="rondas-ligar"]', 2)  # liga e desliga (as rondas valem com a IA do Home Assistant)
        for sel in ('[data-a="quadros-ligar"]', '[data-a="cheia-ligar"]'):  # ligados, para o Quadro no painel aparecer
            self.vezes(sel, 2 if self.pg.get_attribute(sel, "aria-checked") == "true" else 1)
        self.vezes('[data-a="qd-ligar"]', 2)
        self.duas('[data-a="cheia-ligar"]', "Tela cheia desligada")


class Copiar(Base):
    def test_copiar_sem_a_area_de_transferencia(self):
        """Em http, sem a área de transferência: o Copiar seleciona o texto e diz como copiar."""
        self.abrir(antes=lambda pg: pg.add_init_script("Object.defineProperty(navigator, 'clipboard', { configurable: true, value: undefined })"))
        self.opcoes("whatsapp")
        self.pg.click('[data-a="whatsapp"]')
        self.pg.wait_for_selector('[data-a="copiar"][data-v="f-verif"]')
        self.pg.click('[data-a="copiar"][data-v="f-verif"]')
        self.viu("Toque e segure no texto para copiar")



class RespostasSemOsCampos(Base):
    def test_conversa_conversas_memoria_e_erro_sem_corpo(self):
        """Um servidor de outra versão que responde sem os campos (a conversa, a lista, a Memória da IA): a tela fica com
        listas vazias, sem erro. O erro sem corpo nenhum vira «O CorrerIA não respondeu.» (1.158.0: era «Erro 500»)."""
        self.publicar_app()
        conversas = {"conversas": [{"id": "c1", "titulo": "Ana e a feira", "atualizada": AGORA}]}

        def rotas(pg):
            self.api("**/api/conversa", post={}, pg=pg)
            self.api("**/api/conversa/nova", post={}, pg=pg)
            self.api("**/api/conversa/abrir", post={}, pg=pg)
            self.api("**/api/conversa/apagar", post={}, pg=pg)
            self.api("**/api/conversas*", get=conversas, pg=pg)
            self.api("**/api/lembrancas", get={}, post={}, pg=pg)
            self.falhar("**/api/dados", erro=None, pg=pg)
        self.abrir(antes=rotas)
        self.pg.fill("#ch-txt", "Oi")
        self.pg.click('[data-a="ch-enviar"]')
        self.pg.wait_for_timeout(600)  # a resposta sem as mensagens: a conversa fica vazia
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector('[data-a="conv-abrir"][data-v="c1"]')
        self.pg.click('[data-a="conv-abrir"][data-v="c1"]')
        self.pg.wait_for_selector("#ch-txt")
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.click('[data-a="conv-apagar"][data-v="c1"]')
        self.viu("Conversa apagada")
        self.pg.click('[data-a="voltar"]')
        self.opcoes("apps")
        self.pg.wait_for_selector("#lembrar-texto")
        self.pg.fill("#lembrar-texto", "Beto acorda cedo")
        self.pg.click('[data-a="lembrar-nova"]')
        self.pg.click('.abas [data-v="dados"]')
        self.pg.click('[data-a="janela"][data-v="versoes"]')
        self.ve("#janela", "O CorrerIA não respondeu.", "Tentar de novo")



class HistoricoDoNavegador(Base):
    antes_rondas = Rondas.antes_rondas

    def test_entradas_de_uma_tela_que_ja_fechou(self):
        """O Voltar e o Avançar do navegador chegam a uma entrada de uma tela que já não está aberta: as Rondas ainda não
        lidas (lê), o editor de uma ronda (as Rondas) e a escolha da ronda (a Conversa). E a ronda feita ontem diz «ontem»."""
        self.publicar_app()
        rondas = json.loads(json.dumps(RONDAS))
        rondas["ultimas_de"]["casa"]["Sala"] = 1
        self.abrir(antes=lambda pg: self.antes_rondas(pg, rondas))
        ir = "t => { history.pushState({ tela: t }, ''); history.pushState({ tela: '' }, ''); history.back(); }"
        self.pg.evaluate(ir, "rondas")
        self.pg.wait_for_selector(".ronda-card")
        self.pg.evaluate(ir, "ronda-editor")
        self.pg.wait_for_selector(".ronda-card")
        self.assertEqual(self.pg.locator("#janela .janela").count(), 0, "sem o editor aberto, as Rondas")
        self.pg.evaluate(ir, "ronda-escolha")
        self.pg.wait_for_selector("#ch-txt")
        self.pg.click('.cab-bts [data-a="rondas"]')
        self.ve('[data-a="ronda-ir"][data-onde="Sala"]', "feita ontem")



class ConfiguracoesComPouco(Base):
    def test_uso_sem_tipos_casa_de_fora_e_app_que_nao_faz_nada(self):
        """O Uso da IA de um dia só, sem os tipos e sem as últimas chamadas, sem a lista das IAs; a Casa fora do Home
        Assistant; um app sem ferramentas, sem conversa e sem arquivos. Depois, o Uso sem nenhum dia: sem o cartão."""
        def mudar(e):
            e["apps"] = [{"app": "memoria", "nome": "MemorIA", "assunto": "anotações"}]
            e["uso_ia"] = {"hoje": {"chamadas": 0}, "semana": {"chamadas": 0}, "mes": {"chamadas": 0}, "dias": [{"dia": "2026-12-01", "chamadas": 0}]}
            e.pop("ias", None)
            e.pop("ia", None)
            e["casa"] = {**(e.get("casa") or {}), "ligado": True, "disponivel": False}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", mudar, pg))
        self.aba("apps")
        self.assertEqual(self.ve("#uso", "Este mês").count("Hoje"), 1, "1.158.0: o número de hoje, só no quadrinho")
        self.assertNotIn("Últimos pedidos (", self.pg.inner_text("#uso"))
        self.assertNotIn("O consumo exato", self.pg.inner_text("#uso"))
        self.assertEqual(self.pg.locator("#apps .app-l small.le").count(), 0, "o app que não faz nada: sem a linha")
        if self.pg.locator("#casa").count():
            self.ve("#casa", "Só dentro do Home Assistant.")
        self.pg.fill("#busca-config", "pedidos")  # 1.137.0: «chamada» virou «pedido»
        self.pg.wait_for_selector("#uso")
        self.pg.fill("#busca-config", "")

        def sem_dias(e):
            e["uso_ia"] = {"hoje": {"chamadas": 0}, "dias": []}
        self.com_estado(sem_dias)
        self.aba("apps")
        self.assertEqual(self.pg.locator("#uso").count(), 0)



class QuadroNaTelaCheia(Base):
    PAGINAS = [{"id": "a", "titulo": "Ar", "bloco": "esq_baixo", "estilo": "cartoes", "ic": "snowflake", "colunas": 2, "linhas": []},
               {"id": "placar", "titulo": "Placar", "bloco": "meio_baixo", "placar": True, "tamanho": "compacto"},
               {"id": "aseguir", "titulo": "A seguir", "bloco": "meio_cima", "fixo": "aseguir"},
               {"id": "tempo", "titulo": "Tempo", "bloco": "dir_baixo", "tempo": {"un": "°C", "dias": []}, "linhas": []}]

    def test_o_quadro_ligado_desligado_e_que_falha(self):
        """O /api/quadro sem as páginas e sem os tempos, desligado e que falha; uma página com o modo, as colunas, o Placar
        compacto, um fixo e o tempo; a seta de um bloco com um passo que não vale. A tela não quebra e o painel recebe."""
        respostas = [{"ligado": True}]

        def quadro(route):
            r = respostas[0]
            if r is None:
                return route.fulfill(status=500, json={"erro": "caiu"})
            route.fulfill(json=r)

        def antes(pg):
            def mudar(e):
                e["painel"] = "/api/hassio_ingress/AbC123_-xyz/?painel=1"
                e["cheia"] = True
            self.trocar("**/api/estado", mudar, pg)
            pg.route("**/api/quadro", quadro)
            pg.route("**/api/hassio_ingress/**", lambda r: r.fulfill(body=T.Tela.PAINEL_FALSO, content_type="text/html"))
            pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.abrir(largura=1440, altura=900, antes=antes)

        def entrar(blocos):
            self.pg.click('[data-a="cheia"]')
            self.pg.wait_for_selector("body.cheia #painel", state="attached")
            self.pg.frame_locator("#painel").locator("body").wait_for(state="attached")
            fr = T.esperar_quadro(self.pg, lambda u: "hassio_ingress" in u)
            fr.evaluate("b => { window.__m = []; addEventListener('message', (e) => __m.push(e.data)); parent.postMessage({ painel: 'pronto', blocos: b, tem: { aseguir: true } }, location.origin); }", blocos)
            fr.wait_for_function("() => window.__m.some((m) => m && 'blocos' in m)")
            return fr

        def sair():
            self.pg.keyboard.press("Escape")
            self.pg.wait_for_selector("body:not(.cheia)")
        fr = entrar(2)
        fr.evaluate("parent.postMessage({ painel: 'quadro', bloco: 'esquerda', passo: 5 }, location.origin)")
        sair()
        respostas[0] = {"ligado": False}
        fr = entrar(9)
        self.assertIsNone(fr.evaluate("window.__m.filter((m) => m && 'blocos' in m).at(-1).blocos"), "desligado: o painel de sempre")
        sair()
        respostas[0] = {"ligado": True, "paginas": self.PAGINAS, "trocas": {"esq_baixo": 30}}
        fr = entrar(9)
        fr.wait_for_function("() => window.__m.some((m) => m && m.blocos && m.blocos.esq_baixo)")
        b = fr.evaluate("window.__m.filter((m) => m && m.blocos && m.blocos.esq_baixo).at(-1).blocos")
        self.assertEqual((b["esq_baixo"]["estilo"], b["esq_baixo"]["colunas"]), ("cartoes", 2))
        self.assertEqual(b["meio_baixo"]["tamanho"], "compacto")
        self.assertEqual(b["meio_cima"]["fixo"], "aseguir")
        self.assertIn("tempo", b["dir_baixo"])
        sair()
        respostas[0] = None
        fr = entrar(9)
        # o pedido do painel: vazio não vai; a resposta sem as mensagens e a da IA sem texto
        self.api("**/api/conversa", post={"mensagens": [{"papel": "eu", "texto": "Liga a luz"}, {"papel": "ia"}]})
        fr.evaluate("parent.postMessage({ painel: 'pedir' }, location.origin); parent.postMessage({ painel: 'pedir', texto: 'Liga a luz' }, location.origin)")
        fr.wait_for_function("() => window.__m.some((m) => m && m.pedido && m.pedido.enviando === false)")
        self.assertEqual(fr.evaluate("window.__m.filter((m) => m && m.pedido).at(-1).pedido.resposta"), "")
        self.pg.unroute("**/api/conversa")
        self.api("**/api/conversa", post={})
        fr.evaluate("parent.postMessage({ painel: 'pedir', texto: 'De novo' }, location.origin)")
        fr.wait_for_function("() => window.__m.filter((m) => m && m.pedido && m.pedido.enviando === false).length >= 2")
        sair()



class EditorDoQuadroComPouco(Base):
    def test_modelos_de_outra_versao_e_a_busca_que_falha(self):
        """Um quadro pronto que ainda não está disponível e um que a tela não conhece (sem o ícone dele); sem os tempos dos
        blocos; a busca de sensores sem a lista, com sensores sem valor nem cômodo, e que falha. O X sem mudança fecha."""
        respostas = [{}]

        def sensores(route):
            r = respostas[0]
            if r is None:
                return route.fulfill(status=500, json={"erro": "A busca caiu."})
            route.fulfill(json=r)

        def antes(pg):
            def mudar(e):
                q = e["quadro"]
                q["modelos"] = [{"tipo": "luzes", "nome": "Luzes acesas", "texto": "As luzes", "disponivel": False},
                                {"tipo": "um_novo", "nome": "Um novo", "texto": "De outra versão", "disponivel": True}]
                q.pop("trocas", None)
            self.trocar("**/api/estado", mudar, pg)
            pg.route("**/api/quadro/sensores*", sensores)
        self.abrir(antes=antes)
        self.quadros()
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        self.assertTrue(self.pg.is_disabled('[data-a="qd-modelo"][data-v="luzes"]'), "o que não está disponível fica apagado")
        self.pg.fill("#qd-busca", "sala")
        self.pg.wait_for_timeout(500)
        respostas[0] = {"sensores": [{"id": "sensor.x", "nome": "Sensor X"}]}
        self.pg.fill("#qd-busca", "sensor")
        self.pg.wait_for_selector('[data-a="qd-por"][data-v="sensor.x"]')
        respostas[0] = None
        self.pg.fill("#qd-busca", "outro")
        self.viu("A busca caiu.")
        self.pg.click('[data-a="qd-modelo"][data-v="um_novo"]')
        self.pg.click("#qd-pronto > .dobra-campo")
        self.pg.click('[data-a="qd-modelo"][data-v=""]')
        self.pg.click('[data-a="janela-fechar"]')
        self.pg.wait_for_selector("#janela", state="detached")

    def test_1_121_o_quadro_do_que_esta_desligado_diz_por_que(self):
        """1.121.0 (o dono: "Revisar se as configurações de cada app ativam e desativam tudo relacionado a ela em todos os
        apps"): a lista de um quadro pronto cujo recurso está desligado no app (os Jogos do OdisseIA), ou cujo app está
        desligado aqui, fica em Mais › Quadros e diz por quê no lugar da linha de baixo; o Placar, com as Recompensas
        desligadas na CronologIA, também. No Novo quadro, o botão apagado diz o mesmo."""
        def antes(pg):
            def mudar(e):
                q = e["quadro"]
                q["modelos"] = [{"tipo": "quero_jogar", "nome": "Quero jogar", "sub": "Os jogos da lista da casa.", "app": "odisseia",
                                 "disponivel": False, "porque": "Desligado no OdisseIA."},
                                {"tipo": "saldo", "nome": "Saldo e mês", "sub": "O saldo de hoje.", "app": "gerencia",
                                 "disponivel": False, "porque": "App desligado: o GerencIA sem o CorrerIA ligado."},
                                {"tipo": "quero_ler", "nome": "Quero ler", "sub": "Os livros da lista da casa.", "app": "odisseia",
                                 "disponivel": True, "porque": ""}]
                q["placar_off"] = True
                base = next(l for l in q["listas"] if l.get("pronta") == "tempo")
                q["listas"] = q["listas"] + [dict(base, id="quero_jogar", nome="Quero jogar", pronta="quero_jogar", sensores=[]),
                                             dict(base, id="quero_ler", nome="Quero ler", pronta="quero_ler", sensores=[])]
                e["apps"] = (e.get("apps") or []) + [{"app": "cronologia", "nome": "CronologIA", "assunto": "agenda", "ferramentas": True}]
            self.trocar("**/api/estado", mudar, pg)
        self.abrir(antes=antes)
        self.quadros()
        self.ve('[data-qd="quero_jogar"] .qd-porque', "Desligado no OdisseIA.")
        self.ve('[data-qd="placar"] .qd-porque', "Desligado no CronologIA.")
        self.assertEqual(self.pg.locator('[data-qd="quero_ler"] .qd-porque').count(), 0, "o ligado fica com a linha de sempre")
        self.ve('[data-qd="quero_ler"]', "Os livros da lista da casa.")
        self.pg.click('[data-aqui="qd-nova"]')
        self.pg.wait_for_selector("#qd-editor #qd-pronto")
        self.assertTrue(self.pg.is_disabled('[data-a="qd-modelo"][data-v="saldo"]'))
        self.ve('[data-a="qd-modelo"][data-v="saldo"]', "App desligado: o GerencIA sem o CorrerIA ligado.")



class MicrofoneSemNome(Base):
    MIC = """window.__erro = ''; window.__espera = 0;
      Object.defineProperty(window, 'isSecureContext', { configurable: true, get: () => window.__seguro !== false });
      if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = async (c) => {
        if (window.__espera) await new Promise((r) => setTimeout(r, window.__espera));
        if (window.__erro === 'nulo') throw null;
        if (window.__erro === 'vazio') throw {};
        if (window.__erro === 'sem') throw Object.assign(new Error('sem'), { name: 'NoApi' });
        const ac = new AudioContext(), o = ac.createOscillator(), d = ac.createMediaStreamDestination(); o.connect(d); o.start(); return d.stream; };"""

    def test_erro_sem_nome_em_http_e_sair_abrindo(self):
        """O microfone que falha sem dizer o porquê («erro»); sem o microfone num endereço http, diz que precisa de https
        (e a câmera também); o app que sai de vista enquanto o microfone abre para de ouvir."""
        def antes(pg):
            pg.add_init_script(self.MIC)
            self.trocar("**/api/estado", lambda e: e.update(fala_tela={"pronta": True, "nome": "Whisper"}, apps=[{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "ferramentas": True, "anexos": ["image/jpeg"]}]), pg)
        self.abrir(antes=antes)
        for erro in ("nulo", "vazio"):
            self.pg.evaluate("n => { window.__erro = n; window.__avisos = []; }", erro)
            self.pg.click('[data-a="ch-falar"]')
            self.viu("Não consegui abrir o microfone. Tente de novo.")
        self.pg.evaluate("window.__erro = 'sem'; window.__seguro = false; window.__avisos = [];")
        self.pg.click('[data-a="ch-falar"]')
        self.pg.wait_for_function("() => (window.__avisos || []).some(a => a.includes('endereço seguro (https)'))")
        self.pg.evaluate("Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: undefined })")
        self.pg.click('[data-a="ch-menu"]')
        self.pg.click('[data-a="ch-camera"]')
        self.ve("#camera .cam-msg", "A câmera não abre aqui. Escolha uma foto.")
        self.pg.click('#camera [data-a="cam-fechar"]')
        self.pg.wait_for_selector("#camera", state="detached")

    def test_sai_de_vista_enquanto_o_microfone_abre(self):
        def antes(pg):
            pg.add_init_script(self.MIC)
            self.trocar("**/api/estado", lambda e: e.update(fala_tela={"pronta": True, "nome": "Whisper"}), pg)
        self.publicar_app()  # 1.158.0: sem nenhum app, o Falar fica apagado
        self.abrir(antes=antes)
        self.pg.evaluate("window.__espera = 600")
        self.pg.click('[data-a="ch-falar"]')
        self.pg.evaluate("Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); document.dispatchEvent(new Event('visibilitychange'))")
        self.pg.wait_for_timeout(900)
        self.assertEqual(self.pg.evaluate("window.CORRERIA_TESTE.S.ch.fala"), "", "parou: não ficou ouvindo")



class ConversasComPouco(Base):
    def test_datas_busca_sem_lista_e_que_falha(self):
        """As conversas de ontem, de outro dia e com a data estragada; a busca que volta sem a lista e a que falha; voltar à
        tela com algo escrito procura de novo."""
        from datetime import timedelta
        ontem = (datetime.now(timezone.utc).astimezone() - timedelta(days=1)).isoformat(timespec="seconds")
        lista = [{"id": "c1", "titulo": "Ontem", "atualizada": ontem, "mensagens": 2},
                 {"id": "c2", "titulo": "Outro dia", "atualizada": "2026-10-05T10:00:00-03:00", "mensagens": 1},
                 {"id": "c3", "titulo": "Sem data", "atualizada": "x", "mensagens": 0}]
        busca = [{}]

        def conversas(r):
            if "q=" not in r.url:
                return {"conversas": lista}
            return busca[0]
        self.abrir(antes=lambda pg: self.api("**/api/conversas*", get=conversas, pg=pg))
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector(".conv-lista")
        self.ve(".conv-lista", "ontem às", "05/10 às")
        self.pg.fill("#busca-conv", "feira")
        self.pg.wait_for_selector("#conv-corpo >> text=Nada com esse nome. Tente outra palavra.")
        busca[0] = "A busca caiu."
        self.pg.fill("#busca-conv", "mercado")
        self.viu("A busca caiu.")
        busca[0] = {"conversas": [lista[0]]}
        self.pg.click('[data-a="voltar"]')
        self.pg.click('.cab-bts [data-a="conversas"]')
        self.pg.wait_for_selector('.conv-lista [data-v="c1"]')


class BotoesComEstadoVazio(Base):
    """Os botões das rondas, do resumo, do Adicionar e da Conversa com o estado de um servidor que manda pouco: sem os
    prazos, sem quem recebe, sem a lista das rondas, as respostas {} (o botão tocado direto, como o teclado faz)."""

    TOCAR = """([a, ds]) => { const b = document.createElement('button'); b.dataset.a = a; Object.assign(b.dataset, ds || {});
        const d = document.createElement('div'); d.appendChild(b); document.body.appendChild(d); b.click(); setTimeout(() => d.remove(), 400); }"""
    MUDAR = """([sel, attrs, valor]) => { const el = document.createElement(sel); Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, v));
        if (sel === 'select') { const o = document.createElement('option'); o.value = valor; el.appendChild(o); }
        if (el.type !== 'file') el.value = valor; const d = document.createElement('div'); d.appendChild(el); document.body.appendChild(d);
        el.dispatchEvent(new Event('change', { bubbles: true })); setTimeout(() => d.remove(), 400); }"""

    def tocar(self, a, espera=250, **ds):
        self.pg.evaluate(self.TOCAR, [a, ds])
        self.pg.wait_for_timeout(espera)

    def mudar(self, sel, attrs, valor=""):
        self.pg.evaluate(self.MUDAR, [sel, attrs, valor])
        self.pg.wait_for_timeout(250)

    def estado(self, js):
        self.pg.evaluate("(js) => { new Function('S', js)(window.CORRERIA_TESTE.S); }", js)

    def S(self, campo):
        return self.pg.evaluate("(c) => c.split('.').reduce((o, k) => o == null ? o : o[k], window.CORRERIA_TESTE.S)", campo)

    def guardar_configs(self, pg):
        self.configs = []
        self.api("**/api/config", post=lambda r: (self.configs.append(r.post_data_json), {})[1], pg=pg)

    def test_rondas_e_resumo_sem_prazos_nem_pessoas(self):
        self.abrir(antes=self.guardar_configs)
        c = self.configs
        self.estado("S.e.rondas = {}; S.e.resumo = undefined; S.avisoPessoas = null; localStorage.removeItem('correria-ronda-dias');")
        self.tocar("ronda-aviso")  # a da casa, sem prazo e sem o de antes: liga com 30
        self.viu("Aviso de ronda ligado")
        self.assertEqual(c[-1], {"ronda_prazo": {"ronda": "casa", "dias": 30}})
        self.estado("S.e.rondas.prazos = { r1: 7 };")
        self.tocar("ronda-aviso", r="r1")  # a de uma ronda, ligada: desliga e guarda os 7
        self.viu("Aviso de ronda desligado")
        self.assertEqual(c[-1], {"ronda_prazo": {"ronda": "r1", "dias": 0}})
        self.estado("S.e.rondas.prazos = {};")
        self.tocar("ronda-aviso", r="r1")  # liga de novo com os 7 de antes
        self.assertEqual(c[-1], {"ronda_prazo": {"ronda": "r1", "dias": 7}})
        self.tocar("ronda-celular")  # ninguém para começar: só liga
        self.assertEqual(c[-1], {"ronda_aviso": True})
        self.estado("S.avisoPessoas = { pessoas: [{ id: 'person.beto' }, { id: 'person.ana', eu: true }] };")
        self.tocar("ronda-celular")  # começa com você
        self.assertEqual(c[-1], {"ronda_aviso": True, "ronda_para": ["person.ana"]})
        self.estado("S.avisoPessoas = {}; S.e.rondas.celular = true;")
        self.tocar("ronda-celular")
        self.viu("Aviso no celular desligado")
        self.tocar("ronda-pessoa", v="person.ana")
        self.assertEqual(c[-1], {"ronda_para": ["person.ana"]})
        self.estado("S.e.rondas.para = ['person.ana'];")
        self.tocar("ronda-pessoa", v="person.ana")
        self.assertEqual(c[-1], {"ronda_para": []})
        self.tocar("resumo-dia")
        self.viu("Resumo do dia ligado")
        self.estado("S.e.resumo = { semana: true, para: ['person.beto'] };")
        self.tocar("resumo-semana")
        self.viu("Resumo da semana desligado")
        self.tocar("resumo-pessoa", v="person.beto")
        self.assertEqual(c[-1], {"resumo_para": []})
        self.estado("S.e.resumo = undefined;")
        self.tocar("resumo-pessoa", v="person.ana")
        self.assertEqual(c[-1], {"resumo_para": ["person.ana"]})
        self.tocar("ronda-dias", v="outro")  # da casa: o campo do outro número
        self.assertEqual(self.S("rondaOutro"), "casa")
        self.tocar("ronda-dias", v="15")
        self.assertEqual(c[-1], {"ronda_prazo": {"ronda": "casa", "dias": 15}})
        self.tocar("ronda-outro")  # sem o campo: nada escrito
        self.viu("Escreva de 1 a 365 dias.")

    def test_conversa_rondas_e_menu_com_respostas_vazias(self):
        def abrir(pg):
            self.api("**/api/ronda", post=lambda r: {} if r.post_data_json.get("acao") != "sair" else {
                "ronda": {"ativa": None, "ultimas": {"r1": 2}, "ultimas_de": {}, "prazos": {"r1": 3}, "atrasados": ["r1"]}}, pg=pg)
            self.api("**/api/lembrancas", post={}, pg=pg)
            self.api("**/api/conversa/limpar", post={"mensagens": []}, pg=pg)
            self.api("**/api/conversa/apagar-todas", post={}, pg=pg)
            self.api("**/api/config", post={}, pg=pg)
        self.abrir(antes=abrir)
        self.estado("S.ch.enviando = true; S.rondas = null;")
        self.tocar("ronda-ir", v="r9", sem="1")  # enviando: a ronda espera
        self.estado("S.ch.enviando = false;")
        self.tocar("ronda-ir", espera=600, v="r9", sem="1")  # nenhuma com esse nome: «Ronda»; a resposta sem nada
        self.assertEqual(self.S("ch.msgs"), [])
        self.estado("S.e.rondas = undefined;")
        self.tocar("ronda-sair", espera=600)  # a resposta com a ronda e o que mudou, sem as rondas no estado
        self.assertEqual(self.S("ch.rondaAtrasados"), ["r1"])
        self.tocar("ronda-ir", v="r9")  # sem o cômodo escrito
        self.viu("Escreva o cômodo.")
        self.tocar("lembrar-nova")  # sem o campo: vazio; a resposta sem a lista
        self.viu("A IA vai lembrar")
        self.estado("S.ch.editando = { lista: ['Quanto falta?', ''] };")
        self.tocar("ch-ed-pronto")  # sem o rascunho
        self.assertIsNone(self.S("ch.editando"))
        self.tocar("ch-limpar")
        self.viu("Conversa apagada")
        self.tocar("conv-apagar-todas")
        self.viu("Conversas apagadas")
        self.assertEqual(self.S("ch.lista"), [])
        self.estado("S.add = { app: null };")
        self.tocar("adicionar")  # com o menu aberto: fecha
        self.assertFalse(self.S("add"))
        self.tocar("nv-app", v="nenhum")  # com o teclado, num app sem nada para criar
        self.pg.evaluate("document.dispatchEvent(new Event('toggle'))")  # o toggle sem um elemento: nada
        self.tocar("ir-ia")
        self.tocar("ir-ia")  # já nas Configurações: só desenha
        self.tocar("ir-mcp")
        self.tocar("ir-mcp")
        self.assertEqual(self.S("aba"), "mcp")
        self.estado("S.dados = { versoes: [], backups: [] };")
        self.tocar("janela", v="versoes")  # os dados já lidos: a janela já abre com eles
        self.pg.wait_for_selector("#janela")
        self.tocar("janela-fechar")
        self.pg.evaluate("() => { const i = document.createElement('input'); i.id = 'dados-arquivo'; i.style.display = 'none'; document.body.appendChild(i); }")
        self.tocar("dados-escolher")

    def test_campos_que_mudam_sem_as_listas(self):
        self.abrir(antes=self.guardar_configs)
        self.estado("S.e.fala_tela = undefined; S.e.ias = undefined;")
        self.mudar("select", {"data-fala": "1"}, "stt.outra")
        self.viu("Fala para texto: automático")
        self.mudar("select", {"data-ia-conversa": "1"}, "ai_task.outra")
        self.viu("IA para conversar: a padrão do Home Assistant")
        self.mudar("select", {"data-ia-pesq": "1"}, "ai_task.outra")
        self.viu("IA para pesquisar na internet: igual à de conversar")
        n = len(self.configs)
        self.mudar("input", {"data-f": "token"}, "  ")  # o token vazio: fica o que estava
        self.assertEqual(len(self.configs), n)
        self.mudar("input", {"id": "ch-arquivo", "type": "file"})  # sem arquivo
        self.mudar("input", {"id": "dados-arquivo", "type": "file"})
        self.pg.evaluate("""() => { const i = document.createElement('input'); i.type = 'file'; i.id = 'dados-arquivo'; const t = new DataTransfer();
            t.items.add(new File(['PK'], '', { type: 'application/zip' })); i.files = t.files; document.body.appendChild(i);
            i.dispatchEvent(new Event('change', { bubbles: true })); setTimeout(() => i.remove(), 400); }""")
        self.pg.wait_for_function("() => (window.CORRERIA_TESTE.S.importar || {}).nome === 'backup.zip'")


class BotoesComEstadoVazio2(BotoesComEstadoVazio):
    """Mais botões tocados direto: o editor do Quadro sem nada, o Conferir, a ronda que falha e a Conversa sem as mensagens."""

    test_rondas_e_resumo_sem_prazos_nem_pessoas = None
    test_conversa_rondas_e_menu_com_respostas_vazias = None
    test_campos_que_mudam_sem_as_listas = None

    def test_editor_do_quadro_sem_nada(self):
        def abrir(pg):
            self.guardar_configs(pg)
            self.api("**/api/sensores**", get={"sensores": []}, pg=pg)
            conta = iter([{"conta": {"nome": "Casa"}}, {}])
            self.api("**/api/conferir", post=lambda r: next(conta), pg=pg)
        self.abrir(antes=abrir)
        self.estado("S.e.quadro = S.e.quadro || {}; S.e.quadro.listas = []; S.e.quadro.trocas = {}; S.e.quadro.max_sensores = 8; S.e.quadro.max_pronta = 4;")
        self.tocar("qd-tempo-salvar", b="esq_baixo")  # sem o campo dos segundos
        self.viu("Escolha de 5 a 3600 segundos.")
        self.tocar("qd-tamanho", v="compacto")  # sem o editor aberto: nada
        self.tocar("qd-por", v="sensor.x")  # nem achados nem editor
        self.tocar("qd-salvar")  # sem o editor: nada
        self.tocar("qd-editar", v="nao-existe")  # um que não existe: o Novo quadro
        self.assertEqual(self.S("qd.tamanho"), "")
        self.tocar("qd-tamanho", v="confortavel")
        self.tocar("qd-modo", v="escolher")  # sem os de início lidos: nenhum
        self.assertEqual(self.S("qd.sensores"), [])
        self.estado("S.qdAchados = null;")
        self.tocar("qd-por", v="sensor.x")
        self.tocar("qd-cancelar")
        self.assertIsNone(self.S("qd"))
        self.tocar("conferir")
        self.viu("Conferido com a Meta")
        self.tocar("conferir")  # sem a conta: sem o aviso
        self.estado("S.e.cheia = true; S.cheia = false;")
        self.tocar("cheia-ligar")
        self.viu("Tela cheia desligada")
        self.pg.evaluate("() => { const j = document.createElement('div'); j.id = 'janela'; document.body.appendChild(j); j.click(); j.remove(); }")

    def test_ronda_e_conversa_sem_as_mensagens(self):
        def abrir(pg):
            self.api("**/api/ronda", post=lambda r: "A ronda caiu." if r.post_data_json.get("acao") == "proxima" else {"ronda": {"ativa": None, "atrasados": ["r1"]}}, pg=pg)
            self.api("**/api/rondas", get={}, pg=pg)
            self.api("**/api/conversa/limpar", post="Não deu para apagar.", pg=pg)
            self.api("**/api/conversa/nova", post={}, pg=pg)
            self.api("**/api/conversa", get={}, post={}, pg=pg)
        self.abrir(antes=abrir)
        self.estado("S.ch.ronda = { nome: '', grupo: 'Sala', etapa: 'Luz', n: 1, total: 2 }; S.ch.msgs = undefined;")
        self.tocar("ronda-proxima", espera=500)  # sem o nome: «Ronda»; falha e a mensagem sai
        self.viu("A ronda caiu.")
        self.assertEqual(self.S("ch.msgs"), [])
        self.estado("S.e.rondas = {}; S.ch.rondaFeitos = undefined;")
        self.tocar("ronda-sair", espera=500)
        self.assertEqual(self.S("e.rondas.atrasados_de"), [])
        self.assertEqual(self.S("ch.rondaFeitos"), [])
        self.estado("S.ch.rondas = { aberto: true, lista: [] };")
        self.tocar("rondas-de-novo", espera=500)  # a lista lida de novo, sem as rondas
        self.assertEqual(self.S("ch.rondas.lista"), [])
        self.assertEqual(self.S("ch.rondas.mudos"), [])
        self.tocar("ch-limpar")
        self.viu("Não deu para apagar.")
        self.estado("S.ch.editando = { lista: ['Quanto falta?'], rascunho: ' E amanhã? ' };")
        self.tocar("ch-ed-pronto")
        self.estado("S.ch.enviando = false; S.ch.texto = ''; S.ch.anexo = null;")
        self.tocar("ch-enviar")  # nada escrito: nada vai
        self.estado("S.ch.msgs = undefined; S.ch.texto = 'Oi'; S.cheia = true; S.aberta = false;")
        self.tocar("ch-enviar", espera=600)  # a resposta sem nada, com a Conversa recolhida: nenhuma mensagem, nenhum número
        self.assertEqual(self.S("ch.msgs"), [])
        self.assertEqual(self.S("ch.novas"), {})
        self.estado("S.cheia = false; S.tela = 'conversas';")
        self.tocar("ch-nova", espera=500)  # das Conversas sem a entrada no histórico: volta direto
        self.assertEqual(self.S("tela"), "")
        self.estado("S.tela = 'ronda-escolha'; S.rondaDaConversa = false; S.cheia = true;")
        self.tocar("ronda-ir", v="r1", sem="1", espera=500)  # do Mais › Rondas na Tela cheia: a entrada vira a da Conversa
        self.assertEqual(self.pg.evaluate("history.state"), {"cheia": 1})
        self.estado("S.cheia = false;")


class BotoesComEstadoVazio3(BotoesComEstadoVazio):
    """A largura que muda com o menu do Adicionar aberto, o link para outro app numa resposta e o Falar enquanto espera."""

    test_rondas_e_resumo_sem_prazos_nem_pessoas = None
    test_conversa_rondas_e_menu_com_respostas_vazias = None
    test_campos_que_mudam_sem_as_listas = None

    def test_largura_que_muda_links_e_falar_esperando(self):
        self.abrir()
        self.estado("S.add = { app: null }; window.CORRERIA_TESTE.render();")
        self.pg.set_viewport_size({"width": 1200, "height": 800})  # do celular para o computador, com o menu aberto
        self.pg.wait_for_timeout(300)
        self.estado("S.add = null; window.CORRERIA_TESTE.render();")
        self.pg.set_viewport_size({"width": 390, "height": 844})
        self.pg.wait_for_timeout(300)
        self.estado("""S.ch.msgs = [{ papel: 'ia', texto: 'A lista está aqui.', abrir: { href: '/app/resolvia/listas' } },
            { papel: 'ia', texto: 'E esta não.', abrir: { href: 'https://outro.site/' } }]; window.CORRERIA_TESTE.render();""")
        self.assertEqual(self.pg.locator(".ch-abrir").count(), 1, "só o link de um app, com o nome de início")
        self.assertIn("Abrir", self.pg.inner_text(".ch-abrir"))
        self.estado("S.ch.enviando = true;")
        self.tocar("ch-falar")  # esperando a resposta: o microfone não abre
        self.assertFalse(self.S("ch.fala"))
        self.estado("S.ch.enviando = false; S.cheia = true;")
        self.tocar("ir-ia")  # na Tela cheia: a entrada da tela leva a marca dela
        self.assertEqual(self.pg.evaluate("history.state"), {"tela": "opcoes", "cheia": 1})
        self.estado("S.cheia = false;")
        self.pg.evaluate("""() => { const i = document.createElement('input'); i.dataset.busca = 'conv'; document.body.appendChild(i);
            i.dispatchEvent(new Event('input', { bubbles: true })); i.remove(); }""")  # a busca das conversas vazia: a lista inteira
        self.assertIsNone(self.S("convAchadas"))
        self.estado("S.tela = ''; S.ch.fala = 'entendendo'; history.pushState({}, '');")
        self.pg.go_back()  # o Voltar enquanto entende o que foi falado: para
        self.pg.wait_for_function("() => window.CORRERIA_TESTE.S.ch.fala === ''")


class CaminhoDeForaComPouco(Base):
    """O caminho de fora (o webhook e o conector) de um servidor que manda pouco: o túnel com um endereço que não é um
    endereço e o conector sem endereço; depois, o webhook sem nada."""

    def test_tunel_com_endereco_torto_e_sem_webhook(self):
        def torto(e):
            e["webhook"] = {"https": True, "porta": 8443, "tunel": {"ligado": True, "aberto": True}}
            e.setdefault("config", {}).update(endereco="não é um endereço", whatsapp=True)
            e["mcp"] = {"ligado": True}
        self.abrir(antes=lambda pg: self.trocar("**/api/estado", torto, pg))
        self.aba("whatsapp")
        self.ve("#webhook", "Nada chegou pelo túnel")  # o mesmo nome (nenhum) dos dois lados: pelo túnel
        self.pg.click('.abas [data-v="mcp"]')
        self.pg.wait_for_selector("#mcp")
        self.assertNotIn("Nada chegou pelo túnel", self.pg.inner_text("#mcp"), "o conector sem endereço: nada a dizer do túnel")

        def sem(e):
            e["webhook"] = {}
            e["config"]["whatsapp"] = True
        self.com_estado(sem)
        self.aba("whatsapp")
        self.ve("#webhook", "Sem certificado")


if __name__ == "__main__":
    unittest.main()
