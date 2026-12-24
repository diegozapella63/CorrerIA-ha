"""1.159.0 (o dono: «não tem como ser dinamico? pq tipo em cada troca de agente vamos ter que codar aqui?»): as opções do campo
Modelo vêm do Google e da Anthropic (modelos.py): quem entra na lista e em que ordem, o modelo que saiu do ar, a chave nova, a
casa que já usava, sem internet, com a lista pela metade e com o arquivo estragado; o teste do modelo antes de gravar; o jeito de
chamar cada um e o custo dos que não estão na tabela. Sem rede: um Google e uma Anthropic de mentira. Dados inventados."""
import json
import os
import threading
import time
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

from tests import test_central as TC
from tests.base import importar_servidor, pasta_temp, troca_insistente
from tests.test_central import CLAUDE, GEMINI, LISTA_CLAUDE, LISTA_GEMINI, modelo_claude, modelo_gemini
from tests.test_servidor import pedir

S = importar_servidor()
import central as C  # noqa: E402
import modelos as MD  # noqa: E402
import provedores as P  # noqa: E402

ids = lambda lista: [x["id"] for x in lista]  # noqa: E731
compara = lambda lista: {x["id"]: x["compara"] for x in lista if x.get("compara")}  # noqa: E731


class TestEscolha(unittest.TestCase):
    """Do que cada um manda, o que vai para o campo Modelo."""

    def test_do_claude_o_mais_novo_de_cada_linha(self):
        lista, servidos = MD.do_claude(LISTA_CLAUDE)
        self.assertEqual(ids(lista), ["claude-fable-5-2", "claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"])
        self.assertEqual(lista[1], {"id": "claude-opus-5-6", "nome": "Claude Opus 5.6", "linha": "opus", "criado": "2026-12-11T00:00:00Z"})
        self.assertIn("claude-opus-5-5", servidos)
        self.assertIn("claude-opus-4-1", servidos, "de saída, ainda responde")
        self.assertNotIn("claude-opus-3", servidos, "este já saiu")

    def test_do_claude_so_o_que_faz_o_que_os_apps_pedem(self):
        novo = modelo_claude("claude-opus-6", "opus", "2027-03-01")
        for falta in ("effort", "structured_outputs", "image_input", "pdf_input"):
            sem = dict(novo, capabilities={k: v for k, v in novo["capabilities"].items() if k != falta})
            self.assertNotIn("claude-opus-6", ids(MD.do_claude([sem] + LISTA_CLAUDE)[0]), f"sem {falta}")
        so_alto = dict(novo, capabilities=dict(novo["capabilities"], effort={"supported": True, "high": {"supported": True}}))
        self.assertNotIn("claude-opus-6", ids(MD.do_claude([so_alto])[0]), "sem o esforço medium")
        self.assertIn("claude-opus-6", ids(MD.do_claude([dict(novo, capabilities=None)] + LISTA_CLAUDE)[0]), "sem dizer o que faz, aceita: o teste do modelo confere")
        self.assertIn("claude-opus-5-6", ids(MD.do_claude([dict(novo, lifecycle="deprecated")] + LISTA_CLAUDE)[0]))

    def test_do_claude_linha_nova_e_sem_linha(self):
        nova = [modelo_claude("claude-nova-1", "nova", "2027-01-10"), modelo_claude("claude-lince-1", None, "2027-01-09"), modelo_claude("claude-lince-2", None, "2027-01-11")]
        lista = MD.do_claude(nova + LISTA_CLAUDE)[0]
        self.assertEqual(ids(lista)[4:], ["claude-lince-2", "claude-nova-1", "claude-lince-1"], "as linhas novas no fim; sem linha, cada um por si")
        self.assertEqual(compara(MD.comparar("claude", lista)), {}, "com uma linha que o app não conhece, nenhuma comparação")

    def test_do_gemini_um_por_familia_sem_os_de_uso_especial(self):
        lista, servidos = MD.do_gemini(LISTA_GEMINI)
        self.assertEqual(ids(lista), ["gemini-helium", "gemini-4-neon", "gemini-4-carbon", "gemini-3.8-flash", "gemini-3.5-flash-lite"])
        self.assertIn("gemini-3.6-flash", servidos, "o anterior da família ainda responde")
        self.assertNotIn("gemma-3-27b-it", servidos)

    def test_do_gemini_o_que_o_app_nao_conhece(self):
        novos = [modelo_gemini("gemini-xenon", displayName="  Gemini   Xenon "), modelo_gemini("gemini-3.10-flash"), modelo_gemini("gemini-5-neon"), modelo_gemini("gemini-5", displayName=None)]
        lista = MD.do_gemini(novos + LISTA_GEMINI)[0]
        self.assertEqual(ids(lista), ["gemini-5-neon", "gemini-5", "gemini-3.10-flash", "gemini-xenon", "gemini-helium", "gemini-4-carbon", "gemini-3.5-flash-lite"],
                         "os novos primeiro; o 3.10 é maior que o 3.8")
        self.assertEqual({x["id"]: x["nome"] for x in lista}["gemini-xenon"], "Gemini Xenon")
        self.assertEqual({x["id"]: x["nome"] for x in lista}["gemini-5"], "Gemini 5", "sem o nome, o tirado do id")
        self.assertEqual(compara(MD.comparar("gemini", lista)), {}, "com um que o app não conhece, nenhuma comparação")

    def test_do_gemini_o_helium_uma_vez_e_sem_o_omni(self):
        """1.160.0: o que o Google manda desde 24/12: o Helium com o número e sem ele, e os Omni, que são de uso especial. A lista
        fica com as cinco famílias que o app conhece, e o mais capaz e o mais barato voltam a aparecer."""
        hoje = [modelo_gemini("gemini-4-helium"), modelo_gemini("gemini-omni-1.1-flash"), modelo_gemini("gemini-omni-1.2-flash")] + LISTA_GEMINI
        certa = ["gemini-helium", "gemini-4-neon", "gemini-4-carbon", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
        for lista in (hoje, hoje[::-1]):
            self.assertEqual(ids(MD.do_gemini(lista)[0]), certa)
            self.assertEqual(compara(MD.comparar("gemini", MD.do_gemini(lista)[0])), {"gemini-4-carbon": "o mais capaz", "gemini-3.5-flash-lite": "o mais barato"})
        self.assertIn("gemini-4-helium", MD.do_gemini(hoje)[1], "quem já escolheu esse continua com ele")
        self.assertEqual(ids(MD.do_gemini([modelo_gemini("gemini-4-helium")])[0]), ["gemini-4-helium"], "sozinho, vale")
        self.assertEqual(ids(MD.do_gemini(hoje + [modelo_gemini("gemini-5-helium")])[0])[:2], ["gemini-5-helium", "gemini-4-neon"], "o próximo Helium entra no lugar")
        self.assertEqual(MD.do_gemini([modelo_gemini("gemini-omni"), modelo_gemini("gemini-5-omni-flash"), modelo_gemini("gemini-omni2-flash")])[0], [])

    def test_do_gemini_fora_da_lista(self):
        fora = ("gemini-4-neon-image", "gemini-4-nano-banana", "gemini-4-neon-tts", "gemini-4-neon-live", "gemini-4-neon-live-translate", "gemini-4-neon-native-audio",
                "gemini-embedding-2", "gemini-4-robotics-er", "gemini-4-computer-use", "gemini-5-neon-preview", "gemini-5-neon-preview-12-2026", "gemini-exp-1206", "gemini-flash-latest",
                "gemini-5-neon-customtools", "gemini-5-neon-001", "gemini-4-argon", "gemini-4-hydrogen", "gemini-2.5-flash", "gemini-2-flash", "gemini-2.0-flash-lite")
        self.assertEqual(MD.do_gemini([modelo_gemini(i) for i in fora])[0], [])
        self.assertEqual(ids(MD.do_gemini([modelo_gemini("gemini-5-delivery"), modelo_gemini("gemini-5-explorer")])[0]), ["gemini-5-delivery", "gemini-5-explorer"],
                         "a palavra inteira, não um pedaço dela")
        ruins = [{}, {"name": 3}, {"name": "models/GEMINI-9"}, {"name": "models/gemini-9/../x"}, modelo_gemini("gemini-9-neon", thinking=False),
                 modelo_gemini("gemini-9-carbon", supportedGenerationMethods=None), modelo_gemini("gemini-9-" + "x" * 90)]
        self.assertEqual(MD.do_gemini(ruins)[0], [])

    def test_a_comparacao(self):
        c = lambda *x: compara(MD.comparar("claude", [{"id": i} for i in x]))  # noqa: E731
        self.assertEqual(c("claude-fable-5-2", "claude-opus-5-6", "claude-haiku-5-5"), {"claude-fable-5-2": "o mais capaz", "claude-haiku-5-5": "o mais barato"})
        self.assertEqual(c("claude-opus-5-6", "claude-opus-5-5", "claude-sonnet-5-6"), {"claude-opus-5-6": "o mais capaz"}, "sem o Fable, o Opus mais novo")
        self.assertEqual(c("claude-sonnet-5-6", "claude-haiku-5-5"), {"claude-haiku-5-5": "o mais barato"})
        self.assertEqual(c("claude-opus-5-6"), {}, "um só não se compara")
        self.assertEqual(compara(MD.comparar("gemini", [{"id": i} for i, _ in P.GEMINI_MODELOS])), {"gemini-4-carbon": "o mais capaz", "gemini-3.5-flash-lite": "o mais barato"})

    def test_o_nome_tirado_do_id_e_a_linha(self):
        casos = {"claude-opus-5-5": "Claude Opus 5.5", "claude-haiku-4-5-20251001": "Claude Haiku 4.5", "claude-3-5-sonnet-20241022": "Claude 3.5 Sonnet",
                 "gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite", "gemini-xenon": "Gemini Xenon", "gemini-2.5-flash": "Gemini 2.5 Flash"}
        for i, nome in casos.items():
            self.assertEqual(MD.nome_do_id(i), nome)
        self.assertEqual([MD.linha(i) for i in ("claude-opus-5-5", "claude-3-5-sonnet-20241022", "claude-3", "")], ["opus", "sonnet", "", ""])


class TestGuardado(unittest.TestCase):
    """O /data/modelos.json: a lista, o escolhido sempre nela, a hora e o arquivo que estragou."""

    def setUp(self):
        self.logs, self.hora = [], time.time()
        self.arq = os.path.join(pasta_temp(self), "modelos.json")
        self.m = MD.Modelos(self.arq, lambda *a: self.logs.append(" ".join(str(x) for x in a)), agora=lambda: self.hora)

    def test_sem_nada_guardado_valem_as_do_codigo(self):
        self.assertEqual(ids(self.m.lista("claude")), [i for i, _ in P.CLAUDE_MODELOS])
        self.assertEqual(ids(self.m.lista("gemini", "gemini-helium")), [i for i, _ in P.GEMINI_MODELOS])
        self.assertEqual(compara(self.m.lista("claude")), {"claude-fable-5-2": "o mais capaz", "claude-haiku-5-5": "o mais barato"})
        self.assertTrue(self.m.velha("gemini"))
        self.assertEqual((self.m.sucessor("claude", "claude-opus-5-5"), self.m.padrao("claude"), self.m.padrao("gemini")), ("", "claude-opus-5-6", "gemini-helium"))

    def test_o_escolhido_sempre_aparece(self):
        self.m.guardar("claude", LISTA_CLAUDE)
        self.m.guardar("gemini", LISTA_GEMINI)
        self.assertEqual(ids(self.m.lista("claude", "claude-opus-5-5")), ["claude-fable-5-2", "claude-opus-5-6", "claude-opus-5-5", "claude-sonnet-5-6", "claude-haiku-5-5"], "ao lado dos da linha dele")
        self.assertEqual(ids(self.m.lista("claude", "claude-mythos-5-2"))[-1], "claude-mythos-5-2")
        antigo = self.m.lista("gemini", "gemini-3.6-flash")
        self.assertEqual(antigo[-1], {"id": "gemini-3.6-flash", "nome": "Gemini 3.6 Flash"}, "no fim: não é um modelo novo")
        self.assertEqual(ids(self.m.lista("gemini", "gemini-3.8-flash")).count("gemini-3.8-flash"), 1)

    def test_so_a_data_do_fim_do_id_e_o_mesmo_modelo(self):
        com_data = [dict(m, id="claude-haiku-5-5-20261107") if m["id"] == "claude-haiku-5-5" else m for m in LISTA_CLAUDE]
        self.m.guardar("claude", com_data)
        lista = self.m.lista("claude", "claude-haiku-5-5")
        self.assertEqual(ids(lista)[-1], "claude-haiku-5-5", "uma opção só, com o id que a casa usa")
        self.assertEqual(len(lista), 4)
        self.assertEqual((lista[-1]["nome"], lista[-1]["compara"]), ("Claude Haiku 5.5", "o mais barato"))
        self.assertEqual(ids(self.m.lista("claude", "claude-opus-5-6"))[-1], "claude-haiku-5-5-20261107")

    def test_a_hora_da_lista(self):
        self.m.guardar("gemini", LISTA_GEMINI)
        self.assertFalse(self.m.velha("gemini"))
        self.hora += 12 * 3600 - 60
        self.assertFalse(self.m.velha("gemini"))
        self.hora += 120
        self.assertTrue(self.m.velha("gemini"), "mais de 12 horas")
        self.hora -= 48 * 3600
        self.assertTrue(self.m.velha("gemini"), "guardada no futuro: o relógio mudou")
        self.assertTrue(self.m.velha("claude"))

    def test_o_arquivo_estragado(self):
        for ruim in ("", "{quebrado", "[1, 2]", json.dumps({"claude": [1], "gemini": {"em": 3, "lista": "x", "servidos": {"a": 1}, "saiu": []}}),
                     json.dumps({"claude": {"em": "ontem", "lista": [3, {"id": "x"}, {"id": "claude-a", "nome": None}], "servidos": [1, "gemini-x"], "saiu": {"de": "claude-a"}}})):
            with open(self.arq, "w", encoding="utf-8") as f:
                f.write(ruim)
            self.assertEqual(ids(self.m.lista("claude", "claude-opus-5-6")), [i for i, _ in P.CLAUDE_MODELOS], ruim)
            self.assertEqual(ids(self.m.lista("gemini", "gemini-helium")), [i for i, _ in P.GEMINI_MODELOS], ruim)
            self.assertTrue(self.m.velha("claude") and self.m.velha("gemini"), ruim)
            self.assertIsNone(self.m.saiu("claude", "claude-opus-5-6"))
        self.m.guardar("claude", LISTA_CLAUDE)  # e a lista nova conserta o arquivo
        self.assertFalse(self.m.velha("claude"))

    def test_a_lista_vazia_nao_apaga_a_de_antes(self):
        self.m.guardar("claude", LISTA_CLAUDE)
        for vazia in ([], [modelo_claude("claude-opus-3", "opus", "2024-02-29", lifecycle="retired")], [{"id": None}]):
            self.assertFalse(self.m.guardar("claude", vazia))
        self.assertEqual(len(self.m.lista("claude")), 4)
        self.assertIn("fica a de antes", self.logs[-1])

    def test_apagar_so_a_parte_de_um(self):
        self.m.guardar("claude", LISTA_CLAUDE)
        self.m.guardar("gemini", [modelo_gemini("gemini-xenon")])
        self.m.apagar("claude")
        with open(self.arq, encoding="utf-8") as f:
            self.assertEqual(sorted(json.load(f)), ["gemini"])
        self.assertEqual(ids(self.m.lista("gemini")), ["gemini-xenon"])

    def test_quem_entra_no_lugar(self):
        self.m.guardar("claude", LISTA_CLAUDE)
        self.m.guardar("gemini", LISTA_GEMINI)
        self.assertEqual(self.m.sucessor("claude", "claude-haiku-4-5-20251001"), "claude-haiku-5-5", "o mais novo da mesma linha")
        self.assertEqual(self.m.sucessor("claude", "claude-nova-1"), "claude-opus-5-6", "linha que não existe mais: o padrão")
        self.assertEqual(self.m.sucessor("gemini", "gemini-3.6-flash"), "gemini-helium", "o padrão")
        self.assertEqual(self.m.sucessor("gemini", "gemini-helium"), "gemini-4-neon", "saiu o padrão: o primeiro que o app conhece")
        self.m.guardar("gemini", [modelo_gemini("gemini-xenon")])
        self.assertEqual(self.m.sucessor("gemini", "gemini-helium"), "gemini-xenon")
        self.assertEqual(self.m.padrao("gemini"), "gemini-xenon", "o padrão que a chave não tem não serve")

    def test_o_disco_cheio_so_avisa(self):
        with mock.patch.object(C, "_gravar_json", side_effect=OSError("cheio")):
            self.m.guardar("claude", LISTA_CLAUDE)
        self.assertIn("não consegui guardar", self.logs[-1])


class TestPedidos(unittest.TestCase):
    """O jeito de chamar cada modelo (provedores.py)."""

    def setUp(self):
        self.f = TC.Falsos()
        self.addCleanup(self.f.fechar)
        P.SO_O_BASICO.clear()
        self.sumiu = []
        for k, v in (("GEMINI_API", self.f.google.url), ("CLAUDE_API", self.f.claude.url), ("dormir", lambda s: None), ("ao_sumir", self.sumiu.append)):
            p = mock.patch.object(P, k, v)
            p.start()
            self.addCleanup(p.stop)

    def test_as_listas_vem_em_paginas(self):
        self.f.modo["pagina"] = 4
        self.assertEqual(ids(P.listar_claude(CLAUDE)), ids(LISTA_CLAUDE))
        self.assertEqual([p[1] for p in self.f.pedidos("claude", "/v1/models")], ["/v1/models?limit=1000", "/v1/models?limit=1000&after_id=p1", "/v1/models?limit=1000&after_id=p2"])
        self.assertEqual([m["name"] for m in P.listar_gemini(GEMINI)], [m["name"] for m in LISTA_GEMINI])
        self.assertEqual(self.f.pedidos("google", "/models")[-1][1], "/models?pageSize=1000&pageToken=p4")
        self.assertTrue(all(GEMINI not in p[1] for p in self.f.google.pedidos), "a chave nunca no endereço")

    def test_lista_pela_metade_ou_sem_fim_e_erro(self):
        self.f.modo.update(pagina=4, quebra=1)
        for listar in (lambda: P.listar_claude(CLAUDE), lambda: P.listar_gemini(GEMINI)):
            with self.assertRaises(P.ErroProvedor):
                listar()
        self.f.modo.update(quebra=None, sem_fim=True)
        for listar in (lambda: P.listar_claude(CLAUDE), lambda: P.listar_gemini(GEMINI)):
            with self.assertRaisesRegex(P.ErroProvedor, "não terminou de mandar"):
                listar()
        with mock.patch.object(P, "gemini_pedir", return_value={"models": {"a": 1}}):
            self.assertEqual(P.listar_gemini(GEMINI), [], "fora do formato: nada")

    def test_o_modelo_ainda_responde(self):
        self.f.claude.rotas["/v1/models/claude-haiku-4-5"] = (200, {"id": "claude-haiku-4-5-20251001", "lifecycle": "active"})
        self.f.claude.rotas["/v1/models/claude-opus-3"] = (200, {"id": "claude-opus-3", "lifecycle": "retired"})
        self.f.google.rotas["/models/gemini-3.6-flash"] = (200, {"name": "models/gemini-3.6-flash"})
        self.assertTrue(P.no_ar("claude", CLAUDE, "claude-haiku-4-5"), "o apelido sem a data")
        self.assertFalse(P.no_ar("claude", CLAUDE, "claude-opus-3"))
        self.assertFalse(P.no_ar("claude", CLAUDE, "claude-opus-2"))
        self.assertTrue(P.no_ar("gemini", GEMINI, "gemini-3.6-flash"))
        self.assertFalse(P.no_ar("gemini", GEMINI, "gemini-1"))
        self.f.google.rotas["/models/gemini-1"] = (500, {})
        with self.assertRaises(P.ErroProvedor):
            P.no_ar("gemini", GEMINI, "gemini-1")

    def test_o_esforco_do_gemini_e_o_texto_do_pdf(self):
        pdf = [{"nome": "nota.pdf", "tipo": "application/pdf", "base64": "JVBERi0xLjQ="}, {"nome": "foto.png", "tipo": "image/png", "base64": "iVBORw0KGgo="}]
        medio, camadas = {"thinkingConfig": {"thinkingLevel": "medium"}}, {"contentLayers": ["PAGE_IMAGE", "PAGE_TEXT"]}
        for modelo, geracao, texto in (("gemini-helium", medio, camadas), ("gemini-xenon", medio, camadas), ("gemini-4-neon", medio, None), ("gemini-3.8-flash", medio, None),
                                       ("gemini-3.5-flash-lite", None, None), ("gemini-2.5-flash", None, None)):
            P.gerar_gemini(GEMINI, modelo, "Leia.", anexos=pdf)
            corpo = self.f.pedidos("google", f"/models/{modelo}:generateContent")[-1][3]
            partes = corpo["contents"][0]["parts"]
            self.assertEqual((corpo.get("generationConfig"), partes[0].get("documentMetadata")), (geracao, texto), modelo)
            self.assertEqual((partes[0]["inline_data"]["mime_type"], "documentMetadata" in partes[1], partes[2]), ("application/pdf", False, {"text": "Leia."}), modelo)
        P.gerar_gemini(GEMINI, "gemini-helium", "Leia.", {"a": {"selector": {"text": {}}}})
        g = self.f.pedidos("google", TC.HELIUM)[-1][3]["generationConfig"]
        self.assertEqual((g["responseMimeType"], g["thinkingConfig"]), ("application/json", {"thinkingLevel": "medium"}), "junto do formato")

    def test_o_modelo_que_nao_aceita_os_opcionais(self):
        self.f.modo["gemini"] = "basico"
        self.assertEqual(P.gerar_gemini(GEMINI, "gemini-helium", "Oi.")[0], "Olá, Ana.")
        self.assertEqual(P.buscar(GEMINI, "gemini-helium", "preço do café")["texto"], "Achei: R$ 10,00 na Loja Exemplo.")
        self.assertEqual(["thinkingConfig" in p[3].get("generationConfig", {}) for p in self.f.pedidos("google", TC.HELIUM)], [True, False, False], "o segundo pedido já vai sem")
        self.assertEqual(P.SO_O_BASICO, {("gemini-helium", "esforço")})
        P.SO_O_BASICO.clear()
        self.f.modo["gemini"] = 400  # nem sem eles: o erro é outro, e o modelo não fica marcado
        with self.assertRaisesRegex(P.ErroProvedor, "não aceitou o pedido"):
            P.gerar_gemini(GEMINI, "gemini-helium", "Oi.")
        self.assertEqual(P.SO_O_BASICO, set())
        antes = len(self.f.google.pedidos)
        with mock.patch.object(P, "gemini_pedir", side_effect=P.erro_google(400, b'{"error": {"details": [{"reason": "API_KEY_INVALID"}]}}')) as g:
            with self.assertRaisesRegex(P.ErroProvedor, "recusou a chave"):
                P.gerar_gemini(GEMINI, "gemini-helium", "Oi.")
        self.assertEqual((g.call_count, len(self.f.google.pedidos)), (1, antes), "a chave que não vale não tenta de novo")

    def test_um_pdf_recusado_nao_tira_o_esforco_dos_outros(self):
        """Sem o esforço escrito, os Gemini novos gastam o máximo: um PDF que o Google recusa com o texto não pode tirar ele do resto."""
        pdf = [{"nome": "nota.pdf", "tipo": "application/pdf", "base64": "JVBERi0xLjQ="}]
        self.f.modo["gemini"] = "basico"
        self.assertEqual(P.gerar_gemini(GEMINI, "gemini-helium", "Leia.", anexos=pdf)[0], "Olá, Ana.")
        self.f.modo["gemini"] = None
        P.gerar_gemini(GEMINI, "gemini-helium", "Oi.")
        P.gerar_gemini(GEMINI, "gemini-helium", "Leia.", anexos=pdf)
        self.assertEqual(["thinkingConfig" in p[3].get("generationConfig", {}) for p in self.f.pedidos("google", TC.HELIUM)], [True, False, True, False])

    def test_o_modelo_que_nao_existe_avisa_o_servidor(self):
        self.f.modo.update(gemini=404, claude=404)
        for f in (lambda: P.gerar_gemini(GEMINI, "gemini-helium", "Oi."), lambda: P.gerar_claude(CLAUDE, "claude-opus-5-6", "Oi.")):
            with self.assertRaises(P.ErroProvedor) as e:
                f()
            self.assertEqual((e.exception.status, e.exception.codigo), (502, 404))
        self.assertEqual(self.sumiu, ["gemini", "claude"])
        self.assertFalse(P.no_ar("claude", CLAUDE, "claude-x"))
        self.assertEqual(len(self.sumiu), 2, "só um pedido de verdade manda ler a lista de novo")

    def test_o_formato_que_o_claude_nao_seguiu(self):
        estrutura = {"nome": {"selector": {"text": {}}}}
        self.f.modo["formato"] = 1
        dados, uso, quem = P.gerar_claude(CLAUDE, "claude-opus-5-6", "Leia.", estrutura)
        self.assertEqual((dados["nome"], quem), ("Furadeira", "claude-opus-5-6"))
        self.assertEqual((uso["entrada"], uso["saida"]), (2000, 400), "as duas foram cobradas")
        self.assertAlmostEqual(uso["usd"], 2 * (1000 * 4 + 200 * 20) / 1e6)
        a, b = [p[3] for p in self.f.pedidos("claude", "/v1/messages")]
        self.assertEqual(a, b, "o mesmo pedido, sem a resposta que falhou")
        self.f.modo["formato"] = 2
        with self.assertRaisesRegex(P.ErroProvedor, "^O Claude respondeu fora do formato pedido.$") as e:
            P.gerar_claude(CLAUDE, "claude-opus-5-6", "Leia.", estrutura)
        self.assertEqual((e.exception.status, e.exception.uso["entrada"]), (502, 2000))
        self.assertEqual(len(self.f.pedidos("claude", "/v1/messages")), 4, "não insiste")

    def test_a_resposta_que_nao_serve_ja_foi_cobrada(self):
        """Vazia ou fora do formato: a pessoa lê o que houve, e o erro leva o que já foi gasto."""
        estrutura = {"nome": {"selector": {"text": {}}}}

        def google(*partes):
            self.f.google.rotas["/models/gemini-helium:generateContent"] = 200, {
                "candidates": [{"content": {"parts": list(partes)}}], "usageMetadata": {"promptTokenCount": 50, "candidatesTokenCount": 10}}

        def claude(*blocos):
            self.f.claude.rotas["/v1/messages"] = 200, {"model": "claude-opus-5-6", "stop_reason": "end_turn", "content": list(blocos),
                                                       "usage": {"input_tokens": 50, "output_tokens": 10}}
        for quem, resposta, funcao, formato, frase in (
                (google, (), P.gerar_gemini, (), "O Gemini não devolveu resposta."),
                (google, ({"text": "{nome: sem aspas}"},), P.gerar_gemini, (estrutura,), "O Gemini respondeu fora do formato pedido."),
                (google, (), P.buscar, (), "O Gemini não devolveu resposta."),
                (google, ({"text": "Achei a furadeira."},), P.pesquisar_gemini, (estrutura,), "O Gemini respondeu fora do formato pedido."),
                (claude, (), P.gerar_claude, (), "O Claude não devolveu resposta."),
                (claude, ({"type": "text", "text": "[1, 2]"},), P.gerar_claude, (estrutura,), "O Claude respondeu fora do formato pedido."),
                (claude, (), P.buscar_claude, (), "O Claude não devolveu resposta.")):
            quem(*resposta)
            chave, modelo = (GEMINI, "gemini-helium") if quem is google else (CLAUDE, "claude-opus-5-6")
            with self.subTest(funcao=funcao.__name__, formato=bool(formato)), self.assertRaises(P.ErroProvedor) as e:
                funcao(chave, modelo, "Leia.", *formato)
            self.assertEqual((e.exception.status, str(e.exception), e.exception.uso["entrada"], e.exception.uso["saida"]), (502, frase, 50, 10))

    def test_o_preco_de_cada_um(self):
        self.assertEqual(P.PRECOS_DE, "2026-12")
        for m, _ in P.GEMINI_MODELOS + P.CLAUDE_MODELOS:
            self.assertIsNotNone(P.preco(m), m)
        for m in ("claude-opus-5-5", "claude-opus-5", "claude-opus-4-8", "claude-sonnet-5-5", "claude-sonnet-5", "claude-fable-5-1"):  # os do fallback
            self.assertIsNotNone(P.preco(m), m)
        self.assertEqual(P.preco("claude-haiku-4-5-20251001"), P.preco("claude-haiku-4-5"), "o id com a data")
        self.assertIsNone(P.preco("claude-opus-5-7"), "parecido não é igual")
        self.assertIsNone(P.custo("gemini-xenon", {"entrada": 1000}))
        self.assertEqual(P.conta("gemini-xenon", {"entrada": 1000}), (0.0, ["gemini-xenon"]))
        self.assertEqual(P.conta("gemini-helium", {"entrada": 1000, "saida": 100}), (0.00225, []))

    def test_o_haiku_acima_de_100_mil_tokens(self):
        """Cada pedido por si, contando o que veio do cache: acima de 100 mil de entrada, ele inteiro sai pelo preço maior."""
        self.assertAlmostEqual(P.custo("claude-haiku-5-5", {"entrada": 100_000, "saida": 1000}), (100_000 * 0.10 + 1000 * 0.50) / 1e6)
        self.assertAlmostEqual(P.custo("claude-haiku-5-5", {"entrada": 1000, "cache_lida": 100_000, "saida": 1000}), (1000 * 0.50 + 100_000 * 0.05 + 1000 * 2.50) / 1e6)
        soma = {}
        for _ in range(2):  # dois pedidos de 60 mil numa chamada (a busca longa): nenhum passou
            soma = P._somar(soma, {"model": "claude-haiku-5-5-20261107", "usage": {"input_tokens": 60_000, "output_tokens": 0}}, "claude-haiku-5-5")
        self.assertAlmostEqual(soma["usd"], 120_000 * 0.10 / 1e6)
        self.assertEqual((soma["entrada"], soma["sem_preco"]), (120_000, []))


class Casa(TC.Base):
    """O servidor do CorrerIA com o Google e a Anthropic de mentira."""

    def setUp(self):
        super().setUp()
        self.logs = []
        for alvo in (S, S.MODELOS):
            p = mock.patch.object(alvo, "log", lambda *a: self.logs.append(" ".join(str(x) for x in a)))
            p.start()
            self.addCleanup(p.stop)

    def post(self, rota, corpo):
        st, r = pedir(self.url + "/api/" + rota, "POST", corpo)
        return st, json.loads(r or b"{}")

    def salvar(self, prov):
        st, r = self.post("central/chave", {"provedor": prov, "chave": GEMINI if prov == "gemini" else CLAUDE})
        self.assertEqual(st, 200, r)
        return r["central"][prov]

    def da_1_158(self, gemini="gemini-3.8-flash", claude="claude-opus-5-5"):
        """Uma casa que já usava as duas chaves, com o modelo de antes no config.json e sem o modelos.json."""
        S.gravar_config(dict(S.ler_config(), gemini_chave=GEMINI, claude_chave=CLAUDE, gemini_modelo=gemini, claude_modelo=claude))


class TestCasa(Casa):
    def test_chave_nova_traz_a_lista_e_comeca_no_padrao(self):
        S.gravar_config(dict(S.ler_config(), gemini_modelo="gemini-3.8-flash", claude_modelo="claude-opus-5-5"))  # a 1.158.0 gravava os dois, mesmo sem chave
        self.f.modelos_google.append(modelo_gemini("gemini-xenon"))
        g, c = self.salvar("gemini"), self.salvar("claude")
        self.assertEqual((g["modelo"], g["modelos"][0]), ("gemini-helium", {"id": "gemini-xenon", "nome": "Gemini Xenon"}))
        self.assertEqual((c["modelo"], [m["nome"] for m in c["modelos"]]), ("claude-opus-5-6", ["Claude Fable 5.2", "Claude Opus 5.6", "Claude Sonnet 5.6", "Claude Haiku 5.5"]))
        self.assertEqual(self.f.pedidos("claude", "/v1/messages"), [], "a lista já é o teste da chave: não gasta")
        with open(S.MODELOS.arq, encoding="utf-8") as f:
            guardado = f.read()
        self.assertNotIn(GEMINI, guardado)
        self.assertNotIn(CLAUDE, guardado)
        self.assertNotIn("modelos.json", S.copias.ARQUIVOS, "fora do backup")

    def test_quem_ja_usava_continua_no_modelo_que_tem(self):
        self.da_1_158()
        S.conferir_modelos(ao_ligar=True)
        e = S.estado()
        self.assertEqual((e["central"]["gemini"]["modelo"], e["central"]["claude"]["modelo"]), ("gemini-3.8-flash", "claude-opus-5-5"))
        self.assertIn("claude-opus-5-5", ids(e["central"]["claude"]["modelos"]))
        self.assertIn("claude-opus-5-6", ids(e["central"]["claude"]["modelos"]), "e o novo já está na lista")
        self.assertNotIn("saiu", e["central"]["claude"])
        antes = S.ler_config()
        self.salvar("claude")  # a mesma chave de novo: não é uma chave nova
        self.assertEqual(S.ler_config(), antes)

    def test_o_config_aceita_qualquer_id_no_formato(self):
        for bom in ("gemini-xenon", "gemini-4.5-neon-lite"):
            S.gravar_config(dict(S.ler_config(), gemini_modelo=bom))
            self.assertEqual(S.ler_config()["gemini_modelo"], bom)
            self.assertEqual(S.estado()["central"]["gemini"]["modelo"], bom)
        for ruim in ("claude-opus-5-6", "gemini-", "gemini-X", "gemini-a/b", "gemini-a b", 3, None, ["gemini-a"], "gemini-" + "x" * 200):
            S.gravar_config(dict(S.ler_config(), gemini_modelo=ruim))
            self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-helium", ruim)
        with self.assertRaisesRegex(ValueError, "Modelo desconhecido"):
            S.salvar_config({"gemini_modelo": "gemini-xenon"})

    def test_o_escolhido_que_saiu_do_ar(self):
        self.da_1_158()
        self.f.modelos_google[:] = [m for m in LISTA_GEMINI if m["name"] != "models/gemini-3.8-flash"]
        self.f.modelos_claude[:] = [m for m in LISTA_CLAUDE if m["id"] != "claude-opus-5-5"]
        S.conferir_modelos()
        c = S.ler_config()
        self.assertEqual((c["gemini_modelo"], c["claude_modelo"]), ("gemini-helium", "claude-opus-5-6"))
        e = S.estado()["central"]
        self.assertEqual(e["gemini"]["saiu"], {"de": "Gemini 3.8 Flash", "para": "Gemini Helium"})
        self.assertEqual(e["claude"]["saiu"], {"de": "Claude Opus 5.5", "para": "Claude Opus 5.6"})
        self.assertIn("Modelos: o Gemini 3.8 Flash saiu do ar, e o Gemini Helium entrou no lugar.", self.logs)
        self.assertEqual({i["modelo"] for i in self.publico["ia"]}, {"gemini-helium", "claude-opus-5-6"}, "os outros apps já sabem")
        S.conferir_modelos(ao_ligar=True)
        self.assertIn("saiu", S.estado()["central"]["gemini"], "o aviso fica até a pessoa escolher, mesmo com a lista lida de novo")
        self.assertEqual(self.post("central/modelo", {"provedor": "gemini", "modelo": "gemini-4-neon"})[0], 200)
        self.assertNotIn("saiu", S.estado()["central"]["gemini"])
        self.assertIn("saiu", S.estado()["central"]["claude"], "o do outro fica")
        self.assertEqual(self.post("central/modelo", {"provedor": "claude", "modelo": "claude-opus-5-6"})[0], 200)
        self.assertNotIn("saiu", S.estado()["central"]["claude"], "ficar com ele também é escolher")

    def test_o_aviso_do_que_saiu_vence(self):
        """Ficar com o que entrou não dispara nada na caixa de escolha: em 30 dias, a frase sai sozinha."""
        self.da_1_158()
        S.conferir_modelos()
        S.salvar_config({"gemini_modelo": "gemini-helium"})
        S.MODELOS.trocou("gemini", "gemini-3.8-flash", "gemini-helium")
        for dias, fica in ((0, True), (29, True), (31, False), (-1, False)):
            with mock.patch.object(S.MODELOS, "agora", lambda d=dias: time.time() + d * 86400 + 5):
                self.assertEqual("saiu" in S.estado()["central"]["gemini"], fica, dias)
        S.salvar_config({"gemini_modelo": "gemini-4-neon"})
        S.MODELOS.trocou("gemini", "gemini-3.8-flash", "gemini-helium")
        self.assertNotIn("saiu", S.estado()["central"]["gemini"], "o que entrou no lugar não é mais o de agora")

    def test_na_duvida_nao_troca(self):
        self.da_1_158(claude="claude-haiku-4-5")
        self.f.claude.rotas["/v1/models/claude-haiku-4-5"] = (200, {"id": "claude-haiku-4-5-20251001", "lifecycle": "deprecated"})
        self.f.modelos_google[:] = LISTA_GEMINI[:4] + [modelo_gemini("gemini-helium")]  # a lista veio pela metade
        self.f.google.rotas["/models/gemini-3.8-flash"] = (200, {"name": "models/gemini-3.8-flash"})
        S.conferir_modelos()
        self.assertEqual((S.ler_config()["gemini_modelo"], S.ler_config()["claude_modelo"]), ("gemini-3.8-flash", "claude-haiku-4-5"), "os dois ainda respondem")
        self.f.google.rotas["/models/gemini-3.8-flash"] = (500, {})
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "sem resposta, não troca")
        self.assertTrue(any("não consegui conferir o Gemini 3.8 Flash" in x for x in self.logs))
        self.f.modelos_google[:] = [modelo_gemini("gemini-3.8-flash")]
        S.renovar_modelos("gemini", True)
        self.assertEqual((S.ler_config()["gemini_modelo"], self.f.pedidos("google", "/models/gemini-3.8-flash:generateContent")), ("gemini-3.8-flash", []),
                         "só ele na lista: ninguém para entrar no lugar, e nada se gasta")

    def test_sem_internet_ao_ligar_e_com_a_chave_recusada(self):
        self.da_1_158()
        with mock.patch.object(P, "GEMINI_API", "http://127.0.0.1:9"), mock.patch.object(P, "CLAUDE_API", "http://127.0.0.1:9"):
            S.conferir_modelos(ao_ligar=True)
        e = S.estado()["central"]
        self.assertEqual((e["gemini"]["modelo"], e["claude"]["modelo"]), ("gemini-3.8-flash", "claude-opus-5-5"))
        self.assertEqual(ids(e["gemini"]["modelos"]), [i for i, _ in P.GEMINI_MODELOS], "as do código")
        self.assertTrue(any("não consegui ler a lista do Gemini" in x for x in self.logs) and any("a lista do Claude" in x for x in self.logs))
        self.assertTrue(S.MODELOS.velha("gemini"), "a próxima volta tenta de novo")
        S.conferir_modelos()
        self.assertFalse(S.MODELOS.velha("gemini"))
        antes = S.estado()["central"]["claude"]["modelos"]
        S.gravar_config(dict(S.ler_config(), claude_chave=CLAUDE[:-4] + "zzzz"))  # a chave que não vale mais
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(S.estado()["central"]["claude"]["modelos"], antes, "fica a de antes")
        self.assertEqual(S.ler_config()["claude_modelo"], "claude-opus-5-5")
        self.assertFalse([x for x in self.logs if CLAUDE in x or GEMINI in x or "zzzz" in x], "nenhuma chave no registro")

    def test_a_lista_vazia_do_google_nao_impede_a_chave(self):
        self.f.modelos_google[:] = []
        self.assertEqual(len(self.salvar("gemini")["modelos"]), 5)
        S.salvar_config({"gemini_chave": ""})
        self.f.modo["lista"] = 500
        g = self.salvar("gemini")  # o vetor provou a chave; a lista não veio
        self.assertEqual((g["chave"][-4:], g["modelo"], len(g["modelos"])), (GEMINI[-4:], "gemini-helium", 5))
        st, r = self.post("central/chave", {"provedor": "claude", "chave": CLAUDE})
        self.assertEqual((st, S.ler_config()["claude_chave"]), (400, ""), "no Claude, a lista é o teste da chave")

    def test_a_chave_apagada_leva_a_lista(self):
        self.salvar("gemini")
        self.salvar("claude")
        self.assertEqual(self.post("central/chave", {"provedor": "claude", "chave": ""})[0], 200)
        with open(S.MODELOS.arq, encoding="utf-8") as f:
            self.assertEqual(sorted(json.load(f)), ["gemini"])

    def test_outra_chave_que_nao_tem_o_modelo(self):
        self.da_1_158(gemini="gemini-4-carbon")
        self.f.modelos_google[:] = [m for m in LISTA_GEMINI if "carbon" not in m["name"]]
        g = self.salvar("gemini")
        self.assertEqual((g["modelo"], g["saiu"]), ("gemini-helium", {"de": "Gemini 4 Carbon", "para": "Gemini Helium"}))

    def test_de_hora_em_hora_so_a_lista_velha(self):
        self.da_1_158()
        S.conferir_modelos()
        n = len(self.f.pedidos("google", "/models"))
        S.conferir_modelos()
        self.assertEqual(len(self.f.pedidos("google", "/models")), n, "menos de 12 horas: não lê")
        with mock.patch.object(S.MODELOS, "agora", lambda: time.time() + 13 * 3600):
            S.conferir_modelos()
        self.assertEqual(len(self.f.pedidos("google", "/models")), n + 1)
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(len(self.f.pedidos("google", "/models")), n + 2, "ao ligar, sempre")

    def test_o_laco_chama_ao_ligar_e_de_hora_em_hora(self):
        class Fim(Exception):
            pass
        voltas, chamadas, veio = [], [], threading.Event()

        def dormir(s):
            voltas.append(s)
            if len(voltas) == 121:
                raise Fim

        def conferir(ao_ligar):
            chamadas.append(ao_ligar)
            if len(chamadas) == 3:
                veio.set()
        nada = lambda *a, **k: None  # noqa: E731
        with mock.patch.multiple(S, rodada_sensores=nada, avisar_rondas=nada, avisar_resumo=nada, conferir_rondas=nada, limpar_conversas_velhas=nada, conferir_modelos=conferir), \
                mock.patch.object(S.time, "sleep", dormir), self.assertRaises(Fim):
            S.laco_sensores()
        self.assertTrue(veio.wait(5))
        self.assertEqual(sorted(chamadas), [False, False, True], "numa volta à parte: as threads podem chegar fora de ordem")

    def test_o_404_le_a_lista_na_hora_uma_vez_por_minuto(self):
        self.da_1_158()
        self.f.modelos_google[:] = [m for m in LISTA_GEMINI if m["name"] != "models/gemini-3.8-flash"]
        self.f.modo["gemini"] = 404
        gerar = {"ia": "correria.gemini", "instructions": "Oi"}
        fim = time.time() + 10
        with troca_insistente():
            self.assertEqual(self.central("gerar", gerar)[0], 502)
            self.assertEqual(self.central("gerar", gerar)[0], 502)
            while S.ler_config()["gemini_modelo"] != "gemini-helium" and time.time() < fim:
                time.sleep(0.02)
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-helium")
        self.assertEqual(len(self.f.pedidos("google", "/models")), 1)
        self.f.modo["gemini"] = None
        self.assertEqual(self.central("gerar", gerar)[1]["modelo"], "gemini-helium", "o pedido seguinte já vai no que entrou no lugar")

    def test_a_lista_ainda_mostra_o_que_nao_responde(self):
        """O modelo está na lista, e um pedido diz que ele não existe: dois pedidos pequenos decidem (ele e o que vai entrar)."""
        self.da_1_158()
        rotas, velho, novo = self.f.google.rotas, "/models/gemini-3.8-flash:generateContent", "/models/gemini-helium:generateContent"
        responde, nao_ha = rotas[novo], (404, {"error": {"status": "NOT_FOUND", "message": "is no longer available"}})
        S.renovar_modelos("gemini", True)
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "ele responde: fica")
        rotas[velho] = rotas[novo] = nao_ha
        S.renovar_modelos("gemini", True)
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "nenhum dos dois responde: não pula de um para outro")
        rotas[novo] = (500, {})
        S.renovar_modelos("gemini", True)
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "na dúvida, fica")
        self.assertTrue(any("não consegui conferir o Gemini 3.8 Flash" in x for x in self.logs))
        rotas[novo] = responde
        S.conferir_modelos(ao_ligar=True)
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-3.8-flash", "sem um pedido que falhou, vale a lista, e nada se gasta")
        gerar = {"ia": "correria.gemini", "instructions": "Oi"}
        self.assertEqual(S._RELIDO_EM, {}, "os pedidos pequenos da conferência não gastam o minuto nem abrem outra leitura")
        fim = time.time() + 10
        with troca_insistente():
            self.assertEqual(self.central("gerar", gerar)[0], 502)
            while "saiu" not in S.estado()["central"]["gemini"] and time.time() < fim:
                time.sleep(0.02)
        self.assertEqual(S.estado()["central"]["gemini"]["saiu"], {"de": "Gemini 3.8 Flash", "para": "Gemini Helium"})
        self.assertEqual(self.central("gerar", gerar)[1]["modelo"], "gemini-helium", "o pedido seguinte já vai no que entrou no lugar")
        self.assertEqual(S.USO.resumo()["hoje"]["tipos"]["teste:gemini"], 7, "os pedidos pequenos aparecem no Uso da IA: 1, 2, 2 e 2")

    def test_o_apelido_que_o_pedido_nao_acha(self):
        """Fora da lista, a Anthropic ainda diz que o modelo existe, e o pedido diz que não."""
        self.da_1_158(claude="claude-haiku-4-5")
        self.f.claude.rotas["/v1/models/claude-haiku-4-5"] = (200, {"id": "claude-haiku-4-5-20251001", "lifecycle": "deprecated"})
        mensagens = self.f.claude.rotas["/v1/messages"]
        self.f.claude.rotas["/v1/messages"] = lambda h, c: (404, {"error": {"type": "not_found_error", "message": "model"}}) if c["model"] == "claude-haiku-4-5" else mensagens(h, c)
        S.renovar_modelos("claude")
        self.assertEqual(S.ler_config()["claude_modelo"], "claude-haiku-4-5")
        S.renovar_modelos("claude", True)
        self.assertEqual(S.ler_config()["claude_modelo"], "claude-haiku-5-5", "o mais novo da mesma linha")

    def test_a_pessoa_muda_enquanto_a_lista_vem(self):
        self.da_1_158()
        S.conferir_modelos()
        self.f.modelos_google[:] = [m for m in LISTA_GEMINI if m["name"] != "models/gemini-3.8-flash"]
        verdade = P.no_ar

        def no_ar(*a):
            S.salvar_config({"gemini_modelo": "gemini-4-carbon"})  # enquanto o app confere, ela escolhe outro
            return verdade(*a)
        with mock.patch.object(P, "no_ar", no_ar):
            S.renovar_modelos("gemini")
        self.assertEqual(S.ler_config()["gemini_modelo"], "gemini-4-carbon")
        self.assertNotIn("saiu", S.estado()["central"]["gemini"])
        listar = P.listar_gemini

        def apagou(chave):
            r = listar(chave)
            S.salvar_config({"gemini_chave": ""})
            return r
        with mock.patch.object(P, "listar_gemini", apagou):
            S.renovar_modelos("gemini")
        self.assertNotIn("gemini", C._ler_json(S.MODELOS.arq), "a lista não volta depois de a chave sair")

    def test_uma_leitura_de_cada_vez(self):
        self.da_1_158()
        entrou, solta, lidas = threading.Event(), threading.Event(), []

        def listar(chave):
            lidas.append(chave)
            entrou.set()
            solta.wait(5)
            return LISTA_GEMINI
        with mock.patch.object(P, "listar_gemini", listar):
            t = threading.Thread(target=S.renovar_modelos, args=("gemini",))
            t.start()
            entrou.wait(5)
            S.renovar_modelos("gemini")  # a outra já está lendo: volta na hora
            solta.set()
            t.join(5)
        self.assertEqual(len(lidas), 1)
        self.assertFalse(S.MODELOS.velha("gemini"))
        with mock.patch.object(P, "listar_gemini", side_effect=TypeError("veio torto")):  # um erro que ninguém esperava: uma linha no registro
            S.renovar_modelos("gemini")
        self.assertIn("Modelos: veio torto", self.logs)
        self.assertFalse(S._LENDO_MODELOS["gemini"].locked(), "e a próxima leitura ainda acontece")

    def test_o_main_le_a_lista_dos_de_mentira(self):
        """O main() começa o laço, e o laço lê a lista: num teste, dos servidores de mentira (o base.py tira os de verdade)."""
        self.da_1_158()

        class Falso:
            def __init__(self, *a):
                pass

            def serve_forever(self):
                pass
        with mock.patch.object(S, "ServidorWebhook", Falso), mock.patch.object(S, "_ServidorTela", Falso), mock.patch.object(S, "laco_notebook", lambda: None):
            S.main()
            fim = time.time() + 10
            while time.time() < fim and not (self.f.pedidos("google", "/models") and self.f.pedidos("claude", "/v1/models")):
                time.sleep(0.02)
        self.assertTrue(self.f.pedidos("google", "/models") and self.f.pedidos("claude", "/v1/models"))
        self.assertIn("127.0.0.1", os.environ["CORRERIA_GEMINI_API"] + os.environ["CORRERIA_CLAUDE_API"])
        fim = time.time() + 10
        while time.time() < fim and (S.MODELOS.velha("gemini") or S.MODELOS.velha("claude")):
            time.sleep(0.02)
        self.assertFalse(S.MODELOS.velha("gemini"))


