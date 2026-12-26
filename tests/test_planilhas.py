"""CorrerIA 1.169.0: as listas em planilhas do Google e os documentos (planilhas.py, planilhas_ler.py e documentos.py), contra um Google
de mentira que faz o batchUpdate inteiro ou não faz nada, e com os apps de uma casa inventada. O que a pessoa vê em cada planilha, o
nome que parece fórmula, as linhas que sobram, a planilha apagada, a queda no meio, a lista que vem cortada, o horário e as falhas."""
import copy
import json
import os
import threading
import unittest
from datetime import date, datetime

from tests.base import pasta_temp
from tests.google_falso import CID, COMPRAS, DESLIGADA, HOJE, ITENS, NOMES, SEGREDO, TAREFAS, GoogleFalso, casa_de_exemplo, erro
import apps as A
import documentos as D
import google_conta
import planilhas as P
import planilhas_ler as L


class AppsFalsos:
    """O apps.Apps de mentira: lista() e usar(), com as respostas da casa_de_exemplo."""

    def __init__(self):
        self.casa, self.chamadas, self.fora = casa_de_exemplo(), [], set()

    def lista(self):
        return [{"app": a, "nome": NOMES[a]} for a in self.casa]

    def usar(self, ap, nome, args, pessoa, cliente, maximo=0):
        assert maximo is None and cliente == "CorrerIA"  # a resposta inteira
        self.chamadas.append((ap["app"], nome, args))
        if ap["app"] in self.fora:
            raise A.SemResposta(f"O {ap['nome']} não respondeu agora.")
        r = self.casa[ap["app"]][nome]
        r = r(args) if callable(r) else r
        if isinstance(r, tuple):
            raise A.ErroFerramenta(r[1])
        return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)

    def todas(self):
        return [{"app": {"app": a}, "nome": n} for a, fs in self.casa.items() for n in fs]


class Base(unittest.TestCase):
    def setUp(self):
        self.g = GoogleFalso()
        self.addCleanup(self.g.fechar)
        pasta = pasta_temp(self)
        self.t, self.guardado, self.registro, self.ligado = [datetime(2026, 12, 25, 15, 0).timestamp()], {}, [], [True]
        self.apps = AppsFalsos()
        self.conta = google_conta.Conta(os.path.join(pasta, "google.json"), log=self.registro.append, agora=lambda: self.t[0], dormir=lambda s: None)
        self.p = P.Planilhas(self.conta, os.path.join(pasta, "planilhas_estado.json"), lambda: copy.deepcopy(self.guardado), self.guardar, lambda: self.apps,
                             log=self.registro.append, ligado=lambda: self.ligado[0], resumo=lambda agora: f"# Casa\n\nFeito em {agora:%d/%m}.\n\n- gastos: 10\n  - <b>x</b>",
                             agora=lambda: self.t[0], fuso="America/Sao_Paulo", fundo=lambda f: f())
        self.g.ligar(self.conta, self.p)
        self.conta.salvar_cliente(CID, SEGREDO)
        self.g.entrar(self.conta)

    def guardar(self, d):
        self.guardado = copy.deepcopy(d)

    def quando(self, *quando):
        self.t[0] = datetime(*quando).timestamp()

    def um(self, chave):
        """Como a tela vê uma lista, o resumo ou um bloco."""
        v = self.p.publico(self.apps.todas())
        return v["resumo"] if chave == "resumo" else next(x for x in v["listas"] + v["blocos"] if x["id"] == chave.replace("bloco:", ""))


