"""apps.py: achar os apps da família (share/<app>/correria.json), escolher o app da pergunta e perguntar."""
import json
import os
import unittest

from tests.base import AppFalso, ServidorFalso, pasta_temp, porta_livre
import apps as A


def publicar(share, app, url, nome=None, assunto="", ip_url=None, chave="chave-de-teste-" + "x" * 20, anexos=None):
    os.makedirs(os.path.join(share, app), exist_ok=True)
    with open(os.path.join(share, app, "correria.json"), "w", encoding="utf-8") as f:
        json.dump({"app": app, "nome": nome or app.title(), "assunto": assunto, "rota": "/api/integracao/conversa",
                   "url": url, "ip_url": ip_url, "chave": chave, "versao": "1.37.0", **({"anexos": anexos} if anexos is not None else {})}, f)


class TestLista(unittest.TestCase):
    def setUp(self):
        self.share, self.reg = pasta_temp(self), []
        self.a = A.Apps(self.share, lambda *x: self.reg.append(x), cache=0)

    def test_acha_os_arquivos(self):
        publicar(self.share, "gerencia", "http://gerencia:8099/", "GerencIA", "finanças da casa", "http://172.30.33.5:8099")
        os.makedirs(os.path.join(self.share, "estragado"))
        with open(os.path.join(self.share, "estragado", "correria.json"), "w") as f:
            f.write("{não é json")
        os.makedirs(os.path.join(self.share, "incompleto"))
        with open(os.path.join(self.share, "incompleto", "correria.json"), "w") as f:
            json.dump({"url": "http://x"}, f)  # sem chave
        os.makedirs(os.path.join(self.share, "outro"))  # sem arquivo
        # a revisão: o id é o da pasta, e os nomes daqui (a casa, o correria, a internet) não são de um app
        for pasta, app in (("aaa", "gerencia"), ("casa", "casa"), ("correria", "correria"), ("x", "casa")):
            os.makedirs(os.path.join(self.share, pasta), exist_ok=True)
            with open(os.path.join(self.share, pasta, "correria.json"), "w", encoding="utf-8") as f:
                json.dump({"app": app, "url": "http://x", "chave": "c" * 30}, f)
        lista = self.a.lista()
        self.assertEqual([(x["app"], x["nome"], x["url"], x["ip_url"]) for x in lista], [("gerencia", "GerencIA", "http://gerencia:8099", "http://172.30.33.5:8099")])
        self.assertEqual(sum(1 for r in self.reg if r[0] == "App com o nome de outro em"), 4)
        self.assertEqual(len(self.reg), 5, "o estragado e os que usam o nome de outro vão para o registro")
        self.assertEqual(self.a.publicos(), [{"app": "gerencia", "nome": "GerencIA", "assunto": "finanças da casa", "versao": "1.37.0", "anexos": [],
                                              "conversa": True}], "sem a chave")

    def test_guarda_por_um_tempo(self):
        a = A.Apps(self.share, print, cache=60)
        self.assertEqual(a.lista(), [])
        publicar(self.share, "gerencia", "http://g")
        self.assertEqual(a.lista(), [], "ainda o de antes")
        self.assertEqual(len(a.lista(forcar=True)), 1)

    def test_escolher(self):
        self.assertIsNone(self.a.escolher("oi"))
        publicar(self.share, "gerencia", "http://g", "GerencIA", "finanças da casa")
        self.assertEqual(self.a.escolher("qualquer coisa")["app"], "gerencia", "um app só: ele")
        publicar(self.share, "cronologia", "http://c", "CronologIA", "agenda da família")
        self.assertEqual(self.a.escolher("Quanto gastei no mercado?")["app"], "gerencia")
        self.assertEqual(self.a.escolher("Qual o próximo remédio na agenda?")["app"], "cronologia")
        self.assertEqual(self.a.escolher("e amanhã?", ultimo="cronologia")["app"], "cronologia", "sem pista: o da última pergunta")
        self.assertEqual(self.a.escolher("oi")["app"], "cronologia", "sem pista nem última: o primeiro (em ordem)")

    def test_1_123_o_pdf_para_o_inventaria_a_cronologia_e_o_resolvia(self):
        """1.123.0: o InventarIA, a CronologIA e o ResolvIA ganham os Anexos (o PDF e as fotos pela rota, o ler_arquivo deles):
        o PDF vai para o app da pergunta, entre os que leem PDF; o que não lê PDF fica de fora."""
        pdf = "application/pdf"
        publicar(self.share, "gerencia", "http://g", "GerencIA", "finanças da casa", anexos=["image/jpeg"])
        publicar(self.share, "inventario", "http://i", "InventarIA", "itens e garantias da casa", anexos=[pdf, "image/jpeg"])
        publicar(self.share, "cronologia", "http://c", "CronologIA", "agenda da família", anexos=[pdf])
        publicar(self.share, "resolvia", "http://r", "ResolvIA", "tarefas da casa", anexos=[pdf])
        self.assertEqual(self.a.escolher("A nota fiscal da geladeira, guarde no InventarIA", tipo=pdf)["app"], "inventario")
        self.assertEqual(self.a.escolher("Põe isto na agenda", tipo=pdf)["app"], "cronologia")
        self.assertEqual(self.a.escolher("Cria uma tarefa no ResolvIA com isto", tipo=pdf)["app"], "resolvia")
        self.assertNotEqual(self.a.escolher("Quanto gastei nas finanças?", tipo=pdf)["app"], "gerencia", "aqui o GerencIA não lê PDF")
        self.assertEqual(self.a.escolher("Quanto gastei nas finanças?", tipo="image/jpeg")["app"], "gerencia")


