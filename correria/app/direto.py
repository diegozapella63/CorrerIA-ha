"""1.132.0 (o dono: «Claude direto e Gemini direto»; «tem que ter como configurar os dois»): a Conversa (a da tela e a do
WhatsApp) respondida direto pelo Claude, com as ferramentas dos apps em tool use de verdade, no lugar da IA do Home
Assistant. Quem decide o que lê, o que espera o sim e as guardas continua sendo o ia.Agente: este motor só conversa com o
Claude (o HTTP é o do provedores.py, só biblioteca padrão).

- As ferramentas vão todas, ordenadas, com o nome <app>__<nome> (o Claude aceita só letras, números, _ e -); só o núcleo
  vai à vista e as outras com defer_loading: o Claude acha pela busca de ferramentas do servidor (tool_search_tool_bm25).
  O cache_control vai na última à vista, no system e no fim da mensagem mais nova.
- Dentro de uma mensagem, a conversa com o Claude só cresce: o que ele devolveu volta igual (o thinking e os blocos do
  servidor também). Entre mensagens, o que houve antes vai só em texto, sem thinking: o bloco de thinking só vale na
  conversa que o produziu, e sem nenhum não há o que conferir.
- As leituras de uma rodada voltam juntas, numa mensagem só (um tool_result por chamada; o erro do app com is_error).
- O que grava não roda aqui: vira o pedido do sim (o Agente) e a vez acaba.
- Na tela, a busca na web do Claude (até 3 por mensagem, no Brasil, sem cidade); as fontes citadas viram links embaixo
  da resposta. No WhatsApp, a IA fica nos apps (a regra da Meta).
- Sem temperatura, top_p, top_k e thinking; o effort escrito; o fallback do servidor no Opus e no Sonnet (claude_corpo)."""
import json
import re
import time

import escopo as E
import ia
import provedores as P

BUSCA_FERRAMENTAS = {"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"}
BUSCA_WEB = {"type": "web_search_20260318", "name": "web_search", "max_uses": 3, "user_location": {"type": "approximate", "country": "BR"}}
RESUMO = "resumo_da_mudanca"  # o «resumo» do pedido do sim, que o CorrerIA tira antes de chamar o app
MAX_VISTA = 5                 # as ferramentas à vista (o núcleo); as outras, pela busca de ferramentas
MAX_PAUSAS = 3                # o pause_turn do servidor (a busca na web longa): até 3 vezes por rodada
MAX_FONTES = 8
ULTIMA = ("Agora responda com o que já tem, sem chamar mais ferramentas de leitura. Se algo ficou sem conferir, diga o que você não "
          "chegou a ver; não mande a pessoa procurar.")
NAO_FEITA = "Não foi feita agora: veja a nota do CorrerIA."
SEM_TEXTO = "(Responda à pessoa em texto.)"
CORTADA = "A resposta ficou grande demais e foi cortada. Pode pedir de um jeito mais curto?"
CACHE = {"type": "ephemeral"}


def nome_claude(f):
    """O nome da ferramenta no Claude: <app>__<nome> (^[a-zA-Z0-9_-]{1,64}$)."""
    bruto = f"{(f.get('app') or {}).get('app') or 'app'}__{f.get('nome') or f['id']}"
    return re.sub(r"[^a-zA-Z0-9_-]", "_", bruto)[:64]


def descricao(f):
    """A descrição que o Claude vê: o que ela faz ([lê], [grava] ou [faz na hora]), o app e o arquivo que recebe."""
    marca = "faz na hora; abrir, destrancar e o alarme esperam o sim" if ia.na_hora(f) else "grava; o CorrerIA mostra e só faz depois do sim" if f["grava"] else "lê"
    tipos = ", ".join(ia.TIPO_NOME.get(t, t) for t in f.get("anexo") or [])
    anexo = (f" Recebe as fotos que a pessoa mandou, se houver ({tipos}; opcional; não vão nos argumentos: o CorrerIA manda junto)." if f.get("anexo_opcional")
             else f" Recebe o arquivo que a pessoa mandou ({tipos}; não vai nos argumentos: o CorrerIA manda junto)." if f.get("anexo") else "")
    return f"[{marca}] {f['app']['nome']}: {f.get('descricao') or f.get('titulo') or ''}{anexo}"


