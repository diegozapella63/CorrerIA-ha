"""1.131.0: a central do CorrerIA (central.py e provedores.py): o central.json, a chave de cada app, a chave «Os apps podem
usar estas chaves», os limites, os vetores na ordem, as fontes da busca, a estrutura do ai_task em JSON Schema, os anexos, os
erros e o que nunca sai (IMEI, série, telefone). Sem rede: um Google e uma Anthropic de mentira. Dados inventados."""
import base64
import io
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
import urllib.parse
import wave
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor, ServidorFalso, apagar_pasta, remover
from tests.test_servidor import pedir

S = importar_servidor()
import central as C  # noqa: E402
import modelos as MD  # noqa: E402
import provedores as P  # noqa: E402

GEMINI = "teste-gemini-chave-de-mentira_" + "x" * 14
CLAUDE = "sk-ant-api03-chave-de-teste-" + "y" * 30
CHAVE_APP = "chave-da-economia-" + "z" * 24
ROTA_VETOR = f"/models/{P.VETOR_MODELO}:batchEmbedContents"
HELIUM = "/models/gemini-helium:generateContent"  # o Gemini de uma casa nova


def modelo_claude(id_, linha, criado, serve=True, **extra):
    """Um modelo como a Anthropic manda na lista (GET /v1/models)."""
    ok = {"supported": serve}
    return dict({"type": "model", "id": id_, "display_name": MD.nome_do_id(id_), "created_at": criado + "T00:00:00Z", "lifecycle": "active", "line": linha,
                 "max_input_tokens": 1000000, "max_tokens": 64000,
                 "capabilities": {"effort": {"supported": serve, "low": ok, "medium": ok, "high": ok}, "structured_outputs": ok, "image_input": ok, "pdf_input": ok}}, **extra)


def modelo_gemini(id_, **extra):
    """Um modelo como o Google manda na lista (GET /v1beta/models)."""
    return dict({"name": "models/" + id_, "displayName": MD.nome_do_id(id_), "supportedGenerationMethods": ["generateContent", "countTokens"], "thinking": True,
                 "inputTokenLimit": 1048576, "outputTokenLimit": 65536}, **extra)


# as listas de dezembro de 2026, do jeito que cada um manda (a do Claude, do mais novo para o mais velho)
LISTA_CLAUDE = [modelo_claude("claude-sonnet-5-6", "sonnet", "2026-12-15"), modelo_claude("claude-opus-5-6", "opus", "2026-12-11"),
                modelo_claude("claude-fable-5-2", "fable", "2026-12-01"), modelo_claude("claude-haiku-5-5", "haiku", "2026-11-07"),
                modelo_claude("claude-opus-5-5", "opus", "2026-10-02"), modelo_claude("claude-sonnet-5-5", "sonnet", "2026-10-01"),
                modelo_claude("claude-haiku-4-5-20251001", "haiku", "2025-10-01", serve=False),
                modelo_claude("claude-opus-4-1", "opus", "2025-08-05", lifecycle="deprecated"), modelo_claude("claude-opus-3", "opus", "2024-02-29", lifecycle="retired")]
LISTA_GEMINI = [modelo_gemini(i) for i in ("gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.5-flash-lite", "gemini-3-flash-preview", "gemini-3.1-pro-preview", "gemini-3.1-flash-lite",
                                           "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash", "gemini-4-argon", "gemini-4-hydrogen", "gemini-4-carbon",
                                           "gemini-4-neon", "gemini-helium", "gemini-4-neon-image", "gemini-3.8-flash-tts", "gemini-3.8-flash-001")] \
    + [modelo_gemini("gemini-embedding-001", supportedGenerationMethods=["embedContent"], thinking=False), modelo_gemini("gemma-3-27b-it", thinking=False)]


def vetor(t):
    """O vetor de mentira: o 2 na posição do número do texto («texto 3» → posição 3)."""
    v = [0.0] * P.DIM
    v[int("".join(ch for ch in t if ch.isdigit()) or 0) % P.DIM] = 2.0
    return v


