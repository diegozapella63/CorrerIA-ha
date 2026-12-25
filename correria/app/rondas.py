"""Rondas (1.18.0): um roteiro fixo que passa pelos apps, uma etapa de cada vez, dentro da Conversa da tela.

A primeira é a Ronda da casa: a pessoa escolhe um cômodo e o CorrerIA passa pelas tarefas (ResolvIA), pelos itens e pelos
consumíveis (InventarIA) e pelas compras (EconomIA), uma pergunta de cada vez. A ordem e as perguntas são fixas, daqui; a IA só lê o app da etapa
(com as ferramentas dele), diz o que há e faz a pergunta, e depois transforma a resposta da pessoa em mudanças, que
continuam esperando o "sim", como em toda a Conversa. Cada etapa só existe se o app está ligado ao CorrerIA e oferece a
ferramenta de que ela precisa: assim a ronda respeita o que está ligado em cada app (um app sem os cômodos não filtra por
cômodo; o InventarIA sem os consumíveis não tem a etapa deles).

Para criar outra ronda daqui: mais uma entrada em RONDAS, com as etapas (o app, a ferramenta que precisa existir e o pedido).
1.30.0: a pessoa cria e muda rondas pela tela (Mais › Rondas): PADRAO são as daqui e RONDAS, o que vale agora (montar).
"""
import copy
import json
import re
import secrets
import urllib.parse

import apps as A

FIM = ("Não mude nada agora: só leia e conte. Responda assim: primeiro uma linha só com «TOTAL: N» (N é o número do que você achou "
       "para esta etapa; 0 se não há nada); depois uma frase curta com o total; depois, se houver itens, um por linha, "
       "cada linha começando com «- » (no máximo 6); nada mais (não diga para seguir nem para tocar em nada, e não repita o nome do cômodo: a tela já mostra). NÃO faça pergunta nenhuma: o app escreve a pergunta «{pergunta}» logo abaixo.")
def _e(eid, grupo, titulo, app, nome_app, precisa, pergunta, pedido=None, **mais):
    return dict({"id": eid, "grupo": grupo, "titulo": titulo, "app": app, "nome_app": nome_app, "precisa": precisa, "pergunta": pergunta, "pedido": pedido}, **mais)


# 1.21.0 (o dono: "as perguntas precisam ser inteligentes, se não tem rotina da casa, pq perguntar se alguma precisa sair?"):
# se_tem marca a pergunta que só faz sentido quando há alguma coisa ali. A etapa que lê diz quantos achou (TOTAL: N); com 0,
# as etapas se_tem que vêm depois no mesmo grupo saem da ronda, e a própria etapa que leu, se for se_tem, só conta, sem perguntar.
# Cada etapa é UMA pergunta só (o dono: "para que de fato seja um GUIA"). A primeira etapa de cada grupo tem o pedido: a IA
# lê o app e conta o que há antes de perguntar; as outras só perguntam (sem chamar a IA: a pergunta sai na hora).
RONDAS = {
    "casa": {
        "nome": "Ronda da casa", "onde": "comodo",
        "resumo": "Deixar cada cômodo em dia: as tarefas, as rotinas, os itens, os consumíveis e o que comprar para ele.",
        "etapas": [
            _e("feita", "Tarefas", "Concluir", "resolvia", "ResolvIA", "resolvia_tarefas", "Alguma dessas tarefas já foi feita?",
               "Use resolvia_tarefas para ver as tarefas pendentes{do_comodo} e conte o que há para fazer{em}, com o prazo das que têm.",
               pedido_sem_filtro=" (a ferramenta não filtra por cômodo: veja as pendentes e fique com as que falam de «{onde}» no nome ou nas notas)", se_tem=True),
            _e("arrumar", "Tarefas", "Nova", "resolvia", "ResolvIA", "resolvia_tarefas", "Tem algo novo para arrumar?"),
            _e("rotina_nova", "Rotinas", "Nova", "cronologia", "CronologIA", "cronologia_cadastros", "Falta alguma rotina?",
               # 1.21.2: o CronologIA 1.108.0 diz os cômodos de cada rotina (comodos) e filtra por cômodo
               "Use cronologia_cadastros{do_comodo} e conte as rotinas da casa e as manutenções de «{onde}» (as que têm «{onde}» em comodos), "
               "com a repetição e a próxima vez de cada uma (se nenhuma for de lá, diga que não há).",
               pedido_sem_filtro=" (a ferramenta não filtra por cômodo: fique com as que têm «{onde}» em comodos ou no nome)"),
            _e("rotina_muda", "Rotinas", "Mudar", "cronologia", "CronologIA", "cronologia_cadastros", "Alguma rotina precisa mudar?", se_tem=True),
            _e("rotina_sai", "Rotinas", "Tirar", "cronologia", "CronologIA", "cronologia_cadastros", "Alguma rotina pode sair?", se_tem=True),
            _e("item_novo", "Itens", "Novo", "inventario", "InventarIA", "inventario_buscar_itens", "Chegou algum item novo?",
               "Use inventario_buscar_itens com o cômodo «{onde}» e a ordem recentes: diga quantos itens há e os últimos cadastrados."),
            _e("item_saiu", "Itens", "Descartado", "inventario", "InventarIA", "inventario_buscar_itens", "Algum item foi descartado?", se_tem=True),
            _e("item_mudou", "Itens", "Transferido", "inventario", "InventarIA", "inventario_buscar_itens", "Algum item foi transferido de cômodo?", se_tem=True),
            _e("cons_acabando", "Consumíveis", "Acabando", "inventario", "InventarIA", "inventario_buscar_itens", "Algum desses consumíveis precisa repor?",
               # 1.39.0: pelo acaba_em_dias do InventarIA 1.111.0 (o app faz a conta do Dura até, não a IA)
               "Os consumíveis não têm cômodo. Use inventario_buscar_itens com acaba_em_dias 30 e conte os consumíveis que acabam até lá "
               "(o nome e o dia; os que já acabaram também; o TOTAL é só o dos que estão acabando).", so_com="consumiveis", se_tem=True,
               # 1.20.0: com Consumíveis por cômodo ligado no InventarIA (1.88.0), só os usados neste cômodo
               pedido_com={"consumiveis_por_comodo": "Use inventario_buscar_itens com acaba_em_dias 30 e usado_em «{onde}»: conte os consumíveis usados em «{onde}» "
                                                     "que acabam até lá (o nome e o dia; os que já acabaram também; se nenhum for de lá, diga que não há; o TOTAL é só o dos que estão acabando)."}),
            _e("cons_novo", "Consumíveis", "Novo", "inventario", "InventarIA", "inventario_buscar_itens", "Quer adicionar algum consumível?", so_com="consumiveis"),
            _e("mercado", "Compras", "Mercado", "economia", "EconomIA", "economia_lista", "Precisa de algo do mercado?",
               "Use economia_lista (e economia_reposicao, se existir) e conte o que já está na lista de compras e o que está na hora de repor."),
            _e("farmacia", "Compras", "Farmácia", "economia", "EconomIA", "economia_lista", "Precisa de algo da farmácia?"),
            _e("pet", "Compras", "Pet shop", "economia", "EconomIA", "economia_lista", "Precisa de algo do pet shop?"),
        ],
    },
    # 1.20.0: as rondas sem cômodo (onde: None): começam direto
    "compras": {
        "nome": "Ronda de compras", "onde": None,
        "resumo": "Sair para comprar com a lista certa, sem esquecer o que está acabando e aproveitando as ofertas.",
        "etapas": [
            _e("lista", "Lista", "O que falta", "economia", "EconomIA", "economia_lista", "Falta algo na lista de compras?",
               "Use economia_lista e conte o que está na lista de compras (o nome de cada item)."),
            # 1.37.0: o que já não precisa sai da lista (a mesma leitura de cima; vazia, a pergunta nem aparece)
            _e("limpar", "Lista", "Pode sair", "economia", "EconomIA", "economia_tirar_da_lista", "Algum item pode sair da lista?", se_tem=True),
            _e("repor", "Reposição", "Na hora de repor", "economia", "EconomIA", "economia_reposicao", "Quer pôr na lista o que está na hora de repor?",
               "Use economia_reposicao e conte o que está na hora de repor ou perto disso.", se_tem=True),
            _e("acabando", "Consumíveis", "Acabando", "inventario", "InventarIA", "inventario_buscar_itens", "Quer pôr na lista algum consumível que está acabando?",
               "Use inventario_buscar_itens com acaba_em_dias 15 e conte os consumíveis que acabam até lá (o nome e o dia; os que já acabaram também; se nenhum, diga que não há).",
               so_com="consumiveis", se_tem=True),
            # 1.119.0 (o dono: "Gostei das sugestões pode iniciar o trabalho do amei ali"; "Amados e odiados… eu poder odiar uma
            # marca um produto para nunca sugerir"): os amados do InventarIA 1.178.0, para repor o que a casa gosta, e os odiados, que
            # nunca entram na lista
            _e("amados", "Consumíveis", "Amados", "inventario", "InventarIA", "inventario_amados_e_odiados", "Quer pôr na lista algum dos amados?",
               "Use inventario_amados_e_odiados e conte os consumíveis amados (o nome e o porquê), sem os arquivados; diga também as marcas e os produtos odiados, que não entram na lista (se nenhum amado, diga que não há).",
               so_com="consumiveis", se_tem=True),
            _e("ofertas", "Ofertas", "Ofertas", "economia", "EconomIA", "economia_ofertas", "Quer aproveitar alguma dessas ofertas?",
               "Use economia_ofertas e conte as 5 de maior desconto (o produto, a loja e o preço).", se_tem=True),
            _e("roteiro", "Onde comprar", "Roteiro", "economia", "EconomIA", "economia_roteiro", "Vai comprar nessa loja?",
               "Use economia_roteiro e diga em qual loja a lista sai mais em conta (quantos itens têm preço lá e o total), com a segunda opção (o TOTAL é o de lojas com preço).", se_tem=True),
        ],
    },
    "chegada": {
        "nome": "Ronda da chegada das compras", "onde": None,
        "resumo": "Anotar o que chegou das compras: o que foi comprado, quanto dura e quando repor.",
        "etapas": [
            _e("comprei", "Lista", "O que comprou", "economia", "EconomIA", "economia_comprei", "O que da lista você comprou?",
               "Use economia_lista e conte o que estava na lista de compras (o nome de cada item).",
               se_tem=True, depois="Para cada item comprado use economia_comprei; se ele está na reposição ou é um consumível, pergunte por quanto tempo vai durar e mande dura_dias."),
            _e("fora", "Lista", "Fora da lista", "economia", "EconomIA", "economia_comprei", "Comprou algo que não estava na lista?"),
            _e("consumivel", "Guardar", "Consumível novo", "inventario", "InventarIA", "inventario_cadastrar_itens", "Algum consumível novo para cadastrar?", so_com="consumiveis"),
            _e("item", "Guardar", "Item novo", "inventario", "InventarIA", "inventario_cadastrar_itens", "Comprou algum item novo para a casa?"),
            _e("gasto", "Gasto", "Lançar", "gerencia", "GerencIA", "gerencia_lancar", "Quer lançar o gasto dessa compra?"),
        ],
    },
    "mes": {
        "nome": "Ronda do mês", "onde": None,
        "resumo": "Fechar o mês: conferir as finanças, a agenda, as tarefas e a casa antes de começar o próximo.",
        "etapas": [
            _e("gastos", "Finanças", "Gastos do mês", "gerencia", "GerencIA", "gerencia_resumo", "Falta lançar algum gasto do mês?",
               "Use gerencia_resumo e conte o mês: quanto entrou, quanto saiu e quanto sobrou."),
            _e("contas", "Finanças", "Contas a pagar", "gerencia", "GerencIA", "gerencia_contas_a_pagar", "Alguma dessas contas já foi paga?",
               "Use gerencia_contas_a_pagar e conte as contas atrasadas e as que vencem nos próximos 10 dias (o nome, o valor e o dia).", se_tem=True),
            _e("agenda", "Agenda", "Próximo mês", "cronologia", "CronologIA", "cronologia_agenda", "Falta marcar algum compromisso?",
               "Use cronologia_agenda de hoje a 30 dias e conte os compromissos (sem as rotinas e os remédios de todo dia), com o dia de cada um."),
            _e("rotinas", "Agenda", "Rotinas", "cronologia", "CronologIA", "cronologia_cadastros", "Alguma rotina da casa precisa mudar?",
               "Use cronologia_cadastros e conte as rotinas da casa e as manutenções, com a repetição de cada uma.", se_tem=True),
            _e("tarefas", "Tarefas", "Atrasadas", "resolvia", "ResolvIA", "resolvia_tarefas", "Alguma tarefa atrasada pode sair da lista?",
               "Use resolvia_tarefas e conte as tarefas atrasadas (o nome e desde quando).", se_tem=True),
            _e("itens", "Casa", "Itens", "inventario", "InventarIA", "inventario_resumo", "Algum item saiu da casa neste mês?",
               "Use inventario_resumo e conte o total da casa e os últimos itens cadastrados."),
            _e("repor", "Casa", "Reposição", "economia", "EconomIA", "economia_reposicao", "Algum prazo da reposição precisa mudar?",
               "Use economia_reposicao e conte o que está na reposição, com de quanto em quanto tempo.", se_tem=True),
        ],
    },
}
for _rid, _r in RONDAS.items():
    for _x in _r["etapas"]:
        _x["orig"], _x["da"] = _x["id"], _rid   # de que etapa pronta é: vale também numa ronda criada ou mudada pela pessoa

# ---------- 1.30.0 (o dono: "a possibilidade de criar novas rondas e de alterar rondas existentes"; "no modo simples por padrão
# e com uma opção para ativar o modo avançado"). PADRAO são as rondas daqui; RONDAS é o que vale agora: as daqui com as
# mudanças e as rondas da pessoa por cima (montar). O que a pessoa guarda, em /data/rondas_minhas.json:
#   {avancado: bool, rondas: {<id>: {nome, onde: bool, etapas: [{id, de: "<ronda>.<etapa>", pergunta, pedido?} ou, no modo
#   avançado, uma etapa livre {id, ferramenta, app, nome_app, titulo, pergunta, pedido?}]}}}
# Uma ronda com o id de uma daqui é a daqui mudada (Voltar ao original apaga a mudança); as novas têm o id "m" + 6 letras.
PADRAO = copy.deepcopy(RONDAS)
MAX_RONDAS, MAX_ETAPAS, MAX_PERGUNTA, MAX_PEDIDO, MAX_NOME, MAX_QUANDO = 20, 30, 160, 600, 40, 160
MAX_OBJETIVO = 200  # 1.58.0: o objetivo da ronda (o resumo), que a pessoa escreve

