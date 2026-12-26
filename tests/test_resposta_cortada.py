"""1.169.0: a resposta que se corta no meio (a internet cai com o texto a caminho) é um http.client.IncompleteRead, que não é um
OSError: passava dos «except» de rede e virava o erro geral do app. Agora diz a frase de quem não respondeu. Contra um servidor
de mentira em 127.0.0.1, sem rede."""
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from tests import base  # noqa: F401  (põe correria/app no caminho)
import notebook
import provedores
import whatsapp
import youtube


class Corta(BaseHTTPRequestHandler):
    """Diz que manda 5000 bytes, manda 10 e fecha."""

    def log_message(self, *a):
        pass

    def _corta(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", "5000")
        self.end_headers()
        self.wfile.write(b'{"data": [')

    do_GET = do_POST = do_DELETE = _corta


class RecusaCortada(Corta):
    """A recusa (o código do endereço) com o corpo cortado no meio."""

    def _corta(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.send_response(self.server.codigo)
        self.send_header("Content-Length", "5000")
        self.end_headers()
        self.wfile.write(b'{"error": {')

    do_GET = do_POST = do_DELETE = _corta


class RespostaCortada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Corta)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_as_ias(self):
        with mock.patch.object(provedores, "GEMINI_API", self.url), self.assertRaises(provedores.ErroProvedor) as e:
            provedores.gemini_pedir("chave", "GET", "models")
        self.assertEqual((e.exception.status, str(e.exception)), (503, "O Google não respondeu agora."))
        with mock.patch.object(provedores, "CLAUDE_API", self.url), self.assertRaises(provedores.ErroProvedor) as e:
            provedores.claude_pedir("chave", "POST", "/v1/messages", {})
        self.assertEqual((e.exception.status, str(e.exception)), (503, "A Anthropic não respondeu agora."))

    def test_o_whatsapp(self):
        w = whatsapp.WhatsApp("123", "token", base=self.url)
        with self.assertRaises(whatsapp.ErroWhatsApp) as e:
            w.texto(base.ANA, "Oi")
        self.assertEqual(str(e.exception), whatsapp.NAO_RESPONDEU)

    def test_o_youtube(self):
        with mock.patch.object(youtube, "API", self.url), mock.patch.object(youtube, "OEMBED", self.url):
            with self.assertRaises(youtube.ErroYouTube) as e:
                youtube.buscar("chave", "música calma")
            self.assertEqual(str(e.exception), "O YouTube não respondeu. Tente de novo.")
            self.assertEqual(youtube.titulo({"id": "abcdefghijk"}), {"titulo": "", "canal": "", "embutivel": True})

    def test_a_recusa_cortada_no_meio(self):
        """O código que chegou já diz o que houve: a frase é a dele, não o erro geral do app."""
        srv = ThreadingHTTPServer(("127.0.0.1", 0), RecusaCortada)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url, app = f"http://127.0.0.1:{srv.server_address[1]}", {"app": "gerencia", "nome": "GerencIA", "url": "", "chave": "k"}
        app["url"] = url
        srv.codigo = 401
        with mock.patch.object(provedores, "GEMINI_API", url), self.assertRaises(provedores.ErroProvedor):
            provedores.gemini_pedir("chave", "GET", "models")
        with mock.patch.object(provedores, "CLAUDE_API", url), self.assertRaisesRegex(provedores.ErroProvedor, "A Anthropic recusou a chave do Claude"):
            provedores.claude_pedir("chave", "POST", "/v1/messages", {})
        with self.assertRaisesRegex(whatsapp.ErroWhatsApp, whatsapp.NAO_RESPONDEU):
            whatsapp.WhatsApp("123", "token", base=url).texto(base.ANA, "Oi")
        with mock.patch.object(youtube, "API", url), self.assertRaisesRegex(youtube.ErroYouTube, "A chave do YouTube não vale"):
            youtube.buscar("chave", "música calma")
        srv.codigo = 529
        esperas = []
        with mock.patch.object(provedores, "CLAUDE_API", url), mock.patch.object(provedores, "dormir", esperas.append), self.assertRaises(provedores.ErroProvedor):
            provedores.claude_pedir("chave", "POST", "/v1/messages", {}, tentativas=2)
        self.assertEqual(len(esperas), 2, "o Claude ocupado ganha as novas tentativas")


if __name__ == "__main__":
    unittest.main()
