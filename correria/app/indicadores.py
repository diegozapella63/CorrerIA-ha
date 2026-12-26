"""1.124.0 (o dono: «Gostei de todas as sugestões, faça todas»; «no CorrerIA a conversa precisa ter o contexto dos
gráficos para me gerar análises quando eu pedir uma análise»): os indicadores de todos os apps de uma vez.

Cada app tem a ferramenta `indicadores` (só lê): {app, em, itens[{id, titulo, valor, unidade, sinal, detalhe}], mensal[{mes,
<id>: n}], pessoas?{nome: {<id>: n}}} e, com graficos: true, graficos[{id, titulo, pergunta, sinal, serie}]. Aqui:
- `Indicadores.todos` pergunta a todos os apps ligados que têm a ferramenta (com o recurso dela e o Usar IA do app
  ligados), de uma vez, e guarda a resposta de cada um por 10 minutos; o app sem a ferramenta (uma versão de antes) fica
  em `faltam`, com o porquê, sem erro;
- `Indicadores.para_ia` junta tudo num JSON curto (até 20 KB) para a Conversa analisar (a ferramenta indicadores_da_casa);
- `graficos_da_casa` monta, dos mesmos números, os gráficos da casa da tela Gráficos: a Saúde da casa, a Carga por pessoa,
  O que piorou no mês, o Orçamento × realizado e O que acaba nos próximos 14 dias.
Só números e os nomes das pessoas que já estão nos apps; nenhum texto livre além dos títulos e detalhes que o app manda."""
import json
import re
import threading
import time
from datetime import date

import apps as A
import notebook

FERRAMENTA = "indicadores"
CACHE = 600            # 10 minutos
TIMEOUT = 15
MAX_IA = 20000         # o JSON da Conversa (bytes)
MAX_PONTOS = 24
SINAIS = ("ruim", "bom", "neutro")
# os números em que mais é melhor (os outros, os problemas: atrasadas, vencidas, esquecidas, parados…, mais é pior)
MELHOR_MAIOR = {"feito_esperado", "doses_no_horario", "poupanca_pct", "saldo_previsto_mes", "bens_valor_hoje", "bens_12_meses",
                "amados", "feitas_30_dias", "pontos_30_dias", "concluidas_semana", "edicoes", "edicoes_semana", "checks_feitos",
                "receita_total", "economia"}  # 1.170.1: a Economia de verdade do EconomIA (a que crescia entrava no O que piorou)
# os que não são bons nem ruins por si (o tamanho da fila, o valor dos bens, que cai com o tempo, quem fez mais): não entram
# no O que piorou
NEUTROS = {"fila", "em_andamento", "renda", "bens_valor_hoje", "bens_12_meses", "amados", "odiados", "garantias_90_dias",
           "feitas_30_dias", "pontos_30_dias", "criadas_semana", "folhas_novas",
           "entraram", "concluidos", "episodios", "paginas"}  # 1.170.1: os do OdisseIA (ver mais ou menos num mês não é pior)
# 1.127.0: e o gasto total do mês (o mensal do GerencIA 1.168.0)
GASTOS = (("mercado", "Mercado"), ("farmacia", "Farmácia"), ("combustivel", "Combustível"), ("gasto_total", "Gasto total"))
# 1.127.0: os do mensal em reais (sem o item do mesmo id, o O que piorou escreve R$). 1.170.1: e o pet shop do EconomIA
MOEDA = {"receita_total", "petshop"} | {i for i, _ in GASTOS}
TITULOS = {"feitas_30_dias": "Feitas em 30 dias", "pontos_30_dias": "Pontos em 30 dias", "fila": "Na fila", "em_andamento": "Em andamento",
           "parados": "Parados", "doses_no_horario": "Doses no horário", "doses_esquecidas": "Doses esquecidas",
           "doses_atrasadas": "Doses atrasadas", "feito_esperado": "Feito × esperado", "mercado": "Mercado", "farmacia": "Farmácia",
           "combustivel": "Combustível", "poupanca_pct": "Quanto sobrou", "renda_comprometida_pct": "Renda comprometida",
           "cartao_uso_pct": "Uso do limite do cartão", "fila_mes": "A fila no mês", "consumiveis_acabaram": "Consumíveis que acabaram",
           "pendentes": "Pendentes", "atrasados": "Atrasadas", "concluidas_semana": "Concluídas na semana", "edicoes": "Edições",
           "edicoes_semana": "Edições na semana", "edicoes_4_semanas": "Edições em 4 semanas", "checks_feitos": "Itens marcados",
           "abertas": "Abertas", "atrasadas": "Atrasadas",  # 1.127.0: o pessoas do ResolvIA 2.162.0 (o de antes: pendentes e atrasados)
           "garantias_30_dias": "Garantias que acabam em 30 dias", "consumo_mes": "Consumíveis comprados no mês",  # 1.127.0: o InventarIA 1.182.0
           "contas_14_dias": "Contas nos próximos 14 dias", "assinaturas_mes": "Assinaturas no mês", "gasto_total": "Gasto total",
           "receita_total": "Receita total",  # 1.127.0: o GerencIA 1.168.0
           # 1.170.1: os números de cada mês do OdisseIA, do MemorIA e do EconomIA (saíam «Concluidos», «Episodios», «Petshop»)
           "entraram": "Entraram na lista", "concluidos": "Concluídos", "episodios": "Episódios vistos", "paginas": "Páginas lidas",
           "folhas_novas": "Folhas novas", "petshop": "Pet shop"}
