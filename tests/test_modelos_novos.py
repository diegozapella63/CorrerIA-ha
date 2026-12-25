"""1.167.0 (as ideias que o dono aprovou): o modelo de IA que saiu, na tela e no celular (CO-R47); O mais novo, que troca sozinho pelo
do mesmo tipo (CO-R48); e a etiqueta Melhor custo-benefício (CO-R49). Sem rede: o Google e a Anthropic de mentira do
test_central.py. A hora é sempre dita pelo teste. Pessoas e modelos novos inventados."""
import json
import os
import time
import unittest
from datetime import date, datetime
from unittest import mock

from tests.base import pasta_temp
from tests.test_central import LISTA_CLAUDE, LISTA_GEMINI, modelo_claude, modelo_gemini
from tests.test_modelos import Casa, MD, P, S
from tests.test_servidor import pedir

HOJE = datetime(2026, 12, 25, 12, 0).timestamp()
FLASH_4, XENON = modelo_gemini("gemini-4-flash"), modelo_gemini("gemini-xenon")
SONNET_57 = modelo_claude("claude-sonnet-5-7", "sonnet", "2026-12-24")
sem_nbsp = lambda t: t.replace("\u00a0", " ")  # noqa: E731


class TestVersao(unittest.TestCase):
    def test_o_tipo_e_o_numero(self):
        for i, v in {"claude-opus-5-6": ("opus", [5, 6]), "claude-haiku-4-5-20251001": ("haiku", [4, 5]), "claude-3-5-sonnet-20241022": ("sonnet", [3, 5])}.items():
            self.assertEqual(MD.versao("claude", i), v)
        for i, v in {"gemini-3.8-flash": ("flash", [3, 8]), "gemini-3.5-flash-lite": ("flash-lite", [3, 5]), "gemini-helium": ("helium", [4]), "gemini-4-helium": ("helium", [4]),
                     "gemini-xenon": ("xenon", []), "gemini-5": ("", [5])}.items():
            self.assertEqual(MD.versao("gemini", i), v)

    def test_os_nomes_juntos_e_o_dinheiro(self):
        self.assertEqual([MD.juntar(x) for x in (["A"], ["A", "B"], ["A", "B", "C"])], ["o A", "o A e o B", "o A, o B e o C"])
        self.assertEqual([sem_nbsp(MD.dolar(v)) for v in (2.0, 0.75, 12.5)], ["US$ 2", "US$ 0,75", "US$ 12,50"])
        self.assertEqual([MD.curto(n) for n in ("Claude Opus 5.6", "Gemini 3.8 Flash", "Xenon")], ["Opus 5.6", "3.8 Flash", "Xenon"])


class Lista(unittest.TestCase):
    """O modelos.json, sem o servidor."""

    def setUp(self):
        self.hora, self.logs = HOJE, []
        self.arq = os.path.join(pasta_temp(self), "modelos.json")
        self.m = self.nova()

    def nova(self):
        return MD.Modelos(self.arq, lambda *a: self.logs.append(" ".join(str(x) for x in a)), agora=lambda: self.hora)

    def le(self, prov, *mais, menos=(), outra=False):
        base = [m for m in (LISTA_GEMINI if prov == "gemini" else LISTA_CLAUDE) if str(m.get("name") or m.get("id")).removeprefix("models/") not in menos]
        self.assertTrue(self.m.guardar(prov, list(mais) + base, outra_chave=outra))

    def frases(self, prov="gemini", atual="gemini-helium", **k):
        return [sem_nbsp(t) for t in self.m.linhas(prov, atual, **k)]


