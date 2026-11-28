"""1.47.0: o Quadro da Tela cheia. Listas de sensores do Home Assistant que se alternam num cartão do painel (embaixo, à
esquerda): duas prontas (Energia agora e Por cômodo, pelos sensores de potência) e as que a pessoa cria, com os sensores que
ela escolhe. Só lê o Home Assistant; a escolha fica no config.json (`quadro`). Só biblioteca padrão."""
import re
import secrets

from casa import _br, _num, dobrar, estado_txt

SEGUNDOS = (15, 30, 60, 120, 300)
MAX_LISTAS = 12
MAX_SENSORES = 8
MAX_NOME = 40
ID_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")
FORA = ("person", "device_tracker", "zone", "update", "automation", "script", "scene", "tts", "stt", "conversation", "ai_task", "notify", "persistent_notification")
PRONTAS = (("energia", "Energia agora"), ("comodos", "Energia por cômodo"))
PADRAO = {"ligado": True, "segundos": 60, "listas": [{"id": p, "nome": n, "pronta": p, "ligada": True, "sensores": []} for p, n in PRONTAS]}


def _nome(v, falta):
    n = " ".join(str(v or "").split())[:MAX_NOME]
    if not n:
        raise ValueError(falta)
    return n


def limpar(q):
    """O quadro guardado, sempre inteiro (as prontas existem sempre, uma vez cada; o que não vale sai calado)."""
    q = q if isinstance(q, dict) else {}
    listas, vistos = [], set()
    for l in q.get("listas") if isinstance(q.get("listas"), list) else []:
        if not isinstance(l, dict) or len(listas) >= MAX_LISTAS:
            continue
        pronta = l.get("pronta") if l.get("pronta") in dict(PRONTAS) else ""
        lid = pronta or str(l.get("id") or "")
        if not re.match(r"^[a-z0-9]{1,16}$", lid) or lid in vistos or (not pronta and lid in dict(PRONTAS)):
            continue
        sens = []
        for s in l.get("sensores") if isinstance(l.get("sensores"), list) and not pronta else []:
            s = {"id": s} if isinstance(s, str) else s
            if isinstance(s, dict) and ID_RE.match(str(s.get("id") or "")) and len(sens) < MAX_SENSORES and all(x["id"] != s["id"] for x in sens):
                nome = " ".join(str(s.get("nome") or "").split())[:MAX_NOME]
                sens.append({"id": s["id"], **({"nome": nome} if nome else {})})
        nome = dict(PRONTAS)[pronta] if pronta else " ".join(str(l.get("nome") or "").split())[:MAX_NOME]
        if not nome:
            continue
        vistos.add(lid)
        listas.append({"id": lid, "nome": nome, **({"pronta": pronta} if pronta else {}), "ligada": l.get("ligada") is not False, "sensores": sens})
    for p, n in PRONTAS:
        if p not in vistos:
            listas.append({"id": p, "nome": n, "pronta": p, "ligada": True, "sensores": []})
    seg = q.get("segundos")
    return {"ligado": q.get("ligado") is not False, "segundos": seg if seg in SEGUNDOS and not isinstance(seg, bool) else 60, "listas": listas}


def conferir(q):
    """O quadro que a tela manda: ValueError diz o que não vale (o limpar tiraria calado)."""
    if not isinstance(q, dict):
        raise ValueError("O quadro veio num formato que não vale.")
    if "segundos" in q and (q["segundos"] not in SEGUNDOS or isinstance(q["segundos"], bool)):
        raise ValueError("Escolha 15 s, 30 s, 1, 2 ou 5 minutos.")
    listas = q.get("listas")
    if not isinstance(listas, list) or len(listas) > MAX_LISTAS:
        raise ValueError(f"Até {MAX_LISTAS} listas.")
    nomes = set()
    for l in listas:
        if not isinstance(l, dict):
            raise ValueError("Uma lista veio num formato que não vale.")
        if l.get("pronta"):
            continue
        nome = _nome(l.get("nome"), "Dê um nome à lista.")
        if dobrar(nome) in nomes:
            raise ValueError(f"Já há uma lista «{nome}».")
        nomes.add(dobrar(nome))
        sens = l.get("sensores")
        if not isinstance(sens, list) or not sens:
            raise ValueError(f"Escolha pelo menos um sensor para «{nome}».")
        if len(sens) > MAX_SENSORES:
            raise ValueError(f"Até {MAX_SENSORES} sensores em cada lista.")
        for s in sens:
            sid = s if isinstance(s, str) else (s or {}).get("id") if isinstance(s, dict) else None
            if not ID_RE.match(str(sid or "")):
                raise ValueError("Um dos sensores não é um sensor do Home Assistant.")
    return limpar(q)


def novo_id():
    return "q" + secrets.token_hex(3)


