"""1.170.0 (CO-R51): os e-mails do governo no Gmail da casa, com a conta do Google (google_conta.py). As contas puras são do gov.py:
quem mandou de verdade, o texto sem os links, o pedido à IA e a conferência do que ela devolveu.

De tempos em tempos, procura no Gmail os e-mails dos remetentes escolhidos que chegaram depois de ligar e lê só os novos. Só
leitura: lá nada muda, nem o «não lido». Cada um vira uma mensagem na Conversa e um aviso no celular, com o resumo da IA (que lê
sem ferramenta nenhuma) ou, sem ela, com o assunto. O corpo nunca é guardado nem vai para o registro. Nada é lançado sozinho.

As escolhas (de quem, de quanto em quanto tempo, quem recebe) ficam em /data/emails_gov.json, que entra no backup. O que chegou
(30 dias: o id, de quem, o assunto, o dia e o resumo), desde quando e o erro ficam em /data/emails_gov_estado.json, fora dele: num
computador novo ou com outra conta do Google, começa dos e-mails que chegarem dali em diante. Só biblioteca padrão."""
import json
import os
import re
import threading
import time
import urllib.parse
from datetime import datetime

import gov
import notebook
from google_conta import ErroGoogle

GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
LER = "https://www.googleapis.com/auth/gmail.readonly"
PERMITIR = "Falta permitir o Gmail. Entre com o Google de novo e marque a caixa do Gmail."
DIA = 86400
DIAS = 30  # quanto tempo o que chegou fica guardado
POR_VEZ = 20  # lidos em cada volta; o resto, na do minuto seguinte
PAGINAS = 5  # de 100 e-mails, no máximo, em cada procura
MINUTOS = (15, 10080)  # entre uma procura e outra: de 15 minutos a 7 dias
ESPERAS = (5, 15, 60, 180)  # os minutos até tentar de novo com a rede, o limite ou o Google fora do ar
DE_NOVO, DE_NOVO_ATE = 600, 7200  # o aviso que não saiu: de 10 em 10 minutos, por 2 horas; depois, junto com cada procura
MAX_REMETENTES = 12
DELA = {"SENT", "DRAFT", "CHAT"}  # o que a própria pessoa escreveu
SEM_IA_DEPOIS = 3  # a IA que não responde: tenta de novo antes de mandar o e-mail só com o assunto


class SemIa(Exception):
    """A IA não respondeu na hora de ler: esse e-mail fica para a volta seguinte."""


