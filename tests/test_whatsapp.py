"""whatsapp.py: a assinatura do webhook, as mensagens no que a Meta manda, o texto no jeito do WhatsApp, os números do
Brasil (com e sem o 9) e o cliente da Graph API (contra uma Meta de mentira)."""
import hashlib
import hmac
import json
import threading
import unittest
import unittest.mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from tests.base import MetaFalsa, ServidorFalso, porta_livre, ANA, ANA_WA
import whatsapp as W


def entrega(*mensagens, numero_id=MetaFalsa.NUMERO_ID, contatos=None, statuses=None):
    v = {"messaging_product": "whatsapp", "metadata": {"display_phone_number": "554140000000", "phone_number_id": numero_id},
         "contacts": contatos if contatos is not None else [{"profile": {"name": "Ana Exemplo"}, "wa_id": ANA_WA}], "messages": list(mensagens)}
    if statuses:
        v = {"messaging_product": "whatsapp", "metadata": v["metadata"], "statuses": statuses}
    return {"object": "whatsapp_business_account", "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": v}]}]}


def texto(corpo, de=ANA_WA, mid="wamid.1"):
    return {"from": de, "id": mid, "timestamp": "1762600000", "type": "text", "text": {"body": corpo}}


class TestAssinatura(unittest.TestCase):
    def test_hmac_sha256_com_a_chave_secreta(self):
        corpo = b'{"object":"whatsapp_business_account"}'
        sig = "sha256=" + hmac.new(b"segredo-do-app", corpo, hashlib.sha256).hexdigest()
        self.assertTrue(W.assinatura_ok("segredo-do-app", corpo, sig))
        self.assertTrue(W.assinatura_ok("segredo-do-app", corpo, sig.upper().replace("SHA256=", "sha256=")))
        self.assertFalse(W.assinatura_ok("outro", corpo, sig))
        self.assertFalse(W.assinatura_ok("segredo-do-app", corpo, "sha256=é" + sig[8:]), "a revisão: fora do ASCII é recusada, sem TypeError")
        self.assertFalse(W.assinatura_ok("segredo-do-app", corpo + b" ", sig), "o corpo exato")
        for ruim in ("", None, "md5=abc", sig[7:]):
            self.assertFalse(W.assinatura_ok("segredo-do-app", corpo, ruim))
        self.assertFalse(W.assinatura_ok("", corpo, sig), "sem a chave secreta, nada passa")


class TestMensagens(unittest.TestCase):
    def test_tira_as_mensagens_e_o_nome(self):
        e = entrega(texto("Quanto gastei?"), texto("e ontem?", mid="wamid.2"))
        lista = list(W.mensagens(e))
        self.assertEqual([(n, m["id"], nome) for n, m, nome in lista], [(MetaFalsa.NUMERO_ID, "wamid.1", "Ana Exemplo"), (MetaFalsa.NUMERO_ID, "wamid.2", "Ana Exemplo")])

    def test_ignora_o_que_nao_e_mensagem(self):
        self.assertEqual(list(W.mensagens({"object": "page"})), [])
        self.assertEqual(list(W.mensagens(None)), [])
        e = entrega(texto("oi"))
        e["entry"][0]["changes"][0]["field"] = "account_update"
        self.assertEqual(list(W.mensagens(e)), [])
        self.assertEqual(list(W.mensagens(entrega({"id": "x"}, "lixo", contatos=[]))), [], "sem quem mandou")
        self.assertEqual(list(W.mensagens({"object": "whatsapp_business_account", "entry": [None, {"changes": [None]}]})), [])

    def test_falhas_de_entrega(self):
        e = entrega(statuses=[{"id": "wamid.r", "status": "failed", "recipient_id": ANA_WA, "errors": [{"code": 131047, "title": "Re-engagement message"}]},
                              {"id": "wamid.s", "status": "delivered", "recipient_id": ANA_WA},
                              {"status": "failed", "recipient_id": "1", "errors": [{"code": 999, "title": "Outro erro"}]}])
        self.assertEqual(list(W.falhas(e)), [(ANA_WA, W.ERROS[131047]), ("1", "Outro erro")])
        self.assertEqual(list(W.falhas([])), [])

    def test_texto_da_mensagem(self):
        self.assertEqual(W.texto_da_mensagem(texto("oi")), "oi")
        self.assertEqual(W.texto_da_mensagem({"type": "button", "button": {"text": "Sim"}}), "Sim")
        self.assertEqual(W.texto_da_mensagem({"type": "interactive", "interactive": {"list_reply": {"title": "Opção A"}}}), "Opção A")
        for t in ("audio", "image", "document", "sticker", "location", "reaction"):
            self.assertIsNone(W.texto_da_mensagem({"type": t}), t)