class TestListas(Base):
    def test_lancamentos_uma_aba_por_mes(self):
        self.p.escolher("lancamentos", True)
        pl = self.g.planilha("Casa — Lançamentos")
        self.assertEqual((pl.titulos(), pl.locale, pl.fuso), (["Novembro 2026", "Dezembro 2026"], "pt_BR", "America/Sao_Paulo"))
        self.assertEqual(pl.ver("Novembro 2026")[1][:7], ["08/11/2026", "Mercado Sol", "Gasto", "Mercado", "Banco Lua · Ana", "R$ 245,90", "Pago"])
        dez = pl.ver("Dezembro 2026")
        self.assertEqual(dez[0], ["Data", "Descrição", "Tipo", "Categoria", "Conta", "Valor", "Situação", "Data no caixa", "Parcela", "Fixo", "Observação"])
        self.assertEqual([x[1] for x in dez[1:]], ["Aluguel", "=SOMA(A1:A9)", "Conta de telefone", "Internet"])  # do dia 1 ao 31
        self.assertEqual(dez[2][10], "+ um nome que parece fórmula")
        self.assertEqual(dez[3][5:9], ["R$ 89,90", "A pagar", "10/01/2027", "1/2"])
        self.assertEqual((dez[1][9], dez[4][9], dez[1][7]), ("Sim", "Ainda não lançado", "05/12/2026"))
        aba = pl.abas[202612]
        self.assertEqual((aba["frozenRowCount"], aba["celulas"][0, 0]["negrito"], aba["larguras"][1]), (1, True, 260))
        # o link já vai na aba do mês de hoje, e uma planilha é um batchUpdate só
        u = self.um("lancamentos")
        self.assertEqual((u["on"], u["erro"], u["espera"], u["abrir"]), (True, "", False, "https://docs.google.com/spreadsheets/d/arquivo-inventado-1/edit#gid=202612"))
        self.assertEqual(len(self.g.pedidos_a(":batchUpdate")), 1)
        self.assertTrue(u["em"].startswith("2026-12-25T15:00"))

    def test_todas_as_outras(self):
        for x in ("investimentos", "itens", "compras", "tarefas", "agenda"):
            self.p.escolher(x, True)
        inv = self.g.planilha("Casa — Investimentos").ver("Investimentos")
        self.assertEqual(inv[1], ["Reserva", "Banco Lua", "CDB", "Meu", "R$ 10.250,33", "R$ 10.000,00", "01/10/2026", "110% do CDI", "Diária", "15/01/2028", "", "", "", ""])
        self.assertEqual(inv[2][2:4] + inv[2][10:], ["Ações/FII", "Carla", "SOLA3", 10, "R$ 90,00", "ver com a Carla"])
        itens = self.g.planilha("Casa — Itens").ver("Itens da casa")
        self.assertEqual([x[1] for x in itens[1:]], ["Sofá", "Cadeira", "Furadeira"])  # sem o consumível
        self.assertEqual(itens[1][5:9], [1, "R$ 2.100,00", "R$ 3.000,00", "01/05/2027"])
        self.assertEqual(itens[2][3:8] + itens[2][11:], ["Janela", "Móveis", 4, "R$ 800,00", "R$ 800,00", "Sim", "R$ 500,00"])
        self.assertEqual(itens[3][6:11], ["", "", "", "Beto", "01/12/2026"])  # sem valor, em branco
        compras = self.g.planilha("Casa — Lista de compras").ver("Lista de compras")
        self.assertEqual(compras[1], ["Leite integral", 2, "Semanal e Mensal", "Mercado Sol (Centro)", "R$ 5,49", "24/12/2026", "1 L", "R$ 5,49 por litro",
                                      "Mercado Lua R$ 6,00, Atacado (Vila) R$ 7,00", 3, "20/12/2026", 7])
        self.assertEqual((compras[2][:6], compras[3][6:]), (["Kit: arroz e feijão", 1, "", "", "", ""], ["500 g", "R$ 37,80 por kg", "", 1, "01/12/2026", ""]))
        tarefas = self.g.planilha("Casa — Tarefas").ver("Tarefas")
        self.assertEqual(tarefas[1], ["Trocar a lâmpada", "Casa", "26/12/2026", "09:30", "", "Toda semana", "Sala, Cozinha", "", 5, ""])
        self.assertEqual((tarefas[2][2:5], tarefas[2][9], tarefas[3][0]), (["20/12/2026", "", "Sim"], "Telefone: •••", "@fazer a lista"))
        agenda = self.g.planilha("Casa — Agenda").ver("Próximos 30 dias")
        self.assertEqual([x[3] for x in agenda[1:]], ["Dentista", "Conta de luz", "Viagem"])  # sem a rotina e o remédio
        self.assertEqual(agenda[1][:8], ["26/12/2026", "15:00", "16:00", "Dentista", "", "Beto", "Pessoal", "Rua do Sol, 10"])
        self.assertEqual((agenda[2][8], agenda[3][4], agenda[3][10]), ("R$ 210,40", "02/01/2027", "IMEI do celular: •••"))
        self.assertEqual(len(self.g.arquivos), 5)

    def test_as_linhas_que_sobraram_saem_e_as_abas_da_pessoa_ficam(self):
        self.p.escolher("tarefas", True)
        pl = self.g.planilha("Casa — Tarefas")
        pl.abas[77] = {"title": "Minhas contas", "rowCount": 5, "columnCount": 3, "frozenRowCount": 0, "celulas": {(0, 0): {"valor": "minha"}}, "larguras": {}}
        pl.ordem.insert(0, 77)
        pl.abas[1]["title"] = "A fazer"  # a pessoa mudou o nome e a largura, e escreveu ao lado
        pl.abas[1]["larguras"][0] = 99
        pl.abas[1]["columnCount"] = 12
        pl.abas[1]["celulas"][1, 11] = {"valor": "minha nota"}
        self.apps.casa["resolvia"]["tarefas"] = {"encontradas": 1, "mostrando": 1, "tarefas": [TAREFAS[2]]}
        self.p.pedir()
        pl = self.g.planilha("Casa — Tarefas")
        v = pl.ver("A fazer")
        self.assertEqual([v[1][0], v[1][11]], ["@fazer a lista", "minha nota"])
        self.assertEqual(len([k for k, c in pl.abas[1]["celulas"].items() if k[0] > 1 and "valor" in c]), 0)
        self.assertEqual((pl.titulos(), pl.ver("Minhas contas"), pl.abas[1]["larguras"][0]), (["Minhas contas", "A fazer"], [["minha"]], 99))
        self.assertEqual(len(self.g.arquivos), 1)
        # com mais linhas do que a aba tem, ela cresce
        self.apps.casa["resolvia"]["tarefas"] = {"encontradas": 40, "mostrando": 40, "tarefas": [dict(TAREFAS[2], texto=f"t{i}") for i in range(40)]}
        self.p.pedir()
        self.assertEqual((len(self.g.planilha("Casa — Tarefas").ver("A fazer")), self.g.planilha("Casa — Tarefas").abas[1]["rowCount"]), (41, 41))
        # a lista vazia: só os títulos
        self.apps.casa["resolvia"]["tarefas"] = {"encontradas": 0, "mostrando": 0, "tarefas": []}
        self.p.pedir()
        self.assertEqual([x for x in self.g.planilha("Casa — Tarefas").ver("A fazer")[1:] if any(x[:10])], [])

    def test_a_aba_apagada_volta_e_o_nome_que_a_pessoa_ja_usa(self):
        self.p.escolher("tarefas", True)
        pl = self.g.planilha("Casa — Tarefas")
        pl._addSheet({"properties": {"sheetId": 5, "title": "TAREFAS (correria)", "index": 0, "gridProperties": {"rowCount": 2, "columnCount": 1, "frozenRowCount": 0}}})
        pl._deleteSheet({"sheetId": 1})
        pl.abas[5]["title"] = "tarefas"
        self.p.pedir()
        self.assertEqual(self.g.planilha("Casa — Tarefas").titulos(), ["Tarefas (CorrerIA)", "tarefas"])
        self.assertEqual(P._livre("Tarefas", {"tarefas", "tarefas (correria)"}), "Tarefas (CorrerIA 2)")

    def test_a_virada_do_ano(self):
        self.p.escolher("lancamentos", True)
        jan = [{"id": "x", "data": "2027-01-03", "tipo": "gasto", "descricao": "Pão", "valor": 9}, {"id": "y", "data": "2027-03-03", "tipo": "desconto", "descricao": "INSS", "valor": 9, "de": "Salário"},
               {"id": "z", "data": "2026-12-31", "tipo": "gasto", "descricao": "Gelo", "valor": 5}]
        self.apps.casa["gerencia"]["lancamentos"] = lambda a: {"encontrados": 1, "mostrando": 1, "lancamentos": [x for x in jan if a["de"] <= x["data"] <= a["ate"]]}
        self.quando(2027, 2, 1, 9, 0)
        self.p.pedir()
        pl = self.g.planilha("Casa — Lançamentos")
        # o ano novo na frente, de janeiro a dezembro; fevereiro, o mês de hoje, mesmo vazio; novembro ficou vazio, e a aba dele só com os títulos
        self.assertEqual(pl.titulos(), ["Janeiro 2027", "Fevereiro 2027", "Março 2027", "Novembro 2026", "Dezembro 2026"])
        self.assertEqual([len(pl.ver(x)) for x in pl.titulos()], [2, 1, 2, 1, 2])
        self.assertEqual((pl.ver("Dezembro 2026")[1][1], pl.ver("Março 2027")[1][10]), ("Gelo", "De Salário"))
        self.assertTrue(self.um("lancamentos")["abrir"].endswith("#gid=202702"))
        self.assertEqual(L.meses_do_ano(date(2027, 1, 5))[:4], [(2026, 10), (2026, 11), (2026, 12), (2027, 1)])
        self.assertEqual(len(L.meses_do_ano(date(2026, 12, 25))), 12)