class TestNovos(Lista):
    def test_a_primeira_leitura_nao_conta(self):
        self.assertEqual(self.frases(), [])
        self.le("gemini")
        self.le("gemini")
        self.assertEqual(self.frases(), [])

    def test_um_nome_novo_e_uma_frase_so(self):
        self.le("gemini")
        self.le("gemini", FLASH_4)
        self.assertEqual(self.frases(), ["Saiu o Gemini 4 Flash."])
        self.le("gemini", FLASH_4, XENON)
        self.assertEqual(self.frases(), ["Saíram o Gemini 4 Flash e o Gemini Xenon."])
        self.le("gemini", FLASH_4, XENON, modelo_gemini("gemini-krypton", displayName="Gemini Krypton Max"))
        self.assertEqual(self.frases(), ["Saíram o Gemini 4 Flash, o Gemini Xenon e o Gemini Krypton Max."])
        self.assertEqual(self.m.linhas("claude", "claude-opus-5-6"), [], "o do outro provedor é à parte")

    def test_o_que_a_tela_nao_oferece_nao_conta(self):
        self.le("gemini")
        self.le("gemini", *[modelo_gemini(i) for i in ("gemini-5-flash-preview", "gemini-5-pro-exp", "gemini-5-flash-image", "gemini-5-flash-tts", "gemini-5-flash-live",
                                                      "gemini-5-flash-001", "gemini-2.9-flash")],
                modelo_gemini("gemini-embedding-3", supportedGenerationMethods=["embedContent"], thinking=False))
        self.assertEqual(self.frases(), [])
        self.le("claude")
        self.le("claude", modelo_claude("claude-haiku-6", "haiku", "2026-12-24", serve=False), modelo_claude("claude-opus-6", "opus", "2026-12-24", lifecycle="deprecated"))
        self.assertEqual(self.frases("claude", "claude-opus-5-6"), [])

    def test_o_de_antes_que_volta_nao_e_novo(self):
        self.le("claude")
        self.le("claude", menos=("claude-opus-5-6",))
        self.assertEqual([x["id"] for x in self.m.lista("claude")][1], "claude-opus-5-5", "o 5.6 saiu, e o 5.5 voltou para a lista")
        self.assertEqual(self.frases("claude", "claude-opus-5-5"), [])
        self.le("claude")
        self.assertEqual(self.frases("claude", "claude-opus-5-5"), [], "e o 5.6, de volta, já era conhecido")

    def test_o_que_o_provedor_ja_servia_nao_e_novo(self):
        """O Haiku 4.5 já respondia, mas não servia aqui; passou a servir."""
        self.le("claude", menos=("claude-haiku-5-5",))
        antigo = modelo_claude("claude-haiku-4-5-20251001", "haiku", "2025-10-01")
        self.assertTrue(self.m.guardar("claude", [antigo if m["id"] == antigo["id"] else m for m in LISTA_CLAUDE if m["id"] != "claude-haiku-5-5"]))
        self.assertIn(antigo["id"], [x["id"] for x in self.m.lista("claude")])
        self.assertEqual(self.frases("claude", "claude-opus-5-6"), [])

    def test_outra_chave_nao_conta_nada(self):
        self.le("gemini")
        self.le("gemini", XENON, outra=True)
        self.assertEqual(self.frases(), [])
        self.le("gemini", XENON, FLASH_4)
        self.assertEqual(self.frases(), ["Saiu o Gemini 4 Flash."], "o seguinte, com a mesma chave, conta")

    def test_a_lista_guardada_por_uma_versao_de_antes(self):
        self.le("gemini")
        with open(self.arq, encoding="utf-8") as f:
            d = json.load(f)
        del d["gemini"]["tipos"]
        with open(self.arq, "w", encoding="utf-8") as f:
            json.dump(d, f)
        self.le("gemini", FLASH_4)
        self.assertEqual(self.frases(), ["Saiu o Gemini 4 Flash."])

    def test_some_ao_ver_e_nao_volta(self):
        self.le("gemini")
        self.le("gemini", FLASH_4)
        self.m = self.nova()  # o app abriu de novo
        self.assertEqual(self.frases(), ["Saiu o Gemini 4 Flash."])
        self.m.viu("gemini")
        self.assertEqual(self.frases(), [])
        self.le("gemini", FLASH_4)
        self.m = self.nova()
        self.assertEqual(self.frases(), [])
        with mock.patch.object(MD.C, "_gravar_json") as gravou:
            self.m.viu("gemini")
        gravou.assert_not_called()

    def test_saiu_da_lista_antes_de_alguem_ver(self):
        self.le("gemini")
        self.le("gemini", XENON)
        self.le("gemini")
        self.assertEqual(self.frases(), [])

    def test_o_celular_conta_uma_vez_e_a_tela_ate_ver(self):
        self.le("gemini")
        self.le("gemini", FLASH_4)
        self.assertEqual(self.frases(por_avisar=True), ["Saiu o Gemini 4 Flash."])
        self.m.avisou("gemini")
        self.assertEqual((self.frases(por_avisar=True), self.frases()), ([], ["Saiu o Gemini 4 Flash."]))
        self.le("gemini", FLASH_4, XENON)
        self.assertEqual((self.frases(por_avisar=True), self.frases()), (["Saiu o Gemini Xenon."], ["Saíram o Gemini 4 Flash e o Gemini Xenon."]))
        self.m = self.nova()
        self.m.avisou("gemini")
        self.assertEqual(self.frases(por_avisar=True), [])

    def test_o_arquivo_estragado(self):
        for torto in ({"novos": 3, "troca": [], "tentou": "x", "tipos": 7}, {"novos": [1, {"id": "gpt"}, {"id": "gemini-xenon", "avisado": "sim"}], "troca": {"de": "x", "para": "gemini-xenon"}, "tentou": {"id": 3}, "tipos": {"flash": "3"}}):
            self.le("gemini", XENON)
            with open(self.arq, encoding="utf-8") as f:
                d = json.load(f)
            d["gemini"].update(torto)
            with open(self.arq, "w", encoding="utf-8") as f:
                json.dump(d, f)
            self.assertIn(self.frases(), ([], ["Saiu o Gemini Xenon."]))
            self.assertTrue(self.m.pode_tentar("gemini", "gemini-xenon"))
            self.le("gemini", XENON)
            os.remove(self.arq)