class TestAdicionar(unittest.TestCase):
    """1.86.0 (o dono: "do lado do tela cheia quero um adicionar… ele deveria abrir a tela do próprio app"): o `tela` e os
    `novos` que cada app publica no correria.json, limpos, e o menu do Adicionar com os 7 apps da família."""

    def setUp(self):
        self.share = pasta_temp(self)
        self.a = A.Apps(self.share, print, cache=0)

    def gravar(self, app, **campos):
        os.makedirs(os.path.join(self.share, app), exist_ok=True)
        with open(os.path.join(self.share, app, "correria.json"), "w", encoding="utf-8") as f:
            json.dump({"app": app, "nome": app.title(), "url": f"http://a1b2c3d4-{app}:8099", "chave": "k" * 30, **campos}, f)

    def test_o_endereco_da_tela_so_do_ingress(self):
        casos = {
            "/api/hassio_ingress/Ab9_-xY": "/api/hassio_ingress/Ab9_-xY",
            "/api/hassio_ingress/tok123/": "/api/hassio_ingress/tok123",  # a barra do fim sai
            "/api/hassio_ingress/": "",
            "/api/hassio_ingress/a/b": "",
            "/api/hassio_ingress/../x": "",
            "/api/hassio_ingress/abc\n": "",
            "http://evil.example/api/hassio_ingress/abc": "",
            "//evil.example/api/hassio_ingress/abc": "",
            "/api/hassio_ingress/abc?x=1": "",
            "javascript:alert(1)": "",
            "": "",
        }
        for tela, esperado in casos.items():
            with self.subTest(tela=tela):
                self.assertEqual(A.tela_de({"tela": tela}), esperado)
        for ruim in (None, 123, ["/api/hassio_ingress/abc"], {"x": 1}):
            self.assertEqual(A.tela_de({"tela": ruim}), "", ruim)
        self.assertEqual(A.tela_de({}), "", "o app que nunca foi aberto ainda não sabe: sem a chave")

    def test_os_novos_limpos(self):
        novos = [
            {"tipo": "item", "nome": "Item", "ic": "list-checks"},
            {"tipo": "consumivel", "nome": "  Consumível \n de casa ", "ic": "package"},  # as quebras viram um espaço
            {"tipo": "item", "nome": "Repetido", "ic": "x"},  # o tipo repetido fica de fora
            {"tipo": "Bem", "nome": "Bem", "ic": "car"},  # maiúscula
            {"tipo": "bem2", "nome": "Bem", "ic": "car"},  # número
            {"tipo": "a" * 21, "nome": "Comprido", "ic": "car"},  # mais de 20
            {"tipo": "sem_nome", "ic": "car"},
            {"tipo": "nome_vazio", "nome": "   ", "ic": "car"},
            {"tipo": "nome_numero", "nome": 3, "ic": "car"},
            {"nome": "Sem tipo", "ic": "car"},
            {"tipo": ["bem"], "nome": "Tipo lista"},
            "bem",
            None,
            {"tipo": "bem", "nome": "Bem com um nome que passa de trinta letras", "ic": "Car Grande"},  # ícone inválido: ""
            {"tipo": "rotina", "nome": "Rotina", "ic": "c" * 31},
            {"tipo": "remedio", "nome": "Remédio"},
        ]
        self.assertEqual(A.novos_de({"novos": novos}), [
            {"tipo": "item", "nome": "Item", "ic": "list-checks"},
            {"tipo": "consumivel", "nome": "Consumível de casa", "ic": "package"},
            {"tipo": "bem", "nome": "Bem com um nome que passa de t", "ic": ""},
            {"tipo": "rotina", "nome": "Rotina", "ic": ""},
            {"tipo": "remedio", "nome": "Remédio", "ic": ""},
        ])
        self.assertEqual(len(A.novos_de({"novos": [{"tipo": "t" + "abcdefghijklmnopq"[i], "nome": f"N{i}", "ic": "plus"} for i in range(15)]})),
                         A.MAX_NOVOS, "até 12")
        for ruim in (None, "item", {"tipo": "item", "nome": "Item"}, 5):
            self.assertEqual(A.novos_de({"novos": ruim}), [], ruim)
        self.assertEqual(A.novos_de({}), [], "um app de antes, sem os novos")

    def test_o_menu_com_os_sete_apps_da_familia(self):
        self.gravar("inventario", tela="/api/hassio_ingress/inv_TOKEN/", painel="/app/a1b2c3d4_inventario",
                    novos=[{"tipo": "item", "nome": "Item", "ic": "package"}, {"tipo": "bem", "nome": "Bem", "ic": "car"}])
        self.gravar("resolvia", novos=[{"tipo": "tarefa", "nome": "Tarefa", "ic": "list-checks"}])  # sem a tela ainda
        self.gravar("memoria", tela="http://fora/api/hassio_ingress/x")  # um app de antes: sem os novos, a tela inválida
        menu = self.a.adicionar()
        self.assertEqual([m["app"] for m in menu], [k for k, _, _ in A.FAMILIA], "os 7, na ordem do FAMILIA")
        self.assertNotIn("correria", [m["app"] for m in menu], "o CorrerIA não está no próprio menu")
        por = {m["app"]: m for m in menu}
        self.assertEqual(por["inventario"], {"app": "inventario", "nome": "InventarIA", "ligado": True, "tela": "/api/hassio_ingress/inv_TOKEN",
                                             "painel": "/app/a1b2c3d4_inventario",
                                             "novos": [{"tipo": "item", "nome": "Item", "ic": "package"}, {"tipo": "bem", "nome": "Bem", "ic": "car"}]})
        self.assertEqual(por["resolvia"], {"app": "resolvia", "nome": "ResolvIA", "ligado": True, "tela": "", "painel": "/app/a1b2c3d4_resolvia",
                                           "novos": [{"tipo": "tarefa", "nome": "Tarefa", "ic": "list-checks"}]},
                         "sem a tela: o painel (pelo nome da máquina) para ir ao app")
        self.assertEqual((por["memoria"]["ligado"], por["memoria"]["tela"], por["memoria"]["novos"]), (True, "", []))
        self.assertEqual(por["gerencia"], {"app": "gerencia", "nome": "GerencIA", "ligado": False, "tela": "", "painel": None, "novos": []},
                         "desligado: só o nome")
        self.assertNotIn("chave", json.dumps(menu), "a chave nunca vai para a tela")
        self.assertNotIn("k" * 30, json.dumps(menu))


