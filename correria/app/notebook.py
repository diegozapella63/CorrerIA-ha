"""1.123.0 (o dono: "Faz a integração Gemini notebook no CorrerIA, sei que ele ainda não lê as coisas de lá, mas uma hora
vai"): o Gemini Notebook do Google (notebook.google.com), pela API dele (Public Preview, de graça), só para mandar.

A API só cria: cada envio é uma fonte nova no notebook escolhido; nada se troca nem se apaga por ela, e ela ainda não lê
nem pergunta ao notebook (o `notebook_perguntar` entra aqui quando o Google liberar; a conferência de todo dia, `descobrir`,
avisa no cartão). O login é OAuth 2.0 com o cliente «App para computador» do projeto do próprio dono no Google Cloud: o
CorrerIA monta o endereço do consentimento (endereço de retorno no próprio aparelho, que não abre, e tudo bem), o dono cola
de volta o endereço final, e o CorrerIA troca o código pelo refresh token. O id e o segredo do cliente e os tokens ficam só
no /data (600), e da tela só volta o fim (••••1234).

O que vai: o Resumo do mês (dia 1, às 6 h), o `notebook_guardar` da Conversa e os arquivos que os apps deixam na pasta de
entrada deles (`share/<app>/notebook/entrada/<slug>.md|.pdf|.jpg|.png`, com o `<slug>.json` opcional {titulo, app,
pedido_em}); o estado vai para `share/correria/notebook/estado.json` (o contrato no CONTRATO.md). O mesmo conteúdo com o
mesmo título nunca vai duas vezes (sha256), as criações respeitam 20 por minuto e o 429, e quem diz que o notebook está
cheio é o Google (1.130.0: o cartão guarda com quantas fontes foi, o cheio_em, e o próximo envio que der certo tira). Só
biblioteca padrão."""
import glob
import hashlib
import http.client
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

API = "https://notebook.googleapis.com/v1"
UPLOAD = "https://notebook.googleapis.com/upload/v1"
DESCOBERTA = "https://notebook.googleapis.com/$discovery/rest?version=v1"
AUTORIZAR = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = "https://oauth2.googleapis.com/token"
ESCOPO = "https://www.googleapis.com/auth/notebook"
RETORNO = "http://127.0.0.1:8765"  # o retorno no próprio aparelho (cliente «App para computador»): a página não abre, e tudo bem

# 1.130.0: o cheio, como o Google diz quando recusa uma fonte nova (um 400 de precondição ou de argumento, sobre as fontes e
# o limite delas); o 429 continua sendo o espere e tente de novo. Cheio, a pasta tenta de novo a cada meia hora.
CHEIO_STATUS = ("FAILED_PRECONDITION", "INVALID_ARGUMENT")
CHEIO_RE = re.compile(r"\bsources?\b", re.I)
LIMITE_RE = re.compile(r"\b(limit|maximum|max|too many|exceed\w*|full)\b", re.I)
CHEIO_DE_NOVO = 1800
# os métodos que a API tem hoje; um novo (ler, perguntar, apagar…) aparece no cartão
CONHECIDOS = frozenset({"notebooks.create", "notebooks.get", "notebooks.list", "notebooks.patch",
                        "notebooks.sources.create", "notebooks.sources.get", "notebooks.sources.list", "notebooks.sources.upload"})
TIPOS = {".md": "text/markdown", ".pdf": "application/pdf", ".jpg": "image/jpeg", ".png": "image/png"}
MAX_TEXTO = 1_000_000            # a fonte de texto: até 1 MB
MAX_ARQUIVO = 200 * 1024 * 1024  # o envio de arquivo: até 200 MiB (os apps mandam até 15 MB)
POR_MINUTO = 20                  # CreateSource: 20 por minuto por pessoa
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")
APP_RE = re.compile(r"^[a-z0-9]{1,20}$")
MAX_ULTIMOS = 30
MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
# a regra do InventarIA vale aqui: nunca o IMEI, o número de série nem o telefone
SENSIVEL_RE = re.compile(r"(imei|n[uú]mero de s[eé]rie|\bserial\b|\bs/?n\b|telefone|celular\s*:|whats(app)?\s*:|\+?55\s?\(?\d{2}\)?\s?9?\d{4}-?\d{4}|\(\d{2}\)\s?9?\d{4}-?\d{4})", re.I)
CHEIO = "O notebook está cheio: apague fontes antigas em notebook.google.com ou crie um notebook novo."