class TestTexto(unittest.TestCase):
    def test_markdown_para_o_whatsapp(self):
        self.assertEqual(W.para_whatsapp("Você gastou **R$ 1.234,56** em __novembro__."), "Você gastou *R$ 1.234,56* em _novembro_.")
        self.assertEqual(W.para_whatsapp("## Resumo\n\n\n\nVeja [o app](https://exemplo.com/a)."), "*Resumo*\n\nVeja o app (https://exemplo.com/a).")
        self.assertEqual(W.para_whatsapp(None), "")

    def test_partes(self):
        self.assertEqual(W.partes("curto"), ["curto"])
        longo = "\n\n".join(["parágrafo " * 30] * 20)
        p = W.partes(longo, 1000)
        self.assertTrue(all(len(x) <= 1000 for x in p))
        self.assertEqual(" ".join(p).split(), longo.split(), "nada se perde")
        self.assertEqual(W.partes("x" * 2500, 1000), ["x" * 1000, "x" * 1000, "x" * 500], "sem espaço: corta no limite")
        self.assertEqual(W.partes(""), [])


class TestNumeros(unittest.TestCase):
    def test_com_e_sem_o_9(self):
        self.assertTrue(W.mesmo_numero(ANA, ANA_WA))
        self.assertTrue(W.mesmo_numero("+55 (11) 98765-0001", ANA_WA))
        self.assertFalse(W.mesmo_numero(ANA, "5511987650002"))
        self.assertFalse(W.mesmo_numero("", ""))
        self.assertEqual(W.canonico("14155550100"), "14155550100", "de fora do Brasil, como está")
        self.assertEqual(W.canonico("551134560000"), "551134560000", "fixo")