class TestPontos(unittest.TestCase):
    """1.39.1 (a foto com uma legenda que pedia o InventarIA foi para o GerencIA): o «para» do assunto do GerencIA contava."""

    GER = {"app": "gerencia", "nome": "GerencIA", "assunto": "finanças da casa: caixa, gastos, contas a pagar, as faturas que chegam por e-mail para conferir"}
    INV = {"app": "inventario", "nome": "InventarIA", "assunto": "inventário da casa: cômodos, itens com valor, categorias e os bens"}

    def test_as_palavras_comuns_nao_contam_e_o_nome_do_app_conta(self):
        legenda = "Comprei um desses para a sala. Adicionar no inventaria"
        # 1.126.0: «inventaria» também é o começo de uma palavra dele (inventari*): o nome e a palavra
        self.assertEqual((A.Apps.pontos(self.GER, legenda), A.Apps.pontos(self.INV, legenda)), (0, 1 + A.NOME_VALE))
        self.assertEqual(A.Apps.pontos(self.GER, "uma coisa para a casa"), 0, "para e casa não dizem de que app é")
        self.assertEqual(A.Apps.pontos(self.GER, "quanto deu essa fatura?"), 1)
        self.assertEqual(A.Apps.pontos(self.INV, "põe no Inventário"), 1 + A.NOME_VALE, "a palavra do assunto e o nome")
        self.assertEqual(A.Apps.pontos(self.GER, "lança no gerencia"), 1 + A.NOME_VALE, "1.126.0: lançar é do GerencIA")
        self.assertEqual(A.Apps.pontos(self.INV, "invento"), 0, "parecido não é o nome")


