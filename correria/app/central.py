"""1.131.0 (o dono: «o correria seja a central dessa configuração»): a central do CorrerIA. Os outros 7 apps usam as
chaves do Gemini e do Claude daqui sem nunca recebê-las: o CorrerIA publica share/correria/central.json (sem segredo: o
endereço e as rotas) e atende as rotas /api/central/* com a chave que cada app já grava no share/<app>/correria.json.

- POST /api/central/embeddings {textos, tipo} → {modelo, dim, vetores}: comparar pelo sentido (Gemini).
- POST /api/central/buscar {pergunta, instrucoes, formato} → {texto, dados?, fontes, modelo}: a busca com fonte (Gemini
  com a Busca do Google).
- POST /api/central/gerar {ia, task_name, instructions, structure?, anexos?} → {data, ia, modelo, uso}: o mesmo pedido do
  ai_task.generate_data, só que pelo Claude ou pelo Gemini daqui (os apps trocam só o caminho).
- POST /api/central/transcrever {audio} → {texto, modelo, uso}: o Falar dos apps pelo Gemini (1.164.0).

Cada pedido leva Authorization: Bearer <a chave do correria.json do app> (comparada em tempo constante) e X-App: <o id do
app>. 401: a chave não confere; 403: a chave «Os apps podem usar estas chaves» está desligada; 429 {espera}: o limite do
dia (gerar, buscar, transcrever) ou do minuto (embeddings) de cada app; 503 {erro}: sem a chave ou o provedor fora; 502 {erro}: o
provedor recusou ou respondeu fora do formato; 400 {erro}: o pedido. O contrato inteiro está no CONTRATO.md («Central do
CorrerIA (v1)»). Só biblioteca padrão."""
import base64
import binascii
import contextlib
import hmac
import json
import math
import os
import re
import threading
import time
from datetime import date, datetime, timedelta

import apps as A
import fala as F
import provedores as P

ROTAS = {"/api/central/embeddings": "embeddings", "/api/central/buscar": "buscar", "/api/central/gerar": "gerar",
         "/api/central/transcrever": "transcrever"}
FAMILIA = {k: nome for k, nome, _ in A.FAMILIA}
LIMITES_PADRAO = {"gerar": 200, "buscar": 30, "transcrever": 100, "embeddings": 600}  # por app e por dia; embeddings, textos por minuto
LIMITES_OPCOES = {"gerar": (50, 100, 200, 500, 1000), "buscar": (10, 30, 60, 100), "transcrever": (50, 100, 200, 300), "embeddings": (100, 300, 600, 1200)}
MAX_TEXTOS = 100
MAX_LETRAS = 2000
MAX_PERGUNTA = 2000
MAX_INSTRUCOES = 4000
MAX_INSTRUCTIONS = 200000  # o gerar: o pedido inteiro, como o do ai_task
IAS = {"correria.claude": ("claude", "Claude (pelo CorrerIA)"), "correria.gemini": ("gemini", "Gemini (pelo CorrerIA)")}
NOME_IA = {"claude": "Claude", "gemini": "Gemini"}
DIAS_CUSTO = 120


def limites(v):
    """Os limites guardados (o que não é uma das opções volta ao padrão)."""
    v = v if isinstance(v, dict) else {}
    return {k: v[k] if v.get(k) in LIMITES_OPCOES[k] else LIMITES_PADRAO[k] for k in LIMITES_PADRAO}


def _gravar_json(arq, d, modo=0o600):
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    tmp = f"{arq}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, modo), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.chmod(tmp, modo)
        os.replace(tmp, arq)
    except BaseException:
        with contextlib.suppress(OSError):  # 1.159.0: a que falha não deixa o temporário na pasta
            os.remove(tmp)
        raise


def _ler_json(arq):
    try:
        with open(arq, encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, dict) else {}
    except (OSError, ValueError):
        return {}


class Recusa(Exception):
    """Uma resposta de erro da central: o status e o corpo."""

    def __init__(self, status, corpo):
        super().__init__(corpo.get("erro") or status)
        self.status, self.corpo = status, corpo


def _erro(status, msg, **extra):
    return Recusa(status, dict({"erro": msg}, **extra))


