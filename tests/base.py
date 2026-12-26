"""Ajuda dos testes do CorrerIA: o caminho do app, pastas temporárias, um servidor HTTP de mentira (a Meta e os apps
da família) e o servidor do CorrerIA com tudo em pastas temporárias. Pessoas e números inventados (Ana, Beto)."""
import atexit
import importlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(RAIZ, "correria", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)
# 1.159.0: nenhum teste fala com o Google nem com a Anthropic de verdade, nem o que esquece de pôr os de mentira (o main() lê a
# lista de modelos sozinho): sem eles, os dois ficam num endereço que não responde
os.environ["CORRERIA_GEMINI_API"] = os.environ["CORRERIA_CLAUDE_API"] = "http://127.0.0.1:9"

ANA = "5511987650001"     # com o 9 do celular
ANA_WA = "551187650001"   # como o WhatsApp manda (sem o 9)
BETO = "5521912340002"


# 1.160.0: quem administra o Home Assistant de mentira (a resposta do config/auth/list): a Ana; o Beto, não
CASA_ADM = [{"id": "u-ana", "is_owner": True, "group_ids": ["system-admin"]}, {"id": "u-beto", "is_owner": False, "group_ids": ["system-users"]}]


def pelo_painel(servidor):
    """Como na casa, sem o modo de desenvolvimento: o pedido do teste, que sai do 127.0.0.1, conta como vindo do painel do Home Assistant."""
    return mock.patch.multiple(servidor, DEV=False, PERMITIDOS={"127.0.0.1"})


def diz_quem_administra(teste, servidor, usuarios=None):
    """O Home Assistant de mentira responde quem administra a casa (CASA_ADM) ou, com um erro em usuarios, não responde."""
    def comando(url, token, cmd, timeout=10):
        assert cmd == {"type": "config/auth/list"}, cmd
        if isinstance(usuarios, Exception):
            raise usuarios
        return CASA_ADM if usuarios is None else usuarios
    p = mock.patch.object(servidor.haws, "comando", comando)
    p.start()
    teste.addCleanup(p.stop)


_PASTAS = []  # as pastas sem um teste dono: saem no fim dos testes


def apagar_pasta(pasta, prazo=5.0):
    """Apaga a pasta. No Windows, um arquivo que um servidor do teste acabou de fechar pode ficar ocupado um instante
    (WinError 32): tenta de novo até ela sumir, no máximo `prazo` segundos."""
    fim = time.monotonic() + prazo
    while True:
        shutil.rmtree(pasta, ignore_errors=True)
        if not os.path.exists(pasta) or time.monotonic() > fim:
            return
        time.sleep(0.05)


def troca_insistente():
    """Para os testes de pedidos ao mesmo tempo: no Windows, trocar um arquivo que outro pedido está lendo dá «acesso negado» (WinError
    5), e aqui a troca tenta de novo até ele soltar. No add-on (Linux), quem lê não segura ninguém."""
    trocar = os.replace

    def insiste(de, para):
        fim = time.monotonic() + 5
        while True:
            try:
                return trocar(de, para)
            except PermissionError:
                if time.monotonic() > fim:
                    raise
                time.sleep(0.005)
    return mock.patch.object(os, "replace", insiste)


def remover(arquivo, prazo=5.0):
    """Apaga o arquivo, se existe. No Windows, um arquivo que uma linha de fundo do servidor ainda tem aberto (a resposta
    de um teste anterior gravando a conversa, os sensores lendo a configuração) não sai na hora (WinError 32): tenta de
    novo até sair, no máximo `prazo` segundos."""
    fim = time.monotonic() + prazo
    while True:
        try:
            os.remove(arquivo)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if time.monotonic() > fim:
                raise
            time.sleep(0.02)


def esperar_quadro(pg, url, ms=10000):
    """O frame da página cujo endereço passa em url (uma função), esperando ele aparecer: o iframe entra na página antes de
    o endereço dele carregar, e com a suíte inteira o pg.frame(url=...) logo depois às vezes vinha None."""
    fim = time.monotonic() + ms / 1000
    while True:
        f = pg.frame(url=url)
        if f is not None:
            return f
        if time.monotonic() > fim:
            raise AssertionError(f"o quadro não apareceu em {ms} ms: {[x.url for x in pg.frames]}")
        pg.wait_for_timeout(50)


