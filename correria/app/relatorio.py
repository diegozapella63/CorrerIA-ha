"""1.107.0: Relatório das rondas do CorrerIA (dados JSON para a tela + geração de PDF A4).

1.108.0: o cabeçalho e o pé no padrão da família (o PADROES.md, «Relatórios»): o cartão com a faixa na cor do app,
o ícone (o raio no quadrado inclinado), Correr**IA** · o que é o app, o título, a ronda e quando; no pé de cada página,
a marca da CorrerIA Code como no Sobre, com o número da página.

1.127.0: os gráficos da casa (a Saúde da casa, a Carga por pessoa, O que piorou no mês, o Orçamento × realizado e O que
acaba em 14 dias), os mesmos dos Gráficos: o servidor manda em dados["casa"] o que o indicadores.tela devolve para a tela
(os de dados e, dos outros, o porquê), e o PDF desenha cada um como a tela, com a frase na cor do sinal."""
import math
from datetime import date, datetime, timedelta
from functools import partial

import pdf

O_QUE_E = "os apps na Conversa, no WhatsApp e em outras IAs"
# O raio da marca (o mesmo do Sobre e dos relatórios dos outros apps), num quadrado de 24.
RAIO = [(13, 2), (3, 14), (12, 14), (11, 22), (21, 10), (12, 10)]
# os ícones da tela do relatório (os mesmos do app.js), para o PDF ficar igual à tela (o dono: "nos relatórios pdf não tem
# os icones, igual da tela mesmo, pq? isso vale para todos os apps")
ICONES = {
    "ronda": '<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>',
    "alert": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "casa": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "gauge": '<path d="m12 14 4-4"/><path d="M3.3 19a10 10 0 1 1 17.4 0"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 16v-4M12 8h.01"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "trending-up": '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    "wallet": '<path d="M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a1 1 0 0 1-1-1V7Z"/><path d="M4 7V6a2 2 0 0 1 2-2h10"/><circle cx="16" cy="13.5" r="1.3"/>',
    "hourglass": '<path d="M5 22h14M5 2h14"/><path d="M17 22v-4.2a2 2 0 0 0-.6-1.4L12 12l-4.4 4.4a2 2 0 0 0-.6 1.4V22"/><path d="M7 2v4.2a2 2 0 0 0 .6 1.4L12 12l4.4-4.4a2 2 0 0 0 .6-1.4V2"/>',
}
# 1.127.0: o ícone de cada gráfico da casa (o CASA_IC do app.js)
CASA_IC = {"saude_da_casa": "activity", "carga_por_pessoa": "users", "o_que_piorou": "trending-up", "orcamento_realizado": "wallet",
           "acaba_14_dias": "hourglass"}


def anel_svg(feitos, total):
    """O anel do «Quantos de quantos» (o PADROES.md) em 24 x 24: o fundo e o feito, a partir do alto, no sentido do relógio."""
    p = 0 if total <= 0 else max(0.0, min(1.0, feitos / total))
    if p >= 0.9999:
        return '<circle cx="12" cy="12" r="10"/>'
    if p <= 0:
        return ""
    a = math.radians(-90 + 360 * p)
    return f'<path d="M12 2A10 10 0 {1 if p > 0.5 else 0} 1 {12 + 10 * math.cos(a):.3f} {12 + 10 * math.sin(a):.3f}"/>'

# 1.159.0 (o PADROES.md, «O mesmo Período nos Gráficos e no Relatório»): os nomes da família, na ordem dela, os mesmos da tela
# (REL_PERIODOS do app.js) e do PDF; e o Outro (o dono: "filtros por data também precisam de um Outro"), com as duas datas
PERIODOS = {"7d": "Últimos 7 dias", "mes": "Este mês", "mes-passado": "Mês passado", "30d": "Últimos 30 dias", "90d": "Últimos 3 meses", "tudo": "Tudo"}


def _br(d):
    if isinstance(d, datetime):
        d = d.date()
    return d.strftime("%d/%m/%Y") if isinstance(d, date) else str(d or "")


def _hora(iso):
    try:
        dt = datetime.fromisoformat(str(iso))
        return dt.strftime("%d/%m/%Y %H:%M"), dt.date()
    except ValueError:
        return str(iso or "")[:16], None