class TestCortadas(Base):
    """A ferramenta manda até um tanto por vez: a leitura vai por pedaços, confere a soma, e sem uma linha nada é gravado."""

    def ler(self, lista, app, nome, f):
        self.apps.casa[app][nome] = f
        return L.POR_ID[lista].ler(self.p._usar(app), HOJE)

    def nao(self, trecho, *a, depois=False):
        with self.assertRaises(L.ErroLista) as e:
            self.ler(*a)
        self.assertIn(trecho, str(e.exception))
        self.assertEqual(e.exception.depois, depois)
        return e.exception.passo

    def test_um_mes_grande_vai_por_metades(self):
        ls = [{"id": f"d{d}-{i}", "data": f"2026-12-{d:02d}", "descricao": f"{d}-{i}", "valor": 1} for d in range(1, 32) for i in range(40)]

        def f(a):
            v = [x for x in ls if a["de"] <= x["data"] <= a["ate"]]
            return {"encontrados": len(v), "mostrando": min(300, len(v)), "lancamentos": v[:300]}
        dez = self.ler("lancamentos", "gerencia", "lancamentos", f)[-1]
        self.assertEqual((dez.titulo, len(dez.linhas), len({x[1] for x in dez.linhas})), ("Dezembro 2026", 1240, 1240))
        self.nao("O dia 22/12/2025 passou do que dá", "lancamentos", "gerencia", "lancamentos", lambda a: {"encontrados": 2000, "mostrando": 1000, "lancamentos": []})

    def test_os_itens_por_comodo_e_por_categoria(self):
        ls = [dict(ITENS[0], id=f"i{n}", nome=f"Item {n}", comodo="Sala" if n < 30 else "Cozinha", categoria="Móveis" if n % 2 else "Outros") for n in range(40)] + [dict(ITENS[0], id="carro", comodo="Bens")]

        def f(a, corte=20):
            v = [x for x in ls if a.get("comodo") in (None, x["comodo"]) and a.get("categoria") in (None, x["categoria"])]
            return {"encontrados": len(v), "mostrando": min(corte, len(v)), "itens": v[:corte]}
        self.apps.casa["inventario"]["resumo"] = {"comodos": [{"id": "Sala", "nome": "Sala"}, {"id": "Cozinha", "nome": "Cozinha"}, {"nome": "sem id"}], "bens": {"id": "Bens"},
                                                  "categorias": [{"id": "Móveis"}, {"id": "Outros"}]}
        self.assertEqual(len(self.ler("itens", "inventario", "buscar_itens", f)[0].linhas), 41)
        self.nao("O cômodo Sala passou do que dá", "itens", "inventario", "buscar_itens", lambda a: f(a, 10))
        self.apps.casa["inventario"]["resumo"] = {"comodos": [{"id": "Sala", "nome": "Sala"}]}  # sem as categorias, não dá para partir
        self.nao("O cômodo Sala passou do que dá", "itens", "inventario", "buscar_itens", f)

    def test_as_tarefas_por_lista(self):
        ls = [dict(TAREFAS[2], id=f"t{n}", lista="casa" if n < 30 else "mercado", **({"prazo": "2026-12-26"} if n % 2 else {})) for n in range(40)]

        def f(a, corte=20):
            v = [x for x in ls if a.get("lista") in (None, x["lista"]) and (not a.get("quando") or bool(x.get("prazo")) == (a["quando"] == "com_prazo"))]
            return {"encontradas": len(v), "mostrando": min(corte, len(v)), "tarefas": v[:corte]}
        self.assertEqual(len(self.ler("tarefas", "resolvia", "tarefas", f)[0].linhas), 40)
        self.nao("A lista Casa passou do que dá", "tarefas", "resolvia", "tarefas", lambda a: f(a, 10))
        self.nao("mudou no meio da leitura", "tarefas", "resolvia", "tarefas", lambda a: dict(f(a), encontradas=99) if not a.get("lista") else f(a), depois=True)
        self.apps.casa["resolvia"]["resumo"] = {"listas": [{"id": "todoist", "nome": "Todoist", "indisponivel": True}]}
        self.assertEqual(self.nao("não conseguiu ler a lista Todoist", "tarefas", "resolvia", "tarefas", f, depois=True), L.SEM_LISTA)

    def test_uma_lista_que_caiu_entre_as_leituras(self):
        """O ResolvIA diz quais listas não responderam: sem elas, a planilha fica como estava, na leitura inteira e na por lista."""
        for fora in (["Casa"], "Casa"):
            self.nao("O ResolvIA não conseguiu ler a lista Casa. A planilha fica como estava.", "tarefas", "resolvia", "tarefas",
                     {"encontradas": 1, "mostrando": 1, "tarefas": TAREFAS[:1], "listas_sem_resposta": fora}, depois=True)
        self.nao("a lista Casa", "tarefas", "resolvia", "tarefas",
                 lambda a: {"encontradas": 2, "mostrando": 1, "tarefas": TAREFAS[:1], **({"listas_sem_resposta": ["Casa"]} if a.get("lista") else {})}, depois=True)

    def test_a_agenda_por_metades_e_o_calendario_que_nao_respondeu(self):
        ls = [{"id": f"e{d}-{i}", "titulo": f"{d}-{i}", "data": f"2027-01-{d:02d}", "dia_todo": True} for d in range(1, 21) for i in range(9)] + [
            {"id": "longo", "titulo": "Férias", "data": "2026-12-30", "ate": "2027-01-20", "dia_todo": True}]

        def f(a):
            v = [x for x in ls if x["data"] <= a["ate"] and x.get("ate", x["data"]) >= a["de"]]
            return {"encontrados": len(v), "mostrando": min(50, len(v)), "eventos": v[:50]}
        linhas = self.ler("agenda", "cronologia", "agenda", f)[0].linhas
        self.assertEqual((len(linhas), linhas[0][3]), (181, "Férias"))  # o que passa de um pedaço para o outro aparece uma vez
        self.nao("O dia 25/12/2026 passou", "agenda", "cronologia", "agenda", lambda a: {"encontrados": 9, "mostrando": 1, "eventos": []})
        for fora in (["Trabalho"], [{"nome": "Trabalho"}], "Trabalho"):
            self.nao("O calendário Trabalho não respondeu", "agenda", "cronologia", "agenda", lambda a, x=fora: dict(f(a), calendarios_sem_resposta=x), depois=True)

    def test_a_agenda_sem_um_calendario(self):
        """O calendário fora do ar no Home Assistant sai calado da resposta do CronologIA: sem ele, a planilha fica como estava."""
        pessoal, casa = self.apps.casa["cronologia"]["calendarios"]["calendarios"]
        self.p.escolher("agenda", True)
        pl = self.g.planilha("Casa — Agenda")
        antes = pl.ver("Próximos 30 dias")
        self.apps.casa["cronologia"]["agenda"] = {"encontrados": 0, "mostrando": 0, "eventos": []}
        nao_leu = "O CronologIA ainda não leu os calendários. A planilha fica como estava."
        for r, frase in (({"calendarios": [dict(pessoal, fora_do_ar=True), casa]}, "O calendário Pessoal não respondeu. A planilha fica como estava. Se o calendário não existe mais, oculte no CronologIA, em Mais › Calendários."),
                         ("Nenhum calendário no Home Assistant.", nao_leu), ({"calendarios": 3}, nao_leu), ({"calendarios": []}, nao_leu)):
            self.apps.casa["cronologia"]["calendarios"] = r
            self.p.pedir(["agenda"])
            self.assertEqual((self.um("agenda")["erro"], self.um("agenda")["espera"], pl.ver("Próximos 30 dias")), (frase, True, antes), r)
        self.apps.casa["cronologia"]["calendarios"] = (400, "As ferramentas estão desligadas no CronologIA.")  # a recusa diz o que o app disse
        self.p.pedir(["agenda"])
        self.assertEqual((self.um("agenda")["erro"], self.um("agenda")["espera"]),
                         ("O CronologIA recusou: As ferramentas estão desligadas no CronologIA. Toque em Atualizar agora para tentar de novo. Se continuar, desmarque a lista.", False))
        # escondido no CronologIA, o calendário fora do ar não faz falta
        self.apps.casa["cronologia"]["calendarios"] = {"calendarios": [dict(pessoal, fora_do_ar=True, oculto=True), dict(casa, oculto=True)]}
        self.p.pedir(["agenda"])
        self.assertEqual((self.um("agenda")["erro"], len(pl.ver("Próximos 30 dias"))), ("", 1))

    def test_as_tarefas_antes_de_o_resolvia_ler_as_listas(self):
        self.p.escolher("tarefas", True)
        antes = self.g.planilha("Casa — Tarefas").ver("Tarefas")
        self.apps.casa["resolvia"] = {"resumo": {"listas": []}, "tarefas": {"encontradas": 0, "mostrando": 0, "tarefas": []}}
        self.p.pedir(["tarefas"])
        self.assertEqual((self.um("tarefas")["erro"], self.um("tarefas")["espera"], self.g.planilha("Casa — Tarefas").ver("Tarefas")),
                         ("O ResolvIA ainda não leu as listas. A planilha fica como estava.", True, antes))

    def test_o_fixo_que_o_dia_util_leva_para_o_outro_mes(self):
        """O GerencIA só acha um fixo no período do mês dele: o aluguel de 1/1, adiantado para 31/12, só vem em quem pede janeiro."""
        def f(a):
            v = [{"id": "f1", "data": "2026-12-31", "descricao": "Aluguel", "valor": 1000}] if a["de"] <= "2027-01-01" <= a["ate"] else []
            return {"encontrados": len(v), "mostrando": len(v), "lancamentos": v}
        self.assertEqual([(x.titulo, [y[1] for y in x.linhas]) for x in self.ler("lancamentos", "gerencia", "lancamentos", f) if x.linhas], [("Dezembro 2026", ["Aluguel"])])

    def test_o_preco_de_uma_busca_de_antes(self):
        """EconomIA 1.153.0: o preço que não veio na última busca diz o dia dele, sem o ano."""
        texto = "Lista de compras (1 itens). Preços da última busca, de 22/12/2026.\n- Leite integral: mais barato no Mercado Sol, R$ 5,49{}; comprado 2 vezes, a última em 20/12/2026, a cada 7 dias"
        for resto, dia, tam, medida, outras in (
                (", visto em 21/12 (Mercado Lua R$ 6,00), 1 L", date(2026, 12, 21), "1 L", "", "Mercado Lua R$ 6,00"),
                (", visto em 21/12, 2 L (R$ 2,75 por litro)", date(2026, 12, 21), "2 L", "R$ 2,75 por litro", ""),
                (", visto em 21/12", date(2026, 12, 21), "", "", ""),
                (", visto em 23/12, 1 L", date(2026, 12, 23), "1 L", "", ""),  # o Buscar de um item só, depois da busca de todos
                (", visto em 30/12, 1 L", date(2025, 12, 30), "1 L", "", ""),
                (" (Mercado Lua R$ 6,00 visto em 21/12, Atacado (Vila) R$ 7,00), 500 ml (R$ 10,98 por litro)", date(2026, 12, 22), "500 ml", "R$ 10,98 por litro",
                 "Mercado Lua R$ 6,00 visto em 21/12, Atacado (Vila) R$ 7,00")):
            linha = self.ler("compras", "economia", "lista", texto.format(resto))[0].linhas[0]
            self.assertEqual(linha[3:9], ["Mercado Sol", 5.49, dia, tam, medida, outras], resto)

    def test_a_nota_que_o_app_cortou(self):
        """O app corta a nota em 300 letras, como o JavaScript conta (um emoji vale 2): a planilha põe «…», e a metade do emoji sai."""
        cortada, meio = "🎂" + "x" * 298, "x" * 299 + "\ud83c"
        self.apps.casa["resolvia"]["tarefas"] = lambda a: {"encontradas": 3, "mostrando": 3, "tarefas": [dict(TAREFAS[2], id=str(i), notas=n) for i, n in enumerate((cortada, meio, "curta 🎂"))]}
        self.p.escolher("tarefas", True)
        self.assertEqual(self.um("tarefas")["erro"], "")
        self.assertEqual(sorted(x[9] for x in self.g.planilha("Casa — Tarefas").ver("Tarefas")[1:]), sorted([cortada + "…", "x" * 299 + "…", "curta 🎂"]))
        self.apps.casa["cronologia"]["agenda"] = {"encontrados": 1, "mostrando": 1, "eventos": [
            {"id": "e1", "titulo": "Festa", "data": "2026-12-26", "dia_todo": True, "notas": meio, "local": "Rua " + "y" * 196}]}
        self.p.escolher("agenda", True)
        linha = self.g.planilha("Casa — Agenda").ver("Próximos 30 dias")[1]
        self.assertEqual((self.um("agenda")["erro"], linha[7], linha[10]), ("", "Rua " + "y" * 196 + "…", "x" * 299 + "…"))

    def test_a_lista_de_compras_que_nao_bate(self):
        for t in (COMPRAS.replace("(3 itens)", "(4 itens)"), "outra coisa", COMPRAS.replace("R$ 5,49 (Mercado Lua", "caro (Mercado Lua"), ""):
            self.nao("não entendi", "compras", "economia", "lista", t, depois=True)
        self.assertEqual(self.ler("compras", "economia", "lista", "A lista de compras está vazia.")[0].linhas, [])

    def test_a_resposta_que_nao_e_a_de_sempre(self):
        for r in ("texto", {"investimentos": "x"}, ["x"]):
            self.nao("não entendi", "investimentos", "gerencia", "investimentos", r, depois=True)

    def test_sem_a_lista_inteira_nada_e_gravado(self):
        self.p.escolher("tarefas", True)
        antes = self.g.planilha("Casa — Tarefas").ver("Tarefas")
        self.apps.casa["resolvia"]["tarefas"] = lambda a: {"encontradas": 9999, "mostrando": 1, "tarefas": TAREFAS[:1]}
        n = len(self.g.pedidos)
        self.p.pedir()
        u = self.um("tarefas")
        self.assertIn("passou do que dá para ler de uma vez. A planilha fica como estava. Para tirar este aviso, desmarque a lista.", u["erro"])
        self.assertEqual((u["espera"], bool(u["abrir"]), len(self.g.pedidos)), (False, True, n))
        self.assertEqual(self.g.planilha("Casa — Tarefas").ver("Tarefas"), antes)