# 1.32.0 (o dono: "analisar entre os apps para criar um template maior ali de opções… com base nos principais temas. Exemplo:
# investimentos, bens, novidades"): etapas prontas que não estão em nenhuma ronda daqui, para escolher no Adicionar etapa. Cada uma
# usa uma ferramenta que o app tem de verdade (as Novidades do InventarIA não têm ferramenta: ficam de fora).
MAIS = {"mais": {"nome": "Mais etapas", "onde": None, "resumo": "", "etapas": [
    _e("invest", "Investimentos", "Conferir", "gerencia", "GerencIA", "gerencia_investimentos", "Algum investimento mudou de valor?",
       "Use gerencia_investimentos e conte os investimentos (o nome e o valor de hoje de cada um) e o total do patrimônio.", se_tem=True),
    _e("invest_vence", "Investimentos", "Vencendo", "gerencia", "GerencIA", "gerencia_investimentos", "Algum desses investimentos vai ser resgatado?",
       "Use gerencia_investimentos e conte os que vencem nos próximos 60 dias (o nome, o valor de hoje e o dia; o TOTAL é só o desses).", se_tem=True),
    _e("invest_novo", "Investimentos", "Novo", "gerencia", "GerencIA", "gerencia_novo_investimento", "Fez algum investimento novo?"),
    _e("fixos", "Finanças", "Fixos", "gerencia", "GerencIA", "gerencia_cadastros", "Algum fixo mudou de valor?",
       "Use gerencia_cadastros e conte os fixos (o nome e o valor de cada um).", se_tem=True),
    _e("lancados", "Finanças", "Lançamentos do mês", "gerencia", "GerencIA", "gerencia_lancamentos", "Algum desses lançamentos está errado?",
       "Use gerencia_lancamentos (sem período: o mês atual) e conte os 6 maiores gastos (o que foi, o valor e o dia).", se_tem=True),
    _e("bens", "Bens", "Conferir", "inventario", "InventarIA", "inventario_buscar_itens", "Algum bem mudou de valor?",
       "Use inventario_buscar_itens com o cômodo «Bens» e conte os bens (o nome e o valor de cada um).", so_com="bens", se_tem=True),
    _e("bem_novo", "Bens", "Novo", "inventario", "InventarIA", "inventario_cadastrar_itens", "Tem algum bem novo para cadastrar?", so_com="bens"),
    _e("valiosos", "Itens", "Mais valiosos", "inventario", "InventarIA", "inventario_buscar_itens", "Algum desses valores precisa mudar?",
       "Use inventario_buscar_itens com a ordem valor{do_comodo} e conte os 6 itens de maior valor (o nome e o valor).", se_tem=True),
    _e("repete", "Tarefas", "Que se repetem", "resolvia", "ResolvIA", "resolvia_repeticoes", "Alguma repetição precisa mudar?",
       "Use resolvia_repeticoes e conte as tarefas que se repetem (o nome e de quanto em quanto tempo).", se_tem=True),
    _e("hoje", "Tarefas", "Para hoje", "resolvia", "ResolvIA", "resolvia_tarefas", "Alguma dessas tarefas já foi feita?",
       "Use resolvia_tarefas e conte as atrasadas e as que vencem hoje (o nome e o prazo; o TOTAL é só o dessas).", se_tem=True),
    _e("agenda_hoje", "Agenda", "Hoje", "cronologia", "CronologIA", "cronologia_agenda", "Falta marcar algo como feito?",
       "Use cronologia_agenda só de hoje e conte o que ainda falta fazer hoje (o nome e o horário).", se_tem=True),
    _e("agenda_semana", "Agenda", "Esta semana", "cronologia", "CronologIA", "cronologia_agenda", "Algum compromisso da semana precisa mudar?",
       "Use cronologia_agenda de hoje a 7 dias e conte os compromissos (sem as rotinas e os remédios de todo dia), com o dia de cada um.", se_tem=True),
    _e("remedios", "Remédios", "Conferir", "cronologia", "CronologIA", "cronologia_cadastros", "Algum remédio mudou?",
       "Use cronologia_cadastros e conte só os remédios (o nome, a dose e a repetição de cada um).", se_tem=True),
    _e("placar", "Placar", "Pontos", "cronologia", "CronologIA", "cronologia_placar", "Quer dar pontos a alguém?",
       "Use cronologia_placar e conte o placar do período (cada pessoa e os pontos).", so_com="cronologia.recompensas"),
    _e("cupons", "Ofertas", "Cupons", "economia", "EconomIA", "economia_cupons", "Quer usar algum desses cupons?",
       "Use economia_cupons e conte até 5 cupons válidos (a loja, o código e a validade).", se_tem=True),
    _e("blocos", "Anotações", "Blocos", "memoria", "MemorIA", "memoria_resumo", "Quer anotar algo em algum bloco?",
       "Use memoria_resumo e conte os blocos de anotações (o nome de cada um)."),
    # 1.33.0 (o dono: "mais algum template que você acha útil para criar nas rondas? faça uma análise nos 7 apps"): o que as
    # ferramentas de cada app já leem e ainda não tinha etapa; as Novidades, com a inventario_novidades do InventarIA 1.98.0
    _e("novidades", "Novidades", "Equipamentos", "inventario", "InventarIA", "inventario_novidades", "Alguma dessas novidades pede uma tarefa?",
       "Use inventario_novidades{do_comodo} e conte as novidades (o item, o que é e a data; as novas primeiro).", so_com="novidades", se_tem=True),
    _e("sem_valor", "Itens", "Sem valor", "inventario", "InventarIA", "inventario_buscar_itens", "Quer informar o valor de algum desses itens?",
       "Use inventario_buscar_itens com valor_max 0{do_comodo} e conte os itens sem valor (o nome e o cômodo; até 8).", se_tem=True),
    _e("manut", "Manutenção", "Conferir", "cronologia", "CronologIA", "cronologia_cadastros", "Alguma dessas manutenções já foi feita?",
       "Use cronologia_cadastros{do_comodo} e conte só as manutenções (o nome e a próxima vez de cada uma).",
       pedido_sem_filtro=" (conte só as que citam «{onde}»)", se_tem=True),
    _e("manut_nova", "Manutenção", "Nova", "cronologia", "CronologIA", "cronologia_criar_compromisso", "Falta cadastrar alguma manutenção?"),
    _e("remedio_hoje", "Remédios", "De hoje", "cronologia", "CronologIA", "cronologia_resumo", "Algum desses remédios já foi tomado?",
       "Use cronologia_resumo e conte os remédios de hoje que ainda não foram tomados (o nome, de quem é e o horário; o TOTAL é só o desses).", se_tem=True),
    _e("sem_prazo", "Tarefas", "Sem prazo", "resolvia", "ResolvIA", "resolvia_tarefas", "Alguma dessas tarefas precisa de prazo?",
       "Use resolvia_tarefas{do_comodo} e conte as pendentes que não têm prazo (o nome e a lista; até 8; o TOTAL é só o dessas).", se_tem=True),
    _e("semana", "Tarefas", "Próximos 7 dias", "resolvia", "ResolvIA", "resolvia_resumo", "Alguma dessas tarefas precisa mudar de prazo?",
       "Use resolvia_resumo e conte as tarefas que vencem nos próximos 7 dias (o nome e o dia; o TOTAL é só o dessas).", se_tem=True),
    _e("atrasadas", "Finanças", "Contas atrasadas", "gerencia", "GerencIA", "gerencia_contas_a_pagar", "Alguma dessas contas atrasadas já foi paga?",
       "Use gerencia_contas_a_pagar e conte só as atrasadas (o nome, o valor e o vencimento; o TOTAL é só o dessas).", se_tem=True),
    _e("recebidos", "Finanças", "Recebimentos", "gerencia", "GerencIA", "gerencia_lancamentos", "Falta lançar algum recebimento do mês?",
       "Use gerencia_lancamentos (sem período: o mês atual) e conte só os recebimentos (o que foi, o valor e o dia)."),
    _e("fixo_novo", "Finanças", "Fixo novo", "gerencia", "GerencIA", "gerencia_novo_fixo", "Tem algum gasto fixo novo?"),
    _e("lista_limpar", "Compras", "Limpar a lista", "economia", "EconomIA", "economia_lista", "Algum item pode sair da lista?",
       "Use economia_lista e conte os itens da lista de compras (o nome de cada um; até 10).", se_tem=True),
    _e("folhas", "Anotações", "Últimas folhas", "memoria", "MemorIA", "memoria_buscar", "Alguma dessas anotações precisa ser atualizada?",
       "Use memoria_buscar sem nada e conte as 5 folhas editadas por último (o bloco e o título de cada uma).", se_tem=True),
    # 1.35.0 (o dono: "pode criar"): as três que pediam ferramenta nova: gerencia_ajustar_saldo (GerencIA 1.85.0), o sem_foto do
    # inventario_buscar_itens (InventarIA 1.99.0) e o parados_ha_dias do memoria_resumo (MemorIA 1.47.0)
    _e("saldo", "Finanças", "Saldo do caixa", "gerencia", "GerencIA", "gerencia_ajustar_saldo", "O saldo do caixa está certo?",
       "Use gerencia_resumo e conte só o saldo do caixa de hoje e quanto entrou e saiu no mês."),
    _e("sem_foto", "Itens", "Sem foto", "inventario", "InventarIA", "inventario_buscar_itens", "Quer mandar a foto de algum desses itens?",
       "Use inventario_buscar_itens com sem_foto true{do_comodo} e conte os itens sem foto (o nome e o cômodo; até 8).", se_tem=True),
    _e("parados", "Anotações", "Blocos parados", "memoria", "MemorIA", "memoria_resumo", "Algum desses blocos pode ser arquivado?",
       "Use memoria_resumo com parados_ha_dias 60 e conte os blocos parados (o nome e há quantos dias).", se_tem=True),
    # 1.36.0 (o dono: "veja mais quais etapas e ferramentas podem ficar nas rondas como templates para uso"): o OdisseIA (os
    # filmes, as séries e os jogos), o que o EconomIA e a CronologIA fazem e ainda não tinham etapa (repor, o preço, pular)
    _e("continuar", "Séries", "Continuar vendo", "odisseia", "OdisseIA", "odisseia_proximo_episodio", "Viu algum episódio novo?",
       "Use odisseia_resumo e conte só as séries em andamento (o nome, o episódio em que parou e quantos faltam; até 8).", se_tem=True),
    _e("quero_ver", "Filmes e séries", "Quero ver", "odisseia", "OdisseIA", "odisseia_marcar", "Já viu algum desses?",
       "Use odisseia_buscar com situacao quero e conte os filmes e as séries que a casa quer ver (o nome e o ano; até 8; sem os jogos).", se_tem=True),
    _e("em_alta", "Sugestões", "Em alta", "odisseia", "OdisseIA", "odisseia_lista_pronta", "Quer pôr algum desses na lista?",
       "Use odisseia_lista_pronta com lista alta e conte os títulos que ainda não estão na lista da casa (o nome e o tipo; até 8)."),
    _e("quero_jogar", "Jogos", "Quero jogar", "odisseia", "OdisseIA", "odisseia_marcar", "Já jogou algum desses?",
       "Use odisseia_buscar com tipo jogo e situacao quero e conte os jogos que a casa quer jogar (o nome e o ano; até 8).", se_tem=True),
    _e("reposto", "Reposição", "Já repôs", "economia", "EconomIA", "economia_reposto", "Repôs algum desses?",
       "Use economia_reposicao e conte o que está na hora de repor (o nome e quando venceu; até 8).", se_tem=True),
    _e("precos", "Lista", "Preços", "economia", "EconomIA", "economia_preco", "Quer saber o preço de algum desses?",
       "Use economia_lista e conte os itens da lista de compras (o nome de cada um; até 10).", se_tem=True),
    _e("pular", "Agenda", "Pular hoje", "cronologia", "CronologIA", "cronologia_pular", "Alguma coisa de hoje não vai acontecer?",
       "Use cronologia_agenda só de hoje e conte o que ainda falta fazer hoje (o nome e o horário).", se_tem=True),
    # 1.37.0 (o dono: "revisa se mais etapas ou ferramentas devem ser integradas nas rondas… as etapas e a ronda devem ficar
    # completíssimas para o modo manual"): toda leitura dos apps que ainda não tinha etapa, e as das ferramentas novas
    # (gerencia_beneficios e gerencia_oportunidades no GerencIA 1.90.0; o casa_estado com ligados e comodo). tambem: outra
    # ferramenta que precisa existir (a etapa lê um app e muda outro).
    _e("comece", "Tarefas", "Comece por aqui", "resolvia", "ResolvIA", "resolvia_comece_por_aqui", "Quer começar por alguma destas?",
       "Use resolvia_comece_por_aqui e conte as tarefas escolhidas para começar agora (o nome e o porquê de cada uma; até 5).", se_tem=True),
    _e("amanha", "Agenda", "Amanhã", "cronologia", "CronologIA", "cronologia_agenda", "Algum compromisso de amanhã precisa mudar?",
       "Use cronologia_agenda só de amanhã e conte os compromissos (sem as rotinas e os remédios de todo dia), com o horário de cada um.", se_tem=True),
    _e("faturas_email", "Faturas", "Faturas do e-mail", "gerencia", "GerencIA", "gerencia_faturas_do_email", "Quer lançar alguma dessas faturas?",
       "Use gerencia_faturas_do_email e conte as faturas e as contas que esperam a conferência (de quem é, o total e quando chegou).", se_tem=True),
    _e("beneficios", "Benefícios", "Usados", "gerencia", "GerencIA", "gerencia_beneficios", "Usou algum desses benefícios?",
       "Use gerencia_beneficios e conte os benefícios (sem as milhas) com o que sobra no período de cada um e quando renova (até 8).", se_tem=True,
       so_com="gerencia.beneficios"),
    _e("milhas", "Milhas", "Saldo", "gerencia", "GerencIA", "gerencia_beneficios", "O saldo das milhas está certo?",
       "Use gerencia_beneficios e conte só as milhas: o programa, de quem é, o saldo de hoje e o que vence nos próximos 90 dias.", se_tem=True,
       so_com="gerencia.beneficios"),
    _e("oportunidades", "Investimentos", "Oportunidades", "gerencia", "GerencIA", "gerencia_oportunidades", "Quer aproveitar alguma dessas oportunidades?",
       "Use gerencia_oportunidades e conte as oportunidades de investimento (o que é, a taxa e por que vale; até 5; sem as assinaturas).", se_tem=True,
       so_com="gerencia.oportunidades"),
    _e("assinaturas", "Assinaturas", "Em promoção", "gerencia", "GerencIA", "gerencia_oportunidades", "Quer mudar de plano em alguma dessas assinaturas?",
       "Use gerencia_oportunidades e conte só as assinaturas em promoção (o serviço, o preço e até quando).", se_tem=True,
       so_com="gerencia.promocoes"),
    _e("contas_viagem", "Contas", "Contas do período", "gerencia", "GerencIA", "gerencia_marcar_pago", "Quer pagar alguma dessas contas antes de viajar?",
       "Use gerencia_contas_a_pagar dos próximos 30 dias e conte as contas (o nome, o valor e o dia).", se_tem=True),
    _e("avaliar", "Consumíveis", "Avaliação", "inventario", "InventarIA", "inventario_avaliar", "Quer a avaliação de algum desses consumíveis?",
       "Use inventario_buscar_itens com o cômodo «Consumíveis» e conte os consumíveis (o nome de cada um; até 10).", so_com="consumiveis", se_tem=True),
    _e("estreias", "Sugestões", "Estreias", "odisseia", "OdisseIA", "odisseia_lista_pronta", "Quer pôr alguma dessas estreias na lista?",
       "Use odisseia_lista_pronta com lista estreias e conte os títulos que ainda não estão na lista da casa (o nome e o tipo; até 8)."),
    _e("lancamentos", "Lançamentos", "Vão sair", "cronologia", "CronologIA", "cronologia_criar_compromisso", "Quer um lembrete na agenda de algum desses lançamentos?",
       "Use odisseia_resumo e conte os episódios e os jogos que vão sair (o nome, o episódio e o dia).", se_tem=True, tambem=("odisseia_resumo",)),
    _e("ferias", "Agenda", "Férias", "cronologia", "CronologIA", "cronologia_ferias", "Quer ligar o modo férias para a viagem?",
       "Use cronologia_agenda de hoje a 30 dias e conte os compromissos (sem as rotinas e os remédios de todo dia), com o dia de cada um."),
    _e("remedios_levar", "Remédios", "Para a viagem", "economia", "EconomIA", "economia_por_na_lista", "Precisa comprar algum desses remédios antes de viajar?",
       "Use cronologia_cadastros e conte só os remédios (o nome e a dose de cada um).", se_tem=True, tambem=("cronologia_cadastros",)),
    _e("lista_viagem", "Viagem", "Compras", "economia", "EconomIA", "economia_por_na_lista", "Precisa comprar algo para a viagem?"),
    _e("ligado", "Ligados", "Ligado ou aberto", "casa", "Home Assistant", "casa_estado", "Quer mexer em algum desses?",
       "Use casa_estado com ligados true{do_comodo} e conte o que está ligado ou aberto (o nome e o estado; até 8).", se_tem=True),
    # 1.38.0 (o dono: "cria mais para a casa, energia, cores da luz talvez, temperatura cômodos?"; "a MemorIA parece que
    # tem poucas etapas"; "Casa e OdisseIA também"; "o ResolvIA também parece que tem pouco"; "do MemorIA poderia ter pra
    # revisar horários"): as visões prontas do casa_estado (tipo) e mais etapas de cada app, com as ferramentas que eles têm
    _e("energia", "Energia", "O que gasta agora", "casa", "Home Assistant", "casa_estado", "Quer desligar algum desses?",
       "Use casa_estado com tipo energia{do_comodo} e conte o que mais gasta agora (o nome, os watts e o cômodo; até 8).", se_tem=True),
    _e("luzes", "Luzes", "Acesas e cores", "casa", "Home Assistant", "casa_estado", "Quer mudar alguma luz?",
       "Use casa_estado com tipo luzes{do_comodo} e conte as luzes acesas (o nome, o brilho, a cor e o cômodo; até 8).", se_tem=True),
    _e("temperatura", "Clima", "Temperatura dos cômodos", "casa", "Home Assistant", "casa_estado", "Quer mudar a temperatura do ar?",
       "Use casa_estado com tipo temperatura{do_comodo} e conte a temperatura e a umidade de cada cômodo (e o ar ligado, com o alvo).", se_tem=True),
    _e("seguranca", "Segurança", "Portas e fechaduras", "casa", "Home Assistant", "casa_estado", "Quer trancar alguma porta?",
       "Use casa_estado com tipo seguranca{do_comodo} e conte as fechaduras, as portas e janelas abertas e o alarme (o nome e o estado).", se_tem=True),
    _e("baterias", "Baterias", "Fracas", "casa", "Home Assistant", "casa_estado", "Quer anotar alguma dessas para trocar?",
       "Use casa_estado com tipo baterias{do_comodo} e conte as baterias fracas (o nome, a carga e o cômodo; até 10).", se_tem=True),
    _e("sem_resposta", "Aparelhos", "Sem resposta", "casa", "Home Assistant", "casa_estado", "Algum desses precisa de atenção?",
       "Use casa_estado com tipo sem_resposta{do_comodo} e conte o que o Home Assistant não alcança (o nome e o cômodo; até 10).", se_tem=True),
    _e("aspirador", "Limpeza", "Aspirador", "casa", "Home Assistant", "casa_comando", "Quer ligar o aspirador?",
       "Use casa_estado com busca aspirador e conte cada aspirador (o nome e o estado; se não houver nenhum, diga).", se_tem=True, tambem=("casa_estado",)),
    _e("cenas", "Cenas", "Ligar uma cena", "casa", "Home Assistant", "casa_comando", "Quer ligar alguma cena?",
       "Use casa_estado com busca cena e conte as cenas da casa (o nome de cada uma; até 10).", se_tem=True, tambem=("casa_estado",)),
    _e("listas", "Listas", "Conferir", "resolvia", "ResolvIA", "resolvia_editar_lista", "Alguma lista precisa mudar?",
       "Use resolvia_resumo e conte as listas (o nome e quantas tarefas pendentes cada uma tem).", se_tem=True, tambem=("resolvia_resumo",)),
    _e("concluidas", "Tarefas", "Feitas", "resolvia", "ResolvIA", "resolvia_concluir_tarefa", "Alguma dessas precisa ser feita de novo?",
       "Use resolvia_tarefas com situacao concluidas e limite 10 e conte as tarefas concluídas (o nome e a lista).", se_tem=True),
    _e("externos", "Serviços externos", "Combinar", "resolvia", "ResolvIA", "resolvia_tarefas", "Já combinou algum desses serviços?",
       "Use resolvia_tarefas e conte só as tarefas com serviço externo (o nome, quem faz e o prazo; sem prazo, diga).", se_tem=True),
    _e("pontos", "Pontos", "Quanto vale", "resolvia", "ResolvIA", "resolvia_pontos", "Alguma tarefa precisa valer outros pontos?",
       "Use resolvia_pontos e conte quanto vale cada tarefa (o nome e os pontos; até 10).", se_tem=True),
    _e("repete_nova", "Repetição", "Repetir sozinha", "resolvia", "ResolvIA", "resolvia_repeticoes", "Alguma tarefa devia se repetir sozinha?",
       "Use resolvia_repeticoes e conte as tarefas que já voltam sozinhas (o nome e de quanto em quanto tempo)."),
    _e("compras_rv", "Compras", "Lista do ResolvIA", "resolvia", "ResolvIA", "resolvia_concluir_tarefa", "Comprou algum desses?",
       "Use resolvia_resumo para achar a lista de compras (a que tem compra ou mercado no nome), depois resolvia_tarefas nela, e conte os itens pendentes (até 10).",
       se_tem=True, tambem=("resolvia_resumo",)),
    _e("horarios", "Horários", "Quando abrem", "memoria", "MemorIA", "memoria_editar_bloco", "Algum horário precisa mudar?",
       "Use memoria_resumo e conte os blocos que abrem sozinhos, com o período ou o horário de cada um (e de quem é).", se_tem=True, tambem=("memoria_resumo",)),
    _e("sem_horario", "Horários", "Sem horário", "memoria", "MemorIA", "memoria_editar_bloco", "Algum desses blocos devia abrir sozinho?",
       "Use memoria_resumo e conte os blocos que não abrem sozinhos (o nome e a categoria).", se_tem=True, tambem=("memoria_resumo",)),
    _e("bloco_agora", "Agora", "Bloco de agora", "memoria", "MemorIA", "memoria_acrescentar", "Quer anotar algo no bloco de agora?",
       "Use memoria_resumo e conte o bloco do momento (o nome e a folha aberta, com o começo do que ela tem).", tambem=("memoria_resumo",)),
    _e("categorias_mem", "Categorias", "Conferir", "memoria", "MemorIA", "memoria_editar_categoria", "Alguma categoria precisa mudar?",
       "Use memoria_resumo e conte as categorias, com quantos blocos tem cada uma.", se_tem=True, tambem=("memoria_resumo",)),
    _e("sem_categoria", "Sem categoria", "Blocos", "memoria", "MemorIA", "memoria_editar_bloco", "Quer pôr algum desses blocos numa categoria?",
       "Use memoria_resumo e conte os blocos sem categoria (o nome de cada um).", se_tem=True, tambem=("memoria_resumo",)),
    _e("arquivados", "Arquivados", "Voltar", "memoria", "MemorIA", "memoria_editar_bloco", "Algum bloco arquivado deve voltar?",
       "Use memoria_resumo com arquivados true e conte só os blocos arquivados (o nome de cada um).", se_tem=True, tambem=("memoria_resumo",)),
    _e("nova_anotacao", "Anotações", "Nova", "memoria", "MemorIA", "memoria_nova_folha", "Tem algo novo para anotar?"),
    _e("avaliados", "Sugestões", "Mais bem avaliados", "odisseia", "OdisseIA", "odisseia_adicionar", "Quer pôr algum desses na lista?",
       "Use odisseia_lista_pronta com lista avaliados e conte os títulos que ainda não estão na lista da casa (o nome e o tipo; até 8).", tambem=("odisseia_lista_pronta",)),
    _e("populares", "Sugestões", "Mais populares", "odisseia", "OdisseIA", "odisseia_adicionar", "Quer pôr algum dos populares na lista?",
       "Use odisseia_lista_pronta com lista populares e conte os títulos que ainda não estão na lista da casa (o nome e o tipo; até 8).", tambem=("odisseia_lista_pronta",)),
    _e("colecoes", "Coleções", "Para completar", "odisseia", "OdisseIA", "odisseia_adicionar_colecao", "Quer pôr alguma dessas coleções na lista?",
       "Use odisseia_lista_pronta com lista colecoes e conte as coleções que a casa ainda não completou (o nome e quantos faltam; até 6).", tambem=("odisseia_lista_pronta",)),
    _e("jogos_alta", "Jogos", "Em alta", "odisseia", "OdisseIA", "odisseia_adicionar", "Quer pôr algum desses jogos na lista?",
       "Use odisseia_lista_pronta com lista alta e tipo jogo e conte os jogos que ainda não estão na lista da casa (o nome; até 8).", tambem=("odisseia_lista_pronta",)),
    _e("sem_categoria_od", "Sem categoria", "Títulos", "odisseia", "OdisseIA", "odisseia_marcar_varios", "Quer pôr algum desses numa categoria?",
       "Use odisseia_buscar e conte os títulos sem categoria (o nome e o tipo; até 10).", se_tem=True, tambem=("odisseia_buscar",)),
    _e("quem_viu", "Concluídos", "Quem viu", "odisseia", "OdisseIA", "odisseia_marcar_varios", "Falta marcar quem viu algum desses?",
       "Use odisseia_buscar com situacao visto e conte os últimos títulos concluídos (o nome e quem viu; até 8).", se_tem=True, tambem=("odisseia_buscar",)),
    _e("novo_titulo", "Filmes e séries", "Começou a ver", "odisseia", "OdisseIA", "odisseia_adicionar", "Começou a ver algo novo?"),
    _e("aniversarios", "Aniversários", "Próximos", "cronologia", "CronologIA", "cronologia_agenda", "Precisa comprar algum presente?",
       "Use cronologia_agenda de hoje a 30 dias com busca aniversário e conte os aniversários (de quem e o dia).", se_tem=True),
    # 1.39.0 (o dono, às etapas e ferramentas que faltavam: "pode colocar todas"): com as ferramentas novas dos apps (InventarIA
    # 1.111.0: acaba_em_dias, recursos, buscar_recursos; CronologIA 1.118.0: definir_premio, premio_entregue; OdisseIA 0.13.0:
    # o por_servico do buscar). As duas do prêmio ficam em grupos diferentes: com o prêmio já definido (TOTAL 0), a do Entregue fica.
    _e("consumiveis_semana", "Consumíveis", "Acabam esta semana", "inventario", "InventarIA", "inventario_buscar_itens", "Ponho na lista de compras algum desses?",
       "Use inventario_buscar_itens com acaba_em_dias 7 e conte os consumíveis que acabam até lá (o nome e o dia em que acaba; os que já acabaram também).",
       so_com="consumiveis", se_tem=True, tambem=("economia_por_na_lista",)),
    _e("assinaturas_uso", "Streaming", "Assinaturas em uso", "gerencia", "GerencIA", "gerencia_encerrar_fixo", "Alguma assinatura pode ser cancelada?",
       "Use gerencia_cadastros e veja os fixos das assinaturas de vídeo (o nome e o valor); depois use odisseia_buscar com situacao quero e por_servico true. "
       "Conte cada assinatura paga com quantos títulos a casa quer ver nela (as sem nenhum primeiro; o TOTAL é o das assinaturas pagas).",
       se_tem=True, tambem=("gerencia_cadastros", "odisseia_buscar")),
    _e("recursos", "Recursos", "Recursos novos", "inventario", "InventarIA", "inventario_buscar_recursos", "Quer que eu busque os recursos dos que ainda não têm?",
       "Use inventario_recursos e conte, de cada eletrônico com os recursos guardados, até dois recursos (o equipamento e o recurso; até 6 linhas); "
       "diga também quantos eletrônicos ainda não têm. O TOTAL é o dos que ainda não têm.", se_tem=True, tambem=("inventario_recursos",)),
    _e("equip_sem_manut", "Equipamentos", "Sem manutenção", "cronologia", "CronologIA", "cronologia_criar_compromisso", "Algum desses precisa de manutenção?",
       "Use cronologia_cadastros{do_comodo} e veja as manutenções (os equipamentos de cada uma); depois use inventario_buscar_itens{do_comodo} e conte os "
       "eletrônicos, os eletrodomésticos e as utilidades que não aparecem em nenhuma manutenção (o nome e o cômodo; até 8; o TOTAL é o desses).",
       pedido_sem_filtro=" do cômodo «{onde}» (o campo comodo)", se_tem=True, tambem=("cronologia_cadastros", "inventario_buscar_itens")),
    _e("premio", "Prêmio", "Do período", "cronologia", "CronologIA", "cronologia_definir_premio", "Qual vai ser o prêmio do placar?",
       "Use cronologia_placar e diga o prêmio deste período (quem vencer ganha o quê) e o do próximo, se já tiver. O TOTAL é 1 se este período ainda não tem prêmio e 0 se já tem.",
       se_tem=True, tambem=("cronologia_placar",), so_com="cronologia.recompensas"),
    _e("premio_entregue", "Entrega", "Prêmio entregue", "cronologia", "CronologIA", "cronologia_premio_entregue", "O prêmio já foi entregue?",
       "Use cronologia_placar e conte os períodos anteriores com vencedor e prêmio ainda não entregue (quem venceu, o prêmio e o período). O TOTAL é o desses.",
       se_tem=True, tambem=("cronologia_placar",), so_com="cronologia.recompensas"),
    # 1.40.0 (o dono, às etapas que faltavam: "pode seguir neles"): com o casa_historico daqui, o gerencia_dicas (GerencIA
    # 1.95.0) e o inventario_conferir_novidades (InventarIA 1.112.0); cada uma no seu grupo, para o TOTAL 0 de outra não a tirar
    _e("repor_sozinho", "Repor sozinho", "Fora da reposição", "economia", "EconomIA", "economia_repor", "Quer que o EconomIA lembre de repor algum desses?",
       "Use economia_reposicao e veja o que já está na reposição; depois use inventario_buscar_itens com o cômodo «Consumíveis» e conte os consumíveis "
       "com duração que ainda não estão na reposição (o nome e a duração; até 8; o TOTAL é o desses).",
       so_com="consumiveis", se_tem=True, tambem=("economia_reposicao", "inventario_buscar_itens")),
    _e("sai_hoje", "Estreias de hoje", "Sai hoje", "odisseia", "OdisseIA", "odisseia_resumo", "Quer ver algum desses hoje?",
       "Use odisseia_resumo e conte só os episódios, os filmes e os jogos que saem hoje (o nome e o episódio; o TOTAL é só o dos de hoje).", se_tem=True),
    _e("energia_ontem", "Consumo", "Energia de ontem", "casa", "Home Assistant", "casa_historico", "Quer ver a que horas algum desses ficou ligado?",
       "Use casa_historico com tipo energia e dia ontem e conte o consumo de ontem de cada medidor, com o do dia anterior (até 8; do maior para o menor).", se_tem=True),
    _e("dicas", "Dicas", "Dicas de economia", "gerencia", "GerencIA", "gerencia_dicas", "Quer seguir alguma dessas dicas?",
       "Use gerencia_dicas e conte as dicas de economia (a assinatura e quanto sobra por ano; até 6; o TOTAL é só o das dicas).", se_tem=True),
    _e("novidades_conferir", "Conferência", "Conferir novidades", "inventario", "InventarIA", "inventario_conferir_novidades", "Quer que eu confira as novidades agora?",
       "Use inventario_novidades com limite 1 e diga de quando é a última conferência (conferido_em) e quantas novidades há. O TOTAL é 1 se a última "
       "conferência tem mais de 30 dias ou nunca foi feita e 0 se é mais nova.", so_com="novidades", se_tem=True, tambem=("inventario_novidades",)),
    # 1.41.0 (o dono, às etapas que faltavam: "pode seguir em todas" e "pode adicionar esses também"): com as ferramentas novas da
    # casa (casa_tempo, casa_manutencao), a correria_lembrancas e as dos apps (GerencIA 1.96.0, EconomIA 1.59.0, ResolvIA 2.100.0,
    # InventarIA 1.113.0 e OdisseIA 0.15.0); cada uma no seu grupo
    _e("tempo_hoje", "Tempo", "Tempo de hoje", "casa", "Home Assistant", "casa_tempo", "Quer mudar algum compromisso por causa do tempo?",
       "Use casa_tempo com dias 2 e conte o tempo de agora e a previsão de hoje e de amanhã. O TOTAL é 1 se a previsão de hoje tem chuva forte, "
       "tempestade, granizo ou mais de 60% de chance de chuva e 0 se não.", se_tem=True, tambem=("cronologia_editar_compromisso",)),
    _e("casa_em_dia", "Casa em dia", "Casa em dia", "casa", "Home Assistant", "casa_manutencao", "Quer criar uma tarefa para cuidar de algum desses?",
       "Use casa_manutencao e conte as atualizações pendentes (com a versão), as automações desligadas e o último backup. O TOTAL é o das "
       "atualizações mais o das automações desligadas, mais 1 se o backup tem mais de uma semana.", se_tem=True, tambem=("resolvia_criar_tarefa",)),
    # 1.42.0 (o dono, ao «Algo estranho»: "faz primeiro o lote 1"): o GerencIA 1.97.0 faz a conta, sem a IA dele
    _e("fora_do_padrao", "Fora do padrão", "Gastos fora do padrão", "gerencia", "GerencIA", "gerencia_fora_do_padrao", "Quer corrigir algum desses lançamentos?",
       "Use gerencia_fora_do_padrao e conte o que foge do costume nos gastos do mês: o que veio mais caro, o que parece repetido e a compra grande "
       "(até 8; o TOTAL é o número da primeira linha, e 0 se ela diz que não há nada).", se_tem=True),
    _e("subiu", "Gastos", "O que mais subiu", "gerencia", "GerencIA", "gerencia_comparar_meses", "Quer rever algum desses gastos?",
       "Use gerencia_comparar_meses e conte o total dos dois meses e as categorias que subiram (até 6; o TOTAL é só o das que subiram).", se_tem=True),
    _e("projecao", "Projeção", "Projeção dos investimentos", "gerencia", "GerencIA", "gerencia_projecao", "Quer simular com um aporte por mês?",
       "Use gerencia_projecao com meses 12 e conte quanto há hoje e quanto os investimentos viram em um ano (o TOTAL é o dos investimentos).", se_tem=True),
    _e("promocao", "Preços bons", "Promoção de verdade", "economia", "EconomIA", "economia_historico_precos", "Quer aproveitar algum desses preços?",
       "Use economia_historico_precos sem produto e conte só os itens da lista que estão abaixo da média hoje (o preço, a loja e a média; até 8; "
       "o TOTAL é só o dos que estão abaixo da média).", se_tem=True, so_com="economia.online"),
    _e("precos_hoje", "Busca", "Preços de hoje", "economia", "EconomIA", "economia_buscar_agora", "Quer que eu busque os preços agora?",
       "Use economia_lista e diga quantos itens há na lista e quantos estão sem preço (o TOTAL é o dos itens da lista).", se_tem=True, tambem=("economia_lista",)),
    _e("memoria_ia", "Memória", "Memória da IA", "correria", "CorrerIA", "correria_esquecer", "Alguma dessas frases não vale mais?",
       "Use correria_lembrancas e conte as frases guardadas, com o número de cada uma (até 20).", se_tem=True, tambem=("correria_lembrancas",)),
    _e("paradas", "Paradas", "Tarefas paradas", "resolvia", "ResolvIA", "resolvia_editar_tarefa", "Quer dar um prazo a alguma dessas?",
       "Use resolvia_tarefas com na_lista_ha_dias 30 e quando sem_prazo e conte as tarefas sem prazo que estão na lista há mais de um mês "
       "(a tarefa e há quantos dias; até 8).", se_tem=True, tambem=("resolvia_tarefas",)),
    _e("pendencias", "Pendências", "Pendências por lista", "resolvia", "ResolvIA", "resolvia_relatorio", "Quer ver as tarefas de alguma dessas listas?",
       "Use resolvia_relatorio e conte as pendentes e as atrasadas de cada lista (o TOTAL é o das pendentes).", se_tem=True),
    _e("garantias", "Garantias", "Garantias vencendo", "inventario", "InventarIA", "inventario_buscar_itens", "Quer acionar alguma dessas garantias?",
       "Use inventario_buscar_itens com garantia_em_dias 60 e conte os itens com a garantia que acaba nos próximos dois meses (o item e até quando; até 8). "
       # 1.125.1: com os Anexos do InventarIA 1.180.0, a nota fiscal ou a garantia de cada um (a ferramenta lê um item de cada vez)
       "Se houver a ferramenta inventario_anexos, use-a com o id de cada um (no máximo 6) e diga se a nota fiscal ou a garantia está anexada.",
       so_com="garantia", se_tem=True),
    _e("ver_hoje", "Sugestões de hoje", "O que ver hoje", "odisseia", "OdisseIA", "odisseia_sugerir", "Quer começar algum desses?",
       "Use odisseia_sugerir com quantos 5 e conte as sugestões, cada uma com o porquê.", se_tem=True),
    # 1.49.0 (a ordem combinada com o dono depois da auditoria: "Ok segue assim"): as etapas do que entrou nos apps hoje (as
    # Vendas e a FIPE do InventarIA 1.114.0 e 1.115.0; as cotações, a previsão, a conta de luz, o câmbio e o benefício novo do
    # GerencIA 1.98.0 a 1.103.0; o combustível do EconomIA 1.63.0; os livros do OdisseIA 0.16.0; o Hoje do CronologIA 1.122.0),
    # cada uma no seu grupo (o benefício novo, no dos Benefícios: sem pedido, só pergunta)
    _e("a_venda", "Vendas", "À venda", "inventario", "InventarIA", "inventario_marcar_vendido", "Algum desses já foi vendido?",
       "Use inventario_vendas e conte os itens à venda (o nome e o preço pedido; até 8; o TOTAL é só o dos que estão à venda).",
       se_tem=True, tambem=("inventario_vendas",)),
    _e("vendidos_lancar", "Recebimentos", "Vendidos sem lançar", "inventario", "InventarIA", "inventario_receber_venda",
       "Quer lançar no GerencIA o recebido de algum desses?",
       "Use inventario_vendas e conte os vendidos com recebimento_no_gerencia false (o nome, o valor da venda e o dia; até 8; o TOTAL é só o "
       "desses). Se gerencia_recebe é false, o TOTAL é 0.", se_tem=True, tambem=("inventario_vendas",)),
    _e("fipe", "Veículos", "Tabela FIPE", "inventario", "InventarIA", "inventario_editar_item", "Quer usar o valor da FIPE em algum desses veículos?",
       "Use inventario_buscar_itens com o cômodo «Bens» e, para cada veículo (até 4), use inventario_fipe com o id dele e conte o valor da "
       "FIPE, o valor gravado e a diferença (os sem o código FIPE ficam de fora; o TOTAL é o dos que têm).",
       so_com="bens", se_tem=True, tambem=("inventario_fipe", "inventario_buscar_itens")),
    _e("cotacoes", "Bolsa", "Cotações", "gerencia", "GerencIA", "gerencia_conferir_agora", "Quer atualizar as cotações agora?",
       "Use gerencia_investimentos e conte só os papéis da bolsa (o código, a quantidade, o valor e o dia da cotação; o TOTAL é o dos papéis).",
       se_tem=True, tambem=("gerencia_investimentos",)),
    _e("previsao", "Previsão", "Previsão do mês", "gerencia", "GerencIA", "gerencia_previsao_mes", "Quer rever algum gasto para o mês fechar melhor?",
       "Use gerencia_previsao_mes e conte o que já saiu, o que está marcado até o fim do mês, o dia a dia que ainda deve vir e o previsto, "
       "com a média dos últimos meses. O TOTAL é 1 se o previsto passa da média e 0 se não.", se_tem=True),
    _e("beneficio_novo", "Benefícios", "Novo", "gerencia", "GerencIA", "gerencia_novo_beneficio", "Tem algum benefício novo para guardar?"),
    _e("conta_luz", "Conta de luz", "Conta de luz", "gerencia", "GerencIA", "gerencia_conta_de_luz", "Quer ver o que mais gasta agora?",
       "Use gerencia_conta_de_luz e conte quanto a conta de luz já deu neste mês e a projeção do mês inteiro. O TOTAL é 1 com a conta de "
       "luz ligada e 0 se ela não está ligada no GerencIA.", se_tem=True, tambem=("casa_estado",)),
    _e("cambio_viagem", "Câmbio", "Câmbio de hoje", "gerencia", "GerencIA", "gerencia_cambio", "Quer converter algum valor para a viagem?",
       "Use gerencia_cambio e conte a cotação de hoje do dólar, do euro e da libra."),
    _e("combustivel", "Combustível", "Preço do combustível", "economia", "EconomIA", "economia_combustivel", "Quer um lembrete para abastecer no mais barato?",
       "Use economia_combustivel e conte o preço médio da gasolina e do etanol na cidade e o posto mais barato de cada (o TOTAL é o dos "
       "combustíveis com preço).", se_tem=True, tambem=("resolvia_criar_tarefa",)),
    _e("quero_ler", "Livros", "Quero ler", "odisseia", "OdisseIA", "odisseia_marcar", "Já leu algum desses?",
       "Use odisseia_buscar com tipo livro e situacao quero e conte os livros que a casa quer ler (o nome e o autor; até 8). Se os livros "
       "estão desligados no OdisseIA, o TOTAL é 0.", se_tem=True),
    _e("rotinas_atrasadas", "Rotinas atrasadas", "Para hoje", "cronologia", "CronologIA", "cronologia_mudar_dia", "Alguma dessas fica para hoje?",
       "Use cronologia_resumo e conte as rotinas de hoje que estão atrasadas ou são de ontem e não foram feitas (o nome e há quantos dias; "
       "até 8; o TOTAL é só o dessas).", se_tem=True, tambem=("cronologia_resumo",)),
    # 1.79.0 (o dono, às etapas novas dos apps: "pode fazer estas"): com as leituras novas (GerencIA 1.117.0 e 1.118.0, ResolvIA
    # 2.119.0 e 2.122.0, MemorIA 1.71.0), cada uma no seu grupo
    _e("metas", "Metas", "Vantagens dos benefícios", "gerencia", "GerencIA", "gerencia_metas", "Já dá para pegar alguma dessas vantagens?",
       "Use gerencia_metas e conte as vantagens dos benefícios: as que já dão primeiro, depois as mais perto (o que ganha e quanto falta; até 6; "
       "sem as que não têm como saber). O TOTAL é só o das que já dão.", se_tem=True),
    _e("gastos_mes", "Por categoria", "Gastos por categoria", "gerencia", "GerencIA", "gerencia_gastos_mes", "Alguma categoria passou do que você queria este mês?",
       "Use gerencia_gastos_mes e conte o total do mês e o gasto de cada categoria (o nome e o valor, da maior para a menor; até 8; o TOTAL é o "
       "das categorias).", se_tem=True),
    _e("por_pessoa", "Quem faz", "Quem faz o quê", "resolvia", "ResolvIA", "resolvia_por_pessoa", "Alguém está com tarefa demais?",
       "Use resolvia_por_pessoa e conte quantas tarefas abertas cada pessoa tem, com as atrasadas, e as da casa, sem dono (o TOTAL é o das "
       "pessoas com alguma tarefa).", se_tem=True),
    _e("dia_fixo", "Dia fixo", "Voltar num dia certo", "resolvia", "ResolvIA", "resolvia_editar_tarefa", "Alguma tarefa deveria voltar sempre no mesmo dia?",
       "Use resolvia_repeticoes e conte as tarefas que voltam a cada tantos dias depois de concluídas (o nome e de quanto em quanto tempo; até 8; "
       "sem as que já voltam num dia da semana ou do mês). O TOTAL é só o dessas. Para mudar, resolvia_editar_tarefa com repetir_semana ou "
       "repetir_dia_mes.", se_tem=True, tambem=("resolvia_repeticoes",)),
    _e("lembretes_hoje", "Lembretes", "Lembretes de hoje", "memoria", "MemorIA", "memoria_editar_bloco", "Algum bloco de hoje precisa mudar de horário?",
       "Use memoria_lembretes_hoje e conte os blocos que abrem hoje, com a hora de cada um (os que já passaram por último).", se_tem=True,
       tambem=("memoria_lembretes_hoje",)),
    # 1.106.0 (o dono: "O esquema de salário que fizemos… funciona no correria e está nas configurações das rondas?"): o Salário
    # por hora do GerencIA 1.150.0 nas rondas, só com ele ligado e pronto lá (so_com horas: o Horas trabalhadas no Adicionar, opcoes_apps)
    _e("horas_hoje", "Horas", "Horas de hoje", "gerencia", "GerencIA", "gerencia_lancar_horas", "Quantas horas você trabalhou hoje?",
       "Use gerencia_horas e conte as horas lançadas neste mês, a previsão do mês e quanto vai no salário; diga se hoje já tem horas "
       "lançadas. O TOTAL é 1 se hoje ainda não tem horas lançadas e 0 se já tem.", so_com="horas", se_tem=True, tambem=("gerencia_horas",),
       depois="Para lançar, use gerencia_lancar_horas com as horas como eu disser (8, 7,5 ou 7:30), de hoje."),
    _e("horas_mes", "Horas do mês", "Horas do mês", "gerencia", "GerencIA", "gerencia_lancar_horas", "Falta lançar as horas de algum dia?",
       "Use gerencia_horas e conte as horas lançadas neste mês, a média por dia útil, a previsão do mês e quanto vai no salário, que entra "
       "no mês seguinte (os últimos dias lançados, até 6). O TOTAL é o número de dias com horas lançadas no mês.", so_com="horas",
       tambem=("gerencia_horas",), depois="Para lançar, use gerencia_lancar_horas uma vez para cada dia, com a data (AAAA-MM-DD) e as horas."),
    # 1.117.0 (o dono, às etapas com o que entrou nos apps nesta semana: "Sim, faz"): o Procurar dos benefícios e o O mês fecha do
    # GerencIA (1.161.0 e 1.150.0), o Simular o carrinho do EconomIA e o Apagar várias do ResolvIA
    _e("beneficios_cartoes", "Benefícios", "Benefícios dos cartões", "gerencia", "GerencIA", "gerencia_procurar_beneficios",
       "Quer que eu procure os benefícios dos seus cartões?",
       depois="Para procurar, use gerencia_procurar_beneficios com grupo cartoes (sem quais, só os cartões que ainda não têm benefício). A "
              "procura roda em segundo plano: o que a IA achar fica em Mais › Benefícios do GerencIA, para conferir."),
    _e("mes_fecha", "O mês fecha", "O mês fecha", "gerencia", "GerencIA", "gerencia_mes_fecha", "O mês do caixa fecha no dia certo?",
       "Use gerencia_previsao_mes e diga de que dia a que dia vai o mês do caixa agora (sem o «de … a …» na resposta, o mês vai do dia 1 "
       "ao último dia).", tambem=("gerencia_previsao_mes",),
       depois="Para mudar, use gerencia_mes_fecha com o modo: ultimo (o último dia do mês), dia (com o dia, de 1 a 28) ou salario (com o "
              "fixo do salário)."),
    _e("carrinho", "Onde comprar", "Simular carrinho", "economia", "EconomIA", "economia_carrinho", "Quer simular o carrinho no site da loja?",
       se_tem=True, depois="Para simular, use economia_carrinho com a loja (a do roteiro, se eu disser sim) e conte o total, o que está fora "
                           "do estoque, o frete e as promoções do carrinho."),
    _e("apagar_tarefas", "Para apagar", "Tarefas para apagar", "resolvia", "ResolvIA", "resolvia_apagar_tarefas", "Quer apagar alguma dessas de uma vez?",
       "Use resolvia_tarefas com na_lista_ha_dias 90 e conte as tarefas que estão na lista há mais de três meses (a tarefa, a lista e há "
       "quantos dias; até 8). O TOTAL é só o dessas.", se_tem=True, tambem=("resolvia_tarefas",),
       depois="Para apagar várias, use resolvia_apagar_tarefas uma vez só, com os ids de todas."),
    # 1.125.0 (o dono: «Já está na fila a criação de novas rondas se necessário, de novas etapas e de novos templates de
    # quadros?»): as etapas do que entrou nos apps (as Rotinas esquecidas da CronologIA 1.191.0, os Anexos 1.193.0, o Escolher a
    # marca do EconomIA 1.110.0, as Novidades dos jogos do OdisseIA 0.52.0) e dos números de cada app (a ferramenta indicadores,
    # a mesma dos Gráficos da casa): cada uma só pergunta o que dá para fazer (mudar, tirar, pagar, pôr na lista), no seu grupo
    _e("puladas", "Mais puladas", "Mais puladas", "cronologia", "CronologIA", "cronologia_editar_compromisso", "Alguma dessas precisa mudar de horário?",
       "Use cronologia_rotinas_esquecidas e conte as mais puladas (o nome, quem faz e quantas vezes foi pulada de quantas, com a taxa; até 6). "
       "O TOTAL é só o das mais puladas.", se_tem=True, tambem=("cronologia_rotinas_esquecidas",),
       depois="Para mudar o horário ou a repetição, use cronologia_editar_compromisso; para tirar, cronologia_apagar_compromisso."),
    _e("esquecidas", "Esquecidas", "Esquecidas", "cronologia", "CronologIA", "cronologia_mudar_dia", "Alguma dessas fica para hoje?",
       "Use cronologia_rotinas_esquecidas e conte as esquecidas (o nome, há quanto tempo e quantas foram feitas de quantas; até 6). "
       "O TOTAL é só o das esquecidas.", se_tem=True, tambem=("cronologia_rotinas_esquecidas",),
       depois="Para trazer para hoje, use cronologia_mudar_dia; para mudar a repetição, cronologia_editar_compromisso; para tirar, cronologia_apagar_compromisso."),
    _e("remedio_atraso", "Remédios atrasados", "Tomados com atraso", "cronologia", "CronologIA", "cronologia_editar_compromisso", "Quer mudar o horário de algum desses remédios?",
       "Use cronologia_indicadores e conte as doses de remédio esquecidas e as tomadas com atraso nos últimos 30 dias (os números que começam "
       "com doses_); depois, com cronologia_cadastros, diga o horário de cada remédio (até 6). O TOTAL é a soma das esquecidas e das atrasadas.",
       se_tem=True, tambem=("cronologia_indicadores", "cronologia_cadastros"), so_com="cronologia.remedios"),
    _e("boleto", "Boletos", "Conta com boleto", "cronologia", "CronologIA", "cronologia_marcar_feito", "Alguma dessas contas já foi paga?",
       # 1.125.1: a agenda não diz os anexos e o cronologia_anexos lê um item de cada vez (sem o item, a lista dos que têm anexos)
       "Use cronologia_agenda de hoje a 14 dias e veja as contas que vencem até lá. Depois use cronologia_anexos sem o item, que lista os "
       "itens com anexos (o nome, o tipo, o id e quantos). Para cada conta que está nas duas, no máximo 6, use cronologia_anexos com o item "
       "(o id) e veja se um anexo é o boleto. Conte as contas com boleto (o nome, o dia, o valor e o nome do anexo). O TOTAL é só o dessas.",
       se_tem=True, tambem=("cronologia_agenda", "cronologia_anexos"), so_com="cronologia.contas"),
    _e("atrasadas_sobem", "Atrasadas crescendo", "Atrasadas crescendo", "resolvia", "ResolvIA", "resolvia_editar_tarefa", "Alguma dessas precisa de outro prazo?",
       "Use resolvia_indicadores: se há mais tarefas atrasadas agora do que há 7 dias, use resolvia_tarefas e conte as atrasadas (a tarefa e "
       "desde quando; até 8); se não cresceram, diga só quantas são. O TOTAL é o de atrasadas quando cresceram e 0 quando não.",
       se_tem=True, tambem=("resolvia_indicadores", "resolvia_tarefas"), so_com="resolvia.prazos"),
    _e("velhas", "Pendências velhas", "Há mais de 30 dias", "resolvia", "ResolvIA", "resolvia_editar_tarefa", "Alguma dessas pode sair da lista?",
       "Use resolvia_tarefas com na_lista_ha_dias 30 e conte as pendentes que estão na lista há mais de um mês, com prazo ou sem (a tarefa, de "
       "quem é e há quantos dias; até 8). O TOTAL é só o dessas.", se_tem=True, tambem=("resolvia_tarefas",),
       depois="Para passar para outra pessoa ou dar um prazo, use resolvia_editar_tarefa; para tirar, resolvia_apagar_tarefa."),
    _e("diario", "Diário", "Diário parado", "memoria", "MemorIA", "memoria_acrescentar", "Quer anotar algo agora?",
       "Use memoria_indicadores e diga há quantos dias ninguém escreve (dias_sem_escrever) e qual foi o último bloco escrito, se ela disser. "
       "O TOTAL é esse número de dias se for 14 ou mais e 0 se for menos.", se_tem=True, tambem=("memoria_indicadores",)),
    _e("abre_sem_escrita", "Abre sozinho", "Abre e ninguém escreve", "memoria", "MemorIA", "memoria_editar_bloco", "Algum desses horários pode sair?",
       "Use memoria_indicadores (abrem_sem_escrita) e memoria_resumo: conte os blocos que abrem sozinhos e em que ninguém escreveu nas últimas "
       "7 vezes (o bloco e quando abre; até 6). O TOTAL é o abrem_sem_escrita.", se_tem=True, tambem=("memoria_indicadores", "memoria_resumo")),
    _e("checklists", "Checklists", "Abertos há muito tempo", "memoria", "MemorIA", "memoria_editar_folha", "Algum desses itens já foi feito?",
       "Use memoria_indicadores (checklists_abertos_30d) e memoria_buscar: conte as folhas com itens de checklist abertos há 30 dias ou mais "
       "(a folha, o bloco e quantos itens; até 6). O TOTAL é o checklists_abertos_30d.", se_tem=True, tambem=("memoria_indicadores", "memoria_buscar")),
    _e("renda", "Renda comprometida", "Acima do limite", "gerencia", "GerencIA", "gerencia_encerrar_fixo", "Algum desses fixos pode sair?",
       "Use gerencia_indicadores: se a renda comprometida (renda_comprometida_pct) está com o sinal ruim, use gerencia_cadastros e conte os "
       "maiores fixos, parcelas e assinaturas (o nome e o valor; até 6); se não, diga só a porcentagem. O TOTAL é 1 se o sinal é ruim e 0 se não.",
       se_tem=True, tambem=("gerencia_indicadores", "gerencia_cadastros")),
    _e("cartao", "Cartão", "Perto do limite", "gerencia", "GerencIA", "gerencia_lancamentos", "Algum desses lançamentos está errado?",
       "Use gerencia_indicadores: se o uso do cartão (cartao_uso_pct) está com o sinal ruim, use gerencia_lancamentos e conte as maiores "
       "compras no cartão neste mês (o nome, o valor e o dia; até 6); se não, diga só quanto do limite foi usado. O TOTAL é 1 se o sinal é ruim e 0 se não.",
       se_tem=True, tambem=("gerencia_indicadores",)),
    _e("caixa", "Saldo previsto", "Negativo em 14 dias", "gerencia", "GerencIA", "gerencia_contas_a_pagar", "Alguma dessas contas pode mudar de dia?",
       "Use gerencia_indicadores (saldo_previsto): se o caixa fica negativo em algum dos próximos 14 dias, diga o primeiro dia e o valor e, com "
       "gerencia_contas_a_pagar, as contas que vencem até lá (o nome, o valor e o dia; até 6). O TOTAL é 1 se fica negativo e 0 se não.",
       se_tem=True, tambem=("gerencia_indicadores",)),
    _e("sem_marca", "Marcas", "Sem marca escolhida", "economia", "EconomIA", "economia_escolher_marca", "Quer que eu veja a marca mais em conta de algum desses?",
       "Use economia_lista e conte os itens da lista sem marca no nome (como «leite» ou «sabão em pó»; até 6). O TOTAL é só o desses.",
       se_tem=True, tambem=("economia_lista",), so_com="economia.online",
       depois="Para escolher, use economia_escolher_marca com o produto e diga a mais em conta; para trocar o nome na lista, economia_mudar_item."),
    _e("repor_14", "Reposição 14 dias", "Acaba em 14 dias", "economia", "EconomIA", "economia_por_na_lista", "Ponho na lista algum desses?",
       "Use economia_reposicao e conte o que está na hora de repor ou acaba nos próximos 14 dias e ainda não está na lista (o nome e o dia; até 8). "
       "O TOTAL é só o desses.", se_tem=True, tambem=("economia_reposicao",), so_com="economia.repor"),
    _e("novidades_jogos", "Novidades dos jogos", "Novidades dos jogos", "odisseia", "OdisseIA", "odisseia_marcar", "Quer voltar a jogar algum desses?",
       "Use odisseia_novidades e conte as novidades novas desde a última olhada (o jogo, o que é e a data; até 6). O TOTAL é só o das novas.",
       se_tem=True, tambem=("odisseia_novidades",), so_com="odisseia.jogos"),
    _e("parados_od", "Parados", "Parado há muito tempo", "odisseia", "OdisseIA", "odisseia_marcar", "Algum desses você largou de vez?",
       # 1.125.1: o odisseia_buscar não tem a situação em andamento (só quero e visto); o parados do odisseia_indicadores são as
       # séries e os livros em andamento sem andar há mais de um mês (o detalhe diz os mais parados) e o odisseia_resumo, as séries em andamento
       "Use odisseia_indicadores e veja o parados (as séries e os livros em andamento sem andar há mais de um mês; o detalhe diz os mais "
       "parados e há quanto tempo). Depois use odisseia_resumo e conte as séries e os livros em andamento que estão parados (o nome, onde "
       "parou e há quanto tempo; até 6). O TOTAL é o parados.", se_tem=True, tambem=("odisseia_indicadores", "odisseia_resumo")),
    _e("quero_velho", "Quero antigo", "Na lista há muito tempo", "odisseia", "OdisseIA", "odisseia_apagar", "Algum desses pode sair da lista?",
       "Use odisseia_indicadores (quero_velhos) e odisseia_buscar com a situação quero: conte os que estão na lista há muito tempo (o nome, o "
       "tipo e desde quando; até 6). O TOTAL é o quero_velhos.", se_tem=True, tambem=("odisseia_indicadores", "odisseia_buscar")),
    # a casa toda, pelos números de todos os apps (a mesma leitura dos Gráficos da casa): a IA cuida pelas ferramentas de cada app
    _e("saude_casa", "Saúde da casa", "O que pede atenção", "correria", "CorrerIA", "correria_indicadores_da_casa", "Quer cuidar de algum desses agora?",
       "Use correria_indicadores_da_casa e conte os números com o sinal ruim (o app, o número e o valor; até 6). O TOTAL é o de números ruins.", se_tem=True),
    _e("piorou_casa", "O que piorou", "O que piorou no mês", "correria", "CorrerIA", "correria_indicadores_da_casa", "Quer fazer algo sobre algum desses?",
       "Use correria_indicadores_da_casa e compare os dois últimos meses fechados do mensal de cada app: conte o que piorou (o app, o número, "
       "antes e agora; até 6). O TOTAL é só o que piorou.", se_tem=True),
    # 1.146.0 (o dono: "sim, pode colocar"): voos das férias (CronologIA 1.203.0), preço de mercado (InventarIA 1.194.0),
    # cotas das integrações (CorrerIA 1.143.0 + 5 apps) e amados/odiados (InventarIA 1.191.0 / 1.194.1)
    _e("voos", "Voos", "Voos da viagem", "cronologia", "CronologIA", "cronologia_voos", "Falta cadastrar algum voo da viagem?",
       "Use cronologia_voos e conte os próximos voos acompanhados (o código, a rota, a data, a hora, o portão e se há atraso ou cancelamento; até 6). "
       "O TOTAL é o dos próximos voos (ou 1 se há férias marcadas e nenhum voo cadastrado)."),
    _e("preco_mercado", "Preço de mercado", "Conferir preço de mercado", "inventario", "InventarIA", "inventario_preco_mercado",
       "Quer pesquisar o preço de mercado de algum desses itens?",
       "Use inventario_vendas e conte os itens à venda (o nome e o preço pedido; até 6). Se não houver nenhum à venda, use "
       "inventario_buscar_itens com a ordem valor e conte os 6 itens mais valiosos. O TOTAL é o dos itens contados.",
       se_tem=True, tambem=("inventario_vendas", "inventario_buscar_itens"),
       depois="Para consultar o preço de mercado usado, use inventario_preco_mercado com o id do item; se eu pedir para atualizar o valor, use inventario_editar_item."),
    _e("cotas", "Cotas", "Cotas das integrações", "correria", "CorrerIA", "correria_cotas", "Alguma integração precisa de atenção na cota?",
       "Use correria_cotas e conte só as APIs gratuitas cujo uso já chegou a 80% ou mais do limite (o app, o nome da API, quanto foi usado e o limite; até 8). "
       "O TOTAL é só o das APIs com 80% ou mais (0 se todas estiverem folgadas).", se_tem=True),
    _e("gostos", "Gostos", "Amados e odiados", "inventario", "InventarIA", "inventario_gosto_consumivel",
       "Quer marcar algum produto nos seus gostos?",
       "Use inventario_amados_e_odiados e conte quantos itens amados e quantos odiados já existem (cite até 3 amados e até 3 odiados, sem arquivados).",
       so_com="consumiveis", tambem=("inventario_amados_e_odiados",),
       depois="Para marcar um consumível do inventário como item amado ou odiado, use inventario_gosto_consumivel; para marcar um item ou marca de fora do inventário, use inventario_odiar_marca."),
]}}
for _x in MAIS["mais"]["etapas"]:
    _x["orig"], _x["da"] = _x["id"], "mais"

