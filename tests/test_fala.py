"""fala.py: o áudio do WhatsApp (OGG/Opus) e o do microfone da tela (PCM de 16 kHz) em texto pela fala para texto do
Home Assistant (um Home Assistant de mentira): escolher o motor que aceita o formato (o do Home Assistant Cloud primeiro),
o cabeçalho X-Speech-Content, o texto e os erros."""
import json
import unittest

from tests.base import ServidorFalso, porta_livre
import fala as F

CLOUD = {"languages": ["en-US", "pt-BR"], "formats": ["wav", "ogg"], "codecs": ["pcm", "opus"], "sample_rates": [16000], "bit_rates": [16], "channels": [1]}
WHISPER = {"languages": ["pt"], "formats": ["wav"], "codecs": ["pcm"], "sample_rates": [16000], "bit_rates": [16], "channels": [1]}



def pn(st):
    """Só o pronta e o nome do status (1.38.0: o status traz também as opções, o automático e se a escolhida sumiu)."""
    return {k: st[k] for k in ("pronta", "nome") if k in st}

class TestFala(unittest.TestCase):
    def setUp(self):
        self.ha = ServidorFalso({
            "/api/states": (200, [{"entity_id": "stt.faster_whisper", "attributes": {"friendly_name": "faster-whisper"}},
                                  {"entity_id": "stt.home_assistant_cloud", "attributes": {"friendly_name": "Home Assistant Cloud"}},
                                  {"entity_id": "light.sala", "attributes": {}}]),
            "/api/stt/stt.home_assistant_cloud": lambda h, c: (200, CLOUD) if h.command == "GET" else (200, {"result": "success", "text": "Quanto gastei este mês?"}),
            "/api/stt/stt.faster_whisper": (200, WHISPER),
        })
        self.addCleanup(self.ha.fechar)
        self.reg = []
        self.f = F.Fala(self.ha.url + "/api", "token-ha", lambda *a: self.reg.append(a))

    def test_escolhe_o_motor_que_aceita_ogg(self):
        self.assertEqual(self.f.motor(), {"id": "stt.home_assistant_cloud", "nome": "Home Assistant Cloud", "idioma": "pt-BR", "taxa": 16000})
        self.assertEqual(pn(self.f.status()), {"pronta": True, "nome": "Home Assistant Cloud"})
        n = len(self.ha.pedidos)
        self.f.motor()
        self.assertEqual(len(self.ha.pedidos), n, "guardado por 5 minutos")

    def test_audio_para_texto(self):
        self.assertEqual(self.f.texto(b"OggS-audio"), "Quanto gastei este mês?")
        m, p, h, c = self.ha.pedidos[-1]
        self.assertEqual((m, p), ("POST", "/api/stt/stt.home_assistant_cloud"))
        self.assertEqual(h["X-Speech-Content"], "format=ogg; codec=opus; sample_rate=16000; bit_rate=16; channel=1; language=pt-BR")
        self.assertEqual(h["Authorization"], "Bearer token-ha")

    def test_nenhum_aceita_ogg(self):
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = (200, WHISPER)
        st = self.f.status()
        self.assertFalse(st["pronta"])
        self.assertEqual(st["motivo"], "A fala para texto do Home Assistant (Home Assistant Cloud, faster-whisper) não aceita o áudio do WhatsApp (OGG).")
        with self.assertRaisesRegex(F.ErroFala, "não aceita o áudio do WhatsApp"):
            self.f.texto(b"OggS")

    def test_o_gemini_so_por_escolha(self):
        """1.164.0: o Gemini entra no fim da lista, nunca é o automático e serve também sem fala para texto no Home Assistant."""
        nome = ["Gemini (pelo CorrerIA)"]
        f = F.Fala(self.ha.url + "/api", "token-ha", lambda *a: None, gemini=(lambda: nome[0], lambda audio, formato: f"{formato} {len(audio)}"))
        self.assertEqual(f.status("wav")["nome"], "Home Assistant Cloud")
        self.assertEqual([o["id"] for o in f.status("wav")["opcoes"]], ["stt.home_assistant_cloud", "stt.faster_whisper", "correria.gemini"])
        self.assertEqual(f.status("wav", F.GEMINI)["nome"], "Gemini (pelo CorrerIA)")
        self.assertEqual(f.texto(bytes(32000), "wav", F.GEMINI), "wav 32000")
        self.ha.rotas["/api/states"] = (200, [])
        f.cache.clear()
        st = f.status("wav")
        self.assertEqual((st["pronta"], st["sem_motor"], [o["id"] for o in st["opcoes"]]), (False, True, ["correria.gemini"]))
        st = f.status("wav", F.GEMINI)
        self.assertEqual((st["pronta"], st["automatico"], st["escolha_sumiu"]), (True, "", False))
        nome[0] = ""
        self.assertEqual((f.status("wav", F.GEMINI)["pronta"], f.status("wav", F.GEMINI)["opcoes"]), (False, []))

    def test_idioma_e_taxa(self):
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = (200, dict(CLOUD, languages=["en", "pt-PT"], sample_rates=[48000, 8000]))
        m = self.f.motor()
        self.assertEqual((m["idioma"], m["taxa"]), ("pt-PT", 48000))

    def test_sem_fala_para_texto(self):
        self.ha.rotas["/api/states"] = (200, [{"entity_id": "light.sala"}])
        self.assertEqual(self.f.status()["motivo"], "O Home Assistant não tem fala para texto (Configurações › Assistentes de voz).")
        # sem o motor, a tela diz «Veja abaixo como ligar.»; fora do Home Assistant ou sem resposta, o motivo
        self.assertEqual((self.f.status()["sem_motor"], self.f.status()["fora"]), (True, False))
        self.assertFalse(F.Fala("http://x/api", None, print).status()["sem_motor"])
        self.assertIn("Fora do Home Assistant", F.Fala("http://x/api", None, print).status()["motivo"])
        self.assertIn("Não consegui falar com o Home Assistant", F.Fala(f"http://127.0.0.1:{porta_livre()}/api", "t", print).status()["motivo"])

    def test_o_home_assistant_reiniciando(self):
        """1.160.0: um 502 (ou uma resposta que não é a lista) não é uma casa sem fala para texto: a tela diz que o Home Assistant
        não respondeu, sem o Como configurar (fora), e o app olha de novo em 30 segundos, e não em 5 minutos."""
        normal = self.ha.rotas["/api/states"]
        for ruim in ((502, "Bad Gateway"), (200, "quebrado"), (200, {"message": "x"})):
            with self.subTest(ruim=ruim):
                self.f.cache.clear()
                self.ha.rotas["/api/states"] = ruim
                st = self.f.status()
                self.assertEqual((st["pronta"], st["sem_motor"], st["fora"], st["motivo"]),
                                 (False, False, True, "Não consegui falar com o Home Assistant. Toque em Verificar de novo."))
        self.ha.rotas["/api/states"] = normal
        self.assertTrue(self.f.status()["fora"], "guardado por um instante")
        quando, r = self.f.cache["ogg"]
        self.f.cache["ogg"] = (quando - 31, r)
        self.assertTrue(self.f.status()["pronta"], "o Home Assistant voltou")
        quando, r = self.f.cache["ogg"]
        self.f.cache["ogg"] = (quando - 31, r)
        n = len(self.ha.pedidos)
        self.f.status()
        self.assertEqual(len(self.ha.pedidos), n, "com a resposta, 5 minutos")

    def test_erros_ao_ouvir(self):
        self.f.motor()
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = lambda h, c: (415, "formato") if h.command == "POST" else (200, CLOUD)
        with self.assertRaisesRegex(F.ErroFala, r"^A fala para texto não aceitou o áudio\. Tente de novo\.$") as c:
            self.f.texto(b"OggS")
        self.assertTrue(c.exception.de_novo)
        self.assertNotIn("ogg", self.f.cache, "esquece o motor para olhar de novo")
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = lambda h, c: (500, "pane") if h.command == "POST" else (200, CLOUD)
        with self.assertRaisesRegex(F.ErroFala, r"^A fala para texto do Home Assistant falhou\. Tente de novo\.$"):
            self.f.texto(b"OggS")
        self.assertIn("500", str(self.reg[-1]), "o número, só no registro")
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = lambda h, c: (200, {"result": "error", "text": ""}) if h.command == "POST" else (200, CLOUD)
        with self.assertRaisesRegex(F.ErroFala, "Não entendi o áudio.") as c:
            self.f.texto(b"OggS")
        self.assertFalse(c.exception.de_novo, "o mesmo áudio daria no mesmo")

    def test_microfone_da_tela(self):
        """O microfone da conversa: PCM de 16 kHz, 16 bits, mono, como o Assist; qualquer motor com wav/pcm em 16 kHz."""
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = (200, dict(CLOUD, formats=["ogg"], codecs=["opus"]))
        self.ha.rotas["/api/stt/stt.faster_whisper"] = lambda h, c: (200, WHISPER) if h.command == "GET" else (200, {"result": "success", "text": "O que vence esta semana?"})
        self.assertEqual(pn(self.f.status("wav")), {"pronta": True, "nome": "faster-whisper"})
        self.assertEqual(self.f.status()["nome"], "Home Assistant Cloud", "o do WhatsApp continua no Cloud: cada formato tem o seu")
        pcm = bytes(16000 * 2)
        self.assertEqual(self.f.texto(pcm, "wav"), "O que vence esta semana?")
        m, p, h, c = self.ha.pedidos[-1]
        self.assertEqual((m, p, len(c)), ("POST", "/api/stt/stt.faster_whisper", len(pcm)))
        self.assertEqual(h["X-Speech-Content"], "format=wav; codec=pcm; sample_rate=16000; bit_rate=16; channel=1; language=pt")
        with self.assertRaisesRegex(F.ErroFala, "Não ouvi nada"):
            self.f.texto(bytes(1000), "wav")
        with self.assertRaisesRegex(F.ErroFala, "até 2 minutos"):
            self.f.texto(bytes(F.PCM_MAX + 2), "wav")
        self.ha.rotas["/api/stt/stt.faster_whisper"] = (200, dict(WHISPER, sample_rates=[8000]))
        self.f.cache.clear()
        self.assertEqual(self.f.status("wav")["motivo"], "A fala para texto do Home Assistant (Home Assistant Cloud, faster-whisper) não aceita o áudio do microfone.")

    def test_motor_que_nao_responde_e_respostas_quebradas(self):
        """Um motor que responde algo que não é JSON fica de fora; o áudio que não chega ou volta quebrado vira um erro claro."""
        self.ha.rotas["/api/stt/stt.home_assistant_cloud"] = lambda h, c: (200, "isto não é JSON") if h.command == "GET" else (200, "")
        self.ha.rotas["/api/stt/stt.faster_whisper"] = lambda h, c: (200, WHISPER) if h.command == "GET" else (200, "quebrado")
        self.assertEqual(pn(self.f.status("wav")), {"pronta": True, "nome": "faster-whisper"}, "o Cloud quebrado fica de fora")
        with self.assertRaisesRegex(F.ErroFala, "Não entendi o áudio."):
            self.f.texto(bytes(32000), "wav")
        antes = self.f._pedir

        def caiu(metodo, *a, **k):
            if metodo == "POST":
                raise OSError("a conexão caiu")
            return antes(metodo, *a, **k)
        self.f._pedir = caiu
        with self.assertRaisesRegex(F.ErroFala, r"^O Home Assistant não respondeu\. Espere um pouco e tente de novo\.$") as c:
            self.f.texto(bytes(32000), "wav")
        self.assertTrue(c.exception.de_novo)
        self.assertIn("a conexão caiu", str(self.reg[-1]), "o erro da rede, só no registro")

    def test_simulada(self):
        f = F.Fala("http://x/api", None, print, simulada=True)
        self.assertTrue(f.status()["pronta"])
        self.assertEqual(f.texto(b"x"), "Quanto gastei com mercado este mês?")
        self.assertTrue(f.status("wav")["pronta"])
        self.assertEqual(f.texto(bytes(32000), "wav"), "O que tem na agenda amanhã?")
        # 1.38.0: a escolhida (Integrações › Falar) e o exemplo de cada app (o fala.py é o mesmo do OdisseIA)
        st = f.status("wav", "stt.outra_simulada")
        self.assertEqual((st["nome"], st["automatico"], [o["id"] for o in st["opcoes"]], st["escolha_sumiu"]),
                         ("Outra fala simulada", "Fala simulada (teste)", ["stt.simulada", "stt.outra_simulada"], False))
        self.assertTrue(f.status("wav", "stt.que_saiu")["escolha_sumiu"])
        self.assertEqual(f.motor("wav", "stt.outra_simulada")["id"], "stt.outra_simulada")
        self.assertEqual(F.Fala("http://x/api", None, print, simulada=True, exemplo="Oi").texto(bytes(32000), "wav", "stt.simulada"), "Oi")
        self.assertEqual(F.Fala("http://x/api", None, print).status("wav")["opcoes"], [])


if __name__ == "__main__":
    unittest.main()
