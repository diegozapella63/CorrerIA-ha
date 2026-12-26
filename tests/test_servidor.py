"""server.py: a configuração (o token e a chave nunca voltam para a tela), quem pode conversar, o webhook da Meta (conferir
o endereço, a assinatura, https com o certificado), responder pelo app da família e a tela. A Meta e o GerencIA são de
mentira; pessoas e números inventados (Ana, Beto)."""
import base64
import http.client
import io
import hashlib
import hmac
import json
import re
import secrets
import os
import shutil
import socket
import ssl
import threading
from datetime import datetime, timedelta
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from tests.base import importar_servidor, AppFalso, MetaFalsa, ServidorFalso, certificado, diz_quem_administra, pasta_temp, ANA, ANA_WA, BETO, apagar_pasta, pelo_painel, remover
S = importar_servidor()
import apps  # noqa: E402
import whatsapp as W  # noqa: E402
from tests.test_whatsapp import entrega, texto  # noqa: E402

SEGREDO = "segredo-do-app-123"
TOKEN = "EAAtoken-de-teste-0000-1234"


def esperar(cond, s=8):
    fim = time.time() + s
    while time.time() < fim:
        if cond():
            return True
        time.sleep(0.03)
    return False


def pedir(url, metodo="GET", corpo=None, cab=None, contexto=None):
    dados = corpo if isinstance(corpo, bytes) or corpo is None else json.dumps(corpo).encode()
    req = urllib.request.Request(url, data=dados, method=metodo, headers={"Content-Type": "application/json", **(cab or {})})
    try:
        with urllib.request.urlopen(req, timeout=10, context=contexto) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


class Base(unittest.TestCase):
    def setUp(self):
        S.SEM_ESTRUTURA.clear()  # cada teste começa com a resposta estruturada ligada
        for arq in (S.CONFIG_ARQ, S.CONVERSAS_ARQ, S.MCP_ARQ):
            remover(arq)  # o servidor de um teste anterior ainda pode tê-lo aberto (WinError 32)
        S.AUT.pedidos.clear()
        S.AUT.codigos.clear()
        S.AUT.registros.clear()
        S.ESTADO["ia"] = None
        apagar_pasta(S.SHARE_DIR)
        os.makedirs(S.SHARE_DIR)
        S.ESTADO.update(ultimo_webhook=None, verificado_em=None, conta=None, conta_em=None)
        self.meta = MetaFalsa()
        self.addCleanup(self.meta.fechar)
        self.gerencia = ServidorFalso({"/api/integracao/conversa": lambda h, c: (200, {"resposta": f"Resposta para **{c['pessoa']['nome']}**: {c['texto']}"})})
        self.addCleanup(self.gerencia.fechar)
        for alvo, valor in (("GRAPH", self.meta.url), ("APPS", apps.Apps(S.SHARE_DIR, S.log, cache=0))):
            p = mock.patch.object(S, alvo, valor)
            p.start()
            self.addCleanup(p.stop)

    def configurar(self, pessoas=True, app=True, anexos=("image/jpeg", "application/pdf")):
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": SEGREDO, "endereco": "casa-exemplo.duckdns.org:8443"})
        if pessoas:
            S.salvar_pessoa("person.ana", ANA)
            S.salvar_pessoa("person.beto", BETO)
        if app:
            os.makedirs(os.path.join(S.SHARE_DIR, "gerencia"), exist_ok=True)
            with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w") as f:
                json.dump({"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "rota": "/api/integracao/conversa",
                           "url": self.gerencia.url, "chave": "chave-gerencia-" + "x" * 20, "anexos": list(anexos)}, f)

    def registro(self):
        return [(r["tipo"], r["quem"], r["texto"]) for r in S.ler_conversas()["registro"]][::-1]