def pasta_temp(teste=None):
    """Uma pasta temporária nova. Com o teste, sai no fim dele (addCleanup), também quando ele falha; sem, no fim dos
    testes. Nada fica na pasta Temp."""
    pasta = tempfile.mkdtemp(prefix="correria-teste-")
    if teste is not None:
        teste.addCleanup(apagar_pasta, pasta)
    else:
        _PASTAS.append(pasta)
    return pasta


@atexit.register
def _apagar_pastas():
    for pasta in _PASTAS:
        apagar_pasta(pasta, prazo=2.0)


def porta_livre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class ServidorFalso:
    """Um servidor HTTP numa porta livre; rotas = {caminho: (status, corpo)} ou {caminho: função(handler, corpo) -> (status,
    corpo)}. Guarda os pedidos em .pedidos (método, caminho com a busca, cabeçalhos, corpo em JSON quando der)."""

    def __init__(self, rotas=None):
        self.rotas = rotas if rotas is not None else {}
        self.pedidos = []
        dono = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _responder(self):
                n = int(self.headers.get("Content-Length") or 0)
                corpo = self.rfile.read(n) if n else b""
                try:
                    j = json.loads(corpo) if corpo else None
                except ValueError:
                    j = corpo
                dono.pedidos.append((self.command, self.path, dict(self.headers), j))
                r = dono.rotas.get(self.path.split("?")[0])
                if callable(r):
                    r = r(self, j)
                status, resp, *cab = r if r else (404, {"error": {"message": "não achei"}})  # 1.131.0: (status, corpo, {cabeçalhos})
                dados = resp if isinstance(resp, (bytes, str)) else json.dumps(resp)
                dados = dados.encode() if isinstance(dados, str) else dados
                self.send_response(status)
                for k, v in (cab[0] if cab else {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(dados)))
                self.end_headers()
                self.wfile.write(dados)

            do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = _responder

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def fechar(self):
        self.srv.shutdown()
        self.srv.server_close()


class MetaFalsa(ServidorFalso):
    """A Graph API da Meta: guarda o que o CorrerIA mandou (mensagens e "lida")."""
    NUMERO_ID = "109876543210"

    def __init__(self):
        super().__init__()
        self.rotas[f"/{self.NUMERO_ID}/messages"] = lambda h, c: (200, {"messaging_product": "whatsapp", "messages": [{"id": "wamid.resp"}]})
        self.rotas[f"/{self.NUMERO_ID}"] = (200, {"display_phone_number": "+55 11 4000-0000", "verified_name": "CorrerIA Code", "id": self.NUMERO_ID})

    def textos(self):
        """O texto de cada mensagem mandada (também o corpo das com botões), na ordem."""
        return [(c["to"], c["text"]["body"] if c.get("type") == "text" else c["interactive"]["body"]["text"])
                for m, p, h, c in self.pedidos if isinstance(c, dict) and c.get("type") in ("text", "interactive")]

    def botoes(self):
        """Os botões de cada mensagem com botões: [[(id, título)]]."""
        return [[(b["reply"]["id"], b["reply"]["title"]) for b in c["interactive"]["action"]["buttons"]]
                for m, p, h, c in self.pedidos if isinstance(c, dict) and c.get("type") == "interactive"]

    def lidas(self):
        return [c for m, p, h, c in self.pedidos if isinstance(c, dict) and c.get("status") == "read"]


def certificado(pasta):
    """Um certificado próprio (como o do Duck DNS, mas sem valer na internet) em pasta/fullchain.pem e privkey.pem."""
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost",
                    "-keyout", os.path.join(pasta, "privkey.pem"), "-out", os.path.join(pasta, "fullchain.pem")],
                   check=True, capture_output=True)


