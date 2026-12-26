"""Rondas (1.18.0): o roteiro fixo pelos apps dentro da Conversa da tela. Apps de mentira (ResolvIA, InventarIA, EconomIA)
e a IA simulada; a casa é inventada (Sala, Cozinha)."""
import json
import re
import os
import shutil
import threading
import time
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor, AppFalso, apagar_pasta, remover
from tests.test_servidor import pedir
S = importar_servidor()
import apps  # noqa: E402
import rondas  # noqa: E402

OBJ = {"type": "object", "properties": {}}
COM_COMODO = {"type": "object", "properties": {"comodo": {"type": "string"}}}


def ferr(nome, entrada=OBJ, grava=False):
    return {"nome": nome, "titulo": nome, "descricao": nome, "entrada": entrada, "grava": grava, "apaga": False}


class AppDaRonda(AppFalso):
    """Um app que responde a cada ferramenta com um texto dele (e o resumo do InventarIA em JSON)."""

    def __init__(self, nome, lista, respostas):
        super().__init__(nome, ferramentas=lista)

        def rota(h, c):
            if h.command == "GET":
                return 200, {"instrucoes": "", "ferramentas": lista}
            self.feitos.append(c)
            r = respostas.get(c["nome"])
            return (200, {"texto": r if isinstance(r, str) else json.dumps(r)}) if r is not None else (404, {"erro": "?"})
        self.rotas["/api/integracao/ferramentas"] = rota


class Base(unittest.TestCase):
    CAB = {"X-Remote-User-Id": "u-ana", "X-Remote-User-Display-Name": "Ana Exemplo"}

    def setUp(self):
        for arq in (S.CONFIG_ARQ, S.CONVERSAS_ARQ):
            remover(arq)  # o servidor de um teste anterior ainda pode tê-lo aberto (WinError 32)
        apagar_pasta(S.SHARE_DIR)
        os.makedirs(S.SHARE_DIR)
        S.RONDAS_ATIVAS.clear()
        for arq in (S.RONDAS_ARQ,):
            remover(arq)  # o servidor de um teste anterior ainda pode tê-lo aberto (WinError 32)
        S.ESTADO["rondas_atrasadas"] = None
        rondas._COMODOS = []
        S.gravar_config({"rondas_on": True, "quadros_on": True})  # 1.50.0: as Rondas começam desligadas; aqui, ligadas (1.60.0: e os Quadros)
        self.addCleanup(S.RONDAS_ATIVAS.clear)
        self.addCleanup(lambda: os.path.exists(S.RONDAS_ARQ) and os.remove(S.RONDAS_ARQ))
        self.addCleanup(S._gravar_tela, "u-ana", [])
        p = mock.patch.object(S, "APPS", apps.Apps(S.SHARE_DIR, S.log, cache=0))
        p.start()
        self.addCleanup(p.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def ligar(self, app, nome, lista, respostas):
        a = AppDaRonda(nome, lista, respostas)
        self.addCleanup(a.fechar)
        a.publicar(S.SHARE_DIR, app)
        return a

    def casa(self, consumiveis=True, comodo_no_resolvia=True):
        self.resolvia = self.ligar("resolvia", "ResolvIA", [ferr("tarefas", COM_COMODO if comodo_no_resolvia else OBJ), ferr("criar_tarefa", grava=True)],
                                   {"tarefas": "2 tarefas: Trocar a lâmpada (hoje); Regar a planta."})
        self.inventario = self.ligar("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                                     {"resumo": {"comodos": [{"nome": "Sala"}, {"nome": "Cozinha"}], "opcoes": {"consumiveis": consumiveis}},
                                      "buscar_itens": "3 itens: Sofá, Mesa, Abajur."})
        self.economia = self.ligar("economia", "EconomIA", [ferr("lista"), ferr("reposicao")], {"lista": "Na lista: Café, Ração.", "reposicao": "Nada a repor."})

    def j(self, caminho, corpo=None):
        st, r = pedir(self.url + caminho, "POST" if corpo is not None else "GET", corpo, self.CAB)
        return st, json.loads(r)


def com_painel(app, painel):
    """Põe o endereço do app no Home Assistant (/app/<slug>) no correria.json dele, como faz o nome da máquina no url."""
    arq = os.path.join(S.SHARE_DIR, app, "correria.json")
    with open(arq, encoding="utf-8") as f:
        d = json.load(f)
    d["painel"] = painel
    with open(arq, "w", encoding="utf-8") as f:
        json.dump(d, f)


