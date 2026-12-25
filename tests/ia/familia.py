"""1.126.0: a família de mentira das perguntas de teste da IA (tests/ia/perguntas.json): os 7 apps com os nomes de verdade
das ferramentas (lidos dos apps na 1.126.0; as descrições são de enchimento, do tamanho das de verdade), a casa, um
apps.Apps de mentira e resultados com dados inventados (Ana, Beto, Carla, Davi; Banco Sol, Banco Coral; Mercado Solaris,
Mercado Lume). Serve ao teste do filtro (tests/test_ia_perguntas.py) e ao rodar.py (a IA de verdade)."""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(os.path.dirname(AQUI)), "correria", "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

import apps as A  # noqa: E402
import casa as C  # noqa: E402
import ferramentas as F  # noqa: E402
import ia  # noqa: E402
import rondas  # noqa: E402

PERGUNTAS = os.path.join(AQUI, "perguntas.json")
IMAGENS = ["image/jpeg", "image/png", "image/webp", "application/pdf"]

# app -> (as que leem, as que gravam); os nomes como cada app publica (sem o <app>_ da frente)
NOMES = {
    "gerencia": ("resumo agora lancamentos comparar_meses fora_do_padrao previsao_mes indicadores conta_de_luz cambio projecao "
                 "contas_a_pagar investimentos cadastros bancos_do_brasil faturas_do_email beneficios metas gastos_mes assinaturas "
                 "oportunidades dicas ler_arquivo identificar_beneficios horas conferir_agora procurar_beneficios beneficios_sozinho "
                 "depreciacao salario_por_hora mes_fecha cotas",
                 "fazer_backup lancar editar_lancamento alterar_lancamentos apagar_lancamento marcar_pago atualizar_investimento "
                 "transferir_investimento apagar_investimento novo_investimento ajustar_saldo lancar_fatura_do_email "
                 "ignorar_fatura_do_email editar_fixo encerrar_fixo usar_beneficio novo_beneficio editar_beneficio nova_meta editar_meta "
                 "novo_programa_milhas atualizar_milhas nova_categoria editar_categoria editar_banco regra_remetente dispensar_dica "
                 "lancar_horas apagar_horas nao_trabalhei avisos_do_que_vence novo_banco novo_fixo"),
    "economia": ("lista indicadores agora preco escolher_marca avaliar_produto historico_precos cep combustivel carrinho ofertas "
                 "promocoes roteiro cupons reposicao ler_arquivo lojas buscar_agora opcoes clube cotas preco_bom reclame_aqui",
                 "por_na_lista por_acabando tirar_da_lista comprei repor repor_dias reposto mudar_item nova_lista guardar_cupom mudar_loja "
                 "mudar_opcoes esconder_oferta nunca_mostrar desconto_loja escolher_loja apagar_cupom tirar_da_reposicao editar_lista "
                 "fazer_backup"),
    "inventario": ("resumo agora indicadores buscar_itens novidades ver_item anexos ler_arquivo avaliar pareceres recursos fipe "
                   "tarefas_do_item vendas amados_e_odiados opcoes buscar_recursos avaliar_varios preco_mercado cotas apagados",
                   "cadastrar_itens editar_item mover_itens alterar_itens conferir_novidades criar_tarefa_do_item concluir_tarefa_do_item "
                   "apagar_item novo_comodo comprei substituir_consumivel substituir_por_foto arquivar_consumivel gosto_consumivel "
                   "odiar_marca editar_comodo categoria cadastrar_por_foto anexar_foto apagar_pesquisa por_a_venda marcar_vendido "
                   "desfazer_venda receber_venda apagar_vendido duplicar_item tirar_fotos ordenar_comodos mudar_opcoes apps_novidades "
                   "apps_computador juntar_itens trazer_de_volta fazer_backup"),
    "cronologia": ("resumo agenda cadastros placar ler_arquivo ferias calendarios opcoes recompensas avisos pessoas anexos indicadores "
                   "feriados agora rotinas_esquecidas apagados voos cotas informacoes_medicas",
                   "criar_compromisso editar_compromisso apagar_compromisso marcar_feito pular mudar_dia dar_pontos definir_premio "
                   "premio_entregue alterar_rotinas mudar_extrato demeritos mudar_calendario mudar_opcoes levar_para_resolvia "
                   "trazer_tarefas trazer_de_volta copias_antigas gerenciar_voo remedio_em_casa fazer_backup"),
    "resolvia": ("resumo tarefas repeticoes pontos ler_arquivo comece_por_aqui relatorio opcoes anexos agora indicadores por_pessoa",
                 "criar_tarefa editar_tarefa concluir_tarefa apagar_tarefa anexar_foto nova_lista editar_lista alterar_tarefas "
                 "apagar_tarefas mudar_opcoes tirar_fotos apagar_repeticoes fazer_backup"),
    "memoria": ("resumo buscar ler_bloco ler_folha ler_arquivo opcoes agora lembretes_hoje indicadores",
                "nova_folha acrescentar editar_folha adicionar_link apagar_folha novo_bloco editar_bloco nova_categoria apagar_bloco "
                "editar_categoria marcar_no_agora alterar_blocos mudar_opcoes fazer_backup mandar_ao_notebook"),
    "odisseia": ("resumo agora buscar ver lista_pronta sugerir lendo buscar_livro proximo_episodio opcoes graficos indicadores novidades biblioteca precos cotas",
                 "adicionar adicionar_colecao marcar marcar_varios categoria apagar_varios apagar mudar_opcoes atualizar_titulo "
                 "desfazer_apagar fazer_backup"),
}
ANEXO = {"ler_arquivo", "cadastrar_por_foto", "anexar_foto", "substituir_por_foto"}
ANEXO_OPCIONAL = {("resolvia", "criar_tarefa")}
ENCHIMENTO = ("Descrição de teste do tamanho das de verdade: o que a ferramenta lê ou muda, os campos que aceita, o que devolve e "
              "quando usar, com os exemplos que o app costuma dar para a IA escolher certo entre as parecidas. ") * 3