class TestOMaisNovo(Lista):
    def test_o_do_mesmo_tipo_e_so_ele(self):
        self.assertEqual(self.m.mais_novo("gemini", "gemini-3.8-flash"), "gemini-3.8-flash", "sem lista")
        self.le("gemini", FLASH_4, modelo_gemini("gemini-5-helium"), modelo_gemini("gemini-5-pro"))
        for de, para in {"gemini-3.8-flash": "gemini-4-flash", "gemini-3.6-flash": "gemini-4-flash", "gemini-3.5-flash-lite": "gemini-3.5-flash-lite", "gemini-helium": "gemini-5-helium",
                         "gemini-4-carbon": "gemini-4-carbon", "gemini-9-flash": "gemini-9-flash"}.items():
            self.assertEqual(self.m.mais_novo("gemini", de), para, de)
        self.le("claude", SONNET_57)
        for de, para in {"claude-sonnet-5-6": "claude-sonnet-5-7", "claude-opus-5-5": "claude-opus-5-6", "claude-opus-5-6": "claude-opus-5-6", "claude-haiku-4-5-20251001": "claude-haiku-5-5"}.items():
            self.assertEqual(self.m.mais_novo("claude", de), para, de)

    def test_o_que_nao_respondeu_espera_o_dia_seguinte(self):
        self.assertTrue(self.m.pode_tentar("gemini", "gemini-4-flash"))
        self.m.nao_respondeu("gemini", "gemini-4-flash")
        self.assertFalse(self.nova().pode_tentar("gemini", "gemini-4-flash"), "também depois de abrir de novo")
        self.assertTrue(self.m.pode_tentar("gemini", "gemini-4.1-flash"), "outro que saiu não espera")
        self.hora += 21 * 3600
        self.assertTrue(self.m.pode_tentar("gemini", "gemini-4-flash"))

    def entrou(self, precos=None, visto=False):
        """O Sonnet 5.7 no lugar do 5.6, com estes preços na tabela do app."""
        with mock.patch.dict(P.PRECOS, {"claude-sonnet-5-7": precos} if precos else {}):
            return self.frases("claude", "claude-sonnet-5-7", dia=date(2026, 12, 25))

    def test_a_frase_diz_o_preco_de_antes_e_o_de_depois(self):
        self.le("claude")
        self.le("claude", SONNET_57)
        self.m.subiu("claude", "claude-sonnet-5-6", "claude-sonnet-5-7")
        self.assertEqual(self.entrou((3.0, 15.0, 0, 0)), ["O Claude Sonnet 5.7 entrou no lugar do Sonnet 5.6. O preço mudou: entrada de US$ 2 para US$ 3 e saída de US$ 10 para US$ 15, por milhão de tokens."])
        self.assertEqual(self.entrou((2.0, 12.5, 0, 0)), ["O Claude Sonnet 5.7 entrou no lugar do Sonnet 5.6. O preço mudou: saída de US$ 10 para US$ 12,50, por milhão de tokens."])
        self.assertEqual(self.entrou((2.0, 10.0, 0, 0)), ["Saiu o Claude Sonnet 5.7, que já entrou no lugar do Sonnet 5.6."], "uma linha só com o que saiu")
        self.assertEqual(self.entrou(), ["O Claude Sonnet 5.7 entrou no lugar do Sonnet 5.6. Confira o preço no site da Anthropic."])
        self.m.avisou("claude")
        self.assertEqual(self.frases("claude", "claude-sonnet-5-7", por_avisar=True), [], "o celular já contou")
        self.assertEqual(self.frases("claude", "claude-opus-5-6"), ["Saiu o Claude Sonnet 5.7."], "a pessoa já escolheu outro: só o que saiu")

    def test_o_preco_que_chega_com_uma_versao_do_app(self):
        self.le("gemini")
        self.le("gemini", FLASH_4)
        self.m.subiu("gemini", "gemini-3.8-flash", "gemini-4-flash")
        dia = {"dia": date(2026, 12, 25)}
        self.assertEqual(self.frases(atual="gemini-4-flash", **dia), ["O Gemini 4 Flash entrou no lugar do 3.8 Flash. Confira o preço no site do Google."])
        self.m.viu("gemini")
        self.assertEqual(self.frases(atual="gemini-4-flash", **dia), [])
        with mock.patch.dict(P.PRECOS, {"gemini-4-flash": (0.75, 3.75, 0, 0)}):
            self.assertEqual(self.frases(atual="gemini-4-flash", **dia), [], "o mesmo preço: nada a dizer")
        with mock.patch.dict(P.PRECOS, {"gemini-4-flash": (1.0, 5.0, 0, 0)}):
            self.assertEqual(self.frases(atual="gemini-4-flash", **dia), ["O Gemini 4 Flash entrou no lugar do 3.8 Flash. O preço mudou: entrada de US$ 0,75 para US$ 1 e saída de US$ 3,75 para US$ 5, por milhão de tokens."])
            self.assertEqual(self.frases(atual="gemini-helium", **dia), [])
            self.m.viu("gemini")
            self.assertEqual(self.frases(atual="gemini-4-flash", **dia), [], "visto de vez")

    def test_escolher_outro_tira_a_troca(self):
        self.le("claude")
        self.m.subiu("claude", "claude-sonnet-5-5", "claude-sonnet-5-6")
        self.m.escolheu("claude")
        self.assertNotIn("troca", self.m._parte("claude"))


