"""1.107.0: testes do relatório das rondas (dados e geração de PDF)."""
from datetime import datetime
import os
import sys
import unittest

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "correria", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

import relatorio  # noqa: E402


class TestRelatorioRondas(unittest.TestCase):
    def test_dados_e_pdf(self):
        agora = datetime(2026, 12, 8, 20, 0)
        hist = [
            {"ronda": "casa", "onde": "Cozinha", "em": "2026-12-06T10:00:00", "pessoa": "Ana", "perguntas": 4},
            {"ronda": "casa", "onde": "Sala", "em": "2026-12-07T18:30:00", "pessoa": "Beto", "perguntas": 3},
            {"ronda": "noite", "onde": "", "em": "2026-12-08T19:00:00", "pessoa": "Ana", "perguntas": 2},
            {"ronda": "casa", "onde": "Quarto", "em": "2026-10-01T10:00:00", "pessoa": "Ana", "perguntas": 3},
        ]
        disps = [
            {"id": "casa", "nome": "Ronda da casa"},
            {"id": "noite", "nome": "Ronda da noite"},
        ]
        prazo = [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Quarto", "dias": 68, "prazo": 30, "atrasada": True},
                 {"ronda": "noite", "nome": "Ronda da noite", "onde": "", "dias": 0, "prazo": 1, "atrasada": False}]
        d = relatorio.dados_relatorio(hist, disps, prazo, prazos={"casa": 30, "noite": 1}, periodo="30d", agora=agora)
        self.assertEqual(d["resumo"]["feitas"], 3)
        self.assertEqual(d["resumo"]["atrasadas"], 1)
        self.assertEqual(d["resumo"]["em_dia"], 1)
        self.assertEqual(d["atrasadas"], [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Quarto", "dias": 68, "prazo": 30}])
        self.assertEqual(d["resumo"]["comodos"], 2)
        self.assertEqual(d["resumo"]["perguntas"], 9)
        self.assertEqual(d["por_ronda"][0]["id"], "casa")
        self.assertEqual(d["por_ronda"][0]["vezes"], 2)
        self.assertEqual(len(d["por_pessoa"]), 2)

        d_noite = relatorio.dados_relatorio(hist, disps, prazo, periodo="30d", ronda_id="noite", agora=agora)
        self.assertEqual(d_noite["resumo"]["feitas"], 1)
        self.assertEqual((d_noite["resumo"]["atrasadas"], d_noite["resumo"]["em_dia"], d_noite["resumo"]["com_prazo"]), (0, 1, 1))

        pdf_bytes = relatorio.gerar_pdf(d, cor="#FF5A4F", agora=agora)
        # 1.142.2 (o dono: «nesses titulos chamar só de Relatório, vale para todos os apps»): o título do arquivo também
        self.assertIn(b"(Relat", pdf_bytes)
        self.assertNotIn(b"rondas \\267 CorrerIA", pdf_bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        self.assertGreater(len(pdf_bytes), 500)

    def test_1_108_cabecalho_e_pe_da_familia(self):
        """1.108.0: o cabeçalho dos relatórios dos apps e, no pé de cada página, a marca da CorrerIA Code com o número."""
        agora = datetime(2026, 12, 8, 20, 0)
        hist = [
            {"ronda": "casa", "onde": f"Cômodo {i % 9}", "em": f"2026-12-0{1 + i % 8}T10:00:00", "pessoa": "Ana" if i % 2 else "Beto", "perguntas": 2}
            for i in range(90)
        ]
        disps = [{"id": "casa", "nome": "Ronda da casa"}]
        d = relatorio.dados_relatorio(hist, disps, [], periodo="30d", agora=agora)
        textos, poligonos = [], []
        orig_texto, orig_pol = relatorio.pdf.Documento.texto, relatorio.pdf.Documento.poligono

        def texto(doc, x, y, s, *a, **k):
            textos.append((len(doc.paginas), s))
            return orig_texto(doc, x, y, s, *a, **k)

        def poligono(doc, pontos, *a, **k):
            poligonos.append(len(pontos))
            return orig_pol(doc, pontos, *a, **k)

        relatorio.pdf.Documento.texto, relatorio.pdf.Documento.poligono = texto, poligono
        try:
            relatorio.gerar_pdf(d, cor="#2F6FED", agora=agora)
        finally:
            relatorio.pdf.Documento.texto, relatorio.pdf.Documento.poligono = orig_texto, orig_pol
        so = [s for _, s in textos]
        self.assertIn("Relatório", so)
        self.assertIn("Correr", so)
        self.assertIn("IA", so)
        self.assertIn("· os apps na Conversa, no WhatsApp e em outras IAs", so)
        self.assertIn("90 rondas feitas · 09/11/2026 a 08/12/2026 · 08/12/2026 às 20:00", so)
        self.assertFalse(any("RELATÓRIO DE RONDAS" in s or s == "CorrerIA Code · CorrerIA" for s in so))
        n = so.count("DESENVOLVIMENTO DE SOFTWARES")
        self.assertGreater(n, 1)  # 90 rondas no histórico: mais de uma página, a marca em cada uma
        self.assertEqual(so.count(" Code"), n)
        # 1.158.0: da segunda folha em diante, a linha do alto diz de que relatório é (como nos outros apps)
        self.assertEqual([k for k, s in textos if s == "Relatório · CorrerIA"], list(range(2, n + 1)))
        self.assertIn(f"página 1 de {n}", so)
        self.assertIn(f"página {n} de {n}", so)
        # a marca: o quadrado de cantos redondos (28 pontos) e o raio (6), no cabeçalho e em cada pé
        self.assertEqual(poligonos.count(28), n + 1)
        self.assertEqual(poligonos.count(len(relatorio.RAIO)), n + 1)

    def test_1_108_uma_pagina_sem_o_numero(self):
        agora = datetime(2026, 12, 8, 20, 0)
        d = relatorio.dados_relatorio([{"ronda": "casa", "onde": "Sala", "em": "2026-12-07T18:30:00", "pessoa": "Ana", "perguntas": 1}],
                                      [{"id": "casa", "nome": "Ronda da casa"}], [], periodo="30d", ronda_id="casa", agora=agora)
        textos = []
        orig = relatorio.pdf.Documento.texto
        relatorio.pdf.Documento.texto = lambda doc, x, y, s, *a, **k: (textos.append(s), orig(doc, x, y, s, *a, **k))[1]
        try:
            relatorio.gerar_pdf(d, agora=agora)
        finally:
            relatorio.pdf.Documento.texto = orig
        self.assertIn("DESENVOLVIMENTO DE SOFTWARES", textos)
        self.assertTrue(any(s.startswith("Ronda da casa · 1 ronda feita · ") for s in textos))
        self.assertFalse(any(s.startswith("página ") for s in textos))



class TestGraficosDaCasaNoPdf(unittest.TestCase):
    """1.127.0 (o dono, à análise das IAs: «pode fazer o 1, 2, 3, 4, 5, 6»): os gráficos da casa no PDF do Relatório, os mesmos
    dos Gráficos (o indicadores.tela; os números inventados do tests/test_indicadores.py: Ana, Beto, Carla, Davi, o Banco Sol)."""

    def textos(self, casa):
        import tests.test_indicadores as TI
        import indicadores as I
        agora = datetime(2026, 12, 14, 9, 0)
        d = relatorio.dados_relatorio([], [{"id": "casa", "nome": "Ronda da casa"}], [], agora=agora)
        if casa is not None:
            d["casa"] = casa
        textos, icones = [], []
        orig_t, orig_q = relatorio.pdf.Documento.texto, relatorio.pdf.Documento.icone_quadro
        relatorio.pdf.Documento.texto = lambda doc, x, y, s, *a, **k: (textos.append((s, a[2] if len(a) > 2 else k.get("cor"))), orig_t(doc, x, y, s, *a, **k))[1]
        relatorio.pdf.Documento.icone_quadro = lambda doc, x, y, lado, svg, *a, **k: (icones.append(svg), orig_q(doc, x, y, lado, svg, *a, **k))[1]
        try:
            pdf_bytes = relatorio.gerar_pdf(d, agora=agora)
        finally:
            relatorio.pdf.Documento.texto, relatorio.pdf.Documento.icone_quadro = orig_t, orig_q
        self.assertTrue(pdf_bytes.startswith(b"%PDF-1.4"))
        return textos, icones, TI, I

    def test_os_cinco_como_na_tela(self):
        import tests.test_indicadores as TI
        import indicadores as I
        apps = [I.limpar(TI.gerencia(), {"app": "gerencia", "nome": "GerencIA"}), I.limpar(TI.cronologia(), {"app": "cronologia", "nome": "CronologIA"}),
                I.limpar(TI.odisseia(), {"app": "odisseia", "nome": "OdisseIA"})]
        faltam = [{"app": "inventario", "nome": "InventarIA", "porque": "Atualize o InventarIA para ver os números dele.", "velho": True}]
        casa = I.tela({"apps": apps, "faltam": faltam})
        self.assertEqual([g["id"] for g in casa], ["saude_da_casa", "carga_por_pessoa", "o_que_piorou", "orcamento_realizado", "acaba_14_dias"])
        textos, icones, _, _ = self.textos(casa)
        so = [s for s, _ in textos]
        cor = dict(textos)
        for t in ("Gráficos da casa", "Saúde da casa", "Carga por pessoa", "O que piorou no mês", "Orçamento × realizado",
                  "O que acontece em 14 dias", "62", "de 100", "Renda comprometida", "Ana", "Beto", "Carla", "Davi", "de 62% para 70%", "Mercado",
                  "a média do gasto da casa nos 3 últimos meses", "Caixa negativo"):
            self.assertIn(t, so, t)
        self.assertFalse(any("o período e a ronda" in s for s in so), "1.137.0: sem a nota dos gráficos da casa")
        self.assertIn("3 números pedem atenção, 2 no GerencIA.", " ".join(so))
        for frase in ("1 de 3 pede atenção", "2 de 3 pedem atenção", "Em 30 dias: 30 feitas e 120 pontos."):  # 1.158.0
            self.assertIn(frase, so)
        self.assertNotIn("A casa está em", " ".join(so), "1.158.0: a nota vai no número grande")
        self.assertTrue(any(s.startswith("R$ 1.300 de R$ 950") for s in so), "o realizado contra a média")
        self.assertEqual(so.count("Atualize o InventarIA para ver os números dele."), 3, "o porquê na Saúde, no O que piorou e no O que acaba")
        self.assertEqual(cor["de 62% para 70%"], relatorio.pdf.cor_rgb("#C62828"), "o que piorou em vermelho")
        for ic in ("activity", "users", "trending-up", "wallet", "hourglass"):
            self.assertIn(relatorio.ICONES[ic], icones, ic)

    def test_o_vazio_e_sem_os_apps(self):
        import indicadores as I
        casa = I.tela({"apps": [{"app": "memoria", "nome": "MemorIA", "itens": [{"id": "dias_sem_escrever", "titulo": "Dias sem escrever", "valor": 2,
                                                                                    "unidade": "", "sinal": "bom", "detalhe": ""}], "mensal": []}], "faltam": []})
        textos, _, _, _ = self.textos(casa)
        so = [s for s, _ in textos]
        self.assertIn("O gráfico aparece com 2 meses fechados de histórico.", " ".join(so), "o porquê, como na tela")
        textos, _, _, _ = self.textos(None)
        self.assertNotIn("Gráficos da casa", [s for s, _ in textos], "sem os apps, sem a seção")


class TestIconesNoPdf(unittest.TestCase):
    """O dono: "nos relatórios pdf não tem os icones, igual da tela mesmo, pq? isso vale para todos os apps": os números
    com o ícone num quadrado e o anel do Em dia, e cada seção com o ícone dela, os mesmos da tela."""

    def test_os_icones_e_o_anel(self):
        agora = datetime(2026, 12, 8, 20, 0)
        hist = [{"ronda": "casa", "onde": "Sala", "em": "2026-12-07T18:30:00", "pessoa": "Ana", "perguntas": 3},
                {"ronda": "noite", "onde": "", "em": "2026-12-08T19:00:00", "pessoa": "Beto", "perguntas": 2}]
        disps = [{"id": "casa", "nome": "Ronda da casa"}, {"id": "noite", "nome": "Ronda da noite"}]
        prazo = [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Quarto", "dias": 40, "prazo": 30, "atrasada": True},
                 {"ronda": "casa", "nome": "Ronda da casa", "onde": "Sala", "dias": 1, "prazo": 30, "atrasada": False}]
        d = relatorio.dados_relatorio(hist, disps, prazo, prazos={"casa": 30, "noite": 1}, periodo="30d", agora=agora)
        self.assertEqual((d["resumo"]["em_dia"], d["resumo"]["atrasadas"]), (1, 1))
        desenhos, orig = [], relatorio.pdf.Documento.icone
        relatorio.pdf.Documento.icone = lambda doc, x, y, tam, svg, *a, **k: (desenhos.append(svg), orig(doc, x, y, tam, svg, *a, **k))[1]
        try:
            relatorio.gerar_pdf(d, agora=agora)
        finally:
            relatorio.pdf.Documento.icone = orig
        I = relatorio.ICONES
        for nome in ("ronda", "alert", "check", "casa", "users", "clock"):
            self.assertIn(I[nome], desenhos, nome)
        self.assertIn(relatorio.anel_svg(1, 2), desenhos, "o anel das rondas em dia")

    def test_em_dia_so_das_que_tem_prazo(self):
        """1.158.0: o Em dia contava todas as rondas, até as sem prazo e as nunca feitas (13 numa casa em que só a Ronda da casa
        foi feita), e o anel somava rondas com cômodos (13/16)."""
        agora = datetime(2026, 12, 8, 20, 0)
        hist = [{"ronda": "casa", "onde": "Sala", "em": "2026-12-07T18:30:00", "pessoa": "Ana", "perguntas": 1}]
        disps = [{"id": "casa", "nome": "Ronda da casa"}] + [{"id": f"r{i}", "nome": f"Ronda {i}"} for i in range(12)]

        def textos(prazo):
            d = relatorio.dados_relatorio(hist, disps, prazo, agora=agora)
            so, desenhos, orig_t, orig_i = [], [], relatorio.pdf.Documento.texto, relatorio.pdf.Documento.icone
            relatorio.pdf.Documento.texto = lambda doc, x, y, s, *a, **k: (so.append(s), orig_t(doc, x, y, s, *a, **k))[1]
            relatorio.pdf.Documento.icone = lambda doc, x, y, tam, svg, *a, **k: (desenhos.append(svg), orig_i(doc, x, y, tam, svg, *a, **k))[1]
            try:
                relatorio.gerar_pdf(d, agora=agora)
            finally:
                relatorio.pdf.Documento.texto, relatorio.pdf.Documento.icone = orig_t, orig_i
            return d["resumo"], so, desenhos
        comodo = lambda nome, dias: {"ronda": "casa", "nome": "Ronda da casa", "onde": nome, "dias": dias, "prazo": 30, "atrasada": dias > 30}
        r, so, desenhos = textos([comodo("Sala", 1), comodo("Cozinha", 2), comodo("Quarto", 3), comodo("Varanda", 41), comodo("Garagem", 50), comodo("Banheiro", 60)])
        self.assertEqual((r["em_dia"], r["com_prazo"], r["atrasadas"]), (3, 6, 3))
        for t in ("de 6 com prazo", "3/6", "precisam de atenção", "1 etapa"):
            self.assertIn(t, so)
        self.assertIn(relatorio.anel_svg(3, 6), desenhos)
        # sem nenhum prazo: nem o anel, nem o «tudo em dia»
        r, so, desenhos = textos([])
        self.assertEqual((r["em_dia"], r["com_prazo"], r["atrasadas"]), (0, 0, 0))
        self.assertIn("nenhuma com prazo ainda", so)
        self.assertIn("nenhum prazo vencido", so)
        self.assertNotIn("0/0", so)

    def test_o_titulo_da_secao_nunca_fica_sozinho_no_pe(self):
        """1.158.0: com qualquer tanto de linhas em cima, o título de cada seção vai com a primeira linha dela."""
        agora = datetime(2026, 12, 8, 20, 0)
        orig = relatorio.pdf.Documento.texto
        for n in range(18, 32):
            hist = [{"ronda": f"r{i}", "onde": "Sala", "em": "2026-12-07T18:30:00", "pessoa": "Ana", "perguntas": 1} for i in range(n)]
            d = relatorio.dados_relatorio(hist, [{"id": f"r{i}", "nome": f"Ronda {i}"} for i in range(n)], [], agora=agora)
            textos = []
            relatorio.pdf.Documento.texto = lambda doc, x, y, s, *a, **k: (textos.append((len(doc.paginas), s)), orig(doc, x, y, s, *a, **k))[1]
            try:
                relatorio.gerar_pdf(d, agora=agora)
            finally:
                relatorio.pdf.Documento.texto = orig
            k = next(i for i, (_, s) in enumerate(textos) if s == "Por cômodo")
            self.assertEqual(textos[k][0], textos[k + 1][0], f"com {n} rondas, o «Por cômodo» ficou sozinho no pé da folha")

    def test_o_anel(self):
        self.assertEqual(relatorio.anel_svg(0, 3), "")
        self.assertEqual(relatorio.anel_svg(0, 0), "")
        self.assertEqual(relatorio.anel_svg(3, 3), '<circle cx="12" cy="12" r="10"/>')
        self.assertIn("A10 10 0 0 1 22.000 12.000", relatorio.anel_svg(1, 4), "um quarto: o arco pequeno até as 3 horas")
        self.assertIn(" 1 1 ", relatorio.anel_svg(3, 4), "três quartos: o arco grande")

if __name__ == "__main__":
    unittest.main()