def periodo_faixa(chave="30d", agora=None, de="", ate=""):
    """(o primeiro dia ou None, o último, o texto que diz o período): «Últimos 30 dias · 24/11/2026 a 23/12/2026», «Tudo» ou, no
    outro (de e ate, AAAA-MM-DD), só as datas. ValueError quando elas não são um período."""
    hoje = (agora or datetime.now()).date()
    ini, fim = hoje - timedelta(days=29), hoje
    if chave == "outro":
        try:
            ini, fim = date.fromisoformat(str(de)[:10]), date.fromisoformat(str(ate)[:10])
        except ValueError:
            raise ValueError("Escolha o De e o Até do período.") from None
        if ini > fim:
            raise ValueError("O De precisa ser antes do Até.")
    elif chave == "7d":
        ini = hoje - timedelta(days=6)
    elif chave == "mes":
        ini = hoje.replace(day=1)
    elif chave == "mes-passado":
        fim = hoje.replace(day=1) - timedelta(days=1)
        ini = fim.replace(day=1)
    elif chave == "90d":
        ini = hoje - timedelta(days=89)
    elif chave == "tudo":
        return None, hoje, PERIODOS["tudo"]
    datas = _br(ini) if ini == fim else f"{_br(ini)} a {_br(fim)}"
    return ini, fim, datas if chave == "outro" else f"{PERIODOS.get(chave, PERIODOS['30d'])} · {datas}"


def dados_relatorio(historico, disps, com_prazo, prazos=None, nomes_rondas=None, periodo="30d", ronda_id="", agora=None, de="", ate=""):
    """Monta os dados estruturados do relatório das rondas. com_prazo (1.158.0; antes, só as atrasadas): as rondas e os cômodos
    que têm prazo, [{ronda, nome, onde, dias, prazo, atrasada}] (o rondas_com_prazo do servidor). de e ate: as datas do outro."""
    agora = agora or datetime.now()
    ini, fim, texto = periodo_faixa(periodo, agora, de, ate)
    prazos = prazos or {}
    nomes = dict(nomes_rondas or {})
    for r in disps or []:
        if r.get("id"):
            nomes.setdefault(r["id"], r.get("nome") or r["id"])

    opcoes = [{"id": r["id"], "nome": r.get("nome") or r["id"]} for r in (disps or []) if r.get("id")]
    conhecidos = {o["id"] for o in opcoes}
    for x in historico or []:
        rid = str(x.get("ronda") or "")
        if rid and rid not in conhecidos:
            opcoes.append({"id": rid, "nome": nomes.get(rid, rid)})
            conhecidos.add(rid)

    hist_filtrado = []
    por_ronda_map = {}
    por_comodo_map = {}
    por_pessoa_map = {}
    perguntas_total = 0
    primeira = None  # o dia da primeira ronda do Tudo: é com ele que o Outro abre o De

    for x in reversed(historico or []):
        rid = str(x.get("ronda") or "")
        if ronda_id and rid != ronda_id:
            continue
        quando_txt, dt = _hora(x.get("em"))
        if dt is None:
            continue
        if ini and dt < ini:
            continue
        if fim and dt > fim:
            continue
        primeira = min(primeira or dt, dt)
        onde = str(x.get("onde") or "")
        pessoa = str(x.get("pessoa") or "").strip() or "Sem nome"
        perg = int(x.get("perguntas") or 0)
        perguntas_total += perg
        nome_r = nomes.get(rid, rid or "Ronda")
        hist_filtrado.append({
            "ronda": rid,
            "nome": nome_r,
            "onde": onde,
            "em": str(x.get("em") or ""),
            "quando": quando_txt,
            "pessoa": pessoa,
            "perguntas": perg,
        })
        rr = por_ronda_map.setdefault(rid, {"id": rid, "nome": nome_r, "vezes": 0, "ultima": quando_txt, "prazo": int(prazos.get(rid, 0) or 0)})
        rr["vezes"] += 1
        if onde:
            rc = por_comodo_map.setdefault(onde, {"nome": onde, "vezes": 0, "ultima": quando_txt})
            rc["vezes"] += 1
        rp = por_pessoa_map.setdefault(pessoa, {"nome": pessoa, "vezes": 0})
        rp["vezes"] += 1

    seguidas = [a for a in (com_prazo or []) if not ronda_id or a.get("ronda") == ronda_id]
    atras_filtradas = [
        {
            "ronda": a.get("ronda") or "",
            "nome": a.get("nome") or nomes.get(a.get("ronda") or "", a.get("ronda") or "Ronda"),
            "onde": a.get("onde") or "",
            "dias": a.get("dias"),
            "prazo": int(a.get("prazo") or 0),
        }
        for a in seguidas
        if a.get("atrasada")
    ]

    por_ronda = sorted(por_ronda_map.values(), key=lambda i: (-i["vezes"], i["nome"].lower()))
    por_comodo = sorted(por_comodo_map.values(), key=lambda i: (-i["vezes"], i["nome"].lower()))
    por_pessoa = sorted(por_pessoa_map.values(), key=lambda i: (-i["vezes"], i["nome"].lower()))

    return {
        "periodo": {
            "chave": periodo,
            "texto": texto,
            "de": (ini or primeira or fim).isoformat(),
            "ate": fim.isoformat(),
        },
        "ronda": ronda_id,
        "ronda_nome": nomes.get(ronda_id, "Todas as rondas") if ronda_id else "Todas as rondas",
        "opcoes": opcoes,
        "resumo": {
            "feitas": len(hist_filtrado),
            "atrasadas": len(atras_filtradas),
            "em_dia": len(seguidas) - len(atras_filtradas),  # 1.158.0: das que têm prazo (eram todas as rondas, até as nunca feitas)
            "com_prazo": len(seguidas),
            "comodos": len(por_comodo),
            "perguntas": perguntas_total,
        },
        "atrasadas": atras_filtradas,
        "por_ronda": por_ronda,
        "por_comodo": por_comodo,
        "por_pessoa": por_pessoa,
        "historico": hist_filtrado[:120],
        "historico_total": len(hist_filtrado),
    }


