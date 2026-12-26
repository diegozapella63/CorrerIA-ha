"""O servidor MCP (Model Context Protocol) do CorrerIA: o Claude e o Gemini chamam POST /mcp (Streamable HTTP, só com
respostas JSON, sem sessão) com JSON-RPC 2.0. Aqui só o protocolo: initialize, ping, tools/list e tools/call, com as
ferramentas de todos os apps (ferramentas.Ferramentas). O login (OAuth) fica no oauth.py e o HTTP no server.py."""
import json

import ferramentas as F

VERSOES = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
# 1.158.0: o que espera o Sim da pessoa (Servidor.espera_sim) não é feito por aqui: numa IA de fora não há onde tocar no Sim
SO_NA_CONVERSA = "Não fiz: abrir, destrancar e mexer no alarme esperam o Sim da pessoa. Peça na Conversa do CorrerIA."
# 1.166.0 (CO-R41): a conexão aprovada em Só ver lê e não muda nada: as ferramentas que mudam não vão na lista dela, e a chamada
# direta (a lista de antes, que a IA guardou) para aqui, sem chegar ao app. Sem a escolha (as conexões de antes), Ver e mudar
_ONDE_TROCA = "pedir na Conversa do CorrerIA ou trocar esta conexão para Ver e mudar no CorrerIA, em Configurações › MCP."
SO_VER = "Não fiz: esta conexão é de Só ver, ela lê e não muda nada. Diga para a pessoa " + _ONDE_TROCA
SO_VER_INSTRUCOES = ("Esta conexão é de Só ver: você lê os apps e a casa, mas não grava, não apaga e não mexe em nada. Se a pessoa pedir uma "
                     "mudança, diga para ela " + _ONDE_TROCA)
# 1.170.1: depois do que foi ignorado calado (a opção ou o campo que não existe), o que a IA faz com a resposta
LIDO_ASSIM = "Se a resposta não levou isso em conta, chame de novo com o que vale."
FEITO_ASSIM = "Já foi feito assim: se ficou errado, corrija o que foi feito, sem fazer outro."


class Erro(Exception):
    def __init__(self, codigo, msg):
        super().__init__(msg)
        self.codigo = codigo


def _erro(mid, codigo, msg):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": codigo, "message": msg}}


def muda(f):
    """A ferramenta grava ou apaga num app, ou age sem gravar (age: o vídeo que abre na TV; a pergunta à IA de um app, que pode
    gravar lá; a de um app que não diz se grava). É o que o Só ver deixa de fora."""
    return bool(f["grava"] or f["apaga"] or f.get("age"))


def ferramenta_mcp(f, no_celular=False):
    """Uma ferramenta de app no formato do MCP, com o app no nome, no título e na descrição. no_celular (1.168.0): o Aprovar no
    celular está ligado."""
    nome_app = f["app"]["nome"]
    # direto: a ferramenta da casa (casa_comando), que na Conversa faz na hora menos o que espera o sim
    so_la = ("" if not f.get("direto") else
             " Por este conector, o que espera o sim vai ao celular de quem aprova, e o que volta daqui diz se a pessoa deixou." if no_celular else
             " Por este conector, o que espera o sim não é feito: diga para a pessoa pedir na Conversa do CorrerIA.")
    return {"name": f["id"], "title": f"{f['titulo']} ({nome_app})", "description": f"{nome_app}: {f['descricao']}{so_la}",
            "inputSchema": f["entrada"],
            "annotations": {"title": f"{f['titulo']} ({nome_app})", "readOnlyHint": not f["grava"], "destructiveHint": bool(f["apaga"]),
                            "idempotentHint": not f["grava"], "openWorldHint": False}}