class TestCliente(unittest.TestCase):
    def setUp(self):
        self.meta = MetaFalsa()
        self.addCleanup(self.meta.fechar)
        self.wa = W.WhatsApp(MetaFalsa.NUMERO_ID, "token-teste-123", self.meta.url)

    def test_texto(self):
        ids = self.wa.texto(ANA_WA, "Você gastou **R$ 10**.")
        self.assertEqual(ids, ["wamid.resp"])
        m, p, h, c = self.meta.pedidos[0]
        self.assertEqual((m, p, h["Authorization"]), ("POST", f"/{MetaFalsa.NUMERO_ID}/messages", "Bearer token-teste-123"))
        self.assertEqual(c, {"messaging_product": "whatsapp", "recipient_type": "individual", "to": ANA_WA, "type": "text",
                             "text": {"preview_url": False, "body": "Você gastou *R$ 10*."}})

    def test_texto_longo_vai_em_partes(self):
        self.wa.texto(ANA_WA, "\n\n".join(["palavra " * 100] * 12))
        self.assertGreater(len(self.meta.textos()), 1)
        self.assertTrue(all(len(t) <= W.LIMITE for _, t in self.meta.textos()))

    def test_botoes(self):
        """1.10.0: o Sim e o Não em botões de resposta; um texto maior que o corpo dos botões (1024) vai antes, em texto."""
        ids = self.wa.botoes(ANA_WA, "Vou fazer isto:\n- Lançar **R$ 10**", (("sim", "Sim"), ("nao", "Não")))
        self.assertEqual(ids, ["wamid.resp"])
        c = self.meta.pedidos[0][3]
        self.assertEqual(c, {"messaging_product": "whatsapp", "recipient_type": "individual", "to": ANA_WA, "type": "interactive",
                             "interactive": {"type": "button", "body": {"text": "Vou fazer isto:\n- Lançar *R$ 10*"},
                                             "action": {"buttons": [{"type": "reply", "reply": {"id": "sim", "title": "Sim"}},
                                                                    {"type": "reply", "reply": {"id": "nao", "title": "Não"}}]}}})
        self.meta.pedidos.clear()
        self.wa.botoes(ANA_WA, "\n\n".join(["palavra " * 60] * 6), (("sim", "Sim"), ("nao", "Não")))
        tipos = [c["type"] for m, p, h, c in self.meta.pedidos]
        self.assertEqual(tipos[-1], "interactive")
        self.assertIn("text", tipos)
        self.assertTrue(all(len(t) <= W.LIMITE_BOTOES for _, t in self.meta.textos()[-1:]))
        # o toque num botão chega como uma resposta: vale o título
        self.assertEqual(W.texto_da_mensagem({"type": "interactive", "interactive": {"type": "button_reply", "button_reply": {"id": "sim", "title": "Sim"}}}), "Sim")
        # 1.158.0: o Sim e o Não levam o código da mudança; os outros botões e os textos, não
        for bid, cod in (("sim:1a2b3c4d", "1a2b3c4d"), ("nao:1a2b3c4d", "1a2b3c4d"), ("proxima", "")):
            self.assertEqual(W.mudanca_do_botao({"type": "interactive", "interactive": {"type": "button_reply", "button_reply": {"id": bid}}}), cod)
        self.assertEqual(W.mudanca_do_botao({"type": "text", "text": {"body": "sim:1"}}), "")

    def test_lida_e_digitando(self):
        self.wa.lida("wamid.1")
        self.wa.lida("wamid.2", digitando=False)
        self.assertEqual(self.meta.lidas(), [{"messaging_product": "whatsapp", "status": "read", "message_id": "wamid.1", "typing_indicator": {"type": "text"}},
                                             {"messaging_product": "whatsapp", "status": "read", "message_id": "wamid.2"}])

    def test_conferir(self):
        self.assertEqual(self.wa.conferir(), {"numero": "+55 11 4000-0000", "nome": "CorrerIA Code"})
        self.assertEqual(self.meta.pedidos[0][1], f"/{MetaFalsa.NUMERO_ID}?fields=display_phone_number,verified_name")

    def test_1_139_conferir_tambem_a_chave_secreta(self):
        """1.139.0: com a chave secreta, o Conferir manda o appsecret_proof (HMAC-SHA256 do token com a chave); a Meta
        recusa quando a chave não é a do app do token, e o erro diz onde copiar a certa."""
        prova = hmac.new(b"segredo-do-app", self.wa.token.encode(), hashlib.sha256).hexdigest()
        self.wa.conferir("segredo-do-app")
        self.assertEqual(self.meta.pedidos[-1][1], f"/{MetaFalsa.NUMERO_ID}?fields=display_phone_number,verified_name&appsecret_proof={prova}")
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}"] = (400, {"error": {"message": "Invalid appsecret_proof provided in the API argument", "code": 100}})
        with self.assertRaises(W.ErroWhatsApp) as e:
            self.wa.conferir("outra-chave")
        self.assertEqual((str(e.exception), e.exception.codigo), (W.SEGREDO_ERRADO, 100))

    def test_1_139_conta_travada_em_portugues(self):
        """1.139.0: o 131031 (a Meta travou a conta), no envio e no aviso de mensagem que não chegou."""
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}/messages"] = (400, {"error": {"message": "Business Account locked", "code": 131031}})
        with self.assertRaisesRegex(W.ErroWhatsApp, "^A Meta travou a conta do WhatsApp Business. No WhatsApp Manager, faça o que o aviso da conta pede"):
            self.wa.texto(ANA_WA, "oi")
        st = [{"status": "failed", "recipient_id": ANA_WA, "errors": [{"code": 131031, "title": "Business Account locked"}]}]
        self.assertEqual(list(W.falhas(entrega(statuses=st))), [(ANA_WA, W.ERROS[131031])])

    def test_erros_da_meta_em_portugues(self):
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}/messages"] = (401, {"error": {"message": "Error validating access token", "code": 190}})
        with self.assertRaises(W.ErroWhatsApp) as e:
            self.wa.texto(ANA_WA, "oi")
        self.assertEqual((str(e.exception), e.exception.codigo), (W.ERROS[190], 190))
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}/messages"] = (400, {"error": {"message": "Algo novo", "code": 4242}})
        with self.assertRaisesRegex(W.ErroWhatsApp, "^Algo novo$"):
            self.wa.texto(ANA_WA, "oi")
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}/messages"] = (500, "não é json")
        with self.assertRaisesRegex(W.ErroWhatsApp, "^A Meta não respondeu. Espere um pouco e tente de novo.$") as e:
            self.wa.texto(ANA_WA, "oi")
        self.assertIn("A Meta respondeu 500", e.exception.tecnico, "1.158.0: o código, só no registro")

    def test_midia(self):
        self.meta.rotas["/MIDIA1"] = (200, {"url": self.meta.url + "/arquivo/MIDIA1", "mime_type": "audio/ogg; codecs=opus", "file_size": 4})
        self.meta.rotas["/arquivo/MIDIA1"] = (200, b"OggS")
        self.assertEqual(self.wa.midia("MIDIA1"), (b"OggS", "audio/ogg"))
        self.assertEqual(self.meta.pedidos[1][2]["Authorization"], "Bearer token-teste-123", "o arquivo só abre com o token")
        self.meta.rotas["/MIDIA2"] = (200, {"url": self.meta.url + "/x", "file_size": W.MAX_MIDIA + 1})
        with self.assertRaisesRegex(W.ErroWhatsApp, "passa de 20 MB"):
            self.wa.midia("MIDIA2")
        self.meta.rotas["/MIDIA3"] = (200, {"mime_type": "image/jpeg"})
        with self.assertRaisesRegex(W.ErroWhatsApp, "A Meta não deu o arquivo."):
            self.wa.midia("MIDIA3")
        self.meta.rotas["/MIDIA4"] = (200, {"url": f"http://127.0.0.1:{porta_livre()}/x"})
        with self.assertRaisesRegex(W.ErroWhatsApp, "^A Meta não deu o arquivo. Mande de novo, por favor.$") as e:
            self.wa.midia("MIDIA4")
        self.assertIn("Não consegui baixar o arquivo", e.exception.tecnico)
        with unittest.mock.patch.object(W, "MAX_MIDIA", 2):
            self.meta.rotas["/MIDIA5"] = (200, {"url": self.meta.url + "/arquivo/MIDIA1"})
            with self.assertRaisesRegex(W.ErroWhatsApp, "passa de 20 MB"):
                self.wa.midia("MIDIA5")

    def test_o_arquivo_que_chega_pela_metade(self):
        """1.169.0: a internet cai no meio do arquivo: a foto cortada não é guardada como se fosse a inteira."""
        class Metade(BaseHTTPRequestHandler):
            log_message = lambda *a: None

            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Length", "200002")
                self.end_headers()
                self.wfile.write(b"x" * 70_000)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Metade)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.meta.rotas["/MIDIA6"] = (200, {"url": f"http://127.0.0.1:{srv.server_address[1]}/x", "mime_type": "image/jpeg"})
        with self.assertRaisesRegex(W.ErroWhatsApp, "^A Meta não deu o arquivo. Mande de novo, por favor.$"):
            self.wa.midia("MIDIA6")

    def test_sem_configurar_e_sem_rede(self):
        with self.assertRaisesRegex(W.ErroWhatsApp, "Falta configurar"):
            W.WhatsApp("", "", self.meta.url).texto(ANA_WA, "oi")
        with self.assertRaisesRegex(W.ErroWhatsApp, "^A Meta não respondeu. Espere um pouco e tente de novo.$") as e:
            W.WhatsApp("1", "token-teste", f"http://127.0.0.1:{porta_livre()}", timeout=2).conferir()
        self.assertIn("Não consegui falar com a Meta (", e.exception.tecnico, "1.158.0: o erro da rede, em inglês, só no registro")


if __name__ == "__main__":
    unittest.main()
