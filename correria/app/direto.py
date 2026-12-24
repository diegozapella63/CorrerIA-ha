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
- Sem temperatura, top_p, top_k e thinking; o effort escrito; o fallback do servidor (claude_corpo).
- 1.159.0: o Claude pode pedir uma ferramenta daqui com uma busca dele ainda no meio. Até o resultado dela chegar, a mensagem
  da pessoa só pode ter resultados de ferramentas: as notas das guardas e o ULTIMA esperam a rodada seguinte (guardadas)."""
import hashlib
import json
import os
import re
import threading
import time

import apps as A
import escopo as E
import ia
import provedores as P

BUSCA_FERRAMENTAS = {"type": "tool_search_tool_bm25_20251119", "name": "tool_search_tool_bm25"}
BUSCA_WEB = P.BUSCA_WEB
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


def frase(e):
    """1.158.0: o que a pessoa lê quando o Claude ou o Gemini direto falha (P.ErroProvedor): o que ela arruma (a chave, o
    arquivo, a pergunta) vai como está; o limite e o resto, com as frases da família (o texto do provedor fica no registro e
    no Uso da IA)."""
    t = str(e)
    if e.status == 429:
        return A.LIMITE
    return t if e.status == 400 or re.search(r"a chave d|cortada|não quis responder", t) else A.FORA_DO_AR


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


def nomes(lista):
    """(de_nome: nome do provedor → id, para_nome: id → nome do provedor), sempre os mesmos para os mesmos ids."""
    de_nome, para_nome = {}, {}
    for f in sorted(lista, key=lambda x: x["id"]):
        n = nome_claude(f)
        while n in de_nome:  # dois ids que dão o mesmo nome (raro): o segundo ganha um número
            n = n[:58] + f"_{len(de_nome) % 1000}"
        de_nome[n], para_nome[f["id"]] = f["id"], n
    return de_nome, para_nome


def ferramentas(lista, web=False):
    """(tools, de_nome: nome do Claude → id, para_nome: id → nome do Claude). Ordem fixa (o cache): a busca de ferramentas, a
    busca na web (só na tela), as à vista (o núcleo, ordenadas; a última com o cache_control) e as escondidas (ordenadas)."""
    de_nome, para_nome = nomes(lista)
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
    nome = "o Claude API"  # 1.137.0: o nome da tela (o dono: «Renomeia para Claude API e Gemini API»)

    def __init__(self, chave, modelo, registrar=None, log=print, tipo="conversa:claude"):
        self.chave, self.modelo, self.tipo = chave, modelo, tipo
        self.registrar = registrar or (lambda *a: None)
        self.log = log
        self.fontes, self.letras, self.msgs, self.ids, self.rodadas = [], 0, [], [], 0
        self.tools, self.system, self.de_nome, self.para_nome = [], [], {}, {}
        self.abertas, self.guardadas, self.leituras = [], [], set()  # as buscas do Claude sem resultado, os textos que esperam e o que só lê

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
        self.abertas, self.guardadas, self.leituras = [], [], {f["id"] for f in lista if not f["grava"]}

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
            self.registrar(self.tipo, self.modelo, {}, time.time() - comeco, e.tecnico)
            raise
        u = P.uso_claude(r)
        modelo = str(r.get("model") or self.modelo)
        self.registrar(self.tipo, modelo, u, time.time() - comeco, None)
        self.log(f"Claude direto ({modelo}): {u['entrada']} tokens de entrada, {u['cache_lida']} lidos do cache, {u['cache_gravada']} "
                 f"gravados no cache, {u['saida']} de saída" + (f", {u['buscas']} buscas na web" if u["buscas"] else "") + ".")
        return r

    def _juntar(self, devolver):
        """({id: [texto, erro]} das chamadas da resposta anterior, as notas gerais das guardas)."""
        por_id, notas = {}, []
        for c, texto, erro in devolver:
            i = (c or {}).get("_id") if isinstance(c, dict) else None
            if i in self.ids:
                x = por_id.setdefault(i, ["", False])
                x[0] = (x[0] + "\n" if x[0] else "") + str(texto)
                x[1] = x[1] or bool(erro)
            else:
                notas.append(str(texto))
        return {i: por_id.get(i) or [NAO_FEITA, True] for i in self.ids}, notas

    def _resultados(self, devolver, ultima):
        """A mensagem da pessoa com um tool_result para cada chamada da resposta anterior (as notas das guardas depois)."""
        por_id, notas = self._juntar(devolver)
        blocos = [{"type": "tool_result", "tool_use_id": i, "content": por_id[i][0] or "(vazio)", "is_error": por_id[i][1]} for i in self.ids]
        self.guardadas += [self.trocar(n) for n in notas]
        if ultima and ULTIMA not in self.guardadas:
            self.guardadas.append(ULTIMA)
        if self.abertas:
            return blocos
        blocos += [{"type": "text", "text": t} for t in self.guardadas]
        self.guardadas = []
        return blocos or [{"type": "text", "text": SEM_TEXTO}]

    def _guardar(self, r):
        """A resposta entra na conversa, igual, e as buscas do Claude que ela deixou sem resultado ficam em abertas. Cortada no meio
        de uma busca (max_tokens), ela fica fora: o Claude recusaria a conversa."""
        blocos = [b for b in r.get("content") or [] if isinstance(b, dict)]
        abertas = list(self.abertas)
        for b in blocos:
            if b.get("type") in ("server_tool_use", "mcp_tool_use"):
                abertas.append(b.get("id"))
            elif b.get("tool_use_id") in abertas:
                abertas.remove(b["tool_use_id"])
        if not abertas or r.get("stop_reason") in ("tool_use", "pause_turn"):
            self.abertas = abertas
            self.msgs.append({"role": "assistant", "content": r.get("content") if isinstance(r.get("content"), list) else []})
        return blocos

    def rodada(self, devolver, ultima):
        """Uma ida e volta: o que a rodada anterior devolveu vai numa mensagem só; volta {chamar, resposta} como o JSON da IA
        do Home Assistant (cada chamada com o _id do tool_use)."""
        if self.rodadas:
            blocos = self._resultados(devolver, ultima)
            if blocos:  # só com uma busca deles aberta e nada a devolver, vai como no pause_turn: sem mensagem nova
                self.msgs.append({"role": "user", "content": blocos})
        elif ultima:
            self.msgs[-1]["content"].append({"type": "text", "text": ULTIMA})
        self.rodadas += 1
        conteudo = []
        for _ in range(MAX_PAUSAS + 1):
            r = self._pedir()
            conteudo += self._guardar(r)
            if r.get("stop_reason") != "pause_turn":  # o servidor parou no meio (a busca): volta igual, sem mensagem nova
                break
        saida = self._ler(r, conteudo)
        if ultima and self.guardadas and not self.abertas and saida["chamar"] and all(c["ferramenta"] in self.leituras for c in saida["chamar"]):
            return self.rodada([], True)  # o ULTIMA esperava a busca, e o Claude quis ler mais: agora ele vai
        return saida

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


# ---------------------------------------------------------------- 1.133.0: as ferramentas pelo sentido e o Gemini direto
K_SENTIDO = 12      # as ferramentas mais perto da pergunta, além das do escopo, do núcleo e da resposta anterior
LOTE_VETORES = 100  # o batchEmbedContents aceita até 100 textos por pedido
TRAVA = threading.Lock()       # o arquivo dos vetores
FAZENDO = threading.Lock()     # os vetores que faltam, em segundo plano (um de cada vez)
RECUSA_GEMINI = {"SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII", "RECITATION", "IMAGE_SAFETY"}
GEMINI_PESQUISA = ("Pesquise e responda em português do Brasil, curto, com os números, as datas e os nomes das lojas ou dos sites. "
                   "Sem os endereços na resposta: o CorrerIA mostra as fontes.")


def texto_ferramenta(f):
    """O texto de uma ferramenta que vira vetor: o app, o título e a descrição (sem IMEI, série e telefone)."""
    return P.limpar(f"{f['app']['nome']}: {f.get('titulo') or f.get('nome') or ''}. {f.get('descricao') or ''}".strip())[:2000]


def chave_vetor(texto):
    """A chave do vetor guardado: o sha256 do modelo, da dimensão e do texto (mudou um deles, o vetor é outro)."""
    return hashlib.sha256(f"{P.VETOR_MODELO}|{P.DIM}|{texto}".encode()).hexdigest()


def pergunta_de(historico):
    """O pedido desta vez (as mensagens da pessoa depois da última resposta da IA), sem IMEI, série e telefone."""
    hist = [m for m in historico or [] if isinstance(m, dict)]
    ult = max((i for i, m in enumerate(hist) if m.get("papel") == "ia"), default=-1)
    return P.limpar(" \n".join(str(m.get("texto") or "") for m in hist[ult + 1:]).strip())[:2000]


def da_resposta_anterior(historico, todas):
    """As ferramentas que a resposta anterior da IA usou (o «usou» dela)."""
    ult = next((m for m in reversed(historico or []) if isinstance(m, dict) and m.get("papel") == "ia"), {})
    return {str(u.get("ferramenta")) for u in ult.get("usou") or [] if isinstance(u, dict)} & {f["id"] for f in todas}


class Sentido:
    """As ferramentas pelo sentido da pergunta: o vetor de cada ferramenta (RETRIEVAL_DOCUMENT, uma vez, guardado em /data
    pela chave_vetor) e o da pergunta (RETRIEVAL_QUERY). Vão as K mais perto, junto das do escopo.py, do núcleo e da
    resposta anterior. Quando tudo cabe (o escopo não filtrou), nada vai ao Google. Qualquer erro: o escopo sozinho."""

    def __init__(self, chave, arq, log=print, timeout=20, k=K_SENTIDO, registrar=None, esperar=True):
        self.chave, self.arq, self.log, self.timeout, self.k = chave, arq, log, timeout, k
        self.registrar = registrar or (lambda *a: None)
        self.esperar = esperar  # False (a IA do Home Assistant, 3 s): os vetores que faltam vêm em segundo plano
        self.fio, self.tamanhos = None, None

    def _ler(self):
        try:
            with open(self.arq, encoding="utf-8") as f:
                v = json.load(f)
            return v if isinstance(v, dict) else {}
        except (OSError, ValueError):
            return {}

    def _vetores(self, textos, tipo):
        comeco = time.time()
        try:
            vs = P.vetores(self.chave, textos, tipo, self.timeout)
        except P.ErroProvedor as e:
            self.registrar("ferramentas:sentido", P.VETOR_MODELO, {}, time.time() - comeco, e.tecnico)
            raise
        self.registrar("ferramentas:sentido", P.VETOR_MODELO, {"entrada": sum(len(t) for t in textos) // 4}, time.time() - comeco, None)
        return vs

    def documentos(self, todas):
        """{id: vetor} de todas; as que faltam no arquivo vão ao Google (em lotes) e ficam guardadas."""
        textos = {f["id"]: texto_ferramenta(f) for f in todas}
        chaves = {i: chave_vetor(t) for i, t in textos.items()}
        with TRAVA:
            cache = self._ler()
        faltam = [i for i in sorted(textos) if not isinstance(cache.get(chaves[i]), list)]
        if faltam and not self.esperar:
            self._em_segundo_plano(todas)
            raise P.ErroProvedor(503, f"os vetores de {len(faltam)} ferramentas ainda estão sendo feitos")
        for n in range(0, len(faltam), LOTE_VETORES):
            lote = faltam[n:n + LOTE_VETORES]
            cache.update({chaves[i]: v for i, v in zip(lote, self._vetores([textos[i] for i in lote], "RETRIEVAL_DOCUMENT"))})
        if faltam:
            with TRAVA:
                atual = self._ler()
                atual.update({chaves[i]: cache[chaves[i]] for i in textos})
                vivas = set(chaves.values())
                if len(atual) > 2 * len(vivas) + 100:  # ferramentas que mudaram de texto: os vetores velhos saem
                    atual = {k: v for k, v in atual.items() if k in vivas}
                tmp = self.arq + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(atual, f)
                os.replace(tmp, self.arq)
        return {i: cache[chaves[i]] for i in textos}

    def _em_segundo_plano(self, todas):
        if not FAZENDO.acquire(blocking=False):
            return

        def fazer():
            try:
                Sentido(self.chave, self.arq, self.log, timeout=60, k=self.k, registrar=self.registrar).documentos(todas)
            except P.ErroProvedor as e:
                self.log(f"IA: os vetores das ferramentas não vieram ({e}).")
            finally:
                FAZENDO.release()
        self.fio = threading.Thread(target=fazer, daemon=True, name="vetores")
        self.fio.start()

    def melhores(self, todas, historico):
        """Os ids das K ferramentas mais perto da pergunta (o produto escalar: os vetores já vêm normalizados)."""
        pergunta = pergunta_de(historico)
        if not pergunta:
            return []
        docs = self.documentos(todas)
        q = self._vetores([pergunta], "RETRIEVAL_QUERY")[0]
        notas = sorted(((-sum(a * b for a, b in zip(q, v)), i) for i, v in docs.items()))
        return [i for _, i in notas[:self.k]]

    def escolher(self, todas, historico, anexo=None, foco=()):
        base = E.escolher(todas, historico, anexo=anexo, foco=foco)
        if not base["filtrou"]:
            return base
        try:
            top = self.melhores(todas, historico)
        except P.ErroProvedor as e:
            self.log(f"IA: as ferramentas pelo sentido não vieram ({e}); vai a escolha pelas palavras.")
            return base
        existem = {f["id"] for f in todas}
        vai = lambda ids: [f for f in todas if f["id"] in ids or f["app"]["app"] in base["apps"]]
        ids = base["ids"] | set(top) | (set(E.NUCLEO) & existem) | da_resposta_anterior(historico, todas)
        antes, depois = vai(base["ids"]), vai(ids)
        self.tamanhos = (sum(E.tamanho(f) for f in antes), sum(E.tamanho(f) for f in depois))
        self.log(f"IA: ferramentas pelo sentido: {len(antes)} → {len(depois)} ferramentas, {self.tamanhos[0]} → {self.tamanhos[1]} letras.")
        return dict(base, ids=ids, filtrou=len(depois) < len(todas), motivo=f"{base['motivo']}; sentido: +{len(depois) - len(antes)}")


def esquema_gemini(s):
    """O JSON Schema de uma entrada no Schema do Gemini (o da OpenAPI: os tipos em maiúsculas; o null vira nullable)."""
    if not isinstance(s, dict):
        return {"type": "STRING"}
    if "type" not in s and isinstance(s.get("anyOf"), list):
        op = next((x for x in s["anyOf"] if isinstance(x, dict) and x.get("type") != "null"), {})
        return dict(esquema_gemini(op), nullable=True)
    t, nulo = s.get("type") or "string", False
    if isinstance(t, list):
        nulo, t = "null" in t, next((x for x in t if x != "null"), "string")
    out = {"type": str(t).upper()}
    if s.get("description"):
        out["description"] = str(s["description"])
    if nulo:
        out["nullable"] = True
    if out["type"] == "STRING" and isinstance(s.get("enum"), list):
        out["enum"] = [str(x) for x in s["enum"]]
    if out["type"] == "OBJECT" and isinstance(s.get("properties"), dict) and s["properties"]:
        out["properties"] = {k: esquema_gemini(v) for k, v in s["properties"].items()}
        req = [r for r in s.get("required") or [] if r in out["properties"]]
        if req:
            out["required"] = req
    if out["type"] == "ARRAY":
        out["items"] = esquema_gemini(s.get("items") or {})
    return out


def declaracoes(lista, para_nome):
    """As functionDeclarations, em ordem; sem argumentos, sem o parameters (o Gemini recusa o objeto vazio)."""
    out = []
    for f in sorted(lista, key=lambda x: para_nome[x["id"]]):
        d = {"name": para_nome[f["id"]], "description": descricao(f)}
        s = esquema_gemini(esquema(f))
        if s.get("properties"):
            d["parameters"] = s
        out.append(d)
    return out


class Gemini(Claude):
    """O motor do ia.Agente para o Gemini direto: o generateContent com as functionDeclarations das ferramentas escolhidas
    pelo sentido (o Sentido). A Busca do Google e as functionDeclarations juntas na mesma chamada só estão documentadas
    na Interactions API (aistudio.google.com/docs/tool-combination), não no generateContent: a pesquisa na internet vai
    pela internet_pesquisar, com o buscar do provedores.py (o mesmo da central), numa chamada à parte."""
    nome = "o Gemini API"
    sobre_ferramentas = ia.DIRETO_GEMINI

    def __init__(self, chave, modelo, sentido=None, registrar=None, log=print, tipo="conversa:gemini"):
        super().__init__(chave, modelo, registrar=registrar, log=log, tipo=tipo)
        self.sentido, self.decl, self.chamadas = sentido, [], []

    def busca_web(self, canal):
        return False

    def escolher(self, todas, historico, anexo, foco):
        return self.sentido.escolher(todas, historico, anexo, foco) if self.sentido else None

    def pesquisar(self, pergunta):
        """A internet_pesquisar: a busca com fonte do Google; as fontes viram os links embaixo da resposta."""
        comeco = time.time()
        try:
            r = P.buscar(self.chave, self.modelo, P.limpar(pergunta), instrucoes=GEMINI_PESQUISA)
        except P.ErroProvedor as e:
            self.registrar("pesquisa:gemini", self.modelo, e.uso, time.time() - comeco, e.tecnico)
            raise ia.ErroIA(frase(e), e.tecnico) from None
        self.registrar("pesquisa:gemini", self.modelo, r["uso"], time.time() - comeco, None)
        for x in r["fontes"]:
            if x["url"] not in {y["url"] for y in self.fontes} and len(self.fontes) < MAX_FONTES:
                self.fontes.append(x)
        return r["texto"]

    def atualizar(self, lista):
        """As ferramentas desta rodada (o correria_mais_ferramentas pode ter trazido as de outro app)."""
        self.de_nome, self.para_nome = nomes(lista)
        self.decl = declaracoes(lista, self.para_nome)

    def comecar(self, lista, historico, sistema, nota, canal="correria"):
        self.atualizar(lista)
        self.system = self.trocar(sistema)
        self.msgs = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": b["text"]} for b in m["content"]]}
                     for m in mensagens(historico, nota, self.trocar)]
        self.ids, self.chamadas, self.rodadas, self.fontes = [], [], 0, []

    def _pedir(self):
        corpo = {"systemInstruction": {"parts": [{"text": self.system}]}, "contents": self.msgs,
                 "generationConfig": {"maxOutputTokens": P.MAX_TOKENS}}
        if self.decl:
            corpo["tools"] = [{"functionDeclarations": self.decl}]
        self.letras = len(json.dumps(corpo, ensure_ascii=False))
        comeco = time.time()
        try:
            r = P.gemini_gerar(self.chave, self.modelo, corpo, timeout=150)
        except P.ErroProvedor as e:
            self.registrar(self.tipo, self.modelo, {}, time.time() - comeco, e.tecnico)
            raise
        u = P._uso_gemini(r)
        self.registrar(self.tipo, self.modelo, u, time.time() - comeco, None)
        cache = int(((r.get("usageMetadata") or {}) if isinstance(r.get("usageMetadata"), dict) else {}).get("cachedContentTokenCount") or 0)
        self.log(f"Gemini direto ({self.modelo}): {u['entrada']} tokens de entrada ({cache} do cache), {u['saida']} de saída, "
                 f"{len(self.decl)} ferramentas.")
        return r

    def _resultados(self, devolver, ultima):
        """Um functionResponse para cada functionCall da resposta anterior, na mesma ordem (as notas depois)."""
        por_id, notas = self._juntar(devolver)
        partes = [{"functionResponse": dict({"name": nome, "response": {"erro" if por_id[i][1] else "resultado": por_id[i][0] or "(vazio)"}},
                                            **({"id": i} if com_id else {}))} for i, nome, com_id in self.chamadas]
        partes += [{"text": self.trocar(n)} for n in notas]
        if ultima:
            partes.append({"text": ULTIMA})
        return partes or [{"text": SEM_TEXTO}]

    def rodada(self, devolver, ultima):
        if self.rodadas:
            self.msgs.append({"role": "user", "parts": self._resultados(devolver, ultima)})
        elif ultima:
            self.msgs[-1]["parts"].append({"text": ULTIMA})
        self.rodadas += 1
        r = self._pedir()
        cand = next((c for c in r.get("candidates") or [] if isinstance(c, dict)), {})
        conteudo = cand.get("content") if isinstance(cand.get("content"), dict) else {}
        partes = [p for p in conteudo.get("parts") or [] if isinstance(p, dict)]
        if partes:  # volta igual (o thoughtSignature junto)
            self.msgs.append({"role": "model", "parts": partes})
        fb = r.get("promptFeedback") if isinstance(r.get("promptFeedback"), dict) else {}
        return self._ler_gemini(fb.get("blockReason"), cand.get("finishReason"), partes)

    def _ler_gemini(self, bloqueio, parada, partes):
        self.ids, self.chamadas = [], []
        if bloqueio or parada in RECUSA_GEMINI:
            self.log(f"Gemini direto: recusou ({bloqueio or parada}).")
            return {"chamar": [], "resposta": "O Gemini não quis responder a isso. Tente perguntar de outro jeito."}
        textos, chamar = [], []
        for n, p in enumerate(partes):
            if p.get("thought"):
                continue
            if p.get("text"):
                textos.append(str(p["text"]))
            fc = p.get("functionCall")
            if isinstance(fc, dict) and parada != "MAX_TOKENS":
                nome = str(fc.get("name") or "")
                i = str(fc.get("id") or f"chamada_{self.rodadas}_{n}")
                args = dict(fc.get("args")) if isinstance(fc.get("args"), dict) else {}
                resumo = str(args.pop(RESUMO, "") or "").strip()
                chamar.append({"ferramenta": self.de_nome.get(nome, nome), "argumentos": args, "resumo": resumo, "_id": i})
                self.ids.append(i)
                self.chamadas.append((i, nome, bool(fc.get("id"))))
        texto = "".join(textos).strip()
        if parada == "MAX_TOKENS":
            return {"chamar": [], "resposta": texto + ("\n\n(A resposta foi cortada: era grande demais.)" if texto else CORTADA)}
        return {"chamar": chamar, "resposta": texto}