class TestAnexos(unittest.TestCase):
    def test_so_os_apps_que_leem_o_tipo(self):
        share = pasta_temp(self)
        a = A.Apps(share, print, cache=0)
        publicar(share, "gerencia", "http://g", "GerencIA", "finanças", anexos=["image/jpeg", "application/pdf", 3])
        publicar(share, "cronologia", "http://c", "CronologIA", "agenda")
        self.assertEqual(a.lista()[1]["anexos"], ["image/jpeg", "application/pdf"], "só textos")
        self.assertEqual(a.escolher("", tipo="image/jpeg")["app"], "gerencia")
        self.assertEqual(a.escolher("a agenda de amanhã", tipo="application/pdf")["app"], "gerencia", "a agenda não lê PDF")
        self.assertIsNone(a.escolher("", tipo="video/mp4"))
        self.assertEqual(a.escolher("a agenda de amanhã")["app"], "cronologia", "sem anexo, como antes")


class TestPerguntar(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.a = A.Apps(self.share, print, cache=0)
        self.app = ServidorFalso({"/api/integracao/conversa": (200, {"resposta": "Você gastou R$ 123,45."})})
        self.addCleanup(self.app.fechar)

    def test_pergunta_com_a_chave(self):
        publicar(self.share, "gerencia", self.app.url, "GerencIA")
        app = self.a.lista()[0]
        r = self.a.perguntar(app, "Quanto gastei?", [{"papel": "eu", "texto": "oi"}], {"id": "person.ana", "nome": "Ana"})
        self.assertEqual(r, "Você gastou R$ 123,45.")
        m, p, h, c = self.app.pedidos[0]
        self.assertEqual((m, p, h["Authorization"], h["X-App"]), ("POST", "/api/integracao/conversa", "Bearer " + app["chave"], "CorrerIA"))
        self.assertEqual(c, {"texto": "Quanto gastei?", "historico": [{"papel": "eu", "texto": "oi"}], "pessoa": {"id": "person.ana", "nome": "Ana"}, "canal": "whatsapp"})

    def test_com_anexo(self):
        publicar(self.share, "gerencia", self.app.url, "GerencIA")
        anexo = {"tipo": "image/jpeg", "nome": "", "b64": "data:image/jpeg;base64,/9j/"}
        self.a.perguntar(self.a.lista()[0], "quanto deu?", [], {"nome": "Ana"}, anexo=anexo)
        self.assertEqual(self.app.pedidos[0][3]["anexo"], anexo)
        self.a.perguntar(self.a.lista()[0], "oi", [], {})
        self.assertNotIn("anexo", self.app.pedidos[1][3], "sem anexo, nem o campo")

    def test_1_101_todos_os_arquivos_para_quem_le_varios(self):
        """1.101.0 (o dono: "Veja se tem outros apps assim que só vai deixar uma foto"): o app que diz anexos_max (o GerencIA
        1.133.0, 6) recebe todos os arquivos da mensagem pela rota; o que não diz, só o anexo."""
        foto = {"tipo": "image/jpeg", "nome": "", "b64": "data:image/jpeg;base64,/9j/"}
        publicar(self.share, "gerencia", self.app.url, "GerencIA")
        app = self.a.lista()[0]
        self.assertEqual(app["anexos_max"], 1, "sem anexos_max, um só")
        self.a.perguntar(app, "oi", [], {}, anexo=foto, anexos=[foto, foto])
        self.assertNotIn("anexos", self.app.pedidos[-1][3])
        arq = os.path.join(self.share, "gerencia", "correria.json")
        with open(arq, encoding="utf-8") as f:
            j = json.load(f)
        for valor, esperado in ((6, 6), (40, 6), (0, 1), (True, 1), ("6", 1)):
            j.update(rota="/api/integracao/conversa", anexos_max=valor)
            with open(arq, "w", encoding="utf-8") as f:
                json.dump(j, f)
            self.assertEqual(self.a.lista()[0]["anexos_max"], esperado, valor)
        j.update(anexos_max=2)
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(j, f)
        app = self.a.lista()[0]
        self.a.perguntar(app, "oi", [], {}, anexo=foto, anexos=[foto, dict(foto, nome="b"), dict(foto, nome="c")])
        self.assertEqual([x["nome"] for x in self.app.pedidos[-1][3]["anexos"]], ["", "b"], "até quantos ele lê")
        self.a.perguntar(app, "oi", [], {}, anexo=foto, anexos=[foto])
        self.assertNotIn("anexos", self.app.pedidos[-1][3], "um só: só o anexo")

    def test_tenta_o_ip_quando_o_nome_nao_responde(self):
        publicar(self.share, "gerencia", f"http://127.0.0.1:{porta_livre()}", "GerencIA", ip_url=self.app.url)
        self.assertEqual(self.a.perguntar(self.a.lista()[0], "oi", [], {}, timeout=3), "Você gastou R$ 123,45.")

    def test_o_post_que_chegou_nao_vai_de_novo_pelo_ip(self):
        """A revisão: o POST que chegou ao app e demorou (a IA dele passou do prazo) não é repetido no ip_url: o app gravaria
        duas vezes. O GET e o POST que nem chegou (o nome não existe) continuam indo pelo IP."""
        import socket
        import threading
        lento = socket.socket()
        lento.bind(("127.0.0.1", 0))
        lento.listen(1)
        self.addCleanup(lento.close)
        aceitos = []
        threading.Thread(target=lambda: aceitos.append(lento.accept()), daemon=True).start()  # aceita e nunca responde
        publicar(self.share, "gerencia", f"http://127.0.0.1:{lento.getsockname()[1]}", "GerencIA", ip_url=self.app.url)
        app = self.a.lista()[0]
        with self.assertRaisesRegex(A.ErroApp, "^O GerencIA não respondeu a tempo. Confira no app se foi feito antes de pedir de novo.$"):
            self.a.perguntar(app, "lança 20 de padaria", [], {}, timeout=1)
        self.assertEqual(self.app.pedidos, [], "o IP não recebeu o mesmo pedido")
        self.assertEqual(self.a.perguntar(dict(app, url=f"http://127.0.0.1:{porta_livre()}"), "oi", [], {}, timeout=3),
                         "Você gastou R$ 123,45.", "a conexão recusada: vai pelo IP")
        for c, _ in aceitos:
            c.close()

    def test_erros(self):
        publicar(self.share, "gerencia", self.app.url, "GerencIA")
        app = self.a.lista()[0]
        self.app.rotas["/api/integracao/conversa"] = (401, {"erro": "Chave inválida"})
        with self.assertRaisesRegex(A.ErroApp, "O GerencIA recusou a chave"):
            self.a.perguntar(app, "oi", [], {})
        self.app.rotas["/api/integracao/conversa"] = (400, {"erro": "A IA está desligada."})
        with self.assertRaisesRegex(A.ErroApp, "^A IA está desligada.$"):
            self.a.perguntar(app, "oi", [], {})
        self.app.rotas["/api/integracao/conversa"] = (500, "pane")
        with self.assertRaisesRegex(A.ErroApp, "^O GerencIA não respondeu agora.$"):  # 1.158.0: o código fica no registro
            self.a.perguntar(app, "oi", [], {})
        self.app.rotas["/api/integracao/conversa"] = (200, {"resposta": "  "})
        self.assertEqual(self.a.perguntar(app, "oi", [], {}), "Não entendi. Pode dizer de outro jeito?")
        with self.assertRaisesRegex(A.ErroApp, "^O GerencIA não respondeu agora.$"):
            self.a.perguntar(dict(app, url=f"http://127.0.0.1:{porta_livre()}", ip_url=""), "oi", [], {}, timeout=2)


class TestFerramentas(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.a = A.Apps(self.share, print, cache=0)
        self.app = AppFalso("CronologIA")
        self.addCleanup(self.app.fechar)
        self.app.publicar(self.share, "cronologia")

    def test_so_ferramentas_nao_responde_perguntas(self):
        app = self.a.lista()[0]
        self.assertEqual((app["rota"], app["ferramentas"], app["anexos"]), ("", "/api/integracao/ferramentas", []))
        self.assertIsNone(self.a.escolher("a agenda de amanhã"), "sem rota, não entra no caminho antigo")
        self.assertEqual(self.a.publicos()[0]["conversa"], False)
        with self.assertRaisesRegex(A.ErroApp, "não responde perguntas"):
            self.a.perguntar(app, "oi", [], {})

    def test_lista_so_as_bem_formadas_e_guarda(self):
        ruins = [{"nome": "Com Espaço", "entrada": {"type": "object"}}, {"nome": "ok_1", "entrada": "x", "grava": "sim"}, {"nome": "ok_1"}, "x"]
        self.app.rotas["/api/integracao/ferramentas"] = lambda h, c: (200, {"instrucoes": "i" * 3000, "ferramentas": ruins})
        r = self.a.ferramentas(self.a.lista()[0])
        self.assertEqual([f["nome"] for f in r["ferramentas"]], ["ok_1"], "nome inválido e repetido ficam de fora")
        self.assertEqual((r["ferramentas"][0]["entrada"], r["ferramentas"][0]["grava"]), ({"type": "object", "properties": {}}, False))
        self.assertEqual(len(r["instrucoes"]), 1500)
        n = len(self.app.pedidos)
        self.a.ferramentas(self.a.lista()[0])
        self.assertEqual(len(self.app.pedidos), n, "guardada por um tempo")
        self.assertEqual(len(self.a.ferramentas(self.a.lista()[0], cache=0)), 2)
        self.assertEqual(len(self.app.pedidos), n + 1)

    def test_usar(self):
        app = self.a.lista()[0]
        t = self.a.usar(app, "lancar", {"descricao": "Feira", "valor": 10}, {"id": "person.ana", "nome": "Ana"}, "Claude")
        self.assertTrue(t.startswith("Lançado: Feira"))
        m, p, h, c = self.app.pedidos[-1]
        self.assertEqual((m, h["X-App"], c), ("POST", "CorrerIA", {"nome": "lancar", "argumentos": {"descricao": "Feira", "valor": 10},
                                                                  "pessoa": {"id": "person.ana", "nome": "Ana"}, "cliente": "Claude"}))
        with self.assertRaisesRegex(A.ErroFerramenta, "^Falta o valor.$"):
            self.a.usar(app, "lancar", {"descricao": "Feira"}, {}, "Claude")
        with self.assertRaisesRegex(A.ErroFerramenta, "desconhecida"):
            self.a.usar(app, "sacar", {}, {}, "Claude")
        self.app.chave = "outra"
        with self.assertRaisesRegex(A.ErroApp, "recusou a chave"):
            self.a.usar(app, "resumo", {}, {}, "Claude")

    def test_1_101_varias_fotos_esperam_mais(self):
        """1.101.0: com várias fotos, o app lê cada uma: a ferramenta espera até 150 s."""
        from unittest import mock
        app = self.a.lista()[0]
        foto = {"tipo": "image/jpeg", "nome": "f", "b64": "x"}
        with mock.patch.object(self.a, "_pedir", return_value={"texto": "ok"}) as pedir:
            self.a.usar(app, "resumo", {}, {}, "CorrerIA", anexo=foto, anexos=[foto, foto])
            self.assertEqual(pedir.call_args.kwargs["timeout"], 150)
            self.a.usar(app, "resumo", {}, {}, "CorrerIA", anexo=foto, anexos=[foto])
            self.assertEqual(pedir.call_args.kwargs["timeout"], 60, "uma foto só: o de sempre")

    def test_nome_do_app_invalido(self):
        publicar(self.share, "Outro App", "http://x")
        self.assertEqual([a["app"] for a in self.a.lista()], ["cronologia"])


if __name__ == "__main__":
    unittest.main()