class Falsos:
    """O Google e a Anthropic de mentira; .modo troca a resposta. 1.159.0: as listas de modelos (.modelos_google e
    .modelos_claude), em páginas de modo["pagina"]; modo["lista"]: o erro das listas; modo["quebra"]: a página que dá erro."""

    def __init__(self):
        self.modo = {}
        self.modelos_google, self.modelos_claude = list(LISTA_GEMINI), list(LISTA_CLAUDE)

        def pagina(h, lista, marca):
            """(os modelos desta página, a marca da próxima, ou o erro)"""
            busca = urllib.parse.parse_qs(urllib.parse.urlsplit(h.path).query)
            n, de = self.modo.get("pagina") or 1000, int((busca.get(marca) or ["p0"])[0].split("p")[-1])
            if self.modo.get("lista") or self.modo.get("quebra") == de:
                return None, None, (self.modo.get("lista") or 500, {"error": {"message": "sem lista"}})
            return lista[de * n:(de + 1) * n], f"p{de + 1}" if len(lista) > (de + 1) * n or self.modo.get("sem_fim") else "", None

        def lista_google(h, c):
            if h.headers.get("x-goog-api-key") != GEMINI:
                return 400, {"error": {"code": 400, "status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID"}]}}
            ms, prox, erro = pagina(h, self.modelos_google, "pageToken")
            return erro or (200, {"models": ms, **({"nextPageToken": prox} if prox else {})})

        def lista_claude(h, c):
            if h.headers.get("x-api-key") != CLAUDE:
                return 401, {"error": {"message": "invalid"}}
            ms, prox, erro = pagina(h, self.modelos_claude, "after_id")
            return erro or (200, {"data": ms, "has_more": bool(prox), "first_id": "p0", "last_id": prox})

        def embed(h, c):
            if h.headers.get("x-goog-api-key") != GEMINI:
                return 400, {"error": {"code": 400, "status": "INVALID_ARGUMENT", "details": [{"reason": "API_KEY_INVALID"}]}}
            if self.modo.get("gemini") == 429:
                return 429, {"error": {"status": "RESOURCE_EXHAUSTED", "details": [{"retryDelay": "37s"}]}}
            if self.modo.get("gemini") == 500:
                return 500, {"error": {"message": "interno"}}
            if self.modo.get("gemini") == "torto":
                return 200, {"embeddings": [{"values": [1.0]}]}
            return 200, {"embeddings": [{"values": vetor(r["content"]["parts"][0]["text"])} for r in c["requests"]]}

        def gerar(h, c):
            if self.modo.get("gemini") == 403:
                return 403, {"error": {"status": "PERMISSION_DENIED"}}
            if self.modo.get("gemini") == 404:
                return 404, {"error": {"status": "NOT_FOUND", "message": "models/x is not found"}}
            basico = "thinkingConfig" not in (c.get("generationConfig") or {}) and "documentMetadata" not in json.dumps(c["contents"])
            if self.modo.get("gemini") == 400 or (self.modo.get("gemini") == "basico" and not basico):  # um modelo que não aceita os opcionais
                return 400, {"error": {"status": "INVALID_ARGUMENT", "message": "Unknown field"}}
            if self.modo.get("gemini") == "vazio":
                return 200, {"candidates": [{"finishReason": "SAFETY"}]}
            if "tools" in c:  # a busca com fonte
                texto = '{"preco": 10}' if "JSON" in json.dumps(c.get("systemInstruction") or {}) else "Achei: R$ 10,00 na Loja Exemplo."
                return 200, {"candidates": [{"content": {"parts": [{"text": texto}]}, "groundingMetadata": {
                    "webSearchQueries": ["preço"], "groundingChunks": [
                        {"web": {"uri": "https://loja-exemplo.com.br/p", "title": "Loja Exemplo"}},
                        {"web": {"uri": "https://loja-exemplo.com.br/p", "title": "repetida"}},
                        {"web": {"uri": "javascript:alert(1)", "title": "ruim"}}, {"retrievedContext": {}}]}}],
                    "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20, "thoughtsTokenCount": 5}}
            if "responseSchema" in (c.get("generationConfig") or {}):
                return 200, {"candidates": [{"content": {"parts": [{"text": "pensando", "thought": True},
                                                                   {"text": json.dumps({"nome": "Furadeira", "extra": "{\"cor\": \"azul\"}"})}]}}],
                             "usageMetadata": {"promptTokenCount": 50, "candidatesTokenCount": 10}}
            return 200, {"candidates": [{"content": {"parts": [{"text": "Olá, Ana."}]}}]}

        def falar(h, c):  # 1.164.0: o Gemini Transcribe
            if self.modo.get("gemini") == 429:
                return 429, {"error": {"status": "RESOURCE_EXHAUSTED", "details": [{"retryDelay": "37s"}]}}
            if self.modo.get("gemini") == "torto":
                return 200, {"status": "failed"}
            ditos = [] if self.modo.get("gemini") == "vazio" else [{"type": "text", "text": "Comprar leite "}, {"type": "text", "text": "amanhã. "}]
            return 200, {"status": "completed", "steps": [{"type": "thought"}, {"type": "model_output", "content": ditos}],
                         "usage": {"total_input_tokens": 2000, "total_output_tokens": 100}}

        def mensagens(h, c):
            if h.headers.get("x-api-key") != CLAUDE:
                return 401, {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}
            m = self.modo.get("claude")
            if m == 529 and self.modo.setdefault("vezes", 0) < 1:
                self.modo["vezes"] += 1
                return 529, {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}
            if m == 429:
                return 429, {"type": "error", "error": {"type": "rate_limit_error", "message": "limite"}}, {"retry-after": "7"}
            if m == 400:
                return 400, {"type": "error", "error": {"type": "invalid_request_error", "message": "estranho"}}
            if m == 404:
                return 404, {"type": "error", "error": {"type": "not_found_error", "message": "model: " + c["model"]}}
            if m == "recusa":
                return 200, {"model": c["model"], "stop_reason": "refusal", "stop_details": {"type": "refusal", "category": "cyber"}, "content": []}
            if m == "corte":
                return 200, {"model": c["model"], "stop_reason": "max_tokens", "content": [{"type": "text", "text": "{"}]}
            uso = {"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
            if self.modo.get("formato"):  # 1.159.0: a resposta que não seguiu o formato (cobrada e sem conteúdo), tantas vezes
                self.modo["formato"] -= 1
                return 200, {"model": c["model"], "stop_reason": "schema_enforcement_failed", "usage": uso, "content": []}
            if any(t.get("name") == "web_search" for t in c.get("tools") or []):  # 1.138.0: a IA de pesquisar
                busca = {"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {"query": "furadeira"}}
                if m == "pausa" and len(c["messages"]) == 1:
                    return 200, {"model": c["model"], "stop_reason": "pause_turn", "usage": uso, "content": [busca]}
                pediu = json.dumps([c["messages"][0]["content"], c.get("system")], ensure_ascii=False)
                em_json = "JSON" in pediu
                txt = json.dumps({"nome": "Furadeira", "itens": [], "ok": True}) if em_json else "Achei a Furadeira por R$ 199."
                achou = [{"type": "web_search_result", "url": "https://loja-exemplo.com.br/f", "title": "Loja Exemplo"},
                         {"type": "web_search_result", "url": "https://loja-exemplo.com.br/f", "title": "repetida"},
                         {"type": "web_search_result", "url": "ftp://loja-exemplo.com.br", "title": "ruim"}]
                cita = [] if em_json else [{"type": "web_search_result_location", "url": "https://fabricante-exemplo.com.br/manual",
                                            "title": "Manual da Furadeira", "cited_text": "R$ 199"}]
                return 200, {"model": c["model"], "stop_reason": "end_turn", "usage": dict(uso, server_tool_use={"web_search_requests": 1}), "content": [
                    {"type": "text", "text": "Vou pesquisar {antes}."}, busca, {"type": "web_search_tool_result", "tool_use_id": "s1", "content": achou},
                    {"type": "text", "text": txt, **({"citations": cita} if cita else {})}]}
            if (c.get("output_config") or {}).get("format"):
                return 200, {"model": self.modo.get("respondeu") or c["model"], "stop_reason": "end_turn", "usage": uso, "content": [
                    {"type": "thinking", "thinking": "", "signature": "x"},
                    {"type": "text", "text": json.dumps({"nome": "Furadeira", "itens": [{"qual": "{\"a\": 1}"}], "ok": True})}]}
            return 200, {"model": c["model"], "stop_reason": "end_turn", "usage": uso, "content": [{"type": "text", "text": "Olá, Beto."}]}

        self.google = ServidorFalso({ROTA_VETOR: embed, "/interactions": falar, "/models": lista_google, **{f"/models/{i}:generateContent": gerar for i in
                                     ("gemini-helium", "gemini-4-neon", "gemini-4-carbon", "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-xenon", "gemini-2.5-flash")}})
        self.claude = ServidorFalso({"/v1/messages": mensagens, "/v1/models": lista_claude})

    def fechar(self):
        self.google.fechar()
        self.claude.fechar()

    def pedidos(self, qual, rota):
        return [p for p in getattr(self, qual).pedidos if p[1].split("?")[0] == rota]


class Base(unittest.TestCase):
    def setUp(self):
        for arq in (S.CONFIG_ARQ, S.CENTRAL.arq, S.CUSTOS.arq, S.USO.arquivo, S.MODELOS.arq):
            remover(arq)  # o servidor de um teste anterior ainda pode tê-lo aberto (WinError 32)
        S.CENTRAL.minuto.clear()
        S._RELIDO_EM.clear()
        P.SO_O_BASICO.clear()
        apagar_pasta(S.SHARE_DIR)
        os.makedirs(os.path.join(S.SHARE_DIR, "economia"))
        with open(os.path.join(S.SHARE_DIR, "economia", "correria.json"), "w") as f:
            json.dump({"app": "economia", "nome": "EconomIA", "url": "http://127.0.0.1:9", "chave": CHAVE_APP}, f)
        self.f = Falsos()
        self.addCleanup(self.f.fechar)
        self.dormidas = []
        for alvo, k, v in ((P, "GEMINI_API", self.f.google.url), (P, "CLAUDE_API", self.f.claude.url), (P, "dormir", self.dormidas.append)):
            p = mock.patch.object(alvo, k, v)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"CORRERIA_URL_INTERNA": "http://a1b2c3d4-correria:8099"})
        p.start()
        self.addCleanup(p.stop)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        self.srv.daemon_threads = True
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def chaves(self, gemini=True, claude=True):
        S.salvar_config({"gemini_chave": GEMINI if gemini else "", "claude_chave": CLAUDE if claude else ""})

    def central(self, rota, corpo, app="economia", chave=CHAVE_APP):
        cab = {"X-App": app, "Authorization": "Bearer " + chave} if app else {}
        st, r = pedir(self.url + "/api/central/" + rota, "POST", corpo, cab)
        return st, json.loads(r or b"{}")

    @property
    def publico(self):
        with open(os.path.join(S.SHARE_DIR, "correria", "central.json"), encoding="utf-8") as f:
            return json.load(f)


class TestArquivo(Base):
    def test_central_json_escrito_e_tirado(self):
        arq = os.path.join(S.SHARE_DIR, "correria", "central.json")
        self.assertIsNone(S.publicar_central())  # sem chave nenhuma, nada
        self.assertFalse(os.path.exists(arq))
        self.chaves(gemini=True, claude=False)
        d = self.publico
        self.assertEqual((d["versao"], d["url"], d["ip_url"]), (1, "http://a1b2c3d4-correria:8099", None))
        self.assertEqual(d["embeddings"], {"modelo": "gemini-embedding-001", "dim": 768, "rota": "/api/central/embeddings"})
        self.assertEqual(d["buscar"], {"modelo": "gemini-helium", "rota": "/api/central/buscar", "ia": ["correria.gemini"]})
        self.assertEqual(d["ia"], [{"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "gemini-helium"}])
        self.assertEqual(d["transcrever"], {"id": "correria.gemini", "nome": "Gemini (pelo CorrerIA)", "modelo": "gemini-transcribe-1",
                                            "rota": "/api/central/transcrever"})  # 1.164.0: o Falar dos apps
        self.assertNotIn(GEMINI, json.dumps(d))  # nenhum segredo
        S.salvar_config({"claude_chave": CLAUDE, "claude_modelo": "claude-sonnet-5-6", "gemini_modelo": "gemini-4-carbon"})
        d = self.publico
        self.assertEqual([(i["id"], i["modelo"]) for i in d["ia"]], [("correria.claude", "claude-sonnet-5-6"), ("correria.gemini", "gemini-4-carbon")])
        self.assertEqual(d["gerar"], {"rota": "/api/central/gerar", "pesquisar": True})
        S.salvar_config({"gemini_chave": ""})  # sem a do Gemini: sem embeddings; 1.138.0: a busca com fonte pelo Claude
        d = self.publico
        self.assertEqual(sorted(k for k in d if k != "gravado_em"), ["buscar", "gerar", "ia", "ip_url", "url", "versao"])
        self.assertEqual(d["buscar"], {"modelo": "claude-sonnet-5-6", "rota": "/api/central/buscar", "ia": ["correria.claude"]})
        S.salvar_config({"central_apps": False})  # desligada: só o endereço
        self.assertEqual(sorted(k for k in self.publico if k != "gravado_em"), ["ip_url", "url", "versao"])
        S.salvar_config({"claude_chave": ""})
        self.assertFalse(os.path.exists(arq))

    def test_endereco_interno(self):
        with mock.patch.dict(os.environ, {"CORRERIA_URL_INTERNA": ""}), mock.patch.object(S.socket, "gethostname", return_value="a1b2c3d4-correria"), \
                mock.patch.object(S.socket, "gethostbyname", return_value="172.30.33.5"):
            self.assertEqual(S.endereco_interno(), ("http://a1b2c3d4-correria:8099", "http://172.30.33.5:8099"))
        with mock.patch.dict(os.environ, {"CORRERIA_URL_INTERNA": ""}), mock.patch.object(S.socket, "gethostbyname", side_effect=OSError):
            self.assertIsNone(S.endereco_interno()[1])

    def test_gravar_falha_so_avisa(self):
        self.chaves()
        with mock.patch.object(C, "_gravar_json", side_effect=OSError("cheio")), mock.patch.object(S.CENTRAL, "log") as log:
            self.assertIsNone(S.publicar_central())
            log.assert_called()


class TestGravar(unittest.TestCase):
    def test_a_gravacao_que_falha_nao_deixa_o_temporario(self):
        """1.159.0: com o disco cheio (ou o arquivo preso), o .tmp ficava na pasta dos dados."""
        pasta = tempfile.mkdtemp()
        self.addCleanup(apagar_pasta, pasta)
        arq = os.path.join(pasta, "central.json")
        C._gravar_json(arq, {"a": 1})
        with mock.patch.object(C.os, "replace", side_effect=OSError("cheio")), self.assertRaises(OSError):
            C._gravar_json(arq, {"a": 2})
        self.assertEqual(os.listdir(pasta), ["central.json"])
        self.assertEqual(C._ler_json(arq), {"a": 1}, "o de antes continua")


class TestChaves(Base):
    def post(self, rota, corpo):
        st, r = pedir(self.url + "/api/" + rota, "POST", corpo)
        return st, json.loads(r or b"{}")

    def test_salvar_e_testar(self):
        st, r = self.post("central/chave", {"provedor": "gemini", "chave": "curta"})
        self.assertEqual((st, r["erro"]), (400, "Essa chave parece incompleta. Ela começa com AIza."))
        st, r = self.post("central/chave", {"provedor": "gemini", "chave": "teste-outra-chave-que-nao-vale_" + "x" * 14})
        self.assertEqual(st, 400)
        self.assertIn("recusou a chave do Gemini", r["erro"])
        st, r = self.post("central/chave", {"provedor": "gemini", "chave": GEMINI})
        self.assertEqual((st, r["central"]["gemini"]["chave"]), (200, "••••" + GEMINI[-4:]))
        self.assertNotIn(GEMINI, json.dumps(r))
        self.assertEqual(self.f.pedidos("google", ROTA_VETOR)[-1][2]["X-Goog-Api-Key"], GEMINI)  # a chave no cabeçalho
        self.assertNotIn(GEMINI, self.f.pedidos("google", ROTA_VETOR)[-1][1])  # nunca no endereço
        st, r = self.post("central/chave", {"provedor": "claude", "chave": "sk-ant-api03-errada-" + "e" * 30})
        self.assertEqual(st, 400)
        self.assertIn("recusou a chave do Claude", r["erro"])
        st, r = self.post("central/chave", {"provedor": "claude", "chave": "sem-o-comeco-" + "e" * 30})
        self.assertIn("sk-ant-", r["erro"])
        st, r = self.post("central/chave", {"provedor": "claude", "chave": CLAUDE})
        self.assertEqual(r["central"]["claude"]["chave"], "••••" + CLAUDE[-4:])
        cab = self.f.pedidos("claude", "/v1/models")[-1][2]
        self.assertEqual((cab["Anthropic-Version"], cab["X-Api-Key"]), ("2026-10-21", CLAUDE))
        self.assertEqual(S.ler_config()["claude_chave"], CLAUDE)
        st, r = self.post("central/chave", {"provedor": "claude", "chave": ""})  # vazio apaga
        self.assertEqual((st, r["central"]["claude"]["chave"], S.ler_config()["claude_chave"]), (200, "", ""))
        self.assertEqual(self.post("central/chave", {"provedor": "openai", "chave": "x"})[0], 400)

    def test_modelos_e_limites(self):
        self.chaves()
        e = S.estado()["central"]
        self.assertEqual([m["id"] for m in e["claude"]["modelos"]], ["claude-fable-5-2", "claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"])
        self.assertEqual((e["claude"]["modelo"], e["gemini"]["modelo"], e["apps"]), ("claude-opus-5-6", "gemini-helium", True))
        self.assertEqual(e["limites"], {"gerar": 200, "buscar": 30, "transcrever": 100, "embeddings": 600})
        with self.assertRaisesRegex(ValueError, "Modelo"):
            S.salvar_config({"claude_modelo": "claude-opus-5-5-20260101"})
        with self.assertRaisesRegex(ValueError, "Limite"):
            S.salvar_config({"central_limites": {"gerar": 7}})
        with self.assertRaisesRegex(ValueError, "incompleta"):
            S.salvar_config({"gemini_chave": "x"})
        S.salvar_config({"central_limites": {"buscar": 10}})
        self.assertEqual(S.ler_config()["central_limites"], {"gerar": 200, "buscar": 10, "transcrever": 100, "embeddings": 600})
        self.assertEqual(C.limites({"gerar": 3, "buscar": "x"}), C.LIMITES_PADRAO)


class TestAcesso(Base):
    def test_chave_do_app_e_x_app(self):
        self.chaves()
        corpo = {"textos": ["texto 1"]}
        self.assertEqual(self.central("embeddings", corpo)[0], 200)
        self.assertEqual(self.central("embeddings", corpo, chave="outra")[0], 401)
        self.assertEqual(self.central("embeddings", corpo, chave="")[0], 401)
        self.assertEqual(self.central("embeddings", corpo, app="desconhecido")[0], 401)
        self.assertEqual(self.central("embeddings", corpo, app="gerencia")[0], 401)  # sem o correria.json dele
        self.assertEqual(self.central("embeddings", corpo, app=None)[0], 401)
        S.salvar_config({"central_apps": False})
        st, r = self.central("embeddings", corpo)
        self.assertEqual(st, 403)
        self.assertIn("desligada", r["erro"])
        self.assertEqual(S.CENTRAL.atender("/api/central/outra", {}, {}, {})[0], 404)

    def test_pedido_ruim(self):
        self.chaves()
        for rota, corpo in (("embeddings", {"textos": []}), ("embeddings", {"textos": ["a"] * 101}), ("embeddings", {"textos": ["x" * 2001]}),
                            ("embeddings", {"textos": ["a"], "tipo": "OUTRO"}), ("buscar", {"pergunta": ""}), ("buscar", {"pergunta": "a", "instrucoes": "x" * 4001}),
                            ("buscar", {"pergunta": "a", "formato": "xml"}), ("gerar", {"ia": "outra", "instructions": "a"}),
                            ("gerar", {"ia": "correria.claude", "instructions": ""}), ("gerar", {"ia": "correria.claude", "instructions": "a", "structure": {"x": 1}}),
                            ("gerar", {"ia": "correria.claude", "instructions": "a", "anexos": [{"tipo": "text/html", "base64": "YQ=="}]})):
            st, r = self.central(rota, corpo)
            self.assertEqual(st, 400, (rota, corpo, r))
            self.assertTrue(r["erro"])
        st, r = pedir(self.url + "/api/central/embeddings", "POST", b"{nao json", {"X-App": "economia", "Authorization": "Bearer " + CHAVE_APP})
        self.assertEqual(st, 400)
        cab = {"X-App": "economia", "Authorization": "Bearer " + CHAVE_APP}
        self.assertEqual(S.CENTRAL.atender("/api/central/buscar", cab, [1], {"central_apps": True})[0], 400)

    def test_sem_a_chave_do_provedor(self):
        self.chaves(gemini=False, claude=False)
        for rota, corpo in (("embeddings", {"textos": ["a"]}), ("buscar", {"pergunta": "preço do café"}),
                            ("gerar", {"ia": "correria.claude", "instructions": "Oi"}), ("gerar", {"ia": "correria.gemini", "instructions": "Oi"})):
            st, r = self.central(rota, corpo)
            self.assertEqual(st, 503, rota)
            self.assertIn("sem a chave", r["erro"])


class TestLimites(Base):
    def test_buscar_por_dia(self):
        self.chaves()
        S.salvar_config({"central_limites": {"buscar": 10}})
        for _ in range(10):
            self.assertEqual(self.central("buscar", {"pergunta": "preço do café"})[0], 200)
        st, r = self.central("buscar", {"pergunta": "preço do café"})
        self.assertEqual(st, 429)
        self.assertGreater(r["espera"], 0)
        usado = S.estado()["central"]["usado"]
        self.assertEqual([(u["app"], u["nome"], u["servico"], u["hoje"]) for u in usado], [("economia", "EconomIA", "buscar", 10)])

    def test_embeddings_por_minuto(self):
        self.chaves()
        S.salvar_config({"central_limites": {"embeddings": 100}})
        agora = [float(int(time.time()))]
        with mock.patch.object(S.CENTRAL, "agora", lambda: agora[0]):
            self.assertEqual(self.central("embeddings", {"textos": [f"texto {i}" for i in range(60)]})[0], 200)
            st, r = self.central("embeddings", {"textos": [f"texto {i}" for i in range(41)]})
            self.assertEqual((st, r["espera"]), (429, 60))
            agora[0] += 30
            self.assertEqual(self.central("embeddings", {"textos": [f"texto {i}" for i in range(40)]})[0], 200)
            agora[0] += 31  # o primeiro lote saiu da janela
            self.assertEqual(self.central("embeddings", {"textos": [f"texto {i}" for i in range(60)]})[0], 200)
            st, r = self.central("embeddings", {"textos": ["texto 1"]})
            self.assertEqual((st, r["espera"]), (429, 29))

    def test_retry_after_no_429(self):
        self.chaves()
        S.salvar_config({"central_limites": {"gerar": 50}})
        e = S.CENTRAL._estado()
        e["dia"]["contas"]["economia"] = {"gerar": 50}
        C._gravar_json(S.CENTRAL.arq, e)
        req = S.urllib.request.Request(self.url + "/api/central/gerar", data=json.dumps({"ia": "correria.claude", "instructions": "Oi"}).encode(),
                                       method="POST", headers={"X-App": "economia", "Authorization": "Bearer " + CHAVE_APP, "Content-Type": "application/json"})
        with self.assertRaises(S.urllib.error.HTTPError) as x:
            S.urllib.request.urlopen(req, timeout=10)
        self.assertEqual(x.exception.code, 429)
        self.assertEqual(x.exception.headers["Retry-After"], str(json.loads(x.exception.read())["espera"]))


class TestServicos(Base):
    def test_vetores_na_ordem_e_limpos(self):
        self.chaves()
        textos = ["texto 5", "texto 2 com o (11) 98765-4321", "texto 9", "texto 1 IMEI: 012345678901234"]
        st, r = self.central("embeddings", {"textos": textos, "tipo": "RETRIEVAL_DOCUMENT"})
        self.assertEqual((st, r["modelo"], r["dim"]), (200, "gemini-embedding-001", 768))
        self.assertEqual([v.index(1.0) for v in r["vetores"]], [5, 2, 9, 1])  # na ordem, e normalizados
        pedido = self.f.pedidos("google", ROTA_VETOR)[-1][3]["requests"]
        self.assertEqual([x["taskType"] for x in pedido], ["RETRIEVAL_DOCUMENT"] * 4)
        self.assertEqual({x["outputDimensionality"] for x in pedido}, {768})
        enviados = [x["content"]["parts"][0]["text"] for x in pedido]
        self.assertEqual(enviados[1], "texto 2 com o […]")
        self.assertEqual(enviados[3], "texto 1 IMEI […]")
        self.assertEqual(S.USO.resumo()["hoje"]["tipos"], {"sentido:economia": 1})
        self.assertEqual(S.CUSTOS.resumo()["tipos"][0]["tipo"], "sentido:economia")

    def test_busca_com_fontes(self):
        self.chaves()
        st, r = self.central("buscar", {"pergunta": "preço do café 500 g", "instrucoes": "Só lojas do Brasil."})
        self.assertEqual(st, 200)
        self.assertEqual(r["texto"], "Achei: R$ 10,00 na Loja Exemplo.")
        self.assertEqual(r["fontes"], [{"titulo": "Loja Exemplo", "url": "https://loja-exemplo.com.br/p"}])
        self.assertEqual((r["modelo"], "dados" in r, "uso" in r), ("gemini-helium", False, False))
        pedido = self.f.pedidos("google", HELIUM)[-1][3]
        self.assertEqual(pedido["tools"], [{"google_search": {}}])
        st, r = self.central("buscar", {"pergunta": "preço do café", "formato": "json"})
        self.assertEqual(r["dados"], {"preco": 10})
        c = S.CUSTOS.resumo()["tipos"][0]
        self.assertEqual((c["tipo"], c["chamadas"], c["entrada"], c["saida"], c["buscas"]), ("busca:economia:gemini", 2, 200, 50, 2))
        self.assertEqual(c["ia"], "gemini", "1.151.0: a IA de cada tipo, para o Agrupar por IA")

    def test_busca_recusa_o_que_sobra(self):
        self.chaves()
        for perg in ("recall do celular IMEI 01-234567-890123-4", "garantia do número de série ABC12345", "ligar para 1199 9887 7665"):
            st, r = self.central("buscar", {"pergunta": perg})
            self.assertEqual(st, 400, perg)
            self.assertIn("IMEI", r["erro"])
        self.assertEqual(self.central("buscar", {"pergunta": "feriados de 2026-12-25 a 01/01/2027 às 10:30"})[0], 200)
        self.assertEqual(len(self.f.pedidos("google", HELIUM)), 1)

    def test_gerar_pelo_claude(self):
        self.chaves()
        estrutura = {"nome": {"description": "O nome.", "required": True, "selector": {"text": {}}},
                     "itens": {"selector": {"object": {"multiple": True, "fields": {"qual": {"selector": {"object": {}}}}}}},
                     "ok": {"selector": {"boolean": {}}}}
        foto = {"nome": "foto.jpg", "tipo": "image/jpeg", "base64": "data:image/jpeg;base64,/9j/4AAQ"}
        pdf = {"nome": "nota.pdf", "tipo": "application/pdf", "base64": "JVBERi0xLjQ="}
        st, r = self.central("gerar", {"ia": "correria.claude", "task_name": "Inventário", "instructions": "Leia. Fone (11) 99999-1234.",
                                       "structure": estrutura, "anexos": [foto, pdf]})
        self.assertEqual(st, 200, r)
        self.assertEqual(r["data"], {"nome": "Furadeira", "itens": [{"qual": {"a": 1}}], "ok": True})
        self.assertEqual((r["ia"], r["modelo"], r["uso"]["entrada"], r["uso"]["saida"]), ("correria.claude", "claude-opus-5-6", 1000, 200))
        self.assertAlmostEqual(r["uso"]["custo_usd"], (1000 * 4 + 200 * 20) / 1e6)
        self.assertEqual(r["uso"]["precos_de"], P.PRECOS_DE, "1.141.0: o mês da tabela de preços, para a nota do custo dos apps")
        _, _, cab, corpo = self.f.pedidos("claude", "/v1/messages")[-1]
        self.assertEqual((cab["Anthropic-Beta"], corpo["fallbacks"], corpo["max_tokens"]), ("server-side-fallback-2026-07-01", "default", 16000))
        for proibido in ("temperature", "top_p", "top_k", "thinking", "tool_choice"):
            self.assertNotIn(proibido, corpo)
        self.assertEqual(corpo["output_config"]["effort"], "medium")
        esquema = corpo["output_config"]["format"]
        self.assertEqual(esquema["type"], "json_schema")
        self.assertEqual(esquema["schema"]["required"], ["nome"])
        self.assertEqual(esquema["schema"]["properties"]["itens"]["items"]["properties"]["qual"]["type"], "string")
        blocos = corpo["messages"][0]["content"]
        self.assertEqual([b["type"] for b in blocos], ["image", "document", "text"])
        self.assertEqual(blocos[0]["source"], {"type": "base64", "media_type": "image/jpeg", "data": "/9j/4AAQ"})
        self.assertEqual(blocos[2]["text"], "Leia. Fone […].")
        S.salvar_config({"claude_modelo": "claude-haiku-5-5"})  # 1.159.0: o Haiku também leva o fallback; sem estrutura, o texto
        st, r = self.central("gerar", {"ia": "correria.claude", "instructions": "Diga oi."})
        self.assertEqual(r["data"], "Olá, Beto.")
        _, _, cab, corpo = self.f.pedidos("claude", "/v1/messages")[-1]
        self.assertEqual((cab["Anthropic-Beta"], corpo["fallbacks"], corpo["model"]), ("server-side-fallback-2026-07-01", "default", "claude-haiku-5-5"))
        # 1.152.0: o que o app pediu (o task_name) vai junto, para o Uso da IA dizer o que gasta; sem ele, como antes
        self.assertEqual(S.USO.resumo()["hoje"]["tipos"], {"direta:economia:claude:inventário": 1, "direta:economia:claude": 1})

    def test_gerar_pelo_gemini(self):
        self.chaves()
        estrutura = {"nome": {"selector": {"text": {}}}, "extra": {"selector": {"object": {}}},
                     "tipo": {"selector": {"select": {"options": ["a", {"value": "b", "label": "B"}], "multiple": True}}},
                     "n": {"selector": {"number": {"min": 0}}}}
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Leia.", "structure": estrutura,
                                       "anexos": [{"tipo": "image/png", "base64": "iVBORw0KGgo="}]})
        self.assertEqual(st, 200, r)
        self.assertEqual(r["data"], {"nome": "Furadeira", "extra": {"cor": "azul"}})
        self.assertEqual((r["modelo"], r["uso"]["entrada"], r["uso"]["saida"]), ("gemini-helium", 50, 10))
        corpo = self.f.pedidos("google", HELIUM)[-1][3]
        g = corpo["generationConfig"]
        self.assertEqual(g["responseMimeType"], "application/json")
        self.assertEqual(g["responseSchema"]["properties"]["tipo"], {"type": "ARRAY", "items": {"type": "STRING", "enum": ["a", "b"]}})
        self.assertEqual(g["responseSchema"]["properties"]["n"], {"type": "NUMBER"})
        self.assertNotIn("additionalProperties", json.dumps(g))
        self.assertEqual(corpo["contents"][0]["parts"][0], {"inline_data": {"mime_type": "image/png", "data": "iVBORw0KGgo="}})
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Diga oi."})
        self.assertEqual(r["data"], "Olá, Ana.")


    def test_1_138_busca_com_fonte_pelo_claude(self):
        """1.138.0 (o dono, à busca com fonte: "Claude ou Gemini"): o buscar com ia correria.claude vai pela busca na web
        do Claude; as fontes são as citadas ou, sem citação, as que a busca achou."""
        self.chaves()
        st, r = self.central("buscar", {"pergunta": "manual da furadeira Bosch GSB 13", "instrucoes": "Só do Brasil.", "ia": "correria.claude"})
        self.assertEqual(st, 200, r)
        self.assertEqual(r["texto"], "Achei a Furadeira por R$ 199.")
        self.assertEqual(r["fontes"], [{"titulo": "Manual da Furadeira", "url": "https://fabricante-exemplo.com.br/manual"}])
        self.assertEqual((r["modelo"], "uso" in r), ("claude-opus-5-6", False))
        corpo = self.f.pedidos("claude", "/v1/messages")[-1][3]
        self.assertEqual((corpo["tools"], corpo["system"]), ([P.BUSCA_WEB], "Só do Brasil."))
        st, r = self.central("buscar", {"pergunta": "manual da furadeira", "formato": "json", "ia": "correria.claude"})
        self.assertEqual(r["dados"], {"nome": "Furadeira", "itens": [], "ok": True})
        self.assertEqual(r["fontes"], [{"titulo": "Loja Exemplo", "url": "https://loja-exemplo.com.br/f"}])
        c = [t for t in S.CUSTOS.resumo()["tipos"] if t["tipo"] == "busca:economia:claude"][0]
        self.assertEqual(c["ia"], "claude")
        self.assertEqual((c["chamadas"], c["buscas"]), (2, 2))
        self.assertEqual(self.central("buscar", {"pergunta": "café", "ia": "outra"})[0], 400)
        self.assertEqual(len(self.f.pedidos("google", HELIUM)), 0, "o Gemini nem foi chamado")
        S.salvar_config({"gemini_chave": ""})  # só o Claude: sem ia, vai por ele
        st, r = self.central("buscar", {"pergunta": "café"})
        self.assertEqual((st, r["texto"]), (200, "Achei a Furadeira por R$ 199."))
        st, r = self.central("buscar", {"pergunta": "café", "ia": "correria.gemini"})
        self.assertEqual(st, 503)
        self.assertIn("Gemini", r["erro"])

    def test_1_138_pesquisar_na_internet(self):
        """1.138.0 (o dono: "no inventaria não deveria aparecer no para pesquisar na internet o Claude pelo Correria?"): a IA
        de pesquisar dos apps pela central, com a busca na web do Claude ou a Busca do Google do Gemini."""
        self.chaves()
        estrutura = {"nome": {"selector": {"text": {}}}, "ok": {"selector": {"boolean": {}}}}
        st, r = self.central("gerar", {"ia": "correria.claude", "instructions": "Ache a furadeira.", "structure": estrutura, "pesquisar": True})
        self.assertEqual(st, 200, r)
        self.assertEqual(r["data"], {"nome": "Furadeira", "itens": [], "ok": True})
        corpo = self.f.pedidos("claude", "/v1/messages")[-1][3]
        self.assertEqual(corpo["tools"], [P.BUSCA_WEB])
        self.assertNotIn("format", corpo["output_config"], "com a busca, o formato vai no texto")
        self.assertIn("JSON Schema", corpo["messages"][0]["content"][-1]["text"])
        st, r = self.central("gerar", {"ia": "correria.claude", "instructions": "Preço da furadeira?", "pesquisar": True})
        self.assertEqual(r["data"], "Achei a Furadeira por R$ 199.", "só o texto depois da busca")
        self.f.modo["claude"] = "pausa"
        n = len(self.f.pedidos("claude", "/v1/messages"))
        st, r = self.central("gerar", {"ia": "correria.claude", "instructions": "Preço da furadeira?", "pesquisar": True})
        self.assertEqual((st, r["data"], r["uso"]["entrada"]), (200, "Achei a Furadeira por R$ 199.", 2000))
        segundo = self.f.pedidos("claude", "/v1/messages")[-1][3]
        self.assertEqual(len(self.f.pedidos("claude", "/v1/messages")) - n, 2)
        self.assertEqual([m["role"] for m in segundo["messages"]], ["user", "assistant"], "o pause_turn volta igual")
        self.f.modo["claude"] = None
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Preço da furadeira?", "structure": {"preco": {"selector": {"number": {}}}},
                                       "pesquisar": True})
        self.assertEqual((st, r["data"]), (200, {"preco": 10}))
        corpo = self.f.pedidos("google", HELIUM)[-1][3]
        self.assertEqual(corpo["tools"], [{"google_search": {}}])
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Preço?", "pesquisar": True})
        self.assertEqual(r["data"], "Achei: R$ 10,00 na Loja Exemplo.")
        st, r = self.central("gerar", {"ia": "correria.claude", "instructions": "Ache.", "pesquisar": True,
                                       "anexos": [{"tipo": "image/png", "base64": "iVBORw0KGgo="}]})
        self.assertEqual(st, 400)
        self.assertIn("pesquisar", r["erro"])


    def test_1_164_a_fala_em_texto_pelo_gemini(self):
        """O Falar dos apps: o som (PCM) vira um .wav para o Google, em português, sem ele guardar; o texto volta com o custo."""
        self.chaves()
        pcm = bytes(range(256)) * 100
        st, r = self.central("transcrever", {"audio": base64.b64encode(pcm).decode()})
        self.assertEqual((st, r["texto"], r["modelo"]), (200, "Comprar leite amanhã.", "gemini-transcribe-1"))
        self.assertEqual(r["uso"], {"entrada": 2000, "saida": 100, "custo_usd": 0.00325, "precos_de": P.PRECOS_DE})
        c = self.f.pedidos("google", "/interactions")[-1][3]
        som = base64.b64decode(c["input"][0]["data"])
        with wave.open(io.BytesIO(som)) as w:
            self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate(), w.readframes(w.getnframes())), (1, 2, 16000, pcm))
        self.assertEqual((c["model"], c["store"], c["input"][0]["mime_type"]), ("gemini-transcribe-1", False, "audio/wav"))
        self.assertEqual(c["generation_config"]["transcription_config"]["language_codes"], ["pt-BR"])
        self.assertEqual(S.CUSTOS.resumo()["tipos"][0]["tipo"], "fala:economia:gemini")
        self.assertEqual([(u["nome"], u["servico"], u["hoje"]) for u in S.CENTRAL.usado()], [("EconomIA", "transcrever", 1)])

    def test_1_164_a_fala_que_nao_da(self):
        self.chaves()
        som = {"audio": base64.b64encode(bytes(32000)).decode()}
        for ruim in ({}, {"audio": 7}, {"audio": "não é base64"}, {"audio": base64.b64encode(bytes(100)).decode()}):
            self.assertEqual(self.central("transcrever", ruim)[0], 400, ruim)
        self.f.modo["gemini"] = "vazio"  # nada entendido: o app diz para tentar de novo
        self.assertEqual(self.central("transcrever", som)[1]["texto"], "")
        self.f.modo["gemini"] = "torto"
        self.assertEqual(self.central("transcrever", som), (502, {"erro": "O Google não passou a fala para texto. Tente de novo."}))
        self.f.modo["gemini"] = 429
        self.assertEqual(self.central("transcrever", som)[1]["espera"], 37)
        S.salvar_config({"central_limites": {"transcrever": 50}})
        with mock.patch.object(S.CENTRAL, "_estado", return_value={"dia": {"data": "x", "contas": {"economia": {"transcrever": 50}}}, "usado": {}}):
            self.assertEqual(self.central("transcrever", som)[1]["erro"], "O limite de 50 pedidos por dia deste app acabou.")
        self.chaves(gemini=False)
        self.assertEqual(self.central("transcrever", som), (503, {"erro": "O CorrerIA está sem a chave do Gemini."}))
        self.assertNotIn("transcrever", self.publico)

    def test_1_164_o_falar_daqui_pelo_gemini(self):
        """O microfone da Conversa e o áudio do WhatsApp com o Gemini API escolhido; sem a chave, volta o automático."""
        self.addCleanup(S.salvar_config, {"fala": ""})
        self.assertEqual([o["id"] for o in S.estado()["fala_tela"]["opcoes"]], ["stt.simulada", "stt.outra_simulada"])
        self.chaves(claude=False)
        S.salvar_config({"fala": "correria.gemini"})
        e = S.estado()
        self.assertEqual((e["fala_tela"]["nome"], e["fala"]["nome"], e["fala_tela"]["automatico"]), ("Gemini API", "Gemini API", "Fala simulada (teste)"))
        self.assertEqual(S.FALA.texto(bytes(32000), "wav", "correria.gemini"), "Comprar leite amanhã.")
        S.FALA.texto(b"OggS-audio", "ogg", "correria.gemini")
        self.assertEqual(self.f.pedidos("google", "/interactions")[-1][3]["input"][0], {"type": "audio", "mime_type": "audio/ogg", "data": base64.b64encode(b"OggS-audio").decode()})
        self.assertEqual({t["tipo"]: t["chamadas"] for t in S.CUSTOS.resumo()["tipos"]}, {"fala:correria:gemini": 2})
        self.f.modo["gemini"] = "torto"
        with self.assertRaisesRegex(S.fala.ErroFala, "não passou a fala para texto") as x:
            S.FALA.texto(bytes(32000), "wav", "correria.gemini")
        self.assertTrue(x.exception.de_novo)
        self.f.modo["gemini"] = "vazio"
        with self.assertRaisesRegex(S.fala.ErroFala, "Não entendi"):
            S.FALA.texto(bytes(32000), "wav", "correria.gemini")
        self.chaves(gemini=False)
        self.assertEqual((S.estado()["fala_tela"]["nome"], S.estado()["fala_tela"]["escolha_sumiu"]), ("Fala simulada (teste)", True))


