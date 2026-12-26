"""1.169.0: as linhas de cada lista que vira planilha do Google (planilhas.py), lidas inteiras das ferramentas dos apps.

Cada lista diz de que app é, de qual ferramenta precisa e as colunas de sempre (o nome, o tipo e a largura): a coluna não some nem
muda de lugar quando está vazia, para não quebrar uma conta que a pessoa fez em cima. As ferramentas dizem quantas linhas acharam e
quantas mandaram: quando cortam, a leitura vai por pedaços (por mês, por cômodo, por lista, meio período de cada vez) e confere a
soma. Se faltar uma linha que seja, levanta ErroLista, e a planilha fica como estava: nunca uma planilha pela metade.

Telefone, IMEI e número de série não saem de casa: só o número vira •••, e o resto do texto fica («Conta de telefone» fica
inteiro). Só biblioteca padrão."""
import json
import math
import re
from calendar import monthrange
from collections import namedtuple
from datetime import date, timedelta

from notebook import MESES

TEXTO, DATA, HORA, REAIS, NUMERO = "texto", "data", "hora", "reais", "numero"
# id: o sheetId da aba no Google, sempre o mesmo (é por ele que ela é achada); sempre: criar a aba mesmo sem linhas
Aba = namedtuple("Aba", "id titulo colunas linhas sempre", defaults=(True,))

MES_LIMITE, ITENS_LIMITE, TAREFAS_LIMITE, AGENDA_LIMITE = 1000, 200, 500, 500  # o máximo que cada ferramenta manda por vez
AGENDA_DIAS = 30
MESES_DE_ANTES = 3  # de janeiro a março, os três últimos meses do ano passado ainda mudam (uma conta paga atrasada)
MAX_CELULA = 49_000  # o Google aceita 50 mil letras numa célula
FORA_DA_AGENDA = ("Remédio", "Rotina da casa")  # repetem todo dia, e o remédio é da saúde de cada um
TIPOS_INV = {"cdb": "CDB", "lci": "LCI/LCA", "tesouro": "Tesouro", "poupanca": "Poupança", "caixinha": "Caixinha", "fundo": "Fundo", "acoes": "Ações/FII",
             "ouro": "Ouro", "dinheiro": "Dinheiro", "bens": "Bens", "previdencia": "Previdência", "outro": "Outro"}
NAO_ENTENDI = "O app respondeu de um jeito que não entendi."


class ErroLista(ValueError):
    """A lista não deu para ler inteira, com a frase para a pessoa. depois: vale tentar de novo sozinho. passo: o que fazer, que
    aparece na linha da lista ({isto}: a lista, o bloco ou o Resumo do mês)."""

    def __init__(self, texto, depois=False, passo=""):
        super().__init__(texto)
        self.depois, self.passo = depois, passo


DESMARCAR = "Para tirar este aviso, desmarque {isto}."
SEM_LISTA = "Se a lista não existe mais, oculte no ResolvIA, em Mais › Listas."
SEM_CALENDARIO = "Se o calendário não existe mais, oculte no CronologIA, em Mais › Calendários."
DE_NOVO = "Toque em Atualizar agora para tentar de novo. Se continuar, desmarque {isto}."
DIVIDIR = "Divida o bloco em dois no MemorIA ou desmarque {isto}."


