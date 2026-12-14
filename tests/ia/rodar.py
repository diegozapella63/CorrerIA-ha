"""1.126.0: as 25 perguntas de teste (perguntas.json) na IA de verdade do Home Assistant, à mão (não roda no GitHub).

    CORRERIA_TESTE_HA=http://homeassistant.local:8123 CORRERIA_TESTE_TOKEN=<token de longa duração> python3 tests/ia/rodar.py
    (CORRERIA_TESTE_IA=ai_task.<a sua> escolhe a IA; sem ela, a padrão do Home Assistant)

O endereço e o token vêm só das variáveis de ambiente e não são gravados em lugar nenhum. As ferramentas são as de verdade
dos apps ao lado desta pasta (../gerencia-ha, ../cronologia-ha…; sem um deles, os nomes do familia.py), mas o que elas
devolvem é inventado (familia.RESULTADOS): o teste mede a escolha da IA, não os dados da casa. Para cada pergunta: as
ferramentas que ela chamou, as rodadas, o tamanho do pedido de cada rodada e a resposta; no fim, a nota (vale a pergunta em
que ela chamou pelo menos uma das esperadas; sem esperadas, a que não chamou nenhuma de gravar). --saida grava o resultado em
JSON (sem o token); --so 1,4,10 roda só essas.

1.132.0: com ANTHROPIC_API_KEY, as mesmas perguntas também no Claude direto (direto.Claude; CORRERIA_TESTE_CLAUDE_MODELO
escolhe o modelo); 1.133.0: com GEMINI_API_KEY, no Gemini direto (direto.Gemini, com o Sentido; CORRERIA_TESTE_GEMINI_MODELO), com o custo de verdade (os tokens e a tabela do provedores.py). Cada IA só roda com a chave dela (o Home
Assistant, com CORRERIA_TESTE_HA e CORRERIA_TESTE_TOKEN); --ia escolhe uma. A calibração de verdade ainda não foi feita."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(AQUI))

import familia  # noqa: E402

# como ler a lista de verdade de cada app, a partir da pasta da família (a de cima deste repositório)
PYTHON = {"gerencia": ("gerencia-ha/gerencia/app", "ferramentas", "lista()", "INSTRUCOES"),
          "inventario": ("inventario-ha/inventario/app", "ferramentas", "lista()", "INSTRUCOES"),
          "odisseia": ("OdisseIA/odisseia/app", "ferramentas", "lista()", "INSTRUCOES"),
          "economia": ("economia-ha/economia/app", "server", "FERRAMENTAS_CORRERIA", "INSTRUCOES_CORRERIA")}
NODE = {"cronologia": ("cronologia-ha/cronologia/rootfs/app/lib/ferramentas.js", "lista"),
        "resolvia": ("resolvia-ha/resolvia/rootfs/app/lib/ferramentas.js", "toolList"),
        "memoria": ("memoria-ha/memoria/rootfs/app/lib/ferramentas.js", "listTools")}
# tudo ligado (o «on» de cada app: um objeto que diz sim a qualquer recurso); o MemorIA devolve {instrucoes, ferramentas}
JS = ("const [, url, fn] = process.argv; const m = await import(url); "
      "const on = new Proxy({}, {get: (t, k) => (typeof k === 'string' && k !== 'then') ? true : undefined}); const v = m[fn](on); "
      "console.log(JSON.stringify(Array.isArray(v) ? {instrucoes: m.INSTRUCOES || '', ferramentas: v} : v));")


def _rodar(cmd, cwd, env):
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
    linhas = [x for x in r.stdout.splitlines() if x.startswith("{")]
    if r.returncode or not linhas:
        raise RuntimeError((r.stderr or r.stdout).strip()[-300:])
    return json.loads(linhas[-1])


def catalogo_real(familia_dir):
    """{app: {nome, assunto, instrucoes, ferramentas}}: as de verdade de cada app que der para ler; as outras, as de teste."""
    cat, origem = familia.catalogo_de_teste(), {}
    tmp = tempfile.mkdtemp(prefix="correria-ia-")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **{k: os.path.join(tmp, k.lower()) for k in (
        "OFERTAS_DATA", "OFERTAS_SHARE", "OFERTAS_MEDIA", "GERENCIA_DATA", "GERENCIA_SHARE", "INVENTARIO_DATA", "INVENTARIO_SHARE",
        "ODISSEIA_DATA", "ODISSEIA_SHARE")})
    for app, (pasta, mod, lista, instr) in PYTHON.items():
        codigo = (f"import json, sys; sys.path.insert(0, {str(familia_dir / pasta)!r}); import {mod} as m; "
                  f"print(json.dumps({{'instrucoes': getattr(m, {instr!r}, ''), 'ferramentas': m.{lista}}}, ensure_ascii=False, default=str))")
        try:
            v = _rodar([sys.executable, "-c", codigo], tmp, env)
            cat[app].update(instrucoes=str(v["instrucoes"] or cat[app]["instrucoes"]), ferramentas=v["ferramentas"])
            origem[app] = "de verdade"
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
            origem[app] = f"de teste ({str(e)[-120:]})"
    for app, (arq, fn) in NODE.items():
        try:
            v = _rodar(["node", "--input-type=module", "-e", JS, (familia_dir / arq).as_uri(), fn], tmp, env)
            cat[app].update(instrucoes=str(v["instrucoes"] or cat[app]["instrucoes"]), ferramentas=v["ferramentas"])
            origem[app] = "de verdade"
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
            origem[app] = f"de teste ({str(e)[-120:]})"
    for c in cat.values():  # como o apps.Apps.ferramentas deixa
        c["ferramentas"] = [dict(f, grava=f.get("grava") is True, apaga=f.get("apaga") is True, anexo=f.get("anexo") or [],
                                 entrada=f.get("entrada") if isinstance(f.get("entrada"), dict) else {"type": "object", "properties": {}})
                            for f in c["ferramentas"] if isinstance(f, dict) and f.get("nome")]
    return cat, origem


def chamar_ia(base, token, entidade):
    def chamar(instrucoes):
        corpo = {"task_name": "CorrerIA (perguntas de teste)", "instructions": instrucoes, **({"entity_id": entidade} if entidade else {})}
        req = urllib.request.Request(base.rstrip("/") + "/api/services/ai_task/generate_data?return_response", data=json.dumps(corpo).encode(),
                                     method="POST", headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=150) as r:
                dados = ((json.loads(r.read() or b"{}") or {}).get("service_response") or {}).get("data")
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise familia.ia.ErroIA(f"O Home Assistant não respondeu ({getattr(e, 'reason', e)}).") from None
        if dados is None:
            raise familia.ia.ErroIA("A IA não devolveu nada.")
        return dados
    return chamar


def nota(q, chamadas, pendente):
    """1 se chamou pelo menos uma das esperadas (sem esperadas: nenhuma de gravar), senão 0."""
    if q["ferramentas"]:
        return int(bool(set(q["ferramentas"]) & set(chamadas)))
    return int(not pendente)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--so", default="", help="só estas perguntas (1,4,10)")
    ap.add_argument("--canal", default="correria", choices=("correria", "whatsapp"), help="a conversa da tela (correria) ou o WhatsApp")
    ap.add_argument("--saida", default="", help="grava o resultado neste arquivo JSON")
    ap.add_argument("--ia", default="", choices=("", "ha", "claude", "gemini"), help="só esta IA (sem: todas as que têm a chave)")
    a = ap.parse_args()
    base, token = os.environ.get("CORRERIA_TESTE_HA", ""), os.environ.get("CORRERIA_TESTE_TOKEN", "")
    ias = [x for x, ok in (("ha", base and token), ("claude", os.environ.get("ANTHROPIC_API_KEY")), ("gemini", os.environ.get("GEMINI_API_KEY")))
           if ok and a.ia in ("", x)]
    if not ias:
        sys.exit("Falta a chave de uma IA: CORRERIA_TESTE_HA e CORRERIA_TESTE_TOKEN (o Home Assistant), ANTHROPIC_API_KEY (o Claude direto) "
                 "ou GEMINI_API_KEY (o Gemini direto).")
    from tests.base import importar_servidor
    S = importar_servidor()  # as ferramentas do próprio CorrerIA, como estão no server.py (com as pastas num lugar temporário)
    proprias = [(p[0], lambda args, pessoa: "Feito (teste).") for p in S.FERR.proprias]
    cat, origem = catalogo_real(RAIZ.parent)
    for app, o in origem.items():
        print(f"{app}: {o}")
    so = {int(x) for x in a.so.split(",") if x.strip().isdigit()}
    chamar = chamar_ia(base, token, os.environ.get("CORRERIA_TESTE_IA", "")) if "ha" in ias else None
    resumo = {}
    for qual in ias:
        resumo[qual] = rodar_ia(qual, a, so, cat, proprias, chamar, S)
    for qual, x in resumo.items():
        print(f"{qual}: {x['nota']} de {x['de']} · US$ {x['usd']:.4f}" + (" (a IA do Home Assistant não diz o custo)" if qual == "ha" else ""))
    if a.saida:
        Path(a.saida).write_text(json.dumps({"origem": origem, "ias": resumo}, ensure_ascii=False, indent=1), encoding="utf-8")


def rodar_ia(qual, a, so, cat, proprias, chamar, S):
    """As perguntas numa IA: ha (a do Home Assistant), claude ou gemini (o direto, com o custo de verdade)."""
    import direto
    import provedores as P
    gasto = []
    modelo = os.environ.get("CORRERIA_TESTE_CLAUDE_MODELO", P.CLAUDE_PADRAO)
    modelo_g = os.environ.get("CORRERIA_TESTE_GEMINI_MODELO", P.GEMINI_PADRAO)
    vetores = os.path.join(tempfile.gettempdir(), "correria-ia-vetores.json")  # os vetores das ferramentas, de uma vez para a outra
    print(f"\n== {qual} ==")
    saida, pontos, total = [], 0, 0
    for q in familia.perguntas():
        if q.get("sem_ia") or (so and q["n"] not in so):
            continue
        ferr = familia.ferramentas(catalogo=json.loads(json.dumps(cat)), desligados=q.get("desligados", ()), fora_do_ar=q.get("fora_do_ar", ()),
                                   proprias=proprias)
        pesquisas = []
        ag = familia.ia.Agente(ferr, chamar, lambda *x: None, pesquisar=lambda t: pesquisas.append(t) or "(teste) R$ 5,40 hoje.", lembrancas=lambda: [])
        hist, anexo, foco = familia.montar(q, ferr)
        info, comeco = {}, time.time()
        motor = (direto.Claude(os.environ["ANTHROPIC_API_KEY"], modelo, log=lambda *x: None,
                               registrar=lambda tipo, m, u, s, erro: gasto.append(P.custo(m, u))) if qual == "claude" else
                 direto.Gemini(os.environ["GEMINI_API_KEY"], modelo_g, log=lambda *x: None, registrar=lambda tipo, m, u, s, erro: gasto.append(P.custo(m, u)),
                               sentido=direto.Sentido(os.environ["GEMINI_API_KEY"], vetores, log=lambda *x: None,
                                                      registrar=lambda tipo, m, u, s, erro: gasto.append(P.custo(m, u)))) if qual == "gemini" else None)
        try:
            r = ag.responder(hist, {"id": "person.ana", "nome": "Ana"}, a.canal, "CorrerIA", datetime.now(), anexo=anexo,
                             foto="foto JPG" if anexo else "", foco=foco, info=info, motor=motor)
        except (familia.ia.ErroIA, P.ErroProvedor) as e:
            r = {"resposta": f"ERRO: {e}", "pendente": []}
        chamadas = [f for f, _ in ferr.apps.chamadas] + ["internet_pesquisar"] * bool(pesquisas) + [p["ferramenta"] for p in r.get("pendente") or []]
        n = nota(q, chamadas, r.get("pendente"))
        pontos, total = pontos + n, total + 1
        letras = info.get("letras") or []
        saida.append({"n": q["n"], "pergunta": q["pergunta"], "esperadas": q["ferramentas"], "chamou": chamadas, "nota": n,
                      "rodadas": len(letras), "letras": letras, "tokens": [round(x / 4) for x in letras], "ferramentas": info.get("ferramentas"),
                      "todas": info.get("todas"), "motivo": info.get("motivo"), "segundos": round(time.time() - comeco, 1), "resposta": r.get("resposta")})
        x = saida[-1]
        print(f"{'OK ' if n else 'NÃO'} {q['n']:>2}. {q['pergunta'][:50]:<50} {len(letras)} rodada(s), "
              f"≈ {round(sum(letras) / max(1, len(letras)) / 4)} tokens/rodada, {x['ferramentas']}/{x['todas']} ferramentas; chamou: {', '.join(chamadas) or '-'}")
    print(f"\nNota ({qual}): {pontos} de {total}")
    return {"nota": pontos, "de": total, "usd": round(sum(gasto), 6), "perguntas": saida}


if __name__ == "__main__":
    main()
