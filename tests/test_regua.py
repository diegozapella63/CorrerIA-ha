"""A régua da família (tests/regua.py) no CorrerIA: cada tela com nomes de 60 letras, em 320, 390 e 1280 px, nos dois temas."""
import os, sys, unittest
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regua import Regua
from tests.test_tela_estados import Base
from tests import test_tela as T

S = T.S
C = "window.CORRERIA_TESTE"


def vai(tela, aba=""):
    return f"() => {{ const C = {C}; if (C.S.add) C.S.add = null; C.S.tela = '{tela}'; if ('{aba}') C.S.aba = '{aba}'; C.render(); scrollTo(0, 0); }}"


TELAS = [("Conversa", vai("conversa")), ("Agora", vai("agora")), ("Conversas", vai("conversas")), ("Rondas", vai("rondas")), ("Escolher a ronda", vai("ronda-escolha")), ("Quadros", vai("quadros")), ("Relatório", vai("relatorio")), ("Mais", vai("mais")),
         ("Integrações", vai("opcoes", "apps")), ("WhatsApp", vai("opcoes", "whatsapp")), ("MCP", vai("opcoes", "mcp")), ("Dados", vai("opcoes", "dados")), ("Aparência", vai("opcoes", "aparencia")), ("Opções", vai("opcoes", "opcoes")), ("Sobre", vai("sobre")),
         ("Adicionar", lambda pg: (pg.evaluate(vai("agora")), pg.wait_for_timeout(300), pg.evaluate("() => document.querySelector('#app [data-a=\"adicionar\"]').click()")))]


class ReguaDaFamilia(Base):
    def test_todas_as_telas(self):
        self.publicar_app()
        em = datetime.now().replace(microsecond=0).isoformat()
        S._gravar_tela("_", [{"id": f"c{i}", "titulo": t, "criada": em, "atualizada": em, "mensagens": [{"papel": "eu", "texto": t, "em": em}, {"papel": "ia", "texto": "Neste mês foram *R$ 612,30* em Mercado, em 7 compras.", "em": em, "app": "GerencIA"}]}
                             for i, t in enumerate(("Quanto gastei com mercado este mês?", "Qual é o melhor plano de celular para uma família com quatro pessoas?"))])
        erros = Regua(self.url, TELAS, pronto="#app .cab-bts, #lado", fora=["Ana", "Beto", "GerencIA"], aceitos=[
            (r"^toque: .*uso-bar", "as 7 barras do Uso da IA dividem a largura do celular de 320 px"),
            (r"^cortado: .*sl-nome", "a lista da barra do lado: o nome inteiro está na tela Conversas"),
        ]).medir()
        self.assertEqual(erros, [], "\n" + "\n".join(erros))


if __name__ == "__main__":
    unittest.main()