class TestIndicado(unittest.TestCase):
    """A regra está no provedores.py (INDICADOS) e no AGENTS.md."""

    def test_um_por_provedor_e_o_do_gemini_muda_em_2027(self):
        self.assertEqual([P.indicado("claude", d) for d in (date(2026, 12, 25), date(2027, 6, 1))], ["claude-sonnet-5-6"] * 2)
        self.assertEqual([P.indicado("gemini", d) for d in (date(2026, 12, 31), date(2027, 1, 1), date(2028, 1, 1))], ["gemini-3.8-flash", "gemini-helium", "gemini-helium"])
        self.assertEqual(P.indicado("gemini", date(1970, 1, 1)), "gemini-3.8-flash", "o relógio do aparelho atrasado")
        self.assertIn(P.indicado("gemini"), ("gemini-3.8-flash", "gemini-helium"))

    def test_o_indicado_esta_na_tabela_de_precos_e_nas_opcoes(self):
        for prov, fila in P.INDICADOS.items():
            self.assertEqual([d for d, _ in fila], sorted(d for d, _ in fila))
            for _, m in fila:
                self.assertIn(m, P.PRECOS)
                self.assertIn(m, dict(MD.FIXOS[prov]))

    def test_no_gemini_a_virada_e_o_dia_em_que_os_dois_custam_o_mesmo(self):
        dia = P.INDICADOS["gemini"][1][0]
        self.assertEqual(P.preco("gemini-3.8-flash", dia), P.preco("gemini-helium", dia))
        self.assertLess(P.preco("gemini-3.8-flash", date(2026, 12, 31)), P.preco("gemini-helium", date(2026, 12, 31)))

    def test_o_padrao_de_uma_chave_nova_nao_muda(self):
        self.assertEqual((P.CLAUDE_PADRAO, P.GEMINI_PADRAO), ("claude-opus-5-6", "gemini-helium"))


def no_dia(ano, mes, d):
    """O provedores.py neste dia."""
    class Dia(date):
        @classmethod
        def today(cls):
            return cls(ano, mes, d)
    return mock.patch.object(P, "date", Dia)