# ---------------------------------------------------------------- o que não sai de casa
# os grupos de um telefone se separam por um espaço, um ponto ou um traço (também o comprido, que o celular põe sozinho), até três
# deles juntos: «98888 - 7777». O ponto, a vírgula ou a barra da própria frase não seguram: «no 11 98888-7777.», «3333-4444/98888-7777»
_TRACO = "[\u2010-\u2013-]"
_SEP = r"(?:[^\S\n]|\.|" + _TRACO + ")"
_S0, _S1 = _SEP + "{0,3}", _SEP + "{1,3}"
_INI = r"(?:(?<![\d/])(?<!\d[.,-])|(?<=•/))"  # o meio de um número, de um código ou de um endereço da internet fica
_FIM = r"(?!\d|[.,-]\d)"
_NOVE = "(?:9" + _S0 + ")?"  # o 9 do celular, colado ou separado: «(11) 9 8888-7777»
_ANOS = "(?!9" + _SEP + r"(?:19|20)\d\d" + _SEP + r"(?:19|20)\d\d)"  # «Lote 9 2025-2026» são anos
_FONE = r"(?:(?:\+?55" + _S0 + r")?(?:\(0?\d{2}\)|0?\d{2})" + _S0 + ")?" + _NOVE + r"\d{4}" + _S0 + r"\d{4}"
SEM_NUMERO = "•••"
_NUMEROS = (
    # com o +55; com o DDD entre parênteses; um celular (9 na frente) com o DDD
    re.compile(r"(?<!\d)\+?55" + _S0 + r"\(?0?\d{2}\)?" + _S0 + _NOVE + r"\d{4}" + _S0 + r"\d{4}(?!\d)"),
    re.compile(r"\(0?\d{2}\)" + _S0 + _NOVE + r"\d{4}" + _S0 + r"\d{4}(?!\d)"),
    re.compile(_INI + r"0?\d{2}" + _S0 + _ANOS + "9" + _S0 + r"\d{4}" + _S0 + r"\d{4}" + _FIM),
    # um celular sem o DDD, com o 9 colado ou solto. Uma medida como «9 1200 3000» sai junto: na dúvida, some
    re.compile(_INI + r"(?:9\d{4}" + _S1 + "|" + _ANOS + "9" + _S1 + r"\d{4}" + _S0 + r")\d{4}" + _FIM),
    # um fixo com o traço (2024-2025 são anos, e «4321-5678/2026» é o número de um papel)
    re.compile("(?<!-)" + _INI + r"(?!(?:19|20)\d\d" + _TRACO + r"(?:19|20)\d\d)[2-5]\d{3}" + _TRACO + r"\d{4}" + _FIM + r"(?!/(?:19|20)\d\d(?!\d))"),
)
# depois da palavra: o telefone sem DDD e o número de série (que tem ao menos um algarismo)
_FONE_ROTULO = re.compile(r"(\b(?:telefone|tel|fone|celular|cel|whats(?:app)?|zap)\b[^\d\n]{0,12}?)(" + _FONE + r")(?!\d)", re.I)
_SERIE_ROTULO = re.compile(r"((?:\bimei\b|n[uú]mero de s[eé]rie|\bn[ºo°]?\.? de s[eé]rie|\bserial(?: number)?\b|\b(?:s/n|n/s|sn)\b(?![\s.-]{0,4}\d{5}-\d{3}(?![\w-])))[\s:#ºo°.-]{0,4})((?=[\w/-]*\d)[\w/-]{4,40})", re.I)  # «Rua do Sol, SN - 89200-000»: o CEP fica
# 1.170.1: «Série ABC12345», sem o «nº de». A palavra é também a da TV e a da escola: o código tem 7 ou mais letras e algarismos (três ou
# mais algarismos) ou 6 algarismos; um dia (25-12-2026), um mês (10/2026), dois anos, uma hora, um episódio (S01E02, 1x05) e as
# repetições de um exercício (15-12-10-8) ficam
_SERIE_SO = re.compile(r"(\bs[eé]rie\b[\s:#.(-]{0,4}(?:n[ºo°.]{0,2}[\s:#-]{1,3}|n[º°]\.?)?)"
                       r"(?!\d{1,2}/\d{1,2}(?!\d)|\d{1,2}(?:[/-]\d{1,2})*(?:[/-](?:19|20)\d\d)?(?![\w/-])|(?:19|20)\d\d[/-]\d{1,4}(?!\d)|\d{1,2}[xh]\d{1,3}(?!\w)|[st]\d{1,2}e\d)"
                       r"(?:(?=[\w/-]*[^\W\d_])(?=(?:[\w/-]*?\d){3})[\w/-]{7,40}|(?=(?:[/-]?\d){6})[\d/-]{6,40})", re.I)
_QUINZE = re.compile(r"(?<!\d)\d{2}[\s-]?\d{6}[\s-]?\d{6}[\s-]?\d(?!\d)")


def _imei(s):
    """15 algarismos que fecham a conta do IMEI (Luhn): um código de 15 algarismos qualquer fica."""
    ds = [int(c) for c in s if c.isdigit()]
    return sum(d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2) for i, d in enumerate(ds)) % 10 == 0