def catalogo_de_teste():
    """{app: {nome, assunto, instrucoes, ferramentas}} com os nomes de verdade e as descrições de enchimento."""
    out = {}
    for k, nome, assunto in A.FAMILIA:
        le, grava = NOMES[k]
        fs = []
        for n, g in [(n, False) for n in le.split()] + [(n, True) for n in grava.split()]:
            f = {"nome": n, "titulo": n.replace("_", " ").capitalize(), "descricao": f"{n.replace('_', ' ').capitalize()}. {ENCHIMENTO}",
                 "entrada": {"type": "object", "properties": {"texto": {"type": "string", "description": "Um campo de teste."}},
                             "additionalProperties": False},
                 "grava": g, "apaga": g and n.startswith("apagar")}
            if n in ANEXO:
                f["anexo"] = IMAGENS
            if (k, n) in ANEXO_OPCIONAL:
                f.update(anexo=IMAGENS, anexo_opcional=True)
            fs.append(f)
        out[k] = {"nome": nome, "assunto": assunto, "instrucoes": f"{nome}: dicas de teste.", "ferramentas": fs}
    return out


RESULTADOS = {
    "gerencia_resumo": "Caixa: R$ 3.210,40 (Banco Sol R$ 2.100,40; Banco Coral R$ 1.110,00). Investido: R$ 12.000,00. Vencem em 7 dias: 2 contas, R$ 287,30.",
    "gerencia_previsao_mes": "Previsão do mês: gasto de R$ 6.900,00 contra a média de R$ 6.400,00 (8% acima).",
    "gerencia_contas_a_pagar": "3 contas: Luz R$ 187,40 (dia 15), Internet R$ 99,90 (dia 20), Cartão Banco Sol R$ 1.230,00 (dia 22).",
    "gerencia_comparar_meses": "Mercado: R$ 812,40 este mês contra R$ 690,10 no mesmo ponto do mês anterior (+18%).",
    "gerencia_gastos_mes": "Gastos do mês: Mercado R$ 812,40; Farmácia R$ 120,00; Luz R$ 187,40.",
    "inventario_buscar_itens": "1 item: Furadeira (Garagem), código I-0042.",
    "economia_promocoes": "2 itens da lista em oferta: Arroz 5 kg no Mercado Solaris R$ 22,90 (antes R$ 27,50); Café 500 g no Mercado Lume R$ 14,99.",
    "economia_preco": "Arroz 5 kg: Mercado Solaris R$ 22,90 (busca de hoje), Mercado Lume R$ 25,40.",
    "economia_historico_precos": "Arroz 5 kg: hoje R$ 22,90; média de 30 dias R$ 26,10; menor R$ 22,90.",
    "cronologia_agenda": "Ana: dentista em 18/12 às 14:30. Beto: reunião da escola em 19/12 às 19:00.",
    "resolvia_tarefas": "Tarefas: Ana: Comprar presente da Carla (prazo 20/12). Beto: Trocar a lâmpada da sala. Carla: Ligar para o Davi.",
    "correria_indicadores_da_casa": json.dumps({"apps": [{"app": "gerencia", "itens": [{"id": "renda_comprometida_pct", "titulo": "Renda comprometida",
                                                                                           "valor": 74, "unidade": "%", "sinal": "ruim"}]},
                                                         {"app": "resolvia", "itens": [{"id": "atrasadas", "titulo": "Atrasadas", "valor": 5, "sinal": "ruim"}]}]},
                                               ensure_ascii=False),
}


