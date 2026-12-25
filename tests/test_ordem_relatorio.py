"""1.166.0 (o dono: "RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS"): a ordem dos cartões do Relatório e os escondidos,
guardados à parte dos Gráficos, e o PDF na mesma ordem. E as Novidades da versão, no Sobre. Números e pessoas inventados."""
import json
import unittest
from datetime import datetime
from unittest import mock

from tests.test_rondas import Base, S
from tests.test_servidor import pedir
import relatorio

AGORA = datetime(2026, 12, 25, 10, 0)
CASA = [{"id": "saude_da_casa", "titulo": "Saúde da casa", "sinal": "ruim", "frase": "Uma coisa pede atenção.", "nota": 90, "apps": [{"nome": "GerencIA", "total": 5, "ruins": 1}],
         "linhas": [{"titulo": "Contas atrasadas", "nome": "GerencIA", "valor": "1"}]},
        {"id": "acaba_14_dias", "titulo": "O que acaba em 14 dias", "sinal": "neutro", "frase": "Uma coisa acaba.", "linhas": [{"titulo": "Arroz", "nome": "EconomIA", "valor": "em 2 dias"}]}]
SEMPRE = ["Rondas feitas", "Rondas atrasadas", "Por ronda", "Por cômodo", "Por pessoa", "Gráficos da casa", "Saúde da casa", "O que acaba em 14 dias", "Histórico"]


