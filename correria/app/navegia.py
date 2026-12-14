"""1.120.0: o Chrome virtual do YouTube da Tela cheia: o app NavegIA (do mesmo repositório, o Chrome inteiro num
contêiner, mostrado pelo WebRTC do neko). Ele só roda quando usado: a tela pede, o CorrerIA liga pelo Supervisor
(POST /addons/<slug>/start, o hassio_role manager) e o NavegIA se desliga sozinho depois de uns minutos sem ninguém.
O slug dele é o do CorrerIA com o fim trocado (o mesmo repositório dá o mesmo começo: a1b2c3d4_correria → a1b2c3d4_navegia).
O endereço da tela é o ingress_url do Supervisor (/api/hassio_ingress/<token>/): só quem entrou no Home Assistant chega.
Só biblioteca padrão."""
import json
import re
import threading
import time
import urllib.error
import urllib.request

SLUG_RE = re.compile(r"^[a-z0-9]+_correria$")
TELA_RE = re.compile(r"^/api/hassio_ingress/[A-Za-z0-9_-]{8,128}/?$")


class NavegIA:
    def __init__(self, supervisor, token, log, slug=None):
        self.sup, self.token, self.log = supervisor, token, log
        self._slug = slug  # None: pergunta ao Supervisor (addons/self/info)
        self._cache = (0.0, None)
        self.ligando = False
        self.erro = ""
        self.trava = threading.Lock()

    def _pedir(self, caminho, metodo="GET", timeout=6):
        req = urllib.request.Request(self.sup + caminho, method=metodo, data=b"" if metodo == "POST" else None,
                                     headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read() or b"{}")
        return d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) else {}

    def slug(self):
        if self._slug is None and self.token:
            try:
                meu = str(self._pedir("/addons/self/info").get("slug") or "")
                self._slug = meu[: -len("correria")] + "navegia" if SLUG_RE.match(meu) else ""
            except (urllib.error.URLError, OSError, ValueError) as e:
                self.log("NavegIA: não consegui o nome do CorrerIA no Supervisor:", e)
                return ""
        return self._slug or ""

    def estado(self, forcar=False):
        """{"instalado", "estado" (started, stopped, startup…), "tela", "ligando", "erro"}; 5 segundos guardado."""
        agora = time.time()
        if not forcar and self._cache[1] is not None and agora - self._cache[0] < 5:
            return dict(self._cache[1], ligando=self.ligando, erro=self.erro)
        s = self.slug()
        out = {"instalado": False, "estado": "", "tela": "", "versao": ""}
        if s:
            try:
                d = self._pedir(f"/addons/{s}/info")
                tela = str(d.get("ingress_url") or "")
                out = {"instalado": d.get("version") is not None or bool(d.get("state")), "estado": str(d.get("state") or ""),
                       "tela": tela if TELA_RE.match(tela) else "", "versao": str(d.get("version") or "")}
            except urllib.error.HTTPError as e:  # 400 ou 404: não instalado
                if e.code not in (400, 404):
                    self.log("NavegIA: o Supervisor respondeu", e.code)
            except (urllib.error.URLError, OSError, ValueError) as e:
                self.log("NavegIA: o Supervisor não respondeu:", e)
        self._cache = (agora, out)
        return dict(out, ligando=self.ligando, erro=self.erro)

    def ligar(self):
        """Liga o NavegIA (numa linha à parte: o Supervisor só responde depois de ligar). A tela pergunta o estado até ficar started."""
        e = self.estado(forcar=True)
        if not e["instalado"]:
            raise ValueError("O NavegIA não está instalado.")
        if e["estado"] == "started" or self.ligando:
            return e
        with self.trava:
            self.ligando, self.erro = True, ""

        def vai():
            try:
                self._pedir(f"/addons/{self.slug()}/start", "POST", timeout=180)
            except urllib.error.HTTPError as x:
                self.erro = "O Home Assistant não deixou ligar o NavegIA." if x.code in (401, 403) else f"Não consegui ligar o NavegIA (erro {x.code})."
                self.log("NavegIA: não ligou:", x)
            except (urllib.error.URLError, OSError, ValueError) as x:
                self.erro = "Não consegui ligar o NavegIA."
                self.log("NavegIA: não ligou:", x)
            finally:
                self.ligando = False
                self._cache = (0.0, None)
        threading.Thread(target=vai, daemon=True).start()
        return dict(e, ligando=True, erro="")  # o erro da vez de antes já não vale