class TestEditor(Base):
    """1.30.0 (o dono: "a possibilidade de criar novas rondas e de alterar rondas existentes"; "no modo simples por padrão e com
    uma opção para ativar o modo avançado"): as rondas da pessoa ficam por cima das daqui."""

    def setUp(self):
        super().setUp()
        if os.path.exists(S.MINHAS_ARQ):
            os.remove(S.MINHAS_ARQ)
        S.montar_rondas()
        self.addCleanup(lambda: (os.path.exists(S.MINHAS_ARQ) and os.remove(S.MINHAS_ARQ), S.montar_rondas()))

    def test_1_58_objetivo_da_ronda(self):
        """1.58.0 (o dono: "ter como colocar uma descrição do que faz a ronda, o objetivo dela, as rondas padrões já pode
        escrever"): o objetivo vem escrito nas prontas, a pessoa muda no editor e a IA lê durante a ronda."""
        self.casa()
        self.assertTrue(all(r["resumo"] for r in rondas.PADRAO.values()), "toda ronda pronta com o objetivo")
        self.assertTrue(all(len(r["resumo"].split()) <= 20 for r in rondas.PADRAO.values()), "uma frase curta (o «Como escrever»)")
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "Garagem", "resumo": "  Deixar a  garagem arrumada. ", "onde": False,
                                                                           "etapas": [{"de": "casa.pet"}]}})
        self.assertEqual((st, ed["max"]["objetivo"]), (200, 200))
        rid = next(r["id"] for r in ed["rondas"] if r["nome"] == "Garagem")
        self.assertEqual(rondas.RONDAS[rid]["resumo"], "Deixar a garagem arrumada.")
        self.assertIn("(o objetivo dela: Deixar a garagem arrumada)", rondas.contexto(rid, rondas.RONDAS[rid]["etapas"][0]["id"], ""))
        self.assertIn("Objetivo: Deixar a garagem arrumada.", S.texto_ver_ronda(rid))
        st, r = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "Longa", "resumo": "x" * 201, "etapas": [{"de": "casa.pet"}]}})
        self.assertEqual((st, r["erro"]), (400, "O objetivo fica com até 200 letras."))
        # uma pronta mudada com o objetivo de sempre não guarda o objetivo (segue o que vier numa versão nova)
        casa = next(r for r in self.j("/api/rondas/editor")[1]["rondas"] if r["id"] == "casa")
        self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"id": "casa", "nome": "Ronda da casa", "resumo": casa["resumo"], "onde": True,
                                                                  "etapas": [{"de": e["de"], "id": e["id"]} for e in casa["etapas"]]}})
        self.assertNotIn("resumo", S.ler_minhas()["rondas"]["casa"])
        # pela IA também
        S.editar_ronda({"acao": "mudar", "ronda": "casa", "objetivo": "Cuidar de um cômodo por vez."})
        self.assertEqual(rondas.RONDAS["casa"]["resumo"], "Cuidar de um cômodo por vez.")

    def test_quando_perguntar(self):
        """1.32.0 (o dono: "para eu escrever algo como: não perguntar sobre pet shop no cômodo do quarto"): a frase é da pessoa,
        mas quem decide é o app, pelos nomes dos cômodos que estão nela."""
        C = ["Sala", "Quarto", "Quarto de hóspedes", "Banheiro", "Cozinha"]
        for frase, regra in (("não perguntar sobre pet shop no cômodo do quarto", {"fora": ["Quarto"]}),
                             ("Só no banheiro e na cozinha", {"so": ["Banheiro", "Cozinha"]}),
                             ("nunca no quarto de hospedes", {"fora": ["Quarto de hóspedes"]}),
                             ("menos na SALA e no Quarto de Hóspedes", {"fora": ["Sala", "Quarto de hóspedes"]}),
                             ("sempre", {}), ("na salada", {}), ("", {})):
            self.assertEqual(rondas.quando_regra(frase, C), regra, frase)
        self.assertTrue(rondas.vale_em({"fora": ["Quarto"]}, "Quarto de hóspedes"))
        self.assertFalse(rondas.vale_em({"fora": ["Quarto"]}, "quarto"))
        self.assertEqual([rondas.vale_em({"so": ["Banheiro"]}, c) for c in ("Banheiro", "Sala", "")], [True, False, True])
        self.casa()
        nova = {"id": "casa", "nome": "Ronda da casa", "onde": True,
                "etapas": [{"de": "casa.feita"}, {"de": "casa.pet", "quando": "Não perguntar na Cozinha"}, {"de": "casa.mercado", "quando": "só na cozinha"}]}
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": nova})
        self.assertEqual((st, ed["comodos"], ed["max"]["quando"]), (200, ["Sala", "Cozinha"], 160))
        self.assertEqual([e["quando"] for e in ed["rondas"][0]["etapas"]], ["", "Não perguntar na Cozinha", "só na cozinha"])
        guardada = json.load(open(S.MINHAS_ARQ, encoding="utf-8"))["rondas"]["casa"]["etapas"]
        self.assertEqual([(e.get("fora"), e.get("so")) for e in guardada], [(None, None), (["Cozinha"], None), (None, ["Cozinha"])])
        self.assertEqual(self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})[0], 200)
        self.assertEqual(S.RONDAS_ATIVAS["u-ana"]["etapas"], ["feita", "pet"], "na Sala: sem o mercado")
        self.j("/api/ronda", {"acao": "sair"})
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Cozinha"})
        self.assertEqual(S.RONDAS_ATIVAS["u-ana"]["etapas"], ["feita", "mercado"], "na Cozinha: sem o pet shop")
        self.j("/api/ronda", {"acao": "sair"})
        # uma frase sem cômodo nenhum não é guardada: o erro diz o que escrever; numa ronda sem cômodo, o campo não vale
        st, r = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": dict(nova, etapas=[{"de": "casa.pet", "quando": "de vez em quando"}])})
        self.assertEqual((st, "escreva o nome de um cômodo" in r["erro"]), (400, True))
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "Sem cômodo", "onde": False, "etapas": [{"de": "casa.pet", "quando": "não na Sala"}]}})
        self.assertEqual((st, ed["rondas"][-1]["etapas"][0]["quando"]), (200, ""))
        # só uma etapa, que não vale no cômodo: a ronda não começa ali
        self.j("/api/rondas/editor", {"acao": "salvar", "ronda": dict(nova, etapas=[{"de": "casa.pet", "quando": "não na Sala"}])})
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual((st, r["erro"]), (400, "Nenhuma pergunta desta ronda vale neste cômodo."))

    def test_mais_etapas_prontas(self):
        """1.32.0 (o dono: "mais opções disponíveis com base nos principais temas. Exemplo: investimentos, bens"): etapas
        prontas que não estão em nenhuma ronda daqui entram no catálogo, com as mesmas regras (uma pergunta só)."""
        self.casa()
        self.gerencia = self.ligar("gerencia", "GerencIA", [ferr("investimentos"), ferr("resumo")], {"investimentos": "2 investimentos: CDB 1.000; Tesouro 2.000."})
        cat = {c["de"]: c for c in self.j("/api/rondas/editor")[1]["catalogo"]}
        self.assertEqual((cat["mais.invest"]["grupo"], cat["mais.invest"]["nome_app"], cat["mais.invest"]["ligada"], cat["mais.bens"]["ligada"], cat["mais.cupons"]["ligada"]),
                         ("Investimentos", "GerencIA", True, True, False))
        self.assertNotIn("mais", [r["id"] for r in self.j("/api/rondas/editor")[1]["rondas"]], "não é uma ronda: só etapas para escolher")
        for e in rondas.MAIS["mais"]["etapas"]:
            p = e["pergunta"]
            self.assertEqual((p.count("?"), p.endswith("?")), (1, True), p)
            self.assertNotRegex(p, r" ou |,|…", p)
        ids = [c["de"] for c in rondas.catalogo()]
        self.assertEqual(len(ids), len(set(ids)))
        # 1.33.0: toda etapa pronta usa uma ferramenta que o app tem de verdade (os nomes conferidos nos repositórios dos apps)
        tem = {"gerencia": "resumo lancamentos contas_a_pagar investimentos cadastros lancar novo_investimento novo_fixo ajustar_saldo marcar_pago"
                           " faturas_do_email beneficios oportunidades encerrar_fixo dicas comparar_meses projecao fora_do_padrao",
               "inventario": "resumo buscar_itens novidades cadastrar_itens avaliar recursos buscar_recursos conferir_novidades", "economia": "lista reposicao ofertas roteiro cupons comprei por_na_lista tirar_da_lista historico_precos buscar_agora",
               "resolvia": "resumo tarefas repeticoes comece_por_aqui pontos editar_lista concluir_tarefa criar_tarefa editar_tarefa relatorio",
               "cronologia": "resumo agenda cadastros placar criar_compromisso editar_compromisso pular ferias definir_premio premio_entregue",
               "memoria": "resumo buscar editar_bloco acrescentar editar_categoria nova_folha",
               "odisseia": "resumo buscar marcar lista_pronta proximo_episodio adicionar adicionar_colecao marcar_varios sugerir", "casa": "estado comando historico tempo manutencao",
               "correria": "lembrancas esquecer"}
        tem["economia"] += " reposto preco repor combustivel"
        # 1.49.0: as conferidas nos repositórios de hoje (InventarIA 1.116.0, GerencIA 1.105.0, CronologIA 1.123.0)
        tem["inventario"] += " vendas marcar_vendido receber_venda fipe editar_item"
        tem["gerencia"] += " conferir_agora previsao_mes novo_beneficio conta_de_luz cambio"
        tem["cronologia"] += " mudar_dia"
        # 1.79.0: as leituras novas (GerencIA 1.117.0 e 1.118.0, ResolvIA 2.122.0, MemorIA 1.71.0)
        tem["gerencia"] += " metas gastos_mes"
        tem["resolvia"] += " por_pessoa"
        tem["memoria"] += " lembretes_hoje"
        tem["gerencia"] += " horas lancar_horas"  # 1.106.0: o Salário por hora (GerencIA 1.150.0)
        # 1.117.0: o Procurar dos benefícios e o O mês fecha (GerencIA 1.161.0), o carrinho (EconomIA) e o Apagar várias (ResolvIA)
        tem["gerencia"] += " procurar_beneficios mes_fecha"
        tem["economia"] += " carrinho"
        tem["resolvia"] += " apagar_tarefas"
        tem["inventario"] += " amados_e_odiados"  # 1.119.0: os amados e os odiados (InventarIA 1.178.0)
        # 1.125.0: o indicadores de cada app, as Rotinas esquecidas e os Anexos (CronologIA 1.191.0 e 1.193.0), o Escolher a marca
        # (EconomIA 1.110.0), as Novidades dos jogos (OdisseIA 0.52.0) e os números da casa daqui
        tem["cronologia"] += " indicadores rotinas_esquecidas anexos marcar_feito"
        tem["resolvia"] += " indicadores"
        tem["memoria"] += " indicadores editar_folha"
        tem["gerencia"] += " indicadores"
        tem["economia"] += " escolher_marca"
        tem["odisseia"] += " indicadores novidades apagar"
        tem["correria"] += " indicadores_da_casa cotas"
        # 1.146.0: voos (CronologIA 1.203.0), preço de mercado e gostos (InventarIA 1.191.0/1.194.0) e cotas (CorrerIA 1.143.0)
        tem["cronologia"] += " voos"
        tem["inventario"] += " preco_mercado gosto_consumivel"
        for c in rondas.catalogo():
            for f in (c["precisa"], *c["tambem"]):
                app, _, nome = f.partition("_")
                self.assertIn(nome, tem[app].split(), c["de"])
        self.assertEqual((cat["mais.novidades"]["nome_app"], cat["mais.manut"]["grupo"], len([c for c in rondas.catalogo() if c["de"].startswith("mais.")])), ("InventarIA", "Manutenção", 150))
        for e in rondas.MAIS["mais"]["etapas"]:  # o que a IA lê também é de uma ferramenta que o app tem
            for f in re.findall(r"Use ([a-z]+)_([a-z_]+)", e["pedido"] or ""):
                self.assertIn(f[1], tem[f[0]].split(), e["id"])
        # as Novidades só com elas ligadas no InventarIA (opcoes.novidades no resumo, InventarIA 1.98.0)
        self.assertEqual(rondas.opcoes({"opcoes": {"novidades": True, "bens": False}}), {"novidades", "garantia"})
        # 1.63.7: a etapa Garantias só com o Controlar garantia (InventarIA 1.124.0); sem a chave, num InventarIA de antes, vale
        self.assertEqual(rondas.opcoes({"opcoes": {"novidades": True, "garantia": False}}), {"novidades"})
        self.assertEqual(next(e for e in rondas.MAIS["mais"]["etapas"] if e["id"] == "garantias").get("so_com"), "garantia")
        self.assertIn("Use inventario_novidades e conte", rondas.MAIS["mais"]["etapas"][16]["pedido"].format(do_comodo=""))
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "Patrimônio", "onde": False, "etapas": [{"de": "mais.invest"}, {"de": "mais.bens"}]}})
        rid = ed["rondas"][-1]["id"]
        self.assertEqual((st, [e["de"] for e in ed["rondas"][-1]["etapas"]]), (200, ["mais.invest", "mais.bens"]))
        # os bens só com Usar bens ligado no InventarIA (a casa de teste não diz que estão)
        self.assertEqual([e["id"] for x in self.j("/api/rondas")[1]["rondas"] if x["id"] == rid for e in x["etapas"]], ["invest"])
        p = rondas.pedido(rid, "invest", "", S.FERR.todas(), 1, 1)
        self.assertIn("Use gerencia_investimentos e conte os investimentos", p)
        self.assertNotIn("cômodo «»", rondas.pedido(rid, "invest", "", S.FERR.todas(), 1, 1))

    def test_rondas_do_patrimonio_e_da_semana(self):
        """1.34.0: duas rondas daqui, sem cômodo, montadas com as etapas do MAIS (no catálogo cada etapa aparece uma vez só)."""
        self.casa()
        self.gerencia = self.ligar("gerencia", "GerencIA", [ferr("investimentos"), ferr("contas_a_pagar"), ferr("novo_investimento", grava=True)],
                                   {"investimentos": "TOTAL: 2\n- CDB: 1.000\n- Tesouro: 2.000", "contas_a_pagar": "TOTAL: 0"})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertEqual((L["patrimonio"]["nome"], L["patrimonio"]["sem_onde"], [e["id"] for e in L["patrimonio"]["etapas"]]),
                         ("Ronda do patrimônio", True, ["invest", "invest_vence", "invest_novo", "valiosos", "sem_valor", "sem_foto", "garantias"]), "sem os bens e as novidades, desligados na casa de teste")
        self.assertEqual((L["semana"]["nome"], [e["id"] for e in L["semana"]["etapas"]]), ("Ronda da semana", ["hoje", "externos", "atrasadas"]), "só as etapas dos apps ligados (aqui, o ResolvIA e o GerencIA)")
        self.assertEqual([e["id"] for e in rondas.PADRAO["semana"]["etapas"]], ["hoje", "comece", "semana", "paradas", "velhas", "atrasadas_sobem", "pendencias", "externos", "por_pessoa", "agenda_semana", "aniversarios", "manut", "puladas", "esquecidas", "equip_sem_manut",
                                                                         "remedios", "remedio_atraso", "consumiveis_semana", "atrasadas", "horas_mes", "placar", "premio", "premio_entregue", "combustivel"])
        ed = self.j("/api/rondas/editor")[1]
        pat = next(r for r in ed["rondas"] if r["id"] == "patrimonio")
        self.assertEqual((pat["minha"], pat["mudada"], [e["de"] for e in pat["etapas"]][:2]), (False, False, ["mais.invest", "mais.invest_vence"]))
        ids = [c["de"] for c in ed["catalogo"]]
        self.assertEqual((len(ids), [i for i in ids if i.startswith(("patrimonio.", "semana."))]), (len(set(ids)), []))
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "patrimonio"})
        self.assertEqual((st, r["ronda"]["ativa"]["id"], "CDB" in r["mensagens"][-1]["texto"], "Algum investimento mudou de valor?" in r["mensagens"][-1]["texto"]), (200, "patrimonio", True, True))
        self.j("/api/ronda", {"acao": "sair"})
        # mudar uma delas e voltar ao original, como as outras daqui
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"id": "semana", "nome": "Minha semana", "onde": False, "etapas": [{"de": "mais.hoje"}]}})
        sem = next(r for r in ed["rondas"] if r["id"] == "semana")
        self.assertEqual((st, sem["nome"], sem["mudada"]), (200, "Minha semana", True))
        ed = self.j("/api/rondas/editor", {"acao": "restaurar", "id": "semana"})[1]
        self.assertEqual(len(next(r for r in ed["rondas"] if r["id"] == "semana")["etapas"]), 24)  # 1.125.0: + 5

    def test_ronda_do_lazer(self):
        """1.36.0 (o dono: "veja mais quais etapas e ferramentas podem ficar nas rondas como templates"): a Ronda do lazer, com
        as etapas do OdisseIA (sem cômodo); sem o OdisseIA ligado, ela não aparece."""
        self.casa()
        self.assertNotIn("lazer", [x["id"] for x in self.j("/api/rondas")[1]["rondas"]], "sem o OdisseIA, sem a ronda")
        self.odisseia = self.ligar("odisseia", "OdisseIA", [ferr("resumo"), ferr("buscar"), ferr("lista_pronta"), ferr("marcar", grava=True), ferr("proximo_episodio", grava=True)],
                                   {"resumo": "TOTAL: 1\n- Mar de Estrelas: parou em T1 E3, faltam 2", "buscar": "TOTAL: 0", "lista_pronta": "TOTAL: 2\n- Farol Distante · filme\n- Casa no Morro · série"})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertEqual((L["lazer"]["nome"], L["lazer"]["sem_onde"], [e["id"] for e in L["lazer"]["etapas"]]),
                         ("Ronda do lazer", True, ["continuar", "quero_ver", "quero_jogar", "quero_ler", "em_alta", "estreias"]), "o Vão sair pede o Criar compromisso do CronologIA")
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "lazer"})
        self.assertEqual((st, "Mar de Estrelas" in r["mensagens"][-1]["texto"], "Viu algum episódio novo?" in r["mensagens"][-1]["texto"]), (200, True, True))
        self.j("/api/ronda", {"acao": "sair"})
        self.assertEqual(rondas.vazio("lazer", "quero_jogar", 0), "Nenhum jogo em Quero jogar.")
        self.assertEqual(rondas.vazio("lazer", "em_alta", 2), "2 títulos no OdisseIA.")

    def test_etapas_de_1_38(self):
        """1.38.0 (o dono: "cria mais para a casa, energia, cores da luz talvez, temperatura cômodos?"; "a MemorIA parece que
        tem poucas etapas"; "Casa e OdisseIA também"; "o ResolvIA também"; "do MemorIA poderia ter pra revisar horários"):
        mais etapas prontas de cada app e a Ronda dos aparelhos."""
        por_app = {}
        for c in rondas.catalogo():
            por_app[c["nome_app"]] = por_app.get(c["nome_app"], 0) + 1
        for app, n in (("Home Assistant", 9), ("MemorIA", 10), ("OdisseIA", 12), ("ResolvIA", 14)):  # 1.137.1: «Casa» virou «Home Assistant»
            self.assertGreaterEqual(por_app[app], n, app)
        ap = rondas.PADRAO["aparelhos"]
        self.assertEqual((ap["nome"], ap["onde"], [e["id"] for e in ap["etapas"]]),
                         ("Ronda dos aparelhos", None, ["ligado", "energia", "energia_ontem", "luzes", "temperatura", "seguranca", "baterias", "sem_resposta", "casa_em_dia", "aspirador", "equip_sem_manut", "recursos"]))
        self.assertIn("Use casa_estado com tipo temperatura e conte", rondas.pedido("aparelhos", "temperatura", "", [], 1, 1))
        self.assertIn("Use memoria_resumo e conte os blocos que abrem sozinhos", rondas.etapa_de("anotacoes", "horarios")["pedido"])
        self.assertEqual(rondas.precisa_todas(rondas.etapa_de("aparelhos", "aspirador")), ("casa_comando", "casa_estado"))
        self.assertEqual((rondas.vazio("aparelhos", "baterias", 0), rondas.vazio("aparelhos", "luzes", 2), rondas.vazio("anotacoes", "horarios", 0)),
                         ("Nenhuma bateria fraca.", "2 luzes acesas no Home Assistant.", "Nenhum bloco encontrado."))
        # só com a ferramenta que a etapa usa: sem o casa_comando (a casa desligada), o aspirador sai; os pontos, só com eles no ResolvIA
        self.casa()
        self.ligar("resolvia", "ResolvIA", [ferr("resumo"), ferr("tarefas"), ferr("editar_lista", True)], {"resumo": "TOTAL: 2"})
        cat = {c["de"]: c for c in self.j("/api/rondas/editor")[1]["catalogo"]}
        self.assertEqual((cat["mais.listas"]["ligada"], cat["mais.pontos"]["ligada"], cat["mais.externos"]["ligada"]), (True, False, True))

    def test_rondas_e_etapas_de_1_37(self):
        """1.37.0 (o dono: "as etapas e a ronda devem ficar completíssimas para o modo manual"): cinco rondas novas, mais
        etapas nas de sempre, a etapa que lê um app e muda outro (as duas ferramentas precisam existir) e o link pelo que a
        etapa lê."""
        P = {r: [e["id"] for e in rondas.PADRAO[r]["etapas"]] for r in ("dia", "noite", "financas", "anotacoes", "viagem", "compras", "chegada")}
        self.assertEqual(P["dia"], ["tempo_hoje", "temperatura", "agenda_hoje", "lembretes_hoje", "remedio_hoje", "rotinas_atrasadas", "hoje", "comece", "pular", "sai_hoje", "sem_resposta"])
        self.assertEqual(P["noite"], ["ligado", "luzes", "seguranca", "remedio_hoje", "horas_hoje", "agenda_hoje", "sai_hoje", "ver_hoje", "amanha"])
        self.assertEqual(P["financas"][:2], ["faturas_email", "atrasadas"])
        self.assertEqual(P["anotacoes"], ["blocos", "folhas", "horarios", "lembretes_hoje", "sem_horario", "sem_categoria", "parados", "diario", "abre_sem_escrita", "checklists", "arquivados"])  # 1.38.0; 1.125.0
        self.assertEqual(P["viagem"], ["ferias", "voos", "contas_viagem", "cambio_viagem", "remedios_levar", "lista_viagem", "combustivel", "ligado", "luzes", "seguranca", "baterias"])
        self.assertEqual((P["compras"][:2], "cupons" in P["compras"], "reposto" in P["chegada"]), (["lista", "limpar"], True, True))
        # 1.57.3 (o dono: "rondas com uma pergunta só é sacanagem… coloca pelo menos umas 3"): as que passam pela casa no Home
        # Assistant (que está sempre lá) têm pelo menos três perguntas dela, e a do mês, duas
        casa = {r: sum(e["app"] == "casa" for e in rondas.PADRAO[r]["etapas"]) for r in ("dia", "noite", "viagem", "aparelhos", "mes")}
        self.assertEqual(casa, {"dia": 3, "noite": 3, "viagem": 4, "aparelhos": 10, "mes": 2})
        self.assertEqual([e["id"] for e in rondas.PADRAO["mes"]["etapas"]][:8], ["gastos", "contas", "recebidos", "fixos", "saldo", "subiu", "previsao", "faturas_email"])
        for r in rondas.PADRAO.values():  # a etapa do MAIS numa ronda daqui vem com o de do MAIS, como nas rondas feitas só delas
            for e in r["etapas"]:
                if e.get("de"):
                    self.assertTrue(e["de"].startswith("mais."), e["de"])
        self.assertEqual(rondas.precisa_todas(rondas.etapa_de("lazer", "lancamentos")), ("cronologia_criar_compromisso", "odisseia_resumo"))
        self.casa()
        self.ligar("odisseia", "OdisseIA", [ferr("resumo"), ferr("lista_pronta")], {"resumo": "TOTAL: 0", "lista_pronta": "TOTAL: 0"})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertNotIn("lancamentos", [e["id"] for e in L["lazer"]["etapas"]], "lê o OdisseIA, mas o lembrete é do CronologIA")
        cat = {c["de"]: c for c in self.j("/api/rondas/editor")[1]["catalogo"]}
        self.assertEqual((cat["mais.lancamentos"]["ligada"], cat["mais.estreias"]["ligada"], cat["mais.lancamentos"]["tambem"]), (False, True, ["odisseia_resumo"]))
        self.ligar("cronologia", "CronologIA", [ferr("criar_compromisso", grava=True), ferr("agenda"), ferr("resumo")], {"agenda": "TOTAL: 0", "resumo": "TOTAL: 0"})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertIn("lancamentos", [e["id"] for e in L["lazer"]["etapas"]])
        self.assertEqual([e["id"] for e in L["dia"]["etapas"]], ["agenda_hoje", "remedio_hoje", "hoje", "sai_hoje"])
        ed = self.j("/api/rondas/editor")[1]
        laz = next(r for r in ed["rondas"] if r["id"] == "lazer")
        self.assertTrue(next(e for e in laz["etapas"] if e["de"] == "mais.lancamentos")["ligada"])
        # o link: a agenda no Calendário, o de hoje no Agora, o placar nas Recompensas
        pn = {"cronologia": "/app/x_cronologia"}
        self.assertEqual((rondas.abrir("dia", "agenda_hoje", "", pn)["href"], rondas.abrir("dia", "remedio_hoje", "", pn)["href"],
                          rondas.abrir("semana", "placar", "", pn)["href"], rondas.abrir("semana", "remedios", "", pn)["href"]),
                         ("/app/x_cronologia/calendario?aba=calendario", "/app/x_cronologia", "/app/x_cronologia/mais/recompensas", "/app/x_cronologia/mais/rotinas?aba=rotinas"))
        # o que está ligado: a casa toda à noite, o cômodo na Ronda da casa (quando o casa_estado aceita o cômodo)
        T = [{"id": "casa_estado", "entrada": {"type": "object", "properties": {"busca": {}, "ligados": {}, "comodo": {}}}}]
        self.assertIn("Use casa_estado com ligados true e conte", rondas.pedido("noite", "ligado", "", T, 1, 4))
        self.assertIn("ligados true do cômodo «Sala» (o campo comodo)", rondas.pedido("casa", "ligado", "Sala", T, 1, 4))
        self.assertEqual((rondas.vazio("noite", "ligado", 0), rondas.vazio("financas", "faturas_email", 2)), ("Nada ligado ou aberto.", "2 faturas no GerencIA."))

    def test_modo_simples_mudar_criar_voltar_e_apagar(self):
        self.casa()
        st, ed = self.j("/api/rondas/editor")
        self.assertEqual((st, ed["avancado"], ed["leituras"]), (200, False, []))
        self.assertEqual([r["id"] for r in ed["rondas"]], ["casa", "compras", "chegada", "mes", "patrimonio", "semana", "lazer", "dia", "noite", "financas", "anotacoes", "aparelhos", "viagem", "revisao"])
        casa = ed["rondas"][0]
        self.assertEqual((casa["minha"], casa["mudada"], casa["onde"], casa["etapas"][0]["de"], casa["etapas"][0]["ligada"]), (False, False, True, "casa.feita", True))
        cat = {c["de"]: c for c in ed["catalogo"]}
        self.assertEqual((cat["casa.item_novo"]["nome_app"], cat["casa.item_novo"]["ligada"], cat["mes"+".contas"]["ligada"]), ("InventarIA", True, False))
        # mudar a Ronda da casa: duas etapas, outra ordem, a pergunta de uma com as palavras da pessoa
        nova = {"id": "casa", "nome": "Ronda da minha casa", "onde": True,
                "etapas": [{"de": "casa.item_novo", "pergunta": "Tem coisa nova aqui em {onde}?"}, {"de": "casa.feita"}]}
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": nova})
        casa = ed["rondas"][0]
        self.assertEqual((st, casa["nome"], casa["mudada"], [e["id"] for e in casa["etapas"]]), (200, "Ronda da minha casa", True, ["item_novo", "feita"]))
        self.assertEqual(rondas.pergunta("casa", "item_novo", "Sala"), "Tem coisa nova aqui em Sala?")
        self.assertEqual(rondas.pergunta("casa", "feita", "Sala"), "Alguma dessas tarefas já foi feita?", "sem pergunta nova, a da etapa pronta")
        self.assertIn("tudo é item da casa do cômodo «Sala»", rondas.contexto("casa", "item_novo", "Sala"), "as regras da etapa pronta continuam")
        st, r = self.j("/api/rondas")
        self.assertEqual([(x["nome"], len(x["etapas"])) for x in r["rondas"] if x["id"] == "casa"], [("Ronda da minha casa", 2)])
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual((st, r["ronda"]["ativa"]["total"]), (200, 2))
        self.assertIn("Tem coisa nova aqui em Sala?", r["mensagens"][-1]["texto"])
        # uma ronda nova, sem cômodo; a mesma etapa duas vezes ganha outro id; salvar acaba a ronda em andamento
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "  Garagem  ", "etapas": [{"de": "casa.item_novo"}, {"de": "casa.item_novo", "pergunta": "E na prateleira de {cima}?"}]}})
        minha = ed["rondas"][-1]
        self.assertEqual((st, minha["nome"], minha["minha"], minha["onde"], [e["id"] for e in minha["etapas"]]), (200, "Garagem", True, False, ["item_novo", "item_novo_2"]))
        self.assertRegex(minha["id"], r"^m[0-9a-f]{6}$")
        self.assertEqual(minha["etapas"][1]["pergunta"], "E na prateleira de {cima}?", "as chaves da pessoa não são campos")
        self.assertEqual(rondas.pergunta(minha["id"], "item_novo_2", ""), "E na prateleira de {cima}?")
        self.assertEqual(S.RONDAS_ATIVAS, {})
        # 1.160.1: a resposta do Salvar se perdeu e a pessoa tocou de novo: a mesma ronda, não outra; com um nome diferente, outra
        igual = {"nome": "Garagem", "etapas": [{"de": "casa.item_novo"}, {"de": "casa.item_novo", "pergunta": "E na prateleira de {cima}?"}]}
        st, de_novo = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": igual})
        self.assertEqual((st, [r["id"] for r in de_novo["rondas"]]), (200, [r["id"] for r in ed["rondas"]]))
        st, outra = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": dict(igual, nome="Garagem de cima")})
        self.assertEqual((st, len(outra["rondas"])), (200, len(ed["rondas"]) + 1))
        self.assertEqual(self.j("/api/rondas/editor", {"acao": "apagar", "id": outra["rondas"][-1]["id"]})[0], 200)
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(oct(os.stat(S.MINHAS_ARQ).st_mode & 0o777), "0o600")
        # o que não vale
        for ronda, erro in (({"nome": "A", "etapas": [{"de": "casa.feita"}]}, "Dê um nome à ronda."),
                            ({"nome": "Vazia", "etapas": []}, "A ronda precisa de pelo menos uma etapa."),
                            ({"nome": "Muitas", "etapas": [{"de": "casa.feita"}] * 31}, "Uma ronda tem até 30 etapas."),
                            ({"nome": "Duas", "etapas": [{"de": "casa.feita", "pergunta": "Fez? E guardou?"}]}, "Cada etapa é uma pergunta só, terminando com «?»."),
                            ({"nome": "Sem", "etapas": [{"de": "casa.feita", "pergunta": "Conte as tarefas."}]}, "Cada etapa é uma pergunta só, terminando com «?»."),
                            ({"nome": "Curta", "etapas": [{"de": "casa.feita", "pergunta": "Ok?"}]}, "Escreva a pergunta de cada etapa."),
                            ({"nome": "Longa", "etapas": [{"de": "casa.feita", "pergunta": "a" * 160 + "?"}]}, "A pergunta fica com até 160 letras."),
                            ({"nome": "Some", "etapas": [{"de": "casa.nao_existe"}]}, "Essa etapa não existe mais. Tire-a da ronda."),
                            ({"nome": "Torta", "etapas": ["x"]}, "Etapa inválida."),
                            ({"nome": "Livre", "etapas": [{"ferramenta": "inventario_resumo", "titulo": "Resumo", "pergunta": "Tudo certo?"}]}, "Uma etapa livre só no modo avançado."),
                            ({"id": "sumiu", "nome": "Outra", "etapas": [{"de": "casa.feita"}]}, "Essa ronda não existe mais.")):
            self.assertEqual(self.j("/api/rondas/editor", {"acao": "salvar", "ronda": ronda}), (400, {"erro": erro}), ronda["nome"])
        # voltar ao original e apagar: cada um só na sua
        self.assertEqual(self.j("/api/rondas/editor", {"acao": "apagar", "id": "casa"})[0], 400)
        self.assertEqual(self.j("/api/rondas/editor", {"acao": "restaurar", "id": minha["id"]})[0], 400)
        self.assertEqual(self.j("/api/rondas/editor", {"acao": "outra"}), (400, {"erro": "Pedido inválido."}))
        st, ed = self.j("/api/rondas/editor", {"acao": "restaurar", "id": "casa"})
        self.assertEqual((ed["rondas"][0]["nome"], ed["rondas"][0]["mudada"], len(ed["rondas"][0]["etapas"]) > 5), ("Ronda da casa", False, True))
        st, ed = self.j("/api/rondas/editor", {"acao": "apagar", "id": minha["id"]})
        self.assertEqual([r["id"] for r in ed["rondas"]], ["casa", "compras", "chegada", "mes", "patrimonio", "semana", "lazer", "dia", "noite", "financas", "anotacoes", "aparelhos", "viagem", "revisao"])
        with mock.patch.object(rondas, "MAX_RONDAS", 0):
            self.assertEqual(self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "Mais uma", "etapas": [{"de": "casa.feita"}]}})[1]["erro"], "Já são 0 rondas suas. Apague alguma.")

    def test_modo_avancado_o_que_a_ia_le_e_a_etapa_livre(self):
        self.casa()
        st, ed = self.j("/api/rondas/editor", {"acao": "avancado", "liga": True})
        self.assertEqual((st, ed["avancado"]), (200, True))
        lidas = {f["id"]: f for f in ed["leituras"]}
        self.assertEqual((lidas["inventario_resumo"]["nome_app"], "resolvia_criar_tarefa" in lidas), ("InventarIA", False), "só as leituras")
        ronda = {"nome": "Oficina", "onde": True, "etapas": [
            {"de": "casa.item_novo", "pedido": "Conte só as ferramentas {elétricas}."},
            {"ferramenta": "economia_lista", "titulo": "A lista", "pergunta": "Falta comprar alguma coisa para {onde}?", "pedido": "Diga só os 3 primeiros."}]}
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": ronda})
        minha = ed["rondas"][-1]
        rid = minha["id"]
        self.assertEqual([(e["id"], e.get("de"), e.get("ferramenta"), e["pedido"], e["app"]) for e in minha["etapas"]],
                         [("item_novo", "casa.item_novo", None, "Conte só as ferramentas {elétricas}.", "InventarIA"), ("livre", None, "economia_lista", "Diga só os 3 primeiros.", "EconomIA")])
        todas = S.FERR.todas()
        p = rondas.pedido(rid, "item_novo", "Sala", todas, 1, 2)
        self.assertIn("Use inventario_buscar_itens do cômodo «Sala» (o campo comodo). Conte só as ferramentas {elétricas}.", p)
        p = rondas.pedido(rid, "livre", "Sala", todas, 2, 2)
        self.assertIn("Use economia_lista e conte o que há. Diga só os 3 primeiros.", p)
        self.assertIn("o app escreve a pergunta «Falta comprar alguma coisa para Sala?»", p)
        self.assertNotIn("nunca peça valor", rondas.contexto(rid, "livre", "Sala"), "uma etapa livre não tem as regras de uma pronta")
        # erros do modo avançado
        for etapa, erro in (({"ferramenta": "nao_existe", "titulo": "X", "pergunta": "Tudo certo?"}, "Escolha o que a IA lê na etapa livre (o app precisa estar ligado)."),
                            ({"ferramenta": "economia_lista", "titulo": " ", "pergunta": "Tudo certo?"}, None),
                            ({"de": "casa.feita", "pedido": "a" * 601}, "O que a IA lê fica com até 600 letras.")):
            st, r = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"nome": "Erro", "etapas": [etapa]}})
            self.assertEqual((st, r.get("erro")) if erro else (st, None), (400, erro) if erro else (200, None), etapa)
        # desligado o modo avançado: o que foi escrito continua valendo, e salvar no modo simples não apaga
        st, ed = self.j("/api/rondas/editor", {"acao": "avancado", "liga": False})
        self.assertEqual(ed["leituras"], [])
        etapas = [dict(e, pergunta="Chegou coisa nova?", pedido="") if e["id"] == "item_novo" else e for e in minha["etapas"]]
        st, ed = self.j("/api/rondas/editor", {"acao": "salvar", "ronda": {"id": rid, "nome": "Oficina", "onde": True, "etapas": etapas}})
        de_novo = next(r for r in ed["rondas"] if r["id"] == rid)
        self.assertEqual([(e["pergunta"], e["pedido"]) for e in de_novo["etapas"]],
                         [("Chegou coisa nova?", "Conte só as ferramentas {elétricas}."), ("Falta comprar alguma coisa para {onde}?", "Diga só os 3 primeiros.")])
        # um app desligado: a etapa fica marcada e fora da ronda de agora
        shutil.rmtree(os.path.join(S.SHARE_DIR, "economia"))
        st, ed = self.j("/api/rondas/editor")
        self.assertEqual([e["ligada"] for e in next(r for r in ed["rondas"] if r["id"] == rid)["etapas"]], [True, False])
        self.assertEqual([len(x["etapas"]) for x in self.j("/api/rondas")[1]["rondas"] if x["id"] == rid], [1])
        # o arquivo estragado ou com uma etapa que sumiu não derruba nada
        rondas.montar({"rondas": {"casa": "x", "Ruim!": {}, "mzz": {"nome": "Sumiu", "etapas": [{"de": "casa.nao_existe"}, "x"]}}})
        self.assertEqual(list(rondas.RONDAS), ["casa", "compras", "chegada", "mes", "patrimonio", "semana", "lazer", "dia", "noite", "financas", "anotacoes", "aparelhos", "viagem", "revisao"])


