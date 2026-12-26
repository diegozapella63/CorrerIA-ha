"""1.169.0: as listas da casa em planilhas do Google e os textos em documentos, com a conta do Google da casa (google_conta.py).

Cada lista escolhida é uma planilha, sempre a mesma: ela é atualizada, o link não muda, e dá para compartilhar uma sem mostrar as
outras. As linhas vêm inteiras das ferramentas dos apps (planilhas_ler.py); sem alguma linha, nada é gravado. A gravação é um
spreadsheets.batchUpdate só, que o Google faz inteiro ou não faz: a primeira linha com os títulos, em negrito e presa, as datas como
data, o dinheiro como número em R$, os textos como texto (um nome que começa com = nunca vira fórmula), e as linhas que sobraram da vez
anterior saem. Só mexe nas abas dele, achadas pelo número de cada uma (o sheetId): a pessoa pode mudar o nome, a largura e a ordem,
e as abas dela ficam. O Resumo do mês (um documento por mês) e os blocos do MemorIA (um por bloco) viram documentos do Google.

As escolhas (as listas, os documentos, de quanto em quanto tempo) ficam em /data/planilhas.json, que entra no backup. O id de cada
arquivo, a última vez e o erro ficam em /data/planilhas_estado.json, fora dele. Cada arquivo leva no Drive uma marca que só o
CorrerIA vê (appProperties: o código desta casa e a lista): antes de criar, ele procura a marca, e uma criação que caiu no meio, ou
um backup trazido para outro computador, segue na mesma planilha.

Na hora marcada, o laço do servidor põe todas na fila; a rede, o 429 e o Google fora do ar tentam de novo sozinhos, cada vez mais
espaçados; o resto espera a próxima volta ou o Atualizar agora. Um login que venceu para tudo até a pessoa entrar de novo. Só
biblioteca padrão."""
import hashlib
import json
import os
import re
import secrets
import threading
import time
import unicodedata
import urllib.parse
from datetime import date, datetime, timedelta

import apps
import documentos
import notebook
import planilhas_ler as L
from google_conta import ErroGoogle
from planilhas_ler import ErroLista

SHEETS = "https://sheets.googleapis.com/v4/spreadsheets"
DRIVE = "https://www.googleapis.com/drive/v3/files"
SUBIR = "https://www.googleapis.com/upload/drive/v3/files"
PLANILHA, DOCUMENTO = "application/vnd.google-apps.spreadsheet", "application/vnd.google-apps.document"
ENDERECO = {PLANILHA: "https://docs.google.com/spreadsheets/d/{}/edit", DOCUMENTO: "https://docs.google.com/document/d/{}/edit"}
FORMATOS = {L.DATA: {"type": "DATE", "pattern": "dd/mm/yyyy"}, L.HORA: {"type": "TIME", "pattern": "hh:mm"},
            L.REAIS: {"type": "CURRENCY", "pattern": '"R$" #,##0.00'}}
ZERO = date(1899, 12, 30)  # o dia 0 das datas do Google Planilhas
ESPERAS = (5, 15, 30, 60)  # os minutos até tentar de novo, a cada falha de agora
CADA_MAX = 365
HORA_RE = re.compile(r"^([01]\d|2[0-3]):(00|30)$")
FUSO_RE = re.compile(r"^[A-Za-z]+(?:/[A-Za-z0-9_+-]+)+$")
MAX_BLOCOS = 50
MAX_BYTES = 5_000_000  # o envio de um documento vai até 5 MB
AVISO_NOVA = 7 * 86400  # por quantos dias a tela diz que criou outra no lugar da apagada
DO_MEMORIA = ("resumo", "ler_bloco", "ler_folha")


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").split())


# ---------------------------------------------------------------- os pedidos da planilha
def celula(v, tipo):
    """O valor de uma célula. O texto vai sempre como texto (stringValue): o Google nunca lê uma fórmula nele."""
    if v is None or v == "":
        return {}
    if isinstance(v, date):
        return {"userEnteredValue": {"numberValue": (v - ZERO).days}}
    if isinstance(v, (int, float)):
        return {"userEnteredValue": {"numberValue": v / 1440 if tipo == L.HORA else v}}
    return {"userEnteredValue": {"stringValue": v}}