class ErroNotebook(ValueError):
    """Uma falha com a frase para a pessoa (um ValueError: o servidor responde 400 com ela, e a ferramenta devolve como erro)."""


class ErroCheio(ErroNotebook):
    """1.130.0: o Google recusou a fonte nova porque o notebook está cheio."""

    def __init__(self):
        super().__init__(CHEIO)


class ErroDeNovo(ErroNotebook):
    """Uma falha de agora (a rede, o 429, o Google fora): o arquivo fica para a próxima vez."""


def fim(s):
    """Só o fim de um segredo: ••••1234."""
    s = str(s or "")
    return f"••••{s[-4:]}" if len(s) >= 8 else ("••••" if s else "")


def conferir_cliente(client_id, client_secret):
    """O ID e a chave secreta do cliente do Google Cloud, sem espaços; ErroNotebook quando não parecem certos."""
    cid, seg = str(client_id or "").strip(), str(client_secret or "").strip()
    if not re.fullmatch(r"[0-9]{6,30}-[a-z0-9]{10,64}\.apps\.googleusercontent\.com", cid):
        raise ErroNotebook("O ID do cliente termina em .apps.googleusercontent.com: copie de novo do Google Cloud.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,80}", seg):
        raise ErroNotebook("A chave secreta do cliente não parece certa: copie de novo do Google Cloud.")
    return cid, seg


def sem_sensivel(texto):
    """Tira as linhas com IMEI, número de série ou telefone (a regra do InventarIA)."""
    return "\n".join(l for l in str(texto or "").split("\n") if not SENSIVEL_RE.search(l))


def agora_iso(t=None):
    """ISO 8601 com o fuso (2026-12-13T21:40:00-03:00)."""
    return datetime.fromtimestamp(t if t is not None else time.time()).astimezone().isoformat(timespec="seconds")


def mes_passado(hoje):
    a, m = (hoje.year, hoje.month - 1) if hoje.month > 1 else (hoje.year - 1, 12)
    return a, m


def titulo_do_mes(a, m):
    return f"Casa — {MESES[m - 1]} de {a}"


def json_para_md(v, nivel=0, limite=400):
    """Um JSON qualquer (o indicadores de um app) em linhas de Markdown, até limite linhas."""
    out = []

    def anda(x, n, nome=""):
        if len(out) >= limite:
            return
        pre = "  " * n + "- "
        if isinstance(x, dict):
            if nome:
                out.append(f"{pre}{nome}:")
                n += 1
            for k, y in x.items():
                anda(y, n, str(k))
        elif isinstance(x, list):
            if nome:
                out.append(f"{pre}{nome}:")
                n += 1
            for y in x[:40]:
                anda(y, n)
        else:
            out.append(f"{pre}{nome + ': ' if nome else ''}{x}")
    anda(v, nivel)
    return "\n".join(out)


def metodos(doc):
    """Os ids dos métodos do documento de descoberta (notebooks.sources.create…)."""
    out = set()

    def anda(r):
        if not isinstance(r, dict):
            return
        for m in (r.get("methods") or {}).values():
            if isinstance(m, dict) and isinstance(m.get("id"), str):
                out.add(m["id"])
        for sub in (r.get("resources") or {}).values():
            anda(sub)
    anda(doc)
    return out