# 1.127.0: o O que acaba lê também os de 7 dias (os compromissos da CronologIA, os lembretes do MemorIA) e os de 30 (as garantias
# do InventarIA 1.182.0); nunca um número em que mais é melhor (o feitas_30_dias, se um app o mandar como item)
ACABA_FIM = ("14_dias", "_7_dias", "_30_dias")
ATRASADAS_P = ("atrasadas", "atrasados")  # 1.127.0: a fila atrasada de cada pessoa na Carga por pessoa (o ResolvIA de antes: atrasados)
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")


# 1.158.0: «o» para os oito apps (até a 1.157.0, a CronologIA era «a»)
def o_app(a, maiuscula=False):
    """«o GerencIA», «o CronologIA» (a, um app {app, nome})."""
    return f"{'O' if maiuscula else 'o'} {a['nome']}"


def no_app(a):
    return f"no {a['nome']}"


def juntar(nomes):
    """«EconomIA, MemorIA e ResolvIA»."""
    return nomes[0] if len(nomes) == 1 else f"{', '.join(nomes[:-1])} e {nomes[-1]}"


def porques(faltam):
    """1.158.0: o porquê de cada app sem os números, com as mesmas palavras uma vez só: os que precisam de atualização numa linha
    («Atualize EconomIA, MemorIA e ResolvIA para ver os números deles.») e os que não responderam noutra; o resto, como veio."""
    velhos, mudos = ([f["nome"] for f in faltam if f.get(k)] for k in ("velho", "mudo"))
    out = ([f"Atualize {juntar(velhos)} para ver os números deles."] if len(velhos) > 1 else []) + \
        ([f"{juntar(mudos)} não responderam agora."] if len(mudos) > 1 else [])
    return out + [f["porque"] for f in faltam if not (f.get("velho") and len(velhos) > 1 or f.get("mudo") and len(mudos) > 1)]


def mudos(t, grafico=""):
    """1.170.2: os nomes dos apps ligados que não responderam nesta leitura (o faltam do todos); com grafico, só os que contam nele
    (o CASA). O desligado, o que não está instalado e o que precisa de atualização não entram."""
    fontes = next((c[3] for c in CASA if c[0] == grafico), None)
    return [f["nome"] for f in (t or {}).get("faltam") or [] if f.get("mudo") and (fontes is None or f["app"] in fontes)
            and not (grafico == "o_que_piorou" and f["app"] in FORA_DO_PIOROU)]


def _sem_certeza(g, faltam):
    """1.170.2: «Nada pede atenção agora» não vale com um app sem responder: sem nenhuma linha, a frase sai, e quem não respondeu
    é dito no lugar dela."""
    return {k: v for k, v in g.items() if k != "frase"} if g.get("linhas") == [] and any(f.get("mudo") for f in faltam) else g


class ErroFormato(A.ErroApp):
    """O app respondeu, mas não no formato do contrato (a tela diz isso, não «não respondeu»)."""


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _txt(v, n=160):
    return str(v)[:n] if isinstance(v, (str, int, float)) and not isinstance(v, bool) else ""


def _id(v):
    t = _txt(v, 40)
    return t if t and all(c.isalnum() or c == "_" for c in t) else ""


def titulo_de(i, itens=()):
    for x in itens:
        if x["id"] == i:
            return x["titulo"]
    return TITULOS.get(i) or i.replace("_", " ").capitalize()