def _nome_de(s):
    return str((s.get("attributes") or {}).get("friendly_name") or s.get("entity_id") or "")


def valor(s):
    """O estado de um sensor, do jeito que a tela mostra: o número com a unidade, ou o estado em palavras."""
    a = s.get("attributes") or {}
    bruto = str(s.get("state") or "")
    if bruto in ("unavailable", "unknown", ""):
        return "sem resposta"
    n, un = _num(bruto), str(a.get("unit_of_measurement") or "")
    if n is not None and s.get("entity_id", "").split(".")[0] in ("sensor", "number", "input_number", "counter"):
        casas = 0 if float(n).is_integer() else 1
        return f"{_br(n, casas)}{'' if un in ('%', '°') else ' '}{un}".strip() if un else _br(n, casas)
    return estado_txt(s)


def _potencias(estados):
    """[(nome, id, W)] dos sensores de potência que respondem, do maior para o menor."""
    out = []
    for s in estados:
        a = s.get("attributes") or {}
        un, w = str(a.get("unit_of_measurement") or ""), _num(s.get("state"))
        if not str(s.get("entity_id", "")).startswith("sensor.") or a.get("device_class") != "power" or w is None or un not in ("W", "kW"):
            continue
        out.append((_nome_de(s), s["entity_id"], w * 1000 if un == "kW" else w))
    return sorted(out, key=lambda x: -x[2])


def _w(w):
    return f"{_br(w / 1000, 2)} kW" if w >= 1000 else f"{_br(w, 0)} W"


def paginas(q, estados, mapa=None):
    """O que o painel mostra: [{id, titulo, linhas: [{nome, valor}]}], uma por lista ligada que tem o que mostrar."""
    q, mapa = limpar(q), mapa or {}
    estados = [s for s in estados or [] if isinstance(s, dict)]
    if not q["ligado"]:
        return []
    por_id = {s.get("entity_id"): s for s in estados if isinstance(s, dict)}
    out = []
    for l in q["listas"]:
        if not l["ligada"]:
            continue
        linhas = []
        if l.get("pronta") == "energia":
            pot = _potencias(estados)
            if pot:
                linhas = [{"nome": "Agora", "valor": _w(sum(p[2] for p in pot)), "destaque": True}]
                linhas += [{"nome": n, "valor": _w(w)} for n, _, w in pot[:MAX_SENSORES - 1] if w > 0]
        elif l.get("pronta") == "comodos":
            soma = {}
            for _, eid, w in _potencias(estados):
                area = mapa.get(eid) or "Outros"
                soma[area] = soma.get(area, 0) + w
            ordem = sorted((a for a in soma if a != "Outros"), key=lambda a: -soma[a]) + (["Outros"] if "Outros" in soma else [])
            if any(a != "Outros" for a in soma):
                linhas = [{"nome": a, "valor": _w(soma[a])} for a in ordem[:MAX_SENSORES]]
        else:
            for s in l["sensores"]:
                e = por_id.get(s["id"])
                linhas.append({"nome": s.get("nome") or (_nome_de(e) if e else s["id"]), "valor": valor(e) if e else "não existe mais"})
        if linhas:
            out.append({"id": l["id"], "titulo": l["nome"], "linhas": linhas})
    return out


def sensores(estados, busca="", mapa=None, limite=40):
    """Os sensores para escolher: [{id, nome, valor, area}], pelo nome, o id ou a área (sem acento)."""
    mapa, pal = mapa or {}, re.findall(r"[a-z0-9]{2,}", dobrar(busca))
    estados = [s for s in estados or [] if isinstance(s, dict)]
    out = []
    for s in estados:
        eid = str(s.get("entity_id") or "") if isinstance(s, dict) else ""
        if not ID_RE.match(eid) or eid.split(".")[0] in FORA:
            continue
        nome, area = _nome_de(s), mapa.get(eid) or ""
        onde = dobrar(f"{nome} {eid.replace('_', ' ').replace('.', ' ')} {area}")
        if all(p in onde for p in pal):
            out.append({"id": eid, "nome": nome, "valor": valor(s), "area": area})
    out.sort(key=lambda x: (x["id"].split(".")[0] != "sensor", dobrar(x["nome"])))
    return out[:limite]


def texto(q, estados, mapa=None):
    """Para a IA (correria_quadro): as listas, ligadas ou não, com os sensores e os valores de agora."""
    q = limpar(q)
    pags = {p["id"]: p for p in paginas(dict(q, ligado=True, listas=[dict(l, ligada=True) for l in q["listas"]]), estados, mapa)}
    seg = q["segundos"]
    out = [f"Quadro da Tela cheia: {'ligado' if q['ligado'] else 'desligado'}; troca de lista a cada {seg} s." if seg < 60 else
           f"Quadro da Tela cheia: {'ligado' if q['ligado'] else 'desligado'}; troca de lista a cada {seg // 60} min."]
    for l in q["listas"]:
        p = pags.get(l["id"])
        out.append(f"- {l['nome']}{' (pronta)' if l.get('pronta') else ''}{'' if l['ligada'] else ' (desligada)'}: "
                   + ("; ".join(f"{x['nome']} {x['valor']}" for x in p["linhas"]) if p else "nada para mostrar agora"))
    return "\n".join(out)