def sem_numeros(texto):
    """O texto sem telefone, IMEI nem número de série: só o número sai. A metade de um emoji, que o corte de um app deixa no fim de uma
    nota, também: o Google recusava a planilha inteira por ela."""
    t = str(texto or "").encode("utf-8", "ignore").decode("utf-8")
    t = _QUINZE.sub(lambda m: SEM_NUMERO if _imei(m.group()) else m.group(), t)
    t = _SERIE_SO.sub(lambda m: m.group(1) + SEM_NUMERO, _SERIE_ROTULO.sub(lambda m: m.group(1) + SEM_NUMERO, t))
    t = _FONE_ROTULO.sub(lambda m: m.group(1) + SEM_NUMERO, t)
    for r in _NUMEROS * 2:  # de novo: o segundo de «3333-4444/98888-7777»
        t = r.sub(SEM_NUMERO, t)
    return t


# ---------------------------------------------------------------- os valores
def _txt(v):
    """Um texto de célula: uma linha por linha, sem os números que não saem de casa."""
    t = sem_numeros("\n".join(" ".join(x.split()) for x in str(v if v is not None else "").split("\n")).strip())
    return t if len(t) <= MAX_CELULA else t[:MAX_CELULA] + "…"


def _nota(v, corte=300):
    """Um texto que o app cortou acaba com «…» (o corte dele conta como o JavaScript: um emoji vale 2)."""
    t = _txt(v)
    return t + "…" if len(str(v or "").encode("utf-16-le", "surrogatepass")) // 2 >= corte else t


def _cap(v):
    t = _txt(v)
    return t[:1].upper() + t[1:]


def _num(v):
    """Um número, ou None. O texto que não é um número só («2 pares») fica como texto."""
    if isinstance(v, bool) or v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return v if math.isfinite(v) else None
    t = str(v).strip().replace(",", ".")
    return (float(t) if "." in t else int(t)) if re.fullmatch(r"-?\d+(?:\.\d+)?", t) else None


def _dia(v):
    """AAAA-MM-DD (ou dd/mm/aaaa) numa data; None no resto."""
    s = str(v or "").strip()
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    m2 = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", s)
    try:
        return date(*map(int, m.groups())) if m else date(int(m2.group(3)), int(m2.group(2)), int(m2.group(1))) if m2 else None
    except ValueError:
        return None


def _hora(v):
    """HH:MM em minutos do dia; None no resto."""
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", str(v or "").strip())
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def _reais(v):
    """«1.234,56» em 1234.56."""
    return float(v.replace(".", "").replace(",", "."))


def objeto(usar, nome, args):
    """A resposta de uma ferramenta, que tem de ser um objeto; outra coisa é erro de agora."""
    texto = usar(nome, args)  # fora do try: a frase de quando o app não respondeu também é um ValueError
    try:
        v = json.loads(texto)
    except ValueError:
        v = None
    if not isinstance(v, dict):
        raise ErroLista(NAO_ENTENDI, depois=True)
    return v


def _json(usar, nome, args, campo):
    """A resposta de uma ferramenta com a lista do campo."""
    v = objeto(usar, nome, args)
    if not isinstance(v.get(campo), list):
        raise ErroLista(NAO_ENTENDI, depois=True)
    v[campo] = [x for x in v[campo] if isinstance(x, dict)]
    return v


def _cortou(v, achou="encontrados"):
    return int(v.get(achou) or 0) > int(v.get("mostrando") or 0)


def _muitas(o_que):
    return ErroLista(f"{o_que} passou do que dá para ler de uma vez. A planilha fica como estava.", passo=DESMARCAR)


# ---------------------------------------------------------------- GerencIA
LANCAMENTOS = (("Data", DATA, 95), ("Descrição", TEXTO, 260), ("Tipo", TEXTO, 120), ("Categoria", TEXTO, 150), ("Conta", TEXTO, 220), ("Valor", REAIS, 115),
               ("Situação", TEXTO, 110), ("Data no caixa", DATA, 115), ("Parcela", TEXTO, 75), ("Fixo", TEXTO, 140), ("Observação", TEXTO, 260))
INVESTIMENTOS = (("Nome", TEXTO, 240), ("Banco", TEXTO, 150), ("Tipo", TEXTO, 110), ("De quem", TEXTO, 110), ("Valor hoje", REAIS, 120), ("Valor informado", REAIS, 130),
                 ("Informado em", DATA, 110), ("Rendimento", TEXTO, 150), ("Liquidez", TEXTO, 120), ("Vencimento", DATA, 105), ("Código", TEXTO, 90),
                 ("Quantidade", NUMERO, 95), ("Cotação", REAIS, 110), ("Observação", TEXTO, 260))