class TestLinksEMais(Base):
    """1.22.0: cada etapa leva o link do app dela, já no lugar; a lista menor que o total termina em «e mais N»."""

    def test_o_endereco_do_app_pelo_nome_da_maquina(self):
        self.assertEqual(apps.painel_de({"url": "http://a1b2c3d4-inventario:8099"}), "/app/a1b2c3d4_inventario")
        self.assertEqual(apps.painel_de({"url": "http://a1b2c3d4-ofertas-do-bairro:8099/"}), "/app/a1b2c3d4_ofertas_do_bairro")
        self.assertEqual(apps.painel_de({"url": "http://127.0.0.1:8191", "painel": "/app/x1_gerencia"}), "/app/x1_gerencia", "o que o app disser vale")
        for fora in ({"url": "http://127.0.0.1:8191"}, {"url": "http://localhost:8099"}, {}):
            self.assertIsNone(apps.painel_de(fora))
        self.assertEqual(apps.painel_de({"url": "http://a-b:1", "painel": "https://outro.site/app/x"}), "/app/a_b", "um painel que não é /app/… não vale")

    def test_o_link_de_cada_etapa(self):
        P = {"inventario": "/app/x_inventario", "resolvia": "/app/x_resolvia", "cronologia": "/app/x_cronologia", "economia": "/app/x_economia"}
        ab = lambda rid, eid, onde: rondas.abrir(rid, eid, onde, P)
        self.assertEqual(ab("casa", "item_novo", "Sala de estar"), {"texto": "Abrir no InventarIA", "href": "/app/x_inventario/comodo/Sala%20de%20estar"})
        self.assertEqual(ab("casa", "cons_novo", "Sala")["href"], "/app/x_inventario/consumiveis")
        self.assertEqual(ab("casa", "feita", "Área de serviço"), {"texto": "Abrir no ResolvIA", "href": "/app/x_resolvia/buscar/comodo/%C3%81rea%20de%20servi%C3%A7o?aba=buscar&comodo=%C3%81rea%20de%20servi%C3%A7o"})
        self.assertEqual(ab("casa", "rotina_nova", "Sala")["href"], "/app/x_cronologia/mais/rotinas/comodo/Sala?aba=rotinas&comodo=Sala")
        self.assertEqual(ab("mes", "rotinas", "")["href"], "/app/x_cronologia/mais/rotinas?aba=rotinas")
        self.assertEqual(ab("casa", "mercado", "Sala")["href"], "/app/x_economia")
        self.assertEqual(ab("mes", "tarefas", "")["href"], "/app/x_resolvia?aba=prazos")
        self.assertEqual(ab("mes", "agenda", "")["href"], "/app/x_cronologia/calendario?aba=calendario")
        self.assertEqual(ab("mes", "itens", "")["href"], "/app/x_inventario")
        self.assertIsNone(ab("mes", "gastos", ""), "sem o endereço do app, sem link")
        self.assertIsNone(rondas.abrir("casa", "item_novo", "Sala", {}))

    def test_e_mais_no_fim_da_lista(self):
        t = "Você tem 10 itens.\n\n- Tapete\n- Quadro\n- Mesa\n\n*Chegou algum item novo?*"
        self.assertEqual(rondas.e_mais(t, 10), "Você tem 10 itens.\n\n- Tapete\n- Quadro\n- Mesa\n- e mais 7\n\n*Chegou algum item novo?*")
        for igual, n in ((t, 3), (t, 2), (t, None), (t, 0), ("Nada aqui.\n\n*Falta algo?*", 4), (t.replace("- Mesa", "- e mais 8"), 10)):
            self.assertEqual(rondas.e_mais(igual, n), igual)

    def test_a_etapa_leva_o_link_e_o_e_mais(self):
        self.casa()
        com_painel("resolvia", "/app/x_resolvia")
        with mock.patch.object(S, "responder_ia", return_value=("TOTAL: 5\nVocê tem 5 tarefas.\n- Trocar a lâmpada\n- Regar a planta", ["ResolvIA"], False)):
            st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual(st, 200)
        m = r["mensagens"][-1]
        self.assertEqual(m["abrir"], {"texto": "Abrir no ResolvIA", "href": "/app/x_resolvia/buscar/comodo/Sala?aba=buscar&comodo=Sala"})
        self.assertIn("- Regar a planta\n- e mais 3", m["texto"])
        st, r = self.j("/api/ronda", {"acao": "proxima"})  # 1.22.2: Tarefas: Nova é só uma pergunta: sem o botão
        self.assertEqual(r["ronda"]["ativa"]["etapa"], "Nova")
        self.assertNotIn("abrir", r["mensagens"][-1], "uma pergunta só não tem o que abrir")
        st, r = self.j("/api/ronda", {"acao": "proxima"})  # Itens (InventarIA, sem o endereço do app: sem link)
        self.assertNotIn("abrir", r["mensagens"][-1])


    def test_a_ia_que_nao_respondeu_nao_aparece_na_etapa(self):
        """1.31.1: numa etapa, o «Não consegui responder agora. Pode perguntar de outro jeito?» não faz sentido (quem pergunta
        é a ronda): fica só a pergunta da etapa, com o Abrir no app, e nenhuma pergunta do grupo sai."""
        self.casa()
        com_painel("resolvia", "/app/x_resolvia")
        for falha in S.ia.NAO_DEU:
            S.RONDAS_ATIVAS.clear()
            with mock.patch.object(S, "responder_ia", return_value=(falha, ["CorrerIA"], False)):
                st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
            self.assertEqual(st, 200)
            m = r["mensagens"][-1]
            # 1.35.1 (o dono: "do nada só uma pergunta sem contexto"): a linha do app diz que a leitura não deu, e a pergunta vem embaixo
            self.assertRegex(m["texto"], r"^Não consegui ler o ResolvIA agora\.\n\n\*[^*\n]+\?\*$")
            self.assertNotIn("Pode perguntar de outro jeito", m["texto"])
            self.assertEqual(m["app"], "ResolvIA")
            self.assertIn("abrir", m)

    def test_a_leitura_sem_texto_ganha_a_linha_do_app(self):
        """1.35.1 (o dono, com o print de «Falta alguma rotina?» sozinha: "pq ele não diz que não encontrou nenhuma?"): a
        resposta que não deixa texto (só o TOTAL, só a pergunta repetida, nada) ganha a linha do app: nada encontrado, quantos,
        ou que a leitura não deu. Com texto da IA, a linha do app não entra."""
        self.casa()
        for resposta, linha in (("TOTAL: 0", "Nenhuma tarefa encontrada."), ("TOTAL: 3", "3 tarefas no ResolvIA."), ("TOTAL: 1", "1 tarefa no ResolvIA."),
                                ("Alguma dessas tarefas já foi feita?", "Não consegui ler o ResolvIA agora."), ("", "Não consegui ler o ResolvIA agora.")):
            S.RONDAS_ATIVAS.clear()
            with mock.patch.object(S, "responder_ia", return_value=(resposta, ["ResolvIA"], False)):
                st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
            self.assertEqual(st, 200)
            self.assertTrue(r["mensagens"][-1]["texto"].startswith(linha + "\n\n*"), (resposta, r["mensagens"][-1]["texto"]))
        S.RONDAS_ATIVAS.clear()
        with mock.patch.object(S, "responder_ia", return_value=("TOTAL: 2\n2 tarefas abertas:\n- Varrer\n- Lavar", ["ResolvIA"], False)):
            r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})[1]
        self.assertTrue(r["mensagens"][-1]["texto"].startswith("2 tarefas abertas:"), "com o texto da IA, sem a linha do app")
        self.assertNotIn("no ResolvIA.", r["mensagens"][-1]["texto"])
        # o nome do que se procura vem do grupo; um grupo sem nome conhecido diz o app
        self.assertEqual([rondas.vazio("casa", "rotina_nova", n) for n in (0, 2, None)],
                         ["Nenhuma rotina encontrada.", "2 rotinas no CronologIA.", "Não consegui ler o CronologIA agora."])
        rid, e = next((rid, e) for rid, r in rondas.RONDAS.items() for e in r["etapas"] if e.get("pedido") and e["grupo"] not in rondas.VAZIO)
        self.assertEqual([rondas.vazio(rid, e["id"], n) for n in (0, 4)], [f"Nada encontrado no {e['nome_app']}.", f"4 resultados no {e['nome_app']}."])


class TestRespostaPerdida(Base):
    """1.160.2: o celular bloqueou com a IA pensando, e a resposta não chegou: a tela manda de novo, com o mesmo número."""

    def test_a_ronda_nao_pula_etapa(self):
        self.casa()
        with mock.patch.object(S, "responder_ia", return_value=("TOTAL: 5\nVocê tem 5 tarefas.", ["ResolvIA"], False)):
            st, um = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala", "pedido": "n1"})
            self.assertEqual(st, 200, um)
            r = self.j("/api/ronda", {"acao": "proxima", "pedido": "n2"})[1]
            de_novo = self.j("/api/ronda", {"acao": "proxima", "pedido": "n2"})[1]
            outra = self.j("/api/ronda", {"acao": "proxima", "pedido": "n3"})[1]
        n = lambda x: x["ronda"]["ativa"]["n"]
        self.assertEqual((n(de_novo), len(de_novo["mensagens"]), de_novo["conversa"]), (n(r), len(r["mensagens"]), r["conversa"]))
        self.assertGreater(len(outra["mensagens"]), len(r["mensagens"]), "outro número é outra etapa")

    def test_a_mensagem_entra_uma_vez_so(self):
        self.casa()
        with mock.patch.object(S, "responder_ia", return_value=("Anotado.", ["ResolvIA"], False)) as ia:
            r = self.j("/api/conversa", {"texto": "põe leite na lista", "pedido": "n1"})[1]
            de_novo = self.j("/api/conversa", {"texto": "põe leite na lista", "pedido": "n1"})[1]
        self.assertEqual(ia.call_count, 1)
        self.assertEqual([m["texto"] for m in de_novo["mensagens"]], ["põe leite na lista", "Anotado."])
        self.assertEqual((de_novo["mensagens"], de_novo["conversa"]), (r["mensagens"], r["conversa"]))


class TestArquivoNaRonda(Base):
    """1.23.0 (o dono: mandou a foto de um consumível no meio da ronda e respondeu o GerencIA, "zero sentido"): no meio de uma
    ronda o arquivo é da etapa: a ferramenta do app da etapa que o recebe, ou a resposta de que ali não dá. Nunca outro app."""

    FOTO = {"nome": "foto.jpg", "b64": "data:image/jpeg;base64,/9j/LWZvdG8="}

    def leitor(self):
        """Um app que lê fotos e PDFs com a IA dele (como o GerencIA), que não é o da etapa."""
        g = AppFalso("GerencIA")
        self.addCleanup(g.fechar)
        g.rotas["/api/integracao/conversa"] = lambda h, c: (g.feitos.append(c), (200, {"resposta": "Não encontrei gastos nem recebimentos na foto."}))[1]
        g.publicar(S.SHARE_DIR, "gerencia", rota="/api/integracao/conversa")
        arq = os.path.join(S.SHARE_DIR, "gerencia", "correria.json")
        with open(arq, encoding="utf-8") as f:
            d = json.load(f)
        d.update(anexos=["image/jpeg", "application/pdf"], assunto="finanças: contas, faturas e gastos")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(d, f)
        return g

    def comeca(self):
        with mock.patch.object(S, "responder_ia", return_value=("TOTAL: 1\n- Trocar a lâmpada", ["ResolvIA"], False)):
            st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual((st, r["ronda"]["ativa"]["app"]), (200, "ResolvIA"))

    def test_a_etapa_nao_recebe_foto_diz_isso_e_nao_manda_a_outro_app(self):
        self.casa()
        g = self.leitor()
        self.comeca()
        with mock.patch.object(S, "responder_ia") as ia:
            st, r = self.j("/api/conversa", {"texto": "Esse aqui tá cheio também, coloca 6 meses", "anexo": self.FOTO})
        self.assertEqual(st, 200)
        m = r["mensagens"][-1]
        self.assertEqual((m["texto"], m["app"]), ("Nesta etapa da ronda (ResolvIA) não dá para usar uma foto. Escreva o que você quer fazer aqui.", "ResolvIA"))
        self.assertEqual(g.feitos, [], "o app que lê fotos não é o da etapa: não recebe nada")
        ia.assert_not_called()
        with mock.patch.object(S, "responder_ia"):
            st, r = self.j("/api/conversa", {"anexo": {"nome": "f.pdf", "b64": "data:application/pdf;base64,JVBERg=="}})
        self.assertIn("não dá para usar um PDF", r["mensagens"][-1]["texto"])
        self.assertEqual(g.feitos, [])

    def test_a_ferramenta_do_app_da_etapa_recebe_a_foto(self):
        self.casa()
        self.resolvia.fechar()
        self.resolvia = self.ligar("resolvia", "ResolvIA", [ferr("tarefas", COM_COMODO), dict(ferr("anexar_foto", grava=True), anexo=["image/jpeg"])], {"tarefas": "1 tarefa."})
        g = self.leitor()
        self.addCleanup(S.FOTOS.clear)
        self.comeca()
        with mock.patch.object(S, "responder_ia", return_value=("Vou guardar.", ["ResolvIA"], True)) as ia:
            st, r = self.j("/api/conversa", {"texto": "conta de luz paga, guarda a fatura", "anexo": self.FOTO})
        self.assertEqual((st, r["mensagens"][-1]["app"]), (200, "ResolvIA"))
        hist = ia.call_args.args[2]
        self.assertIn("A pessoa mandou uma foto junto com esta mensagem, no meio da ronda. Você não vê o arquivo. Ele é desta etapa, do ResolvIA", hist[-1]["texto"])
        self.assertIn("Sala", hist[-2]["texto"], "antes, o contexto da etapa")
        self.assertEqual(g.feitos, [], "mesmo com a legenda falando de fatura: na ronda, é da etapa")
        self.assertTrue(S.foto_de("tela:" + next(iter(S.RONDAS_ATIVAS))), "a foto fica à mão para a ferramenta")

    def test_o_leitor_que_e_o_app_da_etapa_le(self):
        self.casa()
        g = self.leitor()
        self.comeca()
        rd = next(iter(S.RONDAS_ATIVAS.values()))
        de_verdade = S.rondas.etapa_de
        with mock.patch.object(S.rondas, "etapa_de", side_effect=lambda rid, eid: dict(de_verdade(rid, eid), app="gerencia", nome_app="GerencIA")):
            st, r = self.j("/api/conversa", {"texto": "", "anexo": self.FOTO})
        self.assertEqual(r["mensagens"][-1]["texto"], "Não encontrei gastos nem recebimentos na foto.")
        self.assertEqual(len(g.feitos), 1)
        self.assertTrue(rd)

    def test_fora_da_ronda_a_foto_segue_o_app_de_que_a_conversa_falava(self):
        inv = self.ligar("inventario", "InventarIA", [ferr("resumo"), dict(ferr("cadastrar_por_foto", grava=True), anexo=["image/jpeg"])], {"resumo": {}})
        g = self.leitor()
        self.addCleanup(S.FOTOS.clear)
        with mock.patch.object(S, "responder_ia", return_value=("Cadastrado o Sapólio.", ["InventarIA"], False)) as ia:
            self.j("/api/conversa", {"texto": "cadastra sapólio nos consumíveis"})
            st, r = self.j("/api/conversa", {"texto": "Esse aqui também, coloca 6 meses", "anexo": self.FOTO})
        self.assertEqual(ia.call_count, 2, "a legenda não fala de quem leria: vai para a IA com as ferramentas")
        self.assertEqual(g.feitos, [])
        # 1.24.1: o caso do dono, numa conversa nova: a legenda fala dos consumíveis; nunca vai para quem lê contas
        S._gravar_tela("_", [])
        for legenda in ("Adiciona esse nós consumíveis da lavanderia, 30 dias", "guarda isso aí pra mim"):
            with mock.patch.object(S, "responder_ia", return_value=("Vou cadastrar.", ["InventarIA"], True)) as ia:
                st, r = self.j("/api/conversa/nova", {})
                st, r = self.j("/api/conversa", {"texto": legenda, "anexo": self.FOTO})
            self.assertEqual((ia.call_count, r["mensagens"][-1]["app"], g.feitos), (1, "InventarIA", []), legenda)
        # a foto sem legenda nenhuma, numa conversa nova, continua indo para quem lê
        self.j("/api/conversa/nova", {})
        with mock.patch.object(S, "responder_ia") as ia:
            st, r = self.j("/api/conversa", {"texto": "", "anexo": self.FOTO})
        ia.assert_not_called()
        self.assertEqual(len(g.feitos), 1)
        # 1.25.0 (o dono: "não seria prudente dar a opção de indicar se o tema é em outro app?"): a resposta de quem leu leva os
        # outros apps que recebem esse arquivo, e ele fica à mão; um toque manda para lá, com o app dito à IA
        m = r["mensagens"][-1]
        self.assertEqual((m["app"], m["outros"]), ("GerencIA", [{"app": "inventario", "nome": "InventarIA"}]))
        with mock.patch.object(S, "responder_ia", return_value=("Vou cadastrar.", ["InventarIA"], True)) as ia:
            st, r = self.j("/api/conversa", {"texto": "É para o InventarIA.", "para": "inventario"})
        self.assertEqual((st, len(g.feitos), r["mensagens"][-1]["app"]), (200, 1, "InventarIA"))
        self.assertNotIn("outros", r["mensagens"][-1])
        hist = ia.call_args.args[2]
        self.assertIn("não era para o app que respondeu: é para o InventarIA. Use só as ferramentas do InventarIA que recebem o arquivo", hist[-1]["texto"])
        self.assertTrue(S.foto_de("tela:" + next(k for k in S.FOTOS if k.startswith("tela:"))[5:]), "o arquivo continua à mão para a ferramenta")
        # um app que não recebe o arquivo, ou sem arquivo à mão: diz, sem chamar ninguém
        S.FOTOS.clear()
        with mock.patch.object(S, "responder_ia") as ia:
            st, r = self.j("/api/conversa", {"texto": "É para o InventarIA.", "para": "inventario"})
        self.assertEqual((st, r["erro"]), (400, "O arquivo não está mais à mão. Mande de novo, dizendo de que app é."))
        ia.assert_not_called()
        g.feitos.clear()
        self.j("/api/conversa/nova", {})
        with mock.patch.object(S, "responder_ia") as ia:
            st, r = self.j("/api/conversa", {"texto": "olha a fatura do cartão", "anexo": self.FOTO})
        ia.assert_not_called()
        self.assertEqual(len(g.feitos), 1, "uma fatura continua indo para quem lê faturas")
        self.assertTrue(inv)