def dados(**mais):
    hist = [{"ronda": "casa", "onde": "Sala", "em": "2026-12-24T18:30:00", "pessoa": "Ana", "perguntas": 3},
            {"ronda": "semana", "onde": "", "em": "2026-12-23T19:00:00", "pessoa": "Beto", "perguntas": 2}]
    prazo = [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Quarto", "dias": 40, "prazo": 30, "atrasada": True}]
    d = relatorio.dados_relatorio(hist, [{"id": "casa", "nome": "Ronda da casa"}, {"id": "semana", "nome": "Ronda da semana"}], prazo, prazos={"casa": 30}, periodo="30d", agora=AGORA)
    return dict(d, casa=CASA, **mais)


def titulos(d, **k):
    """Os títulos das seções do PDF, na ordem em que saem."""
    ditos, orig = [], relatorio.pdf.Documento.texto
    with mock.patch.object(relatorio.pdf.Documento, "texto", lambda doc, x, y, s, *a, **kw: (ditos.append(s), orig(doc, x, y, s, *a, **kw))[1]):
        relatorio.gerar_pdf(d, agora=AGORA, **k)
    return [s if s in SEMPRE else "Histórico" for s in ditos if s in SEMPRE or s.startswith("Histórico (")], ditos


class NoPdf(unittest.TestCase):
    def test_em_ordem(self):
        ids = ["a", "b", "c", "d"]
        for ordem, sai in (([], ids), (["d", "a"], ["d", "b", "c", "a"]), (["c"], ["a", "b", "c", "d"]), (["d", "c", "b", "a"], ["d", "c", "b", "a"]),
                           (["x", "b"], ["a", "b", "c", "d"]), (["b", "a"], ["b", "a", "c", "d"]), (None, ids)):
            self.assertEqual(relatorio.em_ordem(ids, ordem), sai, ordem)

    def test_a_ordem_de_sempre(self):
        self.assertEqual(titulos(dados())[0], SEMPRE)

    def test_a_ordem_guardada_e_os_escondidos(self):
        ordem = ["historico", "casa:acaba_14_dias", "resumo", "pessoas", "casa:saude_da_casa", "rondas", "comodos", "atrasadas"]
        self.assertEqual(titulos(dados(), ordem=ordem)[0], ["Histórico", "Gráficos da casa", "O que acaba em 14 dias", "Rondas feitas", "Por pessoa",
                                                            "Gráficos da casa", "Saúde da casa", "Por ronda", "Por cômodo", "Rondas atrasadas"],
                         "os da casa que não ficam juntos têm, cada um, o título deles em cima")
        self.assertEqual(titulos(dados(), ocultos=["resumo", "casa:saude_da_casa", "atrasadas", "historico"])[0], ["Por ronda", "Por cômodo", "Por pessoa", "Gráficos da casa", "O que acaba em 14 dias"])
        self.assertEqual(titulos(dados(), ordem=["casa:que_nao_existe_mais"], ocultos=["casa:outro"])[0], SEMPRE, "um gráfico que saiu não atrapalha")

    def test_tudo_escondido(self):
        t, ditos = titulos(dados(), ocultos=[*relatorio.CARTOES, "casa:saude_da_casa", "casa:acaba_14_dias"])
        self.assertEqual((t, relatorio.SEM_CARTOES in ditos), ([], True))
        self.assertNotIn(relatorio.SEM_CARTOES, titulos(dados())[1])

    def test_sem_nada_no_periodo_os_numeros_continuam(self):
        d = dict(relatorio.dados_relatorio([], [], [], agora=AGORA), casa=[])
        self.assertEqual(titulos(d, ordem=["comodos", "resumo"])[0], ["Rondas feitas"])


class NoServidor(Base):
    def test_guardada_a_parte_dos_graficos(self):
        self.assertEqual(S.estado()["relatorio"], {"ordem": [], "ocultos": []}, "de início, a ordem de sempre")
        S.salvar_config({"relatorio_ordem": ["historico", "casa:saude_da_casa"], "relatorio_ocultos": ["comodos"]})
        self.assertEqual(S.estado()["relatorio"], {"ordem": ["historico", "casa:saude_da_casa"], "ocultos": ["comodos"]})
        self.assertEqual(S.estado()["graficos"], {"ordem": [], "ocultos": []}, "a dos Gráficos não muda junto")
        for ruim in ("resumo", ["resumo", "resumo"], ["hoje"], ["q:placar"], ["casa:"], [1], ["resumo"] * (S.MAX_CARTOES + 1)):
            for chave in ("relatorio_ordem", "relatorio_ocultos"):
                with self.assertRaisesRegex(ValueError, "Essa ordem dos cartões não vale", msg=ruim):
                    S.salvar_config({chave: ruim})
        S.gravar_config({**S.ler_config(), "relatorio_ordem": ["resumo", "x", 3, "resumo"]})
        self.assertEqual(S.ler_config()["relatorio_ordem"], ["resumo"], "do arquivo, só o que vale")
        S.salvar_config({"relatorio_ordem": [], "relatorio_ocultos": []})
        self.assertEqual(S.estado()["relatorio"], {"ordem": [], "ocultos": []}, "o Voltar à ordem de sempre")

    def test_o_pdf_baixado_segue_a_ordem_da_casa(self):
        S.salvar_config({"relatorio_ordem": ["historico", "resumo"], "relatorio_ocultos": ["pessoas"]})
        visto = {}
        with mock.patch.object(S.relatorio, "gerar_pdf", side_effect=lambda d, **k: visto.update(k) or b"%PDF-1.4"):
            st, r = self.cru("/api/relatorio.pdf?periodo=30d")
        self.assertEqual((st, r[:4]), (200, b"%PDF"))
        self.assertEqual((visto["ordem"], visto["ocultos"]), (["historico", "resumo"], ["pessoas"]))

    def cru(self, caminho):
        return pedir(self.url + caminho, "GET", None, self.CAB)

    def test_as_novidades(self):
        """A versão que está rodando e as cinco de antes, do CHANGELOG.md (a leitura dele é a do tests/test_novidades.py)."""
        st, r = self.j("/api/novidades")
        self.assertEqual(st, 200)
        self.assertEqual(r["versoes"][0]["versao"], S.VERSAO)
        self.assertEqual(len(r["versoes"]), 6)
        self.assertTrue(all(v["itens"] for v in r["versoes"]), json.dumps(r)[:200])


if __name__ == "__main__":
    unittest.main()
