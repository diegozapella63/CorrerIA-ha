"""1.120.0: o YouTube da Tela cheia (o dono: "Deixa as duas opções funcionais, o embutido e com o Chrome virtual").

O link colado (watch, youtu.be, shorts, embed, live, playlist) vira o vídeo (ler_link); os Recentes (os últimos vídeos
abertos aqui) ficam em /data/youtube.json; o título vem do oEmbed do YouTube, sem chave. A busca pelo nome usa a YouTube
Data API v3 (search.list) com a chave grátis da pessoa (Configurações › Integrações › YouTube), que fica só no config.json
(600) e nunca volta para a tela. O youtube_tocar (a IA, pela voz ou pelo Pedir algo) deixa o vídeo no `pedido`, que a
Tela cheia lê e abre. Só biblioteca padrão."""
import html
import http.client
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("CORRERIA_YOUTUBE_API", "https://www.googleapis.com/youtube/v3")
OEMBED = os.environ.get("CORRERIA_YOUTUBE_OEMBED", "https://www.youtube.com/oembed")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
LISTA_RE = re.compile(r"^[A-Za-z0-9_-]{10,64}$")
CHAVE_RE = re.compile(r"^[A-Za-z0-9_-]{20,80}$")
HOSTS = ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com")
MAX_RECENTES = 20
MAX_RESULTADOS = 12
LIMITE_BUSCAS_DIA = 100
PEDIDO_VALE = 120  # o pedido da IA espera a Tela cheia abrir por até 2 minutos
TESTE_ID = "M7lc1UVf-VE"  # o vídeo de exemplo da própria API do YouTube (videos.list custa 1 da cota; a busca, 100)

APP = {"app": "youtube", "nome": "YouTube", "assunto": "vídeos do YouTube na Tela cheia", "ferramentas": "/interno", "rota": None,
       "anexos": [], "versao": ""}
INSTRUCOES = ("para pôr um vídeo para tocar na Tela cheia, youtube_tocar com o que a pessoa quer ver (busca, como ela falou: "
              "\"receita de pão\") ou com o link que ela mandou. Diga o título do vídeo que abriu.")
FERRAMENTAS = [
    {"nome": "tocar", "titulo": "Tocar no YouTube",
     "descricao": "Abre um vídeo do YouTube na Tela cheia do CorrerIA (o painel da TV): procura pelo nome (busca) e abre o primeiro "
                  "resultado, ou abre o link (link: watch, youtu.be, shorts ou playlist). Sem a chave do YouTube, só pelo link. Sem "
                  "busca nem link, só abre o YouTube na Tela cheia (para a pessoa escolher).",
     "entrada": {"type": "object", "properties": {
         "busca": {"type": "string", "maxLength": 200, "description": "O que procurar no YouTube, como a pessoa falou."},
         "link": {"type": "string", "maxLength": 500, "description": "O endereço do vídeo ou da playlist."}},
         "additionalProperties": False},
     "grava": False, "apaga": False, "age": True},  # age: não grava, mas abre um vídeo na TV (mcp.muda)
]


class ErroYouTube(Exception):
    pass


def _segundos(t):
    """O t= do link (90, 90s, 1m30s, 1h2m3s) em segundos; o que não é tempo, 0."""
    t = str(t or "").strip().lower()
    if t.isdigit():
        return int(t)
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", t)
    if not m or not any(m.groups()):
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def ler_link(texto):
    """O vídeo de um link do YouTube (ou do id sozinho): {"id", "lista", "inicio"}; None se não é do YouTube."""
    t = str(texto or "").strip()
    if ID_RE.match(t):
        return {"id": t, "lista": "", "inicio": 0}
    if not re.match(r"^[a-z]+://", t, re.I):
        t = "https://" + t
    try:
        u = urllib.parse.urlsplit(t)
    except ValueError:
        return None
    host, q = (u.hostname or "").lower(), urllib.parse.parse_qs(u.query)
    partes = [p for p in u.path.split("/") if p]
    vid = ""
    if host in ("youtu.be", "www.youtu.be"):
        vid = partes[0] if partes else ""
    elif host in HOSTS:
        if partes[:1] == ["watch"]:
            vid = (q.get("v") or [""])[0]
        elif len(partes) >= 2 and partes[0] in ("shorts", "embed", "live", "v", "e"):
            vid = partes[1]
        elif partes[:1] != ["playlist"]:
            return None
    else:
        return None
    lista = (q.get("list") or [""])[0]
    lista = lista if LISTA_RE.match(lista) else ""
    if vid == "videoseries":
        vid = ""
    if vid and not ID_RE.match(vid):
        return None
    if not vid and not lista:
        return None
    return {"id": vid, "lista": lista, "inicio": _segundos((q.get("t") or q.get("start") or [""])[0])}


def endereco(v):
    """O endereço de assistir no próprio YouTube (o Assistir no YouTube)."""
    if v.get("id"):
        return "https://www.youtube.com/watch?v=" + v["id"] + (("&list=" + v["lista"]) if v.get("lista") else "")
    return "https://www.youtube.com/playlist?list=" + v.get("lista", "")