class TestNoGoogle(Base):
    def test_a_planilha_apagada_ou_na_lixeira_vira_outra_e_a_tela_diz(self):
        self.p.escolher("tarefas", True)
        self.assertFalse(self.um("tarefas")["nova"])
        self.g.arquivos["arquivo-inventado-1"]["trashed"] = True
        self.p.pedir()
        u = self.um("tarefas")
        self.assertEqual((u["nova"], "arquivo-inventado-2" in u["abrir"], u["erro"]), (True, True, ""))
        self.g.arquivos.pop("arquivo-inventado-2")
        self.g.arquivos["outra-coisa-da-casa"] = {"marca": "x", "trashed": False, "name": "x"}
        self.p.pedir()
        self.assertIn("arquivo-inventado-3", self.um("tarefas")["abrir"])
        self.t[0] += 8 * 86400
        self.assertFalse(self.um("tarefas")["nova"])  # uma semana depois, a frase sai

    def test_a_queda_no_meio_nao_cria_duas(self):
        self.g.perder = 1  # o Google criou, e a resposta não chegou
        self.p.escolher("tarefas", True)
        u = self.um("tarefas")
        self.assertEqual((u["erro"], u["espera"], u["abrir"]), ("O Google não respondeu agora.", True, ""))
        self.p.rodada()
        self.assertEqual(len(self.g.arquivos), 1)
        self.t[0] += 5 * 60
        self.p.rodada()
        u = self.um("tarefas")
        self.assertEqual((u["erro"], u["espera"], len(self.g.arquivos), u["nova"]), ("", False, 1, False))
        self.assertEqual(self.g.planilha("Casa — Tarefas").titulos(), ["Tarefas"])
        # criou, e a gravação não foi aceita: a próxima vez continua na mesma
        self.g.erros = [(200, {"id": "a", "trashed": False}), (200, {"sheets": []}), (400, {})]
        self.p.pedir()
        self.assertEqual(self.um("tarefas")["erro"], "O Google recusou (400). Toque em Atualizar agora para tentar de novo.")
        self.p.pedir()
        self.assertEqual((self.um("tarefas")["erro"], len(self.g.arquivos)), ("", 1))

    def test_o_que_o_google_responde_pela_metade(self):
        self.g.erros = [(200, {"files": ["x", {}]}), (200, {})]
        self.p.escolher("tarefas", True)
        self.assertEqual((self.um("tarefas")["erro"], self.um("tarefas")["espera"]), ("O Google não respondeu direito agora.", True))

    def test_a_api_desligada_leva_ao_lugar_certo(self):
        self.g.erros = [(200, {"files": []}), (200, {"id": "nova-de-mentira"}), (403, DESLIGADA)]
        self.p.escolher("tarefas", True)
        u = self.um("tarefas")
        self.assertEqual(u["erro"], "Falta ativar a API do Google Planilhas. Depois de ativar, espere alguns minutos e toque em Atualizar agora.")
        self.assertEqual((u["link"][0], u["link"][1].split("=")[1], u["espera"]), ("Ativar a API", "sheets.googleapis.com", False))

    def test_o_login_que_venceu_para_tudo_e_volta_sozinho(self):
        self.p.escolher("tarefas", True)
        self.p.escolher("compras", True)
        self.quando(2026, 12, 26, 6, 0)
        self.g.refresh = "outro"
        self.p.rodada()  # marca a primeira volta
        self.quando(2026, 12, 27, 6, 0)
        self.p.rodada()
        v = self.p.publico(self.apps.todas())
        self.assertEqual((v["conta"]["vencido"], v["conta"]["conectado"]), (google_conta.VENCEU, False))
        self.assertEqual([(x["erro"], x["espera"]) for x in v["listas"] if x["on"]], [("", True), ("", True)])
        n = len(self.g.pedidos)
        for _ in range(3):
            self.t[0] += 60
            self.p.rodada()
        self.p.pedir()
        self.assertEqual(len(self.g.pedidos), n)
        self.g.refresh = "rt-inventado-2"
        self.g.entrar(self.conta)
        self.p.pedir()
        v = self.p.publico(self.apps.todas())
        self.assertEqual([(x["erro"], x["espera"], x["em"][:16]) for x in v["listas"] if x["on"]], [("", False, "2026-12-27T06:03")] * 2)
        self.assertEqual(len(self.g.arquivos), 2)

    def test_outra_conta_e_outra_casa(self):
        self.p.escolher("tarefas", True)
        casa = self.guardado["casa"]
        self.conta.sair()
        self.g.sub, self.g.email = "2002", "beto.inventado@exemplo.com"
        self.g.entrar(self.conta)
        self.assertEqual(self.um("tarefas")["em"], "")  # a outra conta começa do nada
        self.g.arquivos["arquivo-inventado-1"]["marca"] = "da outra conta"
        self.p.pedir()
        self.assertEqual((len(self.g.arquivos), self.um("tarefas")["nova"]), (2, False))
        # um backup trazido para outro computador: a mesma casa acha a mesma planilha pela marca
        os.remove(self.p.estado_arq)
        self.p.pedir()
        self.assertEqual((len(self.g.arquivos), self.guardado["casa"]), (2, casa))
        self.guardado["casa"] = "outracasa"
        self.assertEqual(self.um("tarefas")["em"], "")


