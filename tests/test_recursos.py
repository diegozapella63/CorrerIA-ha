"""CorrerIA 1.121.0 (o dono: "Revisar se as configurações de cada app ativam e desativam tudo relacionado a ela em todos os
apps"; à revisão: "Sim, todos"): o `recursos` do correria.json de cada app ({id: true|false}; sem o mapa ou sem a chave,
ligado). O que está desligado num app some daqui também: as ferramentas (a rede de segurança: o app já tira da lista dele),
as etapas das rondas, os quadros prontos e o placar. Sem a IA do CorrerIA, o áudio e o arquivo do WhatsApp não vão para
a IA; as ferramentas daqui (as Rondas, os Quadros, a Memória da IA) só aparecem com a chave delas ligada. Apps de mentira."""
import json
import shutil
import unittest
from types import SimpleNamespace
from unittest import mock

from tests.base import AppFalso, pasta_temp, porta_livre
from tests.test_rondas import Base, S, ferr
import apps as A
import ferramentas as F
import rondas


def lista_com(**recursos):
    return [{"app": app, "recursos": r} for app, r in recursos.items()]


class TestRecursosDoApp(unittest.TestCase):
    def test_o_mapa_limpo_e_o_que_vale_sem_ele(self):
        self.assertEqual(A.recursos_de({"recursos": {"jogos": False, "livros": True, "Ruim": False, "x-y": True, "ia": "não", 3: True}}),
                         {"jogos": False, "livros": True})
        self.assertEqual(A.recursos_de({"recursos": ["jogos"]}), {})
        self.assertEqual(A.recursos_de({}), {})
        self.assertEqual(len(A.recursos_de({"recursos": {f"r{i}": True for i in range(60)}})), A.MAX_RECURSOS)
        lista = lista_com(odisseia={"jogos": False, "livros": True}, gerencia={})
        self.assertIs(A.recurso(lista, "odisseia.jogos"), False)
        self.assertIs(A.recurso(lista, "odisseia.livros"), True)
        self.assertIsNone(A.recurso(lista, "odisseia.filmes"), "sem a chave: o app não disse")
        self.assertIsNone(A.recurso(lista, "gerencia.horas"), "sem o mapa: o app de antes")
        self.assertIsNone(A.recurso(lista, "economia.online"), "o app fora da lista")
        self.assertFalse(A.recurso_ligado(lista, "odisseia.jogos"))
        for chave in ("odisseia.livros", "odisseia.filmes", "gerencia.horas", "economia.online", "", None):
            self.assertTrue(A.recurso_ligado(lista, chave), chave)

    def test_a_lista_dos_apps_le_o_mapa(self):
        share = pasta_temp(self)
        a = AppFalso("OdisseIA")
        self.addCleanup(a.fechar)
        a.publicar(share, "odisseia", recursos={"jogos": False, "livros": True, "Errado": 1})
        b = AppFalso("GerencIA")
        self.addCleanup(b.fechar)
        b.publicar(share, "gerencia")
        por_app = {x["app"]: x for x in A.Apps(share, print, cache=0).lista()}
        self.assertEqual(por_app["odisseia"]["recursos"], {"jogos": False, "livros": True})
        self.assertEqual(por_app["gerencia"]["recursos"], {}, "o app de antes, sem o mapa: tudo ligado")