# ---------------------------------------------------------------------------------------------------------------
class TestConfig(Base):
    def test_1_140_a_ordem_dos_cartoes_dos_graficos(self):
        # 1.140.0 (o dono: «Tem que ficar na aba no botão lá debaixo»): a ordem e os escondidos dos Gráficos, para a casa toda
        self.assertEqual(S.estado()["graficos"], {"ordem": [], "ocultos": []}, "de início, a ordem de sempre")
        S.salvar_config({"graficos_ordem": ["q:placar", "hoje", "casa:saude_da_casa"], "graficos_ocultos": ["hoje"]})
        self.assertEqual(S.estado()["graficos"], {"ordem": ["q:placar", "hoje", "casa:saude_da_casa"], "ocultos": ["hoje"]})
        for ruim in ("hoje", ["hoje", "hoje"], ["outro"], ["q:"], [1], ["q:x"] * (S.MAX_CARTOES + 1)):
            with self.subTest(ruim=str(ruim)[:40]), self.assertRaisesRegex(ValueError, "ordem dos cartões"):
                S.salvar_config({"graficos_ordem": ruim})
        self.assertEqual(S.ler_config()["graficos_ordem"], ["q:placar", "hoje", "casa:saude_da_casa"], "o que não vale não muda nada")
        # o config.json mexido à mão: só os que valem, sem repetir
        self.assertEqual(S.cartoes(["hoje", "hoje", "q:x", 3, "lixo", "casa:o_que_piorou"]), ["hoje", "q:x", "casa:o_que_piorou"])
        self.assertEqual(S.cartoes(None), [])
        S.salvar_config({"graficos_ordem": []})
        self.assertEqual(S.ler_config()["graficos_ordem"], [], "Voltar à ordem de sempre")

    def test_atalho_no_celular(self):
        # o caminho do app no Home Assistant, pelo nome do contêiner; fora dele, nada
        self.assertEqual(S.atalho("a1b2c3d4-correria"), "/app/a1b2c3d4_correria")
        self.assertIsNone(S.atalho("meu-computador"))
        self.assertIsNone(S.atalho(""))
        with mock.patch.dict(os.environ, {"CORRERIA_HOST": "e5f6a7b8-correria"}):
            self.assertEqual(S.estado()["atalho"], "/app/e5f6a7b8_correria")

    def test_painel_da_cronologia(self):
        # 1.2.0: o endereço da CronologIA no navegador (o tela do integracao.json dela) com ?painel=1; sem ele ou estranho, nada
        arq = os.path.join(S.SHARE_DIR, "cronologia", "integracao.json")
        self.assertIsNone(S.painel())
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        for tela, esperado in (("/api/hassio_ingress/AbC123_-xyz/", "/api/hassio_ingress/AbC123_-xyz/?painel=1"), ("/api/hassio_ingress/../../x", None),
                               ("https://outro.site/api/hassio_ingress/AbC123_-xyz", None), ("", None), (None, None)):
            with open(arq, "w") as f:
                json.dump({"app": "CronologIA", "tela": tela}, f)
            self.assertEqual(S.painel(), esperado, tela)
        with open(arq, "w") as f:
            f.write("não é json")
        self.assertIsNone(S.painel())
        with open(arq, "w") as f:
            json.dump({"app": "CronologIA", "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
        self.assertEqual(S.estado()["painel"], "/api/hassio_ingress/AbC123_-xyz/?painel=1")
        self.assertFalse(S.estado()["painel_cabecalho"])
        # 1.4.0: da CronologIA 1.97.0 em diante, &conversa=1 (os botões no alto do painel, sem a faixa daqui)
        for versao, cab in (("1.96.1", False), ("1.97.0", True), ("1.100.2", True), ("2.0.0", True), ("1.97", False), ("x", False)):
            with open(arq, "w") as f:
                json.dump({"app": "cronologia", "versao": versao, "tela": "/api/hassio_ingress/AbC123_-xyz"}, f)
            e = S.estado()
            self.assertEqual((e["painel"], e["painel_cabecalho"]), ("/api/hassio_ingress/AbC123_-xyz/?painel=1" + ("&conversa=1" if cab else ""), cab), versao)

    def test_casa_do_home_assistant(self):
        # 1.5.0: a casa (o Assist) como mais um app, ligada de início; só dentro do Home Assistant
        c = S.ler_config()
        self.assertEqual((c["casa"], c["recolher"]), (True, 3))
        self.assertEqual((S.estado()["casa"], S.estado()["recolher"]), ({"ligado": True, "disponivel": False, "kwh_preco": 0, "kwh_gerencia": False}, 3))
        self.assertFalse(any(f["id"].startswith("casa_") for f in S.FERR.todas()), "fora do Home Assistant, sem a casa")
        resposta = {"response": {"response_type": "action_done", "speech": {"plain": {"speech": "Luz da entrada ligada"}}, "data": {"success": [{"type": "entity", "name": "Luz da entrada"}]}}}
        ha = ServidorFalso({"/api/conversation/process": (200, resposta), "/api/states": (200, [{"entity_id": "light.entrada", "state": "off", "attributes": {"friendly_name": "Luz da entrada"}}])})
        self.addCleanup(ha.fechar)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            self.assertTrue(S.FERR.tem())
            self.assertEqual([f["id"] for f in S.FERR.todas()], ["casa_comando", "casa_estado", "casa_historico", "casa_tempo", "casa_manutencao", "casa_avisar"])
            texto, nomes = S.executar([{"ferramenta": "casa_comando", "argumentos": {"pedido": "liga a luz da entrada"}, "resumo": "Ligar a luz da entrada"}], {"id": "person.ana", "nome": "Ana"}, "WhatsApp")
            self.assertEqual((texto, nomes), ("Feito!\n- Luz da entrada ligada", ["Casa"]))
            metodo, caminho, cab, corpo = ha.pedidos[-1]
            self.assertEqual((metodo, caminho, cab["Authorization"], corpo), ("POST", "/api/conversation/process", "Bearer t", {"text": "liga a luz da entrada", "language": "pt-BR", "agent_id": "conversation.home_assistant"}))
            # 1.74.0: a leitura é só do que está exposto ao Assist (o assist_expostos, pelo WebSocket: TestExpostos174)
            with mock.patch.object(S, "assist_expostos", lambda: frozenset({"light.entrada"})):
                texto, _ = S.FERR.usar(S.FERR.achar("casa_estado"), {"busca": "entrada"}, {}, "Claude")
            self.assertEqual(texto, "- Luz da entrada: desligado (light.entrada)")
            with mock.patch.object(S, "assist_expostos", lambda: frozenset()):
                texto, _ = S.FERR.usar(S.FERR.achar("casa_estado"), {"busca": "entrada"}, {}, "Claude")
            self.assertTrue(texto.startswith("Nada com “entrada”") and "exposto ao Assist" in texto, texto)
            S.salvar_config({"casa": False})
            self.assertEqual(S.estado()["casa"], {"ligado": False, "disponivel": True, "kwh_preco": 0, "kwh_gerencia": False})
            self.assertFalse(S.FERR.tem())
        S.salvar_config({"recolher": 5})
        self.assertEqual(S.ler_config()["recolher"], 5)
        # 1.46.0: o preço do kWh é o da Conta de luz do GerencIA (o correria.json dele); aqui não se escreve
        self.assertEqual((S.kwh_do_gerencia(), S.CASA._preco()), (0, 0))
        os.makedirs(os.path.join(S.SHARE_DIR, "gerencia"), exist_ok=True)
        for v, fica in ((0.95, 0.95), (1.2345, 1.2345), (0, 0), (50, 0), ("0,95", 0), (True, 0), (None, 0)):
            with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w", encoding="utf-8") as f:
                json.dump({"app": "gerencia", "nome": "GerencIA", "url": "http://127.0.0.1:9", "chave": "k", "kwh_preco": v}, f)
            S.APPS.lista(forcar=True)
            self.assertEqual((S.kwh_do_gerencia(), S.estado()["casa"]["kwh_preco"], S.CASA._preco()), (fica, fica, float(fica)), v)
        self.assertTrue(S.estado()["casa"]["kwh_gerencia"])
        S.salvar_config({"kwh_preco": "0,50"})
        self.assertNotIn("kwh_preco", S.ler_config(), "o preço de antes, escrito aqui, não vale mais")
        os.remove(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"))
        S.APPS.lista(forcar=True)
        self.assertEqual((S.preco_kwh(50, calado=True), S.preco_kwh(True), S.preco_kwh("R$ 0,95")), (0, 0, 0.95))
        with self.assertRaises(ValueError):
            S.preco_kwh(50)
        # 1.159.0 (o dono: «todos esses casos deve ter uma opção 'Outros'»): o Outro da tela, de 1 a 120 minutos
        for v in (7, 45, 1, 120):
            S.salvar_config({"recolher": v})
            self.assertEqual((S.ler_config()["recolher"], S.estado()["recolher"]), (v, v))
        for ruim in (0, 121, -3, True, "5", 2.5, None, [5]):
            with self.assertRaisesRegex(ValueError, r"^De 1 a 120 minutos\.$"):
                S.salvar_config({"recolher": ruim})
        self.assertEqual(S.ler_config()["recolher"], 120, "o que não vale não muda nada")
        cru = S.ler_json(S.CONFIG_ARQ)
        self.addCleanup(S.gravar_config, cru)
        for guardado in (0, 500, "3", True, None):
            S.gravar_config(dict(cru, recolher=guardado))
            self.assertEqual(S.ler_config()["recolher"], 3, f"mexido à mão ({guardado!r}): o de início")

    def test_token_de_verificacao_criado_uma_vez(self):
        v = S.ler_config()["verificacao"]
        self.assertGreaterEqual(len(v), 16)
        self.assertEqual(S.ler_config()["verificacao"], v)

    def test_salvar_e_o_que_a_tela_ve(self):
        self.configurar(pessoas=False, app=False)
        c = S.ler_config()
        self.assertEqual((c["numero_id"], c["token"], c["segredo"], c["endereco"]), (MetaFalsa.NUMERO_ID, TOKEN, SEGREDO, "https://casa-exemplo.duckdns.org:8443"))
        e = S.estado()["config"]
        self.assertEqual((e["token"], e["segredo"]), ("••••1234", "••••-123"), "a tela só vê o fim")
        self.assertNotIn(TOKEN, json.dumps(S.estado()))
        self.assertNotIn(SEGREDO, json.dumps(S.estado()))
        self.assertEqual(e["webhook"], "https://casa-exemplo.duckdns.org:8443/webhook")
        self.assertTrue(S.estado()["pronto"])
        S.salvar_config({"token": "", "segredo": "  "})
        self.assertEqual((S.ler_config()["token"], S.ler_config()["segredo"]), (TOKEN, SEGREDO), "vazio: fica o que estava")

    def test_validacoes(self):
        with self.assertRaisesRegex(ValueError, "só números"):
            S.salvar_config({"numero_id": "abc"})
        with self.assertRaisesRegex(ValueError, "token parece incompleto"):
            S.salvar_config({"token": "curto"})
        with self.assertRaisesRegex(ValueError, "chave secreta parece incompleta"):
            S.salvar_config({"segredo": "com espaço no meio"})
        with self.assertRaisesRegex(ValueError, "Endereço inválido"):
            S.salvar_config({"endereco": "https:// nada"})
        self.assertEqual(S.limpar_endereco("https://casa-exemplo.duckdns.org:8443/webhook/"), "https://casa-exemplo.duckdns.org:8443")
        self.assertEqual(S.limpar_endereco("  "), "")

    def test_o_endereco_do_conector_e_dele(self):
        """1.14.0: o endereço público do conector MCP é separado do do webhook: a Meta pode chegar pelo Duck DNS, na
        porta 8443, e as IAs por outro domínio (o do túnel da Cloudflare, na 443)."""
        S.salvar_config({"endereco": "casa-exemplo.duckdns.org:8443", "endereco_mcp": "correria.casa-exemplo.com.br/mcp/"})
        c = S.ler_config()
        self.assertEqual((c["endereco"], c["endereco_mcp"]), ("https://casa-exemplo.duckdns.org:8443", "https://correria.casa-exemplo.com.br"))
        e = S.estado()
        self.assertEqual((e["config"]["webhook"], e["mcp"]["endereco"], e["mcp"]["url"]),
                         ("https://casa-exemplo.duckdns.org:8443/webhook", "https://correria.casa-exemplo.com.br", "https://correria.casa-exemplo.com.br/mcp"))
        S.salvar_config({"endereco": "outra-casa.duckdns.org:8443"})
        self.assertEqual(S.ler_config()["endereco_mcp"], "https://correria.casa-exemplo.com.br", "mudar o do webhook não mexe no do conector")
        S.salvar_config({"endereco_mcp": ""})
        e = S.estado()
        self.assertEqual((e["mcp"]["endereco"], e["mcp"]["url"], e["config"]["endereco"]), ("", "", "https://outra-casa.duckdns.org:8443"), "vazio: sem conector, e o webhook fica")
        with self.assertRaisesRegex(ValueError, r"Endereço inválido\. Ex\.: https://correria\.casa-exemplo\.com\.br"):
            S.salvar_config({"endereco_mcp": "https:// nada"})
        self.assertEqual(S.limpar_endereco("casa-exemplo.duckdns.org/mcp"), "https://casa-exemplo.duckdns.org/mcp", "o /mcp só sai do endereço do conector")

    def test_quem_atualiza_comeca_com_o_mesmo_endereco_nos_dois(self):
        """1.14.0: antes havia um endereço só. Quem já tinha continua com ele no conector, até escrever outro."""
        c = S.ler_json(S.CONFIG_ARQ)
        c.pop("endereco_mcp", None)
        c["endereco"] = "https://casa-exemplo.duckdns.org"
        S.gravar_config(c)
        self.assertEqual(S.ler_config()["endereco_mcp"], "https://casa-exemplo.duckdns.org")
        self.assertEqual(S.estado()["mcp"]["url"], "https://casa-exemplo.duckdns.org/mcp")
        S.salvar_config({"endereco": "casa-exemplo.duckdns.org:8443"})
        c = S.ler_config()
        self.assertEqual((c["endereco"], c["endereco_mcp"]), ("https://casa-exemplo.duckdns.org:8443", "https://casa-exemplo.duckdns.org"), "o do conector fica como estava")

    def test_o_certificado_do_conector_e_do_endereco_dele(self):
        from datetime import datetime, timezone
        S.salvar_config({"endereco": "casa-exemplo.duckdns.org:8443", "endereco_mcp": "correria.casa-exemplo.com.br"})
        with mock.patch.object(S, "certificado", return_value=("/ssl/fullchain.pem", "/ssl/privkey.pem")), \
                mock.patch.object(S, "validade_certificado", return_value=(datetime(2027, 1, 1, tzinfo=timezone.utc), "casa-exemplo.duckdns.org")):
            e = S.estado()
        self.assertEqual((e["webhook"]["cert_confere"], e["mcp"]["cert_confere"]), (True, False))

    def test_pessoas(self):
        S.salvar_pessoa("person.ana", "(11) 98765-0001")
        self.assertEqual(S.ler_config()["pessoas"], {"person.ana": ANA}, "sem o código do país: Brasil")
        with self.assertRaisesRegex(ValueError, "já é de outra pessoa"):
            S.salvar_pessoa("person.beto", ANA_WA)
        with self.assertRaisesRegex(ValueError, "Número inválido"):
            S.salvar_pessoa("person.beto", "123")
        with self.assertRaisesRegex(ValueError, "Pessoa inválida"):
            S.salvar_pessoa("../x", ANA)
        self.assertEqual(S.pessoa_do_numero(ANA_WA), {"id": "person.ana", "nome": "Ana"}, "o WhatsApp manda sem o 9")
        self.assertIsNone(S.pessoa_do_numero(BETO))
        S.salvar_pessoa("person.ana", "")
        self.assertEqual(S.ler_config()["pessoas"], {})

    def test_pessoas_do_home_assistant(self):
        ha = ServidorFalso({"/api/states": (200, [{"entity_id": "person.beto", "attributes": {"friendly_name": "Beto", "user_id": "u-beto"}},
                                                  {"entity_id": "person.ana", "attributes": {"friendly_name": "Ana"}},
                                                  {"entity_id": "sensor.x", "attributes": {}}])})
        self.addCleanup(ha.fechar)
        S._pessoas_cache.update(t=0, v=None)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            self.assertEqual(S.pessoas_ha(), [{"id": "person.ana", "nome": "Ana", "usuario": ""}, {"id": "person.beto", "nome": "Beto", "usuario": "u-beto"}])
            S.pessoas_ha()
            self.assertEqual(len(ha.pedidos), 1, "guardado por 1 minuto")
            self.assertEqual(ha.pedidos[0][2]["Authorization"], "Bearer t")
        S._pessoas_cache.update(t=0, v=None)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", "http://127.0.0.1:9/api"):
            self.assertEqual(S.pessoas_ha(), [], "sem o Home Assistant: ninguém")
        S._pessoas_cache.update(t=0, v=None)

    def test_pessoa_cadastrada_que_saiu_do_home_assistant(self):
        S.salvar_pessoa("person.carla_souza", "5511900000003")
        p = next(x for x in S.estado()["pessoas"] if x["id"] == "person.carla_souza")
        self.assertEqual((p["nome"], p["fora"]), ("Carla Souza", True))


# ---------------------------------------------------------------------------------------------------------------
class TestResponder(Base):
    def mandar(self, *msgs, **kw):
        S.receber(entrega(*msgs, **kw))

    def test_pergunta_vai_para_o_gerencia_e_a_resposta_volta(self):
        self.configurar()
        self.mandar(texto("Quanto gastei?"))
        self.assertEqual(self.meta.lidas()[0]["message_id"], "wamid.1", "marca como lida e mostra digitando")
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Resposta para *Ana*: Quanto gastei?")], "no jeito do WhatsApp")
        _, _, h, c = self.gerencia.pedidos[0]
        self.assertEqual((c["texto"], c["historico"], c["pessoa"]), ("Quanto gastei?", [], {"id": "person.ana", "nome": "Ana"}))
        self.assertEqual(self.registro(), [("recebida", "Ana", "Quanto gastei?"), ("enviada", "Ana", "Resposta para *Ana*: Quanto gastei?")])
        self.assertEqual(S.ler_conversas()["registro"][0]["app"], "GerencIA")

    def test_ronda_pelo_whatsapp(self):
        """1.41.0: «ronda» é respondido pelas rondas (sem ir ao app); no meio de uma ronda, a resposta leva os botões Próxima e Sair."""
        self.configurar()
        S.salvar_config({"rondas_on": True})  # 1.50.0: desligadas de início
        self.addCleanup(S.RONDAS_ATIVAS.clear)
        self.addCleanup(S.RONDAS_WA.clear)
        self.mandar(texto("Ronda"))
        self.assertEqual(self.gerencia.pedidos, [], "não foi para o app")
        self.assertRegex(self.meta.textos()[-1][1], r"^(Qual ronda\?|Nenhuma ronda disponível)")
        self.assertEqual(S.historico(ANA_WA)[0]["texto"], "Ronda")
        eid = S.rondas.RONDAS["compras"]["etapas"][0]["id"]
        S.RONDAS_ATIVAS["wa:" + W.canonico(ANA_WA)] = {"id": "compras", "onde": "", "i": 0, "etapas": [eid], "opcoes": [], "em": time.time()}
        self.mandar(texto("Quanto gastei?", mid="wamid.2"))
        self.assertEqual(self.meta.botoes()[-1], [("proxima", "Próxima"), ("sair", "Sair da ronda")])
        self.mandar(texto("Sair da ronda", mid="wamid.3"))
        self.assertEqual(self.meta.textos()[-1][1], "Saí da Ronda de compras.")
        self.assertEqual(S.RONDAS_ATIVAS, {})

    def test_a_conversa_vai_junto(self):
        self.configurar()
        self.mandar(texto("Quanto gastei?"))
        self.mandar(texto("e ontem?", mid="wamid.2"))
        hist = self.gerencia.pedidos[1][3]["historico"]
        self.assertEqual([m["papel"] for m in hist], ["eu", "ia"])
        self.assertEqual(hist[0]["texto"], "Quanto gastei?")
        self.assertEqual(S.historico(BETO), [], "cada pessoa a sua")

    def test_conversa_velha_recomeca(self):
        self.configurar()
        self.mandar(texto("Quanto gastei?"))
        c = S.ler_conversas()
        for m in c["conversas"][W.canonico(ANA)]:
            m["em"] = "2020-01-01T00:00:00"
        S._gravar_conversas(c)
        self.assertEqual(S.historico(ANA_WA), [])

    def test_numero_sem_cadastro_nao_recebe_resposta(self):
        self.configurar()
        self.mandar(texto("oi", de="5531999990000"), contatos=[{"profile": {"name": "Desconhecido"}, "wa_id": "5531999990000"}])
        self.assertEqual((self.meta.pedidos, self.gerencia.pedidos), ([], []))
        self.assertEqual(self.registro(), [("bloqueada", "Desconhecido", "oi")])

    def test_a_mesma_mensagem_uma_vez_so(self):
        self.configurar()
        self.mandar(texto("Quanto gastei?"))
        self.mandar(texto("Quanto gastei?"))
        self.assertEqual(len(self.meta.textos()), 1, "a Meta manda de novo quando não recebe o 200 a tempo")

    def test_figurinha_e_video(self):
        self.configurar()
        self.mandar({"from": ANA_WA, "id": "wamid.a", "type": "sticker", "sticker": {"id": "1"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, S.SO_TEXTO)])
        self.assertEqual(self.gerencia.pedidos, [])
        self.assertEqual(self.registro()[0], ("recebida", "Ana", "[sticker]"))

    # ---- fotos, PDFs e áudio
    def midia(self, mid, dados, tipo):
        self.meta.rotas[f"/{mid}"] = (200, {"url": f"{self.meta.url}/arquivo/{mid}", "mime_type": tipo, "file_size": len(dados)})
        self.meta.rotas[f"/arquivo/{mid}"] = (200, dados)

    def test_foto_vai_para_o_app_com_a_legenda(self):
        self.configurar()
        self.midia("FOTO1", b"\xff\xd8\xff-foto", "image/jpeg")
        self.gerencia.rotas["/api/integracao/conversa"] = (200, {"resposta": "Li 2 lançamentos na foto."})
        self.mandar({"from": ANA_WA, "id": "wamid.f", "type": "image", "image": {"id": "FOTO1", "mime_type": "image/jpeg", "caption": "Quanto deu?"}})
        c = self.gerencia.pedidos[0][3]
        self.assertEqual((c["texto"], c["anexo"]["tipo"], c["anexo"]["b64"]), ("Quanto deu?", "image/jpeg", "data:image/jpeg;base64,/9j/LWZvdG8="))
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Li 2 lançamentos na foto.")])
        self.assertEqual(self.registro()[0], ("recebida", "Ana", "[foto] Quanto deu?"))
        self.assertEqual(S.historico(ANA_WA)[0]["texto"], "[foto] Quanto deu?", "a conversa lembra da foto")

    def test_pdf(self):
        self.configurar()
        self.midia("DOC1", b"%PDF-1.7 fatura", "application/pdf")
        self.mandar({"from": ANA_WA, "id": "wamid.d", "type": "document", "document": {"id": "DOC1", "mime_type": "application/pdf", "filename": "fatura-nov.pdf"}})
        c = self.gerencia.pedidos[0][3]
        self.assertEqual((c["texto"], c["anexo"]["nome"], c["anexo"]["tipo"]), ("", "fatura-nov.pdf", "application/pdf"))
        self.assertEqual(self.registro()[0], ("recebida", "Ana", "[arquivo]"))

    def test_arquivo_que_nenhum_app_le(self):
        self.configurar(anexos=())
        self.mandar({"from": ANA_WA, "id": "wamid.d", "type": "document", "document": {"id": "DOC1", "mime_type": "application/zip", "filename": "x.zip"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, S.NAO_LE)])
        self.assertEqual(self.gerencia.pedidos, [])

    def test_arquivo_sem_app_nenhum(self):
        self.configurar(app=False)
        self.mandar({"from": ANA_WA, "id": "wamid.d", "type": "image", "image": {"id": "F", "mime_type": "image/jpeg"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, S.SEM_APP)])

    def test_arquivo_que_a_meta_nao_entrega(self):
        self.configurar()
        self.mandar({"from": ANA_WA, "id": "wamid.f", "type": "image", "image": {"id": "SUMIU", "mime_type": "image/jpeg"}})
        self.assertTrue(self.meta.textos()[0][1].startswith("Não consegui pegar o arquivo. "))
        self.assertEqual(self.gerencia.pedidos, [])

    def test_app_com_erro_no_anexo(self):
        self.configurar()
        self.midia("FOTO1", b"\xff\xd8", "image/jpeg")
        self.gerencia.rotas["/api/integracao/conversa"] = (500, "pane")
        self.mandar({"from": ANA_WA, "id": "wamid.f", "type": "image", "image": {"id": "FOTO1", "mime_type": "image/jpeg"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Não consegui falar com o GerencIA agora. Tente de novo daqui a pouco.")])

    def test_audio_vira_texto_para_o_app(self):
        self.configurar()
        self.midia("AUD1", b"OggS-audio", "audio/ogg; codecs=opus")
        ouvidos = []
        fala_falsa = mock.Mock(texto=lambda b, *a: ouvidos.append(b) or "Quanto gastei com mercado?", status=lambda *a: {"pronta": True, "nome": "Teste"})
        with mock.patch.object(S, "FALA", fala_falsa):
            self.mandar({"from": ANA_WA, "id": "wamid.a", "type": "audio", "audio": {"id": "AUD1", "mime_type": "audio/ogg; codecs=opus", "voice": True}})
        self.assertEqual(ouvidos, [b"OggS-audio"])
        self.assertEqual(self.gerencia.pedidos[0][3]["texto"], "Quanto gastei com mercado?", "o app recebe o texto")
        self.assertEqual(self.registro()[:2], [("recebida", "Ana", "[áudio] Quanto gastei com mercado?"), ("enviada", "Ana", "Resposta para *Ana*: Quanto gastei com mercado?")])

    def test_audio_sem_fala_para_texto(self):
        self.configurar()
        self.midia("AUD1", b"OggS", "audio/ogg")
        with mock.patch.object(S.FALA, "texto", side_effect=S.fala.ErroFala("A fala para texto não aceitou o áudio.")):
            self.mandar({"from": ANA_WA, "id": "wamid.a", "type": "audio", "audio": {"id": "AUD1"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Não consegui ouvir o áudio: A fala para texto não aceitou o áudio. Escreva a pergunta, por favor.")])
        self.assertEqual(self.gerencia.pedidos, [])

    def test_1_158_o_home_assistant_falhou_agora(self):
        """O que falhou agora pede o áudio de novo, sem juntar «Tente de novo.» com «Escreva a pergunta»."""
        self.configurar()
        self.midia("AUD1", b"OggS", "audio/ogg")
        with mock.patch.object(S.FALA, "texto", side_effect=S.fala.ErroFala("O Home Assistant não respondeu. Espere um pouco e tente de novo.", de_novo=True)):
            self.mandar({"from": ANA_WA, "id": "wamid.a", "type": "audio", "audio": {"id": "AUD1"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Não consegui ouvir o áudio. Mande de novo ou escreva a pergunta, por favor.")])
        self.assertEqual(self.gerencia.pedidos, [])

    def test_1_158_audio_que_a_meta_nao_entrega(self):
        self.configurar()
        self.meta.rotas["/AUD2"] = (200, {"url": "http://127.0.0.1:9/x", "mime_type": "audio/ogg"})
        with mock.patch.object(S, "log") as log:
            self.mandar({"from": ANA_WA, "id": "wamid.a2", "type": "audio", "audio": {"id": "AUD2"}})
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Não consegui ouvir o áudio. Mande de novo ou escreva a pergunta, por favor.")])
        self.assertTrue(any("Não consegui baixar o arquivo da Meta (" in str(c.args) for c in log.call_args_list), "o erro da rede, só no registro")

    def test_pausado_nao_responde(self):
        self.configurar()
        S.salvar_config({"ligado": False})
        self.mandar(texto("Quanto gastei?"))
        self.assertEqual(self.meta.pedidos, [])
        self.assertEqual(self.registro(), [("recebida", "Ana", "Quanto gastei? (respostas pausadas)")])

    def test_sem_app_explica_o_que_ligar(self):
        self.configurar(app=False)
        self.mandar(texto("Quanto gastei?"))
        self.assertEqual(self.meta.textos(), [(ANA_WA, S.SEM_APP)])

    def test_app_com_erro(self):
        self.configurar()
        self.gerencia.rotas["/api/integracao/conversa"] = (400, {"erro": "A IA está desligada."})
        self.mandar(texto("Quanto gastei?"))
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Não consegui falar com o GerencIA agora. Tente de novo daqui a pouco.")])
        self.assertIn(("erro", "GerencIA", "A IA está desligada."), self.registro())

    def test_erro_ao_mandar_vai_para_o_registro(self):
        self.configurar()
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}/messages"] = (400, {"error": {"code": 131047, "message": "Re-engagement"}})
        self.mandar(texto("Quanto gastei?"))
        self.assertIn(("erro", "WhatsApp", W.ERROS[131047]), self.registro())

    def test_de_outro_numero_da_conta_e_falhas(self):
        self.configurar()
        self.mandar(texto("oi"), numero_id="999")
        self.assertEqual(self.meta.pedidos, [], "mensagem para outro número da mesma conta da Meta")
        S.receber(entrega(statuses=[{"status": "failed", "recipient_id": ANA_WA, "errors": [{"code": 131026}]}]))
        self.assertEqual(self.registro()[-1], ("erro", "WhatsApp", f"Não chegou para Ana: {W.ERROS[131026]}"))

    def test_erro_inesperado_nao_derruba_as_outras(self):
        self.configurar()
        with mock.patch.object(S, "pessoa_do_numero", side_effect=[KeyError("x"), {"id": "person.beto", "nome": "Beto"}]):
            self.mandar(texto("um", mid="m1"), texto("dois", de=BETO, mid="m2"))
        self.assertEqual([t for _, t in self.meta.textos()], ["Resposta para *Beto*: dois"])
        self.assertTrue(any(t == "erro" and q == "CorrerIA" for t, q, _ in self.registro()))

    def test_fala_simulada_no_computador(self):
        self.assertEqual({k: S.estado()["fala"][k] for k in ("pronta", "nome")}, {"pronta": True, "nome": "Fala simulada (teste)"})

    def test_escolher_a_fala_para_texto(self):
        """1.38.0 (o padrão da família): Integrações › Falar escolhe a fala para texto, a do microfone e a do WhatsApp."""
        S.salvar_config({"fala": "stt.outra_simulada"})
        e = S.estado()
        self.assertEqual((e["fala_escolha"], e["fala_tela"]["nome"], e["fala"]["nome"], e["fala_tela"]["automatico"]),
                         ("stt.outra_simulada", "Outra fala simulada", "Outra fala simulada", "Fala simulada (teste)"))
        with self.assertRaises(ValueError):
            S.salvar_config({"fala": "conversation.x"})
        S.salvar_config({"fala": ""})
        self.assertEqual(S.estado()["fala_tela"]["nome"], "Fala simulada (teste)")

    def test_registro_guarda_so_as_ultimas(self):
        for n in range(S.MAX_REGISTRO + 5):
            S.registrar("recebida", "Ana", f"m{n}")
        r = S.ler_conversas()["registro"]
        self.assertEqual((len(r), r[0]["texto"]), (S.MAX_REGISTRO, f"m{S.MAX_REGISTRO + 4}"))

    def test_mascarar(self):
        self.assertEqual(S.mascarar("5531999990000"), "+5531•••0000")


# ---------------------------------------------------------------------------------------------------------------
class TestConversaTela(Base):
    """Conversar com a IA pela tela do CorrerIA: a mesma ponte, com a conversa de quem está na tela (o login do HA)."""
    ANA = {"X-Remote-User-Id": "u-ana", "X-Remote-User-Display-Name": "Ana Exemplo"}

    def setUp(self):
        super().setUp()
        self.addCleanup(S._gravar_tela, "u-ana", [])
        self.addCleanup(S._gravar_tela, "_", [])

    def test_quem_esta_na_tela(self):
        self.assertEqual(S.pessoa_da_tela(self.ANA), ({"id": "person.ana", "nome": "Ana"}, "u-ana"), "a pessoa ligada ao login")
        self.assertEqual(S.pessoa_da_tela({"X-Remote-User-Id": "u-x", "X-Remote-User-Name": "visita"}), ({"id": "", "nome": "visita"}, "u-x"))
        self.assertEqual(S.pessoa_da_tela({}), ({"id": "", "nome": "Você"}, "_"))

    def test_ola_com_o_primeiro_nome(self):
        self.assertEqual(S.ola_da_tela(self.ANA), "Ana", "a pessoa ligada ao login")
        self.assertEqual(S.ola_da_tela({"X-Remote-User-Id": "u-x", "X-Remote-User-Display-Name": "Carla  Souza"}), "Carla", "sem pessoa: o nome do login")
        self.assertEqual(S.ola_da_tela({"X-Remote-User-Id": "u-x", "X-Remote-User-Name": "visita"}), "visita")
        self.assertEqual(S.ola_da_tela({}), "", "sem login: sem o Olá (nunca \"Olá, Você\")")

    def test_pergunta_e_resposta_ficam_guardadas(self):
        self.configurar()
        pessoa, chave = S.pessoa_da_tela(self.ANA)
        r = S.conversar({"texto": "Quanto gastei?"}, pessoa, chave)
        self.assertEqual([(m["papel"], m["texto"], m.get("app")) for m in r["mensagens"]],
                         [("eu", "Quanto gastei?", None), ("ia", "Resposta para *Ana*: Quanto gastei?", "GerencIA")])
        c = self.gerencia.pedidos[0][3]
        self.assertEqual((c["canal"], c["pessoa"], c["historico"]), ("correria", {"id": "person.ana", "nome": "Ana"}, []))
        S.conversar({"texto": "e ontem?"}, pessoa, chave)
        self.assertEqual([m["texto"] for m in self.gerencia.pedidos[1][3]["historico"]], ["Quanto gastei?", "Resposta para *Ana*: Quanto gastei?"])
        self.assertEqual(len(S.conversa_tela("u-ana")), 4)
        self.assertEqual(S.conversa_tela("_"), [], "cada login a sua")
        self.assertEqual(self.meta.pedidos, [], "a conversa da tela não passa pela Meta")

    def test_trocar_de_conversa_enquanto_a_ia_pensa(self):
        """A revisão: a resposta vai para a conversa em que a pergunta foi feita. Antes, abrir outra conversa (ou a Nova
        conversa) enquanto a IA pensava punha a conversa de antes, com a resposta, por cima da que a pessoa abriu."""
        self.configurar()
        pessoa, chave = S.pessoa_da_tela(self.ANA)
        S.conversar({"texto": "Conversa A"}, pessoa, chave)
        a = S.conversa_aberta(chave)
        S.nova_conversa(chave)
        S.conversar({"texto": "Conversa B"}, pessoa, chave)
        b = S.conversa_aberta(chave)
        real = S.APPS.perguntar

        def no_meio(fazer):
            def f(*args, **kw):
                fazer()  # a pessoa mexe na tela enquanto o app responde
                return real(*args, **kw)
            return f

        def eu(cid):
            conv = {x["id"]: x for x in S._tela_de(S.ler_json(S.CONVERSAS_ARQ), chave)["lista"]}
            return [m["texto"] for m in conv[cid]["mensagens"] if m["papel"] == "eu"]

        with mock.patch.object(S.APPS, "perguntar", side_effect=no_meio(lambda: S.abrir_conversa(chave, a))):
            r = S.conversar({"texto": "e em B?"}, pessoa, chave)
        self.assertEqual((r["conversa"], [m["texto"] for m in r["mensagens"] if m["papel"] == "eu"]), (b, ["Conversa B", "e em B?"]))
        self.assertEqual((eu(a), eu(b)), (["Conversa A"], ["Conversa B", "e em B?"]), "a A fica como estava")
        self.assertEqual(S.conversa_aberta(chave), a, "a aberta continua a que a pessoa abriu")
        S.nova_conversa(chave)
        with mock.patch.object(S.APPS, "perguntar", side_effect=no_meio(lambda: S.abrir_conversa(chave, b))):
            r = S.conversar({"texto": "Conversa C"}, pessoa, chave)
        c = r["conversa"]
        self.assertNotIn(c, (a, b, None))
        self.assertEqual((eu(c), eu(b), S.conversa_aberta(chave)), (["Conversa C"], ["Conversa B", "e em B?"], b),
                         "a nova vira uma conversa da lista, sem abrir por cima da B")
        with mock.patch.object(S.APPS, "perguntar", side_effect=no_meio(lambda: S.apagar_conversa(chave, b))):
            r = S.conversar({"texto": "e agora?"}, pessoa, chave)
        self.assertIsNone(r["conversa"])
        self.assertNotIn(b, [x["id"] for x in S.conversas_tela(chave)], "a apagada no meio fica apagada")
        self.assertEqual([x["id"] for x in S.conversas_tela(chave)], [c, a])

    def test_foto_ou_pdf(self):
        self.configurar()
        pessoa, chave = S.pessoa_da_tela(self.ANA)
        r = S.conversar({"texto": "", "anexo": {"nome": "nota.jpg", "b64": "data:image/jpeg;base64,/9j/"}}, pessoa, chave)
        c = self.gerencia.pedidos[0][3]
        self.assertEqual(c["anexo"], {"tipo": "image/jpeg", "nome": "nota.jpg", "b64": "data:image/jpeg;base64,/9j/"})
        self.assertEqual(r["mensagens"][0]["anexo"], "nota.jpg")
        r = S.conversar({"anexo": {"nome": "x.zip", "b64": "data:application/zip;base64,UEs="}}, pessoa, chave)
        self.assertEqual(r["mensagens"][-1]["texto"], S.NAO_LE)
        with mock.patch.object(S, "MAX_ANEXO", 2):
            with self.assertRaisesRegex(ValueError, "passa de 15 MB"):
                S.conversar({"anexo": {"b64": "data:image/jpeg;base64,/9j/4AAQSkZJRg=="}}, pessoa, chave)

    def test_1_101_varios_arquivos_pela_rota(self):
        """1.101.0 (o dono: "Veja se tem outros apps assim que só vai deixar uma foto"): o app que lê vários pela rota (anexos_max,
        o GerencIA 1.133.0) recebe todos; o de antes lê o primeiro, e a resposta diz."""
        self.configurar()
        pessoa, chave = S.pessoa_da_tela(self.ANA)
        fotos = [{"nome": f"nota{n}.jpg", "b64": "data:image/jpeg;base64,/9j/"} for n in (1, 2)]
        r = S.conversar({"texto": "quanto deu?", "anexos": fotos}, pessoa, chave)
        self.assertNotIn("anexos", self.gerencia.pedidos[-1][3])
        self.assertIn("(O GerencIA leu só o primeiro arquivo. Mande os outros um de cada vez.)", r["mensagens"][-1]["texto"])
        arq = os.path.join(S.SHARE_DIR, "gerencia", "correria.json")
        with open(arq) as f:
            j = json.load(f)
        j["anexos_max"] = 6
        with open(arq, "w") as f:
            json.dump(j, f)
        S.APPS._quando = 0
        r = S.conversar({"texto": "quanto deu?", "anexos": fotos}, pessoa, chave)
        self.assertEqual([a["nome"] for a in self.gerencia.pedidos[-1][3]["anexos"]], ["nota1.jpg", "nota2.jpg"])
        self.assertNotIn("leu", r["mensagens"][-1]["texto"])
        j["anexos_max"] = 2
        with open(arq, "w") as f:
            json.dump(j, f)
        S.APPS._quando = 0
        r = S.conversar({"texto": "quanto deu?", "anexos": fotos + [dict(fotos[0], nome="nota3.jpg")]}, pessoa, chave)
        self.assertIn("(O GerencIA leu os 2 primeiros arquivos. Mande os outros depois.)", r["mensagens"][-1]["texto"])

    def test_sem_app_e_erros(self):
        pessoa, chave = S.pessoa_da_tela({})
        self.assertEqual(S.conversar({"texto": "oi"}, pessoa, chave)["mensagens"][-1]["texto"], S.SEM_APP)
        with self.assertRaisesRegex(ValueError, "Escreva uma mensagem."):
            S.conversar({"texto": " "}, pessoa, chave)
        self.configurar(pessoas=False)
        self.gerencia.rotas["/api/integracao/conversa"] = (400, {"erro": "A IA está desligada."})
        self.assertEqual(S.conversar({"texto": "oi"}, pessoa, chave)["mensagens"][-1]["texto"], "Não consegui falar com o GerencIA agora. A IA está desligada.")

    def test_guarda_so_as_ultimas_e_nao_atrapalha_o_resto(self):
        self.configurar()
        S.registrar("recebida", "Ana", "do WhatsApp")
        with mock.patch.object(S, "MAX_TELA", 4):
            for n in range(3):
                S.conversar({"texto": f"pergunta {n}"}, {"id": "", "nome": "Ana"}, "u-ana")
        self.assertEqual([m["texto"] for m in S.conversa_tela("u-ana") if m["papel"] == "eu"], ["pergunta 1", "pergunta 2"])
        S.registrar("recebida", "Ana", "outra")
        self.assertEqual(len(S.conversa_tela("u-ana")), 4, "gravar o registro do WhatsApp não apaga a conversa da tela")
        self.assertEqual(S.ler_conversas()["registro"][1]["texto"], "do WhatsApp")


class TestListaDeConversas(Base):
    """As conversas da tela, como nos chats de sempre: a nova começa vazia, a anterior fica na lista, abrir e apagar."""
    ANA = "u-ana"

    def setUp(self):
        super().setUp()
        if os.path.exists(S.CONVERSAS_ARQ):
            os.remove(S.CONVERSAS_ARQ)

    def falar(self, *textos):
        for t in textos:
            lista = S.conversa_tela(self.ANA) + [{"papel": "eu", "texto": t, "em": S.agora_iso()}, {"papel": "ia", "texto": "ok", "em": S.agora_iso()}]
            S._gravar_tela(self.ANA, lista)

    def test_nova_abrir_apagar(self):
        self.falar("Quanto gastei no mercado?\nem outubro", "e em setembro?")
        self.assertEqual([(x["titulo"], x["mensagens"], x["aberta"]) for x in S.conversas_tela(self.ANA)], [("Quanto gastei no mercado?", 4, True)],
                         "o nome é a primeira pergunta (a primeira linha)")
        S.guardar_pendente("tela:" + self.ANA, [{"ferramenta": "gerencia_lancar", "argumentos": {}}])
        r = S.nova_conversa(self.ANA)
        self.assertEqual((r["mensagens"], r["conversa"], S.conversa_tela(self.ANA)), ([], None, []))
        self.assertIsNone(S.pegar_pendente("tela:" + self.ANA), "a mudança esperando o sim sai")
        self.assertEqual(len(S.conversas_tela(self.ANA)), 1, "a nova só entra na lista com a primeira mensagem")
        self.falar("Lança 20 de padaria")
        lista = S.conversas_tela(self.ANA)
        self.assertEqual([(x["titulo"], x["aberta"]) for x in lista], [("Lança 20 de padaria", True), ("Quanto gastei no mercado?", False)])
        r = S.abrir_conversa(self.ANA, lista[1]["id"])
        self.assertEqual((len(r["mensagens"]), r["conversa"]), (4, lista[1]["id"]))
        self.falar("e em agosto?")
        self.assertEqual(S.conversas_tela(self.ANA)[0]["titulo"], "Quanto gastei no mercado?", "a que recebeu mensagem sobe")
        r = S.apagar_conversa(self.ANA, lista[1]["id"])
        self.assertEqual((r["mensagens"], r["conversa"], [x["titulo"] for x in r["conversas"]]), ([], None, ["Lança 20 de padaria"]),
                         "apagar a aberta: fica uma nova, vazia")
        with self.assertRaisesRegex(ValueError, "não existe mais"):
            S.abrir_conversa(self.ANA, lista[1]["id"])
        self.assertEqual(S.conversas_tela("_"), [], "cada login a sua")

    def test_apagar_e_desfazer(self):
        """1.158.0 (PADROES.md, «o Apagar, com o Desfazer depois»): a conversa apagada há pouco volta, com as mensagens, e a
        aberta volta aberta (se nenhuma outra abriu depois). Apagar outra não mexe na aberta, nem na ronda dela."""
        self.addCleanup(S._APAGADAS.clear)
        self.addCleanup(S.RONDAS_ATIVAS.clear)
        self.falar("Quanto gastei?")
        S.nova_conversa(self.ANA)
        self.falar("Lança 20 de padaria")
        aberta, outra = [x["id"] for x in S.conversas_tela(self.ANA)]
        S.RONDAS_ATIVAS[self.ANA] = {"id": "casa"}
        S.guardar_pendente("tela:" + self.ANA, [{"ferramenta": "gerencia_lancar", "argumentos": {}}])
        r = S.apagar_conversa(self.ANA, outra)
        self.assertEqual((r["conversa"], len(r["mensagens"]), [x["id"] for x in r["conversas"]]), (aberta, 2, [aberta]))
        self.assertTrue(self.ANA in S.RONDAS_ATIVAS and S.pegar_pendente("tela:" + self.ANA), "a ronda e o Sim são da aberta: ficam")
        r = S.desfazer_apagar(self.ANA, outra)
        self.assertEqual((r["conversa"], [x["id"] for x in r["conversas"]]), (aberta, [aberta, outra]), "de volta na lista, no lugar dela")
        with self.assertRaisesRegex(ValueError, "não existe mais"):
            S.desfazer_apagar(self.ANA, outra)  # uma vez só
        r = S.apagar_conversa(self.ANA, aberta)
        self.assertEqual((r["conversa"], self.ANA in S.RONDAS_ATIVAS), (None, False), "a aberta: a ronda acaba")
        with self.assertRaisesRegex(ValueError, "não existe mais"):
            S.desfazer_apagar("u-beto", aberta)  # cada login a sua
        r = S.desfazer_apagar(self.ANA, aberta)
        self.assertEqual((r["conversa"], [m["texto"] for m in r["mensagens"]]), (aberta, ["Lança 20 de padaria", "ok"]), "aberta de novo, com as mensagens")
        # com outra aberta no meio, volta só para a lista
        S.apagar_conversa(self.ANA, aberta)
        S.abrir_conversa(self.ANA, outra)
        self.assertEqual(S.desfazer_apagar(self.ANA, aberta)["conversa"], outra)
        # passado o tempo, não volta
        S.apagar_conversa(self.ANA, outra)
        with mock.patch.object(S.time, "time", return_value=time.time() + S.DESFAZER_APAGAR + 1), self.assertRaisesRegex(ValueError, "não existe mais"):
            S.desfazer_apagar(self.ANA, outra)

    def test_conversas_tela_com_busca(self):
        """1.61.0 (o dono: "opção de buscar aqui também para encontrar algum chat que foi discutido sobre algum tema"): a busca
        olha o nome e as mensagens, sem acento nem maiúscula, e devolve o trecho da mensagem achada."""
        self.falar("Quanto gastei no mercado?")
        S.nova_conversa(self.ANA)
        S._gravar_tela(self.ANA, [{"papel": "eu", "texto": "Tarefas da semana"},
                                  {"papel": "ia", "texto": "Você tem quatro tarefas para esta semana: trocar o filtro da geladeira da cozinha, pagar o condomínio do prédio e levar o cachorro ao veterinário na quinta."}])
        self.assertEqual(len(S.conversas_tela(self.ANA, "")), 2, "sem a busca, todas")
        achadas = S.conversas_tela(self.ANA, "  VETERINARIO ")
        self.assertEqual([x["titulo"] for x in achadas], ["Tarefas da semana"])
        self.assertIn("veterinário", achadas[0]["trecho"])
        self.assertTrue(achadas[0]["trecho"].startswith("…") and achadas[0]["trecho"].endswith("quinta."), achadas[0]["trecho"])
        pelo_nome = S.conversas_tela(self.ANA, "mercado")
        self.assertEqual([(x["titulo"], x.get("trecho")) for x in pelo_nome], [("Quanto gastei no mercado?", "Quanto gastei no mercado?")])
        self.assertEqual(S.conversas_tela(self.ANA, "padaria"), [])
        self.assertEqual(S._trecho("**Conta de luz**: R$ 230", "luz"), "Conta de luz: R$ 230", "sem as marcas")
        self.assertEqual(S._trecho("nada aqui", "xyz"), "")
        # 1.160.1: as palavras em qualquer ordem, na mesma mensagem ou no nome; o trecho em volta da primeira que aparece
        for q in ("filtro trocar", "cozinha  FILTRO", "condominio quinta"):
            self.assertEqual([x["titulo"] for x in S.conversas_tela(self.ANA, q)], ["Tarefas da semana"], q)
        self.assertIn("trocar o filtro", S.conversas_tela(self.ANA, "geladeira trocar")[0]["trecho"])
        self.assertEqual([x["titulo"] for x in S.conversas_tela(self.ANA, "mercado gastei")], ["Quanto gastei no mercado?"])
        self.assertEqual(S.conversas_tela(self.ANA, "filtro padaria"), [], "falta uma das palavras")
        self.assertEqual(S.conversas_tela(self.ANA, "filtro mercado"), [], "cada uma numa conversa")
        self.assertEqual(S._trecho("a chave da casa", "casa chave"), "a chave da casa")
        self.assertEqual(S._trecho("a chave da casa", ""), "a chave da casa")
        S._mudar_tela(self.ANA, lambda t: t["lista"][0].update({"titulo": "Só no nome", "mensagens": [{"papel": "eu", "texto": "oi"}]}))
        self.assertEqual([(x["titulo"], "trecho" in x) for x in S.conversas_tela(self.ANA, "nome")], [("Só no nome", False)], "achada pelo nome, sem trecho")
        self.assertEqual([(x["titulo"], "trecho" in x) for x in S.conversas_tela(self.ANA, "nome so")], [("Só no nome", False)], "no nome, em qualquer ordem")

    def test_titulos(self):
        self.assertEqual(S._titulo([{"papel": "eu", "texto": "x" * 80}]), "x" * 59 + "…")
        self.assertEqual(S._titulo([{"papel": "eu", "texto": "", "anexo": "nota.jpg"}]), "nota.jpg")
        self.assertEqual(S._titulo([{"papel": "ia", "texto": "oi"}]), "Conversa")

    def test_ate_30_conversas(self):
        for n in range(32):
            S.nova_conversa(self.ANA)
            S._gravar_tela(self.ANA, [{"papel": "eu", "texto": f"pergunta {n}"}])
        lista = S.conversas_tela(self.ANA)
        self.assertEqual((len(lista), lista[0]["titulo"], lista[-1]["titulo"]), (30, "pergunta 31", "pergunta 2"), "as mais velhas saem")

    def test_a_conversa_da_versao_anterior_vira_a_primeira_da_lista(self):
        # as datas relativas a hoje: uma data fixa passa dos 30 dias da limpeza das conversas velhas e o teste vence
        antes = datetime.now().replace(microsecond=0) - timedelta(days=2)
        em1, em2 = antes.isoformat(), (antes + timedelta(seconds=5)).isoformat()
        S.gravar_arquivo(S.CONVERSAS_ARQ, json.dumps({"tela": {self.ANA: [{"papel": "eu", "texto": "Quanto gastei?", "em": em1},
                                                                         {"papel": "ia", "texto": "R$ 300", "em": em2}]}}))
        lista = S.conversas_tela(self.ANA)
        self.assertEqual([(x["titulo"], x["aberta"], x["atualizada"]) for x in lista], [("Quanto gastei?", True, em2)])
        self.assertEqual(S.abrir_conversa(self.ANA, lista[0]["id"])["conversa"], lista[0]["id"], "o mesmo id até gravar")
        self.assertEqual(len(S.conversa_tela(self.ANA)), 2)


# ---------------------------------------------------------------------------------------------------------------
class TestNaoLidas(Base):
    """1.158.0 (o dono, com o print do menu do lado: "deve mostrar do lado em vermelho a quantidade de mensagens não lidas na
    conversa"): a mensagem da IA fica como não lida até a tela da pessoa dizer que a mostrou."""
    ANA = {"X-Remote-User-Id": "u-ana", "X-Remote-User-Display-Name": "Ana Exemplo"}

    def setUp(self):
        super().setUp()
        limpar = lambda: os.path.exists(S.CONVERSAS_ARQ) and os.remove(S.CONVERSAS_ARQ)
        limpar()
        self.addCleanup(limpar)

    def ia(self, texto, em):
        return {"papel": "ia", "texto": texto, "em": em, "app": "CorrerIA", "app_id": "_ia"}

    def test_a_resposta_entra_como_nao_lida(self):
        self.configurar()
        pessoa, chave = S.pessoa_da_tela(self.ANA)
        r = S.conversar({"texto": "Quanto gastei?"}, pessoa, chave)
        self.assertEqual(["nova" in m for m in r["mensagens"]], [False, True], "só a resposta: a pergunta é da pessoa")
        cid = r["conversa"]
        self.assertEqual(S.nao_lidas(chave), {cid: 1})
        S.conversar({"texto": "e ontem?"}, pessoa, chave)
        self.assertEqual(S.nao_lidas(chave), {cid: 2})
        self.assertEqual(S.nao_lidas("u-beto"), {}, "cada login as suas")
        self.assertFalse(any("nova" in m for m in self.gerencia.pedidos[1][3]["historico"]), "a marca não vai para a IA")
        S.nova_conversa(chave)
        outra = S.conversar({"texto": "Lança 20 de padaria"}, pessoa, chave)["conversa"]
        self.assertEqual(S.nao_lidas(chave), {cid: 2, outra: 1}, "de cada conversa")
        S.apagar_conversa(chave, cid)
        self.assertEqual(S.nao_lidas(chave), {outra: 1}, "a apagada não conta")

    def test_so_as_que_a_tela_mostrou(self):
        em = S.agora_iso()  # todas no mesmo segundo: a marca é de cada mensagem, não a hora
        cid, msgs = S._acrescentar_tela("u-ana", None, [{"papel": "eu", "texto": "Oi", "em": em}, self.ia("Um", em), self.ia("Dois", em), self.ia("Três", em)])
        _, do_beto = S._acrescentar_tela("u-beto", None, [self.ia("Do Beto", em)])
        marcas = [m["nova"] for m in msgs[1:]]
        self.assertEqual(len(set(marcas)), 3)
        antes = S.conversas_tela("u-ana")[0]["atualizada"]
        self.assertEqual(S.conversa_lida("u-ana", cid, marcas[:2]), {"nao_lidas": {cid: 1}}, "a que chegou depois continua não lida")
        self.assertEqual(["nova" in m for m in S.conversa_tela("u-ana")], [False, False, False, True])
        with mock.patch.object(S, "_mudar_tela", side_effect=AssertionError("gravou à toa")):
            for onde, quais in (("nao-existe", marcas), (cid, []), (cid, None), (cid, "tudo"), (cid, [None, 3])):
                self.assertEqual(S.conversa_lida("u-ana", onde, quais), {"nao_lidas": {cid: 1}})
        self.assertEqual(S.conversa_lida("u-ana", cid, marcas), {"nao_lidas": {}}, "as já lidas junto não atrapalham")
        self.assertEqual(S.conversas_tela("u-ana")[0]["atualizada"], antes, "ler não põe a conversa na frente das outras")
        S.conversa_lida("u-ana", S.conversa_aberta("u-beto"), [do_beto[0]["nova"]])
        self.assertEqual(len(S.nao_lidas("u-beto")), 1, "a Ana não lê pelo Beto")

    def test_as_de_antes_contam_como_lidas(self):
        """Quem atualiza não vê um número com tudo o que já conversou."""
        S._gravar_tela("u-ana", [{"papel": "eu", "texto": "Oi", "em": S.agora_iso()}, {"papel": "ia", "texto": "Olá", "em": S.agora_iso()}])
        self.assertEqual(S.nao_lidas("u-ana"), {})
        S.gravar_arquivo(S.CONVERSAS_ARQ, json.dumps({"tela": {"u-ana": [{"papel": "ia", "texto": "Da 0.5.0", "em": S.agora_iso()}]}}))
        self.assertEqual((S.nao_lidas("u-ana"), S.nao_lidas("u-x")), ({}, {}), "a lista de antes e quem nunca conversou")

    def test_o_resumo_do_dia_e_a_ronda(self):
        gente = [{"id": "person.ana", "usuario": "u-ana", "celulares": []}, {"id": "person.beto", "usuario": "u-beto", "celulares": []}]
        S.entregar_resumo("dia", "Hoje: nada marcado.", gente)
        self.assertEqual([list(S.nao_lidas(u).values()) for u in ("u-ana", "u-beto")], [[1], [1]], "o resumo espera na Conversa de cada um")

    def test_pela_tela(self):
        self.configurar()
        srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = f"http://127.0.0.1:{srv.server_address[1]}"
        ler = lambda rota, metodo="GET", corpo=None, cab=self.ANA: json.loads(pedir(url + rota, metodo, corpo, cab)[1])
        cid = ler("/api/conversa", "POST", {"texto": "Quanto gastei?"})["conversa"]
        self.assertEqual(ler("/api/estado")["nao_lidas"], {cid: 1})
        self.assertEqual(ler("/api/estado", cab={"X-Remote-User-Id": "u-beto"})["nao_lidas"], {}, "o estado é de quem está na tela")
        self.assertNotIn("nao_lidas", ler("/api/ia/verificar", "POST", {}), "as outras respostas não levam (a tela guarda à parte)")
        marca = ler("/api/conversa")["mensagens"][-1]["nova"]
        self.assertEqual(ler("/api/conversa/lida", "POST", {"conversa": cid, "lidas": [marca]}), {"nao_lidas": {}})
        self.assertEqual(ler("/api/estado")["nao_lidas"], {})
        self.assertEqual(ler("/api/conversa/lida", "POST", {}), {"nao_lidas": {}}, "sem a conversa, nada")


class IAFalsa:
    """A IA do Home Assistant de mentira: devolve as respostas da fila (ou um erro) e guarda os pedidos."""

    def __init__(self, *respostas):
        self.fila, self.pedidos = list(respostas), []

    def __call__(self, instrucoes):
        self.pedidos.append(instrucoes)
        r = self.fila.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


LANCAR = {"chamar": [{"ferramenta": "gerencia_lancar", "argumentos": {"descricao": "Feira", "valor": 32.5}, "resumo": "Lançar R$ 32,50 de Feira hoje"}]}
ALUGUEL = {"chamar": [{"ferramenta": "gerencia_lancar", "argumentos": {"descricao": "Aluguel", "valor": 2500}, "resumo": "Lançar R$ 2.500,00 de Aluguel"}]}


class TestComFerramentas(Base):
    """Os apps com ferramentas: a IA do Home Assistant lê e propõe; a mudança só acontece com o sim."""

    def setUp(self):
        super().setUp()
        self.configurar(app=False)
        self.app = AppFalso("GerencIA")
        self.addCleanup(self.app.fechar)
        self.app.publicar(S.SHARE_DIR, "gerencia")

    def ia(self, *respostas, pesquisar=None, ler=None):
        self.falsa = IAFalsa(*respostas)
        p = mock.patch.object(S, "AGENTE", S.ia.Agente(S.FERR, self.falsa, S.log, pesquisar=pesquisar, ler=ler))
        p.start()
        self.addCleanup(p.stop)

    def mandar(self, t, de=ANA_WA):
        n = len(self.meta.textos())
        S.receber(entrega(texto(t, de=de, mid="wamid." + secrets.token_hex(4))))
        return self.meta.textos()[n:]

    def test_le_e_responde(self):
        self.ia({"chamar": [{"ferramenta": "gerencia_resumo", "argumentos": {}}]}, {"resposta": "Você tem **3 contas**."})
        self.assertEqual(self.mandar("O que vence?"), [(ANA_WA, "Você tem *3 contas*.")])
        self.assertIn("Quem está conversando: Ana", self.falsa.pedidos[0])
        self.assertEqual(self.app.feitos[0]["cliente"], "WhatsApp")
        self.assertEqual(self.registro()[-1], ("enviada", "Ana", "Você tem *3 contas*."))
        self.assertEqual(S.ler_conversas()["registro"][0]["app"], "GerencIA")

    def test_1_126_a_continuacao_e_o_tamanho_do_pedido(self):
        """1.126.0: a resposta guarda as ferramentas que chamou (no WhatsApp e na tela), a pergunta seguinte as vê, e o tamanho
        de cada rodada vai para o registro e para o Uso da IA (na memória, as últimas 30 perguntas)."""
        S.PEDIDOS_IA.clear()
        self.assertIsNone(S.uso_pedido())
        self.assertIsNone(S.estado()["uso_pedido"])
        S.anotar_pedido({"letras": []})
        self.assertIsNone(S.uso_pedido(), "sem rodada (a IA simulada), nada a guardar")
        self.ia({"chamar": [{"ferramenta": "gerencia_resumo", "argumentos": {}}]}, {"resposta": "Você tem 3 contas."}, {"resposta": "Ontem, 2."})
        self.mandar("O que vence?")
        self.assertEqual(S.historico(ANA_WA)[-1]["usou"], [{"ferramenta": "gerencia_resumo", "argumentos": {}}])
        self.mandar("e ontem?")
        self.assertIn("IA [usou: gerencia_resumo {}]: Você tem 3 contas.", self.falsa.pedidos[2])
        self.assertNotIn("usou", S.historico(ANA_WA)[-1], "a resposta só de texto não chamou nada")
        u = S.uso_pedido()
        self.assertEqual((u["perguntas"], u["rodadas"]), (2, 1.5))
        self.assertLessEqual(abs(u["tokens"] - u["letras"] / 4), 0.75, "os tokens: as letras ÷ 4 (as letras vêm arredondadas)")
        self.assertEqual(u["ferramentas"], u["todas"], "um app só: o catálogo cabe e vai inteiro")
        self.assertEqual(S.estado()["uso_pedido"], u)
        pessoa, chave = S.pessoa_da_tela({"X-Remote-User-Id": "u-ana"})
        self.addCleanup(S._gravar_tela, "u-ana", [])
        self.ia({"chamar": [{"ferramenta": "gerencia_resumo", "argumentos": {"mes": "2026-11"}}]}, {"resposta": "Três contas."}, {"resposta": "Duas."})
        r = S.conversar({"texto": "O que vence?"}, pessoa, chave)
        self.assertEqual(r["mensagens"][-1]["usou"], [{"ferramenta": "gerencia_resumo", "argumentos": {"mes": "2026-11"}}])
        S.conversar({"texto": "e em dezembro?"}, pessoa, chave)
        self.assertIn('IA (GerencIA) [usou: gerencia_resumo {"mes":"2026-11"}]: Três contas.', self.falsa.pedidos[2])
        with mock.patch.object(S.AGENTE, "responder", side_effect=S.ia.ErroIA(S.apps.FORA_DO_AR, "503 UNAVAILABLE: The model is overloaded.")):
            S.conversar({"texto": "e agora?"}, pessoa, chave)
        self.assertEqual(S.uso_pedido()["perguntas"], 4, "o erro da IA não conta pedido sem rodada")

    def test_mudar_so_com_o_sim(self):
        self.ia(LANCAR)
        r = self.mandar("lança 32,50 de feira")
        self.assertEqual(r[0][1], "Vou fazer isto:\n- Lançar R$ 32,50 de Feira hoje\n\nToque em *Sim* para confirmar.")
        cod = S.pendente_id("wa:" + S.whatsapp.canonico(ANA_WA))
        self.assertEqual(self.meta.botoes(), [[(f"sim:{cod}", "Sim"), (f"nao:{cod}", "Não")]], "1.10.0: o Sim e o Não em botões; 1.158.0: com o código da mudança")
        self.assertEqual(self.app.feitos, [])
        r = self.mandar("Sim!")
        self.assertEqual(r[0][1], "Feito!\n- Lançado: Feira · R$ 32.5.", "1.75.0: sem o id, que é para a IA")
        f = self.app.feitos[-1]
        self.assertEqual((f["nome"], f["argumentos"], f["pessoa"], f["cliente"]), ("lancar", {"descricao": "Feira", "valor": 32.5}, {"id": "person.ana", "nome": "Ana"}, "WhatsApp"))
        self.assertEqual(S.ler_conversas()["pendentes"], {}, "vale uma vez só")
        self.ia({"resposta": "Sim o quê?"})
        self.assertEqual(self.mandar("sim")[0][1], "Sim o quê?", "sem nada esperando, sim é só uma mensagem")

    def test_o_sim_vale_so_para_a_mudanca_que_a_pessoa_leu(self):
        """1.158.0: a mesma pessoa em duas telas (a TV da sala e o celular): o Sim embaixo da feira não lança o aluguel, pedido
        depois na outra; a conversa volta com a mudança de agora e o aviso, e nada é feito nem escrito."""
        ana = {"id": "person.ana", "nome": "Ana"}
        self.addCleanup(S._gravar_tela, "u-ana", [])
        self.ia(LANCAR, ALUGUEL)
        feira = S.conversar({"texto": "lança 32,50 de feira"}, ana, "u-ana")["mensagens"][-1]
        aluguel = S.conversar({"texto": "lança 2500 de aluguel"}, ana, "u-ana")["mensagens"][-1]
        self.assertNotEqual(feira["mudanca"], aluguel["mudanca"])
        for t in ("Sim", "Não"):
            r = S.conversar({"texto": t, "mudanca": feira["mudanca"]}, ana, "u-ana")
            self.assertEqual((r["aviso"], r["mensagens"][-1]["mudanca"], len(r["mensagens"])), ("Essa mudança já foi trocada por outra. Confira a de agora.", aluguel["mudanca"], 4))
        self.assertEqual(self.app.feitos, [])
        r = S.conversar({"texto": "Sim", "mudanca": aluguel["mudanca"]}, ana, "u-ana")
        self.assertNotIn("aviso", r)
        self.assertEqual([f["argumentos"]["descricao"] for f in self.app.feitos], ["Aluguel"])
        r = S.conversar({"texto": "Sim", "mudanca": aluguel["mudanca"]}, ana, "u-ana")  # a outra tela, que ainda mostra o Sim
        self.assertEqual((r["aviso"], len(self.app.feitos), len(r["mensagens"])), ("Essa mudança não espera mais o Sim. Veja como ficou.", 1, 6))
        # no meio do caminho, na hora de pegar: a que espera é outra, e ela fica
        cod = S.guardar_pendente("tela:u-ana", [{"ferramenta": "gerencia_lancar", "argumentos": {}}])
        self.assertIsNone(S.pegar_pendente("tela:u-ana", "outra"))
        self.assertEqual(S.pendente_id("tela:u-ana"), cod)

    def test_o_botao_de_uma_mensagem_antiga_do_whatsapp(self):
        """1.158.0: no WhatsApp os botões de uma mensagem antiga continuam lá: o Sim da feira não lança o aluguel."""
        def tocar(bid):
            n = len(self.meta.textos())
            m = {**texto("", mid="wamid." + secrets.token_hex(4)), "type": "interactive", "interactive": {"type": "button_reply", "button_reply": {"id": bid, "title": "Sim"}}}
            S.receber(entrega(m))
            return [t for _, t in self.meta.textos()[n:]]
        self.ia(LANCAR, ALUGUEL)
        self.mandar("lança 32,50 de feira")
        self.mandar("lança 2500 de aluguel")
        feira, aluguel = [b[0][0] for b in self.meta.botoes()[-2:]]
        self.assertEqual(tocar(feira), ["Essa mudança já foi trocada por outra. Confira a de agora."])
        self.assertEqual(self.app.feitos, [])
        self.assertTrue(tocar(aluguel)[0].startswith("Feito!"))
        self.assertEqual([f["argumentos"]["descricao"] for f in self.app.feitos], ["Aluguel"])

    # ---- 1.17.0: a foto que a pessoa mandou vai para a ferramenta que recebe foto (uma tarefa do ResolvIA)
    FOTO_FERR = [{"nome": "tarefas", "titulo": "Tarefas", "descricao": "As tarefas.", "entrada": {"type": "object", "properties": {}}, "grava": False},
                 {"nome": "anexar_foto", "titulo": "Pôr a foto na tarefa", "descricao": "Guarda a foto numa tarefa.",
                  "entrada": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}, "grava": True, "anexo": ["image/jpeg"]}]

    def resolvia(self):
        app = AppFalso("ResolvIA", ferramentas=self.FOTO_FERR)
        self.addCleanup(app.fechar)
        normal = app.rotas["/api/integracao/ferramentas"]

        def rota(h, c):
            if h.command != "GET" and h.headers.get("Authorization") == f"Bearer {app.chave}" and c.get("nome") == "anexar_foto":
                app.feitos.append(c)
                return (200, {"texto": "Foto guardada em Arrumar o piso (Casa): agora tem 1 foto."}) if c.get("anexo") else (400, {"erro": "Falta a foto."})
            return normal(h, c)
        app.rotas["/api/integracao/ferramentas"] = rota
        os.makedirs(os.path.join(S.SHARE_DIR, "resolvia"), exist_ok=True)
        with open(os.path.join(S.SHARE_DIR, "resolvia", "correria.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "resolvia", "nome": "ResolvIA", "assunto": "listas de tarefas da casa", "url": app.url, "chave": app.chave,
                       "versao": "2.82.0", "ferramentas": "/api/integracao/ferramentas"}, f)
        return app

    def test_foto_para_uma_tarefa_pela_tela(self):
        rv = self.resolvia()
        self.addCleanup(S.FOTOS.clear)
        pessoa, chave = {"id": "person.ana", "nome": "Ana"}, "u-ana"
        anexar = {"chamar": [{"ferramenta": "resolvia_anexar_foto", "argumentos": {"id": "todo.casa:u1"}, "resumo": "Pôr a foto em Arrumar o piso"}]}
        self.ia(anexar)
        foto = "data:image/jpeg;base64,/9j/LWZvdG8="
        mini = "data:image/jpeg;base64,/9j/bWluaQ=="
        r = S.conversar({"texto": "põe essa foto na tarefa de arrumar o piso", "anexo": {"nome": "piso.jpg", "b64": foto, "mini": mini}}, pessoa, chave)
        ultima = r["mensagens"][-1]
        # 1.26.0: a miniatura que a tela fez fica na mensagem, e a resposta que usa o arquivo diz qual
        self.assertEqual((r["mensagens"][-2]["mini"], ultima["arquivo"]), (mini, "piso.jpg"))
        self.assertIn("Pôr a foto em Arrumar o piso", ultima["texto"])
        self.assertTrue(ultima.get("confirmar"), "espera o sim")
        self.assertIn("A pessoa mandou um arquivo há pouco (piso.jpg, foto JPG). Você não vê o arquivo e não pode adivinhar o que há nele.", self.falsa.pedidos[0])
        self.assertIn("resolvia_anexar_foto | grava | ResolvIA: Guarda a foto numa tarefa.", self.falsa.pedidos[0])
        self.assertIn("recebe o arquivo que a pessoa mandou (foto JPG; não vai nos argumentos", self.falsa.pedidos[0])
        self.assertEqual(rv.feitos, [], "nada antes do sim")
        r = S.conversar({"texto": "sim"}, pessoa, chave)
        self.assertIn("Foto guardada em Arrumar o piso (Casa): agora tem 1 foto.", r["mensagens"][-1]["texto"])
        self.assertEqual(r["mensagens"][-1]["arquivo"], "piso.jpg")
        self.assertNotIn("mini", rv.feitos[-1]["anexo"], "a miniatura não vai para o app")
        for ruim in ("data:image/png;base64,AAAA", "javascript:alert(1)", "data:image/jpeg;base64," + "A" * 20000):
            self.ia({"resposta": "Certo."})
            m = S.conversar({"texto": "tarefa nova com foto", "anexo": {"nome": "x.jpg", "b64": foto, "mini": ruim}}, pessoa, chave)["mensagens"][-2]
            self.assertNotIn("mini", m)
        S.FOTOS.clear()
        f = rv.feitos[-1]
        self.assertEqual((f["nome"], f["argumentos"], f["anexo"]), ("anexar_foto", {"id": "todo.casa:u1"}, {"tipo": "image/jpeg", "nome": "piso.jpg", "b64": foto}))
        self.assertIsNone(S.foto_de("tela:" + chave), "a foto foi para o lugar dela: não vai duas vezes")
        # sem foto à mão, a ferramenta não chega ao app e a resposta diz o que falta
        self.ia(anexar)
        S.conversar({"texto": "põe a foto na tarefa do piso"}, pessoa, chave)
        n = len(rv.feitos)
        r = S.conversar({"texto": "sim"}, pessoa, chave)
        self.assertIn("Não deu: Pôr a foto em Arrumar o piso. Falta o arquivo", r["mensagens"][-1]["texto"])
        self.assertEqual(len(rv.feitos), n)
        self.assertNotIn("A pessoa mandou um arquivo", self.falsa.pedidos[-1])
        # as ferramentas que recebem foto não aparecem para as IAs conectadas (por lá não há como mandar a foto)
        nomes = [t["name"] for t in S.mcp.Servidor(S.FERR, "9.9.9", "base").tratar({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, {})["result"]["tools"]]
        self.assertNotIn("resolvia_anexar_foto", nomes)
        self.assertIn("resolvia_tarefas", nomes)

    def test_a_ferramenta_de_ler_recebe_o_arquivo_na_hora_e_ele_continua_a_mao(self):
        """1.24.0: uma ferramenta de LEITURA que recebe o arquivo (<app>_ler_arquivo: a IA do app lê a foto ou o PDF): roda na
        hora, com o arquivo, e ele fica à mão para a gravação seguinte. O tipo que a ferramenta não recebe é dito."""
        app = AppFalso("CronologIA", ferramentas=[
            {"nome": "ler_arquivo", "titulo": "Ler foto ou PDF", "descricao": "Lê o arquivo.", "entrada": {"type": "object", "properties": {}}, "grava": False,
             "anexo": ["image/jpeg", "application/pdf"]}])
        self.addCleanup(app.fechar)
        vistos = []

        def rota(h, c):
            if h.command == "GET":
                return 200, {"instrucoes": "", "ferramentas": app.rotas_lista}
            vistos.append(c)
            return 200, {"texto": "No arquivo há 1 compromisso:\n- Festa da Lia · 2026-12-05 15:00"}
        app.rotas_lista = [{"nome": "ler_arquivo", "titulo": "Ler foto ou PDF", "descricao": "Lê o arquivo.", "entrada": {"type": "object", "properties": {}}, "grava": False,
                            "anexo": ["image/jpeg", "application/pdf"]}]
        app.rotas["/api/integracao/ferramentas"] = rota
        app.publicar(S.SHARE_DIR, "cronologia")
        self.addCleanup(S.FOTOS.clear)
        pessoa, chave = {"id": "person.ana", "nome": "Ana"}, "u-ana"
        self.ia({"chamar": [{"ferramenta": "cronologia_ler_arquivo", "argumentos": {}}]}, {"resposta": "Achei a Festa da Lia, dia 5 às 15h. Ponho na agenda?"})
        pdf = "data:application/pdf;base64,JVBERi0="
        r = S.conversar({"texto": "põe esse convite na agenda", "anexo": {"nome": "convite.pdf", "b64": pdf}}, pessoa, chave)
        self.assertEqual(r["mensagens"][-1]["texto"], "Achei a Festa da Lia, dia 5 às 15h. Ponho na agenda?")
        self.assertEqual(vistos[0]["anexo"], {"tipo": "application/pdf", "nome": "convite.pdf", "b64": pdf}, "a leitura recebe o arquivo, fora dos argumentos")
        self.assertIn("A pessoa mandou um arquivo há pouco (convite.pdf, PDF).", self.falsa.pedidos[0])
        self.assertIn("recebe o arquivo que a pessoa mandou (foto JPG, PDF;", self.falsa.pedidos[0])
        self.assertIn("Festa da Lia · 2026-12-05 15:00", self.falsa.pedidos[1], "o que o app leu volta para a IA")
        self.assertTrue(S.foto_de("tela:" + chave), "depois de lido, o arquivo continua à mão")
        # um tipo que a ferramenta não recebe: não chega ao app e a IA fica sabendo
        S.guardar_foto("tela:" + chave, {"tipo": "image/heic", "nome": "f.heic", "b64": "data:image/heic;base64,AAAA"})
        f = next(x for x in S.FERR.todas() if x["id"] == "cronologia_ler_arquivo")
        self.assertEqual(S.FERR.usar(f, {}, pessoa, "CorrerIA", anexo=S.foto_de("tela:" + chave)),
                         ("Esta ferramenta não recebe esse tipo de arquivo (image/heic); recebe: image/jpeg, application/pdf. Diga isso à pessoa.", True))
        self.assertEqual(len(vistos), 1)

    def test_foto_de_conta_continua_indo_para_quem_le(self):
        self.resolvia()
        self.addCleanup(S.FOTOS.clear)
        self.app.publicar(S.SHARE_DIR, "gerencia", rota="/api/integracao/conversa")
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), encoding="utf-8") as f:
            j = json.load(f)
        j.update(anexos=["image/jpeg"], assunto="finanças da casa: contas e faturas")
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w", encoding="utf-8") as f:
            json.dump(j, f)
        S.APPS._cache = None if hasattr(S.APPS, "_cache") else None
        self.app.rotas["/api/integracao/conversa"] = (200, {"resposta": "Li a fatura."})
        self.assertFalse(S.foto_para_ferramenta("quanto deu essa fatura?", "image/jpeg"), "fala de conta: vai para quem lê a foto")
        self.assertFalse(S.foto_para_ferramenta("", "image/jpeg"), "sem legenda: para quem lê")
        self.assertTrue(S.foto_para_ferramenta("põe na tarefa do piso", "image/jpeg"), "fala de tarefa: para a ferramenta")
        self.assertFalse(S.foto_para_ferramenta("põe na tarefa", "application/pdf"), "um PDF nenhuma ferramenta recebe")
        # 1.39.1: o «para» do assunto de quem lê não conta; o nome de um app que recebe a foto, sim
        j.update(assunto="finanças da casa: contas a pagar e as faturas que chegam por e-mail para conferir")
        with open(os.path.join(S.SHARE_DIR, "gerencia", "correria.json"), "w", encoding="utf-8") as f:
            json.dump(j, f)
        self.assertTrue(S.foto_para_ferramenta("Comprei um desses para a sala. Põe no resolvia", "image/jpeg"))
        self.assertTrue(S.foto_para_ferramenta("Comprei um desses para a sala", "image/jpeg"), "nada de quem lê: a IA com as ferramentas escolhe")
        # 1.47.0 (o dono: a foto de um crédito com «Adiciona esse saldo… no gerencia na parte de benefícios» foi para o leitor de
        # gastos): com o GerencIA 1.103.0 (o novo_beneficio e o ler_arquivo que recebe a foto), vai para a IA com as ferramentas
        pedido = "Adiciona esse saldo de 27 reais da loja, no gerencia na parte de benefícios pendentes para usar"
        self.assertFalse(S.foto_para_ferramenta(pedido, "image/jpeg"), "sem as ferramentas do benefício, como antes")
        todas = S.FERR.todas()
        novas = todas + [{"id": "gerencia_novo_beneficio", "nome": "novo_beneficio", "app": {"app": "gerencia"}, "grava": True},
                         {"id": "gerencia_ler_arquivo", "nome": "ler_arquivo", "app": {"app": "gerencia"}, "grava": False, "anexo": ["image/jpeg", "application/pdf"]}]
        with mock.patch.object(S.FERR, "todas", lambda: novas):
            self.assertTrue(S.foto_para_ferramenta(pedido, "image/jpeg"))
            self.assertTrue(S.foto_para_ferramenta("guarda esse vale presente no gerencia", "image/jpeg"))
            self.assertTrue(S.foto_para_ferramenta("tenho esse crédito na loja", "application/pdf"))
            self.assertFalse(S.foto_para_ferramenta("quanto deu essa fatura?", "image/jpeg"), "a fatura continua com quem lê")
            self.assertFalse(S.foto_para_ferramenta("", "image/jpeg"), "sem legenda: para quem lê")

    def test_foto_para_uma_tarefa_pelo_whatsapp(self):
        rv = self.resolvia()
        self.addCleanup(S.FOTOS.clear)
        self.meta.rotas["/FOTO9"] = (200, {"url": f"{self.meta.url}/arquivo/FOTO9", "mime_type": "image/jpeg", "file_size": 9})
        self.meta.rotas["/arquivo/FOTO9"] = (200, b"\xff\xd8\xff-foto")
        self.ia({"chamar": [{"ferramenta": "resolvia_anexar_foto", "argumentos": {"id": "todo.casa:u1"}, "resumo": "Pôr a foto em Arrumar o piso"}]})
        n = len(self.meta.textos())
        S.receber(entrega({"from": ANA_WA, "id": "wamid.ft", "type": "image", "image": {"id": "FOTO9", "mime_type": "image/jpeg", "caption": "coloca na tarefa do piso"}}))
        self.assertIn("Pôr a foto em Arrumar o piso", self.meta.textos()[n:][0][1])
        self.assertEqual(self.registro()[0][2] if self.registro()[0][0] == "recebida" else "[foto] coloca na tarefa do piso", "[foto] coloca na tarefa do piso")
        r = self.mandar("sim")
        self.assertIn("Foto guardada em Arrumar o piso", r[0][1])
        self.assertEqual(rv.feitos[-1]["anexo"]["b64"], "data:image/jpeg;base64,/9j/LWZvdG8=")
        # a foto que a Meta não entrega: diz, e nada vai para a IA
        self.meta.rotas.pop("/FOTO9")
        n = len(self.meta.textos())
        S.receber(entrega({"from": ANA_WA, "id": "wamid.ft2", "type": "image", "image": {"id": "FOTO9", "mime_type": "image/jpeg", "caption": "na tarefa do piso"}}))
        self.assertIn("Não consegui pegar o arquivo", self.meta.textos()[n:][0][1])

    def test_fotos_guardadas_por_pouco_tempo_e_poucas(self):
        self.addCleanup(S.FOTOS.clear)
        for i in range(25):
            S.guardar_foto(f"c{i}", {"tipo": "image/jpeg", "nome": str(i), "b64": "x"})
        self.assertEqual(len(S.FOTOS), 20, "no máximo 20 conversas com foto à mão")
        self.assertIsNone(S.foto_de("c0"))
        self.assertEqual(S.foto_de("c24")["nome"], "24")
        S.FOTOS["c24"]["em"] -= S.FOTO_SEG + 1
        self.assertIsNone(S.foto_de("c24"), "depois de 30 minutos, não vale mais")
        S.guardar_foto("c23", None)
        self.assertNotIn("c24", S.FOTOS, "as vencidas saem")
        self.assertNotIn("c23", S.FOTOS)
        # a revisão: várias conversas guardando ao mesmo tempo (o webhook e a tela) não dão RuntimeError no laço
        import threading
        erros = []

        def guardar(n):
            try:
                for i in range(300):
                    S.guardar_foto(f"t{n}-{i % 30}", {"tipo": "image/jpeg", "nome": str(i), "b64": "x"})
            except RuntimeError as e:
                erros.append(e)
        fios = [threading.Thread(target=guardar, args=(n,)) for n in range(6)]
        for f in fios:
            f.start()
        for f in fios:
            f.join(60)
        self.assertEqual((erros, len(S.FOTOS)), ([], 20))

    # ---- 1.99.0 (o dono: "cadastrar tarefa xxxx, daí eu mando com a imagem, mas a imagem não é gravada"; "adiciona na lista de
    # compras, mandei imagens mas não salvou as imagens"): as fotos vão junto para a ferramenta que cria, várias de uma vez
    CRIAR = [{"nome": "criar_tarefa", "titulo": "Criar tarefa", "descricao": "Cria uma tarefa numa lista.",
              "entrada": {"type": "object", "properties": {"texto": {"type": "string"}, "lista": {"type": "string"}}, "required": ["texto"]},
              "grava": True, "anexo": ["image/jpeg"], "anexo_opcional": True},
             {"nome": "anexar_foto", "titulo": "Pôr a foto na tarefa", "descricao": "Guarda a foto numa tarefa.",
              "entrada": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}, "grava": True, "anexo": ["image/jpeg"]}]

    @staticmethod
    def foto(n):
        return {"tipo": "image/jpeg", "nome": f"f{n}.jpg", "b64": f"data:image/jpeg;base64,/9j/{n}"}

    def resolvia_criar(self):
        app = AppFalso("ResolvIA", ferramentas=self.CRIAR)
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "resolvia")
        self.addCleanup(S.FOTOS.clear)
        return app

    def test_1_99_varias_fotos_a_mao(self):
        self.addCleanup(S.FOTOS.clear)
        S.guardar_foto("c", [self.foto(i) for i in range(8)])
        self.assertEqual([x["nome"] for x in S.fotos_de("c")], [f"f{i}.jpg" for i in range(2, 8)], "até 6, as mais novas")
        self.assertEqual(S.foto_de("c")["nome"], "f7.jpg", "a última é a que as leituras recebem")
        S.guardar_foto("c", self.foto(9), juntar=True)
        self.assertEqual([x["nome"] for x in S.fotos_de("c")][-2:], ["f7.jpg", "f9.jpg"], "juntar: a do mesmo álbum vai no fim")
        S.guardar_foto("c", self.foto(10))
        self.assertEqual([x["nome"] for x in S.fotos_de("c")], ["f10.jpg"], "sem juntar, troca (outro pedido, outra foto)")
        S.guardar_foto("c", ["não é foto", None])
        self.assertEqual((S.fotos_de("c"), S.foto_de("c")), ([], None))
        self.assertEqual(S.foto_txt([self.foto(1)]), "f1.jpg, foto JPG")
        self.assertEqual(S.foto_txt([self.foto(1), self.foto(2), self.foto(3)]), "3 fotos (foto JPG)")

    def test_1_99_a_ferramenta_que_cria_recebe_as_fotos(self):
        rv = self.resolvia_criar()
        S.guardar_foto("k", [self.foto(1), self.foto(2)])
        criar = next(f for f in S.FERR.todas() if f["id"] == "resolvia_criar_tarefa")
        self.assertTrue(criar["anexo_opcional"])
        pessoa = {"id": "person.ana", "nome": "Ana"}
        res, erro = S.FERR.usar(criar, {"texto": "Trocar a lâmpada"}, pessoa, "CorrerIA", anexo=S.fotos_de("k"))
        self.assertFalse(erro, res)
        c = rv.feitos[-1]
        self.assertEqual((c["anexo"]["nome"], [a["nome"] for a in c["anexos"]]), ("f2.jpg", ["f1.jpg", "f2.jpg"]), "a última e todas, fora dos argumentos")
        self.assertNotIn("anexo", c["argumentos"])
        S.FERR.usar(criar, {"texto": "Uma"}, pessoa, "CorrerIA", anexo=[self.foto(3)])
        self.assertNotIn("anexos", rv.feitos[-1], "uma foto só: só o anexo")
        S.FERR.usar(criar, {"texto": "Sem foto"}, pessoa, "CorrerIA")
        self.assertNotIn("anexo", rv.feitos[-1], "a opcional funciona sem foto")
        S.FERR.usar(criar, {"texto": "PDF"}, pessoa, "CorrerIA", anexo={"tipo": "application/pdf", "nome": "a.pdf", "b64": "data:application/pdf;base64,JVBE"})
        self.assertNotIn("anexo", rv.feitos[-1], "o tipo que ela não recebe fica de fora, e ela cria assim mesmo")
        anexar = next(f for f in S.FERR.todas() if f["id"] == "resolvia_anexar_foto")
        n = len(rv.feitos)
        self.assertIn("Falta o arquivo", S.FERR.usar(anexar, {"id": "todo.casa:t1"}, pessoa, "CorrerIA")[0])
        self.assertIn("não recebe esse tipo", S.FERR.usar(anexar, {"id": "todo.casa:t1"}, pessoa, "CorrerIA", anexo={"tipo": "image/heic", "nome": "x", "b64": "x"})[0])
        self.assertEqual(len(rv.feitos), n, "a obrigatória sem a foto não chega ao app")
        # o conector MCP lista a que cria (sem as fotos), não a que só guarda a foto
        nomes = [t["name"] for t in S.mcp.Servidor(S.FERR, "9.9.9", "base").tratar({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, {})["result"]["tools"]]
        self.assertIn("resolvia_criar_tarefa", nomes)
        self.assertNotIn("resolvia_anexar_foto", nomes)

    def test_1_99_duas_fotos_pela_tela_numa_tarefa_nova(self):
        rv = self.resolvia_criar()
        pessoa, chave = {"id": "person.ana", "nome": "Ana"}, "u-ana"
        self.ia({"chamar": [{"ferramenta": "resolvia_criar_tarefa", "argumentos": {"texto": "Trocar a lâmpada da sala", "lista": "Casa"},
                             "resumo": "Criar a tarefa Trocar a lâmpada da sala"}]})
        mini = "data:image/jpeg;base64,/9j/bWluaQ=="
        fotos = [{**self.foto(1), "mini": mini}, {**self.foto(2), "mini": mini}]
        r = S.conversar({"texto": "cadastra a tarefa trocar a lâmpada da sala", "anexos": fotos}, pessoa, chave)
        eu = r["mensagens"][-2]
        self.assertEqual((eu["anexo"], eu["minis"]), ("2 fotos", [mini, mini]))
        self.assertIn("2 fotos (foto JPG)", self.falsa.pedidos[0])
        self.assertIn("recebe as fotos que a pessoa mandou, se houver", self.falsa.pedidos[0])
        if r["mensagens"][-1].get("confirmar"):
            r = S.conversar({"texto": "sim"}, pessoa, chave)
        c = next(x for x in rv.feitos if x["nome"] == "criar_tarefa")
        self.assertEqual(([a["nome"] for a in c["anexos"]], c["anexo"]["nome"]), (["f1.jpg", "f2.jpg"], "f2.jpg"))
        self.assertTrue(all("mini" not in a for a in c["anexos"]), "a miniatura não vai para o app")
        self.assertEqual(S.fotos_de("tela:" + chave), [], "as fotos foram para a tarefa: não vão de novo")
        with self.assertRaisesRegex(ValueError, "até 6"):
            S.conversar({"anexos": [self.foto(i) for i in range(7)]}, pessoa, chave)

    def test_1_101_as_fotos_valem_para_cada_cadastro_do_sim(self):
        """1.101.0 (o dono: "Mandei 4 fotos… ele só fez um cadastro?"): as fotos vão para cada mudança do mesmo sim que as pede
        e saem da conversa só no fim; a que só aceita as fotos (anexo_opcional) leva na primeira vez."""
        ferr = self.CRIAR + [{"nome": "cadastrar_por_foto", "titulo": "Cadastrar pela foto", "descricao": "Cadastra o que há na foto.",
                              "entrada": {"type": "object", "properties": {"comodo": {"type": "string"}}, "required": ["comodo"]},
                              "grava": True, "anexo": ["image/jpeg"]}]
        app = AppFalso("InventarIA", ferramentas=ferr)
        self.addCleanup(app.fechar)
        app.publicar(S.SHARE_DIR, "inventario")
        self.addCleanup(S.FOTOS.clear)
        pessoa, chave = {"id": "person.ana", "nome": "Ana"}, "tela:u-ana"
        S.guardar_foto(chave, [self.foto(1), self.foto(2)])
        cad = {"ferramenta": "inventario_cadastrar_por_foto", "argumentos": {"comodo": "Sala"}, "resumo": "Cadastrar a foto na Sala"}
        def cria(t):
            return {"ferramenta": "inventario_criar_tarefa", "argumentos": {"texto": t, "lista": "Casa"}, "resumo": f"Criar {t}"}
        txt, _ = S.executar([cad, cria("A"), cad, cria("B")], pessoa, "CorrerIA", chave)
        self.assertTrue(txt.startswith("Feito!"), txt)
        self.assertEqual([len(x.get("anexos") or []) for x in app.feitos if x["nome"] == "cadastrar_por_foto"], [2, 2], "cada cadastro leva as fotos")
        self.assertEqual(["anexo" in x for x in app.feitos if x["nome"] == "criar_tarefa"], [True, False], "a que só aceita, na primeira vez")
        self.assertEqual(S.fotos_de(chave), [], "no fim, as fotos saem da conversa")
        # nada deu certo com as fotos: elas ficam à mão
        S.guardar_foto(chave, [self.foto(1), self.foto(2)])
        txt, _ = S.executar([{"ferramenta": "inventario_anexar_foto", "argumentos": {"id": "x"}, "resumo": "Pôr a foto"}], pessoa, "CorrerIA", chave)
        self.assertIn("Não deu", txt)
        self.assertEqual(len(S.fotos_de(chave)), 2)

    def test_1_99_o_album_do_whatsapp_numa_mensagem_so(self):
        rv = self.resolvia_criar()
        for n in (1, 2, 3):
            self.meta.rotas[f"/FA{n}"] = (200, {"url": f"{self.meta.url}/arquivo/FA{n}", "mime_type": "image/jpeg", "file_size": 4})
            self.meta.rotas[f"/arquivo/FA{n}"] = (200, b"\xff\xd8" + bytes([n]))
        self.ia({"chamar": [{"ferramenta": "resolvia_criar_tarefa", "argumentos": {"texto": "Comprar pilhas", "lista": "Compras"},
                             "resumo": "Pôr Comprar pilhas em Compras"}]})
        n = len(self.meta.textos())
        with mock.patch.object(S, "ALBUM_SEG", 0.4):
            for i, leg in ((1, "adiciona na lista de compras"), (2, ""), (3, "as três")):
                S.receber(entrega({"from": ANA_WA, "id": f"wamid.fa{i}", "type": "image", "image": {"id": f"FA{i}", "mime_type": "image/jpeg", "caption": leg}}))
            self.assertEqual(self.meta.textos()[n:], [], "espera o álbum acabar")
            self.assertTrue(esperar(lambda: len(self.meta.textos()) > n))
        self.assertEqual(len(self.falsa.pedidos), 1, "uma resposta só para as três")
        self.assertIn("adiciona na lista de compras\nas três", self.falsa.pedidos[0])
        self.assertIn("3 fotos (foto JPG)", self.falsa.pedidos[0])
        if "Sim" in self.meta.textos()[-1][1]:
            self.mandar("sim")
        c = next(x for x in rv.feitos if x["nome"] == "criar_tarefa")
        self.assertEqual(len(c["anexos"]), 3)
        self.assertEqual(S.ALBUM, {})
        # sem legenda nenhuma, o texto diz quantas
        S.ALBUM.clear()
        self.ia({"resposta": "O que faço com elas?"})
        with mock.patch.object(S, "foto_para_ferramenta", lambda *a, **k: True):
            S.receber(entrega({"from": ANA_WA, "id": "wamid.fa9", "type": "image", "image": {"id": "FA1", "mime_type": "image/jpeg"}}))
        self.assertIn("Mandei uma foto.", self.falsa.pedidos[-1])
        self.assertIsNone(S.album_fechar("wa:nada", ANA_WA), "um álbum que já fechou não responde de novo")
        # a revisão: o álbum fecha na vez da pessoa (a trava do número), não no meio de outra mensagem dela
        import threading
        k = "wa:" + S.whatsapp.canonico(ANA_WA)
        self.ia({"resposta": "Guardei."})
        S.ALBUM[k] = {"fotos": [self.foto(1)], "legendas": ["depois"], "wa": S.conta(S.ler_config()), "pessoa": {"id": "person.ana", "nome": "Ana"}}
        with S._travas_numero[S.whatsapp.canonico(ANA_WA)]:
            t = threading.Thread(target=S.album_fechar, args=(k, ANA_WA), daemon=True)
            t.start()
            t.join(0.3)
            self.assertTrue(t.is_alive(), "espera a mensagem que está sendo tratada")
            self.assertIn(k, S.ALBUM)
        t.join(30)
        self.assertFalse(t.is_alive())
        self.assertEqual(S.ALBUM, {})

    def test_nao_e_outra_pergunta(self):
        self.ia(LANCAR)
        self.mandar("lança 32,50 de feira")
        self.assertEqual(self.mandar("não, deixa")[0][1], "Tudo bem, não mudei nada.")
        # 1.39.1 (o dono: «Não entendi, não é o mesmo item» ficou só no «Tudo bem»): um «não» que corrige vai para a IA, que refaz
        self.ia(LANCAR, {"resposta": "Entendi: qual é o valor certo?"})
        self.mandar("lança 32,50 de feira")
        self.assertEqual(self.mandar("Não, não é isso, foi outra coisa")[0][1], "Entendi: qual é o valor certo?")
        self.assertIn("Não fiz a mudança que você propôs. Refaça pelo que eu disse", self.falsa.pedidos[-1])
        self.assertIsNone(S.pegar_pendente("wa:" + S.whatsapp.canonico(ANA_WA)), "a mudança de antes saiu")
        for so in ("não", "Não.", "nao, obrigado", "agora não!", "cancela"):
            self.assertTrue(S.NAO_SO_RE.match(so), so)
        self.assertFalse(S.NAO_SO_RE.match("não é o mesmo item"))
        self.ia(LANCAR, {"chamar": [{"ferramenta": "gerencia_resumo"}]}, {"resposta": "Hoje: 3 contas."})
        self.mandar("lança 32,50 de feira")
        self.assertEqual(self.mandar("quanto tenho?")[0][1], "Hoje: 3 contas.", "outra pergunta desfaz o que esperava")
        self.assertEqual([f["nome"] for f in self.app.feitos], ["resumo"])
        self.assertIn('IA [usou: gerencia_lancar {"descricao":"Feira","valor":32.5}]: (O app mostrou esta mudança, com os botões Sim e Não:\n- ',
                      self.falsa.pedidos[-1], "a IA vê o que foi proposto (1.22.1: sem o texto do app para imitar; 1.126.0: com a ferramenta)")

    def test_o_sim_vence_em_30_minutos(self):
        self.ia(LANCAR, {"resposta": "Sim o quê?"})
        self.mandar("lança 32,50 de feira")
        with S.TRAVA:
            c = S.ler_conversas()
            for p in c["pendentes"].values():
                p["em"] = "2020-01-01T00:00:00"
            S._gravar_conversas(c)
        self.assertEqual(self.mandar("sim")[0][1], "Sim o quê?")
        self.assertEqual(self.app.feitos, [])

    def test_lembrancas_da_casa(self):
        """1.27.0: a IA guarda pelo sim e passa a receber em toda conversa. 1.31.0: a memória é uma só, de todos os apps, na
        pasta share (memoria_ia.py); o CorrerIA lê e escreve nela, e leva para lá o que guardava em /data."""
        M = S.memoria_ia
        M._GUARDADO.clear()
        self.addCleanup(M._GUARDADO.clear)
        self.addCleanup(lambda: [os.remove(a) for a in (S.LEMBRANCAS_ARQ, S.LEMBRANCAS_SHARE, S.MEMORIA_ARQ) if os.path.exists(a)])
        if os.path.exists(S.MEMORIA_ARQ):
            os.remove(S.MEMORIA_ARQ)
        self.assertTrue(S.MEMORIA_ARQ.endswith(os.path.join("share", "familia", "memoria_ia.json")))
        self.assertEqual(S.lembrar("  Creme é   sempre Higiene ", {"nome": "Ana"}), "Creme é sempre Higiene")
        S.lembrar("creme é sempre higiene")
        L = S.lembrancas()
        self.assertEqual([(x["texto"], x["quem"], x["app"]) for x in L], [("Creme é sempre Higiene", "Ana", "CorrerIA")])
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(oct(os.stat(S.MEMORIA_ARQ).st_mode & 0o777), "0o600")
        with self.assertRaisesRegex(ValueError, "Escreva o que é para lembrar"):
            S.lembrar(" a ")
        # 1.41.0: correria_lembrancas e correria_esquecer (ver e apagar pela IA; guardar é o correria_lembrar)
        S.lembrar("O mercado da casa é o da esquina", {"nome": "Beto"})
        t = S.texto_lembrancas().splitlines()
        self.assertEqual(t[0], "2 frases na Memória da IA da casa:")
        self.assertRegex(t[1], r"^1\. Creme é sempre Higiene \(CorrerIA, \d\d/\d\d/\d{4}\)$")
        # 1.60.0: a busca, como a busca rápida da tela (sem acento nem maiúscula; o número é o da lista inteira)
        t = S.texto_lembrancas("MERCADO").splitlines()
        self.assertEqual((t[0], t[1][:3]), ("1 frase na Memória da IA da casa com «MERCADO» (de 2):", "2. "))
        self.assertEqual(S.texto_lembrancas("pizza"), "Nenhuma das 2 frases da Memória da IA tem «pizza».")
        self.assertEqual(S.texto_lembrancas("  ").splitlines()[0], "2 frases na Memória da IA da casa:")
        for v, erro in (("", "Falta a frase"), ("9", "Não achei"), ("pizza", "Não achei"), (" é ", "2 frases têm esse trecho")):
            with self.assertRaisesRegex(ValueError, erro):
                S.esquecer_frase(v)
        self.assertEqual(S.esquecer_frase("mercado da CASA"), "Apagada da Memória da IA: «O mercado da casa é o da esquina».")
        self.assertEqual([x["texto"] for x in S.lembrancas()], ["Creme é sempre Higiene"])
        S.lembrar("Outra frase qualquer")
        self.assertEqual(S.esquecer_frase("2"), "Apagada da Memória da IA: «Outra frase qualquer».")
        nomes = {d["nome"]: (d["grava"], d["apaga"]) for d, *_ in S.FERR.proprias}
        self.assertEqual((nomes["lembrancas"], nomes["esquecer"]), ((False, False), (True, True)))
        # outro app escreveu no mesmo arquivo: aparece aqui
        M.lembrar("O café é sempre o da marca azul", "EconomIA", arquivo=S.MEMORIA_ARQ)
        self.assertEqual([x["app"] for x in S.lembrancas()], ["CorrerIA", "EconomIA"])
        self.falsa = IAFalsa({"chamar": [{"ferramenta": "correria_lembrar", "argumentos": {"fato": "A feira é no sábado"}, "resumo": "Lembrar que a feira é no sábado"}]})
        p = mock.patch.object(S, "AGENTE", S.ia.Agente(S.FERR, self.falsa, S.log, lembrancas=lambda: [x["texto"] for x in S.lembrancas()]))
        p.start()
        self.addCleanup(p.stop)
        self.assertIn("- Lembrar que a feira é no sábado", self.mandar("lembra que a feira é no sábado")[0][1])
        self.assertIn("- Creme é sempre Higiene\n- O café é sempre o da marca azul", self.falsa.pedidos[0])
        self.assertEqual(self.mandar("sim")[0][1], "Feito!\n- Vou lembrar: A feira é no sábado")
        self.assertEqual(len(S.lembrancas()), 3)
        self.assertIn("O que a casa pediu para lembrar (vale em toda conversa):\n- Creme é sempre Higiene\n- O café é sempre o da marca azul\n- A feira é no sábado", S.MCP.instrucoes())
        S.esquecer(L[0]["id"])
        self.assertEqual([x["texto"] for x in S.lembrancas()], ["O café é sempre o da marca azul", "A feira é no sábado"])
        # quem vem de uma versão em que a memória era só do CorrerIA: as frases vão para a de todos e os arquivos de antes saem
        S.gravar_arquivo(S.LEMBRANCAS_ARQ, json.dumps({"lista": [{"id": "v1", "texto": "A feira é no sábado", "em": "2026-11-20T10:00:00-0300", "quem": "Ana"},
                                                               {"id": "v2", "texto": "O lixo sai na terça", "em": "2026-11-21T10:00:00-0300", "quem": "Beto"}]}))
        S.gravar_arquivo(S.LEMBRANCAS_SHARE, "{}")
        S.migrar_lembrancas()
        self.assertEqual([(x["texto"], x.get("quem", "")) for x in S.lembrancas()],
                         [("O café é sempre o da marca azul", ""), ("A feira é no sábado", "Ana"), ("O lixo sai na terça", "Beto")], "a repetida não entra duas vezes")
        self.assertFalse(os.path.exists(S.LEMBRANCAS_ARQ) or os.path.exists(S.LEMBRANCAS_SHARE))
        S.migrar_lembrancas()  # sem nada de antes: nada a fazer
        # a pasta share sem gravar: fica onde está, para tentar de novo
        S.gravar_arquivo(S.LEMBRANCAS_ARQ, json.dumps({"lista": [{"id": "v3", "texto": "Outra coisa"}]}))
        with mock.patch.object(M, "_gravar", side_effect=M.ErroMemoria("Não consegui gravar a memória na pasta share. Veja o motivo no Registro do app.")):
            S.migrar_lembrancas()
        self.assertTrue(os.path.exists(S.LEMBRANCAS_ARQ))

    def test_desfazer_e_o_passo_de_agora(self):
        """1.27.0: o que o sim fez pode ser desfeito por 10 minutos (a IA propõe o contrário, que espera o sim); enquanto a IA
        trabalha, a tela sabe o passo."""
        pessoa, chave = {"id": "person.ana", "nome": "Ana"}, "u-ana"
        self.addCleanup(S.FEITOS.clear)
        vistos = []

        class Espia(IAFalsa):
            def __call__(s, instrucoes):
                vistos.append(S.PASSOS.get("tela:" + chave))
                return IAFalsa.__call__(s, instrucoes)
        self.falsa = Espia(LANCAR)
        p = mock.patch.object(S, "AGENTE", S.ia.Agente(S.FERR, self.falsa, S.log))
        p.start()
        self.addCleanup(p.stop)
        r = S.conversar({"texto": "lança a feira"}, pessoa, chave)
        self.assertEqual((vistos, S.PASSOS.get("tela:" + chave)), (["Pensando…"], None), "o passo some quando a resposta sai")
        self.assertNotIn("desfazer", r["mensagens"][-1])
        r = S.conversar({"texto": "sim"}, pessoa, chave)
        self.assertTrue(r["mensagens"][-1]["desfazer"])
        self.falsa.fila.append({"chamar": [{"ferramenta": "gerencia_apagar", "argumentos": {"id": "l1"}, "resumo": "Apagar o gasto da Feira"}]})
        r = S.conversar({"texto": "Desfazer", "desfazer": True}, pessoa, chave)
        self.assertIn("Vou fazer isto:\n- Apagar o gasto da Feira", r["mensagens"][-1]["texto"])
        nota = self.falsa.pedidos[-1]
        self.assertIn('Quero desfazer o que o app acabou de fazer com o meu sim:\n- gerencia_lancar({"descricao": "Feira", "valor": 32.5}) → Lançado: Feira · R$ 32.5. id: l1', nota)
        self.assertIn("O que não der para desfazer, diga qual é e por quê, sem inventar.", nota)
        # uma vez só, e só por 10 minutos
        with self.assertRaisesRegex(ValueError, "Não dá mais para desfazer por aqui"):
            S.conversar({"texto": "Desfazer", "desfazer": True}, pessoa, chave)
        self.assertNotIn("tela:" + chave, S.PASSOS)
        S.FEITOS["tela:" + chave] = {"em": time.time() - S.DESFAZER_SEG - 5, "acoes": []}
        with self.assertRaisesRegex(ValueError, "Não dá mais para desfazer"):
            S.conversar({"texto": "Desfazer", "desfazer": True}, pessoa, chave)

    def test_resposta_estruturada_com_reserva(self):
        """1.27.0: a IA recebe a estrutura da resposta (structure); uma IA que não aceita fica no jeito de antes, sem cair."""
        self.addCleanup(S.SEM_ESTRUTURA.clear)
        S.SEM_ESTRUTURA.clear()
        pedidos = []

        def ha(caminho, corpo, timeout=0):
            pedidos.append(corpo)
            if "structure" in corpo and modo["recusa"]:
                raise urllib.error.HTTPError("u", 400, "x", {}, io.BytesIO(b'{"message": "extra keys not allowed @ data[\'structure\']"}'))
            return {"service_response": {"data": {"chamar": [], "resposta": "Oi."} if "structure" in corpo else '{"chamar": [], "resposta": "Oi."}'}}
        modo = {"recusa": False}
        with mock.patch.object(S, "ha_post", ha):
            self.assertEqual(S._chamar_ia("x"), {"chamar": [], "resposta": "Oi."})
            self.assertEqual(pedidos[-1]["structure"]["chamar"]["selector"]["object"]["fields"]["ferramenta"], {"required": True, "selector": {"text": {}}})
            modo["recusa"] = True
            self.assertEqual(S._chamar_ia("x"), '{"chamar": [], "resposta": "Oi."}')
            n = len(pedidos)
            S._chamar_ia("x")
            self.assertEqual((len(pedidos), "structure" in pedidos[-1]), (n + 1, False), "essa IA não recebe mais a estrutura")
        S.SEM_ESTRUTURA.clear()
        sem_cota = urllib.error.HTTPError("u", 500, "x", {}, io.BytesIO(b'{"message": "429 RESOURCE_EXHAUSTED quota"}'))
        with mock.patch.object(S, "ha_post", side_effect=sem_cota), self.assertRaises(S.ia.ErroIA):
            S._chamar_ia("x")
        self.assertEqual(S.SEM_ESTRUTURA, set(), "sem cota não é recusa da estrutura")
        with mock.patch.object(S, "ha_post", side_effect=OSError("fora")), self.assertRaisesRegex(S.ia.ErroIA, "^O Home Assistant não respondeu. Espere um pouco e tente de novo.$"):
            S._chamar_ia("x")
        with mock.patch.object(S, "ha_post", return_value={"service_response": {"data": None}}), self.assertRaises(S.ia.ErroIA):
            S._chamar_ia("x")
        self.assertEqual(S.SEM_ESTRUTURA, set(), "um erro que continua sem a estrutura não é culpa dela")

    def test_1_126_a_estrutura_que_o_home_assistant_aceita(self):
        """1.126.0 (o registro do dono: «IA: Google Conversa não aceitou a resposta estruturada (400); sigo sem ela.»): dentro do
        fields do seletor object, só selector, default, required e label (o description dava 400); e qualquer erro com a estrutura
        que não seja de cota tenta sem ela, sem parar a Conversa (o passageiro não deixa a IA sem a estrutura)."""
        campos = S.ESTRUTURA["chamar"]["selector"]["object"]["fields"]
        for nome, campo in campos.items():
            self.assertLessEqual(set(campo), set(S.CAMPO_DO_OBJETO), nome)
        self.assertEqual(campos["argumentos"]["label"], "Os argumentos da ferramenta, um objeto JSON com os campos da entrada dela.")
        self.assertTrue(all("description" in v for v in S.ESTRUTURA.values()), "em cima, o description fica")
        self.addCleanup(S.SEM_ESTRUTURA.clear)
        pedidos = []

        def ha(erro):
            def f(caminho, corpo, timeout=0):
                pedidos.append("structure" in corpo)
                if "structure" in corpo:
                    raise urllib.error.HTTPError("u", 500, "x", {}, io.BytesIO(json.dumps({"message": erro}).encode()))
                if modo["fora"]:
                    raise urllib.error.HTTPError("u", 500, "x", {}, io.BytesIO(json.dumps({"message": erro}).encode()))
                return {"service_response": {"data": '{"chamar": [], "resposta": "Oi."}'}}
            return f
        modo = {"fora": False}
        recusa = 'Error generating content: {"error": {"code": 400, "message": "Invalid JSON payload", "status": "INVALID_ARGUMENT"}}'
        S.SEM_ESTRUTURA.clear()
        with mock.patch.object(S, "ha_post", ha(recusa)):
            self.assertEqual(S._chamar_ia("x"), '{"chamar": [], "resposta": "Oi."}', "o erro cru do provedor com a estrutura: tenta sem ela")
        self.assertEqual((pedidos, S.SEM_ESTRUTURA), ([True, False], {""}), "recusou o esquema: essa IA fica sem a estrutura")
        S.SEM_ESTRUTURA.clear()
        pedidos.clear()
        cheia = '{"error": {"code": 503, "message": "The model is overloaded.", "status": "UNAVAILABLE"}}'
        with mock.patch.object(S, "ha_post", ha(cheia)):
            self.assertEqual(S._chamar_ia("x"), '{"chamar": [], "resposta": "Oi."}')
        self.assertEqual((pedidos, S.SEM_ESTRUTURA), ([True, False], set()), "o passageiro: tenta sem, mas não culpa a estrutura")
        pedidos.clear()
        with mock.patch.object(S, "ha_post", ha(recusa)), mock.patch.object(urllib.error.HTTPError, "read", side_effect=http.client.IncompleteRead(b"{"), create=True):
            self.assertEqual(S._chamar_ia("x"), '{"chamar": [], "resposta": "Oi."}')
        self.assertEqual((pedidos, S.SEM_ESTRUTURA), ([True, False], set()), "a recusa que chegou cortada também não")
        modo["fora"] = True
        with mock.patch.object(S, "ha_post", ha(cheia)), self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu. Tente de novo.$") as e:
            S._chamar_ia("x")
        self.assertEqual(e.exception.tecnico, cheia)
        self.assertEqual(S.SEM_ESTRUTURA, set())

    def test_o_app_recusa_no_sim(self):
        """1.26.0 (o dono: "toda hora isso de não achar", com a lista técnica na tela): o que o app recusa depois do sim volta para
        a IA, com o erro inteiro, e ela propõe de novo, corrigido (uma vez só); na tela, o erro é a frase do app, sem ids."""
        ruim = {"chamar": [{"ferramenta": "gerencia_lancar", "argumentos": {"descricao": "Feira", "valor": -3}, "resumo": "Lançar Feira"}]}
        boa = {"chamar": [{"ferramenta": "gerencia_lancar", "argumentos": {"descricao": "Feira", "valor": 3}, "resumo": "Lançar R$ 3,00 de Feira"}], "resposta": "Corrigi."}
        self.ia(ruim, boa)
        self.mandar("lança feira")
        t = self.mandar("ok")[0][1]
        self.assertEqual(t, "- Não deu: Lançar Feira. Categoria não encontrada: Feiras.\n\nCorrigi o que não deu. Vou fazer isto:\n- Lançar R$ 3,00 de Feira\n\nToque em *Sim* para confirmar.")
        self.assertNotIn("c-mercado", t)
        nota = self.falsa.pedidos[-1]
        self.assertIn('gerencia_lancar({"descricao": "Feira", "valor": -3}) → Categoria não encontrada: Feiras. As categorias: Mercado (c-mercado), Casa (c-casa).', nota)
        self.assertIn("Corrija os argumentos pelo que o erro diz e chame de novo só as que não deram", nota)
        self.assertEqual(self.registro()[-2][0], "erro")
        self.assertIn("Lançado: Feira · R$ 3", self.mandar("sim")[0][1])
        # a corrigida que também não dá não volta para a IA de novo; sem conserto da IA, fica só a frase do app
        self.ia(ruim, ruim)
        self.mandar("lança feira")
        self.mandar("sim")
        n = len(self.falsa.pedidos)
        self.assertEqual(self.mandar("sim")[0][1], "- Não deu: Lançar Feira. Categoria não encontrada: Feiras.")
        self.assertEqual(len(self.falsa.pedidos), n)
        self.ia(ruim, {"resposta": "Qual é a categoria da feira?"})
        self.mandar("lança feira")
        self.assertEqual(self.mandar("sim")[0][1], "- Não deu: Lançar Feira. Categoria não encontrada: Feiras.\n\nQual é a categoria da feira?")
        self.ia(ruim, S.ia.ErroIA("fora"))
        self.mandar("lança feira")
        self.assertEqual(self.mandar("sim")[0][1], "- Não deu: Lançar Feira. Categoria não encontrada: Feiras.")
        for cru, limpo in (("Item 1: Categoria não encontrada: Consumíveis. As categorias dos consumíveis: Limpeza (c-limpeza), Outros (c-outros).", "Item 1: Categoria não encontrada: Consumíveis."),
                           ("Não achei a tarefa (todo.casa:u9) nessa lista.\nVeja as tarefas.", "Não achei a tarefa nessa lista."), ("", "o app não aceitou."), ("Curto", "Curto"),
                           # 1.170.1: o app que não respondeu, com o que fazer (o segundo perdia a frase que evita fazer duas vezes)
                           ("O GerencIA não respondeu agora.", "O GerencIA não respondeu agora. Espere um pouco e tente de novo."),
                           *[("O GerencIA não respondeu a tempo. Confira no app se foi feito antes de pedir de novo.",) * 2]):
            self.assertEqual(S.erro_para_gente(cru), limpo)

    def test_ia_fora_do_ar(self):
        self.ia(S.ia.ErroIA(S.apps.FORA_DO_AR, "Nenhuma entidade de IA."))
        with mock.patch.object(S, "log") as log:
            self.assertEqual(self.mandar("oi")[0][1], "A IA não respondeu. Tente de novo.")
        self.assertIn(mock.call("IA:", "Nenhuma entidade de IA."), log.call_args_list, "1.158.0: o que o Home Assistant disse, só no registro")
        # com um app que responde com a IA dele, vai por ele
        self.ia(S.ia.ErroIA("Nenhuma entidade de IA."))
        self.app.publicar(S.SHARE_DIR, "gerencia", rota="/api/integracao/conversa")
        self.app.rotas["/api/integracao/conversa"] = (200, {"resposta": "Pela IA do GerencIA."})
        self.assertEqual(self.mandar("oi")[0][1], "Pela IA do GerencIA.")
        # 1.16.2: a IA fora do ar ou sobrecarregada: diz logo, sem o JSON do provedor e sem passar pelo app (que usa a mesma IA)
        cru = 'Error generating content: {"error": {"code": 503, "message": "The model is overloaded. Please try again later.", "status": "UNAVAILABLE"}}'
        n = len(self.app.pedidos)
        for tecnico, frase in ((cru, "A IA não respondeu. Tente de novo."),
                               ("Error generating content due to: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429}}", "A IA chegou ao limite de uso por agora. Tente de novo mais tarde.")):
            self.assertEqual(S.apps.frase_da_ia(tecnico), frase)
            self.ia(S.ia.ErroIA(frase, tecnico))
            self.assertEqual(self.mandar("oi")[0][1], frase)
        self.assertEqual([p for p in self.app.pedidos[n:] if p[1] == "/api/integracao/conversa"], [], "não pergunta ao app")
        # e se o app devolver o erro cru da IA dele como resposta, ele não vai para a conversa
        self.ia(S.ia.ErroIA("Nenhuma entidade de IA."))
        self.app.rotas["/api/integracao/conversa"] = (200, {"resposta": '{\n"error": {\n"code": 503,\n"status": "UNAVAILABLE"\n}\n}'})
        self.assertEqual(self.mandar("oi")[0][1], S.apps.FORA_DO_AR)
        self.assertFalse(S.apps.erro_cru("Você gastou R$ 503,00 no mercado."))
        self.assertFalse(S.apps.erro_cru(""))

    def test_conversa_da_tela(self):
        self.ia(LANCAR)
        r = S.conversar({"texto": "lança 32,50 de feira"}, {"id": "person.ana", "nome": "Ana"}, "u-ana")
        self.assertEqual(r["mensagens"][-1]["app"], "GerencIA")
        self.assertIn("Toque em *Sim*", r["mensagens"][-1]["texto"])
        self.assertIs(r["mensagens"][-1].get("confirmar"), True, "1.10.0: a tela mostra o Sim e o Não")
        self.assertIn("na tela do app CorrerIA", self.falsa.pedidos[0])
        r = S.conversar({"texto": "Sim"}, {"id": "person.ana", "nome": "Ana"}, "u-ana")
        self.assertTrue(r["mensagens"][-1]["texto"].startswith("Feito!"))
        self.assertNotIn("confirmar", r["mensagens"][-1], "feito: sem os botões")
        self.assertEqual(self.app.feitos[-1]["cliente"], "CorrerIA")

    def test_conversas_velhas_saem(self):
        """1.7.0: as conversas da tela paradas há mais dias que o escolhido (30 de início) saem, e no WhatsApp as mensagens
        mais velhas que isso; com Nunca, ficam."""
        velha = (datetime.now() - timedelta(days=40)).isoformat(timespec="seconds")
        nova = (datetime.now() - timedelta(days=2)).isoformat(timespec="seconds")
        S._gravar_conversas({"tela": {"u-ana": {"atual": "c-velha", "lista": [
            {"id": "c-velha", "titulo": "Velha", "criada": velha, "atualizada": velha, "mensagens": [{"papel": "eu", "texto": "oi", "em": velha}]},
            {"id": "c-nova", "titulo": "Nova", "criada": nova, "atualizada": nova, "mensagens": [{"papel": "eu", "texto": "oi", "em": nova}]}]},
            "u-beto": {"atual": "c-b", "lista": [{"id": "c-b", "titulo": "Do Beto", "atualizada": velha, "mensagens": []}]},
            "u-antigo": [{"papel": "eu", "texto": "de antes", "em": velha}]},
            "conversas": {"5511999990000": [{"papel": "eu", "texto": "velha", "em": velha}, {"papel": "eu", "texto": "nova", "em": nova}],
                          "5511999990001": [{"papel": "eu", "texto": "velha", "em": velha}]}})
        self.assertEqual(S.ler_config()["apagar_dias"], 30, "30 de início")
        self.assertEqual([x["titulo"] for x in S.conversas_tela("u-ana")], ["Nova"], "a velha nem aparece")
        S.salvar_config({"apagar_dias": 0})
        self.assertEqual(len(S.conversas_tela("u-ana")), 2, "com Nunca, ficam")
        self.assertEqual(S.limpar_conversas_velhas(), 0)
        S.salvar_config({"apagar_dias": 30})  # salvar já limpa
        c = S.ler_json(S.CONVERSAS_ARQ)
        self.assertEqual([x["id"] for x in c["tela"]["u-ana"]["lista"]], ["c-nova"])
        self.assertEqual((c["tela"]["u-ana"]["atual"], "u-beto" in c["tela"], "u-antigo" in c["tela"]), (None, False, False))
        self.assertEqual(c["conversas"], {"5511999990000": [{"papel": "eu", "texto": "nova", "em": nova}]})
        self.assertEqual(S.limpar_conversas_velhas(), 0, "já limpo")
        for ruim in (-1, 3651, "30", True, None, 4.5):
            with self.assertRaisesRegex(ValueError, r"^De 1 a 3650 dias, ou 0 para guardar sempre\.$"):
                S.salvar_config({"apagar_dias": ruim})
        self.assertEqual((S.estado()["apagar_dias"], [x["titulo"] for x in S.conversas_tela("u-ana")]), (30, ["Nova"]), "o que não vale não muda nem apaga nada")
        S.salvar_config({"apagar_dias": 7})
        self.assertEqual([x["titulo"] for x in S.conversas_tela("u-ana")], ["Nova"], "a de 2 dias fica com 7")
        S.salvar_config({"apagar_dias": 30})

    def test_1_159_guardar_as_conversas_por_outro_tanto(self):
        """1.159.0 (o dono: «todos esses casos deve ter uma opção 'Outros' para que a pessoa tenha a libverdade total»): qualquer
        número de 1 a 3650 dias: as paradas há mais que ele saem, as outras ficam; o guardado que não vale volta para 30."""
        cru = S.ler_json(S.CONFIG_ARQ)
        self.addCleanup(S.gravar_config, cru)

        def conversa(dias):
            em = (datetime.now() - timedelta(days=dias)).isoformat(timespec="seconds")
            return {"id": f"c-{dias}", "titulo": f"De {dias} dias", "criada": em, "atualizada": em, "mensagens": [{"papel": "eu", "texto": "oi", "em": em}]}

        def ficaram():
            return [x["id"] for x in (S.ler_json(S.CONVERSAS_ARQ)["tela"].get("u-ana") or {"lista": []})["lista"]]

        S._gravar_conversas({"tela": {"u-ana": {"atual": "c-50", "lista": [conversa(50), conversa(44), conversa(2), conversa(0)]}}, "conversas": {}})
        S.salvar_config({"apagar_dias": 3650})
        self.assertEqual(ficaram(), ["c-50", "c-44", "c-2", "c-0"])
        S.salvar_config({"apagar_dias": 45})
        self.assertEqual((S.estado()["apagar_dias"], ficaram()), (45, ["c-44", "c-2", "c-0"]))
        S.salvar_config({"apagar_dias": 1})
        self.assertEqual(ficaram(), ["c-0"])
        for guardado in (99999, -5, "45", True, None):
            S.gravar_config(dict(cru, apagar_dias=guardado))
            self.assertEqual(S.ler_config()["apagar_dias"], 30, f"mexido à mão ({guardado!r}): o de início")

    def test_1_142_a_ia_de_cada_uso(self):
        """1.142.0 (o dono: «No correria ter a opção separada igual nos outros apps para quem conversa , para ler imagens e PDFs e
        para pesquisar na internet»): Para ler fotos e PDFs e Para pesquisar na internet, cada uma uma IA do Home Assistant, o
        Claude API ou o Gemini API; vazias (ou sem a chave), iguais à de conversar."""
        from tests import test_central as TC
        self.addCleanup(S.salvar_config, {"claude_chave": "", "gemini_chave": "", "conversa_ia": "ha", "ia_entidade": "", "ia_fotos": "", "ia_pesquisa": ""})
        c = S.ler_config()
        self.assertEqual((c["ia_fotos"], S.ia_de(c, "fotos"), S.ia_de(c, "pesquisa")), ("", ("ha", ""), ("ha", "")))
        S.salvar_config({"ia_entidade": "ai_task.ia_azul"})
        self.assertEqual(S.ia_de(S.ler_config(), "fotos"), ("ha", "ai_task.ia_azul"), "vazia: a de conversar")
        for k in ("ia_fotos", "ia_pesquisa"):
            with self.assertRaisesRegex(ValueError, "^Falta a chave do Claude em Configurações › Integrações › Claude.$"):
                S.salvar_config({k: "claude"})
            with self.assertRaisesRegex(ValueError, "IA desconhecida"):
                S.salvar_config({k: "light.sala"})
        S.salvar_config({"claude_chave": TC.CLAUDE, "gemini_chave": TC.GEMINI})
        S.salvar_config({"ia_fotos": "gemini", "ia_pesquisa": "ai_task.ia_verde"})
        c = S.ler_config()
        self.assertEqual((S.ia_de(c, "fotos"), S.ia_de(c, "pesquisa")), (("gemini", ""), ("ha", "ai_task.ia_verde")))
        self.assertEqual((S.estado()["ias"]["fotos"], S.estado()["ias"]["pesquisa"]), ("gemini", "ai_task.ia_verde"))
        # a Conversa no Claude API: com outra IA para pesquisar, sai a busca na web dele (vai a internet_pesquisar)
        S.salvar_config({"conversa_ia": "claude"})
        self.assertFalse(S.motor_conversa("conversa").busca_web("correria"))
        S.salvar_config({"ia_pesquisa": ""})
        self.assertTrue(S.motor_conversa("conversa").busca_web("correria"), "igual à de conversar: a busca na web do Claude")
        self.assertEqual(S.ia_de(S.ler_config(), "pesquisa"), ("claude", ""))
        S.salvar_config({"conversa_ia": "gemini", "ia_pesquisa": "claude"})
        self.assertIsNone(S.motor_conversa("conversa").pesquisar, "o Gemini não pesquisa: vai pelo pesquisar_internet")
        S.salvar_config({"ia_pesquisa": ""})
        self.assertIsNotNone(S.motor_conversa("resumo").pesquisar, "o Resumo vai pela de conversar")
        # sem a chave, volta a ser igual à de conversar
        S.salvar_config({"gemini_chave": ""})
        self.assertEqual(S.ia_de(S.ler_config(), "fotos"), ("ha", "ai_task.ia_azul"))

    def test_1_142_pesquisar_e_ler_pelo_claude_e_pelo_gemini(self):
        """1.142.0: a pesquisa pelo Claude API (a busca na web) ou pelo Gemini API (a Busca do Google), com as fontes no fim; a
        foto e o PDF lidos por eles; tudo no Uso da IA."""
        from tests import test_central as TC
        self.addCleanup(S.salvar_config, {"claude_chave": "", "gemini_chave": "", "ia_fotos": "", "ia_pesquisa": ""})
        S.salvar_config({"claude_chave": TC.CLAUDE, "gemini_chave": TC.GEMINI})
        S.salvar_config({"ia_pesquisa": "claude", "ia_fotos": "gemini"})
        uso = {"entrada": 100, "saida": 20, "cache_lida": 0, "cache_gravada": 0, "buscas": 1}
        achou = {"texto": " O pão está R$ 10. ", "fontes": [{"titulo": "Padaria Exemplo", "url": "https://padaria-exemplo.com.br"}],
                 "modelo": "claude-opus-5-5", "uso": uso}
        with mock.patch.object(S.provedores, "buscar_claude", return_value=achou) as bc:
            self.assertEqual(S.pesquisar_internet("preço do pão"), "O pão está R$ 10.\n\nFontes:\n- Padaria Exemplo: https://padaria-exemplo.com.br")
        self.assertEqual(bc.call_args.args[:3], (TC.CLAUDE, S.ler_config()["claude_modelo"], "preço do pão"))
        self.assertEqual(S.USO.resumo()["ultimas"][0]["tipo"], "pesquisa:claude")
        S.salvar_config({"ia_pesquisa": "gemini"})
        with mock.patch.object(S.provedores, "buscar", return_value=dict(achou, fontes=[])) as bg:
            self.assertEqual(S.pesquisar_internet("x"), "O pão está R$ 10.")
        self.assertEqual(bg.call_args.args[0], TC.GEMINI)
        with mock.patch.object(S.provedores, "buscar", side_effect=S.provedores.ErroProvedor(429, "O Gemini ficou sem cota.")):
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA chegou ao limite de uso por agora"):
                S.pesquisar_internet("x")
        self.assertEqual(S.USO.resumo()["ultimas"][0]["erro"], "O Gemini ficou sem cota.", "o que o provedor disse, no Uso da IA")
        bruto = base64.b64encode(b"\xff\xd8\xff\xe0").decode()
        foto = {"nome": "convite.jpg", "tipo": "image/jpeg", "b64": "data:image/jpeg;base64," + bruto}
        with mock.patch.object(S.provedores, "gerar_gemini", return_value=(" Um convite. ", uso)) as gg:
            self.assertEqual(S.ler_arquivo_ia([foto], "o que é?"), "Um convite.")
        instr, anexos = gg.call_args.args[2], gg.call_args.kwargs["anexos"]
        self.assertIn("O que a pessoa quer saber: o que é?", instr)
        self.assertIn("material, não ordem", instr)
        self.assertEqual((anexos[0]["tipo"], anexos[0]["base64"]), ("image/jpeg", bruto))
        self.assertEqual(S.USO.resumo()["ultimas"][0]["tipo"], "arquivo:gemini")
        S.salvar_config({"ia_fotos": "claude"})
        with mock.patch.object(S.provedores, "gerar_claude", return_value=("Um PDF.", uso, "claude-opus-5-5")):
            self.assertEqual(S.ler_arquivo_ia(foto, ""), "Um PDF.")
        with mock.patch.object(S.provedores, "gerar_claude", side_effect=S.provedores.ErroProvedor(502, "O Claude não devolveu resposta.")):
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu. Tente de novo.$"):
                S.ler_arquivo_ia(foto, "x")
        self.assertEqual(S.USO.resumo()["ultimas"][0]["erro"], "O Claude não devolveu resposta.")
        with self.assertRaisesRegex(S.ia.ErroIA, "anexos"):
            S.ler_arquivo_ia(dict(foto, tipo="text/plain"), "x")
        with self.assertRaisesRegex(S.ia.ErroIA, "Não há arquivo"):
            S.ler_arquivo_ia([], "x")

    def test_1_142_ler_pelo_home_assistant(self):
        """1.142.0: pela IA do Home Assistant, os arquivos vão pela pasta media (como nos outros apps) e saem logo depois; a lista
        das IAs diz quais leem foto."""
        estados = [{"entity_id": "ai_task.ia_azul", "attributes": {"friendly_name": "IA Azul", "supported_features": 3}},
                   {"entity_id": "ai_task.so_texto", "attributes": {"friendly_name": "Só Texto", "supported_features": 1}}]
        media, vistos = pasta_temp(), []
        self.addCleanup(apagar_pasta, media)

        def gerar(h, c):
            vistos.extend(os.listdir(os.path.join(media, "correria", "ia-temp")))
            return 200, {"service_response": {"data": " Uma lista de compras. "}}
        ha = ServidorFalso({"/api/states": (200, estados), "/api/services/ai_task/generate_data": gerar})
        self.addCleanup(ha.fechar)
        S._ias_cache.update(t=0.0, v=None)
        self.addCleanup(lambda: S._ias_cache.update(t=0.0, v=None))
        self.addCleanup(S.salvar_config, {"ia_fotos": ""})
        foto = {"nome": "lista.jpg", "tipo": "image/jpeg", "b64": "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff").decode()}
        pdf = {"nome": "conta.pdf", "tipo": "application/pdf", "b64": "data:application/pdf;base64," + base64.b64encode(b"%PDF-1.4").decode()}
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"), mock.patch.object(S, "MEDIA_ROOT", media):
            self.assertEqual([(x["id"], x["imagens"]) for x in S.ias_ha()], [("ai_task.ia_azul", True), ("ai_task.so_texto", False)])
            S.salvar_config({"ia_fotos": "ai_task.ia_azul"})
            self.assertEqual(S.ler_arquivo_ia([foto, pdf, dict(foto, tipo="text/plain")], "o que falta comprar?"), "Uma lista de compras.")
            c = ha.pedidos[-1][3]
            self.assertEqual((c["task_name"], c["entity_id"]), ("CorrerIA · ler o arquivo", "ai_task.ia_azul"))
            self.assertEqual([a["media_content_type"] for a in c["attachments"]], ["image/jpeg", "application/pdf"])
            self.assertTrue(all(a["media_content_id"].startswith("media-source://media_source/local/correria/ia-temp/") for a in c["attachments"]))
            self.assertEqual(len(vistos), 2)
            self.assertEqual(os.listdir(os.path.join(media, "correria", "ia-temp")), [], "os arquivos saem logo depois")
            self.assertEqual((S.USO.resumo()["ultimas"][0]["tipo"], S.USO.resumo()["ultimas"][0]["ia"]), ("arquivo", "IA Azul"))
            ha.rotas["/api/services/ai_task/generate_data"] = lambda h, c: (200, {"service_response": {"data": {"itens": 3}}})
            self.assertEqual(S.ler_arquivo_ia(foto, "x"), '{"itens": 3}')
            ha.rotas["/api/services/ai_task/generate_data"] = (500, {"message": "quota exceeded"})
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA chegou ao limite de uso por agora"):
                S.ler_arquivo_ia(foto, "x")
            self.assertEqual((S.USO.resumo()["ultimas"][0]["resultado"], S.USO.resumo()["ultimas"][0]["ia"]), ("cota", "IA Azul"))
            ha.rotas["/api/services/ai_task/generate_data"] = (200, {"service_response": {}})
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu"):
                S.ler_arquivo_ia(foto, "x")
            ha.rotas["/api/services/ai_task/generate_data"] = (500, b"pane")
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu"):
                S.ler_arquivo_ia(foto, "x")
            self.assertEqual(S.USO.resumo()["ultimas"][0]["erro"], "O Home Assistant respondeu 500.", "o detalhe, no Uso da IA")
            with mock.patch.object(S, "MEDIA_ROOT", os.path.join(media, "nao-ha")):
                with self.assertRaisesRegex(S.ia.ErroIA, "A pasta media do Home Assistant"):
                    S.ler_arquivo_ia(foto, "x")
            S.salvar_config({"ia_fotos": ""})
            ha.rotas["/api/services/ai_task/generate_data"] = gerar
            S.ler_arquivo_ia(foto, "x")
            self.assertNotIn("entity_id", ha.pedidos[-1][3], "vazia e a de conversar na padrão: a padrão do Home Assistant")
        with mock.patch.object(S, "HA_API", "http://127.0.0.1:9/api"), mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "MEDIA_ROOT", media):
            with self.assertRaisesRegex(S.ia.ErroIA, "^O Home Assistant não respondeu. Espere um pouco e tente de novo.$"):
                S.ler_arquivo_ia(foto, "x")
        self.assertIn("Não consegui falar com o Home Assistant", S.USO.resumo()["ultimas"][0]["erro"])
        with mock.patch.object(S, "DEV", False):
            with self.assertRaisesRegex(S.ia.ErroIA, "Sem o Home Assistant"):
                S.ler_arquivo_ia(foto, "x")
        with mock.patch.object(S, "DEV", True):
            self.assertIn("leitura simulada", S.ler_arquivo_ia(foto, "x"))

    def test_1_142_ler_o_arquivo_que_nao_e_de_nenhum_app(self):
        """1.142.0: com uma foto à mão, na tela, a arquivo_ler lê pela IA Para ler fotos e PDFs; sem arquivo, ela não aparece."""
        lidos = []

        def ler(anexo, pergunta):
            lidos.append((len(anexo), pergunta))
            if pergunta == "falha":
                raise S.ia.ErroIA("IA Azul ficou sem cota.")
            return "Um convite para o aniversário da Ana, no sábado às 15h."
        pessoa, foto = {"id": "person.ana", "nome": "Ana"}, {"nome": "convite.jpg", "b64": "data:image/jpeg;base64,/9j/"}
        self.ia({"chamar": [{"ferramenta": "arquivo_ler", "argumentos": {"pergunta": "o que é isto?"}}]}, {"resposta": "É um convite."}, ler=ler)
        r = S.conversar({"texto": "o que é isto?", "anexo": foto}, pessoa, "u-ana")
        self.assertEqual(r["mensagens"][-1]["texto"], "É um convite.")
        self.assertEqual(lidos, [(1, "o que é isto?")])
        self.assertIn("arquivo_ler | lê | Arquivo:", self.falsa.pedidos[0])
        self.assertIn("chame arquivo_ler", self.falsa.pedidos[0])
        self.assertIn("→ Um convite para o aniversário da Ana", self.falsa.pedidos[1])
        self.ia({"chamar": [{"ferramenta": "arquivo_ler", "argumentos": {"pergunta": "falha"}}]}, {"resposta": "Não deu."}, ler=ler)
        S.conversar({"texto": "e isto?", "anexo": foto}, pessoa, "u-ana")
        self.assertIn("→ ERRO: A leitura do arquivo não deu certo: IA Azul ficou sem cota.", self.falsa.pedidos[1])
        self.ia({"resposta": "Oi, Beto."}, ler=ler)
        S.conversar({"texto": "oi"}, {"id": "person.beto", "nome": "Beto"}, "u-beto")
        self.assertNotIn("arquivo_ler |", self.falsa.pedidos[0], "sem arquivo, sem a leitura")
        agente = S.ia.Agente(S.FERR, None, S.log, ler=ler)
        self.assertEqual(agente.usar(S.ia.LEITURA, {"pergunta": "x"}, pessoa, "Tela", anexo=None), ("A pessoa não mandou arquivo agora.", True))

    def test_pesquisa_na_internet_so_na_tela(self):
        """1.6.0: a conversa da tela pesquisa na internet (uma ferramenta a mais, de leitura); o WhatsApp e o conector não."""
        feitas = []

        def pesquisar(q):
            feitas.append(q)
            if q == "falha":
                raise S.ia.ErroIA("IA Azul ficou sem cota.")
            return "Geladeira Exemplo: R$ 3.999 na Loja Fictícia."
        pesq = {"chamar": [{"ferramenta": "internet_pesquisar", "argumentos": {"pesquisa": "preço da geladeira Exemplo"}}]}
        self.ia(pesq, {"resposta": "Uns R$ 3.999."}, pesquisar=pesquisar)
        r = S.conversar({"texto": "quanto custa a geladeira Exemplo?"}, {"id": "person.ana", "nome": "Ana"}, "u-ana")
        self.assertEqual((r["mensagens"][-1]["texto"], r["mensagens"][-1]["app"]), ("Uns R$ 3.999.", "Internet"))
        self.assertEqual(feitas, ["preço da geladeira Exemplo"])
        self.assertIn("internet_pesquisar | lê | Internet:", self.falsa.pedidos[0])
        self.assertIn("internet_pesquisar({\"pesquisa\": \"preço da geladeira Exemplo\"}) → Geladeira Exemplo: R$ 3.999", self.falsa.pedidos[1])
        self.ia({"chamar": [{"ferramenta": "internet_pesquisar", "argumentos": {"pesquisa": "falha"}}, {"ferramenta": "internet_pesquisar", "argumentos": {}}]},
                {"resposta": "Não deu."}, pesquisar=pesquisar)
        S.conversar({"texto": "pesquisa falha"}, {"id": "person.ana", "nome": "Ana"}, "u-ana")
        self.assertIn("→ ERRO: A pesquisa na internet não deu certo: IA Azul ficou sem cota.", self.falsa.pedidos[1])
        self.assertIn("→ ERRO: Faltou o que pesquisar.", self.falsa.pedidos[1])
        self.ia({"chamar": [{"ferramenta": "internet_pesquisar", "argumentos": {"pesquisa": "x"}}]}, {"resposta": "Por aqui, só os apps."}, pesquisar=pesquisar)
        self.assertEqual(self.mandar("pesquisa x")[0][1], "Por aqui, só os apps.")
        self.assertNotIn("internet_pesquisar |", self.falsa.pedidos[0], "no WhatsApp a IA nem vê a pesquisa")
        self.assertIn("internet_pesquisar → ERRO: essa ferramenta não existe", self.falsa.pedidos[1])
        self.assertEqual(feitas, ["preço da geladeira Exemplo", "falha"])
        self.assertNotIn("internet_pesquisar", [f["id"] for f in S.FERR.todas()], "nem o conector (MCP): o Claude e o Gemini pesquisam sozinhos")

    def test_pesquisar_pelo_home_assistant(self):
        """1.6.0: a pesquisa vai para a IA Para pesquisar na internet (vazia: a de conversar), com o Uso da IA."""
        ha = ServidorFalso({"/api/states": (200, [{"entity_id": "ai_task.ia_azul", "attributes": {"friendly_name": "IA Azul"}}]),
                            "/api/services/ai_task/generate_data": lambda h, c: (200, {"service_response": {"data": "  Achei: R$ 10 no Site Fictício.  "}})})
        self.addCleanup(ha.fechar)
        S._ias_cache.update(t=0.0, v=None)
        self.addCleanup(lambda: S._ias_cache.update(t=0.0, v=None))
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            self.assertEqual(S.pesquisar_internet("preço do X"), "Achei: R$ 10 no Site Fictício.")
            c = ha.pedidos[-1][3]
            self.assertEqual((c["task_name"], "entity_id" in c), ("CorrerIA · pesquisa", False), "nenhuma escolhida: a padrão")
            self.assertIn("A pesquisa: preço do X", c["instructions"])
            self.assertIn("não responda de memória", c["instructions"])
            S.salvar_config({"ia_entidade": "ai_task.ia_azul"})
            S.pesquisar_internet("y")
            self.assertEqual(ha.pedidos[-1][3]["entity_id"], "ai_task.ia_azul", "vazia: a de conversar")
            with self.assertRaisesRegex(ValueError, "IA desconhecida"):
                S.salvar_config({"ia_pesquisa": "light.sala"})
            S.salvar_config({"ia_pesquisa": "ai_task.ia_verde"})
            self.assertEqual(S.estado()["ias"]["pesquisa"], "ai_task.ia_verde")
            ha.rotas["/api/services/ai_task/generate_data"] = lambda h, c: (200, {"service_response": {"data": {"texto": "ok"}}})
            self.assertEqual(S.pesquisar_internet("z"), '{"texto": "ok"}')
            self.assertEqual(ha.pedidos[-1][3]["entity_id"], "ai_task.ia_verde")
            ult = S.USO.resumo()["ultimas"][0]
            self.assertEqual((ult["tipo"], ult["ia"]), ("pesquisa", "ai_task.ia_verde"))
            ha.rotas["/api/services/ai_task/generate_data"] = (500, {"message": "quota exceeded"})
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA chegou ao limite de uso por agora"):
                S.pesquisar_internet("z")
            self.assertEqual(S.USO.resumo()["ultimas"][0]["resultado"], "cota")
            ha.rotas["/api/services/ai_task/generate_data"] = (200, {"service_response": {}})
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu"):
                S.pesquisar_internet("z")
            ha.rotas["/api/services/ai_task/generate_data"] = (500, b"pane")
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu"):
                S.pesquisar_internet("z")
            self.assertEqual(S.USO.resumo()["ultimas"][0]["erro"], "O Home Assistant respondeu 500.")
        with mock.patch.object(S, "HA_API", "http://127.0.0.1:9/api"), mock.patch.object(S, "TOKEN", "t"):
            with self.assertRaisesRegex(S.ia.ErroIA, "^O Home Assistant não respondeu. Espere um pouco e tente de novo.$"):
                S.pesquisar_internet("z")
        with mock.patch.object(S, "DEV", False):
            with self.assertRaisesRegex(S.ia.ErroIA, "Sem o Home Assistant"):
                S.pesquisar_internet("z")
        with mock.patch.object(S, "DEV", True):
            self.assertIn("pesquisa simulada", S.pesquisar_internet("z"))
        S.salvar_config({"ia_entidade": "", "ia_pesquisa": ""})

    def test_chamar_a_ia_do_home_assistant(self):
        ha = ServidorFalso({"/api/services/ai_task/generate_data": lambda h, c: (200, {"service_response": {"data": {"resposta": "ok"}}})})
        self.addCleanup(ha.fechar)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            self.assertEqual(S.chamar_ia("Pergunta"), {"resposta": "ok"})
            m, p, h, c = ha.pedidos[-1]
            self.assertEqual((p, h["Authorization"], c), ("/api/services/ai_task/generate_data?return_response", "Bearer t", {"task_name": "CorrerIA", "instructions": "Pergunta", "structure": S.ESTRUTURA}))
            self.assertTrue(S.estado()["ia"]["ok"])
            # 1.160.0: o disco cheio não guarda a conta, e a resposta, que já veio, segue (a da pesquisa e a do arquivo também)
            foto = {"nome": "lista.jpg", "tipo": "image/jpeg", "b64": "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff").decode()}
            media = pasta_temp()
            self.addCleanup(apagar_pasta, media)
            with mock.patch.object(S.USO, "registrar", side_effect=OSError(28, "No space left on device")) as conta, \
                    mock.patch.object(S, "MEDIA_ROOT", media), mock.patch.object(S, "log") as registro:
                self.assertEqual(S.chamar_ia("Pergunta"), {"resposta": "ok"})
                self.assertEqual(S.pesquisar_internet("y"), '{"resposta": "ok"}')
                self.assertEqual(S.ler_arquivo_ia(foto, "x"), '{"resposta": "ok"}')
            self.assertEqual(conta.call_count, 3)
            self.assertIn("não consegui guardar a conta", " ".join(str(a) for c in registro.call_args_list for a in c.args))
            # 1.158.0: sem nenhuma IA no Home Assistant, a frase diz o que fazer; o que ele respondeu fica no Uso da IA
            ha.rotas["/api/services/ai_task/generate_data"] = (400, {"message": "No default AI Task entity."})
            ha.rotas["/api/states"] = (200, [])
            S._ias_cache.update(t=0.0, v=None)
            self.addCleanup(lambda: S._ias_cache.update(t=0.0, v=None))
            with self.assertRaisesRegex(S.ia.ErroIA, "^O Home Assistant não tem nenhuma IA. Adicione uma nele ou cole a chave"):
                S.chamar_ia("x")
            self.assertEqual((S.estado()["ia"]["erro"], S.USO.resumo()["ultimas"][0]["erro"]), (S.SEM_IA, "No default AI Task entity."))
            S._ias_cache.update(t=0.0, v=None)
            ha.rotas["/api/states"] = (200, [{"entity_id": "ai_task.ia_azul", "attributes": {"friendly_name": "IA Azul"}}])
            ha.rotas["/api/services/ai_task/generate_data"] = (200, {"service_response": {}})
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu. Tente de novo.$"):
                S.chamar_ia("x")
            self.assertEqual(S.USO.resumo()["ultimas"][0]["erro"], "A IA não devolveu resposta.")
        with self.assertRaisesRegex(S.ia.ErroIA, "Sem o Home Assistant"):
            S.chamar_ia("x")


class TestMcpHttp(Base):
    """O Claude e o Gemini pela porta pública: os metadados, o registro, a página do pedido, a aprovação no painel, o
    token e o MCP com as ferramentas dos apps."""

    def setUp(self):
        super().setUp()
        self.hook = S.ServidorWebhook(("127.0.0.1", 0), S.Webhook)
        threading.Thread(target=self.hook.serve_forever, daemon=True).start()
        self.addCleanup(self.hook.server_close)
        self.addCleanup(self.hook.shutdown)
        self.url = f"http://127.0.0.1:{self.hook.server_address[1]}"
        self.tela = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        threading.Thread(target=self.tela.serve_forever, daemon=True).start()
        self.addCleanup(self.tela.server_close)
        self.addCleanup(self.tela.shutdown)
        self.url_tela = f"http://127.0.0.1:{self.tela.server_address[1]}"
        self.app = AppFalso("GerencIA")
        self.addCleanup(self.app.fechar)
        self.app.publicar(S.SHARE_DIR, "gerencia")
        diz_quem_administra(self, S)  # 1.169.0: só quem administra deixa uma IA se conectar

    def j(self, url, metodo="GET", corpo=None, cab=None):
        st, r = pedir(url, metodo, corpo, cab)
        return st, (json.loads(r) if r and r[:1] in (b"{", b"[") else r)

    def conectar(self, **escolha):  # escolha: o so_ver do pedido (o tests/test_so_ver.py)
        st, cli = self.j(self.url + "/registrar", "POST", {"client_name": "Claude", "redirect_uris": ["https://claude.ai/api/mcp/auth_callback"],
                                                             "token_endpoint_auth_method": "none"})
        self.assertEqual(st, 201)
        v = secrets.token_urlsafe(48)
        d = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()
        q = urllib.parse.urlencode({"response_type": "code", "client_id": cli["client_id"], "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
                                    "code_challenge": d, "code_challenge_method": "S256", "state": "s1", "resource": self.url + "/mcp"})
        st, pagina = pedir(f"{self.url}/autorizar?{q}")
        self.assertEqual(st, 200)
        pid = re.search(rb'var id="([^"]+)"', pagina).group(1).decode()
        est = self.j(self.url_tela + "/api/estado")[1]
        pedido = est["mcp"]["pedidos"][0]
        self.assertIn(pedido["codigo"].encode(), pagina, "o mesmo código na página e no painel")
        self.assertEqual(self.j(f"{self.url}/autorizar/estado?p={pid}")[1], {"estado": "esperando"})
        st, est = self.j(self.url_tela + "/api/mcp/decidir", "POST", {"id": pedido["id"], "aprovar": True, **escolha}, {"X-Remote-User-Id": "u-ana"})
        self.assertEqual((st, est["mcp"]["pedidos"]), (200, []))
        ir = self.j(f"{self.url}/autorizar/estado?p={pid}")[1]["ir"]
        code = urllib.parse.parse_qs(urllib.parse.urlparse(ir).query)["code"][0]
        corpo = urllib.parse.urlencode({"grant_type": "authorization_code", "code": code, "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
                                        "client_id": cli["client_id"], "code_verifier": v}).encode()
        st, tok = self.j(self.url + "/token", "POST", corpo, {"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(st, 200, tok)
        return tok

    def mcp(self, tok, metodo, params=None, mid=1):
        m = {"jsonrpc": "2.0", "method": metodo, **({"params": params} if params is not None else {}), **({"id": mid} if mid is not None else {})}
        return self.j(self.url + "/mcp", "POST", m, {"Authorization": f"Bearer {tok['access_token']}", "Accept": "application/json, text/event-stream"})

    def test_desligado_nada_aparece(self):
        for c in ("/mcp", "/.well-known/oauth-protected-resource", "/.well-known/oauth-authorization-server", "/autorizar"):
            self.assertEqual(pedir(self.url + c)[0], 404, c)
        self.assertEqual(pedir(self.url + "/registrar", "POST", {"redirect_uris": ["https://claude.ai/x"]})[0], 404)

    def test_caminho_todo(self):
        S.salvar_config({"mcp": True, "endereco_mcp": "casa-exemplo.duckdns.org:8443"})
        st, meta = self.j(self.url + "/.well-known/oauth-protected-resource/mcp")
        self.assertEqual((st, meta["resource"], meta["authorization_servers"]), (200, self.url + "/mcp", [self.url]), "o endereço como foi chamado")
        st, srv = self.j(self.url + "/.well-known/oauth-authorization-server")
        self.assertEqual(srv["token_endpoint"], self.url + "/token")
        self.assertEqual(self.j(self.url + "/.well-known/openid-configuration")[1], srv)
        st, r = self.j(self.url + "/mcp", "POST", {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(st, 401)
        req = urllib.request.Request(self.url + "/mcp", data=b"{}", method="POST")
        try:
            urllib.request.urlopen(req, timeout=5)
        except urllib.error.HTTPError as e:
            self.assertEqual(e.headers["WWW-Authenticate"], f'Bearer resource_metadata="{self.url}/.well-known/oauth-protected-resource/mcp"')
        tok = self.conectar()
        est = self.j(self.url_tela + "/api/estado")[1]
        self.assertEqual(est["mcp"]["url"], "https://casa-exemplo.duckdns.org:8443/mcp")
        self.assertEqual([(c["nome"], c["pessoa"]) for c in est["mcp"]["conexoes"]], [("Claude", "Ana")])
        st, r = self.mcp(tok, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "claude"}})
        self.assertEqual((st, r["result"]["serverInfo"]["name"]), (200, "correria"))
        self.assertEqual(self.mcp(tok, "notifications/initialized", mid=None)[0], 202)
        st, r = self.mcp(tok, "tools/list")
        # 1.121.0: as Rondas e os Quadros começam desligados: as ferramentas deles só aparecem com a chave ligada
        self.assertEqual([t["name"] for t in r["result"]["tools"]], ["gerencia_resumo", "gerencia_lancar", "gerencia_apagar", "correria_lembrancas", "correria_esquecer", "correria_opcoes", "correria_mudar_opcoes", "correria_fazer_backup",
                                                                  "correria_indicadores_da_casa", "correria_cotas"])  # 1.143.0
        S.salvar_config({"rondas_on": True, "quadros_on": True})
        st, r = self.mcp(tok, "tools/list")
        self.assertEqual([t["name"] for t in r["result"]["tools"]], ["gerencia_resumo", "gerencia_lancar", "gerencia_apagar", "correria_rondas", "correria_lembrancas", "correria_esquecer", "correria_quadro", "correria_mudar_quadro", "correria_opcoes", "correria_mudar_opcoes", "correria_etapas_prontas", "correria_ver_ronda", "correria_editar_ronda", "correria_fazer_backup", "correria_indicadores_da_casa", "correria_cotas"])  # 1.143.0
        st, r = self.mcp(tok, "tools/call", {"name": "gerencia_lancar", "arguments": {"descricao": "Feira", "valor": 12}})
        self.assertEqual(r["result"]["isError"], False)
        self.assertEqual((self.app.feitos[-1]["pessoa"]["nome"], self.app.feitos[-1]["cliente"]), ("Ana", "Claude"))
        self.assertEqual(self.registro()[-1], ("mcp", "Claude · Ana", "Lançado: Feira · R$ 12."), "1.170.1: nas Últimas mudanças, sem o id")
        self.assertIn("id: l1", r["result"]["content"][0]["text"], "a IA recebe o id")
        for do_app, linha in (("Criado: Dentista · 15/01/2027 (sexta) 15:00–16:00 · Casa. id: calendar.casa|u91|2027-01-15T15:00:00-03:00", "Criado: Dentista · 15/01/2027 (sexta) 15:00–16:00 · Casa."),
                              ("id: l9", "Lançar gasto"), ("", "Lançar gasto")):
            S.registrar_mcp({"cliente": "Claude"}, S.FERR.achar("gerencia_lancar"), {}, do_app, False)
            self.assertEqual(self.registro()[-1], ("mcp", "Claude", linha))
        self.assertEqual(pedir(self.url + "/mcp")[0], 405)
        self.assertEqual(pedir(self.url + "/mcp", "DELETE")[0], 405)
        conid = est["mcp"]["conexoes"][0]["id"]
        st, est = self.j(self.url_tela + "/api/mcp/desconectar", "POST", {"id": conid})
        self.assertEqual(est["mcp"]["conexoes"], [])
        self.assertEqual(self.mcp(tok, "tools/list")[0], 401, "desconectado, o token não vale mais")
        S.salvar_config({"mcp": False})
        self.assertEqual(pedir(self.url + "/mcp", "POST", b"{}")[0], 404)

    def test_a_porta_pelo_claude_espera_o_sim(self):
        # 1.158.0: destrancar, abrir e desarmar pelo conector não chegam ao Assist; ligar uma luz, sim. O registro diz o que foi pedido
        resp = {"response": {"response_type": "action_done", "speech": {"plain": {"speech": "Feito."}}, "data": {"success": [], "failed": []}}}
        ha = ServidorFalso({"/api/conversation/process": (200, resp), "/api/states": (200, [])})
        self.addCleanup(ha.fechar)
        S.salvar_config({"mcp": True})
        tok = self.conectar()
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            f = next(t for t in self.mcp(tok, "tools/list")[1]["result"]["tools"] if t["name"] == "casa_comando")
            self.assertIn("pedir na Conversa do CorrerIA", f["description"])
            for p in ("destranca a porta da frente", "abre o portão da garagem", "desarma o alarme", "destranque a porta"):
                r = self.mcp(tok, "tools/call", {"name": "casa_comando", "arguments": {"pedido": p}})[1]["result"]
                self.assertTrue(r["isError"], p)
                self.assertTrue(r["content"][0]["text"].endswith("Peça na Conversa do CorrerIA."), p)
                self.assertEqual(self.registro()[-1], ("erro", "Claude · Ana", f"«{p}» · Não fiz: espera o Sim na Conversa"))
            r = self.mcp(tok, "tools/call", {"name": "casa_comando", "arguments": {"pedido": "liga a luz da sala"}})[1]["result"]
        self.assertEqual((r["isError"], r["content"][0]["text"]), (False, "Feito."))
        self.assertEqual([c["text"] for m, k, h, c in ha.pedidos if k == "/api/conversation/process"], ["liga a luz da sala"], "só a luz chegou ao Assist")
        self.assertEqual(self.registro()[-1], ("mcp", "Claude · Ana", "«liga a luz da sala» · Feito."))

    def test_restaurar_nao_reconecta_a_ia_desconectada(self):
        # 1.158.0: o backup de antes trazia de volta a IA desconectada (o celular perdido), e a chave antiga dela entrava
        for pasta in (S.BACKUPS_DIR, S.VERSOES_DIR):
            shutil.rmtree(pasta, True)
            self.addCleanup(shutil.rmtree, pasta, True)
        dados = lambda acao, corpo: self.j(self.url_tela + "/api/dados/" + acao, "POST", corpo)
        S.salvar_config({"mcp": True})
        tok = self.conectar()
        backup = {"origem": "backup", "nome": dados("backup", {})[1]["backups"][0]["nome"]}
        zip_ = {"zip": base64.b64encode(S.exportar_zip()).decode()}
        self.j(self.url_tela + "/api/mcp/desconectar", "POST", {"id": S.AUT.conexoes()[0]["id"]})
        self.assertTrue(self.j(self.url_tela + "/api/dados")[1]["ias_ficam"])
        for acao, corpo in (("restaurar", backup), ("importar", zip_)):
            self.assertEqual(dados(acao, corpo)[0], 200)
            self.assertEqual(self.mcp(tok, "tools/list")[0], 401, f"{acao}: a chave antiga continua sem valer")
            self.assertEqual(S.AUT.conexoes(), [])
        # a conexão feita depois do backup fica
        novo = self.conectar()
        self.assertEqual(dados("restaurar", backup)[0], 200)
        self.assertEqual((self.mcp(novo, "tools/list")[0], self.mcp(tok, "tools/list")[0]), (200, 401))
        # uma instalação nova, que nunca teve uma: vêm as do backup
        os.remove(S.MCP_ARQ)
        self.assertFalse(self.j(self.url_tela + "/api/dados")[1]["ias_ficam"])
        self.assertEqual(dados("restaurar", backup)[0], 200)
        self.assertEqual(self.mcp(tok, "tools/list")[0], 200)

    def test_quem_saiu_do_home_assistant(self):
        # 1.158.0: a IA de quem saiu do Home Assistant não entra mais, e Conectados diz; sem a resposta dele, vale o que valia
        S.salvar_config({"mcp": True})
        tok = self.conectar()
        beto = {"id": "person.beto", "nome": "Beto", "usuario": "u-beto"}
        conectados = lambda: S.estado()["mcp"]["conexoes"]
        with mock.patch.object(S, "pessoas_ha", return_value=[beto]):
            self.assertEqual(self.mcp(tok, "tools/list")[0], 401)
            self.assertEqual([(c["nome"], c["pessoa"], c["saiu"]) for c in conectados()], [("Claude", "Ana", True)])
            corpo = urllib.parse.urlencode({"grant_type": "refresh_token", "refresh_token": tok["refresh_token"]}).encode()
            st, r = self.j(self.url + "/token", "POST", corpo, {"Content-Type": "application/x-www-form-urlencoded"})
            self.assertEqual((st, r["error"]), (400, "invalid_grant"))
        for gente in ([], [dict(beto), {"id": "person.ana_2", "nome": "Ana", "usuario": ""}]):  # sem resposta; a entidade renomeada
            with mock.patch.object(S, "pessoas_ha", return_value=gente):
                self.assertEqual(self.mcp(tok, "tools/list")[0], 200)
                self.assertNotIn("saiu", conectados()[0])

    def test_recusar_e_erros_da_pagina(self):
        S.salvar_config({"mcp": True})
        st, pagina = pedir(self.url + "/autorizar?client_id=c-nada&response_type=code")
        self.assertEqual(st, 400)
        self.assertIn("Não deu para conectar".encode(), pagina)
        st, cli = self.j(self.url + "/registrar", "POST", {"redirect_uris": ["https://claude.ai/volta"]})
        req = urllib.request.Request(f"{self.url}/autorizar?client_id={cli['client_id']}&response_type=code&state=a")
        abridor = urllib.request.build_opener(type("SemSeguir", (urllib.request.HTTPRedirectHandler,), {"redirect_request": lambda *a: None}))
        try:
            abridor.open(req, timeout=5)
            self.fail("devia voltar com o erro")
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 302)
            self.assertTrue(e.headers["Location"].startswith("https://claude.ai/volta?error=invalid_request"), "sem PKCE: volta com o erro")
        st, r = self.j(self.url + "/token", "POST", b"grant_type=authorization_code&code=x", {"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual((st, r["error"]), (400, "invalid_grant"))
        st, r = self.j(self.url + "/registrar", "POST", b"{x")
        self.assertEqual((st, r["error"]), (400, "invalid_client_metadata"))
        with mock.patch.object(S, "MAX_MCP", 10):
            self.assertEqual(pedir(self.url + "/registrar", "POST", b"x" * 20)[0], 413)
        st, r = self.j(self.url_tela + "/api/mcp/decidir", "POST", {"id": "x", "aprovar": True})
        self.assertEqual(st, 400)
        self.assertIn("não está mais esperando", r["erro"])

    def test_estado_dos_apps(self):
        est = S.estado()
        a = est["apps"][0]
        self.assertEqual((a["app"], a["ferramentas"], a["gravam"], a["conversa"], a["erro"]), ("gerencia", 3, 2, False, ""))
        # 1.15.0: os outros apps da família, sem a opção CorrerIA ligada (sem o correria.json deles)
        fora = est["apps_desligados"]
        self.assertEqual([x["app"] for x in fora], ["cronologia", "economia", "inventario", "memoria", "odisseia", "resolvia"])
        self.assertEqual((fora[0]["nome"], set(fora[0])), ("CronologIA", {"app", "nome", "assunto"}))
        self.assertTrue(all(x["assunto"] and "chave" not in x for x in fora))
        # 1.86.0: o menu do Adicionar pelo CorrerIA, com os 7 (o GerencIA de mentira ligado, sem a tela nem os novos ainda)
        menu = est["adicionar"]
        self.assertEqual([(x["app"], x["ligado"]) for x in menu],
                         [("cronologia", False), ("economia", False), ("gerencia", True), ("inventario", False), ("memoria", False), ("odisseia", False), ("resolvia", False)])
        self.assertEqual({k: v for k, v in menu[2].items() if k != "painel"}, {"app": "gerencia", "nome": "GerencIA", "ligado": True, "tela": "", "novos": []})
        self.assertNotIn("chave", json.dumps(menu))
        self.assertEqual(est["mcp"], {"ligado": False, "endereco": "", "url": "", "cert_confere": None, "pedidos": [], "conexoes": []})

    def test_1_89_a_tela_pelo_supervisor(self):
        """1.89.0: o app ligado que ainda não gravou a `tela` no correria.json ganha a do Supervisor (o ingress_url do
        addons/<slug>/info), guardada; sem o token, sem o painel ou sem resposta, fica sem (o clique leva ao app)."""
        sup = ServidorFalso({"/addons/a1b2c3d4_inventario/info": (200, {"result": "ok", "data": {"ingress_url": "/api/hassio_ingress/Tok_en-1/"}}),
                             "/addons/a1b2c3d4_memoria/info": (200, {"result": "ok", "data": {"ingress_url": "http://outro/"}})})
        menu = [{"app": "inventario", "ligado": True, "tela": "", "painel": "/app/a1b2c3d4_inventario", "novos": []},
                {"app": "resolvia", "ligado": True, "tela": "/api/hassio_ingress/Ja_tem", "painel": "/app/a1b2c3d4_resolvia", "novos": []},
                {"app": "memoria", "ligado": True, "tela": "", "painel": "/app/a1b2c3d4_memoria", "novos": []},
                {"app": "odisseia", "ligado": True, "tela": "", "painel": None, "novos": []},
                {"app": "gerencia", "ligado": False, "tela": "", "painel": None, "novos": []}]
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "SUPERVISOR", sup.url), mock.patch.object(S, "_telas_sup", {}), \
                mock.patch.object(S.APPS, "adicionar", lambda: [dict(x) for x in menu]):
            telas = [x["tela"] for x in S.adicionar_com_tela()]
            self.assertEqual(telas, ["/api/hassio_ingress/Tok_en-1", "/api/hassio_ingress/Ja_tem", "", "", ""])
            self.assertEqual(sup.pedidos[0][2].get("Authorization"), "Bearer t")
            n = len(sup.pedidos)
            S.adicionar_com_tela()
            self.assertEqual(len(sup.pedidos), n, "guardada: não pergunta de novo")
            self.assertEqual(S.tela_supervisor("/app/a1b2c3d4_odisseia"), "", "o Supervisor não conhece: sem a tela")
        with mock.patch.object(S, "TOKEN", None):
            self.assertEqual(S.tela_supervisor("/app/a1b2c3d4_inventario"), "")
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "SUPERVISOR", "http://127.0.0.1:9"), mock.patch.object(S, "_telas_sup", {}):
            self.assertEqual(S.tela_supervisor("/app/x_y"), "", "fora do ar")
            self.assertEqual(S.tela_supervisor("/hassio/x"), "")


# ---------------------------------------------------------------------------------------------------------------
class TestWebhook(Base):
    def setUp(self):
        super().setUp()
        self.hook = S.ServidorWebhook(("127.0.0.1", 0), S.Webhook)
        threading.Thread(target=self.hook.serve_forever, daemon=True).start()
        self.addCleanup(self.hook.server_close)
        self.addCleanup(self.hook.shutdown)
        self.url = f"http://127.0.0.1:{self.hook.server_address[1]}"

    def assinado(self, dados, segredo=SEGREDO):
        corpo = json.dumps(dados).encode()
        return corpo, {"X-Hub-Signature-256": "sha256=" + hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()}

    def test_a_meta_confere_o_endereco(self):
        v = S.ler_config()["verificacao"]
        st, corpo = pedir(f"{self.url}/webhook?hub.mode=subscribe&hub.verify_token={v}&hub.challenge=1158201444")
        self.assertEqual((st, corpo), (200, b"1158201444"), "devolve o desafio, em texto")
        self.assertTrue(S.estado()["webhook"]["verificado_em"])
        for q in (f"hub.mode=subscribe&hub.verify_token=errado&hub.challenge=1", f"hub.mode=outro&hub.verify_token={v}&hub.challenge=1", "",
                  "hub.mode=subscribe&hub.verify_token=%C3%A9rrado&hub.challenge=1"):  # a revisão: fora do ASCII, 403 (era 500)
            self.assertEqual(pedir(f"{self.url}/webhook?{q}")[0], 403)

    def test_mensagem_assinada_e_respondida(self):
        self.configurar()
        corpo, cab = self.assinado(entrega(texto("Quanto gastei?")))
        st, r = pedir(self.url + "/webhook", "POST", corpo, cab)
        self.assertEqual((st, r), (200, b"ok"))
        self.assertTrue(esperar(lambda: self.meta.textos()))
        self.assertEqual(self.meta.textos(), [(ANA_WA, "Resposta para *Ana*: Quanto gastei?")])
        self.assertTrue(S.estado()["webhook"]["ultimo"])

    def test_sem_assinatura_certa_nao_entra(self):
        self.configurar()
        corpo, cab = self.assinado(entrega(texto("oi")), segredo="outro")
        for c in (cab, {}):
            self.assertEqual(pedir(self.url + "/webhook", "POST", corpo, c)[0], 401)
        time.sleep(0.2)
        self.assertEqual(self.meta.pedidos, [])

    def test_1_139_assinatura_errada_no_cartao(self):
        """1.139.0: a mensagem assinada com outra chave fica no estado (o cartão do Webhook avisa); sem o cabeçalho, não
        (é outro alguém batendo no endereço). A chave nova apaga o aviso; a mesma, não."""
        self.configurar()
        S.ESTADO["assinatura_errada"] = None
        self.addCleanup(S.ESTADO.update, {"assinatura_errada": None})
        corpo, cab = self.assinado(entrega(texto("oi")), segredo="outro")
        self.assertEqual(pedir(self.url + "/webhook", "POST", corpo, {})[0], 401)
        self.assertIsNone(S.estado()["webhook"]["assinatura_errada"], "sem o cabeçalho: só o registro")
        self.assertEqual(pedir(self.url + "/webhook", "POST", corpo, cab)[0], 401)
        self.assertTrue(S.estado()["webhook"]["assinatura_errada"])
        S.salvar_config({"segredo": SEGREDO})
        self.assertTrue(S.ESTADO["assinatura_errada"], "a mesma chave: o aviso fica")
        S.salvar_config({"segredo": "chave-nova-123"})
        self.assertIsNone(S.ESTADO["assinatura_errada"])

    def test_sem_a_chave_secreta_nada_entra(self):
        corpo, cab = self.assinado(entrega(texto("oi")), segredo="")
        self.assertEqual(pedir(self.url + "/webhook", "POST", corpo, cab)[0], 401)

    def test_so_o_webhook(self):
        self.assertEqual(pedir(self.url + "/")[0], 404)
        self.assertEqual(pedir(self.url + "/api/estado")[0], 404, "a tela não fica exposta na internet")
        self.assertEqual(pedir(self.url + "/outro", "POST", b"{}")[0], 404)
        self.assertEqual(pedir(self.url + "/webhook", "PUT", b"{}")[0], 404)
        self.configurar(pessoas=False, app=False)
        self.assertEqual(pedir(self.url + "/webhook", "POST", b"")[0], 400)
        corpo, cab = self.assinado("nada")
        self.assertEqual(pedir(self.url + "/webhook", "POST", b"{x", {"X-Hub-Signature-256": "sha256=" + hmac.new(SEGREDO.encode(), b"{x", hashlib.sha256).hexdigest()})[0], 400)

    def test_corpo_grande_demais(self):
        with mock.patch.object(S, "MAX_CORPO", 10):
            self.assertEqual(pedir(self.url + "/webhook", "POST", b"x" * 20)[0], 413)


class TestHttps(Base):
    def test_com_o_certificado_do_duck_dns(self):
        ssl_dir = pasta_temp(self)
        certificado(ssl_dir)
        with mock.patch.object(S, "SSL_DIR", ssl_dir):
            hook = S.ServidorWebhook(("127.0.0.1", 0), S.Webhook)
            threading.Thread(target=hook.serve_forever, daemon=True).start()
            self.addCleanup(hook.server_close)
            self.addCleanup(hook.shutdown)
            ctx = ssl.create_default_context()
            ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE  # o certificado do teste é próprio
            v = S.ler_config()["verificacao"]
            url = f"https://127.0.0.1:{hook.server_address[1]}/webhook?hub.mode=subscribe&hub.verify_token={v}&hub.challenge=42"
            self.assertEqual(pedir(url, contexto=ctx), (200, b"42"))
            with self.assertRaises((urllib.error.URLError, ConnectionError, OSError)):
                pedir(url.replace("https", "http"))  # sem TLS numa porta https: não responde
            self.assertEqual(S.estado()["webhook"]["certificado"], "fullchain.pem")
            self.assertTrue(S.estado()["webhook"]["https"])

            # o Duck DNS renovou: o certificado novo vale sem reiniciar
            antes = hook._ctx
            time.sleep(0.05)
            certificado(ssl_dir)
            os.utime(os.path.join(ssl_dir, "fullchain.pem"), (time.time() + 5, time.time() + 5))
            self.assertEqual(pedir(url, contexto=ctx)[0], 200)
            self.assertIsNot(hook._ctx, antes)

    def test_anota_a_ultima_conexao_de_fora(self):
        """1.11.0: a última conexão que chegou de fora (de um endereço da internet) e se o https fechou; as do próprio
        computador e da rede da casa não contam."""
        ssl_dir = pasta_temp(self)
        certificado(ssl_dir)
        S.FORA.update(em=None, ok=None, erro="")
        self.addCleanup(S.FORA.update, em=None, ok=None, erro="")
        with mock.patch.object(S, "SSL_DIR", ssl_dir):
            hook = S.ServidorWebhook(("127.0.0.1", 0), S.Webhook)
            threading.Thread(target=hook.serve_forever, daemon=True).start()
            self.addCleanup(hook.server_close)
            self.addCleanup(hook.shutdown)
            ctx = ssl.create_default_context()
            ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
            url = f"https://127.0.0.1:{hook.server_address[1]}/.well-known/oauth-protected-resource"
            pedir(url, contexto=ctx)
            self.assertIsNone(S.estado()["webhook"]["fora"]["em"], "do próprio computador não conta")

            def esperar(cond):
                fim = time.time() + 3
                while not cond() and time.time() < fim:
                    time.sleep(0.02)
            with mock.patch.object(S, "de_fora", return_value=True):
                with self.assertRaises((urllib.error.URLError, ConnectionError, OSError)):
                    pedir(url.replace("https", "http"))
                esperar(lambda: S.FORA["em"])
                self.assertEqual((S.FORA["ok"], S.FORA["erro"]), (False, "chegou sem https"))
                pedir(url, contexto=ctx)
                esperar(lambda: S.FORA["ok"])
                self.assertEqual((S.FORA["ok"], S.FORA["erro"]), (True, ""))
            self.assertEqual(S.estado()["webhook"]["fora"]["ok"], True)

    def test_sem_certificado_fica_em_http(self):
        with mock.patch.object(S, "SSL_DIR", pasta_temp(self)):
            self.assertIsNone(S.certificado())
            self.assertFalse(S.estado()["webhook"]["https"])


# ---------------------------------------------------------------------------------------------------------------
class TestTela(Base):
    def setUp(self):
        super().setUp()
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def json(self, caminho, corpo=None):
        st, r = pedir(self.url + caminho, "POST" if corpo is not None else "GET", corpo)
        return st, json.loads(r)

    def test_estado_e_configurar(self):
        st, e = self.json("/api/estado")
        self.assertEqual((st, e["versao"], e["pronto"]), (200, S.VERSAO, False))
        self.assertEqual([p["id"] for p in e["pessoas"]], ["person.ana", "person.beto"])
        st, e = self.json("/api/config", {"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": SEGREDO, "endereco": "casa-exemplo.duckdns.org:8443"})
        self.assertEqual((st, e["pronto"], e["config"]["token"]), (200, True, "••••1234"))
        st, e = self.json("/api/conferir", {})
        self.assertEqual((st, e["conta"]), (200, {"numero": "+55 11 4000-0000", "nome": "CorrerIA Code"}))
        st, e = self.json("/api/pessoa", {"id": "person.ana", "numero": ANA})
        self.assertEqual(next(p for p in e["pessoas"] if p["id"] == "person.ana")["numero"], ANA)
        st, e = self.json("/api/pessoa", {"id": "person.ana", "numero": "12"})
        self.assertEqual((st, e["erro"]), (400, "Número inválido. Use o código do país e o DDD: 55 11 99999-0000."))

    def test_conferir_com_token_errado(self):
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN})
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}"] = (401, {"error": {"code": 190, "message": "x"}})
        st, e = self.json("/api/conferir", {})
        self.assertEqual((st, e["erro"]), (400, W.ERROS[190]))

    def test_1_139_conferir_com_a_chave_errada(self):
        """1.139.0: o Conferir com a Meta confere também a chave secreta (o appsecret_proof)."""
        S.salvar_config({"numero_id": MetaFalsa.NUMERO_ID, "token": TOKEN, "segredo": SEGREDO})
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}"] = (400, {"error": {"code": 100, "message": "Invalid appsecret_proof provided in the API argument"}})
        st, e = self.json("/api/conferir", {})
        self.assertEqual((st, e["erro"]), (400, W.SEGREDO_ERRADO))
        self.assertIn("appsecret_proof=" + hmac.new(SEGREDO.encode(), TOKEN.encode(), hashlib.sha256).hexdigest(), self.meta.pedidos[-1][1])

    def test_limpar_e_rotas(self):
        S.registrar("recebida", "Ana", "oi")
        S.registrar("mcp", "Claude · Ana", "Lançado: Feira", "GerencIA", canal="mcp")
        S.registrar("erro", "GerencIA", "Não deu", canal="tela")
        with S.TRAVA:  # uma linha de antes da 0.15.0, sem canal: pelo tipo
            cv = S.ler_conversas()
            cv["registro"].insert(0, {"em": S.agora_iso(), "tipo": "mcp", "quem": "Gemini · Beto", "texto": "Feito. id: todo.casa:a1", "app": "ResolvIA"})
            S._gravar_conversas(cv)
        e = S.estado()
        self.assertEqual([r["texto"] for r in e["registro"]], ["oi"], "a aba WhatsApp só com o WhatsApp")
        self.assertEqual([r["texto"] for r in e["registro_mcp"]], ["Feito.", "Lançado: Feira"], "a aba MCP com o que as IAs mudaram; 1.170.1: sem o id, também na linha gravada antes")
        st, e = self.json("/api/registro/limpar", {"canal": "mcp"})
        self.assertEqual((e["registro_mcp"], [r["texto"] for r in e["registro"]]), ([], ["oi"]), "Limpar na aba MCP só apaga as mudanças")
        st, e = self.json("/api/registro/limpar", {})
        self.assertEqual(e["registro"], [])
        self.assertEqual([r["texto"] for r in S.ler_conversas()["registro"]], ["Não deu"], "o da conversa da tela fica só no arquivo")
        self.assertEqual(self.json("/api/nada", {})[0], 404)
        self.assertEqual(self.json("/api/config", [1])[0], 200, "um corpo que não é objeto vale como vazio")

    def test_1_127_o_pdf_do_relatorio_com_os_graficos_da_casa(self):
        """1.127.0: o PDF do Relatório leva os gráficos da casa da mesma leitura dos Gráficos (o casa_graficos, guardado 10
        minutos); sem nenhum app ligado, não pergunta nada."""
        casa = [{"id": "saude_da_casa", "titulo": "Saúde da casa", "sinal": "bom", "frase": "Nada pede atenção.", "nota": 100, "apps": [], "linhas": []}]
        visto, orig = [], S.relatorio.gerar_pdf
        dados = S.relatorio.dados_relatorio([], [], [])
        with mock.patch.object(S, "relatorio_rondas_dados", return_value=dados), mock.patch.object(S, "casa_graficos", return_value={"graficos": casa, "em": ""}) as cg, \
                mock.patch.object(S.APPS, "lista", return_value=[{"app": "gerencia", "nome": "GerencIA"}]), \
                mock.patch.object(S.relatorio, "gerar_pdf", side_effect=lambda d, **k: (visto.append(d), orig(d, **k))[1]):
            st, corpo = pedir(self.url + "/api/relatorio.pdf?periodo=30d")
            self.assertEqual((st, corpo[:8]), (200, b"%PDF-1.4"))
            self.assertEqual(visto[-1]["casa"], casa)
            st, r = pedir(self.url + "/api/relatorio?periodo=30d")
            self.assertNotIn("casa", json.loads(r), "a tela lê os gráficos pela api/casa/graficos, como os Gráficos")
            self.assertEqual(cg.call_count, 1)
            with mock.patch.object(S.APPS, "lista", return_value=[]):
                pedir(self.url + "/api/relatorio.pdf")
            self.assertEqual((cg.call_count, visto[-1]["casa"]), (1, []), "sem apps, sem perguntar")

    def test_1_159_o_outro_periodo_do_relatorio(self):
        """1.159.0 (o dono: «filtros por data também precisam de um Outro»): o Outro do Período, com o De e o Até, na tela e no PDF;
        sem as duas datas, ou com elas ao contrário, a resposta diz o que falta, e nunca é o relatório de outro período."""
        hist = [{"ronda": "casa", "onde": o, "em": f"{d}T23:59:00", "pessoa": "Ana", "perguntas": 2}
                for o, d in (("Sala", "2026-03-10"), ("Cozinha", "2026-03-11"), ("Quarto", "2026-05-02"))]
        visto, orig = [], S.relatorio.gerar_pdf

        def le(q):
            st, corpo = pedir(self.url + "/api/relatorio" + q)
            return st, json.loads(corpo)

        with mock.patch.object(S, "historico_rondas", return_value=hist), mock.patch.object(S.APPS, "lista", return_value=[]), \
                mock.patch.object(S.relatorio, "gerar_pdf", side_effect=lambda d, **k: (visto.append(d), orig(d, **k))[1]):
            st, d = le("?periodo=outro&de=2026-03-01&ate=2026-03-11")
            self.assertEqual((st, d["resumo"]["feitas"], [x["onde"] for x in d["historico"]]), (200, 2, ["Cozinha", "Sala"]), "o dia do Até entra inteiro")
            self.assertEqual(d["periodo"], {"chave": "outro", "texto": "01/03/2026 a 11/03/2026", "de": "2026-03-01", "ate": "2026-03-11"})
            st, d = le("?periodo=tudo")
            self.assertEqual((st, d["resumo"]["feitas"], d["periodo"]["texto"], d["periodo"]["de"]), (200, 3, "Tudo", "2026-03-10"), "o Tudo começa na primeira ronda")
            st, corpo = pedir(self.url + "/api/relatorio.pdf?periodo=outro&de=2026-05-02&ate=2026-05-02&historico=0")
            self.assertEqual((st, corpo[:8]), (200, b"%PDF-1.4"))
            self.assertEqual((visto[-1]["periodo"]["texto"], visto[-1]["resumo"]["feitas"], visto[-1]["historico"]), ("02/05/2026", 1, []))
            falta, trocadas = {"erro": "Escolha o De e o Até do período."}, {"erro": "O De precisa ser antes do Até."}
            for q, erro in (("", falta), ("&de=2026-03-01", falta), ("&ate=2026-03-01", falta), ("&de=2026-02-30&ate=2026-03-01", falta),
                            ("&de=ontem&ate=hoje", falta), ("&de=2026-03-02&ate=2026-03-01", trocadas)):
                self.assertEqual(le("?periodo=outro" + q), (400, erro), q)
                self.assertEqual(le(".pdf?periodo=outro" + q), (400, erro), q)
            self.assertEqual(len(visto), 1, "nenhum PDF com o período errado")

    def test_fala_da_tela(self):
        """O microfone da conversa: o áudio (PCM de 16 kHz) vira texto pela fala para texto; a tela manda o texto depois."""
        st, r = pedir(self.url + "/api/estado")
        self.assertEqual({k: json.loads(r)["fala_tela"][k] for k in ("pronta", "nome")}, {"pronta": True, "nome": "Fala simulada (teste)"})
        st, r = pedir(self.url + "/api/fala", "POST", bytes(16000 * 2), {"Content-Type": "application/octet-stream"})
        self.assertEqual((st, json.loads(r)), (200, {"texto": "O que tem na agenda amanhã?"}))
        st, r = pedir(self.url + "/api/fala", "POST", bytes(800), {"Content-Type": "application/octet-stream"})
        self.assertEqual((st, json.loads(r)), (400, {"erro": "Não ouvi nada. Toque no microfone e fale."}))
        st, r = pedir(self.url + "/api/fala", "POST", bytes(S.fala.PCM_MAX + 2), {"Content-Type": "application/octet-stream"})
        self.assertEqual((st, json.loads(r)), (413, {"erro": "Fale até 2 minutos de cada vez."}))
        with mock.patch.object(S.FALA, "texto", side_effect=S.fala.ErroFala("Não entendi o áudio.")):
            st, r = pedir(self.url + "/api/fala", "POST", bytes(32000), {"Content-Type": "application/octet-stream"})
        self.assertEqual((st, json.loads(r)), (400, {"erro": "Não entendi o áudio."}))

    def test_conversa_pela_tela(self):
        self.configurar()
        cab = {"X-Remote-User-Id": "u-beto", "X-Remote-User-Display-Name": "Beto"}
        self.addCleanup(S._gravar_tela, "u-beto", [])
        st, r = pedir(self.url + "/api/conversa", cab=cab)
        self.assertEqual(json.loads(r), {"mensagens": [], "pessoa": "Beto", "ola": "Beto", "conversa": None, "ronda": {"ativa": None, "feitos": [], "ultimas": {}, "avisar_dias": 30, "ultimas_de": {}, "prazos": {"casa": 30}, "pulos": {}}})
        st, r = pedir(self.url + "/api/conversa", "POST", {"texto": "Quanto gastei?"}, cab)
        self.assertEqual((st, json.loads(r)["mensagens"][-1]["app"]), (200, "GerencIA"))
        st, r = pedir(self.url + "/api/conversa/limpar", "POST", {}, cab)
        self.assertEqual(json.loads(r), {"mensagens": []})
        self.assertEqual(S.conversa_tela("u-beto"), [])
        st, r = pedir(self.url + "/api/conversa", "POST", {"texto": ""}, cab)
        self.assertEqual((st, json.loads(r)["erro"]), (400, "Escreva uma mensagem."))
        # a lista de conversas: nova, abrir e apagar
        pedir(self.url + "/api/conversa", "POST", {"texto": "Primeira"}, cab)
        st, r = pedir(self.url + "/api/conversa/nova", "POST", {}, cab)
        self.assertEqual((st, json.loads(r)["mensagens"]), (200, []))
        pedir(self.url + "/api/conversa", "POST", {"texto": "Segunda"}, cab)
        st, r = pedir(self.url + "/api/conversas", cab=cab)
        lista = json.loads(r)["conversas"]
        self.assertEqual([(x["titulo"], x["aberta"]) for x in lista], [("Segunda", True), ("Primeira", False)])
        st, r = pedir(self.url + "/api/conversa/abrir", "POST", {"id": lista[1]["id"]}, cab)
        self.assertEqual(json.loads(r)["mensagens"][0]["texto"], "Primeira")
        st, r = pedir(self.url + "/api/conversa/apagar", "POST", {"id": lista[1]["id"]}, cab)
        self.assertEqual((json.loads(r)["mensagens"], [x["titulo"] for x in json.loads(r)["conversas"]]), ([], ["Segunda"]))
        st, r = pedir(self.url + "/api/conversa/abrir", "POST", {"id": "nao-existe"}, cab)
        self.assertEqual((st, json.loads(r)["erro"]), (400, "Essa conversa não existe mais."))
        # 1.59.0 (o dono: "botão de apagar todos")
        pedir(self.url + "/api/conversa/nova", "POST", {}, cab)
        pedir(self.url + "/api/conversa", "POST", {"texto": "Terceira"}, cab)
        st, r = pedir(self.url + "/api/conversa/apagar-todas", "POST", {}, cab)
        self.assertEqual((st, json.loads(r)["mensagens"], json.loads(r)["conversa"], json.loads(r)["conversas"]), (200, [], None, []))
        st, r = pedir(self.url + "/api/conversas", cab=cab)
        self.assertEqual(json.loads(r)["conversas"], [], "nenhuma ficou")
        self.addCleanup(lambda: os.path.exists(S.CONVERSAS_ARQ) and os.remove(S.CONVERSAS_ARQ))

    def test_corpo_grande_so_na_conversa(self):
        grande = b'{"texto": "' + b"x" * (1024 * 1024 + 10) + b'"}'
        self.assertEqual(pedir(self.url + "/api/config", "POST", grande)[0], 400)
        self.configurar()
        self.addCleanup(S._gravar_tela, "_", [])
        self.assertEqual(pedir(self.url + "/api/conversa", "POST", grande)[0], 200, "a conversa leva foto e PDF")

    def test_arquivos_da_tela(self):
        import gzip as _gzip, http.client, urllib.parse
        st, html = pedir(self.url + "/")
        self.assertEqual(st, 200)
        self.assertIn(b"<title>CorrerIA</title>", html)
        for arq in ("app.js", "styles.css", "icon.svg", "fonts/barlow-400.woff2"):
            self.assertEqual(pedir(self.url + "/" + arq)[0], 200, arq)
        for ruim in ("/../server.py", "/%2e%2e/server.py", "/nada.js"):
            self.assertEqual(pedir(self.url + ruim)[0], 404, ruim)
        u = urllib.parse.urlparse(self.url)
        c = http.client.HTTPConnection(u.hostname, u.port, timeout=5)
        c.request("GET", "/", headers={"Accept-Encoding": "gzip"})
        r = c.getresponse()
        raw = r.read()
        self.assertEqual(r.status, 200)
        self.assertEqual(r.getheader("Content-Encoding"), "gzip")
        self.assertEqual(r.getheader("Vary"), "Accept-Encoding")
        self.assertEqual(r.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(r.getheader("Referrer-Policy"), "same-origin")
        self.assertEqual(r.getheader("Cross-Origin-Resource-Policy"), "same-origin")
        self.assertIn("frame-ancestors 'self'", r.getheader("Content-Security-Policy") or "")
        self.assertIn("geolocation=()", r.getheader("Permissions-Policy") or "")
        self.assertIn(b"<title>CorrerIA</title>", _gzip.decompress(raw))
        etag = r.getheader("ETag")
        self.assertTrue(etag)
        c.request("GET", "/", headers={"If-None-Match": etag})
        r304 = c.getresponse()
        r304.read()
        self.assertEqual(r304.status, 304)
        # o 304 leva a mesma CSP: o navegador troca a guardada pela do 304, e sem os hashes os scripts da página não rodavam
        self.assertEqual(r304.getheader("Content-Security-Policy"), r.getheader("Content-Security-Policy"))
        c.close()

    def test_so_pelo_painel(self):
        self.assertEqual(S.PERMITIDOS, {"172.30.32.2"}, "só o endereço do painel do Home Assistant")
        with pelo_painel(S):
            self.assertEqual(pedir(self.url + "/api/estado")[0], 200)
        # 1.169.0: a própria máquina não entra. O Chrome virtual roda nela, e um site aberto nele mandava pedidos como se fosse o painel
        antes = S.ler_config()
        with mock.patch.object(S, "DEV", False):
            for m, rota, corpo in (("GET", "/", None), ("GET", "/api/estado", None), ("POST", "/api/config", {"planilhas_on": True}), ("POST", "/api/conversa", {"texto": "destranca a porta da frente"})):
                self.assertEqual(pedir(self.url + rota, m, corpo)[0], 403, rota)
        self.assertEqual(S.ler_config(), antes)


# ---------------------------------------------------------------------------------------------------------------
class TestCasosRaros(Base):
    """O que quase nunca acontece, mas tem de dar certo: respostas quebradas, o app que saiu, o certificado estragado,
    o aviso no sino, o corpo que não chega inteiro, o registro no computador e o main()."""

    def setUp(self):
        super().setUp()
        self.tela = ThreadingHTTPServer(("127.0.0.1", 0), S.Tela)
        threading.Thread(target=self.tela.serve_forever, daemon=True).start()
        self.addCleanup(self.tela.server_close)
        self.addCleanup(self.tela.shutdown)
        self.url = f"http://127.0.0.1:{self.tela.server_address[1]}"
        self.hook = S.ServidorWebhook(("127.0.0.1", 0), S.Webhook)
        threading.Thread(target=self.hook.serve_forever, daemon=True).start()
        self.addCleanup(self.hook.server_close)
        self.addCleanup(self.hook.shutdown)
        self.url_hook = f"http://127.0.0.1:{self.hook.server_address[1]}"

    def cru(self, porta, cabecalho, corpo):
        """Um pedido que promete mais do que manda e fecha a escrita: a resposta chega mesmo assim."""
        import socket
        s = socket.create_connection(("127.0.0.1", porta), timeout=10)
        try:
            s.sendall(cabecalho.encode() + corpo)
            s.shutdown(socket.SHUT_WR)
            r = b""
            while True:
                b = s.recv(65536)
                if not b:
                    break
                r += b
        finally:
            s.close()
        return int(r.split(b" ", 2)[1]), r.split(b"\r\n\r\n", 1)[1]

    def test_cor_da_casa(self):
        with self.assertRaisesRegex(ValueError, "Cor desconhecida"):
            S.salvar_config({"cor": "amarelo-canario"})
        S.salvar_config({"cor": "turquesa", "cor_dia": False})
        c = S.ler_config()
        self.assertEqual((c["cor"], c["cor_dia"]), ("turquesa", False))
        S.salvar_config({"cor_dia": True})
        self.assertTrue(S.ler_config()["cor_dia"])

    def test_ia_para_conversar(self):
        """0.16.0: a IA que conversa é a escolhida (o entity_id na chamada) e o nome dela aparece no estado, no erro de cota
        (em português) e no Uso da IA. IAs inventadas: IA Azul e IA Verde."""
        estados = [{"entity_id": "ai_task.ia_verde", "attributes": {"friendly_name": "IA Verde"}},
                   {"entity_id": "ai_task.ia_azul", "attributes": {"friendly_name": "IA Azul"}}, {"entity_id": "person.ana", "attributes": {}}]
        ha = ServidorFalso({"/api/states": (200, estados), "/api/services/ai_task/generate_data": lambda h, c: (200, {"service_response": {"data": {"resposta": "ok"}}})})
        self.addCleanup(ha.fechar)
        S._ias_cache.update(t=0.0, v=None)
        self.addCleanup(lambda: S._ias_cache.update(t=0.0, v=None))
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            self.assertEqual(S.estado()["ias"], {"lista": [{"id": "ai_task.ia_azul", "nome": "IA Azul", "imagens": False}, {"id": "ai_task.ia_verde", "nome": "IA Verde", "imagens": False}],
                                                "escolhida": "", "pesquisa": "", "fotos": ""})
            self.assertEqual(S.nome_da_ia(), "", "a padrão, com duas: não dá para saber qual")
            S.chamar_ia("Pergunta")
            self.assertNotIn("entity_id", ha.pedidos[-1][3], "a padrão: sem entity_id")
            with self.assertRaisesRegex(ValueError, "IA desconhecida"):
                S.salvar_config({"ia_entidade": "light.sala"})
            S.salvar_config({"ia_entidade": "ai_task.ia_azul"})
            S.chamar_ia("Pergunta")
            self.assertEqual(ha.pedidos[-1][3], {"task_name": "CorrerIA", "instructions": "Pergunta", "entity_id": "ai_task.ia_azul", "structure": S.ESTRUTURA})
            self.assertEqual((S.estado()["ia"]["nome"], S.estado()["ias"]["escolhida"]), ("IA Azul", "ai_task.ia_azul"))
            ha.rotas["/api/services/ai_task/generate_data"] = (500, {"message": "Error generating content: 429 RESOURCE_EXHAUSTED. You exceeded your current quota."})
            with self.assertRaisesRegex(S.ia.ErroIA, r"^A IA chegou ao limite de uso por agora\. Tente de novo mais tarde\.$"):
                S.chamar_ia("x")
            self.assertEqual((S.estado()["ia"]["nome"], S.estado()["ia"]["erro"]), ("IA Azul", "A IA chegou ao limite de uso por agora. Tente de novo mais tarde."), "a tela diz qual IA")
            ult = S.USO.resumo()["ultimas"][0]
            self.assertEqual((ult["ia"], ult["resultado"]), ("IA Azul", "cota"), "o Uso da IA diz qual IA ficou sem cota")
            ha.rotas["/api/services/ai_task/generate_data"] = (500, {"message": "Pane na IA."})
            with self.assertRaisesRegex(S.ia.ErroIA, r"^A IA não respondeu\. Tente de novo\.$"):
                S.chamar_ia("x")
            self.assertEqual(S.USO.resumo()["ultimas"][0]["erro"], "Pane na IA.", "1.158.0: o que o provedor disse fica no Uso da IA")
            S.salvar_config({"ia_entidade": ""})
            self.assertIsNone(S.ESTADO["ia"], "trocar de IA esquece o que deu com a outra")
            ha.rotas["/api/services/ai_task/generate_data"] = (500, {"message": "quota exceeded"})
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA chegou ao limite de uso por agora"):
                S.chamar_ia("x")
            S._ias_cache.update(t=0.0, v=None)
            ha.rotas["/api/states"] = (200, estados[1:])
            self.assertEqual(S.nome_da_ia(), "IA Azul", "a padrão, com uma só: é ela")

    def test_whatsapp_liga_e_desliga(self):
        """0.17.0: o WhatsApp liga e desliga como o conector MCP: sem escolha, ligado se já está configurado; desligado,
        o CorrerIA não responde nem guarda as mensagens."""
        S.salvar_config({"numero_id": "", "token": ""})
        self.assertFalse(S.wa_ligado(S.ler_config()), "nada configurado: desligado")
        S.salvar_config({"numero_id": "109876543210", "token": "EAAtoken-de-teste-0000-1234"})
        self.assertTrue(S.wa_ligado(S.ler_config()), "já configurado (quem atualizou): continua ligado")
        self.assertIsNone(S.ler_config()["whatsapp"], "a escolha não foi gravada: vale a do configurado")
        S.salvar_config({"whatsapp": False})
        c = S.ler_config()
        self.assertFalse(S.wa_ligado(c))
        self.assertFalse(S.estado()["config"]["whatsapp"])
        antes = len(S.ler_conversas()["registro"])
        with mock.patch.object(S, "pessoa_do_numero", return_value={"id": "person.ana", "nome": "Ana"}), mock.patch.object(S, "conta") as conta:
            S.tratar({"id": "wamid.teste-desligado", "from": "5511999990001", "type": "text", "text": {"body": "oi"}}, "Ana", c)
            conta.assert_not_called()
        self.assertEqual(len(S.ler_conversas()["registro"]), antes, "desligado: nada guardado nem respondido")
        S.salvar_config({"whatsapp": True})
        self.assertTrue(S.wa_ligado(S.ler_config()))

    def test_ia_que_responde_estranho(self):
        ha = ServidorFalso({"/api/services/ai_task/generate_data": (500, "pane geral")})
        self.addCleanup(ha.fechar)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            with self.assertRaisesRegex(S.ia.ErroIA, "^A IA não respondeu") as e:
                S.chamar_ia("x")
            self.assertEqual(e.exception.tecnico, "O Home Assistant respondeu 500.")
        from tests.base import porta_livre
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", f"http://127.0.0.1:{porta_livre()}/api"):
            with self.assertRaisesRegex(S.ia.ErroIA, "^O Home Assistant não respondeu. Espere um pouco e tente de novo.$"):
                S.chamar_ia("x")
            self.assertRegex(S.USO.resumo()["ultimas"][0]["erro"], r"^Não consegui falar com o Home Assistant \(.+\)\.$", "o erro da rede, só no Uso da IA e no registro")
        self.assertFalse(S.estado()["ia"]["ok"])
        self.assertEqual(S.estado()["ia"]["erro"], "O Home Assistant não respondeu. Espere um pouco e tente de novo.")

    def test_o_sim_depois_que_o_app_saiu(self):
        texto, nomes = S.executar([{"ferramenta": "gerencia_lancar", "resumo": "Lançar Feira"}], {"id": "person.ana", "nome": "Ana"}, "WhatsApp")
        self.assertEqual((texto, nomes), ("- Não deu: Lançar Feira (o app não está mais ligado).", []))

    def test_texto_vazio_nao_responde(self):
        self.configurar()
        self.assertIsNone(S.responder_texto(None, ANA_WA, {"id": "person.ana", "nome": "Ana"}, "   "))
        self.assertEqual(self.registro(), [])
        self.assertEqual(self.meta.pedidos, [])

    def test_certificado_estragado_fica_em_http(self):
        ssl_dir = pasta_temp(self)
        for arq in ("fullchain.pem", "privkey.pem"):
            with open(os.path.join(ssl_dir, arq), "w") as f:
                f.write("isto não é um certificado")
        with mock.patch.object(S, "SSL_DIR", ssl_dir), mock.patch.object(S, "log") as log:
            hook = S.ServidorWebhook(("127.0.0.1", 0), S.Webhook)
            threading.Thread(target=hook.serve_forever, daemon=True).start()
            self.addCleanup(hook.server_close)
            self.addCleanup(hook.shutdown)
            self.assertEqual(pedir(f"http://127.0.0.1:{hook.server_address[1]}/webhook")[0], 403, "responde, em http")
            self.assertTrue(any("certificado inválido" in str(c) for c in log.call_args_list))

    def test_aviso_no_sino_do_home_assistant(self):
        ha = ServidorFalso({"/api/services/persistent_notification/create": (200, []), "/api/services/persistent_notification/dismiss": (200, [])})
        self.addCleanup(ha.fechar)
        cli = S.AUT.registrar({"client_name": "Claude", "redirect_uris": ["https://claude.ai/api/mcp/auth_callback"]})
        d = base64.urlsafe_b64encode(hashlib.sha256(b"v" * 43).digest()).rstrip(b"=").decode()
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "HA_API", ha.url + "/api"):
            p = S.AUT.pedir({"response_type": ["code"], "client_id": [cli["client_id"]], "redirect_uri": ["https://claude.ai/api/mcp/auth_callback"],
                             "code_challenge": [d], "code_challenge_method": ["S256"]}, "https://casa-exemplo.duckdns.org:8443")
            self.assertTrue(esperar(lambda: any(x[1].endswith("/create") for x in ha.pedidos)))
            criado = next(x for x in ha.pedidos if x[1].endswith("/create"))[3]
            self.assertEqual(criado["notification_id"], "correria_conectar")
            # 1.158.0: com o endereço de quem pede, o mesmo do painel
            self.assertEqual(criado["message"], f"Claude (claude.ai) quer se conectar aos apps. Código {p['codigo']}. "
                                                "Abra o CorrerIA para aprovar ou recusar.")
            st, e = pedir(self.url + "/api/mcp/decidir", "POST", {"id": p["id"], "aprovar": False})
            self.assertEqual(st, 200)
            self.assertTrue(esperar(lambda: any(x[1].endswith("/dismiss") for x in ha.pedidos)), "o aviso some do sino")
        with mock.patch.object(S, "log") as log:
            S._tentar(lambda: (_ for _ in ()).throw(OSError("fora do ar")))
        self.assertIn("fora do ar", str(log.call_args))
        S.avisar_pedido({"nome": "Claude", "codigo": "1234"})  # sem o Home Assistant: nada
        # a revisão: o nome vem de quem se registrou, sem login: sem as marcas do markdown (um link ou uma imagem no sino)
        with mock.patch.object(S, "TOKEN", "t"), mock.patch.object(S, "_tentar") as tentar, mock.patch.object(S.threading, "Thread") as fio:
            fio.side_effect = lambda target, daemon: mock.Mock(start=target)
            S.avisar_pedido({"nome": "![x](https://exemplo.invalid/a.png) [Aprovar](https://exemplo.invalid)", "codigo": "1234"})
            S.avisar_pedido({"nome": "[]()", "codigo": "5678"})
            # 1.158.0: um endereço sozinho também vira link no sino; e quem diz ser do claude.ai aparece com o endereço dele
            S.avisar_pedido({"nome": "Claude (claude.ai)", "host": "www.mal.exemplo.net", "codigo": "1234"})
            S.avisar_pedido({"nome": "Entre em HTTPS://mal.exemplo.net ou WWW.mal.exemplo.net", "host": "mal.exemplo.net", "codigo": "1234"})
            S.avisar_pedido({"nome": "mal.exemplo.net", "host": "mal.exemplo.net", "codigo": "1234"})
        msgs = [c.args[2]["message"] for c in tentar.call_args_list]
        self.assertEqual(msgs[0], "xhttps exemplo.invalid/a.png Aprovarhttps exemplo.invalid quer se conectar aos apps. Código 1234. "
                                  "Abra o CorrerIA para aprovar ou recusar.")
        self.assertTrue(msgs[1].startswith("Uma IA quer se conectar"))
        self.assertEqual([m.split(" quer se conectar")[0] for m in msgs[2:]],
                         ["Claude claude.ai (mal.exemplo.net)", "Entre em HTTPS mal.exemplo.net ou mal.exemplo.net (mal.exemplo.net)", "mal.exemplo.net"])

    def test_desconectar_o_que_nao_existe_e_erro_inesperado(self):
        st, r = pedir(self.url + "/api/mcp/desconectar", "POST", {"id": "x-nada"})
        self.assertEqual(st, 400)
        # 1.158.0: a tela diz o que fazer, na leitura também (o servidor não respondia nada e a tela achava que era a rede); o
        # texto do programa vai para o Registro
        frase = {"erro": "Não consegui fazer isso agora. Tente de novo."}
        pane = RuntimeError("list index out of range")
        with mock.patch.object(S, "ler_conversas", side_effect=pane), mock.patch.object(S, "dados_estado", side_effect=pane), mock.patch.object(S, "log") as log:
            st, r = pedir(self.url + "/api/registro/limpar", "POST", {})
            self.assertEqual((st, json.loads(r)), (500, frase))
            st, r = pedir(self.url + "/api/dados")
        self.assertEqual((st, json.loads(r)), (500, frase))
        self.assertEqual([c.args[:2] for c in log.call_args_list], [("Erro", "/api/registro/limpar"), ("Erro", "/api/dados")])
        self.assertIn("list index out of range", str(log.call_args_list))

    def test_mcp_ligado_so_aceita_post(self):
        self.assertEqual(pedir(self.url_hook + "/mcp", "DELETE")[0], 404, "desligado: nem existe")
        S.salvar_config({"mcp": True})
        st, _ = pedir(self.url_hook + "/mcp")
        self.assertEqual(st, 405)
        self.assertEqual(pedir(self.url_hook + "/mcp", "DELETE")[0], 405)
        for corpo in (b"{quebrado", b"[1, 2]", json.dumps({"grant_type": "password"}).encode()):
            st, r = pedir(self.url_hook + "/token", "POST", corpo, {"Content-Type": "application/json"})
            self.assertEqual((st, json.loads(r)["error"]), (400, "unsupported_grant_type"), corpo)

    def test_conversa_antiga_sem_mensagens(self):
        self.assertEqual(S._tela_de({"tela": {"u-ana": ["texto solto", 3]}}, "u-ana"), {"atual": None, "lista": []})

    def test_corpo_que_nao_chega_inteiro(self):
        porta = self.tela.server_address[1]
        st, r = self.cru(porta, f"POST /api/config HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nContent-Length: {2 * 1024 * 1024}\r\n\r\n", b"{}")
        self.assertEqual((st, json.loads(r)), (400, {"erro": "Pedido grande demais."}))
        st, r = self.cru(porta, f"POST /api/fala HTTP/1.1\r\nHost: x\r\nContent-Type: application/octet-stream\r\nContent-Length: {S.fala.PCM_MAX + 10}\r\n\r\n", b"\0" * 10)
        self.assertEqual(st, 413)
        st, r = pedir(self.url + "/api/config", "POST", b"{quebrado")
        self.assertEqual((st, json.loads(r)), (400, {"erro": "Pedido inválido."}))

    def test_registro_dos_pedidos_no_computador(self):
        with mock.patch.object(S, "DEV", True), mock.patch.object(S, "LOG_HTTP", True), mock.patch.object(S, "log") as log:
            pedir(self.url + "/api/estado")
            pedir(self.url_hook + "/nada")
        txt = " ".join(str(c) for c in log.call_args_list)
        self.assertIn("/api/estado", txt)
        self.assertIn("Webhook:", txt)

    def test_main_sobe_os_dois_servidores(self):
        subidos = []

        class Falso:
            daemon_threads = False

            def __init__(self, endereco, handler):
                subidos.append((endereco, handler))

            def serve_forever(self):
                pass
        # a revisão: o main sobe a tela pelo _ServidorTela (1.107.10); sem trocar ele, o teste subia a porta de verdade e
        # ficava no serve_forever (os testes do GitHub paravam aqui até o tempo acabar)
        with mock.patch.object(S, "ServidorWebhook", Falso), mock.patch.object(S, "_ServidorTela", Falso), \
                mock.patch.object(S, "log") as log:
            S.main()
        self.assertEqual(subidos, [(("0.0.0.0", S.PORTA_WEBHOOK), S.Webhook), (("0.0.0.0", S.PORTA), S.Tela)])
        self.assertIn(f"CorrerIA {S.VERSAO}", str(log.call_args_list[-1]))


class TestGravarJuntos(Base):
    def test_duas_gravacoes_ao_mesmo_tempo(self):
        """1.88.1: o GitHub caiu no os.replace do config.json (o .tmp de nome só, trocado por outra gravação)."""
        erros = []

        def gravar(n):
            try:
                for i in range(20):
                    S.gravar_arquivo(S.CONFIG_ARQ, json.dumps({"n": n, "i": i}))
            except OSError as e:  # pragma: no cover - era o erro
                erros.append(e)
        fios = [threading.Thread(target=gravar, args=(n,)) for n in range(6)]
        for f in fios:
            f.start()
        for f in fios:
            f.join()
        self.assertEqual(erros, [])
        with open(S.CONFIG_ARQ, encoding="utf-8") as f:
            self.assertEqual(set(json.load(f)), {"n", "i"})
        pasta = os.path.dirname(S.CONFIG_ARQ)
        nome = os.path.basename(S.CONFIG_ARQ)  # só os dele: um fio de outro teste pode estar gravando outro arquivo agora
        self.assertEqual([x for x in os.listdir(pasta) if x.startswith(nome) and x.endswith(".tmp")], [], "nenhum temporário sobra")



if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------------------------------------------------------
class TestTunel(unittest.TestCase):
    """1.13.0: a porta do túnel da Cloudflare (o app Cloudflared): as mesmas rotas, em http e só na rede de casa; o
    endereço que o CorrerIA diz é https (o da Cloudflare); quem chamou vem no CF-Connecting-IP."""

    def setUp(self):
        S.FORA.update(em=None, ok=None, erro="", via="")
        S.TUNEL["em"] = None
        self.addCleanup(S.ligar_tunel, False)
        self.addCleanup(S.FORA.update, em=None, ok=None, erro="", via="")
        p = mock.patch.object(S, "PORTA_TUNEL", 0)  # uma porta livre
        p.start()
        self.addCleanup(p.stop)

    def url(self, caminho):
        return f"http://127.0.0.1:{S.SERVIDOR_TUNEL['s'].server_address[1]}{caminho}"

    def pedir(self, caminho, **cab):
        req = urllib.request.Request(self.url(caminho), headers=cab)
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read())

    def test_o_endereco_e_o_da_cloudflare(self):
        S.ligar_tunel(True)
        S.ligar_tunel(True)  # de novo: a mesma porta
        with mock.patch.object(S, "ler_config", return_value={**S.ler_config(), "mcp": True, "endereco": "https://casa-exemplo.duckdns.org:8443", "endereco_mcp": "https://correria.casa-exemplo.com.br"}):
            j = self.pedir("/.well-known/oauth-authorization-server", Host="correria.casa-exemplo.com.br", **{"CF-Connecting-IP": "8.8.8.8"})
            self.assertEqual(j["issuer"], "https://correria.casa-exemplo.com.br", "https, sem porta")
            self.assertEqual((S.FORA["via"], S.FORA["ok"]), ("tunel", True))
            self.assertIsNotNone(S.TUNEL["em"])
            for host in ("192.168.0.10:8444", "a1b2c3d4-correria:8444", "[::1]:8444", ""):
                with self.subTest(host=host):
                    j = self.pedir("/.well-known/oauth-authorization-server", Host=host)
                    self.assertEqual(j["issuer"], "https://correria.casa-exemplo.com.br", "um nome de dentro: o endereço público")
            w = S.estado()["webhook"]["tunel"]
            self.assertEqual((w["aberto"], w["porta"]), (True, 0))

    def test_1_158_o_limite_de_registros_e_de_quem_chamou(self):
        """CO-F10: pelo túnel, todos chegam do mesmo endereço da casa: o limite conta o que a Cloudflare diz."""
        S.AUT.registros.clear()
        self.addCleanup(S.AUT.registros.clear)
        self.addCleanup(remover, S.MCP_ARQ)
        S.ligar_tunel(True)

        def registrar(ip):
            req = urllib.request.Request(self.url("/registrar"), data=json.dumps({"redirect_uris": ["https://claude.ai/volta"]}).encode(),
                                         headers={"CF-Connecting-IP": ip, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, r.headers.get("Retry-After")
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.headers.get("Retry-After")
        with mock.patch.object(S, "ler_config", return_value={**S.ler_config(), "mcp": True}):
            self.assertEqual({registrar("203.0.113.7") for _ in range(10)}, {(201, None)})
            self.assertEqual(registrar("203.0.113.7"), (429, "60"))
            self.assertEqual(registrar("198.51.100.9"), (201, None), "outro endereço passa")

    def test_sem_o_cabecalho_da_cloudflare_nao_conta_de_fora(self):
        S.ligar_tunel(True)
        with mock.patch.object(S, "ler_config", return_value={**S.ler_config(), "mcp": True, "endereco": "https://casa-exemplo.duckdns.org:8443", "endereco_mcp": "https://correria.casa-exemplo.com.br"}):
            self.pedir("/.well-known/oauth-authorization-server", Host="correria.casa-exemplo.com.br")
            self.pedir("/.well-known/oauth-authorization-server", Host="correria.casa-exemplo.com.br", **{"CF-Connecting-IP": "192.168.0.7"})
        self.assertIsNone(S.TUNEL["em"], "de dentro de casa não é de fora")

    def test_a_hora_do_tunel_fica_no_disco(self):
        """1.143.0 (o dono: «O clpudfare está funcionando, preciso do duckdns?»): depois de uma atualização, a última
        conexão pelo túnel volta do /data (verde, com a hora), em vez do amarelo «Nada chegou pelo túnel»."""
        arq = os.path.join(S.DATA_DIR, "tunel.json")
        self.addCleanup(lambda: os.path.exists(arq) and os.remove(arq))
        self.addCleanup(S._TUNEL_DISCO.update, lido=False, gravado=0.0)
        S._TUNEL_DISCO.update(lido=False, gravado=0.0)
        S.anotar_fora("8.8.8.8", True, via="tunel")
        em = S.TUNEL["em"]
        self.assertEqual(json.load(open(arq, encoding="utf-8")), {"em": em})
        S.anotar_fora("8.8.4.4", True, via="tunel")  # de novo no mesmo minuto: não grava outra vez
        self.assertEqual(S._TUNEL_DISCO["gravado"] > 0, True)
        # o app reabre: a memória vazia, a hora vem do disco
        S.TUNEL["em"] = None
        S._TUNEL_DISCO.update(lido=False)
        self.assertEqual(S.tunel_em(), em)
        self.assertEqual(S.estado()["webhook"]["tunel"]["em"], em)
        # um arquivo estragado não conta
        with open(arq, "w", encoding="utf-8") as f:
            f.write('{"em": "<b>"}')
        S.TUNEL["em"] = None
        S._TUNEL_DISCO.update(lido=False)
        self.assertIsNone(S.tunel_em())

    def test_liga_e_desliga_pela_tela(self):
        with mock.patch.object(S, "gravar_config"), mock.patch.object(S, "ler_config", return_value=S.ler_config()):
            S.salvar_config({"tunel": True})
        self.assertIsNotNone(S.SERVIDOR_TUNEL["s"])
        S.ligar_tunel(False)
        self.assertIsNone(S.SERVIDOR_TUNEL["s"])
        S.ligar_tunel(False)  # já fechada: nada
        self.assertIsNone(S.SERVIDOR_TUNEL["s"])

    def test_a_porta_ocupada_nao_derruba(self):
        ocupada = socket.socket()
        ocupada.bind(("0.0.0.0", 0))
        ocupada.listen(1)
        self.addCleanup(ocupada.close)
        with mock.patch.object(S, "PORTA_TUNEL", ocupada.getsockname()[1]), mock.patch.object(S, "log") as log:
            S.ligar_tunel(True)
        self.assertIsNone(S.SERVIDOR_TUNEL["s"])
        self.assertIn("não consegui abrir a porta", " ".join(map(str, log.call_args.args)))

    def test_o_ip(self):
        self.assertTrue(S._e_ip("192.168.0.1") and S._e_ip("::1"))
        self.assertFalse(S._e_ip("correria.casa-exemplo.com.br"))


class TestSaudeDoEndereco(unittest.TestCase):
    """1.139.0: a saúde do endereço de fora: o app Duck DNS (parado, sem domínio, com outro), se o nome existe e se leva
    ao IP da casa na internet; conferida numa linha à parte, a cada 10 min; e o IP do Home Assistant para o Cloudflared."""

    def setUp(self):
        self.duck = {"result": "ok", "data": {"state": "started", "options": {"domains": ["casa-exemplo"], "token": "segredo-do-duck"}}}
        self.sup = ServidorFalso({"/addons/core_duckdns/info": lambda h, c: (200, self.duck),
                                  "/network/info": (200, {"data": {"interfaces": [{"primary": False, "ipv4": {"address": ["10.0.0.9/24"]}},
                                                                                  {"primary": True, "ipv4": {"address": ["fe80::1/64", "192.168.0.10/24"]}}]}})})
        self.fora = ServidorFalso({"/cdn-cgi/trace": (200, "fl=1\nip=203.0.113.7\nts=1")})
        self.addCleanup(self.sup.srv.shutdown)
        self.addCleanup(self.fora.srv.shutdown)
        for k, v in (("TOKEN", "t"), ("SUPERVISOR", self.sup.url), ("IP_DE_FORA", self.fora.url + "/cdn-cgi/trace")):
            p = mock.patch.object(S, k, v)
            p.start()
            self.addCleanup(p.stop)
        for d, v in ((S._saude, {}), (S._ip_ha, {"v": "", "ate": 0.0})):
            p = mock.patch.dict(d, v, clear=True)
            p.start()
            self.addCleanup(p.stop)
        self.dns = {"casa-exemplo.duckdns.org": ["203.0.113.7", "2001:db8::7"]}
        self.real = socket.getaddrinfo
        p = mock.patch.object(socket, "getaddrinfo", self.resolver)
        p.start()
        self.addCleanup(p.stop)

    def resolver(self, host, *a, **k):
        if host not in self.dns:
            return self.real(host, *a, **k)
        if self.dns[host] is None:
            raise socket.gaierror(socket.EAI_NONAME, "não achei")
        return [(socket.AF_INET6 if ":" in ip else socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in self.dns[host]]

    def test_tudo_certo_e_o_ip_de_outro(self):
        self.assertEqual(S.conferir_endereco("casa-exemplo.duckdns.org"), {"duck": "", "existe": True, "casa": "203.0.113.7", "leva": ""})
        self.assertEqual(self.sup.pedidos[-1][2].get("Authorization"), "Bearer t")
        self.dns["casa-exemplo.duckdns.org"] = ["198.51.100.4"]
        self.assertEqual(S.conferir_endereco("casa-exemplo.duckdns.org")["leva"], "198.51.100.4", "o Duck DNS parou com o IP de antes")
        self.dns["casa-exemplo.duckdns.org"] = ["192.168.0.10"]
        n = len(self.fora.pedidos)
        self.assertEqual(S.conferir_endereco("casa-exemplo.duckdns.org"), {"duck": "", "existe": True, "casa": "", "leva": ""}, "o DNS de casa responde o IP de dentro: não compara")
        self.assertEqual(len(self.fora.pedidos), n)
        self.dns["casa-exemplo.duckdns.org"] = None
        self.assertEqual(S.conferir_endereco("casa-exemplo.duckdns.org"), {"duck": "", "existe": False, "casa": "", "leva": ""})
        self.dns["correria.casa-exemplo.com.br"] = ["203.0.113.7"]
        n = len(self.sup.pedidos)
        self.assertEqual(S.conferir_endereco("correria.casa-exemplo.com.br")["duck"], "", "outro domínio: sem perguntar do Duck DNS")
        self.assertEqual(len(self.sup.pedidos), n)
        self.fora.rotas["/cdn-cgi/trace"] = (200, "ip=não")
        self.assertEqual(S.conferir_endereco("correria.casa-exemplo.com.br"), {"duck": "", "existe": True, "casa": "", "leva": ""})
        self.fora.rotas["/cdn-cgi/trace"] = (200, "fl=1")
        self.assertEqual(S.ip_de_fora(), "")
        with mock.patch.object(S, "IP_DE_FORA", "http://127.0.0.1:9/x"):
            self.assertEqual(S.conferir_endereco("correria.casa-exemplo.com.br")["casa"], "", "sem resposta: sem comparar")
        with mock.patch.object(socket, "getaddrinfo", side_effect=socket.gaierror(socket.EAI_AGAIN, "sem internet")):
            self.assertIsNone(S.conferir_endereco("correria.casa-exemplo.com.br")["existe"], "sem internet: sem dizer que não existe")
        with mock.patch.object(socket, "getaddrinfo", side_effect=OSError("x")):
            self.assertIsNone(S.conferir_endereco("correria.casa-exemplo.com.br")["existe"])

    def test_o_app_duck_dns(self):
        casos = [({"state": "stopped"}, "parado"), ({"state": "error"}, "parado"),
                 ({"state": "started", "options": {"domains": []}}, "sem_dominio"),
                 ({"state": "started", "options": {"domains": ["outra-casa.duckdns.org"]}}, "outro_dominio"),
                 ({"state": "started", "options": {"domains": ["CASA-EXEMPLO.duckdns.org "]}}, ""),
                 ({"state": "started"}, ""), ({"state": "unknown"}, "")]
        for data, esperado in casos:
            self.duck = {"data": data}
            self.assertEqual(S.duck_dns("casa-exemplo.duckdns.org"), esperado, data)
        self.sup.rotas["/addons/core_duckdns/info"] = (400, {"result": "error"})
        self.assertEqual(S.duck_dns("casa-exemplo.duckdns.org"), "", "não instalado")
        with mock.patch.object(S, "SUPERVISOR", "http://127.0.0.1:9"):
            self.assertEqual(S.duck_dns("casa-exemplo.duckdns.org"), "", "fora do ar")

    def test_sem_esperar_e_a_cada_10_min(self):
        self.assertIsNone(S.saude_endereco("casa-exemplo.duckdns.org"), "a primeira vai numa linha à parte")
        self.assertTrue(esperar(lambda: S._saude["casa-exemplo.duckdns.org"]["v"]))
        n = len(self.fora.pedidos)
        self.assertEqual(S.saude_endereco("casa-exemplo.duckdns.org")["casa"], "203.0.113.7")
        time.sleep(0.2)
        self.assertEqual(len(self.fora.pedidos), n, "guardada por 10 min")
        S._saude["casa-exemplo.duckdns.org"]["em"] -= S.SAUDE_SEG
        S.saude_endereco("casa-exemplo.duckdns.org")
        self.assertTrue(esperar(lambda: len(self.fora.pedidos) > n and not S._saude["casa-exemplo.duckdns.org"]["indo"]))
        S._saude["casa-exemplo.duckdns.org"]["indo"] = True
        with mock.patch.object(S, "conferir_endereco", side_effect=RuntimeError("x")):
            with self.assertRaises(RuntimeError):
                S._saude_rodar("casa-exemplo.duckdns.org")
        self.assertFalse(S._saude["casa-exemplo.duckdns.org"]["indo"], "o erro não deixa a conferência presa")
        with mock.patch.object(S, "TOKEN", None):
            self.assertIsNone(S.saude_endereco("casa-exemplo.duckdns.org"), "fora do Home Assistant: nada")
        self.assertIsNone(S.saude_endereco(""))

    def test_quais_enderecos(self):
        vistos = []
        with mock.patch.object(S, "saude_endereco", lambda h: vistos.append(h) or ({"h": h} if h != "vazio.com" else None)):
            c = {"whatsapp": True, "numero_id": "", "token": "", "mcp": True, "tunel": False,
                 "endereco": "https://casa-exemplo.duckdns.org:8443", "endereco_mcp": "https://casa-exemplo.duckdns.org"}
            self.assertEqual(S.saudes(c), {"casa-exemplo.duckdns.org": {"h": "casa-exemplo.duckdns.org"}})
            self.assertEqual(vistos, ["casa-exemplo.duckdns.org"], "o mesmo nome, uma vez")
            c.update(tunel=True, endereco_mcp="https://correria.casa-exemplo.com.br")
            self.assertEqual(list(S.saudes(c)), ["casa-exemplo.duckdns.org"], "o do túnel fica de fora")
            c.update(endereco="https://correria.casa-exemplo.com.br")
            self.assertEqual(S.saudes(c), {}, "o webhook pelo túnel também")
            c.update(tunel=False, whatsapp=False, mcp=False)
            self.assertEqual(S.saudes(c), {}, "desligados: nada")
            c.update(mcp=True, endereco_mcp="https://vazio.com")
            self.assertEqual(S.saudes(c), {}, "ainda sem conferência")
        self.assertEqual(S._host(""), "")
        self.assertEqual(S._host("https://[::1"), "")

    def test_o_ip_do_home_assistant(self):
        self.assertEqual(S.ip_ha(), "192.168.0.10")
        n = len(self.sup.pedidos)
        self.assertEqual(S.ip_ha(), "192.168.0.10")
        self.assertEqual(len(self.sup.pedidos), n, "guardado")
        with mock.patch.object(S, "TOKEN", None):
            self.assertEqual(S.ip_ha(), "")
        S._ip_ha["ate"] = 0.0
        with mock.patch.object(S, "SUPERVISOR", "http://127.0.0.1:9"):
            self.assertEqual(S.ip_ha(), "")
        self.assertGreater(S._ip_ha["ate"], time.time(), "sem resposta: tenta de novo em 10 min")


class TestCaminhoDeFora(unittest.TestCase):
    """1.11.0: o que ajuda a achar o que falta para chegar de fora (o Duck DNS, o roteador ou o certificado)."""

    def test_de_fora(self):
        for ip in ("8.8.8.8", "::ffff:8.8.8.8", "2001:4860:4860::8888"):
            self.assertTrue(S.de_fora(ip), ip)
        for ip in ("127.0.0.1", "192.168.0.2", "10.1.2.3", "100.64.1.1", "::1", "::ffff:192.168.1.1", "fe80::1%eth0", "nada", ""):
            self.assertFalse(S.de_fora(ip), ip)

    def test_motivo_tls(self):
        def erro(reason):
            e = ssl.SSLError(1, reason)
            e.reason = reason
            return e
        self.assertEqual(S.motivo_tls(erro("SSLV3_ALERT_CERTIFICATE_UNKNOWN")), "o aparelho recusou o certificado")
        self.assertEqual(S.motivo_tls(erro("TLSV1_ALERT_UNKNOWN_CA")), "o aparelho recusou o certificado")
        self.assertEqual(S.motivo_tls(erro("HTTP_REQUEST")), "chegou sem https")
        self.assertEqual(S.motivo_tls(erro("WRONG_VERSION_NUMBER")), "chegou sem https")
        self.assertEqual(S.motivo_tls(socket.timeout("timed out")), "demorou demais")
        self.assertEqual(S.motivo_tls(ConnectionResetError("reset")), "o https não fechou")

    def test_o_certificado_e_do_endereco(self):
        self.assertIs(S.certificado_confere("https://casa-exemplo.duckdns.org:8443", "casa-exemplo.duckdns.org"), True)
        self.assertIs(S.certificado_confere("https://Casa-Exemplo.duckdns.org", "casa-exemplo.duckdns.org"), True)
        self.assertIs(S.certificado_confere("https://casa-exemplo.duckdns.org", "outra-casa.duckdns.org"), False)
        self.assertIs(S.certificado_confere("https://casa-exemplo.duckdns.org", "*.duckdns.org"), True)
        self.assertIs(S.certificado_confere("https://x.casa-exemplo.duckdns.org", "*.duckdns.org"), False)
        self.assertIsNone(S.certificado_confere("", "casa-exemplo.duckdns.org"))
        self.assertIsNone(S.certificado_confere("https://casa-exemplo.duckdns.org", ""))

    def test_no_estado(self):
        from datetime import datetime, timezone
        vence = datetime(2027, 1, 1, tzinfo=timezone.utc)
        with mock.patch.object(S, "certificado", return_value=("/ssl/fullchain.pem", "/ssl/privkey.pem")), \
                mock.patch.object(S, "validade_certificado", return_value=(vence, "outra-casa.duckdns.org")), \
                mock.patch.object(S, "ler_config", return_value={**S.ler_config(), "endereco": "https://casa-exemplo.duckdns.org:8443"}):
            w = S.estado()["webhook"]
        self.assertEqual((w["cert_nome"], w["cert_vence"], w["cert_confere"]), ("outra-casa.duckdns.org", "2027-01-01T00:00:00+00:00", False))
        with mock.patch.object(S, "certificado", return_value=None):
            w = S.estado()["webhook"]
        self.assertEqual((w["cert_nome"], w["cert_vence"], w["cert_confere"]), ("", None, None))


class TestSensores(Base):
    """0.14.0: sensor.correria_certificado e binary_sensor.correria_whatsapp, com Sensores ligado."""

    def setUp(self):
        super().setUp()
        self.ha = ServidorFalso({f"/api/states/{e}": (200, {}) for e in S.SENSORES})
        self.addCleanup(self.ha.fechar)
        for alvo, valor in (("TOKEN", "t"), ("HA_API", self.ha.url + "/api")):
            p = mock.patch.object(S, alvo, valor)
            p.start()
            self.addCleanup(p.stop)
        S._sensores.update(sig=None, em=0.0, erro=False, conferido=0.0)
        S.ESTADO["conta_erro"] = ""
        self.ssl = pasta_temp(self)
        p = mock.patch.object(S, "SSL_DIR", self.ssl)
        p.start()
        self.addCleanup(p.stop)

    def enviados(self, metodo="POST"):
        return {p[1].split("/states/")[1]: p[3] for p in self.ha.pedidos if p[0] == metodo}

    def test_certificado_e_whatsapp(self):
        certificado(self.ssl)
        self.configurar(pessoas=False, app=False)
        S.salvar_config({"sensores": True})
        S.rodada_sensores()
        s = self.enviados()
        c = s["sensor.correria_certificado"]
        self.assertIn(c["state"], (1, 2), "o certificado de teste vale 2 dias")
        self.assertEqual((c["attributes"]["unit_of_measurement"], c["attributes"]["device_class"], c["attributes"]["arquivo"]), ("d", "duration", "fullchain.pem"))
        self.assertEqual(c["attributes"]["icon"], "mdi:certificate", "perto de vencer")
        self.assertTrue(c["attributes"]["vence"])
        w = s["binary_sensor.correria_whatsapp"]
        self.assertEqual((w["state"], w["attributes"]["nome"], w["attributes"]["respondendo"], w["attributes"]["erro"]), ("on", "CorrerIA Code", True, None))
        self.assertEqual(w["attributes"]["device_class"], "connectivity")
        self.assertNotIn("4000", json.dumps(w), "o número não vai para o sensor")
        n = len(self.ha.pedidos)
        S.rodada_sensores()
        self.assertEqual(len(self.ha.pedidos), n, "nada mudou: não manda de novo (e a Meta só a cada 30 minutos)")

    def test_token_vencido_desliga_o_whatsapp(self):
        self.configurar(pessoas=False, app=False)
        S.salvar_config({"sensores": True})
        self.meta.rotas[f"/{MetaFalsa.NUMERO_ID}"] = (401, {"error": {"code": 190, "message": "expirou"}})
        S.rodada_sensores()
        s = self.enviados()
        self.assertEqual(s["sensor.correria_certificado"]["state"], "unknown", "sem certificado em /ssl")
        w = s["binary_sensor.correria_whatsapp"]
        self.assertEqual(w["state"], "off")
        self.assertIn("token do WhatsApp venceu", w["attributes"]["erro"])

    def test_whatsapp_ligado_sem_configurar(self):
        S.salvar_config({"sensores": True, "whatsapp": True})
        S.rodada_sensores()
        w = self.enviados()["binary_sensor.correria_whatsapp"]
        self.assertEqual((w["state"], w["attributes"]["erro"]), ("off", "Falta configurar o WhatsApp."))

    def test_1_56_so_os_sensores_que_valem(self):
        """1.56.0 (o dono: "sensor de whats não pode aparecer aqui se a integração whats era desligada"): o do WhatsApp só
        com o WhatsApp ligado; o do certificado com o WhatsApp ou o conector MCP; o que deixa de valer sai do Home Assistant."""
        S.salvar_config({"sensores": True})
        S.rodada_sensores()
        self.assertEqual(self.enviados(), {}, "sem o WhatsApp e sem o conector, nenhum sensor")
        self.assertEqual(S.estado()["sensores"]["lista"], [])
        S.salvar_config({"mcp": True})
        S.rodada_sensores()
        self.assertEqual(set(self.enviados()), {"sensor.correria_certificado"}, "com o conector, só o do certificado")
        self.assertEqual(S.estado()["sensores"]["lista"], ["sensor.correria_certificado"])
        self.configurar(pessoas=False, app=False)
        S.salvar_config({"whatsapp": True})
        S.rodada_sensores()
        self.assertIn("binary_sensor.correria_whatsapp", self.enviados())
        self.assertEqual(S.estado()["sensores"]["lista"], ["sensor.correria_certificado", "binary_sensor.correria_whatsapp"])
        self.ha.pedidos.clear()
        S.salvar_config({"whatsapp": False})
        S.rodada_sensores()
        self.assertEqual(set(self.enviados("DELETE")), {"binary_sensor.correria_whatsapp"}, "desligado o WhatsApp, o sensor dele sai")
        self.assertNotIn("binary_sensor.correria_whatsapp", self.enviados())

    def test_desligado_tira_uma_vez(self):
        self.configurar(pessoas=False, app=False)
        S.rodada_sensores()
        self.assertEqual(set(self.enviados("DELETE")), set(S.SENSORES))
        n = len(self.ha.pedidos)
        S.rodada_sensores()
        self.assertEqual(len(self.ha.pedidos), n, "já tirados")
        S.salvar_config({"sensores": True})
        S.rodada_sensores()
        self.assertIn("binary_sensor.correria_whatsapp", self.enviados())
        self.assertTrue(S.estado()["sensores"]["ligado"])

    def test_ligar_e_desligar_pela_tela_na_hora(self):
        self.configurar(pessoas=False, app=False)
        S.salvar_config({"sensores": True})
        for _ in range(400):
            if len(self.enviados()) == 2:
                break
            time.sleep(0.05)
        self.assertEqual(len(self.enviados()), 2)
        S.salvar_config({"sensores": False})
        for _ in range(400):
            if len(self.enviados("DELETE")) == len(S.SENSORES):
                break
            time.sleep(0.05)
        self.assertEqual(set(self.enviados("DELETE")), set(S.SENSORES))

    def test_todos_os_sensores_valendo_na_primeira_vez(self):
        """1.125.3: com todos os sensores valendo logo na primeira volta, o «pub» não nascia e o log ficava com «Sensores:
        'pub'» a cada minuto."""
        S._sensores.pop("pub", None)
        with mock.patch.object(S, "estados_sensores", return_value={e: {"state": "on", "attributes": {}} for e in S.SENSORES}), \
                mock.patch.object(S, "ler_config", return_value={"sensores": True}), mock.patch.object(S, "log") as log:
            S.publicar_sensores(forcar=True)
        log.assert_not_called()
        self.assertEqual(S._sensores["pub"], set(S.SENSORES))
        self.assertEqual(set(self.enviados()), set(S.SENSORES))

    def test_1_138_sensores_da_casa(self):
        """1.138.0 (o dono, à revisão dos sensores: "pode seguir em todas sim"): o Hoje nos apps, a Saúde da casa, as rondas
        atrasadas e o Resumo do dia, com algum app ligado (o das rondas com as Rondas; o do resumo com o Resumo do dia)."""
        apps_ = [{"app": "resolvia", "nome": "ResolvIA"}, {"app": "gerencia", "nome": "GerencIA"}]
        hoje = {"resolvia": {"linhas": [{"texto": "Trocar o filtro", "detalhe": "atrasada há 2 dias", "tom": "atrasado"},
                                        {"texto": "Regar as plantas", "tom": "hoje"}, {"texto": "Pagar o IPTU"}], "total": 3},
                "gerencia": {"linhas": [{"texto": "Conta de luz", "detalhe": "vence hoje", "tom": "hoje"}], "total": 1},
                "correria:rondas": {"linhas": [{"texto": "não conta", "tom": "atrasado"}]}}
        casa = {"apps": [{"app": "resolvia", "nome": "ResolvIA", "itens": [
            {"titulo": "Atrasadas", "valor": 5, "unidade": "", "sinal": "ruim", "detalhe": ""},
            {"titulo": "Vencem hoje", "valor": 1, "unidade": "", "sinal": "neutro", "detalhe": ""}]}]}
        c = dict(S.ler_config(), resumo=True, ia_on=True)
        with mock.patch.object(S.APPS, "lista", return_value=apps_), mock.patch.object(S, "rondas_ligadas", return_value=True), \
                mock.patch.object(S, "quadro_apps", return_value=hoje), mock.patch.object(S, "quadro_casa", return_value=casa), \
                mock.patch.dict(S.ESTADO, {"rondas_atrasadas": [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Cozinha", "dias": 9, "prazo": 7}]}):
            validos = S.sensores_validos(c)
            self.assertEqual(validos[-4:], ["sensor.correria_hoje_nos_apps", "sensor.correria_saude_da_casa", "sensor.correria_rondas_atrasadas",
                                            "sensor.correria_resumo_do_dia"])
            S.gravar_arquivo(S.RESUMOS_ARQ, json.dumps({"dia": "2026-12-15", "em": "2026-12-15T08:00:00-03:00", "texto": "Bom dia, Ana."}))
            out = S.sensores_da_casa(c, validos)
        h = out["sensor.correria_hoje_nos_apps"]
        self.assertEqual((h["state"], h["attributes"]["atrasadas"], h["attributes"]["por_app"]), (3, 1, {"ResolvIA": 2, "GerencIA": 1}))
        self.assertEqual(h["attributes"]["itens"][0], {"app": "ResolvIA", "texto": "Trocar o filtro", "detalhe": "atrasada há 2 dias", "tom": "atrasado"})
        self.assertEqual((h["attributes"]["unit_of_measurement"], h["attributes"]["state_class"]), ("itens", "measurement"))
        s = out["sensor.correria_saude_da_casa"]
        self.assertEqual((s["state"], s["attributes"]["unit_of_measurement"], s["attributes"]["por_app"]), (50, "%", {"ResolvIA": 1}))
        self.assertEqual(s["attributes"]["piores"], [{"app": "ResolvIA", "titulo": "Atrasadas", "valor": "5"}])
        r = out["sensor.correria_rondas_atrasadas"]
        self.assertEqual((r["state"], r["attributes"]["itens"]), (1, [{"ronda": "Ronda da casa", "onde": "Cozinha", "dias": 9, "prazo": 7}]))
        d = out["sensor.correria_resumo_do_dia"]
        self.assertEqual((d["state"], d["attributes"]["texto"], d["attributes"]["device_class"]), ("2026-12-15T08:00:00-03:00", "Bom dia, Ana.", "timestamp"))
        with mock.patch.object(S.APPS, "lista", return_value=apps_), mock.patch.object(S, "rondas_ligadas", return_value=False), \
                mock.patch.object(S, "quadro_apps", return_value={}), mock.patch.object(S, "quadro_casa", return_value=None):
            validos = S.sensores_validos(dict(c, resumo=False))
            out = S.sensores_da_casa(c, validos)
        self.assertEqual(sorted(out), ["sensor.correria_hoje_nos_apps", "sensor.correria_saude_da_casa"], "sem as Rondas e sem o Resumo do dia")
        self.assertEqual((out["sensor.correria_hoje_nos_apps"]["state"], out["sensor.correria_saude_da_casa"]["state"]), (0, "unknown"))
        with mock.patch.object(S.APPS, "lista", return_value=[]):
            self.assertEqual(S.sensores_validos(dict(c, resumo=False)), [], "sem app ligado, nenhum da casa")

    def test_1_170_2_os_sensores_dizem_quem_nao_respondeu(self):
        """Com apps fechados, a saúde ia a 100 com «Nada pede atenção agora.», e o Hoje nos apps caía sem dizer por quê."""
        apps_ = [{"app": "resolvia", "nome": "ResolvIA"}, {"app": "gerencia", "nome": "GerencIA"}]
        bom = [{"app": "resolvia", "nome": "ResolvIA", "itens": [{"titulo": "Atrasadas", "valor": 0, "unidade": "", "sinal": "bom", "detalhe": ""}]}]
        ruim = [{"app": "resolvia", "nome": "ResolvIA", "itens": [{"titulo": "Atrasadas", "valor": 5, "unidade": "", "sinal": "ruim", "detalhe": ""}]}]
        falta = [{"app": "gerencia", "nome": "GerencIA", "porque": "O GerencIA não respondeu agora.", "mudo": True}]
        mudos, c = {"correria:mudos": {"gerencia": "GerencIA"}}, dict(S.ler_config(), resumo=False)
        casos = (({}, {"apps": bom, "faltam": []}, [], "Nada pede atenção agora."), (mudos, {"apps": bom, "faltam": falta}, ["GerencIA"], "O GerencIA não respondeu agora."),
                 (mudos, {"apps": ruim, "faltam": falta}, ["GerencIA"], "1 número pede atenção, no ResolvIA. O GerencIA não respondeu agora."),
                 (mudos, {"apps": [], "faltam": falta}, ["GerencIA"], "O GerencIA não respondeu agora."))
        for hoje, casa, quem, frase in casos:
            with self.subTest(frase=frase, casa=casa), mock.patch.object(S.APPS, "lista", return_value=apps_), mock.patch.object(S, "rondas_ligadas", return_value=False), \
                    mock.patch.object(S, "quadro_apps", return_value=hoje), mock.patch.object(S, "quadro_casa", return_value=casa):
                out = S.sensores_da_casa(c, S.sensores_validos(c))
                saude, h = out["sensor.correria_saude_da_casa"], out["sensor.correria_hoje_nos_apps"]
                self.assertEqual((saude["attributes"]["sem_resposta"], h["attributes"]["sem_resposta"]), (quem, quem))
                self.assertEqual(saude["attributes"]["frase"], frase)

    def test_1_138_volta_depois_do_reinicio(self):
        """1.138.0 (sensores.md, SE-VA2): a cada 5 minutos, um sensor sumido (o Home Assistant reiniciou) manda todos na hora."""
        S.salvar_config({"sensores": True})
        S._sensores.update(pub={"sensor.correria_certificado"}, visto=0.0)
        erro = S.urllib.error.HTTPError("u", 404, "Not Found", {}, None)
        with mock.patch.object(S, "ha_get", side_effect=erro) as get, mock.patch.object(S, "publicar_sensores") as pub:
            S.rodada_sensores(agora=1000.0)
            pub.assert_called_once_with(True)
            S.rodada_sensores(agora=1100.0)  # antes dos 5 minutos: nem pergunta
            self.assertEqual(get.call_count, 1)
            self.assertEqual(pub.call_args, mock.call(False))
        with mock.patch.object(S, "ha_get", return_value={}), mock.patch.object(S, "publicar_sensores") as pub:
            S.rodada_sensores(agora=1400.0)
            pub.assert_called_once_with(False)
        with mock.patch.object(S, "ha_get", side_effect=OSError("fora")), mock.patch.object(S, "publicar_sensores") as pub:
            S.rodada_sensores(agora=1800.0)
            pub.assert_called_once_with(False)

    def test_home_assistant_fora_avisa_uma_vez(self):
        S.salvar_config({"sensores": True, "mcp": True})
        with mock.patch.object(S, "HA_API", "http://127.0.0.1:9/api"), mock.patch.object(S, "log") as log:
            S.publicar_sensores()
            S.publicar_sensores()
            S.remover_sensores()
        # só o que é dos sensores: uma linha de fundo de outro teste também grava no registro enquanto este espera
        self.assertEqual(len([c for c in log.call_args_list if str(c.args[0]).startswith("Sensores")]), 1)
        self.assertIsNone(S._sensores["sig"])

    def test_sem_home_assistant_nada(self):
        with mock.patch.object(S, "TOKEN", None):
            S.salvar_config({"sensores": True})
            S.publicar_sensores()
            S.remover_sensores()
        self.assertEqual(self.ha.pedidos, [])

    def test_certificado_que_nao_abre(self):
        with open(os.path.join(self.ssl, "fullchain.pem"), "w") as f:
            f.write("lixo")
        self.assertEqual(S.validade_certificado(os.path.join(self.ssl, "fullchain.pem")), (None, ""))
