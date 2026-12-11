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
        atras = [{"ronda": "casa", "nome": "Ronda da casa", "onde": "Quarto", "dias": 68, "prazo": 30}]
        d = relatorio.dados_relatorio(hist, disps, atras, prazos={"casa": 30, "noite": 1}, periodo="30d", agora=agora)
        self.assertEqual(d["resumo"]["feitas"], 3)
        self.assertEqual(d["resumo"]["atrasadas"], 1)
        self.assertEqual(d["resumo"]["em_dia"], 1)
        self.assertEqual(d["resumo"]["comodos"], 2)
        self.assertEqual(d["resumo"]["perguntas"], 9)
        self.assertEqual(d["por_ronda"][0]["id"], "casa")
        self.assertEqual(d["por_ronda"][0]["vezes"], 2)
        self.assertEqual(len(d["por_pessoa"]), 2)

        d_noite = relatorio.dados_relatorio(hist, disps, atras, periodo="30d", ronda_id="noite", agora=agora)
        self.assertEqual(d_noite["resumo"]["feitas"], 1)
        self.assertEqual(d_noite["resumo"]["atrasadas"], 0)

        pdf_bytes = relatorio.gerar_pdf(d, cor="#FF5A4F", agora=agora)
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
        self.assertIn("Relatório de rondas", so)
        self.assertIn("Correr", so)
        self.assertIn("IA", so)
        self.assertIn("· os apps no WhatsApp e em qualquer IA com MCP", so)
        self.assertIn("90 rondas feitas · 09/11/2026 a 08/12/2026 · 08/12/2026 às 20:00", so)
        self.assertFalse(any("RELATÓRIO DE RONDAS" in s or s == "CorrerIA Code · CorrerIA" for s in so))
        n = so.count("DESENVOLVIMENTO DE SOFTWARES")
        self.assertGreater(n, 1)  # 90 rondas no histórico: mais de uma página, a marca em cada uma
        self.assertEqual(so.count(" Code"), n)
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


if __name__ == "__main__":
    unittest.main()