class TestRondas(Base):
    def test_sem_apps_nenhuma_ronda(self):
        self.assertEqual(self.j("/api/rondas"), (200, {"ativa": None, "feitos": [], "ultimas": {}, "avisar_dias": 30, "ultimas_de": {}, "prazos": {"casa": 30}, "pulos": {}, "rondas": [], "sem_resposta": [], "atrasados": [], "atrasados_de": [], "aviso": {"pessoas": []}}))
        self.assertIn("não está disponível", self.j("/api/ronda", {"acao": "iniciar", "ronda": "nada", "onde": "Sala"})[1]["erro"])
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual(st, 400)
        self.assertIn("não está disponível", r["erro"])
        self.assertEqual(self.j("/api/ronda", {"acao": "proxima"})[1]["erro"], "Nenhuma ronda em andamento.")

    def test_as_etapas_seguem_o_que_esta_ligado(self):
        self.casa()
        r = self.j("/api/rondas")[1]["rondas"]
        self.assertEqual([(x["id"], x["nome"], x["onde"], x["livre"], x["sem_onde"]) for x in r],
                         [("casa", "Ronda da casa", ["Sala", "Cozinha"], False, False), ("compras", "Ronda de compras", [], False, True), ("mes", "Ronda do mês", [], False, True),
                          ("patrimonio", "Ronda do patrimônio", [], False, True), ("semana", "Ronda da semana", [], False, True), ("dia", "Ronda do dia", [], False, True),
                          ("revisao", "Revisão do mês", [], False, True)],
                         "a da chegada pede o Anotar compra do EconomIA, que esta casa de teste não tem")
        self.assertEqual([(e["id"], e["grupo"], e["app"]) for e in r[0]["etapas"]],
                         [("feita", "Tarefas", "ResolvIA"), ("arrumar", "Tarefas", "ResolvIA"),
                          ("item_novo", "Itens", "InventarIA"), ("item_saiu", "Itens", "InventarIA"), ("item_mudou", "Itens", "InventarIA"), ("sem_foto", "Itens", "InventarIA"),
                          ("cons_acabando", "Consumíveis", "InventarIA"), ("cons_novo", "Consumíveis", "InventarIA"),
                          ("mercado", "Compras", "EconomIA"), ("farmacia", "Compras", "EconomIA"), ("pet", "Compras", "EconomIA")])

    def test_1_57_sem_resposta_do_inventaria(self):
        """1.57.0 (o dono, com a escolha só com «Qual cômodo?»: "cadê a seleção dos cômodos?"): com o InventarIA ligado mas
        sem responder, os cômodos da última leitura boa ou os das rondas de antes, e a tela diz quem não respondeu."""
        self.casa()
        casa = lambda r: next(x for x in r["rondas"] if x["id"] == "casa")  # noqa: E731
        self.assertEqual(casa(self.j("/api/rondas")[1])["onde"], ["Sala", "Cozinha"])
        self.inventario.fechar()
        S.APPS._ferr.clear()
        r = self.j("/api/rondas")[1]
        self.assertEqual((casa(r)["onde"], casa(r)["livre"], r["sem_resposta"]), (["Sala", "Cozinha"], False, ["InventarIA"]))
        self.assertNotIn("Itens", {e["grupo"] for e in casa(r)["etapas"]}, "as perguntas dele ficam de fora")
        rondas._COMODOS = []
        S.anotar_ronda("casa", "Quarto", {"nome": "Ana"}, 3)
        S.anotar_ronda("casa", "Varanda", {"nome": "Ana"}, 3)
        S.anotar_ronda("compras", "", {"nome": "Ana"}, 2)
        self.assertEqual(casa(self.j("/api/rondas")[1])["onde"], ["Varanda", "Quarto"], "sem a leitura boa, os das rondas de antes, o mais recente primeiro")

    def test_ronda_pelo_whatsapp(self):
        """1.41.0 (o dono: "Ronda pelo WhatsApp… Pode seguir"): «ronda» mostra as rondas, o nome começa, cada etapa vem com
        Próxima e Sair; o que não é da ronda segue para a IA (None)."""
        self.casa()
        S.RONDAS_WA.clear()
        self.addCleanup(S.RONDAS_WA.clear)
        ana, de, k = {"id": "person.ana", "nome": "Ana"}, "5547999990001", "wa:" + S.whatsapp.canonico("5547999990001")
        self.assertIsNone(S.ronda_whatsapp(de, ana, "Quanto gastei?"), "não é das rondas")
        self.assertIsNone(S.ronda_whatsapp(de, ana, "próxima"), "sem ronda em andamento, próxima é só uma palavra")
        t, b = S.ronda_whatsapp(de, ana, "Ronda")
        self.assertEqual((t.splitlines()[:3], t.splitlines()[-1], b), (["Qual ronda?", "1. Ronda da casa", "2. Ronda de compras"], "Responda com o número ou o nome.", None))
        t, b = S.ronda_whatsapp(de, ana, "1")
        self.assertEqual(t.splitlines(), ["Ronda da casa: qual cômodo?", "1. Sala", "2. Cozinha", "Responda com o número ou o nome."])
        self.assertIsNone(S.ronda_whatsapp(de, ana, "deixa pra depois"), "não é um cômodo: a mensagem segue para a IA")
        self.assertNotIn(k, S.RONDAS_WA)
        t, b = S.ronda_whatsapp(de, ana, "ronda da casa na cozinha")
        self.assertTrue(t.startswith("*Cozinha · Tarefas: "), t)
        self.assertEqual(b, S.BOTOES_RONDA)
        r = S.RONDAS_ATIVAS[k]
        self.assertEqual((r["id"], r["onde"], r["i"]), ("casa", "Cozinha", 0))
        self.assertIsNone(S.ronda_whatsapp(de, ana, "sim, a de lavar a louça"), "a resposta da etapa vai para a IA")
        n = len(r["etapas"])
        t, b = S.ronda_whatsapp(de, ana, "Próxima")
        self.assertEqual(S.RONDAS_ATIVAS[k]["i"], 1)
        self.assertIn("(2 de ", t.splitlines()[0])
        self.assertIn("(1 de ", S.ronda_whatsapp(de, ana, "voltar")[0].splitlines()[0])
        self.assertEqual(S.RONDAS_ATIVAS[k]["i"], 0)
        for _ in range(60):
            if k not in S.RONDAS_ATIVAS:
                break
            t, b = S.ronda_whatsapp(de, ana, "proxima.")
        self.assertEqual((t, b), ("Ronda da casa · Cozinha concluída.", None))
        self.assertEqual(S.ultimas_rondas().get("Cozinha"), 0, "a ronda feita pelo WhatsApp conta como as da tela")
        # sem cômodo: começa direto; sair; pelo número e pelo nome sem o artigo
        t, b = S.ronda_whatsapp(de, ana, "fazer a ronda de compras")
        self.assertTrue(t.startswith("*Ronda de compras · "), t)
        self.assertEqual(S.ronda_whatsapp(de, ana, "Sair da ronda"), ("Saí da Ronda de compras.", None))
        S.ronda_whatsapp(de, ana, "rondas")
        self.assertTrue(S.ronda_whatsapp(de, ana, "compras")[0].startswith("*Ronda de compras"))
        S.RONDAS_ATIVAS[k]["em"] = 0
        self.assertIsNone(S.ronda_whatsapp(de, ana, "próxima"), "parada há mais de duas horas, a ronda acabou")
        self.assertIn("Não achei essa ronda. As que há:", S.ronda_whatsapp(de, ana, "ronda da lua")[0])
        self.assertIsNone(S.ronda_whatsapp(de, ana, "99"), "um número fora da lista não é uma escolha")
        t, _ = S.ronda_whatsapp(de, ana, "ronda da casa 1")
        self.assertTrue(t.startswith("*Sala · "), t)
        S.RONDAS_ATIVAS.clear()
        self.assertIn("qual cômodo?", S.ronda_whatsapp(de, ana, "ronda da casa")[0])
        self.assertTrue(S.ronda_whatsapp(de, ana, "sala")[0].startswith("*Sala · "))
        self.assertIn("mandando «ronda»", S.texto_rondas(ana))

    def test_ronda_pelo_whatsapp_sem_apps(self):
        self.assertIn("Nenhuma ronda disponível", S.ronda_whatsapp("5547999990001", {"id": "person.ana", "nome": "Ana"}, "ronda")[0])

    def test_cada_etapa_e_uma_pergunta_so(self):
        """O dono: "Deve sempre ser uma pergunta só… para que de fato seja um GUIA"."""
        for r in rondas.RONDAS.values():
            for e in r["etapas"]:
                p = e["pergunta"]
                self.assertEqual(p.count("?"), 1, p)
                self.assertTrue(p.endswith("?"), p)
                self.assertNotRegex(p, r" ou |,|…", p)
            self.assertEqual(len({e["id"] for e in r["etapas"]}), len(r["etapas"]))
            grupos = [e["grupo"] for e in r["etapas"]]
            for g in set(grupos):
                primeira = next(e for e in r["etapas"] if e["grupo"] == g)
                if r["onde"]:
                    self.assertTrue(primeira["pedido"], "na Ronda da casa, a primeira de cada grupo lê o app")
            self.assertTrue(r["etapas"][0]["pedido"], "toda ronda começa lendo")

    def test_o_texto_da_etapa_vem_arrumado(self):
        """O dono: "Não seria legal trazer mais organizado o texto?" A lista numa linha só vira uma linha por item, a
        pergunta que a IA repetiu (entre «») sai, e a pergunta da etapa vem no fim, à parte, em negrito."""
        a = rondas.arrumar("Temos 2 tarefas pendentes: - Tapar buracos da parede - Passar tíner no armário. Nenhuma delas tem prazo definido. "
                           "«Alguma dessas tarefas já foi feita?»", "casa", "feita", "Quarto")
        self.assertEqual(a, "Temos 2 tarefas pendentes:\n\n- Tapar buracos da parede\n- Passar tíner no armário\n\nNenhuma delas tem prazo definido.\n\n"
                            "*Alguma dessas tarefas já foi feita?*")
        self.assertEqual(rondas.arrumar("Há 3 itens. Os últimos: Mesa e Abajur. Chegou algum item novo?", "casa", "item_novo", "Sala"),
                         "Há 3 itens. Os últimos: Mesa e Abajur.\n\n*Chegou algum item novo?*")
        self.assertEqual(rondas.arrumar("Há 2.\r\n- Um\n- Dois\n\n\n\nFim.", "casa", "arrumar", "Sala"), "Há 2.\n\n- Um\n- Dois\n\nFim.\n\n*Tem algo novo para arrumar?*")
        self.assertEqual(rondas.arrumar(None, "casa", "pet", "Sala"), "*Precisa de algo do pet shop?*")
        # 1.21.2: a tela já tem o Próxima: o "pode seguir" da IA sai
        self.assertEqual(rondas.arrumar("Não há tarefas pendentes neste local. Pode seguir para a próxima etapa.", "casa", "arrumar", "Sala"),
                         "Não há tarefas pendentes neste local.\n\n*Tem algo novo para arrumar?*")
        self.assertNotIn("pode seguir", rondas.pedido("casa", "feita", "Sala", [], 1, 10))
        p = rondas.pedido("casa", "feita", "Sala", [], 1, 10)
        self.assertIn("NÃO faça pergunta nenhuma", p)
        self.assertIn("não repita o nome do cômodo", p)
        self.assertIsNone(rondas.pedido("casa", "arrumar", "Sala", [], 2, 10), "a segunda só pergunta")
        self.assertIn("um por linha", p)

    def test_sem_os_consumiveis_no_inventaria_sem_a_etapa(self):
        self.casa(consumiveis=False)
        self.assertEqual([e["id"] for e in self.j("/api/rondas")[1]["rondas"][0]["etapas"]], ["feita", "arrumar", "item_novo", "item_saiu", "item_mudou", "sem_foto", "mercado", "farmacia", "pet"])

    def test_so_um_app_ligado(self):
        self.ligar("economia", "EconomIA", [ferr("lista")], {"lista": "Na lista: Café."})
        r = self.j("/api/rondas")[1]["rondas"][0]
        self.assertEqual(([e["id"] for e in r["etapas"]], r["onde"], r["livre"]), (["mercado", "farmacia", "pet"], [], True), "sem o InventarIA, a pessoa escreve o cômodo")
        st, c = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "  Varanda  "})
        self.assertEqual((st, c["ronda"]["ativa"]["onde"], c["ronda"]["ativa"]["total"]), (200, "Varanda", 3))

    def test_a_ronda_inteira(self):
        self.casa()
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Banheiro"})
        self.assertEqual((st, r["erro"]), (400, "Escolha o cômodo."), "só um cômodo da lista do InventarIA")
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual(st, 200)
        self.assertEqual(r["ronda"]["ativa"], {"id": "casa", "nome": "Ronda da casa", "onde": "Sala", "n": 1, "total": 11, "etapa": "Concluir", "grupo": "Tarefas", "app": "ResolvIA"})
        eu, ia_ = r["mensagens"][-2:]
        self.assertEqual((eu["papel"], eu["texto"], eu["ronda"]), ("eu", "Sala · Tarefas: Concluir (1 de 11)", True), "a pessoa vê só o rótulo, não o pedido")
        self.assertIn("Trocar a lâmpada", ia_["texto"])
        self.assertTrue(ia_["texto"].endswith("\n\n*Alguma dessas tarefas já foi feita?*"), ia_["texto"])
        self.assertEqual(self.resolvia.feitos[-1]["argumentos"], {"comodo": "Sala"}, "o ResolvIA com os cômodos: filtra")
        self.assertEqual(self.j("/api/conversa")[1]["ronda"]["ativa"]["n"], 1, "a conversa leva a ronda em andamento")
        # uma resposta da pessoa segue pela conversa de sempre, e a ronda continua
        visto = []
        real = S.AGENTE.responder
        with mock.patch.object(S.AGENTE, "responder", lambda h, *a, **k: (visto.append(h), real(h, *a, **k))[1]):
            st, r = self.j("/api/conversa", {"texto": "nada"})
        self.assertEqual(r["ronda"]["ativa"]["etapa"], "Concluir")
        self.assertIn("etapa Concluir", visto[0][-2]["texto"], "a IA sabe de que etapa é a resposta")
        self.assertIn("ResolvIA", visto[0][-2]["texto"])
        self.assertEqual((visto[0][-1]["texto"], r["mensagens"][-2]["texto"]), ("nada", "nada"), "na conversa, só o que a pessoa escreveu")
        n = len(self.resolvia.feitos)
        r = self.j("/api/ronda", {"acao": "proxima"})[1]  # a segunda do grupo: só a pergunta, sem ler de novo
        self.assertEqual((r["ronda"]["ativa"]["etapa"], r["mensagens"][-2]["texto"]), ("Nova", "Sala · Tarefas: Nova (2 de 11)"))
        self.assertEqual((r["mensagens"][-1]["texto"], r["mensagens"][-1]["app"]), ("*Tem algo novo para arrumar?*", "ResolvIA"))
        self.assertEqual(len(self.resolvia.feitos), n, "sem chamar o app")
        r = self.j("/api/ronda", {"acao": "voltar"})[1]
        self.assertEqual(r["ronda"]["ativa"]["n"], 1)
        self.assertEqual(self.j("/api/ronda", {"acao": "voltar"})[1]["ronda"]["ativa"]["n"], 1, "na primeira, fica")
        fins = {"Nova": "Tem algo novo para arrumar?", "Novo": "Chegou algum item novo?", "Descartado": "Algum item foi descartado?",
                "Transferido": "Algum item foi transferido de cômodo?", "Sem foto": "Quer mandar a foto de algum desses itens?", "Acabando": "Algum desses consumíveis precisa repor?", "Consumível novo": "Quer adicionar algum consumível?",
                "Mercado": "Precisa de algo do mercado?", "Farmácia": "Precisa de algo da farmácia?", "Pet shop": "Precisa de algo do pet shop?"}
        for etapa, fim in fins.items():
            r = self.j("/api/ronda", {"acao": "proxima"})[1]
            self.assertEqual(r["ronda"]["ativa"]["etapa"], "Novo" if etapa == "Consumível novo" else etapa)
            self.assertTrue(r["mensagens"][-1]["texto"].endswith(f"*{fim}*"), r["mensagens"][-1]["texto"])
            if etapa == "Novo":
                self.assertEqual(self.inventario.feitos[-1]["argumentos"], {"comodo": "Sala"})
            if etapa == "Acabando":
                self.assertEqual(self.inventario.feitos[-1]["argumentos"], {}, "os consumíveis não têm cômodo (1.39.0: pelo acaba_em_dias, que a IA simulada não lê)")
            if etapa == "Mercado":
                self.assertIn("Café", r["mensagens"][-1]["texto"])
        r = self.j("/api/ronda", {"acao": "proxima"})[1]  # a última: concluída, e a escolha do próximo cômodo
        self.assertIsNone(r["ronda"]["ativa"])
        self.assertEqual((r["ronda"]["feitos"], r["ronda"]["rondas"][0]["onde"]), (["Sala"], ["Sala", "Cozinha"]))
        self.assertEqual([m["texto"] for m in r["mensagens"][-2:]], ["Sala · concluída", "Ronda concluída. Quando quiser, escolha o próximo cômodo."])
        r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Cozinha"})[1]
        self.assertEqual((r["ronda"]["ativa"]["onde"], r["ronda"]["feitos"]), ("Cozinha", ["Sala"]))
        r = self.j("/api/ronda", {"acao": "sair"})[1]
        self.assertIsNone(r["ronda"]["ativa"])
        self.assertEqual(self.j("/api/ronda", {"acao": "dançar"})[1]["erro"], "Nenhuma ronda em andamento.")

    def test_acao_desconhecida_e_o_pendente_da_etapa_anterior(self):
        self.casa()
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual(self.j("/api/ronda", {"acao": "dançar"}), (400, {"erro": "acao vale iniciar, proxima, voltar ou sair."}))
        S.guardar_pendente("tela:u-ana", {"chamadas": [], "em": S.agora_iso()})
        self.j("/api/ronda", {"acao": "proxima"})
        self.assertFalse(S.ler_conversas().get("pendentes", {}).get("tela:u-ana"), "mudou de etapa: o sim da anterior não vale mais")

    def test_outra_conversa_encerra_a_ronda(self):
        self.casa()
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.j("/api/conversa/nova", {})
        self.assertIsNone(self.j("/api/conversa")[1]["ronda"]["ativa"])

    def test_resolvia_sem_os_comodos_nao_filtra(self):
        self.casa(comodo_no_resolvia=False)
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual(self.resolvia.feitos[-1]["argumentos"], {})
        p = rondas.pedido("casa", "feita", "Sala", S.FERR.todas(), 1, 4)
        self.assertIn("não filtra por cômodo", p)
        self.assertNotIn("o campo comodo", p)

    def test_sem_a_ia_avisa(self):
        self.casa()
        with mock.patch.object(S, "responder_ia", lambda *a, **k: None):
            r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})[1]
        self.assertEqual(r["mensagens"][-1]["texto"], "*Alguma dessas tarefas já foi feita?*", "sem a IA, a pergunta sai do mesmo jeito")

    def test_resumo_do_inventaria_com_defeito(self):
        self.ligar("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)], {"resumo": "não é JSON", "buscar_itens": "nada"})
        r = self.j("/api/rondas")[1]["rondas"][0]
        self.assertEqual(([e["id"] for e in r["etapas"]], r["livre"]), (["item_novo", "item_saiu", "item_mudou", "sem_foto"], True))
        class F:  # o resumo que não é um objeto, ou a ferramenta que erra
            def __init__(self, r): self.r = r
            def usar(self, f, a, p, c): return self.r
        T = [{"id": "inventario_resumo"}]
        self.assertEqual(rondas._resumo_inventario(F(("[1, 2]", None)), T, None), {})
        self.assertEqual(rondas._resumo_inventario(F((None, "fora do ar")), T, None), {})
        self.assertEqual(rondas._resumo_inventario(F((None, None)), T, None), {})

class TestMaisRondas(Base):
    """1.20.0: as rotinas (CronologIA) e os consumíveis por cômodo na Ronda da casa; as rondas sem cômodo (compras,
    chegada das compras e do mês)."""

    def test_rotinas_do_cronologia_depois_das_tarefas(self):
        self.casa()
        cron = self.ligar("cronologia", "CronologIA", [ferr("cadastros"), ferr("agenda")], {"cadastros": "Rotinas: Regar as plantas da sala (toda semana).", "agenda": "Dentista dia 3."})
        e = self.j("/api/rondas")[1]["rondas"][0]["etapas"]
        self.assertEqual([(x["id"], x["grupo"]) for x in e][:6], [("feita", "Tarefas"), ("arrumar", "Tarefas"), ("rotina_nova", "Rotinas"), ("rotina_muda", "Rotinas"),
                                                                  ("rotina_sai", "Rotinas"), ("manut", "Manutenção")])
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.j("/api/ronda", {"acao": "proxima"})
        r = self.j("/api/ronda", {"acao": "proxima"})[1]
        self.assertEqual(r["ronda"]["ativa"]["app"], "CronologIA")
        self.assertIn("Regar as plantas", r["mensagens"][-1]["texto"])
        self.assertTrue(r["mensagens"][-1]["texto"].endswith("*Falta alguma rotina?*"), "a primeira pergunta vale mesmo sem rotina nenhuma")
        self.assertEqual(cron.feitos[-1]["nome"], "cadastros")
        fins = [self.j("/api/ronda", {"acao": "proxima"})[1]["mensagens"][-1]["texto"] for _ in range(2)]
        self.assertEqual(fins, ["*Alguma rotina precisa mudar?*", "*Alguma rotina pode sair?*"], "a IA não disse quantas achou: as perguntas ficam")

    def test_perguntas_inteligentes(self):
        """O dono: "se não tem rotina da casa, pq perguntar se alguma precisa sair? Não tem nenhuma". Sem nada no app, as
        perguntas que só valem com alguma coisa saem da ronda; com alguma coisa, ficam."""
        self.resolvia = self.ligar("resolvia", "ResolvIA", [ferr("tarefas", COM_COMODO)], {"tarefas": "Nenhuma tarefa."})
        self.ligar("cronologia", "CronologIA", [ferr("cadastros")], {"cadastros": "Nenhuma rotina de lá."})
        self.ligar("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO)],
                   {"resumo": {"comodos": [{"nome": "Sala"}], "opcoes": {"consumiveis": True}}, "buscar_itens": "0 itens."})
        r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})[1]
        # sem tarefas: nada de "alguma já foi feita?"; a pergunta que vale sempre vem direto ali, na mesma mensagem
        # (o dono: "direto ali e não em outra pergunta, se não quebra o ritmo das perguntas")
        self.assertEqual((r["ronda"]["ativa"]["etapa"], r["ronda"]["ativa"]["n"], r["ronda"]["ativa"]["total"]), ("Nova", 1, 11))
        self.assertEqual(r["mensagens"][-1]["texto"], "Pelo que vi:\nNenhuma tarefa.\n\n*Tem algo novo para arrumar?*")
        self.assertEqual(r["mensagens"][-2]["texto"], "Sala · Tarefas: Nova (1 de 11)")
        self.assertNotIn("TOTAL", r["mensagens"][-1]["texto"])
        vistos = []
        while True:
            r = self.j("/api/ronda", {"acao": "proxima"})[1]
            if not r["ronda"]["ativa"]:
                break
            vistos.append((r["ronda"]["ativa"]["grupo"], r["ronda"]["ativa"]["etapa"], r["ronda"]["ativa"]["total"], r["mensagens"][-1]["texto"].split("\n")[-1]))
        self.assertEqual(vistos, [("Rotinas", "Nova", 9, "*Falta alguma rotina?*"),            # sem rotinas: sem o Mudar e o Tirar
                                  ("Manutenção", "Conferir", 9, "Nenhuma rotina de lá."),     # 1.37.0: a etapa que lê e só vale com alguma coisa só conta
                                  ("Itens", "Novo", 7, "*Chegou algum item novo?*"),          # sem itens: sem o Descartado e o Transferido
                                  ("Itens", "Sem foto", 7, "0 itens."),
                                  ("Consumíveis", "Novo", 6, "*Quer adicionar algum consumível?*")])  # nenhum acabando: direto o adicionar
        self.assertIn("0 itens.", r["mensagens"][-3]["texto"])
        self.assertEqual(r["mensagens"][-4]["texto"], "Sala · Consumíveis: Novo (6 de 6)", "o rótulo com a conta do que ficou")
        self.assertEqual(S.historico_rondas()[-1]["perguntas"], 6)
        e0 = ["feita", "arrumar", "cons_acabando", "cons_novo", "mercado"]
        self.assertEqual((rondas.junta_com("casa", e0, 0, 0), rondas.junta_com("casa", e0, 2, 0)), (1, 3))
        self.assertEqual((rondas.junta_com("casa", e0, 0, 2), rondas.junta_com("casa", e0, 0, None), rondas.junta_com("casa", e0, 1, 0)), (None, None, None))
        self.assertIsNone(rondas.junta_com("casa", ["cons_acabando", "mercado"], 0, 0), "sem a seguinte no grupo, só conta")
        self.assertIsNone(rondas.junta_com("casa", ["cons_acabando"], 0, 0))
        self.assertEqual(rondas.total("TOTAL: 3\nHá 3."), (3, "Há 3."))
        self.assertEqual(rondas.total("Há 3.\n**TOTAL: 0**"), (0, "Há 3."))
        self.assertEqual(rondas.total("Há 3."), (None, "Há 3."))
        self.assertEqual(rondas.arrumar("", "casa", "cons_acabando", "Sala", perguntar=False), "Nada por aqui.")
        e = ["feita", "arrumar", "item_novo", "item_saiu", "item_mudou", "mercado"]
        self.assertEqual(rondas.sem_o_que_perguntar("casa", e, 2, 2), e, "com itens, tudo fica")
        self.assertEqual(rondas.sem_o_que_perguntar("casa", e, 2, None), e, "sem saber, tudo fica")
        self.assertEqual(rondas.sem_o_que_perguntar("casa", e, 0, 0), e, "o algo novo para arrumar vale sempre")

    def test_rotinas_pelo_comodo(self):
        """1.21.2 (o dono mandou o print do CronologIA com as rotinas por cômodo e a ronda dizia que não havia): o
        CronologIA 1.108.0 diz os cômodos de cada rotina e filtra por cômodo; a ronda pede assim."""
        self.casa()
        cron = self.ligar("cronologia", "CronologIA", [ferr("cadastros", COM_COMODO)], {"cadastros": "1 rotina: Regar as plantas (toda semana)."})
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.j("/api/ronda", {"acao": "proxima"})
        r = self.j("/api/ronda", {"acao": "proxima"})[1]
        self.assertEqual(r["ronda"]["ativa"]["grupo"], "Rotinas")
        self.assertEqual(cron.feitos[-1]["argumentos"], {"comodo": "Sala"}, "pede só as do cômodo")
        self.assertIn("Regar as plantas", r["mensagens"][-1]["texto"])
        p = rondas.pedido("casa", "rotina_nova", "Sala", S.FERR.todas(), 3, 13)
        self.assertIn("o campo comodo", p)
        self.assertIn("em comodos", p)
        velho = rondas.pedido("casa", "rotina_nova", "Sala", [{"id": "cronologia_cadastros", "entrada": {"properties": {}}}], 3, 13)
        self.assertIn("não filtra por cômodo", velho, "um CronologIA de antes: a IA procura nos comodos e no nome")

    def test_consumiveis_por_comodo(self):
        self.resolvia = self.ligar("resolvia", "ResolvIA", [ferr("tarefas", COM_COMODO)], {"tarefas": "nada"})
        USADO = {"type": "object", "properties": {"comodo": {"type": "string"}, "usado_em": {"type": "string"}}}
        self.ligar("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", USADO)],
                   {"resumo": {"comodos": [{"nome": "Cozinha"}], "opcoes": {"consumiveis": True, "consumiveis_por_comodo": True}}, "buscar_itens": "1 consumível: Detergente."})
        # 1.63.7: o garantia vale sem o garantia: false no resumo (um InventarIA de antes da 1.124.0)
        self.assertEqual(self.j("/api/rondas")[1]["rondas"][0]["opcoes"], ["consumiveis", "consumiveis_por_comodo", "garantia"])
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Cozinha"})
        self.assertEqual(S.RONDAS_ATIVAS["u-ana"]["opcoes"], ["consumiveis", "consumiveis_por_comodo", "garantia"])
        p = rondas.pedido("casa", "cons_acabando", "Cozinha", S.FERR.todas(), 6, 7, S.RONDAS_ATIVAS["u-ana"]["opcoes"])
        self.assertIn("usado_em «Cozinha»", p)
        self.assertNotIn("não têm cômodo", p)
        self.assertIn("não têm cômodo", rondas.pedido("casa", "cons_acabando", "Cozinha", S.FERR.todas(), 6, 7, ["consumiveis"]))

    def test_ronda_de_compras_sem_comodo(self):
        self.casa()
        self.economia.fechar()
        eco = self.ligar("economia", "EconomIA", [ferr("lista"), ferr("reposicao"), ferr("ofertas"), ferr("roteiro"), ferr("comprei", grava=True)],
                         {"lista": "Na lista: Café, Ração.", "reposicao": "Na hora: Sabão.", "ofertas": "Café 20% no Mercado Exemplo.", "roteiro": "Mercado Exemplo: 2 itens, R$ 30,00."})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertEqual(list(L), ["casa", "compras", "chegada", "mes", "patrimonio", "semana", "dia", "revisao"], "a do lazer só com o OdisseIA ligado")
        self.assertEqual(([e["id"] for e in L["compras"]["etapas"]], L["compras"]["sem_onde"], L["compras"]["onde"]), (["lista", "repor", "acabando", "ofertas", "roteiro"], True, []))
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "compras", "onde": "tanto faz"})
        self.assertEqual((st, r["ronda"]["ativa"]["onde"], r["ronda"]["ativa"]["total"], r["ronda"]["ativa"]["grupo"]), (200, "", 5, "Lista"))
        self.assertEqual(r["mensagens"][-2]["texto"], "Ronda de compras · Lista: O que falta (1 de 5)")
        self.assertTrue(r["mensagens"][-1]["texto"].endswith("*Falta algo na lista de compras?*"))
        self.assertIn("Café", r["mensagens"][-1]["texto"])
        fins = []
        for _ in range(4):
            r = self.j("/api/ronda", {"acao": "proxima"})[1]
            fins.append(r["mensagens"][-1]["texto"].split("*")[-2])
        self.assertEqual(fins, ["Quer pôr na lista o que está na hora de repor?", "Quer pôr na lista algum consumível que está acabando?",
                                "Quer aproveitar alguma dessas ofertas?", "Vai comprar nessa loja?"])
        self.assertEqual([c["nome"] for c in eco.feitos], ["lista", "reposicao", "ofertas", "roteiro"])
        r = self.j("/api/ronda", {"acao": "proxima"})[1]
        self.assertEqual([m["texto"] for m in r["mensagens"][-2:]], ["Ronda de compras · concluída", "Ronda de compras concluída."])
        self.assertNotIn("proximo", r["ronda"], "sem cômodo, não há próximo a escolher")
        self.assertEqual([(x["ronda"], x["onde"]) for x in S.historico_rondas()], [("compras", "")])
        self.assertEqual(S.ultimas_rondas(), {}, "não conta como ronda de um cômodo")
        h = self.j("/api/estado")[1]["rondas"]["historico"]
        self.assertEqual([(x["ronda"], x["onde"]) for x in h], [("Ronda de compras", "")])

    def test_1_119_os_amados_na_ronda_de_compras(self):
        """1.119.0 (o dono: "Amados e odiados… eu poder odiar uma marca um produto para nunca sugerir"): com o InventarIA que tem
        os amados (1.178.0) e os consumíveis ligados, a Ronda de compras pergunta dos amados depois do Acabando; sem a ferramenta
        ou sem os consumíveis, a etapa não entra."""
        self.casa()
        self.inventario.fechar()
        inv = self.ligar("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO), ferr("amados_e_odiados")],
                         {"resumo": {"comodos": [{"nome": "Sala"}], "opcoes": {"consumiveis": True}}, "buscar_itens": "Sabonete Aurora acaba dia 20.",
                          "amados_e_odiados": "TOTAL: 1. Amado: Sabonete Aurora (não resseca). Odiada: a marca Rex."})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        ids = [e["id"] for e in L["compras"]["etapas"]]
        self.assertEqual(ids[ids.index("acabando"):ids.index("acabando") + 2], ["acabando", "amados"], "logo depois do Acabando")
        e = next(e for e in L["compras"]["etapas"] if e["id"] == "amados")
        self.assertEqual((e["titulo"], e["app"]), ("Amados", "InventarIA"))
        self.assertIn("inventario_amados_e_odiados", rondas.pedido("compras", "amados", "", S.FERR.todas(), 4, 6, ["consumiveis"]))
        self.assertIn("odiados, que não entram na lista", rondas.pedido("compras", "amados", "", S.FERR.todas(), 4, 6, ["consumiveis"]))
        # sem os consumíveis, não entra
        inv.fechar()
        self.ligar("inventario", "InventarIA", [ferr("resumo"), ferr("buscar_itens", COM_COMODO), ferr("amados_e_odiados")],
                   {"resumo": {"comodos": [{"nome": "Sala"}], "opcoes": {"consumiveis": False}}, "buscar_itens": "Nada.", "amados_e_odiados": "TOTAL: 0."})
        L = {x["id"]: x for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertNotIn("amados", [e["id"] for e in L["compras"]["etapas"]], "sem os consumíveis, sem os amados")

    def test_chegada_e_mes(self):
        self.casa()
        self.economia.fechar()
        self.ligar("economia", "EconomIA", [ferr("lista"), ferr("reposicao"), ferr("comprei", grava=True)], {"lista": "Na lista: Café.", "reposicao": "Sabão a cada 30 dias."})
        self.ligar("gerencia", "GerencIA", [ferr("resumo"), ferr("contas_a_pagar"), ferr("lancar", grava=True)], {"resumo": "Entrou 100, saiu 80.", "contas_a_pagar": "Luz dia 10."})
        L = {x["id"]: [e["id"] for e in x["etapas"]] for x in self.j("/api/rondas")[1]["rondas"]}
        self.assertEqual(L["chegada"], ["comprei", "fora", "consumivel", "item", "gasto"][:2] + ["gasto"], "sem o cadastrar do InventarIA, sem as etapas de guardar")
        self.assertEqual(L["mes"], ["gastos", "contas", "tarefas", "itens", "garantias", "repor", "memoria_ia"])  # 1.125.1: as garantias
        r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "chegada"})[1]
        self.assertTrue(r["mensagens"][-1]["texto"].endswith("*O que da lista você comprou?*"))
        self.assertIn("dura_dias", rondas.pedido("chegada", "comprei", "", S.FERR.todas(), 1, 3))
        self.assertIn("dura_dias", rondas.contexto("chegada", "comprei", ""))
        # 1.25.1 (o dono, na etapa dos consumíveis: "são bens (valor em R$) ou consumíveis?" e a foto dos cremes lida como móveis):
        # ali tudo é consumível, e a foto é lida como de consumíveis
        c = rondas.contexto("casa", "cons_novo", "Banheiro")
        self.assertIn("nunca pergunte se é bem ou consumível e nunca peça valor", c)
        self.assertIn("no cômodo «Consumíveis», com usado_em «Banheiro», com duracao_dias", c)
        e = rondas.etapa_de("casa", "cons_novo")
        self.assertIn("ao ler, mande consumiveis: true", rondas.contexto_anexo(e, "image/jpeg"))
        # 1.26.0: cada grupo da Ronda da casa tem o seu contexto fixo; a etapa de pôr consumível na lista de compras não é de cadastrar
        self.assertIn("tudo é tarefa do ResolvIA do cômodo «Sala»: ao criar uma, ligue-a ao cômodo «Sala»", rondas.contexto("casa", "arrumar", "Sala"))
        self.assertIn("tudo é rotina da casa ou manutenção do CronologIA do cômodo «Sala»", rondas.contexto("casa", "rotina_nova", "Sala"))
        self.assertIn("tudo é item da casa do cômodo «Sala» (não é consumível nem bem): cadastre no cômodo «Sala»; sem valor dito, cadastre sem valor", rondas.contexto("casa", "item_novo", "Sala"))
        self.assertIn("para pôr um produto basta o nome; não pergunte preço, marca nem loja", rondas.contexto("casa", "mercado", "Sala"))
        self.assertNotIn("nunca peça valor", rondas.contexto("compras", "acabando", ""))
        self.assertIn("nunca peça valor", rondas.contexto("chegada", "consumivel", ""))
        outro = next(x for x in rondas.RONDAS["casa"]["etapas"] if not rondas.de_consumiveis(x))
        self.assertNotIn("consumiveis: true", rondas.contexto_anexo(outro, "image/jpeg"))
        self.assertNotIn("nunca peça valor", rondas.contexto("casa", outro["id"], "Banheiro"))
        r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "mes"})[1]
        self.assertEqual((r["ronda"]["ativa"]["nome"], r["mensagens"][-2]["texto"]), ("Ronda do mês", "Ronda do mês · Finanças: Gastos do mês (1 de 7)"))  # 1.125.1: + as garantias
        self.assertIn("Entrou 100", r["mensagens"][-1]["texto"])


