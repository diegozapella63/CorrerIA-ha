"""1.166.0 (CO-R43, igual nos 8 apps): o Criar backup sozinho. Um por semana, na pasta share, com a mesma função do Criar backup;
não com a casa vazia, com um arquivo dos dados que não abre, sem espaço, nem dois ao mesmo tempo. A hora é sempre dita pelo
teste, e o espaço livre também (o importar_servidor troca o espaco_livre)."""
import io
import json
import os
import shutil
import threading
import unittest
import zipfile
from datetime import datetime, timedelta
from unittest import mock

from tests.base import remover
from tests.test_rondas import Base, S

HOJE = datetime(2026, 12, 25, 10, 0, 0)


class BackupSozinho(Base):
    def setUp(self):
        super().setUp()
        self.limpar()
        self.addCleanup(self.limpar)
        S.gravar_config({})
        S.salvar_config({"endereco": "https://casa-exemplo.duckdns.org:8443"})  # uma casa com algo guardado

    def limpar(self):
        shutil.rmtree(S.BACKUPS_DIR, True)
        for n in os.listdir(S.DATA_DIR):
            if n in S.copias.ARQUIVOS or ".ruim-" in n:
                remover(os.path.join(S.DATA_DIR, n))
        S.NAO_ABRIU.clear()

    def nomes(self):
        return [b["nome"] for b in S.copias.listar(S.BACKUPS_DIR)]

    def ter(self, *idades):
        """Backups com tantas horas em HOJE."""
        os.makedirs(S.BACKUPS_DIR, exist_ok=True)
        for h in idades:
            with open(os.path.join(S.BACKUPS_DIR, f"correria-{HOJE - timedelta(hours=h):%Y-%m-%d-%H%M%S}.zip"), "wb") as f:
                f.write(b"x")

    def rodar(self, quando=HOJE):
        return S.backup_sozinho(quando.timestamp())

    def test_sem_nenhum_cria_e_e_o_mesmo_do_botao(self):
        nome = self.rodar()
        self.assertEqual(self.nomes(), [nome])
        with open(os.path.join(S.BACKUPS_DIR, nome), "rb") as f:
            z = zipfile.ZipFile(io.BytesIO(f.read()))
        self.assertIn("casa-exemplo", json.loads(z.read("config.json"))["endereco"])

    def test_um_por_semana(self):
        self.ter(24 * 7 - 1)
        self.assertIsNone(self.rodar(), "o de menos de 7 dias vale")
        self.assertEqual(len(self.nomes()), 1)
        self.assertIsNotNone(self.rodar(HOJE + timedelta(hours=2)), "passou dos 7 dias")

    def test_ficam_os_dez_ultimos(self):
        self.ter(*(24 * 8 * n for n in range(1, 11)))
        velho = self.nomes()[-1]
        nome = self.rodar()
        self.assertEqual((len(self.nomes()), nome in self.nomes(), velho in self.nomes()), (S.copias.MAX_BACKUPS, True, False))

    def test_a_chave_desliga(self):
        self.assertTrue(S.estado()["backup_auto"], "ligado de início")
        S.salvar_config({"backup_auto": False})
        self.assertFalse(S.estado()["backup_auto"])
        self.assertIsNone(self.rodar())
        self.assertEqual(self.nomes(), [])
        S.salvar_config({"backup_auto": True})
        self.assertIsNotNone(self.rodar())
        with self.assertRaisesRegex(ValueError, "Ligado ou desligado"):
            S.salvar_config({"backup_auto": "sim"})

    def test_a_casa_vazia_nao_tem_o_que_guardar(self):
        self.limpar()
        self.assertTrue(S.casa_vazia())
        self.assertIsNone(self.rodar())
        S.gravar_config(S.ler_config())  # o app regrava as opções como vieram ao abrir: continua vazia
        self.assertTrue(S.casa_vazia())
        for arq, conteudo in (("rondas.json", {"historico": [{"ronda": "casa"}]}), ("mcp.json", {"conexoes": {"a": {"nome": "Claude"}}}),
                              ("conversas.json", {"registro": [{"tipo": "recebida"}]})):
            with open(os.path.join(S.DATA_DIR, arq), "w", encoding="utf-8") as f:
                json.dump(conteudo, f)
            self.assertFalse(S.casa_vazia(), arq)
            os.remove(os.path.join(S.DATA_DIR, arq))
        with open(os.path.join(S.DATA_DIR, "rondas.json"), "w", encoding="utf-8") as f:
            json.dump({"historico": [], "avisos": {}}, f)
        self.assertTrue(S.casa_vazia(), "um arquivo sem nada dentro")

    def test_com_um_arquivo_que_nao_abre_nada(self):
        """Um backup de agora empurraria para fora um dos bons."""
        with open(S.CONVERSAS_ARQ, "w", encoding="utf-8") as f:
            f.write('{"tela": ')
        self.addCleanup(S.NAO_ABRIU.clear)
        self.assertIsNone(self.rodar())
        self.assertEqual(self.nomes(), [])

    def test_a_pasta_que_nao_deixa_gravar(self):
        with mock.patch.object(S, "BACKUPS_DIR", os.path.join(S.CONFIG_ARQ, "backups")):  # embaixo de um arquivo: não dá para criar
            self.assertIsNone(self.rodar())
        ditos = []
        with mock.patch.object(S.copias, "guardar", side_effect=OSError(28, "No space left on device")), mock.patch.object(S, "log", lambda *a: ditos.append(" ".join(map(str, a)))):
            self.assertIsNone(self.rodar())
        self.assertTrue(any("não consegui criar o backup da semana" in d and "No space left" in d for d in ditos), ditos)

    def test_nunca_enche_o_disco(self):
        """Com menos de 2 GB livres na pasta share, o sozinho espera e diz no Registro; o botão continua valendo, e a aba Dados sabe."""
        ditos = []
        with mock.patch.object(S, "espaco_livre", return_value=1_999_999_999), mock.patch.object(S, "log", lambda *a: ditos.append(" ".join(map(str, a)))):
            self.assertIsNone(self.rodar())
            self.assertEqual((self.nomes(), ditos), ([], ["Dados: o backup da semana está parado: há menos de 2 GB livres na pasta share."]))
            self.assertIs(S.dados_estado()["sem_espaco"], True)
            nome = S.fazer_backup()
            self.assertEqual(self.nomes(), [nome], "o Criar backup, sim")
            self.assertIsNone(self.rodar(datetime.now()), "com um desta semana, nem olha o espaço")
            self.assertEqual(len(ditos), 1)
        shutil.rmtree(S.BACKUPS_DIR)
        with mock.patch.object(S, "espaco_livre", return_value=2_000_000_000):
            self.assertNotIn("sem_espaco", S.dados_estado(), "com espaço, a tela nem fica sabendo")
            self.assertIsNotNone(self.rodar(), "com 2 GB, cria")
        shutil.rmtree(S.BACKUPS_DIR)
        with mock.patch.object(S, "espaco_livre", side_effect=OSError("sem resposta")):
            self.assertIsNotNone(self.rodar(), "sem a resposta do sistema, vale que há espaço")
        with mock.patch.object(S.shutil, "disk_usage", return_value=mock.Mock(free=123)) as disco:
            self.assertEqual(S.ESPACO_DE_VERDADE(), 123)
        disco.assert_called_once_with(S.SHARE_DIR)

    def test_nunca_dois_ao_mesmo_tempo(self):
        """Com o Criar backup da tela no meio, o da semana fica para a hora seguinte."""
        entrou, sai = threading.Event(), threading.Event()

        def devagar(*a, **k):
            entrou.set()
            sai.wait(10)
            return "correria-2026-12-25-100000.zip"
        with mock.patch.object(S.copias, "guardar", side_effect=devagar) as guardar:
            t = threading.Thread(target=S.fazer_backup, daemon=True)
            t.start()
            self.assertTrue(entrou.wait(10))
            self.assertIsNone(self.rodar())
            sai.set()
            t.join(10)
            self.assertEqual(guardar.call_count, 1)

    def test_o_laco_chama_um_minuto_depois_de_abrir_e_de_hora_em_hora(self):
        class Fim(Exception):
            pass
        voltas, chamadas = [], []

        def dormir(_s):
            voltas.append(1)
            if len(voltas) == 63:
                raise Fim
        outras = ("rodada_sensores", "avisar_rondas", "avisar_resumo", "conferir_rondas", "conferir_modelos", "limpar_conversas_velhas")
        with mock.patch.multiple(S, **{n: mock.Mock() for n in outras}), mock.patch.object(S.time, "sleep", dormir), \
                mock.patch.object(S, "backup_sozinho", side_effect=lambda: chamadas.append(len(voltas)) or 1 / 0), mock.patch.object(S, "log"):
            with self.assertRaises(Fim):
                S.laco_sensores()
        self.assertEqual(chamadas, [1, 61], "e um erro dele não para o laço")

    def test_pela_conversa(self):
        """O que a tela faz, o CorrerIA também faz: a chave nas opções."""
        self.assertIs(json.loads(S.texto_opcoes())["backup_sozinho"], True)
        self.assertIn("backup", S.mudar_opcoes({"backup_sozinho": False}))
        self.assertIs(json.loads(S.texto_opcoes())["backup_sozinho"], False)
        self.assertIsNone(self.rodar())


if __name__ == "__main__":
    unittest.main()