def limpar(r, app):
    """A resposta do app, só no formato do contrato (o que vier fora dele fica de fora)."""
    if not isinstance(r, dict):
        return None
    itens = []
    for x in r.get("itens") or []:
        if not isinstance(x, dict) or not _id(x.get("id")):
            continue
        itens.append({"id": _id(x["id"]), "titulo": _txt(x.get("titulo"), 80) or titulo_de(_id(x["id"])), "valor": _num(x.get("valor")),
                      "unidade": _txt(x.get("unidade"), 20), "sinal": x.get("sinal") if x.get("sinal") in SINAIS else "neutro",
                      "detalhe": _txt(x.get("detalhe"), 200)})
    mensal = []
    for m in (r.get("mensal") or [])[-12:]:
        if isinstance(m, dict) and isinstance(m.get("mes"), str) and len(m["mes"]) == 7:
            mensal.append({"mes": m["mes"], **({"parcial": True} if m.get("parcial") is True else {}),
                           **{_id(k): v for k, v in m.items() if _id(k) and _num(v) is not None}})
    pessoas = {}
    if isinstance(r.get("pessoas"), dict):
        for nome, v in list(r["pessoas"].items())[:12]:
            if isinstance(v, dict) and _txt(nome, 40):
                nums = {_id(k): n for k, n in v.items() if _id(k) and _num(n) is not None}
                if nums:
                    pessoas[_txt(nome, 40)] = nums
    graficos = []
    for g in r.get("graficos") or []:
        if isinstance(g, dict) and _id(g.get("id")) and isinstance(g.get("serie"), list):
            graficos.append({"id": _id(g["id"]), "titulo": _txt(g.get("titulo"), 80), "pergunta": _txt(g.get("pergunta"), 240),
                             "sinal": g.get("sinal") if g.get("sinal") in SINAIS else "neutro", "serie": g["serie"][-MAX_PONTOS:]})
    out = {"app": app["app"], "nome": app["nome"], "em": _txt(r.get("em"), 10), "itens": itens, "mensal": mensal}
    if pessoas:
        out["pessoas"] = pessoas
    if graficos:
        out["graficos"] = graficos
    if isinstance(r.get("saldo_previsto"), dict):  # o GerencIA: o saldo em caixa de cada um dos próximos 14 dias
        dias = [d for d in r["saldo_previsto"].get("dias") or [] if isinstance(d, dict) and _num(d.get("saldo")) is not None]
        out["saldo_previsto"] = [{"dia": _txt(d.get("dia"), 10), "saldo": d["saldo"]} for d in dias[:15]]
    return out


