"""1.166.0 (o PADROES.md, «O Salvar sempre à vista»): em todas as janelas com botão embaixo, ele fica preso no fim da janela, à
vista em qualquer ponto da rolagem (a régua é o tests/pe.py, igual nos 8 apps). O servidor é o de verdade, com os apps de mentira
das rondas; Garagem, Cristaleira e os quadros são inventados. PE_FOTOS=<pasta> guarda a foto de cada janela."""
import json
import os
import re
import unittest
from concurrent.futures import ThreadPoolExecutor

from tests import test_rondas as R
from tests.pe import Pe
from tests.test_tela_estados import Base, S

JS = os.path.join(os.path.dirname(__file__), "..", "correria", "app", "www", "app.js")
ANA = {"X-Remote-User-Id": "u-ana", "X-Remote-User-Display-Name": "Ana Exemplo"}


def ir(pg, tela):
    """Da Conversa a uma tela, pelo Mais (no computador, pelo lado, quando ela está lá)."""
    pg.goto(pg.url.split("?")[0].split("#")[0])
    pg.wait_for_selector("#ch-txt")
    no_lado = pg.locator(f'#lado [data-a="lado-ir"][data-v="{tela}"]')
    if no_lado.count() and no_lado.is_visible():
        return no_lado.click()
    pg.locator('#lado [data-a="lado-ir"][data-v="mais"], .cab-bts [data-a="mais"]').locator("visible=true").first.click()
    pg.click(f'.mais-menu [data-a="tela-{tela}"]')


def nova_ronda(pg):
    ir(pg, "rondas")
    pg.click('#app [data-aqui="rd-editar"]')
    pg.wait_for_selector("#rd-acoes .btn")


def editar(ronda):
    def abre(pg):
        ir(pg, "rondas")
        pg.click(f'#ronda-{ronda} [data-a="rd-editar"]')
        pg.wait_for_selector("#rd-acoes .btn")
    return abre


def pedir_fim(ronda):
    """O Apagar da ronda da pessoa ou o Voltar ao original da pronta, com a pergunta no lugar dos botões."""
    def abre(pg):
        editar(ronda)(pg)
        pg.click('[data-a="dados-pedir"][data-v="rd-fim"]')
        pg.wait_for_selector("#rd-acoes .dados-conf")
    return abre


def recusada(pg):
    """O Salvar que o servidor recusa: o porquê fica em cima dele, dentro do pé."""
    pg.route("**/api/rondas/editor", lambda r: r.fulfill(status=400, json={"erro": "Escreva a pergunta da etapa Contas."}) if r.request.method == "POST" else r.continue_())
    editar("casa")(pg)
    pg.click('[data-a="rd-salvar"]')
    pg.wait_for_selector("#rd-acoes .rd-erro")
    pg.unroute("**/api/rondas/editor")


def novo_quadro(pg):
    ir(pg, "quadros")
    pg.click('#app [data-aqui="qd-nova"]')
    pg.wait_for_selector("#qd-acoes .btn")


def quadro(pg):
    ir(pg, "quadros")
    pg.click('.qd-lista:has-text("Cristaleira") .qd-abre')
    pg.wait_for_selector("#qd-acoes .btn")


def apagar_quadro(pg):
    quadro(pg)
    pg.click('#qd-acoes [data-a="dados-pedir"]')
    pg.wait_for_selector("#qd-acoes .dados-conf")


def ordem(tela):
    def abre(pg):
        ir(pg, tela)
        pg.wait_for_selector(".ordem-fim")
        pg.click(".ordem-fim")
        pg.wait_for_selector("#janela .gr-voltar")
    return abre


JANELAS = [("Nova ronda", nova_ronda), ("Editar ronda", editar("GARAGEM")), ("Apagar a ronda", pedir_fim("GARAGEM")), ("Ronda pronta mudada", editar("casa")),
           ("Voltar ao original", pedir_fim("casa")), ("Ronda recusada", recusada), ("Novo quadro", novo_quadro), ("Editar quadro", quadro),
           ("Apagar o quadro", apagar_quadro), ("Ordem dos Gráficos", ordem("agora")), ("Ordem do Relatório", ordem("relatorio"))]


class PeDasJanelas(Base):
    ligar = R.Base.ligar
    casa = R.Base.casa

    def test_o_salvar_a_vista_em_todas_as_janelas(self):
        self.casa()
        S.APPS.lista()
        self.addCleanup(lambda: (os.path.exists(S.MINHAS_ARQ) and os.remove(S.MINHAS_ARQ), S.montar_rondas()))
        ed = next(r for r in S.editor_rondas()["rondas"] if r["id"] == "casa")
        S.editar_rondas({"acao": "salvar", "ronda": {"id": "casa", "nome": "Ronda da minha casa", "onde": True, "etapas": [{"de": e["de"], "id": e["id"]} for e in ed["etapas"]]}})
        S.editar_rondas({"acao": "salvar", "ronda": {"nome": "Garagem", "onde": False, "etapas": [{"de": e["de"]} for e in ed["etapas"] if e["ligada"]][:6]}})
        minha = next(r["id"] for r in S.editor_rondas()["rondas"] if r["minha"])
        S.gravar_config({**S.ler_config(), "quadro": {"listas": [{"id": "aabbccdd", "nome": "Cristaleira", "ligada": True, "sensores": [{"id": "sensor.cristaleira_luz", "nome": "Luz"}]}]}})
        janelas = [(nome, editar(minha) if nome == "Editar ronda" else pedir_fim(minha) if nome == "Apagar a ronda" else abre) for nome, abre in JANELAS]
        # a régua abre o navegador dela: noutra linha de execução, porque esta já tem um Playwright aberto
        regua = Pe(self.url, janelas, janela="#janela .janela", pe=".jn-pe", pronto="#ch-txt", contexto={"bypass_csp": True},
                   soltos=[(r"^(Apagar|Voltar ao original).*vão", "a pergunta fica entre os campos e os botões"), (r"^Ronda recusada.*vão", "o porquê da recusa fica em cima do Salvar")])
        with ThreadPoolExecutor(1) as x:
            erros = x.submit(regua.medir).result()
        self.assertEqual(erros, [], "\n".join(erros))
        rolam = {n for (n, _w), r in regua.vistos.items() if r.get("alto", 0) > 60}
        self.assertGreaterEqual(rolam, {"Nova ronda", "Ronda pronta mudada", "Novo quadro", "Ordem do Relatório"}, "as compridas rolam, e o botão continua à vista")

    def test_toda_janela_com_botao_embaixo_esta_na_lista(self):
        """Uma janela nova com o pé entra na lista de cima: hoje são o editor da ronda, o do quadro e as duas de ordem."""
        with open(JS, encoding="utf-8") as f:
            js = f.read()
        self.assertEqual(re.findall(r'class="jn-pe"(?: id="([\w-]+)")?', js), ["", "rd-acoes", "qd-acoes"])


if __name__ == "__main__":
    unittest.main()
