"""1.87.2: o ícone de cada coisa que os apps da família criam pelo Adicionar (os `ic` dos `novos` de cada correria.json) existe
no IC do app.js; sem ele, o menu mostra o ícone do app no lugar. 1.158.0: e o ícone do título de cada tela."""
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# os ícones que os apps mandam hoje (InventarIA 1.141.0, com o Item à venda («tag»); 1.176.0, o App do computador («monitor»), GerencIA 1.121.0, ResolvIA 2.128.0 (a Lista), CronologIA 1.151.0, MemorIA
# 1.74.0, EconomIA 1.79.0, OdisseIA)
DOS_APPS = ("package", "car", "droplet", "door-open", "receipt", "banknote", "piggy-bank", "trending-up", "repeat", "landmark",
            "gift", "target", "list-checks", "list-plus", "notebook-text", "notebook", "tag", "shopping-cart", "calendar-plus", "pill", "spray-can",
            "wrench", "film", "tv", "gamepad", "book-open", "monitor",
            "heart", "thumbs-down")  # CorrerIA 1.138.0: a Marca ou produto amado e o odiado do InventarIA


class IconesDosNovos(unittest.TestCase):
    def test_cada_icone_existe(self):
        with open(os.path.join(RAIZ, "correria", "app", "www", "app.js"), encoding="utf-8") as f:
            js = f.read()
        ic = js[js.index("const IC = {"):js.index("};", js.index("const IC = {"))]
        chaves = set(re.findall(r"^\s+'?([a-z0-9-]+)'?\s*:", ic, re.M)) | set(re.findall(r"IC\['([a-z0-9-]+)'\]\s*=", js))
        faltam = [n for n in DOS_APPS if n not in chaves]
        self.assertEqual(faltam, [], "os ícones que faltam no IC")

    def test_o_titulo_de_toda_tela_tem_icone(self):
        """1.158.0: o Relatório trocou de nome na 1.139.0 e ficou sem o ícone do título."""
        with open(os.path.join(RAIZ, "correria", "app", "www", "app.js"), encoding="utf-8") as f:
            js = f.read()
        com = set(re.findall(r"'([^']+)'|\b([^\W\d]\w*):", re.search(r"const ICONE_TELA = \{(.*?)\};", js).group(1)))
        com = {a or b for a, b in com}
        titulos = {t for x in re.findall(r"\btopoTela\(([^,\n]*),", js) for t in re.findall(r"'([^']+)'", x)} | set(re.findall(r"\btituloTela\('([^']+)'\)", js))
        self.assertGreaterEqual(titulos, {"Conversa", "Mais", "Relatório", "Sobre", "Roteiros", "Rondas", "Nova ronda", "Gráficos"})
        self.assertEqual(sorted(titulos - com), [], "as telas sem o ícone no título")


if __name__ == "__main__":
    unittest.main()
