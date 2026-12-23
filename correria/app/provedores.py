"""1.131.0 (o dono: «Claude direto e Gemini direto»; «tem que ter como configurar os dois e em todos os apps… lá nas caixas
de seleção das IAs»; «o correria seja a central dessa configuração»): as duas IAs chamadas direto, sem o Home Assistant no
meio, com as chaves que ficam só no /data do CorrerIA (config.json, 600). Só biblioteca padrão (urllib).

- Gemini (Google AI Studio): os vetores de sentido (batchEmbedContents), a pergunta com a Busca do Google (generateContent
  com google_search; as fontes do groundingMetadata) e o gerar (generateContent, com responseSchema quando há estrutura).
- Claude (Anthropic): o gerar (POST /v1/messages, com output_config.format quando há estrutura) e o teste da chave (GET
  /v1/models). Nada de temperature, top_p nem top_k (a versão 2026-10-21 recusa); o effort vai sempre escrito; sem o
  thinking (o adaptativo é o padrão). Opus e Sonnet levam o fallback do servidor (fallbacks: default).

Nenhum texto sai sem o limpar(): o IMEI, o número de série e o telefone viram «[…]». Os preços (US$ por milhão de tokens)
ficam num lugar só, o PRECOS, com a data de quando foram conferidos."""
import base64
import binascii
import json
import math
import re
import time
import urllib.error
import urllib.request
from datetime import date

GEMINI_API = "https://generativelanguage.googleapis.com/v1beta"  # os testes trocam por um Google de mentira
CLAUDE_API = "https://api.anthropic.com"                        # e por uma Anthropic de mentira
dormir = time.sleep  # a espera entre as tentativas (os testes trocam)

# ---------------------------------------------------------------- os modelos (a escolha de cada chave)
# Gemini (aistudio.google.com/docs/models, dezembro de 2026): o Flash estável mais novo (o padrão) e o Gemini 4 Carbon, o
# mais capaz e estável (não há um «Pro» estável: o gemini-3.1-pro-preview é prévia e as prévias saem do ar)
GEMINI_MODELOS = (("gemini-3.8-flash", "Gemini 3.8 Flash"), ("gemini-4-carbon", "Gemini 4 Carbon (o mais capaz)"))
GEMINI_PADRAO = GEMINI_MODELOS[0][0]
# os vetores: o gemini-embedding-001 aceita o taskType (o gemini-embedding-2 pede a tarefa escrita no texto); 768 dimensões
VETOR_MODELO = "gemini-embedding-001"
DIM = 768
TIPOS_VETOR = ("SEMANTIC_SIMILARITY", "RETRIEVAL_QUERY", "RETRIEVAL_DOCUMENT")
# Claude: os ids exatos, sem data no fim
CLAUDE_MODELOS = (("claude-opus-5-5", "Claude Opus 5.5"), ("claude-sonnet-5-5", "Claude Sonnet 5.5"), ("claude-haiku-5-5", "Claude Haiku 5.5"))
CLAUDE_PADRAO = CLAUDE_MODELOS[0][0]
CLAUDE_VERSAO = "2026-10-21"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
SEM_FALLBACK = {"claude-haiku-5-5"}  # o Haiku não tem o fallback do servidor
MAX_TOKENS = 16000
ESFORCO = "medium"

# ---------------------------------------------------------------- os preços (preços de 2026-11)
PRECOS_DE = "2026-11"
# US$ por milhão de tokens: (entrada, saída, cache lido, cache gravado de 5 min). Claude: platform.claude.com (o cache
# gravado é 1,25 × a entrada; o lido do Haiku, 0,1 ×). Gemini: aistudio.google.com/docs/models (a saída conta o pensamento;
# o cache do Gemini vem dentro da entrada e é cobrado como ela, uma estimativa por cima)
PRECOS = {
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "gemini-3.8-flash": (0.75, 3.75, 0.0, 0.0),
    "gemini-4-carbon": (4.00, 20.00, 0.0, 0.0),
    "gemini-embedding-001": (0.15, 0.0, 0.0, 0.0),
}
PRECOS_2027 = {"gemini-3.8-flash": (1.50, 7.50, 0.0, 0.0)}  # o Google dobra o 3.8 Flash em 1º de janeiro de 2027
BUSCA_CLAUDE = 10.00 / 1000  # a busca na web do Claude, por busca
BUSCA_GEMINI = 14.00 / 1000  # a Busca do Google, por consulta, depois das 5.000 grátis do mês (aqui, sempre pelo preço cheio)