def _numero(v, padrao=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return padrao


def _puro(t):
    """Texto de fora numa mensagem da Conversa: sem os sinais que lá viram link, imagem, título ou negrito."""
    return " ".join(re.sub(r"[*_`#|~\\]", " ", str(t or "")).translate(str.maketrans("[]<>", "()‹›")).split())


def reais(v):
    return "R$ " + f"{v:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".")


def dia_br(iso):
    a, m, d = str(iso)[:10].split("-")
    return f"{d}/{m}/{a}"


def detalhe(it):
    """O valor e a data numa linha: «R$ 830,00, vence em 15/01/2027»; no prazo, «até 15/01/2027»."""
    vence = it.get("vencimento") and dia_br(it["vencimento"])
    if it.get("valor"):
        return reais(it["valor"]) + (f", vence em {vence}" if vence else "")
    return f"até {vence}" if vence else ""


def de_quem(nome, endereco):
    """«Detran (detran.sc.gov.br)»: o nome, cada um escreve o que quer; o domínio é o que o Gmail conferiu."""
    return f"{nome} ({endereco.rpartition('@')[2]})" if nome else endereco


def frase_do_falso(remetente):
    """Quem se diz do remetente e não passou. Sem o assunto e sem o link: o golpe da multa falsa é comum."""
    quem = "se diz do governo" if remetente == gov.GOV or remetente.endswith("." + gov.GOV) else f"diz ser de {remetente}"
    return f"Um e-mail que {quem} não passou na conferência do Gmail. Não abra os links desse e-mail."


def mensagem(it):
    """O que chega na Conversa."""
    if it["tipo"] == "falso":
        return frase_do_falso(it["de"])
    mais = detalhe(it)
    return "\n".join(x for x in (f"**{it['titulo']}**", f"{it['de']}, {dia_br(it['dia'])}", it["resumo"], mais[:1].upper() + mais[1:], it["onde"]) if x)


def aviso(it):
    """(o título, o texto) do aviso no celular; None no que não passou: o golpe não ganha um aviso."""
    if it["tipo"] == "falso":
        return None
    mais = detalhe(it)
    return it["titulo"], f"De {it['de']}." + (f" {mais[:1].upper() + mais[1:]}." if mais else f" {it['resumo']}" if it["resumo"] else "")


class Emails:
    """conta: a google_conta.Conta (pedir, permite, quem). ler e gravar: as escolhas. ia(pedido): os campos do gov.ESTRUTURA, ou None
    com a IA desligada. chegou(item): põe na Conversa e avisa no celular; se levantar, vai de novo em 10 minutos. Quem já recebeu fica em
    item["foram"], que é guardado com ele."""

    def __init__(self, conta, estado_arq, ler, gravar, ia, chegou, log=print, agora=time.time):
        self.conta, self.estado_arq, self._ler, self._gravar, self.ia, self.chegou = conta, estado_arq, ler, gravar, ia, chegou
        self.log, self.agora = log, agora
        self.trava, self.lendo = threading.RLock(), threading.Lock()

    # ---- as escolhas
    def escolhas(self):
        d = self._ler()
        d = d if isinstance(d, dict) else {}
        rem = []
        for r in d["remetentes"] if isinstance(d.get("remetentes"), list) else [gov.GOV]:
            try:
                r = gov.remetente_valido(r)
            except ValueError:  # um backup mexido à mão
                continue
            if r not in rem:
                rem.append(r)
        minutos = int(_numero(d.get("minutos"), 60))
        recebe = d.get("recebe") if isinstance(d.get("recebe"), list) else []
        return {"on": d.get("on") is True, "remetentes": rem[:MAX_REMETENTES], "minutos": min(max(minutos, MINUTOS[0]), MINUTOS[1]),
                "recebe": [r for r in recebe if isinstance(r, str) and r][:20]}

    def mudar(self, c):
        """Uma escolha da tela: on, remetente (com marca: põe ou tira), minutos ou recebe. Só valem os e-mails que chegarem depois."""
        with self.trava:
            e, st, agora = self.escolhas(), self.estado(), self.agora()
            if "on" in c:
                if c["on"] is True and not e["on"]:
                    st.update(desde={r: agora for r in e["remetentes"]}, ate=0, ultima=0, novos=0, erro=None, falhas=0, espera=0, mais=False)
                elif c["on"] is not True:
                    st["desde"] = {}  # um backup de quando estava ligado também recomeça dali em diante
                e["on"] = c["on"] is True
            if "remetente" in c:
                r = gov.remetente_valido(c["remetente"])
                if c.get("marca") is False:
                    e["remetentes"] = [x for x in e["remetentes"] if x != r]
                    st["desde"].pop(r, None)
                elif r not in e["remetentes"]:
                    if len(e["remetentes"]) >= MAX_REMETENTES:
                        raise ValueError(f"São até {MAX_REMETENTES} remetentes. Tire um para pôr outro.")
                    e["remetentes"].append(r)
                    st["desde"][r] = agora
            if "minutos" in c:
                n = c["minutos"]
                if not isinstance(n, int) or isinstance(n, bool) or not MINUTOS[0] <= n <= MINUTOS[1]:
                    raise ValueError("Escolha de 15 minutos a 7 dias.")
                e["minutos"] = n
            if "recebe" in c:
                e["recebe"] = [r for r in c["recebe"] if isinstance(r, str) and r][:20] if isinstance(c["recebe"], list) else []
            self._gravar(e)
            self._gravar_estado(st)
            return e

    # ---- o que chegou
    def estado(self):
        """O de agora. O de outra conta do Google não vale: recomeça, sem o que era dela."""
        try:
            with self.trava, open(self.estado_arq, encoding="utf-8") as f:  # a tela lê enquanto o app grava, e o Windows negaria a troca
                d = json.load(f)
        except (OSError, ValueError):
            d = {}
        conta = self.conta.quem()
        if not isinstance(d, dict) or d.get("conta") not in ("", conta):  # "": ligou antes de entrar com o Google
            d = {}
        do_tipo = lambda k, t: d[k] if isinstance(d.get(k), t) else t()  # noqa: E731
        return {"conta": conta, "desde": {k: _numero(v) for k, v in do_tipo("desde", dict).items()}, "vistos": do_tipo("vistos", dict),
                "itens": [i for i in do_tipo("itens", list) if isinstance(i, dict) and i.get("id") and i.get("tipo")], "falsos": do_tipo("falsos", dict),
                "ate": _numero(d.get("ate")), "ultima": _numero(d.get("ultima")), "erro": d.get("erro") if isinstance(d.get("erro"), dict) else None,
                "falhas": int(_numero(d.get("falhas"))), "novos": int(_numero(d.get("novos"))), "espera": _numero(d.get("espera")), "mais": d.get("mais") is True}

    def _gravar_estado(self, st):
        notebook.gravar_so_dono(self.estado_arq, json.dumps(st, ensure_ascii=False))

    def esquecer(self):
        """O Começar do zero: o que chegou e desde quando."""
        with self.trava:
            try:
                os.remove(self.estado_arq)
            except OSError:
                pass

    def itens(self, falsos=False):
        """Os dos últimos 30 dias, do mais novo para o mais velho; sem os dispensados e, sem o falsos, sem o que não passou."""
        corte = self.agora() - DIAS * DIA
        return sorted((i for i in self.estado()["itens"] if (falsos or i["tipo"] != "falso") and not i.get("dispensado") and _numero(i.get("quando")) >= corte),
                      key=lambda i: -_numero(i.get("quando")))

    def item(self, mid, falso=False):
        it = next((i for i in self.estado()["itens"] if i["id"] == mid and (falso or i["tipo"] != "falso")), None)
        if not it:
            raise ValueError("Esse e-mail não está mais guardado aqui. Ele continua no Gmail.")
        return it

    def _mudar_item(self, mid, **k):
        with self.trava:
            st = self.estado()
            for i in st["itens"]:
                if i["id"] == mid:
                    i.update(k)
            self._gravar_estado(st)

    def dispensar(self, mid, on=True):
        """Sai da lista; o Desfazer (on=False) traz de volta."""
        self.item(mid, True)
        self._mudar_item(mid, dispensado=on is not False)

    # ---- pôr na conta ou no calendário, só com o toque da pessoa e o Sim de sempre
    def pedido(self, mid, onde):
        """(o app, a ferramenta, os argumentos) do Pôr nas contas ou do Pôr no calendário; se já foi posto, do Tirar."""
        it = self.item(mid)
        feito = it.get("feito") or {}
        ref = feito.get(onde)
        if onde in feito and not ref:  # o app não disse o id: daqui não dá para tirar, e pôr de novo seria em dobro
            raise ValueError("Já está nas contas. Para tirar, apague o lançamento no GerencIA." if onde == "contas" else
                             "Já está no calendário. Para tirar, apague o compromisso no CronologIA.")
        if onde == "contas":
            if ref:
                return "gerencia", "apagar_lancamento", {"id": ref}
            if not it.get("valor"):
                raise ValueError("Esse e-mail não tem um valor para pôr nas contas.")
            return "gerencia", "lancar", {"tipo": "despesa", "descricao": it["titulo"], "valor": it["valor"], "pago": False,
                                          "data": it.get("vencimento") or datetime.fromtimestamp(self.agora()).date().isoformat(),
                                          "obs": f"Do e-mail de {it['de']}, {dia_br(it['dia'])}."}
        if onde != "calendario":
            raise ValueError("Escolha as contas ou o calendário.")
        if ref:
            return "cronologia", "apagar_compromisso", {"id": ref}
        if not it.get("vencimento"):
            raise ValueError("Esse e-mail não tem uma data para pôr no calendário.")
        return "cronologia", "criar_compromisso", {"titulo": it["titulo"], "data": it["vencimento"],
                                                   "notas": "\n".join(x for x in (it["resumo"], f"Do e-mail de {it['de']}, {dia_br(it['dia'])}.") if x)}

    def fez(self, mid, onde, resposta=""):
        """Guarda o id do que foi posto, para o mesmo toque tirar. Sem resposta: foi tirado. O app diz «id: …» no fim da primeira linha: o
        último dela, porque o título do e-mail, que vem antes, também pode ter um. Sem o id, fica posto do mesmo jeito (o pedido explica)."""
        feito = dict(self.item(mid).get("feito") or {})
        m = re.search(r".*\bid: ?(\S.*?)\.?$", (str(resposta or "").strip().splitlines() or [""])[0])
        if resposta:
            feito[onde] = m[1] if m else ""
        else:
            feito.pop(onde, None)
        self._mudar_item(mid, feito=feito)
        return bool(m)

    # ---- a leitura
    def na_hora(self):
        e, st, agora = self.escolhas(), self.estado(), self.agora()
        if not (e["on"] and e["remetentes"] and self.conta.permite(LER)) or st["espera"] > agora and st["espera"] - agora <= ESPERAS[-1] * 60:
            return False
        # a que falhou não espera a hora marcada; o relógio que voltou também conta
        return st["mais"] or st["falhas"] > 0 or not 0 <= agora - st["ultima"] < e["minutos"] * 60

    def rodada(self):
        """De minuto em minuto, pelo laço do servidor."""
        if self.na_hora():
            try:
                self.conferir()
            except ErroGoogle:  # a frase já está na tela
                pass
        elif self.escolhas()["on"] and self.lendo.acquire(blocking=False):
            try:
                st, agora = self.estado(), self.agora()
                for i in st["itens"]:
                    if not i.get("avisado") and agora - _numero(i.get("tentou")) >= DE_NOVO and agora - _numero(st["vistos"].get(i["id"])) <= DE_NOVO_ATE:
                        self._avisar(i)
            finally:
                self.lendo.release()

    def conferir(self):
        """Procura e lê os novos (a hora marcada e o Conferir agora). Devolve quantos chegaram; ErroGoogle com a frase para a pessoa."""
        if not self.lendo.acquire(blocking=False):  # a hora marcada e o botão juntos: um só lê
            return 0
        try:
            e, comeco = self.escolhas(), self.agora()
            if not (e["on"] and e["remetentes"]):
                return 0
            if not self.conta.permite(LER):
                raise ErroGoogle(PERMITIR, login=True)
            n, mais = self._novos(e)
            with self.trava:
                st = self.estado()
                st.update(ultima=self.agora(), novos=n + (st["novos"] if st["mais"] else 0), erro=None, falhas=0, espera=0, mais=mais,
                          ate=st["ate"] if mais else comeco)
                self._gravar_estado(st)
            return n
        except ErroGoogle as err:
            with self.trava:
                st = self.estado()
                st["erro"] = {"texto": str(err), "link": list(err.link) if err.link else None, "login": err.login}
                if err.depois:
                    st["espera"] = self.agora() + ESPERAS[min(st["falhas"], len(ESPERAS) - 1)] * 60
                    st["falhas"] += 1
                else:
                    st.update(ultima=self.agora(), falhas=0, espera=0)
                self._gravar_estado(st)
            raise
        finally:
            self.lendo.release()

    def _novos(self, e):
        agora, rem = self.agora(), e["remetentes"]
        with self.trava:
            st = self.estado()
            for r in rem:
                st["desde"].setdefault(r, agora)  # um backup trazido para outro computador: dali em diante
            corte = agora - (DIAS + 2) * DIA
            st["itens"] = [i for i in st["itens"] if _numero(i.get("quando")) >= corte]
            st["vistos"] = {k: v for k, v in st["vistos"].items() if _numero(v) >= corte}
            st["falsos"] = {k: v for k, v in st["falsos"].items() if k in rem}
            self._gravar_estado(st)
        for i in st["itens"]:
            if not i.get("avisado"):  # o app parou, ou o Home Assistant não respondeu, na hora de avisar
                self._avisar(i)
        inicio = max(agora - DIAS * DIA, min(st["desde"][r] for r in rem), min(st["ate"], agora) - DIA)
        novos = [i for i in reversed(self._ids(gov.busca(rem, inicio))) if i not in st["vistos"]]
        n = faltou = seguidos = 0
        for i in novos[:POR_VEZ]:
            try:
                chegou = self._um(i, rem, st["desde"])
                n, seguidos = n + chegou, 0 if chegou else seguidos
            except SemIa:  # os outros não esperam por ele; com dois seguidos, é ela que está fora do ar
                faltou, seguidos = faltou + 1, seguidos + 1
                if seguidos == 2:
                    break
        if faltou:
            raise ErroGoogle("A IA não respondeu agora. O CorrerIA tenta de novo sozinho.", depois=True)
        return n, len(novos) > POR_VEZ

    def _ids(self, q):
        """Os ids do que o Gmail achou, do mais novo para o mais velho. O Spam e a Lixeira ficam de fora."""
        ids, pagina = [], ""
        for _ in range(PAGINAS):
            r = self.conta.pedir("GET", GMAIL + "?" + urllib.parse.urlencode({"q": q, "maxResults": 100, **({"pageToken": pagina} if pagina else {})}))
            achados = r.get("messages")
            ids += [str(m["id"]) for m in (achados if isinstance(achados, list) else []) if isinstance(m, dict) and m.get("id")]
            pagina = r.get("nextPageToken")
            if not pagina:
                break
        return list(dict.fromkeys(ids))

    def _um(self, mid, rem, desde):
        """Lê um e-mail e guarda só o que a pessoa vê. 1 se chegou algo para ela."""
        if not self.escolhas()["on"]:
            return 0
        try:
            msg = self.conta.pedir("GET", f"{GMAIL}/{urllib.parse.quote(mid, safe='')}?format=full")
        except ErroGoogle as err:
            if err.codigo != 404:
                raise
            msg = {}  # apagado entre a procura e a leitura
        agora, it = self.agora(), None
        try:
            it = self._item(mid, msg, rem, desde, agora)
        except SemIa:
            raise
        except Exception as err:  # um e-mail malfeito não segura os outros
            self.log(f"E-mails do governo: um e-mail não abriu ({type(err).__name__})")
        with self.trava:
            if not self.escolhas()["on"]:  # desligou, ou começou do zero, durante a leitura: nada fica
                return 0
            st, hoje = self.estado(), datetime.fromtimestamp(agora).date().isoformat()
            if it and it["tipo"] == "falso":  # uma linha por dia de cada remetente
                if st["falsos"].get(it["de"]) == hoje:
                    it = None
                else:
                    st["falsos"][it["de"]] = hoje
            st["vistos"][mid] = agora
            if it:
                st["itens"].append(it)
            self._gravar_estado(st)
        if it:
            self._avisar(it)
        return 1 if it else 0

    def _item(self, mid, msg, rem, desde, agora):
        """O que fica de um e-mail; None se não é de um dos escolhidos, se é da própria pessoa ou de antes de ligar."""
        if not msg or DELA & set(msg.get("labelIds") or []):
            return None
        quando, dia = _numero(msg.get("internalDate")) / 1000, lambda s: datetime.fromtimestamp(s).date()
        como, nome, de = gov.quem_mandou(msg, rem)
        if not any(quando >= desde.get(r, agora) for r in (gov.de_qual(de, rem) if como == "ok" else [de] if como else [])):
            return None
        it = self._resumo(msg, de_quem(nome, de), dia(agora)) if como == "ok" else {"tipo": "falso", "de": de}
        return {"id": mid, "quando": quando, "dia": dia(quando).isoformat(), **it, "avisado": False}

    def _resumo(self, msg, de, hoje):
        assunto, texto, lido = gov.assunto(msg), "", None
        try:
            texto = gov.texto(msg)
        except Exception as err:  # vai com o assunto
            self.log(f"E-mails do governo: o texto de um e-mail não abriu ({type(err).__name__})")
        try:
            lido = gov.confere(self.ia(gov.instrucoes(de, assunto, texto, hoje)), texto, assunto, hoje)
        except Exception as err:
            self.log(f"E-mails do governo: a IA não resumiu ({type(err).__name__})")
            if self.estado()["falhas"] < SEM_IA_DEPOIS:  # sem ela, o valor e a data se perderiam
                raise SemIa from err
        lido = lido or {"tipo": "aviso", "titulo": "", "resumo": "", "valor": None, "vencimento": ""}
        return {**lido, "titulo": _puro(lido["titulo"]) or _puro(assunto)[:80] or "Sem assunto", "resumo": _puro(lido["resumo"]), "de": _puro(de),
                "assunto": _puro(assunto), "onde": gov.onde_conferir(assunto, texto)}

    def _avisar(self, it):
        foi = True
        try:
            self.chegou(it)
        except Exception as err:  # vai de novo (o rodada)
            self.log(f"E-mails do governo: o aviso não saiu ({type(err).__name__})")
            foi = False
        self._mudar_item(it["id"], avisado=foi, tentou=self.agora(), foram=it.get("foram") or [])

    # ---- a tela
    def publico(self, falsos=False):
        """O que o cartão mostra: nada do corpo de um e-mail. falsos: também o alerta do que não passou (a tela sem a Conversa)."""
        e, st = self.escolhas(), self.estado()
        return {**e, "permitido": self.conta.permite(LER), "gov": gov.GOV in e["remetentes"], "outros": [r for r in e["remetentes"] if r != gov.GOV],
                "ultima": datetime.fromtimestamp(st["ultima"]).isoformat(timespec="minutes") if st["ultima"] else "", "erro": st["erro"],
                "novos": st["novos"], "lendo": self.lendo.locked(), "itens": [{k: i.get(k) for k in ("id", "tipo", "titulo", "resumo", "de", "dia", "valor", "vencimento", "onde")}
                                                       | {"feito": sorted(i.get("feito") or {})}
                                                       | ({"titulo": "E-mail suspeito", "resumo": frase_do_falso(i["de"]), "de": ""} if i["tipo"] == "falso" else {}) for i in self.itens(falsos)]}