class TestCampoModelo(Casa):
    """A rota /api/central/modelo: um pedido de verdade no escolhido antes de gravar."""

    def test_testa_e_guarda(self):
        self.da_1_158()
        st, r = self.post("central/modelo", {"provedor": "claude", "modelo": "claude-fable-5-2"})
        self.assertEqual((st, r["central"]["claude"]["modelo"], S.ler_config()["claude_modelo"]), (200, "claude-fable-5-2", "claude-fable-5-2"))
        _, _, cab, corpo = self.f.pedidos("claude", "/v1/messages")[-1]
        self.assertEqual((corpo["model"], corpo["fallbacks"], corpo["output_config"]["effort"], corpo["output_config"]["format"]["type"]), ("claude-fable-5-2", "default", "medium", "json_schema"),
                         "com o que os apps pedem")
        self.assertLess(len(json.dumps(corpo)), 700, "bem pequeno")
        st, r = self.post("central/modelo", {"provedor": "gemini", "modelo": "gemini-4-neon"})
        self.assertEqual((st, S.ler_config()["gemini_modelo"]), (200, "gemini-4-neon"))
        g = self.f.pedidos("google", "/models/gemini-4-neon:generateContent")[-1][3]["generationConfig"]
        self.assertEqual((g["responseMimeType"], g["thinkingConfig"]), ("application/json", {"thinkingLevel": "medium"}))
        self.assertEqual(S.USO.resumo()["hoje"]["tipos"], {"teste:claude": 1, "teste:gemini": 1}, "o teste gasta, e aparece no Uso da IA")
        self.assertGreater(S.CUSTOS.resumo()["hoje"], 0)

    def test_nao_respondeu_continua_o_de_antes(self):
        self.da_1_158()
        self.f.modo.update(claude=400, gemini=403)  # a conta sem aquele modelo; a chave sem acesso
        st, r = self.post("central/modelo", {"provedor": "claude", "modelo": "claude-opus-5-6"})
        self.assertEqual((st, r["erro"]), (400, "O Claude Opus 5.6 não funcionou com esta chave. Continua o Claude Opus 5.5."))
        st, r = self.post("central/modelo", {"provedor": "gemini", "modelo": "gemini-4-neon"})
        self.assertEqual((st, r["erro"]), (400, "O Google recusou a chave do Gemini: confira a chave em Configurações › Integrações › Gemini. Continua o Gemini 3.8 Flash."))
        self.assertEqual((S.ler_config()["gemini_modelo"], S.ler_config()["claude_modelo"]), ("gemini-3.8-flash", "claude-opus-5-5"))
        self.assertIn("estranho", S.USO.resumo()["ultimas"][1]["erro"], "o porquê, no Uso da IA")
        self.assertTrue(any("o Claude Opus 5.6 não respondeu ao teste" in x for x in self.logs))

    def test_o_que_a_rota_recusa(self):
        self.assertEqual(self.post("central/modelo", {"provedor": "gemini", "modelo": "gemini-4-neon"}), (400, {"erro": "Falta a chave do Gemini em Configurações › Integrações › Gemini."}))
        self.da_1_158()
        for corpo, erro in (({"provedor": "outro", "modelo": "x"}, "Provedor desconhecido."), ({}, "Provedor desconhecido."), ({"provedor": "gemini"}, "Modelo desconhecido."),
                            ({"provedor": "gemini", "modelo": "gemini-xenon"}, "Modelo desconhecido."), ({"provedor": "claude", "modelo": ["claude-opus-5-6"]}, "Modelo desconhecido.")):
            self.assertEqual(self.post("central/modelo", corpo), (400, {"erro": erro}), corpo)
        self.assertEqual(self.f.pedidos("claude", "/v1/messages") + self.f.pedidos("google", "/models/gemini-xenon:generateContent"), [])

    def test_o_mesmo_modelo_nao_gasta(self):
        self.da_1_158()
        self.assertEqual(self.post("central/modelo", {"provedor": "claude", "modelo": "claude-opus-5-5"})[0], 200)
        self.assertEqual(self.f.pedidos("claude", "/v1/messages"), [])

    def test_a_chave_sai_enquanto_testa(self):
        self.da_1_158()
        verdade = P.testar_modelo

        def testar(*a):
            r = verdade(*a)
            S.salvar_config({"claude_chave": ""})
            return r
        with mock.patch.object(P, "testar_modelo", testar):
            st, r = self.post("central/modelo", {"provedor": "claude", "modelo": "claude-opus-5-6"})
        self.assertEqual((st, r["erro"]), (400, "A chave do Claude mudou. Escolha o modelo de novo."))
        self.assertEqual((S.ler_config()["claude_chave"], S.ler_config()["claude_modelo"]), ("", "claude-opus-5-5"))

    def test_dois_ao_mesmo_tempo(self):
        self.da_1_158()
        saidas = []
        ts = [threading.Thread(target=lambda m=m: saidas.append(self.post("central/modelo", {"provedor": "gemini", "modelo": m})[0]))
              for m in ("gemini-4-neon", "gemini-4-carbon", "gemini-helium")]
        ts.append(threading.Thread(target=lambda: S.conferir_modelos(ao_ligar=True)))
        with troca_insistente():
            [t.start() for t in ts]
            [t.join(20) for t in ts]
        self.assertEqual(saidas, [200] * 3)
        c = S.ler_config()
        self.assertIn(c["gemini_modelo"], ("gemini-4-neon", "gemini-4-carbon", "gemini-helium"))
        self.assertEqual((c["gemini_chave"], c["claude_modelo"]), (GEMINI, "claude-opus-5-5"), "nada mais mudou")
        self.assertEqual(next(i["modelo"] for i in self.publico["ia"] if i["id"] == "correria.gemini"), c["gemini_modelo"])


