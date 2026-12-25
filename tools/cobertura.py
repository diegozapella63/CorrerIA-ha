#!/usr/bin/env python3
"""Cobertura de linhas dos testes do CorrerIA, só com a biblioteca padrão (como o app; a mesma ferramenta do EconomIA).

Roda os testes unitários e de integração (tests/test_*.py) com um rastreador ligado só nos arquivos do app
(correria/app/*.py) e conta, para cada arquivo, quantas linhas que executam código os testes percorreram.
O servidor da tela (test_tela.py) roda numa thread do próprio teste, então entra na conta.

    python3 tools/cobertura.py                 resumo por arquivo
    python3 tools/cobertura.py --linhas        e as linhas que nenhum teste percorre
    python3 tools/cobertura.py --minimo 85     falha (código 1) se a cobertura total ficar abaixo de 85%
    python3 tools/cobertura.py --resumo ARQ    também escreve a tabela em Markdown no ARQ (no GitHub: $GITHUB_STEP_SUMMARY)

No GitHub (1.169.0), os testes rodam uma vez só, já medidos, em várias máquinas ao mesmo tempo, e uma última soma tudo:
    python3 tools/cobertura.py --parte 2 --partes 5 --guardar PASTA    só os testes da parte 2, com o nome de cada um; as linhas
                                                                       percorridas vão para a PASTA (falha com um teste pulado)
    python3 tools/cobertura.py --juntar PASTA --partes 5               soma as partes guardadas (falha se faltar alguma)
"""
import argparse
import glob
import json
import os
import sys
import threading
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(RAIZ, "correria", "app")
ALVOS = {os.path.join(APP, f) for f in os.listdir(APP) if f.endswith(".py")}


def linhas_de_codigo(caminho):
    """As linhas que executam algo (as que o Python marca nos objetos de código), sem as de docstring."""
    with open(caminho, encoding="utf-8") as f:
        fonte = f.read()
    raiz = compile(fonte, caminho, "exec")
    linhas, pilha = set(), [raiz]
    while pilha:
        co = pilha.pop()
        doc = co.co_consts[0] if co.co_consts and isinstance(co.co_consts[0], str) and co.co_name != "<module>" else None
        for _, _, n in co.co_lines():
            if n is not None and n > co.co_firstlineno - 1:
                linhas.add(n)
        if doc is not None:  # a docstring da função não é código
            linhas.discard(co.co_firstlineno + 1)
        pilha.extend(c for c in co.co_consts if hasattr(c, "co_lines"))
    texto = fonte.splitlines()
    return {n for n in linhas if n <= len(texto) and texto[n - 1].strip() and not texto[n - 1].strip().startswith("#")}


def faixas(ns):
    ns, out = sorted(ns), []
    for n in ns:
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(f"{a}" if a == b else f"{a}-{b}" for a, b in out)


