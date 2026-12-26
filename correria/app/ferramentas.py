"""As ferramentas de todos os apps, juntas: cada app publica as suas (apps.Apps.ferramentas) e aqui elas ganham
o nome com o app na frente (gerencia_lancar), para o MCP (Claude e Gemini) e para a IA do WhatsApp. Um app que só
responde com a IA dele (rota, sem ferramentas) vira uma ferramenta <app>_perguntar."""
import re
from concurrent.futures import ThreadPoolExecutor

import apps as A
import casa as C
import youtube as Y

PERGUNTAR = "__perguntar"


# 1.121.0 (o dono: "Revisar se as configurações de cada app ativam e desativam tudo relacionado a ela em todos os apps"):
# a rede de segurança do CorrerIA. Cada app já tira da lista as ferramentas do que está desligado lá; se um app de antes
# ainda mandar, a ferramenta cujo recurso o app diz false (o recursos do correria.json) sai daqui também. O app pode dizer
# o recurso na ferramenta (so_com); senão, vale esta tabela (o recurso -> os nomes). O «ia» (Usar IA do app) tira o
# ler_arquivo e o <app>_perguntar, que usam a IA do app.
# 1.170.1: só o que o próprio app tira com o recurso desligado. O que ele continua a oferecer e a fazer (a Reposição e o Buscar agora do
# EconomIA, as faturas do GerencIA, as Férias e a ferramenta que liga o Placar no CronologIA) nunca sai daqui.
_SO_COM = {
    "cronologia": {"recompensas": "placar dar_pontos demeritos definir_premio premio_entregue", "feriados": "feriados",
                   "resolvia": "levar_para_resolvia trazer_tarefas"},
    "resolvia": {"pontos": "pontos"},
    "memoria": {"categorias": "nova_categoria editar_categoria", "notebook": "mandar_ao_notebook"},  # 1.123.0: o recurso dela é o notebook
    "gerencia": {"horas": "horas lancar_horas apagar_horas",
                 "beneficios": "beneficios beneficios_sozinho novo_beneficio editar_beneficio usar_beneficio identificar_beneficios "
                               "procurar_beneficios novo_programa_milhas atualizar_milhas metas nova_meta editar_meta",
                 "oportunidades": "oportunidades", "email": "regra_remetente", "dicas": "dicas dispensar_dica"},
    "economia": {"postos": "combustivel"},
    # 1.121.1: os nomes do SO_COM do próprio InventarIA (1.179.5); o valor_hoje (a depreciação do GerencIA) não tira ferramenta
    "inventario": {"consumiveis": "avaliar pareceres avaliar_varios amados_e_odiados comprei substituir_consumivel substituir_por_foto "
                                  "arquivar_consumivel gosto_consumivel odiar_marca",
                   "novidades": "novidades conferir_novidades apps_novidades apps_computador",
                   "ia": "apagar_pesquisa recursos buscar_recursos", "bens": "fipe", "areas": "novo_comodo editar_comodo ordenar_comodos", "aparelhos": "pilhas"},
    "odisseia": {"livros": "buscar_livro lendo"},
}
SO_COM = {app: {nome: rid for rid, nomes in m.items() for nome in nomes.split()} for app, m in _SO_COM.items()}
IA_DO_APP = ("ler_arquivo",)


def so_com(app, f):
    """O recurso «app.id» de que a ferramenta depende ("" quando de nenhum)."""
    rid = f.get("so_com") or ("ia" if f.get("nome") in IA_DO_APP or f.get("nome") == PERGUNTAR else "") or SO_COM.get(app["app"], {}).get(f.get("nome"), "")
    return f"{app['app']}.{rid}" if rid else ""


# 1.40.0: as ferramentas do próprio CorrerIA (as rondas), que valem para a IA do WhatsApp e da tela e para o MCP
PROPRIO = {"app": "correria", "nome": "CorrerIA", "assunto": "as rondas da casa", "ferramentas": "", "rota": "", "anexos": []}


