"""1.166.0 (CO-R45): a ronda continua de onde parou depois de o app reiniciar, na tela e no WhatsApp. A que está em andamento
fica no ronda_agora.json, gravada no fim de cada passo; ao abrir, a parada há mais de 12 horas (2, no WhatsApp) sai sozinha.
Apps, cômodos e pessoas de mentira; a hora é sempre dita pelo teste."""
import io
import json
import os
import time
import unittest
import zipfile
from unittest import mock

from tests.base import remover
from tests.test_rondas import Base, S

CONFIG = os.path.join(os.path.dirname(__file__), "..", "correria", "config.yaml")
NUMERO = "5547999990001"
WA = "wa:" + S.whatsapp.canonico(NUMERO)
ANA = {"id": "person.ana", "nome": "Ana"}


class Reinicio(Base):
    def setUp(self):
        super().setUp()
        S.acabar_rondas()
        S.RONDAS_WA.clear()
        for limpa in (S.acabar_rondas, S.RONDAS_WA.clear, S.montar_rondas, lambda: os.path.exists(S.MINHAS_ARQ) and remover(S.MINHAS_ARQ)):
            self.addCleanup(limpa)
        self.casa()
        p = mock.patch.object(S, "responder_ia", return_value=("TOTAL: 5\nVocê tem 5 tarefas.", ["ResolvIA"], False))
        self.ia = p.start()
        self.addCleanup(p.stop)

    def guardado(self):
        return S.ler_json(S.RONDA_AGORA_ARQ)

    def reiniciar(self, horas=0.0):
        """O app fecha (a memória vai embora) e abre tantas horas depois do último passo."""
        S.RONDAS_ATIVAS.clear()
        S.voltar_rondas(time.time() + horas * 3600)

    def passo(self, acao="proxima", **mais):
        st, r = self.j("/api/ronda", {"acao": acao, **mais})
        self.assertEqual(st, 200, r)
        return r["ronda"]

    def comecar(self):
        return self.passo("iniciar", ronda="casa", onde="Sala")["ativa"]

    def ativa(self):
        return self.j("/api/rondas")[1]["ativa"]

    def test_continua_de_onde_parou_na_tela(self):
        self.comecar()
        antes = self.passo()["ativa"]
        self.assertEqual(antes["n"], 2)
        self.reiniciar(11.9)
        self.assertEqual(self.ativa(), antes, "a mesma etapa, do mesmo cômodo")
        n = len(self.j("/api/conversa")[1]["mensagens"])
        self.assertEqual(self.passo()["ativa"]["n"], 3, "a Próxima segue dali")
        self.assertEqual(len(self.j("/api/conversa")[1]["mensagens"]), n + 2, "na mesma conversa")

    def test_a_parada_ha_mais_de_doze_horas_sai(self):
        self.comecar()
        self.reiniciar(12.1)
        self.assertIsNone(self.ativa())
        self.assertFalse(os.path.exists(S.RONDA_AGORA_ARQ), "e o arquivo some com ela")

    def test_no_whatsapp_valem_as_duas_horas_dele(self):
        for horas, fica in ((1.9, True), (2.1, False)):
            S.ronda_whatsapp(NUMERO, ANA, "ronda da casa na cozinha")
            S.ronda_whatsapp(NUMERO, ANA, "próxima")
            self.reiniciar(horas)
            self.assertEqual(WA in S.RONDAS_ATIVAS, fica, horas)
            if fica:
                self.assertIn("(3 de ", S.ronda_whatsapp(NUMERO, ANA, "próxima")[0].splitlines()[0])

    def test_gravada_so_com_a_pergunta_ja_na_conversa(self):
        """O app fecha com a IA pensando: a ronda volta na etapa que a pessoa está lendo, e não numa que ela não viu."""
        self.comecar()
        no_meio = []
        self.ia.side_effect = lambda *a, **k: no_meio.append(self.guardado()["u-ana"]["i"]) or ("TOTAL: 1\nUm.", ["InventarIA"], False)
        self.passo()
        self.passo()
        self.assertTrue(no_meio, "uma das duas etapas pergunta à IA")
        self.assertLess(no_meio[-1], self.guardado()["u-ana"]["i"])
        self.assertEqual(self.guardado()["u-ana"]["i"], S.RONDAS_ATIVAS["u-ana"]["i"])

    def test_o_que_tira_a_ronda_do_arquivo(self):
        def terminar():
            for _ in range(60):
                if not self.passo()["ativa"]:
                    return
        ed = next(r for r in S.editor_rondas()["rondas"] if r["id"] == "casa")
        muda = {"acao": "salvar", "ronda": {"id": "casa", "nome": "Ronda da minha casa", "onde": True, "etapas": [{"de": e["de"], "id": e["id"]} for e in ed["etapas"]]}}
        for nome, faz in (("Sair", lambda: self.passo("sair")), ("a última etapa", terminar), ("Nova conversa", lambda: self.j("/api/conversa/nova", {})),
                          ("mudar uma ronda", lambda: self.j("/api/rondas/editor", muda)), ("Começar do zero", lambda: self.j("/api/dados/zerar", {"confirmar": True}))):
            self.comecar()
            self.assertIn("u-ana", self.guardado(), nome)
            with mock.patch.object(S.administra, "administra", return_value=True):
                faz()
            self.assertEqual(self.guardado(), {}, nome)
            self.reiniciar()
            self.assertIsNone(self.ativa(), nome)

    def test_a_de_uma_pessoa_nao_mexe_na_da_outra(self):
        self.comecar()
        S.ronda_whatsapp(NUMERO, ANA, "ronda de compras")
        self.assertEqual(set(self.guardado()), {"u-ana", WA})
        self.passo("sair")
        self.assertEqual(set(self.guardado()), {WA})

    def test_com_as_rondas_desligadas_nada_volta(self):
        self.comecar()
        S.salvar_config({"rondas_on": False})
        self.reiniciar()
        self.assertEqual((S.RONDAS_ATIVAS, self.guardado()), ({}, {}))

    def test_a_versao_nova_tirou_uma_etapa(self):
        """Ficam as que existem, e ela continua na mesma, ou na seguinte quando foi a de agora que saiu."""
        self.comecar()
        self.passo()
        d = self.guardado()
        etapas = d["u-ana"]["etapas"]
        self.assertEqual(d["u-ana"]["i"], 1)

        def voltar(novas, i):
            d["u-ana"].update(etapas=novas, i=i)
            with open(S.RONDA_AGORA_ARQ, "w", encoding="utf-8") as f:
                json.dump(d, f)
            self.reiniciar()
            r = S.RONDAS_ATIVAS.get("u-ana")
            return r and (r["etapas"][r["i"]], r["etapas"])
        self.assertEqual(voltar(["saiu", *etapas], 2), (etapas[1], etapas), "uma de antes saiu")
        self.assertEqual(voltar([etapas[0], "saiu", *etapas[1:]], 1), (etapas[1], etapas), "saiu a de agora")
        self.assertEqual(voltar([etapas[0], "saiu"], 1), (etapas[0], etapas[:1]), "saiu a última")
        self.assertIsNone(voltar(["saiu"], 0))
        d["u-ana"]["id"] = "ronda-que-nao-existe"
        self.assertIsNone(voltar(etapas, 0))

    def test_um_arquivo_que_nao_e_o_nosso(self):
        for texto in ("{", "[]", '{"u-ana": 1}', '{"u-ana": {"id": "casa"}}', '{"u-ana": {"id": "casa", "onde": "", "i": "a", "etapas": ["feita"], "opcoes": [], "em": 1}}'):
            with open(S.RONDA_AGORA_ARQ, "w", encoding="utf-8") as f:
                f.write(texto)
            self.reiniciar()
            self.assertEqual(S.RONDAS_ATIVAS, {}, texto)
            self.assertIsNotNone(self.comecar(), "e dá para começar outra")
            self.passo("sair")

    def test_o_disco_cheio_nao_para_a_ronda(self):
        ditos = []
        with mock.patch.object(S, "gravar_arquivo", side_effect=OSError(28, "No space left on device")), mock.patch.object(S, "log", lambda *a: ditos.append(" ".join(map(str, a)))):
            S.RONDAS_ATIVAS["u-ana"] = {"id": "casa", "onde": "Sala", "i": 0, "etapas": ["feita"], "opcoes": []}
            S.guardar_ronda("u-ana")
        self.assertIn("u-ana", S.RONDAS_ATIVAS)
        self.assertTrue(any("não consegui guardar" in d for d in ditos), ditos)

    def test_fora_do_exportar_e_dos_backups(self):
        self.comecar()
        self.assertNotIn("ronda_agora.json", zipfile.ZipFile(io.BytesIO(S.exportar_zip())).namelist())
        self.assertNotIn("ronda_agora.json", S.copias.ARQUIVOS)
        with open(CONFIG, encoding="utf-8") as f:
            fora = f.read().split("backup_exclude:")[1]
        self.assertIn('- "**/ronda_agora.json"', fora, "nem no backup do Home Assistant")

    def test_o_app_abre_e_elas_voltam(self):
        """O main() chama o voltar_rondas antes de atender: a primeira mensagem do WhatsApp já pode ser da ronda."""
        with open(S.__file__, encoding="utf-8") as f:
            corpo = f.read().split("def main(")[1]
        self.assertLess(corpo.index("voltar_rondas()"), corpo.index("ServidorWebhook("))


if __name__ == "__main__":
    unittest.main()
