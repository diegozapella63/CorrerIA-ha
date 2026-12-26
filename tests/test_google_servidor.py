"""CorrerIA 1.169.0: a Conta do Google no servidor, contra o Google de mentira e os apps da casa inventada: o cartão pela tela, os
documentos com o Resumo do mês, as ferramentas da Conversa e do MCP (e o Só ver), o backup sem o login, o Começar do zero e o laço."""
import io
import json
import os
import unittest
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from unittest import mock

from tests import google_falso
from tests.google_falso import CID, EMAIL, SEGREDO, NoServidor, casa_de_exemplo
from tests.test_rondas import Base as RBase, S
import dados as copias  # noqa: E402
import mcp  # noqa: E402
import notebook  # noqa: E402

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
        for rota, corpo in (("escolher", {"chave": "tarefas", "on": True}), ("quando", {}), ("atualizar", {})):
            self.assertEqual(self.j("/api/google/" + rota, corpo), (400, {"erro": "As Listas em planilhas estão desligadas."}))
        for rota in ("cliente", "login", "concluir"):  # 1.170.0: o login serve também aos e-mails do governo
            self.assertEqual(self.j("/api/google/" + rota, {}), (400, {"erro": "Ligue antes as Listas em planilhas ou os E-mails do governo."}))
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

    def test_o_nome_de_um_bloco_com_a_metade_de_um_emoji(self):
        """O MemorIA corta um nome comprido, às vezes no meio de um emoji: os blocos aparecem e o documento sai."""
        self.os_apps(S)
        nome = "Festa da Ana \ud83c"
        self.casa["memoria"]["resumo"] = {"blocos": [{"id": "b1", "nome": nome, "folhas": 1}]}
        ler = self.casa["memoria"]["ler_bloco"]
        self.casa["memoria"]["ler_bloco"] = lambda a: dict(ler(a), nome=nome)
        self.entrar()
        st, r = self.j("/api/google/blocos")
        self.assertEqual((st, [b["nome"].strip() for b in r["blocos"]]), (200, ["Festa da Ana"]))
        st, r = self.j("/api/google/escolher", {"chave": "bloco:b1", "on": True, "nome": "Festa"})  # o nome que ficou guardado muda para o de agora
        self.assertEqual((st, r["google"]["blocos"][0]["nome"].strip(), r["google"]["blocos"][0]["erro"]), (200, "Festa da Ana", ""))
        self.assertIsNotNone(self.g.achar("Casa — Festa da Ana"))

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


    def test_o_mes_que_passou_vem_primeiro(self):
        """O indicadores diz como a casa está agora, com os meses à parte: o do resumo vem com o nome dele, e o mês pela metade não vem."""
        hoje = datetime.fromtimestamp(self.plan.agora())  # o dia da casa inventada, não o do computador
        a, m = notebook.mes_passado(hoje)
        mes, antes, agora = f"{a}-{m:02d}", f"{a - 1}-{m:02d}", hoje.strftime("%Y-%m")
        casa = casa_de_exemplo()
        casa["gerencia"]["indicadores"] = {"app": "gerencia", "em": "2026-12-25", "itens": [
            {"id": "saldo_previsto_mes", "titulo": "Fim do mês", "valor": 77.5, "unidade": "R$", "sinal": "bom", "detalhe": "ligar para (11) 98888-7777"}],
            "mensal": [{"mes": antes, "gasto_total": 900.0}, {"mes": mes, "gasto_total": 1020.0, "feito_esperado": None}, {"mes": agora, "gasto_total": 5.0}]}
        with mock.patch.object(google_falso, "casa_de_exemplo", lambda postos: casa):
            self.os_apps(S)
        self.entrar()
        self.j("/api/google/escolher", {"chave": "resumo", "on": True})
        html = next(x for x in self.g.arquivos.values() if x["name"].startswith("Casa — Resumo de "))["html"].split("<h2>GerencIA</h2>")[1].split("<h2>")[0]
        do_mes, resto = html.split(f"<h3>No dia {hoje:%d/%m/%Y}</h3>")
        # 1.170.1: em frases, com o nome e a unidade de cada número (antes, «gasto_total: 1020.0» e «feito_esperado: None»)
        self.assertEqual(do_mes, f"<h3>Em {notebook.MESES[m - 1]}</h3><ul><li>Gasto total: R$ 1.020</li></ul>")
        hoje, dos_meses = resto.split("<h3>Nos meses de antes</h3>")
        self.assertEqual(hoje, "<ul><li>Fim do mês: R$ 77,50<ul><li>ligar para •••</li></ul></li></ul>")
        self.assertEqual(dos_meses, f"<ul><li>{notebook.MESES[m - 1].capitalize()} de {a - 1} · Gasto total: R$ 900</li></ul>")
        self.assertNotRegex(html, r"R\$ 5\b")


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


class TestDeOutroSite(Base):
    def test_a_pagina_de_outro_site_nao_muda_nada(self):
        """O Chrome virtual alcança o painel pelo 127.0.0.1: o pedido que partiu de um site aberto nele é recusado."""
        def mandar(**cab):
            r = urllib.request.Request(self.url + "/api/config", json.dumps({"planilhas_on": True}).encode(), {"Content-Type": "text/plain", **cab})
            try:
                with urllib.request.urlopen(r, timeout=20) as x:
                    return x.status
            except urllib.error.HTTPError as e:
                self.assertEqual(json.load(e)["erro"], "Use o CorrerIA pelo painel do Home Assistant.")
                return e.code
        for de in ("cross-site", "same-site", "Cross-Site"):
            self.assertEqual(mandar(**{"Sec-Fetch-Site": de}), 403, de)
            self.assertFalse(S.ler_config()["planilhas_on"], de)
        for cab in ({"Sec-Fetch-Site": "same-origin"}, {}):  # a tela do app, e o navegador que não diz (sem https)
            S.salvar_config({"planilhas_on": False})
            self.assertEqual((mandar(**cab), S.ler_config()["planilhas_on"]), (200, True), cab)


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

    def test_as_listas_marcadas_no_backup_vao_na_hora(self):
        """Importar com a conta ligada: as listas que vieram marcadas vão agora, e não só no próximo horário (ou nunca, no «só quando eu pedir»)."""
        self.os_apps(S)
        self.entrar()
        self.j("/api/google/escolher", {"chave": "tarefas", "on": True})
        self.j("/api/google/quando", {"cada": 0})
        corpo = copias.montar_zip(S.DATA_DIR, "9.9.9", "2026-12-25T15:00:00-03:00")
        self.j("/api/google/escolher", {"chave": "tarefas", "on": False})
        self.j("/api/google/escolher", {"chave": "agenda", "on": True})
        self.g.arquivos.clear()
        S.trocar_dados(corpo, "importar")
        g = self.j("/api/estado")[1]["google"]
        self.assertEqual(([x["id"] for x in g["listas"] if x["on"]], [a["name"] for a in self.g.arquivos.values()]), (["tarefas"], ["Casa — Tarefas"]))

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