def testes(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from testes(t)
        else:
            yield t


def da_parte(suite, parte, partes):
    """Os testes de uma das partes, na ordem de sempre: arquivos inteiros, do mais pesado para o mais leve, cada um para a parte com
    menos peso. O peso é quantos testes o arquivo tem, vezes 5 no que abre a tela num navegador. Cada máquina faz a mesma conta e
    fica com a sua. O arquivo que nem abriu (o _FailedTest) vai em todas."""
    por = {}
    for t in testes(suite):
        m = type(t).__module__
        por.setdefault("" if m.startswith("unittest.") else m, []).append(t)
    quebrados, pesos = por.pop("", []), {}
    for m, ts in por.items():
        with open(sys.modules[m].__file__, encoding="utf-8") as f:
            pesos[m] = len(ts) * (5 if "playwright" in f.read() else 1)
    carga, minha = [0] * partes, set()
    for m in sorted(por, key=lambda m: (-pesos[m], m)):
        n = carga.index(min(carga))
        carga[n] += pesos[m]
        if n == parte - 1:
            minha.add(m)
    return unittest.TestSuite([*quebrados, *(t for m in sorted(minha) for t in por[m])])


def roda(a):
    """(o resultado dos testes, {arquivo do app: as linhas percorridas})."""
    vistas = {c: set() for c in ALVOS}

    def local(frame, evento, arg):
        if evento == "line":
            vistas[frame.f_code.co_filename].add(frame.f_lineno)
        return local

    def global_(frame, evento, arg):
        if frame.f_code.co_filename in vistas:
            vistas[frame.f_code.co_filename].add(frame.f_lineno)
            return local
        return None

    sys.path.insert(0, RAIZ)
    # o rastreador liga antes de achar os testes: eles importam os módulos do app no começo do arquivo, e o que roda
    # na importação (imports, constantes, def e class) também conta
    threading.settrace(global_)
    sys.settrace(global_)
    try:
        suite = unittest.defaultTestLoader.discover(os.path.join(RAIZ, "tests"), pattern=a.padrao, top_level_dir=RAIZ)
        if a.parte:
            r = unittest.TextTestRunner(verbosity=2).run(da_parte(suite, a.parte, a.partes))
        else:
            with open(os.devnull, "w", encoding="utf-8") as nada:
                r = unittest.TextTestRunner(stream=nada, verbosity=0).run(suite)
    finally:
        sys.settrace(None)
        threading.settrace(None)
    return r, vistas


def guarda(a, r, vistas):
    """O que a parte mediu, para o --juntar."""
    os.makedirs(a.guardar, exist_ok=True)
    with open(os.path.join(a.guardar, f"linhas-{a.parte}.json"), "w", encoding="utf-8") as f:
        json.dump({"testes": r.testsRun, "linhas": {os.path.basename(c): sorted(v) for c, v in vistas.items()}}, f)


def junta(a):
    """(quantos testes, {arquivo do app: as linhas percorridas}) de todas as partes."""
    n, vistas = 0, {c: set() for c in ALVOS}
    for parte in range(1, a.partes + 1):
        arqs = glob.glob(os.path.join(a.juntar, "**", f"linhas-{parte}.json"), recursive=True)
        if len(arqs) != 1:
            sys.exit(f"Faltou a parte {parte} de {a.partes} em {a.juntar}.")
        with open(arqs[0], encoding="utf-8") as f:
            d = json.load(f)
        n += d["testes"]
        for c in ALVOS:
            vistas[c] |= set(d["linhas"][os.path.basename(c)])
    return n, vistas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--linhas", action="store_true")
    ap.add_argument("--minimo", type=float, default=0)
    ap.add_argument("--padrao", default="test_*.py")
    ap.add_argument("--resumo", default="")
    ap.add_argument("--parte", type=int, default=0)
    ap.add_argument("--partes", type=int, default=1)
    ap.add_argument("--guardar", default="")
    ap.add_argument("--juntar", default="")
    a = ap.parse_args()

    falhas = []
    if a.juntar:
        quantos, vistas = junta(a)
    else:
        r, vistas = roda(a)
        quantos, falhas = r.testsRun, r.failures + r.errors
        if a.guardar:
            guarda(a, r, vistas)
        if a.parte:
            for teste, motivo in r.skipped:
                print(f"FALHOU por ser pulado: {teste}: {motivo}")
            sys.exit(1 if falhas or r.skipped or r.unexpectedSuccesses else 0)

    total_cod = total_vis = 0
    print(f"{'arquivo':<12} {'linhas':>7} {'cobertas':>9} {'%':>7}")
    relatorio = []
    for c in sorted(ALVOS):
        cod = linhas_de_codigo(c)
        vis = vistas[c] & cod
        total_cod += len(cod)
        total_vis += len(vis)
        pct = 100 * len(vis) / len(cod) if cod else 100
        print(f"{os.path.basename(c):<12} {len(cod):>7} {len(vis):>9} {pct:>6.1f}%")
        relatorio.append((c, cod - vis))
    pct = 100 * total_vis / total_cod if total_cod else 100
    print(f"{'total':<12} {total_cod:>7} {total_vis:>9} {pct:>6.1f}%")
    print(f"{quantos} testes, {len(falhas)} com falha")
    for teste, erro in falhas:
        print(f"\nFALHOU {teste}\n{erro}")
    if a.resumo:
        with open(a.resumo, "a", encoding="utf-8") as f:
            f.write(f"### Cobertura de linhas: {pct:.1f}% ({quantos} testes)\n\n| arquivo | linhas | cobertas | % |\n|---|---:|---:|---:|\n")
            for c, faltam in relatorio:
                cod = linhas_de_codigo(c)
                f.write(f"| {os.path.basename(c)} | {len(cod)} | {len(cod) - len(faltam)} | {100 * (len(cod) - len(faltam)) / len(cod):.1f}% |\n")
            f.write(f"| **total** | {total_cod} | {total_vis} | **{pct:.1f}%** |\n\n")
    if a.linhas:
        for c, faltam in relatorio:
            if faltam:
                print(f"\n{os.path.basename(c)}: {faixas(faltam)}")
    if falhas:
        sys.exit(1)
    if pct < a.minimo:
        print(f"Cobertura {pct:.1f}% abaixo do mínimo de {a.minimo:g}%.")
        sys.exit(1)


if __name__ == "__main__":
    main()