class TestHistoricoEAviso(Base):
    """1.19.0: a ronda concluída vai para o histórico; um cômodo sem ronda há mais de N dias (15, 30, 45 ou outro) é avisado."""

    def anotar(self, onde, dias):
        from datetime import datetime, timedelta
        with mock.patch.object(S, "agora_iso", lambda: (datetime.now() - timedelta(days=dias)).isoformat(timespec="seconds")):
            S.anotar_ronda("casa", onde, {"nome": "Ana"}, 10)

    def test_a_ronda_concluida_fica_no_historico(self):
        self.ligar("economia", "EconomIA", [ferr("lista")], {"lista": "Na lista: Café."})
        self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Varanda"})
        for _ in range(3):
            r = self.j("/api/ronda", {"acao": "proxima"})[1]
        self.assertEqual((r["ronda"]["feitos"], r["ronda"]["ultimas"]), (["Varanda"], {"Varanda": 0}))
        h = S.historico_rondas()
        self.assertEqual([(x["ronda"], x["onde"], x["pessoa"], x["perguntas"]) for x in h], [("casa", "Varanda", "Ana", 3)])
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(oct(os.stat(S.RONDAS_ARQ).st_mode & 0o777), "0o600")
        e = self.j("/api/estado")[1]["rondas"]
        self.assertEqual((e["avisar_dias"], [(x["onde"], x["pessoa"]) for x in e["historico"]]), (30, [("Varanda", "Ana")]))

    def test_so_as_ultimas_500_e_o_arquivo_com_defeito(self):
        with mock.patch.object(S, "MAX_RONDAS", 3):
            for i in range(5):
                S.anotar_ronda("casa", f"Cômodo {i}", None, 1)
        self.assertEqual([x["onde"] for x in S.historico_rondas()], ["Cômodo 2", "Cômodo 3", "Cômodo 4"])
        S.gravar_arquivo(S.RONDAS_ARQ, json.dumps({"historico": [{"onde": "Sala", "em": "ontem", "ronda": "casa"}, "x", {"onde": "Sala"}]}))
        self.assertEqual(S.ultimas_rondas(), {}, "uma data que não é data não conta")
        S.gravar_arquivo(S.RONDAS_ARQ, json.dumps({"historico": "x"}))
        self.assertEqual(S.historico_rondas(), [])

    def test_atrasados(self):
        self.casa()
        self.assertEqual(S.conferir_rondas(), [], "sem nenhuma ronda ainda, nada a avisar")
        self.anotar("Sala", 40)
        self.anotar("Sala", 31)
        self.anotar("Cozinha", 5)
        self.assertEqual(S.ultimas_rondas(), {"Sala": 31, "Cozinha": 5}, "a mais nova de cada cômodo")
        self.assertEqual(S.conferir_rondas(), [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Sala", "dias": 31, "prazo": 30}])
        r = self.j("/api/rondas")[1]
        self.assertEqual((r["atrasados"], r["avisar_dias"], r["ultimas"]), (["Sala"], 30, {"Sala": 31, "Cozinha": 5}))
        self.assertEqual(self.j("/api/estado")[1]["rondas"]["atrasados"], ["Sala"])
        # 1.158.0: o Em dia do Relatório conta só o que tem prazo (os cômodos da Ronda da casa), e não todas as rondas
        self.assertGreater(len(self.j("/api/relatorio")[1]["opcoes"]), 3)
        conta = lambda q="": [self.j("/api/relatorio" + q)[1]["resumo"][k] for k in ("em_dia", "com_prazo", "atrasadas")]
        self.assertEqual(conta(), [1, 2, 1], "a Cozinha em dia, a Sala atrasada")
        self.assertEqual(self.j("/api/config", {"ronda_prazo": {"ronda": "compras", "dias": 7}})[0], 200)
        self.assertEqual(conta(), [1, 3, 2], "a de compras, com prazo e nunca feita, conta como atrasada")
        self.assertEqual((conta("?ronda=casa"), conta("?ronda=compras")), ([1, 2, 1], [0, 1, 1]))
        self.assertEqual(self.j("/api/config", {"ronda_prazo": {"ronda": "compras", "dias": 0}})[0], 200)
        self.assertEqual(self.j("/api/config", {"ronda_dias": 45})[0], 200)
        self.assertEqual(S.conferir_rondas(), [])
        self.j("/api/config", {"ronda_dias": 4})  # outro: qualquer número de 1 a 365
        self.assertEqual([a["onde"] for a in S.conferir_rondas()], ["Sala", "Cozinha"])
        self.j("/api/config", {"ronda_dias": 0})
        self.assertEqual(S.conferir_rondas(), [], "nunca: sem aviso")
        for ruim in (366, -1, "30", True, 1.5):
            st, r = self.j("/api/config", {"ronda_dias": ruim})
            self.assertEqual((st, r["erro"]), (400, "Escolha de 1 a 365 dias, ou nunca."), ruim)
        self.assertEqual(S.ler_config()["ronda_dias"], 0)

    def test_1_138_pular_a_que_vence_hoje(self):
        """1.138.0 (o dono: "ter a opção de pular uma ronda quando ela vence no dia de hoje"): só o que vence hoje; o prazo
        volta a contar do pulo; o histórico fica como estava."""
        from datetime import datetime, timedelta
        self.addCleanup(lambda: os.path.exists(S.PULOS_ARQ) and os.remove(S.PULOS_ARQ))
        self.casa()
        self.anotar("Sala", 30)
        self.anotar("Cozinha", 10)
        st, r = self.j("/api/rondas/pular", {"ronda": "casa", "onde": ["Cozinha"]})
        self.assertEqual((st, r["erro"]), (400, "Esta ronda não vence hoje."))
        st, r = self.j("/api/rondas/pular", {"ronda": "casa", "onde": ["Sala", "Cozinha"]})
        self.assertEqual((st, r["pulados"], r["volta"], r["pulos"]), (200, ["Sala"], 30, {"casa": {"Sala": 0}}))
        self.assertEqual(self.j("/api/rondas")[1]["pulos"], {"casa": {"Sala": 0}})
        self.assertEqual(S.ultimas_rondas(), {"Sala": 30, "Cozinha": 10}, "o histórico fica como estava")
        casa = [{"id": "casa", "nome": "Ronda da casa", "onde": ["Sala", "Cozinha"]}]
        self.assertEqual(S.atrasadas_todas(casa, datetime.now() + timedelta(days=1)), [], "amanhã a Sala não está atrasada")
        self.assertEqual([(a["onde"], a["dias"]) for a in S.atrasadas_todas(casa, datetime.now() + timedelta(days=31))],
                         [("Sala", 31), ("Cozinha", 41)], "o prazo conta do pulo")
        self.assertEqual(self.j("/api/rondas/pular", {"ronda": "casa", "onde": ["Sala"]})[0], 400, "pulada hoje: não vence mais hoje")
        self.j("/api/config", {"ronda_dias": 0})
        st, r = self.j("/api/rondas/pular", {"ronda": "casa"})
        self.assertEqual((st, r["erro"]), (400, "Esta ronda não tem prazo: não há o que pular."))
        self.assertEqual(self.j("/api/rondas/pular", {"ronda": "nao-existe"})[0], 400)

    def test_comodo_que_nunca_teve_ronda(self):
        self.casa()
        self.anotar("Sala", 1)
        self.assertEqual([(a["onde"], a["dias"]) for a in S.conferir_rondas()], [("Cozinha", None)], "depois da primeira ronda da casa, o que nunca teve conta")

    def test_o_aviso_no_sino(self):
        self.casa()
        self.anotar("Sala", 31)
        self.anotar("Cozinha", 2)
        S.salvar_config({"casa": False})
        idos = []
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "ha_post", lambda rota, corpo: idos.append((rota, corpo))):
            S.conferir_rondas()
            S.conferir_rondas()  # a mesma lista: sem repetir
            self.assertEqual(idos, [("/services/persistent_notification/create", {"notification_id": "correria_ronda", "title": "CorrerIA · Ronda da casa",
                                                                                 "message": "Sala está sem ronda há mais de 30 dias."})])
            S.salvar_config({"ronda_dias": 1})
            S.conferir_rondas()
            self.assertEqual(idos[-1][1]["message"], "2 cômodos estão sem ronda há mais de 1 dias: Sala, Cozinha.")
            S.salvar_config({"ronda_dias": 0})
            S.conferir_rondas()
            self.assertEqual(idos[-1], ("/services/persistent_notification/dismiss", {"notification_id": "correria_ronda"}))


class TestAvisoNoCelular(Base):
    """1.21.0: o aviso de cômodo sem ronda no celular, como nos outros apps: o horário, quem recebe e o Testar."""
    ESTADOS = [{"entity_id": "person.ana", "attributes": {"friendly_name": "Ana", "user_id": "u-ana", "device_trackers": ["device_tracker.celular_da_ana", "device_tracker.roteador"]}},
               {"entity_id": "person.beto", "attributes": {"friendly_name": "Beto", "user_id": "u-beto", "device_trackers": ["device_tracker.pixel_do_beto"]}},
               {"entity_id": "person.caio", "attributes": {"friendly_name": "Caio", "user_id": "u-caio", "device_trackers": []}},
               {"entity_id": "light.sala", "attributes": {}}]
    SERVICOS = [{"domain": "light", "services": {"turn_on": {}}},
                {"domain": "notify", "services": {"mobile_app_moto_g_exemplo": {}, "mobile_app_pixel_do_beto": {}, "mobile_app_roteador": {}, "notify": {}}}]
    MODELO = [["device_tracker.celular_da_ana", "Moto G Exemplo", ["mobile_app"]], ["device_tracker.pixel_do_beto", "Pixel do Beto", ["mobile_app"]],
              ["device_tracker.roteador", "Roteador", ["tplink"]]]

    def ha(self, modelo=MODELO, recusa=()):
        self.idos = []
        S._celulares_cache.update(t=0, v=None)
        self.addCleanup(S._celulares_cache.update, {"t": 0, "v": None})
        S.ESTADO["ronda_avisado"] = None
        S.salvar_config({"casa": False})

        def texto(caminho, corpo):
            self.modelo_pedido = corpo["template"]
            if modelo is None:
                raise OSError("sem modelo")
            return json.dumps(modelo)

        def post(caminho, corpo):
            self.idos.append((caminho, corpo))
            if any(r in caminho for r in recusa):
                raise OSError("recusou")
            return {}
        for nome, v in (("TOKEN", "t"), ("ha_get", lambda c, timeout=10: self.ESTADOS if c == "/states" else self.SERVICOS), ("ha_texto", texto), ("ha_post", post),
                        ("atalho", lambda host=None: "/app/abc_correria")):
            p = mock.patch.object(S, nome, v)
            p.start()
            self.addCleanup(p.stop)

    def atrasar(self, onde="Sala", dias=40):
        from datetime import datetime, timedelta
        with mock.patch.object(S, "agora_iso", lambda: (datetime.now() - timedelta(days=dias)).isoformat(timespec="seconds")):
            S.anotar_ronda("casa", onde, {"nome": "Ana"}, 10)

    def avisos_idos(self):
        return [(c, x) for c, x in self.idos if "/notify/" in c]

    def test_recado_para_uma_pessoa_da_casa(self):
        """1.41.0: casa_avisar: um recado para os celulares de uma pessoa (ou de todos, menos de quem manda)."""
        self.ha()
        ana = {"id": "person.ana", "nome": "Ana"}
        self.assertEqual(S.mandar_recado("beto", "Cheguei em casa", ana), "Recado enviado para Beto: «Cheguei em casa».")
        c, x = self.avisos_idos()[-1]
        self.assertEqual((c, x["title"], x["message"], x["data"]["group"], x["data"]["channel"]),
                         ("/services/notify/mobile_app_pixel_do_beto", "CorrerIA · 💬 Recado de Ana", "Cheguei em casa", "correria-recados", "Recados"))
        self.idos.clear()
        self.assertEqual(S.mandar_recado("Todos", "Jantar às 20h", ana), "Recado enviado para Beto: «Jantar às 20h».")
        self.assertEqual(S.mandar_recado("todos", "Oi"), "Recado enviado para Ana e Beto: «Oi».")
        self.assertEqual(self.avisos_idos()[-1][1]["title"], "CorrerIA · 💬 Recado")
        for para, erro in (("Dora", "Dora não é uma pessoa da casa. As pessoas: Ana, Beto, Caio."), ("caio", "Caio não tem celular ligado")):
            with self.assertRaisesRegex(S.casa.ErroCasa, erro):
                S.mandar_recado(para, "oi", ana)
        with mock.patch.object(S, "pessoas_com_celular", lambda forcar=False: [{"id": "person.ana", "nome": "Ana", "usuario": "u", "celulares": ["mobile_app_x"]}]), \
                self.assertRaisesRegex(S.casa.ErroCasa, "Nenhuma outra pessoa"):
            S.mandar_recado("a casa toda", "oi", ana)
        def cai(forcar=False):
            raise OSError("fora")
        with mock.patch.object(S, "pessoas_com_celular", cai), self.assertRaisesRegex(S.casa.ErroCasa, "Não consegui ver as pessoas"):
            S.mandar_recado("Beto", "oi", ana)
        self.ha(recusa=("mobile_app_pixel_do_beto",))
        with self.assertRaisesRegex(S.casa.ErroCasa, "não aceitou o recado"):
            S.mandar_recado("Beto", "oi", ana)
        # pela ferramenta, com a casa ligada: grava (espera o sim) e leva quem pediu
        S.salvar_config({"casa": True})
        self.ha()
        S.salvar_config({"casa": True})
        f = S.FERR.achar("casa_avisar")
        self.assertTrue(f["grava"])
        self.assertEqual(S.FERR.usar(f, {"para": "Beto", "mensagem": "Oi"}, ana, "CorrerIA"), ("Recado enviado para Beto: «Oi».", False))
        self.assertEqual(S.FERR.usar(f, {"para": "Dora", "mensagem": "Oi"}, ana, "CorrerIA")[1], True)

    def test_os_celulares_de_cada_pessoa(self):
        self.ha()
        P = {p["nome"]: p["celulares"] for p in S.pessoas_com_celular()}
        self.assertEqual(P, {"Ana": ["mobile_app_moto_g_exemplo"], "Beto": ["mobile_app_pixel_do_beto"], "Caio": []},
                         "pelo nome do aparelho do app Home Assistant; o roteador não é celular")
        self.assertIn('"device_tracker.celular_da_ana"', self.modelo_pedido)
        self.assertEqual(self.j("/api/rondas")[1]["aviso"], {"pessoas": [{"id": "person.ana", "nome": "Ana", "celular": True, "eu": True},
                                                                       {"id": "person.beto", "nome": "Beto", "celular": True, "eu": False},
                                                                       {"id": "person.caio", "nome": "Caio", "celular": False, "eu": False}]})

    def test_as_pessoas_com_a_cor_da_cronologia(self):
        """1.154.0: a `cor` de cada pessoa vem do `pessoas` do share/cronologia/integracao.json, achada pelo nome (o inteiro ou,
        senão, o primeiro nome que só uma tem); sem achar, sem cor."""
        self.ha()
        pasta = os.path.join(S.SHARE_DIR, "cronologia")
        os.makedirs(pasta, exist_ok=True)
        arq = os.path.join(pasta, "integracao.json")
        antes = open(arq, encoding="utf-8").read() if os.path.exists(arq) else None
        self.addCleanup(lambda: remover(arq) if antes is None else open(arq, "w", encoding="utf-8").write(antes))
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"app": "cronologia", "pessoas": [{"nome": "Ana Souza", "pet": False, "cor": "rosa"}, {"nome": "BETO", "pet": False, "cor": "azul"},
                                                        {"nome": "Rex", "pet": True, "cor": "ouro"}]}, f)
        self.assertEqual([p.get("cor") for p in S.pessoas_do_aviso("u-ana")["pessoas"]], ["rosa", "azul", None])

    def test_sem_o_modelo_vale_o_id_do_rastreador(self):
        for modelo in (None, "não é lista"):
            self.ha(modelo=modelo)
            P = {p["nome"]: p["celulares"] for p in S.pessoas_com_celular(True)}
            self.assertEqual(P, {"Ana": ["mobile_app_roteador"], "Beto": ["mobile_app_pixel_do_beto"], "Caio": []}, modelo)
        import avisos
        self.assertIsNone(avisos.aparelhos("{"))
        self.assertEqual(avisos.aparelhos([["device_tracker.x", None, []], "lixo"]), {"device_tracker.x": None})
        self.assertEqual(avisos.celulares(["device_tracker.x"], {"mobile_app_x"}, {"device_tracker.x": None}), [], "um rastreador sem aparelho não é celular")
        self.assertEqual(avisos.slug("Relógio  do Davi"), "relogio_do_davi")
        self.assertEqual((avisos.titulo_do_app("CorrerIA · Oi"), avisos.titulo_do_app("")), ("CorrerIA · Oi", "CorrerIA"))

    def test_fora_do_home_assistant(self):
        self.assertEqual(S.pessoas_com_celular(), [])
        self.assertIsNone(S.avisar_rondas())
        self.assertEqual(self.j("/api/ronda/testar", {}), (400, {"erro": "Você não é uma pessoa da casa no Home Assistant."}))

    def test_o_horario_e_quem_recebe(self):
        self.assertEqual((S.ler_config()["ronda_hora"], S.ler_config()["ronda_para"]), ("09:00", []))
        self.assertEqual(self.j("/api/config", {"ronda_hora": "07:30", "ronda_para": ["person.ana", "person.ana", "person.beto"]})[0], 200)
        e = self.j("/api/estado")[1]["rondas"]
        self.assertEqual((e["hora"], e["para"]), ("07:30", ["person.ana", "person.beto"]))
        for ruim in ("7:30", "07:15", "24:00", "", None):
            self.assertEqual(self.j("/api/config", {"ronda_hora": ruim}), (400, {"erro": "O horário vale de meia em meia hora (09:00, 09:30…)."}), ruim)
        for ruim in ("person.ana", ["ana"], [1], ["person.x"] * 31):
            self.assertEqual(self.j("/api/config", {"ronda_para": ruim})[1]["erro"], "Quem recebe: as pessoas da casa (person.*).")
        self.assertEqual(S.ler_config()["ronda_hora"], "07:30")

    def test_cada_ronda_tem_o_seu_prazo(self):
        """1.32.0 (o dono: "os dias de avisos devem estar configurados em cada ronda"): o prazo é de cada ronda; uma sem cômodo
        com o aviso ligado conta também quando nunca foi feita, e o texto do aviso diz de qual ronda é."""
        from datetime import datetime, timedelta
        self.casa()
        self.assertEqual(S.ler_config()["ronda_prazos"], {"casa": 30}, "só a Ronda da casa começa com aviso")
        self.assertEqual(self.j("/api/config", {"ronda_prazo": {"ronda": "nao_existe", "dias": 10}})[0], 400)
        self.assertEqual(self.j("/api/config", {"ronda_prazo": {"ronda": "compras", "dias": 999}})[0], 400)
        st, e = self.j("/api/config", {"ronda_prazo": {"ronda": "compras", "dias": 7}})
        self.assertEqual((st, e["rondas"]["prazos"], e["rondas"]["avisar_dias"]), (200, {"casa": 30, "compras": 7}, 30))
        atras = S.conferir_rondas()
        self.assertEqual([(a["ronda"], a["onde"], a["dias"], a["prazo"]) for a in atras], [("compras", "", None, 7)], "nunca feita, com o aviso ligado")
        self.assertEqual(S.texto_do_aviso(atras), "Ronda de compras: ainda não foi feita.")
        self.assertEqual(self.j("/api/estado")[1]["rondas"]["atrasados"], ["Ronda de compras"])
        self.assertEqual(self.j("/api/estado")[1]["rondas"]["atrasados_de"], [{"ronda": "compras", "onde": ""}])
        for rid, onde, dias in (("compras", "", 9), ("casa", "Sala", 40), ("casa", "Cozinha", 2)):
            with mock.patch.object(S, "agora_iso", lambda d=dias: (datetime.now() - timedelta(days=d)).isoformat(timespec="seconds")):
                S.anotar_ronda(rid, onde, {"nome": "Ana"}, 3)
        atras = S.conferir_rondas()
        self.assertEqual([(a["ronda"], a["onde"]) for a in atras], [("casa", "Sala"), ("compras", "")])
        self.assertEqual(S.texto_do_aviso(atras), "Sala está sem ronda há mais de 30 dias. Ronda de compras: sem fazer há mais de 7 dias.")
        self.assertEqual(S._titulo_do_aviso(atras), "Rondas")
        # 1.40.0: a ferramenta correria_rondas (a IA do WhatsApp, da tela e o MCP): a última vez de cada uma e as atrasadas
        t = S.texto_rondas()
        self.assertIn("- Ronda da casa (por cômodo; aviso a cada 30 dias): Sala há 40 dias; Cozinha há 2 dias", t)
        self.assertIn("- Ronda de compras (aviso a cada 7 dias): há 9 dias", t)
        self.assertIn("Atrasadas: Ronda da casa (Sala); Ronda de compras.", t)
        f = S.FERR.achar("correria_rondas")
        self.assertEqual((f["grava"], S.FERR.usar(f, {}, {"nome": "Ana"}, "WhatsApp")), (False, (t, False)))
        r = self.j("/api/rondas")[1]
        self.assertEqual((r["ultimas_de"], r["prazos"]), ({"casa": {"Sala": 40, "Cozinha": 2}, "compras": {"": 9}}, {"casa": 30, "compras": 7}))
        # o prazo de antes (ronda_dias) continua valendo como o da Ronda da casa; 0 desliga só a dela
        self.assertEqual(self.j("/api/config", {"ronda_dias": 0})[1]["rondas"]["prazos"], {"casa": 0, "compras": 7})
        self.assertEqual([(a["ronda"], a["onde"]) for a in S.conferir_rondas()], [("compras", "")])
        self.assertEqual(self.j("/api/config", {"ronda_prazo": {"ronda": "compras", "dias": 0}})[1]["rondas"]["atrasados"], [])

    def test_avisa_uma_vez_por_dia_no_horario(self):
        from datetime import datetime
        self.casa()
        self.ha()
        self.atrasar("Sala", 40)
        self.atrasar("Cozinha", 2)
        S.salvar_config({"ronda_hora": "09:30", "ronda_para": ["person.ana", "person.caio"], "ronda_aviso": True})
        self.idos.clear()
        hoje = datetime.now().replace(hour=9, minute=0)
        self.assertIsNone(S.avisar_rondas(hoje), "antes do horário, nada")
        self.assertEqual(self.avisos_idos(), [])
        self.assertEqual(S.avisar_rondas(hoje.replace(minute=30)), 1)
        self.assertEqual(self.avisos_idos(), [("/services/notify/mobile_app_moto_g_exemplo", {
            "title": "CorrerIA · 🧭 Ronda da casa", "message": "Sala está sem ronda há mais de 30 dias.",
            "data": {"tag": "correria-ronda", "group": "correria-rondas", "channel": "Rondas", "notification_icon": "mdi:lightning-bolt",
                     "url": "/app/abc_correria", "clickAction": "/app/abc_correria"}})], "só para os celulares de quem recebe")
        self.assertIsNone(S.avisar_rondas(hoje.replace(hour=15)), "uma vez por dia")
        S.ESTADO["ronda_avisado"] = None  # o app reiniciou: o arquivo lembra
        self.assertIsNone(S.avisar_rondas(hoje.replace(hour=16)))
        self.assertEqual(len(self.avisos_idos()), 1)
        self.assertEqual([x["onde"] for x in S.historico_rondas()], ["Sala", "Cozinha"], "o histórico continua no arquivo")
        S.anotar_ronda("casa", "Sala", {"nome": "Ana"}, 10)
        self.assertEqual(S.ler_json(S.RONDAS_ARQ)["avisado"], hoje.strftime("%Y-%m-%d"), "e anotar uma ronda não esquece o aviso do dia")

    def test_o_aviso_que_falhou_tenta_de_novo(self):
        """1.158.0: o Home Assistant fora do ar no minuto do aviso deixava o dia sem ele; agora tenta a cada 10 minutos, por até 2 horas."""
        from datetime import datetime, timedelta
        self.casa()
        self.ha()
        self.addCleanup(S.ESTADO.update, ronda_tentando=None)
        self.atrasar("Sala", 40)
        S.salvar_config({"ronda_hora": "09:30", "ronda_para": ["person.ana"], "ronda_aviso": True})
        self.idos.clear()
        base = datetime.now().replace(hour=9, minute=30, second=0)
        em = lambda n: base + timedelta(minutes=n)
        with mock.patch.object(S, "ha_post", side_effect=OSError("502")):
            self.assertEqual(S.avisar_rondas(em(0)), 0)
            self.assertIsNone(S.avisar_rondas(em(1)), "não insiste a cada minuto")
        with mock.patch.object(S, "pessoas_com_celular", side_effect=OSError("502")):
            self.assertEqual(S.avisar_rondas(em(10)), 0)
        self.assertEqual(S.avisar_rondas(em(20)), 1, "o Home Assistant voltou")
        self.assertIsNone(S.avisar_rondas(em(30)), "uma vez por dia")
        self.assertEqual(len(self.avisos_idos()), 1)
        os.remove(S.RONDAS_ARQ)
        self.atrasar("Sala", 40)
        S.ESTADO["ronda_avisado"] = None
        with mock.patch.object(S, "ha_post", side_effect=OSError("502")):
            self.assertEqual([n for n in range(200) if S.avisar_rondas(em(n)) is not None], list(range(0, 121, 10)), "2 horas depois, só amanhã")

    def test_sem_atrasado_sem_quem_recebe_ou_desligado_nao_avisa(self):
        from datetime import datetime
        self.casa()
        self.ha()
        meio_dia = datetime.now().replace(hour=12, minute=0)
        S.salvar_config({"ronda_para": ["person.ana"], "ronda_aviso": True})
        self.assertEqual(S.avisar_rondas(meio_dia), 0, "nenhum cômodo atrasado")
        S.ESTADO["ronda_avisado"] = None
        os.remove(S.RONDAS_ARQ)
        self.atrasar()
        S.salvar_config({"ronda_para": []})
        self.assertIsNone(S.avisar_rondas(meio_dia), "ninguém recebe")
        S.salvar_config({"ronda_para": ["person.ana"], "ronda_aviso": False})
        self.assertIsNone(S.avisar_rondas(meio_dia), "1.57.1: o Avisar no celular desligado")
        self.assertEqual(self.j("/api/config", {"ronda_aviso": "sim"})[1]["erro"], "O aviso das rondas liga ou desliga.")
        S.salvar_config({"ronda_para": ["person.ana"], "ronda_aviso": True, "ronda_dias": 0})
        self.assertIsNone(S.avisar_rondas(meio_dia), "aviso desligado")
        self.assertEqual(self.avisos_idos(), [])

    def test_testar_no_meu_celular(self):
        self.ha()
        self.assertEqual(self.j("/api/ronda/testar", {}), (200, {"ok": True, "celulares": 1}))
        c, x = self.avisos_idos()[-1]
        self.assertEqual((c, x["title"], x["data"]["tag"]), ("/services/notify/mobile_app_moto_g_exemplo", "CorrerIA · 🧭 Ronda da casa", "correria-ronda-teste"))
        self.CAB = dict(self.CAB, **{"X-Remote-User-Id": "u-caio"})
        self.assertEqual(self.j("/api/ronda/testar", {}), (400, {"erro": "Sem celular ligado a você no Home Assistant."}))
        self.CAB = dict(self.CAB, **{"X-Remote-User-Id": "u-ninguem"})
        self.assertEqual(self.j("/api/ronda/testar", {}), (400, {"erro": "Você não é uma pessoa da casa no Home Assistant."}))

    def test_o_home_assistant_recusa(self):
        self.ha(recusa=("/notify/",))
        self.assertEqual(self.j("/api/ronda/testar", {}), (400, {"erro": "O Home Assistant não aceitou o aviso."}))
        with mock.patch.object(S, "ha_get", mock.Mock(side_effect=OSError("fora"))):
            S._celulares_cache.update(t=0, v=None)
            self.assertEqual(S.pessoas_do_aviso("u-ana"), {"erro": "Não consegui ver as pessoas da casa."})


