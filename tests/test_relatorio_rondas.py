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


if __name__ == "__main__":
    unittest.main()
