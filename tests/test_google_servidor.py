"""CorrerIA 1.169.0: a Conta do Google no servidor, contra o Google de mentira e os apps da casa inventada: o cartão pela tela, os
documentos com o Resumo do mês, as ferramentas da Conversa e do MCP (e o Só ver), o backup sem o login, o Começar do zero e o laço."""
import io
import json
import os
import unittest
import zipfile
from unittest import mock

from tests.google_falso import CID, EMAIL, SEGREDO, NoServidor
from tests.test_rondas import Base as RBase, S
import dados as copias  # noqa: E402
import mcp  # noqa: E402

LISTAS = ["lancamentos", "investimentos", "itens", "compras", "tarefas", "agenda"]


class Base(NoServidor, RBase):
    def setUp(self):
        super().setUp()
        self.ligar_google(S)

    def entrar(self):
        self.assertEqual(self.j("/api/config", {"planilhas_on": True})[0], 200)
        self.assertEqual(self.j("/api/google/cliente", {"client_id": CID, "client_secret": SEGREDO})[0], 200)
        st, r = self.j("/api/google/login", {})
        self.assertEqual(st, 200)
        st, e = self.j("/api/google/concluir", {"endereco": self.g.consentir(r["url"])})
        self.assertEqual(st, 200, e)
        return e["google"]