class Ferramentas:
    def __init__(self, apps, log, casa=None, proprias=None, youtube=None):
        self._apps, self.log = apps, log  # apps: um apps.Apps (ou uma função que o devolve)
        # 1.120.0: o YouTube da Tela cheia (uma função que devolve (youtube.YouTube, a chave) ou None: desligado)
        self._youtube = youtube
        # [(a definição da ferramenta, função(args, pessoa) -> texto[, vale() -> bool])], só com algum app ligado; 1.121.0: vale,
        # quando há, diz se a ferramenta aparece agora (as Rondas, os Quadros e a Memória da IA só com a chave delas ligada)
        self.proprias = proprias or []
        self._casa = casa  # 1.5.0: a casa do Home Assistant (casa.Casa), ou uma função que a devolve (None: desligada)
        self.erros = {}  # app -> a última falha ao listar (para a tela)

    @property
    def apps(self):
        return self._apps() if callable(self._apps) else self._apps

    @property
    def casa(self):
        return self._casa() if callable(self._casa) else self._casa

    @property
    def youtube(self):
        return self._youtube() if callable(self._youtube) else self._youtube

    def tem(self):
        """Alguma ferramenta: um app com ferramentas ou a casa ligada."""
        return bool(self.casa) or bool(self.youtube) or any(a["ferramentas"] for a in self.apps.lista())

    def _lidas(self):
        """[(o app, o que ele publica ou o ErroApp dele)] dos apps ligados. 1.158.0: os que faltam ler, ao mesmo tempo: um app
        travado não segura os outros."""
        def ler(app):
            try:
                return app, self.apps.ferramentas(app)
            except A.ErroApp as e:
                return app, e
        lista = self.apps.lista()
        guardado = getattr(self.apps, "guardado", lambda app: True)
        faltam = [a for a in lista if a["ferramentas"] and guardado(a) is None]
        if len(faltam) > 1:
            with ThreadPoolExecutor(len(faltam)) as juntos:
                lidas = {a["app"]: v for a, v in juntos.map(ler, faltam)}
            return [(a, lidas[a["app"]]) if a["app"] in lidas else ler(a) for a in lista]
        return [ler(a) for a in lista]

    def respondem(self):
        """1.167.0 (CO-R46): {app: (o nome, respondeu)} dos apps ligados que publicam ferramentas. Quem responde com um erro está no ar."""
        return {a["app"]: (a["nome"], not isinstance(r, A.SemResposta)) for a, r in self._lidas() if a["ferramentas"]}

    def todas(self):
        """[{id: "gerencia_lancar", app: {...}, nome, titulo, descricao, entrada, grava, apaga}] de todos os apps ligados."""
        out = []
        for app, r in self._lidas():
            if isinstance(r, A.ErroApp):
                if self.erros.get(app["app"]) != str(r):
                    self.log("Ferramentas:", r)
                self.erros[app["app"]] = str(r)
            elif app["ferramentas"]:
                lista = r["ferramentas"]
                self.erros.pop(app["app"], None)
                # 1.121.0: sem as do que está desligado no app (o recursos do correria.json dele)
                out += [dict(f, id=f"{app['app']}_{f['nome']}", app=app) for f in lista if A.recurso_ligado([app], so_com(app, f))]
            elif app["rota"] and A.recurso_ligado([app], f"{app['app']}.ia"):
                out.append({"id": f"{app['app']}_perguntar", "app": app, "nome": PERGUNTAR, "titulo": f"Perguntar ao {app['nome']}",
                            "descricao": f"Faz uma pergunta ao {app['nome']} ({app['assunto'] or 'um app da CorrerIA Code'}); ele responde com a IA dele, com os dados dele.",
                            "entrada": {"type": "object", "properties": {"pergunta": {"type": "string"}}, "required": ["pergunta"], "additionalProperties": False},
                            "grava": False, "apaga": False, "age": True})  # age: a IA do app pode gravar lá (mcp.muda)
        if self.casa:
            out += [dict(f, id=f"{C.ID}_{f['nome']}", app=C.APP) for f in C.FERRAMENTAS]
        if self.youtube:
            out += [dict(f, id=f"{Y.APP['app']}_{f['nome']}", app=Y.APP) for f in Y.FERRAMENTAS]
        if any(a["ferramentas"] for a in self.apps.lista()):
            out += [dict(p[0], id=f"{PROPRIO['app']}_{p[0]['nome']}", app=PROPRIO) for p in self.proprias if len(p) < 3 or p[2]()]
        return out

    def instrucoes(self, carregados=None):
        """Uma linha por app: o que ele é e as dicas dele. 1.16.0: e o contexto todo da família, para a IA saber de qual
        app a pessoa fala: os ligados que não responderam agora, os que estão com a integração desligada (com o assunto
        de cada um) e que o nome de um app na pergunta é o app, não um item dentro de outro. 1.126.0: carregados (os ids
        dos apps cujas ferramentas foram nesta pergunta, escopo.py): os outros vão só com o nome e o assunto, sem as dicas."""
        fora = (lambda a: False) if carregados is None else (lambda a: a not in carregados)
        linhas, mudos = [], []
        for app, r in self._lidas():
            dica = ""
            if isinstance(r, A.ErroApp):
                mudos.append(app["nome"])
                continue
            if app["ferramentas"]:
                dica = "" if fora(app["app"]) else r["instrucoes"]
            elif not app["rota"]:
                continue
            linhas.append(f"- {app['nome']}" + (f" ({app['assunto']})" if app["assunto"] else "") + (f": {dica}" if dica else ""))
        if self.casa:
            linhas.append(f"- {C.APP['nome']} ({C.APP['assunto']})" + ("" if fora(C.ID) else f": {C.INSTRUCOES}"))
        if self.youtube:
            linhas.append(f"- {Y.APP['nome']} ({Y.APP['assunto']})" + ("" if fora(Y.APP["app"]) else f": {Y.INSTRUCOES}"))
        desligados = getattr(self.apps, "desligados", lambda: [])()
        if mudos:
            linhas.append("Ligados, mas sem responder agora (se perguntarem por eles, diga isso): " + ", ".join(mudos) + ".")
        if desligados:
            linhas.append("Apps da família com a integração desligada (você não vê nem muda os dados deles): "
                          + "; ".join(f"{a['nome']} ({a['assunto']})" for a in desligados)
                          + ". Se a pessoa perguntar por um deles ou pelo assunto dele, diga que a integração dele com o CorrerIA está "
                          "desligada e que ela liga no próprio app, em Mais › Configurações › Integrações › CorrerIA. Não procure "
                          "isso nos outros apps.")
        if linhas:
            linhas.append("O nome de um app na pergunta, mesmo em minúsculas, sem acento ou pela metade (resolvia, memória, cronologia, "
                          "gerência, inventário, economia), é o app, nunca um item dentro de outro app. Para \"o que tem no <app>\", "
                          "comece pela ferramenta de resumo ou de lista dele.")
            # 1.16.1: quem procura é a IA (ela respondia "sugiro verificar no InventarIA" em vez de buscar lá)
            linhas.append("Quem procura é você: nunca diga para a pessoa verificar, conferir ou procurar num app que está ligado. "
                          "Chame a ferramenta de busca ou de lista dele e responda com o que achou. Uma pergunta sobre o que a pessoa "
                          "tem, usa ou guardou (\"o que eu tenho para…\", \"tenho algum…\", \"onde está…\") é do inventário: busque lá, "
                          "com mais de uma palavra se a primeira não achar (câmera, tripé, lente, celular). Se o assunto cabe em mais de "
                          "um app, procure em todos antes de responder. Só diga que não achou depois de procurar, e diga onde procurou.")
            cruza = self.cruzar()
            if cruza:
                linhas.append(cruza)
        return "\n".join(linhas)

    # 1.43.0 (o dono: "uma pergunta em vários apps… cruzar saldo, previsão, inventário e preços antes de responder. Pode fazer este")
    CRUZAR = (("gerencia_resumo", "o saldo em caixa e o que há investido"), ("gerencia_previsao_mes", "o gasto previsto no mês contra a média"),
              ("gerencia_contas_a_pagar", "as contas que ainda vencem"), ("inventario_buscar_itens", "se a casa já tem um igual ou parecido (e a garantia dele)"),
              ("economia_historico_precos", "o preço de hoje contra a média, se o item está na lista de compras"),
              # 1.126.0: «tenho dinheiro para X este mês e está em promoção?»: a oferta de agora e o preço em cada loja
              ("economia_promocoes", "os itens da lista em oferta agora, com a loja e até quando"),
              ("economia_preco", "o preço de hoje do item em cada loja"),
              ("cronologia_agenda", "o que já está marcado para a data"), ("resolvia_tarefas", "as tarefas ligadas ao assunto"))

    def cruzar(self):
        """A instrução das perguntas de decisão, que nenhum app responde sozinho («posso comprar uma TV nova?», «dá para viajar em
        janeiro?»): antes de responder, ler cada app ligado que tem a ver. Só cita as ferramentas que existem agora; com menos
        de dois apps para cruzar, nada."""
        ids = {f["id"] for f in self.todas()}
        tem = [(i, o) for i, o in self.CRUZAR if i in ids]
        if len({i.split("_", 1)[0] for i, _ in tem}) < 2:
            return ""
        return ("Pergunta de decisão, que nenhum app responde sozinho (\"posso comprar…?\", \"dá para…?\", \"vale a pena trocar…?\", "
                "\"cabe no mês…?\"): antes de responder, leia o que tem a ver, na mesma resposta: "
                + "; ".join(f"{i} ({o})" for i, o in tem)
                + ". Depois responda em poucas linhas: primeiro a conclusão (dá, dá com aperto ou melhor esperar), depois os números que a "
                  "sustentam, cada um com o app de onde veio, e o que você não conseguiu ver. Não invente preço nem valor: sem o preço "
                  "do que a pessoa quer comprar, pergunte quanto custa (ou pesquise na internet, se tiver essa ferramenta). A decisão é "
                  "da pessoa: não proponha mudança nenhuma sem ela pedir.")

    def recebem(self, tipo):
        """1.17.0: os ids dos apps com uma ferramenta que recebe um arquivo desse tipo (uma foto para uma tarefa)."""
        t = str(tipo or "").lower()
        return {f["app"]["app"] for f in self.todas() if t and t in (f.get("anexo") or [])}

    def achar(self, fid, lista=None):
        return next((f for f in (lista if lista is not None else self.todas()) if f["id"] == fid), None)

    def mudo(self, fid):
        """1.170.1: por que o achar não achou: o que o app da ferramenta respondeu na última leitura («O OdisseIA não respondeu agora.»).
        "" quando ele está no ar (a ferramenta não existe) ou não está ligado."""
        return next((e for a in self.apps.lista() if fid.startswith(a["app"] + "_") for e in [self.erros.get(a["app"])] if e), "")

    def usar(self, f, argumentos, pessoa, cliente, anexo=None, recusa=None):
        """Chama a ferramenta; devolve (texto, erro). erro: o app recusou (argumento inválido) ou não respondeu.
        anexo (1.17.0): a foto que a pessoa mandou há pouco; só vai para a ferramenta que recebe aquele tipo. 1.99.0: também
        a lista das fotos da mensagem (até 6): o app recebe a última em anexo e todas em anexos. Na ferramenta de anexo opcional
        (criar uma tarefa), sem foto ela funciona do mesmo jeito."""
        args = argumentos if isinstance(argumentos, dict) else {}
        fotos = [a for a in (anexo if isinstance(anexo, list) else [anexo] if anexo else []) if isinstance(a, dict)]
        anexos = None
        if f.get("anexo"):
            servem = [a for a in fotos if str(a.get("tipo") or "").lower() in f["anexo"]]
            if not fotos and not f.get("anexo_opcional"):
                return "Falta o arquivo: peça para a pessoa mandar (pelo clipe) e tente de novo.", True
            if fotos and not servem and not f.get("anexo_opcional"):  # 1.24.0: o tipo que não serve, dito com as palavras da pessoa
                return f"Esta ferramenta não recebe esse tipo de arquivo ({fotos[-1].get('tipo') or 'desconhecido'}); recebe: {', '.join(f['anexo'])}. Diga isso à pessoa.", True
            anexo, anexos = (servem[-1], servem) if servem else (None, None)
        else:
            anexo = None
        if f["app"]["app"] == PROPRIO["app"]:
            faz = next((p[1] for p in self.proprias if p[0]["nome"] == f["nome"]), None)
            try:
                return (faz(args, pessoa), False) if faz else ("Ferramenta desconhecida.", True)
            except ValueError as e:
                return str(e), True
        if f["app"]["app"] == Y.APP["app"]:
            yt = self.youtube
            if not yt:
                return "O YouTube da Tela cheia está desligado no CorrerIA.", True
            try:
                return yt[0].usar(args, yt[1], yt[2]), False
            except Y.ErroYouTube as e:
                return str(e), True
        if f["app"]["app"] == C.ID:
            casa = self.casa
            if not casa:
                return "A casa do Home Assistant está desligada no CorrerIA.", True
            try:
                return casa.usar(f["nome"], args, pessoa), False
            except C.ErroCasa as e:
                return str(e), True
        try:
            if f["nome"] == PERGUNTAR:
                return self.apps.perguntar(f["app"], str(args.get("pergunta") or "").strip()[:2000] or "Oi", [], pessoa or {}, canal="correria"), False
            return self.apps.usar(f["app"], f["nome"], args, pessoa, cliente, **({"anexo": anexo, "anexos": anexos} if anexo else {})), False
        except A.ErroFerramenta as e:
            if recusa is not None:  # 1.26.0: o app recusou os argumentos (dá para corrigir e tentar de novo)
                recusa.append(True)
            return str(e), True
        except A.ErroApp as e:
            return str(e), True