def meses_do_ano(hoje):
    """Os 12 meses do ano e, até março, os três últimos do ano passado: [(ano, mês)], do mais antigo para o mais novo."""
    antes = [(hoje.year - 1, m) for m in range(13 - MESES_DE_ANTES, 13)] if hoje.month <= MESES_DE_ANTES else []
    return antes + [(hoje.year, m) for m in range(1, 13)]


def _periodo(usar, de, ate):
    """Os lançamentos de um período; se vier cortado, metade de cada vez."""
    v = _json(usar, "lancamentos", {"de": de.isoformat(), "ate": ate.isoformat(), "limite": MES_LIMITE}, "lancamentos")
    if not _cortou(v):
        return v["lancamentos"]
    if de == ate:
        raise _muitas("O dia " + de.strftime("%d/%m/%Y"))
    meio = de + (ate - de) // 2
    return _periodo(usar, de, meio) + _periodo(usar, meio + timedelta(days=1), ate)


def lancamentos(usar, hoje):
    """Uma aba por mês. A de um mês sem nada só existe se for a de hoje, ou se já teve linhas (e aí elas saem)."""
    abas = []
    for a, m in meses_do_ano(hoje):
        de, ate = date(a, m, 1), date(a, m, monthrange(a, m)[1])
        # com folga dos dois lados: o fixo que o dia útil leva para o mês vizinho, o GerencIA só acha no período do mês dele
        ls = [x for x in _periodo(usar, de - timedelta(days=10), ate + timedelta(days=10)) if de.isoformat() <= str(x.get("data") or "") <= ate.isoformat()]
        ls = sorted(ls, key=lambda x: (str(x.get("data") or ""), str(x.get("descricao") or "")))
        abas.append(Aba(a * 100 + m, f"{MESES[m - 1].capitalize()} {a}", LANCAMENTOS, [
            [_dia(x.get("data")), _txt(x.get("descricao")), _cap(x.get("tipo")), _txt(x.get("categoria")), _txt(x.get("conta")), _num(x.get("valor")),
             _cap(x.get("situacao")), _dia(x.get("data_caixa") or x.get("data")), _txt(x.get("parcela")),
             "Sim" if x.get("fixo") is True else _cap(x.get("fixo")), _txt(x.get("obs") or (f"De {x['de']}" if x.get("de") else ""))] for x in ls],
            (a, m) == (hoje.year, hoje.month)))
    return abas


def investimentos(usar, hoje):
    v = _json(usar, "investimentos", {}, "investimentos")
    return [Aba(1, "Investimentos", INVESTIMENTOS, [
        [_txt(x.get("nome")), _txt(x.get("banco")), TIPOS_INV.get(x.get("tipo"), _cap(x.get("tipo"))), _cap(x.get("de_quem")), _num(x.get("valor_hoje")),
         _num(x.get("valor_informado")), _dia(x.get("informado_em")), _txt(x.get("rendimento")), _cap(x.get("liquidez")), _dia(x.get("vencimento")), _txt(x.get("codigo")),
         _num(x.get("quantidade")), _num(x.get("cotacao")), _txt(x.get("obs"))] for x in v["investimentos"]])]


# ---------------------------------------------------------------- InventarIA
ITENS = (("Código", TEXTO, 85), ("Item", TEXTO, 260), ("Cômodo", TEXTO, 150), ("Zona", TEXTO, 130), ("Categoria", TEXTO, 150), ("Quantidade", NUMERO, 95),
         ("Valor hoje", REAIS, 120), ("Valor informado", REAIS, 130), ("Garantia até", DATA, 110), ("Emprestado para", TEXTO, 140), ("Emprestado desde", DATA, 130),
         ("À venda", TEXTO, 80), ("Preço pedido", REAIS, 115))