class TestPelaTela(Base):
    def fora(self, ap):
        raise S.apps.SemResposta(f"O {ap['nome']} não respondeu.")

    def test_do_desligado_a_planilha_pronta(self):
        self.os_apps(S)
        g = self.j("/api/estado")[1]["google"]
        self.assertEqual((g["ligado"], g["conta"]["conectado"], g["conta"]["cliente"], [x["id"] for x in g["listas"]], g["memoria"]), (False, False, "", LISTAS, True))
        for rota, corpo in (("cliente", {}), ("login", {}), ("escolher", {"chave": "tarefas", "on": True}), ("atualizar", {})):
            self.assertEqual(self.j("/api/google/" + rota, corpo), (400, {"erro": "As Listas em planilhas estão desligadas."}))
        self.assertEqual(self.j("/api/google/blocos")[0], 400)
        g = self.entrar()
        self.assertEqual((g["conta"]["conectado"], g["conta"]["email"], g["conta"]["do_notebook"]), (True, "a…@exemplo.com", False))
        e = self.j("/api/google/escolher", {"chave": "lancamentos", "on": True})[1]
        u = e["google"]["listas"][0]
        self.assertEqual((u["on"], u["erro"], u["espera"]), (True, "", False))
        self.assertIn("/spreadsheets/d/arquivo-inventado-1/edit#gid=", u["abrir"])
        self.assertIn("Casa — Lançamentos", [a["name"] for a in self.g.arquivos.values()])
        for segredo in (SEGREDO, CID, EMAIL, self.g.refresh, self.g.acesso):
            self.assertNotIn(segredo, json.dumps(e))
        # os blocos do MemorIA, sem o arquivado
        self.assertEqual([b["nome"] for b in self.j("/api/google/blocos")[1]["blocos"]], ["Mercado", "Receitas da Carla <3"])
        g = self.j("/api/google/escolher", {"chave": "bloco:b1", "on": True, "nome": "Mercado"})[1]["google"]
        self.assertEqual((g["blocos"][0]["nome"], g["blocos"][0]["erro"]), ("Mercado", ""))
        g = self.j("/api/google/quando", {"cada": 10, "hora": "21:30"})[1]["google"]
        self.assertEqual((g["cada"], g["hora"], g["proxima"][11:]), (10, "21:30", "21:30"))
        n = len(self.g.pedidos_a(":batchUpdate"))
        self.j("/api/google/atualizar", {"chave": "lancamentos"})
        self.assertEqual(len(self.g.pedidos_a(":batchUpdate")), n + 1)
        self.j("/api/google/atualizar", {})
        self.assertEqual(len(self.g.pedidos_a(":batchUpdate")), n + 2)
        for rota, corpo, trecho in (("escolher", {"chave": "tarefas", "on": "sim"}, "Ligado ou desligado"), ("escolher", {"chave": "x", "on": True}, "Lista desconhecida"),
                                    ("quando", {"cada": 0.5}, "Escolha de 1 a 365"), ("concluir", {"endereco": "x"}, "Cole o endereço inteiro"), ("nada", {}, "Não achei")):
            st, r = self.j("/api/google/" + rota, corpo)
            self.assertEqual(st, 400)
            self.assertIn(trecho, r["erro"])
        self.assertEqual(self.j("/api/google/nada")[0], 400)
        g = self.j("/api/google/sair", {})[1]["google"]
        self.assertEqual((g["conta"]["conectado"], g["conta"]["email"], g["listas"][0]["on"]), (False, "", True))  # as escolhas ficam
        self.assertEqual(self.j("/api/google/esquecer", {})[1]["google"]["conta"]["cliente"], "")

    def test_sair_da_conta_com_a_chave_desligada(self):
        self.entrar()
        self.j("/api/config", {"planilhas_on": False})
        self.assertFalse(self.j("/api/google/sair", {})[1]["google"]["conta"]["conectado"])

    def test_o_id_do_gemini_notebook(self):
        with mock.patch.object(S.NB, "ler", return_value={"client_id": CID, "client_secret": SEGREDO}):
            self.j("/api/config", {"planilhas_on": True})
            g = self.j("/api/estado")[1]["google"]["conta"]
            self.assertEqual((g["do_notebook"], g["tem_notebook"], g["cliente"]), (True, True, "••••tado"))
            g = self.j("/api/google/outro", {"on": True})[1]["google"]["conta"]
            self.assertEqual((g["do_notebook"], g["tem_notebook"], g["cliente"]), (False, True, ""))
            self.assertTrue(self.j("/api/google/outro", {"on": False})[1]["google"]["conta"]["do_notebook"])

    def test_o_resumo_do_mes_num_documento(self):
        self.os_apps(S)
        self.entrar()
        self.j("/api/google/escolher", {"chave": "resumo", "on": True})
        d = next(a for a in self.g.arquivos.values() if a["name"].startswith("Casa — Resumo de "))
        self.assertRegex(d["html"], r"<h1>Casa — \w+ de \d{4}</h1><p>O resumo da casa pelo CorrerIA \(feito em \d\d/\d\d/\d{4}\)\.</p>")
        self.assertIn("<h2>GerencIA</h2>", d["html"])
        self.assertNotIn("Gemini Notebook todo dia 1", d["html"])
        self.assertNotIn("Sem resposta", d["html"])
        # o app que não respondeu é dito no documento (antes, só sumia dele)
        self.casa["gerencia"]["indicadores"] = (400, "Fazendo o backup.")
        S.APPS._ferr.clear()
        self.addCleanup(S.APPS._falhas.clear)
        ler = S.APPS._ler_ferramentas
        with mock.patch.object(S.APPS, "_ler_ferramentas", side_effect=lambda ap: ler(ap) if ap["app"] != "memoria" else self.fora(ap)):
            self.assertEqual(self.j("/api/google/atualizar", {"chave": "resumo"})[0], 200)
        self.assertIn("<li>Sem resposta: GerencIA, MemorIA</li>", d["html"])
        self.assertNotIn("<h2>GerencIA</h2>", d["html"])


