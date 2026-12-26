"""Configurações › Dados (1.29.0): o .zip com tudo de /data (o token, a chave secreta e as conversas inclusive, a pedido do
dono), o backup na pasta share, importar, as versões anteriores e o Começar do zero."""
import base64
import io
import json
import os
import shutil
import tempfile
import unittest
import zipfile
from unittest import mock

import urllib.request

from tests.base import diz_quem_administra
from tests.test_rondas import Base, S

D = S.copias


def gravar(pasta, nome, conteudo):
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, nome), "w", encoding="utf-8") as f:
        json.dump(conteudo, f)


class TestZip(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_monta_confere_aplica_e_zera(self):
        gravar(self.dir, "config.json", {"token": "segredo-inventado", "cor": "azul"})
        gravar(self.dir, "conversas.json", {"tela": {}})
        gravar(self.dir, "lembrancas.json", {"lista": [{"id": "a", "texto": "Creme é Higiene"}]})
        gravar(self.dir, "outro.json", {"x": 1})
        z = D.montar_zip(self.dir, "9.9.9", "2026-11-22T10:00:00-03:00")
        nomes = zipfile.ZipFile(io.BytesIO(z)).namelist()
        self.assertEqual(nomes, ["config.json", "conversas.json", "lembrancas.json", "correria.json"], "só o que é do app e existe")
        arquivos, man = D.ler_zip(z)
        self.assertEqual((man["app"], man["versao"], man["arquivos"]), ("correria", "9.9.9", ["config.json", "conversas.json", "lembrancas.json"]))
        self.assertEqual(json.loads(arquivos["config.json"])["token"], "segredo-inventado", "leva os segredos, a pedido do dono")
        # aplicar noutra pasta: grava o que veio e tira o que o backup não tem
        outra = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outra, True)
        gravar(outra, "rondas.json", {"historico": [1]})
        gravados = []
        D.aplicar(outra, arquivos, lambda c, t: (gravados.append(os.path.basename(c)), S.gravar_arquivo(c, t)))
        self.assertEqual((gravados, sorted(os.listdir(outra))), (["config.json", "conversas.json", "lembrancas.json"], ["config.json", "conversas.json", "lembrancas.json"]))
        D.zerar(outra)
        self.assertEqual(sorted(os.listdir(outra)), ["config.json", "lembrancas.json"], "o Começar do zero deixa as configurações (e as lembranças de antes, que o servidor leva para a memória de todos)")

    def test_o_que_nao_e_um_backup_e_recusado(self):
        def zipar(**arqs):
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                for n, t in arqs.items():
                    z.writestr(n.replace("_json", ".json"), t)
            return b.getvalue()
        man = json.dumps({"app": "correria"})
        for dados, erro in ((b"", "Escolha o arquivo do backup."), (b"isto nao e zip", "incompleto ou não é um backup"),
                            (zipar(config_json="{}"), "não é um backup do CorrerIA"),
                            (zipar(correria_json=json.dumps({"app": "gerencia"}), config_json="{}"), "não é um backup do CorrerIA"),
                            (zipar(correria_json="[1]", config_json="{}"), "não é um backup do CorrerIA"),
                            (zipar(correria_json=man, conversas_json="{}"), "incompleto ou não é um backup"),
                            (zipar(correria_json=man, config_json="[1, 2]"), "O arquivo está danificado. Exporte de novo e tente outra vez."),
                            (zipar(correria_json=man, config_json="{estragado"), "incompleto ou não é um backup")):
            with self.assertRaises(D.ErroDados) as cm:
                D.ler_zip(dados)
            self.assertIn(erro, str(cm.exception))
        with mock.patch.object(D, "MAX_ZIP", 10), self.assertRaisesRegex(D.ErroDados, "passa de 0 MB, o máximo para importar"):
            D.ler_zip(zipar(correria_json=man, config_json="{}"))
        with mock.patch.object(D, "MAX_ARQUIVO", 1), self.assertRaisesRegex(D.ErroDados, "Um arquivo do backup passa de"):
            D.ler_zip(zipar(correria_json=man, config_json="{}"))
        # 1.169.0: um .zip de poucos KB que abre em mais que isso, também no manifesto, é recusado sem abrir
        gordo = io.BytesIO()
        with zipfile.ZipFile(gordo, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(D.MANIFESTO, b" " * (D.MAX_ARQUIVO + 1))
        self.assertLess(len(gordo.getvalue()), 100_000)
        with mock.patch.object(zipfile.ZipFile, "read", side_effect=AssertionError("abriu")), self.assertRaisesRegex(D.ErroDados, "Um arquivo do backup passa de"):
            D.ler_zip(gordo.getvalue())
        arqs, _ = D.ler_zip(zipar(correria_json=man, config_json="{}", intruso_json="{}"))
        self.assertEqual(list(arqs), ["config.json"], "um arquivo que não é do app fica de fora")

    def test_guardar_listar_e_abrir(self):
        pasta = os.path.join(self.dir, "b")
        nomes = [D.guardar(pasta, b"zip%d" % i, 3, agora=1795000000 + i * 60, motivo="zero" if i == 4 else "") for i in range(5)]
        lista = D.listar(pasta)
        self.assertEqual([x["nome"] for x in lista], nomes[:0:-1], "ficam os 3 automáticos mais novos e a de antes, o mais novo primeiro")
        self.assertEqual((lista[0]["motivo"], lista[1]["motivo"], lista[0]["tamanho"]), ("antes de começar do zero", "", 4))
        self.assertRegex(lista[0]["em"], r"^2026-\d\d-\d\dT\d\d:\d\d:\d\d$")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(oct(os.stat(os.path.join(pasta, nomes[-1])).st_mode & 0o777), "0o600", "só do dono: leva o token e a chave")
        self.assertEqual(D.abrir(pasta, nomes[-1]), b"zip4")
        # a revisão: cada um grava no seu .tmp (dois ao mesmo tempo, no mesmo segundo, não se misturam)
        with mock.patch.object(D.os, "replace", wraps=os.replace) as troca:
            D.guardar(pasta, b"a", 3, agora=1795000000 + 4 * 60, motivo="zero")
            D.guardar(pasta, b"b", 3, agora=1795000000 + 4 * 60, motivo="zero")
        tmps = [c.args[0] for c in troca.call_args_list]
        self.assertNotEqual(tmps[0], tmps[1])
        self.assertTrue(all(t.endswith(".tmp") for t in tmps) and not any(n.endswith(".tmp") for n in os.listdir(pasta)))
        self.assertEqual(D.abrir(pasta, nomes[-1]), b"b")
        open(os.path.join(pasta, "estranho.zip"), "w").close()
        self.assertEqual(len(D.listar(pasta)), 4)
        for ruim in ("../config.json", "estranho.zip", nomes[0], ""):
            with self.assertRaisesRegex(D.ErroDados, "Não achei esse backup"):
                D.abrir(pasta, ruim)
        self.assertEqual(D.listar(os.path.join(self.dir, "nao-existe")), [])
        # a revisão completa de 9/12: as automáticas não tiram as de antes, e as de antes ficam nas 3 mais novas delas
        pasta = os.path.join(self.dir, "v")
        antes = [D.guardar(pasta, b"x", 3, agora=1795000000 + i, motivo=m) for i, m in enumerate(("zero", "importar", "restaurar", "zero"))]
        autos = [D.guardar(pasta, b"x", 3, agora=1795000100 + i) for i in range(5)]
        ficou = {x["nome"] for x in D.listar(pasta)}
        self.assertEqual(ficou, set(antes[1:]) | set(autos[2:]))
        self.assertRegex(D.nome_do_arquivo(), r"^correria-\d{4}-\d\d-\d\d-\d{6}\.zip$")


class TestPelaTela(Base):
    def get_cru(self, caminho):
        with urllib.request.urlopen(urllib.request.Request(self.url + caminho, headers=self.CAB), timeout=10) as r:
            return r.status, dict(r.headers), r.read()

    def setUp(self):
        super().setUp()
        for pasta in (S.BACKUPS_DIR, S.VERSOES_DIR):
            shutil.rmtree(pasta, True)
            self.addCleanup(shutil.rmtree, pasta, True)
        self.addCleanup(lambda: [os.remove(a) for a in (S.RONDAS_ARQ, S.MINHAS_ARQ) if os.path.exists(a)])
        self.addCleanup(S.montar_rondas)
        S.memoria_ia._GUARDADO.clear()
        self.addCleanup(S.memoria_ia._GUARDADO.clear)
        import time
        S._versao_auto["t"] = time.time()  # 1.54.0: nenhuma versão automática no meio do teste (o conjunto todo passa de 10 minutos)
        diz_quem_administra(self, S)

    def test_exportar_backup_importar_restaurar_e_zerar(self):
        S.salvar_config({"numero_id": "123456", "token": "token-inventado-1234", "segredo": "chave-inventada-5678"})
        S.lembrar("Creme é sempre Higiene")   # a Memória da IA é de todos os apps (na pasta share): não entra no arquivo daqui
        ronda = {"nome": "Garagem", "etapas": [{"de": "casa.item_novo"}]}
        S.editar_rondas({"acao": "salvar", "ronda": ronda})
        # exportar: o .zip para baixar, com tudo
        st, cab, corpo = self.get_cru("/api/dados/exportar")
        self.assertEqual((st, cab["Content-Type"]), (200, "application/zip"))
        self.assertRegex(cab["Content-Disposition"], r'^attachment; filename="correria-\d{4}-\d\d-\d\d-\d{6}\.zip"$')
        arquivos, man = D.ler_zip(corpo)
        self.assertEqual((man["versao"], json.loads(arquivos["config.json"])["token"]), (S.VERSAO, "token-inventado-1234"))
        self.assertNotIn("lembrancas.json", arquivos)
        self.assertIn("Garagem", arquivos["rondas_minhas.json"])
        # backup na pasta share
        self.assertEqual(self.j("/api/dados")[1], {"backups": [], "versoes": [], "ias_ficam": False})
        st, r = self.j("/api/dados/backup", {})
        self.assertEqual((st, len(r["backups"]), r["versoes"]), (200, 1, []))
        self.assertTrue(os.path.exists(os.path.join(S.BACKUPS_DIR, r["backups"][0]["nome"])))
        backup = r["backups"][0]["nome"]
        # muda os dados; restaurar volta e guarda uma versão do que havia
        S.editar_rondas({"acao": "salvar", "ronda": {"nome": "Oficina", "etapas": [{"de": "casa.item_novo"}]}})
        S.FOTOS["tela:x"] = {"em": 0, "anexo": {}}
        minhas = lambda: sorted(r["nome"] for r in S.ler_minhas()["rondas"].values())
        st, r = self.j("/api/dados/restaurar", {"origem": "backup", "nome": backup})
        self.assertEqual((st, len(r["versoes"]), r["versoes"][0]["motivo"]), (200, 1, "antes de restaurar"))
        self.assertEqual(minhas(), ["Garagem"])
        self.assertEqual(sorted(r["nome"] for r in S.rondas.RONDAS.values() if r.get("minha")), ["Garagem"], "as rondas valem na hora")
        self.assertEqual(S.FOTOS, {}, "o que estava na memória não vale mais")
        st, r = self.j("/api/dados/restaurar", {"origem": "versao", "nome": r["versoes"][0]["nome"]})
        self.assertEqual((st, minhas()), (200, ["Garagem", "Oficina"]), "a versão anterior volta ao que havia antes de restaurar")
        self.assertEqual(self.j("/api/dados/restaurar", {"origem": "backup", "nome": "../../config.json"}), (400, {"erro": "Não achei esse backup."}))
        # importar o arquivo exportado
        st, r = self.j("/api/dados/importar", {"zip": "data:application/zip;base64," + base64.b64encode(corpo).decode()})
        self.assertEqual((st, r["versoes"][0]["motivo"], minhas()), (200, "antes de importar", ["Garagem"]))
        self.assertEqual(S.ler_config()["token"], "token-inventado-1234")
        self.assertEqual(self.j("/api/dados/importar", {"zip": "isto não é base64!"})[1]["erro"], "O arquivo está incompleto ou não é um backup. Baixe de novo e tente outra vez.")
        self.assertEqual(self.j("/api/dados/importar", {"zip": base64.b64encode(b"nada").decode()})[0], 400)
        # um backup de antes da 1.31.0 traz as lembranças em /data: ao importar, vão para a memória de todos os apps
        velho = io.BytesIO()
        with zipfile.ZipFile(velho, "w") as z:
            z.writestr("correria.json", json.dumps({"app": "correria", "versao": "1.29.0"}))
            z.writestr("config.json", arquivos["config.json"])
            z.writestr("lembrancas.json", json.dumps({"lista": [{"id": "v", "texto": "O lixo sai na terça"}]}))
        st, r = self.j("/api/dados/importar", {"zip": base64.b64encode(velho.getvalue()).decode()})
        self.assertEqual((st, [x["texto"] for x in S.lembrancas()], os.path.exists(S.LEMBRANCAS_ARQ)), (200, ["Creme é sempre Higiene", "O lixo sai na terça"], False))
        # começar do zero: só confirmando; as configurações ficam
        self.assertEqual(self.j("/api/dados/zerar", {}), (400, {"erro": "Confirme para começar do zero."}))
        st, r = self.j("/api/dados/zerar", {"confirmar": True})
        self.assertEqual((st, r["versoes"][0]["motivo"], minhas()), (200, "antes de começar do zero", []))
        self.assertEqual([x["texto"] for x in S.lembrancas()], ["Creme é sempre Higiene", "O lixo sai na terça"], "a Memória da IA é de todos os apps: fica")
        self.assertEqual((S.ler_config()["token"], len(r["versoes"])), ("token-inventado-1234", 3), "ficam as 3 últimas versões")
        self.assertEqual(self.j("/api/dados/outra", {})[0], 404)
        with mock.patch.object(D, "guardar", side_effect=OSError(30, "Read-only file system")):
            self.assertEqual(self.j("/api/dados/backup", {}), (400, {"erro": "Não consegui gravar na pasta share (Read-only file system)."}))


    def test_1_167_as_rondas_puladas_vao_e_voltam(self):
        """O ronda_pulos.json no Exportar, no backup e no Restaurar, e fora depois do Começar do zero. Um backup de antes, sem ele,
        continua valendo."""
        self.addCleanup(lambda: os.path.exists(S.PULOS_ARQ) and os.remove(S.PULOS_ARQ))
        hoje = S.datetime.now().isoformat(timespec="seconds")
        S.gravar_arquivo(S.PULOS_ARQ, json.dumps({"casa": {"Sala": hoje}, "semana": {"": hoje}}))
        self.assertEqual(S.pulos_rondas(), {"casa": {"Sala": 0}, "semana": {"": 0}})
        corpo = self.get_cru("/api/dados/exportar")[2]
        self.assertEqual(json.loads(D.ler_zip(corpo)[0]["ronda_pulos.json"]), {"casa": {"Sala": hoje}, "semana": {"": hoje}})
        backup = self.j("/api/dados/backup", {})[1]["backups"][0]["nome"]
        S.gravar_arquivo(S.PULOS_ARQ, json.dumps({"mes": {"": hoje}}))
        self.assertEqual(self.j("/api/dados/restaurar", {"origem": "backup", "nome": backup})[0], 200)
        self.assertEqual(S.pulos_rondas(), {"casa": {"Sala": 0}, "semana": {"": 0}})
        # um backup de antes da 1.167.0: vale, e os pulos de agora saem com o resto dos dados
        velho = io.BytesIO()
        with zipfile.ZipFile(velho, "w") as z:
            z.writestr("correria.json", json.dumps({"app": "correria", "versao": "1.166.0"}))
            z.writestr("config.json", D.ler_zip(corpo)[0]["config.json"])
        self.assertEqual(self.j("/api/dados/importar", {"zip": base64.b64encode(velho.getvalue()).decode()})[0], 200)
        self.assertEqual(S.pulos_rondas(), {})
        self.assertEqual(self.j("/api/dados/importar", {"zip": base64.b64encode(corpo).decode()})[0], 200)
        self.assertEqual(S.pulos_rondas()["semana"], {"": 0}, "o de agora traz de volta")
        self.assertEqual(self.j("/api/dados/zerar", {"confirmar": True})[0], 200)
        self.assertEqual((S.pulos_rondas(), os.path.exists(S.PULOS_ARQ)), ({}, False))

    def test_1_160_so_quem_administra_importa_restaura_e_apaga(self):
        """O combinado dos 8 apps (o dono: "sim para todos"): o servidor confere antes de olhar o que veio, e nada muda."""
        S.salvar_config({"cor": "azul"})
        S.editar_rondas({"acao": "salvar", "ronda": {"nome": "Garagem", "etapas": [{"de": "casa.item_novo"}]}})
        st, r = self.j("/api/dados/backup", {})
        backup, zip_ = r["backups"][0]["nome"], base64.b64encode(S.exportar_zip()).decode()
        self.j("/api/dados/restaurar", {"origem": "backup", "nome": backup})  # a Ana pode, e fica uma versão de antes
        versao = S.copias.listar(S.VERSOES_DIR)[0]["nome"]
        S.salvar_config({"cor": "verde"})
        agora = lambda: (S.ler_config()["cor"], sorted(r["nome"] for r in S.ler_minhas()["rondas"].values()), [x["nome"] for x in S.copias.listar(S.VERSOES_DIR)])  # noqa: E731
        antes = agora()
        so = "Só quem administra o Home Assistant "
        pedidos = (("importar", {"zip": zip_}, "importa dados."), ("importar", {"zip": "isto não é base64!"}, "importa dados."), ("importar", {"zip": "A" * (5 << 20)}, "importa dados."),
                   ("restaurar", {"origem": "backup", "nome": backup}, "restaura uma cópia."), ("restaurar", {"origem": "versao", "nome": versao}, "restaura uma cópia."),
                   ("zerar", {"confirmar": True}, "apaga tudo."), ("zerar", {}, "apaga tudo."))
        self.CAB = {"X-Remote-User-Id": "u-beto", "X-Remote-User-Display-Name": "Beto Exemplo"}
        for rota, corpo, fim in pedidos:
            with self.subTest(rota=rota, corpo=str(corpo)[:40]):
                self.assertEqual((self.j("/api/dados/" + rota, corpo), agora()), ((403, {"erro": so + fim}), antes))
        self.assertEqual(self.j("/api/dados/backup", {})[0], 200, "criar o backup é de todos")
        st, cab, corpo = self.get_cru("/api/dados/exportar")
        self.assertEqual((st, cab["Content-Type"]), (200, "application/zip"), "e exportar também")
        # quem o Home Assistant não conhece, e um pedido sem ninguém (fora do computador de quem programa)
        self.CAB = {"X-Remote-User-Id": "u-que-saiu"}
        self.assertEqual(self.j("/api/dados/zerar", {"confirmar": True})[0], 403)
        self.CAB = {}
        with mock.patch.object(S, "DEV", False):
            self.assertEqual(self.j("/api/dados/zerar", {"confirmar": True})[0], 403)
        # sem a resposta do Home Assistant, ninguém apaga na dúvida
        self.CAB = Base.CAB
        diz_quem_administra(self, S, OSError("caiu"))
        for rota, corpo, _ in pedidos:
            self.assertEqual(self.j("/api/dados/" + rota, corpo), (503, {"erro": "Não consegui conferir quem administra o Home Assistant. Espere um pouco e tente de novo."}))
        self.assertEqual(agora(), antes)
        diz_quem_administra(self, S)
        self.assertEqual((self.j("/api/dados/zerar", {"confirmar": True})[0], agora()[:2]), (200, ("verde", [])), "a Ana administra")

    def test_1_54_versao_automatica_a_cada_10_minutos_de_uso(self):
        """1.54.0 (o dono: "no correria faltou o recurso de versões anteriores"): a cada 10 minutos de uso, antes de gravar,
        uma cópia do que havia (motivo vazio: «automática»); antes disso, nenhuma."""
        import time
        self.addCleanup(S._versao_auto.update, {"t": S._versao_auto["t"]})
        S._versao_auto["t"] = time.time()
        S.salvar_config({"apagar_dias": 30})
        self.assertEqual(S.copias.listar(S.VERSOES_DIR), [], "antes de 10 minutos, nada")
        S._versao_auto["t"] = time.time() - S.VERSAO_A_CADA - 1
        S.salvar_config({"apagar_dias": 90})
        vs = S.copias.listar(S.VERSOES_DIR)
        self.assertEqual([v["motivo"] for v in vs], [""], "uma automática")
        with zipfile.ZipFile(io.BytesIO(S.copias.abrir(S.VERSOES_DIR, vs[0]["nome"]))) as z:
            self.assertEqual(json.loads(z.read("config.json"))["apagar_dias"], 30, "a cópia é do que havia antes da mudança")
        S.salvar_config({"apagar_dias": 7})
        self.assertEqual(len(S.copias.listar(S.VERSOES_DIR)), 1, "a próxima, só 10 minutos depois")
        self.assertIsNone(S.versao_automatica(time.time()))
        self.assertEqual(self.j("/api/dados")[1]["versoes"][0]["motivo"], "")
        with mock.patch.object(S.copias, "guardar", side_effect=OSError("disco cheio")):
            self.assertIsNone(S.versao_automatica(time.time() + 2 * S.VERSAO_A_CADA), "sem conseguir gravar, segue")


class TestArquivoEstragado(Base):
    """1.158.0 (a revisão final): um arquivo dos dados que existe e não abre (cortado por uma queda de luz, vazio) voltava como
    vazio, e a gravação seguinte punha o vazio por cima: sumiam o WhatsApp, as chaves e as conversas. Agora a cópia dele fica
    ao lado, a versão anterior mais nova que abre volta e a tela conta; sem nenhuma versão boa, nada é gravado por cima."""
    def setUp(self):
        super().setUp()
        self.limpar()
        self.addCleanup(self.limpar)
        import time
        S._versao_auto["t"] = time.time()
        diz_quem_administra(self, S)

    def limpar(self):
        for pasta in (S.BACKUPS_DIR, S.VERSOES_DIR):
            shutil.rmtree(pasta, True)
        nomes = set(D.ARQUIVOS) | {"voltou.json"}
        for a in os.listdir(S.DATA_DIR):
            if a in nomes or ".ruim-" in a:
                os.remove(os.path.join(S.DATA_DIR, a))
        S.NAO_ABRIU.clear()
        S.montar_rondas()

    def caminho(self, nome):
        return os.path.join(S.DATA_DIR, nome)

    def bruto(self, nome):
        with open(self.caminho(nome), "rb") as f:
            return f.read()

    def estragar(self, nome, corte=0.5):
        b = self.bruto(nome)
        b = b[:int(len(b) * corte)]
        with open(self.caminho(nome), "wb") as f:
            f.write(b)
        return b

    def ruins(self, nome):
        return sorted(a for a in os.listdir(S.DATA_DIR) if a.startswith(nome + ".ruim-"))

    def versao(self, quando):
        """Uma versão automática com a data de `quando` (AAAA-MM-DD-HHMMSS)."""
        import time
        return D.guardar(S.VERSOES_DIR, S.exportar_zip(), 3, agora=time.mktime(time.strptime(quando, "%Y-%m-%d-%H%M%S")))

    def test_volta_a_ultima_versao_boa_e_a_tela_conta(self):
        S.salvar_config({"numero_id": "123456", "token": "token-inventado-1234", "cor": "verde"})
        S.registrar("recebida", "Ana", "bom dia")
        self.versao("2026-12-21-200000")
        S.salvar_config({"cor": "azul"})
        self.versao("2026-12-22-221000")
        S.salvar_config({"cor": "rosa"})
        conversas = self.bruto("conversas.json")
        ruim = self.estragar("config.json")
        c = S.ler_config()
        self.assertEqual((c["numero_id"], c["token"], c["cor"]), ("123456", "token-inventado-1234", "azul"), "a versão mais nova que abre")
        self.assertEqual(json.loads(self.bruto("config.json"))["cor"], "azul", "e vira os dados de agora")
        self.assertEqual(self.bruto("conversas.json"), conversas, "o que abre fica como está")
        self.assertRegex(self.ruins("config.json")[0], r"^config\.json\.ruim-\d{8}-\d{6}$")
        self.assertEqual(self.bruto(self.ruins("config.json")[0]), ruim, "o arquivo ruim fica guardado ao lado")
        # a tela conta, também depois de reiniciar, até alguém tocar em Entendi
        self.assertEqual(self.j("/api/estado")[1]["dados"], {"voltou": "2026-12-22T22:10:00", "de": "das configurações"})
        S.salvar_config({"cor": "ouro"})
        self.assertEqual((S.ler_config()["cor"], len(self.ruins("config.json"))), ("ouro", 1), "daí em diante, grava de novo")
        st, r = self.j("/api/dados/entendi", {})
        self.assertEqual((st, r["dados"], self.j("/api/estado")[1]["dados"]), (200, {}, {}))

    def test_a_versao_estragada_e_pulada(self):
        S.registrar("recebida", "Ana", "de anteontem")
        self.versao("2026-12-21-200000")
        S.registrar("recebida", "Ana", "de ontem")
        nome = self.versao("2026-12-22-221000")
        with open(os.path.join(S.VERSOES_DIR, nome), "r+b") as f:
            f.truncate(60)
        self.estragar("conversas.json", 0)  # vazio também é estragado
        self.assertEqual([x["texto"] for x in S.ler_conversas()["registro"]], ["de anteontem"])
        self.assertEqual(self.j("/api/estado")[1]["dados"], {"voltou": "2026-12-21T20:00:00", "de": "das conversas"})

    def test_sem_versao_boa_nada_e_gravado_por_cima(self):
        S.salvar_config({"numero_id": "123456", "token": "token-inventado-1234", "gemini_modelo": S.provedores.GEMINI_PADRAO})
        self.assertEqual(self.j("/api/dados/backup", {})[0], 200)
        backup = S.copias.listar(S.BACKUPS_DIR)[0]["nome"]
        ruim = self.estragar("config.json")
        frase = {"erro": "Não consegui abrir os dados guardados, e nada foi gravado. Restaure um backup em Mais › Configurações › Dados."}
        self.assertEqual(S.ler_config()["numero_id"], "")
        self.assertEqual(self.j("/api/estado")[1]["dados"], {"nao_abriu": True})
        self.assertEqual(self.j("/api/config", {"cor": "azul"}), (400, frase))
        self.assertEqual(self.j("/api/dados/backup", {}), (400, frase), "guardaria uma casa vazia")
        self.assertEqual(self.j("/api/dados/exportar"), (400, frase))
        S.migrar_opcoes()
        S._versao_auto["t"] = 0
        S.registrar("recebida", "Ana", "bom dia")
        self.assertEqual((self.bruto("config.json"), len(self.ruins("config.json")), S.copias.listar(S.VERSOES_DIR)), (ruim, 1, []))
        # o app reiniciou: a mesma cópia, sem outra
        S.NAO_ABRIU.clear()
        S._RUINS.clear()
        S.conferir_dados()
        self.assertEqual((S.NAO_ABRIU, len(self.ruins("config.json"))), ({"config.json"}, 1))
        # restaurar um backup resolve
        st, r = self.j("/api/dados/restaurar", {"origem": "backup", "nome": backup})
        self.assertEqual((st, r["versoes"]), (200, []), "a versão de antes seria uma casa vazia")
        self.assertEqual((S.ler_config()["token"], self.j("/api/estado")[1]["dados"]), ("token-inventado-1234", {}))
        self.assertEqual(self.j("/api/config", {"cor": "azul"})[0], 200)

    def test_1_160_o_relatorio_com_as_rondas_sem_abrir(self):
        """O Relatório e o PDF sairiam de uma casa sem nenhuma ronda feita: dizem que os dados não abriram."""
        S.gravar_arquivo(S.RONDAS_ARQ, json.dumps({"historico": [{"ronda": "manha", "em": S.agora_iso(), "pessoa": "Ana", "onde": "", "perguntas": 1}]}))
        self.assertEqual(self.j("/api/relatorio")[0], 200)
        ruim = self.estragar("rondas.json")
        frase = {"erro": "Não consegui abrir os dados guardados, e nada foi gravado. Restaure um backup em Mais › Configurações › Dados."}
        self.assertEqual(self.j("/api/relatorio"), (400, frase))
        self.assertEqual(self.j("/api/relatorio.pdf"), (400, frase))
        self.assertEqual(self.bruto("rondas.json"), ruim)

    def test_as_conversas_sem_versao_boa(self):
        S.salvar_config({"cor": "verde"})
        S.registrar("recebida", "Ana", "bom dia")
        ruim = self.estragar("conversas.json")
        S.registrar("recebida", "Ana", "outra")  # o WhatsApp segue, sem guardar
        self.assertFalse(S.ja_vista("wamid.1"))
        S.guardar_conversa("5511999990000", "oi", "olá")
        with self.assertRaisesRegex(ValueError, "Não consegui abrir os dados guardados"):
            S._mudar_tela("ana", lambda t: t["lista"].append({"id": "c1", "mensagens": []}))
        self.assertEqual((self.bruto("conversas.json"), S.ler_config()["cor"]), (ruim, "verde"))
        # começar do zero também resolve, e as configurações ficam
        self.assertEqual(self.j("/api/dados/zerar", {"confirmar": True})[0], 200)
        S.registrar("recebida", "Ana", "de novo")
        self.assertEqual(([x["texto"] for x in S.ler_conversas()["registro"]], S.ler_config()["cor"], self.j("/api/estado")[1]["dados"]), (["de novo"], "verde", {}))

    def test_comecar_do_zero_com_as_configuracoes_estragadas(self):
        S.salvar_config({"cor": "verde"})
        self.estragar("config.json")
        self.assertEqual(S.ler_config()["cor"], "")
        self.assertEqual(self.j("/api/dados/zerar", {"confirmar": True})[0], 200)
        self.assertEqual(self.j("/api/config", {"cor": "azul"})[0], 200)
        self.assertEqual((S.ler_config()["cor"], len(self.ruins("config.json"))), ("azul", 1))

    def test_1_167_as_rondas_puladas_estragadas_nao_param_o_app(self):
        """Sem versão boa, os pulos recomeçam (a cópia fica ao lado): o prazo volta a contar da última vez feita."""
        S.gravar_arquivo(S.PULOS_ARQ, json.dumps({"casa": {"Sala": S.datetime.now().isoformat(timespec="seconds")}}))
        self.estragar("ronda_pulos.json")
        self.assertEqual((S.pulos_rondas(), S.NAO_ABRIU, len(self.ruins("ronda_pulos.json"))), ({}, set(), 1))

    def test_na_abertura_todos_os_arquivos(self):
        """O conferir_dados do começo: os que outros módulos leem (as IAs conectadas, o Uso da IA) também."""
        S.gravar_arquivo(S.MCP_ARQ, json.dumps({"clientes": {"c-1": {"nome": "Claude"}}, "conexoes": {}}))
        S.USO.registrar("conversa", 10, 10)
        self.versao("2026-12-22-221000")
        self.estragar("mcp.json")
        self.estragar("uso_ia.json")
        S.conferir_dados()
        self.assertEqual((S.AUT._ler()["clientes"], S.USO.resumo()["hoje"]["chamadas"]), ({"c-1": {"nome": "Claude"}}, 1))
        self.assertEqual(self.j("/api/estado")[1]["dados"], {"voltou": "2026-12-22T22:10:00", "de": "dos dados"}, "dois arquivos")
        # sem versão boa, a conta das chamadas recomeça (a cópia fica ao lado) e as IAs conectadas esperam o backup
        shutil.rmtree(S.VERSOES_DIR)
        S.esquecer_volta()
        self.estragar("mcp.json")
        self.estragar("uso_ia.json")
        S.conferir_dados()
        self.assertEqual((S.NAO_ABRIU, os.path.exists(self.caminho("uso_ia.json")), len(self.ruins("uso_ia.json"))), ({"mcp.json"}, False, 1), "o mesmo arquivo ruim: uma cópia só")
        with self.assertRaises(S.oauth.ErroOAuth) as e:
            S.AUT.registrar({"client_name": "Claude", "redirect_uris": ["https://claude.ai/volta"]})
        self.assertEqual(e.exception.status, 503)

    def test_o_cartao_que_nao_leu_desta_vez(self):
        """Um erro de leitura não é um arquivo estragado: nada muda no arquivo, e ele volta a valer quando abre."""
        S.salvar_config({"cor": "verde"})
        antes = self.bruto("config.json")
        with mock.patch.object(S, "_abrir_json", side_effect=OSError(5, "Input/output error")):
            self.assertEqual(S.ler_config()["cor"], "")
            with self.assertRaises(ValueError):
                S.gravar_config({"cor": "azul"})
        self.assertEqual((self.bruto("config.json"), self.ruins("config.json"), S.ler_config()["cor"], S.NAO_ABRIU), (antes, [], "verde", set()))


if __name__ == "__main__":
    unittest.main()