def _todos_os_itens(usar):
    """Tudo de uma vez ou, se vier cortado, por cômodo (e os Bens) e, no cômodo grande, por categoria."""
    v = _json(usar, "buscar_itens", {"limite": ITENS_LIMITE}, "itens")
    if not _cortou(v):
        return v["itens"]
    r = _json(usar, "resumo", {}, "comodos")
    lugares = [(c.get("id"), c.get("nome")) for c in r["comodos"] if c.get("id")]
    if isinstance(r.get("bens"), dict) and r["bens"].get("id"):
        lugares.append((r["bens"]["id"], "Bens"))
    out = {}
    for lid, nome in lugares:
        p = _json(usar, "buscar_itens", {"comodo": lid, "limite": ITENS_LIMITE}, "itens")
        achados = {x.get("id"): x for x in p["itens"]}
        if _cortou(p):
            for c in r.get("categorias") if isinstance(r.get("categorias"), list) else []:
                q = _json(usar, "buscar_itens", {"comodo": lid, "categoria": c.get("id"), "limite": ITENS_LIMITE}, "itens")
                achados.update((x.get("id"), x) for x in q["itens"])
        if len(achados) != int(p.get("encontrados") or 0):
            raise _muitas(f"O cômodo {_txt(nome)}")
        out.update(achados)
    return list(out.values())


def itens(usar, hoje):
    """Os itens da casa e os Bens; os consumíveis ficam de fora (não têm valor nem garantia)."""
    ls = [x for x in _todos_os_itens(usar) if x.get("tipo") != "consumível"]
    return [Aba(1, "Itens da casa", ITENS, [
        [_txt(x.get("codigo")), _txt(x.get("nome")), _txt(x.get("comodo")), _txt(x.get("zona")), _txt(x.get("categoria")),
         1 if x.get("quantidade") in (None, "") else _num(x["quantidade"]) if _num(x["quantidade"]) is not None else _txt(x["quantidade"]),
         _num(x.get("valor")) or None, _num(x.get("valor_gravado") if x.get("valor_gravado") is not None else x.get("valor")) or None, _dia(x.get("garantia_ate")),
         _txt(x.get("emprestado_para")), _dia(x.get("emprestado_desde")), "Sim" if x.get("a_venda") else "", _num(x.get("preco_pedido"))] for x in ls])]


# ---------------------------------------------------------------- EconomIA
COMPRAS = (("Produto", TEXTO, 260), ("Quantidade", NUMERO, 95), ("Listas", TEXTO, 150), ("Mais barato em", TEXTO, 180), ("Preço", REAIS, 105), ("Preço de", DATA, 100),
           ("Tamanho", TEXTO, 95), ("Preço por medida", TEXTO, 150), ("Outras lojas", TEXTO, 260), ("Vezes que comprou", NUMERO, 145), ("Última compra", DATA, 115),
           ("A cada (dias)", NUMERO, 105))
_COMPRA = re.compile(r"- (?:(\d+(?:[.,]\d+)?) × )?(.+): ((?:em |sem lista\b|mais barato no |sem preço na última busca).*)")
# o «visto em 21/12» vem quando o preço é de uma busca de antes (EconomIA 1.153.0)
_PRECO = re.compile(r"mais barato no (.+?), R\$ ([\d.]+,\d{2})(?:, visto em (?P<dia>\d{2})/(?P<mes>\d{2}))?(?: \((?!R\$ [\d.,]+ por )(?P<outras>.+?)\))?"
                    r"(?:, (?P<tam>[^()]+?))?(?: \((?P<medida>R\$ [\d.,]+ por [^()]+)\))?")
_COMPRADO = re.compile(r"comprado (\d+) vez(?:es)?, a última em (\d{2}/\d{2}/\d{4})(?:, a cada (\d+) dias)?")


def _visto(p, de, hoje):
    """O dia do preço: o da última busca ou o do «visto em 21/12» (sem o ano: é o de hoje, ou o anterior)."""
    if not p["dia"]:
        return de
    d = _dia(f"{p['dia']}/{p['mes']}/{hoje.year}")
    return d if d and d <= hoje else _dia(f"{p['dia']}/{p['mes']}/{hoje.year - 1}")