# 1.166.0: a Ordem dos cartões do Relatório. Os cartões na ordem de sempre; os gráficos da casa (casa:<id>) entram antes do Histórico
CARTOES = ("resumo", "atrasadas", "rondas", "comodos", "pessoas", "historico")
SEM_CARTOES = "Todos os cartões estão escondidos. Mostre algum em Ordem dos cartões."  # a mesma frase da tela, e a dos outros apps


def em_ordem(ids, ordem):
    """Os cartões (na ordem de sempre) na ordem guardada; o que não está nela fica no lugar de sempre: a conta do
    ordenarCartoes da tela, para o PDF sair igual."""
    pos = {x: i for i, x in enumerate(ordem or ())}
    out = sorted((x for x in ids if x in pos), key=pos.get)
    for i, x in enumerate(ids):
        if x not in pos:
            out.insert(min(i, len(out)), x)
    return out


def gerar_pdf(dados, cor="#FF5A4F", agora=None, ordem=(), ocultos=()):
    """Gera o PDF A4 do relatório das rondas usando pdf.Documento. ordem e ocultos (1.166.0): a Ordem dos cartões da tela."""
    agora = agora or datetime.now()
    cor_rgb = pdf.cor_rgb(cor if str(cor or "").startswith("#") and len(str(cor)) == 7 else "#FF5A4F")
    ink = pdf.cor_rgb("#151922")
    muted = pdf.cor_rgb("#667085")
    line = pdf.cor_rgb("#E2E6EC")
    bg = pdf.cor_rgb("#F7F8FA")
    bar_bg = pdf.cor_rgb("#EEF1F6")
    danger = pdf.cor_rgb("#C62828")

    T = tuple(c * 0.62 for c in cor_rgb)  # o IA do nome, um tom mais escuro da cor do app

    doc = pdf.Documento(titulo="Relatório · CorrerIA", autor="CorrerIA")  # 1.142.2: só «Relatório», como no alto
    M = 42.0
    W = doc.largura_pagina - 2 * M
    BOTTOM = doc.altura_pagina - 64
    y = M

    def cabe(h):
        nonlocal y
        if y + h > BOTTOM:
            doc.nova_pagina()
            doc.texto(M, M + 10, "Relatório · CorrerIA", 9, False, muted)  # 1.158.0: da segunda folha em diante, de que relatório é
            y = M + 26

    def marca(cx, cy, esc):
        """O raio no quadrado inclinado (a marca do Sobre), com o centro em (cx, cy); esc=1 tem 16 de lado."""
        ang = math.radians(-8)

        def gira(px, py):
            return (cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang))

        quad = []
        for ox, oy, ini in ((4, 4, 0), (-4, 4, 90), (-4, -4, 180), (4, -4, 270)):
            for j in range(7):
                t = math.radians(ini + j * 15)
                quad.append(gira((ox + 4 * math.cos(t)) * esc, (oy + 4 * math.sin(t)) * esc))
        doc.poligono(quad, cor_rgb)
        doc.poligono([gira((px - 12) * 0.46 * esc, (py - 12) * 0.46 * esc) for px, py in RAIO], pdf.cor_rgb("#1a1210"))

    # O cabeçalho dos relatórios dos apps: a faixa na cor do app, o ícone, o app, o título, a contagem e quando.
    per = dados["periodo"]
    feitas = dados["resumo"]["feitas"]
    h = 88
    doc.retangulo(M, y, W, h, borda=line, fundo=bg, esp=0.8, raio=10)
    doc.retangulo(M, y, 5, h, fundo=cor_rgb)
    marca(M + 44, y + 44, 2.8)
    tx = M + 84
    w1 = pdf.largura("Correr", 15, True)
    doc.texto(tx, y + 24, "Correr", 15, True, ink)
    doc.texto(tx + w1, y + 24, "IA", 15, True, T)
    doc.texto(tx + w1 + pdf.largura("IA", 15, True) + 6, y + 24, f"· {O_QUE_E}", 10, False, muted)
    doc.texto(tx, y + 52, "Relatório", 22, True, ink)  # 1.139.0: o mesmo nome da tela
    contagem = f"{feitas} {'ronda feita' if feitas == 1 else 'rondas feitas'}"
    partes = [dados["ronda_nome"] if dados.get("ronda") else "", contagem, per["texto"], agora.strftime("%d/%m/%Y às %H:%M")]
    linhas = [""]
    for p in filter(None, partes):  # 1.159.0: com o nome do período, em duas linhas quando não cabe numa
        junto = f"{linhas[-1]} · {p}" if linhas[-1] else p
        if linhas[-1] and pdf.largura(junto, 10) > M + W - 14 - tx:
            linhas.append(p)
        else:
            linhas[-1] = junto
    for k, t in enumerate(linhas):
        doc.texto(tx, y + (72 if len(linhas) == 1 else 67) + 13 * k, pdf.cortar(t, M + W - 14 - tx, 10), 10, False, muted)
    y += h + 14

    # cada número no cartão dele, como na tela: o ícone num quadrado na cor do app (o atrasado em vermelho) e o nome em cima,
    # o número embaixo e a linha pequena; o Em dia com o anel das que têm prazo
    r = dados["resumo"]
    kpis = [
        ("Rondas feitas", str(r["feitas"]), f"{r['perguntas']} {'etapa' if r['perguntas'] == 1 else 'etapas'}"),
        ("Atrasadas", str(r["atrasadas"]), "precisa de atenção" if r["atrasadas"] == 1 else "precisam de atenção" if r["atrasadas"]
         else "tudo em dia" if r["com_prazo"] else "nenhum prazo vencido"),
        ("Em dia", str(r["em_dia"]), f"de {r['com_prazo']} com prazo" if r["com_prazo"] else "nenhuma com prazo"),
        ("Cômodos", str(r["comodos"]), "checados no período"),
    ]
    claro = tuple(1 - 0.14 * (1 - c) for c in cor_rgb)
    claro_p = tuple(1 - 0.12 * (1 - c) for c in danger)
    kw = (W - 24) / 4
    icones = ("ronda", "alert", "check", "casa")

    def numeros():
        nonlocal y
        cabe(82)
        for i, (lbl, val, sub) in enumerate(kpis):
            x = M + i * (kw + 8)
            ruim = lbl == "Atrasadas" and r["atrasadas"]
            doc.retangulo(x, y, kw, 66, borda=line, fundo=(1, 1, 1), esp=0.7, raio=8)
            doc.icone_quadro(x + 10, y + 9, 17, ICONES[icones[i]], danger if ruim else T, claro_p if ruim else claro)
            doc.texto(x + 33, y + 21, pdf.cortar(lbl, kw - 43, 8.5), tam=8.5, cor=muted)
            doc.texto(x + 10, y + 45, val, tam=16, negrito=True, cor=danger if ruim else ink)
            doc.texto(x + 10, y + 58, pdf.cortar(sub, kw - 20, 8), tam=8, cor=muted)
            if lbl == "Em dia" and r["com_prazo"]:
                tot = r["com_prazo"]
                ax, ay, lado = x + kw - 10 - 30, y + 27, 30
                doc.icone(ax, ay, lado, '<circle cx="12" cy="12" r="10"/>', line, 3)
                feito = anel_svg(r["em_dia"], tot)
                if feito:
                    doc.icone(ax, ay, lado, feito, danger if r["atrasadas"] else pdf.cor_rgb("#1a7f37"), 3)
                t = f"{r['em_dia']}/{tot}"
                doc.texto(ax + lado / 2, ay + lado / 2 + 2.6, t, 7 if len(t) > 5 else 7.6, True, ink, "centro")
        y += 82

    def secao(titulo, icone="ronda", primeira=24):
        nonlocal y
        cabe(38 + primeira)  # 1.158.0: o título da seção nunca fica sozinho no pé da folha
        y += 4
        doc.icone_quadro(M, y, 19, ICONES[icone], T, claro)
        doc.texto(M + 26, y + 14, titulo, tam=12.5, negrito=True, cor=ink)
        doc.linha(M, y + 24, M + W, y + 24, cor=line, esp=0.7)
        y += 34

    def atrasadas():
        nonlocal y
        secao("Rondas atrasadas", "alert")
        for a in dados["atrasadas"]:
            cabe(22)
            nome = f"{a['nome']} — {a['onde']}" if a["onde"] else a["nome"]
            dias_txt = "nunca feita" if a["dias"] is None else f"há {a['dias']} dias (prazo {a['prazo']} d)"
            doc.texto(M, y + 10, pdf.cortar(nome, W - 150, 9.5, True), tam=9.5, negrito=True, cor=ink)
            doc.texto(M + W, y + 10, dias_txt, tam=9, negrito=True, cor=danger, alinhar="direita")
            y += 18
        y += 6

    def barras(titulo, lista, icone):
        nonlocal y
        secao(titulo, icone)
        mx = max(1, *(i["vezes"] for i in lista))
        for i in lista:
            cabe(24)
            rot = f"{i['vezes']}x" + (f" · última {i['ultima'][:10]}" if i.get("ultima") else "")
            doc.texto(M, y + 9, pdf.cortar(i["nome"], W - 130, 9.5, True), tam=9.5, negrito=True, cor=ink)
            doc.texto(M + W, y + 9, rot, tam=9, negrito=True, cor=ink, alinhar="direita")
            doc.retangulo(M, y + 13, W, 5, fundo=bar_bg, raio=2.5)
            bw = max(4, round((i["vezes"] / mx) * W))
            doc.retangulo(M, y + 13, bw, 5, fundo=cor_rgb, raio=2.5)
            y += 24
        y += 6

    # 1.127.0: os gráficos da casa, como nos Gráficos (o CASA_CORPO do app.js): o título com o ícone, a frase com a bolinha na
    # cor do sinal e as linhas de cada um; sem os números, o porquê
    good = pdf.cor_rgb("#1a7f37")
    sinal_cor = {"bom": good, "ruim": danger}

    def porque(txt):
        nonlocal y
        linhas = pdf.quebrar(txt, W - 16, 8.8)
        cabe(len(linhas) * 12 + 4)
        doc.icone(M, y + 1.5, 10, ICONES["info"], muted, 2)
        for ln in linhas:
            doc.texto(M + 16, y + 9.5, ln, 8.8, cor=muted)
            y += 12
        y += 3

    def frase(txt, sinal):
        nonlocal y
        linhas = pdf.quebrar(txt, W - 14, 9.6)
        cabe(len(linhas) * 13 + 6)
        doc.retangulo(M + 1, y + 3.5, 6, 6, fundo=sinal_cor.get(sinal, muted), raio=3)
        for ln in linhas:
            doc.texto(M + 14, y + 10, ln, 9.6, cor=ink)
            y += 13
        y += 6

    def linha_valor(titulo, sub, valor, ruim=False):
        nonlocal y
        cabe(28 if sub else 19)
        vw = pdf.largura(valor, 9.5, True)
        doc.texto(M, y + 10, pdf.cortar(titulo, W - vw - 20, 9.5, True), 9.5, True, ink)
        doc.texto(M + W, y + 10, valor, 9.5, True, danger if ruim else ink, "direita")
        if sub:
            doc.texto(M, y + 21.5, pdf.cortar(sub, W - vw - 20, 8.3), 8.3, cor=muted)
        y += 28 if sub else 19

    def trilho(x, w, n, mx, cor):
        doc.retangulo(x, y, w, 5, fundo=bar_bg, raio=2.5)
        if mx > 0 and n > 0:
            doc.retangulo(x, y, max(3, round(n / mx * w)), 5, fundo=cor, raio=2.5)

    def sub_de(x):
        return " · ".join(s for s in (x.get("nome"), x.get("detalhe")) if s)

    def corpo_saude(g):
        nonlocal y
        cabe(36)
        nota = str(g["nota"])
        doc.texto(M, y + 26, nota, 28, True, sinal_cor.get(g["sinal"], ink))
        doc.texto(M + pdf.largura(nota, 28, True) + 6, y + 26, "de 100", 10, cor=muted)
        y += 38
        for a in g["apps"]:
            cabe(20)
            txt = f"{a['ruins']} de {a['total']} {'pede' if a['ruins'] == 1 else 'pedem'} atenção" if a["ruins"] else "tudo bem"
            doc.texto(M, y + 9, pdf.cortar(a["nome"], 104, 9.5, True), 9.5, True, ink)
            doc.texto(M + W, y + 9, txt, 8.5, False, muted, "direita")
            yb, y = y, y + 4.5
            trilho(M + 112, W - 112 - 140, a["total"] - a["ruins"], a["total"], cor_rgb if a["ruins"] else good)
            y = yb + 20
        if g["linhas"]:
            cabe(10)
            doc.linha(M, y + 2, M + W, y + 2, cor=line, esp=0.6)
            y += 10
            for x in g["linhas"]:
                linha_valor(x["titulo"], sub_de(x), x["valor"], True)

    def corpo_carga(g):
        nonlocal y
        feitas = [sum(x["valor"] for x in p["numeros"] if x["id"] == "feitas_30_dias") for p in g["pessoas"]]
        mx = max([0, *feitas])
        for p, f in zip(g["pessoas"], feitas):
            linhas = pdf.quebrar(p["texto"], W, 8.3)
            cabe(16 + len(linhas) * 11)
            doc.texto(M, y + 9, pdf.cortar(p["nome"], 104, 9.5, True), 9.5, True, ink)
            if mx:
                yb, y = y, y + 4.5
                trilho(M + 112, W - 112, f, mx, cor_rgb)
                y = yb
            y += 15
            for ln in linhas:
                doc.texto(M, y + 8, ln, 8.3, cor=danger if p.get("atrasadas") else muted)
                y += 11
            y += 5

    def corpo_orcamento(g):
        nonlocal y
        for x in g["linhas"]:
            cabe(34)
            mx = max(x["realizado"], x["orcamento"])
            doc.texto(M, y + 9, pdf.cortar(x["titulo"], 104, 9.5, True), 9.5, True, ink)
            yb, y = y, y + 4.5
            trilho(M + 112, W - 112, x["realizado"], mx, danger if x["acima"] else cor_rgb)
            if mx:
                ox = M + 112 + round(x["orcamento"] / mx * (W - 112))
                doc.retangulo(ox - 0.8, y - 2.5, 1.6, 10, fundo=ink)
            y = yb + 15
            txt = f"{x['texto_realizado']} de {x['texto_orcamento']}" + "".join(f" · {o['nome']}: {o['valor']}" for o in x.get("outros") or [])
            doc.texto(M + 112, y + 8, pdf.cortar(txt, W - 112, 8.3), 8.3, cor=danger if x["acima"] else muted)
            y += 19
        cabe(16)
        doc.retangulo(M + 2, y + 2, 1.6, 9, fundo=ink)
        doc.texto(M + 10, y + 9.5, "a média do gasto da casa nos 3 últimos meses", 8.3, cor=muted)
        y += 16

    def grafico_casa(g):
        nonlocal y
        cabe(100)  # o título, a frase e o começo do gráfico na mesma folha
        doc.icone_quadro(M, y, 17, ICONES[CASA_IC.get(g["id"], "gauge")], T, claro)
        doc.texto(M + 24, y + 12.5, pdf.cortar(g["titulo"], W - 24, 11, True), 11, True, ink)
        y += 26
        if g.get("vazio"):
            for v in g["vazio"]:
                porque(v)
        else:
            if g.get("frase"):
                frase(g["frase"], g.get("sinal"))
            if g["id"] == "saude_da_casa":
                corpo_saude(g)
            elif g["id"] == "carga_por_pessoa":
                corpo_carga(g)
            elif g["id"] == "orcamento_realizado":
                corpo_orcamento(g)
            elif g["id"] == "o_que_piorou":
                for x in g["linhas"]:
                    linha_valor(x["titulo"], x["nome"], f"de {x['antes']} para {x['agora']}", True)
            else:  # acaba_14_dias
                for x in g.get("linhas") or []:
                    linha_valor(x["titulo"], sub_de(x), x["valor"], x.get("sinal") == "ruim")
        for v in g.get("faltam") or []:
            porque(v)
        y += 12

    def historico():
        nonlocal y
        secao(f"Histórico ({dados['historico_total']})", "clock")
        for h in dados["historico"]:
            linha = f"{h['quando']} — {h['nome']}" + (f" ({h['onde']})" if h["onde"] else "") + f" · {h['pessoa']}"
            linhas = pdf.quebrar(linha, W, 9.2)
            cabe(len(linhas) * 13 + 4)
            for ln in linhas:
                doc.texto(M, y + 9, ln, tam=9.2, cor=ink)
                y += 13
            y += 2

    # 1.166.0: os cartões que têm o que mostrar, na ordem da tela e sem os escondidos. Os gráficos da casa que ficam juntos vão
    # embaixo de um título só (1.137.0: sem a nota de baixo; o dono: "trirar esse texto perdido")
    da_casa = {f"casa:{g['id']}": g for g in dados.get("casa") or []}
    secoes = {"resumo": numeros}
    if dados["atrasadas"]:
        secoes["atrasadas"] = atrasadas
    for cartao, titulo, lista, icone in (("rondas", "Por ronda", dados["por_ronda"], "ronda"), ("comodos", "Por cômodo", dados["por_comodo"], "casa"),
                                         ("pessoas", "Por pessoa", dados["por_pessoa"] if len(dados["por_pessoa"]) > 1 else [], "users")):
        if lista:
            secoes[cartao] = partial(barras, titulo, lista, icone)
    if dados["historico"]:
        secoes["historico"] = historico
    vao = [x for x in em_ordem([*CARTOES[:-1], *da_casa, CARTOES[-1]], ordem) if x not in ocultos and (x in secoes or x in da_casa)]
    for antes, x in zip(["", *vao], vao):
        if x in secoes:
            secoes[x]()
            continue
        if antes not in da_casa:
            secao("Gráficos da casa", "gauge", 100)
        grafico_casa(da_casa[x])
    if not vao:
        doc.texto(M, y + 10, SEM_CARTOES, 10, False, muted)

    # No pé de cada página, a marca da CorrerIA Code como no Sobre (no meio) e o número da página.
    n = len(doc.paginas)
    oque = "DESENVOLVIMENTO DE SOFTWARES"
    nome_w = pdf.largura("CorrerIA Code", 10.5, True)
    bloco = 16 + 8 + max(nome_w, pdf.largura(oque, 6, True) + 0.9 * (len(oque) - 1))
    for k in range(n):
        doc.ir_para(k)
        fy = doc.altura_pagina - 34
        doc.linha(M, fy - 16, M + W, fy - 16, cor=line, esp=0.8)
        bx = doc.largura_pagina / 2 - bloco / 2
        marca(bx + 8, fy + 1, 1)
        tx = bx + 24
        doc.texto(tx, fy, "Correr", 10.5, True, ink)
        doc.texto(tx + pdf.largura("Correr", 10.5, True), fy, "IA", 10.5, True, T)
        doc.texto(tx + pdf.largura("CorrerIA", 10.5, True), fy, " Code", 10.5, True, ink)
        doc.texto(tx, fy + 9, oque, 6, True, muted, espaco=0.9)
        if n > 1:
            doc.texto(M + W, fy + 4, f"página {k + 1} de {n}", 8, False, muted, "direita")

    return doc.bytes()