def resumo_args(args):
    """Os argumentos de uma ação em poucas palavras (quando a IA não mandou o resumo)."""
    partes = []
    for k, v in (args or {}).items():
        if v in (None, "", [], {}):
            continue
        partes.append(f"{k}: {v}" if not isinstance(v, bool) else (k if v else f"sem {k}"))
    return re.sub(r"\s+", " ", ", ".join(partes))[:200]


# 1.170.1: o que cada tipo da entrada pede, nas palavras que voltam para a IA
QUER = {"string": "um texto", "integer": "um número inteiro", "number": "um número", "boolean": "true ou false", "array": "uma lista", "object": "um objeto"}
SIM_NAO = {"true": True, "sim": True, "yes": True, "1": True, "false": False, "nao": False, "no": False, "0": False}
NUM_RE = re.compile(r"[+-]?\d+(?:[.,]\d\d?)?")  # 3, 12,50 e 12.5; o 1.234 tem duas leituras: esse, quem lê é o app


# 1.170.1: depois do que foi ignorado calado (a opção ou o campo que não existe), o que a IA faz com a resposta
LIDO_ASSIM = "Se a resposta não levou isso em conta, chame de novo com o que vale."


def conferir(f, args, muda):
    """1.170.1: os argumentos de uma IA de fora (o MCP) e os das leituras da Conversa contra a entrada que a ferramenta declara: (os
    argumentos, o que não serve, o que avisar).
    O que só tem um jeito de ler vira o tipo certo: o "false" e o "12,50" em texto (cada app fazia uma coisa: recusar, ler ou ignorar calado) e
    a lista de textos num campo de texto (ia para o nome como «['x']»). O que não serve volta com o que mandar: um objeto no lugar de um texto
    dava erro 500. A opção que não existe só avisa, porque há app que aceita mais do que declara («mês» em dias, semanas e meses). O que falta,
    a faixa de um número e o campo que não existe, cada app recusa sozinho; nas daqui (a casa e o CorrerIA), o campo que não existe é recusado
    nas que mudam (muda) e avisado nas que leem, e o null é o mesmo que não mandar."""
    daqui = f["app"]["app"] in (PROPRIO["app"], C.ID, Y.APP["app"])
    ruins, avisos = [], []

    def dobra(v):
        return re.sub(r"[\s-]+", "_", C.dobrar(str(v)).strip())

    def objeto(entrada, v, onde=""):
        campos, certo = entrada.get("properties"), {}
        if not isinstance(campos, dict):
            return v
        for k, x in v.items():
            p = campos.get(k)
            if daqui and (x is None or x == "" and p and p.get("type") != "string"):
                continue
            if daqui and not p:
                (ruins if muda else avisos).append(f"{onde}{k} não existe nesta ferramenta (os campos: {', '.join(campos) or 'nenhum'})")
            certo[k] = valor(p, x, f"{onde}{k}") if isinstance(p, dict) else x
        return certo

    def valor(p, v, nome):
        tipo = p.get("type") if isinstance(p.get("type"), str) else ""
        if v in (None, "") or tipo not in QUER:
            return v
        serve = True
        if tipo == "boolean" and not isinstance(v, bool):
            v = SIM_NAO.get(dobra(v))
            serve = v is not None
        elif tipo in ("integer", "number"):
            if isinstance(v, str) and NUM_RE.fullmatch(v.strip()):
                v = float(v.strip().replace(",", "."))
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            serve = not isinstance(v, (bool, dict, list)) and (not isinstance(v, str) or tipo == "number" and bool(re.search(r"\d", v)))
        elif tipo == "string":
            if isinstance(v, list) and not any(isinstance(x, (dict, list)) for x in v):
                v = ", ".join(str(x) for x in v if x is not None)
            serve = not isinstance(v, (dict, list))
        elif tipo == "array":
            itens = p.get("items") if isinstance(p.get("items"), dict) else {}
            serve = isinstance(v, (list, str)) or not isinstance(v, dict) and itens.get("type") != "object"
            if isinstance(v, list):
                v = [valor(itens, x, f"{nome}[{n}]") for n, x in enumerate(v, 1)]
        elif tipo == "object":
            serve = isinstance(v, (dict, str))
            if isinstance(v, dict):
                v = objeto(p, v, nome + ".")
        if not serve:
            ruins.append(f"{nome} tem de ser {QUER[tipo]}")
        elif isinstance(p.get("enum"), list) and v not in p["enum"]:
            igual = next((o for o in p["enum"] if dobra(o) == dobra(v)), None)
            if igual is not None:
                v = igual
            elif not daqui:  # as daqui recusam sozinhas
                avisos.append(f"{nome} não tem a opção «{v}» (tem: {', '.join(map(str, p['enum']))})")
        return v

    return objeto(f["entrada"], args), ruins, avisos
