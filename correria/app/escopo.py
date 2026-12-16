"""1.126.0: as ferramentas que vão para a IA em cada pergunta (o dono aprovou a análise: «pode fazer o 1, 2, 3, 4, 5, 6»).
Antes ia o catálogo de todos os apps em todo pedido (umas 100 KB só com o EconomIA, o GerencIA e o InventarIA), em cada uma
das até 4 rodadas. Agora vão as dos apps prováveis, escolhidos pela pergunta (apps.Apps.pontos), pela conversa de antes (as
ferramentas da resposta anterior e o app dela) e pelo app que está na tela (foco: a etapa da ronda, o «É para o <app>»), mais
um núcleo pequeno: as de ler do próprio CorrerIA (os indicadores da casa, as rondas, o quadro, as opções, a Memória da IA)
e a de lembrar, a pesquisa na internet e a leitura da agenda e das tarefas. As de mudar o CorrerIA (o quadro, as rondas, as
opções, o backup, o notebook: umas 8 mil letras) vêm quando a pergunta fala delas, como um app.

Na dúvida o conjunto alarga (a leitura curta de cada app: o resumo), mas nunca volta a ir tudo; a IA traz um app que faltou
com correria_mais_ferramentas ou chamando uma ferramenta dele pelo nome (ia.py), e ele vem na rodada seguinte. Um catálogo
pequeno (até CABE_TUDO letras: um app só, poucos apps) vai inteiro: não há o que escolher."""
import json
import re

import apps as A
import ferramentas as F

NUCLEO = ("correria_indicadores_da_casa", "correria_lembrar", "cronologia_agenda", "resolvia_tarefas")
NUCLEO_APPS = ("internet", "arquivo")  # a pesquisa e (1.142.0) a leitura do arquivo; do CorrerIA («correria»), as de ler (DAQUI_LE) e as do NUCLEO
DAQUI = "correria"
INDICE = ("resumo", "lista", "agora")   # a leitura curta de cada app (a primeira que ele tiver), para a pergunta larga
CABE_TUDO = 16000  # letras do catálogo inteiro (uns 4 mil tokens): até isso, vai tudo
MAX_APPS = 4       # os apps da pergunta, os de mais pontos (fora o núcleo, o foco e os da resposta anterior)
CURTA = 6          # palavras: «e no mês passado?», «e a Carla?», «sim», «não, é 50» continuam o assunto de antes

# sem acento e em minúsculas (apps._sem_acento)
DECISAO_RE = re.compile(r"\b(?:posso|podemos|devo|devemos|consigo|conseguimos|da para|da pra) (?:comprar|gastar|pagar|trocar|viajar|"
                        r"parcelar|fazer)\b|\bvale a pena\b|\bcabe no\b|\b(?:tenho|temos) dinheiro\b|\bcompensa\b|\bsai mais barato\b")
GERAL_RE = re.compile(r"\b(?:resumo|resuma|resumir|analise|analisa|analisar|como (?:estamos|esta a casa|anda a casa|vai a casa|estao as coisas)|"
                      r"piorou|melhorou|visao geral|panorama|balanco)\b")
CONTINUA_RE = re.compile(r"^(?:e|e no|e na|e o|e a|e os|e as|e se|e quanto|e para|e pra|tambem|mesma coisa|de novo|outra vez|agora)\b")
ID_RE = re.compile(r"\b([a-z0-9]{2,20})_[a-z0-9_]{2,40}\b")


def tamanho(f):
    """Quanto uma ferramenta ocupa no catálogo (o ia.catalogo), em letras, mais ou menos."""
    props = (f.get("entrada") or {}).get("properties") or {}
    return len(f.get("descricao") or "") + len(json.dumps(props, ensure_ascii=False, separators=(",", ":"))) + 80


def _ids_no_texto(t, por_app):
    """Os apps de uma ferramenta citada pelo nome (a etapa da ronda: «Use resolvia_tarefas»; o Desfazer: «gerencia_lancar(…)»)."""
    return {m.group(1) for m in ID_RE.finditer(str(t or "").lower()) if m.group(1) in por_app}


def _da_resposta(m, por_app, nomes):
    """Os apps da resposta anterior: os das ferramentas que ela usou e os nomes que a tela mostra embaixo dela."""
    out = {str(u.get("ferramenta") or "").split("_", 1)[0] for u in m.get("usou") or [] if isinstance(u, dict)}
    out |= {nomes[n.strip()] for n in str(m.get("app") or "").split(",") if n.strip() in nomes}
    return {a for a in out if a in por_app}