class Servidor:
    """tratar(mensagem, quem) → a resposta (ou None para notificações). quem: {id, pessoa, cliente, so_ver} da conexão."""

    def __init__(self, ferramentas, versao, instrucoes_base, ao_gravar=None, lembrancas=None, espera_sim=None, aprovacoes=None):
        self.ferr, self.versao, self.base = ferramentas, versao, instrucoes_base  # base: o texto, ou uma função que o devolve
        self.lembrancas = lembrancas  # 1.28.0: lembrancas() -> o que a casa pediu para lembrar, também para a IA conectada
        self.ao_gravar = ao_gravar  # ao_gravar(quem, ferramenta, argumentos, texto, erro): o registro da tela
        self.espera_sim = espera_sim  # 1.158.0: espera_sim(ferramenta, argumentos) -> este pedido só com o Sim da pessoa?
        self.aprovacoes = aprovacoes  # 1.168.0 (CO-R44): aprovar.Aprovacoes, o Sim no celular; sem ele, a recusa de sempre

    def instrucoes(self, so_ver=False):
        apps = self.ferr.instrucoes()
        fatos = [x for x in (self.lembrancas() if self.lembrancas else []) if str(x).strip()]
        base = self.base() if callable(self.base) else self.base
        return ((SO_VER_INSTRUCOES + "\n\n" if so_ver else "") + base + ("\n\nOs apps:\n" + apps if apps else "\n\nNenhum app ligado ainda: em cada app, ligue a opção CorrerIA.")
                + ("\n\nO que a casa pediu para lembrar (vale em toda conversa):\n" + "\n".join(f"- {x}" for x in fatos) if fatos else ""))

    def tratar(self, msg, quem):
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
            if isinstance(msg, dict) and ("result" in msg or "error" in msg):
                return None  # resposta do cliente a algo que não pedimos: ignora
            return _erro(msg.get("id") if isinstance(msg, dict) else None, -32600, "Pedido inválido.")
        mid, metodo, params = msg.get("id"), msg["method"], msg.get("params") if isinstance(msg.get("params"), dict) else {}
        notificacao = "id" not in msg
        try:
            r = self._metodo(metodo, params, quem)
        except Erro as e:
            return None if notificacao else _erro(mid, e.codigo, str(e))
        if notificacao:
            return None
        return {"jsonrpc": "2.0", "id": mid, "result": r}

    def _metodo(self, metodo, params, quem):
        so_ver = quem.get("so_ver") is True
        if metodo == "initialize":
            pedida = str(params.get("protocolVersion") or "")
            return {"protocolVersion": pedida if pedida in VERSOES else VERSOES[1],
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "correria", "title": "CorrerIA", "version": self.versao},
                    "instructions": self.instrucoes(so_ver)}
        if metodo == "ping":
            return {}
        if metodo.startswith("notifications/"):
            return {}
        if metodo == "tools/list":
            # 1.17.0: as que recebem a foto da conversa ficam de fora: por aqui não há como mandar a foto
            # 1.99.0: a de anexo opcional (criar uma tarefa) também vai: por aqui ela só não leva foto
            no_celular = bool(self.aprovacoes) and self.aprovacoes.ligado()
            return {"tools": [ferramenta_mcp(f, no_celular) for f in self.ferr.todas() if (not f.get("anexo") or f.get("anexo_opcional")) and not (so_ver and muda(f))]}
        if metodo == "tools/call":
            nome, args = params.get("name"), params.get("arguments")
            if args is not None and not isinstance(args, dict):
                raise Erro(-32602, "arguments deve ser um objeto.")
            f = self.ferr.achar(str(nome or ""))
            if not f:
                mudo = self.ferr.mudo(str(nome or ""))  # 1.170.1: a ferramenta existe, o app dela é que não respondeu
                if mudo:
                    return {"content": [{"type": "text", "text": mudo}], "isError": True}
                raise Erro(-32602, f"Ferramenta desconhecida: {nome}.")
            recusada = so_ver and muda(f)
            anotar = f["grava"] or recusada
            args, ruins, avisos = (args or {}, [], []) if recusada else F.conferir(f, args or {}, muda(f))
            if recusada:
                texto, erro = SO_VER, True
            elif ruins:  # 1.170.1: nem chegou ao app: volta só para a IA, sem ir para as Últimas mudanças
                texto, erro, anotar = f"Não fiz: {'; '.join(ruins[:8])}.", True, False
            elif self.espera_sim and self.espera_sim(f, args):
                # 1.168.0: com o Aprovar no celular, o Sim ou o Não de quem aprova; quem foi perguntado ele mesmo anota
                texto, erro, anotar = (self.aprovacoes and self.aprovacoes.pedir(quem, args.get("pedido"))) or (SO_NA_CONVERSA, True, True)
            else:
                texto, erro = self.ferr.usar(f, args, quem.get("pessoa"), quem.get("cliente") or "MCP")
            if anotar and self.ao_gravar:
                self.ao_gravar(quem, f, args, texto, erro)
            if avisos and not erro:
                texto = f"Atenção: {'; '.join(avisos[:8])}. {FEITO_ASSIM if muda(f) else LIDO_ASSIM}\n\n{texto}"
            return {"content": [{"type": "text", "text": texto}], "isError": bool(erro)}
        if metodo in ("resources/list", "resources/templates/list"):
            return {"resources" if metodo == "resources/list" else "resourceTemplates": []}
        if metodo == "prompts/list":
            return {"prompts": []}
        raise Erro(-32601, f"Método desconhecido: {metodo}.")

    def http(self, corpo, quem):
        """O corpo de um POST /mcp → (status, corpo da resposta ou None). Aceita um pedido ou uma lista (2025-03-26)."""
        try:
            dados = json.loads(corpo or b"null")
        except ValueError:
            return 400, _erro(None, -32700, "JSON inválido.")
        if isinstance(dados, list):
            if not dados:
                return 400, _erro(None, -32600, "Lista vazia.")
            resp = [r for r in (self.tratar(m, quem) for m in dados[:50]) if r is not None]
            return (200, resp) if resp else (202, None)
        r = self.tratar(dados, quem)
        return (200, r) if r is not None else (202, None)