class TestEtapas1125(unittest.TestCase):
    """1.125.0 (o dono: «Já está na fila a criação de novas rondas se necessário, de novas etapas e de novos templates de
    quadros?»): as etapas dos números de cada app (a ferramenta indicadores), das Rotinas esquecidas, dos Anexos, do Escolher a
    marca e das Novidades dos jogos, e a Revisão do mês. Cada uma some com o app, a ferramenta ou o recurso desligado."""
    NOVAS = ("puladas", "esquecidas", "remedio_atraso", "boleto", "atrasadas_sobem", "velhas", "diario", "abre_sem_escrita", "checklists",
             "renda", "cartao", "caixa", "sem_marca", "repor_14", "novidades_jogos", "parados_od", "quero_velho", "saude_casa", "piorou_casa")

    class _Ferr:
        def __init__(self, ids, lista):
            self._ids, self.apps = ids, type("Apps", (), {"lista": lambda s: lista})()

        def todas(self):
            return [{"id": i} for i in self._ids]

        def usar(self, f, args, pessoa, cliente):  # o inventario_resumo sem as opções (o InventarIA de antes)
            return "{}", None

    @staticmethod
    def _ids_de(*rids):
        out = set()
        for rid in rids:
            for e in rondas.PADRAO[rid]["etapas"]:
                out.update(rondas.precisa_todas(e))
        return out

    def _disp(self, ids, lista):
        return {r["id"]: [e["id"] for e in r["etapas"]] for r in rondas.disponiveis(self._Ferr(ids, lista))}

    def test_as_etapas_e_a_revisao_do_mes(self):
        por_id = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        for eid in self.NOVAS:
            e = por_id[eid]
            self.assertTrue(e["pedido"] and e.get("se_tem"), eid)
            self.assertIn(e["grupo"], rondas.VAZIO, "cada grupo novo diz o que não achou")
        self.assertEqual(rondas.vazio("revisao", "diario", 0), "O diário está em dia.")
        self.assertEqual(rondas.vazio("revisao", "puladas", 2), "2 rotinas puladas demais no CronologIA.")
        self.assertEqual({k: por_id[k].get("so_com") for k in ("remedio_atraso", "boleto", "atrasadas_sobem", "novidades_jogos")},
                         {"remedio_atraso": "cronologia.remedios", "boleto": "cronologia.contas", "atrasadas_sobem": "resolvia.prazos",
                          "novidades_jogos": "odisseia.jogos"})
        rv = rondas.PADRAO["revisao"]
        self.assertEqual((rv["nome"], rv["onde"], [e["id"] for e in rv["etapas"]][:3]), ("Revisão do mês", None, ["saude_casa", "piorou_casa", "caixa"]))
        self.assertEqual(rondas.precisa_todas(rondas.etapa_de("revisao", "puladas")), ("cronologia_editar_compromisso", "cronologia_rotinas_esquecidas"))
        # e nas rondas em que cabem
        for rid, depois, ids in (("semana", "paradas", ["velhas", "atrasadas_sobem"]), ("financas", "mes_fecha", ["caixa", "renda", "cartao"]),
                                 ("anotacoes", "parados", ["diario", "abre_sem_escrita", "checklists"]), ("lazer", "quero_ler", ["novidades_jogos", "parados_od", "quero_velho"])):
            et = [e["id"] for e in rondas.PADRAO[rid]["etapas"]]
            self.assertEqual(et[et.index(depois) + 1:et.index(depois) + 1 + len(ids)], ids, rid)

    def test_some_com_o_que_esta_desligado(self):
        ids = self._ids_de("revisao", "lazer", "compras", "financas")
        apps_ = ("cronologia", "resolvia", "memoria", "gerencia", "economia", "inventario", "odisseia")
        lista = [{"app": a, "ferramentas": [1]} for a in apps_]
        d = self._disp(ids, lista)
        self.assertEqual(d["revisao"], [e["id"] for e in rondas.PADRAO["revisao"]["etapas"] if e["id"] != "consumiveis_semana"],
                         "sem o resumo do InventarIA, sem os consumíveis (a garantia de antes vale)")
        desl = {"cronologia": {"remedios": False, "contas": False}, "resolvia": {"prazos": False}, "economia": {"online": False, "repor": False},
                "odisseia": {"jogos": False}}
        d2 = self._disp(ids, [dict(a, recursos=desl.get(a["app"], {})) for a in lista])
        todas = [x for v in d2.values() for x in v]
        for eid in ("remedio_atraso", "boleto", "atrasadas_sobem", "novidades_jogos"):
            self.assertNotIn(eid, todas, eid)
        for eid in ("sem_marca", "repor_14"):  # 1.170.1: o EconomIA faz as duas com o Online e a Reposição desligados
            self.assertIn(eid, todas, eid)
        self.assertIn("puladas", d2["revisao"], "as outras ficam")
        # sem a ferramenta, sem a etapa: sem as Rotinas esquecidas (uma CronologIA de antes), sem as puladas e as esquecidas
        d3 = self._disp(ids - {"cronologia_rotinas_esquecidas", "correria_indicadores_da_casa"}, lista)
        self.assertFalse({"puladas", "esquecidas", "saude_casa", "piorou_casa"} & set(d3["revisao"]))
        # só a etapa daqui (os números da casa), a Revisão não aparece
        self.assertNotIn("revisao", self._disp({"correria_indicadores_da_casa"}, lista))

    def test_1_125_1_os_argumentos_de_verdade_e_as_garantias(self):
        """1.125.1 (conferido nos apps publicados): o odisseia_buscar só tem quero e visto (os parados vêm do indicadores e do
        resumo); o cronologia_anexos lê um item de cada vez (sem o item, a lista dos que têm anexos); e a Garantias vencendo
        diz a nota fiscal ou a garantia anexada (InventarIA 1.180.0), segue o recursos garantia e está também na Ronda do mês."""
        pa = rondas.etapa_de("lazer", "parados_od")
        self.assertEqual(rondas.precisa_todas(pa), ("odisseia_marcar", "odisseia_indicadores", "odisseia_resumo"))
        self.assertNotIn("odisseia_buscar", pa["pedido"])
        self.assertNotIn("em andamento:", pa["pedido"])
        bo = rondas.etapa_de("financas", "boleto")["pedido"]
        self.assertIn("cronologia_anexos sem o item", bo)
        self.assertIn("no máximo 6, use cronologia_anexos com o item", bo)
        ga = rondas.etapa_de("mes", "garantias")
        self.assertIn("inventario_anexos, use-a com o id de cada um (no máximo 6)", ga["pedido"])
        et = [e["id"] for e in rondas.PADRAO["mes"]["etapas"]]
        self.assertEqual(et[et.index("itens") + 1], "garantias")
        self.assertTrue(all(len(e["pedido"] or "") <= rondas.MAX_PEDIDO for r in rondas.PADRAO.values() for e in r["etapas"]))
        # o recursos garantia do InventarIA manda: false tira a etapa, true põe (mesmo sem o resumo do InventarIA dizer)
        self.assertEqual(rondas.com_recursos({"garantia"}, [{"app": "inventario", "recursos": {"garantia": False}}]), set())
        self.assertEqual(rondas.com_recursos(set(), [{"app": "inventario", "recursos": {"garantia": True}}]), {"garantia"})
        ids = self._ids_de("mes")
        lista = [{"app": a, "ferramentas": [1]} for a in ("cronologia", "resolvia", "memoria", "gerencia", "economia", "inventario", "odisseia")]
        self.assertIn("garantias", self._disp(ids, lista)["mes"])
        sem = [dict(a, recursos={"garantia": False}) if a["app"] == "inventario" else a for a in lista]
        self.assertNotIn("garantias", self._disp(ids, sem)["mes"])

if __name__ == "__main__":
    unittest.main()