def resultado(fid, args):
    return RESULTADOS.get(fid) or f"{fid}: nada para mostrar agora (dados de teste)."


class AppsFalsos:
    """O apps.Apps com o catálogo à mão: os desligados ficam fora da lista e os fora do ar não respondem."""

    def __init__(self, catalogo, desligados=(), fora_do_ar=(), resposta=resultado):
        self.cat, self._desl, self.fora, self.resposta, self.chamadas = catalogo, set(desligados), set(fora_do_ar), resposta, []

    def lista(self, forcar=False):
        return [{"app": k, "nome": c["nome"], "assunto": c["assunto"], "rota": "", "ferramentas": "/api/integracao/ferramentas",
                 "url": "http://teste", "ip_url": "", "chave": "x", "versao": "", "recursos": {}, "anexos": [], "anexos_max": 1}
                for k, c in self.cat.items() if k not in self._desl]

    def desligados(self):
        return [{"app": k, "nome": n, "assunto": s} for k, n, s in A.FAMILIA if k in self._desl]

    def ferramentas(self, app, cache=60):
        if app["app"] in self.fora:
            raise A.ErroApp(f"Não consegui falar com o {app['nome']} (teste).")
        c = self.cat[app["app"]]
        return {"instrucoes": c["instrucoes"], "ferramentas": c["ferramentas"]}

    def usar(self, app, nome, argumentos, pessoa, cliente, timeout=60, anexo=None, anexos=None):
        fid = f"{app['app']}_{nome}"
        self.chamadas.append((fid, argumentos))
        return self.resposta(fid, argumentos)

    def perguntar(self, app, texto, historico, pessoa, **k):
        return f"{app['nome']}: resposta de teste."


class CasaFalsa:
    def usar(self, nome, args, pessoa):
        return f"casa_{nome}: feito (teste)."


def ferramentas(catalogo=None, desligados=(), fora_do_ar=(), proprias=(), resposta=resultado):
    """Um ferramentas.Ferramentas com a família de mentira, a casa e as ferramentas daqui (proprias: [(definição, função)])."""
    apps = AppsFalsos(catalogo or catalogo_de_teste(), desligados, fora_do_ar, resposta)
    casa = CasaFalsa()
    ferr = F.Ferramentas(apps, lambda *a: None, casa=lambda: casa, proprias=list(proprias))
    return ferr


def todas_do_agente(ferr, canal="correria"):
    """As ferramentas que o ia.Agente junta às dos apps (a pesquisa só fora do WhatsApp, e a de lembrar)."""
    return ferr.todas() + ([] if canal == "whatsapp" else [ia.PESQUISA]) + [ia.LEMBRAR]


NOTA_NAO = "(Não fiz a mudança que você propôs. Refaça pelo que eu disse; se precisar, leia o arquivo de novo.)"


def montar(q, ferr):
    """A pergunta como o server.py manda ao ia.Agente: (o histórico, o anexo, o foco). Uma etapa de ronda vira o pedido da etapa."""
    hist = [dict(m) for m in q.get("antes") or []]
    foco = set()
    texto = q["pergunta"]
    if q.get("ronda"):
        r = q["ronda"]
        e = rondas.etapa_de(r["ronda"], r["etapa"])
        texto = rondas.pedido(r["ronda"], r["etapa"], r.get("onde") or "", ferr.todas(), 1, 4)
        foco = {e["app"]}
    if q.get("pendente"):
        texto = f"{texto}\n{NOTA_NAO}"
    hist.append({"papel": "eu", "texto": texto})
    anexo = [{"tipo": q["foto"], "nome": "foto.jpg", "b64": "data:image/jpeg;base64,/9j/"}] if q.get("foto") else None
    return hist, anexo, foco


def perguntas():
    with open(PERGUNTAS, encoding="utf-8") as f:
        return json.load(f)["perguntas"]