# 1.34.0 (o dono, à oferta de duas rondas inteiras prontas, a do patrimônio e a da semana: "pode fazer"): duas rondas daqui
# montadas com as etapas do MAIS (cada etapa leva o de "mais.<id>": no catálogo ela aparece uma vez só, pelo MAIS)
def _ronda_de_mais(nome, resumo, ids):
    por_id = {e["id"]: e for e in MAIS["mais"]["etapas"]}
    return {"nome": nome, "onde": None, "resumo": resumo, "de_mais": True, "etapas": [dict(copy.deepcopy(por_id[i]), de=f"mais.{i}") for i in ids]}


for _rid, _r in (("patrimonio", _ronda_de_mais("Ronda do patrimônio", "Saber quanto a casa tem e deixar os investimentos e os bens com o valor certo.",
                                               ["invest", "invest_vence", "invest_novo", "cotacoes", "oportunidades", "milhas", "bens", "bem_novo", "fipe", "valiosos", "sem_valor",
                                                "sem_foto", "a_venda", "preco_mercado", "vendidos_lancar", "novidades", "novidades_conferir", "garantias", "recursos"])),
                 ("semana", _ronda_de_mais("Ronda da semana", "Planejar a semana: o que vence, o que está parado e o que precisa de atenção.",
                                           ["hoje", "comece", "semana", "paradas", "pendencias", "externos", "por_pessoa", "agenda_semana", "aniversarios", "manut", "equip_sem_manut", "remedios",
                                            "consumiveis_semana", "atrasadas", "horas_mes", "placar", "premio", "premio_entregue", "combustivel"])),
                 # 1.36.0: a do OdisseIA, sem cômodo
                 ("lazer", _ronda_de_mais("Ronda do lazer", "Escolher o que ver, jogar e ler, e manter as séries em dia.",
                                          ["continuar", "quem_viu", "lancamentos", "quero_ver", "quero_jogar", "quero_ler", "ver_hoje", "em_alta", "estreias", "colecoes", "assinaturas_uso"])),
                 # 1.37.0: cinco rondas novas, todas com as etapas do MAIS
                 ("dia", _ronda_de_mais("Ronda do dia", "Começar o dia sabendo o tempo, a agenda, os remédios e por onde começar.",
                                        ["tempo_hoje", "temperatura", "agenda_hoje", "lembretes_hoje", "remedio_hoje", "rotinas_atrasadas", "hoje", "comece", "pular", "sai_hoje", "sem_resposta"])),
                 ("noite", _ronda_de_mais("Ronda da noite", "Fechar a casa antes de dormir e deixar o dia de amanhã pronto.",
                                          ["ligado", "luzes", "seguranca", "remedio_hoje", "horas_hoje", "agenda_hoje", "sai_hoje", "ver_hoje", "amanha"])),
                 ("financas", _ronda_de_mais("Ronda das finanças", "Deixar as contas em dia: as faturas, os lançamentos, o saldo e os benefícios.",
                                             ["faturas_email", "atrasadas", "lancados", "recebidos", "horas_mes", "vendidos_lancar", "saldo", "beneficios", "beneficios_cartoes",
                                              "beneficio_novo", "metas", "gastos_mes", "fora_do_padrao", "subiu", "previsao", "mes_fecha", "conta_luz", "projecao", "milhas", "assinaturas", "assinaturas_uso", "dicas"])),
                 ("anotacoes", _ronda_de_mais("Ronda das anotações", "Arrumar as anotações: o que está parado, sem horário ou sem categoria.",
                                              ["blocos", "folhas", "horarios", "lembretes_hoje", "sem_horario", "sem_categoria", "parados", "arquivados"])),
                 # 1.38.0: a casa no Home Assistant, sem cômodo
                 ("aparelhos", _ronda_de_mais("Ronda dos aparelhos", "Ver no Home Assistant o que gasta, o que ficou aberto e o que precisa de cuidado.",
                                              ["ligado", "energia", "energia_ontem", "luzes", "temperatura", "seguranca", "baterias", "sem_resposta", "casa_em_dia", "aspirador", "equip_sem_manut", "recursos"])),
                 ("viagem", _ronda_de_mais("Ronda da viagem", "Viajar tranquilo: as contas pagas, os remédios na mala e a casa fechada.",
                                           ["ferias", "voos", "contas_viagem", "cambio_viagem", "remedios_levar", "lista_viagem", "combustivel", "ligado", "luzes", "seguranca", "baterias"])),
                 # 1.125.0: a Revisão do mês, dos números de todos os apps (o que os Gráficos da casa mostram), cada etapa com o que dá para fazer
                 ("revisao", _ronda_de_mais("Revisão do mês", "No começo do mês: a saúde da casa, o que piorou, o orçamento e o que acaba em 14 dias.",
                                            ["saude_casa", "piorou_casa", "caixa", "renda", "cartao", "subiu", "atrasadas_sobem", "velhas", "puladas",
                                             "esquecidas", "remedio_atraso", "diario", "checklists", "repor_14", "consumiveis_semana", "garantias", "quero_velho", "cotas"]))):
    RONDAS[_rid] = _r
    PADRAO[_rid] = copy.deepcopy(_r)