class Indicadores:
    def __init__(self, apps, log, agora=time.time, cache=CACHE, timeout=TIMEOUT):
        self._apps, self.log, self.agora, self.cache, self.timeout = apps, log, agora, cache, timeout
        self._guardado = {}  # app -> (quando, com_graficos, resposta limpa)
        self.trava = threading.Lock()

    @property
    def apps(self):
        return self._apps() if callable(self._apps) else self._apps

    def fontes(self, para_ia=False):
        """([os apps com a ferramenta], [{app, nome, porque} dos que não dão os números]). para_ia: sem os apps com o Usar IA
        desligado (a Conversa não vê os números deles; a tela, sim)."""
        com, faltam = [], []
        for a in self.apps.lista():
            if para_ia and not A.recurso_ligado([a], f"{a['app']}.ia"):
                continue
            if not a.get("ferramentas"):
                faltam.append({"app": a["app"], "nome": a["nome"], "velho": True,
                               "porque": f"Atualize {o_app(a)} para ver os números dele."})
                continue
            try:
                lista = self.apps.ferramentas(a)["ferramentas"]
            except A.ErroApp:
                faltam.append({"app": a["app"], "nome": a["nome"], "mudo": True, "porque": f"{o_app(a, True)} não respondeu agora."})
                continue
            f = next((x for x in lista if x["nome"] == FERRAMENTA), None)
            if f is None:
                faltam.append({"app": a["app"], "nome": a["nome"], "velho": True,
                               "porque": f"Atualize {o_app(a)} para ver os números dele."})
            elif A.recurso_ligado([a], f"{a['app']}.{f['so_com']}" if f.get("so_com") else ""):
                com.append(a)
        return com, faltam

    def de(self, a, graficos=False, forcar=False):
        """A resposta limpa do app (guardada por 10 minutos; a com os gráficos serve para a sem)."""
        with self.trava:
            g = self._guardado.get(a["app"])
        if g and not forcar and self.agora() - g[0] < self.cache and (g[1] or not graficos):
            return g[2]
        txt = self.apps.usar(a, FERRAMENTA, {"graficos": True} if graficos else {}, {}, "CorrerIA", timeout=self.timeout)
        try:
            r = limpar(json.loads(txt), a)
        except ValueError:
            r = None
        if r is None:
            raise ErroFormato(f"{o_app(a, True)} mandou os números num formato que não conheço.")
        with self.trava:
            self._guardado[a["app"]] = (self.agora(), graficos, r)
        return r

    def todos(self, graficos=False, forcar=False, para_ia=False):
        """{em, apps: [as respostas], faltam: [{app, nome, porque}]}, os apps de uma vez."""
        com, faltam = self.fontes(para_ia)
        res, erros = {}, {}

        def pedir(a):
            try:
                res[a["app"]] = self.de(a, graficos, forcar)
            except Exception as e:  # noqa: BLE001 (o app fora do ar fica de fora, com o porquê)
                erros[a["app"]] = e
                self.log(f"Indicadores: {a['nome']} não respondeu ({e})")
        ts = [threading.Thread(target=pedir, args=(a,), daemon=True) for a in com]
        for t in ts:
            t.start()
        for t in ts:
            t.join(self.timeout + 5)
        for a in com:
            if a["app"] not in res:
                e = erros.get(a["app"])
                faltam.append({"app": a["app"], "nome": a["nome"],
                               **({"porque": str(e)} if isinstance(e, ErroFormato) else {"mudo": True, "porque": f"{o_app(a, True)} não respondeu agora."})})
        return {"em": date.today().isoformat(), "apps": [res[a["app"]] for a in com if a["app"] in res], "faltam": faltam}

    def para_ia(self):
        """O JSON da ferramenta indicadores_da_casa: os números de cada app, os gráficos deles e os da casa, até 20 KB."""
        t = self.todos(graficos=True, para_ia=True)
        casa = [_sem_certeza(g, t["faltam"]) for g in graficos_da_casa(t["apps"])]
        out = {"em": t["em"], "como_ler": "sinal: ruim, bom ou neutro (quem diz é o app). Cite os números e diga o que está bom ou "
                                         "ruim; o que fazer, no app de cada um.",
               "casa": [{k: g[k] for k in ("id", "titulo", "nota", "sinal", "frase", "linhas") if k in g} for g in casa],
               "apps": t["apps"], "sem_os_numeros": porques(t["faltam"])}
        return compactar(out)


def compactar(out, limite=MAX_IA):
    """Corta até caber: primeiro as séries dos gráficos dos apps (as mais longas pela metade), depois os meses, depois os
    gráficos dos apps inteiros."""
    def tam():
        return len(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode())
    for corte in (12, 6, 3):
        if tam() <= limite:
            break
        for a in out["apps"]:
            for g in a.get("graficos") or []:
                g["serie"] = g["serie"][-corte:]
            a["mensal"] = a["mensal"][-max(corte, 3):]
    if tam() > limite:
        for a in out["apps"]:
            a.pop("graficos", None)
    if tam() > limite:
        for a in out["apps"]:
            a.pop("mensal", None)
    return out


# ---------------------------------------------------------------- os gráficos da casa (a tela Gráficos e a Conversa)

def _mes_nome(m):
    try:
        return MESES[int(m[5:7]) - 1]
    except (ValueError, IndexError):
        return m


def _fmt(v, unidade=""):
    if v is None:
        return "—"
    if unidade == "R$/L":  # 1.125.0: o preço do litro (o combustível do EconomIA)
        return f"R$ {v:.2f}/L".replace(".", ",")
    if unidade == "R$":
        s = f"{abs(v):,.0f}".replace(",", ".")
        return f"{'−' if v < 0 else ''}R$ {s}"
    n = f"{v:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".").removesuffix(",0")
    return f"{n}%" if unidade == "%" else n


# ---------------------------------------------------------------- o Resumo do mês (o documento do Google e o Gemini Notebook)

def _escrito(v, unidade):
    """O número num documento: como na tela, com os centavos quando tem."""
    if unidade != "R$" or round(v, 2) == round(v):
        return _fmt(v, unidade)
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'−' if v < 0 else ''}R$ {s}"