class TestPelaIA(Base):
    def ferramenta(self, nome):
        return next((f for f in S.FERR.todas() if f["id"] == nome), None)

    def test_as_ferramentas_e_o_so_ver(self):
        self.os_apps(S)
        self.assertIsNone(self.ferramenta("correria_planilhas"))
        self.j("/api/config", {"planilhas_on": True})
        self.assertIsNotNone(self.ferramenta("correria_planilhas"))
        self.assertIsNone(self.ferramenta("correria_atualizar_planilha"))
        self.assertIn('"conectado": false', S.FERR.usar(self.ferramenta("correria_planilhas"), {}, {"nome": "Ana"}, "tela")[0])
        self.entrar()
        self.j("/api/google/escolher", {"chave": "tarefas", "on": True})
        ver, atualizar = self.ferramenta("correria_planilhas"), self.ferramenta("correria_atualizar_planilha")
        self.assertEqual((mcp.muda(ver), mcp.muda(atualizar)), (False, True))
        texto, falhou = S.FERR.usar(ver, {}, {"nome": "Ana"}, "tela")
        self.assertFalse(falhou)
        link = json.loads(texto)["arquivos"][0]["link"]
        texto, falhou = S.FERR.usar(atualizar, {"lista": "Tarefas"}, {"nome": "Ana"}, "tela")
        self.assertEqual((texto, falhou), (f"Tarefas: em dia, com 3 linhas. {link}", False))
        texto, falhou = S.FERR.usar(atualizar, {"lista": "Agenda"}, {"nome": "Ana"}, "tela")
        self.assertTrue(falhou)
        self.assertIn("As escolhidas: Tarefas.", texto)
        self.conta.sair()
        self.assertIsNone(self.ferramenta("correria_atualizar_planilha"))
        op = json.loads(S.texto_opcoes())
        self.assertEqual((op["listas_em_planilhas"], "a Conta do Google" in op["so_na_tela"]), (True, True))


class TestDados(Base):
    def test_o_backup_leva_as_escolhas_e_nunca_o_login(self):
        self.os_apps(S)
        self.entrar()
        self.j("/api/google/escolher", {"chave": "tarefas", "on": True})
        corpo = copias.montar_zip(S.DATA_DIR, "9.9.9", "2026-12-25T15:00:00-03:00")
        with zipfile.ZipFile(io.BytesIO(corpo)) as z:
            nomes = z.namelist()
            tudo = b"".join(z.read(n) for n in nomes).decode("utf-8", "replace")
        self.assertIn("planilhas.json", nomes)
        self.assertFalse({"google.json", "planilhas_estado.json"} & set(nomes))
        for segredo in (SEGREDO, CID, EMAIL, self.g.refresh, self.g.acesso, "arquivo-inventado-1"):
            self.assertNotIn(segredo, tudo)
        self.assertIn('"listas": ["tarefas"]', tudo)

    def test_o_comecar_do_zero_esquece_tudo_daqui(self):
        self.os_apps(S)
        self.entrar()
        self.j("/api/google/escolher", {"chave": "tarefas", "on": True})
        S.comecar_do_zero()
        g = self.j("/api/estado")[1]["google"]
        self.assertEqual((g["ligado"], g["conta"]["conectado"], g["conta"]["cliente"], [x["on"] for x in g["listas"]]), (False, False, "", [False] * 6))
        self.assertEqual(os.listdir(self.dir), [])
        self.assertEqual(len(self.g.arquivos), 1)  # no Drive, a planilha fica

    def test_as_escolhas_que_nao_abrem_recomecam(self):
        self.assertIn("planilhas.json", S.SO_CONTAS)
        self.assertEqual(S.DE_QUE["planilhas.json"], "das planilhas do Google")


class TestLaco(Base):
    def test_de_minuto_em_minuto(self):
        voltas = []
        with mock.patch.object(self.plan, "rodada", side_effect=[None, RuntimeError("caiu")]) as r, \
                mock.patch.object(S.time, "sleep", side_effect=lambda s: voltas.append(s) if len(voltas) < 1 else (_ for _ in ()).throw(StopIteration)):
            with self.assertRaises(StopIteration):
                S.laco_planilhas()
        self.assertEqual((voltas, r.call_count), ([60], 2))


if __name__ == "__main__":
    unittest.main()