class TestNaCasa(Casa):
    """O servidor: a etiqueta, a linha, O mais novo e o aviso no celular."""
    GENTE = [{"id": "person.ana", "nome": "Ana", "usuario": "u-ana", "celulares": ["mobile_app_moto_g_exemplo"]}, {"id": "person.beto", "nome": "Beto", "usuario": "u-beto", "celulares": ["mobile_app_pixel_do_beto"]},
             {"id": "person.caio", "nome": "Caio", "usuario": "u-caio", "celulares": []}]

    def casa(self, gemini="gemini-3.8-flash", claude="claude-sonnet-5-6", **mais):
        self.da_1_158(gemini, claude)
        S.gravar_config(dict(S.ler_config(), **mais))
        S.conferir_modelos(ao_ligar=True)

    def ha(self):
        """O Home Assistant de mentira, com os três da casa; self.idos: os avisos que foram ao celular."""
        self.idos, self.recusa = [], False

        def post(rota, corpo):
            if self.recusa:
                raise OSError("502")
            self.idos.append((rota.rsplit("/", 1)[-1], corpo["title"], sem_nbsp(corpo["message"]), corpo["data"]["tag"], corpo["data"].get("clickAction")))
        for k, v in (("TOKEN", "t"), ("ha_post", post), ("pessoas_com_celular", lambda forcar=False: self.GENTE), ("pessoas_ha", lambda: self.GENTE), ("atalho", lambda host=None: "/app/abc_correria")):
            p = mock.patch.object(S, k, v)
            p.start()
            self.addCleanup(p.stop)

    def sai(self, *mais):
        """O provedor passou a servir mais estes, e o app leu a lista de novo."""
        for m in mais:
            (self.f.modelos_claude if m.get("type") == "model" else self.f.modelos_google).insert(0, m)
            if "name" in m:  # o Google responde a um pedido em cada modelo
                self.responde(m)
        S.conferir_modelos(ao_ligar=True)

    def responde(self, m):
        self.f.google.rotas.setdefault(f"/{m['name']}:generateContent", self.f.google.rotas["/models/gemini-helium:generateContent"])

    def cartao(self, prov):
        return S.estado()["central"][prov]

    def linhas(self, prov):
        return [sem_nbsp(t) for t in self.cartao(prov).get("linhas", [])]

    # ---------- a etiqueta (CO-R49)
    def test_a_etiqueta_de_cada_provedor_no_dia(self):
        self.casa()
        dono = lambda prov: [m["id"] for m in self.cartao(prov)["modelos"] if m.get("indicado")]  # noqa: E731
        with no_dia(2026, 12, 31):
            self.assertEqual((dono("claude"), dono("gemini")), (["claude-sonnet-5-6"], ["gemini-3.8-flash"]))
        with no_dia(2027, 1, 1):
            self.assertEqual((dono("claude"), dono("gemini")), (["claude-sonnet-5-6"], ["gemini-helium"]))
        self.f.modelos_claude[0] = modelo_claude("claude-sonnet-5-6-20261215", "sonnet", "2026-12-15")
        S.gravar_config(dict(S.ler_config(), claude_modelo="claude-opus-5-6"))
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(dono("claude"), ["claude-sonnet-5-6-20261215"], "o mesmo modelo com a data no id")
        self.f.modelos_google[:] = [m for m in LISTA_GEMINI if m["name"] != "models/gemini-3.8-flash"]
        S.gravar_config(dict(S.ler_config(), gemini_modelo="gemini-4-neon"))
        S.conferir_modelos(ao_ligar=True)
        with no_dia(2026, 12, 31):
            self.assertEqual(dono("gemini"), [], "o indicado saiu do ar: ninguém leva a etiqueta")

    # ---------- a linha (CO-R47)
    def test_a_linha_na_tela_ate_abrir_a_lista(self):
        self.casa()
        self.assertEqual(self.linhas("gemini"), [])
        self.sai(FLASH_4, SONNET_57)
        self.assertEqual((self.linhas("gemini"), self.linhas("claude")), (["Saiu o Gemini 4 Flash."], ["Saiu o Claude Sonnet 5.7."]))
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "com O mais novo desligado, nada troca")
        st, e = self.post("central/vistos", {"provedor": "gemini"})
        self.assertEqual((st, "linhas" in e["central"]["gemini"], "linhas" in e["central"]["claude"]), (200, False, True))
        self.assertEqual(self.post("central/vistos", {"provedor": "gpt"})[0], 400)

    def test_outra_chave_no_salvar_e_testar(self):
        self.casa()
        self.f.modelos_google.insert(0, XENON)
        S.gravar_config(dict(S.ler_config(), gemini_chave="AIza" + "z" * 35))  # a chave de antes era outra
        self.salvar("gemini")
        self.assertEqual(self.linhas("gemini"), [])
        self.f.modelos_google.insert(0, FLASH_4)
        self.salvar("gemini")
        self.assertEqual(self.linhas("gemini"), ["Saiu o Gemini 4 Flash."], "a mesma chave, testada de novo")

    # ---------- O mais novo (CO-R48)
    def test_ligar_desligar_e_apagar_a_chave(self):
        self.casa(claude="claude-opus-5-5")
        self.assertEqual((self.cartao("claude")["novo"], self.cartao("claude")["mais_novo"]), (False, "claude-opus-5-6"))
        st, e = self.post("central/modelo", {"provedor": "claude", "modelo": "novo"})
        c = e["central"]["claude"]
        self.assertEqual((st, c["modelo"], c["novo"], c["mais_novo"]), (200, "claude-opus-5-6", True, "claude-opus-5-6"), "já entra no mais novo")
        self.assertEqual(len(self.f.pedidos("claude", "/v1/messages")), 1, "com o teste, como na troca à mão")
        self.assertEqual(self.post("central/modelo", {"provedor": "gemini", "modelo": "novo"})[1]["central"]["gemini"]["modelo"], "gemini-3.8-flash")
        self.assertEqual(self.f.pedidos("google", "/models/gemini-3.8-flash:generateContent"), [], "o mesmo modelo não gasta")
        e = self.post("central/modelo", {"provedor": "claude", "modelo": "claude-opus-5-6"})[1]
        self.assertEqual((e["central"]["claude"]["novo"], e["central"]["gemini"]["novo"]), (False, True), "escolher um modelo desliga")
        self.assertEqual(self.post("central/chave", {"provedor": "gemini", "chave": ""})[0], 200)
        self.assertFalse(S.ler_config()["gemini_novo"])
        self.assertEqual(self.post("central/modelo", {"provedor": "gemini", "modelo": "novo"}), (400, {"erro": S.falta_chave("gemini")}))

    def test_so_com_a_chave(self):
        self.da_1_158()
        S.gravar_config(dict(S.ler_config(), gemini_chave="", gemini_novo=True, claude_novo=True))
        self.assertEqual((S.ler_config()["gemini_novo"], S.ler_config()["claude_novo"]), (False, True))

    def test_ligar_com_o_mais_novo_que_nao_responde(self):
        self.casa(claude="claude-opus-5-5")
        self.f.claude.rotas["/v1/messages"] = (404, {"error": {"type": "not_found_error"}})
        st, r = self.post("central/modelo", {"provedor": "claude", "modelo": "novo"})
        self.assertEqual((st, r["erro"]), (400, "O Claude Opus 5.6 não funcionou com esta chave. Continua o Claude Opus 5.5."))
        self.assertEqual((S.ler_config()["claude_modelo"], S.ler_config()["claude_novo"]), ("claude-opus-5-5", False))

    def test_saiu_um_do_mesmo_tipo_e_entra_sozinho(self):
        self.casa(gemini_novo=True, claude_novo=True)
        self.sai(FLASH_4, XENON, modelo_claude("claude-opus-5-7", "opus", "2026-12-24"))
        self.assertEqual((S.ler_config()["gemini_modelo"], S.ler_config()["claude_modelo"]), ("gemini-4-flash", "claude-sonnet-5-6"), "Flash com Flash; o Opus novo não mexe em quem usa o Sonnet")
        self.assertTrue(S.ler_config()["gemini_novo"], "e continua ligado")
        self.assertEqual(self.linhas("gemini"), ["O Gemini 4 Flash entrou no lugar do 3.8 Flash. Confira o preço no site do Google.", "Saiu o Gemini Xenon."])
        self.assertEqual(self.linhas("claude"), ["Saiu o Claude Opus 5.7."])
        self.assertIn("Modelos: o Gemini 4 Flash entrou no lugar do Gemini 3.8 Flash (O mais novo).", self.logs)
        self.assertEqual({i["modelo"] for i in self.publico["ia"]}, {"gemini-4-flash", "claude-sonnet-5-6"}, "os outros apps já sabem")
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(len(self.f.pedidos("google", "/models/gemini-4-flash:generateContent")), 1, "um teste só")

    def test_nao_respondeu_fica_o_de_antes_e_tenta_noutro_dia(self):
        self.casa(gemini_novo=True)
        rota = "/models/gemini-4-flash:generateContent"
        self.f.google.rotas[rota] = (404, {"error": {"status": "NOT_FOUND"}})
        hora = [time.time()]
        with mock.patch.object(S.MODELOS, "agora", lambda: hora[0]):
            self.sai(FLASH_4)
            self.assertEqual((S.ler_config()["gemini_modelo"], len(self.f.pedidos("google", rota))), ("gemini-3.8-flash", 1))
            self.assertEqual(self.linhas("gemini"), ["Saiu o Gemini 4 Flash."])
            self.assertTrue(any("o Gemini 4 Flash não respondeu ao teste, e fica o Gemini 3.8 Flash" in x for x in self.logs))
            hora[0] += 13 * 3600
            S.conferir_modelos()
            self.assertEqual(len(self.f.pedidos("google", rota)), 1, "no mesmo dia, não insiste")
            hora[0] += 13 * 3600
            self.f.google.rotas[rota] = self.f.google.rotas["/models/gemini-helium:generateContent"]
            S.conferir_modelos()
        self.assertEqual((S.ler_config()["gemini_modelo"], len(self.f.pedidos("google", rota))), ("gemini-4-flash", 2))
        self.assertNotIn("tentou", S.MODELOS._parte("gemini"))

    def test_a_pessoa_muda_enquanto_o_app_testa(self):
        for troca in ({"gemini_modelo": "gemini-4-neon"}, {"gemini_novo": False}, {"gemini_chave": ""}):
            self.casa(gemini_novo=True)
            testar = S.testar_modelo

            def devagar(*a):
                r = testar(*a)
                S.salvar_config(troca)
                return r
            with mock.patch.object(S, "testar_modelo", devagar):
                self.sai(FLASH_4)
            self.assertNotEqual(S.ler_config()["gemini_modelo"], "gemini-4-flash", troca)
            self.assertNotIn("troca", S.MODELOS._parte("gemini"))
            self.f.modelos_google.remove(FLASH_4)
            os.path.exists(S.MODELOS.arq) and os.remove(S.MODELOS.arq)

    def test_o_escolhido_saiu_do_ar_e_o_do_mesmo_tipo_entra(self):
        """Sem O mais novo, quem entra no lugar de um Gemini é o padrão (o Helium), como na 1.159.0."""
        for novo, entra in ((True, "gemini-4-flash"), (False, "gemini-helium")):
            self.casa(gemini_novo=novo)
            self.f.modelos_google[:] = [FLASH_4] + [m for m in LISTA_GEMINI if m["name"] != "models/gemini-3.8-flash"]
            self.responde(FLASH_4)
            self.f.google.rotas["/models/gemini-3.8-flash"] = (404, {})
            S.conferir_modelos(ao_ligar=True)
            self.assertEqual(S.ler_config()["gemini_modelo"], entra)
            self.f.modelos_google[:] = LISTA_GEMINI
            os.remove(S.MODELOS.arq)

    # ---------- o celular (CO-R47)
    def test_o_aviso_vai_uma_vez_numa_mensagem_so(self):
        self.ha()
        self.casa(modelo_aviso=True, modelo_para=["person.ana", "person.beto", "person.caio"])
        self.assertEqual(self.idos, [], "a primeira leitura da lista não avisa")
        self.sai(FLASH_4, SONNET_57)
        texto = "Saiu o Gemini 4 Flash. Saiu o Claude Sonnet 5.7."
        self.assertEqual(self.idos, [(cel, "CorrerIA · ✨ Modelo novo de IA", texto, "correria-modelo", "/app/abc_correria/modelos/gemini") for cel in ("mobile_app_moto_g_exemplo", "mobile_app_pixel_do_beto")])
        S.MODELOS = MD.Modelos(S.MODELOS.arq, S.log)  # o app abriu de novo
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(len(self.idos), 2, "a mesma coisa não avisa duas vezes")
        self.assertEqual(self.linhas("gemini"), ["Saiu o Gemini 4 Flash."], "e a linha fica na tela até alguém ver")

    def test_o_que_entrou_sozinho_vai_no_aviso_com_o_preco(self):
        self.ha()
        self.casa(modelo_aviso=True, modelo_para=["person.ana"], claude_novo=True)
        with mock.patch.dict(P.PRECOS, {"claude-sonnet-5-7": (3.0, 15.0, 0, 0)}):
            self.sai(SONNET_57)
        self.assertEqual([x[2] for x in self.idos], ["O Claude Sonnet 5.7 entrou no lugar do Sonnet 5.6. O preço mudou: entrada de US$ 2 para US$ 3 e saída de US$ 10 para US$ 15, por milhão de tokens."])
        self.assertEqual(self.idos[0][4], "/app/abc_correria/modelos/claude")

    def test_desligado_ou_sem_quem_recebe_conta_como_avisado(self):
        self.ha()
        for quem, novo in (({"modelo_aviso": False, "modelo_para": ["person.ana"]}, FLASH_4), ({"modelo_aviso": True, "modelo_para": []}, XENON), ({"modelo_aviso": True, "modelo_para": ["person.caio"]}, SONNET_57)):
            self.casa(**quem) if novo is FLASH_4 else S.salvar_config(quem)
            self.sai(novo)
        self.assertEqual(self.idos, [])
        S.salvar_config({"modelo_aviso": True, "modelo_para": ["person.ana"]})
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(self.idos, [], "ligar depois não conta o que passou")

    def test_o_home_assistant_fora_do_ar_fica_para_a_hora_seguinte(self):
        self.ha()
        self.casa(modelo_aviso=True, modelo_para=["person.ana"])
        self.recusa = True
        self.sai(FLASH_4)
        with mock.patch.object(S, "pessoas_com_celular", side_effect=OSError("502")):
            S.conferir_modelos()
        self.assertEqual(self.idos, [])
        self.recusa = False
        S.conferir_modelos()
        self.assertEqual([x[2] for x in self.idos], ["Saiu o Gemini 4 Flash."], "sem ler a lista de novo")

    def test_testar_no_meu_celular(self):
        self.ha()
        self.assertEqual(self.no_celular("u-ana"), (200, {"ok": True, "celulares": 1}))
        self.assertEqual(self.idos, [("mobile_app_moto_g_exemplo", "CorrerIA · ✨ Modelo novo de IA", "Teste: é assim que chega o aviso de modelo novo.", "correria-modelo-teste", "/app/abc_correria/modelos")])
        self.assertEqual(self.no_celular("u-caio"), (400, {"erro": "Sem celular ligado a você no Home Assistant."}))
        self.assertEqual(self.no_celular("u-ninguem"), (400, {"erro": "Você não é uma pessoa da casa no Home Assistant."}))
        self.recusa = True
        self.assertEqual(self.no_celular("u-ana"), (400, {"erro": "O Home Assistant não aceitou o aviso."}))

    def no_celular(self, usuario):
        st, r = pedir(self.url + "/api/modelo/testar", "POST", {}, {"X-Remote-User-Id": usuario, "X-Remote-User-Display-Name": "Ana Exemplo"})
        return st, json.loads(r)

    # ---------- as opções: a tela, o CorrerIA e o backup
    def test_as_chaves_e_quem_recebe(self):
        self.assertEqual(S.estado()["avisos"], {"parado": True, "modelo": False, "para": []}, "o do celular começa desligado")
        st, e = self.post("config", {"modelo_aviso": True, "modelo_para": ["person.ana", "person.ana"]})
        self.assertEqual((st, e["avisos"]), (200, {"parado": True, "modelo": True, "para": ["person.ana"]}))
        self.assertEqual(self.post("config", {"modelo_aviso": 1}), (400, {"erro": "Ligado ou desligado."}))
        for ruim in ("person.ana", ["ana"], [3], ["person.ana"] * 31):
            self.assertEqual(self.post("config", {"modelo_para": ruim}), (400, {"erro": "Quem recebe: as pessoas da casa (person.*)."}))

    def test_o_correria_mostra_e_muda(self):
        self.ha()
        self.assertFalse([k for k in json.loads(S.texto_opcoes()) if "claude" in k or "gemini" in k], "sem as chaves, nada dos modelos")
        self.casa(claude="claude-opus-5-5")
        o = json.loads(S.texto_opcoes())
        self.assertEqual({k: o[k] for k in ("aviso_modelo_novo", "modelo_novo_para", "claude_modelo", "claude_mais_novo", "gemini_modelo", "gemini_mais_novo")},
                         {"aviso_modelo_novo": False, "modelo_novo_para": [], "claude_modelo": "Claude Opus 5.5", "claude_mais_novo": False, "gemini_modelo": "Gemini 3.8 Flash", "gemini_mais_novo": False})
        t = S.mudar_opcoes({"aviso_modelo_novo": True, "modelo_novo_para": ["Ana"], "claude_mais_novo": True})
        c = S.ler_config()
        self.assertEqual((c["modelo_aviso"], c["modelo_para"], c["claude_novo"], c["claude_modelo"]), (True, ["person.ana"], True, "claude-opus-5-6"), t)
        self.assertEqual(json.loads(S.texto_opcoes())["modelo_novo_para"], ["Ana"])
        S.mudar_opcoes({"claude_mais_novo": False})
        self.assertEqual((S.ler_config()["claude_novo"], S.ler_config()["claude_modelo"]), (False, "claude-opus-5-6"), "desligar deixa o modelo que está")

    def test_o_correria_nao_liga_o_que_nao_responde(self):
        self.casa(claude="claude-opus-5-5")
        self.f.claude.rotas["/v1/messages"] = (404, {"error": {"type": "not_found_error"}})
        with self.assertRaisesRegex(Exception, "Continua o Claude Opus 5.5"):
            S.mudar_opcoes({"claude_mais_novo": True, "aviso_app_parado": False})
        self.assertTrue(S.ler_config()["avisa_parado"], "nada muda pela metade")
        with self.assertRaisesRegex(Exception, "claude_mais_novo: true ou false"):
            S.mudar_opcoes({"claude_mais_novo": "sim"})
        S.salvar_config({"gemini_chave": ""})
        with self.assertRaises(Exception) as e:
            S.mudar_opcoes({"gemini_mais_novo": True})
        self.assertEqual(str(e.exception), S.falta_chave("gemini"))

    def test_o_backup_leva_e_o_restaurar_traz(self):
        self.casa(modelo_aviso=True, modelo_para=["person.beto"], claude_novo=True, avisa_parado=False)
        S.fazer_backup()
        nome = S.copias.listar(S.BACKUPS_DIR)[0]["nome"]
        S.salvar_config({"modelo_aviso": False, "modelo_para": [], "claude_novo": False, "avisa_parado": True})
        S.restaurar_dados("backup", nome)
        c = S.ler_config()
        self.assertEqual((c["modelo_aviso"], c["modelo_para"], c["claude_novo"], c["avisa_parado"]), (True, ["person.beto"], True, False))


if __name__ == "__main__":
    unittest.main()