def preco(modelo, dia=None):
    dia = dia or date.today()
    if dia >= date(2027, 1, 1) and modelo in PRECOS_2027:
        return PRECOS_2027[modelo]
    return PRECOS.get(modelo) or PRECOS.get(next((m for m in PRECOS if str(modelo or "").startswith(m)), ""), (0.0, 0.0, 0.0, 0.0))


def custo(modelo, uso, dia=None):
    """O custo estimado de uma chamada, em US$: uso = {entrada, saida, cache_lida, cache_gravada, buscas}."""
    e, s, cl, cg = preco(modelo, dia)
    u = {k: int((uso or {}).get(k) or 0) for k in ("entrada", "saida", "cache_lida", "cache_gravada", "buscas")}
    busca = BUSCA_CLAUDE if str(modelo).startswith("claude") else BUSCA_GEMINI
    return round((u["entrada"] * e + u["saida"] * s + u["cache_lida"] * cl + u["cache_gravada"] * cg) / 1e6 + u["buscas"] * busca, 6)


# ---------------------------------------------------------------- o que nunca sai daqui
TIRADO = "[…]"
# o rótulo com o código («IMEI: 35…», «nº de série ABC123»): fica o rótulo, sai o código
ROTULO_RE = re.compile(r"\b(imei|n[uú]mero de s[eé]rie|n[ºo°]\.? de s[eé]rie|s[eé]rie|serial|s/n|sn)\s*[:#nº°.]*\s*(?=[A-Za-z0-9-]*\d)[A-Za-z0-9][A-Za-z0-9-]{4,}", re.I)
# o telefone (com o DDD, com ou sem o +55) e os números longos (11 a 17 dígitos: o IMEI, o celular sem espaço)
FONE_RE = re.compile(r"(?:\+?55[\s.-]?)?\(?\b\d{2}\)?[\s.-]?9?\d{4}[\s.-]\d{4}\b|\b\d{11,17}\b")
DATA_RE = re.compile(r"\b\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}\b|\b\d{1,2}:\d{2}(?::\d{2})?\b")
# o que sobra parecido com um deles: o rótulo de novo ou 9 dígitos seguidos (com espaço, ponto ou traço entre eles)
SOBRA_RE = re.compile(r"\b(?:imei|n[uú]mero de s[eé]rie|serial|s/n)\b|\d(?:[\s.-]?\d){8,}", re.I)


def limpar(texto):
    """O texto sem o IMEI, o número de série e o telefone (no lugar, «[…]»)."""
    t = ROTULO_RE.sub(lambda m: m.group(1) + " " + TIRADO, str(texto or ""))
    return FONE_RE.sub(TIRADO, t)


def sobra(texto):
    """Ainda parece ter um IMEI, um número de série ou um telefone (as datas e as horas não contam)."""
    return bool(SOBRA_RE.search(DATA_RE.sub(" ", str(texto or ""))))


# ---------------------------------------------------------------- os erros
class ErroProvedor(Exception):
    """status: 400 (o pedido), 429 (espera: segundos), 502 (o provedor recusou ou respondeu fora do formato) ou 503 (sem a
    chave, a chave recusada ou o provedor fora do ar). tecnico (1.158.0): o que o provedor disse (em inglês), só para o
    registro e o Uso da IA."""

    def __init__(self, status, msg, espera=0, tecnico=""):
        super().__init__(msg)
        self.status, self.msg, self.espera, self.tecnico = status, msg, int(espera or 0), tecnico or msg


