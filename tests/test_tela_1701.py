"""CorrerIA 1.170.1 na tela, com um app da família fechado: o Hoje nos apps diz quem não respondeu; a janela do Adicionar fecha com o aviso
(ficava em «Abrindo…» para sempre); a Tela cheia, toda em branco, diz que o CronologIA não respondeu, tem o Sair e abre sozinha quando ele
volta. E o Esc na janela de um app que já pôs o foco num campo dele. Apps e casa de mentira, com Ana e Beto."""
import json
import os
import unittest

from tests import test_tela as T
from tests.base import porta_livre
from tests.test_rondas import AppDaRonda, ferr
from tests.test_tela_estados import Base, S

SEM_CRONOLOGIA = "O CronologIA não respondeu agora. Tentando de novo…"


class DaTela(Base):
    PAINEL_FALSO, APP_FALSO = T.Tela.PAINEL_FALSO, T.Tela.APP_FALSO
    frame_do_painel, abrir_novo = T.Tela.frame_do_painel, T.Tela.abrir_novo

    def abrir_com(self, rota, largura=1440, altura=900, **kw):
        """A tela no computador, com o ingress respondido por rota(o pedido) e sem o monitor todo."""
        self.quadros_pedidos, self.perguntas = [], []  # o que o quadro carregou e as perguntas «responde?», já respondidas

        def anotar(r):
            if "/api/hassio_ingress/" in r.url:
                (self.quadros_pedidos if r.request.resource_type == "document" else self.perguntas).append(r.status)

        def antes(pg):
            pg.route("**/api/hassio_ingress/**", rota)
            pg.on("response", anotar)
            pg.add_init_script("Element.prototype.requestFullscreen = function () { return Promise.resolve(); };")
        self.abrir(largura=largura, altura=altura, antes=antes, **kw)
        self.pg.clock.install()

    def ate(self, feito, ms=3000):
        """O relógio da página anda de ms em ms até feito(), com um tempo para os pedidos de cada volta. Com ms=0, só espera."""
        for _ in range(40):
            for _ in range(8):
                if feito():
                    return
                self.pg.wait_for_timeout(50)
            if ms:
                self.pg.clock.fast_forward(ms)
        self.fail("não aconteceu")

    def perguntar(self, vezes, ms):
        """Espera mais tantas perguntas ao app, uma por vez."""
        for _ in range(vezes):
            antes = len(self.perguntas)
            self.ate(lambda: len(self.perguntas) > antes, ms)


class HojeNosApps(DaTela):
    def ligar(self, app, nome, linhas=None):
        a = AppDaRonda(nome, [ferr("agora")], {"agora": {"linhas": linhas or [], "total": len(linhas or [])}})
        self.addCleanup(a.fechar)
        if linhas is None:
            a.url = f"http://127.0.0.1:{porta_livre()}"  # fechado
        a.publicar(S.SHARE_DIR, app)

    def no_cartao(self):
        S.APPS.lista(forcar=True)
        S.APPS._ferr.clear()
        S.APPS._falhas.clear()
        S._agora_cache.update(t=0.0, v=None)
        self.addCleanup(S._agora_cache.update, t=0.0, v=None)
        self.addCleanup(S.APPS._ferr.clear)
        S.salvar_config({"ia_on": False})
        self.abrir(espera="#ag-apps")
        return self.pg.evaluate("""[...document.querySelectorAll('#ag-apps .ag-app')].map(e => e.dataset.app).concat(
            [...document.querySelectorAll('#ag-apps > p')].map(e => e.className + ': ' + e.innerText.trim()))""")

    def test_o_app_que_nao_respondeu(self):
        self.ligar("cronologia", "CronologIA", [{"texto": "Tirar o lixo", "tom": "hoje"}])
        self.ligar("resolvia", "ResolvIA")
        self.assertEqual(self.no_cartao(), ["cronologia", "cg-falta: O ResolvIA não respondeu agora."])

    def test_nenhum_respondeu(self):
        self.ligar("cronologia", "CronologIA")
        self.ligar("resolvia", "ResolvIA")
        self.assertEqual(self.no_cartao(), ["cg-vazio: CronologIA e ResolvIA não responderam agora."], "o cartão não some")