class TestResumo(TestAvisoNoCelular):
    """1.42.0 (o dono, às ideias com a IA: "faz primeiro o lote 1"): o Resumo do dia e o da semana no celular e na Conversa."""

    def preparar(self, resposta="- 09:00 Dentista\n- **Luz** vence hoje", pendente=None, erro=None):
        from datetime import datetime
        self.ha()
        self.casa()
        self.pedidos = []
        for arq in (S.RESUMOS_ARQ,):
            remover(arq)  # o servidor de um teste anterior ainda pode tê-lo aberto (WinError 32)
        self.addCleanup(lambda: os.path.exists(S.RESUMOS_ARQ) and os.remove(S.RESUMOS_ARQ))
        S.ESTADO["resumo_dia"] = None
        self.addCleanup(S._gravar_tela, "u-beto", [])

        def responder(hist, pessoa, canal, cliente, **k):
            self.pedidos.append((hist[-1]["texto"], pessoa, canal, cliente))
            if erro:
                raise S.ia.ErroIA(erro)
            return {"resposta": resposta, "pendente": pendente or [], "apps": ["CronologIA"]}
        p = mock.patch.object(S.AGENTE, "responder", responder)
        p.start()
        self.addCleanup(p.stop)
        self.segunda, self.domingo = datetime(2026, 11, 30, 7, 31), datetime(2026, 11, 29, 8, 0)

    def test_desligado_de_inicio_e_o_que_vale(self):
        self.preparar()
        c = S.ler_config()
        self.assertEqual((c["resumo"], c["resumo_semana"], c["resumo_hora"], c["resumo_para"]), (False, False, "07:30", []))
        self.assertIsNone(S.avisar_resumo(self.segunda))
        for corpo, erro in (({"resumo": "sim"}, "liga ou desliga"), ({"resumo_semana": 1}, "liga ou desliga"), ({"resumo_hora": "7:10"}, "meia em meia hora"),
                            ({"resumo_para": ["ana"]}, "Quem recebe"), ({"resumo_para": "person.ana"}, "Quem recebe")):
            with self.assertRaisesRegex(ValueError, erro):
                S.salvar_config(corpo)
        S.salvar_config({"resumo": True, "resumo_hora": "08:00", "resumo_para": ["person.ana", "person.ana"]})
        st, e = self.j("/api/estado")
        self.assertEqual(e["resumo"], {"dia": True, "semana": False, "hora": "08:00", "para": ["person.ana"]})
        self.assertIsNone(S.avisar_resumo(self.segunda), "07:31: ainda não é a hora")
        self.assertEqual(self.pedidos, [])

    def test_o_resumo_do_dia_vai_para_o_celular_e_para_a_conversa(self):
        self.preparar()
        S.salvar_config({"resumo": True, "resumo_semana": True, "resumo_para": ["person.ana", "person.caio"]})
        self.assertEqual(S.avisar_resumo(self.segunda), 1)
        self.assertEqual(len(self.pedidos), 1, "segunda: só o do dia; um pedido para a casa")
        texto, pessoa, canal, cliente = self.pedidos[0]
        self.assertTrue(texto.startswith("Monte o resumo de hoje da casa"))
        self.assertIn("não proponha mudança nenhuma", texto)
        self.assertEqual((pessoa["nome"], canal, cliente), ("a casa", "correria", "CorrerIA"))
        (caminho, corpo), = self.avisos_idos()
        self.assertEqual(caminho, "/services/notify/mobile_app_moto_g_exemplo")
        self.assertEqual((corpo["title"], corpo["message"]), ("CorrerIA · ☀️ Resumo do dia", "- 09:00 Dentista\n- Luz vence hoje"))
        self.assertEqual((corpo["data"]["tag"], corpo["data"]["channel"], corpo["data"]["group"]), ("correria-resumo-dia", "Resumo", "correria-resumo"))
        m = S.conversa_tela("u-ana")[-1]
        self.assertEqual((m["papel"], m["texto"], m["resumo"]), ("ia", "*Resumo do dia*\n- 09:00 Dentista\n- *Luz* vence hoje", "dia"))
        self.assertEqual(S.conversa_tela("u-caio")[-1]["resumo"], "dia", "sem celular, o resumo fica na Conversa dele")
        self.assertIsNone(S.avisar_resumo(self.segunda), "uma vez por dia")
        S.ESTADO["resumo_dia"] = None
        self.assertIsNone(S.avisar_resumo(self.segunda), "o app reiniciou: o arquivo diz que já foi")
        self.assertEqual(len(self.pedidos), 1)

    def test_no_domingo_vai_tambem_o_da_semana(self):
        self.preparar()
        S.salvar_config({"resumo_semana": True, "resumo_para": ["person.ana"]})
        self.assertIsNone(S.avisar_resumo(self.segunda), "só o da semana ligado: segunda não tem")
        S.salvar_config({"resumo": True})
        self.assertEqual(S.avisar_resumo(self.domingo), 2)
        self.assertEqual([p[0][:26] for p in self.pedidos], ["Monte o resumo de hoje da ", "Monte o resumo da semana d"])
        self.assertEqual([c["title"] for _, c in self.avisos_idos()], ["CorrerIA · ☀️ Resumo do dia", "CorrerIA · 🗓️ Resumo da semana"])
        self.assertEqual([m["resumo"] for m in S.conversa_tela("u-ana")], ["dia", "semana"])

    def test_o_que_falhou_na_hora_tenta_de_novo(self):
        """1.158.0: a IA ou o Home Assistant fora do ar no minuto do resumo deixava o dia sem ele. Agora tenta a cada 10 minutos,
        por até 2 horas, com o texto que a IA já escreveu e só para quem ainda não recebeu."""
        from datetime import timedelta
        em = lambda n: self.segunda + timedelta(minutes=n)
        na_conversa = lambda: len([m for m in S.conversa_tela("u-ana") if m.get("resumo")])
        # a IA fora do ar, e de volta
        self.preparar(erro="fora do ar")
        S.salvar_config({"resumo": True, "resumo_para": ["person.ana"]})
        self.assertEqual(S.avisar_resumo(em(0)), 0)
        self.assertIsNone(S.avisar_resumo(em(9)), "não insiste a cada minuto")
        self.assertEqual((len(self.pedidos), na_conversa()), (1, 0))
        with mock.patch.object(S.AGENTE, "responder", lambda *a, **k: self.pedidos.append(a) or {"resposta": "- 09:00 Dentista"}):
            self.assertEqual(S.avisar_resumo(em(10)), 1)
            self.assertIsNone(S.avisar_resumo(em(20)), "mandado: só amanhã")
        self.assertEqual((len(self.pedidos), len(self.avisos_idos()), na_conversa()), (2, 1, 1))
        # o Home Assistant fora do ar na hora de mandar, e o app reiniciado no meio: o mesmo texto, sem outra chamada à IA
        self.preparar()
        S._gravar_tela("u-ana", [])
        with mock.patch.object(S, "ha_post", side_effect=OSError("502")):
            self.assertEqual(S.avisar_resumo(em(0)), 0)
        self.assertEqual(na_conversa(), 1, "na Conversa, já está")
        S.ESTADO["resumo_dia"] = None
        self.assertEqual(S.avisar_resumo(em(10)), 1)
        self.assertEqual((len(self.pedidos), len(self.avisos_idos()), na_conversa()), (1, 1, 1))
        self.assertEqual((S.ler_json(S.RESUMOS_ARQ)["texto"], "tentando" in S.ler_json(S.RESUMOS_ARQ)), ("- 09:00 Dentista\n- *Luz* vence hoje", False))
        # o Home Assistant fora do ar o tempo todo: tenta por 2 horas, e só amanhã de novo
        self.preparar()
        with mock.patch.object(S, "pessoas_com_celular", side_effect=OSError("502")):
            self.assertEqual([n for n in range(200) if S.avisar_resumo(em(n)) is not None], list(range(0, 121, 10)))
        self.assertIsNone(S.avisar_resumo(em(300)))
        self.assertEqual(self.pedidos, [], "sem ter a quem mandar, não chama a IA")
        # uma resposta que não serve (propôs uma mudança) não é uma falha: não gasta outra chamada
        self.preparar(pendente=[{"ferramenta": "resolvia_criar_tarefa"}])
        self.assertEqual(S.avisar_resumo(em(0)), 0)
        self.assertIsNone(S.avisar_resumo(em(10)))
        self.assertEqual(len(self.pedidos), 1)

    def test_1_158_um_erro_no_meio_nao_chama_a_ia_o_dia_inteiro(self):
        """As conversas que não abrem (e sem versão boa) não guardam o resumo: o celular recebe assim mesmo, uma vez só. E um erro
        que ninguém previu conta como falha: tenta por 2 horas, não o dia inteiro."""
        from datetime import timedelta
        em = lambda n: self.segunda + timedelta(minutes=n)

        def limpar():
            for a in os.listdir(S.DATA_DIR):
                if a.startswith("conversas.json"):
                    remover(os.path.join(S.DATA_DIR, a))
            S.NAO_ABRIU.clear()
        self.preparar()
        S.salvar_config({"resumo": True, "resumo_para": ["person.ana"]})
        self.addCleanup(limpar)
        with open(S.CONVERSAS_ARQ, "w", encoding="utf-8") as f:
            f.write('{"tela": {"u-ana"')
        with mock.patch.object(S.copias, "listar", return_value=[]):
            self.assertEqual(S.avisar_resumo(em(0)), 1)
            self.assertIsNone(S.avisar_resumo(em(10)), "mandado: só amanhã")
        self.assertEqual((len(self.pedidos), len(self.avisos_idos())), (1, 1))
        limpar()
        self.preparar()
        with mock.patch.object(S, "gerar_resumo", side_effect=KeyError("um erro do programa")) as g:
            self.assertEqual([n for n in range(0, 600, 5) if S.avisar_resumo(em(n)) is not None], list(range(0, 121, 10)))
        self.assertEqual(g.call_count, 13)

    def test_a_resposta_que_nao_serve_nao_vira_aviso(self):
        for k in ({"pendente": [{"ferramenta": "resolvia_criar_tarefa"}]}, {"resposta": ""}, {"resposta": S.ia.NAO_DEU[0]}, {"erro": "fora do ar"}):
            self.preparar(**k)
            S.salvar_config({"resumo": True, "resumo_para": ["person.ana"]})
            self.assertEqual(S.avisar_resumo(self.segunda), 0, k)
            self.assertEqual(self.avisos_idos(), [], k)
            self.assertEqual(S.conversa_tela("u-ana"), [], k)
        self.preparar()
        S.salvar_config({"resumo": True, "resumo_para": ["person.dora"]})
        self.assertEqual(S.avisar_resumo(self.segunda), 0, "quem recebe não é mais da casa: nem chama a IA")
        self.assertEqual(self.pedidos, [])
        with mock.patch.object(S.FERR, "tem", lambda: False):
            self.assertIsNone(S.gerar_resumo("dia"), "sem app com ferramentas")

    def test_testar_no_meu_celular(self):
        self.preparar()
        st, r = self.j("/api/resumo/testar", {})
        self.assertEqual((st, r["ok"], r["celulares"], r["texto"]), (200, True, 1, "- 09:00 Dentista\n- *Luz* vence hoje"))
        self.assertEqual(len(self.avisos_idos()), 1)
        self.assertEqual(S.conversa_tela("u-ana")[-1]["resumo"], "dia")
        with mock.patch.object(S, "gerar_resumo", lambda t: None):
            self.assertEqual(self.j("/api/resumo/testar", {}), (400, {"erro": "A IA não montou o resumo agora. Confira se há um app ligado e a IA do Home Assistant, e tente de novo."}))
        self.ha(recusa=("moto_g",))
        self.assertEqual(self.j("/api/resumo/testar", {})[1], {"erro": "O Home Assistant não aceitou o aviso."})
        for cab, erro in (({"X-Remote-User-Id": "u-caio"}, "Sem celular"), ({"X-Remote-User-Id": "u-x"}, "não é uma pessoa da casa")):
            st, r = pedir(self.url + "/api/resumo/testar", "POST", {}, cab)
            self.assertEqual(st, 400)
            self.assertIn(erro, json.loads(r)["erro"])


class TestNotaDeCompra(Base):
    """1.42.0: a foto de uma nota de compra vai para a IA com as ferramentas (o gasto no GerencIA e os itens no EconomIA)."""

    def test_a_nota_vai_para_a_ia_com_as_ferramentas(self):
        foto = dict(ferr("ler_arquivo"), anexo=["image/jpeg"])
        self.ligar("economia", "EconomIA", [foto, ferr("comprei", grava=True)], {})
        g = self.ligar("gerencia", "GerencIA", [ferr("lancar", grava=True)], {})
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), encoding="utf-8") as f:
            d = json.load(f)
        d.update(rota="/api/integracao/conversa", anexos=["image/jpeg"])
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w", encoding="utf-8") as f:
            json.dump(d, f)
        self.assertTrue(g)
        self.assertTrue(S.foto_para_ferramenta("Nota fiscal do mercado, lança o gasto", "image/jpeg"))
        self.assertTrue(S.foto_para_ferramenta("a notinha de hoje", "image/jpeg"))
        self.assertFalse(S.foto_para_ferramenta("fatura do cartão para pagar", "image/jpeg"), "a fatura continua com quem lê")
        partes = []
        with mock.patch.object(S.AGENTE, "chamar_ia", lambda instr, *a, **k: partes.append(instr) or {"resposta": "ok"}), mock.patch.object(S.AGENTE, "simulada", False):
            S.AGENTE.responder([{"papel": "eu", "texto": "a nota do mercado"}], {"id": "", "nome": "Ana"}, "correria", "CorrerIA", foto="nota.jpg, foto")
        self.assertIn("economia_ler_arquivo com nota true", partes[0])
        self.assertIn("gerencia_lancar (uma despesa com o total", partes[0])


class TestEtapas139(unittest.TestCase):
    """1.39.0 (o dono, às etapas e ferramentas que faltavam: "pode colocar todas"): as etapas com as ferramentas novas dos apps."""

    def test_as_etapas_novas_e_onde_ficam(self):
        E = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        for eid in ("consumiveis_semana", "assinaturas_uso", "recursos", "equip_sem_manut", "premio", "premio_entregue"):
            self.assertIn(eid, E)
        self.assertEqual(rondas.precisa_todas(E["consumiveis_semana"]), ("inventario_buscar_itens", "economia_por_na_lista"))
        self.assertIn("acaba_em_dias 7", E["consumiveis_semana"]["pedido"])
        self.assertEqual(rondas.precisa_todas(E["assinaturas_uso"]), ("gerencia_encerrar_fixo", "gerencia_cadastros", "odisseia_buscar"))
        self.assertIn("por_servico true", E["assinaturas_uso"]["pedido"])
        self.assertEqual(rondas.precisa_todas(E["recursos"]), ("inventario_buscar_recursos", "inventario_recursos"))
        self.assertNotEqual(E["premio"]["grupo"], E["premio_entregue"]["grupo"], "o prêmio já definido (TOTAL 0) não tira a pergunta do Entregue")
        P = {r: [e["id"] for e in rondas.PADRAO[r]["etapas"]] for r in rondas.PADRAO}
        self.assertEqual(P["casa"][P["casa"].index("manut") + 1], "equip_sem_manut")
        self.assertIn("assinaturas_uso", P["financas"])
        self.assertIn("assinaturas_uso", P["lazer"])
        self.assertEqual(P["patrimonio"][-3:], ["novidades_conferir", "garantias", "recursos"])
        # 1.40.0: mais cinco, cada uma no seu grupo
        for eid, precisa, ronda in (("repor_sozinho", ("economia_repor", "economia_reposicao", "inventario_buscar_itens"), "compras"), ("sai_hoje", ("odisseia_resumo",), "noite"),
                                    ("energia_ontem", ("casa_historico",), "aparelhos"), ("dicas", ("gerencia_dicas",), "financas"),
                                    ("novidades_conferir", ("inventario_conferir_novidades", "inventario_novidades"), "patrimonio")):
            self.assertEqual(rondas.precisa_todas(E[eid]), precisa)
            self.assertIn(eid, P[ronda], eid)
        self.assertEqual(len({E[x]["grupo"] for x in ("repor_sozinho", "sai_hoje", "energia_ontem", "dicas", "novidades_conferir")}), 5)
        self.assertEqual(P["compras"][P["compras"].index("acabando") + 1], "repor_sozinho")
        self.assertIn("casa_historico com tipo energia e dia ontem", rondas.pedido("aparelhos", "energia_ontem", "", [], 3, 11))
        self.assertEqual(rondas.vazio("noite", "sai_hoje", 0), "Nada sai hoje.")
        # numa ronda por cômodo, a etapa que lê dois apps passa o cômodo aos dois (o criar_compromisso não filtra)
        p = rondas.pedido("casa", "equip_sem_manut", "Sala", [], 7, 17)
        self.assertEqual(p.count("do cômodo «Sala» (o campo comodo)"), 2)
        self.assertNotIn("cômodo «»", rondas.pedido("aparelhos", "equip_sem_manut", "", [], 9, 10))
        self.assertIn("/mais/recompensas", rondas.abrir("semana", "premio", "", {"cronologia": "/app/x"})["href"])
        self.assertEqual((rondas.vazio("semana", "premio", 0), rondas.vazio("semana", "premio_entregue", 2)),
                         ("O prêmio do período já está definido.", "2 prêmios para entregar no CronologIA."))
        # os que acabam, pelo acaba_em_dias (o app faz a conta)
        self.assertIn("acaba_em_dias 30", rondas.etapa_de("casa", "cons_acabando")["pedido"])
        self.assertIn("acaba_em_dias 15", rondas.etapa_de("compras", "acabando")["pedido"])


class TestEtapas141(unittest.TestCase):
    """1.41.0 (o dono, às etapas que faltavam: "pode seguir em todas" e "pode adicionar esses também"): onze etapas, cada uma no
    seu grupo, com a linha de quando não há nada."""
    NOVAS = {"tempo_hoje": ("dia", ("casa_tempo", "cronologia_editar_compromisso")), "casa_em_dia": ("aparelhos", ("casa_manutencao", "resolvia_criar_tarefa")),
             "subiu": ("financas", ("gerencia_comparar_meses",)), "projecao": ("financas", ("gerencia_projecao",)),
             "promocao": ("compras", ("economia_historico_precos",)), "precos_hoje": ("compras", ("economia_buscar_agora", "economia_lista")),
             "memoria_ia": ("mes", ("correria_esquecer", "correria_lembrancas")), "paradas": ("semana", ("resolvia_editar_tarefa", "resolvia_tarefas")),
             "pendencias": ("semana", ("resolvia_relatorio",)), "garantias": ("patrimonio", ("inventario_buscar_itens",)),
             "ver_hoje": ("lazer", ("odisseia_sugerir",))}

    def test_onde_ficam_e_o_que_pedem(self):
        E = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        P = {r: [e["id"] for e in v["etapas"]] for r, v in rondas.PADRAO.items()}
        for eid, (ronda, precisa) in self.NOVAS.items():
            self.assertEqual(rondas.precisa_todas(E[eid]), precisa, eid)
            self.assertIn(eid, P[ronda], eid)
            self.assertTrue(E[eid]["se_tem"], eid)
            self.assertNotEqual(rondas.vazio(ronda, eid, 0), "", eid)
        self.assertEqual(len({E[x]["grupo"] for x in self.NOVAS}), len(self.NOVAS), "cada uma no seu grupo: o TOTAL 0 de uma não tira outra")
        self.assertIn("subiu", P["mes"])
        # 1.42.0: a etapa Fora do padrão (GerencIA 1.97.0), no grupo dela, antes do O que mais subiu
        self.assertEqual((rondas.precisa_todas(E["fora_do_padrao"]), E["fora_do_padrao"]["grupo"], E["fora_do_padrao"]["se_tem"]), (("gerencia_fora_do_padrao",), "Fora do padrão", True))
        self.assertEqual(P["financas"][P["financas"].index("fora_do_padrao") + 1], "subiu")
        self.assertEqual(rondas.vazio("financas", "fora_do_padrao", 0), "Nenhum gasto fora do padrão neste mês.")
        self.assertIn("ver_hoje", P["noite"])
        self.assertEqual(P["compras"][P["compras"].index("ofertas") + 1:][:3], ["promocao", "cupons", "precos_hoje"])
        self.assertEqual(rondas.vazio("patrimonio", "garantias", 0), "Nenhuma garantia acaba nos próximos dois meses.")
        self.assertEqual(rondas.vazio("semana", "paradas", 3), "3 tarefas paradas no ResolvIA.")
        self.assertIn("garantia_em_dias 60", rondas.pedido("patrimonio", "garantias", "", [], 3, 14))
        self.assertIn("na_lista_ha_dias 30", rondas.pedido("semana", "paradas", "", [], 3, 14))


class TestEtapas149(unittest.TestCase):
    """1.49.0 (a ordem combinada depois da auditoria: "Ok segue assim"): as etapas do que entrou nos apps hoje."""
    NOVAS = {"a_venda": ("patrimonio", ("inventario_marcar_vendido", "inventario_vendas")),
             "vendidos_lancar": ("financas", ("inventario_receber_venda", "inventario_vendas")),
             "fipe": ("patrimonio", ("inventario_editar_item", "inventario_fipe", "inventario_buscar_itens")),
             "cotacoes": ("patrimonio", ("gerencia_conferir_agora", "gerencia_investimentos")), "previsao": ("mes", ("gerencia_previsao_mes",)),
             "conta_luz": ("financas", ("gerencia_conta_de_luz", "casa_estado")), "combustivel": ("viagem", ("economia_combustivel", "resolvia_criar_tarefa")),
             "quero_ler": ("lazer", ("odisseia_marcar",)), "rotinas_atrasadas": ("dia", ("cronologia_mudar_dia", "cronologia_resumo"))}

    def test_onde_ficam_e_o_que_pedem(self):
        E = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        P = {r: [e["id"] for e in v["etapas"]] for r, v in rondas.PADRAO.items()}
        grupos = {}
        for e in rondas.MAIS["mais"]["etapas"]:
            grupos.setdefault(e["grupo"], []).append(e["id"])
        for eid, (ronda, precisa) in self.NOVAS.items():
            self.assertEqual(rondas.precisa_todas(E[eid]), precisa, eid)
            self.assertIn(eid, P[ronda], eid)
            self.assertTrue(E[eid]["se_tem"], eid)
            self.assertEqual(grupos[E[eid]["grupo"]], [eid], f"{eid}: o grupo só dele")
            self.assertNotEqual(rondas.vazio(ronda, eid, 0), "", eid)
        self.assertEqual(rondas.vazio("dia", "rotinas_atrasadas", 0), "Nenhuma rotina atrasada.")
        self.assertEqual(rondas.vazio("lazer", "quero_ler", 2), "2 livros no OdisseIA.")
        self.assertEqual(E["fipe"]["so_com"], "bens")
        # o benefício novo vem logo depois dos Benefícios (1.117.0: e da procura dos benefícios dos cartões), no mesmo grupo e sem
        # pedido (só pergunta)
        self.assertEqual(P["financas"][P["financas"].index("beneficios") + 1:][:2], ["beneficios_cartoes", "beneficio_novo"])
        self.assertIsNone(rondas.pedido("financas", "beneficio_novo", "", [], 3, 14))
        self.assertEqual(P["viagem"][P["viagem"].index("contas_viagem") + 1], "cambio_viagem")
        self.assertIn("combustivel", P["semana"])
        self.assertEqual(P["mes"][P["mes"].index("subiu") + 1], "previsao")
        self.assertIn("vendidos_lancar", P["patrimonio"])
        self.assertIn("recebimento_no_gerencia false", rondas.pedido("financas", "vendidos_lancar", "", [], 3, 14))


class TestEtapas179(unittest.TestCase):
    """1.79.0 (o dono, às etapas novas dos apps: "pode fazer estas"): as metas, os gastos por categoria, quem faz o quê, o dia
    fixo e os lembretes de hoje, cada uma no seu grupo e nas rondas onde fazem sentido."""
    NOVAS = {"metas": (("financas",), ("gerencia_metas",)), "gastos_mes": (("financas",), ("gerencia_gastos_mes",)),
             "por_pessoa": (("semana", "mes"), ("resolvia_por_pessoa",)), "dia_fixo": (("mes",), ("resolvia_editar_tarefa", "resolvia_repeticoes")),
             "lembretes_hoje": (("dia", "anotacoes"), ("memoria_editar_bloco", "memoria_lembretes_hoje"))}

    def test_onde_ficam_e_o_que_pedem(self):
        E = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        P = {r: [e["id"] for e in v["etapas"]] for r, v in rondas.PADRAO.items()}
        grupos = {}
        for e in rondas.MAIS["mais"]["etapas"]:
            grupos.setdefault(e["grupo"], []).append(e["id"])
        for eid, (rs, precisa) in self.NOVAS.items():
            self.assertEqual(rondas.precisa_todas(E[eid]), precisa, eid)
            for r in rs:
                self.assertIn(eid, P[r], (eid, r))
                self.assertNotEqual(rondas.vazio(r, eid, 0), "", eid)
            self.assertTrue(E[eid]["se_tem"], eid)
            self.assertEqual(grupos[E[eid]["grupo"]], [eid], f"{eid}: o grupo só dele")
            p = E[eid]["pergunta"]
            self.assertEqual((p.count("?"), p.endswith("?"), "," in p, " ou " in p), (1, True, False, False), p)
        self.assertEqual(E["dia_fixo"]["pergunta"], "Alguma tarefa deveria voltar sempre no mesmo dia?")
        self.assertEqual(rondas.vazio("semana", "por_pessoa", 2), "2 pessoas com tarefa no ResolvIA.")
        self.assertEqual(rondas.vazio("dia", "lembretes_hoje", 0), "Nenhum bloco abre hoje.")
        self.assertEqual(P["financas"][P["financas"].index("beneficio_novo") + 1:][:3], ["metas", "gastos_mes", "fora_do_padrao"])
        self.assertEqual(P["mes"][P["mes"].index("repete") + 1:][:2], ["por_pessoa", "dia_fixo"])
        self.assertIn("repetir_semana", rondas.pedido("mes", "dia_fixo", "", [], 3, 14))


