"""1.159.0 (o dono, ao campo Modelo dos cartões Gemini API e Claude API: «já não tem modelos novos aqui?»; «não tem como ser
dinamico? pq tipo em cada troca de agente vamos ter que codar aqui?»): as opções do campo Modelo vêm do Google e da Anthropic.

O que cada um serve fica em /data/modelos.json, fora do backup (a casa lê de novo): {provedor: {em, lista: [{id, nome, linha?,
criado?}], servidos: [ids], saiu?: {de, para, em}}}. O server.py lê a lista no Salvar e testar, ao ligar o app, quando a guardada tem
mais de 12 horas e quando um pedido responde que o modelo não existe. Sem internet, com a resposta vazia ou com o arquivo
estragado, vale a última que veio ou a do provedores.py (a ordem, os nomes e o padrão também são os de lá).

- Do Claude: o mais novo de cada linha (Fable, Opus, Sonnet, Haiku) que faz o que os apps pedem: o esforço, a resposta no
  formato, a foto e o PDF.
- Do Gemini: os que conversam e pensam, um por família (o de número maior), sem os de uso especial (a foto, a voz, o Omni), as
  prévias e os 2.x."""
import re
import threading
import time
from datetime import datetime

import central as C
import provedores as P

VALE_POR = 12 * 3600
AVISA_POR = 30 * 86400  # o aviso do modelo que saiu do ar, se a pessoa não escolhe outro (ficar com o que entrou não dispara nada)
FIXOS = {"gemini": P.GEMINI_MODELOS, "claude": P.CLAUDE_MODELOS}
PADRAO = {"gemini": P.GEMINI_PADRAO, "claude": P.CLAUDE_PADRAO}
LINHAS = ("fable", "opus", "sonnet", "haiku")  # do Claude, na ordem do campo: do mais capaz ao mais barato
# do Gemini: os de uso especial, as prévias e os que têm versão no fim do id; e os que saem do ar ou têm outro no lugar
FORA_RE = re.compile(r"(?:^|-)(?:image|nano-banana|tts|live|translate|audio|embedding|robotics|computer-use|preview|exp|experimental|latest|customtools|omni[\d.]*)(?:-|$)|-\d{3,}$")
ESCONDIDOS_RE = re.compile(r"^gemini-(?:4-argon|4-hydrogen|2(?:\.\d+)?(?:-.*)?)$")
FAMILIA_RE = re.compile(r"^gemini-(\d+(?:\.\d+)*)(?:-(.+))?$")
COMPARA = {"gemini-4-carbon": "o mais capaz", "gemini-3.5-flash-lite": "o mais barato"}
# 1.160.0: a lista do Google traz o mesmo modelo com o número (gemini-4-helium) e sem ele (gemini-helium): o campo mostra um só
SEM_NUMERO = {"gemini-helium": (4,)}


def vale(prov, modelo):
    """O id tem o formato dos modelos do provedor: o que o config.json aceita, mesmo sem estar na lista."""
    return isinstance(modelo, str) and re.fullmatch(prov + r"-[a-z0-9.\-]{1,80}", modelo) is not None


def linha(modelo):
    """A linha de um Claude pelo id (claude-opus-5-5 → opus; claude-3-5-sonnet-20241022 → sonnet)."""
    return next((p for p in str(modelo).split("-")[1:] if p.isalpha()), "")


def nome_do_id(modelo):
    """O nome de um modelo que nenhuma lista tem mais: claude-opus-5-5 → Claude Opus 5.5; gemini-xenon → Gemini Xenon."""
    t = re.sub(r"(?<=\d)-(?=\d)", ".", P.sem_data(modelo))
    return " ".join(p[:1].upper() + p[1:] for p in t.split("-")).replace("Flash Lite", "Flash-Lite")


def _nome(v, modelo):
    t = " ".join(str(v).split())[:60] if isinstance(v, str) else ""
    return t or nome_do_id(modelo)


def do_claude(brutos):
    """(a lista do campo, tudo o que ainda responde), do que a Anthropic mandou."""
    def tem(m, *caminho):
        v = m.get("capabilities")
        if v is None:  # sem as capacidades na resposta, aceita: o teste do modelo confere
            return True
        for k in caminho:
            v = v.get(k) if isinstance(v, dict) else None
        return isinstance(v, dict) and v.get("supported") is True
    meus = [m for m in brutos if vale("claude", m.get("id"))]
    servem = [m for m in meus if m.get("lifecycle") in (None, "active") and tem(m, "effort", "medium") and tem(m, "structured_outputs")
              and tem(m, "image_input") and tem(m, "pdf_input")]
    servem.sort(key=lambda m: str(m.get("created_at") or ""), reverse=True)
    out, vistas = [], set()
    for m in servem:
        li = m["line"] if isinstance(m.get("line"), str) and m["line"] else ""
        if (li or m["id"]) not in vistas:
            vistas.add(li or m["id"])
            out.append({"id": m["id"], "nome": _nome(m.get("display_name"), m["id"]), **({"linha": li} if li else {}),
                        **({"criado": str(m["created_at"])[:40]} if m.get("created_at") else {})})
    out.sort(key=lambda x: LINHAS.index(x["linha"]) if x.get("linha") in LINHAS else len(LINHAS))
    return out, [m["id"] for m in meus if m.get("lifecycle") != "retired"]