class TestDocumentos(Base):
    def test_o_resumo_do_mes_um_documento_por_mes(self):
        self.p.escolher("resumo", True)
        d = self.g.achar("Casa — Resumo de novembro de 2026")
        self.assertIn("<h1>Casa</h1><p>Feito em 25/12.</p><ul><li>gastos: 10<ul><li>&lt;b&gt;x&lt;/b&gt;</li></ul></li></ul>", d["html"])
        self.assertEqual(self.um("resumo")["abrir"], "https://docs.google.com/document/d/arquivo-inventado-1/edit")
        self.p.rodada()
        self.quando(2026, 12, 26, 7, 0)
        self.p.rodada()
        self.assertEqual((d["trocas"], len(self.g.arquivos)), (0, 1))  # no mês, ele não é refeito sozinho
        self.p.pedir(["resumo"])
        self.assertEqual((d["trocas"], len(self.g.arquivos)), (1, 1))  # a pessoa pediu: o mesmo documento
        self.quando(2027, 1, 1, 6, 0)
        self.p.rodada()
        self.assertEqual([a["name"] for a in self.g.arquivos.values()], ["Casa — Resumo de novembro de 2026", "Casa — Resumo de dezembro de 2026"])
        self.assertFalse(self.um("resumo")["nova"])

    def test_um_bloco_do_memoria(self):
        self.assertEqual(self.p.blocos(), [{"id": "b1", "nome": "Mercado", "folhas": 2}, {"id": "b2", "nome": "Receitas da Carla <3", "folhas": 1}])
        self.p.escolher("bloco:b1", True, "  Mercado  ")
        d = self.g.achar("Casa — Mercado")
        self.assertIn("<title>Mercado</title>", d["html"])
        self.assertIn("<h1>Mercado</h1><h2>Compras do mês</h2><p>☐ leite</p><p>☑ <b>pão</b></p><p>Ver <a href=\"https://exemplo.com/a?x=1&amp;y=2\">a receita</a></p>", d["html"])
        self.assertIn("<p>O preço é &lt; 10 &amp; &gt; 5</p><p>Telefone do João: •••</p>", d["html"])
        self.p.escolher("bloco:b2", True, "Outro nome")
        self.assertEqual([b["nome"] for b in self.p.publico([])["blocos"]], ["Mercado", "Receitas da Carla <3"])  # o nome de agora
        self.assertIn('<span style="color:#0b67a8">Farinha</span> e <span style="font-size:15pt">ovos</span>', self.g.achar("Casa — Receitas da Carla <3")["html"])

    def test_o_telefone_e_a_metade_de_um_emoji_nao_vao(self):
        """No nome do bloco, que vira o do arquivo e o título, e no Resumo do mês."""
        ler = self.apps.casa["memoria"]["ler_bloco"]
        self.apps.casa["memoria"]["ler_bloco"] = lambda a: dict(ler(a), nome="Marceneiro (11) 9 8888-7777 \ud83c")
        self.p.escolher("bloco:b1", True, "Marceneiro")
        self.assertEqual(self.um("bloco:b1")["erro"], "")
        d = self.g.achar("Casa — Marceneiro •••")
        self.assertIn("<title>Marceneiro •••</title>", d["html"])
        self.p.resumo = lambda agora: "# Casa\n\n- Dentista (11) 98888-7777 em 29/12 às 15:00 \ud83c"
        self.p.escolher("resumo", True)
        self.assertIn("<li>Dentista ••• em 29/12 às 15:00 </li>", self.g.achar("Casa — Resumo de novembro de 2026")["html"])

    def test_o_documento_so_muda_quando_o_texto_muda(self):
        self.p.escolher("bloco:b1", True, "Mercado")
        d = self.g.achar("Casa — Mercado")
        self.p.rodada()
        self.quando(2026, 12, 26, 6, 0)
        self.p.rodada()
        self.assertEqual((d["trocas"], self.um("bloco:b1")["em"][:10]), (0, "2026-12-26"))
        self.apps.casa["memoria"]["ler_bloco"] = {"id": "b1", "nome": "Feira", "folhas_no_bloco": 0, "folhas": []}
        self.quando(2026, 12, 27, 6, 0)
        self.p.rodada()
        self.assertEqual(d["trocas"], 1)
        self.assertIn("<h1>Feira</h1><p>O bloco está vazio.</p>", d["html"])
        d["trashed"] = True
        self.p.pedir()
        self.assertEqual((self.um("bloco:b1")["nova"], self.g.achar("Casa — Feira")["trocas"]), (True, 0))
        self.apps.casa["memoria"]["ler_bloco"] = lambda a: (400, "Bloco não encontrado.")
        self.p.pedir()
        self.assertEqual((self.um("bloco:b1")["erro"], self.um("bloco:b1")["espera"]), ("O MemorIA recusou: Bloco não encontrado. Toque em Atualizar agora para tentar de novo. Se continuar, desmarque o bloco.", False))

    def test_um_bloco_grande_le_as_folhas_que_faltam(self):
        folhas = {n: f"Folha {n}\n" + "x" * 10 for n in range(1, 6)}
        pedidas = []

        def ler_folha(a):
            pedidas.append(a)
            n = a.get("numero") or int(a["folha"][1:])
            return {"id": f"f{n}", "bloco_id": "b1", "n": n, "texto": folhas[n]}
        self.apps.casa["memoria"]["ler_folha"] = ler_folha
        self.apps.casa["memoria"]["ler_bloco"] = {"id": "b1", "nome": "Mercado", "folhas_no_bloco": 5, "folhas": [
            {"n": 3, "id": "f3", "titulo": "Folha 3"}, {"n": 4, "id": "f4", "texto": "Folha 4… (continua: leia com memoria_ler_folha)"}, {"n": 5, "id": "f5", "texto": folhas[5]}]}
        nome, lidas = D.ler_bloco(self.p._usar("memoria"), "b1")
        self.assertEqual((nome, lidas), ("Mercado", [(n, folhas[n]) for n in range(1, 6)]))
        self.assertEqual(pedidas, [{"bloco": "b1", "numero": 1}, {"bloco": "b1", "numero": 2}, {"folha": "f3"}, {"folha": "f4"}])
        for f, trecho in ((lambda a: {"bloco_id": "outro", "texto": "x"}, "mudou no meio"), (lambda a: "texto", "não entendi"), (lambda a: {"bloco_id": "b1", "texto": "x" * 1_000_001}, "grande demais")):
            self.apps.casa["memoria"]["ler_folha"] = f
            with self.assertRaisesRegex(L.ErroLista, trecho):
                D.ler_bloco(self.p._usar("memoria"), "b1")

    def test_o_texto_grande_demais_e_os_blocos_que_nao_vem(self):
        self.p.resumo = lambda agora: "x" * (P.MAX_BYTES + 1)
        self.p.escolher("resumo", True)
        self.assertEqual(self.um("resumo")["erro"], "O texto é grande demais para um documento do Google. O documento fica como estava. Para tirar este aviso, desmarque o Resumo do mês.")
        self.apps.casa["memoria"]["ler_bloco"] = {"id": "b1", "nome": "Mercado", "folhas_no_bloco": 1, "folhas": [{"n": 1, "id": "f1", "texto": "x" * (D.MAX_LETRAS + 1)}]}
        self.p.escolher("bloco:b1", True, "Mercado")
        self.assertEqual(self.um("bloco:b1")["erro"], "O bloco é grande demais para um documento do Google. O documento fica como estava. Divida o bloco em dois no MemorIA ou desmarque o bloco.")
        for r in ("texto", {"blocos": 3}, []):
            self.apps.casa["memoria"]["resumo"] = r
            with self.assertRaisesRegex(L.ErroLista, "não entendi"):
                self.p.blocos()
        del self.apps.casa["memoria"]
        # no campo dos blocos, o botão é o Tentar de novo: a frase não fala do Atualizar agora
        with self.assertRaisesRegex(L.ErroLista, "^O MemorIA não está ligado ao CorrerIA. No MemorIA, ligue em Mais › Configurações › Integrações › CorrerIA.$"):
            self.p.blocos()

    def test_as_linhas_em_branco_de_uma_folha(self):
        """Em volta do texto, saem; no meio, ficam."""
        self.assertEqual(D.folha_html(1, "\nBolo\n\n\nAssar.\n\nEsfriar.\n\n"), "<h2>Bolo</h2><p>Assar.</p><p></p><p>Esfriar.</p>")

    def test_as_marcas_e_os_enderecos(self):
        self.assertEqual(D.linha_html("Veja (https://exemplo.com/a_(b)). **a {verde:b}** {roxo:x}"),
                         'Veja (<a href="https://exemplo.com/a_(b)">https://exemplo.com/a_(b)</a>). <b>a <span style="color:#3f7a17">b</span></b> {roxo:x}')
        self.assertEqual(D.linha_html("https://exemplo.com/Sol_(estrela)."), '<a href="https://exemplo.com/Sol_(estrela)">https://exemplo.com/Sol_(estrela)</a>.')
        self.assertEqual(D.linha_html('[x](javascript:alert(1)) <img src=x onerror="y">'), "[x](javascript:alert(1)) &lt;img src=x onerror=&quot;y&quot;&gt;")
        self.assertEqual(D.sem_marcas("**Oi {azul:você}** [aqui](https://a.b/c) https://d.e"), "Oi você aqui https://d.e")
        self.assertEqual(D.folha_html(3, "\n[x] feito\n\n"), "<h2>Folha 3</h2><p>☑ feito</p>")
        self.assertEqual(D.folha_html(1, " \n"), "")
        self.assertEqual(D.md_html("t", "## A\n- x\n- **y**\nfim").split("<body>")[1], "<h2>A</h2><ul><li>x</li><li><b>y</b></li></ul><p>fim</p></body></html>")