# 1.37.0: e etapas do MAIS também nas rondas daqui que não são feitas só delas: (ronda, depois de qual etapa, [as do MAIS])
for _rid, _depois, _ids in (("casa", "rotina_sai", ["manut"]), ("casa", "manut", ["equip_sem_manut"]), ("casa", "item_mudou", ["sem_foto"]), ("casa", "pet", ["ligado"]),
                            ("compras", "acabando", ["repor_sozinho"]), ("compras", "ofertas", ["promocao", "cupons", "precos_hoje"]),
                            ("chegada", "fora", ["reposto"]),
                            ("mes", "contas", ["recebidos", "fixos", "saldo", "faturas_email"]), ("mes", "tarefas", ["repete"]),
                            ("mes", "repor", ["parados", "memoria_ia"]), ("mes", "itens", ["garantias"]), ("mes", "saldo", ["subiu"]), ("mes", "subiu", ["previsao"]),
                            # 1.57.3 (o dono: "rondas com uma pergunta só é sacanagem… coloca pelo menos umas 3"): a casa no Home
                            # Assistant, que está sempre lá, também no mês (o dia, a noite e a viagem ganharam as delas acima)
                            ("mes", "memoria_ia", ["casa_em_dia", "baterias"]),
                            # 1.79.0: quem faz o quê e o dia fixo, depois das repetições
                            ("mes", "repete", ["por_pessoa", "dia_fixo"]),
                            # 1.117.0: o carrinho depois do roteiro, e as tarefas para apagar depois do dia fixo
                            ("compras", "roteiro", ["carrinho"]), ("mes", "dia_fixo", ["apagar_tarefas"]),
                            # 1.125.0: as etapas novas também nas rondas em que cabem
                            ("semana", "paradas", ["velhas", "atrasadas_sobem"]), ("semana", "manut", ["puladas", "esquecidas"]),
                            ("semana", "remedios", ["remedio_atraso"]), ("financas", "atrasadas", ["boleto"]),
                            ("financas", "mes_fecha", ["caixa", "renda", "cartao"]), ("anotacoes", "parados", ["diario", "abre_sem_escrita", "checklists"]),
                            ("compras", "limpar", ["sem_marca"]), ("lazer", "quero_ler", ["novidades_jogos", "parados_od", "quero_velho"]),
                            # 1.146.0: amados e odiados na chegada das compras
                            ("chegada", "consumivel", ["gostos"])):
    _por_id = {e["id"]: e for e in MAIS["mais"]["etapas"]}
    for _r in (RONDAS[_rid], PADRAO[_rid]):
        _k = next(i for i, e in enumerate(_r["etapas"]) if e["id"] == _depois) + 1
        _r["etapas"][_k:_k] = [dict(copy.deepcopy(_por_id[i]), de=f"mais.{i}") for i in _ids]