def tarefa(app, nome):
    """1.152.0 (o dono, das linhas Perguntas à IA e Conversa do custo: "não ficou claro a diferença, conversa é conversar, e
    pergunta à IA não é conversar também?"): o que o app pediu, do task_name que ele manda ("GerencIA: ler holerite" → "ler
    holerite"), para o Uso da IA dizer o que gasta. Sem o nome do app, sem o site ou o serviço do fim ("ofertas de x.com" e
    "promoções do Banco Azul" → "ofertas", "promoções"), em minúsculas, só letras, números e espaços, até 40 letras. Sem nome
    (ou só o nome do app): vazio, e a linha fica com o nome de sempre."""
    t = re.sub(r"^[^:·]{1,30}[:·]\s*", "", str(nome or "")).strip()
    m = re.match(r"(.+?)\s+(?:de|da|do|das|dos|na|no|em)\s+(\S.*)$", t)
    if m and ("." in m.group(2) or m.group(2)[:1].isupper()):
        t = m.group(1)
    t = " ".join(re.sub(r"[\W_]+", " ", t.lower()).split())[:40].strip()
    return "" if t.replace(" ", "") in (str(app).lower(), "") else t

class Central:
    def __init__(self, arq, share_dir, log=print, registrar=None, agora=time.time):
        """arq: /data/central.json (as contas do dia de cada app e quando cada um usou); registrar(tipo, modelo, uso,
        segundos, erro): o Uso da IA."""
        self.arq, self.share_dir, self.log, self.agora = arq, share_dir, log, agora
        self.registrar = registrar or (lambda *a, **k: None)
        self.trava = threading.Lock()
        self.minuto = {}  # app -> [(quando, textos)] dos embeddings do último minuto

    # ---------------------------------------------------------------- o central.json
    @property
    def arq_publico(self):
        return os.path.join(self.share_dir, "correria", "central.json")

    @staticmethod
    def info(cfg, url, ip_url):
        """O que vai no central.json (nenhum segredo). Desligada, só versao, url e ip_url; sem a chave do Gemini, sem
        embeddings nem buscar; em ia, só os provedores com chave."""
        out = {"versao": 1, "url": url, "ip_url": ip_url}
        if not cfg.get("central_apps"):
            return out
        if cfg.get("gemini_chave"):
            out["embeddings"] = {"modelo": P.VETOR_MODELO, "dim": P.DIM, "rota": "/api/central/embeddings"}
            out["transcrever"] = {"id": F.GEMINI, "nome": IAS[F.GEMINI][1], "modelo": P.FALA_MODELO, "rota": "/api/central/transcrever"}
        # 1.138.0: a busca com fonte pelo Claude ou pelo Gemini (ia: os que têm chave); o modelo é o de quando o app não diz qual
        busca = [i for i, (prov, _) in IAS.items() if cfg.get(f"{prov}_chave")]
        if busca:
            prov = "gemini" if cfg.get("gemini_chave") else "claude"
            out["buscar"] = {"modelo": cfg.get(f"{prov}_modelo") or (P.GEMINI_PADRAO if prov == "gemini" else P.CLAUDE_PADRAO),
                             "rota": "/api/central/buscar", "ia": busca}
        ias = [{"id": i, "nome": nome, "modelo": cfg.get(f"{prov}_modelo") or ""} for i, (prov, nome) in IAS.items() if cfg.get(f"{prov}_chave")]
        if ias:
            out["gerar"] = {"rota": "/api/central/gerar", "pesquisar": True}  # 1.138.0: aceita o pesquisar
            out["ia"] = ias
        return out

    def publicar(self, cfg, url, ip_url):
        """Grava o central.json (de uma vez: o temporário e o replace); sem chave nenhuma, tira o arquivo."""
        arq = self.arq_publico
        try:
            if not (cfg.get("gemini_chave") or cfg.get("claude_chave")):
                if os.path.exists(arq):
                    os.remove(arq)
                return None
            d = dict(self.info(cfg, url, ip_url), gravado_em=datetime.now().astimezone().isoformat(timespec="seconds"))
            _gravar_json(arq, d, 0o644)
            return d
        except OSError as e:
            self.log("Central: não consegui gravar o central.json:", e)
            return None

    # ---------------------------------------------------------------- quem chama
    def chave_do_app(self, app):
        d = _ler_json(os.path.join(self.share_dir, app, A.ARQUIVO))
        return str(d.get("chave") or "") if str(d.get("app") or app).lower() == app else ""

    def _quem(self, cab):
        app = str(cab.get("X-App") or "").strip().lower()
        dada = re.sub(r"^Bearer\s+", "", str(cab.get("Authorization") or "").strip())
        esperada = self.chave_do_app(app) if app in FAMILIA else ""
        # sempre a comparação inteira (o tempo não diz o quanto da chave acertou)
        if not (hmac.compare_digest(dada.encode(), (esperada or "-").encode()) and esperada and dada):
            raise _erro(401, "A chave não confere: ligue de novo a integração com o CorrerIA no app.")
        return app

    # ---------------------------------------------------------------- os limites
    def _estado(self):
        d = _ler_json(self.arq)
        hoje = date.fromtimestamp(self.agora()).isoformat()
        dia = d.get("dia") if isinstance(d.get("dia"), dict) and d["dia"].get("data") == hoje else {"data": hoje, "contas": {}}
        return {"dia": dia, "usado": d.get("usado") if isinstance(d.get("usado"), dict) else {}}

    def _reservar(self, app, servico, n, lim):
        agora = self.agora()
        with self.trava:
            if servico == "embeddings":
                janela = [(t, k) for t, k in self.minuto.get(app, []) if agora - t < 60]
                if sum(k for _, k in janela) + n > lim["embeddings"]:
                    espera = max(1, math.ceil(janela[0][0] + 60 - agora)) if janela else 60
                    raise _erro(429, f"O limite de {lim['embeddings']} textos por minuto deste app acabou.", espera=espera)
                self.minuto[app] = janela + [(agora, n)]
            e = self._estado()
            contas = e["dia"]["contas"].setdefault(app, {})
            if servico != "embeddings" and contas.get(servico, 0) + 1 > lim[servico]:
                fim = datetime.combine(date.fromtimestamp(agora) + timedelta(days=1), datetime.min.time()).timestamp()
                raise _erro(429, f"O limite de {lim[servico]} pedidos por dia deste app acabou.", espera=max(1, math.ceil(fim - agora)))
            contas[servico] = contas.get(servico, 0) + (n if servico == "embeddings" else 1)
            e["usado"].setdefault(app, {})[servico] = datetime.fromtimestamp(agora).astimezone().isoformat(timespec="seconds")
            try:
                _gravar_json(self.arq, e)
            except OSError as erro:
                self.log("Central: não consegui guardar as contas:", erro)

    def usado(self):
        """Quem usou a central e quando: [{app, nome, servico, quando, hoje}], o mais recente primeiro."""
        e = self._estado()
        out = [{"app": a, "nome": FAMILIA.get(a, a), "servico": s, "quando": q, "hoje": (e["dia"]["contas"].get(a) or {}).get(s, 0)}
               for a, srv in e["usado"].items() if a in FAMILIA and isinstance(srv, dict) for s, q in srv.items() if s in LIMITES_PADRAO]
        return sorted(out, key=lambda x: str(x["quando"]), reverse=True)

    # ---------------------------------------------------------------- as rotas
    def atender(self, rota, cab, corpo, cfg):
        """(status, corpo) de um pedido a /api/central/*; cfg: as chaves, os modelos, central_apps e central_limites."""
        try:
            servico = ROTAS.get(rota)
            if not servico:
                raise _erro(404, "Não achei.")
            app = self._quem(cab)
            if not cfg.get("central_apps"):
                raise _erro(403, "A central está desligada no CorrerIA (Configurações › Integrações › Chaves para os apps).")
            if not isinstance(corpo, dict):
                raise _erro(400, "Pedido inválido.")
            try:
                pedido = getattr(self, "_conferir_" + servico)(corpo)
            except ValueError as e:
                raise _erro(400, str(e)) from None
            return 200, getattr(self, "_" + servico)(app, pedido, cfg)
        except Recusa as r:
            return r.status, r.corpo

    def _chamar(self, app, tipo, modelo, n, servico, cfg, fazer):
        """Confere o limite, chama o provedor e conta no Uso da IA; os erros do provedor viram as respostas da central."""
        self._reservar(app, servico, n, limites(cfg.get("central_limites")))
        comeco = self.agora()
        try:
            out, uso = fazer()
        except P.ErroProvedor as e:
            self.registrar(tipo, e.uso.get("modelo") or modelo, e.uso, self.agora() - comeco, e.tecnico)
            raise _erro(e.status if e.status in (400, 429, 502) else 503, str(e), **({"espera": e.espera or 60} if e.status == 429 else {})) from None
        self.registrar(tipo, uso.get("modelo") or modelo, uso, self.agora() - comeco, None)  # 1.159.0: o que respondeu
        return out

    # embeddings
    @staticmethod
    def _conferir_embeddings(c):
        textos, tipo = c.get("textos"), c.get("tipo") or "SEMANTIC_SIMILARITY"
        if tipo not in P.TIPOS_VETOR:
            raise ValueError("tipo: " + ", ".join(P.TIPOS_VETOR) + ".")
        if not isinstance(textos, list) or not 1 <= len(textos) <= MAX_TEXTOS:
            raise ValueError(f"textos: uma lista de 1 a {MAX_TEXTOS} textos.")
        if any(not isinstance(t, str) or not t.strip() or len(t) > MAX_LETRAS for t in textos):
            raise ValueError(f"textos: cada um com 1 a {MAX_LETRAS} letras.")
        return {"textos": [P.limpar(t) for t in textos], "tipo": tipo}

    def _embeddings(self, app, p, cfg):
        if not cfg.get("gemini_chave"):
            raise _erro(503, "O CorrerIA está sem a chave do Gemini.")

        def fazer():
            vs = P.vetores(cfg["gemini_chave"], p["textos"], p["tipo"])
            return vs, {"entrada": math.ceil(sum(len(t) for t in p["textos"]) / 4)}
        vs = self._chamar(app, f"sentido:{app}", P.VETOR_MODELO, len(p["textos"]), "embeddings", cfg, fazer)
        return {"modelo": P.VETOR_MODELO, "dim": P.DIM, "vetores": vs}

    # buscar
    @staticmethod
    def _conferir_buscar(c):
        perg, instr, formato = c.get("pergunta"), c.get("instrucoes") or "", c.get("formato") or "texto"
        if not isinstance(perg, str) or not perg.strip() or len(perg) > MAX_PERGUNTA:
            raise ValueError(f"pergunta: de 1 a {MAX_PERGUNTA} letras.")
        if not isinstance(instr, str) or len(instr) > MAX_INSTRUCOES:
            raise ValueError(f"instrucoes: até {MAX_INSTRUCOES} letras.")
        if formato not in ("texto", "json"):
            raise ValueError("formato: texto ou json.")
        perg = P.limpar(perg)
        if P.sobra(perg):  # vai para a Busca do Google: com um IMEI, um número de série ou um telefone, não vai
            raise ValueError("A pergunta tem um IMEI, um número de série ou um telefone: tire e mande de novo.")
        ia = c.get("ia")  # 1.138.0: o Claude ou o Gemini; sem ia, o de antes (o Gemini, ou o Claude quando só ele tem chave)
        if ia is not None and ia not in IAS:
            raise ValueError("ia: " + " ou ".join(IAS) + ".")
        return {"pergunta": perg, "instrucoes": P.limpar(instr), "formato": formato, "ia": ia}

    def _buscar(self, app, p, cfg):
        prov = IAS[p["ia"]][0] if p["ia"] else ("gemini" if cfg.get("gemini_chave") or not cfg.get("claude_chave") else "claude")
        chave = cfg.get(f"{prov}_chave")
        if not chave:
            raise _erro(503, f"O CorrerIA está sem a chave do {NOME_IA[prov]}.")
        modelo = cfg.get(f"{prov}_modelo") or (P.CLAUDE_PADRAO if prov == "claude" else P.GEMINI_PADRAO)
        busca = P.buscar_claude if prov == "claude" else P.buscar

        def fazer():
            r = busca(chave, modelo, p["pergunta"], p["instrucoes"], p["formato"])
            return r, r.pop("uso")
        # 1.151.0: com a IA no nome, para o Agrupar por IA do Uso da IA
        return self._chamar(app, f"busca:{app}:{prov}", modelo, 1, "buscar", cfg, fazer)

    # transcrever (1.164.0): o áudio do Falar de um app, como o Assist manda (PCM de 16 kHz, 16 bits, mono), em base64
    @staticmethod
    def _conferir_transcrever(c):
        try:
            pcm = base64.b64decode(c["audio"], validate=True)
        except (KeyError, TypeError, ValueError, binascii.Error):
            raise ValueError("audio: o som em base64 (PCM de 16 kHz, 16 bits, mono).") from None
        if not F.PCM_MIN <= len(pcm) <= F.PCM_MAX:
            raise ValueError("audio: de 0,4 segundo a 2 minutos.")
        return {"audio": pcm}

    def _transcrever(self, app, p, cfg):
        if not cfg.get("gemini_chave"):
            raise _erro(503, "O CorrerIA está sem a chave do Gemini.")
        usado = {}

        def fazer():
            texto, usado["uso"] = P.transcrever(cfg["gemini_chave"], p["audio"])
            return texto, usado["uso"]
        texto = self._chamar(app, f"fala:{app}:gemini", P.FALA_MODELO, 1, "transcrever", cfg, fazer)
        return {"texto": texto, "modelo": P.FALA_MODELO, "uso": self._uso(P.FALA_MODELO, usado["uso"])}

    @staticmethod
    def _uso(modelo, u):
        """O uso de um pedido, como o app recebe: os tokens e o custo estimado."""
        usd, sem_preco = P.conta(modelo, u)
        return {"entrada": u.get("entrada", 0) + u.get("cache_lida", 0) + u.get("cache_gravada", 0), "saida": u.get("saida", 0),
                "custo_usd": usd,
                # 1.141.0 (o dono, sobre a nota do custo nos outros apps: «Pode colocar o mês»): o mês da tabela de preços
                "precos_de": P.PRECOS_DE,
                # 1.159.0: um modelo que a tabela ainda não tem: o custo_usd não conta tudo
                **({"sem_preco": True} if sem_preco else {})}

    # gerar
    @staticmethod
    def _conferir_gerar(c):
        if c.get("ia") not in IAS:
            raise ValueError("ia: " + " ou ".join(IAS) + ".")
        instr = c.get("instructions")
        if not isinstance(instr, str) or not instr.strip() or len(instr) > MAX_INSTRUCTIONS:
            raise ValueError(f"instructions: de 1 a {MAX_INSTRUCTIONS} letras.")
        estrutura = c.get("structure")
        if estrutura not in (None, {}):
            P.esquema(estrutura)  # confere (ValueError: 400)
        # 1.138.0 (o dono: "no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?"): a
        # IA de pesquisar dos apps, com a busca na web (Claude) ou a Busca do Google (Gemini); sem anexos
        pesquisar = c.get("pesquisar") is True
        anexos = P.conferir_anexos(c.get("anexos"))
        if pesquisar and anexos:
            raise ValueError("anexos: não vão junto com pesquisar.")
        return {"ia": c["ia"], "task_name": str(c.get("task_name") or "")[:100], "instructions": P.limpar(instr),
                "structure": estrutura or None, "anexos": anexos, "pesquisar": pesquisar}

    def _gerar(self, app, p, cfg):  # noqa: C901
        prov = IAS[p["ia"]][0]
        chave, modelo = cfg.get(f"{prov}_chave"), cfg.get(f"{prov}_modelo") or (P.CLAUDE_PADRAO if prov == "claude" else P.GEMINI_PADRAO)
        if not chave:
            raise _erro(503, f"O CorrerIA está sem a chave do {NOME_IA[prov]}.")
        usado = {}

        def fazer():
            if prov == "claude":
                dados, uso, usado["modelo"] = P.gerar_claude(chave, modelo, p["instructions"], p["structure"], p["anexos"], pesquisar=p["pesquisar"])
            elif p["pesquisar"]:
                dados, uso = P.pesquisar_gemini(chave, modelo, p["instructions"], p["structure"])
            else:
                dados, uso = P.gerar_gemini(chave, modelo, p["instructions"], p["structure"], p["anexos"])
            usado["uso"] = uso
            return dados, uso
        t = tarefa(app, p["task_name"])
        dados = self._chamar(app, f"direta:{app}:{prov}" + (f":{t}" if t else ""), modelo, 1, "gerar", cfg, fazer)
        quem = usado.get("modelo") or modelo
        return {"data": dados, "ia": p["ia"], "modelo": quem, "uso": self._uso(quem, usado["uso"])}