def do_gemini(brutos):
    """(a lista do campo, tudo o que ainda responde), do que o Google mandou."""
    meus = [(str(m.get("name") or "").removeprefix("models/"), m) for m in brutos]
    meus = [(i, m) for i, m in meus if vale("gemini", i)]
    familias, ordem = {}, [i for i, _ in P.GEMINI_MODELOS]
    for i, m in meus:
        metodos = m.get("supportedGenerationMethods")
        if m.get("thinking") is not True or "generateContent" not in (metodos if isinstance(metodos, list) else ()) or FORA_RE.search(i) or ESCONDIDOS_RE.match(i):
            continue
        f = FAMILIA_RE.match(i)  # sem número (o Helium), a família é o nome dele
        familia, numero = (f.group(2) or "", tuple(int(n) for n in f.group(1).split("."))) if f else (i.removeprefix("gemini-"), SEM_NUMERO.get(i, ()))
        antes = familias.get(familia)
        if not antes or (numero, i in ordem) > (antes[0], antes[1]["id"] in ordem):  # com o mesmo número, o que o app conhece
            familias[familia] = (numero, {"id": i, "nome": _nome(m.get("displayName"), i)})
    out = sorted(familias.values(), key=lambda x: x[0], reverse=True)  # os que o app não conhece vêm antes, o número maior primeiro
    out.sort(key=lambda x: ordem.index(x[1]["id"]) if x[1]["id"] in ordem else -1)
    return [x for _, x in out], [i for i, _ in meus]


def comparar(prov, itens):
    """«o mais capaz» e «o mais barato» nas opções, só quando o app conhece todas (a lista que vem não diz qual é qual)."""
    if len(itens) < 2:
        return itens
    if prov == "gemini":
        if all(x["id"] in dict(P.GEMINI_MODELOS) for x in itens):
            return [dict(x, compara=COMPARA[x["id"]]) if x["id"] in COMPARA else x for x in itens]
        return itens
    linhas = [linha(x["id"]) for x in itens]
    if not set(linhas) <= set(LINHAS):
        return itens
    marca = {linhas.index("fable" if "fable" in linhas else "opus"): "o mais capaz"} if {"fable", "opus"} & set(linhas) else {}
    if "haiku" in linhas:
        marca[linhas.index("haiku")] = "o mais barato"
    return [dict(x, compara=marca[i]) if i in marca else x for i, x in enumerate(itens)]