def precisa_todas(e):
    """As ferramentas que a etapa usa e que precisam existir: a dela e as de tambem (a que lê outro app)."""
    return (e["precisa"], *e.get("tambem", ()))


def catalogo():
    """As etapas prontas, para escolher numa ronda: [{de, app, nome_app, grupo, titulo, pergunta, le, precisa, tambem, ronda}].
    Uma etapa do MAIS numa ronda daqui aparece uma vez só, pelo MAIS."""
    return [{"de": f"{rid}.{e['id']}", "app": e["app"], "nome_app": e["nome_app"], "grupo": e["grupo"], "titulo": e["titulo"],
             "pergunta": _mostrar(e["pergunta"]), "le": bool(e.get("pedido")), "precisa": e["precisa"], "tambem": list(e.get("tambem", ())), "ronda": r["nome"]}
            for rid, r in {**PADRAO, **MAIS}.items() if not r.get("de_mais") for e in r["etapas"] if rid == "mais" or not e.get("de")]


def _pronta(de):
    rid, _, eid = str(de or "").partition(".")
    return next((e for e in (PADRAO.get(rid) or MAIS.get(rid) or {}).get("etapas", []) if e["id"] == eid), None)


# ---------- 1.32.0 (o dono: "criar algo aqui para indicar quando a pergunta deve ocorrer, para eu escrever algo como: não
# perguntar sobre pet shop no cômodo do quarto"): numa ronda por cômodo, cada etapa pode ter o Quando perguntar. A frase é da
# pessoa, mas quem decide não é a IA: o app acha na frase os nomes dos cômodos (os do InventarIA; o nome mais comprido primeiro,
# para «Quarto de hóspedes» não virar «Quarto») e vê se a frase nega (não, nunca, menos, exceto, sem, fora, pular): negando, a
# pergunta não sai nesses cômodos (fora); senão, só sai neles (so). A tela mostra o que foi entendido, embaixo do campo.
NEGA_RE = re.compile(r"(?<![a-z0-9])(nao|nunca|menos|exceto|sem|fora|pular|pule|tirar|tire)(?![a-z0-9])")


