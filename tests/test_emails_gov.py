"""1.170.0: o emails_gov.py, com um Gmail de mentira. Tudo inventado: nenhum e-mail, conta ou órgão de verdade."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse
from datetime import datetime
from unittest import mock

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [AQUI, os.path.join(os.path.dirname(AQUI), "correria", "app")]
import emails_gov as E  # noqa: E402
import gov  # noqa: E402
from google_conta import ErroGoogle  # noqa: E402
from test_gov import PASSOU, msg  # noqa: E402

AGORA = datetime(2026, 12, 25, 10, 0).timestamp()
SEGREDO = "corpo-que-nao-pode-ficar"
IPVA = {"tipo": "conta", "titulo": "IPVA do carro", "resumo": "O IPVA de 2027 está pronto para pagar.", "valor": 830, "vencimento": "2027-01-15"}
TEXTO = f"O IPVA de 2027 custa R$ 830,00 e vence em 15/01/2027. {SEGREDO} https://golpe.com/pagar"


class ContaFalsa:
    """O pedir, o permite e o quem da google_conta.Conta. caixa: do mais velho para o mais novo, como chegaram."""

    def __init__(self):
        self.caixa, self.pedidos, self.cai, self.pode, self.dono = [], [], {}, True, "ana"

    def chega(self, mid, quando, etiquetas=("INBOX",), **k):
        self.caixa.append({**msg(**k), "id": mid, "internalDate": str(int(quando * 1000)), "labelIds": list(etiquetas)})

    def permite(self, escopo):
        assert escopo == E.LER
        return self.pode

    def quem(self):
        return self.dono

    def pedir(self, metodo, url):
        assert metodo == "GET", "só leitura"
        u = urllib.parse.urlparse(url)
        q = dict(urllib.parse.parse_qsl(u.query))
        mid = urllib.parse.unquote(u.path.rpartition("/messages")[2].strip("/"))
        self.pedidos.append(mid or q["q"])
        if mid in self.cai:
            raise self.cai[mid]
        if mid:
            m = next((x for x in self.caixa if x["id"] == mid), None)
            if not m:
                raise ErroGoogle("O Google recusou (404).", codigo=404)
            return m
        depois = int(q["q"].rpartition("after:")[2])
        ids = [{"id": x["id"]} for x in reversed(self.caixa) if int(x["internalDate"]) / 1000 >= depois]
        i = int(q.get("pageToken") or 0)
        return {"messages": ids[i:i + 100], **({"nextPageToken": str(i + 100)} if i + 100 < len(ids) else {})} if ids else {"resultSizeEstimate": 0}


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.arq, self.hora, self.escolhas = os.path.join(d.name, "estado.json"), AGORA, {}
        self.conta, self.chegou, self.ia_leu, self.ia_diz, self.registro = ContaFalsa(), [], [], IPVA, []
        self.e = self.novo()

    def novo(self):
        def ia(pedido):
            self.ia_leu.append(pedido)
            if isinstance(self.ia_diz, Exception):
                raise self.ia_diz
            return self.ia_diz
        return E.Emails(self.conta, self.arq, lambda: dict(self.escolhas), self.escolhas.update, ia, self.chegou.append, self.registro.append, lambda: self.hora)

    def ligar(self, **k):
        self.e.mudar({"on": True, **k})

    def passa(self, minutos):
        self.hora += minutos * 60

    def ipva(self, mid="m1", **k):
        self.passa(1)
        self.conta.chega(mid, self.hora, **{"assunto": "IPVA 2027", "puro": TEXTO, **k})
        self.passa(1)

    def lidos(self):
        return [p for p in self.conta.pedidos if "after:" not in p]


class ALeitura(Base):
    def test_desligado_nao_pede_nada(self):
        self.ipva()
        self.assertEqual(self.e.conferir(), 0)
        self.e.rodada()
        self.assertEqual(self.conta.pedidos, [])

    def test_o_que_chega_depois_de_ligar(self):
        self.ipva("antes")
        self.ligar()
        self.ipva("m1")
        self.ipva("m2", assunto="Aviso", puro="Sem valor nenhum.")
        self.assertEqual(self.e.conferir(), 2)
        self.assertEqual([i["id"] for i in self.chegou], ["m1", "m2"])  # do mais velho para o mais novo
        self.assertEqual([i["id"] for i in self.e.itens()], ["m2", "m1"])
        it = self.e.item("m1")
        self.assertEqual((it["tipo"], it["titulo"], it["valor"], it["vencimento"], it["de"], it["dia"]),
                         ("conta", "IPVA do carro", 830, "2027-01-15", "Órgão Exemplo (exemplo.gov.br)", "2026-12-25"))
        self.assertEqual(E.mensagem(it), "**IPVA do carro**\nÓrgão Exemplo (exemplo.gov.br), 25/12/2026\nO IPVA de 2027 está pronto para pagar.\n"
                                         "R$ 830,00, vence em 15/01/2027\nConfira no site ou no aplicativo do órgão.")
        self.assertEqual(E.aviso(it), ("IPVA do carro", "De Órgão Exemplo (exemplo.gov.br). R$ 830,00, vence em 15/01/2027."))

    def test_cada_um_e_lido_uma_vez(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        self.passa(60)
        self.novo().conferir()  # também depois de o app reiniciar
        self.assertEqual(self.lidos(), ["m1"])
        self.assertEqual((len(self.chegou), len(self.ia_leu)), (1, 1))

    def test_a_hora_marcada(self):
        self.ligar()
        self.assertTrue(self.e.na_hora())
        self.e.rodada()
        self.assertFalse(self.e.na_hora())
        self.passa(59)
        self.assertFalse(self.e.na_hora())
        self.passa(1)
        self.assertTrue(self.e.na_hora())
        self.e.rodada()
        self.hora -= 7200  # o relógio do computador voltou
        self.assertTrue(self.e.na_hora())

    def test_muitos_de_uma_vez(self):
        self.ligar()
        for n in range(130):
            self.ipva(f"m{n:03}")
        self.assertEqual(self.e.conferir(), E.POR_VEZ)
        self.assertTrue(self.e.na_hora())  # o resto não espera uma hora
        while self.e.na_hora():
            self.passa(1)
            self.e.rodada()
        self.assertEqual([i["id"] for i in self.chegou], [f"m{n:03}" for n in range(130)])
        self.assertEqual(len(self.lidos()), 130)

    def test_a_rede_cai_no_meio(self):
        self.ligar()
        for n in range(3):
            self.ipva(f"m{n}")
        self.conta.cai["m1"] = ErroGoogle("Não consegui falar com o Google agora.", depois=True)
        with self.assertRaises(ErroGoogle):
            self.e.conferir()
        self.assertEqual([i["id"] for i in self.chegou], ["m0"])
        self.assertEqual(self.e.publico()["erro"]["texto"], "Não consegui falar com o Google agora.")
        self.assertFalse(self.e.na_hora())
        for minutos in E.ESPERAS[:2]:  # cada vez espera mais
            self.passa(minutos - 1)
            self.assertFalse(self.e.na_hora())
            self.passa(1)
            self.assertTrue(self.e.na_hora())
            self.e.rodada()
        self.conta.cai.clear()
        self.passa(60)
        self.e.rodada()
        self.assertEqual([i["id"] for i in self.chegou], ["m0", "m1", "m2"])
        self.assertIsNone(self.e.publico()["erro"])

    def test_uma_recusa_espera_a_proxima_volta(self):
        self.ligar()
        self.ipva()
        self.conta.cai["m1"] = ErroGoogle("Falta ativar a API do Gmail.", link=("Ativar a API", "https://exemplo.com"), codigo=403)
        self.e.rodada()
        self.assertEqual(self.e.publico()["erro"]["link"], ["Ativar a API", "https://exemplo.com"])
        self.assertFalse(self.e.na_hora())
        self.passa(60)
        self.assertTrue(self.e.na_hora())

    def test_sem_a_permissao_do_gmail(self):
        self.conta.pode = False
        self.ligar()
        self.assertFalse(self.e.na_hora())
        with self.assertRaisesRegex(ErroGoogle, "Falta permitir o Gmail"):
            self.e.conferir()
        self.assertEqual((self.conta.pedidos, self.e.publico()["permitido"], self.e.publico()["erro"]["login"]), ([], False, True))

    def test_apagado_entre_a_procura_e_a_leitura(self):
        self.ligar()
        self.ipva()
        self.conta.cai["m1"] = ErroGoogle("O Google recusou (404).", codigo=404)
        self.assertEqual(self.e.conferir(), 0)
        self.e.conferir()
        self.assertEqual(self.lidos(), ["m1"])

    def test_o_que_a_propria_pessoa_mandou_fica_de_fora(self):
        self.ligar()
        self.ipva(etiquetas=("SENT",))
        self.assertEqual((self.e.conferir(), self.chegou), (0, []))

    def test_so_um_le_de_cada_vez(self):
        self.ligar()
        self.ipva()
        with self.e.lendo:
            self.assertEqual(self.e.conferir(), 0)
            self.assertTrue(self.e.publico()["lendo"])
        self.assertEqual(self.e.conferir(), 1)

    def test_a_tela_le_enquanto_o_app_grava(self):
        """O Windows nega a troca de um arquivo que outra parte do app está lendo: a leitura e a gravação esperam uma a outra."""
        self.ligar()
        fim, erros = threading.Event(), []

        def tela():
            while not fim.is_set():
                self.e.publico()
        leitores = [threading.Thread(target=tela) for _ in range(3)]
        for t in leitores:
            t.start()
        try:
            for _ in range(40):
                self.passa(1)
                try:
                    self.e.conferir()
                except OSError as e:
                    erros.append(type(e).__name__)
        finally:
            fim.set()
            for t in leitores:
                t.join(10)
        self.assertEqual(erros, [])

    def test_a_resposta_estranha_do_gmail(self):
        self.ligar()
        self.conta.pedir = lambda *a: {"messages": "nada", "nextPageToken": ""}
        self.assertEqual(self.e.conferir(), 0)


class QuemVale(Base):
    def test_o_que_nao_passou_vira_uma_linha_por_dia(self):
        falso = {"ar": PASSOU.replace("dmarc=pass", "dmarc=fail"), "assunto": "Multa: pague já"}
        self.ligar()
        self.ipva("f1", **falso)
        self.ipva("f2", **falso)
        self.e.conferir()
        self.assertEqual([E.mensagem(i) for i in self.chegou],
                         ["Um e-mail que se diz do governo não passou na conferência do Gmail. Não abra os links desse e-mail."])
        self.assertIsNone(E.aviso(self.chegou[0]))
        self.assertEqual((self.e.itens(), self.ia_leu), ([], []))
        with open(self.arq, encoding="utf-8") as f:
            self.assertNotIn("Multa", f.read())
        self.passa(1440)
        self.ipva("f3", **falso)
        self.e.conferir()
        self.assertEqual(len(self.chegou), 2)

    def test_o_falso_de_um_remetente_da_pessoa(self):
        self.ligar(remetente="pedagio.example.com")
        self.ipva(de="Pedágio <avisos@pedagio.example.com>", ar="mx.google.com; dmarc=fail header.from=pedagio.example.com")
        self.e.conferir()
        self.assertEqual(E.mensagem(self.chegou[0]), "Um e-mail que diz ser de pedagio.example.com não passou na conferência do Gmail. Não abra os links desse e-mail.")

    def test_um_remetente_novo_vale_dali_em_diante(self):
        do_pedagio = {"de": "Pedágio <avisos@pedagio.example.com>", "ar": "mx.google.com; dmarc=pass header.from=pedagio.example.com"}
        self.ligar()
        self.ipva("velho", **do_pedagio)
        self.e.mudar({"remetente": "pedagio.example.com"})
        self.ipva("novo", **do_pedagio)
        self.e.conferir()
        self.assertEqual([i["id"] for i in self.chegou], ["novo"])
        self.assertEqual(self.e.publico()["outros"], ["pedagio.example.com"])
        self.e.mudar({"remetente": "pedagio.example.com", "marca": False})
        self.ipva("depois", **do_pedagio)
        self.assertEqual(self.e.conferir(), 0)

    def test_ligar_de_novo_nao_traz_o_do_meio(self):
        self.ligar()
        self.e.conferir()
        self.e.mudar({"on": False})
        self.ipva("no meio")
        self.ligar()
        self.ipva("depois")
        self.e.conferir()
        self.assertEqual([i["id"] for i in self.chegou], ["depois"])

    def test_o_backup_de_quando_estava_ligado(self):
        """Ligar por um backup não passa pela chave: também vale dali em diante, sem trazer os do tempo desligado."""
        self.ligar()
        self.e.conferir()
        self.e.mudar({"on": False})
        self.ipva("no meio")
        self.escolhas["on"] = True
        self.passa(60)
        self.e.rodada()
        self.ipva("depois")
        self.passa(60)
        self.e.rodada()
        self.assertEqual([i["id"] for i in self.chegou], ["depois"])

    def test_outra_conta_do_google_recomeca(self):
        self.ligar()
        self.ipva("da ana")
        self.e.conferir()
        self.conta.dono = "beto"
        self.ipva("de antes")
        self.assertEqual(self.e.itens(), [])
        self.e.conferir()
        self.ipva("de agora")
        self.passa(60)
        self.e.conferir()
        self.assertEqual([i["id"] for i in self.chegou], ["da ana", "de agora"])

    def test_ligar_antes_de_entrar(self):
        self.conta.dono, self.conta.pode = "", False
        self.ligar()
        self.ipva()
        self.conta.dono, self.conta.pode = "ana", True
        self.assertEqual(self.e.conferir(), 1)


class AIa(Base):
    def test_sem_a_ia_vai_o_assunto(self):
        for diz in (None, "não entendi", {}, {"titulo": "", "resumo": ""}):
            with self.subTest(diz=diz):
                self.setUp()
                self.ia_diz = diz
                self.ligar()
                self.ipva()
                self.assertEqual(self.e.conferir(), 1)
                self.assertEqual(E.mensagem(self.chegou[0]), "**IPVA 2027**\nÓrgão Exemplo (exemplo.gov.br), 25/12/2026\nConfira no site ou no aplicativo do órgão.")
                self.assertEqual(E.aviso(self.chegou[0]), ("IPVA 2027", "De Órgão Exemplo (exemplo.gov.br)."))
                self.assertNotIn(SEGREDO, " ".join(self.registro))

    def test_a_ia_fora_do_ar_tenta_de_novo(self):
        """Sem a resposta dela, o valor e a data se perderiam: o e-mail espera, e só depois de três vezes vai com o assunto."""
        self.ia_diz = RuntimeError(SEGREDO)
        self.ligar()
        self.ipva()
        self.ipva("m2", assunto="Outro")
        for minutos in E.ESPERAS[:E.SEM_IA_DEPOIS]:
            with self.assertRaisesRegex(ErroGoogle, "A IA não respondeu agora. O CorrerIA tenta de novo sozinho."):
                self.e.conferir()
            self.assertEqual((self.chegou, self.e.publico()["erro"]["texto"]), ([], "A IA não respondeu agora. O CorrerIA tenta de novo sozinho."))
            self.assertFalse(self.e.na_hora())
            self.passa(minutos)
        self.e.rodada()
        self.assertEqual([(i["id"], i["titulo"], i["valor"]) for i in self.chegou], [("m1", "IPVA 2027", None), ("m2", "Outro", None)])
        self.assertIsNone(self.e.publico()["erro"])
        # a que falhou no Conferir agora, no meio da hora, também volta antes da hora marcada; voltou: o resumo inteiro
        self.passa(20)
        self.assertFalse(self.e.na_hora())
        self.ipva("m3")
        with self.assertRaises(ErroGoogle):
            self.e.conferir()
        self.ia_diz = IPVA
        self.passa(E.ESPERAS[0])
        self.e.rodada()
        self.assertEqual((self.chegou[-1]["id"], self.chegou[-1]["valor"]), ("m3", 830.0))
        self.assertNotIn(SEGREDO, " ".join(self.registro))

    def test_o_email_que_a_ia_nao_le_nao_segura_os_outros(self):
        self.ligar()
        self.ipva("m1", assunto="RUIM")
        self.ipva("m2")
        lidos = []
        self.e.ia = lambda pedido: lidos.append(1) or (IPVA if "RUIM" not in pedido else 1 / 0)
        self.e.rodada()
        self.assertEqual(([i["id"] for i in self.chegou], self.e.publico()["erro"]["texto"]), (["m2"], "A IA não respondeu agora. O CorrerIA tenta de novo sozinho."))
        for minutos in E.ESPERAS[:E.SEM_IA_DEPOIS]:
            self.passa(minutos)
            self.e.rodada()
        self.assertEqual([(i["id"], i["valor"]) for i in self.chegou], [("m2", 830.0), ("m1", None)])
        # ela fora do ar: dois seguidos, e a volta para
        lidos.clear()
        for m in ("m4", "m5", "m6"):
            self.ipva(m, assunto="RUIM")
        self.passa(60)
        self.e.rodada()
        self.assertEqual((len(lidos), len(self.chegou)), (2, 2))

    def test_o_corpo_que_nao_abre_vai_com_o_assunto(self):
        self.ligar()
        self.ipva()
        self.ia_diz = {}
        with mock.patch.object(gov, "texto", side_effect=ValueError(SEGREDO)):
            self.assertEqual(self.e.conferir(), 1)
        self.assertEqual((self.chegou[0]["titulo"], self.registro), ("IPVA 2027", ["E-mails do governo: o texto de um e-mail não abriu (ValueError)"]))

    def test_uma_recusa_depois_de_uma_falha_espera_a_proxima_volta(self):
        """Sem isso, cada minuto seria uma pergunta ao Google, que já disse não."""
        self.ligar()
        self.ipva()
        self.conta.cai["m1"] = ErroGoogle("Fora do ar.", depois=True)
        self.e.rodada()
        self.conta.cai["m1"] = ErroGoogle("O login do Google venceu.", login=True)
        self.passa(E.ESPERAS[0])
        self.e.rodada()
        self.assertEqual(self.e.publico()["erro"]["texto"], "O login do Google venceu.")
        self.passa(59)
        self.assertFalse(self.e.na_hora())
        self.passa(1)
        self.assertTrue(self.e.na_hora())

    def test_um_email_malfeito_nao_segura_os_outros(self):
        self.ligar()
        self.ipva("m1")
        self.ipva("m2", assunto="Estragado")
        self.ipva("m3")
        de_verdade = gov.assunto

        def assunto(m):
            if m["id"] == "m2":
                raise RecursionError(SEGREDO)
            return de_verdade(m)
        with mock.patch.object(gov, "assunto", assunto):
            self.assertEqual(self.e.conferir(), 2)
        self.assertEqual([i["id"] for i in self.chegou], ["m1", "m3"])
        self.assertEqual(self.registro, ["E-mails do governo: um e-mail não abriu (RecursionError)"])
        self.passa(60)
        self.assertEqual((self.e.conferir(), self.lidos()), (0, ["m1", "m2", "m3"]), "cada um uma vez")

    def test_de_quem(self):
        """O nome, cada um escreve o que quer: o domínio, que o Gmail conferiu, vai sempre junto."""
        for nome, endereco, certo in (("Detran", "x@detran.exemplo.gov.br", "Detran (detran.exemplo.gov.br)"), ("", "x@exemplo.gov.br", "x@exemplo.gov.br"),
                                      ("Receita Federal", "x@loja.com", "Receita Federal (loja.com)")):
            self.assertEqual(E.de_quem(nome, endereco), certo)

    def test_o_corpo_nunca_fica_guardado(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        with open(self.arq, encoding="utf-8") as f:
            guardado = f.read()
        for t in (guardado, json.dumps(self.e.publico()), " ".join(self.registro), json.dumps(self.chegou)):
            self.assertNotIn(SEGREDO, t)
            self.assertNotIn("golpe.com", t)
        self.assertIn(SEGREDO, self.ia_leu[0])
        self.assertNotIn("golpe.com", self.ia_leu[0])

    def test_os_sinais_de_fora_nao_viram_link_nem_titulo(self):
        self.ia_diz = {**IPVA, "titulo": "# [IPVA](/api/apagar) *já*", "resumo": "![x](/api/x) <b>Pague</b> `hoje`"}
        self.ligar()
        self.ipva(de='"[Clique](/api/x)" <avisos@exemplo.gov.br>')
        self.e.conferir()
        t = E.mensagem(self.chegou[0]).replace("**", "")
        for sinal in "[]<>*`#":
            self.assertNotIn(sinal, t)

    def test_o_prazo(self):
        self.ia_diz = {"tipo": "prazo", "titulo": "Recadastramento", "resumo": "Faça o recadastramento.", "valor": 0, "vencimento": "2027-01-15"}
        self.ligar()
        self.ipva()
        self.e.conferir()
        self.assertEqual(E.aviso(self.chegou[0]), ("Recadastramento", "De Órgão Exemplo (exemplo.gov.br). Até 15/01/2027."))
        self.assertIn("\nAté 15/01/2027\n", E.mensagem(self.chegou[0]))

    def test_sem_valor_nem_data_o_aviso_leva_o_resumo(self):
        self.ia_diz = {"tipo": "aviso", "titulo": "Vacina", "resumo": "O posto abre no sábado.", "valor": 0, "vencimento": ""}
        self.ligar()
        self.ipva(assunto="", puro="")
        self.e.conferir()
        self.assertEqual(E.aviso(self.chegou[0]), ("Vacina", "De Órgão Exemplo (exemplo.gov.br). O posto abre no sábado."))
        self.ia_diz = None
        self.ipva("m2", assunto="", puro="")
        self.e.conferir()
        self.assertEqual(self.chegou[1]["titulo"], "Sem assunto")


class OAviso(Base):
    def test_o_que_nao_saiu_vai_na_volta_seguinte(self):
        self.ligar()
        self.ipva()
        foi, self.e.chegou = self.e.chegou, lambda it: 1 / 0
        self.assertEqual(self.e.conferir(), 1)
        self.e.chegou = foi
        self.passa(60)
        self.e.conferir()
        self.passa(60)
        self.e.conferir()
        self.assertEqual([i["id"] for i in self.chegou], ["m1"])
        self.assertIn("ZeroDivisionError", self.registro[0])

    def test_o_que_nao_saiu_nao_espera_a_proxima_procura(self):
        self.ligar(minutos=10080)
        self.ipva()
        tentou, caiu = [], [True]

        def chegou(it):
            tentou.append((round((self.hora - AGORA) / 60), list(it.get("foram") or [])))
            it.setdefault("foram", []).append("person.ana")
            if caiu[0]:
                raise OSError("o Home Assistant reiniciando")
        self.e.chegou = chegou
        self.e.rodada()
        for _ in range(12):  # doze minutos: uma vez só, aos dez, e quem já recebeu está guardado
            self.passa(1)
            self.e.rodada()
        self.assertEqual(tentou, [(2, []), (12, ["person.ana"])])
        caiu[0] = False
        self.passa(10)
        self.e.rodada()
        self.passa(10)
        self.e.rodada()
        self.assertEqual((len(tentou), self.lidos(), self.e.estado()["itens"][0]["avisado"]), (3, ["m1"], True))

    def test_o_aviso_que_nunca_sai_para_de_tentar(self):
        self.ligar(minutos=10080)
        self.ipva()
        vezes = []
        self.e.chegou = lambda it: vezes.append(1) or 1 / 0
        for _ in range(300):
            self.e.rodada()
            self.passa(1)
        self.assertEqual(len(vezes), 13)  # duas horas, de 10 em 10 minutos
        self.e.mudar({"on": False})
        self.passa(10080)
        self.e.rodada()
        self.assertEqual(len(vezes), 13)

    def test_desligar_no_meio_nao_le_mais_nada(self):
        self.ligar()
        for mid in ("m0", "m1", "m2"):
            self.ipva(mid)
        self.e.ia = lambda pedido: self.e.mudar({"on": False}) and None
        self.assertEqual(self.e.conferir(), 0)
        self.assertEqual((self.lidos(), self.chegou, self.e.estado()["itens"]), (["m0"], [], []))

    def test_quantos_chegaram_na_ultima_procura(self):
        self.ligar()
        self.assertEqual(self.e.publico()["novos"], 0)
        with mock.patch.object(E, "POR_VEZ", 2):
            for n in range(5):
                self.ipva(f"m{n}")
            for esperado in (2, 4, 5):  # os que não couberam numa volta vão na seguinte, e a conta é uma só
                self.e.rodada()
                self.assertEqual(self.e.publico()["novos"], esperado)
                self.passa(1)
        self.passa(60)
        self.e.rodada()
        self.assertEqual(self.e.publico()["novos"], 0)

    def test_dispensar_e_desfazer(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        self.e.dispensar("m1")
        self.assertEqual(self.e.publico()["itens"], [])
        self.e.dispensar("m1", False)
        self.assertEqual(len(self.e.publico()["itens"]), 1)
        with self.assertRaisesRegex(ValueError, "não está mais guardado"):
            self.e.dispensar("outro")

    def test_o_que_nao_passou_na_tela_sem_a_conversa(self):
        """Com a IA desligada, o cartão dos Gráficos é o único lugar do alerta: sem o assunto, sem botão, e também se dispensa."""
        self.ligar()
        self.ipva(ar=PASSOU.replace("dmarc=pass", "dmarc=fail"), assunto="Multa vencida: pague hoje")
        self.e.conferir()
        self.assertEqual(self.e.publico()["itens"], [])
        (x,) = self.e.publico(falsos=True)["itens"]
        self.assertEqual((x["tipo"], x["titulo"], x["resumo"], x["de"], x["valor"], x["feito"]),
                         ("falso", "E-mail suspeito", "Um e-mail que se diz do governo não passou na conferência do Gmail. Não abra os links desse e-mail.", "", None, []))
        self.e.dispensar("m1")
        self.assertEqual(self.e.publico(falsos=True)["itens"], [])
        with self.assertRaisesRegex(ValueError, "não está mais guardado"):
            self.e.pedido("m1", "contas")

    def test_por_nas_contas_e_tirar(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        self.assertEqual(self.e.pedido("m1", "contas"), ("gerencia", "lancar", {
            "tipo": "despesa", "descricao": "IPVA do carro", "valor": 830, "pago": False, "data": "2027-01-15", "obs": "Do e-mail de Órgão Exemplo (exemplo.gov.br), 25/12/2026."}))
        self.assertTrue(self.e.fez("m1", "contas", "Lançado: IPVA do carro, R$ 830,00. id: l-123.\nAtenção: já havia um lançamento igual."))
        self.assertEqual(self.e.publico()["itens"][0]["feito"], ["contas"])
        self.assertEqual(self.e.pedido("m1", "contas"), ("gerencia", "apagar_lancamento", {"id": "l-123"}))  # o mesmo e-mail não vira duas contas
        self.assertFalse(self.e.fez("m1", "contas"))
        self.assertEqual(self.e.pedido("m1", "contas")[1], "lancar")

    def test_o_id_do_que_foi_posto(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        # o título vem do e-mail: um «id: …» nele não vale
        self.e.fez("m1", "contas", "Lançado: Multa id: l-alheio, pague · R$ 830,00 · 15/01/2027 · a pagar. id: l-certo\nAtenção: já havia um igual (id l-1).")
        self.assertEqual(self.e.pedido("m1", "contas")[2], {"id": "l-certo"})
        # o calendário que não dá um código ao evento usa o nome dele, com espaços
        self.e.fez("m1", "calendario", "Criado: 15/01/2027, dia todo: IPVA do carro. id: calendar.casa|IPVA do carro|2027-01-15")
        self.assertEqual(self.e.pedido("m1", "calendario")[2], {"id": "calendar.casa|IPVA do carro|2027-01-15"})

    def test_posto_sem_o_id_nao_vira_dois(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        for onde, resposta, frase in (("contas", "Lançado.", "Já está nas contas. Para tirar, apague o lançamento no GerencIA."),
                                      ("calendario", "Criado: IPVA. O id aparece em cronologia_agenda.", "Já está no calendário. Para tirar, apague o compromisso no CronologIA.")):
            self.assertFalse(self.e.fez("m1", onde, resposta))
            with self.assertRaises(ValueError) as err:
                self.e.pedido("m1", onde)
            self.assertEqual(str(err.exception), frase)
        self.assertEqual(self.e.publico()["itens"][0]["feito"], ["calendario", "contas"])

    def test_por_no_calendario_e_tirar(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        app, ferramenta, args = self.e.pedido("m1", "calendario")
        self.assertEqual((app, ferramenta, args["titulo"], args["data"]), ("cronologia", "criar_compromisso", "IPVA do carro", "2027-01-15"))
        self.assertEqual(args["notas"], "O IPVA de 2027 está pronto para pagar.\nDo e-mail de Órgão Exemplo (exemplo.gov.br), 25/12/2026.")
        self.e.fez("m1", "calendario", "Criado: 15/01/2027, IPVA do carro. id: casa/abc-1@x")
        self.assertEqual(self.e.pedido("m1", "calendario"), ("cronologia", "apagar_compromisso", {"id": "casa/abc-1@x"}))

    def test_sem_valor_ou_sem_data_nao_ha_o_que_por(self):
        self.ia_diz = None
        self.ligar()
        self.ipva()
        self.e.conferir()
        for onde, frase in (("contas", "não tem um valor"), ("calendario", "não tem uma data"), ("lixo", "Escolha")):
            with self.assertRaisesRegex(ValueError, frase):
                self.e.pedido("m1", onde)

    def test_a_conta_sem_vencimento_vai_para_hoje(self):
        self.ia_diz = {**IPVA, "vencimento": ""}
        self.ligar()
        self.ipva()
        self.e.conferir()
        self.assertEqual(self.e.pedido("m1", "contas")[2]["data"], "2026-12-25")

    def test_trinta_dias(self):
        self.ligar()
        self.ipva()
        self.e.conferir()
        self.passa(31 * 1440)
        self.assertEqual(self.e.itens(), [])
        self.passa(2 * 1440)
        self.e.conferir()
        self.assertEqual((self.e.estado()["itens"], self.e.estado()["vistos"]), ([], {}))
        self.assertEqual(self.lidos(), ["m1"])


class AsEscolhas(Base):
    def test_de_inicio(self):
        p = self.e.publico()
        self.assertEqual((p["on"], p["gov"], p["outros"], p["minutos"], p["recebe"], p["ultima"], p["erro"], p["itens"]), (False, True, [], 60, [], "", None, []))

    def test_o_que_a_pessoa_muda(self):
        self.ligar(minutos=180, recebe=["person.ana", "", 3])
        self.e.mudar({"remetente": "@Exemplo.com.br"})
        self.e.mudar({"remetente": "exemplo.com.br"})
        self.assertEqual(self.escolhas, {"on": True, "remetentes": ["gov.br", "exemplo.com.br"], "minutos": 180, "recebe": ["person.ana"]})
        for ruim, frase in (({"remetente": "gmail.com"}, "endereço inteiro"), ({"minutos": 5}, "15 minutos a 7 dias"), ({"minutos": "60"}, "15 minutos"),
                            ({"minutos": True}, "15 minutos")):
            with self.assertRaisesRegex(ValueError, frase):
                self.e.mudar(ruim)
        for n in range(10):
            self.e.mudar({"remetente": f"a{n}@exemplo.com"})
        with self.assertRaisesRegex(ValueError, "até 12"):
            self.e.mudar({"remetente": "mais@exemplo.com"})
        self.e.mudar({"recebe": "ana"})
        self.assertEqual(self.escolhas["recebe"], [])

    def test_sem_ninguem_marcado_nao_procura(self):
        self.ligar()
        self.e.mudar({"remetente": "gov.br", "marca": False})
        self.assertEqual((self.e.publico()["gov"], self.e.na_hora(), self.e.conferir(), self.conta.pedidos), (False, False, 0, []))

    def test_arquivos_estragados(self):
        self.escolhas.update(on="sim", remetentes=["com.br", 3, "gov.br", "gov.br"], minutos="x", recebe="ana")
        self.assertEqual(self.e.escolhas(), {"on": False, "remetentes": ["gov.br"], "minutos": 60, "recebe": []})
        for t in ("", "[]", '{"conta": "ana", "desde": [], "itens": [1, {"id": "x"}], "vistos": 3, "falhas": "x", "ultima": null}'):
            with open(self.arq, "w", encoding="utf-8") as f:
                f.write(t)
            self.assertEqual((self.e.estado()["itens"], self.e.estado()["desde"], self.e.publico()["ultima"]), ([], {}, ""))
        self.e.esquecer()
        self.e.esquecer()
        self.assertFalse(os.path.exists(self.arq))

    def test_os_numeros(self):
        self.assertEqual((E.reais(1234.5), E.dia_br("2027-01-15"), E.detalhe({"valor": 10})), ("R$ 1.234,50", "15/01/2027", "R$ 10,00"))
        self.assertEqual(gov.de_qual("a@b.gov.br", ["gov.br", "a@b.gov.br", "c.gov.br"]), ["gov.br", "a@b.gov.br"])


if __name__ == "__main__":
    unittest.main()
