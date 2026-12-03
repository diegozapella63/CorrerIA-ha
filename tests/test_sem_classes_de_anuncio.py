"""1.89.1 (o dono, com o print do menu do Adicionar: "conmtinua não mostrando os nomes"): os bloqueadores de anúncio do
navegador escondem elementos pelas regras genéricas, e classes começadas por «ad-» (o `.ad-t`, o nome do app no menu) caem
nelas. O menu passou a usar o prefixo «nv-»; aqui se confere que nenhuma classe ou id da tela volta a começar por «ad-»
(o `data-a="ad-novo"` é uma ação, não uma classe, e fica)."""
import os
import re
import unittest

WWW = os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..', 'correria', 'app', 'www'])
# toda palavra que começa por «ad-», menos a ação `ad-novo`
CLASSE = re.compile(r"(?<![\w-])ad-(?!novo\b)[\w-]+")


class SemClassesDeAnuncio(unittest.TestCase):
    def test_nenhuma_classe_ou_id_com_ad(self):
        for nome in ("app.js", "styles.css", "index.html"):
            with open(os.path.join(WWW, nome), encoding="utf-8") as f:
                s = f.read()
            achados = sorted(set(m.group(0) for m in CLASSE.finditer(s)))
            self.assertEqual(achados, [], f"{nome}: classes ou ids com «ad-», que os bloqueadores de anúncio escondem")

    def test_o_menu_usa_nv(self):
        with open(os.path.join(WWW, "app.js"), encoding="utf-8") as f:
            s = f.read()
        for c in ("nv-menu", "nv-caixa", "nv-app", "nv-t", "nv-sub", "nv-op", "nv-janela"):
            self.assertIn(c, s)


if __name__ == "__main__":
    unittest.main()
