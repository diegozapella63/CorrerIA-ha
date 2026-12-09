"""1.107.0: Relatório das rondas do CorrerIA (dados JSON para a tela + geração de PDF A4)."""
from datetime import date, datetime, timedelta

import pdf

_MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")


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


def periodo_faixa(chave="30d", agora=None):
    """Devolve (inicio_date ou None, fim_date, label)."""
    hoje = (agora or datetime.now()).date()
    if chave == "7d":
        return hoje - timedelta(days=6), hoje, "Últimos 7 dias"
    if chave == "mes":
        ini = hoje.replace(day=1)
        return ini, hoje, f"{_MESES[hoje.month - 1].upper()}/{hoje.year}"
    if chave == "mes-passado":
        fim = hoje.replace(day=1) - timedelta(days=1)
        ini = fim.replace(day=1)
        return ini, fim, f"{_MESES[ini.month - 1].upper()}/{ini.year}"
    if chave == "90d":
        return hoje - timedelta(days=89), hoje, "Últimos 3 meses"
    if chave == "tudo":
        return None, hoje, "Todo o histórico"
    return hoje - timedelta(days=29), hoje, "Últimos 30 dias"


def dados_relatorio(historico, disps, atrasadas, prazos=None, nomes_rondas=None, periodo="30d", ronda_id="", agora=None):
    """Monta os dados estruturados do relatório das rondas."""
    agora = agora or datetime.now()
    ini, fim, label = periodo_faixa(periodo, agora)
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

    atras_filtradas = [
        {
            "ronda": a.get("ronda") or "",
            "nome": a.get("nome") or nomes.get(a.get("ronda") or "", a.get("ronda") or "Ronda"),
            "onde": a.get("onde") or "",
            "dias": a.get("dias"),
            "prazo": int(a.get("prazo") or 0),
        }
        for a in (atrasadas or [])
        if not ronda_id or a.get("ronda") == ronda_id
    ]

    por_ronda = sorted(por_ronda_map.values(), key=lambda i: (-i["vezes"], i["nome"].lower()))
    por_comodo = sorted(por_comodo_map.values(), key=lambda i: (-i["vezes"], i["nome"].lower()))
    por_pessoa = sorted(por_pessoa_map.values(), key=lambda i: (-i["vezes"], i["nome"].lower()))

    rondas_disp = [r for r in (disps or []) if not ronda_id or r.get("id") == ronda_id]
    atras_ids = {a["ronda"] for a in atras_filtradas}
    em_dia = sum(1 for r in rondas_disp if r.get("id") not in atras_ids)

    return {
        "periodo": {
            "chave": periodo,
            "label": label,
            "inicio": _br(ini) if ini else "Início",
            "fim": _br(fim),
        },
        "ronda": ronda_id,
        "ronda_nome": nomes.get(ronda_id, "Todas as rondas") if ronda_id else "Todas as rondas",
        "opcoes": opcoes,
        "resumo": {
            "feitas": len(hist_filtrado),
            "atrasadas": len(atras_filtradas),
            "em_dia": em_dia,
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


def gerar_pdf(dados, cor="#FF5A4F", agora=None):
    """Gera o PDF A4 do relatório das rondas usando pdf.Documento."""
    agora = agora or datetime.now()
    cor_rgb = pdf.cor_rgb(cor if str(cor or "").startswith("#") and len(str(cor)) == 7 else "#FF5A4F")
    ink = pdf.cor_rgb("#151922")
    muted = pdf.cor_rgb("#667085")
    line = pdf.cor_rgb("#E2E6EC")
    bg = pdf.cor_rgb("#F7F8FA")
    bar_bg = pdf.cor_rgb("#EEF1F6")
    danger = pdf.cor_rgb("#C62828")

    doc = pdf.Documento(titulo="Relatório de Rondas · CorrerIA", autor="CorrerIA")
    M = 42.0
    W = doc.largura_pagina - 2 * M
    BOTTOM = 795.0
    y = M

    def cabe(h):
        nonlocal y
        if y + h > BOTTOM:
            doc.nova_pagina()
            y = M

    # Cabeçalho
    doc.retangulo(M, y, W, 68, borda=line, fundo=bg, esp=0.8, raio=10)
    doc.retangulo(M, y, 6, 68, fundo=cor_rgb, raio=3)
    doc.texto(M + 18, y + 18, "CORRERIA  ·  RELATÓRIO DE RONDAS", tam=9, negrito=True, cor=cor_rgb)
    per = dados["periodo"]
    doc.texto(M + 18, y + 36, f"{dados['ronda_nome']} · {per['label']}", tam=14.5, negrito=True, cor=ink)
    doc.texto(M + 18, y + 54, f"Gerado em {agora.strftime('%d/%m/%Y às %H:%M')} · {per['inicio']} a {per['fim']}", tam=9.2, cor=muted)
    y += 84

    # KPIs
    r = dados["resumo"]
    kpis = [
        ("Rondas feitas", str(r["feitas"]), f"{r['perguntas']} etapas"),
        ("Atrasadas", str(r["atrasadas"]), "precisam de atenção" if r["atrasadas"] else "tudo em dia"),
        ("Em dia", str(r["em_dia"]), "rondas configuradas"),
        ("Cômodos", str(r["comodos"]), "checados no período"),
    ]
    kw = (W - 24) / 4
    for i, (lbl, val, sub) in enumerate(kpis):
        x = M + i * (kw + 8)
        doc.retangulo(x, y, kw, 54, borda=line, fundo=(1, 1, 1), esp=0.7, raio=8)
        doc.texto(x + 10, y + 15, lbl, tam=8.5, cor=muted)
        doc.texto(x + 10, y + 34, val, tam=16, negrito=True, cor=danger if lbl == "Atrasadas" and r["atrasadas"] else ink)
        doc.texto(x + 10, y + 46, pdf.cortar(sub, kw - 20, 8), tam=8, cor=muted)
    y += 70

    def secao(titulo):
        nonlocal y
        cabe(36)
        y += 4
        doc.texto(M, y + 12, titulo, tam=12.5, negrito=True, cor=ink)
        doc.linha(M, y + 18, M + W, y + 18, cor=line, esp=0.7)
        y += 28

    if dados["atrasadas"]:
        secao("Rondas atrasadas")
        for a in dados["atrasadas"]:
            cabe(22)
            nome = f"{a['nome']} — {a['onde']}" if a["onde"] else a["nome"]
            dias_txt = "nunca feita" if a["dias"] is None else f"há {a['dias']} dias (prazo {a['prazo']} d)"
            doc.texto(M, y + 10, pdf.cortar(nome, W - 150, 9.5, True), tam=9.5, negrito=True, cor=ink)
            doc.texto(M + W, y + 10, dias_txt, tam=9, negrito=True, cor=danger, alinhar="direita")
            y += 18
        y += 6

    def barras(titulo, lista):
        nonlocal y
        if not lista:
            return
        secao(titulo)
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

    barras("Por ronda", dados["por_ronda"])
    barras("Por cômodo", dados["por_comodo"])
    if len(dados["por_pessoa"]) > 1:
        barras("Por pessoa", dados["por_pessoa"])

    if dados["historico"]:
        secao(f"Histórico ({dados['historico_total']})")
        for h in dados["historico"]:
            linha = f"{h['quando']} — {h['nome']}" + (f" ({h['onde']})" if h["onde"] else "") + f" · {h['pessoa']}"
            linhas = pdf.quebrar(linha, W, 9.2)
            cabe(len(linhas) * 13 + 4)
            for ln in linhas:
                doc.texto(M, y + 9, ln, tam=9.2, cor=ink)
                y += 13
            y += 2

    total_pags = len(doc.paginas)
    for k in range(total_pags):
        doc.ir_para(k)
        doc.linha(M, 812, M + W, 812, cor=line, esp=0.6)
        doc.texto(M, 825, "CorrerIA Code · CorrerIA", tam=8.5, cor=muted)
        doc.texto(M + W, 825, f"Página {k + 1} de {total_pags}", tam=8.5, cor=muted, alinhar="direita")

    return doc.bytes()
