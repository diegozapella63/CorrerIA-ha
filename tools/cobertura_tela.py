#!/usr/bin/env python3
"""Cobertura da tela do CorrerIA (correria/app/www/app.js): linhas, caminhos e funções, pelos testes que desenham a
tela no Chromium (tests/test_tela*.py). A medida é a do tests/cobertura_tela.py (o V8 pelo CDP, igual em todos os apps
em Python da família).

    python3 tools/cobertura_tela.py                   roda os testes da tela e mostra a tabela
    python3 tools/cobertura_tela.py --linhas          e as linhas e os caminhos que nenhum teste percorre
    python3 tools/cobertura_tela.py --funcoes         e as funções que nenhum teste chama
    python3 tools/cobertura_tela.py --juntar PASTA    só junta o que um teste já mediu (COBERTURA_TELA=PASTA python3 -m unittest ...)
    python3 tools/cobertura_tela.py --minimo 95       falha (código 1) se linhas, caminhos ou funções ficarem abaixo de 95%
    python3 tools/cobertura_tela.py --resumo ARQ      também escreve a tabela em Markdown no ARQ (no GitHub: $GITHUB_STEP_SUMMARY)
"""
import argparse
import os
import shutil
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALVOS = [("app.js", r"/app\.js$", os.path.join(RAIZ, "correria", "app", "www", "app.js"))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--linhas", action="store_true")
    ap.add_argument("--funcoes", action="store_true")
    ap.add_argument("--minimo", type=float, default=0)
    ap.add_argument("--padrao", default="test_tela*.py")
    ap.add_argument("--juntar", default="")
    ap.add_argument("--resumo", default="")
    a = ap.parse_args()

    sys.path.insert(0, RAIZ)
    falhou = False
    pasta = a.juntar
    if not pasta:
        pasta = tempfile.mkdtemp(prefix="cobertura-tela-")
        os.environ["COBERTURA_TELA"] = pasta
        from tests import cobertura_tela
        cobertura_tela.ligar(pasta)
        suite = unittest.defaultTestLoader.discover(os.path.join(RAIZ, "tests"), pattern=a.padrao, top_level_dir=RAIZ)
        r = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
        falhou = bool(r.failures or r.errors)
        print(f"{r.testsRun} testes, {len(r.failures) + len(r.errors)} com falha")
    from tests import cobertura_tela
    menor = cobertura_tela.imprimir(cobertura_tela.juntar(pasta, ALVOS), a.linhas, a.funcoes, a.resumo)
    if not a.juntar:
        shutil.rmtree(pasta, ignore_errors=True)
    if falhou:
        sys.exit(1)
    if menor < a.minimo:
        print(f"Cobertura da tela {menor:.1f}% abaixo do mínimo de {a.minimo:g}%.")
        sys.exit(1)


if __name__ == "__main__":
    main()