class Adicionar(DaTela):
    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(S.SHARE_DIR, "inventario"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "inventario", "correria.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "inventario", "nome": "InventarIA", "assunto": "as coisas da casa", "url": self.app.url, "chave": "chave-" + "x" * 30, "versao": "9.9.9",
                       "tela": "/api/hassio_ingress/Inv_TOKEN-1", "painel": "/app/a1b2c3d4_inventario",
                       "novos": [{"tipo": "item", "nome": "Item", "ic": "package"}, {"tipo": "consumivel", "nome": "Consumível", "ic": "spray-can"}]}, f)
        S.APPS.lista(forcar=True)
        self.aviso_dele = "O InventarIA não respondeu agora. Espere um pouco e tente de novo."

    def test_o_app_fechado_fecha_a_janela_com_o_aviso(self):
        self.abrir_com(lambda r: r.fulfill(status=502, body="502: Bad Gateway", content_type="text/plain"))
        self.abrir_novo("inventario", "inventario:item")
        self.assertIn("Abrindo…", self.texto("#nv-janela"))
        self.ate(lambda: not self.pg.locator("#nv-janela").count())
        self.pg.wait_for_function("t => __avisos.includes(t)", arg=self.aviso_dele)
        self.pg.wait_for_selector("#nv-menu #nv-sub-inventario:not([hidden])")  # fechada sem salvar: volta ao menu de onde saiu
        self.assertEqual(self.pg.evaluate("document.body.classList.contains('com-novo')"), False)

    def test_o_que_responde_tem_tempo_para_abrir(self):
        """Um app devagar não é um app fechado: enquanto a página dele não chega, espera; chegou e não abriu em 30 s, o aviso."""
        presos = []
        self.abrir_com(lambda r: presos.append(r) if r.request.resource_type == "document" else r.fulfill(body="ok"))
        self.abrir_novo("inventario", "inventario:consumivel")
        self.ate(lambda: presos, 0)
        self.perguntar(8, 5000)
        self.assertEqual((self.pg.locator("#nv-janela").count(), len(presos)), (1, 1), "a página dele a caminho: a janela espera, sem recomeçar")
        presos.pop().fulfill(body=self.APP_FALSO, content_type="text/html")  # o consumível é a janela que não diz «pronto»
        self.pg.frame_locator("#nv-janela iframe").locator("#nome").wait_for(state="attached")
        self.ate(lambda: not self.pg.locator("#nv-janela").count())
        self.pg.wait_for_function("t => __avisos.includes(t)", arg=self.aviso_dele)

    def test_a_que_abriu_fica(self):
        self.abrir_com(lambda r: r.fulfill(body=self.APP_FALSO, content_type="text/html"))
        self.abrir_novo("inventario", "inventario:item")
        self.pg.wait_for_selector("#nv-janela.pronto")
        for _ in range(12):
            self.pg.clock.fast_forward(5000)
        self.pg.wait_for_timeout(100)
        self.assertEqual((self.pg.locator("#nv-janela.pronto").count(), self.perguntas, self.pg.evaluate("__avisos")), (1, [], []))

    def test_o_esc_chega_a_janela_que_ja_pos_o_foco(self):
        """O ResolvIA, o CronologIA e o MemorIA põem o foco num campo e ouvem o Esc na janela deles; o focus() no quadro tirava o foco."""
        janela = """<!doctype html><meta charset="utf-8"><div id="j"><input id="nome"></div><script>
            const diz = (m) => parent.postMessage({tipo: 'item', ...m}, location.origin);
            document.getElementById('j').addEventListener('keydown', (e) => { if (e.key === 'Escape') diz({novo: 'fechou'}); });
            document.getElementById('nome').focus(); diz({novo: 'pronto'});</script>"""
        self.abrir_com(lambda r: r.fulfill(body=janela, content_type="text/html"))
        self.abrir_novo("inventario", "inventario:item")
        self.pg.wait_for_selector("#nv-janela.pronto")
        self.pg.keyboard.type("Pá")
        self.assertEqual(self.pg.frame_locator("#nv-janela iframe").locator("#nome").input_value(), "Pá", "o foco ficou no campo do app")
        self.pg.keyboard.press("Escape")
        self.pg.wait_for_selector("#nv-janela", state="detached")


    # a janela de um app: o X apaga tudo e não diz nada, como a de um app que caiu depois de abrir
    CAIU = """<!doctype html><meta charset="utf-8"><div id="j"><button id="x">X</button><input id="nome"><button id="salvar">Salvar</button></div><script>
        const diz = (m) => parent.postMessage({tipo: 'item', ...m}, location.origin);
        x.onclick = () => { j.hidden = true; }; salvar.onclick = () => diz({novo: 'fechou', erro: 'salvar'});
        diz({novo: 'pronto'});</script>"""

    def test_a_que_nao_salvou(self):
        """1.170.2: a janela de lá fechou antes de gravar, e o app não gravou: o aviso, com o nome dele."""
        self.abrir_com(lambda r: r.fulfill(body=self.CAIU, content_type="text/html"))
        self.abrir_novo("inventario", "inventario:item")
        self.pg.wait_for_selector("#nv-janela.pronto")
        self.pg.frame_locator("#nv-janela iframe").locator("#salvar").click()
        self.pg.wait_for_selector("#nv-janela", state="detached")
        self.pg.wait_for_function("t => __avisos.includes(t)", arg="O InventarIA não salvou. Tente de novo.")
        self.pg.wait_for_selector("#nv-menu #nv-sub-inventario:not([hidden])")

    def test_a_que_ficou_em_branco_fecha(self):
        """1.170.2: o app caiu com a janela aberta, e ela ficou em branco por cima do CorrerIA: nada a fechava."""
        jeitos = {"Esc no quadro": lambda: self.pg.keyboard.press("Escape"),
                  "Esc fora": lambda: (self.pg.evaluate("document.activeElement.blur()"), self.pg.keyboard.press("Escape")),
                  "Voltar": lambda: self.pg.evaluate("history.back()"),
                  "toque nela": lambda: self.pg.locator("#nv-janela iframe").click(),
                  "toque fora": lambda: self.pg.mouse.click(4, 4)}
        self.abrir_com(lambda r: r.fulfill(body=self.CAIU, content_type="text/html"))
        for jeito, faz in jeitos.items():
            with self.subTest(jeito=jeito):
                self.pg.evaluate("__avisos.length = 0")
                self.abrir_novo("inventario", "inventario:item")
                self.pg.wait_for_selector("#nv-janela.pronto")
                self.pg.frame_locator("#nv-janela iframe").locator("#x").click()
                self.pg.frame_locator("#nv-janela iframe").locator("#j").wait_for(state="hidden")
                faz()
                self.ate(lambda: not self.pg.locator("#nv-janela").count(), 1000)
                self.pg.wait_for_function("t => __avisos.includes(t)", arg=self.aviso_dele)
                self.pg.wait_for_selector("#nv-menu #nv-sub-inventario:not([hidden])")
                self.pg.keyboard.press("Escape")
                self.pg.wait_for_selector("#nv-menu", state="detached")
                self.pg.wait_for_function("!(history.state && history.state.painel)")

    def test_a_viva_com_texto_nao_fecha(self):
        """A janela que está de pé decide sozinha, por mais que demore: o que a pessoa escreveu fica. Também a que desenha tudo num shadowRoot."""
        corpo = [""]
        self.abrir_com(lambda r: r.fulfill(body=corpo[0], content_type="text/html"))
        for raiz in ("document.querySelector('app-x')", "document.querySelector('app-x').attachShadow({mode: 'open'})"):
            with self.subTest(raiz=raiz):
                corpo[0] = f"""<!doctype html><meta charset="utf-8"><app-x></app-x><script>
                    {raiz}.innerHTML = '<input id="nome"><button>Salvar</button>';
                    parent.postMessage({{tipo: 'item', novo: 'pronto'}}, location.origin);</script>"""
                self.abrir_novo("inventario", "inventario:item")
                self.pg.wait_for_selector("#nv-janela.pronto")
                nome = self.pg.frame_locator("#nv-janela iframe").locator("#nome")
                nome.fill("Furadeira")
                for faz in (lambda: nome.press("Escape"), lambda: self.pg.evaluate("history.back()"), lambda: self.pg.mouse.click(4, 4)):
                    faz()
                    self.pg.wait_for_timeout(100)
                    self.pg.clock.fast_forward(4500)
                    self.pg.wait_for_timeout(100)
                    self.assertEqual((self.pg.locator("#nv-janela.pronto").count(), nome.input_value(), self.pg.evaluate("__avisos")), (1, "Furadeira", []))
                self.pg.reload()
                self.pg.wait_for_selector('#app [data-a="adicionar"]')