def _ler_erro(corpo):
    try:
        e = json.loads(corpo or b"{}").get("error")
    except (ValueError, AttributeError):
        e = None
    return e if isinstance(e, dict) else {}


def _espera_google(err, padrao=60):
    for d in err.get("details") or []:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)s", str((d or {}).get("retryDelay") or "")) if isinstance(d, dict) else None
        if m:
            return max(1, math.ceil(float(m.group(1))))
    return padrao


def erro_google(code, corpo):
    err = _ler_erro(corpo)
    msg, status = str(err.get("message") or "")[:200], str(err.get("status") or "")
    if code == 429 or status == "RESOURCE_EXHAUSTED":
        return ErroProvedor(429, "O Google pediu para esperar (a cota da chave do Gemini).", _espera_google(err))
    if code in (401, 403) or "API_KEY_INVALID" in json.dumps(err) or status in ("PERMISSION_DENIED", "UNAUTHENTICATED"):
        return ErroProvedor(503, "O Google recusou a chave do Gemini: confira a chave em Configurações › Integrações › Gemini.")
    if 400 <= code < 500:
        return ErroProvedor(502, "O Google não aceitou o pedido.", tecnico=f"O Google recusou o pedido ({code}): {msg}".rstrip(": "))
    return ErroProvedor(503, "O Google não respondeu agora.", tecnico=f"O Google não respondeu direito ({code}): {msg}".rstrip(": "))


