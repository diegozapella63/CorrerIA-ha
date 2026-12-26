"""1.169.0: a conta do Google da casa, para as planilhas e os documentos (planilhas.py) e, 1.170.0, os e-mails do governo
(emails_gov.py): o login e os pedidos às APIs do Google Planilhas, do Google Drive e do Gmail. Só biblioteca padrão.

O login é o do Gemini Notebook (notebook.py): OAuth 2.0 com o cliente «App para computador» do projeto do próprio dono no
Google Cloud, o endereço de retorno no próprio aparelho (a página não abre, e tudo bem) e o dono cola o endereço final. Aqui vai
também o PKCE (S256), e o state é sempre conferido. Se o Gemini Notebook já tem o ID e a chave secreta, valem os mesmos.

A permissão é a drive.file: o CorrerIA só vê e só muda os arquivos que ele mesmo criou, nunca o resto do Drive. O openid e o
email dizem com qual conta a pessoa entrou (na tela, só o começo: a…@gmail.com). Num cliente de computador, o Google não junta
permissões aos poucos: as três vão no mesmo pedido, e a pessoa pode desmarcar uma. Por isso o scope da resposta é conferido.
A de ler o Gmail (1.170.0) só é pedida com os E-mails do governo ligados, junto com as outras. Quem não a dá entra do mesmo jeito:
as planilhas funcionam, e o cartão diz o que falta (o permite, pelos `escopos` que o Google deu).

Tudo fica em /data/google.json (600), fora do Exportar e do backup do app; da tela só volta o fim da chave secreta. Um login que venceu
(vencido) não tenta mais nada até a pessoa entrar de novo. Sair da conta só esquece o login aqui: tirar a permissão no Google
tiraria também a do Gemini Notebook, que usa o mesmo cliente."""
import base64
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

import notebook