def _pegar(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "CorrerIA", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read(512 * 1024))


def _motivo(e):
    """O erro da API do YouTube em palavras de gente."""
    corpo = {}
    try:
        corpo = json.loads(e.read(64 * 1024) or b"{}")
    except (ValueError, http.client.HTTPException, OSError):
        pass
    erros = ((corpo.get("error") or {}).get("errors") or [{}]) if isinstance(corpo, dict) else [{}]
    razao = str((erros[0] or {}).get("reason") or "")
    if razao in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"):
        return "A cota do dia da chave do YouTube acabou (umas 100 buscas por dia). Amanhã volta; colar o link funciona sempre."
    if razao in ("accessNotConfigured", "SERVICE_DISABLED") or "has not been used" in json.dumps(corpo):
        return "A YouTube Data API v3 não está ativada no projeto da chave. Ative no Google Cloud e tente de novo."
    if e.code in (400, 401, 403):
        return "A chave do YouTube não vale. Confira em Configurações › Integrações › YouTube."
    return f"O YouTube não respondeu (erro {e.code})."


def buscar(chave, q, limite=MAX_RESULTADOS):
    """search.list: [{"id", "titulo", "canal", "imagem"}]. ErroYouTube com o motivo."""
    q = " ".join(str(q or "").split())[:200]
    if not q:
        return []
    if not chave:
        raise ErroYouTube("Para procurar pelo nome, ponha a chave do YouTube em Configurações › Integrações › YouTube. Colar o link funciona sem ela.")
    url = API + "/search?" + urllib.parse.urlencode({"part": "snippet", "type": "video", "maxResults": limite, "q": q,
                                                     "regionCode": "BR", "relevanceLanguage": "pt", "key": chave})
    try:
        d = _pegar(url)
    except urllib.error.HTTPError as e:
        raise ErroYouTube(_motivo(e)) from None
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
        raise ErroYouTube("O YouTube não respondeu. Tente de novo.") from None
    out = []
    for it in d.get("items") or []:
        vid = str(((it.get("id") or {}).get("videoId")) or "")
        sn = it.get("snippet") or {}
        if not ID_RE.match(vid):
            continue
        img = ((sn.get("thumbnails") or {}).get("medium") or {}).get("url") or f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
        out.append({"id": vid, "titulo": _texto(sn.get("title")), "canal": _texto(sn.get("channelTitle")),
                    "imagem": img if str(img).startswith("https://i.ytimg.com/") else f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"})
    return out


def _texto(t, n=160):
    return " ".join(html.unescape(str(t or "")).split())[:n]


def testar_chave(chave):
    """Confere a chave com o videos.list (1 da cota). ValueError com o motivo."""
    chave = str(chave or "").strip()
    if not CHAVE_RE.match(chave):
        raise ValueError("Essa chave parece incompleta. Ela começa com AIza e tem 39 letras.")
    url = API + "/videos?" + urllib.parse.urlencode({"part": "id", "id": TESTE_ID, "key": chave})
    try:
        _pegar(url)
    except urllib.error.HTTPError as e:
        raise ValueError(_motivo(e)) from None
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
        raise ValueError("O YouTube não respondeu. Tente de novo.") from None
    return chave


def titulo(v):
    """O título e o canal pelo oEmbed (sem chave); o vídeo que não deixa tocar fora do YouTube volta com embutivel False."""
    url = OEMBED + "?" + urllib.parse.urlencode({"url": endereco(v), "format": "json"})
    try:
        d = _pegar(url, timeout=5)
        return {"titulo": _texto(d.get("title")), "canal": _texto(d.get("author_name")), "embutivel": True}
    except urllib.error.HTTPError as e:
        return {"titulo": "", "canal": "", "embutivel": e.code != 401}
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
        return {"titulo": "", "canal": "", "embutivel": True}


class YouTube:
    """Os Recentes (/data/youtube.json), a chave (no config.json, pelo server.py) e o pedido da IA para a Tela cheia."""

    def __init__(self, arquivo, gravar, log):
        self.arquivo, self._gravar, self.log = arquivo, gravar, log
        self.trava = threading.Lock()
        self.pedido = {"n": 0, "video": None, "em": 0.0}  # n: 0 até a IA pedir a primeira vez
        self.tela_em = 0.0  # a última vez que uma Tela cheia perguntou pelo pedido

    def _ler(self):
        try:
            with open(self.arquivo, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def recentes(self):
        out = []
        for x in self._ler().get("recentes") or []:
            if isinstance(x, dict) and (ID_RE.match(str(x.get("id") or "")) or LISTA_RE.match(str(x.get("lista") or ""))):
                out.append({"id": str(x.get("id") or ""), "lista": str(x.get("lista") or ""), "titulo": _texto(x.get("titulo")),
                            "canal": _texto(x.get("canal")), "em": str(x.get("em") or "")[:19]})
        return out[:MAX_RECENTES]

    def _gravar_dados(self, d):
        self._gravar(self.arquivo, json.dumps(d, ensure_ascii=False, indent=1))

    def cota_hoje(self, dia):
        c = (self._ler().get("cota") or {})
        usadas = int(c.get("usadas") or 0) if isinstance(c, dict) and c.get("dia") == dia else 0
        return {"usadas": usadas, "limite": LIMITE_BUSCAS_DIA, "restam": max(0, LIMITE_BUSCAS_DIA - usadas)}

    def contar_busca(self, dia):
        with self.trava:
            d = self._ler()
            c = d.get("cota") if isinstance(d.get("cota"), dict) and d["cota"].get("dia") == dia else {"dia": dia, "usadas": 0}
            c["usadas"] = int(c.get("usadas") or 0) + 1
            d["cota"] = c
            self._gravar_dados(d)
            return {"usadas": c["usadas"], "limite": LIMITE_BUSCAS_DIA, "restam": max(0, LIMITE_BUSCAS_DIA - c["usadas"])}

    def lembrar(self, v, agora_iso):
        """Põe o vídeo no alto dos Recentes (sem repetir)."""
        with self.trava:
            d = self._ler()
            lista = [x for x in self.recentes() if (x["id"], x["lista"]) != (v["id"], v.get("lista", ""))]
            lista.insert(0, {"id": v["id"], "lista": v.get("lista", ""), "titulo": v.get("titulo") or "", "canal": v.get("canal") or "", "em": agora_iso})
            d["recentes"] = lista[:MAX_RECENTES]
            self._gravar_dados(d)
        return lista[:MAX_RECENTES]

    def esquecer(self, vid, lista=""):
        with self.trava:
            d = self._ler()
            ficam = [x for x in self.recentes() if (x["id"], x["lista"]) != (str(vid or ""), str(lista or ""))]
            d["recentes"] = ficam
            self._gravar_dados(d)
        return ficam

    def abrir(self, corpo, agora_iso):
        """O que a tela abre (o link colado, um da busca ou dos Recentes): o vídeo com o título, já nos Recentes."""
        v = ler_link(corpo.get("link") or corpo.get("id") or "")
        if not v:
            raise ValueError("Esse link não é de um vídeo do YouTube.")
        if corpo.get("lista") and LISTA_RE.match(str(corpo["lista"])) and not v["lista"]:
            v["lista"] = str(corpo["lista"])
        t = {"titulo": _texto(corpo.get("titulo")), "canal": _texto(corpo.get("canal")), "embutivel": True}
        if not t["titulo"]:
            t = titulo(v)
        v.update(titulo=t["titulo"] or ("Lista de vídeos" if not v["id"] else "Vídeo do YouTube"), canal=t["canal"],
                 embutivel=t["embutivel"], link=endereco(v))
        self.lembrar(v, agora_iso)
        return v

    def tocar(self, v):
        """O pedido da IA: a Tela cheia aberta lê (pedido_de) e abre o YouTube (com o vídeo v, ou só a escolha com None)."""
        with self.trava:
            self.pedido = {"n": self.pedido["n"] + 1, "video": v, "em": time.time()}
        return self.pedido["n"]

    def pedido_de(self, agora=None):
        agora = time.time() if agora is None else agora
        self.tela_em = agora
        p = self.pedido
        vale = p["n"] > 0 and agora - p["em"] <= PEDIDO_VALE
        return {"n": p["n"], "abrir": vale, "video": p["video"] if vale else None}

    def tela_aberta(self, agora=None):
        """Uma Tela cheia perguntou há pouco (ela pergunta a cada 3 segundos)."""
        return ((time.time() if agora is None else agora) - self.tela_em) < 15

    def usar(self, args, chave, agora_iso):
        """O youtube_tocar: o link ou a busca (o primeiro resultado). ErroYouTube com o que dizer."""
        args = args if isinstance(args, dict) else {}
        link, busca = str(args.get("link") or "").strip(), str(args.get("busca") or "").strip()
        if link:
            try:
                v = self.abrir({"link": link}, agora_iso)
            except ValueError as e:
                raise ErroYouTube(str(e)) from None
        elif busca:
            achados = buscar(chave, busca, limite=3)
            self.contar_busca(str(agora_iso or "")[:10])
            if not achados:
                raise ErroYouTube(f"Não achei nada no YouTube com «{busca[:80]}».")
            a = achados[0]
            v = self.abrir({"id": a["id"], "titulo": a["titulo"], "canal": a["canal"]}, agora_iso)
        else:  # sem busca nem link: só abre o YouTube na Tela cheia («abre o YouTube»)
            self.tocar(None)
            return "Abri o YouTube na Tela cheia." if self.tela_aberta() else "A Tela cheia não está aberta agora: o YouTube abre se ela abrir nos próximos 2 minutos."
        self.tocar(v)
        nome = f"«{v['titulo']}»" + (f", de {v['canal']}" if v.get("canal") else "")
        if not self.tela_aberta():
            return f"Pus {nome} para tocar no YouTube da Tela cheia. A Tela cheia não está aberta agora: o vídeo abre se ela abrir nos próximos 2 minutos."
        return f"Abri {nome} no YouTube da Tela cheia."