class TestOQueNaoSai(unittest.TestCase):
    def test_so_o_numero_sai(self):
        for antes, depois in (("Conta de telefone", "Conta de telefone"), ("Telefone sem fio", "Telefone sem fio"), ("ligar (11) 99999-1234 hoje", "ligar ••• hoje"),
                              ("+55 11 99999-1234", "•••"), ("11 99999-1234", "•••"), ("99999-1234", "•••"), ("Telefone da Maria do 3 andar: 3333-4444", "Telefone da Maria do 3 andar: •••"),
                              ("tel. 33334444", "tel. •••"), ("(11) 9 8888-7777", "•••"), ("11 9 8888-7777", "•••"), ("+55 (11) 9 8888-7777", "•••"),
                              ("9 8888-7777", "•••"), ("WhatsApp da Ana: 9 8888 7777", "WhatsApp da Ana: •••"), ("SN: 5CD1234ABC", "SN: •••"),
                              ("Lote 9 2026-2027", "Lote 9 2026-2027"), ("Bloco 12 9 2025 2026", "Bloco 12 9 2025 2026"), ("R$ 12.345,67 em 25/12/2026 às 19:30", "R$ 12.345,67 em 25/12/2026 às 19:30"),
                              ("IMEI 356938035643809", "IMEI •••"), ("35 693803 564380 9", "•••"), ("código 123456789012345", "código 123456789012345"),
                              ("anotar o número de série da TV", "anotar o número de série da TV"), ("Número de série: ABC1234", "Número de série: •••"), ("S/N XK-99812", "S/N •••"),
                              ("Rua do Sol, s/n, 90000-000", "Rua do Sol, s/n, 90000-000"), ("ano letivo 2024-2025", "ano letivo 2024-2025"), ("Pedido 912345678", "Pedido 912345678"),
                              ("Boleto 34191.79001 01043.510047", "Boleto 34191.79001 01043.510047")):
            self.assertEqual(L.sem_numeros(antes), depois)

    def test_o_telefone_no_meio_da_frase(self):
        """O ponto, a vírgula e a barra da própria frase não seguram o número."""
        for antes, depois in (("Ligar para a Ana no 11 98888-7777.", "Ligar para a Ana no •••."), ("Dentista, 11 98888-7777, com a Ana", "Dentista, •••, com a Ana"),
                              ("Encanador 3333-4444, e o Beto 98888-7777.", "Encanador •••, e o Beto •••."), ("11 9 8888-7777, amanhã", "•••, amanhã"),
                              ("Ana,98888-7777", "Ana,•••"), ("Ana-98888-7777", "Ana-•••"), ("98888-7777/3333-4444", "•••/•••"), ("3333-4444/98888-7777", "•••/•••"),
                              ("98888 - 7777", "•••"), ("98888\u20137777", "•••"), ("9 8888 7777", "•••"), ("11-98888-7777", "•••"), ("11.98888.7777", "•••"), ("011 98888-7777", "•••"),
                              ("Beto: 9 4123 4567", "Beto: •••"), ("9 88887777", "•••"), ("Consumo 9 1450 1320", "Consumo •••"),  # na dúvida, some
                              ("Número de série: 12345-678", "Número de série: •••"), ("SN: 12345-678", "SN: •••"), ("IMEI 12345-678", "IMEI •••"), ("3333-4444/4445", "•••/4445"),
                              ("https://wa.me/5511988887777", "https://wa.me/•••"), ("tel.3333 4444.", "tel.•••."), ("98888-7777\n22 pregos", "•••\n22 pregos"), ("Quarto 12\n98888-7777", "Quarto 12\n•••")):
            self.assertEqual(L.sem_numeros(antes), depois)

    def test_o_que_parece_e_nao_e(self):
        for fica in ("ano letivo 2024-2025.", "2024\u20132025", "Rua do Sol, SN - 89200-000", "Rua do Sol, s/n - 89200-000, Joinville", "NF 4321-5678/2026", "Processo 4321-5678/2026.",
                     "7891234567895", "2026-12-25", "10/11/2026 08:00", "4321-5678-9012-3456", "12.345.678/0001-90", "123.456.789-09", "https://loja.exemplo/p/3333-4444", "Faixa 2000 - 3000",
                     "550e8400-e29b-4821-7733-446655440000", "Medidas 190 x 90 x 2000", "Valor 98.888,77", "Nota 000.123.456"):
            self.assertEqual(L.sem_numeros(fica), fica)

    def test_a_serie_sem_o_n_de(self):
        """1.170.1: «Série ABC12345», sem o «nº de», ia inteiro para as planilhas e para o Gemini Notebook. A série da TV e a da escola ficam."""
        for antes, depois in (("Geladeira, Série ABC12345", "Geladeira, Série •••"), ("série: RZ8N70ABCDE", "série: •••"), ("Série nº 5CD1234ABC.", "Série nº •••."),
                              ("serie no 12345678", "serie no •••"), ("TV, série (12-3456-78), na sala", "TV, série (•••), na sala"), ("Série 2021-33445", "Série •••")):
            self.assertEqual(L.sem_numeros(antes), depois)
        for fica in ("Ver a série 1883", "Série 90210", "Série 9-1-1", "série S01E02-E03", "série 1x01-1x08", "série 20h30-22h00", "Estreia da série 25/12/2026", "série 2026-12-25",
                     "Estreia da série 10/2026", "série 12-2026, na TV", "Série 25-12-2026", "Série 15-12-10-8 no supino", "Série 11-22-63",
                     "1ª série 2024-2025", "série 1000 Quilos", "uma série de 12 aulas", "Impressora série L3250", "TV da série CU7000", "as séries 12345678"):
            self.assertEqual(L.sem_numeros(fica), fica)

    def test_os_valores(self):
        self.assertEqual([L._num(x) for x in (None, "", True, "2 pares", "3", "3,5", 4, float("nan"))], [None, None, None, None, 3, 3.5, 4, None])
        self.assertEqual([L._dia(x) for x in ("2026-02-30", "x", None, "05/01/2027", "2026-12-25 10:00")], [None, None, None, date(2027, 1, 5), date(2026, 12, 25)])
        self.assertEqual([L._hora(x) for x in ("", "25:00", "07:30")], [None, None, 450])
        self.assertEqual(len(L._txt("x" * 60_000)), L.MAX_CELULA + 1)
        self.assertEqual(L._txt(" a  b \n c "), "a b\nc")
        self.assertEqual(P.celula(date(2026, 12, 25), L.DATA), {"userEnteredValue": {"numberValue": 46381}})