class Custos:
    """O custo estimado das chamadas diretas (o Claude e o Gemini daqui, a central dos apps e, depois, a Conversa), em
    /data/custo_ia.json: por dia e por tipo, os tokens (entrada, saída, cache lido e gravado), as buscas e os US$. 1.159.0: e os
    modelos que responderam sem estar na tabela de preços (sem_preco): os tokens deles contam, o custo não."""
    CAMPOS = ("chamadas", "entrada", "saida", "cache_lida", "cache_gravada", "buscas")

    def __init__(self, arq):
        self.arq, self.trava = arq, threading.Lock()

    def registrar(self, tipo, modelo, uso, agora=None):
        agora = agora or datetime.now()
        usd, sem_preco = P.conta(modelo, uso, agora.date())
        with self.trava:
            d = _ler_json(self.arq)
            dias = d.get("dias") if isinstance(d.get("dias"), dict) else {}
            t = dias.setdefault(agora.date().isoformat(), {}).setdefault(str(tipo)[:60], {})
            for k in self.CAMPOS:
                t[k] = int(t.get(k) or 0) + (1 if k == "chamadas" else int((uso or {}).get(k) or 0))
            t["usd"] = round(float(t.get("usd") or 0) + usd, 6)
            if sem_preco:
                t["sem_preco"] = sorted({*(t.get("sem_preco") or []), *sem_preco})
            ia = next((p for p in ("claude", "gemini") if str(modelo or "").lower().startswith(p)), "")
            if ia:  # 1.151.0: a IA de cada tipo (o Agrupar por IA do Uso da IA)
                t["ia"] = ia
            for velho in sorted(dias)[:-DIAS_CUSTO]:
                del dias[velho]
            _gravar_json(self.arq, {"dias": dias})
        return usd

    def resumo(self, hoje=None):
        """{hoje, semana, mes: US$; tipos: [{tipo, chamadas, entrada, saida, cache_lida, cache_gravada, buscas, usd, ia?}] do mês;
        sem_preco: os ids dos modelos do mês que não estão na tabela}."""
        hoje = hoje or date.today()
        dias = _ler_json(self.arq).get("dias") or {}
        soma = lambda ks: round(sum(float(t.get("usd") or 0) for k in ks for t in (dias.get(k) or {}).values() if isinstance(t, dict)), 4)
        semana = [(hoje - timedelta(days=i)).isoformat() for i in range(7)]
        mes = [k for k in dias if k[:7] == hoje.isoformat()[:7]]
        tipos, sem_preco = {}, set()
        for k in mes:
            for tipo, t in (dias.get(k) or {}).items():
                if isinstance(t, dict):
                    x = tipos.setdefault(tipo, dict({c: 0 for c in self.CAMPOS}, tipo=tipo, usd=0.0))
                    for c in self.CAMPOS:
                        x[c] += int(t.get(c) or 0)
                    x["usd"] = round(x["usd"] + float(t.get("usd") or 0), 4)
                    if t.get("ia") in ("claude", "gemini"):
                        x["ia"] = t["ia"]
                    sem_preco.update(t.get("sem_preco") or [])
        # 1.152.0: o custo de cada dia do mês até hoje (o Custo por dia do cartão Uso da IA nos Gráficos)
        return {"hoje": soma([hoje.isoformat()]), "semana": soma(semana), "mes": soma(mes), "precos_de": P.PRECOS_DE, "sem_preco": sorted(sem_preco),
                "tipos": sorted(tipos.values(), key=lambda x: -x["usd"])}