def _norm(t):
    import unicodedata
    return " ".join("".join(c for c in unicodedata.normalize("NFD", str(t or "").lower()) if unicodedata.category(c) != "Mn").split())


def quando_regra(texto, comodos):
    """{fora: [cômodos]} | {so: [cômodos]} | {} (nenhum cômodo reconhecido na frase)."""
    t, achados = f" {_norm(texto)} ", []
    for c in sorted({str(c) for c in comodos or [] if _norm(c)}, key=lambda c: (-len(_norm(c)), c)):
        alvo = re.compile(rf"(?<![a-z0-9]){re.escape(_norm(c))}(?![a-z0-9])")
        if alvo.search(t):
            achados.append(c)
            t = alvo.sub(" ", t)
    if not achados:
        return {}
    ordem = [c for c in comodos if c in achados]
    return {"fora": ordem} if NEGA_RE.search(_norm(texto)) else {"so": ordem}


def vale_em(e, onde):
    """A etapa sai neste cômodo? (sem regra, ou numa ronda sem cômodo, sempre)"""
    n = _norm(onde)
    if not e or not n:
        return True
    if e.get("fora"):
        return n not in {_norm(c) for c in e["fora"]}
    if e.get("so"):
        return n in {_norm(c) for c in e["so"]}
    return True


def _guardar_texto(t, maximo):
    """O texto da pessoa vai para um .format: as chaves dela não são campos (só {onde} é)."""
    t = " ".join(str(t or "").split())[:maximo]
    return t.replace("{", "{{").replace("}", "}}").replace("{{onde}}", "{onde}")


def _mostrar(t):
    return str(t or "").replace("{{", "{").replace("}}", "}")


def _pergunta_ok(t):
    """Cada etapa é uma pergunta só: uma frase que termina com um ponto de interrogação."""
    t = " ".join(str(t or "").split())
    if len(t) < 5:
        raise ValueError("Escreva a pergunta de cada etapa.")
    if len(t) > MAX_PERGUNTA:
        raise ValueError(f"A pergunta fica com até {MAX_PERGUNTA} letras.")
    if t.count("?") != 1 or not t.endswith("?"):
        raise ValueError("Cada etapa é uma pergunta só, terminando com «?».")
    return t


def conferir_ronda(dados, antes=None, avancado=False, leituras=None, comodos=None):
    """Confere o que veio da tela e devolve a ronda como fica guardada. antes: a ronda guardada hoje (o que é do modo
    avançado continua nela quando o modo está desligado). leituras: {id da ferramenta: {app, nome_app, titulo}}, as
    ferramentas de leitura ligadas agora (para as etapas livres do modo avançado). ValueError diz o que vale."""
    nome = " ".join(str(dados.get("nome") or "").split())[:MAX_NOME]
    if len(nome) < 2:
        raise ValueError("Dê um nome à ronda.")
    lista = dados.get("etapas")
    if not isinstance(lista, list) or not lista:
        raise ValueError("A ronda precisa de pelo menos uma etapa.")
    if len(lista) > MAX_ETAPAS:
        raise ValueError(f"Uma ronda tem até {MAX_ETAPAS} etapas.")
    velhas = {x["id"]: x for x in (antes or {}).get("etapas", [])}
    etapas, ids = [], set()
    for x in lista:
        if not isinstance(x, dict):
            raise ValueError("Etapa inválida.")
        velha = velhas.get(str(x.get("id") or ""))
        pronta = _pronta(x.get("de"))
        livre = not pronta and (velha if velha and velha.get("ferramenta") and not avancado else x)
        if pronta:
            e = {"de": str(x["de"]), "pergunta": _guardar_texto(_pergunta_ok(x.get("pergunta") or _mostrar(pronta["pergunta"])), MAX_PERGUNTA)}
            base = pronta["id"]
        elif livre and livre.get("ferramenta"):
            if not avancado and not velha:
                raise ValueError("Uma etapa livre só no modo avançado.")
            f = (leituras or {}).get(str(livre["ferramenta"])) or (velha if velha and velha.get("ferramenta") == livre["ferramenta"] else None)
            if not f:
                raise ValueError("Escolha o que a IA lê na etapa livre (o app precisa estar ligado).")
            titulo = (" ".join(str(livre.get("titulo") or "").split()) or str(f.get("titulo") or "Etapa livre"))[:MAX_NOME]
            e = {"ferramenta": str(livre["ferramenta"]), "app": f["app"], "nome_app": f["nome_app"], "titulo": titulo,
                 "pergunta": _guardar_texto(_pergunta_ok(x.get("pergunta")), MAX_PERGUNTA)}
            base = "livre"
        else:
            raise ValueError("Essa etapa não existe mais. Tire-a da ronda.")
        # o que a IA lê: só o modo avançado muda; desligado, fica o que já estava guardado
        pedido = " ".join(str(x.get("pedido") or "").split()) if avancado else _mostrar((velha or {}).get("pedido"))
        if len(pedido) > MAX_PEDIDO:
            raise ValueError(f"O que a IA lê fica com até {MAX_PEDIDO} letras.")
        if pedido:
            e["pedido"] = _guardar_texto(pedido, MAX_PEDIDO)
        quando = " ".join(str(x.get("quando") or "").split()) if dados.get("onde") is True else ""
        if len(quando) > MAX_QUANDO:
            raise ValueError(f"O Quando perguntar fica com até {MAX_QUANDO} letras.")
        if quando:  # 1.32.0: o que a frase quer dizer fica guardado junto (fora ou so), com os cômodos de agora
            regra = quando_regra(quando, comodos)
            if not regra:
                raise ValueError(f"Em «Quando perguntar» de {e.get('titulo') or pronta['titulo']}, escreva o nome de um cômodo como está no InventarIA."
                                 if comodos else "O Quando perguntar precisa dos cômodos do InventarIA (ligue o CorrerIA nele).")
            e.update(quando=quando, **regra)
        eid, n = (velha or {}).get("id") or base, 2
        while eid in ids:
            eid, n = f"{base}_{n}", n + 1
        ids.add(eid)
        etapas.append(dict(e, id=eid))
    # 1.58.0 (o dono: "ter como colocar uma descrição do que faz a ronda, o objetivo dela"): o objetivo, que a IA também lê
    objetivo = " ".join(str(dados.get("resumo") or "").split())
    if len(objetivo) > MAX_OBJETIVO:
        raise ValueError(f"O objetivo fica com até {MAX_OBJETIVO} letras.")
    return {"nome": nome, "onde": dados.get("onde") is True, "etapas": etapas, **({"resumo": objetivo} if objetivo else {})}


def nova_id(existentes):
    while True:
        rid = "m" + secrets.token_hex(3)
        if rid not in existentes:
            return rid


def montar(minhas):
    """Refaz RONDAS: as daqui (PADRAO) com as rondas da pessoa por cima. Uma etapa cuja etapa pronta não existe mais sai."""
    novas = copy.deepcopy(PADRAO)
    for rid, m in ((minhas or {}).get("rondas") or {}).items():
        if not isinstance(m, dict) or not re.fullmatch(r"[a-z0-9_]{1,20}", str(rid)):
            continue
        etapas = []
        for x in m.get("etapas") or []:
            pronta = _pronta(x.get("de")) if isinstance(x, dict) else None
            if pronta:
                e = copy.deepcopy(pronta)
                e.update(id=str(x.get("id") or pronta["id"]), pergunta=x.get("pergunta") or pronta["pergunta"], de=x["de"])
                if x.get("pedido"):  # o modo avançado: a pessoa escreveu o que a IA lê
                    e["pedido"] = f"Use {e['precisa']}{{do_comodo}}. {x['pedido']}"
                    e.pop("pedido_com", None)
                    e["pedido_meu"] = x["pedido"]
            elif isinstance(x, dict) and x.get("ferramenta"):
                e = _e(str(x.get("id") or "livre"), x.get("nome_app") or "", x.get("titulo") or "", x.get("app") or "", x.get("nome_app") or "",
                       x["ferramenta"], x.get("pergunta") or "", f"Use {x['ferramenta']}{{do_comodo}} e conte o que há. {x.get('pedido') or ''}".strip(),
                       livre=True, pedido_meu=x.get("pedido") or "")
                e["orig"], e["da"] = e["id"], rid
            else:
                continue
            if m.get("onde") and x.get("quando"):  # 1.32.0: o Quando perguntar (só numa ronda por cômodo)
                e["quando"] = str(x["quando"])
                for k in ("fora", "so"):
                    if isinstance(x.get(k), list) and x[k]:
                        e[k] = [str(c) for c in x[k]]
            etapas.append(e)
        if etapas:
            daqui = PADRAO.get(rid)
            novas[rid] = {"nome": str(m.get("nome") or (daqui or {}).get("nome") or "Ronda"), "onde": "comodo" if m.get("onde") else "",
                          "resumo": str(m.get("resumo") or (daqui or {}).get("resumo") or ""), "etapas": etapas, "minha": not daqui, "mudada": bool(daqui)}
    RONDAS.clear()
    RONDAS.update(novas)


