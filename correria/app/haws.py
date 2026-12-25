"""1.50.0: uma pergunta à API WebSocket do Home Assistant (a Energia: energy/get_prefs), falada à mão, só com a biblioteca
padrão. O resto do CorrerIA usa a API REST; o que só o WebSocket tem passa por aqui. Feito a partir do ConexaoWS do GerencIA
(gerencia/app/voz.py). 1.168.0: e fica ouvindo um evento (ouvir): o toque num botão de aviso do celular."""
import base64
import json
import os
import select
import socket
import ssl
import struct
from urllib.parse import urlparse


class ErroWS(Exception):
    pass


class Conexao:
    """Aperto de mão, autenticação, mandar e ler mensagens JSON (o ping do Home Assistant é respondido sozinho)."""

    def __init__(self, url, token, timeout=10):
        u = urlparse(url)
        seguro = u.scheme == "wss"
        self.s = socket.create_connection((u.hostname, u.port or (443 if seguro else 80)), timeout=timeout)
        self.buf = bytearray()
        try:
            if seguro:
                self.s = ssl.create_default_context().wrap_socket(self.s, server_hostname=u.hostname)
            chave = base64.b64encode(os.urandom(16)).decode()
            self.s.sendall((f"GET {u.path or '/'} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                            f"Sec-WebSocket-Key: {chave}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
            resp = b""
            while b"\r\n\r\n" not in resp:
                pedaco = self.s.recv(4096)
                if not pedaco:
                    raise ErroWS("O Home Assistant não aceitou a conexão.")
                resp += pedaco
            cab, resto = resp.split(b"\r\n\r\n", 1)
            if b" 101" not in cab.split(b"\r\n", 1)[0]:
                raise ErroWS("O Home Assistant não aceitou a conexão.")
            self.buf.extend(resto)
            self.ler()  # auth_required
            self.enviar({"type": "auth", "access_token": token})
            if self.ler().get("type") != "auth_ok":
                raise ErroWS("O Home Assistant recusou o acesso do app.")
        except BaseException:
            self.fechar()
            raise

    def _receber(self, n):
        while len(self.buf) < n:
            pedaco = self.s.recv(65536)
            if not pedaco:
                raise ErroWS("O Home Assistant fechou a conexão.")
            self.buf.extend(pedaco)
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def enviar(self, dados, op=1):
        if isinstance(dados, dict):
            dados = json.dumps(dados).encode()
        mascara, n = os.urandom(4), len(dados)
        cab = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536
                                    else bytes([0x80 | 127]) + struct.pack(">Q", n))
        self.s.sendall(cab + mascara + bytes(c ^ mascara[i % 4] for i, c in enumerate(dados)))

    def ler(self, solto=False):
        """A próxima mensagem. solto (1.168.0): depois de responder a um ping, devolve None em vez de esperar por outra."""
        texto = b""
        while True:
            b1, b2 = self._receber(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._receber(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._receber(8))[0]
            mascara = self._receber(4) if b2 & 0x80 else None
            dados = self._receber(n)
            if mascara:
                dados = bytes(c ^ mascara[i % 4] for i, c in enumerate(dados))
            if op == 8:
                raise ErroWS("O Home Assistant fechou a conexão.")
            if op == 9:
                self.enviar(dados, 10)  # ping: responde pong
                if solto and not texto:
                    return None
                continue
            texto += dados
            if b1 & 0x80:
                return json.loads(texto.decode("utf-8"))

    def chegou(self, espera):
        """1.168.0: a mensagem que chegar em até `espera` segundos, ou None: quem fica ouvindo não perde a conexão no silêncio."""
        guardado = self.buf or isinstance(self.s, ssl.SSLSocket) and self.s.pending()
        return self.ler(solto=True) if guardado or select.select([self.s], [], [], espera)[0] else None

    def fechar(self):
        for f in (lambda: self.enviar(b"", 8), self.s.close):
            try:
                f()
            except Exception:  # noqa: BLE001
                pass


def comando(url, token, cmd, timeout=10):
    """Conecta, autentica, manda o comando e devolve o resultado; ErroWS quando o Home Assistant recusa."""
    c = Conexao(url, token, timeout)
    try:
        c.enviar({"id": 1, **cmd})
        while True:
            m = c.ler()
            if m.get("id") == 1 and m.get("type") == "result":
                if not m.get("success"):
                    raise ErroWS((m.get("error") or {}).get("message") or "O Home Assistant recusou o pedido.")
                return m.get("result")
    finally:
        c.fechar()


def ouvir(url, token, evento, pronto, chegou, segue, timeout=10):
    """1.168.0: ouve um tipo de evento do Home Assistant. pronto(): ele aceitou, e daqui em diante nada se perde; chegou(o evento)
    a cada um; segue() de segundo em segundo, e quando ele diz False, acaba. ErroWS ou OSError quando a conexão cai."""
    c = Conexao(url, token, timeout)
    try:
        c.enviar({"id": 1, "type": "subscribe_events", "event_type": evento})
        while segue():
            m = c.chegou(1.0)
            if not isinstance(m, dict) or m.get("id") != 1:
                continue
            if m.get("type") == "result":
                if not m.get("success"):
                    raise ErroWS((m.get("error") or {}).get("message") or "O Home Assistant recusou o pedido.")
                pronto()
            elif m.get("type") == "event" and isinstance(m.get("event"), dict):
                chegou(m["event"])
    finally:
        c.fechar()