DRIVE_FILE = "https://www.googleapis.com/auth/drive.file"
ESCOPO = f"{DRIVE_FILE} openid email"
E_MAIL = ("email", "https://www.googleapis.com/auth/userinfo.email")  # pedido como email, volta com o nome inteiro
ATIVAR = "https://console.cloud.google.com/flows/enableapi?apiid="
APIS = {"sheets.googleapis.com": "Google Planilhas", "drive.googleapis.com": "Google Drive", "gmail.googleapis.com": "Gmail"}
LIMITE_RAZOES = {"rateLimitExceeded", "userRateLimitExceeded", "RATE_LIMIT_EXCEEDED", "RESOURCE_EXHAUSTED", "dailyLimitExceeded"}
DESLIGADA_RAZOES = {"accessNotConfigured", "SERVICE_DISABLED"}
ESCOPO_RAZOES = {"insufficientPermissions", "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}
CHEIO_RAZOES = {"storageQuotaExceeded", "teamDriveFileLimitExceeded"}
MAX_TIMEOUT = 120
# o http.client.HTTPException é a resposta cortada no meio (IncompleteRead), que não é OSError
SEM_RESPOSTA = (urllib.error.URLError, OSError, http.client.HTTPException, ValueError)
VENCEU = "O login do Google venceu. Entre com o Google de novo."
FALTOU = "Faltou a permissão de criar planilhas e documentos. Entre com o Google de novo e marque todas as caixas."
COLE = "Cole o endereço inteiro que apareceu no navegador (começa com http://127.0.0.1)."


class ErroGoogle(ValueError):
    """Uma falha com a frase para a pessoa (o servidor responde 400 com ela). link: o próximo passo, (o rótulo, o endereço);
    depois: vale tentar de novo sozinho (a rede, o 429, o Google fora do ar); login: só entrando de novo; cliente: o Google não
    reconhece o ID ou a chave secreta; codigo: o do Google."""

    def __init__(self, texto, link=None, depois=False, login=False, cliente=False, codigo=0):
        super().__init__(texto)
        self.link, self.depois, self.login, self.cliente, self.codigo = link, depois, login, cliente, codigo


def mascarar(email):
    """ana@exemplo.com vira a…@exemplo.com."""
    nome, _, casa = str(email or "").partition("@")
    return f"{nome[:1]}…@{casa}" if nome and casa else ""


def _miolo(jwt):
    """O que o id_token diz (quem entrou). Ele vem direto do Google, na resposta do token, por https: dispensa conferir a assinatura."""
    try:
        p = str(jwt or "").split(".")[1]
        v = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
        return v if isinstance(v, dict) else {}
    except (IndexError, ValueError):
        return {}


def _da_recusa(e):
    """O «error» que veio com a recusa, ou None: o corpo pode vir vazio, em HTML ou cortado no meio."""
    try:
        return json.loads(e.read() or b"{}").get("error")
    except (*SEM_RESPOSTA, AttributeError):
        return None
    finally:
        e.close()


def _api(url):
    """Qual das APIS é a do endereço. O caminho também diz: o do Gmail e o das planilhas são só deles."""
    u = urllib.parse.urlparse(url)
    onde = f"{u.hostname or ''}{u.path}"
    return "gmail.googleapis.com" if "gmail" in onde else "sheets.googleapis.com" if "sheets" in onde or "/spreadsheets" in onde else "drive.googleapis.com"


def _razoes(err):
    """Os motivos de um erro do Google, juntos: o status, o errors[].reason (Drive) e o details[].reason (Planilhas)."""
    out = {str(err.get("status") or "")}
    for k in ("errors", "details"):
        for x in err.get(k) if isinstance(err.get(k), list) else []:
            if isinstance(x, dict) and x.get("reason"):
                out.add(str(x["reason"]))
    return out


class Conta:
    def __init__(self, arquivo, emprestado=None, log=print, abrir=None, agora=time.time, dormir=time.sleep, token=notebook.TOKEN):
        self.arquivo, self.log = arquivo, log
        self.emprestado = emprestado or (lambda: ("", ""))  # o ID e a chave secreta que o Gemini Notebook já tem
        self.abrir = abrir or urllib.request.urlopen
        self.agora, self.dormir, self.token_url = agora, dormir, token
        self.trava = threading.RLock()

    # ---- o arquivo (só no /data, 600)
    def ler(self):
        try:
            with open(self.arquivo, encoding="utf-8") as f:
                d = json.load(f)
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def gravar(self, d):
        notebook.gravar_so_dono(self.arquivo, json.dumps(d, ensure_ascii=False))

    def cliente(self, d=None):
        """(o ID, a chave secreta, se são os do Gemini Notebook): os que a pessoa escreveu aqui ou, sem eles, os de lá."""
        d = self.ler() if d is None else d
        if d.get("client_id") and not d.get("do_notebook"):
            return d["client_id"], d.get("client_secret") or "", False
        if d.get("outro"):
            return "", "", False
        cid, seg = self.emprestado()
        if not (cid and seg):  # saíram do Gemini Notebook depois de a pessoa entrar aqui com eles
            cid, seg = d.get("client_id") or "", d.get("client_secret") or ""
        return cid, seg, bool(cid and seg)

    def conectado(self, d=None):
        d = self.ler() if d is None else d
        return bool(d.get("refresh_token") and not d.get("vencido"))

    def permite(self, escopo):
        """Se o login de agora deu esta permissão. O de antes da 1.170.0 não guardou quais: só tem as das planilhas."""
        d = self.ler()
        return self.conectado(d) and escopo in (d.get("escopos") or ESCOPO.split())

    def quem(self):
        """De quem é a conta: um código que só muda quando a conta muda (o e-mail não sai do google.json)."""
        d = self.ler()
        s = str(d.get("sub") or d.get("email") or "")
        return hashlib.sha256(s.encode()).hexdigest()[:16] if s else ""

    def publico(self):
        """O que a tela vê: nenhum segredo."""
        d = self.ler()
        _, seg, do_nb = self.cliente(d)
        return {"cliente": notebook.fim(seg), "do_notebook": do_nb, "tem_notebook": bool(all(self.emprestado())), "conectado": self.conectado(d),
                "vencido": str(d.get("vencido") or ""), "email": mascarar(d.get("email"))}

    # ---- o login
    def salvar_cliente(self, client_id, client_secret):
        cid, seg = notebook.conferir_cliente(client_id, client_secret)
        with self.trava:
            d = self.ler()
            if d.get("client_id") != cid:  # outro cliente: o login de antes não vale
                d = {}
            d.update(client_id=cid, client_secret=seg)
            d.pop("do_notebook", None)
            d.pop("outro", None)
            self.gravar(d)

    def usar_outro(self, outro):
        """outro: pedir um ID só daqui; sem ele, voltar ao do Gemini Notebook."""
        with self.trava:
            d = self.ler()
            if outro:
                d["outro"] = True
            else:
                d.pop("outro", None)
                if not d.get("do_notebook"):
                    d = {}
            self.gravar(d)

    def endereco_login(self, mais=()):
        """O endereço do consentimento, com o state e o desafio do PKCE deste login. mais (1.170.0): as permissões além das de sempre."""
        escopo = " ".join((ESCOPO, *mais))
        with self.trava:
            d = self.ler()
            cid, _, _ = self.cliente(d)
            if not cid:
                raise ErroGoogle("Primeiro o ID e a chave secreta do cliente.")
            d["estado"], d["verificador"], d["pedido"] = secrets.token_urlsafe(24), secrets.token_urlsafe(64), escopo
            self.gravar(d)
        desafio = base64.urlsafe_b64encode(hashlib.sha256(d["verificador"].encode()).digest()).rstrip(b"=").decode()
        return notebook.AUTORIZAR + "?" + urllib.parse.urlencode({
            "client_id": cid, "redirect_uri": notebook.RETORNO, "response_type": "code", "scope": escopo, "access_type": "offline",
            "prompt": "consent", "state": d["estado"], "code_challenge": desafio, "code_challenge_method": "S256"})

    def concluir_login(self, colado):
        """O endereço que o navegador mostrou depois do consentimento: o código vira o acesso duradouro."""
        q = urllib.parse.parse_qs(urllib.parse.urlparse(str(colado or "").strip()).query)
        d = self.ler()
        estado, veio = str(d.get("estado") or ""), (q.get("state") or [""])[0]
        if not q.get("code") and not q.get("error"):
            raise ErroGoogle(COLE)
        if not estado or not secrets.compare_digest(estado.encode(), veio.encode()):
            raise ErroGoogle("Esse endereço é de um login antigo: toque em Entrar com o Google de novo.")
        if q.get("error"):
            raise ErroGoogle("O Google não deu a permissão. Tente de novo e toque em Continuar.")
        cid, seg, do_nb = self.cliente(d)
        if not cid:
            raise ErroGoogle("Primeiro o ID e a chave secreta do cliente.")
        r = self._token({"code": q["code"][0], "client_id": cid, "client_secret": seg, "redirect_uri": notebook.RETORNO,
                         "grant_type": "authorization_code", "code_verifier": d.get("verificador") or ""}, entrando=True)
        deu = str(r.get("scope") or d.get("pedido") or ESCOPO).split()  # sem o scope na resposta, é o que foi pedido
        if DRIVE_FILE not in deu:
            raise ErroGoogle(FALTOU)
        if not set(E_MAIL) & set(deu):
            raise ErroGoogle("Faltou a permissão de ver o seu e-mail. Entre com o Google de novo e marque todas as caixas.")
        if not r.get("refresh_token"):
            raise ErroGoogle("O Google não mandou o acesso duradouro. Entre com o Google de novo.")
        quem = _miolo(r.get("id_token"))
        with self.trava:
            d = self.ler()
            for k in ("estado", "verificador", "pedido", "vencido", "outro"):
                d.pop(k, None)
            d.update(client_id=cid, client_secret=seg, do_notebook=do_nb, refresh_token=r["refresh_token"], access_token=r.get("access_token") or "",
                     expira=self.agora() + int(r.get("expires_in") or 3600) - 60, email=str(quem.get("email") or ""), sub=str(quem.get("sub") or ""),
                     escopos=sorted(deu))
            self.gravar(d)

    def sair(self):
        """Esquece o login e quem entrou. O ID e a chave secreta ficam, para entrar de novo."""
        with self.trava:
            d = self.ler()
            self.gravar({k: d[k] for k in ("client_id", "client_secret", "do_notebook") if d.get(k)})

    def esquecer(self):
        """Tudo, com o ID e a chave secreta escritos aqui (o Começar do zero)."""
        with self.trava:
            try:
                os.remove(self.arquivo)
            except OSError:
                pass

    def _venceu(self, texto=VENCEU):
        """O login não vale mais (venceu, foi tirado ou veio sem a permissão): nada tenta até a pessoa entrar de novo."""
        with self.trava:
            d = self.ler()
            for k in ("refresh_token", "access_token", "expira"):
                d.pop(k, None)
            d["vencido"] = texto
            self.gravar(d)
        self.log("Conta do Google: o login não vale mais; nada é lido nem gravado até entrar de novo.")
        return ErroGoogle(texto, login=True, codigo=401)

    def _sem(self, escopo):
        """O Google recusou esta permissão: o login continua valendo para o resto."""
        with self.trava:
            d = self.ler()
            d["escopos"] = [e for e in d.get("escopos") or ESCOPO.split() if e != escopo]
            self.gravar(d)

    def _token(self, campos, entrando=False):
        req = urllib.request.Request(self.token_url, data=urllib.parse.urlencode(campos).encode(), method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
        try:
            with self.abrir(req, timeout=20) as r:
                v = json.loads(r.read() or b"{}")
            return v if isinstance(v, dict) else {}
        except urllib.error.HTTPError as e:
            err = _da_recusa(e)
            if err == "invalid_grant" and entrando:
                raise ErroGoogle("Esse endereço já foi usado ou venceu: toque em Entrar com o Google de novo.") from e
            if err == "invalid_grant":
                raise self._venceu() from e
            if err in ("invalid_client", "unauthorized_client", "deleted_client", "disabled_client"):  # a chave secreta errada ou trocada, ou o cliente apagado
                c = self.publico()
                raise ErroGoogle("O Google não reconheceu o cliente. " + (
                    "Confira o cartão do Gemini Notebook e entre com o Google de novo." if c["do_notebook"] and c["tem_notebook"]
                    # com a conta dentro, falta só permitir o Gmail: o Apagar o ID do cliente aparece depois de sair
                    else ("Toque em Sair da conta, depois em Apagar o ID do cliente, e cole" if entrando and c["conectado"] else "Toque em Apagar o ID do cliente e cole")
                    + " o ID e a chave secreta do Google Cloud."), cliente=True) from e
            if e.code == 429 or e.code >= 500:
                raise ErroGoogle("O Google não respondeu agora. Tente de novo.", depois=True, codigo=e.code) from e
            raise ErroGoogle(f"O Google recusou o login ({e.code}).", codigo=e.code) from e
        except SEM_RESPOSTA as e:
            raise ErroGoogle("Não consegui falar com o Google agora.", depois=True) from e

    def _renovar(self, d):
        """O acesso novo. Se o Google não reconhece mais a chave secreta guardada, vale a de agora do Gemini Notebook, que a pessoa
        pode ter trocado lá; sem outra, nada tenta até ela entrar de novo."""
        cid, seg = self.emprestado()
        chaves = [d["client_secret"]] + ([seg] if d.get("do_notebook") and cid == d["client_id"] and seg not in ("", d["client_secret"]) else [])
        for n, chave in enumerate(chaves, 1):
            try:
                r = self._token({"refresh_token": d["refresh_token"], "client_id": d["client_id"], "client_secret": chave, "grant_type": "refresh_token"})
            except ErroGoogle as e:
                if e.cliente and n == len(chaves):
                    raise self._venceu(str(e)) from e
                if not e.cliente:
                    raise
            else:
                d["client_secret"] = chave
                return r

    def acesso(self, novo=False):
        """O acesso de agora (vale uma hora). novo: renova mesmo que pareça valer."""
        with self.trava:
            d = self.ler()
            if d.get("vencido"):
                raise ErroGoogle(d["vencido"], login=True, codigo=401)
            if not d.get("refresh_token"):
                raise ErroGoogle("Entre com o Google em Mais › Configurações › Integrações › Conta do Google.", login=True)
            if not novo and d.get("access_token") and float(d.get("expira") or 0) > self.agora():
                return d["access_token"]
            r = self._renovar(d)
            d.update(access_token=r.get("access_token") or "", expira=self.agora() + int(r.get("expires_in") or 3600) - 60)
            self.gravar(d)
            return d["access_token"]

    # ---- as APIs
    def pedir(self, metodo, url, corpo=None, bruto=None, tipo="application/json", tentativas=3):
        """Um pedido às APIs do Google com o acesso da conta. O 429 espera e tenta de novo; o 401 renova o acesso uma vez."""
        dados = bruto if bruto is not None else json.dumps(corpo, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "ignore") if corpo is not None else None
        novo, n = False, 0
        while True:
            req = urllib.request.Request(url, data=dados, method=metodo,
                                         headers={"Authorization": f"Bearer {self.acesso(novo)}", **({"Content-Type": tipo} if dados is not None else {})})
            try:
                with self.abrir(req, timeout=MAX_TIMEOUT) as r:
                    v = json.loads(r.read() or b"{}")
                return v if isinstance(v, dict) else {}
            except urllib.error.HTTPError as e:
                err = _da_recusa(e)
                err = err if isinstance(err, dict) else {"message": str(err or "")}
                razoes = _razoes(err)
                if e.code == 401 and not novo:
                    novo = True
                    continue
                if (e.code == 429 or razoes & LIMITE_RAZOES) and n < tentativas - 1:
                    self.dormir(min(60, 5 * 2 ** n))
                    n += 1
                    continue
                raise self._erro(e.code, err, razoes, url) from e
            except SEM_RESPOSTA as e:
                raise ErroGoogle("Não consegui falar com o Google agora.", depois=True) from e

    def _erro(self, codigo, err, razoes, url):
        """A frase de cada recusa, com o próximo passo."""
        import emails_gov  # aqui: ele importa este módulo
        msg, api = str(err.get("message") or ""), _api(url)
        gmail = api == "gmail.googleapis.com"
        self.log(f"Conta do Google: {codigo} {' '.join(sorted(r for r in razoes if r))} {msg[:200]}".rstrip())
        if codigo == 401:
            return self._venceu()
        if codigo == 429 or razoes & LIMITE_RAZOES:
            return ErroGoogle("O Google pediu para esperar um pouco.", depois=True, codigo=codigo)
        if codigo == 403 and (razoes & DESLIGADA_RAZOES or "has not been used in project" in msg):
            return ErroGoogle(f"Falta ativar a API do {APIS[api]}. Depois de ativar, espere alguns minutos e toque em {'Conferir' if gmail else 'Atualizar'} agora.",
                              link=("Ativar a API", ATIVAR + api), codigo=codigo)
        if codigo == 403 and razoes & ESCOPO_RAZOES:
            if not gmail:
                return self._venceu(FALTOU)
            self._sem(emails_gov.LER)
            return ErroGoogle(emails_gov.PERMITIR, login=True, codigo=codigo)
        if codigo == 403 and razoes & CHEIO_RAZOES:
            return ErroGoogle("O seu Google Drive está cheio. Libere espaço e toque em Atualizar agora.", codigo=codigo)
        if codigo == 413:
            return ErroGoogle("Ficou grande demais para o Google: desmarque esta lista ou este bloco.", codigo=codigo)
        if codigo >= 500:
            return ErroGoogle("O Google não respondeu agora.", depois=True, codigo=codigo)
        if gmail and "mail service not enabled" in msg.lower():
            return ErroGoogle("Essa conta do Google não tem o Gmail. Entre com a conta que recebe os e-mails.", codigo=codigo)
        if codigo == 403:
            return ErroGoogle("O Google não deixou ler o Gmail. Toque em Conferir agora para tentar de novo." if gmail else
                              "O Google não deixou mudar este arquivo. Confira no Google Drive se você pode editar e toque em Atualizar agora.", codigo=codigo)
        return ErroGoogle(f"O Google recusou ({codigo}). Toque em {'Conferir' if gmail else 'Atualizar'} agora para tentar de novo.", codigo=codigo)