def esquema(f):
    """A entrada da ferramenta (JSON Schema); as que gravam ganham o resumo_da_mudanca (o resumo do pedido do sim)."""
    e = f.get("entrada") if isinstance(f.get("entrada"), dict) else {}
    s = dict(e, type="object")
    props = dict(e["properties"]) if isinstance(e.get("properties"), dict) else {}
    if f.get("grava"):
        props[RESUMO] = {"type": "string", "description": "O que vai ser feito, numa frase curta para a pessoa (ex.: «Lançar R$ 45,90 de Mercado "
                                                          "hoje»). O CorrerIA mostra no pedido do sim e tira antes de chamar o app."}
    s["properties"] = props
    return s


def ferramentas(lista, web=False):
    """(tools, de_nome: nome do Claude → id, para_nome: id → nome do Claude). Ordem fixa (o cache): a busca de ferramentas, a
    busca na web (só na tela), as à vista (o núcleo, ordenadas; a última com o cache_control) e as escondidas (ordenadas)."""
    de_nome, para_nome = {}, {}
    for f in sorted(lista, key=lambda x: x["id"]):
        n = nome_claude(f)
        while n in de_nome:  # dois ids que dão o mesmo nome (raro): o segundo ganha um número
            n = n[:60] + f"_{len(de_nome) % 1000}"
        de_nome[n], para_nome[f["id"]] = f["id"], n
    vista = [f for f in lista if f["id"] in E.NUCLEO][:MAX_VISTA]
    if not vista and lista:  # pelo menos uma à vista: a leitura curta de um app (o resumo) ou a primeira
        curtas = [f for f in lista if not f["grava"] and f.get("nome") in E.INDICE]
        vista = [min(curtas or lista, key=lambda x: para_nome[x["id"]])]
    ids_vista = {f["id"] for f in vista}
    defs = lambda fs, adiada: [dict({"name": para_nome[f["id"]], "description": descricao(f), "input_schema": esquema(f)},
                                    **({"defer_loading": True} if adiada else {})) for f in sorted(fs, key=lambda x: para_nome[x["id"]])]
    a_vista = defs(vista, False)
    if a_vista:
        a_vista[-1]["cache_control"] = CACHE
    tools = [dict(BUSCA_FERRAMENTAS)] + ([dict(BUSCA_WEB)] if web else []) + a_vista + defs([f for f in lista if f["id"] not in ids_vista], True)
    return tools, de_nome, para_nome


def mensagens(historico, nota, trocar=lambda t: t):
    """A conversa de antes só em texto (sem thinking), alternando pessoa e IA, e a mensagem de agora com a nota do CorrerIA
    na frente. A primeira é sempre da pessoa; as seguidas do mesmo lado viram uma só (com um bloco cada)."""
    msgs = []
    for m in historico or []:
        txt = str(m.get("texto") or "").strip()[:4000]
        if not txt:
            continue
        papel = "assistant" if m.get("papel") == "ia" else "user"
        if papel == "assistant":
            txt = ia.sem_o_pedido_do_sim(txt)
        elif m.get("anexo"):
            txt = f"[anexou {m['anexo']}] {txt}"
        bloco = {"type": "text", "text": trocar(txt) if papel == "user" else txt}
        if not msgs and papel == "assistant":
            continue
        if msgs and msgs[-1]["role"] == papel:
            msgs[-1]["content"].append(bloco)
        else:
            msgs.append({"role": papel, "content": [bloco]})
    nota_b = {"type": "text", "text": trocar(nota)}
    if msgs and msgs[-1]["role"] == "user":
        msgs[-1]["content"].insert(0, nota_b)
    else:
        msgs.append({"role": "user", "content": [nota_b, {"type": "text", "text": "(sem texto)"}]})
    return msgs