class TestHorario(Base):
    def test_todo_dia_na_hora_marcada(self):
        self.p.escolher("compras", True)
        self.p.rodada()  # a primeira volta só marca o dia: a lista já foi feita quando a pessoa escolheu
        self.assertEqual(self.p.publico([])["proxima"], "2026-12-26T06:00")
        n = len(self.g.pedidos_a(":batchUpdate"))
        for quando, feitas in (((2026, 12, 26, 5, 59), 0), ((2026, 12, 26, 6, 0), 1), ((2026, 12, 26, 6, 1), 1), ((2026, 12, 26, 23, 0), 1), ((2026, 12, 29, 9, 0), 2)):
            self.quando(*quando)
            self.p.rodada()
            self.assertEqual(len(self.g.pedidos_a(":batchUpdate")) - n, feitas, quando)

    def test_de_tantos_em_tantos_dias_e_so_quando_eu_pedir(self):
        self.p.escolher("compras", True)
        self.p.quando({"cada": 7, "hora": "20:30"})
        self.assertEqual(self.p.publico([])["proxima"], "2026-12-25T20:30")
        self.p.rodada()  # às 15h, hoje às 20:30 ainda vale
        n = len(self.g.pedidos_a(":batchUpdate"))
        for quando, feitas in (((2026, 12, 25, 20, 30), 1), ((2026, 12, 31, 21, 0), 1), ((2027, 1, 1, 20, 30), 2)):
            self.quando(*quando)
            self.p.rodada()
            self.assertEqual(len(self.g.pedidos_a(":batchUpdate")) - n, feitas, quando)
        self.p.quando({"cada": 0})
        self.quando(2027, 3, 1, 21, 0)
        self.p.rodada()
        self.assertEqual((len(self.g.pedidos_a(":batchUpdate")) - n, self.p.publico([])["proxima"]), (2, ""))
        for ruim in ({"cada": 400}, {"cada": True}, {"cada": "7"}, {"hora": "6"}, {"hora": "06:10"}):
            with self.assertRaises(ValueError):
                self.p.quando(ruim)

    def test_a_proxima_antes_da_primeira_volta(self):
        self.p.escolher("compras", True)
        self.assertEqual(self.p.publico([])["proxima"], "2026-12-26T06:00")
        self.quando(2026, 12, 25, 5, 0)
        self.assertEqual(self.p.publico([])["proxima"], "2026-12-25T06:00")

    def test_o_app_fora_do_ar_espera_cada_vez_mais(self):
        self.apps.fora.add("economia")
        self.p.escolher("compras", True)
        self.p.escolher("tarefas", True)  # as outras vão
        esperas = []
        for _ in range(5):
            u = self.um("compras")
            self.assertEqual((u["erro"], u["espera"]), ("O EconomIA não respondeu agora.", True))
            esperas.append(round((self.p.estado()["itens"]["compras"]["tentar"] - self.t[0]) / 60))
            self.t[0] += esperas[-1] * 60 - 1
            n = len(self.apps.chamadas)
            self.p.rodar_fila()
            self.assertEqual(len(self.apps.chamadas), n)
            self.t[0] += 1
            self.p.rodar_fila()
        self.assertEqual(esperas, [5, 15, 30, 60, 60])
        self.apps.fora.clear()
        self.p.pedir(["compras"])  # o Atualizar agora não espera
        self.assertEqual((self.um("compras")["erro"], self.um("tarefas")["erro"]), ("", ""))

    def test_desligado_nada_acontece(self):
        self.ligado[0] = False
        self.p.escolher("compras", True)
        self.p.rodada()
        self.assertEqual((self.g.arquivos, self.um("compras")["espera"]), ({}, True))
        self.ligado[0] = True
        self.p.rodada()
        self.assertEqual(len(self.g.arquivos), 1)

    def test_o_erro_que_ninguem_previu(self):
        self.apps.casa["economia"]["lista"] = lambda a: 1 / 0
        self.p.escolher("compras", True)
        u = self.um("compras")
        self.assertEqual((u["erro"], u["espera"]), ("Não consegui atualizar agora.", True))
        self.assertTrue(any("ZeroDivisionError" in x for x in self.registro))

    def test_uma_por_vez(self):
        self.p.vez.acquire()
        self.p.escolher("compras", True)
        self.assertEqual(self.g.arquivos, {})
        self.p.vez.release()
        self.p.rodar_fila()
        self.assertEqual(len(self.g.arquivos), 1)
        feito = threading.Event()
        P.Planilhas(self.conta, self.p.estado_arq, lambda: {}, lambda d: None, lambda: self.apps).fundo(feito.set)
        self.assertTrue(feito.wait(5))