class TestCusto(Casa):
    def test_o_que_nao_esta_na_tabela_de_precos(self):
        """Os tokens contam e o custo não vira zero calado: o app que pediu e o Uso da IA sabem que falta o preço."""
        self.f.modelos_google.append(modelo_gemini("gemini-xenon"))
        self.salvar("gemini")
        self.assertEqual(self.post("central/modelo", {"provedor": "gemini", "modelo": "gemini-xenon"})[0], 200)
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Leia.", "structure": {"nome": {"selector": {"text": {}}}}})
        self.assertEqual((r["modelo"], r["uso"]), ("gemini-xenon", {"entrada": 50, "saida": 10, "custo_usd": 0.0, "precos_de": "2026-12", "sem_preco": True}))
        e = S.estado()["custo_ia"]
        self.assertEqual((e["sem_preco"], e["mes"]), (["Gemini Xenon"], 0))
        t = next(x for x in e["tipos"] if x["tipo"] == "direta:economia:gemini")
        self.assertEqual((t["entrada"], t["saida"], t["chamadas"]), (50, 10, 1))
        self.post("central/modelo", {"provedor": "gemini", "modelo": "gemini-helium"})
        r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Leia.", "structure": {"nome": {"selector": {"text": {}}}}})[1]
        self.assertNotIn("sem_preco", r["uso"])
        self.assertGreater(r["uso"]["custo_usd"], 0)

    def test_pelo_modelo_que_respondeu(self):
        """O fallback do servidor: o Fable não quis, e o Opus 4.8 respondeu. O custo e o nome são os dele."""
        self.da_1_158(claude="claude-fable-5-2")
        self.f.modo["respondeu"] = "claude-opus-4-8"
        r = self.central("gerar", {"ia": "correria.claude", "instructions": "Leia.", "structure": {"nome": {"selector": {"text": {}}}}})[1]
        self.assertEqual(r["modelo"], "claude-opus-4-8")
        self.assertAlmostEqual(r["uso"]["custo_usd"], (1000 * 5 + 200 * 25) / 1e6)
        self.assertEqual(S.USO.resumo()["ultimas"][0]["ia"], "claude-opus-4-8")
        self.f.modo["respondeu"] = "claude-lince-9"
        self.central("gerar", {"ia": "correria.claude", "instructions": "Leia.", "structure": {"nome": {"selector": {"text": {}}}}})
        self.assertEqual(S.estado()["custo_ia"]["sem_preco"], ["Claude Lince 9"])

    def test_o_erro_que_foi_cobrado_entra_no_custo(self):
        self.da_1_158()
        self.f.modo["formato"] = 2
        st, r = self.central("gerar", {"ia": "correria.claude", "instructions": "Leia.", "structure": {"nome": {"selector": {"text": {}}}}})
        self.assertEqual((st, r["erro"]), (502, "O Claude respondeu fora do formato pedido."))
        c = S.CUSTOS.resumo()
        self.assertAlmostEqual(c["hoje"], round(2 * (1000 * 4 + 200 * 20) / 1e6, 4))
        self.assertEqual((c["tipos"][0]["entrada"], S.USO.resumo()["hoje"]["erros"]), (2000, 1))
        self.f.modo["claude"] = 400
        self.central("gerar", {"ia": "correria.claude", "instructions": "Leia."})
        self.assertEqual(S.CUSTOS.resumo()["tipos"][0]["chamadas"], 1, "o recusado sem gastar não conta no custo")

    def test_o_mes_e_os_meses_de_antes(self):
        c = C.Custos(os.path.join(pasta_temp(self), "custo.json"))
        c.registrar("a", "gemini-xenon", {"entrada": 10}, agora=datetime(2026, 12, 2))
        c.registrar("a", "gemini-argonio", {"entrada": 10}, agora=datetime(2026, 12, 3))
        c.registrar("a", "gemini-velho", {"entrada": 10}, agora=datetime(2026, 11, 3))
        c.registrar("a", "gemini-helium", {"entrada": 1000}, agora=datetime(2026, 12, 3))
        r = c.resumo(hoje=date(2026, 12, 5))
        self.assertEqual((r["sem_preco"], r["mes"]), (["gemini-argonio", "gemini-xenon"], 0.0015))
        self.assertEqual(c.resumo(hoje=date(2026, 12, 5) + timedelta(days=60))["sem_preco"], [])


if __name__ == "__main__":
    unittest.main()