class Notebook:
    def __init__(self, arquivo, share_dir, log=print, abrir=None, agora=time.time, dormir=time.sleep, api=API, upload=UPLOAD,
                 token=TOKEN, descoberta=DESCOBERTA, ligado=None):
        self.arquivo, self.share_dir, self.log = arquivo, share_dir, log
        self.ligado = ligado or (lambda: True)  # a chave do cartão (no servidor, o notebook_on do config)
        self.abrir = abrir or urllib.request.urlopen
        self.agora, self.dormir = agora, dormir
        self.api, self.upload, self.token_url, self.descoberta = api, upload, token, descoberta
        self.trava = threading.RLock()
        self._criados = []  # quando foi cada criação de fonte (os 20 por minuto)

    # ---- o arquivo (só no /data, 600)
    def ler(self):
        try:
            with open(self.arquivo, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def gravar(self, d):
        d.pop("plano", None)  # 1.130.0: o Plano do Google saiu; o de antes some na próxima gravação
        gravar_so_dono(self.arquivo, json.dumps(d, ensure_ascii=False))

    def mudar(self, **k):
        with self.trava:
            d = self.ler()
            d.update(k)
            self.gravar(d)
            return d

    def conectado(self, d=None):
        d = self.ler() if d is None else d
        return bool(d.get("refresh_token") and d.get("client_id") and d.get("client_secret"))

    def pronto(self, d=None):
        """Conectado e com um notebook escolhido: dá para mandar."""
        d = self.ler() if d is None else d
        return self.conectado(d) and bool((d.get("notebook") or {}).get("id"))

    def enviar_on(self, item, d=None):
        """As chaves do cartão: resumo (de início ligado), guardar e pasta (ligados)."""
        d = self.ler() if d is None else d
        return (d.get("enviar") or {}).get(item, True) is not False

    def publico(self):
        """O que a tela vê (sem os segredos, só o fim)."""
        d = self.ler()
        usadas, cheio_em = int(d.get("fontes") or 0), int(d.get("cheio_em") or 0)
        nb = d.get("notebook") or {}
        return {"cliente": fim(d.get("client_id")), "tem_segredo": bool(d.get("client_secret")), "conectado": self.conectado(d),
                "notebook": {"id": nb.get("id") or "", "nome": nb.get("nome") or ""},
                "fontes": usadas, "cheio": bool(cheio_em), "cheio_em": cheio_em,
                "enviar": {k: self.enviar_on(k, d) for k in ("resumo", "guardar", "pasta")},
                "ultimos": (d.get("ultimos") or [])[:10], "erro": d.get("erro") or "",
                "novidades": sorted(d.get("novidades") or [])}  # 1.137.0: os métodos novos só no registro (era um recado para quem programa)

    # ---- o login
    def salvar_cliente(self, client_id, client_secret):
        cid, seg = conferir_cliente(client_id, client_secret)
        with self.trava:
            d = self.ler()
            if d.get("client_id") != cid:  # outro cliente: o login de antes não vale
                for k in ("refresh_token", "access_token", "expira"):
                    d.pop(k, None)
            d.update(client_id=cid, client_secret=seg, erro="")
            self.gravar(d)

    def endereco_login(self):
        d = self.ler()
        if not d.get("client_id"):
            raise ErroNotebook("Primeiro o ID e a chave secreta do cliente.")
        estado = secrets.token_urlsafe(16)
        self.mudar(estado=estado)
        return AUTORIZAR + "?" + urllib.parse.urlencode({
            "client_id": d["client_id"], "redirect_uri": RETORNO, "response_type": "code", "scope": ESCOPO,
            "access_type": "offline", "prompt": "consent", "state": estado})

    def concluir_login(self, colado):
        """O endereço que o navegador mostrou depois do consentimento (a página não abre), ou só o código, como no Mercado
        Livre do EconomIA: o code vai para o token. Com o endereço inteiro, o state tem de ser o deste login."""
        t = str(colado or "").strip()
        q = urllib.parse.parse_qs(urllib.parse.urlparse(t).query) if "?" in t else {}
        if q.get("error"):
            raise ErroNotebook("O Google não deu a permissão. Tente de novo e toque em Continuar.")
        code = (q.get("code") or [""])[0] if q else (t if re.fullmatch(r"[\w./-]{10,600}", t) else "")
        d = self.ler()
        if not code:
            raise ErroNotebook("Cole o endereço inteiro que apareceu no navegador (começa com http://127.0.0.1).")
        if q and (not d.get("estado") or (q.get("state") or [""])[0] != d.get("estado")):
            raise ErroNotebook("Esse endereço é de um login antigo: toque em Entrar com o Google de novo.")
        if not d.get("client_id"):
            raise ErroNotebook("Primeiro o ID e a chave secreta do cliente.")
        r = self._token({"code": code, "client_id": d["client_id"], "client_secret": d["client_secret"], "redirect_uri": RETORNO,
                         "grant_type": "authorization_code"})
        if not r.get("refresh_token"):
            raise ErroNotebook("O Google não mandou o acesso duradouro. Tente de novo (o endereço pede o consentimento de novo).")
        with self.trava:
            d = self.ler()
            d.update(refresh_token=r["refresh_token"], access_token=r.get("access_token") or "",
                     expira=self.agora() + int(r.get("expires_in") or 3600) - 60, erro="")
            d.pop("estado", None)
            self.gravar(d)

    def desconectar(self):
        """Esquece o login e o notebook (o id e o segredo do cliente ficam, para entrar de novo)."""
        with self.trava:
            d = self.ler()
            for k in ("refresh_token", "access_token", "expira", "notebook", "fontes", "estado", "erro"):
                d.pop(k, None)
            self.gravar(d)
        self.escrever_estado()

    def esquecer_cliente(self):
        with self.trava:
            self.gravar({k: v for k, v in self.ler().items() if k not in ("client_id", "client_secret", "refresh_token", "access_token", "expira", "estado")})
        self.escrever_estado()

    def _token(self, campos):
        req = urllib.request.Request(self.token_url, data=urllib.parse.urlencode(campos).encode(), method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        try:
            with self.abrir(req, timeout=20) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read() or b"{}").get("error")
            except (ValueError, http.client.HTTPException, OSError):
                err = ""
            finally:
                e.close()
            if err == "invalid_grant":
                raise ErroNotebook("O login do Google venceu ou foi tirado. Entre com o Google de novo (com o app «Em produção», ele não vence em 7 dias).") from e
            if err == "invalid_client":
                raise ErroNotebook("O Google não reconheceu o cliente: confira o ID e a chave secreta.") from e
            raise ErroNotebook(f"O Google recusou o login ({e.code}).") from e
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
            raise ErroDeNovo("Não consegui falar com o Google agora.") from e

    def _acesso(self):
        with self.trava:
            d = self.ler()
            if not self.conectado(d):
                raise ErroNotebook("O Gemini Notebook não está conectado.")
            if d.get("access_token") and float(d.get("expira") or 0) > self.agora():
                return d["access_token"]
            r = self._token({"refresh_token": d["refresh_token"], "client_id": d["client_id"], "client_secret": d["client_secret"],
                             "grant_type": "refresh_token"})
            d.update(access_token=r.get("access_token") or "", expira=self.agora() + int(r.get("expires_in") or 3600) - 60)
            self.gravar(d)
            return d["access_token"]

    # ---- a API
    def _pedir(self, metodo, url, corpo=None, bruto=None, tipo="application/json", tentativas=3):
        for n in range(tentativas):
            dados = bruto if bruto is not None else (json.dumps(corpo).encode() if corpo is not None else None)
            req = urllib.request.Request(url, data=dados, method=metodo,
                                         headers={"Authorization": f"Bearer {self._acesso()}", **({"Content-Type": tipo} if dados is not None else {})})
            try:
                with self.abrir(req, timeout=120) as r:
                    return json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as e:
                try:
                    err = (json.loads(e.read() or b"{}").get("error") or {})
                except (ValueError, http.client.HTTPException, OSError):
                    err = {}
                finally:
                    e.close()
                err = err if isinstance(err, dict) else {"message": str(err)}
                txt = json.dumps(err)
                if e.code == 429 and n < tentativas - 1:  # RESOURCE_EXHAUSTED: espera e tenta de novo
                    self.dormir(min(60, 5 * 2 ** n))
                    continue
                if e.code == 429:
                    raise ErroDeNovo("O Google pediu para esperar (muitos envios em pouco tempo): vai de novo daqui a pouco.") from e
                if e.code == 401:
                    self.mudar(access_token="", expira=0)
                    raise ErroNotebook("O Google recusou o acesso: entre com o Google de novo.") from e
                if e.code == 403 and "WORKSPACE_ACCOUNT_NOT_SUPPORTED" in txt:
                    raise ErroNotebook("Conta do Google de empresa ou de escola não funciona com o Gemini Notebook: entre com uma conta pessoal.") from e
                if e.code == 403:
                    raise ErroNotebook("O Google negou: confira se a API do Gemini Notebook está ativada no projeto do Google Cloud.") from e
                if e.code == 404 and "account not found" in txt.lower():
                    raise ErroNotebook("Abra o notebook.google.com uma vez com essa conta do Google e tente de novo.") from e
                if e.code == 404:
                    raise ErroNotebook("O notebook não foi achado: ele foi apagado? Escolha outro ou crie um.") from e
                if e.code >= 500:
                    raise ErroDeNovo(f"O Google não respondeu direito agora ({e.code}).") from e
                msg = str(err.get("message") or "")
                if e.code == 400 and err.get("status") in CHEIO_STATUS and CHEIO_RE.search(msg) and LIMITE_RE.search(msg):
                    raise ErroCheio() from e
                raise ErroNotebook(f"O Google recusou ({e.code}): {(err.get('message') or '')[:200]}".rstrip(": ")) from e
            except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError) as e:
                raise ErroDeNovo("Não consegui falar com o Google agora.") from e
        raise ErroDeNovo("O Google não respondeu.")  # pragma: no cover (o laço sempre volta ou levanta)

    def notebooks(self):
        """Os notebooks da pessoa (só os dela): [{id, nome}]."""
        out, pagina = [], ""
        for _ in range(10):
            q = {"pageSize": 100, "filter": "notebook.is_owner = true", **({"pageToken": pagina} if pagina else {})}
            r = self._pedir("GET", f"{self.api}/notebooks?{urllib.parse.urlencode(q)}")
            out += [{"id": _id(n.get("name")), "nome": str(n.get("displayName") or n.get("display_name") or "Sem nome")}
                    for n in r.get("notebooks") or [] if isinstance(n, dict) and _id(n.get("name"))]
            pagina = r.get("nextPageToken") or ""
            if not pagina:
                break
        return out

    def criar_notebook(self, nome="Casa"):
        nome = " ".join(str(nome or "Casa").split())[:80] or "Casa"
        r = self._pedir("POST", f"{self.api}/notebooks", {"display_name": nome})
        nb = {"id": _id(r.get("name")), "nome": str(r.get("displayName") or r.get("display_name") or nome)}
        if not nb["id"]:
            raise ErroNotebook("O Google não devolveu o notebook criado.")
        self.mudar(notebook=nb, fontes=0, erro="", cheio_em=0)
        self.escrever_estado()
        return nb

    def escolher(self, nid):
        nb = next((n for n in self.notebooks() if n["id"] == nid), None)
        if not nb:
            raise ErroNotebook("Esse notebook não está mais na sua conta.")
        self.mudar(notebook=nb, erro="", cheio_em=0)
        self.contar_fontes()
        return nb

    def contar_fontes(self):
        d = self.ler()
        nid = (d.get("notebook") or {}).get("id")
        if not nid:
            return 0
        n, pagina = 0, ""
        for _ in range(20):
            q = {"pageSize": 100, **({"pageToken": pagina} if pagina else {})}
            r = self._pedir("GET", f"{self.api}/notebooks/{nid}/sources?{urllib.parse.urlencode(q)}")
            n += len([s for s in r.get("sources") or [] if isinstance(s, dict) and s.get("state") != "DELETING"])
            pagina = r.get("nextPageToken") or ""
            if not pagina:
                break
        self.mudar(fontes=n)
        self.escrever_estado()
        return n

    def ligar(self, item, on):
        if item not in ("resumo", "guardar", "pasta"):
            raise ErroNotebook("Opção desconhecida.")
        with self.trava:
            d = self.ler()
            d["enviar"] = dict(d.get("enviar") or {}, **{item: bool(on)})
            self.gravar(d)

    # ---- mandar
    def _vez(self):
        """Os 20 por minuto: espera a vez de criar."""
        while True:
            t = self.agora()
            self._criados = [x for x in self._criados if t - x < 60]
            if len(self._criados) < POR_MINUTO:
                self._criados.append(t)
                return
            self.dormir(max(1.0, 60 - (t - self._criados[0])))

    def _esperar(self, nid, sid, vezes=20):
        """Espera a fonte ficar pronta (ACTIVE) ou falhar (FAILED); devolve o estado."""
        st = "PROCESSING"
        for n in range(vezes):
            r = self._pedir("GET", f"{self.api}/notebooks/{nid}/sources/{sid}")
            st = str(r.get("state") or "")
            if st in ("ACTIVE", "FAILED"):
                return st
            self.dormir(min(10, 1 + n))
        return st

    def mandar(self, titulo, conteudo, tipo="text/markdown", origem="correria"):
        """Manda uma fonte: o texto (Markdown) ou o arquivo (bytes). Devolve {estado: enviado|repetido, fonte_id, em};
        ErroNotebook com a frase quando não dá."""
        from planilhas_ler import sem_numeros  # aqui dentro: o planilhas_ler importa os meses daqui
        titulo = " ".join(sem_numeros(titulo).split())[:200] or "Sem título"
        texto = isinstance(conteudo, str)
        if texto:
            conteudo = sem_numeros(sem_sensivel(conteudo)).strip()  # 1.169.0: o telefone sem o DDD e a metade de um emoji também saem
            if not conteudo:
                raise ErroNotebook("Nada para mandar.")
            bruto = conteudo.encode("utf-8")
            if len(bruto) > MAX_TEXTO:
                raise ErroNotebook("O texto passa de 1 MB, o limite de uma fonte.")
        else:
            bruto = bytes(conteudo or b"")
            if not bruto:
                raise ErroNotebook("O arquivo está vazio.")
            if len(bruto) > MAX_ARQUIVO:
                raise ErroNotebook("O arquivo passa de 200 MB, o limite de uma fonte.")
        with self.trava:
            d = self.ler()
            if not self.pronto(d):
                raise ErroNotebook("O Gemini Notebook não está conectado, ou falta escolher o notebook.")
            usadas = int(d.get("fontes") or 0)
            h = hashlib.sha256(bruto).hexdigest()
            if h in (d.get("hashes") or {}).get(titulo, []):
                return self.anotar(titulo, origem, "repetido", "", "O mesmo conteúdo com o mesmo título já foi.")
            nid = d["notebook"]["id"]
        self._vez()
        try:
            if texto:
                r = self._pedir("POST", f"{self.api}/notebooks/{nid}/sources",
                                {"display_name": titulo, "mime_type": "text/markdown", "text_content": {"content": conteudo}})
            else:
                q = urllib.parse.urlencode({"uploadType": "media", "source.displayName": titulo})
                r = self._pedir("POST", f"{self.upload}/notebooks/{nid}/sources:upload?{q}", bruto=bruto, tipo=tipo)
        except ErroCheio:  # 1.130.0: o Google disse que está cheio: com quantas fontes foi
            self.mudar(cheio_em=max(1, usadas), cheio_tentou=self.agora())
            self.escrever_estado()
            raise
        sid = _id(r.get("name")) or _id((r.get("source") or {}).get("name"))
        estado = self._esperar(nid, sid) if sid else "ACTIVE"
        with self.trava:
            d = self.ler()
            hs = d.get("hashes") if isinstance(d.get("hashes"), dict) else {}
            hs[titulo] = (hs.get(titulo) or [])[-19:] + [h]
            d["hashes"] = dict(list(hs.items())[-2000:])
            d["fontes"] = int(d.get("fontes") or 0) + 1
            d.pop("cheio_em", None)  # 1.130.0: deu certo (apagaram fontes, ou o plano cresceu): não está mais cheio
            self.gravar(d)
        if estado == "FAILED":
            return self.anotar(titulo, origem, "erro", sid, "O Google não conseguiu ler essa fonte.")
        return self.anotar(titulo, origem, "enviado", sid, "")

    def anotar(self, titulo, origem, estado, fonte_id, motivo):
        r = {"titulo": titulo, "origem": origem, "estado": estado, "em": agora_iso(self.agora()), "fonte_id": fonte_id, "motivo": motivo}
        with self.trava:
            d = self.ler()
            d["ultimos"] = ([r] + [x for x in d.get("ultimos") or [] if isinstance(x, dict)])[:MAX_ULTIMOS]
            self.gravar(d)
        self.escrever_estado()
        return r

    def guardar(self, titulo, texto, quem=""):
        """A ferramenta notebook_guardar (o pedido da pessoa na Conversa)."""
        if not self.enviar_on("guardar"):
            raise ErroNotebook("O Guardar pela Conversa está desligado no cartão do Gemini Notebook.")
        r = self.mandar(titulo, str(texto or ""), origem=f"conversa{(' ' + quem) if quem else ''}")
        return {"enviado": f"Guardado no notebook «{self.ler().get('notebook', {}).get('nome', '')}» como «{r['titulo']}».",
                "repetido": "Esse mesmo texto já está no notebook com esse título.",
                "erro": "O Google recebeu, mas não conseguiu ler esse texto."}[r["estado"]]

    # ---- a pasta de entrada dos apps
    def varrer(self, apps_ligados):
        """Manda os arquivos das pastas de entrada dos apps ligados (share/<app>/notebook/entrada/); o mandado (ou o
        repetido, ou o que nunca vai dar) é apagado, o app guarda a cópia dele. Devolve quantos foram."""
        if not (self.pronto() and self.enviar_on("pasta")):
            return 0
        d = self.ler()
        if d.get("cheio_em") and self.agora() - float(d.get("cheio_tentou") or 0) < CHEIO_DE_NOVO:
            return 0  # 1.130.0: cheio, a pasta espera meia hora para tentar de novo
        n = 0
        for app in sorted(set(apps_ligados)):
            if not APP_RE.fullmatch(app):
                continue
            pasta = os.path.join(self.share_dir, app, "notebook", "entrada")
            for arq in sorted(glob.glob(os.path.join(pasta, "*"))):
                base, ext = os.path.splitext(os.path.basename(arq))
                if ext.lower() not in TIPOS or not SLUG_RE.fullmatch(base) or not os.path.isfile(arq):
                    continue
                chave = f"{app}/{base}"
                meta = _ler_meta(os.path.join(pasta, base + ".json"))
                titulo = meta.get("titulo") or base
                try:
                    with open(arq, "rb") as f:
                        bruto = f.read(MAX_ARQUIVO + 1)
                    conteudo = bruto.decode("utf-8", "replace") if ext.lower() == ".md" else bruto
                    r = self.mandar(titulo, conteudo, TIPOS[ext.lower()], origem=chave)
                    self._ultimo(chave, r["estado"], r["fonte_id"], r["motivo"])
                    n += r["estado"] == "enviado"
                except ErroDeNovo as e:  # de novo na próxima volta
                    self._ultimo(chave, "erro", "", str(e))
                    return n
                except ErroNotebook as e:
                    self._ultimo(chave, "erro", "", str(e))
                    if isinstance(e, ErroCheio):
                        return n  # cheio: fica na pasta até haver lugar
                except OSError as e:
                    self._ultimo(chave, "erro", "", f"Não consegui ler o arquivo ({e.__class__.__name__}).")
                for x in (arq, os.path.join(pasta, base + ".json")):
                    try:
                        os.remove(x)
                    except OSError:
                        pass
        return n

    def _ultimo(self, chave, estado, fonte_id, motivo):
        with self.trava:
            d = self.ler()
            u = d.get("ultimo_por") if isinstance(d.get("ultimo_por"), dict) else {}
            u[chave] = {"estado": estado, "em": agora_iso(self.agora()), "fonte_id": fonte_id, "motivo": motivo}
            d["ultimo_por"] = dict(list(u.items())[-500:])
            self.gravar(d)
        self.escrever_estado()

    def escrever_estado(self):
        """share/correria/notebook/estado.json, que os apps leem: {conectado, notebook, fontes_usadas, cheio, ultimo}."""
        d = self.ler()
        v = {"conectado": self.pronto(d) and bool(self.ligado()), "notebook": (d.get("notebook") or {}).get("nome") or "", "fontes_usadas": int(d.get("fontes") or 0),
             "cheio": bool(d.get("cheio_em")), "ultimo": d.get("ultimo_por") if isinstance(d.get("ultimo_por"), dict) else {}}
        try:
            gravar_so_dono(os.path.join(self.share_dir, "correria", "notebook", "estado.json"), json.dumps(v, ensure_ascii=False))
        except OSError as e:
            self.log("Gemini Notebook: não consegui gravar o estado.json", e)

    # ---- o Resumo do mês
    def resumo_na_hora(self, hoje):
        """Dia 1, a partir das 6 h, uma vez por mês: o título do mês passado; None fora da hora ou já feito."""
        if not (self.pronto() and self.enviar_on("resumo")) or hoje.day != 1 or hoje.hour < 6:
            return None
        a, m = mes_passado(hoje)
        if self.ler().get("resumo_feito") == f"{a}-{m:02d}":
            return None
        return titulo_do_mes(a, m)

    def resumo_feito(self, hoje):
        a, m = mes_passado(hoje)
        self.mudar(resumo_feito=f"{a}-{m:02d}")

    # ---- «uma hora vai»: o Google liberou a leitura?
    def descobrir(self):
        """Uma vez por dia: os métodos da API, comparados com os de hoje. Os novos vão para o cartão."""
        d = self.ler()
        if self.agora() - float(d.get("descoberta_em") or 0) < 86400:
            return sorted(d.get("novidades") or [])
        try:
            with self.abrir(urllib.request.Request(self.descoberta), timeout=20) as r:
                doc = json.loads(r.read() or b"{}")
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError):
            return sorted(d.get("novidades") or [])
        novos = sorted(metodos(doc) - CONHECIDOS)
        if novos and novos != sorted(d.get("novidades") or []):
            self.log("Gemini Notebook: métodos novos na API:", ", ".join(novos))
        self.mudar(descoberta_em=self.agora(), novidades=novos)
        return novos


def _id(nome):
    """notebooks/abc/sources/xyz -> xyz; notebooks/abc -> abc."""
    s = str(nome or "").rstrip("/")
    return s.rsplit("/", 1)[-1] if s else ""


def _ler_meta(arq):
    try:
        with open(arq, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(m, dict):
        return {}
    t = " ".join(str(m.get("titulo") or "").split())[:200]
    return {"titulo": t, "app": str(m.get("app") or ""), "pedido_em": str(m.get("pedido_em") or "")}


def gravar_so_dono(caminho, texto):
    """Inteiro, de uma vez, 600."""
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = f"{caminho}.{os.getpid()}.{secrets.token_hex(3)}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(texto)
        os.chmod(tmp, 0o600)
        os.replace(tmp, caminho)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


