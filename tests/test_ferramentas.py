"""ferramentas.py: as ferramentas de todos os apps juntas, com o app na frente do nome; um app que só responde com a IA
dele vira <app>_perguntar. Apps de mentira (AppFalso)."""
import json
import os
import socket
import time
import unittest
from unittest import mock

from tests.base import AppFalso, ServidorFalso, pasta_temp
import apps as A
import ferramentas as F


class TestFerramentas(unittest.TestCase):
    def setUp(self):
        self.share = pasta_temp(self)
        self.f = F.Ferramentas(A.Apps(self.share, print, cache=0), print)
        self.cron = AppFalso("CronologIA")
        self.addCleanup(self.cron.fechar)
        self.cron.publicar(self.share, "cronologia")

    def test_todas_com_o_app_na_frente(self):
        ids = [x["id"] for x in self.f.todas()]
        self.assertEqual(ids, ["cronologia_resumo", "cronologia_lancar", "cronologia_apagar"])
        linhas = self.f.instrucoes().split("\n")
        self.assertEqual(linhas[0], "- CronologIA (um assunto): CronologIA: dicas.")
        # 1.16.0: o contexto todo da família: os que estão com a integração desligada (com o assunto) e o que dizer deles
        self.assertEqual(len(linhas), 4)
        self.assertTrue(linhas[1].startswith("Apps da família com a integração desligada (você não vê nem muda os dados deles): EconomIA (compras da casa:"), linhas[1])
        for nome in ("GerencIA (finanças da casa:", "InventarIA (inventário da casa:", "MemorIA (anotações em blocos", "ResolvIA (listas de tarefas da casa:"):
            self.assertIn(nome, linhas[1])
        self.assertNotIn("CronologIA (", linhas[1], "o ligado não está entre os desligados")
        self.assertIn("diga que a integração dele com o CorrerIA está desligada e que ela liga no próprio app, em Mais › Configurações › Integrações › CorrerIA. Não procure isso nos outros apps.", linhas[1])
        self.assertIn("O nome de um app na pergunta, mesmo em minúsculas, sem acento ou pela metade (resolvia, memória", linhas[2])
        self.assertIn('Para "o que tem no <app>", comece pela ferramenta de resumo ou de lista dele.', linhas[2])
        # 1.16.1: quem procura é a IA: nada de "sugiro verificar no InventarIA"
        self.assertTrue(linhas[3].startswith("Quem procura é você: nunca diga para a pessoa verificar, conferir ou procurar num app que está ligado."), linhas[3])
        self.assertIn("é do inventário: busque lá", linhas[3])
        self.assertIn("Só diga que não achou depois de procurar, e diga onde procurou.", linhas[3])

    def test_1_43_pergunta_de_decisao_cruza_os_apps(self):
        """1.43.0: com dois apps ou mais para cruzar, a instrução manda ler cada um antes de responder a um «posso comprar…?»."""
        self.assertEqual(self.f.cruzar(), "", "um app só: nada a cruzar")
        self.assertNotIn("Pergunta de decisão", self.f.instrucoes())
        ferr = lambda n: {"nome": n, "titulo": n, "descricao": n, "entrada": {"type": "object", "properties": {}}, "grava": False, "apaga": False}  # noqa: E731
        for app, nome, lista in (("gerencia", "GerencIA", ["resumo", "previsao_mes", "lancar"]), ("inventario", "InventarIA", ["buscar_itens"])):
            a = AppFalso(nome, ferramentas=[ferr(n) for n in lista])
            self.addCleanup(a.fechar)
            a.publicar(self.share, app)
        t = self.f.cruzar()
        self.assertIn("gerencia_resumo (o saldo em caixa e o que há investido); gerencia_previsao_mes (o gasto previsto no mês contra a média); "
                      "inventario_buscar_itens (se a casa já tem um igual ou parecido (e a garantia dele))", t)
        self.assertNotIn("economia_historico_precos", t, "só as ferramentas que existem")
        self.assertIn("primeiro a conclusão", t)
        self.assertTrue(self.f.instrucoes().endswith(t))

    def test_instrucoes_um_app_ligado_que_nao_responde(self):
        self.cron.chave = "outra"  # o app recusa a chave
        self.f.apps._ferr.clear()
        t = self.f.instrucoes()
        self.assertIn("Ligados, mas sem responder agora (se perguntarem por eles, diga isso): CronologIA.", t)
        self.assertNotIn("- CronologIA", t)

    def test_instrucoes_sem_nenhum_app_ligado(self):
        import shutil
        shutil.rmtree(self.share + "/cronologia")
        t = self.f.instrucoes()
        self.assertTrue(t.startswith("Apps da família com a integração desligada"), t[:80])
        self.assertIn("CronologIA (agenda da família:", t)
        self.assertEqual(F.Ferramentas(type("SemFamilia", (), {"lista": lambda s: []})(), print).instrucoes(), "", "uns apps de teste sem a família: nada")

    def test_app_so_com_a_ia_dele_vira_perguntar(self):
        g = ServidorFalso({"/api/integracao/conversa": lambda h, c: (200, {"resposta": f"Resposta: {c['texto']} ({c['canal']})"})})
        self.addCleanup(g.fechar)
        import json, os
        os.makedirs(os.path.join(self.share, "gerencia"))
        with open(os.path.join(self.share, "gerencia", "correria.json"), "w") as fh:
            json.dump({"app": "gerencia", "nome": "GerencIA", "assunto": "finanças", "rota": "/api/integracao/conversa", "url": g.url, "chave": "k" * 30}, fh)
        todas = self.f.todas()
        p = self.f.achar("gerencia_perguntar", todas)
        self.assertEqual((p["grava"], p["entrada"]["required"]), (False, ["pergunta"]))
        self.assertEqual(self.f.usar(p, {"pergunta": "Quanto gastei?"}, {"nome": "Ana"}, "Claude"), ("Resposta: Quanto gastei? (correria)", False))
        self.assertIn("- GerencIA (finanças)", self.f.instrucoes())

    def test_usar_e_erros(self):
        lancar = self.f.achar("cronologia_lancar")
        self.assertEqual(self.f.usar(lancar, {"descricao": "X"}, {}, "Claude"), ("Falta o valor.", True))
        texto, erro = self.f.usar(lancar, {"descricao": "X", "valor": 2}, {}, "Claude")
        self.assertFalse(erro)
        self.assertIsNone(self.f.achar("cronologia_sacar"))
        self.cron.fechar()
        self.assertEqual(len(self.f.todas()), 3, "a lista fica guardada por um minuto")
        self.assertEqual(self.f.usar(lancar, {"valor": 1}, {}, "Claude")[1], True, "mas chamar dá erro")
        self.f.apps._ferr.clear()
        self.assertEqual(self.f.todas(), [], "o app fora do ar sai da lista")
        self.assertIn("cronologia", self.f.erros)

    def travado(self, app, nome, com_ip=False):
        """Um app que aceita a ligação e nunca responde; .conta: quantas ligações chegaram."""
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.listen(20)
        self.addCleanup(s.close)
        url = f"http://127.0.0.1:{s.getsockname()[1]}"
        os.makedirs(os.path.join(self.share, app))
        with open(os.path.join(self.share, app, "correria.json"), "w", encoding="utf-8") as f:
            json.dump({"app": app, "nome": nome, "url": url, "chave": "k" * 30, "ferramentas": "/api/integracao/ferramentas", **({"ip_url": url} if com_ip else {})}, f)

    def test_um_app_travado_nao_segura_os_outros(self):
        """1.158.0: cada leitura esperava 15 s por app travado, um depois do outro, e de novo a cada pedido."""
        self.travado("economia", "EconomIA", com_ip=True)
        self.travado("inventario", "InventarIA")
        self.travado("resolvia", "ResolvIA")
        with mock.patch.object(A, "ESPERA_LISTA", 1):
            t = time.time()
            self.assertEqual([x["id"] for x in self.f.todas()], ["cronologia_resumo", "cronologia_lancar", "cronologia_apagar"], "o que responde, na hora")
            self.assertLess(time.time() - t, 2.5, "os três ao mesmo tempo (e o IP não é a mesma espera de novo)")
            self.assertEqual(self.f.erros, {"economia": "O EconomIA não respondeu agora.", "inventario": "O InventarIA não respondeu agora.", "resolvia": "O ResolvIA não respondeu agora."})
            t = time.time()
            self.assertEqual(len(self.f.todas()), 3)
            self.assertIn("Ligados, mas sem responder agora (se perguntarem por eles, diga isso): EconomIA, InventarIA, ResolvIA.", self.f.instrucoes())
            self.assertLess(time.time() - t, .7, "a falha fica guardada: quem pergunta de novo não espera")
            # um minuto depois, pergunta de novo: o EconomIA já responde
            eco = AppFalso("EconomIA", chave="k" * 30)
            self.addCleanup(eco.fechar)
            app = next(a for a in self.f.apps.lista() if a["app"] == "economia")
            self.f.apps._falhas["economia"] = (time.time() - 61, (app["chave"], app["url"]), A.SemResposta("O EconomIA não respondeu agora."))
            with mock.patch.object(A.Apps, "lista", lambda s, forcar=False: [dict(app, url=eco.url)]):
                self.assertEqual([x["id"] for x in self.f.todas()], ["economia_resumo", "economia_lancar", "economia_apagar"])
            self.assertEqual([k for k in ("economia", "inventario") if k in self.f.erros], ["inventario"])
        self.assertEqual(A.ESPERA_LISTA, 4)

    def test_resumo_args(self):
        self.assertEqual(F.resumo_args({"valor": 10, "pago": True, "cartao": False, "obs": "", "x": None}), "valor: 10, pago, sem cartao")