def _de_um_mes(x, itens):
    """Os números de um mês do mensal: [«Mercado: R$ 1.020»]. O título é o do número de agora, que fala dos 30 dias, deste mês ou da
    semana: num mês que passou, sem os 30 dias, com «no mês» e com «por semana» (a média das semanas dele)."""
    un, out = {i["id"]: i["unidade"] for i in itens}, []
    for k, v in x.items():
        if _num(v) is None:
            continue
        t = re.sub(r"\s*\([^()]*\)$", "", titulo_de(k, itens))
        t = re.sub(r"\bn?este mês\b", "no mês", re.sub(r" na semana$", " por semana", t))
        unidade = un.get(k) or ("R$" if k in MOEDA else "%" if k.endswith("_pct") or k == "feito_esperado" else "")
        out.append(f"{t}: {_escrito(v, unidade)}")
    return out


def _dia_br(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if len(iso) == 10 else iso


def em_texto(r, mes, hoje):
    """1.170.1: os números de um app (a resposta já no limpar) em Markdown, para o Resumo do mês: os do mês do resumo, os de agora
    («No dia 26/12/2026», sempre: o app que não tem aquele mês entra só com eles) e, numa linha por mês, os dos meses de antes. Antes
    ia o JSON do app («feito_esperado: None», «sinal: ruim»). O Gemini Notebook tira a linha que fala de telefone ou de número de série:
    o detalhe que fala («Telefone 30/12 R$ 120») vai numa linha só dele, e o número fica."""
    partes = []
    do_mes = next((x for x in r["mensal"] if x["mes"] == mes), None)
    if do_mes and (ditos := _de_um_mes(do_mes, r["itens"])):
        partes += [f"### Em {_mes_nome(mes)}", "\n".join(f"- {t}" for t in ditos)]
    agora = []
    for i in r["itens"]:
        det = i["detalhe"]
        if i["valor"] is not None:
            agora.append(f"- {i['titulo']}: {_escrito(i['valor'], i['unidade'])}"
                         + (f"\n  - {det}" if notebook.SENSIVEL_RE.search(det) else f" ({det})" if det else ""))
        elif det:
            agora.append(f"- {i['titulo']}: {det}")
    saldos = r.get("saldo_previsto") or []  # o GerencIA: só os dias em que muda
    muda = [d for n, d in enumerate(saldos) if not n or d["saldo"] != saldos[n - 1]["saldo"]]
    if muda:
        agora.append("- Saldo em caixa previsto: " + "; ".join(f"{_escrito(d['saldo'], 'R$')} em {_dia_br(d['dia'])}" for d in muda))
    agora += [f"- {nome}: {texto_carga([{'titulo': titulo_de(k, r['itens']), 'valor': n} for k, n in nums.items()])}"
              for nome, nums in (r.get("pessoas") or {}).items()]
    if agora:
        partes += [f"### No dia {hoje:%d/%m/%Y}", "\n".join(agora)]
    antes = [(x["mes"], ditos) for x in r["mensal"] if x["mes"] < mes and (ditos := _de_um_mes(x, r["itens"]))]
    if antes:
        partes += ["### Nos meses de antes", "\n".join(f"- {_mes_nome(m).capitalize()} de {m[:4]} · {' · '.join(ditos)}" for m, ditos in antes)]
    return "\n\n".join(partes)


def saude(apps_):
    """0 a 100: a parte dos números de agora que não estão ruins; por app, quantos ruins; os 3 piores (os ruins)."""
    todos = [(a, x) for a in apps_ for x in a["itens"]]
    if not todos:
        return None
    ruins = [(a, x) for a, x in todos if x["sinal"] == "ruim"]
    nota = round(100 * (len(todos) - len(ruins)) / len(todos))
    sinal = "bom" if nota >= 80 else "ruim" if nota < 60 else "neutro"
    por_app = [{"app": a["app"], "nome": a["nome"], "ruins": sum(1 for x in a["itens"] if x["sinal"] == "ruim"), "total": len(a["itens"])}
               for a in apps_ if a["itens"]]
    conta = {p["app"]: p["ruins"] for p in por_app}
    ruins.sort(key=lambda r: -conta[r[0]["app"]])  # os do app com mais primeiro (a ordem do app fica)
    piores = [{"app": a["app"], "nome": a["nome"], "titulo": x["titulo"], "valor": _fmt(x["valor"], x["unidade"]), "detalhe": x["detalhe"]}
              for a, x in ruins[:3]]
    n = len(ruins)
    # 1.158.0: sem «A casa está em 62 de 100»: a nota vai grande, logo embaixo
    if not n:
        frase = "Nada pede atenção agora."
    else:
        pior, k = ruins[0][0], conta[ruins[0][0]["app"]]
        onde = no_app(pior) if n == 1 else f"todos {no_app(pior)}" if k == n else f"{k} {no_app(pior)}"
        frase = f"{n} {'número pede' if n == 1 else 'números pedem'} atenção, {onde}."
    return {"id": "saude_da_casa", "titulo": "Saúde da casa", "nota": nota, "sinal": sinal, "frase": frase, "apps": por_app,
            "linhas": piores, **({"abrir": piores[0]["app"]} if piores else {})}


# 1.158.0: o fim do título que diz o prazo («Feitas em 30 dias») e o singular de cada palavra da Carga por pessoa
PRAZOS = (" em 30 dias", " em 4 semanas", " na semana")
UM = {"feitas": "feita", "pontos": "ponto", "abertas": "aberta", "atrasadas": "atrasada", "pendentes": "pendente", "parados": "parado",
      "concluídas": "concluída", "edições": "edição", "itens marcados": "item marcado"}


def texto_carga(numeros):
    """1.158.0: os números de uma pessoa numa linha, o prazo uma vez só e o mesmo número de dois apps somado: «4 abertas e 2 atrasadas.
    Em 30 dias: 30 feitas e 120 pontos.»."""
    grupos = {"": {}}
    for x in numeros:
        t = x["titulo"].lower()
        prazo = next((p for p in PRAZOS if t.endswith(p)), "")
        g = grupos.setdefault(prazo, {})
        g[t.removesuffix(prazo)] = g.get(t.removesuffix(prazo), 0) + x["valor"]
    return " ".join(f"{prazo.strip().capitalize()}: {ditos}." if prazo else f"{ditos}." for prazo, ditos in
                    ((p, juntar([f"{_fmt(v)} {UM.get(t, t) if v == 1 else t}" for t, v in g.items()])) for p, g in grupos.items() if g))


def carga(apps_):
    """Quem faz o quê, das pessoas que os apps mandam (o CronologIA, o ResolvIA, o OdisseIA…): por pessoa, os números de cada app."""
    pessoas = {}
    for a in apps_:
        for nome, nums in (a.get("pessoas") or {}).items():
            for i, n in nums.items():
                pessoas.setdefault(nome, []).append({"app": a["app"], "nome": a["nome"], "id": i, "titulo": titulo_de(i, a["itens"]), "valor": n})
    if not pessoas:
        return None
    feitas = {nome: sum(x["valor"] for x in xs if x["id"] == "feitas_30_dias") for nome, xs in pessoas.items()}
    atrasadas = {nome: sum(x["valor"] for x in xs if x["id"] in ATRASADAS_P) for nome, xs in pessoas.items()}
    total = sum(feitas.values())
    frase, sinal = "Quem faz o quê nos apps da casa.", "neutro"
    if total > 0 and len(feitas) > 1:
        quem = max(feitas, key=feitas.get)
        pct = round(100 * feitas[quem] / total)
        if pct >= 70:
            frase, sinal = f"{quem} fez {pct}% do que foi feito em 30 dias: dá para dividir melhor.", "ruim"
        else:
            frase, sinal = f"O que foi feito em 30 dias está dividido: quem mais fez, {quem}, ficou com {pct}%.", "bom"
    # 1.127.0: a fila atrasada de cada um (o ResolvIA 2.162.0): quem tem atrasadas vai na frase, e a pessoa fica em vermelho
    atras = sorted(((n, nome) for nome, n in atrasadas.items() if n > 0), key=lambda t: (-t[0], t[1]))
    if atras:
        frase += " Atrasadas: " + ", ".join(f"{nome} ({n:g})" for n, nome in atras[:4]) + "."
        sinal = "neutro" if sinal == "bom" else sinal
    return {"id": "carga_por_pessoa", "titulo": "Carga por pessoa", "sinal": sinal, "frase": frase,
            "pessoas": [{"nome": n, "numeros": xs, "texto": texto_carga(xs), **({"atrasadas": atrasadas[n]} if atrasadas[n] > 0 else {})}
                        for n, xs in sorted(pessoas.items(), key=lambda p: -sum(x["valor"] for x in p[1]))]}


def _vence(i):
    """1.127.0: o número que entra no O que acaba (o id de uma janela de dias, e não um em que mais é melhor)."""
    return i.endswith(ACABA_FIM) and i not in MELHOR_MAIOR


def _meses_fechados(mensal):
    ms = [m for m in mensal if not m.get("parcial")]
    return ms[-2:] if len(ms) >= 2 else None


# 1.137.0 (o dono, com o print das Edições da MemorIA no O que piorou: "no memoria pode tirar do que piorou, o objetivo do
# memoria é nem precisar mexer muito mesmo"): os apps que não entram no O que piorou
FORA_DO_PIOROU = {"memoria"}


def piorou(apps_):
    """O que ficou pior no último mês fechado contra o anterior (pelo menos 10% e 1 a mais ou a menos)."""
    linhas, com_meses = [], False
    for a in apps_:
        dois = _meses_fechados(a["mensal"]) if a["app"] not in FORA_DO_PIOROU else None
        if not dois:
            continue
        com_meses = True
        antes, agora = dois
        for i, v in agora.items():
            if i in ("mes", "parcial") or i in NEUTROS or i in dict(GASTOS) or _num(antes.get(i)) is None:
                continue
            ant, un = antes[i], next((x["unidade"] for x in a["itens"] if x["id"] == i), "R$" if i in MOEDA else "")
            mudou = v - ant
            pct = un == "%" or i.endswith("_pct") or i == "feito_esperado"
            if abs(mudou) < (5 if pct else max(1, 0.1 * abs(ant))):  # 5 pontos num %; senão, 10% e pelo menos 1
                continue
            if (mudou < 0) if i in MELHOR_MAIOR else (mudou > 0):
                un = un or ("%" if pct else "")
                linhas.append({"app": a["app"], "nome": a["nome"], "id": i, "titulo": titulo_de(i, a["itens"]),
                               "antes": _fmt(ant, un), "agora": _fmt(v, un), "mes": _mes_nome(agora["mes"])})
    if not com_meses:
        return None
    frase = ("Nada piorou no último mês contra o anterior." if not linhas else
             f"{len(linhas)} {'número piorou' if len(linhas) == 1 else 'números pioraram'} em {linhas[0]['mes']} contra o mês anterior.")
    return {"id": "o_que_piorou", "titulo": "O que piorou no mês", "sinal": "ruim" if linhas else "bom", "frase": frase,
            "linhas": linhas[:8], **({"abrir": linhas[0]["app"]} if linhas else {})}


def orcamento(apps_):
    """Os gastos do mercado, da farmácia e do combustível (o GerencIA): o mês de agora (até hoje) contra a média dos 3 meses
    fechados de antes, o que a casa costuma gastar. Outro app com os mesmos números no mensal (o EconomIA) entra ao lado."""
    g = next((a for a in apps_ if a["app"] == "gerencia"), None)
    if not g or not g["mensal"]:
        return None
    atual = g["mensal"][-1]
    fechados = [m for m in g["mensal"][:-1] if not m.get("parcial")][-3:]
    linhas = []
    for i, nome in GASTOS:
        base = [m[i] for m in fechados if _num(m.get(i)) is not None]
        v = _num(atual.get(i))
        if v is None or not base:
            continue
        media = sum(base) / len(base)
        outros = [{"nome": a["nome"], "valor": _fmt(a["mensal"][-1].get(i), "R$")} for a in apps_
                  if a is not g and a["mensal"] and _num(a["mensal"][-1].get(i)) is not None]
        linhas.append({"id": i, "titulo": nome, "realizado": round(v), "orcamento": round(media), "texto_realizado": _fmt(v, "R$"),
                       "texto_orcamento": _fmt(media, "R$"), "acima": v > media * 1.1, **({"outros": outros} if outros else {})})
    if not linhas:
        return None
    acima = [x for x in linhas if x["acima"]]
    parcial = " até hoje" if atual.get("parcial") else ""
    frase = (f"{acima[0]['titulo']} já passou da média dos 3 meses{parcial}: {acima[0]['texto_realizado']} de {acima[0]['texto_orcamento']}."
             if acima else f"Os gastos de {_mes_nome(atual['mes'])}{parcial} estão dentro da média dos 3 meses.")
    return {"id": "orcamento_realizado", "titulo": "Orçamento × realizado", "sinal": "ruim" if acima else "bom", "frase": frase,
            "linhas": linhas, "abrir": "gerencia"}


def acaba(apps_):
    """O que acontece nos próximos 14 dias (1.137.0, o dono: "o pilates nunca acaba… o acaba deve virar 'acontecem em 14 dias'";
    até a 1.136.0, O que acaba em 14 dias): os números `*_14_dias` e `*_7_dias` dos apps (as contas e os compromissos da
    CronologIA, os lembretes do MemorIA, as garantias de 30 dias e os consumíveis do
    InventarIA, os prazos do ResolvIA…) e o dia em que o caixa do GerencIA fica negativo."""
    linhas = []
    for a in apps_:
        for x in a["itens"]:
            if _vence(x["id"]) and x["valor"]:
                linhas.append({"app": a["app"], "nome": a["nome"], "titulo": x["titulo"], "valor": _fmt(x["valor"], x["unidade"]),
                               "detalhe": x["detalhe"], "sinal": x["sinal"]})
        neg = next((d for d in a.get("saldo_previsto") or [] if d["saldo"] < 0), None)
        if neg:
            linhas.append({"app": a["app"], "nome": a["nome"], "titulo": "Caixa negativo", "valor": _fmt(neg["saldo"], "R$"),
                           "detalhe": f"no dia {neg['dia'][8:10]}/{neg['dia'][5:7]}" if len(neg["dia"]) == 10 else "", "sinal": "ruim"})
    tem_fonte = any(_vence(x["id"]) for a in apps_ for x in a["itens"]) or any(a.get("saldo_previsto") for a in apps_)
    if not tem_fonte:
        return None
    # 1.127.0: com um número de 30 dias (as garantias do InventarIA), a frase diz 30 dias
    longos = [x for a in apps_ for x in a["itens"] if x["id"].endswith("_30_dias") and _vence(x["id"])]
    janela = 30 if any(x["valor"] for x in longos) or (longos and not linhas) else 14
    frase = (f"{len(linhas)} {'coisa acontece' if len(linhas) == 1 else 'coisas acontecem'} nos próximos {janela} dias."
             if linhas else f"Nada nos próximos {janela} dias.")
    return {"id": "acaba_14_dias", "titulo": "O que acontece em 14 dias", "sinal": "ruim" if any(x["sinal"] == "ruim" for x in linhas) else
            "neutro" if linhas else "bom", "frase": frase, "linhas": linhas[:10], **({"abrir": linhas[0]["app"]} if linhas else {})}


CASA = (("saude_da_casa", "Saúde da casa", saude, None, "Os apps não mandaram nenhum número."),
        ("carga_por_pessoa", "Carga por pessoa", carga, ("cronologia", "resolvia", "odisseia"),
         "Os apps não dizem quem fez o quê. O gráfico aparece com mais de uma pessoa."),
        ("o_que_piorou", "O que piorou no mês", piorou, None, "O gráfico aparece com 2 meses fechados de histórico."),
        ("orcamento_realizado", "Orçamento × realizado", orcamento, ("gerencia",),
         "O gráfico aparece com um mês fechado de gastos de mercado, farmácia ou combustível no GerencIA."),
        ("acaba_14_dias", "O que acontece em 14 dias", acaba, ("inventario", "cronologia", "resolvia", "gerencia", "memoria"),
         "Os apps não mandam o que acontece nos próximos dias."))


def graficos_da_casa(apps_):
    """Os gráficos que têm dados (para a Conversa e o quadro)."""
    return [g for g in (c[2](apps_) for c in CASA) if g]


def tela(t, links=None):
    """Os gráficos da casa para a tela Gráficos, na ordem de sempre: os que têm dados e, dos outros, o porquê (o app ainda sem a
    ferramenta, que não respondeu ou ainda sem dados). Sem nenhum app do gráfico ligado, o gráfico não aparece. links: {app:
    (o endereço do app no Home Assistant, o nome)}, para o «Abrir o <app>» de cada um."""
    links = links or {}
    respondeu = {a["app"] for a in t["apps"]}
    if not respondeu:  # nenhum app manda os números: um cartão só, com os que precisam de atualização (não cinco iguais); só fora do ar, nada
        velhos = porques([f for f in t["faltam"] if f.get("velho")])
        return [{"id": "graficos_da_casa", "titulo": "Gráficos da casa", "sinal": "neutro", "vazio": velhos}] if velhos else []
    out = []
    for gid, titulo, fazer, fontes, vazio in CASA:
        g = fazer(t["apps"])
        faltam = [f for f in t["faltam"] if fontes is None or f["app"] in fontes]
        porque = porques(faltam)
        if not g:
            veio = respondeu if fontes is None else respondeu & set(fontes)
            if not porque and not veio:
                continue
            g = {"id": gid, "titulo": titulo, "sinal": "neutro", "vazio": ([vazio] if veio else []) + porque}
        elif porque:
            g = dict(_sem_certeza(g, faltam), faltam=porque)
        if g.get("abrir") in links:
            g["link"] = {"href": links[g["abrir"]][0], "texto": f"Abrir {o_app({'app': g['abrir'], 'nome': links[g['abrir']][1]})}"}
        out.append(g)
    return out