def para_editor(ids_ligados=None):
    """As rondas para a tela de editar: [{id, nome, onde, minha, mudada, etapas: [{id, de?, ferramenta?, app, grupo, titulo,
    pergunta, pedido (o que a pessoa escreveu), le, ligada}]}]. ligada: o app da etapa está ligado agora."""
    ok = (lambda f: True) if ids_ligados is None else (lambda f: f in ids_ligados)
    return [{"id": rid, "nome": r["nome"], "resumo": r.get("resumo") or "", "onde": bool(r["onde"]), "minha": bool(r.get("minha")), "mudada": bool(r.get("mudada")),
             "etapas": [{"id": e["id"], **({"de": e["de"]} if e.get("de") else {"de": f"{rid}.{e['id']}"} if not e.get("livre") else {"ferramenta": e["precisa"]}),
                         "app": e["nome_app"], "grupo": e["grupo"], "titulo": e["titulo"], "pergunta": _mostrar(e["pergunta"]),
                         "pedido": _mostrar(e.get("pedido_meu") or ""), "quando": e.get("quando") or "", "le": bool(e.get("pedido")),
                         "ligada": all(ok(f) for f in precisa_todas(e))} for e in r["etapas"]]}
            for rid, r in RONDAS.items()]


def _resumo_inventario(ferr, todas, pessoa):
    """O resumo do InventarIA (os cômodos e o que está ligado lá), ou {} sem ele."""
    f = next((x for x in todas if x["id"] == "inventario_resumo"), None)
    if not f:
        return {}
    texto, erro = ferr.usar(f, {}, pessoa, "CorrerIA")
    if erro:
        return {}
    try:
        d = json.loads(texto)
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


_COMODOS = []  # 1.57.0: os cômodos da última leitura boa do InventarIA


def disponiveis(ferr, pessoa=None, de_antes=()):
    """As rondas que dá para fazer agora: [{id, nome, resumo, etapas: [{id, titulo, app}], onde: [nomes dos cômodos], livre}].
    Uma ronda sem nenhuma etapa possível não aparece. livre: sem a lista dos cômodos (o InventarIA desligado), a pessoa escreve.
    1.57.0 (o dono, com a escolha só com «Qual cômodo?»: "cadê a seleção dos cômodos?"): com o InventarIA ligado mas sem
    responder agora, os cômodos da última leitura boa ou, sem ela, os das rondas de antes (de_antes, os mais recentes primeiro)."""
    global _COMODOS
    todas = ferr.todas()
    ids = {f["id"] for f in todas}
    inv = _resumo_inventario(ferr, todas, pessoa)
    lista = getattr(getattr(ferr, "apps", None), "lista", list)()
    ligado = com_recursos(opcoes(inv) | opcoes_apps(ferr), lista)
    comodos = [str(c.get("nome")) for c in inv.get("comodos") or [] if isinstance(c, dict) and c.get("nome")][:60]
    if comodos:
        _COMODOS = comodos
    elif any(a.get("app") == "inventario" and a.get("ferramentas") for a in getattr(getattr(ferr, "apps", None), "lista", list)()):
        comodos = _COMODOS or list(dict.fromkeys(str(n) for n in de_antes if n))[:60]
    out = []
    for rid, r in RONDAS.items():
        etapas = [e for e in r["etapas"] if all(f in ids for f in precisa_todas(e)) and vale(e.get("so_com"), ligado, lista)]
        if etapas and any(e["app"] != "correria" for e in etapas):  # 1.41.0: só com a etapa daqui (a Memória da IA), a ronda não aparece
            onde = comodos if r["onde"] else []
            out.append({"id": rid, "nome": r["nome"], "resumo": r["resumo"],
                        "etapas": [{"id": e["id"], "titulo": e["titulo"], "grupo": e["grupo"], "app": e["nome_app"]} for e in etapas],
                        "onde": onde, "livre": bool(r["onde"]) and not onde, "sem_onde": not r["onde"], "opcoes": sorted(ligado)})
    return out


def opcoes(inv):
    """O que está ligado no InventarIA e muda as etapas: bens (Usar bens), consumiveis (Usar consumíveis), consumiveis_por_comodo e novidades (1.33.0)."""
    o = inv.get("opcoes") or {}
    ligado = {k for k in ("bens", "consumiveis", "consumiveis_por_comodo", "novidades") if o.get(k) is True}
    if o.get("garantia") is not False:  # 1.63.7: Controlar garantia (InventarIA 1.124.0); num InventarIA de antes, sem a chave, vale
        ligado.add("garantia")
    return ligado


def opcoes_apps(ferr):
    """1.106.0: o que os outros apps dizem que está ligado pelo Adicionar (os novos do correria.json): horas, o Salário por hora
    do GerencIA 1.150.0, que só põe o Horas trabalhadas ligado e pronto."""
    lista = getattr(getattr(ferr, "apps", None), "lista", list)()
    return {"horas"} if any(a.get("app") == "gerencia" and a.get("ferramentas") and any(n.get("tipo") == "horas" for n in a.get("novos") or [])
                            for a in lista) else set()


# 1.121.0: as opções de antes (o resumo do InventarIA e os novos do GerencIA) e o recurso de cada app que diz a mesma coisa;
# o app que manda o recursos manda; o de antes, sem o mapa, fica como era
RECURSO_DE = {"consumiveis": "inventario.consumiveis", "consumiveis_por_comodo": "inventario.consumiveis", "bens": "inventario.bens",
              "novidades": "inventario.novidades", "horas": "gerencia.horas", "garantia": "inventario.garantia"}  # 1.125.1: a garantia


def com_recursos(ligado, lista):
    """As opções de antes com o recursos dos apps por cima: true liga, false desliga, sem dizer fica como estava (o
    consumiveis_por_comodo só sai com os consumíveis desligados; quem liga ele é o InventarIA)."""
    out = set(ligado)
    for k, chave in RECURSO_DE.items():
        v = A.recurso(lista, chave)
        if v is False:
            out.discard(k)
        elif v is True and k != "consumiveis_por_comodo":
            out.add(k)
    return out


def vale(so_com, ligado, lista):
    """A etapa vale agora? so_com «app.id» (1.121.0): só o false do app desliga; o nome curto de antes: o que está em ligado."""
    if not so_com:
        return True
    return A.recurso_ligado(lista, so_com) if "." in so_com else so_com in ligado


def etapa_de(rid, eid):
    return next((e for e in RONDAS.get(rid, {}).get("etapas", []) if e["id"] == eid), None)


def aceita(todas, fid, campo):
    """A ferramenta tem esse campo na entrada? (o ResolvIA só filtra por cômodo com Usar cômodos ligado lá)"""
    f = next((x for x in todas if x["id"] == fid), None)
    return bool(f and campo in ((f.get("entrada") or {}).get("properties") or {}))


def pergunta(rid, eid, onde):
    return etapa_de(rid, eid)["pergunta"].format(onde=onde)


def pedido(rid, eid, onde, todas, n, total, ligado=()):
    """O que vai para a IA numa etapa que lê o app antes de perguntar (None: a etapa só pergunta). A pessoa vê só o rótulo.
    ligado: as opções do InventarIA (opcoes): uma etapa pode ter outro pedido com uma delas (pedido_com)."""
    r, e = RONDAS[rid], etapa_de(rid, eid)
    if not e.get("pedido"):
        return None
    modelo = next((t for k, t in (e.get("pedido_com") or {}).items() if k in ligado), e["pedido"])
    filtra = aceita(todas, e["precisa"], "comodo")
    # 1.32.0: numa ronda sem cômodo não há cômodo a dizer (antes saía «do cômodo «»» num pedido escrito pela pessoa)
    texto = modelo.format(onde=onde, em=f" em «{onde}»" if onde else "",
                          do_comodo="" if not onde else (f" do cômodo «{onde}» (o campo comodo)" if filtra else (e.get("pedido_sem_filtro") or "").format(onde=onde)))
    return "\n".join([
        f"{r['nome'].upper()}{f', cômodo «{onde}»' if onde else ''}, etapa {n} de {total}: {e['titulo']} ({e['nome_app']}).",
        texto,
        FIM.format(pergunta=pergunta(rid, eid, onde)),
    ] + ([e["depois"]] if e.get("depois") else []))


def rotulo(rid, eid, onde, n, total):
    e = etapa_de(rid, eid)
    return f"{onde or RONDAS[rid]['nome']} · {e['grupo']}: {e['titulo']} ({n} de {total})"


# 1.25.1 (o dono, na etapa dos consumíveis: a IA perguntou "são bens (valor em R$) ou consumíveis?" e leu a foto dos cremes como
# móveis e toalha: "alucinações"): numa etapa de consumíveis, tudo o que a pessoa manda é consumível
CONSUMIVEIS = ("Nesta etapa tudo o que eu citar ou mandar em foto é consumível: nunca pergunte se é bem ou consumível e nunca peça valor. "
               "Cadastre com inventario_cadastrar_itens no cômodo «Consumíveis»{usado}, com duracao_dias: a que eu disser; sem ela, a "
               "estimada pela leitura da foto (dizendo que é estimada); sem nenhuma das duas, pergunte só a duração. Antes de cadastrar, "
               "não repita o que já está nos consumíveis.")


# 1.26.0: o mesmo para os outros grupos: o que a etapa é, o que mandar e o que nunca perguntar
REGRAS = {
    "Tarefas": "Nesta etapa tudo é tarefa do ResolvIA{do_onde}: ao criar uma, ligue-a ao cômodo{onde_q} (se a ferramenta tiver esse campo) e não "
               "pergunte prazo, pontos nem repetição que eu não disse; se houver mais de uma lista e eu não disse qual, escolha a que mais "
               "combina e diga qual foi. Para concluir ou mudar uma tarefa, use o id que a leitura das tarefas dá, nunca um id inventado.",
    "Rotinas": "Nesta etapa tudo é rotina da casa ou manutenção do CronologIA{do_onde}: ao criar ou mudar, mande o cômodo{onde_q} (se a "
               "ferramenta tiver esse campo); se eu não disse de quanto em quanto tempo, pergunte só isso. Para mudar ou tirar, use o id que a "
               "leitura dos cadastros dá.",
    "Itens": "Nesta etapa tudo é item da casa{do_onde} (não é consumível nem bem): cadastre no cômodo{onde_q}; sem valor dito, cadastre sem "
             "valor, sem perguntar. Uma foto é lida com o cômodo{onde_q}, sem consumiveis. Para mover ou apagar, use o código ou o id que a busca dá.",
    "Compras": "Nesta etapa tudo vai para a lista de compras do EconomIA: para pôr um produto basta o nome; não pergunte preço, marca nem loja.",
}


def de_consumiveis(e):
    """Uma etapa em que se cadastram ou conferem consumíveis no InventarIA (a de pôr na lista de compras, não)."""
    return bool(e) and e.get("app") == "inventario" and e.get("orig", e.get("id")) in ("cons_acabando", "cons_novo", "consumivel")


def regras(rid, e, onde):
    """O contexto fixo da etapa, para a IA não perguntar o que a etapa já responde."""
    if de_consumiveis(e):
        return " " + CONSUMIVEIS.format(usado=f", com usado_em «{onde}»" if onde else "")
    r = REGRAS.get(e.get("grupo")) if e.get("da", rid) == "casa" and not e.get("livre") else None
    return " " + r.format(do_onde=f" do cômodo «{onde}»" if onde else "", onde_q=f" «{onde}»" if onde else "") if r else ""


def contexto(rid, eid, onde):
    """O que a IA precisa saber quando a pessoa responde no meio de uma etapa."""
    e = etapa_de(rid, eid)
    obj = RONDAS[rid].get("resumo") or ""
    return (f"(Estou na {RONDAS[rid]['nome']}{f', cômodo «{onde}»' if onde else ''}" + (f" (o objetivo dela: {obj.rstrip('.')})" if obj else "")
            + f", etapa {e['titulo']}: a minha próxima mensagem responde a «{e['pergunta'].format(onde=onde)}». "
            f"As mudanças desta etapa são no {e['nome_app']}; responda só a isso, sem fazer outra pergunta; se eu disser que não há nada, diga só para eu tocar em Próxima."
            + regras(rid, e, onde)
            + (" " + e["depois"] if e.get("depois") else "") + ")")


def contexto_anexo(e, tipo):
    """1.23.0: a pessoa mandou um arquivo no meio da ronda: o que a IA precisa saber para não inventar (ela não vê o arquivo)."""
    que = "um PDF" if tipo == "application/pdf" else "uma foto"
    return (f"(A pessoa mandou {que} junto com esta mensagem, no meio da ronda. Você não vê o arquivo. Ele é desta etapa, do "
            f"{e['nome_app']}: use só as ferramentas do {e['nome_app']} que recebem o arquivo. Para saber o que há nele, a de ler o "
            "arquivo; para cadastrar ou guardar, a que cadastra ou guarda, sem pedir o nome do que está nele (o app lê). Não use a "
            "ferramenta de outro app e não descreva o arquivo sem tê-lo lido."
            + (" A foto é de consumíveis: ao ler, mande consumiveis: true (a leitura traz só os consumíveis e diz os que já estão "
               "cadastrados); fale só do que a leitura trouxe." if de_consumiveis(e) and que == "uma foto" else "") + ")")


def sem_anexo(e, tipo):
    """A etapa é de um app que não recebe esse tipo de arquivo: diz isso, sem mandar o arquivo a outro app."""
    que = "um PDF" if tipo == "application/pdf" else "uma foto" if str(tipo or "").startswith("image/") else "esse arquivo"
    return f"Nesta etapa da ronda ({e['nome_app']}) não dá para usar {que}. Escreva o que você quer fazer aqui."


def abrir(rid, eid, onde, paineis):
    """1.22.0 (o dono: "tem como as ações da ronda terem link para os apps?"): o link da etapa, {texto, href}, que abre o app
    dela no Home Assistant, já no lugar: o InventarIA no cômodo (ou nos consumíveis), o ResolvIA no Buscar com as tarefas do
    cômodo, o CronologIA nas Rotinas (ou no Calendário). paineis: {app: /app/<slug>}; sem o endereço do app, None.
    Um app de antes desses endereços só abre, na tela de sempre."""
    e = etapa_de(rid, eid)
    base = (paineis or {}).get(e["app"]) if e else None
    if not base:
        return None
    q, cons = urllib.parse.quote(onde or "", safe=""), e["grupo"] == "Consumíveis" or "consum" in e.get("orig", e["id"])
    if e["app"] == "inventario":
        base += "/consumiveis" if cons else f"/comodo/{q}" if onde else ""
    elif e["app"] == "resolvia":
        # 1.22.3: os dois jeitos de dizer onde abrir: o resto do endereço (o painel do Home Assistant passa por mensagem, também
        # a uma tela que já estava aberta) e o ?aba= (lido quando a tela carrega)
        base += f"/buscar/comodo/{q}?aba=buscar&comodo={q}" if onde else "?aba=prazos"
    elif e["app"] == "cronologia":
        # 1.37.0: pelo que a etapa lê: a agenda no Calendário, o resumo de hoje no Agora, o placar nas Recompensas
        le = e.get("pedido") or ""
        if e.get("orig", e["id"]) == "agenda" or "cronologia_agenda" in le:
            base += "/calendario?aba=calendario"
        elif "cronologia_placar" in le:
            base += "/mais/recompensas"
        elif "cronologia_resumo" not in le:
            base += f"/mais/rotinas/comodo/{q}?aba=rotinas&comodo={q}" if onde else "/mais/rotinas?aba=rotinas"
    return {"texto": f"Abrir no {e['nome_app']}", "href": base}


def e_mais(texto, achou):
    """1.22.0 (o dono: "ele vira 10 mas traz só alguns, deveria indicar e mais no final"): a lista mostra menos do que o
    TOTAL: uma última linha «- e mais N»."""
    linhas = str(texto or "").split("\n")
    itens = [k for k, l in enumerate(linhas) if re.match(r"\s*[-•–]\s+\S", l)]
    if not achou or not itens or achou <= len(itens) or re.search(r"\be mais \d+", linhas[itens[-1]], re.I):
        return texto
    linhas.insert(itens[-1] + 1, f"- e mais {achou - len(itens)}")
    return "\n".join(linhas)