def compras(usar, hoje):
    """A lista de compras: a ferramenta do EconomIA manda texto, uma linha por item, e a primeira linha diz quantos são."""
    t = str(usar("lista", {}) or "").replace("\r", "").strip()
    linhas, n, de = [], 0, None
    if not re.match(r"A lista de compras está vazia", t):
        cab = re.match(r"Lista de compras \((\d+) itens\)\.(?: Preços da última busca, de (\d{2}/\d{2}/\d{4})\.)?", t)
        if not cab:
            raise ErroLista(NAO_ENTENDI, depois=True)
        n, de = int(cab.group(1)), _dia(cab.group(2))
        for l in t.split("\n")[1:]:
            m = _COMPRA.fullmatch(l.strip())
            if not m:
                continue
            partes = m.group(3).split("; ")
            p = next((x for x in map(_PRECO.fullmatch, partes) if x), None)
            c = next((x for x in map(_COMPRADO.fullmatch, partes) if x), None)
            # «Semanal e Mensal», como o EconomIA escreve: uma lista pode se chamar «Churrasco e festa»
            em = partes[0][3:] if partes[0].startswith("em ") else ""
            linhas.append([_txt(m.group(2)), _num(m.group(1) or 1), _txt(em), _txt(p.group(1)) if p else "", _reais(p.group(2)) if p else None,
                           _visto(p, de, hoje) if p else None, _txt(p["tam"]) if p else "", _txt(p["medida"]) if p else "", _txt(p["outras"]) if p else "",
                           int(c.group(1)) if c else None, _dia(c.group(2)) if c else None, int(c.group(3)) if c and c.group(3) else None])
            if not p and any(x.startswith("mais barato no ") for x in partes):
                raise ErroLista(NAO_ENTENDI, depois=True)
    if len(linhas) != n:
        raise ErroLista(NAO_ENTENDI, depois=True)
    return [Aba(1, "Lista de compras", COMPRAS, linhas)]


# ---------------------------------------------------------------- ResolvIA
TAREFAS = (("Tarefa", TEXTO, 300), ("Lista", TEXTO, 150), ("Prazo", DATA, 95), ("Hora", HORA, 65), ("Atrasada", TEXTO, 80), ("Repete", TEXTO, 160), ("Cômodos", TEXTO, 160),
           ("Equipamentos", TEXTO, 180), ("Pontos", NUMERO, 70), ("Notas", TEXTO, 300))


def _das_tarefas(usar, **a):
    """A resposta do tarefas do ResolvIA; com uma lista que não respondeu (o 2.185.4 diz qual), a planilha fica como estava."""
    v = _json(usar, "tarefas", {**a, "limite": TAREFAS_LIMITE}, "tarefas")
    if v.get("listas_sem_resposta"):
        raise _sem_lista(v["listas_sem_resposta"])
    return v


def _sem_lista(nomes):
    nome = nomes[0] if isinstance(nomes, list) else nomes
    return ErroLista(f"O ResolvIA não conseguiu ler a lista {_txt(nome)}. A planilha fica como estava.", depois=True, passo=SEM_LISTA)


def _sem_calendario(nome):
    return ErroLista(f"O calendário {_txt(nome)} não respondeu. A planilha fica como estava.", depois=True, passo=SEM_CALENDARIO)


def tarefas(usar, hoje):
    """As tarefas por fazer das listas à vista; se vier cortado, por lista e, na lista grande, com e sem prazo."""
    r = _json(usar, "resumo", {}, "listas")
    if not r["listas"]:  # o Home Assistant abrindo: sem isto, a planilha cheia ficava vazia
        raise ErroLista("O ResolvIA ainda não leu as listas. A planilha fica como estava.", depois=True)
    fora = [x.get("nome") for x in r["listas"] if x.get("indisponivel") and not x.get("oculta")]
    if fora:
        raise _sem_lista(fora)
    v = _das_tarefas(usar)
    ls = v["tarefas"]
    if _cortou(v, "encontradas"):
        ls = []
        for x in (x for x in r["listas"] if not x.get("oculta")):
            p = _das_tarefas(usar, lista=x.get("id"))
            if not _cortou(p, "encontradas"):
                ls += p["tarefas"]
                continue
            for quando in ("com_prazo", "sem_prazo"):
                q = _das_tarefas(usar, lista=x.get("id"), quando=quando)
                if _cortou(q, "encontradas"):
                    raise _muitas(f"A lista {_txt(x.get('nome'))}")
                ls += q["tarefas"]
        if len(ls) != int(v.get("encontradas") or 0):
            raise ErroLista("A lista mudou no meio da leitura.", depois=True)
    juntos = lambda x, k: _txt(", ".join(str(y) for y in x.get(k) if y)) if isinstance(x.get(k), list) else _txt(x.get(k))  # noqa: E731
    return [Aba(1, "Tarefas", TAREFAS, [
        [_txt(x.get("texto")), _txt(x.get("lista")), _dia(x.get("prazo")), _hora(str(x.get("prazo") or "")[11:16]), "Sim" if x.get("atrasada") else "", _cap(x.get("repete")),
         juntos(x, "comodos"), juntos(x, "equipamentos"), _num(x.get("pontos")), _nota(x.get("notas"))] for x in ls])]