class TestHoras1106(Base):
    """1.106.0 (o dono: "O esquema de salário que fizemos… funciona no correria e está nas configurações das rondas?"): o Salário
    por hora do GerencIA 1.150.0 nas rondas, só com ele ligado e pronto lá (o Horas trabalhadas nos novos do correria.json)."""

    def gerencia(self, horas):
        self.ligar("gerencia", "GerencIA", [ferr("horas"), ferr("lancar_horas", grava=True)], {"horas": "Horas de dezembro: 16 h."})
        if horas:
            arq = os.path.join(S.SHARE_DIR, "gerencia", "correria.json")
            with open(arq, encoding="utf-8") as f:
                d = json.load(f)
            d["novos"] = [{"tipo": "despesa", "nome": "Despesa", "ic": "minus"}, {"tipo": "horas", "nome": "Horas trabalhadas", "ic": "clock"}]
            with open(arq, "w", encoding="utf-8") as f:
                json.dump(d, f)

    def etapas(self, rid):
        return next(([e["id"] for e in r["etapas"]] for r in self.j("/api/rondas")[1]["rondas"] if r["id"] == rid), None)

    def test_onde_ficam_e_o_que_pedem(self):
        E = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        P = {r: [e["id"] for e in v["etapas"]] for r, v in rondas.PADRAO.items()}
        for eid in ("horas_hoje", "horas_mes"):
            self.assertEqual((rondas.precisa_todas(E[eid]), E[eid]["so_com"]), (("gerencia_lancar_horas", "gerencia_horas"), "horas"), eid)
            p = E[eid]["pergunta"]
            self.assertEqual((p.count("?"), p.endswith("?"), "," in p, " ou " in p), (1, True, False, False), p)
        self.assertEqual(P["noite"][P["noite"].index("remedio_hoje") + 1], "horas_hoje")
        self.assertEqual(P["financas"][P["financas"].index("recebidos") + 1], "horas_mes")
        self.assertEqual(P["semana"][P["semana"].index("atrasadas") + 1], "horas_mes")
        self.assertTrue(E["horas_hoje"]["se_tem"])
        self.assertFalse(E["horas_mes"].get("se_tem"), "mesmo sem horas no mês, a pergunta vale")
        self.assertEqual((rondas.vazio("noite", "horas_hoje", 0), rondas.vazio("financas", "horas_mes", 0), rondas.vazio("financas", "horas_mes", 3)),
                         ("As horas de hoje já estão lançadas.", "Nenhuma hora lançada neste mês.", "3 dias com horas no GerencIA."))
        self.assertIn("Use gerencia_horas e conte", rondas.pedido("noite", "horas_hoje", "", [], 5, 9))
        self.assertIn("gerencia_lancar_horas", rondas.contexto("noite", "horas_hoje", ""))

    def test_so_com_o_salario_por_hora_ligado(self):
        self.gerencia(horas=False)
        self.assertIsNone(self.etapas("noite"), "sem o Salário por hora, a noite não tem etapa do GerencIA")
        self.assertNotIn("horas", rondas.opcoes_apps(S.FERR))
        self.gerencia(horas=True)
        self.assertEqual(self.etapas("noite"), ["horas_hoje"])
        self.assertEqual(self.etapas("financas"), ["horas_mes"])
        self.assertIn("horas", next(r for r in self.j("/api/rondas")[1]["rondas"] if r["id"] == "noite")["opcoes"])
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "noite"})
        self.assertEqual((st, r["ronda"]["ativa"]["id"]), (200, "noite"))
        self.assertIn("Quantas horas você trabalhou hoje?", r["mensagens"][-1]["texto"])
        self.j("/api/ronda", {"acao": "sair"})


class TestFerramentas148(Base):
    """1.48.0 (à auditoria da tela contra as ferramentas: "Segue"): as opções, o editor das rondas e o backup também pela IA."""

    def setUp(self):
        super().setUp()
        if os.path.exists(S.MINHAS_ARQ):
            os.remove(S.MINHAS_ARQ)
        S.montar_rondas()
        self.addCleanup(lambda: (os.path.exists(S.MINHAS_ARQ) and os.remove(S.MINHAS_ARQ), S.montar_rondas()))
        self.casa()
        self.fn = dict((d["nome"], f) for d, f, *_ in S.FERR.proprias)

    def test_opcoes_e_mudar_opcoes(self):
        o = json.loads(self.fn["opcoes"]({}, None))
        self.assertEqual((o["casa"], o["apagar_conversas_dias"], o["resumo_do_dia"], o["pessoas_da_casa"]), (True, 30, False, ["Ana", "Beto"]))
        t = self.fn["mudar_opcoes"]({"resumo_do_dia": True, "horario_resumo": "08:00", "resumo_para": ["ana"], "rondas_para": ["todos"],
                                      "apagar_conversas_dias": 90, "recolher_minutos": 5, "casa": False}, None)
        self.assertEqual(t, "Opções mudadas: a Casa desligada; o Resumo do dia ligado; as conversas paradas saem em 90 dias; "
                            "a Conversa recolhe em 5 min na Tela cheia; o Resumo às 08:00; o Resumo para Ana; o aviso das rondas para Ana, Beto.")
        c = S.ler_config()
        self.assertEqual((c["resumo"], c["resumo_hora"], c["resumo_para"], c["ronda_para"], c["casa"]),
                         (True, "08:00", ["person.ana"], ["person.ana", "person.beto"], False))
        self.assertIn("nunca saem", self.fn["mudar_opcoes"]({"apagar_conversas_dias": 0, "casa": True, "resumo_para": []}, None))
        self.assertEqual(json.loads(self.fn["opcoes"]({}, None))["resumo_para"], [])
        # 1.159.0: o mesmo Outro da tela pela IA: qualquer número da faixa; fora dela, a resposta diz qual é, e nada muda
        self.assertEqual(self.fn["mudar_opcoes"]({"apagar_conversas_dias": 45, "recolher_minutos": 25}, None),
                         "Opções mudadas: as conversas paradas saem em 45 dias; a Conversa recolhe em 25 min na Tela cheia.")
        for args, erro in (({"apagar_conversas_dias": 3651}, "De 1 a 3650 dias, ou 0"), ({"apagar_conversas_dias": "45"}, "De 1 a 3650 dias"),
                           ({"recolher_minutos": 0}, "De 1 a 120 minutos"), ({"recolher_minutos": 121, "apagar_conversas_dias": 7}, "De 1 a 120 minutos")):
            with self.assertRaisesRegex(ValueError, erro):
                self.fn["mudar_opcoes"](args, None)
        o = json.loads(self.fn["opcoes"]({}, None))
        self.assertEqual((o["apagar_conversas_dias"], o["recolher_minutos"]), (45, 25))
        self.assertIn("saem em 1 dia.", self.fn["mudar_opcoes"]({"apagar_conversas_dias": 1}, None))
        p = S.MUDAR_OPCOES_F["entrada"]["properties"]
        self.assertEqual([(p[k]["type"], p[k]["minimum"], p[k]["maximum"]) for k in ("apagar_conversas_dias", "recolher_minutos")], [("integer", 0, 3650), ("integer", 1, 120)])
        for args, erro in (({}, "Nada a mudar"), ({"resumo_para": ["Zeca"]}, "não achei «Zeca»"), ({"resumo_para": "Ana"}, "uma lista"),
                           ({"horario_rondas": "08:15"}, "meia em meia"), ({"casa": "sim"}, "true ou false")):
            with self.assertRaisesRegex(ValueError, erro):
                self.fn["mudar_opcoes"](args, None)
        # 1.57.1: a chave do aviso das rondas no celular
        self.assertEqual(self.fn["mudar_opcoes"]({"aviso_das_rondas": True}, None), "Opções mudadas: o aviso das rondas no celular ligado.")
        self.assertTrue(json.loads(self.fn["opcoes"]({}, None))["aviso_das_rondas"])

    def test_etapas_prontas_e_ver_ronda(self):
        t = self.fn["etapas_prontas"]({}, None)
        self.assertIn("- casa.item_novo · InventarIA · Itens › Novo: «Chegou algum item novo?»", t)
        self.assertNotIn("CronologIA", t, "só as dos apps ligados")
        self.assertIn("(o app está desligado)", self.fn["etapas_prontas"]({"todas": True, "app": "cronologia"}, None))
        self.assertTrue(self.fn["etapas_prontas"]({"busca": "farmácia"}, None).startswith("1 etapas prontas"))
        self.assertEqual(self.fn["etapas_prontas"]({"busca": "nada disso"}, None), "Nenhuma etapa pronta com isso entre os apps ligados.")
        v = self.fn["ver_ronda"]({"ronda": "da casa"}, None)
        self.assertTrue(v.startswith("Ronda da casa (código casa; pronta; por cômodo; aviso a cada 30 dias):"), v)
        self.assertIn("8. item_novo · InventarIA · Itens › Novo: «Chegou algum item novo?»", v)
        with self.assertRaisesRegex(ValueError, "Não achei a ronda «da lua»"):
            self.fn["ver_ronda"]({"ronda": "da lua"}, None)

    def test_criar_mudar_e_apagar_uma_ronda(self):
        ed = self.fn["editar_ronda"]
        t = ed({"acao": "nova", "nome": "Ronda da manhã", "etapas": [{"etapa": "casa.feita"}, {"etapa": "compras.lista", "pergunta": "Falta café?"}],
                "avisar_dias": 7}, None)
        self.assertEqual(t, "Ronda criada: Ronda da manhã (2 etapas). Aviso: a cada 7 dias.")
        rid, r = S._achar_ronda("manhã")
        self.assertEqual(([e["id"] for e in r["etapas"]], r["etapas"][1]["pergunta"], S.ler_config()["ronda_prazos"][rid]), (["feita", "lista"], "Falta café?", 7))
        t = ed({"acao": "mudar", "ronda": "da manhã", "tirar": ["Concluir"], "adicionar": [{"etapa": "casa.farmacia"}],
                "mudar_etapas": [{"etapa": "lista", "pergunta": "Falta pão?"}], "nome": "Ronda cedo"}, None)
        self.assertEqual(t, "Ronda mudada: Ronda cedo (2 etapas).")
        v = self.fn["ver_ronda"]({"ronda": rid}, None)
        self.assertIn("criada por você", v)
        self.assertIn("1. lista · EconomIA · Lista › O que falta: «Falta pão?»", v)
        self.assertIn("2. farmacia · EconomIA · Compras › Farmácia", v)
        self.assertEqual(ed({"acao": "mudar", "ronda": rid, "avisar_dias": 0}, None), "Sem aviso.")
        for args, erro in (({"acao": "mudar", "ronda": rid}, "Nada a mudar"),
                           ({"acao": "mudar", "ronda": rid, "tirar": ["Voar"]}, "não tem a etapa «Voar»"),
                           ({"acao": "mudar", "ronda": rid, "mudar_etapas": [{"etapa": "casa.pet"}]}, "para pôr, use adicionar"),
                           ({"acao": "mudar", "ronda": rid, "adicionar": [{"etapa": "Novo"}]}, "Mais de uma etapa pronta se chama «Novo»"),
                           ({"acao": "mudar", "ronda": rid, "adicionar": [{"etapa": "casa.voar"}]}, "Não achei a etapa «casa.voar»"),
                           ({"acao": "mudar", "ronda": rid, "mudar_etapas": [{"etapa": "lista", "pergunta": "Falta pão"}]}, "pergunta"),
                           ({"acao": "voltar_ao_original", "ronda": rid}, "criada por você"),
                           ({"acao": "apagar", "ronda": "casa"}, "vem pronta"),
                           ({"acao": "voltar_ao_original", "ronda": "casa"}, "já está como veio"),
                           ({"acao": "nova", "nome": "X", "etapas": [{"etapa": "casa.feita"}]}, "nome")):
            with self.assertRaisesRegex(ValueError, erro):
                ed(args, None)
        self.assertEqual(ed({"acao": "apagar", "ronda": "Ronda cedo"}, None), "Ronda apagada: Ronda cedo.")
        self.assertNotIn(rid, S.rondas.RONDAS)
        # uma ronda pronta mudada volta ao original
        self.assertEqual(ed({"acao": "mudar", "ronda": "casa", "tirar": ["arrumar"]}, None), f"Ronda mudada: Ronda da casa ({len(S.rondas.PADRAO['casa']['etapas']) - 1} etapas).")
        self.assertIn("pronta, mudada por você", self.fn["ver_ronda"]({"ronda": "casa"}, None))
        with self.assertRaisesRegex(ValueError, "voltar_ao_original"):
            ed({"acao": "apagar", "ronda": "casa"}, None)
        self.assertEqual(ed({"acao": "voltar_ao_original", "ronda": "casa"}, None), "De volta ao original: Ronda da casa.")
        self.assertEqual(len(S.rondas.RONDAS["casa"]["etapas"]), len(S.rondas.PADRAO["casa"]["etapas"]))

    def test_fazer_backup(self):
        t = self.fn["fazer_backup"]({}, None)
        self.assertRegex(t, r"^Backup salvo em share/correria/backups/correria-.+\.zip\.$")
        self.assertIn(t.split("/")[-1][:-1], os.listdir(S.BACKUPS_DIR))
        with mock.patch.object(S.copias, "guardar", side_effect=OSError(28, "Sem espaço")):
            with self.assertRaisesRegex(ValueError, "Sem espaço"):
                self.fn["fazer_backup"]({}, None)


class TestOpcoes150(Base):
    """1.50.0 (o dono: "Tela cheia deve virar uma opção liga desliga"; "Rondas também"; "Por padrão desligado tela cheia e ronda";
    "ter opção de desligar a IA do CorrerIA e, claro, desativar o que não funcionar mais sem a IA")."""

    def setUp(self):
        super().setUp()
        self.casa()
        self.fn = dict((d["nome"], f) for d, f, *_ in S.FERR.proprias)

    def test_de_inicio_desligadas_e_a_casa_que_ja_usava(self):
        os.remove(S.CONFIG_ARQ)
        c = S.ler_config()
        self.assertEqual((c["cheia"], c["rondas_on"], c["ia_on"]), (False, False, True), "a Tela cheia e as Rondas desligadas; a IA ligada")
        e = S.estado()
        self.assertEqual((e["cheia"], e["ia_on"], e["rondas"]["ligado"], e["rondas"]["escolha"]), (False, True, False, False))
        S.migrar_opcoes()
        cru = S.ler_json(S.CONFIG_ARQ)
        self.assertEqual((cru["cheia"], cru["rondas_on"]), (False, False), "uma casa nova: desligadas")
        os.remove(S.CONFIG_ARQ)
        S.migrar_opcoes()
        self.assertFalse(os.path.exists(S.CONFIG_ARQ), "sem config, nada a migrar")
        # uma casa que já usava: mexeu no Recolher (a Tela cheia) e já fez uma ronda
        S.gravar_config({"recolher": 5})
        S.gravar_arquivo(S.RONDAS_ARQ, json.dumps({"historico": [{"ronda": "casa", "onde": "Sala", "em": "2026-11-20T10:00:00"}]}))
        S.migrar_opcoes()
        c = S.ler_config()
        self.assertEqual((c["cheia"], c["rondas_on"]), (True, True))
        S.salvar_config({"cheia": False})
        S.migrar_opcoes()
        self.assertFalse(S.ler_config()["cheia"], "uma vez só: a escolha de depois fica")
        os.remove(S.RONDAS_ARQ)
        S.gravar_config({"quadro": {"ligado": False}, "ronda_prazos": {"casa": 15}})
        S.migrar_opcoes()
        self.assertEqual((S.ler_config()["cheia"], S.ler_config()["rondas_on"]), (True, True), "o Quadro mexido e um aviso de ronda ligado")
        S.gravar_config({"ronda_dias": 0, "ronda_prazos": {}})
        S.migrar_opcoes()
        self.assertFalse(S.ler_config()["rondas_on"], "sem ronda feita nem aviso")
        with self.assertRaisesRegex(ValueError, "Ligado ou desligado"):
            S.salvar_config({"rondas_on": "sim"})

    def test_rondas_desligadas_somem_de_tudo(self):
        S.salvar_config({"rondas_on": False})
        st, r = self.j("/api/ronda", {"acao": "iniciar", "ronda": "casa", "onde": "Sala"})
        self.assertEqual((st, r["erro"]), (400, "As rondas estão desligadas: ligue em Mais › Configurações › Opções."))
        self.assertEqual(self.fn["rondas"]({}, None), S.RONDAS_DESLIGADAS)
        for nome, args in (("etapas_prontas", {}), ("ver_ronda", {"ronda": "casa"}), ("editar_ronda", {"acao": "apagar", "ronda": "casa"})):
            with self.assertRaisesRegex(ValueError, "As Rondas estão desligadas"):
                self.fn[nome](args, None)
        k = "wa:" + S.whatsapp.canonico("5547999990001")
        S.RONDAS_ATIVAS[k] = {"id": "casa", "i": 0, "etapas": [], "onde": "Sala", "em": time.time()}
        self.assertIsNone(S.ronda_whatsapp("5547999990001", {"nome": "Ana"}, "ronda"), "no WhatsApp, «ronda» segue para a IA")
        self.assertNotIn(k, S.RONDAS_ATIVAS)
        self.assertEqual(S.conferir_rondas(), [], "nenhuma ronda atrasada")
        self.assertIsNone(S.avisar_rondas(), "nenhum aviso")
        t = self.fn["mudar_opcoes"]({"rondas": True, "tela_cheia": True}, None)
        self.assertEqual(t, "Opções mudadas: a Tela cheia ligada; as Rondas ligadas.")
        o = json.loads(self.fn["opcoes"]({}, None))
        self.assertEqual((o["rondas"], o["tela_cheia"], o["usar_ia"]), (True, True, True))
        self.assertIn("os sensores desligados", self.fn["mudar_opcoes"]({"sensores": False}, None))

    def test_sem_a_ia(self):
        S.salvar_config({"ia_on": False})
        self.assertFalse(S.rondas_ligadas(), "as Rondas leem os apps com a IA")
        self.assertFalse(S.estado()["rondas"]["ligado"])
        st, r = self.j("/api/conversa", {"texto": "Oi"})
        self.assertEqual((st, r["erro"]), (400, S.IA_DESLIGADA))
        S.salvar_config({"resumo": True, "resumo_para": ["person.ana"]})
        with mock.patch.object(S, "TOKEN", "t"):
            self.assertIsNone(S.avisar_resumo(), "sem a IA, nenhum resumo")
        enviados = []
        with mock.patch.object(S, "enviar", lambda wa, de, pessoa, texto, app, botoes=None: enviados.append(texto)), \
                mock.patch.object(S, "responder_pergunta", lambda *a: self.fail("não pergunta à IA")):
            S.responder_texto(None, "5547999990001", {"nome": "Ana", "id": "person.ana"}, "Quanto gastei?")
        self.assertEqual(enviados, [S.IA_DESLIGADA], "no WhatsApp, a resposta diz que a IA está desligada")
        self.assertIn("A IA do CorrerIA está desligada", S.IA_DESLIGADA)
        self.assertFalse(json.loads(self.fn["opcoes"]({}, None))["usar_ia"])


class TestEtapas1117(unittest.TestCase):
    """1.117.0 (o dono, às etapas com o que entrou nos apps nesta semana: "Sim, faz"): o Procurar dos benefícios dos cartões e o O mês
    fecha na Ronda das finanças, o Simular carrinho na Ronda de compras e as Tarefas para apagar na Ronda do mês."""
    NOVAS = {"beneficios_cartoes": ("financas", "beneficios", ("gerencia_procurar_beneficios",)),
             "mes_fecha": ("financas", "previsao", ("gerencia_mes_fecha", "gerencia_previsao_mes")),
             "carrinho": ("compras", "roteiro", ("economia_carrinho",)),
             "apagar_tarefas": ("mes", "dia_fixo", ("resolvia_apagar_tarefas", "resolvia_tarefas"))}

    def test_onde_ficam_e_o_que_pedem(self):
        E = {e["id"]: e for e in rondas.MAIS["mais"]["etapas"]}
        P = {r: [e["id"] for e in v["etapas"]] for r, v in rondas.PADRAO.items()}
        for eid, (r, antes, precisa) in self.NOVAS.items():
            self.assertEqual(rondas.precisa_todas(E[eid]), precisa, eid)
            self.assertEqual(P[r][P[r].index(antes) + 1], eid, (eid, r))
            self.assertEqual(rondas.etapa_de(r, eid)["de"], f"mais.{eid}")
            p = E[eid]["pergunta"]
            self.assertEqual((p.count("?"), p.endswith("?"), "," in p, " ou " in p), (1, True, False, False), p)
            self.assertIn(precisa[0], E[eid]["depois"], "depois da resposta, a ferramenta que muda")
        # as que só perguntam (o pedido vem da etapa de antes, no mesmo grupo)
        self.assertIsNone(rondas.pedido("financas", "beneficios_cartoes", "", [], 9, 22))
        self.assertIsNone(rondas.pedido("compras", "carrinho", "", [], 11, 11))
        self.assertEqual((E["carrinho"]["grupo"], E["carrinho"]["se_tem"]), ("Onde comprar", True), "sem loja com preço, nem pergunta")
        self.assertEqual(E["beneficios_cartoes"]["grupo"], "Benefícios")
        self.assertNotIn("se_tem", E["beneficios_cartoes"], "sem benefício guardado é quando mais vale procurar")
        # as que leem
        self.assertIn("gerencia_previsao_mes", rondas.pedido("financas", "mes_fecha", "", [], 16, 22))
        self.assertIn("na_lista_ha_dias 90", rondas.pedido("mes", "apagar_tarefas", "", [], 15, 21))
        self.assertEqual(rondas.vazio("mes", "apagar_tarefas", 0), "Nenhuma tarefa parada há mais de três meses.")
        self.assertEqual(rondas.vazio("mes", "apagar_tarefas", 2), "2 tarefas paradas há mais de três meses no ResolvIA.")
        self.assertEqual(rondas.vazio("financas", "mes_fecha", 0), "Não consegui ver quando o mês do caixa fecha.")
        self.assertIn("resolvia_apagar_tarefas", rondas.contexto("mes", "apagar_tarefas", ""))
        # as de antes continuam no lugar
        self.assertEqual(P["financas"][P["financas"].index("beneficio_novo") + 1:][:3], ["metas", "gastos_mes", "fora_do_padrao"])
        self.assertEqual(P["mes"][P["mes"].index("repete") + 1:][:2], ["por_pessoa", "dia_fixo"])