class TelaCheia(DaTela):
    def setUp(self):
        super().setUp()
        self.publicar_app()
        os.makedirs(os.path.join(S.SHARE_DIR, "cronologia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "cronologia", "integracao.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "cronologia", "nome": "CronologIA", "versao": "1.236.0", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.fechado = True

    def rota(self, r):
        if self.fechado:
            return r.fulfill(status=502, body="502: Bad Gateway", content_type="text/plain")
        r.fulfill(body=self.PAINEL_FALSO, content_type="text/html")

    def entrar(self, **kw):
        self.abrir_com(self.rota, **kw)
        self.pg.click('[data-a="cheia"]')
        self.pg.wait_for_selector("body.cheia.cab-painel #painel", state="attached")

    def sem_painel(self):
        self.ate(lambda: self.pg.locator("#sem-painel").count())

    def test_diz_que_nao_respondeu_e_abre_quando_ele_volta(self):
        self.entrar()
        self.sem_painel()
        entradas = self.pg.evaluate("history.length")
        self.assertEqual([self.texto("#sem-painel p"), self.texto("#sem-painel .btn")], [SEM_CRONOLOGIA, "Sair da tela cheia"])
        self.assertTrue(self.pg.evaluate("""(() => { const r = document.querySelector('#sem-painel p').getBoundingClientRect();
            return !!document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2).closest('#sem-painel'); })()"""), "por cima do quadro em branco")
        self.perguntar(3, 5000)
        self.assertEqual((self.pg.locator("#sem-painel").count(), self.quadros_pedidos), (1, [502]), "fechado, só pergunta: o quadro não recomeça")
        self.fechado = False
        self.ate(lambda: self.pg.evaluate("document.querySelector('#painel').dataset.pronto === '1'"), 5000)
        self.assertEqual(self.pg.locator("#sem-painel").count(), 0)
        self.frame_do_painel().wait_for_selector("#folha")
        self.pg.frame_locator("#painel").locator("#conv").click()  # o painel de volta, com os botões dele
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        self.assertEqual(self.pg.evaluate("history.length"), entradas, "abrir o quadro de novo não põe uma entrada no histórico")
        self.pg.frame_locator("#painel").locator("#sair").click()
        self.pg.wait_for_function("!document.body.classList.contains('cheia') && !(history.state && history.state.cheia)")

    def test_o_sair_sai(self):
        self.entrar()
        self.sem_painel()
        self.pg.click("#sem-painel .btn")
        self.pg.wait_for_selector("body:not(.cheia)")
        self.assertEqual([self.pg.locator(x).count() for x in ("#sem-painel", "#painel")], [0, 0])
        self.fechado = False
        self.pg.click('[data-a="cheia"]')
        self.frame_do_painel().wait_for_selector("#folha")
        self.assertEqual(self.pg.locator("#sem-painel").count(), 0)

    def test_ao_lado_da_conversa_aberta(self):
        """Na menor largura da Tela cheia, a frase cabe ao lado da Conversa."""
        self.entrar(largura=1100, altura=800)
        self.sem_painel()
        self.pg.keyboard.press("Control+Space")
        self.pg.wait_for_selector("body.cheia:not(.recolhida) #ch-txt")
        fim, conversa = self.pg.evaluate("[Math.max(...[...document.querySelectorAll('#sem-painel > *')].map(e => e.getBoundingClientRect().right)), document.querySelector('#app').getBoundingClientRect().left]")
        self.assertLessEqual(fim, conversa)

    def test_o_que_ainda_carrega_nao_recomeca(self):
        """O CronologIA devagar: enquanto o painel não chega, nem a frase nem outro pedido do quadro."""
        quadro = []
        self.abrir_com(lambda r: quadro.append(r) if r.request.resource_type == "document" else r.fulfill(body="ok"))
        self.pg.click('[data-a="cheia"]')
        self.ate(lambda: quadro, 0)
        self.perguntar(4, 15000)
        self.assertEqual((len(quadro), self.pg.locator("#sem-painel").count()), (1, 0))
        quadro[0].fulfill(body=self.PAINEL_FALSO, content_type="text/html")
        self.pg.wait_for_function("document.querySelector('#painel').dataset.pronto === '1'")
        self.assertEqual(len(quadro), 1)

    def test_a_pagina_pela_metade_abre_de_novo(self):
        """O CronologIA fechou no meio da carga (a página veio, o programa dela não): sem o «pronto», o quadro abre outra vez."""
        vezes = []

        def rota(r):
            if r.request.resource_type == "document":
                vezes.append(1)
            r.fulfill(body="<p>Abrindo a agenda…</p>" if len(vezes) < 2 else self.PAINEL_FALSO, content_type="text/html")
        self.abrir_com(rota)
        self.pg.click('[data-a="cheia"]')
        self.ate(lambda: self.pg.evaluate("(document.querySelector('#painel') || { dataset: {} }).dataset.pronto === '1'"))
        self.assertEqual((len(vezes), self.pg.locator("#sem-painel").count()), (2, 0))


if __name__ == "__main__":
    unittest.main()