class Claude:
    """O motor do ia.Agente para o Claude direto. comecar() uma vez por mensagem; rodada() a cada ida e volta."""
    nome = "o Claude direto"

    def __init__(self, chave, modelo, registrar=None, log=print, tipo="conversa:claude"):
        self.chave, self.modelo, self.tipo = chave, modelo, tipo
        self.registrar = registrar or (lambda *a: None)
        self.log = log
        self.fontes, self.letras, self.msgs, self.ids, self.rodadas = [], 0, [], [], 0
        self.tools, self.system, self.de_nome, self.para_nome = [], [], {}, {}

    def busca_web(self, canal):
        return canal != "whatsapp"

    def escolher(self, todas, historico, anexo, foco):
        """Todas: as que não estão no núcleo vão escondidas, e o Claude acha pela busca de ferramentas."""
        return {"ids": {f["id"] for f in todas}, "apps": {f["app"]["app"] for f in todas}, "filtrou": False, "motivo": "todas (Claude direto)"}

    def trocar(self, texto):
        """Os ids das ferramentas no texto (as regras, as notas) com o nome que o Claude vê (gerencia_lancar → gerencia__lancar)."""
        if not self.para_nome:
            return texto
        rx = re.compile(r"\b(" + "|".join(re.escape(i) for i in sorted(self.para_nome, key=len, reverse=True)) + r")\b")
        return rx.sub(lambda m: self.para_nome[m.group(1)], str(texto or "")).replace("<app>_ler_arquivo", "<app>__ler_arquivo")

    def comecar(self, lista, historico, sistema, nota, canal="correria"):
        self.tools, self.de_nome, self.para_nome = ferramentas(lista, web=self.busca_web(canal))
        self.system = [{"type": "text", "text": self.trocar(sistema), "cache_control": CACHE}]
        self.msgs = mensagens(historico, nota, self.trocar)
        self.ids, self.rodadas, self.fontes = [], 0, []

    def _com_marca(self):
        """As mensagens com o cache_control no último bloco da mensagem da pessoa mais nova (a pergunta ou os resultados)."""
        msgs = list(self.msgs)
        for i in range(len(msgs) - 1, -1, -1):
            if msgs[i]["role"] == "user" and msgs[i]["content"]:
                blocos = list(msgs[i]["content"])
                blocos[-1] = dict(blocos[-1], cache_control=CACHE)
                msgs[i] = dict(msgs[i], content=blocos)
                break
        return msgs

    def _pedir(self):
        corpo, beta = P.claude_corpo(self.modelo, self._com_marca(), system=self.system, tools=self.tools)
        self.letras = len(json.dumps(corpo, ensure_ascii=False))
        comeco = time.time()
        try:
            r = P.claude_pedir(self.chave, "POST", "/v1/messages", corpo, beta=beta, timeout=150)
        except P.ErroProvedor as e:
            self.registrar(self.tipo, self.modelo, {}, time.time() - comeco, str(e))
            raise
        u = P.uso_claude(r)
        modelo = str(r.get("model") or self.modelo)
        self.registrar(self.tipo, modelo, u, time.time() - comeco, None)
        self.log(f"Claude direto ({modelo}): {u['entrada']} tokens de entrada, {u['cache_lida']} lidos do cache, {u['cache_gravada']} "
                 f"gravados no cache, {u['saida']} de saída" + (f", {u['buscas']} buscas na web" if u["buscas"] else "") + ".")
        return r

    def _resultados(self, devolver, ultima):
        """A mensagem da pessoa com um tool_result para cada chamada da resposta anterior (as notas das guardas depois)."""
        por_id, notas = {}, []
        for c, texto, erro in devolver:
            i = (c or {}).get("_id") if isinstance(c, dict) else None
            if i in self.ids:
                x = por_id.setdefault(i, {"type": "tool_result", "tool_use_id": i, "content": "", "is_error": False})
                x["content"] = (x["content"] + "\n" if x["content"] else "") + str(texto)
                x["is_error"] = x["is_error"] or bool(erro)
            else:
                notas.append(str(texto))
        blocos = [dict(por_id.get(i) or {"type": "tool_result", "tool_use_id": i, "content": NAO_FEITA, "is_error": True}) for i in self.ids]
        for b in blocos:
            b["content"] = b["content"] or "(vazio)"
        blocos += [{"type": "text", "text": self.trocar(n)} for n in notas]
        if ultima:
            blocos.append({"type": "text", "text": ULTIMA})
        return blocos or [{"type": "text", "text": SEM_TEXTO}]

    def rodada(self, devolver, ultima):
        """Uma ida e volta: o que a rodada anterior devolveu vai numa mensagem só; volta {chamar, resposta} como o JSON da IA
        do Home Assistant (cada chamada com o _id do tool_use)."""
        if self.rodadas:
            self.msgs.append({"role": "user", "content": self._resultados(devolver, ultima)})
        elif ultima:
            self.msgs[-1]["content"].append({"type": "text", "text": ULTIMA})
        self.rodadas += 1
        conteudo = []
        for _ in range(MAX_PAUSAS + 1):
            r = self._pedir()
            blocos = [b for b in r.get("content") or [] if isinstance(b, dict)]
            self.msgs.append({"role": "assistant", "content": r.get("content") if isinstance(r.get("content"), list) else []})
            conteudo += blocos
            if r.get("stop_reason") != "pause_turn":  # o servidor parou no meio (a busca): volta igual, sem mensagem nova
                break
        return self._ler(r, conteudo)

    def _ler(self, r, conteudo):
        self.ids = []
        parada = r.get("stop_reason")
        if parada == "refusal":
            det = r.get("stop_details") if isinstance(r.get("stop_details"), dict) else {}
            self.log(f"Claude direto: recusou ({det.get('category') or 'sem categoria'}).")
            return {"chamar": [], "resposta": ia.sem_ids(P.recusa(r)) + " Tente perguntar de outro jeito."}
        textos, chamar = [], []
        for b in conteudo:
            t = b.get("type")
            if t == "text":
                textos.append(str(b.get("text") or ""))
                for c in b.get("citations") or []:
                    url = str((c or {}).get("url") or "") if isinstance(c, dict) else ""
                    if url.startswith(("https://", "http://")) and url not in {x["url"] for x in self.fontes} and len(self.fontes) < MAX_FONTES:
                        self.fontes.append({"titulo": str(c.get("title") or url)[:200], "url": url[:2000]})
            elif t == "tool_use" and parada != "max_tokens":  # cortada, a chamada pode ter vindo pela metade
                args = dict(b.get("input")) if isinstance(b.get("input"), dict) else {}
                resumo = str(args.pop(RESUMO, "") or "").strip()
                chamar.append({"ferramenta": self.de_nome.get(str(b.get("name") or ""), str(b.get("name") or "")), "argumentos": args,
                               "resumo": resumo, "_id": str(b.get("id") or "")})
                self.ids.append(str(b.get("id") or ""))
            elif t == "web_search_tool_result" and isinstance(b.get("content"), dict):  # o erro da busca vem com 200
                self.log(f"Claude direto: a busca na web não deu certo ({b['content'].get('error_code') or 'erro'}).")
        texto = "".join(textos).strip()
        if parada == "max_tokens":
            return {"chamar": [], "resposta": texto + ("\n\n(A resposta foi cortada: era grande demais.)" if texto else CORTADA)}
        return {"chamar": chamar, "resposta": texto}