# ---------------------------------------------------------------- o Gemini
def gemini_post(chave, caminho, corpo, timeout=60):
    if not chave:
        raise ErroProvedor(503, "Falta a chave do Gemini em Configurações › Integrações › Gemini.")
    req = urllib.request.Request(f"{GEMINI_API}/{caminho}", data=json.dumps(corpo, ensure_ascii=False).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": chave})  # a chave nunca no endereço
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            v = json.loads(r.read() or b"{}")
            return v if isinstance(v, dict) else {}
    except urllib.error.HTTPError as e:
        try:
            bruto = e.read()
        finally:
            e.close()
        raise erro_google(e.code, bruto) from None
    except (urllib.error.URLError, OSError, ValueError):
        raise ErroProvedor(503, "O Google não respondeu agora.") from None


def normalizar(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [round(x / n, 6) for x in v]


def vetores(chave, textos, tipo="SEMANTIC_SIMILARITY", timeout=20):
    """Os vetores de sentido (768, normalizados), na ordem dos textos (já conferidos e limpos por quem chama)."""
    modelo = f"models/{VETOR_MODELO}"
    r = gemini_post(chave, f"{modelo}:batchEmbedContents",
                    {"requests": [{"model": modelo, "content": {"parts": [{"text": t}]}, "taskType": tipo, "outputDimensionality": DIM}
                                  for t in textos]}, timeout)
    vs = [(e or {}).get("values") if isinstance(e, dict) else None for e in r.get("embeddings") or []]
    if len(vs) != len(textos) or any(not isinstance(v, list) or len(v) != DIM for v in vs):
        raise ErroProvedor(502, "O Google devolveu os vetores fora do formato.")
    return [normalizar(v) for v in vs]


def testar_gemini(chave):
    """O Salvar e testar: um vetor só."""
    vetores(chave, ["teste da chave"])


def _uso_gemini(r):
    u = r.get("usageMetadata") if isinstance(r.get("usageMetadata"), dict) else {}
    return {"entrada": int(u.get("promptTokenCount") or 0), "saida": int(u.get("candidatesTokenCount") or 0) + int(u.get("thoughtsTokenCount") or 0)}


def _candidato(r):
    cand = next((c for c in r.get("candidates") or [] if isinstance(c, dict)), {})
    partes = (cand.get("content") or {}).get("parts") if isinstance(cand.get("content"), dict) else None
    texto = "".join(str(p.get("text") or "") for p in partes or [] if isinstance(p, dict) and not p.get("thought")).strip()
    return cand, texto


def json_do_texto(texto):
    """O primeiro objeto JSON do texto (com ou sem a cerca de código em volta); None se não há."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(texto or "").strip())
    try:
        v = json.loads(t)
        return v if isinstance(v, (dict, list)) else None
    except ValueError:
        pass
    m = re.search(r"\{.*\}", t, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def buscar(chave, modelo, pergunta, instrucoes="", formato="texto", timeout=90):
    """A pergunta com a Busca do Google: {texto, fontes: [{titulo, url}], modelo, dados?, uso}."""
    if formato == "json":
        instrucoes = (instrucoes + "\n" if instrucoes else "") + "Responda só com um objeto JSON válido, sem texto em volta."
    corpo = {"contents": [{"role": "user", "parts": [{"text": pergunta}]}], "tools": [{"google_search": {}}]}
    if instrucoes:
        corpo["systemInstruction"] = {"parts": [{"text": instrucoes}]}
    r = gemini_post(chave, f"models/{modelo}:generateContent", corpo, timeout)
    cand, texto = _candidato(r)
    if not texto:
        raise ErroProvedor(502, "O Gemini não devolveu resposta.")
    meta = cand.get("groundingMetadata") if isinstance(cand.get("groundingMetadata"), dict) else {}
    fontes, vistas = [], set()
    for ch in meta.get("groundingChunks") or []:
        web = ch.get("web") if isinstance(ch, dict) and isinstance(ch.get("web"), dict) else {}
        url = str(web.get("uri") or "")
        if url.startswith(("https://", "http://")) and url not in vistas:
            vistas.add(url)
            fontes.append({"titulo": str(web.get("title") or "")[:200], "url": url[:2000]})
    uso = dict(_uso_gemini(r), buscas=len(meta.get("webSearchQueries") or []) or (1 if fontes else 0))
    out = {"texto": texto, "fontes": fontes[:20], "modelo": modelo, "uso": uso}
    if formato == "json":
        dados = json_do_texto(texto)
        if isinstance(dados, dict):
            out["dados"] = dados
    return out


# ---------------------------------------------------------------- a estrutura do ai_task em JSON Schema
LIVRE = "Um objeto JSON escrito como texto."


def esquema(estrutura):
    """O structure do ai_task.generate_data (os seletores do Home Assistant: text, number, boolean, select e object com
    fields ou multiple) em JSON Schema, e os caminhos dos objetos livres (o object sem fields), que vão como texto JSON
    (a saída estruturada exige additionalProperties false) e voltam a ser objeto no restaurar(). ValueError: estranha."""
    if not isinstance(estrutura, dict) or not estrutura or len(estrutura) > 60:
        raise ValueError("structure: um objeto com os campos (como o do ai_task.generate_data).")
    livres = []
    return _objeto(estrutura, [], livres, 0), livres


def _objeto(campos, caminho, livres, fundo):
    props, req = {}, []
    for nome, campo in campos.items():
        if not isinstance(nome, str) or not re.fullmatch(r"[A-Za-z0-9_]{1,64}", nome) or not isinstance(campo, dict):
            raise ValueError(f"structure: o campo «{str(nome)[:40]}» não serve.")
        props[nome] = _campo(campo, caminho + [nome], livres, fundo)
        if campo.get("required") is True:
            req.append(nome)
    return {"type": "object", "properties": props, "required": req, "additionalProperties": False}


def _campo(campo, caminho, livres, fundo):
    if fundo > 5:
        raise ValueError("structure: fundo demais.")
    sel = campo.get("selector") if isinstance(campo.get("selector"), dict) else {}
    tipo, cfg = next(iter(sel.items()), ("text", {}))
    cfg = cfg if isinstance(cfg, dict) else {}
    multiplo = cfg.get("multiple") is True
    if tipo == "number":
        s = {"type": "number"}
    elif tipo == "boolean":
        s = {"type": "boolean"}
    elif tipo == "select":
        ops = [str(o.get("value") if isinstance(o, dict) else o) for o in cfg.get("options") or []]
        if not ops:
            raise ValueError("structure: um select sem options.")
        s = {"type": "string", "enum": ops}
    elif tipo == "object" and isinstance(cfg.get("fields"), dict) and cfg["fields"]:
        s = _objeto(cfg["fields"], caminho + (["[]"] if multiplo else []), livres, fundo + 1)
    elif tipo == "object":
        s = {"type": "string", "description": LIVRE}
        livres.append(caminho + (["[]"] if multiplo else []))
    else:  # text e o resto (o texto é o que sempre serve)
        s = {"type": "string"}
    if multiplo and tipo in ("select", "object", "text"):
        s = {"type": "array", "items": s}
    d = str(campo.get("description") or campo.get("label") or "")[:500]
    if d and "description" not in s:
        s["description"] = d
    elif d:
        s["description"] = d + " " + s["description"]
    return s


def restaurar(dados, livres):
    """Os objetos livres, que vieram como texto JSON, voltam a ser objeto (o que não abre vira {})."""
    def objeto(x):
        if isinstance(x, str):
            try:
                x = json.loads(x) if x.strip() else {}
            except ValueError:
                x = {}
        return x if isinstance(x, dict) else {}

    def ir(v, caminho):
        if not caminho:
            return objeto(v)
        k, resto = caminho[0], caminho[1:]
        if k == "[]":
            return [ir(x, resto) for x in v] if isinstance(v, list) else v
        if isinstance(v, dict) and k in v:
            v[k] = ir(v[k], resto)
        return v
    for c in livres:
        dados = ir(dados, c)
    return dados


def para_gemini(s):
    """O JSON Schema no formato do responseSchema do Gemini (o Schema da OpenAPI: os tipos em maiúsculas, sem o
    additionalProperties)."""
    out = {}
    for k, v in s.items():
        if k == "type":
            out[k] = str(v).upper()
        elif k == "properties":
            out[k] = {n: para_gemini(x) for n, x in v.items()}
            out["propertyOrdering"] = list(v)
        elif k == "items":
            out[k] = para_gemini(v)
        elif k in ("required", "enum", "description"):
            out[k] = v
    return out


# ---------------------------------------------------------------- os anexos (fotos e PDFs)
TIPOS_ANEXO = ("image/jpeg", "image/png", "image/webp", "image/gif", "application/pdf")
MAX_ANEXOS = 5
MAX_ANEXOS_BYTES = 20 * 1024 * 1024


def conferir_anexos(anexos):
    """[{nome, tipo, base64}] → [{nome, tipo, base64}] conferidos (até 5, 20 MB ao todo, os tipos que as duas IAs leem)."""
    if anexos in (None, []):
        return []
    if not isinstance(anexos, list) or len(anexos) > MAX_ANEXOS:
        raise ValueError(f"anexos: uma lista de até {MAX_ANEXOS} arquivos.")
    out, total = [], 0
    for a in anexos:
        if not isinstance(a, dict) or a.get("tipo") not in TIPOS_ANEXO:
            raise ValueError("anexos: cada arquivo com tipo " + ", ".join(TIPOS_ANEXO) + ".")
        b64 = str(a.get("base64") or "").split(",")[-1].strip()
        try:
            n = len(base64.b64decode(b64, validate=True))
        except (binascii.Error, ValueError):
            raise ValueError("anexos: o base64 de um arquivo não abre.") from None
        total += n
        if not n or total > MAX_ANEXOS_BYTES:
            raise ValueError("anexos: até 20 MB ao todo, e nenhum vazio.")
        out.append({"nome": str(a.get("nome") or "arquivo")[:120], "tipo": a["tipo"], "base64": b64})
    return out


def gerar_gemini(chave, modelo, instrucoes, estrutura=None, anexos=(), timeout=150):
    """O generate_data pelo Gemini: (data: texto, ou o objeto quando há estrutura; uso)."""
    partes = [{"inline_data": {"mime_type": a["tipo"], "data": a["base64"]}} for a in anexos or []] + [{"text": instrucoes}]
    corpo = {"contents": [{"role": "user", "parts": partes}]}
    livres = []
    if estrutura:
        s, livres = esquema(estrutura)
        corpo["generationConfig"] = {"responseMimeType": "application/json", "responseSchema": para_gemini(s)}
    r = gemini_post(chave, f"models/{modelo}:generateContent", corpo, timeout)
    cand, texto = _candidato(r)
    if not texto:
        motivo = str(cand.get("finishReason") or (r.get("promptFeedback") or {}).get("blockReason") or "")
        raise ErroProvedor(502, "O Gemini não devolveu resposta" + (f" ({motivo})." if motivo else "."))
    if not estrutura:
        return texto, _uso_gemini(r)
    dados = json_do_texto(texto)
    if not isinstance(dados, dict):
        raise ErroProvedor(502, "O Gemini respondeu fora do formato pedido.")
    return restaurar(dados, livres), _uso_gemini(r)


# ---------------------------------------------------------------- o Claude
def claude_pedir(chave, metodo, caminho, corpo=None, beta=None, timeout=120, tentativas=3):
    """Um pedido à API do Claude; o 429, o 529 e os 5xx tentam de novo até 3 vezes (com o retry-after, até 30 s)."""
    if not chave:
        raise ErroProvedor(503, "Falta a chave do Claude em Configurações › Integrações › Claude.")
    cab = {"x-api-key": chave, "anthropic-version": CLAUDE_VERSAO, "content-type": "application/json"}
    if beta:
        cab["anthropic-beta"] = beta
    dados = json.dumps(corpo, ensure_ascii=False).encode() if corpo is not None else None
    for vez in range(tentativas + 1):
        req = urllib.request.Request(CLAUDE_API + caminho, data=dados, method=metodo, headers=cab)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                v = json.loads(r.read() or b"{}")
                return v if isinstance(v, dict) else {}
        except urllib.error.HTTPError as e:
            try:
                bruto, depois = e.read(), e.headers.get("retry-after") if e.headers else None
            finally:
                e.close()
            err = _ler_erro(bruto)
            try:
                espera = max(1, min(30, math.ceil(float(depois)))) if depois else 2 ** vez
            except ValueError:
                espera = 2 ** vez
            if (e.code in (429, 529) or e.code >= 500) and vez < tentativas:
                dormir(espera)
                continue
            msg = str(err.get("message") or "")[:200]
            if e.code == 429:
                raise ErroProvedor(429, "A Anthropic pediu para esperar (o limite da chave do Claude).", espera) from None
            if e.code in (401, 403):
                raise ErroProvedor(503, "A Anthropic recusou a chave do Claude: confira em Configurações › Integrações › Claude.") from None
            if 400 <= e.code < 500:
                raise ErroProvedor(502, "A Anthropic não aceitou o pedido.", tecnico=f"A Anthropic recusou o pedido ({e.code}): {msg}".rstrip(": ")) from None
            raise ErroProvedor(503, "O Claude está fora do ar ou sobrecarregado agora.", tecnico=f"O Claude não respondeu direito ({e.code}): {msg}".rstrip(": ")) from None
        except (urllib.error.URLError, OSError, ValueError):
            raise ErroProvedor(503, "A Anthropic não respondeu agora.") from None
    raise ErroProvedor(503, "O Claude está fora do ar agora.")  # pragma: no cover (o laço sempre devolve ou levanta)


def testar_claude(chave):
    """O Salvar e testar: GET /v1/models (não gasta tokens)."""
    claude_pedir(chave, "GET", "/v1/models?limit=1", tentativas=1, timeout=20)


def uso_claude(r):
    u = r.get("usage") if isinstance(r.get("usage"), dict) else {}
    st = u.get("server_tool_use") if isinstance(u.get("server_tool_use"), dict) else {}
    return {"entrada": int(u.get("input_tokens") or 0), "saida": int(u.get("output_tokens") or 0),
            "cache_lida": int(u.get("cache_read_input_tokens") or 0), "cache_gravada": int(u.get("cache_creation_input_tokens") or 0),
            "buscas": int(st.get("web_search_requests") or 0)}


def claude_corpo(modelo, mensagens, **extra):
    """O corpo do /v1/messages, sem temperatura nem thinking, com o effort escrito e o fallback no Opus e no Sonnet; e o beta."""
    corpo = {"model": modelo, "max_tokens": MAX_TOKENS, "messages": mensagens, "output_config": {"effort": ESFORCO}}
    for k, v in extra.items():
        if k == "formato" and v:
            corpo["output_config"]["format"] = v
        elif v is not None and k != "formato":
            corpo[k] = v
    beta = None
    if modelo not in SEM_FALLBACK:
        corpo["fallbacks"] = "default"
        beta = FALLBACK_BETA
    return corpo, beta


def recusa(r):
    """O motivo da recusa do Claude (stop_reason refusal), com a categoria do stop_details; "" quando não recusou."""
    if r.get("stop_reason") != "refusal":
        return ""
    det = r.get("stop_details") if isinstance(r.get("stop_details"), dict) else {}
    cat = str(det.get("category") or "")
    return "O Claude não quis responder a este pedido" + (f" ({cat})." if cat else ".")


# 1.138.0: a busca na web do Claude (a Conversa do CorrerIA e a IA de pesquisar dos apps pela central)
BUSCA_WEB = {"type": "web_search_20260318", "name": "web_search", "max_uses": 3, "user_location": {"type": "approximate", "country": "BR"}}
SO_JSON = "Responda só com um objeto JSON válido, sem texto em volta."
PAUSAS = 3  # o pause_turn do servidor (uma busca longa): até 3 voltas


def _no_texto(instrucoes, s):
    """O formato escrito no pedido (com a busca na web, o Claude e o Gemini não aceitam o formato à parte)."""
    return f"{instrucoes}\n\n{SO_JSON} Siga este JSON Schema: {json.dumps(s, ensure_ascii=False)}"


def _texto_final(conteudo):
    """O texto depois da última busca (o «vou pesquisar…» de antes fica de fora)."""
    i = max((k for k, b in enumerate(conteudo) if b.get("type") == "web_search_tool_result"), default=-1)
    return "".join(str(b.get("text") or "") for b in conteudo[i + 1:] if b.get("type") == "text").strip()


def _claude_pausas(chave, corpo, msgs, beta, timeout):
    """O pedido ao Claude com as voltas do pause_turn (uma busca longa): (o conteúdo de todas as voltas, o uso somado, a
    última resposta). A recusa e a resposta cortada viram ErroProvedor 502."""
    conteudo, uso = [], {}
    for _ in range(PAUSAS + 1):
        r = claude_pedir(chave, "POST", "/v1/messages", corpo, beta=beta, timeout=timeout)
        blocos = [b for b in r.get("content") or [] if isinstance(b, dict)]
        conteudo += blocos
        uso = {k: uso.get(k, 0) + v for k, v in uso_claude(r).items()}
        if r.get("stop_reason") != "pause_turn":
            break
        msgs.append({"role": "assistant", "content": blocos})  # o servidor parou no meio da busca: volta igual
    if recusa(r):
        raise ErroProvedor(502, recusa(r))
    if r.get("stop_reason") == "max_tokens":
        raise ErroProvedor(502, "A resposta do Claude ficou grande demais e foi cortada.")
    return conteudo, uso, r


def _fontes_claude(conteudo):
    """As páginas da resposta: as citadas no texto ou, sem nenhuma citada (a resposta em JSON), as 8 primeiras que a busca
    achou; sem repetir, só http e https, até 20."""
    citadas, achadas = [], []
    for b in conteudo:
        if b.get("type") == "text":
            citadas += [c for c in b.get("citations") or [] if isinstance(c, dict) and c.get("type") == "web_search_result_location"]
        elif b.get("type") == "web_search_tool_result" and isinstance(b.get("content"), list):
            achadas += [x for x in b["content"] if isinstance(x, dict) and x.get("type") == "web_search_result"]
    fontes, vistas = [], set()
    for f in citadas or achadas[:8]:
        url = str(f.get("url") or "")
        if url.startswith(("https://", "http://")) and url not in vistas:
            vistas.add(url)
            fontes.append({"titulo": str(f.get("title") or "")[:200], "url": url[:2000]})
    return fontes[:20]


def buscar_claude(chave, modelo, pergunta, instrucoes="", formato="texto", timeout=120):
    """1.138.0 (o dono, à busca com fonte: "Claude ou Gemini"): a pergunta com a busca na web do Claude, no formato do
    buscar do Gemini: {texto, fontes: [{titulo, url}], modelo, dados?, uso}."""
    if formato == "json":
        instrucoes = (instrucoes + "\n" if instrucoes else "") + SO_JSON
    msgs = [{"role": "user", "content": [{"type": "text", "text": pergunta}]}]
    corpo, beta = claude_corpo(modelo, msgs, tools=[dict(BUSCA_WEB)], system=instrucoes or None)
    conteudo, uso, r = _claude_pausas(chave, corpo, msgs, beta, timeout)
    texto = _texto_final(conteudo)
    if not texto:
        raise ErroProvedor(502, "O Claude não devolveu resposta.")
    out = {"texto": texto, "fontes": _fontes_claude(conteudo), "modelo": str(r.get("model") or modelo), "uso": uso}
    if formato == "json":
        dados = json_do_texto(texto)
        if isinstance(dados, dict):
            out["dados"] = dados
    return out


def gerar_claude(chave, modelo, instrucoes, estrutura=None, anexos=(), timeout=150, pesquisar=False):
    """O generate_data pelo Claude: (data: texto, ou o objeto quando há estrutura; uso; o modelo que respondeu). 1.138.0:
    pesquisar liga a busca na web; o formato vai escrito no pedido (as citações da busca não andam com o
    output_config.format)."""
    blocos = [{"type": "document" if a["tipo"] == "application/pdf" else "image",
               "source": {"type": "base64", "media_type": a["tipo"], "data": a["base64"]}} for a in anexos or []]
    livres, formato = [], None
    if estrutura:
        s, livres = esquema(estrutura)
        if pesquisar:
            instrucoes = _no_texto(instrucoes, s)
        else:
            formato = {"type": "json_schema", "schema": s}
    msgs = [{"role": "user", "content": blocos + [{"type": "text", "text": instrucoes}]}]
    corpo, beta = claude_corpo(modelo, msgs, formato=formato, tools=[dict(BUSCA_WEB)] if pesquisar else None)
    conteudo, uso, r = _claude_pausas(chave, corpo, msgs, beta, timeout)
    texto = _texto_final(conteudo)
    if not texto:
        raise ErroProvedor(502, "O Claude não devolveu resposta.")
    usado = str(r.get("model") or modelo)
    if not estrutura:
        return texto, uso, usado
    dados = json_do_texto(texto)
    if not isinstance(dados, dict):
        raise ErroProvedor(502, "O Claude respondeu fora do formato pedido.")
    return restaurar(dados, livres), uso, usado


def pesquisar_gemini(chave, modelo, instrucoes, estrutura=None, timeout=90):
    """1.138.0: o generate_data com a Busca do Google (a IA de pesquisar dos apps pelo CorrerIA): (data, uso). A Busca e o
    responseSchema juntos não estão no generateContent: o formato vai escrito no pedido."""
    livres, extra = [], ""
    if estrutura:
        s, livres = esquema(estrutura)
        extra = f"Siga este JSON Schema: {json.dumps(s, ensure_ascii=False)}"
    r = buscar(chave, modelo, instrucoes, extra, "json" if estrutura else "texto", timeout)
    if not estrutura:
        return r["texto"], r["uso"]
    if not isinstance(r.get("dados"), dict):
        raise ErroProvedor(502, "O Gemini respondeu fora do formato pedido.")
    return restaurar(r["dados"], livres), r["uso"]
