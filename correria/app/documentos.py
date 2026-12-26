"""1.169.0: o texto da casa em HTML, para virar um documento do Google (planilhas.py): o Resumo do mês e um bloco do MemorIA.

O Google transforma o HTML num documento dele: os títulos viram títulos (e o índice ao lado), as listas viram listas. Todo o texto
passa pelo escape: um nome com < ou & aparece como foi escrito, nunca vira uma marca. As marcas das folhas do MemorIA (**negrito**,
++maior++, {cor:texto}, as caixas e os links [Nome](https://…)) saem como negrito, letra maior, cor, caixa e link. Só biblioteca
padrão."""
import re
from html import escape

from planilhas_ler import DIVIDIR, ErroLista, objeto, sem_numeros

MAX_LETRAS = 1_000_000  # um documento do Google vai até 1,02 milhão
CORTADA = "(continua: leia com memoria_ler_folha)"  # o fim de uma folha que não coube na leitura do bloco
# as cores das folhas do MemorIA no papel claro (o FORMAT_INK do format.js dele)
CORES = {"vermelho": "#c42a1f", "laranja": "#b45309", "verde": "#3f7a17", "azul": "#0b67a8", "lilas": "#6d3fd6"}
_FORMATO = re.compile(r"\*\*(?=\S)([^\n]*?\S)\*\*|\+\+(?=\S)([^\n]*?\S)\+\+|\{(" + "|".join(CORES) + r"):([^{}\n]+)\}")
_LINK = re.compile(r"\[([^\[\]\n]{1,200})\]\((https?://[^\s()<>]+(?:\([^\s()<>]*\)[^\s()<>]*)*)\)|(https?://[^\s<>\"]+)", re.I)
_CAIXA = re.compile(r"^([ \t]*)(☐|☑|\[ \]|\[[xX]\])[ \t]?")


def pagina(titulo, corpo):
    return f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{escape(titulo)}</title></head><body>{corpo}</body></html>'


def _formatado(t):
    """O texto com o negrito, o maior e as cores, um dentro do outro; o resto escapado."""
    out, de = "", 0
    for m in _FORMATO.finditer(t):
        out += escape(t[de:m.start()])
        if m.group(1) is not None:
            out += f"<b>{_formatado(m.group(1))}</b>"
        elif m.group(2) is not None:
            out += f'<span style="font-size:15pt">{_formatado(m.group(2))}</span>'
        else:
            out += f'<span style="color:{CORES[m.group(3)]}">{_formatado(m.group(4))}</span>'
        de = m.end()
    return out + escape(t[de:])


def linha_html(t):
    """Uma linha de uma folha: os links (só http e https) e as marcas."""
    out, de = "", 0
    for m in _LINK.finditer(t):
        nome, url = m.group(1), m.group(2) or m.group(3)
        resto = ""
        if not nome:  # um endereço solto: a pontuação do fim é da frase, menos o parêntese que ele mesmo abriu
            url, resto = re.fullmatch(r"(.*?)([.,;:!?)\]]*)", url).groups()
            while resto.startswith(")") and url.count("(") > url.count(")"):
                url, resto = url + ")", resto[1:]
        out += _formatado(t[de:m.start()]) + f'<a href="{escape(url)}">{_formatado(nome) if nome else escape(url)}</a>' + escape(resto)
        de = m.end()
    return out + _formatado(t[de:])


def sem_marcas(t):
    """O texto de um título, sem as marcas nem a metade de um emoji, que o corte do MemorIA deixa no fim de um nome comprido."""
    antes, t = None, t.encode("utf-8", "ignore").decode("utf-8")
    while antes != t:
        antes, t = t, _FORMATO.sub(lambda m: next(x for x in (m.group(1), m.group(2), m.group(4)) if x is not None), t)
    return _LINK.sub(lambda m: m.group(1) or m.group(3), t)


def folha_html(n, texto):
    """Uma folha: a primeira linha é o título (uma folha que começa com uma caixa chama Folha N) e cada linha, um parágrafo."""
    linhas = sem_numeros(texto).replace("\r", "").split("\n")
    i = next((k for k, l in enumerate(linhas) if l.strip()), None)
    if i is None:
        return ""
    com_caixa = bool(_CAIXA.match(linhas[i]))
    corpo = linhas[i if com_caixa else i + 1:]
    while corpo and not corpo[0].strip():
        corpo.pop(0)
    while corpo and not corpo[-1].strip():
        corpo.pop()
    out = f"<h2>{escape(f'Folha {n}' if com_caixa else sem_marcas(linhas[i].strip()))}</h2>"
    for l in corpo:
        c = _CAIXA.match(l)
        out += f"<p>{('☐ ' if c.group(2) in ('☐', '[ ]') else '☑ ') if c else ''}{linha_html(l[c.end():] if c else l)}</p>"
    return out


def bloco_html(nome, folhas):
    """Um bloco inteiro: o nome e cada folha, na ordem. folhas: [(o número, o texto)]."""
    return pagina(nome, f"<h1>{escape(sem_marcas(nome))}</h1>" + ("".join(folha_html(n, t) for n, t in folhas) or "<p>O bloco está vazio.</p>"))


def md_html(titulo, md):
    """O Markdown do Resumo do mês (#, ##, - com recuo, **negrito** e parágrafos)."""
    out, nivel = "", 0

    def ate(n):
        nonlocal out, nivel
        while nivel > n:
            out, nivel = out + "</li></ul>", nivel - 1

    for l in sem_numeros(md).split("\n"):
        t = re.match(r"(#{1,3}) +(.+)", l)
        item = re.match(r"( *)- (.*)", l)
        if item:
            n = min(len(item.group(1)) // 2 + 1, nivel + 1)
            if n > nivel:
                out, nivel = out + "<ul>", n
            else:
                ate(n)
                out += "</li>"
            out += "<li>" + _formatado(item.group(2))
            continue
        ate(0)
        if t:
            out += f"<h{len(t.group(1))}>{_formatado(t.group(2))}</h{len(t.group(1))}>"
        elif l.strip():
            out += f"<p>{_formatado(l.strip())}</p>"
    ate(0)
    return pagina(titulo, out)


def ler_bloco(usar, bloco):
    """(o nome, as folhas) de um bloco do MemorIA, inteiro: a leitura do bloco traz as últimas folhas até um tanto de texto, e as que
    faltam são lidas uma a uma. Se o bloco mudou no meio, ErroLista de agora."""
    v = objeto(usar, "ler_bloco", {"bloco": bloco})
    vieram = {int(x.get("n") or 0): x for x in v.get("folhas") or [] if isinstance(x, dict)}
    folhas, letras = [], 0
    for n in range(1, int(v.get("folhas_no_bloco") or 0) + 1):
        x = vieram.get(n)
        texto = x.get("texto") if x else None
        if not isinstance(texto, str) or texto.endswith(CORTADA):
            f = objeto(usar, "ler_folha", {"folha": x["id"]} if x and x.get("id") else {"bloco": bloco, "numero": n})
            texto = f.get("texto")
            if not isinstance(texto, str) or f.get("bloco_id") != v.get("id"):
                raise ErroLista("O bloco mudou no meio da leitura.", depois=True)
        letras += len(texto)
        if letras > MAX_LETRAS:
            raise ErroLista("O bloco é grande demais para um documento do Google. O documento fica como estava.", passo=DIVIDIR)
        folhas.append((n, texto))
    return str(v.get("nome") or "Bloco"), folhas