class TestErros(Base):
    def test_erros_do_google(self):
        self.chaves()
        self.f.modo["gemini"] = 429
        st, r = self.central("embeddings", {"textos": ["a"]})
        self.assertEqual((st, r["espera"]), (429, 37))
        self.f.modo["gemini"] = 500
        self.assertEqual(self.central("embeddings", {"textos": ["a"]})[0], 503)
        self.f.modo["gemini"] = "torto"
        self.assertEqual(self.central("embeddings", {"textos": ["a"]})[0], 502)
        self.f.modo["gemini"] = 403
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Oi"})
        self.assertEqual(st, 503)
        self.assertIn("recusou a chave", r["erro"])
        self.f.modo["gemini"] = "vazio"
        st, r = self.central("gerar", {"ia": "correria.gemini", "instructions": "Oi"})
        self.assertEqual(st, 502)
        self.assertEqual(self.central("buscar", {"pergunta": "café"})[0], 502)
        self.assertEqual((S.USO.resumo()["hoje"]["erros"], S.USO.resumo()["hoje"]["cota"]), (5, 1))
        with mock.patch.object(P, "GEMINI_API", "http://127.0.0.1:9"):
            self.assertEqual(self.central("embeddings", {"textos": ["a"]})[0], 503)
        self.assertEqual(P.erro_google(400, b'{"error": {"message": "x"}}').status, 502)
        self.assertEqual(P.erro_google(429, b"nada").espera, 60)

    def test_erros_do_claude(self):
        self.chaves()
        gerar = {"ia": "correria.claude", "instructions": "Oi"}
        self.f.modo["claude"] = 529  # sobrecarregado uma vez: tenta de novo
        self.assertEqual(self.central("gerar", gerar)[0], 200)
        self.assertEqual(len(self.dormidas), 1)
        self.f.modo["claude"] = 429  # o retry-after, até 3 vezes; depois, 429 para o app
        st, r = self.central("gerar", gerar)
        self.assertEqual((st, r["espera"]), (429, 7))
        self.assertEqual(self.dormidas[1:], [7, 7, 7])  # 3 vezes de novo; depois, o app
        self.f.modo["claude"] = 400
        st, r = self.central("gerar", gerar)
        self.assertEqual((st, r["erro"]), (502, "A Anthropic não aceitou o pedido."), "1.158.0: o texto em inglês não vai para o app")
        self.assertIn("estranho", S.USO.resumo()["ultimas"][0]["erro"], "ele fica no Uso da IA")
        self.f.modo["claude"] = "recusa"
        st, r = self.central("gerar", gerar)
        self.assertEqual(st, 502)
        self.assertIn("cyber", r["erro"])
        self.f.modo["claude"] = "corte"
        self.assertEqual(self.central("gerar", gerar)[0], 502)
        self.f.modo["claude"] = None
        S.salvar_config({"claude_chave": "sk-ant-api03-outra-chave-" + "w" * 30})
        self.assertEqual(self.central("gerar", gerar)[0], 503)
        with mock.patch.object(P, "CLAUDE_API", "http://127.0.0.1:9"):
            self.assertEqual(self.central("gerar", gerar)[0], 503)

    def test_o_disco_cheio_nao_tira_a_resposta(self):
        """1.159.0: sem lugar para guardar o uso ou o custo, a resposta, que já foi paga, chega ao app; o registro diz por quê."""
        self.chaves()
        for onde, contou in ((S.USO, 0), (S.CUSTOS, 1)):
            diz = []
            with mock.patch.object(onde, "registrar", side_effect=OSError(28, "No space left on device")), \
                    mock.patch.object(S, "log", lambda *a: diz.append(" ".join(map(str, a)))):
                st, r = self.central("buscar", {"pergunta": "preço do café 500 g"})
            self.assertEqual((st, r.get("texto")), (200, "Achei: R$ 10,00 na Loja Exemplo."))
            self.assertEqual(diz, ["Uso da IA: não consegui guardar as contas: [Errno 28] No space left on device"])
            self.assertEqual((S.USO.resumo()["hoje"]["chamadas"], S.CUSTOS.resumo()["tipos"]), (contou, []))
        ditas = []

        def diz(*a):
            ditas.append(str(a[0]).split(":")[0])
        with mock.patch.object(os, "replace", side_effect=OSError(28, "No space left on device")), mock.patch.object(S, "log", diz), \
                mock.patch.object(S.CENTRAL, "log", diz):  # nenhum arquivo do app grava
            st, r = self.central("buscar", {"pergunta": "preço do café 500 g"})
        self.assertEqual((st, r.get("texto"), sorted(ditas)), (200, "Achei: R$ 10,00 na Loja Exemplo.", ["Central", "Uso da IA"]))

    def test_sem_chave_nos_provedores(self):
        for f in (lambda: P.claude_pedir("", "GET", "/v1/models"), lambda: P.gemini_pedir("", "GET", "models")):
            with self.assertRaises(P.ErroProvedor) as x:
                f()
            self.assertEqual(x.exception.status, 503)