def _livre(titulo, usados):
    """Um nome de aba que ninguém usa: se a pessoa já tem uma «Tarefas» dela, a daqui fica «Tarefas (CorrerIA)»."""
    nome, n = titulo, 1
    while nome.lower() in usados:  # para o Google, «tarefas» e «Tarefas» são o mesmo nome
        nome, n = f"{titulo} (CorrerIA{'' if n == 1 else f' {n}'})", n + 1
    usados.add(nome.lower())
    return nome


def montar(abas, folhas, fuso=""):
    """Os pedidos do batchUpdate que deixam as abas daqui iguais às lidas. folhas: as propriedades das abas que a planilha tem agora.
    O ano mais novo fica na frente, de janeiro a dezembro; uma aba sem linhas só é criada se for a de sempre (a do mês de hoje)."""
    existem = {p.get("sheetId"): p for p in folhas}
    ordem = [p.get("sheetId") for p in sorted(folhas, key=lambda p: p.get("index") or 0)]
    usados = {str(p.get("title") or "").lower() for p in folhas}
    nova = ordem == [0]  # a planilha recém-criada, só com a aba vazia que o Google põe
    out = []
    if nova:
        out.append({"updateSpreadsheetProperties": {"properties": {"locale": "pt_BR", **({"timeZone": fuso} if fuso else {})},
                                                    "fields": "locale,timeZone" if fuso else "locale"}})
    antes, vao = None, []
    for a in sorted(abas, key=lambda a: (-(a.id // 100), a.id)):
        n, cols = len(a.linhas), len(a.colunas)
        if a.id in existem:
            g = existem[a.id].get("gridProperties") or {}
            altura = max(int(g.get("rowCount") or 0), n + 1, 2)
            out.append({"updateSheetProperties": {
                "properties": {"sheetId": a.id, "gridProperties": {"rowCount": altura, "columnCount": max(int(g.get("columnCount") or 0), cols), "frozenRowCount": 1}},
                "fields": "gridProperties(rowCount,columnCount,frozenRowCount)"}})
        elif n or a.sempre:
            onde, altura = ordem.index(antes) + 1 if antes is not None else 0, max(n + 1, 2)
            ordem.insert(onde, a.id)
            out.append({"addSheet": {"properties": {"sheetId": a.id, "title": _livre(a.titulo, usados), "index": onde,
                                                    "gridProperties": {"rowCount": altura, "columnCount": cols, "frozenRowCount": 1}}}})
            out += [{"updateDimensionProperties": {"range": {"sheetId": a.id, "dimension": "COLUMNS", "startIndex": j, "endIndex": j + 1},
                                                   "properties": {"pixelSize": larg}, "fields": "pixelSize"}} for j, (_, _, larg) in enumerate(a.colunas)]
        else:
            continue
        antes = a.id
        vao.append((a, altura))
    if nova and vao:
        out.append({"deleteSheet": {"sheetId": 0}})
    for a, altura in vao:
        n, cols = len(a.linhas), len(a.colunas)
        out.append({"updateCells": {"start": {"sheetId": a.id, "rowIndex": 0, "columnIndex": 0}, "fields": "userEnteredValue,userEnteredFormat.textFormat.bold",
                                    "rows": [{"values": [{"userEnteredValue": {"stringValue": t}, "userEnteredFormat": {"textFormat": {"bold": True}}} for t, _, _ in a.colunas]}]}})
        if n:
            out.append({"updateCells": {"start": {"sheetId": a.id, "rowIndex": 1, "columnIndex": 0}, "fields": "userEnteredValue",
                                        "rows": [{"values": [celula(v, c[1]) for v, c in zip(linha, a.colunas)]} for linha in a.linhas]}})
        if altura > n + 1:  # o que sobrou da vez anterior
            out.append({"updateCells": {"range": {"sheetId": a.id, "startRowIndex": n + 1, "endRowIndex": altura, "startColumnIndex": 0, "endColumnIndex": cols},
                                        "fields": "userEnteredValue"}})
        out += [{"repeatCell": {"range": {"sheetId": a.id, "startRowIndex": 1, "startColumnIndex": j, "endColumnIndex": j + 1},
                                "cell": {"userEnteredFormat": {"numberFormat": FORMATOS[tipo]}}, "fields": "userEnteredFormat.numberFormat"}}
                for j, (_, tipo, _) in enumerate(a.colunas) if tipo in FORMATOS]
    return out


class Planilhas:
    def __init__(self, conta, estado_arq, ler, gravar, dos_apps, log=print, ligado=None, resumo=None, agora=time.time, fuso="", sheets=SHEETS, drive=DRIVE,
                 subir=SUBIR, fundo=None):
        self.conta, self.estado_arq, self.log = conta, estado_arq, log
        self._ler, self._gravar = ler, gravar  # as escolhas, pelo servidor (o planilhas.json entra no backup)
        self.apps = dos_apps  # uma função: o apps.Apps de agora
        self.ligado = ligado or (lambda: True)
        self.resumo = resumo or (lambda agora: "")  # o texto do Resumo do mês, em Markdown
        self.agora = agora
        self.fuso = fuso if FUSO_RE.match(str(fuso or "")) else ""
        self.sheets, self.drive, self.subir = sheets, drive, subir
        self.fundo = fundo or (lambda f: threading.Thread(target=f, daemon=True).start())
        self.trava, self.vez = threading.RLock(), threading.Lock()  # vez: uma atualização por vez
        self.fazendo = ""  # a chave da que está sendo atualizada agora

    # ---- as escolhas
    def escolhas(self):
        d = self._ler()
        cada, blocos = d.get("cada"), d.get("blocos") if isinstance(d.get("blocos"), list) else []
        return {"casa": str(d.get("casa") or ""), "listas": [x.id for x in L.LISTAS if x.id in (d.get("listas") or [])], "resumo": d.get("resumo") is True,
                "blocos": [{"id": str(b["id"]), "nome": str(b.get("nome") or "Bloco")} for b in blocos if isinstance(b, dict) and b.get("id")][:MAX_BLOCOS],
                "cada": cada if isinstance(cada, int) and not isinstance(cada, bool) and 0 <= cada <= CADA_MAX else 1,
                "hora": d["hora"] if HORA_RE.match(str(d.get("hora") or "")) else "06:00"}

    def _guardar(self, e):
        e["casa"] = e["casa"] or secrets.token_hex(4)
        self._gravar(e)

    def chaves(self, e=None):
        e = e or self.escolhas()
        return e["listas"] + (["resumo"] if e["resumo"] else []) + [f"bloco:{b['id']}" for b in e["blocos"]]

    def escolher(self, chave, on, nome=""):
        """Marca ou desmarca uma lista, o Resumo do mês ou um bloco. Marcada, a planilha já é criada; desmarcada, ela fica no Drive."""
        chave = str(chave or "")
        with self.trava:
            e = self.escolhas()
            if chave in L.POR_ID:
                e["listas"] = [x.id for x in L.LISTAS if (x.id in e["listas"] and x.id != chave) or (on and x.id == chave)]
            elif chave == "resumo":
                e["resumo"] = bool(on)
            elif re.fullmatch(r"bloco:.{1,80}", chave):
                bid = chave[6:]
                e["blocos"] = [b for b in e["blocos"] if b["id"] != bid]
                if on:
                    if len(e["blocos"]) >= MAX_BLOCOS:
                        raise ValueError(f"Dá para escolher até {MAX_BLOCOS} blocos.")
                    e["blocos"].append({"id": bid, "nome": " ".join(str(nome or "").split())[:120] or "Bloco"})
            else:
                raise ValueError("Lista desconhecida.")
            self._guardar(e)
        if on:
            self.pedir([chave])
        else:
            self._mudar_item(chave, pendente=False, erro="", link=None)

    def quando(self, corpo):
        """De quanto em quanto tempo (cada: 0 é só quando a pessoa pedir) e a hora."""
        with self.trava:
            e = self.escolhas()
            if "cada" in corpo:
                v = corpo["cada"]
                if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= CADA_MAX:
                    raise ValueError(f"Escolha de 1 a {CADA_MAX} dias.")
                e["cada"] = v
            if "hora" in corpo:
                if not HORA_RE.match(str(corpo["hora"] or "")):
                    raise ValueError("O horário vale de meia em meia hora (07:00, 07:30…).")
                e["hora"] = corpo["hora"]
            self._guardar(e)

    # ---- o estado (o id de cada arquivo, a última vez, o erro, a fila)
    def estado(self):
        """O de agora. O de outra conta do Google, ou de outra casa (um backup importado), não vale: recomeça, e os arquivos são achados
        pela marca."""
        try:
            with open(self.estado_arq, encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        conta, casa = self.conta.quem(), self.escolhas()["casa"]
        if not isinstance(d, dict) or d.get("conta") != conta or d.get("casa") != casa or not isinstance(d.get("itens"), dict):
            d = {"conta": conta, "casa": casa, "itens": {}}
        return d

    def _gravar_estado(self, d):
        notebook.gravar_so_dono(self.estado_arq, json.dumps(d, ensure_ascii=False))

    def esquecer(self):
        """O id, a última vez e a fila (o Começar do zero). Os arquivos continuam no Drive."""
        with self.trava:
            try:
                os.remove(self.estado_arq)
            except OSError:
                pass

    def _item(self, chave):
        return dict(self.estado()["itens"].get(chave) or {})

    def _mudar_item(self, chave, **k):
        with self.trava:
            d = self.estado()
            it = d["itens"].setdefault(chave, {})
            it.update(k)
            for x in [x for x, v in it.items() if v in (None, "", False)]:
                it.pop(x)
            self._gravar_estado(d)

    # ---- a fila
    def pedir(self, chaves=None):
        """Põe na fila, sem espera (sem chaves, todas as escolhidas), e começa já."""
        escolhidas = self.chaves()
        for c in escolhidas if chaves is None else [c for c in chaves if c in escolhidas]:
            self._mudar_item(c, pendente=True, pedida=True, tentar=0, vezes=0, erro="", link=None)
        if self.ligado() and self.conta.conectado():
            self.fundo(self.rodar_fila)

    def _proxima_da_fila(self):
        itens, agora = self.estado()["itens"], self.agora()
        return next((c for c in self.chaves() if (itens.get(c) or {}).get("pendente") and (itens[c].get("tentar") or 0) <= agora), "")

    def rodar_fila(self):
        """As que esperam, uma de cada vez. Quem chega com outra rodada no meio sai: a de agora pega o que entrou."""
        if not self.vez.acquire(blocking=False):
            return
        try:
            while self.ligado() and self.conta.conectado() and (chave := self._proxima_da_fila()):
                self._uma(chave)
        finally:
            self.vez.release()

    def _na_hora(self, agora):
        """Chegou a hora marcada: todas na fila. O Resumo do mês, só se o do mês passado não foi feito."""
        e = self.escolhas()
        if not e["cada"]:
            return
        with self.trava:
            st, hoje = self.estado(), agora.date()
            passou = f"{agora:%H:%M}" >= e["hora"]
            volta = _dia_iso(st.get("volta"))
            if volta and volta <= hoje:
                if not passou or (hoje - volta).days < e["cada"]:
                    return
                for c in self.chaves(e):
                    it = st["itens"].setdefault(c, {})
                    if c != "resumo" or it.get("mes") != self._mes(agora):
                        it.update(pendente=True, tentar=0, vezes=0)
                volta = hoje
            else:  # a primeira vez: as que a pessoa marcou já foram feitas na hora
                volta = hoje if passou else hoje - timedelta(days=e["cada"])
            st["volta"] = volta.isoformat()
            self._gravar_estado(st)

    def rodada(self):
        """De minuto em minuto, pelo laço do servidor."""
        if self.ligado() and self.conta.conectado() and self.chaves():
            self._na_hora(datetime.fromtimestamp(self.agora()))
            self.rodar_fila()

    def proxima(self, e, st):
        """Quando é a próxima volta (AAAA-MM-DDTHH:MM), ou vazio com o Só quando eu pedir."""
        if not e["cada"]:
            return ""
        agora = datetime.fromtimestamp(self.agora())
        hoje, volta, cada = agora.date(), _dia_iso(st.get("volta")), timedelta(days=e["cada"])
        dia = max(volta + cada, hoje) if volta else hoje + cada if f"{agora:%H:%M}" >= e["hora"] else hoje
        return f"{dia.isoformat()}T{e['hora']}"

    # ---- uma atualização
    def _uma(self, chave):
        """Atualiza uma, e guarda como foi. Devolve o erro, ou None."""
        self.fazendo = chave
        try:
            r = self._fazer(chave)
        except (ErroGoogle, ErroLista) as e:
            self._falhou(chave, e)
            return e
        except Exception as e:  # noqa: BLE001 (um jeito que ninguém previu: conta no registro e tenta de novo mais tarde)
            self.log(f"Conta do Google: {self.nome(chave)}: {type(e).__name__}: {e}")
            erro = ErroLista("Não consegui atualizar agora.", depois=True)
            self._falhou(chave, erro)
            return erro
        finally:
            self.fazendo = ""
        self._mudar_item(chave, em=int(self.agora()), pendente=False, pedida=False, tentar=0, vezes=0, erro="", link=None, **r)
        self.log(f"Conta do Google: {self.nome(chave)} em dia.")
        return None

    @staticmethod
    def _frase(chave, e):
        """1.169.0: o erro na linha da lista, com o próximo passo de quem não tenta de novo sozinho."""
        isto = "o bloco" if chave.startswith("bloco:") else "a lista" if chave in L.POR_ID else "o Resumo do mês"
        return f"{e} {(getattr(e, 'passo', '') or '').format(isto=isto)}".strip()

    def _falhou(self, chave, e):
        self.log(f"Conta do Google: {self.nome(chave)}: {e}")
        if getattr(e, "login", False):
            return  # fica na fila: quando a pessoa entrar de novo, ela vai
        vezes = (self._item(chave).get("vezes") or 0) + 1 if e.depois else 0
        self._mudar_item(chave, erro=self._frase(chave, e), link=list(getattr(e, "link", None) or []) or None, pendente=e.depois, vezes=vezes,
                         tentar=self.agora() + 60 * ESPERAS[min(vezes, len(ESPERAS)) - 1] if e.depois else 0)

    def _mes(self, agora):
        a, m = notebook.mes_passado(agora)
        return f"{a}-{m:02d}"

    def nome(self, chave, e=None):
        """O nome para a pessoa: Lançamentos, Resumo do mês, Mercado (o do bloco)."""
        if chave in L.POR_ID:
            return L.POR_ID[chave].nome
        return next((b["nome"] for b in (e or self.escolhas())["blocos"] if f"bloco:{b['id']}" == chave), "Bloco") if chave.startswith("bloco:") else "Resumo do mês"

    def _usar(self, app):
        """Como chamar uma ferramenta de um app: a resposta inteira, e a frase certa quando ele não responde."""
        ap = next((a for a in self.apps().lista() if a["app"] == app), None)
        nome = next(n for a, n, _ in apps.FAMILIA if a == app)
        if not ap:
            raise ErroLista(f"O {nome} não está ligado ao CorrerIA. No {nome}, ligue em Mais › Configurações › Integrações › CorrerIA.")

        def usar(ferramenta, args):
            try:
                return self.apps().usar(ap, ferramenta, args, None, "CorrerIA", maximo=None)
            except apps.ErroFerramenta as e:
                raise ErroLista(f"O {nome} recusou: {str(e).rstrip('. ')}.", passo=L.DE_NOVO) from e
            except apps.ErroApp as e:
                raise ErroLista(f"O {nome} não respondeu agora.", depois=True) from e
        return usar

    def _fazer(self, chave):
        agora = datetime.fromtimestamp(self.agora())
        if chave in L.POR_ID:
            lista = L.POR_ID[chave]
            abas = lista.ler(self._usar(lista.app), agora.date())
            r = self._planilha(chave, lista.arquivo, abas)
            hoje = agora.year * 100 + agora.month
            return dict(r, linhas=sum(len(a.linhas) for a in abas), gid=hoje if any(a.id == hoje for a in abas) else abas[0].id)
        if chave == "resumo":
            mes = self._mes(agora)
            nome = f"Casa — Resumo de {notebook.titulo_do_mes(*notebook.mes_passado(agora)).split(' — ')[1]}"
            return dict(self._documento(chave, f"resumo-{mes}", nome, documentos.md_html(nome, self.resumo(agora)), novo=self._item(chave).get("mes") != mes), mes=mes)
        nome, folhas = documentos.ler_bloco(self._usar("memoria"), chave[6:])
        nome = documentos.sem_marcas(nome)
        with self.trava:  # o bloco mudou de nome no MemorIA: a tela mostra o de agora
            e = self.escolhas()
            if any(f"bloco:{b['id']}" == chave and b["nome"] != nome for b in e["blocos"]):
                e["blocos"] = [dict(b, nome=nome) if f"bloco:{b['id']}" == chave else b for b in e["blocos"]]
                self._guardar(e)
        nome = L.sem_numeros(nome).strip()
        return self._documento(chave, chave, f"Casa — {nome}", documentos.bloco_html(nome, folhas))

    # ---- no Google
    def _arquivo(self, chave, marca, criar, novo=False):
        """(o id do arquivo no Drive, se foi criado agora). O de sempre, se ele está lá; o que tem a marca, de uma criação que caiu no meio
        ou de antes de um backup; ou um novo."""
        fid = "" if novo else self._item(chave).get("id")
        if fid:
            try:
                if not self.conta.pedir("GET", f"{self.drive}/{fid}?fields=id,trashed").get("trashed"):
                    return fid, False
            except ErroGoogle as e:
                if e.codigo != 404:
                    raise
        marca = re.sub(r"[^A-Za-z0-9_.:-]", "-", f"{self.escolhas()['casa']}.{marca}")[:100]
        q = {"q": f"appProperties has {{ key='correria' and value='{marca}' }} and trashed=false", "orderBy": "modifiedTime desc", "pageSize": 1, "fields": "files(id)"}
        r = self.conta.pedir("GET", f"{self.drive}?{urllib.parse.urlencode(q)}")
        achado = next((f["id"] for f in r.get("files") or [] if isinstance(f, dict) and f.get("id")), "")
        if achado:
            return achado, False
        novo_id = str(criar({"correria": marca}).get("id") or "")
        if not novo_id:
            raise ErroGoogle("O Google não respondeu direito agora.", depois=True)
        return novo_id, True

    def _guardar_id(self, chave, fid, criado):
        """O id já fica guardado: se a gravação cair agora, a próxima continua nele. No lugar de um apagado, a tela diz que é outro."""
        antes = self._item(chave).get("id")
        self._mudar_item(chave, id=fid, **({"nova": int(self.agora())} if criado and antes else {}))

    def _planilha(self, chave, nome, abas):
        fid, criado = self._arquivo(chave, chave, lambda marca: self.conta.pedir("POST", f"{self.drive}?fields=id", {"name": nome, "mimeType": PLANILHA, "appProperties": marca}))
        self._guardar_id(chave, fid, criado)
        campos = "sheets.properties(sheetId,title,index,gridProperties(rowCount,columnCount))"
        r = self.conta.pedir("GET", f"{self.sheets}/{fid}?{urllib.parse.urlencode({'fields': campos})}")
        folhas = [s["properties"] for s in r.get("sheets") or [] if isinstance(s, dict) and isinstance(s.get("properties"), dict)]
        for p in folhas:
            p.setdefault("sheetId", 0)  # o Google não manda o que vale zero
        self.conta.pedir("POST", f"{self.sheets}/{fid}:batchUpdate?fields=spreadsheetId", {"requests": montar(abas, folhas, self.fuso)})
        return {"id": fid, "tipo": "planilha"}

    def _documento(self, chave, marca, nome, html, novo=False):
        """Um documento, sempre o mesmo: o conteúdo inteiro é trocado, e só quando mudou ou a pessoa pediu."""
        corpo = html.encode("utf-8", "ignore")
        if len(corpo) > MAX_BYTES:
            raise ErroLista("O texto é grande demais para um documento do Google. O documento fica como estava.",
                            passo=L.DIVIDIR if chave.startswith("bloco:") else L.DESMARCAR)
        sha, it = hashlib.sha256(corpo).hexdigest(), self._item(chave)

        def criar(marca):
            limite = secrets.token_hex(16)
            meta = json.dumps({"name": nome, "mimeType": DOCUMENTO, "appProperties": marca}, ensure_ascii=False).encode("utf-8", "ignore")
            bruto = (f"--{limite}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode() + meta
                     + f"\r\n--{limite}\r\nContent-Type: text/html; charset=UTF-8\r\n\r\n".encode() + corpo + f"\r\n--{limite}--\r\n".encode())
            return self.conta.pedir("POST", f"{self.subir}?uploadType=multipart&fields=id", bruto=bruto, tipo=f"multipart/related; boundary={limite}")
        fid, criado = self._arquivo(chave, marca, criar, novo)
        if novo:
            self._mudar_item(chave, id=fid)
        else:
            self._guardar_id(chave, fid, criado)
        if not criado and (it.get("pedida") or it.get("sha") != sha or it.get("id") != fid):
            self.conta.pedir("PATCH", f"{self.subir}/{fid}?uploadType=media&fields=id", bruto=corpo, tipo="text/html; charset=UTF-8")
        return {"id": fid, "tipo": "documento", "sha": sha}

    # ---- para a tela e para as ferramentas
    @staticmethod
    def endereco(it):
        """O link do Google (na planilha, já na aba de agora)."""
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,120}", str(it.get("id") or "")) or not it.get("em"):
            return ""
        doc = it.get("tipo") == "documento"
        return ENDERECO[DOCUMENTO if doc else PLANILHA].format(it["id"]) + ("" if doc or not it.get("gid") else f"#gid={it['gid']}")

    def _um(self, chave, itens):
        it = itens.get(chave) or {}
        return {"em": notebook.agora_iso(it["em"]) if it.get("em") else "", "abrir": self.endereco(it), "erro": it.get("erro") or "", "link": it.get("link") or [],
                "espera": bool(it.get("pendente")), "fazendo": self.fazendo == chave, "nova": bool(it.get("nova")) and self.agora() - it["nova"] < AVISO_NOVA}

    def publico(self, todas):
        """O que a tela vê. todas: as ferramentas de agora dos apps (cada lista só aparece com a dela), e as que já estão marcadas."""
        e, st, tem = self.escolhas(), self.estado(), {}
        for f in todas:
            tem.setdefault(f["app"]["app"], set()).add(f["nome"])
        itens = st["itens"]
        return {"conta": self.conta.publico(),
                "listas": [dict(self._um(x.id, itens), id=x.id, nome=x.nome, app=x.app, on=x.id in e["listas"]) for x in L.LISTAS
                           if x.id in e["listas"] or set(x.ferramentas) <= tem.get(x.app, set())],
                "resumo": dict(self._um("resumo", itens), on=e["resumo"]),
                "blocos": [dict(self._um(f"bloco:{b['id']}", itens), id=b["id"], nome=b["nome"]) for b in e["blocos"]],
                "memoria": set(DO_MEMORIA) <= tem.get("memoria", set()), "cada": e["cada"], "hora": e["hora"], "proxima": self.proxima(e, st)}

    def blocos(self):
        """Os blocos do MemorIA que dão para escolher (os que não estão arquivados): [{id, nome, folhas}]."""
        v = L.objeto(self._usar("memoria"), "resumo", {})
        try:
            return [{"id": str(b["id"]), "nome": documentos.sem_marcas(str(b.get("nome") or "Bloco")), "folhas": int(b.get("folhas") or 0)}
                    for b in v.get("blocos") or [] if isinstance(b, dict) and b.get("id") and not b.get("arquivado")]
        except (ValueError, TypeError):
            raise ErroLista(L.NAO_ENTENDI) from None

    def texto(self):
        """correria_planilhas: as escolhidas, a última vez e os links."""
        e, itens = self.escolhas(), self.estado()["itens"]
        c = self.conta.publico()

        def um(chave):
            u = self._um(chave, itens)
            app = L.POR_ID[chave].app if chave in L.POR_ID else "memoria" if chave.startswith("bloco:") else ""
            return {"nome": self.nome(chave, e), **({"app": next(n for a, n, _ in apps.FAMILIA if a == app)} if app else {}),
                    "tipo": "planilha" if chave in L.POR_ID else "documento", "atualizada_em": u["em"] or None, **({"link": u["abrir"]} if u["abrir"] else {}),
                    **({"erro": u["erro"]} if u["erro"] else {}), **({"na_fila": True} if u["espera"] else {})}
        cada = "só quando a pessoa pedir" if not e["cada"] else f"{'todo dia' if e['cada'] == 1 else 'a cada ' + str(e['cada']) + ' dias'} às {e['hora']}"
        return json.dumps({"conectado": c["conectado"], **({"login": c["vencido"]} if c["vencido"] else {}), "atualiza": cada, "arquivos": [um(k) for k in self.chaves(e)]},
                          ensure_ascii=False)

    def atualizar(self, qual):
        """correria_atualizar_planilha: atualiza uma das escolhidas agora e devolve o link."""
        if not self.conta.conectado():
            raise ValueError(self.conta.publico()["vencido"] or "O CorrerIA não está na conta do Google. A pessoa entra em Mais › Configurações › Integrações › Conta do Google.")
        e, n = self.escolhas(), _norm(qual)
        chaves = self.chaves(e)
        if not chaves:
            raise ValueError("Nenhuma lista foi escolhida. A pessoa escolhe em Mais › Configurações › Integrações › Conta do Google.")
        nomes = {k: _norm(self.nome(k, e)) for k in chaves}
        # um bloco do MemorIA pode ter o nome de uma lista: vale a lista, que vem antes. A chave de dentro (compras), só sem nome igual
        achadas = [k for k in chaves if nomes[k] == n][:1] or [k for k in chaves if k == qual] or [k for k in chaves if n and n in nomes[k]]
        if len(achadas) != 1:
            raise ValueError(f"{'Escolha uma só' if achadas else 'Não achei essa lista'}. As escolhidas: {', '.join(self.nome(k, e) for k in chaves)}.")
        chave = achadas[0]
        if not self.vez.acquire(timeout=90):
            raise ValueError("As planilhas estão sendo atualizadas agora. Tente de novo em um minuto.")
        try:
            self._mudar_item(chave, pedida=True)
            erro = self._uma(chave)
        finally:
            self.vez.release()
        if erro:
            raise ValueError(f"{self.nome(chave, e)}: {self._frase(chave, erro)}{' ' + erro.link[1] if getattr(erro, 'link', None) else ''}")
        it = self._item(chave)
        quantas = it.get("linhas")
        return f"{self.nome(chave, e)}: em dia{'' if quantas is None else f', com 1 linha' if quantas == 1 else f', com {quantas} linhas'}. {self.endereco(it)}"


def _dia_iso(s):
    try:
        return date.fromisoformat(str(s or ""))
    except ValueError:
        return None