def importar_servidor(**env):
    """O server.py com as pastas temporárias (uma vez por processo; os testes mudam as variáveis do módulo)."""
    if "server" in sys.modules:
        return sys.modules["server"]
    base = pasta_temp()
    for k, sub in (("CORRERIA_DATA", "data"), ("CORRERIA_SHARE", "share"), ("CORRERIA_SSL", "ssl")):
        os.environ[k] = os.path.join(base, sub)
        os.makedirs(os.environ[k], exist_ok=True)
    os.environ.setdefault("CORRERIA_DEV", "1")
    os.environ.setdefault("CORRERIA_LOG_HTTP", "0")
    os.environ.setdefault("CORRERIA_ALBUM_SEG", "0")  # 1.99.0: sem esperar o álbum do WhatsApp (o teste dele liga)
    os.environ.pop("SUPERVISOR_TOKEN", None)
    os.environ.update(env)
    s = importlib.import_module("server")
    s.ESPACO_DE_VERDADE, s.espaco_livre = s.espaco_livre, lambda: 10 ** 12  # 1.166.0: nenhum teste depende do disco deste computador
    return s


FERRAMENTAS_FALSAS = [
    {"nome": "resumo", "titulo": "Resumo", "descricao": "O que tem hoje.", "entrada": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
     "grava": False, "apaga": False},
    {"nome": "lancar", "titulo": "Lançar gasto", "descricao": "Lança um gasto.",
     "entrada": {"type": "object", "properties": {"descricao": {"type": "string"}, "valor": {"type": "number"}}, "required": ["descricao", "valor"],
                 "additionalProperties": False}, "grava": True, "apaga": False},
    {"nome": "apagar", "titulo": "Apagar", "descricao": "Apaga um gasto.", "entrada": {"type": "object", "properties": {"id": {"type": "string"}}},
     "grava": True, "apaga": True},
]


class AppFalso(ServidorFalso):
    """Um app da família com o contrato das ferramentas (GET lista, POST chama). .feitos guarda os POST."""

    def __init__(self, nome="GerencIA", ferramentas=None, chave="chave-de-teste-" + "x" * 20):
        super().__init__()
        self.nome, self.chave, self.feitos = nome, chave, []
        lista = FERRAMENTAS_FALSAS if ferramentas is None else ferramentas

        def rota(h, c):
            if h.headers.get("Authorization") != f"Bearer {self.chave}":
                return 401, {"erro": "Chave inválida."}
            if h.command == "GET":
                return 200, {"instrucoes": f"{nome}: dicas.", "ferramentas": lista}
            self.feitos.append(c)
            if c["nome"] == "resumo":
                return 200, {"texto": f"Hoje no {nome}: 3 contas, R$ 120,00."}
            if c["nome"] == "lancar":
                if not c["argumentos"].get("valor"):
                    return 400, {"erro": "Falta o valor."}
                if c["argumentos"]["valor"] < 0:  # passa na entrada declarada e o app recusa
                    return 400, {"erro": "Categoria não encontrada: Feiras. As categorias: Mercado (c-mercado), Casa (c-casa)."}
                return 200, {"texto": f"Lançado: {c['argumentos'].get('descricao')} · R$ {c['argumentos']['valor']}. id: l1\nmais uma linha"}
            if c["nome"] == "apagar":
                return 200, {"texto": "Apagado."}
            if c["nome"] == "criar_tarefa":  # 1.75.0: como o ResolvIA, com o id no fim (para a IA)
                return 200, {"texto": f"Criada em {c['argumentos'].get('lista')}: {c['argumentos'].get('texto')}. id: todo.casa:t1"}
            if c["nome"] == "editar_tarefa":
                return 200, {"texto": "Tarefa mudada."}
            if c["nome"] == "cadastrar_por_foto":  # 1.101.0: como o InventarIA
                return 200, {"texto": f"Cadastrado pela foto: {len(c.get('anexos') or ([c['anexo']] if c.get('anexo') else []))} foto(s)."}
            return 404, {"erro": f"Ferramenta desconhecida: {c['nome']}."}
        self.rotas["/api/integracao/ferramentas"] = rota

    def publicar(self, share, app="gerencia", rota=None, recursos=None):
        os.makedirs(os.path.join(share, app), exist_ok=True)
        with open(os.path.join(share, app, "correria.json"), "w", encoding="utf-8") as f:
            json.dump({"app": app, "nome": self.nome, "assunto": "um assunto", "url": self.url, "chave": self.chave, "versao": "9.9.9",
                       "ferramentas": "/api/integracao/ferramentas", **({"rota": rota} if rota else {}),
                       **({"recursos": recursos} if recursos is not None else {})}, f)  # 1.121.0