class TestPartes(unittest.TestCase):
    def test_tarefa_do_app(self):
        """1.152.0 (o dono: "conversa é conversar, e pergunta à IA não é conversar também?"): o nome do pedido de cada app, do
        task_name, sem o nome do app nem o site ou o serviço do fim."""
        casos = {"GerencIA: ler holerite": "ler holerite", "GerencIA: conversa": "conversa", "GerencIA: preço do kWh": "preço do kwh",
                 "GerencIA: ofertas de banco.exemplo.com": "ofertas", "GerencIA: promoções de Ana Serviços": "promoções",
                 "GerencIA: promoções de parceiros": "promoções de parceiros", "CorrerIA · ler o arquivo": "ler o arquivo",
                 "Inventário": "inventário", "GerencIA": "", "": "", None: "", "x: Achar_o-item!!": "achar o item",
                 "App: " + "palavra " * 20: ("palavra " * 6).strip()[:40].strip()}
        for nome, esperado in casos.items():
            self.assertEqual(C.tarefa("gerencia", nome), esperado, nome)
        self.assertEqual(C.tarefa("economia", "EconomIA"), "")

    def test_custo_guarda_a_ia(self):
        """1.151.0: cada tipo do custo guarda a IA (Claude ou Gemini), pelo modelo; 1.152.1: sem o custo de cada dia (o dono,
        do Custo por dia do cartão Uso da IA: "pode tirar fora esse cara aqui")."""
        from datetime import date, datetime
        pasta = os.path.join(os.environ.get("TMPDIR") or os.environ.get("TEMP") or "/tmp", "correria-custo-dias")
        os.makedirs(pasta, exist_ok=True)
        arq = os.path.join(pasta, "custo.json")
        if os.path.exists(arq):
            os.remove(arq)
        self.addCleanup(lambda: os.path.exists(arq) and os.remove(arq))
        c = C.Custos(arq)
        c.registrar("conversa:claude", "claude-opus-5-5", {"entrada": 1000, "saida": 100}, agora=datetime(2026, 12, 2, 10))
        c.registrar("direta:gerencia:gemini:ler holerite", "gemini-3.8-flash", {"entrada": 1000}, agora=datetime(2026, 12, 4, 10))
        c.registrar("resumo", "claude-opus-5-5", {"entrada": 1000}, agora=datetime(2026, 11, 30, 10))
        r = c.resumo(hoje=date(2026, 12, 5))
        self.assertNotIn("dias", r)
        self.assertEqual({t["tipo"]: t.get("ia") for t in r["tipos"]}, {"conversa:claude": "claude", "direta:gerencia:gemini:ler holerite": "gemini"})

    def test_limpar_e_sobra(self):
        casos = {"Ligue (11) 99999-1234 amanhã": "Ligue […] amanhã", "+55 11 98765-4321": "[…]", "IMEI 012345678901234": "IMEI […]",
                 "R$ 1.234,56 em 20/11": "R$ 1.234,56 em 20/11", "Série 2024 nova": "Série 2024 nova"}
        for t, esperado in casos.items():
            self.assertEqual(P.limpar(t), esperado, t)
        self.assertTrue(P.sobra("123 456 789 012"))
        self.assertFalse(P.sobra("de 2026-12-25 a 01/01/2027, às 10:30, R$ 1.299,90"))

    def test_esquema_de_cada_seletor(self):
        s, livres = P.esquema({"t": {"selector": {"text": {"multiline": True}}, "required": True},
                               "n": {"selector": {"number": {}}, "description": "Quantos."},
                               "b": {"selector": {"boolean": {}}},
                               "s": {"selector": {"select": {"options": ["x", "y"]}}},
                               "m": {"selector": {"select": {"options": [{"value": "a"}], "multiple": True}}},
                               "o": {"selector": {"object": {"fields": {"k": {"selector": {"text": {}}, "required": True}}}}},
                               "l": {"selector": {"object": {"multiple": True}}},
                               "x": {"selector": {"outro": {}}}})
        p = s["properties"]
        self.assertEqual((s["required"], s["additionalProperties"]), (["t"], False))
        self.assertEqual(p["t"]["type"], "string")
        self.assertEqual((p["n"]["type"], p["n"]["description"]), ("number", "Quantos."))
        self.assertEqual(p["b"]["type"], "boolean")
        self.assertEqual(p["s"]["enum"], ["x", "y"])
        self.assertEqual((p["m"]["type"], p["m"]["items"]["enum"]), ("array", ["a"]))
        self.assertEqual((p["o"]["type"], p["o"]["required"], p["o"]["additionalProperties"]), ("object", ["k"], False))
        self.assertEqual((p["l"]["type"], p["l"]["items"]["type"]), ("array", "string"))
        self.assertEqual(p["x"]["type"], "string")
        self.assertIn(["l", "[]"], livres)
        self.assertEqual(P.restaurar({"l": ['{"a": 1}', "nada", "", 3]}, [["l", "[]"]]), {"l": [{"a": 1}, {}, {}, {}]})
        self.assertEqual(P.restaurar({"z": 1}, [["l"]]), {"z": 1})
        g = P.para_gemini(p["o"])
        self.assertEqual((g["type"], g["propertyOrdering"], "additionalProperties" in g), ("OBJECT", ["k"], False))
        for ruim in ({"a b": {}}, {"a": 1}):
            with self.assertRaises(ValueError):
                P.esquema(ruim)

    def test_anexos(self):
        self.assertEqual(P.conferir_anexos(None), [])
        for ruim in ("x", [{"tipo": "image/png", "base64": "YQ=="}] * 6, [{"tipo": "image/png", "base64": "@@"}], [{"tipo": "image/png", "base64": ""}]):
            with self.assertRaises(ValueError):
                P.conferir_anexos(ruim)
        with mock.patch.object(P, "MAX_ANEXOS_BYTES", 3), self.assertRaises(ValueError):
            P.conferir_anexos([{"tipo": "image/gif", "base64": "YWJj"}, {"tipo": "image/gif", "base64": "YQ=="}])

    def test_precos_e_json(self):
        from datetime import date
        self.assertEqual(P.preco("gemini-3.8-flash", date(2026, 12, 31))[:2], (0.75, 3.75))
        self.assertEqual(P.preco("gemini-3.8-flash", date(2027, 1, 1))[:2], (1.50, 7.50))
        self.assertAlmostEqual(P.custo("claude-opus-5-5", {"entrada": 1e6, "saida": 1e6, "cache_lida": 1e6, "cache_gravada": 1e6, "buscas": 100}),
                               4 + 20 + 0.2 + 5 + 1)
        self.assertEqual(P.json_do_texto('```json\n{"a": 1}\n```'), {"a": 1})
        self.assertIsNone(P.json_do_texto("nada"))


if __name__ == "__main__":
    unittest.main()