def achar_sensor(v, estados):
    """O id de um sensor pelo id ou pelo nome (sem acento); ValueError quando não acha ou há mais de um."""
    v = str(v or "").strip()
    por_id = {s.get("entity_id") for s in estados if isinstance(s, dict)}
    if v in por_id:
        return v
    achados = sensores(estados, v, limite=200)
    exatos = [a for a in achados if dobrar(a["nome"]) == dobrar(v)]
    achados = exatos or achados
    if len(achados) == 1:
        return achados[0]["id"]
    if not achados:
        raise ValueError(f"Não achei o sensor «{v}» no Home Assistant.")
    raise ValueError(f"Mais de um sensor com «{v}»: " + "; ".join(f"{a['nome']} ({a['id']})" for a in achados[:6]) + ". Mande o id.")


def mudar(q, args, estados):
    """correria_mudar_quadro: cria, muda ou apaga uma lista (ou liga e desliga o quadro, ou muda o tempo). Devolve (quadro, texto)."""
    q = limpar(q)
    feito = []
    if "ligado" in args:
        q["ligado"] = args["ligado"] is True
        feito.append("quadro ligado" if q["ligado"] else "quadro desligado")
    if "segundos" in args:
        if args["segundos"] not in SEGUNDOS or isinstance(args["segundos"], bool):
            raise ValueError("segundos: 15, 30, 60, 120 ou 300.")
        q["segundos"] = args["segundos"]
        feito.append(f"troca a cada {args['segundos']} s")
    nome = " ".join(str(args.get("lista") or "").split())
    if nome:
        atual = next((l for l in q["listas"] if dobrar(l["nome"]) == dobrar(nome) or l["id"] == nome), None)
        if args.get("apagar") is True:
            if not atual:
                raise ValueError(f"Não há a lista «{nome}».")
            if atual.get("pronta"):
                raise ValueError("Uma lista pronta não se apaga: mande ligada false para tirar do quadro.")
            q["listas"].remove(atual)
            feito.append(f"lista «{atual['nome']}» apagada")
        else:
            if not atual:
                if not args.get("sensores"):
                    raise ValueError(f"Não há a lista «{nome}». Para criar, mande os sensores dela.")
                if len(q["listas"]) >= MAX_LISTAS:
                    raise ValueError(f"Já há {MAX_LISTAS} listas.")
                atual = {"id": novo_id(), "nome": _nome(nome, "Falta o nome."), "ligada": True, "sensores": []}
                q["listas"].append(atual)
                feito.append(f"lista «{atual['nome']}» criada")
            if "sensores" in args:
                if atual.get("pronta"):
                    raise ValueError("Uma lista pronta escolhe os sensores sozinha.")
                ids = []
                for v in args["sensores"] if isinstance(args["sensores"], list) else []:
                    sid = achar_sensor(v, estados)
                    if sid not in ids:
                        ids.append(sid)
                if not ids or len(ids) > MAX_SENSORES:
                    raise ValueError(f"De 1 a {MAX_SENSORES} sensores.")
                antes = {s["id"]: s for s in atual["sensores"]}
                atual["sensores"] = [antes.get(i, {"id": i}) for i in ids]
                feito.append(f"«{atual['nome']}» com {len(ids)} sensor{'es' if len(ids) != 1 else ''}")
            if "novo_nome" in args:
                if atual.get("pronta"):
                    raise ValueError("Uma lista pronta não muda de nome.")
                novo = _nome(args["novo_nome"], "novo_nome vazio.")
                if any(l is not atual and dobrar(l["nome"]) == dobrar(novo) for l in q["listas"]):
                    raise ValueError(f"Já há uma lista «{novo}».")
                atual["nome"] = novo
                feito.append(f"agora se chama «{novo}»")
            if "ligada" in args:
                atual["ligada"] = args["ligada"] is True
                feito.append(f"«{atual['nome']}» {'ligada' if atual['ligada'] else 'desligada'}")
    elif any(k in args for k in ("sensores", "novo_nome", "ligada", "apagar")):
        raise ValueError("Falta a lista (o nome dela).")
    if not feito:
        raise ValueError("Nada a mudar: mande ligado, segundos ou uma lista (com sensores, novo_nome, ligada ou apagar).")
    return limpar(q), "Quadro da Tela cheia: " + "; ".join(feito) + "."