TOTAL_RE = re.compile(r"^[ \t]*[«\"*]*TOTAL[ \t]*:[ \t]*(\d+)[»\"*.]*[ \t]*$\n?", re.M | re.I)


def total(texto):
    """(N, o texto sem a linha) da resposta de uma etapa que leu: quantos a IA achou; None se ela não disse."""
    t = str(texto or "")
    m = TOTAL_RE.search(t)
    return (int(m.group(1)), TOTAL_RE.sub("", t).strip()) if m else (None, t)


def junta_com(rid, etapas, i, n):
    """1.21.1 (o dono: "direto ali e não em outra pergunta, se não quebra o ritmo"): a etapa i leu, não achou nada e a pergunta
    dela só vale com alguma coisa: a pergunta da etapa seguinte do mesmo grupo (a que vale sempre) vem na mesma mensagem.
    Devolve o índice dessa etapa, ou None. Chame depois do sem_o_que_perguntar."""
    e = etapa_de(rid, etapas[i])
    if n != 0 or not e.get("se_tem") or i + 1 >= len(etapas):
        return None
    p = etapa_de(rid, etapas[i + 1])
    return i + 1 if p["grupo"] == e["grupo"] and not p.get("pedido") else None


def sem_o_que_perguntar(rid, etapas, i, n):
    """Com 0 achados na etapa i (que leu), as etapas que ficam: saem as se_tem que só perguntam, logo depois, no mesmo grupo."""
    if n != 0:
        return etapas
    g, fica, k = etapa_de(rid, etapas[i])["grupo"], list(etapas[:i + 1]), i + 1
    while k < len(etapas):
        e = etapa_de(rid, etapas[k])
        if e["grupo"] != g or e.get("pedido"):
            break
        if not e.get("se_tem"):
            fica.append(etapas[k])
        k += 1
    return fica + list(etapas[k:])


# 1.35.1 (o dono, com o print de «Falta alguma rotina?» sozinha: "pq ele não diz que não encontrou nenhuma? do nada só uma
# pergunta sem contexto"): quando a leitura não deixa texto nenhum, quem escreve a linha de cima é o app, pelo que sabe: o
# TOTAL que a IA deu (0: nada encontrado; N: quantos) ou, sem ele, que a leitura não deu. O nome do que se procura vem do grupo.
VAZIO = {"Tarefas": ("Nenhuma tarefa encontrada.", "tarefa", "tarefas"), "Rotinas": ("Nenhuma rotina encontrada.", "rotina", "rotinas"),
         "Itens": ("Nenhum item encontrado.", "item", "itens"), "Consumíveis": ("Nenhum consumível encontrado.", "consumível", "consumíveis"),
         "Compras": ("A lista está vazia.", "item na lista", "itens na lista"), "Lista": ("A lista está vazia.", "item na lista", "itens na lista"),
         "Agenda": ("Nenhum compromisso encontrado.", "compromisso", "compromissos"),
         "Investimentos": ("Nenhum investimento encontrado.", "investimento", "investimentos"), "Bens": ("Nenhum bem encontrado.", "bem", "bens"),
         "Manutenção": ("Nenhuma manutenção encontrada.", "manutenção", "manutenções"), "Remédios": ("Nenhum remédio encontrado.", "remédio", "remédios"),
         "Novidades": ("Nenhuma novidade encontrada.", "novidade", "novidades"),
         "Séries": ("Nenhuma série em andamento.", "série", "séries"), "Filmes e séries": ("Nada em Quero ver.", "título", "títulos"),
         "Jogos": ("Nenhum jogo em Quero jogar.", "jogo", "jogos"), "Sugestões": ("Nada em alta agora.", "título", "títulos"),
         "Reposição": ("Nada na hora de repor.", "item", "itens"),
         # 1.37.0
         "Benefícios": ("Nenhum benefício encontrado.", "benefício", "benefícios"), "Milhas": ("Nenhum programa de milhas.", "programa", "programas"),
         "Assinaturas": ("Nenhuma assinatura em promoção.", "assinatura", "assinaturas"), "Lançamentos": ("Nada vai sair nos próximos dias.", "lançamento", "lançamentos"),
         "Ligados": ("Nada ligado ou aberto.", "coisa ligada ou aberta", "coisas ligadas ou abertas"),
         "Faturas": ("Nenhuma fatura para conferir.", "fatura", "faturas"), "Contas": ("Nenhuma conta a pagar.", "conta", "contas"),
         # 1.38.0
         "Energia": ("Nada gastando agora.", "aparelho gastando", "aparelhos gastando"), "Luzes": ("Nenhuma luz acesa.", "luz acesa", "luzes acesas"),
         "Clima": ("Nenhum sensor de temperatura.", "cômodo", "cômodos"), "Segurança": ("Tudo fechado e trancado.", "porta ou fechadura", "portas e fechaduras"),
         "Baterias": ("Nenhuma bateria fraca.", "bateria fraca", "baterias fracas"), "Aparelhos": ("Tudo responde.", "aparelho sem resposta", "aparelhos sem resposta"),
         "Limpeza": ("Nenhum aspirador na casa.", "aspirador", "aspiradores"), "Cenas": ("Nenhuma cena na casa.", "cena", "cenas"),
         "Listas": ("Nenhuma lista encontrada.", "lista", "listas"), "Serviços externos": ("Nenhum serviço externo.", "serviço externo", "serviços externos"),
         "Pontos": ("Nenhuma tarefa com pontos.", "tarefa com pontos", "tarefas com pontos"), "Repetição": ("Nenhuma tarefa se repete.", "tarefa que se repete", "tarefas que se repetem"),
         "Horários": ("Nenhum bloco encontrado.", "bloco", "blocos"), "Categorias": ("Nenhuma categoria.", "categoria", "categorias"),
         "Sem categoria": ("Tudo tem categoria.", "sem categoria", "sem categoria"), "Arquivados": ("Nenhum bloco arquivado.", "bloco arquivado", "blocos arquivados"),
         "Coleções": ("Nenhuma coleção para completar.", "coleção", "coleções"), "Concluídos": ("Nada concluído ainda.", "título", "títulos"),
         "Aniversários": ("Nenhum aniversário nos próximos 30 dias.", "aniversário", "aniversários"),
         # 1.39.0
         "Streaming": ("Nenhuma assinatura de vídeo paga.", "assinatura paga", "assinaturas pagas"),
         "Recursos": ("Todos os eletrônicos já têm os recursos.", "eletrônico sem os recursos", "eletrônicos sem os recursos"),
         "Equipamentos": ("Todos os equipamentos têm manutenção.", "equipamento sem manutenção", "equipamentos sem manutenção"),
         "Prêmio": ("O prêmio do período já está definido.", "período sem prêmio", "períodos sem prêmio"),
         "Entrega": ("Nenhum prêmio esperando a entrega.", "prêmio para entregar", "prêmios para entregar"),
         # 1.40.0
         "Repor sozinho": ("Todos os consumíveis com duração já estão na reposição.", "consumível fora da reposição", "consumíveis fora da reposição"),
         "Estreias de hoje": ("Nada sai hoje.", "lançamento hoje", "lançamentos hoje"),
         "Consumo": ("Nenhum medidor de energia com histórico de ontem.", "medidor de energia", "medidores de energia"),
         "Dicas": ("Nenhuma dica de economia agora.", "dica de economia", "dicas de economia"),
         "Fora do padrão": ("Nenhum gasto fora do padrão neste mês.", "gasto fora do padrão", "gastos fora do padrão"),
         "Conferência": ("As novidades foram conferidas há pouco.", "conferência atrasada", "conferências atrasadas"),
         # 1.117.0
         "O mês fecha": ("Não consegui ver quando o mês do caixa fecha.", "mês do caixa", "meses do caixa"),
         "Para apagar": ("Nenhuma tarefa parada há mais de três meses.", "tarefa parada há mais de três meses", "tarefas paradas há mais de três meses"),
         # 1.41.0
         "Tempo": ("O tempo de hoje não atrapalha.", "aviso do tempo", "avisos do tempo"),
         "Casa em dia": ("O Home Assistant está em dia.", "coisa para cuidar", "coisas para cuidar"),
         "Gastos": ("Nenhuma categoria subiu.", "categoria subiu", "categorias subiram"),
         "Projeção": ("Nenhum investimento para projetar.", "investimento", "investimentos"),
         "Preços bons": ("Nenhum item da lista abaixo da média hoje.", "item abaixo da média", "itens abaixo da média"),
         "Busca": ("A lista está vazia.", "item na lista", "itens na lista"),
         "Memória": ("A Memória da IA está vazia.", "frase na Memória da IA", "frases na Memória da IA"),
         "Paradas": ("Nenhuma tarefa parada há mais de um mês.", "tarefa parada", "tarefas paradas"),
         "Pendências": ("Nenhuma tarefa pendente.", "tarefa pendente", "tarefas pendentes"),
         "Garantias": ("Nenhuma garantia acaba nos próximos dois meses.", "garantia vencendo", "garantias vencendo"),
         "Sugestões de hoje": ("Nada na lista para sugerir.", "sugestão", "sugestões"),
         # 1.49.0
         "Vendas": ("Nada à venda.", "item à venda", "itens à venda"),
         "Recebimentos": ("Nenhuma venda esperando o lançamento.", "venda sem lançar", "vendas sem lançar"),
         "Veículos": ("Nenhum veículo com o código FIPE.", "veículo com o código FIPE", "veículos com o código FIPE"),
         "Bolsa": ("Nenhum papel da bolsa.", "papel da bolsa", "papéis da bolsa"),
         "Previsão": ("O mês vai fechar dentro da média.", "gasto acima da média", "gastos acima da média"),
         "Conta de luz": ("A conta de luz não está ligada ao consumo no GerencIA.", "conta de luz", "contas de luz"),
         "Câmbio": ("Não consegui a cotação de hoje.", "moeda", "moedas"),
         "Combustível": ("Sem preço de combustível para a cidade.", "combustível com preço", "combustíveis com preço"),
         "Livros": ("Nenhum livro em Quero ler.", "livro", "livros"),
         "Rotinas atrasadas": ("Nenhuma rotina atrasada.", "rotina atrasada", "rotinas atrasadas"),
         # 1.79.0
         "Metas": ("Nenhuma vantagem para pegar agora.", "vantagem para pegar", "vantagens para pegar"),
         "Por categoria": ("Nenhum gasto neste mês.", "categoria com gasto", "categorias com gasto"),
         "Quem faz": ("Ninguém tem tarefa aberta.", "pessoa com tarefa", "pessoas com tarefa"),
         "Dia fixo": ("Nenhuma tarefa volta a cada tantos dias.", "tarefa que volta a cada tantos dias", "tarefas que voltam a cada tantos dias"),
         "Lembretes": ("Nenhum bloco abre hoje.", "bloco hoje", "blocos hoje"),
         # 1.106.0
         "Horas": ("As horas de hoje já estão lançadas.", "dia sem horas", "dias sem horas"),
         "Horas do mês": ("Nenhuma hora lançada neste mês.", "dia com horas", "dias com horas"),
         # 1.125.0
         "Mais puladas": ("Nenhuma rotina pulada demais.", "rotina pulada demais", "rotinas puladas demais"),
         "Esquecidas": ("Nenhuma rotina esquecida.", "rotina esquecida", "rotinas esquecidas"),
         "Remédios atrasados": ("Nenhuma dose esquecida nem atrasada.", "dose esquecida ou atrasada", "doses esquecidas ou atrasadas"),
         "Boletos": ("Nenhuma conta com boleto vence nos próximos 14 dias.", "conta com boleto", "contas com boleto"),
         "Atrasadas crescendo": ("As atrasadas não cresceram.", "tarefa atrasada", "tarefas atrasadas"),
         "Pendências velhas": ("Nenhuma pendência com mais de 30 dias.", "pendência velha", "pendências velhas"),
         "Diário": ("O diário está em dia.", "dia sem escrever", "dias sem escrever"),
         "Abre sozinho": ("Todo bloco que abre sozinho tem escrita.", "bloco sem escrita", "blocos sem escrita"),
         "Checklists": ("Nenhum checklist aberto há muito tempo.", "checklist aberto", "checklists abertos"),
         "Renda comprometida": ("A renda comprometida está no limite.", "aviso", "avisos"),
         "Cartão": ("O cartão está longe do limite.", "aviso", "avisos"),
         "Saldo previsto": ("O caixa não fica negativo nos próximos 14 dias.", "aviso", "avisos"),
         "Marcas": ("Todo item da lista tem marca.", "item sem marca", "itens sem marca"),
         "Reposição 14 dias": ("Nada para repor nos próximos 14 dias.", "item para repor", "itens para repor"),
         "Novidades dos jogos": ("Nenhuma novidade nova dos jogos.", "novidade nova", "novidades novas"),
         "Parados": ("Nada parado há muito tempo.", "título parado", "títulos parados"),
         "Quero antigo": ("Nada na lista há muito tempo.", "título antigo", "títulos antigos"),
         "Saúde da casa": ("Nada pede atenção agora.", "número pede atenção", "números pedem atenção"),
         "O que piorou": ("Nada piorou no último mês.", "número piorou", "números pioraram"),
         # 1.146.0
         "Voos": ("Nenhum voo acompanhado.", "voo", "voos"),
         "Preço de mercado": ("Nenhum item para pesquisar preço de mercado.", "item", "itens"),
         "Cotas": ("Todos os limites estão folgados.", "integração perto do limite", "integrações perto do limite"),
         "Gostos": ("Nenhum item amado ou odiado ainda.", "item", "itens")}


def vazio(rid, eid, achou):
    """A linha que o app escreve numa etapa que leu e cuja resposta veio sem texto: achou None é a leitura que não deu."""
    e = etapa_de(rid, eid)
    if achou is None:
        return f"Não consegui ler o {e['nome_app']} agora."
    zero, um, varios = VAZIO.get(e.get("grupo"), (f"Nada encontrado no {e['nome_app']}.", "resultado", "resultados"))
    return zero if achou == 0 else f"{achou} {um if achou == 1 else varios} no {e['nome_app']}."


def arrumar(texto, rid, eid, onde, perguntar=True, vazio=None):
    """A resposta da IA numa etapa, arrumada para ler: a pergunta sai de dentro do texto (a IA às vezes repete, entre «»),
    uma lista escrita numa linha só («: - a - b») vira uma linha por item, e a pergunta da etapa vem no fim, à parte, em negrito (perguntar=False: sem a pergunta, quando não há do que perguntar)."""
    p = pergunta(rid, eid, onde)
    t = str(texto or "").replace("\r\n", "\n")
    t = re.sub(r"\s*[«\"“*]*" + re.escape(p) + r"[»\"”*]*", "", t)
    t = re.sub(r"\s*(Você )?[Pp]ode(mos)? (seguir|ir|passar|avançar) para a próxima( etapa| pergunta)?[.!]?", "", t)  # a tela já tem o Próxima
    t = re.sub(r"(?<=[:.;])[ \t]+[-•–][ \t]+(?=\S)", "\n- ", t)       # o primeiro item, depois de «:»
    linhas = []
    for l in t.split("\n"):
        if re.match(r"\s*[-•–]\s+", l):  # os outros itens da mesma linha
            l = re.sub(r"[ \t]+[-•–][ \t]+(?=[A-ZÀ-Ú0-9])", "\n- ", re.sub(r"^\s*[-•–]\s+", "- ", l))
            ult = l.split("\n")
            m = re.match(r"(- .+?[.!?])\s+([A-ZÀ-Ú].+)$", ult[-1])  # a frase que vem depois do último item
            if m and len(ult) > 1:
                ult[-1:] = [m.group(1).rstrip("."), "", m.group(2)]
            linhas += ult
        else:
            linhas.append(l.strip())
    out = []
    for l in linhas:  # a lista num parágrafo só dela (a tela desenha como lista)
        item = l.startswith("- ")
        if out and out[-1] and l and item != out[-1].startswith("- "):
            out.append("")
        out.append(l)
    corpo = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() or vazio or ""
    return (corpo + "\n\n" if corpo else "") + f"*{p}*" if perguntar else corpo or "Nada por aqui."