def escolher(todas, historico, anexo=None, foco=(), pontos=A.Apps.pontos):
    """{ids: as ferramentas que vão, apps: os apps que vão inteiros, filtrou: se ficou alguma de fora, motivo: para o registro}."""
    por_app, info = {}, {}
    for f in todas:
        a = f["app"]["app"]
        por_app.setdefault(a, []).append(f)
        info.setdefault(a, f["app"])
    if sum(tamanho(f) for f in todas) <= CABE_TUDO:
        return {"ids": {f["id"] for f in todas}, "apps": set(por_app), "filtrou": False, "motivo": "tudo (cabe)"}
    nomes = {str(x.get("nome") or ""): a for a, x in info.items()}
    hist = [m for m in historico or [] if isinstance(m, dict)]
    ult_ia = max((i for i, m in enumerate(hist) if m.get("papel") == "ia"), default=-1)
    desta = [str(m.get("texto") or "") for m in hist[ult_ia + 1:]]  # o pedido e as notas desta vez (a ronda, o desfazer)
    citados = set().union(*[_ids_no_texto(x, por_app) for x in desta]) if desta else set()
    # a nota que cita uma ferramenta pelo nome (a etapa da ronda, o desfazer) diz os apps por ela; as palavras dela não contam
    agora = " \n".join(x for x in desta if not _ids_no_texto(x, por_app))
    pedido = str(hist[-1].get("texto") or "") if hist else ""
    t = A._sem_acento(agora)
    escolhas = [a for a in por_app if a not in NUCLEO_APPS]
    notas = sorted(((pontos(info[a], agora), -i, a) for i, a in enumerate(escolhas)), reverse=True)
    da_pergunta = [a for p, _, a in notas if p > 0][:MAX_APPS]
    apps, motivo = set(da_pergunta), [f"pergunta: {', '.join(da_pergunta)}"] if da_pergunta else []
    citados = {a for a in citados if a != DAQUI} | {a for a in foco or () if a in por_app}  # o CorrerIA citado: só as citadas (abaixo)
    if citados:
        apps |= citados
        motivo.append(f"citados: {', '.join(sorted(citados))}")
    curta = len(re.findall(r"\w+", pedido)) <= CURTA or bool(CONTINUA_RE.match(A._sem_acento(pedido).strip()))
    if ult_ia >= 0 and (curta or not apps):
        antes = _da_resposta(hist[ult_ia], por_app, nomes)
        apps |= antes
        if antes:
            motivo.append(f"resposta anterior: {', '.join(sorted(antes))}")
    if not apps:  # nada nesta mensagem: as duas mensagens de antes da pessoa
        de_antes = " ".join(str(m.get("texto") or "") for m in hist[:ult_ia + 1] if m.get("papel") != "ia")[-600:]
        antes = [a for p, _, a in sorted(((pontos(info[a], de_antes), -i, a) for i, a in enumerate(escolhas)), reverse=True) if p > 0][:2]
        apps |= set(antes)
        if antes:
            motivo.append(f"conversa: {', '.join(antes)}")
    apps -= set(NUCLEO_APPS)
    ids = {f["id"] for a in list(apps) + list(NUCLEO_APPS) for f in por_app.get(a, [])} | set(NUCLEO)
    ids |= {f["id"] for f in por_app.get(DAQUI, []) if not f.get("grava")}  # as de ler do CorrerIA
    ids |= {m.group(0) for x in desta for m in ID_RE.finditer(str(x).lower()) if m.group(1) == DAQUI}
    if GERAL_RE.search(t) or not apps:  # larga ou sem pista: a leitura curta de cada app, nunca tudo
        for a in escolhas:
            nomes_f = {f["nome"]: f["id"] for f in por_app[a]}
            ids |= {next((nomes_f[n] for n in INDICE if n in nomes_f), "")} - {""}
        motivo.append("o resumo de cada app")
    if DECISAO_RE.search(t):
        ids |= {i for i, _ in F.Ferramentas.CRUZAR}
        motivo.append("decisão")
    tipos = {str(x.get("tipo") or "").lower() for x in (anexo if isinstance(anexo, list) else [anexo] if anexo else []) if isinstance(x, dict)}
    if tipos:  # um arquivo: as ferramentas que o recebem, de todos os apps; o app de quem leu vem inteiro depois (ia.py)
        ids |= {f["id"] for f in todas if set(f.get("anexo") or []) & tipos}
        motivo.append("arquivo")
    ids &= {f["id"] for f in todas}
    return {"ids": ids, "apps": apps, "filtrou": len(ids) < len(todas), "motivo": "; ".join(motivo) or "sem pista"}