class Modelos:
    def __init__(self, arq, log=print, agora=time.time):
        self.arq, self.log, self.agora = arq, log, agora
        self.trava = threading.Lock()

    def _parte(self, prov):
        """O que está guardado de um provedor, só com o que vale (o arquivo pode ter estragado)."""
        d = C._ler_json(self.arq).get(prov)
        d = d if isinstance(d, dict) else {}
        lista = [x for x in (d["lista"] if isinstance(d.get("lista"), list) else ()) if isinstance(x, dict) and vale(prov, x.get("id")) and isinstance(x.get("nome"), str) and x["nome"]]
        saiu = d["saiu"] if isinstance(d.get("saiu"), dict) else {}
        return {"em": d.get("em"), "lista": lista, "servidos": [i for i in (d["servidos"] if isinstance(d.get("servidos"), list) else ()) if vale(prov, i)],
                **({"saiu": {k: saiu.get(k) for k in ("de", "para", "em")}} if vale(prov, saiu.get("de")) and vale(prov, saiu.get("para")) else {})}

    def _gravar(self, prov, mudar):
        """A parte de um provedor de novo (mudar devolve ela, ou None para tirar); a do outro fica."""
        with self.trava:
            nova = mudar(self._parte(prov))
            d = {k: v for k, v in C._ler_json(self.arq).items() if k in FIXOS and k != prov}
            try:
                C._gravar_json(self.arq, dict(d, **({prov: nova} if nova else {})))
            except OSError as e:
                self.log("Modelos: não consegui guardar a lista:", e)

    # ---------------------------------------------------------------- a lista
    def guardar(self, prov, brutos):
        """A lista que acabou de vir. Sem nenhum que sirva, fica a de antes. Devolve se guardou."""
        lista, servidos = (do_claude if prov == "claude" else do_gemini)(brutos)
        if not lista:
            self.log(f"Modelos: a lista do {C.NOME_IA[prov]} veio sem nenhum modelo que sirva aqui; fica a de antes.")
            return False
        self._gravar(prov, lambda p: {"em": self._hora(), "lista": lista, "servidos": servidos, **({"saiu": p["saiu"]} if p.get("saiu") else {})})
        return True

    def _hora(self):
        return datetime.fromtimestamp(self.agora()).astimezone().isoformat(timespec="seconds")

    def _passou(self, em, segundos):
        """Já passou esse tempo, não há hora ou ela não se entende (o relógio do aparelho mudou)."""
        try:
            return not 0 <= self.agora() - datetime.fromisoformat(em).timestamp() < segundos
        except (TypeError, ValueError, OverflowError, OSError):
            return True

    def velha(self, prov):
        """A lista tem mais de 12 horas, ou não há nenhuma."""
        return self._passou(self._parte(prov)["em"], VALE_POR)

    def apagar(self, prov):
        """A chave saiu: a parte dela sai junto."""
        if C._ler_json(self.arq).get(prov) is not None:
            self._gravar(prov, lambda p: None)

    def lista(self, prov, escolhido=""):
        """As opções do campo Modelo: [{id, nome, compara?}]. O escolhido está sempre nelas: depois dos da linha dele (Claude)
        ou no fim; se só muda a data no fim do id, é uma opção só, com o id do escolhido."""
        fixos = dict(FIXOS[prov])
        itens = [{"id": x["id"], "nome": fixos.get(P.sem_data(x["id"])) or x["nome"]} for x in self._parte(prov)["lista"]] or [{"id": i, "nome": n} for i, n in FIXOS[prov]]
        if escolhido and escolhido not in [x["id"] for x in itens]:
            igual = next((x for x in itens if P.sem_data(x["id"]) == P.sem_data(escolhido)), None)
            if igual:
                igual["id"] = escolhido
            else:
                linhas = [linha(x["id"]) if prov == "claude" else "" for x in itens]
                onde = max((i + 1 for i, li in enumerate(linhas) if li and li == linha(escolhido)), default=len(itens))
                itens.insert(onde, {"id": escolhido, "nome": self.nome(prov, escolhido)})
        return comparar(prov, itens)

    def nome(self, prov, modelo):
        """O nome para a tela: o do app, o que veio na lista ou, se ninguém tem mais, o tirado do id."""
        base = P.sem_data(modelo)
        return dict(FIXOS[prov]).get(base) or next((x["nome"] for x in self._parte(prov)["lista"] if P.sem_data(x["id"]) == base), "") or nome_do_id(modelo)

    # ---------------------------------------------------------------- o que saiu do ar
    def serve(self, prov, modelo):
        return modelo in self._parte(prov)["servidos"]

    def sucessor(self, prov, modelo):
        """Quem entra no lugar: o mais novo da mesma linha (Claude) ou o padrão; sem eles, o primeiro que o app conhece, e só
        então o primeiro da lista. Vazio sem lista."""
        ids = [x["id"] for x in self._parte(prov)["lista"]]
        conhecidos = [i for i, _ in FIXOS[prov]]
        fila = [i for i in ids if prov == "claude" and modelo and linha(i) == linha(modelo)] + [i for i in ids if P.sem_data(i) == PADRAO[prov]] \
            + [i for i in ids if P.sem_data(i) in conhecidos] + ids
        return next((i for i in fila if i != modelo), "")

    def padrao(self, prov):
        """O modelo de uma chave nova."""
        return self.sucessor(prov, "") or PADRAO[prov]

    def trocou(self, prov, de, para):
        """O modelo saiu do ar e outro entrou no lugar: a tela diz, até a pessoa escolher (ou por 30 dias)."""
        self._gravar(prov, lambda p: dict(p, saiu={"de": de, "para": para, "em": self._hora()}))

    def escolheu(self, prov):
        if self._parte(prov).get("saiu"):
            self._gravar(prov, lambda p: {k: v for k, v in p.items() if k != "saiu"})

    def saiu(self, prov, atual):
        """{de, para} com os nomes, enquanto o que entrou no lugar é o modelo de agora; None: nada a dizer."""
        s = self._parte(prov).get("saiu")
        return {k: self.nome(prov, s[k]) for k in ("de", "para")} if s and s["para"] == atual and not self._passou(s["em"], AVISA_POR) else None