# ---------------------------------------------------------------- CronologIA
AGENDA = (("Data", DATA, 95), ("Início", HORA, 65), ("Fim", HORA, 65), ("Compromisso", TEXTO, 280), ("Até o dia", DATA, 95), ("De quem", TEXTO, 110), ("Calendário", TEXTO, 140),
          ("Local", TEXTO, 200), ("Valor", REAIS, 110), ("Repete", TEXTO, 160), ("Notas", TEXTO, 300))


def _eventos(usar, de, ate):
    v = _json(usar, "agenda", {"de": de.isoformat(), "ate": ate.isoformat(), "limite": AGENDA_LIMITE}, "eventos")
    fora = v.get("calendarios_sem_resposta")
    if fora:
        nome = fora[0] if isinstance(fora, list) else fora
        raise _sem_calendario(nome.get("nome") if isinstance(nome, dict) else nome)
    if not _cortou(v):
        return v["eventos"]
    if de == ate:
        raise _muitas("O dia " + de.strftime("%d/%m/%Y"))
    meio = de + (ate - de) // 2
    return _eventos(usar, de, meio) + _eventos(usar, meio + timedelta(days=1), ate)


def agenda(usar, hoje):
    """Os compromissos, as contas e a manutenção dos próximos 30 dias, sem as rotinas e os remédios. A ferramenta deixa de lado o calendário
    que o Home Assistant diz que está fora do ar: com um assim, ou antes de lerem o primeiro, a planilha fica como estava."""
    texto = usar("calendarios", {})  # fora do try: a frase de quando o app não respondeu também é um ValueError
    try:
        cals = [c for c in json.loads(texto)["calendarios"] if isinstance(c, dict)]
    except (ValueError, TypeError, KeyError):  # sem nenhum, vem um texto
        cals = []
    if not cals:
        raise ErroLista("O CronologIA ainda não leu os calendários. A planilha fica como estava.", depois=True)
    mudo = next((c for c in cals if c.get("fora_do_ar") and not c.get("oculto")), None)
    if mudo:
        raise _sem_calendario(mudo.get("nome"))
    ls = {(x.get("id"), x.get("data"), x.get("inicio")): x for x in _eventos(usar, hoje, hoje + timedelta(days=AGENDA_DIAS)) if x.get("modelo") not in FORA_DA_AGENDA}
    ls = sorted(ls.values(), key=lambda x: (str(x.get("data") or ""), str(x.get("inicio") or ""), str(x.get("titulo") or "")))
    return [Aba(1, "Próximos 30 dias", AGENDA, [
        [_dia(x.get("data")), _hora(x.get("inicio")), _hora(x.get("fim")), _txt(x.get("titulo")), _dia(x.get("ate") or x.get("termina")), _cap(x.get("quem") or x.get("de")),
         _txt(x.get("calendario")), _nota(x.get("local"), 200), _num(x.get("valor")), _cap(x.get("repete")), _nota(x.get("notas"))] for x in ls])]


# ---------------------------------------------------------------- o registro
Lista = namedtuple("Lista", "id app ferramentas nome arquivo ler")
LISTAS = (  # na ordem da tela; arquivo: o nome da planilha no Drive (só quando ela é criada: a pessoa pode mudar)
    Lista("lancamentos", "gerencia", ("lancamentos",), "Lançamentos", "Casa — Lançamentos", lancamentos),
    Lista("investimentos", "gerencia", ("investimentos",), "Investimentos", "Casa — Investimentos", investimentos),
    Lista("itens", "inventario", ("buscar_itens", "resumo"), "Itens da casa", "Casa — Itens", itens),
    Lista("compras", "economia", ("lista",), "Lista de compras", "Casa — Lista de compras", compras),
    Lista("tarefas", "resolvia", ("tarefas", "resumo"), "Tarefas", "Casa — Tarefas", tarefas),
    Lista("agenda", "cronologia", ("agenda", "calendarios"), "Agenda", "Casa — Agenda", agenda),
)
POR_ID = {x.id: x for x in LISTAS}