class TestFerramentasDosRecursos(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.f = F.Ferramentas(A.Apps(self.share, print, cache=0), print)

    def publicar(self, app, nome, nomes, recursos=None, rota=None, extra=None):
        a = AppFalso(nome, ferramentas=[dict(ferr(n), **(extra or {}).get(n, {})) for n in nomes])
        self.addCleanup(a.fechar)
        a.publicar(self.share, app, rota=rota, recursos=recursos)
        self.f.apps._ferr.clear()
        return a

    def ids(self):
        return [x["id"] for x in self.f.todas()]

    def test_a_ferramenta_do_recurso_desligado_sai_da_lista(self):
        nomes = ["agenda", "placar", "recompensas", "dar_pontos", "definir_premio", "premio_entregue", "feriados", "ferias", "ler_arquivo"]
        self.publicar("cronologia", "CronologIA", nomes)
        self.assertEqual(self.ids(), [f"cronologia_{n}" for n in nomes], "sem o mapa: tudo")
        self.publicar("cronologia", "CronologIA", nomes, recursos={"recompensas": False, "feriados": True})
        self.assertEqual(self.ids(), ["cronologia_agenda", "cronologia_recompensas", "cronologia_feriados", "cronologia_ferias", "cronologia_ler_arquivo"],
                         "a recompensas fica: é ela que liga o placar de novo")
        self.publicar("cronologia", "CronologIA", nomes, recursos={"recompensas": True, "feriados": False, "ia": False})
        self.assertEqual(self.ids(), ["cronologia_agenda", "cronologia_placar", "cronologia_recompensas", "cronologia_dar_pontos", "cronologia_definir_premio",
                                      "cronologia_premio_entregue", "cronologia_ferias"],
                         "o ia desligado tira o ler_arquivo (a IA do app); as férias não são os feriados")

    def test_o_que_o_app_faz_com_o_recurso_desligado_fica(self):
        """1.170.1: o CorrerIA escondia mais do que o próprio app esconde: o que o app oferece e faz, a IA e as rondas veem."""
        for app, nome, nomes, recursos, saem in (
                ("economia", "EconomIA", ["buscar_agora", "promocoes", "repor", "repor_dias", "reposicao", "reposto", "tirar_da_reposicao", "combustivel"],
                 {"online": False, "repor": False}, []),
                ("economia", "EconomIA", ["buscar_agora", "combustivel"], {"postos": False}, ["combustivel"]),
                ("gerencia", "GerencIA", ["resumo", "faturas_do_email", "lancar_fatura_do_email", "ignorar_fatura_do_email", "regra_remetente"],
                 {"email": False}, ["regra_remetente"]),
                ("resolvia", "ResolvIA", ["tarefas", "por_pessoa", "pontos"], {"responsaveis": False, "pontos": False}, ["pontos"])):
            with self.subTest(app, recursos=recursos):
                shutil.rmtree(self.share)
                self.publicar(app, nome, nomes, recursos=recursos)
                self.assertEqual(self.ids(), [f"{app}_{n}" for n in nomes if n not in saem])

    def test_1_121_1_o_inventaria_como_ele_diz(self):
        """1.121.1 (o agente do InventarIA: o valor_hoje tirava o avaliar): a tabela com os nomes do SO_COM do InventarIA
        1.179.5. O Valor de hoje desligado não tira nada; os Consumíveis desligados tiram o avaliar e os pareceres."""
        nomes = ["buscar_itens", "avaliar", "pareceres", "avaliar_varios", "comprei", "fipe", "novo_comodo", "apps_computador", "buscar_recursos"]
        self.publicar("inventario", "InventarIA", nomes, recursos={"valor_hoje": False})
        self.assertEqual(self.ids(), [f"inventario_{n}" for n in nomes])
        self.publicar("inventario", "InventarIA", nomes, recursos={"consumiveis": False, "bens": False, "areas": False, "novidades": False, "ia": False})
        self.assertEqual(self.ids(), ["inventario_buscar_itens"])

    def test_o_app_diz_o_recurso_na_ferramenta(self):
        self.publicar("odisseia", "OdisseIA", ["buscar", "buscar_jogos", "buscar_livro"], recursos={"jogos": False, "livros": False},
                      extra={"buscar_jogos": {"so_com": "jogos"}, "buscar": {"so_com": "Inválido!"}})
        self.assertEqual(self.ids(), ["odisseia_buscar"], "o so_com do app (jogos) e o da tabela (buscar_livro: livros)")

    def test_o_perguntar_do_app_sem_a_ia_dele(self):
        self.publicar("memoria", "MemorIA", [], rota="/api/conversa")
        a = A.Apps(self.share, print, cache=0).lista()[0]
        a["ferramentas"] = ""
        self.f = F.Ferramentas(SimpleNamespace(lista=lambda: [a], ferramentas=lambda x: {"ferramentas": []}), print)
        self.assertEqual(self.ids(), ["memoria_perguntar"])
        a["recursos"] = {"ia": False}
        self.assertEqual(self.ids(), [], "a IA do MemorIA desligada: nada de perguntar a ela")

    def test_as_proprias_so_com_a_chave_ligada(self):
        self.publicar("cronologia", "CronologIA", ["agenda"])
        chave = {"on": False}
        d = lambda n: {"nome": n, "titulo": n, "descricao": n, "entrada": {"type": "object", "properties": {}}, "grava": False, "apaga": False}  # noqa: E731
        self.f.proprias = [(d("rondas"), lambda a, p: "as rondas", lambda: chave["on"]), (d("opcoes"), lambda a, p: "as opções")]
        self.assertEqual(self.ids(), ["cronologia_agenda", "correria_opcoes"], "as Rondas desligadas: só as Opções (para ligar)")
        chave["on"] = True
        self.assertEqual(self.ids(), ["cronologia_agenda", "correria_rondas", "correria_opcoes"])
        self.assertEqual(self.f.usar(self.f.achar("correria_rondas"), {}, None, "CorrerIA"), ("as rondas", False))
        self.assertEqual(self.f.usar(self.f.achar("correria_opcoes"), {}, None, "CorrerIA"), ("as opções", False))


class TestEtapasDosRecursos(unittest.TestCase):
    def test_vale_e_as_opcoes_de_antes(self):
        lista = lista_com(cronologia={"recompensas": False}, inventario={"consumiveis": False, "bens": True}, gerencia={"horas": True})
        self.assertFalse(rondas.vale("cronologia.recompensas", set(), lista))
        self.assertTrue(rondas.vale("economia.online", set(), lista), "o app sem dizer: vale")
        self.assertTrue(rondas.vale("", set(), lista))
        self.assertTrue(rondas.vale("garantia", {"garantia"}, lista), "o nome curto de antes")
        self.assertFalse(rondas.vale("garantia", set(), lista))
        de_antes = {"consumiveis", "consumiveis_por_comodo", "novidades", "garantia"}
        self.assertEqual(rondas.com_recursos(de_antes, lista), {"novidades", "garantia", "bens", "horas"},
                         "o false do InventarIA tira os consumíveis (e por cômodo); o true põe os bens e as horas")
        self.assertEqual(rondas.com_recursos(de_antes, []), de_antes, "os apps de antes, sem o mapa: como era")

    def test_as_etapas_do_placar_e_da_promocao(self):
        ids = ["cronologia_placar", "cronologia_definir_premio", "cronologia_premio_entregue", "economia_historico_precos",
               "economia_escolher_marca", "economia_lista", "economia_por_na_lista", "economia_reposicao", "economia_buscar_agora",
               "gerencia_beneficios", "gerencia_oportunidades", "resolvia_tarefas", "resolvia_por_pessoa"]
        lista = lista_com(cronologia={}, economia={}, gerencia={}, resolvia={})
        ferr_ = SimpleNamespace(todas=lambda: [{"id": i, "app": {"app": i.split("_")[0]}} for i in ids],
                                apps=SimpleNamespace(lista=lambda: lista), usar=lambda *a, **k: ("", True))
        etapas = lambda: {e["id"] for r in rondas.disponiveis(ferr_) for e in r["etapas"]}  # noqa: E731
        com = etapas()
        saem = ("placar", "premio", "premio_entregue", "beneficios", "milhas", "oportunidades", "assinaturas", "por_pessoa")
        do_economia = ("promocao", "sem_marca", "repor_14", "precos_hoje")
        for e in saem + do_economia:
            self.assertIn(e, com)
        lista[:] = lista_com(cronologia={"recompensas": False}, economia={"online": False, "repor": False}, resolvia={"responsaveis": False},
                             gerencia={"beneficios": False, "oportunidades": False, "promocoes": False})
        sem = etapas()
        for e in saem:
            self.assertNotIn(e, sem)
        for e in do_economia:  # 1.170.1: o EconomIA faz a Reposição e os preços do bairro com as duas chaves desligadas
            self.assertIn(e, sem)


class TestNoServidor(Base):
    def setUp(self):
        super().setUp()
        self.addCleanup(S.APPS._ferr.clear)

    def publicar(self, app, nome, lista, respostas, recursos=None):
        a = self.ligar(app, nome, lista, respostas)
        a.publicar(S.SHARE_DIR, app, recursos=recursos)
        S.APPS.lista(forcar=True)
        S.APPS._ferr.clear()
        return a

    def test_os_quadros_prontos_e_o_placar(self):
        placar = {"periodo": {"nome": "Esta semana"}, "pontos": {"Ana": 12, "Beto": 9}, "lider": "Ana", "premio": "Pizza"}
        self.publicar("cronologia", "CronologIA", [ferr("agora")], {"agora": {"linhas": [], "placar": placar}})
        self.publicar("odisseia", "OdisseIA", [ferr("agora"), ferr("buscar_jogos"), ferr("buscar_livros")], {"agora": {"linhas": []}},
                      recursos={"jogos": False, "livros": True})
        with mock.patch.object(S, "TOKEN", "x"):
            m = {x["tipo"]: x for x in S.quadro_modelos()}
            self.assertEqual((m["quero_jogar"]["disponivel"], m["quero_jogar"]["porque"]), (False, "Desligado no OdisseIA."))
            self.assertEqual((m["quero_ler"]["disponivel"], m["quero_ler"]["porque"]), (True, ""))
            self.assertEqual((m["saldo"]["disponivel"], m["saldo"]["porque"]), (False, "App desligado: o GerencIA sem o CorrerIA ligado."))
            self.assertIsNotNone(S.agora_apps(None, placar=True)[1], "as Recompensas ligadas: o placar")
            usados = []
            with mock.patch.object(S.APPS, "usar", lambda a, nome, *x, **k: usados.append(nome) or "Jogo de Exemplo"):
                S._extras_cache.clear()
                self.assertEqual(S.quadro_extras(["quero_jogar", "quero_ler"]), {"odisseia:buscar_livros": "Jogo de Exemplo"})
                self.assertEqual(usados, ["buscar"], "só o Quero ler: nada pergunta ao app sobre os jogos desligados")
                S._extras_cache.clear()
            livres = S.quadro.modelos_texto(S.ler_config()["quadro"], {"odisseia", "cronologia"}, {t for t in S.quadro.SO_COM if S.quadro_desligado(t)})
            self.assertIn("Quero ler", livres)
            self.assertNotIn("Quero jogar", livres, "a IA não oferece o quadro do que está desligado")
            # 1.170.1: as promoções e os cupons do bairro vêm com o Online desligado; o Combustível é que precisa da chave dele
            self.publicar("economia", "EconomIA", [ferr("promocoes"), ferr("cupons"), ferr("combustivel")], {}, recursos={"online": False, "postos": False})
            m = {x["tipo"]: x for x in S.quadro_modelos()}
            self.assertEqual([(m[t]["disponivel"], m[t]["porque"]) for t in ("promocoes", "cupons", "combustivel")],
                             [(True, ""), (True, ""), (False, "Desligado no EconomIA.")])
            self.publicar("cronologia", "CronologIA", [ferr("agora")], {"agora": {"linhas": [], "placar": placar}}, recursos={"recompensas": False})
            self.assertIsNone(S.agora_apps(None, placar=True)[1], "as Recompensas desligadas: sem placar")
            self.assertTrue(S.quadro_desligado("placar"))

    def test_a_lista_do_recurso_desligado_nao_vira_pagina(self):
        self.publicar("odisseia", "OdisseIA", [ferr("agora"), ferr("buscar_jogos")], {"agora": {"linhas": []}, "buscar_jogos": "Jogo A"},
                      recursos={"jogos": False})
        q = S.ler_config()["quadro"]
        q["listas"] = q["listas"] + [{"id": "quero_jogar", "nome": "Quero jogar", "pronta": "quero_jogar", "sensores": [], "ligada": True}]
        S.salvar_config({"quadro": q})
        def paginas():
            with mock.patch.object(S, "TOKEN", "x"):
                S._extras_cache.clear()
                ids = [p["id"] for p in S._quadro_de(S.ler_config()["quadro"], [], {}, todas=True)]
                S._extras_cache.clear()
            return ids
        self.assertNotIn("quero_jogar", paginas())
        self.publicar("odisseia", "OdisseIA", [ferr("agora"), ferr("buscar")], {"agora": {"linhas": []},
                      "buscar": "Na lista Quero jogar:\n- Jogo de Exemplo (jogo)"}, recursos={"jogos": True})
        self.assertIn("quero_jogar", paginas(), "ligado de novo no app, a página volta")
        self.assertIn("quero_jogar", [l["id"] for l in S.ler_config()["quadro"]["listas"]], "a lista fica guardada")

    def test_o_app_fechado_nao_e_um_app_desligado(self):
        """1.170.1: com o app fechado há mais de um minuto, a lista dele não vem: o Sim e o cupom diziam que ele não está ligado."""
        sim = lambda: S.executar([{"ferramenta": "gerencia_lancar", "resumo": "Lançar Feira."}], {"id": "person.ana", "nome": "Ana"}, "WhatsApp")  # noqa: E731
        cupom = {"itens": [{"nome": "Café"}]}
        self.assertEqual(sim(), ("- Não deu: Lançar Feira. (o app não está mais ligado).", []))
        with self.assertRaisesRegex(ValueError, "^Ligue o InventarIA nas integrações"):
            S.nfce_enviar(cupom)
        for app, nome in (("gerencia", "GerencIA"), ("inventario", "InventarIA")):
            a = self.ligar(app, nome, [ferr("lancar", grava=True)], {})
            a.url = f"http://127.0.0.1:{porta_livre()}"
            a.publicar(S.SHARE_DIR, app)
        self.assertEqual(sim(), ("- Não deu: Lançar Feira. O GerencIA não respondeu agora. Espere um pouco e tente de novo.", []))
        with self.assertRaisesRegex(ValueError, "^O InventarIA não respondeu agora. Espere um pouco e tente de novo.$"):
            S.nfce_enviar(cupom)

    def test_as_ferramentas_daqui_seguem_as_chaves(self):
        self.publicar("cronologia", "CronologIA", [ferr("agenda")], {})
        S.salvar_config({"rondas_on": True, "quadros_on": True, "ia_on": True})
        ids = {f["id"] for f in S.FERR.todas()}
        for i in ("correria_rondas", "correria_lembrancas", "correria_quadro", "correria_mudar_quadro", "correria_opcoes", "correria_mudar_opcoes"):
            self.assertIn(i, ids)
        S.salvar_config({"rondas_on": False, "quadros_on": False})
        ids = {f["id"] for f in S.FERR.todas()}
        for i in ("correria_rondas", "correria_ver_ronda", "correria_editar_ronda", "correria_etapas_prontas", "correria_quadro", "correria_mudar_quadro"):
            self.assertNotIn(i, ids)
        self.assertIn("correria_lembrancas", ids)
        self.assertIn("correria_mudar_opcoes", ids, "para a pessoa poder pedir para ligar de novo")
        S.salvar_config({"ia_on": False})
        ids = {f["id"] for f in S.FERR.todas()}
        self.assertNotIn("correria_lembrancas", ids)
        self.assertNotIn("correria_esquecer", ids)
        self.assertIn("correria_opcoes", ids)

    def test_o_true_em_texto_e_o_null_nao_desligam_o_quadro(self):
        """1.170.1: uma IA de fora que mandava "true" em texto, ou null no que não queria mudar, desligava o Quadro da Tela cheia."""
        self.publicar("cronologia", "CronologIA", [ferr("agenda")], {})
        S.salvar_config({"quadros_on": True})
        ligado = lambda: S.ler_config()["quadro"]["ligado"]  # noqa: E731
        chamar = lambda **args: S.MCP.tratar({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {  # noqa: E731
            "name": "correria_mudar_quadro", "arguments": args}}, {"cliente": "Claude"})["result"]["content"][0]["text"]
        self.assertEqual((chamar(ligado=False), ligado()), ("Quadro: quadro desligado.", False))
        self.assertEqual((chamar(ligado="true"), ligado()), ("Quadro: quadro ligado.", True))
        self.assertEqual((chamar(lista="Placar", tamanho="conforto", ligado=None), ligado()), ("Quadro: «Placar» confortável.", True))
        self.assertEqual((chamar(ligado="false"), ligado()), ("Quadro: quadro desligado.", False))

    def test_sem_a_ia_o_audio_e_o_arquivo_nao_vao_para_a_ia(self):
        S.salvar_config({"ia_on": False})
        c = S.ler_config()
        enviados, wa = [], mock.Mock()
        pessoa = {"nome": "Ana", "numero": "5511999990000"}
        for m in ({"id": "w1", "from": "5511999990000", "type": "audio", "audio": {"id": "m1"}},
                  {"id": "w2", "from": "5511999990000", "type": "image", "image": {"id": "m2"}},
                  {"id": "w3", "from": "5511999990000", "type": "document", "document": {"id": "m3", "filename": "nota.pdf"}}):
            with mock.patch.object(S, "pessoa_do_numero", lambda de, c: pessoa), mock.patch.object(S, "wa_ligado", lambda c: True), \
                    mock.patch.object(S, "conta", lambda c: wa), mock.patch.object(S, "enviar", lambda *a, **k: enviados.append(a[3])), \
                    mock.patch.object(S.FALA, "texto", side_effect=AssertionError("a fala para texto não pode ser chamada")), \
                    mock.patch.object(S, "tratar_anexo", side_effect=AssertionError("o arquivo não vai para a IA")):
                S.tratar(m, "Ana", dict(c, ligado=True))
        self.assertEqual(enviados, [S.IA_DESLIGADA] * 3)
        wa.midia.assert_not_called()