class TestEscolhas(Base):
    def test_marcar_e_desmarcar(self):
        for x in ("tarefas", "compras"):
            self.p.escolher(x, True)
        self.assertEqual(self.guardado["listas"], ["compras", "tarefas"])  # na ordem da tela
        self.p.escolher("compras", False)
        self.assertEqual((self.guardado["listas"], len(self.g.arquivos)), (["tarefas"], 2))  # a planilha fica no Drive
        self.p.escolher("compras", True)
        self.assertEqual(len(self.g.arquivos), 2)  # e volta a ser a mesma
        self.p.escolher("bloco:b1", True, "")
        self.p.escolher("bloco:b1", False)
        self.p.escolher("resumo", False)
        self.assertEqual((self.guardado["blocos"], self.guardado["resumo"]), ([], False))
        for ruim in ("outra", "", None, "bloco:"):
            with self.assertRaisesRegex(ValueError, "Lista desconhecida"):
                self.p.escolher(ruim, True)
        self.guardado["blocos"] = [{"id": f"x{i}"} for i in range(P.MAX_BLOCOS)]
        with self.assertRaisesRegex(ValueError, "até 50 blocos"):
            self.p.escolher("bloco:b1", True)

    def test_so_as_dos_apps_ligados_e_as_ja_marcadas(self):
        v = self.p.publico(self.apps.todas())
        self.assertEqual([x["id"] for x in v["listas"]], ["lancamentos", "investimentos", "itens", "compras", "tarefas", "agenda"])
        self.assertEqual(([x["on"] for x in v["listas"]], v["memoria"], v["resumo"]["on"], v["cada"], v["hora"]), ([False] * 6, True, False, 1, "06:00"))
        self.p.escolher("compras", True)
        v = self.p.publico([{"app": {"app": "inventario"}, "nome": "resumo"}])
        self.assertEqual(([x["id"] for x in v["listas"]], v["memoria"]), (["compras"], False))

    def test_o_estado_estragado_recomeca(self):
        for texto in ("{", "[]", '{"itens": 3}'):
            with open(self.p.estado_arq, "w", encoding="utf-8") as f:
                f.write(texto)
            self.assertEqual(self.p.estado()["itens"], {})
        self.guardado.update(cada="x", hora="99", listas=["tarefas", "nada"], blocos="x")
        e = self.p.escolhas()
        self.assertEqual((e["cada"], e["hora"], e["listas"], e["blocos"]), (1, "06:00", ["tarefas"], []))
        self.p.esquecer()
        self.p.esquecer()
        self.assertFalse(os.path.exists(self.p.estado_arq))
        self.assertEqual(P._dia_iso("x"), None)


class TestPelaIA(Base):
    def test_ver_e_atualizar_uma(self):
        for x in ("lancamentos", "tarefas", "resumo"):
            self.p.escolher(x, True)
        self.p.escolher("bloco:b1", True, "Mercado")
        v = json.loads(self.p.texto())
        self.assertEqual((v["conectado"], v["atualiza"], [x["nome"] for x in v["arquivos"]]), (True, "todo dia às 06:00", ["Lançamentos", "Tarefas", "Resumo do mês", "Mercado"]))
        self.assertEqual((v["arquivos"][0]["app"], v["arquivos"][0]["tipo"], v["arquivos"][3]["app"], v["arquivos"][3]["tipo"], "app" in v["arquivos"][2]),
                         ("GerencIA", "planilha", "MemorIA", "documento", False))
        self.assertEqual(self.p.atualizar("lancamentos"), "Lançamentos: em dia, com 6 linhas. https://docs.google.com/spreadsheets/d/arquivo-inventado-1/edit#gid=202612")
        self.assertIn("Mercado: em dia. https://docs.google.com/document/d/", self.p.atualizar("merc"))
        self.assertEqual(self.g.achar("Casa — Mercado")["trocas"], 1)
        self.apps.casa["resolvia"]["tarefas"] = {"encontradas": 1, "mostrando": 1, "tarefas": TAREFAS[:1]}
        self.assertIn("com 1 linha.", self.p.atualizar("Tarefas"))
        for qual, trecho in (("agenda", "Não achei essa lista. As escolhidas: Lançamentos, Tarefas, Resumo do mês, Mercado"), ("", "Não achei essa lista"), ("m", "Escolha uma só")):
            with self.assertRaisesRegex(ValueError, trecho):
                self.p.atualizar(qual)

    def test_o_bloco_com_o_nome_de_uma_lista(self):
        """«Tarefas» é a lista: o bloco do MemorIA com o mesmo nome não impede de atualizá-la pelo nome."""
        ler = self.apps.casa["memoria"]["ler_bloco"]
        self.apps.casa["memoria"]["ler_bloco"] = lambda a: dict(ler(a), nome="Tarefas")
        self.p.escolher("bloco:b1", True, "Tarefas")
        self.p.escolher("tarefas", True)
        self.assertIn("Tarefas: em dia, com 3 linhas. https://docs.google.com/spreadsheets/d/", self.p.atualizar("Tarefas"))
        # 1.169.0: o bloco com o nome da chave de dentro de uma lista: vale o nome que a pessoa vê
        self.apps.casa["memoria"]["ler_bloco"] = lambda a: dict(ler(a), nome="Compras")
        self.p.escolher("bloco:b1", False)
        self.p.escolher("bloco:b1", True, "Compras")
        self.p.escolher("compras", True)
        self.assertIn("Compras: em dia. https://docs.google.com/document/d/", self.p.atualizar("compras"))
        self.assertIn("Lista de compras: em dia", self.p.atualizar("Lista de compras"))

    def test_as_falhas_na_resposta(self):
        with self.assertRaisesRegex(ValueError, "Nenhuma lista foi escolhida"):
            self.p.atualizar("tarefas")
        self.p.escolher("tarefas", True)
        self.p.quando({"cada": 3})
        self.g.erros = [(403, DESLIGADA)]
        with self.assertRaisesRegex(ValueError, r"Tarefas: Falta ativar a API do Google Drive\..* https://console.cloud.google.com/flows/enableapi\?apiid=drive.googleapis.com"):
            self.p.atualizar("tarefas")
        v = json.loads(self.p.texto())
        self.assertEqual((v["atualiza"], v["arquivos"][0]["erro"][:12]), ("a cada 3 dias às 06:00", "Falta ativar"))
        self.apps.fora.add("resolvia")
        with self.assertRaisesRegex(ValueError, "O ResolvIA não respondeu agora"):
            self.p.atualizar("tarefas")
        self.assertTrue(json.loads(self.p.texto())["arquivos"][0]["na_fila"])
        self.p.quando({"cada": 0})
        self.assertEqual(json.loads(self.p.texto())["atualiza"], "só quando a pessoa pedir")
        self.p.vez = type("Ocupada", (), {"acquire": lambda s, timeout=0: False})()
        with self.assertRaisesRegex(ValueError, "sendo atualizadas agora"):
            self.p.atualizar("tarefas")
        self.conta._venceu()
        self.assertEqual(json.loads(self.p.texto())["login"], google_conta.VENCEU)
        with self.assertRaisesRegex(ValueError, "O login do Google venceu"):
            self.p.atualizar("tarefas")
        self.conta.sair()
        with self.assertRaisesRegex(ValueError, "não está na conta do Google"):
            self.p.atualizar("tarefas")

    def test_o_link_so_com_um_id_certo(self):
        self.assertEqual([P.Planilhas.endereco(x) for x in ({}, {"id": "a b/c?d=eeee", "em": 1}, {"id": "arquivo-certo"})], ["", "", ""])
        self.assertEqual(P.Planilhas.endereco({"id": "arquivo-certo", "em": 1}), "https://docs.google.com/spreadsheets/d/arquivo-certo/edit")
        self.assertEqual(erro(403, "x")[0], 403)


if __name__ == "__main__":
    unittest.main()
