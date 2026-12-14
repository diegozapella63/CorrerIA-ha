"""1.131.0: a central do CorrerIA no Gemini e no Claude de verdade, à mão (não roda no GitHub nem nos testes).

    GEMINI_API_KEY=<a chave> ANTHROPIC_API_KEY=<a chave> python3 tests/ia/central_real.py

Só roda o provedor com a chave na variável de ambiente (as chaves não são gravadas em lugar nenhum). Confere: os vetores (o
par parecido mais perto que o diferente, na ordem), a busca com fonte (o texto e as fontes) e o gerar com a estrutura do
ai_task (o JSON no formato) em cada provedor, com os tokens e o custo estimado de cada chamada. Textos inventados. A
calibração de verdade (os limites, o custo por app num mês) ainda está por fazer."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "correria" / "app"))
import provedores as P  # noqa: E402

ESTRUTURA = {"produto": {"selector": {"text": {}}, "required": True, "description": "O nome do produto."},
             "categoria": {"selector": {"select": {"options": ["mercado", "farmácia", "casa"]}}, "required": True},
             "preco": {"selector": {"number": {}}, "description": "O preço em reais."}}
PEDIDO = "Leia a nota e diga o produto, a categoria e o preço: «Café torrado e moído 500 g ... R$ 18,90 — Mercado Exemplo»."


def linha(nome, modelo, uso, comeco, extra=""):
    print(f"  {nome:<22} {time.time() - comeco:5.1f} s  {uso.get('entrada', 0):>6} → {uso.get('saida', 0):>5} tokens"
          f"  US$ {P.custo(modelo, uso):.5f}  {extra}")


def gemini(chave):
    modelo = os.environ.get("GEMINI_MODELO") or P.GEMINI_PADRAO
    print(f"Gemini ({modelo}):")
    t = time.time()
    a, b, c = P.vetores(chave, ["café torrado e moído 500 g", "pó de café 500 gramas", "detergente de louça 500 ml"])
    perto, longe = sum(x * y for x, y in zip(a, b)), sum(x * y for x, y in zip(a, c))
    linha("vetores", P.VETOR_MODELO, {"entrada": 20}, t, f"parecido {perto:.3f} × diferente {longe:.3f} {'ok' if perto > longe else 'ERRO'}")
    t = time.time()
    r = P.buscar(chave, modelo, "Qual é a capital do Brasil?", "Responda numa frase.", "texto")
    linha("buscar", modelo, r["uso"], t, f"{len(r['fontes'])} fontes · {r['texto'][:60]!r}")
    t = time.time()
    dados, uso = P.gerar_gemini(chave, modelo, PEDIDO, ESTRUTURA, [])
    linha("gerar", modelo, uso, t, repr(dados))


def claude(chave):
    modelo = os.environ.get("CLAUDE_MODELO") or P.CLAUDE_PADRAO
    print(f"Claude ({modelo}):")
    t = time.time()
    P.testar_claude(chave)
    linha("testar (lista)", modelo, {}, t)
    t = time.time()
    dados, uso, usado = P.gerar_claude(chave, modelo, PEDIDO, ESTRUTURA, [])
    linha("gerar", usado, uso, t, repr(dados))


if __name__ == "__main__":
    feitos = 0
    for var, f in (("GEMINI_API_KEY", gemini), ("ANTHROPIC_API_KEY", claude)):
        if os.environ.get(var):
            f(os.environ[var])
            feitos += 1
    if not feitos:
        print(__doc__)