class OsNomesDosApps(unittest.TestCase):
    def test_1_158_o_nome_do_app_e_masculino_em_todo_texto(self):
        """1.158.0: «o CronologIA», como o próprio app se chama (e «o» para os oito): na tela, no que o servidor diz (as frases,
        os avisos e as ferramentas da IA) e na Documentação. Os comentários do código ficam de fora."""
        import ast
        import re
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        app = os.path.join(raiz, "correria", "app")
        ruim = re.compile(r"(?<![\w*/])(?:[aàAÀ]|[dnDN]a|[pP]ela)\s+(?:\*\*|«|`)?(?:CronologIA|ResolvIA|MemorIA|GerencIA|InventarIA|EconomIA|OdisseIA|CorrerIA(?! Code))\b")

        def ler(*p):
            with open(os.path.join(*p), encoding="utf-8") as f:
                return f.read()
        achados = {}
        for nome in ("correria/DOCS.md", "README.md", "correria/README.md"):
            achados[nome] = ruim.findall(ler(raiz, *nome.split("/")))
        js = re.sub(r"/\*.*?\*/", "", ler(app, "www", "app.js"), flags=re.S)
        achados["app.js"] = [m for ln in js.splitlines() for m in ruim.findall(re.split(r"(?:^|\s)//\s", ln)[0])]
        for arq in sorted(x for x in os.listdir(app) if x.endswith(".py")):
            arv = ast.parse(ler(app, arq))
            doc = {id(n.body[0].value) for n in ast.walk(arv) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.body and isinstance(n.body[0], ast.Expr)}
            achados[arq] = [m for n in ast.walk(arv) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc for m in ruim.findall(n.value)]
        self.assertEqual({k: v for k, v in achados.items() if v}, {})


if __name__ == "__main__":
    unittest.main()
