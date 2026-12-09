"""server.py: o que o servidor faz com pedidos fora do comum (o HEAD numa rota da API, o byte nulo no caminho, o tamanho
do pedido que não é um número) e com as respostas (o gzip, o Vary) e a gravação dos arquivos (o temporário que não
sobra, uma vez por arquivo, a pasta no cartão)."""
import gzip
import json
import os
import socket
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor
S = importar_servidor()


def pedir(url, metodo="GET", cab=None):
    req = urllib.request.Request(url, method=metodo, headers=cab or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        with e:
            return e.code, dict(e.headers), e.read()


def bruto(porta, pedido):
    """O pedido escrito à mão: o urllib não deixa mandar um byte nulo nem um Content-Length que não é número."""
    with socket.create_connection(("127.0.0.1", porta), timeout=10) as s:
        s.sendall(pedido)
        dados = b""
        while True:
            parte = s.recv(65536)
            if not parte:
                return dados
            dados += parte


def subir(teste, classe, handler):
    srv = classe(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    teste.addCleanup(srv.server_close)
    teste.addCleanup(srv.shutdown)
    return srv.server_address[1]


class TestTela(unittest.TestCase):
    def setUp(self):
        self.porta = subir(self, ThreadingHTTPServer, S.Tela)
        self.url = f"http://127.0.0.1:{self.porta}"

    def test_head_numa_rota_da_api_e_405(self):
        st, cab, corpo = pedir(self.url + "/api/estado", "HEAD")
        self.assertEqual((st, cab.get("Allow"), corpo), (405, "GET, POST", b""), "o GET inteiro não roda à toa")
        st, cab, corpo = pedir(self.url + "/index.html", "HEAD")
        self.assertEqual((st, corpo), (200, b""), "nos arquivos da tela, o HEAD vale")
        self.assertGreater(int(cab["Content-Length"]), 0)

    def test_o_byte_nulo_no_caminho_e_404(self):
        r = bruto(self.porta, b"GET /app\x00.js HTTP/1.0\r\nConnection: close\r\n\r\n")
        self.assertTrue(r.startswith(b"HTTP/1.0 404"), r[:60])

    def test_o_vary_tambem_na_resposta_pequena(self):
        st, cab, corpo = pedir(self.url + "/api/nada", cab={"Accept-Encoding": "gzip"})
        self.assertEqual(st, 404)
        self.assertEqual(cab.get("Vary"), "Accept-Encoding")
        self.assertNotIn("Content-Encoding", cab, "menos de 1 KB vai sem comprimir")
        json.loads(corpo)

    def test_o_json_vai_no_gzip_rapido_e_o_arquivo_da_tela_no_guardado(self):
        with mock.patch.object(S.gzip, "compress", wraps=gzip.compress) as comp:
            st, cab, corpo = pedir(self.url + "/api/estado", cab={"Accept-Encoding": "gzip"})
            self.assertEqual((st, cab.get("Content-Encoding"), cab.get("Vary")), (200, "gzip", "Accept-Encoding"))
            self.assertEqual(json.loads(gzip.decompress(corpo))["versao"], S.VERSAO)
            self.assertEqual(comp.call_args.kwargs.get("compresslevel"), 1, "o que muda a cada pedido, no nível 1")
            S._gzip.cache_clear()
            comp.reset_mock()
            for _ in range(2):
                st, cab, corpo = pedir(self.url + "/app.js", cab={"Accept-Encoding": "gzip"})
                self.assertEqual((st, cab.get("Content-Encoding")), (200, "gzip"))
            self.assertEqual(comp.call_count, 1, "o arquivo da tela comprime uma vez só")
            self.assertEqual(comp.call_args.kwargs.get("compresslevel"), 6)
        self.assertIn(b"function", gzip.decompress(corpo))


class TestWebhook(unittest.TestCase):
    def setUp(self):
        self.porta = subir(self, S.ServidorWebhook, S.Webhook)

    def test_o_tamanho_que_nao_e_numero_e_400_e_o_grande_413(self):
        for cl, esperado in ((b"abc", b" 400"), (b"-5", b" 400"), (str(S.MAX_CORPO + 1).encode(), b" 413")):
            r = bruto(self.porta, b"POST /webhook HTTP/1.0\r\nContent-Length: " + cl + b"\r\nConnection: close\r\n\r\n")
            self.assertIn(esperado, r.split(b"\r\n")[0], cl)

    def test_ler_corpo(self):
        h = S.Webhook.__new__(S.Webhook)
        for cl, erro in (("abc", ValueError), ("-1", ValueError), (str(S.MAX_MCP + 1), OverflowError)):
            h.headers = {"Content-Length": cl}
            self.assertEqual(h.tamanho(), -1 if erro is ValueError else S.MAX_MCP + 1)
            with self.assertRaises(erro):
                h.ler_corpo(S.MAX_MCP)
        h.headers = {}
        self.assertEqual(h.ler_corpo(S.MAX_MCP), b"")


class TestGravar(unittest.TestCase):
    def setUp(self):
        self.pasta = os.path.join(S.DATA_DIR, "robusto")
        os.makedirs(self.pasta, exist_ok=True)
        self.arq = os.path.join(self.pasta, "x.json")

    def tearDown(self):
        for n in os.listdir(self.pasta):
            os.remove(os.path.join(self.pasta, n))
        os.rmdir(self.pasta)

    def test_a_gravacao_que_falha_nao_deixa_o_temporario(self):
        S.gravar_arquivo(self.arq, '{"a": 1}')
        with mock.patch.object(S.os, "replace", side_effect=OSError("cheio")):
            with self.assertRaises(OSError):
                S.gravar_arquivo(self.arq, '{"a": 2}')
        self.assertEqual(os.listdir(self.pasta), ["x.json"], "nenhum .tmp sobra")
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"a": 1}, "o de antes fica inteiro")

    def test_uma_trava_por_arquivo(self):
        a = S._trava_do_arquivo(self.arq)
        self.assertIs(a, S._trava_do_arquivo(os.path.join(self.pasta, "..", "robusto", "x.json")), "o mesmo arquivo, a mesma trava")
        self.assertIsNot(a, S._trava_do_arquivo(os.path.join(self.pasta, "y.json")), "outro arquivo grava junto")

    def test_firmar_a_pasta_nunca_derruba(self):
        with mock.patch.object(S.os, "open", side_effect=OSError("pasta")):
            self.assertIsNone(S._firmar_pasta(self.pasta))
        with mock.patch.object(S.os, "open", return_value=99), mock.patch.object(S.os, "fsync", side_effect=OSError("sem fsync")), \
                mock.patch.object(S.os, "close") as fechar:
            S._firmar_pasta(self.pasta)
        fechar.assert_called_once_with(99)
        with mock.patch.object(S.os, "open", return_value=98), mock.patch.object(S.os, "fsync") as fs, \
                mock.patch.object(S.os, "close"):
            S._firmar_pasta(self.pasta)
        fs.assert_called_once_with(98)


if __name__ == "__main__":
    unittest.main()
