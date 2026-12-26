"""1.47.0: o Quadro da Tela cheia. Listas de sensores do Home Assistant que se alternam num cartão do painel (embaixo, à
esquerda): duas prontas (Energia agora e Por cômodo, pelos sensores de potência) e as que a pessoa cria, com os sensores que
ela escolhe. Só lê o Home Assistant; a escolha fica no config.json (`quadro`). Só biblioteca padrão.

1.50.0 (o dono: "os dois blocos serão totalmente configuráveis, vou poder jogar o energia agora para rolar junto com o
placar"): dois blocos, o da esquerda e o do meio (onde fica o Placar da CronologIA), cada um com o seu tempo de troca
(segundos e segundos_meio); cada lista diz em qual está (bloco), e o Placar é mais uma lista pronta (a CronologIA desenha).

1.52.0 (o dono: "colocar algumas coisas do tipo agora com os dados da tela cheia, para que o correria vire uma centralzinha
de infos"): as mesmas listas valem na tela Agora daqui; mais uma pronta, o Tempo (a previsão do Home Assistant)."""
import datetime
import json
import re
import secrets

import indicadores
from casa import TEMPO, _br, _num, dobrar, estado_txt

SEGUNDOS = (15, 30, 60, 120, 300)  # as escolhas da tela; 1.59.0: e o Outro, de MIN_SEG a MAX_SEG segundos
MIN_SEG, MAX_SEG = 5, 3600


def seg_ok(v):
    return isinstance(v, int) and not isinstance(v, bool) and MIN_SEG <= v <= MAX_SEG


def tempo_txt(v):
    """15 s, 2 min, 1 min 30 s."""
    return f"{v} s" if v < 60 else f"{v // 60} min" + (f" {v % 60} s" if v % 60 else "")
MAX_LISTAS = 104  # 1.144.0: +cotas e voo (80 prontos, mais as 9 listas prontas); 1.128.0: eram 100
MAX_SENSORES = 8
MAX_PRONTA = 40  # 1.50.0: os sensores escolhidos para uma lista pronta (a casa toda pode ter muitas tomadas)
MAX_NOME = 40
ID_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")
FORA = ("person", "device_tracker", "zone", "update", "automation", "script", "scene", "tts", "stt", "conversation", "ai_task", "notify", "persistent_notification")
# 1.76.0 (o dono: "quero que tudo da parte de tela cheia vire blocos, até os que estão fixos hoje vão virar blocos (tarefas,
# etc..)"; "já deixa os blocos padrões igual hoje"): o que era fixo no painel da CronologIA também é uma lista pronta (FIXOS:
# ela desenha; aqui só se escolhe o bloco), e cada um começa onde estava
PRONTAS = (("tempo", "Tempo"), ("energia", "Energia agora"), ("comodos", "Energia por cômodo"), ("placar", "Placar"),
           ("aseguir", "A seguir"), ("depois", "Depois"), ("tarefasdia", "Tarefas do dia"), ("folha", "Folha do MemorIA"),
           ("agora", "Acontecendo agora"))
# 1.84.0 (o dono, com o print do A seguir e do Depois: "separar o agora e o depois em itens separados para ser adicionado em
# diferentes quadros"): o Acontecendo agora, que a CronologIA desenhava em cima do A seguir, é uma pronta à parte (a CronologIA
# 1.148.0 desenha; sem ela num bloco, o A seguir continua com os dois). Chega desligada (DESLIGADAS), também numa casa nova
FIXOS = ("aseguir", "depois", "tarefasdia", "folha", "placar", "agora")  # a CronologIA desenha (só na Tela cheia; o Placar também nos Gráficos)
SEM_SENSORES = ("placar", "tempo", "aseguir", "depois", "tarefasdia", "folha", "agora")  # as prontas que não têm sensores para escolher
DESLIGADAS = ("agora",)  # as prontas que começam desligadas em toda casa (o Tempo, só numa que já tinha o quadro)
# 1.170.1: as que somam os medidores da casa, expostos ao Assist ou não: a IA fica sabendo que o valor está na tela
SO_NA_TELA = ("energia_hoje", "agua_hoje", "gas_hoje", "energia_mes", "solar")
# 1.76.0 (o dono: "criar também o bloco da direita"; "nas opções bloco inferior esquerdo, bloco superior esquerdo e por aí vai";
# "e também vamos ter bloco do meio esquerdo… e bloco do meio da direita"): três colunas da Tela cheia, cada uma com o bloco
# de cima, o do meio e o de baixo; cada bloco troca de lista no seu tempo
BLOCOS = ("esq_cima", "esq_meio", "esq_baixo", "meio_cima", "meio_meio", "meio_baixo", "dir_cima", "dir_meio", "dir_baixo")
NOME_BLOCO = {"esq_cima": "Superior esquerdo", "esq_meio": "Meio esquerdo", "esq_baixo": "Inferior esquerdo",
              "meio_cima": "No alto, no meio", "meio_meio": "Centro", "meio_baixo": "Embaixo, no meio",
              "dir_cima": "Superior direito", "dir_meio": "Meio direito", "dir_baixo": "Inferior direito"}
BLOCO_ANTIGO = {"esquerda": "esq_baixo", "meio": "meio_baixo", "direita": "dir_baixo"}  # os dois blocos de antes da 1.76.0
BLOCO_PRONTA = {"placar": "meio_baixo", "aseguir": "esq_cima", "depois": "esq_meio", "tarefasdia": "meio_cima", "folha": "dir_cima",
                "agora": "meio_meio"}  # onde cada pronta começa (o Acontecendo agora num bloco vazio de início: não divide a vez com outra)
DIAS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
DIAS_TEMPO = 3  # a previsão em texto: hoje e os próximos dois dias
DIAS_PREVISAO = 5  # 1.53.0: a previsão desenhada (o Agora e a Tela cheia): hoje e os próximos quatro
DIAS_CURTOS = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")
CHOVE = ("rainy", "pouring", "lightning-rainy", "snowy-rainy")


# 1.68.0 (o dono: "analisar nossos apps e deixar mais opções prontas para adicionar nos quadros"): os quadros prontos que se
# adicionam (no Novo quadro, uma vez cada) e se apagam como os da pessoa. Os da casa vêm do Home Assistant (os estados e as
# áreas); os dos apps, da ferramenta agora de cada um (a mesma do Hoje nos apps dos Gráficos). (tipo, nome, o que mostra, app)
MODELOS = (
    ("clima", "Clima da casa", "A temperatura e a umidade de cada cômodo.", ""),
    ("luzes", "Luzes acesas", "As luzes acesas agora e onde estão.", ""),
    ("aberturas", "Portas e janelas", "O que está aberto ou destrancado agora.", ""),
    ("baterias", "Baterias fracas", "As baterias com 20% ou menos.", ""),
    ("tarefas", "Tarefas", "As atrasadas e as que vencem hoje.", "resolvia"),
    ("agenda", "Agenda de hoje", "Remédios, rotinas, contas e compromissos que faltam hoje.", "cronologia"),
    ("anotacoes", "Anotações", "O bloco de agora e os próximos.", "memoria"),
    ("contas", "Contas", "As atrasadas e as que vencem nos próximos dias.", "gerencia"),
    ("estoque", "Consumíveis e garantias", "O que acaba nesta semana e as garantias que vencem.", "inventario"),
    ("compras", "Compras", "O que está na hora de repor e a lista de compras.", "economia"),
    ("estreias", "Filmes, séries e jogos", "O que sai hoje e os próximos episódios.", "odisseia"),
    # 1.72.0 (o dono, à lista dos quadros novos: "Fazer todos"): mais cinco da casa e cinco dos apps
    ("tocando", "Tocando agora", "O que cada TV ou caixa de som está tocando.", ""),
    ("ar", "Ar-condicionado", "Os ligados, com o modo e a temperatura escolhida.", ""),
    ("seguranca", "Fechaduras e alarme", "O alarme e cada fechadura, as destrancadas antes.", ""),
    ("sem_resposta", "Sem resposta", "Os aparelhos que o Home Assistant não alcança.", ""),
    ("casa_em_dia", "Casa em dia", "As atualizações pendentes, as automações desligadas e o último backup.", ""),
    ("remedios", "Remédios de hoje", "Os remédios atrasados, os da hora e os de mais tarde.", "cronologia"),
    ("atrasadas", "Tarefas atrasadas", "Só as tarefas que já passaram do prazo.", "resolvia"),
    ("episodios", "Episódios", "As séries com episódio novo para ver.", "odisseia"),
    ("combustivel", "Combustível", "O preço médio e o menor de cada combustível na sua cidade.", "economia"),
    ("saldo", "Saldo e mês", "O saldo de hoje, o que entrou e saiu no mês e a previsão de gastos.", "gerencia"),
    # 1.77.0 (o dono, à lista dos quadros prontos que fazem sentido: "Todos"): mais seis da casa e sete dos apps
    ("presenca", "Quem está em casa", "Cada pessoa da casa e onde está.", ""),
    ("movimento", "Movimento agora", "Os sensores de movimento e de presença ligados, por cômodo.", ""),
    ("ligados", "Ligados agora", "As tomadas, os interruptores e os ventiladores ligados.", ""),
    ("energia_hoje", "Energia de hoje", "O consumo do dia de cada medidor, e o do dia anterior.", ""),
    ("aspirador", "Aspirador", "O que o robô está fazendo e a bateria.", ""),
    ("despertadores", "Despertadores", "O próximo alarme do celular de cada pessoa.", ""),
    ("aniversarios", "Aniversários", "Os aniversários dos próximos 7 dias, da agenda.", "cronologia"),
    ("manutencoes", "Manutenções", "As manutenções vencidas e as de hoje.", "cronologia"),
    ("faturas", "Faturas do cartão", "As faturas que vencem nos próximos 45 dias.", "gerencia"),
    ("investimentos", "Investimentos", "O patrimônio e o valor de hoje de cada investimento.", "gerencia"),
    ("lista_compras", "Lista de compras", "O que está na lista e onde está mais barato.", "economia"),
    ("continuar", "Continuar assistindo", "As séries em andamento, onde parou e quantos faltam.", "odisseia"),
    ("garantias", "Garantias", "As garantias que vencem.", "inventario"),
    # 1.78.0 (o dono, à leitura das Metas no GerencIA: "Sim, cria"): o gerencia_metas do GerencIA 1.117.0
    ("metas", "Metas", "O que falta para ganhar mais nos benefícios.", "gerencia"),
    # 1.79.0 (o dono, à segunda lista de quadros prontos: "Todos"): mais nove da casa e dez dos apps
    ("alertas", "Alertas da casa", "Fumaça, gás, monóxido e vazamento de água.", ""),
    ("ar_casa", "Ar da casa", "O CO₂ e a poeira fina de cada cômodo: bom, médio ou ruim.", ""),
    ("agua_hoje", "Água de hoje", "O consumo do dia de cada medidor de água, e o do dia anterior.", ""),
    ("energia_mes", "Energia do mês", "O consumo do mês até agora, em kWh e em reais.", ""),
    ("internet", "Internet", "A velocidade de download e de upload e o ping.", ""),
    ("celulares", "Celulares da casa", "A bateria do celular de cada pessoa.", ""),
    ("plantas", "Plantas", "As que pedem água, pela umidade da terra.", ""),
    ("campainha", "Campainha", "Quando tocou pela última vez.", ""),
    ("sol", "Sol de hoje", "A hora em que o sol nasce e se põe.", ""),
    ("cambio", "Câmbio", "O dólar, o euro e a libra de hoje.", "gerencia"),
    ("milhas", "Milhas", "O saldo de cada programa e o que vence.", "gerencia"),
    ("a_venda", "À venda", "Os itens anunciados e o preço pedido.", "inventario"),
    ("quero_ver", "Quero ver", "Os filmes e as séries da lista da casa.", "odisseia"),
    ("amanha", "Compromissos de amanhã", "A agenda do dia seguinte.", "cronologia"),
    ("gastos_mes", "Gastos do mês", "As categorias que mais gastaram no mês.", "gerencia"),
    ("assinaturas", "Assinaturas", "Quanto a casa paga por mês em cada serviço.", "gerencia"),
    ("promocoes", "Promoções", "Os itens da lista em oferta agora.", "economia"),
    ("por_pessoa", "Quem faz o quê", "Quantas tarefas cada pessoa tem.", "resolvia"),
    ("lembretes", "Lembretes de hoje", "Os blocos que abrem hoje e a que horas.", "memoria"),
    # 1.81.0 (o dono, à revisão dos quadros que ainda cabem: "Todos")
    ("rondas", "Rondas para fazer", "As rondas atrasadas e há quantos dias.", ""),
    ("gas_hoje", "Gás de hoje", "O consumo de gás do dia, e o do dia anterior.", ""),
    ("solar", "Energia solar", "O que os painéis geraram hoje e o que foi para a rede.", ""),
    ("beneficios", "Benefícios", "O que sobra de cada benefício e até quando.", "gerencia"),
    ("fora_padrao", "Gastos fora do padrão", "O que veio mais caro, repetido ou grande no mês.", "gerencia"),
    ("cupons", "Cupons", "Os cupons válidos, com o código e a validade.", "economia"),
    ("comece", "Por onde começar", "As tarefas que o Comece por aqui escolheu.", "resolvia"),
    ("semana", "Próximos 7 dias", "Os compromissos dos próximos dias.", "cronologia"),
    ("quero_jogar", "Quero jogar", "Os jogos da lista da casa.", "odisseia"),
    ("quero_ler", "Quero ler", "Os livros da lista da casa.", "odisseia"),
    # 1.117.0 (o dono, aos quadros com o que entrou nos apps nesta semana: "Sim, faz"): o Salário por hora e as contas da hora
    ("horas", "Horas do mês", "As horas lançadas, a média por dia útil e a previsão do salário.", "gerencia"),
    ("contas_hoje", "Contas de hoje e amanhã", "As contas atrasadas e as que vencem hoje ou amanhã.", "gerencia"),
    # 1.124.0 (o dono: «Gostei de todas as sugestões, faça todas»): o gráfico da casa que cabe num quadro (o indicadores de cada app)
    ("saude", "Saúde da casa", "A nota da casa (0 a 100) e os números que pedem atenção em todos os apps.", ""),
    # 1.125.0 (o dono: «Já está na fila… de novos templates de quadros?»): mais cinco dos números de cada app (os Gráficos da
    # casa) e os das Rotinas esquecidas da CronologIA 1.191.0 e das Novidades dos jogos do OdisseIA 0.52.0
    ("piorou", "O que piorou no mês", "Os números que pioraram do penúltimo para o último mês, em todos os apps.", ""),
    ("acaba", "O que acaba em 14 dias", "Os consumíveis, a reposição, as garantias e o caixa que acabam ou vencem logo.", ""),
    ("orcamento", "Orçamento × realizado", "O gasto do mês em mercado, farmácia e combustível contra a média dos meses.", "gerencia"),
    ("pendencias", "Pendências atrasadas", "As atrasadas, as que vencem hoje e as paradas há mais de 30 dias.", "resolvia"),
    ("paradas_mem", "Diário e blocos parados", "Os dias sem escrever, os blocos parados e os checklists abertos.", "memoria"),
    ("puladas", "Mais puladas e esquecidas", "As rotinas da casa que estão ficando para trás.", "cronologia"),
    ("novidades_jogos", "Novidades dos jogos", "O que saiu dos jogos acompanhados; as novas primeiro.", "odisseia"),
    # 1.128.0 (o dono, à análise das IAs: «pode fazer o 1, 2, 3, 4, 5, 6»): o que subiu, o preço de hoje contra a média, as
    # compras da semana com a economia e os feriados com as pontes; cada um com o bom em verde e o ruim em vermelho
    ("subiram", "Gastos que subiram", "As categorias que gastaram mais neste mês do que no anterior, até hoje.", "gerencia"),
    ("precos", "Preço subiu ou caiu", "Os itens da lista com o preço de hoje abaixo ou acima da média.", "economia"),
    ("compras_semana", "Compras da semana", "O que repor nesta semana e a loja onde a lista sai mais barata.", "economia"),
    ("feriados", "Feriados e pontes", "Os próximos feriados e os que dão fim de semana longo ou ponte.", "cronologia"),
    # 1.144.0 (o dono: "na parte de quadros do correria, adicionam a parte d ecotas (que pega as cotas das integrações de
    # todos os apps) e também um template de quadro para o voo, quanto tempo falta para o voo e para onde, com base na
    # integração airlabs, deixa bem bonito"): cotas de todos os apps + cartão de embarque do próximo voo
    ("cotas", "Cotas das integrações", "Quanto do limite gratuito das integrações de cada app já foi usado.", ""),
    ("voo", "Próximo voo", "Quanto tempo falta para o voo, destino, horário e portão.", "cronologia"),
    # 1.146.0 (o dono: "sim, pode colocar"): painel único de atrasados + lista rápida de itens amados e odiados
    ("atencao", "Atenção agora", "Só o que está atrasado agora: remédios, rotinas, contas e tarefas.", ""),
    ("amados", "Amados e odiados", "Os itens amados e odiados do InventarIA, para acertar nas compras.", "inventario"),
    # 1.168.0 (CO-R50): os dois números que o agora do InventarIA manda desde a 1.215.0 dele
    ("por_fazer", "InventarIA: por fazer", "As notas por lançar e as novidades para ler.", "inventario"),
)
MODELO = {m[0]: m for m in MODELOS}
# 1.121.0: o recurso do app de que cada quadro pronto depende (o recursos do correria.json): desligado no app, o quadro fica
# indisponível no Novo quadro, sai dos Gráficos e da Tela cheia e não pergunta nada ao app; sem dizer, vale
SO_COM = {"combustivel": "economia.postos",
          "quero_jogar": "odisseia.jogos", "quero_ler": "odisseia.livros", "episodios": "odisseia.series", "continuar": "odisseia.series",
          "remedios": "cronologia.remedios", "manutencoes": "cronologia.manutencao", "placar": "cronologia.recompensas",
          "beneficios": "gerencia.beneficios", "milhas": "gerencia.beneficios", "metas": "gerencia.beneficios", "horas": "gerencia.horas",
          "por_pessoa": "resolvia.responsaveis", "pendencias": "resolvia.prazos", "novidades_jogos": "odisseia.jogos",  # 1.125.0
          "feriados": "cronologia.feriados",  # 1.128.0
          "amados": "inventario.consumiveis"}  # 1.146.0
# 1.72.0: os quadros prontos que são uma parte do agora do app (o filtro de cada linha e o que diz sem nenhuma)
FILTRO = {
    "remedios": (lambda l: l.get("tipo") == "remedio", "Nenhum remédio agora"),
    "atrasadas": (lambda l: l.get("tom") == "atrasado", "Nenhuma atrasada"),
    "episodios": (lambda l: l.get("tipo") == "serie", "Nenhum episódio novo"),
    "manutencoes": (lambda l: l.get("tipo") == "manutencao", "Nenhuma manutenção para agora"),  # 1.77.0
    "garantias": (lambda l: l.get("tipo") == "garantia", "Nenhuma garantia vencendo"),
    # 1.159.1: o agora do InventarIA traz também as notas por lançar e as novidades para ler (1.215.0): aqui, só o que o nome diz.
    # O True: o total do app conta (menos os outros), porque ele manda só as primeiras linhas
    "estoque": (lambda l: l.get("tipo") in ("consumivel", "garantia"), "Tudo em dia", True),
}
# 1.72.0: os quadros prontos que leem outra ferramenta do app (não o agora): (app, ferramenta, argumentos); o texto de cada
# uma chega em apps["<app>:<ferramenta>"] (o server.py busca, guardado 10 minutos)
EXTRAS = {
    "combustivel": (("economia", "combustivel", {}),),
    "saldo": (("gerencia", "resumo", {}), ("gerencia", "previsao_mes", {})),
    # 1.77.0
    "aniversarios": (("cronologia", "agenda", {"busca": "aniversario", "limite": 20}),),
    "faturas": (("gerencia", "contas_a_pagar", {}),),
    "investimentos": (("gerencia", "investimentos", {}),),
    "lista_compras": (("economia", "lista", {}),),
    "continuar": (("odisseia", "resumo", {}),),
    "metas": (("gerencia", "metas", {}),),  # 1.78.0
    # 1.79.0; o quarto item, quando há, é o nome do guardado (a mesma ferramenta com outros argumentos)
    "cambio": (("gerencia", "cambio", {}),),
    "milhas": (("gerencia", "beneficios", {}),),
    "a_venda": (("inventario", "vendas", {}),),
    "quero_ver": (("odisseia", "buscar", {"situacao": "quero", "limite": 20}),),
    "amanha": (("cronologia", "agenda", {"de": "amanha", "ate": "depois de amanha", "limite": 500}, "cronologia:agenda_amanha"),),
    "gastos_mes": (("gerencia", "gastos_mes", {}),),
    "assinaturas": (("gerencia", "assinaturas", {}),),
    "promocoes": (("economia", "promocoes", {}),),
    "por_pessoa": (("resolvia", "por_pessoa", {}),),
    "lembretes": (("memoria", "lembretes_hoje", {}),),
    # 1.81.0 (o Benefícios usa a mesma leitura das Milhas, gerencia:beneficios)
    "beneficios": (("gerencia", "beneficios", {}),),
    "fora_padrao": (("gerencia", "fora_do_padrao", {}),),
    "cupons": (("economia", "cupons", {}),),
    "comece": (("resolvia", "comece_por_aqui", {}),),
    "semana": (("cronologia", "agenda", {"limite": 500}, "cronologia:agenda_semana"),),  # 1.170.2: o máximo dele (com 100, os remédios e as rotinas tomavam o lugar)
    "quero_jogar": (("odisseia", "buscar", {"situacao": "quero", "tipo": "jogo", "limite": 20}, "odisseia:buscar_jogos"),),
    "quero_ler": (("odisseia", "buscar", {"situacao": "quero", "tipo": "livro", "limite": 20}, "odisseia:buscar_livros"),),
    # 1.117.0 (as Contas de hoje e amanhã usam a mesma leitura das Faturas do cartão, gerencia:contas_a_pagar)
    "horas": (("gerencia", "horas", {}),),
    "contas_hoje": (("gerencia", "contas_a_pagar", {}),),
    # 1.125.0
    "puladas": (("cronologia", "rotinas_esquecidas", {}),),
    "novidades_jogos": (("odisseia", "novidades", {}),),
    # 1.128.0
    "subiram": (("gerencia", "comparar_meses", {}),),
    "precos": (("economia", "historico_precos", {}),),
    "compras_semana": (("economia", "reposicao", {}), ("economia", "roteiro", {})),
    "feriados": (("cronologia", "feriados", {"quantos": 6}),),
    # 1.144.0
    "voo": (("cronologia", "voos", {}),),
    # 1.146.0
    "amados": (("inventario", "amados_e_odiados", {}),),
    # 1.171.0: o quadro é da casa; o InventarIA só diz a pilha de cada um
    "baterias": (("inventario", "pilhas", {}),),
}
BATERIA_FRACA = 20
# os sensores de temperatura que não são do cômodo (o do processador de um roteador, o de uma bateria)
NAO_E_CLIMA = re.compile(r"cpu|processador|processor|chip|soc\b|bateria|battery|nvme|disco|disk|core|placa|board|gpu", re.I)


def sem_sensores(p):
    """Uma lista pronta sem sensores para escolher: o Tempo, o Placar e os quadros prontos (MODELOS)."""
    return p in SEM_SENSORES or p in MODELO


# 1.73.0 (o dono, com o print do Ar-condicionado em linhas: "na parte de quadros temos que ter a opção de indicar se queremos em
# forma de linha (e a quantidade de colunas) ou em forma animada… algo mais caprichado com o ar, o modo, a temperatura atual"):
# cada lista diz como mostrar (estilo) e em quantas colunas; só fica guardado o que é diferente do de início da lista
ESTILOS = ("linhas", "cartoes", "proprio")
ESTILO_PADRAO = {}  # 1.97.0: os prontos começam no desenho próprio (VIS); o Ar-condicionado, em cartões
# 1.97.0 (o dono, aos desenhos de cada quadro: "Pode fazer de todos ficou excelente"): o desenho próprio de cada quadro pronto
# (estilo proprio, o de início deles): numeros (cada valor grande num quadrinho), barras (quanto cada um, numa barra), estado
# (o que está ligado, aberto ou em casa, com o ponto), agenda (a hora à esquerda e a linha do dia), lista (o que fazer, com a
# faixa da cor do prazo), capas (os filmes, as séries, os jogos e os livros) e cartoes (o Ar-condicionado). Quem desenha é a
# tela daqui e a CronologIA; uma lista da pessoa (os sensores) não tem desenho próprio.
VIS = {
    "clima": "numeros", "internet": "numeros", "cambio": "numeros", "combustivel": "numeros", "saldo": "numeros", "solar": "numeros",
    "sol": "numeros", "ar_casa": "numeros", "horas": "numeros",
    "energia_hoje": "barras", "agua_hoje": "barras", "gas_hoje": "barras", "energia_mes": "barras", "gastos_mes": "barras",
    "assinaturas": "barras", "investimentos": "barras", "por_pessoa": "barras", "metas": "barras", "celulares": "barras",
    "baterias": "barras", "plantas": "barras", "comodos": "barras",
    "luzes": "estado", "aberturas": "estado", "seguranca": "estado", "ligados": "estado", "movimento": "estado", "presenca": "estado",
    "alertas": "estado", "sem_resposta": "estado", "casa_em_dia": "estado", "tocando": "estado", "campainha": "estado",
    "aspirador": "estado",
    "agenda": "agenda", "amanha": "agenda", "semana": "agenda", "remedios": "agenda", "lembretes": "agenda", "anotacoes": "agenda",
    "aniversarios": "agenda", "despertadores": "agenda",
    "tarefas": "lista", "atrasadas": "lista", "comece": "lista", "manutencoes": "lista", "contas": "lista", "faturas": "lista",
    "estoque": "lista", "garantias": "lista", "compras": "lista", "lista_compras": "lista", "promocoes": "lista", "cupons": "lista",
    "a_venda": "lista", "fora_padrao": "lista", "beneficios": "lista", "milhas": "lista", "rondas": "lista",
    "contas_hoje": "lista", "saude": "lista",
    "piorou": "lista", "acaba": "lista", "pendencias": "lista", "paradas_mem": "lista", "puladas": "lista", "novidades_jogos": "lista",  # 1.125.0
    "subiram": "barras", "precos": "estado", "compras_semana": "lista", "feriados": "estado",  # 1.128.0: no estado, o verde e o vermelho
    "orcamento": "barras",
    "estreias": "capas", "episodios": "capas", "continuar": "capas", "quero_ver": "capas", "quero_jogar": "capas", "quero_ler": "capas",
    "ar": "cartoes",
    # 1.144.0
    "cotas": "barras",
    "voo": "voo",
    # 1.146.0
    "atencao": "lista",
    "amados": "estado",
    "por_fazer": "numeros",  # 1.168.0
}
COLUNAS = (1, 2, 3)
SEM_ESTILO = ("placar", "tempo", "energia", "aseguir", "depois", "tarefasdia", "folha", "agora")  # desenhadas do jeito delas (o placar, a previsão, a rosca, a CronologIA)
# 1.76.0 (o dono: "criar do placar o modo compacto e o modo conforto, que é o atual, para se eu quiser usar em um quadro menor,
# ele caber"): o tamanho do Placar; só o compacto fica guardado
TAMANHOS = ("conforto", "compacto")


# 1.73.0 (o dono: "revisa todos os modelos que fizemos de quadros para estar preparado para modo lista e modo cartão"): o
# ícone de cada quadro nos cartões (quem desenha escolhe o desenho); uma linha pode trazer o dela (cartao.ic)
IC_PAGINA = {"piorou": "aviso", "acaba": "consumivel", "orcamento": "saldo", "pendencias": "tarefa", "paradas_mem": "bloco",  # 1.125.0
             "puladas": "rotina", "novidades_jogos": "jogo",
             "subiram": "aviso", "precos": "compras", "compras_semana": "compras", "feriados": "evento",  # 1.128.0
             "clima": "temperatura", "luzes": "luz", "aberturas": "porta", "baterias": "bateria", "tarefas": "tarefa", "agenda": "evento",
             "anotacoes": "bloco", "contas": "conta", "estoque": "consumivel", "compras": "compras", "estreias": "serie", "tocando": "tocando",
             "ar": "ligado", "seguranca": "trava", "sem_resposta": "sem_sinal", "casa_em_dia": "atualizar", "remedios": "remedio",
             "atrasadas": "tarefa", "episodios": "serie", "combustivel": "combustivel", "saldo": "dinheiro", "comodos": "energia",
             # 1.77.0
             "presenca": "sensor", "movimento": "sensor", "ligados": "energia", "energia_hoje": "energia", "aspirador": "atualizar",
             "despertadores": "evento", "aniversarios": "evento", "manutencoes": "manutencao", "faturas": "conta", "investimentos": "dinheiro",
             "lista_compras": "compras", "continuar": "serie", "garantias": "garantia", "metas": "dinheiro",
             # 1.79.0
             "alertas": "sensor", "ar_casa": "vento", "agua_hoje": "umidade", "energia_mes": "energia", "internet": "sensor",
             "celulares": "bateria", "plantas": "umidade", "campainha": "porta", "sol": "calor", "cambio": "dinheiro", "milhas": "dinheiro",
             "a_venda": "dinheiro", "quero_ver": "serie", "amanha": "evento", "gastos_mes": "dinheiro", "assinaturas": "conta",
             "promocoes": "compras", "por_pessoa": "tarefa", "lembretes": "bloco",
             # 1.81.0
             "rondas": "tarefa", "gas_hoje": "combustivel", "solar": "calor", "beneficios": "beneficio", "fora_padrao": "aviso",
             "cupons": "beneficio", "comece": "tarefa", "semana": "evento", "quero_jogar": "jogo", "quero_ler": "livro",
             # 1.117.0
             "horas": "horas", "contas_hoje": "conta",
             # 1.124.0
             "saude": "aviso",
             # 1.144.0
             "cotas": "sensor", "voo": "voo",
             # 1.146.0
             "atencao": "aviso", "amados": "consumivel",
             # 1.168.0
             "por_fazer": "tarefa"}
# os tipos das linhas do agora dos apps que viram o ícone do cartão (os mesmos do Hoje nos apps)
IC_TIPO = ("remedio", "rotina", "conta", "manutencao", "evento", "tarefa", "lista", "compras", "repor", "consumivel", "garantia", "fatura",
           "aviso", "beneficio", "oportunidade", "saldo", "bloco", "serie", "filme", "jogo", "livro",
           "horas", "nota", "novidade", "recall")  # 1.159.1: as horas do GerencIA e o que é novo no InventarIA


def estilo_de(l):
    """(estilo, colunas) de uma lista: o guardado ou o de início (o Ar-condicionado em cartões; em cartões, 2 colunas)."""
    p = l.get("pronta") or ""
    e = l.get("estilo") if l.get("estilo") in ESTILOS and (l.get("estilo") != "proprio" or p in VIS) else ESTILO_PADRAO.get(p, "proprio" if p in VIS else "linhas")
    if e == "proprio" and VIS[p] != "cartoes":  # 1.97.0: o desenho próprio decide as colunas (menos o dos cartões)
        return e, 1
    c = l.get("colunas") if l.get("colunas") in COLUNAS and not isinstance(l.get("colunas"), bool) else (2 if e in ("cartoes", "proprio") else 1)
    return e, c


def _pronta(p, n, ligada=True):
    return {"id": p, "nome": n, "pronta": p, "bloco": BLOCO_PRONTA.get(p, "esq_baixo"), "ligada": ligada and p not in DESLIGADAS, "sensores": []}


PADRAO = {"ligado": True, "trocas": {b: 60 for b in BLOCOS}, "listas": [_pronta(p, n) for p, n in PRONTAS]}


def bloco_de(v, pronta=""):
    """O bloco guardado (também os nomes de antes da 1.76.0: esquerda, meio) ou o de início da lista."""
    b = BLOCO_ANTIGO.get(v, v)
    return b if b in BLOCOS else BLOCO_PRONTA.get(pronta, "esq_baixo")


def _nome(v, falta):
    n = " ".join(str(v or "").split())[:MAX_NOME]
    if not n:
        raise ValueError(falta)
    return n


def limpar(q):
    """O quadro guardado, sempre inteiro (as prontas existem sempre, uma vez cada; o que não vale sai calado)."""
    q = q if isinstance(q, dict) else {}
    listas, vistos = [], set()
    for l in q.get("listas") if isinstance(q.get("listas"), list) else []:
        if not isinstance(l, dict) or len(listas) >= MAX_LISTAS:
            continue
        pronta = l.get("pronta") if l.get("pronta") in dict(PRONTAS) or l.get("pronta") in MODELO else ""
        lid = pronta or str(l.get("id") or "")
        if not re.match(r"^[a-z0-9_]{1,16}$", lid) or lid in vistos or (not pronta and (lid in dict(PRONTAS) or lid in MODELO)):
            continue
        sens, teto = [], 0 if sem_sensores(pronta) else MAX_PRONTA if pronta else MAX_SENSORES
        for s in l.get("sensores") if isinstance(l.get("sensores"), list) else []:
            s = {"id": s} if isinstance(s, str) else s
            if isinstance(s, dict) and ID_RE.match(str(s.get("id") or "")) and (not pronta or s["id"].startswith("sensor.")) \
                    and len(sens) < teto and all(x["id"] != s["id"] for x in sens):
                nome = " ".join(str(s.get("nome") or "").split())[:MAX_NOME]
                sens.append({"id": s["id"], **({"nome": nome} if nome else {})})
        nome = dict(PRONTAS)[pronta] if pronta in dict(PRONTAS) else MODELO[pronta][1] if pronta else " ".join(str(l.get("nome") or "").split())[:MAX_NOME]
        if not nome:
            continue
        vistos.add(lid)
        bloco = bloco_de(l.get("bloco"), pronta)
        # 1.73.0: o estilo e as colunas, só quando diferentes dos de início da lista
        est, col = estilo_de(l) if pronta not in SEM_ESTILO else ("linhas", 1)
        padrao = estilo_de({"pronta": pronta})
        forma = {**({"estilo": est} if est != padrao[0] else {}), **({"colunas": col} if col != estilo_de({"pronta": pronta, "estilo": est})[1] else {})}
        if pronta == "placar" and l.get("tamanho") == "compacto":  # 1.76.0
            forma["tamanho"] = "compacto"
        listas.append({"id": lid, "nome": nome, **({"pronta": pronta} if pronta else {}), "bloco": bloco, "ligada": l.get("ligada") is not False, "sensores": sens, **forma})
    novo = not isinstance(q.get("listas"), list)
    for p, n in PRONTAS:
        if p not in vistos:  # 1.52.0: a pronta nova (o Tempo) chega desligada numa casa que já tinha o quadro; 1.84.0: o
            listas.append(_pronta(p, n, novo or p != "tempo"))  # Acontecendo agora, em toda casa (DESLIGADAS, no _pronta)
    # 1.76.0: o tempo de cada bloco (os de antes: segundos, o de baixo da esquerda, e segundos_meio, o de baixo do meio)
    t = q.get("trocas") if isinstance(q.get("trocas"), dict) else {}
    antes = {"esq_baixo": q.get("segundos"), "meio_baixo": q.get("segundos_meio")}
    trocas = {b: t[b] if seg_ok(t.get(b)) else antes[b] if seg_ok(antes.get(b)) else 60 for b in BLOCOS}
    return {"ligado": q.get("ligado") is not False, "trocas": trocas, "listas": listas}


def conferir(q):
    """O quadro que a tela manda: ValueError diz o que não vale (o limpar tiraria calado)."""
    if not isinstance(q, dict):
        raise ValueError("O quadro veio num formato que não vale.")
    t = q.get("trocas", {})
    tempos = [q[k] for k in ("segundos", "segundos_meio") if k in q] + (list(t.values()) if isinstance(t, dict) else [None])
    if any(not seg_ok(v) for v in tempos) or (isinstance(t, dict) and any(b not in BLOCOS for b in t)):
        raise ValueError(f"O tempo vai de {MIN_SEG} segundos a {MAX_SEG // 60} minutos.")
    listas = q.get("listas")
    if not isinstance(listas, list) or len(listas) > MAX_LISTAS:
        raise ValueError(f"Até {MAX_LISTAS} listas.")
    nomes = set()
    for l in listas:
        if not isinstance(l, dict):
            raise ValueError("Uma lista veio num formato que não vale.")
        if "bloco" in l and l["bloco"] not in BLOCOS and l["bloco"] not in BLOCO_ANTIGO:
            raise ValueError("Cada lista fica num dos nove blocos da Tela cheia.")
        if "estilo" in l and l["estilo"] not in ESTILOS:  # 1.73.0
            raise ValueError("Como mostrar: próprio, linhas ou cartões.")
        if "colunas" in l and (l["colunas"] not in COLUNAS or isinstance(l["colunas"], bool)):
            raise ValueError("Colunas: 1, 2 ou 3.")
        if "tamanho" in l and l["tamanho"] not in TAMANHOS:  # 1.76.0
            raise ValueError("Tamanho: conforto ou compacto.")
        if l.get("pronta") and not isinstance(l["pronta"], str):  # 1.87.1: um número ou uma lista ali era um 500
            raise ValueError("Esse quadro pronto não existe.")
        if l.get("pronta") in MODELO:  # 1.68.0: um quadro pronto não tem sensores
            continue
        if l.get("pronta"):
            # 1.50.0: a pronta também escolhe os sensores (nenhum: todos os de potência, sozinha)
            sens = l.get("sensores", [])
            if not isinstance(sens, list) or len(sens) > MAX_PRONTA:
                raise ValueError(f"Até {MAX_PRONTA} sensores numa lista pronta.")
            for s in sens:
                sid = s if isinstance(s, str) else (s or {}).get("id") if isinstance(s, dict) else None
                if not ID_RE.match(str(sid or "")) or not str(sid).startswith("sensor."):
                    raise ValueError("Numa lista pronta, só sensores de potência do Home Assistant.")
            continue
        nome = _nome(l.get("nome"), "Dê um nome ao quadro.")
        if dobrar(nome) in nomes:
            raise ValueError(f"Já há uma lista «{nome}».")
        nomes.add(dobrar(nome))
        sens = l.get("sensores")
        if not isinstance(sens, list) or not sens:
            raise ValueError(f"Escolha pelo menos um sensor para «{nome}».")
        if len(sens) > MAX_SENSORES:
            raise ValueError(f"Até {MAX_SENSORES} sensores em cada lista.")
        for s in sens:
            sid = s if isinstance(s, str) else (s or {}).get("id") if isinstance(s, dict) else None
            if not ID_RE.match(str(sid or "")):
                raise ValueError("Um dos sensores não é um sensor do Home Assistant.")
    return limpar(q)


def aplicar(q, m):
    """1.158.0 (duas telas nos Quadros): só o que mudou na tela, aplicado na lista de agora. Antes a tela mandava a lista
    inteira que tinha guardado, e o quadro que a outra acabou de criar sumia. m: ligado; trocas {bloco: segundos}; ligada
    {código: à vista?}; lista (a que se salvou: no lugar da de mesmo código ou no fim); apagar (o código); mover (o código)
    para (o código de quem estava ali), depois dele ou antes. ValueError diz o que não vale."""
    q = limpar(q)
    if not isinstance(m, dict) or not isinstance(m.get("lista", {}), dict):
        raise ValueError("O quadro veio num formato que não vale.")
    onde = lambda i: next((l for l in q["listas"] if l["id"] == i), None)
    if "ligado" in m:
        q["ligado"] = m["ligado"] is True
    if "trocas" in m:
        q["trocas"] = {**q["trocas"], **m["trocas"]} if isinstance(m["trocas"], dict) else None
    for i, v in m["ligada"].items() if isinstance(m.get("ligada"), dict) else ():
        if onde(i):
            onde(i)["ligada"] = v is True
    if "lista" in m:
        nova, atual = m["lista"], onde(m["lista"].get("id"))
        if atual:  # sem a chave na janela, fica a de agora
            q["listas"][q["listas"].index(atual)] = {"ligada": atual["ligada"], **nova}
        else:
            q["listas"].append(nova)
    if "apagar" in m:
        q["listas"] = [l for l in q["listas"] if l["id"] != m["apagar"]]
    a, b = onde(m.get("mover")), onde(m.get("para"))
    if a and b and a is not b:
        q["listas"].remove(a)
        q["listas"].insert(q["listas"].index(b) + (m.get("depois") is True), a)
    return conferir(q)


def novo_id():
    return "q" + secrets.token_hex(3)


def _nome_de(s):
    return str((s.get("attributes") or {}).get("friendly_name") or s.get("entity_id") or "")


def valor(s):
    """O estado de um sensor, do jeito que a tela mostra: o número com a unidade, ou o estado em palavras."""
    a = s.get("attributes") or {}
    bruto = str(s.get("state") or "")
    if bruto in ("unavailable", "unknown", ""):
        return "sem resposta"
    n, un = _num(bruto), str(a.get("unit_of_measurement") or "").strip()
    if n is not None and s.get("entity_id", "").split(".")[0] in ("sensor", "number", "input_number", "counter"):
        # 1.158.0: o dinheiro como no resto do app (R$ 1.234,56; R$ 5,79/L)
        real = re.match(r"(?i)(?:R\$|BRL|reais)\s*(?=/|$)", un)
        if real:
            return _reais(n) + un[real.end():]
        # 1.158.0: abaixo de 10, as duas casas que o sensor tem (0,35 kWh; 0,04 m³ saía «0 m³»); um menor ainda, até a
        # primeira casa que não é zero
        casas = 1 if abs(n) >= 10 else next((c for c in range(2, 7) if round(n, c)), 2)
        txt = f"{n:.{casas}f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"{txt}{'' if un in ('%', '°') else ' '}{un}".strip()
    return estado_txt(s)


def _de_potencia(s):
    """Um sensor que mede potência (W ou kW), pela unidade: o device_class às vezes falta."""
    a = s.get("attributes") or {}
    return str(s.get("entity_id", "")).startswith("sensor.") and str(a.get("unit_of_measurement") or "") in ("W", "kW")


def aparelhos(prefs, estados, do_aparelho=None):
    """1.50.0 (o dono: "usar o mesmo do energy flow"): os aparelhos da Energia do Home Assistant (Configurações › Painéis ›
    Energia › Aparelhos individuais; os mesmos do Energy flow), cada um com o sensor de potência dele: [{id, nome, topo}].
    A potência é a que a Energia guarda com o aparelho (stat_rate) ou, sem ela, um sensor em W do mesmo aparelho do Home
    Assistant (do_aparelho: {sensor de energia: sensor de potência}). topo: não está dentro de outro (included_in_stat),
    para a soma não contar duas vezes."""
    por_id = {s.get("entity_id"): s for s in estados or [] if isinstance(s, dict)}
    devs = [d for d in ((prefs or {}).get("device_consumption") if isinstance(prefs, dict) else None) or [] if isinstance(d, dict)]
    consumos = {str(d.get("stat_consumption") or "") for d in devs}
    out, vistos = [], set()
    for d in devs:
        cons = str(d.get("stat_consumption") or "")
        pot = next((d[k] for k in ("stat_rate", "stat_power") if isinstance(d.get(k), str) and d[k]), None) or (do_aparelho or {}).get(cons)
        e = por_id.get(pot)
        if not e or not _de_potencia(e) or pot in vistos:
            continue
        vistos.add(pot)
        nome = " ".join(str(d.get("name") or "").split()) or _nome_de(por_id.get(cons) or e)
        pai = str(d.get("included_in_stat") or "")
        out.append({"id": pot, "nome": nome[:60], "topo": not (pai and pai != cons and pai in consumos)})
    return out


def _potencias(estados, so=None, nomes=None):
    """[(nome, id, W)] dos sensores de potência que respondem, do maior para o menor. so (1.50.0): os ids que valem (os
    escolhidos, ou os aparelhos da Energia); sem eles, todos os que o Home Assistant diz que são de potência. nomes: o nome
    de cada um na Energia."""
    out, so, nomes = [], set(so or []), nomes or {}
    for s in estados:
        a = s.get("attributes") or {}
        un, w = str(a.get("unit_of_measurement") or ""), _num(s.get("state"))
        if not _de_potencia(s) or w is None or (s["entity_id"] not in so if so else a.get("device_class") != "power"):
            continue
        out.append((nomes.get(s["entity_id"]) or _nome_de(s), s["entity_id"], w * 1000 if un == "kW" else w))
    return sorted(out, key=lambda x: -x[2])


def _w(w):
    return f"{_br(w / 1000, 2)} kW" if w >= 1000 else f"{_br(w, 0)} W"


def automatico(energia):
    """(ids, nomes) do que uma lista pronta usa sem escolha: os aparelhos da Energia de cima (topo), ou nada (todos os de
    potência)."""
    topo = [a for a in energia or [] if a.get("topo")]
    return [a["id"] for a in topo], {a["id"]: a["nome"] for a in topo}


def tempo_de(estados):
    """1.52.0: a entidade do tempo (a primeira weather.* que responde, como o casa_estado), ou None."""
    w = sorted((s for s in estados or [] if isinstance(s, dict) and str(s.get("entity_id", "")).startswith("weather.")
                and s.get("state") not in ("unavailable", "unknown", None)), key=lambda s: s["entity_id"])
    return w[0] if w else None


def tempo_info(estados, previsao=None, hoje=None):
    """1.53.0 (o dono: "deixa com cara de previsão do tempo mesmo"): o tempo para desenhar, ou None sem a entidade:
    {un, agora: {cond, texto, temp?, sensacao?, umidade?, vento?}, dias: [{nome, curto, cond, texto, max?, min?, chuva?}]}.
    cond é a condição do Home Assistant (sunny, rainy…), de onde a tela tira o ícone."""
    s = tempo_de(estados)
    if not s:
        return None
    a = s.get("attributes") or {}
    texto = lambda c: TEMPO.get(c, str(c or "sem previsão")).capitalize()  # noqa: E731
    cond = lambda c: c if isinstance(c, str) and re.fullmatch(r"[a-z-]{1,20}", c) else ""  # noqa: E731
    agora = {"cond": cond(s.get("state")), "texto": texto(s.get("state"))}
    for k, de in (("temp", "temperature"), ("sensacao", "apparent_temperature"), ("umidade", "humidity"), ("vento", "wind_speed")):
        n = _num(a.get(de))
        if n is not None:
            agora[k] = round(n)
    if "vento" in agora:
        agora["vento_un"] = str(a.get("wind_speed_unit") or "km/h")[:8]
    hoje = hoje or datetime.date.today()
    dias = []
    for i, d in enumerate([x for x in previsao or [] if isinstance(x, dict)][:DIAS_PREVISAO]):
        try:
            dia = datetime.date.fromisoformat(str(d.get("datetime") or "")[:10])
        except ValueError:
            dia = hoje + datetime.timedelta(days=i)
        nome = "Hoje" if dia <= hoje else "Amanhã" if dia == hoje + datetime.timedelta(days=1) else DIAS[dia.weekday()]
        x = {"nome": nome, "curto": "Hoje" if dia <= hoje else DIAS_CURTOS[dia.weekday()], "cond": cond(d.get("condition")), "texto": texto(d.get("condition"))}
        for k, de in (("max", "temperature"), ("min", "templow"), ("chuva", "precipitation_probability")):
            n = _num(d.get(de))
            if n is not None:
                x[k] = round(n)
        dias.append(x)
    return {"un": str(a.get("temperature_unit") or "°C")[:4], "agora": agora, "dias": dias}


def linhas_tempo(estados, previsao=None, hoje=None):
    """1.52.0: a pronta Tempo: agora (a condição e a temperatura) e a previsão de hoje e dos próximos dias
    (weather.get_forecasts, que o servidor busca), com a mínima, a máxima e a chance de chuva."""
    s = tempo_de(estados)
    if not s:
        return []
    a = s.get("attributes") or {}
    un = str(a.get("temperature_unit") or "°C")
    t = _num(a.get("temperature"))
    cond = lambda c: TEMPO.get(c, str(c or "sem previsão")).capitalize()  # noqa: E731
    linhas = [{"nome": "Agora", "valor": cond(s.get("state")) + (f" · {_br(t, 0)} {un}" if t is not None else ""), "destaque": True}]
    hoje = hoje or datetime.date.today()
    for i, d in enumerate([x for x in previsao or [] if isinstance(x, dict)][:DIAS_TEMPO]):
        try:
            dia = datetime.date.fromisoformat(str(d.get("datetime") or "")[:10])
        except ValueError:
            dia = hoje + datetime.timedelta(days=i)
        nome = "Hoje" if dia <= hoje else "Amanhã" if dia == hoje + datetime.timedelta(days=1) else DIAS[dia.weekday()]
        mx, mn, chuva = _num(d.get("temperature")), _num(d.get("templow")), _num(d.get("precipitation_probability"))
        v = cond(d.get("condition"))
        chove = d.get("condition") in ("rainy", "pouring", "lightning-rainy", "snowy-rainy")
        if chuva and chove:  # «Chuva (80%)», em vez de «Chuva · 80% de chuva»
            v += f" ({_br(chuva, 0)}%)"
        if mx is not None:
            v += f" · {_br(mn, 0)} a {_br(mx, 0)} {un}" if mn is not None else f" · {_br(mx, 0)} {un}"
        if chuva and not chove:
            v += f" · {_br(chuva, 0)}% de chuva"
        linhas.append({"nome": nome, "valor": v})
    return linhas


def _clima(estados, mapa):
    """1.68.0: Clima da casa: a temperatura (a média, com mais de um sensor no cômodo) e a umidade de cada cômodo."""
    temp, umid = {}, {}
    for s in estados:
        eid, a = str(s.get("entity_id") or ""), s.get("attributes") or {}
        area, n = mapa.get(eid), _num(s.get("state"))
        if not eid.startswith("sensor.") or not area or n is None or NAO_E_CLIMA.search(f"{eid} {_nome_de(s)}"):
            continue
        un, dc = str(a.get("unit_of_measurement") or ""), a.get("device_class")
        if dc == "temperature" or un in ("°C", "°F"):
            temp.setdefault(area, []).append((n, un or "°C"))
        elif dc == "humidity" and un == "%":
            umid.setdefault(area, []).append(n)
    linhas = []
    for area in sorted(set(temp) | set(umid), key=dobrar):
        # 1.71.0 (o dono: "colocar ícones ali na temperatura e ícones na umidade"): cada parte com o ícone dela (PARTES);
        # o valor em texto fica para quem ainda não desenha as partes
        partes = [{"ic": "temperatura", "texto": f"{_br(sum(x for x, _ in temp[area]) / len(temp[area]), 1)} {temp[area][0][1]}"}] if area in temp else []
        if area in umid:
            partes.append({"ic": "umidade", "texto": f"{_br(sum(umid[area]) / len(umid[area]), 0)}%"})
        # 1.73.0: no cartão, a temperatura grande e a umidade embaixo (só a umidade: ela grande)
        cartao = {"ic": partes[0]["ic"], "grande": partes[0]["texto"].replace(" °C", "°").replace(" °F", "°"),
                  **({"pequeno": f"umidade {partes[1]['texto']}"} if len(partes) > 1 else {})}
        linhas.append({"nome": area, "valor": " · ".join(p["texto"] for p in partes), "partes": partes, "cartao": cartao})
    return linhas[:MAX_SENSORES]


def _luzes(estados, mapa):
    """1.68.0: Luzes acesas: quantas de quantas e cada uma acesa, com o cômodo (sem os grupos de luzes)."""
    luzes = [s for s in estados if str(s.get("entity_id") or "").startswith("light.") and not (s.get("attributes") or {}).get("entity_id")]
    if not luzes:
        return []
    acesas = sorted((s for s in luzes if s.get("state") == "on"), key=lambda s: (dobrar(mapa.get(s["entity_id"]) or "~"), dobrar(_nome_de(s))))
    return [{"nome": "Acesas", "valor": f"{len(acesas)} de {len(luzes)}" if acesas else "nenhuma", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": mapa.get(s["entity_id"]) or "acesa"} for s in acesas[:MAX_SENSORES - 1]]


ABERTA = {"door": "aberta", "window": "aberta", "garage_door": "aberta", "opening": "aberto", "gate": "aberto", "garage": "aberta"}


def _aberturas(estados, mapa):
    """1.68.0: Portas e janelas: os sensores de abertura ligados, as portas da garagem e os portões abertos e as fechaduras
    destrancadas."""
    vistos, abertos = 0, []
    for s in estados:
        eid, st = str(s.get("entity_id") or ""), s.get("state")
        dom, dc = eid.split(".")[0], (s.get("attributes") or {}).get("device_class")
        if dom == "binary_sensor" and dc in ABERTA:
            vistos += 1
            if st == "on":
                abertos.append((s, ABERTA[dc]))
        elif dom == "cover" and dc in ("door", "garage", "gate", "window"):
            vistos += 1
            if st in ("open", "opening"):
                abertos.append((s, ABERTA[dc]))
        elif dom == "lock":
            vistos += 1
            if st in ("unlocked", "open", "opening"):
                abertos.append((s, "destrancada"))
    if not vistos:
        return []
    return [{"nome": "Abertas agora", "valor": str(len(abertos)) if abertos else "tudo fechado", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": " · ".join(x for x in (mapa.get(s["entity_id"]), como) if x)} for s, como in abertos[:MAX_SENSORES - 1]]


def _pilhas(texto):
    """1.171.0: {sensor: «CR2032»} do inventario_pilhas em JSON; sem ele (o InventarIA de antes, ou a opção desligada lá), {}."""
    try:
        linhas = json.loads(texto or "{}").get("aparelhos") or []
        return {str(eid): _corta(a.get("pilha"), 24) for a in linhas if a.get("pilha") for eid in a.get("sensores") or []}
    except (ValueError, AttributeError, TypeError):
        return {}


def _baterias(estados, pilhas=None):
    """1.68.0: Baterias fracas: as de BATERIA_FRACA% ou menos (e as que o aparelho diz que estão fracas), a mais fraca antes.
    1.171.0: com a pilha que o aparelho usa, do InventarIA (pilhas: {sensor: tipo})."""
    vistos, fracas = 0, []
    for s in estados:
        eid, a = str(s.get("entity_id") or ""), s.get("attributes") or {}
        if a.get("device_class") != "battery":
            continue
        if eid.startswith("sensor.") and str(a.get("unit_of_measurement") or "") == "%":
            n = _num(s.get("state"))
            if n is None:
                continue
            vistos += 1
            if n <= BATERIA_FRACA:
                fracas.append((n, s, f"{_br(n, 0)}%"))
        elif eid.startswith("binary_sensor."):
            vistos += 1
            if s.get("state") == "on":  # o sensor de bateria ligado é a bateria fraca
                fracas.append((-1, s, "fraca"))
    if not vistos:
        return []
    fracas.sort(key=lambda x: x[0])
    tipo = lambda s: (pilhas or {}).get(s["entity_id"])  # noqa: E731
    return [{"nome": "Fracas", "valor": str(len(fracas)) if fracas else f"todas acima de {BATERIA_FRACA}%", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": f"{v} · {tipo(s)}" if tipo(s) else v, "tom": "atrasado",
          "cartao": {"ic": "bateria", "grande": v, **({"pequeno": tipo(s)} if tipo(s) else {})},  # 1.73.0
          **({"n": round(n, 1), "de": 100} if n >= 0 else {})} for n, s, v in fracas[:MAX_SENSORES - 1]]  # 1.135.0: a barra de 0 a 100


def _corta(t, n=40):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def _vivo(s):
    return s.get("state") not in ("unavailable", "unknown", None)


def _tocando(estados, mapa):
    """1.72.0: Tocando agora: quantos tocam e, em cada um, o título e o artista (ou o app)."""
    tocadores = [s for s in estados if str(s.get("entity_id") or "").startswith("media_player.") and _vivo(s)]
    if not tocadores:
        return []
    tocando = sorted((s for s in tocadores if s.get("state") == "playing"), key=lambda s: (dobrar(mapa.get(s["entity_id"]) or "~"), dobrar(_nome_de(s))))

    def oque(s):
        a = s.get("attributes") or {}
        return _corta(" · ".join(str(x) for x in (a.get("media_title"), a.get("media_artist") or a.get("media_series_title") or a.get("app_name")) if x)) or "tocando"
    return [{"nome": "Tocando", "valor": f"{len(tocando)} de {len(tocadores)}" if tocando else "nada agora", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": oque(s), "tom": "tocando"} for s in tocando[:MAX_SENSORES - 1]]  # 1.135.0: o título não vira alerta


MODO_AR = {"cool": "esfriando", "heat": "aquecendo", "heat_cool": "automático", "auto": "automático", "dry": "secando", "fan_only": "ventilando"}
# 1.73.0: o ícone de cada modo no cartão (quem desenha escolhe o desenho e a animação)
IC_AR = {"cool": "frio", "heat": "calor", "heat_cool": "auto", "auto": "auto", "dry": "seco", "fan_only": "vento"}


def _ar(estados, mapa):
    """1.72.0: Ar-condicionado: quantos estão ligados e, em cada um, o modo e a temperatura escolhida (e a de agora)."""
    ares = [s for s in estados if str(s.get("entity_id") or "").startswith("climate.") and _vivo(s)]
    if not ares:
        return []
    ligados = sorted((s for s in ares if s.get("state") != "off"), key=lambda s: dobrar(_nome_de(s)))

    def como(s):
        a = s.get("attributes") or {}
        alvo, atual = _num(a.get("temperature")), _num(a.get("current_temperature"))
        partes = [MODO_AR.get(s.get("state"), estado_txt(s))]
        if alvo is not None:
            partes.append(f"{_br(alvo, 1)}°")
        if atual is not None:
            partes.append(f"agora {_br(atual, 1)}°")
        return " · ".join(partes)

    def cartao(s):
        """1.73.0: o cartão de um ar ligado: o ícone do modo, o modo, a temperatura escolhida (grande) e a de agora."""
        a = s.get("attributes") or {}
        alvo, atual = _num(a.get("temperature")), _num(a.get("current_temperature"))
        return {"ic": IC_AR.get(s.get("state"), "ligado"), "titulo": MODO_AR.get(s.get("state"), estado_txt(s)),
                **({"grande": f"{_br(alvo, 1)}°"} if alvo is not None else {}), **({"pequeno": f"agora {_br(atual, 1)}°"} if atual is not None else {})}
    return [{"nome": "Ligados", "valor": f"{len(ligados)} de {len(ares)}" if ligados else "todos desligados", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": como(s), "cartao": cartao(s)} for s in ligados[:MAX_SENSORES - 1]]


def _seguranca(estados, mapa):
    """1.72.0: Fechaduras e alarme: o alarme em destaque e cada fechadura, as destrancadas antes."""
    alarmes = [s for s in estados if str(s.get("entity_id") or "").startswith("alarm_control_panel.") and _vivo(s)]
    trancas = [s for s in estados if str(s.get("entity_id") or "").startswith("lock.") and _vivo(s)]
    if not alarmes and not trancas:
        return []
    linhas = [{"nome": _nome_de(s), "valor": estado_txt(s), "destaque": True} for s in alarmes[:2]]
    abertas = [s for s in trancas if s.get("state") in ("unlocked", "open", "opening", "jammed")]
    if trancas:
        linhas.append({"nome": "Fechaduras", "valor": (f"{len(abertas)} destrancada" + ("s" if len(abertas) > 1 else "")) if abertas else "todas trancadas",
                       **({} if alarmes else {"destaque": True})})
    linhas += [{"nome": _nome_de(s), "valor": estado_txt(s)} for s in sorted(trancas, key=lambda s: (s.get("state") == "locked", dobrar(_nome_de(s))))]
    return linhas[:MAX_SENSORES]


# os domínios que não contam como um aparelho sem resposta (o que não é aparelho, ou some e volta sozinho)
SEM_RESPOSTA_FORA = FORA + ("button", "event", "image", "camera", "select", "number", "text", "input_button", "sun", "weather", "calendar", "todo", "stt", "wake_word")


def _sem_resposta(estados, mapa):
    """1.72.0: Sem resposta: quantos aparelhos o Home Assistant não alcança e quais, com o cômodo."""
    mudos = sorted((s for s in estados if s.get("state") == "unavailable" and str(s.get("entity_id") or "").split(".")[0] not in SEM_RESPOSTA_FORA),
                   key=lambda s: (dobrar(mapa.get(s["entity_id"]) or "~"), dobrar(_nome_de(s))))
    return [{"nome": "Sem resposta", "valor": str(len(mudos)) if mudos else "tudo respondendo", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": mapa.get(s["entity_id"]) or "", "tom": "atrasado"} for s in mudos[:MAX_SENSORES - 1]]  # 1.135.0: em vermelho


def _casa_em_dia(estados, agora=None):
    """1.72.0: Casa em dia: as atualizações pendentes (update.* ligado), as automações desligadas e o último backup (a mesma
    regra do casa_manutencao)."""
    ups = sorted((s for s in estados if str(s.get("entity_id") or "").startswith("update.") and s.get("state") == "on"), key=lambda s: dobrar(_nome_de(s)))
    autos = [s for s in estados if str(s.get("entity_id") or "").startswith("automation.") and s.get("state") == "off"]
    linhas = [{"nome": "Atualizações", "valor": str(len(ups)) if ups else "em dia", "destaque": True}]
    linhas += [{"nome": _corta((s.get("attributes") or {}).get("title") or _nome_de(s)), "valor": _corta((s.get("attributes") or {}).get("latest_version") or "", 20)}
               for s in ups[:4]]
    linhas.append({"nome": "Automações desligadas", "valor": str(len(autos)) if autos else "nenhuma"})
    bk = next((s for s in estados if str(s.get("entity_id") or "").startswith("sensor.backup_last_successful")), None)
    quando = None
    if bk:
        try:
            quando = datetime.datetime.fromisoformat(str(bk.get("state")).replace("Z", "+00:00"))
        except ValueError:
            quando = None
    if quando:
        d = max(0, ((agora or datetime.datetime.now(quando.tzinfo)) - quando).days)
        linhas.append({"nome": "Último backup", "valor": "hoje" if d == 0 else "ontem" if d == 1 else f"há {d} dias"})
    elif bk:
        linhas.append({"nome": "Último backup", "valor": "ainda não houve"})
    return linhas[:MAX_SENSORES]


DINHEIRO = r"-?R\$\s?-?[\d.]+,\d{2}"


def _combustivel(texto):
    """1.72.0: Combustível: o texto da ferramenta combustivel do EconomIA (a pesquisa da ANP), uma linha por combustível: a
    média e o menor preço. Buscando, a linha que diz; sem o formato, nenhuma linha."""
    t = str(texto or "")
    if not t:
        return []
    linhas, prod = [], None
    for l in t.splitlines():
        m = re.match(r"^([^-][^:]{1,40}): média (R\$\s?[\d.,]+) em \d+ posto", l.strip())
        if m:
            prod = {"nome": m.group(1).strip(), "valor": m.group(2)}
            linhas.append(prod)
            continue
        m = re.match(r"^- (R\$\s?[\d.,]+):", l.strip())
        if m and prod and "·" not in prod["valor"]:
            prod["valor"] = f"{prod['valor']} · menor {m.group(1)}"
    if linhas:
        return linhas[:MAX_SENSORES]
    return [_nada("Buscando os preços na ANP")] if "buscando" in dobrar(t) else []


def _saldo(resumo, previsao):
    """1.72.0: Saldo e mês: da linha «Caixa:» do resumo do GerencIA (o saldo de hoje e o mês) e da primeira linha da
    previsao_mes (a previsão de gastos)."""
    linhas = []
    m = re.search(rf"Caixa: saldo de hoje ({DINHEIRO})\. Neste mês: entrou ({DINHEIRO}), saiu ({DINHEIRO}), a receber ({DINHEIRO}), "
                  rf"a pagar ({DINHEIRO})\. Atrasado: ({DINHEIRO})", str(resumo or ""))
    c = lambda ic: {"cartao": {"ic": ic}}  # noqa: E731 (1.73.0: o ícone de cada linha no cartão)
    if m:
        linhas = [{"nome": "Saldo de hoje", "valor": m.group(1), "destaque": True}, {"nome": "Entrou no mês", "valor": m.group(2), **c("entrada")},
                  {"nome": "Saiu no mês", "valor": m.group(3), **c("saida")}, {"nome": "A receber", "valor": m.group(4), **c("entrada")},
                  {"nome": "A pagar", "valor": m.group(5), **c("saida")}]
        if re.sub(r"\D", "", m.group(6)).strip("0"):
            linhas.append({"nome": "Atrasado", "valor": m.group(6), "tom": "atrasado", **c("conta")})
    p = re.search(rf"Previsão de gastos de [^:]+: ({DINHEIRO})", str(previsao or ""))
    if p:
        linhas.append({"nome": "Gastos previstos no mês", "valor": p.group(1), **c("dinheiro")})
    return linhas[:MAX_SENSORES]


def _nada(texto):
    """1.134.2: a linha que só diz que não há nada (Nenhuma promoção agora, Tudo em dia…). A Prévia do quadro com só essas
    linhas mostra o exemplo (a casa inventada), como o quadro sem nenhuma linha (o dono, 1.89.0)."""
    return {"nome": texto, "valor": "", "nada": True}


def so_nada(pagina):
    """1.134.2: a página que só tem as linhas do _nada (para a Prévia trocar pelo exemplo)."""
    ls = (pagina or {}).get("linhas") or []
    return bool(ls) and not (pagina or {}).get("placar") and all(isinstance(l, dict) and l.get("nada") for l in ls)


def nao_respondeu(nomes):
    """1.170.1: «O GerencIA não respondeu agora»; «CronologIA e GerencIA não responderam agora» (o porques dos indicadores)."""
    return f"O {nomes[0]} não respondeu agora" if len(nomes) == 1 else f"{indicadores.juntar(nomes)} não responderam agora"


def _cortou(v, atrasadas=False):
    """1.170.1: o app diz que tem mais linhas do que mandou (um de antes manda só as 8 primeiras). As notas por lançar e as
    novidades do InventarIA não contam: vão no outros. atrasadas: só se pode haver uma atrasada entre as que não vieram; elas
    vêm na frente, então a última que veio é uma."""
    ls = [l for l in v.get("linhas") or [] if isinstance(l, dict) and not (v.get("outros") and l.get("tipo") in ("nota", "novidade", "recall"))]
    falta = (v.get("total") or 0) - (v.get("outros") or 0) - len(ls)
    return falta > 0 and (not atrasadas or bool(ls) and ls[-1].get("tom") == "atrasado")


def _com_mais(linhas):
    """1.170.2: até MAX_SENSORES linhas; com mais, a última diz quantas ficaram de fora."""
    falta = len(linhas) - MAX_SENSORES
    return linhas[:MAX_SENSORES - 1] + [{"nome": f"E mais {falta + 1}", "valor": ""}] if falta > 0 else linhas


def _do_app(app, apps, filtro=None, vazio="Tudo em dia", pelo_total=False):
    """1.68.0: o quadro pronto de um app: as linhas da ferramenta agora dele ({linhas: [{texto, detalhe?, tom?}], total});
    nada para agora, «Tudo em dia»; o app fora (não ligado no CorrerIA ou sem resposta), nenhuma linha. 1.72.0: filtro, só
    as linhas de um tipo (FILTRO), e vazio, o que diz sem nenhuma. 1.159.1: pelo_total, o «E mais» conta pelo total do app,
    menos os outros (o que ele diz que não é deste quadro)."""
    v = (apps or {}).get(app)
    if not isinstance(v, dict):
        return []
    todas = [l for l in v.get("linhas") or [] if isinstance(l, dict) and l.get("texto") and (not filtro or filtro(l))]
    # 1.73.0: o tipo da linha (remédio, conta, série…) vira o ícone dela no cartão
    linhas = [{"nome": l["texto"], "valor": l.get("detalhe") or "", **({"tom": l["tom"]} if l.get("tom") else {}),
               **({"cartao": {"ic": l["tipo"]}} if l.get("tipo") in IC_TIPO else {})} for l in todas][:MAX_SENSORES]
    total = (v.get("total") or 0) - (v.get("outros") or 0 if filtro else 0) if pelo_total or not filtro else len(todas)
    falta = total - len(linhas)
    if falta > 0 and len(linhas) == MAX_SENSORES:
        linhas[-1] = {"nome": f"E mais {falta + 1}", "valor": ""}
    elif falta > 0 and pelo_total and linhas:  # um recall na frente tirou o lugar da última
        linhas.append({"nome": f"E mais {falta}", "valor": ""})
    # 1.170.1: «Nenhuma garantia vencendo» só com todas as linhas do app na mão (as atrasadas vêm na frente: sem nenhuma, não há)
    if filtro and falta <= 0 and _cortou(v, atrasadas=filtro({"tom": "atrasado"})):
        onde = f"veja no {v.get('nome') or 'app'}"
        if linhas:  # um app de antes manda 8 de 13: com três manutenções entre elas, o quadro parecia completo
            linhas = linhas[:MAX_SENSORES - 1] + [{"nome": f"Pode haver mais: {onde}", "valor": ""}]
        vazio = f"São muitos itens: {onde}"
    return linhas or [_nada(vazio)]


# ---------------------------------------------------------------- 1.77.0: os quadros prontos novos

def _desde(s, agora=None):
    """Há quanto tempo o estado mudou: «agora», «há 5 min», «há 2 h»."""
    try:
        t = datetime.datetime.fromisoformat(str(s.get("last_changed") or "").replace("Z", "+00:00"))
    except ValueError:
        return ""
    agora = agora or datetime.datetime.now(t.tzinfo)
    m = int((agora - t).total_seconds() // 60)
    return "agora" if m < 1 else f"há {m} min" if m < 60 else f"há {m // 60} h"


def _presenca(estados, mapa):
    """Quem está em casa: cada pessoa (person.*), em casa, fora ou o lugar (a zona) onde está."""
    gente = sorted((s for s in estados if str(s.get("entity_id") or "").startswith("person.")), key=lambda s: dobrar(_nome_de(s)))
    if not gente:
        return []
    onde = lambda st: "em casa" if st == "home" else "fora" if st == "not_home" else "sem notícia" if st in ("unknown", "unavailable", "", None) else str(st)  # noqa: E731
    em = sum(1 for s in gente if s.get("state") == "home")
    return [{"nome": "Em casa", "valor": f"{em} de {len(gente)}", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": onde(s.get("state")), **({"tom": "hoje"} if s.get("state") == "home" else {})} for s in gente[:MAX_SENSORES - 1]]


MOVE = ("motion", "occupancy", "presence")


def _movimento(estados, mapa, agora=None):
    """Movimento agora: os sensores de movimento, ocupação e presença ligados, com o cômodo e desde quando."""
    sens = [s for s in estados if str(s.get("entity_id") or "").startswith("binary_sensor.") and (s.get("attributes") or {}).get("device_class") in MOVE]
    if not sens:
        return []
    on = sorted((s for s in sens if s.get("state") == "on"), key=lambda s: (dobrar(mapa.get(s["entity_id"]) or "~"), dobrar(_nome_de(s))))
    return [{"nome": "Com movimento", "valor": f"{len(on)} de {len(sens)}" if on else "nenhum", "destaque": True}] + \
        [{"nome": mapa.get(s["entity_id"]) or _nome_de(s), "valor": _desde(s, agora) or "agora"} for s in on[:MAX_SENSORES - 1]]


def _ligados(estados, mapa):
    """Ligados agora: as tomadas e os interruptores (switch) e os ventiladores (fan) ligados, com o cômodo."""
    tudo = [s for s in estados if str(s.get("entity_id") or "").split(".")[0] in ("switch", "fan")]
    if not tudo:
        return []
    on = sorted((s for s in tudo if s.get("state") == "on"), key=lambda s: (dobrar(mapa.get(s["entity_id"]) or "~"), dobrar(_nome_de(s))))
    return [{"nome": "Ligados", "valor": f"{len(on)} de {len(tudo)}" if on else "nenhum", "destaque": True}] + \
        [{"nome": _nome_de(s), "valor": mapa.get(s["entity_id"]) or "ligado"} for s in on[:MAX_SENSORES - 1]]


ASPIRA = {"cleaning": "limpando", "docked": "na base", "returning": "voltando para a base", "idle": "parado", "paused": "pausado",
          "error": "com erro", "unavailable": "sem resposta"}


def _aspirador(estados, mapa):
    """Aspirador: o que cada robô (vacuum.*) está fazendo e a bateria."""
    out = []
    for s in sorted((s for s in estados if str(s.get("entity_id") or "").startswith("vacuum.")), key=lambda s: dobrar(_nome_de(s))):
        b = _num((s.get("attributes") or {}).get("battery_level"))
        st = str(s.get("state") or "")
        out.append({"nome": _nome_de(s), "valor": ASPIRA.get(st, st) + (f" · bateria {int(b)}%" if b is not None else ""),
                    **({"tom": "atrasado"} if st == "error" else {}), **({"n": round(b, 1)} if b is not None else {})})
    return out[:MAX_SENSORES]


def _despertadores(estados, mapa, agora=None):
    """Despertadores: o próximo alarme do celular de cada pessoa (o sensor next_alarm do app do Home Assistant, achado pelo
    rastreador da pessoa: device_tracker.x e sensor.x_next_alarm). O nome do aparelho nunca aparece: sem a pessoa, fica de fora."""
    por_id = {s.get("entity_id"): s for s in estados}
    agora = agora or datetime.datetime.now().astimezone()
    achados = []
    for p in (s for s in estados if str(s.get("entity_id") or "").startswith("person.")):
        for t in (p.get("attributes") or {}).get("device_trackers") or []:
            s = por_id.get(f"sensor.{str(t).split('.', 1)[-1]}_next_alarm")
            try:
                dt = datetime.datetime.fromisoformat(str((s or {}).get("state") or "").replace("Z", "+00:00")).astimezone(agora.tzinfo)
            except ValueError:
                continue
            if dt >= agora - datetime.timedelta(minutes=1):
                achados.append((dt, _nome_de(p)))
                break
    def quando(dt):
        d = (dt.date() - agora.date()).days
        dia = "hoje" if d == 0 else "amanhã" if d == 1 else DIAS_CURTOS[dt.weekday()].lower() if d < 7 else dt.strftime("%d/%m")
        return f"{dia} {dt:%H:%M}"
    return [{"nome": n, "valor": quando(dt)} for dt, n in sorted(achados)][:MAX_SENSORES]


def _energia_hoje(dados):
    """Energia de hoje: o que cada medidor de energia gastou no dia, com o do dia anterior (o server.py lê o histórico: a lista
    [{nome, hoje, antes, un}], do maior para o menor)."""
    if not isinstance(dados, list) or not dados:
        return []
    return [{"nome": d["nome"], "valor": f"{_br(d['hoje'], 1)} {d['un']}" + (f" · ontem {_br(d['antes'], 1)}" if d.get("antes") is not None else ""),
             "n": round(d["hoje"], 2), **({"ref": round(d["antes"], 2)} if isinstance(d.get("antes"), (int, float)) else {})}  # 1.135.0: a marca de ontem
            for d in dados if isinstance(d, dict) and d.get("nome") and isinstance(d.get("hoje"), (int, float))][:MAX_SENSORES]


def _json_de(texto):
    try:
        v = json.loads(texto) if isinstance(texto, str) else texto
    except ValueError:
        return None
    return v if isinstance(v, dict) else None


def _reais(v):
    n = _num(v)
    if n is None:
        return ""
    inteiro, _, cent = f"{abs(n):,.2f}".partition(".")
    return ("-" if n < 0 else "") + "R$ " + inteiro.replace(",", ".") + "," + cent


def _dia_curto(ymd, hoje=None):
    try:
        d = datetime.date.fromisoformat(str(ymd)[:10])
    except ValueError:
        return ""
    hoje = hoje or datetime.date.today()
    k = (d - hoje).days
    return "hoje" if k == 0 else "amanhã" if k == 1 else f"{DIAS_CURTOS[d.weekday()].lower()} {d:%d/%m}" if 0 < k < 7 else f"{d:%d/%m}"


def _aniversarios(texto, hoje=None):
    """Aniversários: os eventos da agenda da CronologIA dos próximos 7 dias com «aniversário» (o cronologia_agenda, em JSON)."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("eventos"), list):
        return []
    evs = [e for e in d["eventos"] if isinstance(e, dict) and e.get("titulo")]
    if not evs:
        return [_nada("Nenhum aniversário nesta semana")]
    return _com_mais([{"nome": str(e["titulo"]), "valor": _dia_curto(e.get("data"), hoje), **({"tom": "hoje"} if _dia_curto(e.get("data"), hoje) == "hoje" else {}),
             "cartao": {"ic": "evento"}} for e in evs])


def _faturas(texto, hoje=None):
    """Faturas do cartão: as contas a pagar do GerencIA (o gerencia_contas_a_pagar, em JSON) que são fatura, sem as pagas."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("contas"), list):
        return []
    fs = [c for c in d["contas"] if isinstance(c, dict) and c.get("tipo") == "fatura" and c.get("situacao") != "paga"]
    if not fs:
        return [_nada("Nenhuma fatura a pagar")]
    return _com_mais([{"nome": str(c.get("descricao") or "Fatura"), "valor": f"{_reais(c.get('valor'))} · " + ("atrasada" if c.get("situacao") == "atrasada" else f"vence {_dia_curto(c.get('vencimento'), hoje)}"),
             **({"tom": "atrasado"} if c.get("situacao") == "atrasada" else {}), "cartao": {"ic": "fatura"}} for c in fs])


def _contas_hoje(texto, hoje=None):
    """1.117.0: Contas de hoje e amanhã: as contas a pagar do GerencIA (o gerencia_contas_a_pagar, em JSON, a mesma leitura das
    Faturas do cartão) atrasadas ou que vencem até amanhã, sem as pagas: as atrasadas primeiro, depois pelo vencimento."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("contas"), list):
        return []
    if hoje is None:
        try:
            hoje = datetime.date.fromisoformat(str(d.get("hoje"))[:10])
        except ValueError:
            hoje = datetime.date.today()

    def venc(c):
        try:
            return datetime.date.fromisoformat(str(c.get("vencimento"))[:10])
        except ValueError:
            return None
    cs = [c for c in d["contas"] if isinstance(c, dict) and c.get("situacao") != "paga"
          and (c.get("situacao") == "atrasada" or (venc(c) is not None and venc(c) <= hoje + datetime.timedelta(days=1)))]
    if not cs:
        return [_nada("Nenhuma conta para hoje ou amanhã")]
    cs.sort(key=lambda c: (c.get("situacao") != "atrasada", venc(c) or hoje))

    def linha(c):
        atrasada = c.get("situacao") == "atrasada" or (venc(c) or hoje) < hoje
        quando = "atrasada" if atrasada else "vence hoje" if venc(c) == hoje else "vence amanhã"
        tom = {"tom": "atrasado"} if atrasada else {"tom": "hoje"} if venc(c) == hoje else {}
        return {"nome": str(c.get("descricao") or "Conta"), "valor": f"{_reais(c.get('valor'))} · {quando}", **tom,
                "cartao": {"ic": "fatura" if c.get("tipo") == "fatura" else "conta"}}
    return _com_mais([linha(c) for c in cs])


HORAS_RE = re.compile(r"^Horas de [^:]+: ([\d.,]+) h em (\d+) de (\d+) dias úteis(?:, ([\d.,]+) h por dia útil)?\.$")
PREVISAO_RE = re.compile(r"^Previsão do mês: ([\d.,]+) h \([^)]*\), (R\$ [\d.,]+) no salário [^(]+?(?: \(entra em (\d{2}/\d{2})/\d{4}\))?\.$")


def _horas(texto):
    """1.117.0: Horas do mês: o Salário por hora do GerencIA 1.150.0 (o gerencia_horas, em texto): as horas lançadas no mês, os
    dias úteis, a média por dia útil, a previsão do mês e o que vai no salário. Com o Salário por hora desligado lá, sem página."""
    if not isinstance(texto, str) or "está desligado" in texto:
        return []
    out = []
    for linha in texto.splitlines():
        m = HORAS_RE.match(linha.strip())
        if m:
            out += [{"nome": "Horas lançadas", "valor": f"{m.group(1)} h", "destaque": True},
                    {"nome": "Dias úteis", "valor": f"{m.group(2)} de {m.group(3)}"}]
            out += [{"nome": "Por dia útil", "valor": f"{m.group(4)} h"}] if m.group(4) else []
            continue
        m = PREVISAO_RE.match(linha.strip())
        if m:
            out += [{"nome": "Previsão do mês", "valor": f"{m.group(1)} h"},
                    {"nome": "No salário", "valor": m.group(2) + (f" · entra {m.group(3)}" if m.group(3) else "")}]
    return out


def _investimentos(texto):
    """Investimentos: o patrimônio e o valor de hoje de cada investimento seu (o gerencia_investimentos, em JSON), do maior."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("investimentos"), list):
        return []
    pat = d.get("patrimonio") if isinstance(d.get("patrimonio"), dict) else {}
    meus = sorted((i for i in d["investimentos"] if isinstance(i, dict) and i.get("de_quem", "meu") == "meu" and _num(i.get("valor_hoje")) is not None),
                  key=lambda i: -_num(i["valor_hoje"]))
    linhas = [{"nome": "Patrimônio", "valor": _reais(pat.get("patrimonio")), "destaque": True}] if _num(pat.get("patrimonio")) is not None else []
    linhas += [{"nome": str(i.get("nome") or "Investimento"), "valor": _reais(i["valor_hoje"]), "n": round(_num(i["valor_hoje"]), 2)} for i in meus]
    return _com_mais(linhas) or [_nada("Nenhum investimento")]


# 1.170.1: o nome vai até os dois-pontos de antes da lista ou do preço («Pilhas AA: em cartela: sem preço na última busca» era cortado
# em «Pilhas AA»); o preço, até os centavos (com «, visto em 21/12» depois, saía «R$ 4,89,»)
LISTA_RE = re.compile(r"^- (?:(\d+) × )?(?:(.+): (?=em |sem lista\b|mais barato no |sem preço)|([^:]+):)(.*)$")
BARATO_RE = re.compile(r"mais barato no (.+?), (R\$ \d[\d.]*(?:,\d\d)?)")


def _lista_compras(texto):
    """Lista de compras: os itens da lista do EconomIA (o economia_lista, em texto: «- 2 × Arroz: …; mais barato no Loja, R$ 5,49»)."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    if "está vazia" in texto:
        return [_nada("A lista está vazia")]
    out = []
    for linha in texto.splitlines():
        m = LISTA_RE.match(linha.strip())
        if not m:
            continue
        b = BARATO_RE.search(m.group(4))
        out.append({"nome": (f"{m.group(1)} × " if m.group(1) else "") + (m.group(2) or m.group(3)).strip(), "valor": f"{b.group(2)} · {b.group(1).strip()}" if b else "",  # 1.135.0: o preço primeiro
                    "cartao": {"ic": "compras"}})
    return _com_mais(out)


def _continuar(texto):
    """Continuar assistindo: as séries em andamento do OdisseIA (o odisseia_resumo, em texto: depois de «Séries em andamento:»,
    «- id | Nome (ano) · série · … · parou em T1E3 · faltam 5»)."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    out, dentro = [], False
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha == "Séries em andamento:":
            dentro = True
            continue
        if dentro and not linha.startswith("- "):
            break
        if dentro:
            partes = [p.strip() for p in linha[2:].split(" · ")]
            nome = re.sub(r"\s*\(\d{4}\)$", "", partes[0].split(" | ", 1)[-1])
            onde = " · ".join(p for p in partes[1:] if p.startswith(("parou em", "faltam")))
            out.append({"nome": nome, "valor": onde, "cartao": {"ic": "serie"}})
    return out[:MAX_SENSORES] or [_nada("Nenhuma série em andamento")]


def _metas(texto):
    """1.78.0: Metas: as oportunidades dos benefícios do GerencIA 1.117.0 (o gerencia_metas, em JSON), da mais perto de dar
    para a mais longe: o que ganha e quanto falta (as que já dão, em verde), com a barra do quanto já tem. As sem como saber
    (a conta saiu, sem faturas) ficam de fora."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("metas"), list):
        return []
    ms = sorted((m for m in d["metas"] if isinstance(m, dict) and m.get("ganha") and not m.get("sem_como_saber")),
                key=lambda m: (not m.get("ja"), -(_num(m.get("pct")) or 0)))
    if not ms:
        return [_nada("Nenhuma meta")]

    def falta(m):
        if m.get("ja"):
            return "já dá"
        if m.get("tipo") == "milhas":
            return f"faltam {_br(_num(m.get('falta')) or 0, 0)} qualificáveis"
        if m.get("tipo") == "plano":
            return f"{_reais(m.get('falta'))} a mais por mês"
        return f"faltam {_reais(m.get('falta'))}" + (" por mês" if m.get("por") == "mês" else "")
    return _com_mais([{"nome": str(m["ganha"]) + (f" · {m['programa']}" if m.get("programa") else ""), "valor": falta(m),
             **({"tom": "hoje"} if m.get("ja") else {}), **({"n": round(_num(m.get("pct")) or 0, 1)} if m.get("tipo") != "plano" else {})} for m in ms])


# ---------------------------------------------------------------- 1.79.0: mais quadros prontos (o dono: "Todos")

def _hora_de(iso, agora=None):
    """«hoje 14:03», «amanhã 05:12», «ontem 22:10» ou «12/11 08:00», na hora daqui; "" sem a data."""
    try:
        t = datetime.datetime.fromisoformat(str(iso or "").replace("Z", "+00:00"))
    except ValueError:
        return ""
    agora = agora or datetime.datetime.now().astimezone()
    t = t.astimezone(agora.tzinfo) if t.tzinfo else t
    d = (t.date() - agora.date()).days
    return ("hoje" if d == 0 else "amanhã" if d == 1 else "ontem" if d == -1 else t.strftime("%d/%m")) + f" {t:%H:%M}"


PERIGO = {"smoke": "fumaça", "gas": "gás", "carbon_monoxide": "monóxido", "moisture": "vazamento"}


def _alertas(estados, mapa):
    """Alertas da casa: os sensores de fumaça, gás, monóxido e vazamento (binary_sensor); disparados em vermelho."""
    sens = [s for s in estados if str(s.get("entity_id") or "").startswith("binary_sensor.") and (s.get("attributes") or {}).get("device_class") in PERIGO]
    if not sens:
        return []
    on = [s for s in sens if s.get("state") == "on"]
    if not on:
        return [{"nome": "Tudo certo", "valor": f"{len(sens)} sensor{'es' if len(sens) != 1 else ''}", "destaque": True}]
    return [{"nome": "Alertas", "valor": str(len(on)), "destaque": True, "tom": "atrasado"}] + \
        [{"nome": mapa.get(s["entity_id"]) or _nome_de(s), "valor": PERIGO[s["attributes"]["device_class"]], "tom": "atrasado"} for s in on[:MAX_SENSORES - 1]]


AR_LIM = {"carbon_dioxide": ("CO₂", "ppm", 800, 1200), "pm25": ("PM2,5", "µg/m³", 12, 35)}


def _ar_casa(estados, mapa):
    """Ar da casa: o CO₂ e a poeira fina (PM2,5) de cada sensor, com bom, médio ou ruim (o ruim primeiro, em vermelho)."""
    out = []
    for s in estados:
        dc = (s.get("attributes") or {}).get("device_class")
        v = _num(s.get("state"))
        if not str(s.get("entity_id") or "").startswith("sensor.") or dc not in AR_LIM or v is None:
            continue
        rot, un, bom, medio = AR_LIM[dc]
        nivel = "bom" if v < bom else "médio" if v < medio else "ruim"
        out.append((nivel != "ruim", dobrar(mapa.get(s["entity_id"]) or _nome_de(s)),
                    {"nome": mapa.get(s["entity_id"]) or _nome_de(s), "valor": f"{rot} {_br(v, 0)} {un} · {nivel}", **({"tom": "atrasado"} if nivel == "ruim" else {})}))
    return [x[2] for x in sorted(out, key=lambda x: x[:2])][:MAX_SENSORES]


def _energia_mes(dados):
    """Energia do mês: o consumo do mês até agora de cada medidor (as estatísticas do Home Assistant, que o server.py lê:
    [{nome, mes, un, reais?}]), com os reais pelo preço do kWh do GerencIA."""
    if not isinstance(dados, list) or not dados:
        return []
    return [{"nome": d["nome"], "valor": f"{_br(d['mes'], 0)} {d.get('un') or 'kWh'}" + (f" · {_reais(d['reais'])}" if d.get("reais") else ""),
             "n": round(d["mes"], 1)} for d in dados if isinstance(d, dict) and d.get("nome") and isinstance(d.get("mes"), (int, float))][:MAX_SENSORES]


def _internet(estados, mapa):
    """Internet: o download, o upload e o ping do teste de velocidade do Home Assistant (os sensores com «download», «upload» e
    «ping» no nome)."""
    def acha(palavra, ms):
        for s in estados:
            eid, a = str(s.get("entity_id") or ""), s.get("attributes") or {}
            un = str(a.get("unit_of_measurement") or "")
            if eid.startswith("sensor.") and palavra in dobrar(f"{eid} {a.get('friendly_name') or ''}") and _num(s.get("state")) is not None \
                    and ((un == "ms") if ms else ("bit/s" in un or un.lower() in ("mbps", "kbps", "gbps"))):
                return _num(s["state"]), un
        return None
    linhas = []
    for nome, palavra, ms in (("Download", "download", False), ("Upload", "upload", False), ("Ping", "ping", True)):
        v = acha(palavra, ms)
        if v:
            linhas.append({"nome": nome, "valor": f"{_br(v[0], 0 if ms or v[0] >= 10 else 1)} {v[1]}"})
    return linhas


def _celulares(estados, mapa):
    """Celulares da casa: a bateria do celular de cada pessoa (o sensor battery_level do app do Home Assistant, achado pelo
    rastreador dela, como os Despertadores); carregando, diz; com 20% ou menos e sem carregar, em vermelho."""
    por_id = {s.get("entity_id"): s for s in estados}
    out = []
    for p in sorted((s for s in estados if str(s.get("entity_id") or "").startswith("person.")), key=lambda s: dobrar(_nome_de(s))):
        for t in (p.get("attributes") or {}).get("device_trackers") or []:
            slug = str(t).split(".", 1)[-1]
            b = _num((por_id.get(f"sensor.{slug}_battery_level") or {}).get("state"))
            if b is None:
                continue
            carga = str((por_id.get(f"sensor.{slug}_battery_state") or {}).get("state") or "").lower() in ("charging", "full")
            out.append({"nome": _nome_de(p), "valor": f"{int(b)}%" + (" · carregando" if carga else ""), "n": round(b, 1), "de": 100,
                        **({"tom": "atrasado"} if b <= BATERIA_FRACA and not carga else {})})
            break
    return out[:MAX_SENSORES]


SECA = 25  # a umidade da terra (%) abaixo da qual a planta pede água


def _plantas(estados, mapa):
    """Plantas: os sensores de umidade da terra (sensor moisture); as abaixo de SECA pedem água (primeiro, em vermelho)."""
    sens = [s for s in estados if str(s.get("entity_id") or "").startswith("sensor.") and (s.get("attributes") or {}).get("device_class") == "moisture"
            and _num(s.get("state")) is not None]
    if not sens:
        return []
    secas = [s for s in sens if _num(s["state"]) < SECA]
    linhas = [{"nome": "Pedem água", "valor": f"{len(secas)} de {len(sens)}" if secas else "nenhuma", "destaque": True}]
    for s in sorted(sens, key=lambda s: _num(s["state"])):
        v = _num(s["state"])
        linhas.append({"nome": _nome_de(s), "valor": f"{_br(v, 0)}%" + (" · regar" if v < SECA else ""), "n": round(v, 1), "de": 100,  # 1.135.0
                       **({"tom": "atrasado"} if v < SECA else {})})
    return linhas[:MAX_SENSORES]


def _campainha(estados, mapa, agora=None):
    """Campainha: quando cada uma tocou pela última vez (o event.* de campainha, com a hora no estado; ou um sensor com
    «campainha» ou «doorbell» no nome, pela última vez que ligou)."""
    out = []
    for s in estados:
        eid, a = str(s.get("entity_id") or ""), s.get("attributes") or {}
        nome = dobrar(f"{eid} {a.get('friendly_name') or ''}")
        if eid.startswith("event.") and (a.get("device_class") == "doorbell" or "campainha" in nome or "doorbell" in nome):
            quando = _hora_de(s.get("state"), agora)
        elif eid.startswith("binary_sensor.") and ("campainha" in nome or "doorbell" in nome):
            quando = "tocando agora" if s.get("state") == "on" else _hora_de(s.get("last_changed"), agora)
        else:
            continue
        out.append({"nome": _nome_de(s), "valor": quando or "ainda não tocou"})
    return out[:MAX_SENSORES]


def _sol(estados, mapa, agora=None):
    """Sol de hoje: o próximo nascer e o próximo pôr do sol (o sun.sun do Home Assistant)."""
    s = next((s for s in estados if s.get("entity_id") == "sun.sun"), None)
    if not s:
        return []
    a = s.get("attributes") or {}
    linhas = [{"nome": "Agora", "valor": "de dia" if s.get("state") == "above_horizon" else "de noite", "destaque": True}]
    for nome, k in (("Nasce", "next_rising"), ("Põe", "next_setting")):
        h = _hora_de(a.get(k), agora)
        if h:
            linhas.append({"nome": nome, "valor": h})
    return linhas if len(linhas) > 1 else []


CAMBIO_RE = re.compile(r"^- ([^:]+): R\$ ([\d.,]+)")


def _cambio(texto):
    """Câmbio: as cotações do Banco Central do gerencia_cambio («- Dólar: R$ 5,1234 (28/11)»)."""
    if not isinstance(texto, str):
        return []
    out = []
    for linha in texto.splitlines():
        m = CAMBIO_RE.match(linha.strip())
        if m:
            n = _num(m.group(2).replace(".", "").replace(",", "."))
            out.append({"nome": m.group(1).strip(), "valor": _reais(n) if n is not None else m.group(2)})
    return out[:MAX_SENSORES]


def _milhas(texto):
    """Milhas: os programas de milhas do gerencia_beneficios (a parte «Milhas (programa | de quem | saldo | nível | vencem |
    trocas que já dão)»): o saldo e o que vence."""
    if not isinstance(texto, str):
        return []
    out, dentro = [], False
    for linha in texto.splitlines():
        linha = linha.strip()
        if linha.startswith("Milhas ("):
            dentro = True
            continue
        if dentro and (not linha or "|" not in linha):
            break
        if dentro:
            p = [x.strip() for x in linha.split("|")]
            if len(p) < 5:
                continue
            vence = re.sub(r"(\d{4})-(\d{2})-(\d{2})", lambda m: f"{m.group(3)}/{m.group(2)}", p[4])
            out.append({"nome": p[0] + (f" · {p[1]}" if p[1] not in ("", "-") else ""), "valor": f"{p[2]} milhas" + (f" · vencem {vence}" if vence not in ("", "-") else "")})
    return _com_mais(out)


def _a_venda(texto):
    """À venda: os itens anunciados do inventario_vendas (em JSON), com o preço pedido."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("a_venda"), list):
        return []
    its = [i for i in d["a_venda"] if isinstance(i, dict) and i.get("nome")]
    if not its:
        return [_nada("Nada à venda agora")]
    linhas = [{"nome": "À venda", "valor": f"{d.get('total_a_venda') or len(its)}" + (f" · {_reais(d['soma_pedida'])}" if _num(d.get("soma_pedida")) else ""), "destaque": True}]
    linhas += [{"nome": str(i["nome"]), "valor": _reais(i["preco_pedido"]) if _num(i.get("preco_pedido")) else "sem preço"} for i in its]
    return _com_mais(linhas)


def _quero_ver(texto):
    """Quero ver: os filmes e as séries em Quero ver no OdisseIA (o odisseia_buscar, em texto: «- id | Nome (ano) · filme · …»)."""
    if not isinstance(texto, str):
        return []
    out = []
    for linha in texto.splitlines():
        linha = linha.strip()
        if not linha.startswith("- ") or " | " not in linha:
            continue
        partes = [p.strip() for p in linha[2:].split(" | ", 1)[1].split(" · ")]
        if len(partes) < 2 or partes[1] not in ("filme", "série"):
            continue
        m = re.match(r"^(.*?)\s*\((\d{4})\)$", partes[0])
        out.append({"nome": m.group(1) if m else partes[0], "valor": partes[1] + (f" · {m.group(2)}" if m else ""), "cartao": {"ic": "filme" if partes[1] == "filme" else "serie"}})
    return out[:MAX_SENSORES] or ([_nada("Nada em Quero ver")] if texto.strip() else [])


def _amanha(texto, hoje=None):
    """Compromissos de amanhã: os eventos de amanhã da agenda da CronologIA (o cronologia_agenda, em JSON), pela hora."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("eventos"), list):
        return []
    amanha = ((hoje or datetime.date.today()) + datetime.timedelta(days=1)).isoformat()
    evs = sorted((e for e in d["eventos"] if isinstance(e, dict) and e.get("titulo") and str(e.get("data") or "") == amanha),
                 key=lambda e: (not e.get("dia_todo"), str(e.get("inicio") or "")))
    if not evs:
        return [_nada("Nada marcado para amanhã")]
    return _com_mais([{"nome": str(e["titulo"]), "valor": "dia todo" if e.get("dia_todo") else str(e.get("inicio") or ""), "cartao": {"ic": "evento"}} for e in evs])


def _gastos_mes(texto):
    """Gastos do mês: as categorias do gerencia_gastos_mes (GerencIA 1.118.0, em JSON), do maior, com a barra."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("categorias"), list):
        return []
    cats = [c for c in d["categorias"] if isinstance(c, dict) and c.get("nome") and _num(c.get("valor")) is not None]
    if not cats:
        return [_nada("Nenhum gasto no mês")]
    linhas = [{"nome": "Total", "valor": _reais(d.get("total")), "destaque": True}] if _num(d.get("total")) is not None else []
    return _com_mais(linhas + [{"nome": str(c["nome"]), "valor": _reais(c["valor"]), "n": round(_num(c["valor"]), 2)} for c in cats])


def _assinaturas(texto):
    """Assinaturas: o gerencia_assinaturas (GerencIA 1.118.0, em JSON): o total por mês e cada serviço, da mais cara."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("assinaturas"), list):
        return []
    its = [a for a in d["assinaturas"] if isinstance(a, dict) and a.get("nome") and _num(a.get("valor_mes")) is not None]
    if not its:
        return [_nada("Nenhuma assinatura")]
    linhas = [{"nome": "Por mês", "valor": _reais(d.get("total_mes")), "destaque": True}] if _num(d.get("total_mes")) is not None else []
    return _com_mais(linhas + [{"nome": str(a["nome"]) + (f" · {a['plano']}" if a.get("plano") else ""), "valor": _reais(a["valor_mes"]) + (f" · dia {a['dia']}" if a.get("dia") else ""),
                       "n": round(_num(a["valor_mes"]), 2)} for a in its])


def _promocoes(texto):
    """Promoções: o economia_promocoes (EconomIA 1.76.0, em JSON): os itens da lista em oferta agora, o preço e a loja."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("itens"), list):
        return []
    its = [i for i in d["itens"] if isinstance(i, dict) and i.get("produto") and _num(i.get("preco")) is not None]
    if not its:
        return [_nada("Nenhuma promoção agora")]
    def era(i):  # 1.135.0: o preço de antes e quanto caiu
        p, a = _num(i.get("preco")), _num(i.get("preco_normal"))
        return f"era {_reais(a)}" + (f" (−{round((1 - p / a) * 100)}%)" if a and a > p else "") if a else ""
    return _com_mais([{"nome": str(i["produto"]), "valor": " · ".join(x for x in (_reais(i["preco"]), str(i.get("loja") or "").strip(), era(i)) if x),
             "cartao": {"ic": "compras"}} for i in its])


def _por_pessoa(texto):
    """Quem faz o quê: o resolvia_por_pessoa (ResolvIA 2.122.0, em JSON): as tarefas abertas de cada pessoa e as da casa."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("pessoas"), list):
        return []
    def linha(nome, p):
        at = int(_num(p.get("atrasadas")) or 0)
        n = int(_num(p.get("pendentes")) or 0)
        return {"nome": nome, "valor": f"{n} pendente{'s' if n != 1 else ''}" + (f" · {at} atrasada{'s' if at != 1 else ''}" if at else ""), "n": n,
                **({"tom": "atrasado"} if at else {})}
    out = [linha(str(p["nome"]), p) for p in d["pessoas"] if isinstance(p, dict) and p.get("nome")]
    if isinstance(d.get("da_casa"), dict) and _num(d["da_casa"].get("pendentes")):
        out.append(linha("Da casa", d["da_casa"]))
    return _com_mais(out) or [_nada("Nenhuma tarefa aberta")]


def _lembretes(texto):
    """Lembretes de hoje: o memoria_lembretes_hoje (MemorIA 1.71.0, em JSON): o que abre hoje, pela hora; o que já passou, por último."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("hoje"), list):
        return []
    its = sorted((x for x in d["hoje"] if isinstance(x, dict) and x.get("bloco")), key=lambda x: (bool(x.get("passou")), str(x.get("hora") or "")))
    if not its:
        return [_nada("Nada abre hoje")]
    return _com_mais([{"nome": str(x["bloco"]) + (f" · {x['titulo']}" if x.get("titulo") else ""), "valor": str(x.get("hora") or "") + (" · passou" if x.get("passou") else ""),
             "cartao": {"ic": "bloco"}} for x in its])


# 1.81.0 (o dono, à revisão dos quadros que ainda cabem: "Todos")
def fontes_solar(prefs):
    """Da Energia do Home Assistant (energy/get_prefs): ([geração solar], [o que veio da rede], [o que foi para a rede]), os
    medidores de cada um. A rede antiga tem flow_from/flow_to; a nova, stat_energy_from/stat_energy_to na própria fonte."""
    sol, de, para = [], [], []
    for s in (prefs or {}).get("energy_sources") or []:
        if not isinstance(s, dict):
            continue
        if s.get("type") == "solar" and s.get("stat_energy_from"):
            sol.append(s["stat_energy_from"])
        elif s.get("type") == "grid":
            de += [f["stat_energy_from"] for f in s.get("flow_from") or [] if isinstance(f, dict) and f.get("stat_energy_from")]
            para += [f["stat_energy_to"] for f in s.get("flow_to") or [] if isinstance(f, dict) and f.get("stat_energy_to")]
            de += [s["stat_energy_from"]] if s.get("stat_energy_from") else []
            para += [s["stat_energy_to"]] if s.get("stat_energy_to") else []
    return sol, de, para


def _solar(d):
    """Energia solar: {gerado, para_rede?, da_rede?, un} de hoje (o server.py soma o change de cada medidor no dia)."""
    if not isinstance(d, dict) or _num(d.get("gerado")) is None:
        return []
    un, g, pr, dr = d.get("un") or "kWh", _num(d["gerado"]), _num(d.get("para_rede")), _num(d.get("da_rede"))
    out = [{"nome": "Gerado hoje", "valor": f"{_br(g, 1)} {un}", "destaque": True}]
    if pr is not None:
        out += [{"nome": "Usado do sol", "valor": f"{_br(max(0.0, g - pr), 1)} {un}", "n": round(max(0.0, g - pr), 2)},
                {"nome": "Foi para a rede", "valor": f"{_br(pr, 1)} {un}", "n": round(pr, 2)}]
    if dr is not None:
        out.append({"nome": "Veio da rede", "valor": f"{_br(dr, 1)} {un}", "n": round(dr, 2)})
    return out


def _rondas(d):
    """Rondas para fazer: as atrasadas ([{ronda, nome, onde, dias, prazo}], as do aviso das rondas); a nunca feita primeiro."""
    if not isinstance(d, list):
        return []
    its = sorted((x for x in d if isinstance(x, dict) and x.get("nome")), key=lambda x: -(x["dias"] if isinstance(x.get("dias"), int) else 10 ** 6))
    if not its:
        return [_nada("Nenhuma ronda atrasada")]

    def quando(x):
        n = x.get("dias")
        return "nunca feita" if not isinstance(n, int) else f"há {n} dia{'s' if n != 1 else ''}"
    return _com_mais([{"nome": str(x["nome"]) + (f" · {x['onde']}" if x.get("onde") else ""), "valor": quando(x), "tom": "atrasado", "cartao": {"ic": "tarefa"}}
            for x in its])


def _sem_estes(nomes):
    """1.170.2: a linha de quem não respondeu nos quadros dos números da casa (indicadores.mudos), ou nenhuma."""
    return [_nada(nao_respondeu(nomes))] if nomes else []


def _saude(d):
    """1.124.0: Saúde da casa: a nota (0 a 100) em destaque e os números ruins de agora (o indicadores.saude do CorrerIA)."""
    if not isinstance(d, dict):
        return []
    aviso = _sem_estes(d.get("mudos"))  # 1.170.2: com quatro apps fechados, dizia «100 de 100» e «Nada pede atenção agora»
    if not isinstance(d.get("nota"), int):
        return aviso
    out = [{"nome": "Nota da casa", "valor": f"{d['nota']} de 100", "destaque": True}, *aviso]
    out += [{"nome": f"{x.get('titulo')} · {x.get('nome')}", "valor": str(x.get("valor") or ""), "tom": "atrasado", "cartao": {"ic": "aviso"}}
            for x in d.get("linhas") or [] if isinstance(x, dict)][:MAX_SENSORES - len(out)]
    return out if len(out) > 1 else out + [_nada("Nada pede atenção agora")]


# ---------- 1.125.0 (o dono: «Já está na fila… de novos templates de quadros?»): os quadros dos números de cada app (o
# indicadores, a mesma leitura guardada dos Gráficos da casa, em apps["correria:casa"]) e os de duas ferramentas novas
def _casa_apps(t):
    return [a for a in (t or {}).get("apps") or [] if isinstance(a, dict)] if isinstance(t, dict) else None


def _piorou(t):
    """O que piorou no mês: cada número que piorou do penúltimo para o último mês fechado, antes → agora."""
    aps = _casa_apps(t)
    if aps is None:
        return []
    g = indicadores.piorou(aps)
    out = [{"nome": f"{x['titulo']} · {x['nome']}", "valor": f"{x['antes']} → {x['agora']}", "tom": "atrasado", "cartao": {"ic": "aviso"}}
           for x in (g or {}).get("linhas") or []]
    return _com_mais(_sem_estes(indicadores.mudos(t, "o_que_piorou")) + out) or [_nada("Nada piorou no último mês")]


def _acaba(t):
    """O que acaba em 14 dias: os consumíveis, a reposição, as garantias e o caixa negativo de todos os apps."""
    aps = _casa_apps(t)
    if aps is None:
        return []
    g = indicadores.acaba(aps)
    out = [{"nome": f"{x['titulo']} · {x['nome']}", "valor": " · ".join(v for v in (x.get("valor"), x.get("detalhe")) if v)[:60],
            **({"tom": "atrasado"} if x.get("sinal") == "ruim" else {}), "cartao": {"ic": "repor"}} for x in (g or {}).get("linhas") or []]
    return _com_mais(_sem_estes(indicadores.mudos(t, "acaba_14_dias")) + out) or [_nada("Nada acaba nos próximos 14 dias")]


def _orcamento(t):
    """Orçamento × realizado (GerencIA): o gasto do mês de cada categoria contra a média dos 3 meses fechados (as barras)."""
    aps = _casa_apps(t)
    if aps is None:
        return []
    g = indicadores.orcamento(aps)
    if not g:
        return _sem_estes(indicadores.mudos(t, "orcamento_realizado")) or [_nada("Sem os gastos dos meses no GerencIA")]
    return _com_mais([{"nome": x["titulo"], "valor": f"{x['texto_realizado']} de {x['texto_orcamento']}", "n": x["realizado"],
             **({"tom": "atrasado"} if x.get("acima") else {})} for x in g["linhas"]])


def _itens(t, app, ids, nada):
    """As linhas dos números de um app (na ordem de ids); o ruim, em vermelho."""
    aps = _casa_apps(t)
    if aps is None:
        return []
    a = next((x for x in aps if x.get("app") == app), None)
    if not a:
        return []
    por = {x["id"]: x for x in a.get("itens") or [] if isinstance(x, dict) and x.get("id")}
    out = [{"nome": por[i]["titulo"], "valor": indicadores._fmt(por[i].get("valor"), por[i].get("unidade") or ""),
            **({"tom": "atrasado"} if por[i].get("sinal") == "ruim" else {})} for i in ids if i in por]
    return out if any(l.get("tom") for l in out) else out + [_nada(nada)] if out else []


def _pendencias(t):
    return _itens(t, "resolvia", ("atrasados", "vencem_hoje", "paradas_30d", "pendentes"), "Nada atrasado")


def _paradas_mem(t):
    return _itens(t, "memoria", ("dias_sem_escrever", "blocos_parados_60d", "checklists_abertos_30d", "abrem_sem_escrita"), "As anotações estão em dia")


def _puladas(texto):
    """Mais puladas e esquecidas: o cronologia_rotinas_esquecidas (JSON; sem nenhuma, a frase)."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    d = _json_de(texto)
    if not isinstance(d, dict):
        return [_nada("Nenhuma rotina esquecida")]
    out = [{"nome": str(x.get("nome") or ""), "valor": f"pulada {x.get('puladas')} de {x.get('vezes')}" if x.get("vezes") else str(x.get("taxa") or ""),
            "tom": "atrasado", "cartao": {"ic": "rotina"}} for x in d.get("mais_puladas") or [] if isinstance(x, dict)]
    out += [{"nome": str(x.get("nome") or ""), "valor": str(x.get("atraso") or x.get("ultima_vez") or "")[:40], "cartao": {"ic": "rotina"}}
            for x in d.get("esquecidas") or [] if isinstance(x, dict)]
    return _com_mais(out) or [_nada("Nenhuma rotina esquecida")]


def _novidades_jogos(texto):
    """Novidades dos jogos: o odisseia_novidades (em texto): o jogo e a novidade, as novas primeiro."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    jogo, novas, velhas = "", [], []
    for linha in texto.splitlines():
        if linha.startswith("- "):
            jogo = linha[2:].split(" (")[0].strip()
        elif linha.startswith("  · ") and jogo:
            s = linha[4:]
            nova = s.startswith("[nova] ")
            cab, _, resto = s.removeprefix("[nova] ").partition(": ")
            titulo = resto.split(" (fonte:")[0].split(". ")[0].strip()
            (novas if nova else velhas).append({"nome": f"{jogo} · {titulo}"[:80], "valor": ("Nova · " if nova else "") + cab.strip()[:40],
                                               "cartao": {"ic": "jogo"}})
    return _com_mais(novas + velhas) or [_nada("Nada novo dos jogos")]


# ---------- 1.128.0: os quatro novos (os textos das ferramentas como cada app devolve; o bom com o tom «hoje», o verde do
# desenho estado, e o ruim com «atrasado»)
_BRL = r"R\$ ?[\d.]+,\d{2}"


def _brl_n(s):
    """«R$ 1.234,56» → 1234.56."""
    try:
        return float(str(s).replace("R$", "").replace(" ", "").replace(".", "").replace(",", "."))
    except ValueError:
        return None


TOTAL_MES_RE = re.compile(rf"^Gastos de (.+?): ({_BRL}); de (.+?): ({_BRL})(?:, ([+−])(\d+)%)?\.")
SUBIU_RE = re.compile(rf"^- (.+?): ({_BRL}) \(antes ({_BRL}); \+({_BRL})(?:, \+(\d+)%)?\)$")


def _subiram(texto):
    """Gastos que subiram: o gerencia_comparar_meses (GerencIA 1.96.0, em texto; sem argumentos, este mês contra o anterior,
    os dois até o dia de hoje): o total do mês e as categorias que mais subiram, em vermelho, com quanto a mais."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    ls = texto.splitlines()
    m = TOTAL_MES_RE.match(ls[0])
    if not m:
        return []
    if "Nenhum gasto nos dois" in ls[0]:
        return [_nada("Nenhum gasto nos dois meses")]
    out = [{"nome": "Este mês" + (" até hoje" if "(até o dia" in m[1] else ""), "valor": m[2] + (f" · {m[5]}{m[6]}%" if m[5] else ""),
            "destaque": True}]
    for s in (SUBIU_RE.match(x) for x in ls[1:]):
        if s and len(out) < MAX_SENSORES:
            out.append({"nome": s[1], "valor": f"+{s[4]}" + (f" · +{s[5]}%" if s[5] else "") + f" · antes {s[3]}", "tom": "atrasado",
                        "n": round(_brl_n(s[4]) or 0, 2)})
    return out if len(out) > 1 else out + [_nada("Nenhuma categoria subiu")]


PRECOS_RE = re.compile(r"^(\d+) ite(?:m|ns) da lista com histórico de preços; (\d+) abaixo da média hoje")
PRECO_RE = re.compile(rf"^- (.+?): ({_BRL})(?: \((.+?)\))?, (?:na média|(\d+)% (abaixo|acima) da média) de \d+ dias? \(")


def _precos(texto):
    """Preço subiu ou caiu: o economia_historico_precos sem produto (EconomIA 1.58.0, em texto): os itens da lista com o preço
    de hoje contra a média dos dias guardados. Os que mais caíram (verde) e os que mais subiram (vermelho), depois os na média."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    if texto.startswith("Ainda não há"):
        return [{"nome": "Ainda juntando os preços", "valor": "o EconomIA guarda o menor preço a cada busca"}]
    caiu, subiu, igual = [], [], []
    for m in (PRECO_RE.match(x) for x in texto.splitlines()):
        if not m:
            continue
        loja = f" · {m[3]}" if m[3] else ""
        if m[5]:
            (caiu if m[5] == "abaixo" else subiu).append({"nome": m[1], "valor": f"{m[2]} · {m[4]}% {m[5]} da média{loja}",
                                                          "tom": "hoje" if m[5] == "abaixo" else "atrasado", "cartao": {"ic": "compras"}})
        else:
            igual.append({"nome": m[1], "valor": f"{m[2]} · na média{loja}", "cartao": {"ic": "compras"}})
    if not caiu + subiu + igual:
        return []
    c = PRECOS_RE.match(texto)
    total, abaixo = (int(c[1]), int(c[2])) if c else (len(caiu + subiu + igual), len(caiu))
    corpo = caiu[:4] + subiu[::-1][:4]  # a ferramenta vem do que mais caiu ao que mais subiu
    corpo = (corpo + igual)[:MAX_SENSORES - 1]
    return [{"nome": "Abaixo da média hoje", "valor": f"{abaixo} de {total}", "destaque": True}] + corpo


REPOR_RE = re.compile(r"^- (.+?)(?: \((?:remédio do CronologIA|consumível do InventarIA)\))?: [^;]+; "
                      r"(?:(na hora de repor)|volta em (\d{2}/\d{2}/\d{4}))")
LOJA_RE = re.compile(rf"^- (.+?): (\d+) ite(?:m|ns), ({_BRL})")


def _compras_semana(repor, roteiro, hoje=None):
    """Compras da semana: a Reposição do EconomIA (o economia_reposicao, em texto), o que está na hora de repor (vermelho) e o
    que volta nos próximos 7 dias; e, em cima, o Roteiro (o economia_roteiro): a loja onde a lista sai mais barata e quanto
    economiza contra a mais cara com os mesmos itens."""
    if not any(isinstance(t, str) and t.strip() for t in (repor, roteiro)):
        return []
    hoje = hoje or datetime.date.today()
    out = []
    lojas = [m for m in (LOJA_RE.match(x) for x in str(roteiro or "").splitlines()) if m]
    if lojas:
        melhor = lojas[0]  # o Roteiro vem da que tem mais itens e, entre elas, a de menor total
        mais_cara = max((m for m in lojas if m[2] == melhor[2]), key=lambda m: _brl_n(m[3]) or 0)
        eco = (_brl_n(mais_cara[3]) or 0) - (_brl_n(melhor[3]) or 0)
        out.append({"nome": f"Mais barato: {melhor[1]}", "valor": melhor[3] + (f" · economiza {_reais(eco)}" if eco >= 0.01 else ""),
                    "destaque": True})
    agora, semana = [], []
    for m in (REPOR_RE.match(x) for x in str(repor or "").splitlines()):
        if not m:
            continue
        if m[2]:
            agora.append({"nome": m[1], "valor": "na hora de repor", "tom": "atrasado", "cartao": {"ic": "repor"}})
            continue
        try:
            d = datetime.datetime.strptime(m[3], "%d/%m/%Y").date()
        except ValueError:
            continue
        if (d - hoje).days <= 7:
            semana.append({"nome": m[1], "valor": f"volta {_dia_curto(d.isoformat(), hoje)}", "cartao": {"ic": "repor"}})
    out += (agora + semana) or ([_nada("Nada para repor nesta semana")] if str(repor or "").strip() else [])
    return _com_mais(out) if out else [_nada("Nada para comprar nesta semana")]


FERIADO_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}) \([^)]*\): (.+)$")
FOLGA = {0: "fim de semana de 3 dias", 4: "fim de semana de 3 dias", 1: "ponte na segunda", 3: "ponte na sexta", 2: "no meio da semana",
         5: "cai no sábado", 6: "cai no domingo"}


def _feriados(texto, hoje=None):
    """Feriados e pontes: o cronologia_feriados (CronologIA 1.190.0, em texto: «AAAA-MM-DD (dia): nome»): os próximos e o que
    dão de folga. Na segunda ou na sexta, o fim de semana de 3 dias, e na terça ou na quinta, a ponte, em verde; no meio da
    semana e no fim de semana, sem cor."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    hoje = hoje or datetime.date.today()
    out = []
    for m in (FERIADO_RE.match(x.strip()) for x in texto.splitlines()):
        try:
            d = datetime.date.fromisoformat(m[1]) if m else None
        except ValueError:
            d = None
        if d is None or d < hoje:
            continue
        k, wd = (d - hoje).days, d.weekday()
        quando = "hoje" if k == 0 else "amanhã" if k == 1 else f"{DIAS_CURTOS[wd].lower()} {d:%d/%m}"
        out.append({"nome": m[2], "valor": f"{quando} · {FOLGA[wd]}", **({"tom": "hoje"} if wd in (0, 1, 3, 4) else {}), "cartao": {"ic": "evento"}})
    return out[:MAX_SENSORES] or [_nada("Nenhum feriado nacional à vista")]


CASA_Q = {"piorou": _piorou, "acaba": _acaba, "orcamento": _orcamento, "pendencias": _pendencias, "paradas_mem": _paradas_mem}


def _beneficios(texto):
    """Benefícios: a parte «Benefícios (nome | de onde | o que é | situação):» do gerencia_beneficios (em texto): o que sobra
    de cada um e até quando (1.170.1: 25/12/2027; o GerencIA manda 2027-12-25); o vencido em vermelho."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    out, dentro = [], False
    for linha in texto.splitlines():
        t = linha.strip()
        if t.startswith("Benefícios ("):
            dentro = True
            continue
        if not t or t.endswith("):"):
            dentro = False
            continue
        p = [x.strip() for x in t.split(" | ")]
        if dentro and len(p) >= 4 and p[0]:
            venc = "(vencido)" in p[3]
            sobra = re.sub(r"\b(\d{4})-(\d\d)-(\d\d)\b", r"\3/\2/\1", p[3].replace(" (vencido)", ""))
            out.append({"nome": p[0], "valor": sobra, **({"tom": "atrasado"} if venc else {}), "cartao": {"ic": "beneficio"}})
    return _com_mais(out) or [_nada("Nenhum benefício")]


def _fora_padrao(texto):
    """Gastos fora do padrão: o gerencia_fora_do_padrao (em texto): o mais caro que o costume (com o quanto a mais), o que parece
    repetido e a compra grande."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    out = []
    for linha in texto.splitlines():
        m = re.match(r"^- (.+): (R\$ .+|\d+ vezes de .+)$", linha.strip())
        if not m:
            continue
        pct = re.search(r"\+(\d+)%\)", m.group(2))
        out.append({"nome": m.group(1), "valor": m.group(2).split(" (")[0] + (f" · +{pct.group(1)}%" if pct else ""), "cartao": {"ic": "aviso"}})
    return _com_mais(out) or [_nada("Nada fora do padrão")]


def _cupons(texto):
    """Cupons: o economia_cupons (em texto: «- Loja: benefício (código X) (condição) até dd/mm/aaaa»): a loja, o desconto, o
    código e a validade."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    out = []
    for linha in texto.splitlines():
        m = re.match(r"^- ([^:]+): (.+)$", linha.strip())
        if not m:
            continue
        loja, resto = m.groups()
        cod, ate = re.search(r"\(código ([^)]+)\)", resto), re.search(r" até (\d{2}/\d{2})(?:/\d{4})?", resto)
        ben = re.split(r" \(| até \d{2}/|, guardado pela pessoa", resto)[0].strip()
        out.append({"nome": f"{loja.strip()} · {ben}", "valor": " · ".join(x for x in (cod.group(1) if cod else "", f"até {ate.group(1)}" if ate else "") if x),
                    "cartao": {"ic": "beneficio"}})
    return _com_mais(out) or [_nada("Nenhum cupom válido")]


def _comece(texto):
    """Por onde começar: o resolvia_comece_por_aqui (em texto: «- Tarefa (Lista; id …): motivo»): o que a IA do ResolvIA já
    escolheu, com a lista de cada uma (sem pedir de novo: não gasta a IA)."""
    if not isinstance(texto, str) or not texto.strip():
        return []
    out = []
    for linha in texto.splitlines():
        m = re.match(r"^- (.+?) \(([^;()]+); id [^)]*\)(?:: .*)?$", linha.strip())
        if m:
            out.append({"nome": m.group(1), "valor": m.group(2), "cartao": {"ic": "tarefa"}})
    t = texto.strip()
    vazio = "Tudo feito" if "já foram feitas" in t else "Nenhuma tarefa pendente" if t.startswith("Nenhuma tarefa") else "Nada escolhido ainda"
    return _com_mais(out) or [_nada(vazio)]


SEM_NA_SEMANA = ("Remédio", "Rotina da casa")  # os modelos da CronologIA que já estão na Agenda de hoje, todo dia


def _semana(texto, hoje=None):
    """Próximos 7 dias: os eventos da agenda da CronologIA (o cronologia_agenda sem período: de hoje a 7 dias, em JSON) a partir
    de amanhã, sem os remédios e as rotinas, pelo dia e pela hora."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("eventos"), list):
        return []
    hoje = hoje or datetime.date.today()
    evs = sorted((e for e in d["eventos"] if isinstance(e, dict) and e.get("titulo") and str(e.get("data") or "") > hoje.isoformat()
                  and e.get("modelo") not in SEM_NA_SEMANA),
                 key=lambda e: (str(e.get("data")), not e.get("dia_todo"), str(e.get("inicio") or "")))
    if not evs:
        return [_nada("Nada marcado nos próximos dias")]
    return _com_mais([{"nome": str(e["titulo"]), "valor": _dia_curto(e["data"], hoje) + ("" if e.get("dia_todo") or not e.get("inicio") else f" · {e['inicio']}"),
                       "cartao": {"ic": "evento"}} for e in evs])


def _quero(tipo, vazio):
    """Quero jogar e Quero ler: o odisseia_buscar com o tipo (em texto: «- id | Nome (ano) · jogo · quero jogar» ou, no livro,
    «… · livro · quero ler · Autor»): o nome e o ano (no livro, o autor)."""
    def ler(texto):
        if not isinstance(texto, str):
            return []
        out = []
        for linha in texto.splitlines():
            linha = linha.strip()
            if not linha.startswith("- ") or " | " not in linha:
                continue
            partes = [p.strip() for p in linha[2:].split(" | ", 1)[1].split(" · ")]
            if len(partes) < 2 or partes[1] != tipo:
                continue
            m = re.match(r"^(.*?)\s*\((\d{4})\)$", partes[0])
            extra = partes[3] if tipo == "livro" and len(partes) > 3 else (m.group(2) if m else "")
            out.append({"nome": m.group(1) if m else partes[0], "valor": extra, "cartao": {"ic": tipo}})
        return out[:MAX_SENSORES] or ([_nada(vazio)] if texto.strip() else [])
    return ler


# 1.144.0: cidades dos códigos IATA mais comuns, para o quadro Próximo voo mostrar «GRU · São Paulo»
AEROPORTOS = {
    "JOI": "Joinville", "FLN": "Florianópolis", "NVT": "Navegantes", "CWB": "Curitiba", "POA": "Porto Alegre",
    "GRU": "São Paulo", "CGH": "São Paulo", "VCP": "Campinas", "GIG": "Rio de Janeiro", "SDU": "Rio de Janeiro",
    "BSB": "Brasília", "CNF": "Belo Horizonte", "SSA": "Salvador", "REC": "Recife", "FOR": "Fortaleza",
    "MCZ": "Maceió", "NAT": "Natal", "BPS": "Porto Seguro", "IGU": "Foz do Iguaçu", "BEL": "Belém",
    "MAO": "Manaus", "GYN": "Goiânia", "VIX": "Vitória", "CGB": "Cuiabá", "CGR": "Campo Grande",
    "JPA": "João Pessoa", "AJU": "Aracaju", "SLZ": "São Luís", "THE": "Teresina", "XAP": "Chapecó",
    "MCO": "Orlando", "MIA": "Miami", "FLL": "Fort Lauderdale", "JFK": "Nova York", "EWR": "Nova York",
    "LAX": "Los Angeles", "ORD": "Chicago", "ATL": "Atlanta", "IAH": "Houston", "DFW": "Dallas",
    "LIS": "Lisboa", "OPO": "Porto", "MAD": "Madri", "BCN": "Barcelona", "CDG": "Paris",
    "ORY": "Paris", "LHR": "Londres", "FCO": "Roma", "MXP": "Milão", "AMS": "Amsterdã", "FRA": "Frankfurt",
    "ZRH": "Zurique", "EZE": "Buenos Aires", "AEP": "Buenos Aires", "SCL": "Santiago", "MVD": "Montevidéu",
    "BOG": "Bogotá", "LIM": "Lima", "CUN": "Cancún", "MEX": "Cidade do México", "PTY": "Panamá",
    "DXB": "Dubai", "DOH": "Doha", "HND": "Tóquio", "NRT": "Tóquio",
}


def _num_int(n):
    return f"{int(n):,}".replace(",", ".")


def _cotas(itens):
    """1.144.0: Cotas das integrações: junta a ferramenta `cotas` de todos os apps ({app, apis: [{nome, periodo, usadas,
    limite, restam, real}]}), ordenadas por maior uso (% primeiro) com barra e alerta a partir de 80%. 1.158.0: em frase
    («restam 202 neste mês», «acabou hoje») e o resumo sem repetir o título."""
    if not isinstance(itens, list):
        return []
    linhas, apps_com, perto = [], set(), 0
    for bloco in itens:
        if not isinstance(bloco, dict):
            continue
        app_nome = str(bloco.get("app") or "").strip()
        for a in bloco.get("apis") if isinstance(bloco.get("apis"), list) else []:
            if not isinstance(a, dict) or not a.get("nome"):
                continue
            nome = str(a["nome"]).strip()
            rotulo = f"{nome} · {app_nome}" if app_nome else nome
            total = a.get("periodo") == "total"  # o que não volta com o tempo: as fontes de um notebook
            quando = "" if total else " hoje" if a.get("periodo") == "dia" else " neste mês"
            us, lim, rest = a.get("usadas"), a.get("limite"), a.get("restam")
            if app_nome:
                apps_com.add(app_nome)
            if isinstance(lim, (int, float)) and lim > 0 and isinstance(us, (int, float)):
                u, l_ = max(0, int(round(us))), int(round(lim))
                r = max(0, int(round(rest))) if isinstance(rest, (int, float)) else max(0, l_ - u)
                pct = u / l_
                alerta = pct >= 0.8 or r == 0
                if alerta:
                    perto += 1
                resta = f"{'resta' if r == 1 else 'restam'} {_num_int(r)}{quando}" if r else "cheio" if total else f"acabou{quando}"
                linhas.append((pct, {
                    "nome": rotulo,
                    "valor": f"{_num_int(u)} de {_num_int(l_)}{' fontes' if total else ''} · {resta}",
                    "n": u, "de": l_,
                    **({"tom": "atrasado"} if alerta else {}),
                    "cartao": {"ic": "sensor", "grande": f"{min(100, round(pct * 100))}%", "pequeno": resta[0].upper() + resta[1:]},
                }))
            elif isinstance(us, (int, float)):
                u = max(0, int(round(us)))
                usos = f"{'consulta' if u == 1 else 'consultas'}{quando}"
                linhas.append((-1.0, {
                    "nome": rotulo,
                    "valor": f"{_num_int(u)} {usos}",
                    "cartao": {"ic": "sensor", "grande": _num_int(u), "pequeno": usos},
                }))
            else:
                linhas.append((-2.0, {
                    "nome": rotulo,
                    "valor": "Sem consulta ainda",
                    "cartao": {"ic": "sensor", "grande": "—", "pequeno": "sem consulta"},
                }))
    if not linhas:
        return [_nada("Nenhuma integração com chave configurada")]
    linhas.sort(key=lambda x: (-x[0], dobrar(x[1]["nome"])))
    n_apis, n_apps = len(linhas), len(apps_com)
    n = perto or n_apis
    resumo = f"{n} {'integração' if n == 1 else 'integrações'}" + (" perto do limite" if perto else f" em {n_apps} {'app' if n_apps == 1 else 'apps'}" if n_apps else "")
    hero = {"nome": resumo, "valor": "", "destaque": True, **({"tom": "atrasado"} if perto else {})}
    return [hero] + [x[1] for x in linhas[:14]]


def _dt_voo(s):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})", str(s or "").strip())
    if not m:
        return None
    try:
        return datetime.datetime(*(int(x) for x in m.groups()))
    except ValueError:
        return None


def _falta_min(mins):
    mins = max(0, int(round(mins)))
    if mins < 60:
        return f"Em {mins} min" if mins > 0 else "Agora"
    h, m = divmod(mins, 60)
    if h < 24:
        return f"Em {h}h {m:02d}min" if m else f"Em {h}h"
    d = h // 24
    return "Amanhã" if d == 1 else f"Faltam {d} dias"


def _voo(texto, agora=None):
    """1.144.0: Próximo voo (AirLabs, da ferramenta `voos` da CronologIA): quanto tempo falta, origem → destino, horário,
    terminal, portão e situação, com payload `voo` para o cartão de embarque."""
    d = _json_de(texto)
    if d is None or not isinstance(d.get("voos"), list):
        return []
    agora = agora or datetime.datetime.now().replace(tzinfo=None)
    hoje = agora.date()
    ontem = (hoje - datetime.timedelta(days=1)).isoformat()
    ativos = []
    for v in d["voos"]:
        if not isinstance(v, dict) or not v.get("codigo"):
            continue
        data = str(v.get("data") or "")[:10]
        st = v.get("status") if isinstance(v.get("status"), dict) else {}
        sit = str(st.get("situacao") or "")
        if data and data < ontem and sit != "active":
            continue
        if data and data < hoje.isoformat() and sit == "landed":
            continue
        ativos.append(v)
    if not ativos:
        return [_nada("Nenhum voo acompanhado" if d.get("tem_chave") else "Configure a AirLabs no CronologIA")]
    ativos.sort(key=lambda v: (
        0 if (v.get("status") or {}).get("situacao") == "active" else 1,
        str(v.get("data") or ""),
        str((v.get("status") or {}).get("partida_prev") or "9999"),
        str(v.get("codigo") or ""),
    ))
    out = []
    for v in ativos[:4]:
        cod = str(v.get("codigo") or "").strip().upper()
        nota = str(v.get("nota") or "").strip()
        data = str(v.get("data") or "")[:10]
        data_br = f"{data[8:10]}/{data[5:7]}" if len(data) == 10 and data[4] == "-" else ""
        st = v.get("status") if isinstance(v.get("status"), dict) else {}
        sit = str(st.get("situacao") or "")
        sit_txt = str(st.get("situacao_txt") or "")
        orig = str(st.get("origem") or "").upper()
        dest = str(st.get("destino") or "").upper()
        orig_nome = AEROPORTOS.get(orig, "")
        dest_nome = AEROPORTOS.get(dest, "")
        atraso = int(st.get("atraso_min") or 0)
        part_s = st.get("partida_est") or st.get("partida_prev") or ""
        cheg_s = st.get("chegada_est") or st.get("chegada_prev") or ""
        part_dt, cheg_dt = _dt_voo(part_s), _dt_voo(cheg_s)
        hora = part_dt.strftime("%H:%M") if part_dt else ""
        chegada = cheg_dt.strftime("%H:%M") if cheg_dt else ""
        term = str(st.get("terminal_partida") or "").strip()
        portao = str(st.get("portao_partida") or "").strip()
        tom = ""
        if sit == "cancelled":
            falta, tom = "Cancelado", "atrasado"
        elif sit == "diverted":
            falta, tom = "Desviado", "atrasado"
        elif sit == "active":
            tom = "hoje"
            falta = f"Pouso {_falta_min((cheg_dt - agora).total_seconds() / 60).lower()}" if cheg_dt and cheg_dt > agora else "Em voo"
        elif sit == "landed":
            falta, tom = "Pousou", "hoje"
        elif part_dt is not None:
            mins = (part_dt - agora).total_seconds() / 60
            if atraso >= 10:
                tom = "atrasado"
            elif mins <= 24 * 60:
                tom = "hoje"
            if mins < 0:
                falta = f"Atrasado {atraso} min" if atraso >= 10 else "Embarcando"
            elif mins < 24 * 60:
                falta = _falta_min(mins)
            else:
                dias = (part_dt.date() - hoje).days
                falta = f"Amanhã · {hora}" if dias == 1 else f"Faltam {dias} dias"
        elif len(data) == 10 and data[4] == "-":
            try:
                dias = (datetime.date.fromisoformat(data) - hoje).days
            except ValueError:
                dias = 0
            if dias < 0:
                falta = "Passou"
            elif dias == 0:
                falta, tom = "É hoje", "hoje"
            elif dias == 1:
                falta, tom = "Amanhã", "hoje"
            else:
                falta = f"Faltam {dias} dias"
        else:
            falta = sit_txt or "Acompanhado"
        if atraso >= 10 and sit not in ("cancelled", "diverted", "landed"):
            sit_txt = f"Atrasado {atraso} min"
            tom = "atrasado"
        rota = f"{orig} → {dest}" if orig and dest else dest or orig
        destino_txt = f"{rota} ({dest_nome})" if rota and dest_nome else rota
        det = [falta, destino_txt, hora, f"Portão {portao}" if portao else "", data_br if not hora and data_br else ""]
        out.append({
            "nome": f"{cod} · {nota}" if nota else cod,
            "valor": " · ".join(x for x in det if x),
            **({"tom": tom} if tom else {}),
            "cartao": {"ic": "voo", "grande": falta, "titulo": rota or cod, "pequeno": " · ".join(x for x in (dest_nome or data_br, hora, f"Portão {portao}" if portao else "") if x)},
            "voo": {
                "codigo": cod, "nota": nota, "origem": orig, "origem_nome": orig_nome,
                "destino": dest, "destino_nome": dest_nome, "falta": falta, "data": data_br,
                "hora": hora, "chegada": chegada, "terminal": term, "portao": portao,
                "situacao": sit_txt or ("Em voo" if sit == "active" else "Programado"), "atraso": atraso,
            },
        })
    return out


# ---------- 1.146.0: Atenção agora (atrasados de todos os apps) e Amados e odiados (InventarIA) ----------
def _atencao(apps):
    """Só o que está atrasado agora em CronologIA, GerencIA, ResolvIA e InventarIA (tom == 'atrasado'). 1.170.1: o que está ligado
    e não respondeu (correria:mudos) fica dito: sem ele, «Tudo em dia agora» e o total enganavam."""
    if not isinstance(apps, dict):
        return []
    fontes = (("cronologia", "CronologIA"), ("gerencia", "GerencIA"), ("resolvia", "ResolvIA"), ("inventario", "InventarIA"))
    mudos = [nome for k, nome in fontes if k in (apps.get("correria:mudos") or {})]
    if not mudos and not any(isinstance(apps.get(k), dict) for k, _ in fontes):
        return []
    achados, mais = [], False
    for chave, nome_app in fontes:
        v = apps.get(chave)
        if not isinstance(v, dict):
            continue
        mais = mais or _cortou(v, atrasadas=True)
        for l in v.get("linhas") or []:
            if not isinstance(l, dict) or not l.get("texto") or l.get("tom") != "atrasado":
                continue
            det = str(l.get("detalhe") or "").strip()
            valor_txt = f"{det} · {nome_app}" if det else nome_app
            achados.append({
                "nome": str(l["texto"]),
                "valor": valor_txt,
                "tom": "atrasado",
                **({"cartao": {"ic": l["tipo"]}} if l.get("tipo") in IC_TIPO else {}),
            })
    aviso = [_nada(nao_respondeu(mudos))] if mudos else []
    if not achados:
        return aviso or [_nada("Tudo em dia agora")]
    total = len(achados)
    linhas = [{"nome": "Pedem atenção agora", "valor": ("pelo menos " if mais else "") + f"{total} atrasado" + ("s" if total != 1 else ""),
               "destaque": True, "tom": "atrasado"}, *aviso]
    vagas = MAX_SENSORES - len(linhas)
    linhas += achados[:vagas]
    if total > vagas:
        linhas[-1] = {"nome": f"E mais {total - vagas + 1}", "valor": "", "tom": "atrasado"}
    return linhas


def _amados(texto):
    """Amados e odiados do InventarIA (inventario_amados_e_odiados em JSON): verdes os amados, vermelhos os odiados."""
    d = _json_de(texto)
    if d is None:
        return []
    amados, odiados = [], []
    for it in d.get("amados") or []:
        if isinstance(it, dict) and it.get("nome") and not it.get("arquivado"):
            amados.append((str(it["nome"]), str(it.get("por_que") or "").strip()))
    for it in d.get("marcas_e_produtos_amados") or []:
        if isinstance(it, dict) and it.get("nome"):
            amados.append((str(it["nome"]), str(it.get("por_que") or "").strip()))
    for it in d.get("odiados") or []:
        if isinstance(it, dict) and it.get("nome") and not it.get("arquivado"):
            odiados.append((str(it["nome"]), str(it.get("por_que") or "").strip()))
    for it in d.get("marcas_e_produtos_odiados") or []:
        if isinstance(it, dict) and it.get("nome"):
            odiados.append((str(it["nome"]), str(it.get("por_que") or "").strip()))
    if not amados and not odiados:
        return [_nada("Nenhum item amado ou odiado ainda")]
    resumo = []
    if amados:
        resumo.append(f"{len(amados)} amado" + ("s" if len(amados) != 1 else ""))
    if odiados:
        resumo.append(f"{len(odiados)} odiado" + ("s" if len(odiados) != 1 else ""))
    linhas = [{"nome": "Gostos da casa", "valor": " · ".join(resumo), "destaque": True}]
    vagas = MAX_SENSORES - 1
    n_am = min(len(amados), max(vagas - len(odiados), vagas // 2 + 1))
    n_od = min(len(odiados), vagas - n_am)
    for nome, por in amados[:n_am]:
        linhas.append({"nome": nome, "valor": f"Amado · {por}" if por else "Amado", "tom": "hoje", "cartao": {"ic": "consumivel"}})
    for nome, por in odiados[:n_od]:
        linhas.append({"nome": nome, "valor": f"Odiado · {por}" if por else "Odiado", "tom": "atrasado", "cartao": {"ic": "aviso"}})
    return linhas


def _por_fazer(v):
    """1.168.0 (CO-R50): InventarIA: por fazer: quantas notas faltam lançar e quantas novidades ninguém leu (o por_fazer que o
    limpar_agora do server.py tira do agora do InventarIA), cada número com os dois primeiros nomes. Um recall no meio das
    novidades deixa o número em vermelho. Os dois em zero, uma linha só; o app fora, nenhuma."""
    if not isinstance(v, dict):
        return []
    out = []
    for k, nome, icone in (("notas", "Notas por lançar", "nota"), ("novidades", "Novidades", "novidade")):  # os dois nomes cabem numa linha no quadrinho do celular
        x = (v.get("por_fazer") or {}).get(k)
        if not x:
            continue
        nomes, n = x.get("nomes") or [], x["n"]
        # um nome só, ou dois; com mais, os que couberam e quantos faltam
        quem = "" if not nomes else " e ".join(nomes) if n <= len(nomes) else f"{', '.join(nomes)} e mais\u00a0{n - len(nomes)}"
        out.append({"nome": nome, "valor": f"{n} · {quem}" if quem else str(n), **({"tom": "atrasado"} if x.get("recall") else {}),
                    "cartao": {"ic": "recall" if x.get("recall") else icone, "grande": str(n), **({"pequeno": quem} if quem else {})}})
    return out or [dict(_nada("Notas e novidades"), valor="Em dia")]


def linhas_modelo(tipo, estados, mapa=None, apps=None):
    """1.68.0: as linhas de um quadro pronto (MODELOS)."""
    mapa = mapa or {}
    if tipo == "clima":
        return _clima(estados, mapa)
    if tipo == "luzes":
        return _luzes(estados, mapa)
    if tipo == "aberturas":
        return _aberturas(estados, mapa)
    if tipo == "baterias":
        return _baterias(estados, _pilhas((apps or {}).get("inventario:pilhas")))
    casa = {"tocando": _tocando, "ar": _ar, "seguranca": _seguranca, "sem_resposta": _sem_resposta}
    if tipo in casa:
        return casa[tipo](estados, mapa)
    if tipo == "casa_em_dia":
        return _casa_em_dia(estados)
    casa177 = {"presenca": _presenca, "movimento": _movimento, "ligados": _ligados, "aspirador": _aspirador, "despertadores": _despertadores}
    if tipo in casa177:
        return casa177[tipo](estados, mapa)
    if tipo == "energia_hoje":
        return _energia_hoje((apps or {}).get("casa:energia_hoje"))
    casa179 = {"alertas": _alertas, "ar_casa": _ar_casa, "internet": _internet, "celulares": _celulares, "plantas": _plantas,
               "campainha": _campainha, "sol": _sol}
    if tipo in casa179:
        return casa179[tipo](estados, mapa)
    if tipo == "agua_hoje":
        return _energia_hoje((apps or {}).get("casa:agua_hoje"))
    if tipo == "energia_mes":
        return _energia_mes((apps or {}).get("casa:energia_mes"))
    if tipo == "gas_hoje":  # 1.81.0
        return _energia_hoje((apps or {}).get("casa:gas_hoje"))
    if tipo == "solar":
        return _solar((apps or {}).get("casa:solar"))
    if tipo == "rondas":
        return _rondas((apps or {}).get("correria:rondas"))
    if tipo == "saude":
        return _saude((apps or {}).get("correria:saude"))
    if tipo == "cotas":  # 1.144.0
        return _cotas((apps or {}).get("correria:cotas"))
    if tipo == "atencao":  # 1.146.0
        return _atencao(apps)
    if tipo == "por_fazer":  # 1.168.0
        return _por_fazer((apps or {}).get("inventario"))
    if tipo in CASA_Q:  # 1.125.0
        return CASA_Q[tipo]((apps or {}).get("correria:casa"))
    apps = apps or {}
    if tipo == "puladas":
        return _puladas(apps.get("cronologia:rotinas_esquecidas"))
    if tipo == "novidades_jogos":
        return _novidades_jogos(apps.get("odisseia:novidades"))
    if tipo == "combustivel":
        return _combustivel(apps.get("economia:combustivel"))
    if tipo == "saldo":
        return _saldo(apps.get("gerencia:resumo"), apps.get("gerencia:previsao_mes"))
    if tipo == "compras_semana":  # 1.128.0: duas leituras, como o Saldo e mês
        return _compras_semana(apps.get("economia:reposicao"), apps.get("economia:roteiro"))
    pelo_texto = {"aniversarios": ("cronologia:agenda", _aniversarios), "faturas": ("gerencia:contas_a_pagar", _faturas),
                  "investimentos": ("gerencia:investimentos", _investimentos), "lista_compras": ("economia:lista", _lista_compras),
                  "continuar": ("odisseia:resumo", _continuar), "metas": ("gerencia:metas", _metas),
                  # 1.79.0
                  "cambio": ("gerencia:cambio", _cambio), "milhas": ("gerencia:beneficios", _milhas), "a_venda": ("inventario:vendas", _a_venda),
                  "quero_ver": ("odisseia:buscar", _quero_ver), "amanha": ("cronologia:agenda_amanha", _amanha),
                  "gastos_mes": ("gerencia:gastos_mes", _gastos_mes), "assinaturas": ("gerencia:assinaturas", _assinaturas),
                  "promocoes": ("economia:promocoes", _promocoes), "por_pessoa": ("resolvia:por_pessoa", _por_pessoa),
                  "lembretes": ("memoria:lembretes_hoje", _lembretes),
                  # 1.81.0
                  "beneficios": ("gerencia:beneficios", _beneficios), "fora_padrao": ("gerencia:fora_do_padrao", _fora_padrao),
                  "cupons": ("economia:cupons", _cupons), "comece": ("resolvia:comece_por_aqui", _comece),
                  "semana": ("cronologia:agenda_semana", _semana), "quero_jogar": ("odisseia:buscar_jogos", _quero("jogo", "Nada em Quero jogar")),
                  "quero_ler": ("odisseia:buscar_livros", _quero("livro", "Nada em Quero ler")),
                  # 1.117.0
                  "horas": ("gerencia:horas", _horas), "contas_hoje": ("gerencia:contas_a_pagar", _contas_hoje),
                  # 1.128.0
                  "subiram": ("gerencia:comparar_meses", _subiram), "precos": ("economia:historico_precos", _precos),
                  "feriados": ("cronologia:feriados", _feriados),
                  # 1.144.0
                  "voo": ("cronologia:voos", _voo),
                  # 1.146.0
                  "amados": ("inventario:amados_e_odiados", _amados)}
    if tipo in pelo_texto:
        chave, fn = pelo_texto[tipo]
        return fn(apps.get(chave))
    if tipo in FILTRO:
        return _do_app(MODELO[tipo][3], apps, *FILTRO[tipo])
    return _do_app(MODELO[tipo][3], apps) if tipo in MODELO else []


def paginas(q, estados, mapa=None, energia=None, previsao=None, apps=None):
    """O que o painel mostra: [{id, titulo, bloco, linhas: [{nome, valor, n?, destaque?}]}], uma por lista ligada que tem o
    que mostrar, na ordem das listas. energia (1.50.0): os aparelhos da Energia do Home Assistant (aparelhos()), o automático
    das prontas. O Placar vai como {id, titulo, bloco, placar: true}: a CronologIA desenha o dela. previsao (1.52.0): os dias
    da previsão do tempo (weather.get_forecasts), para a pronta Tempo."""
    q, mapa = limpar(q), mapa or {}
    auto = automatico(energia)
    estados = [s for s in estados or [] if isinstance(s, dict)]
    if not q["ligado"]:
        return []
    por_id = {s.get("entity_id"): s for s in estados if isinstance(s, dict)}
    out = []
    for l in q["listas"]:
        if not l["ligada"]:
            continue
        linhas, total = [], None
        so, nomes = ([s["id"] for s in l["sensores"]], {}) if l["sensores"] else auto
        if l.get("pronta") == "placar":
            out.append({"id": l["id"], "titulo": l["nome"], "bloco": l["bloco"], "placar": True, **({"tamanho": "compacto"} if l.get("tamanho") == "compacto" else {})})
            continue
        if l.get("pronta") in FIXOS:  # 1.76.0: A seguir, Depois, Tarefas do dia e a folha: a CronologIA desenha a dela
            out.append({"id": l["id"], "titulo": l["nome"], "bloco": l["bloco"], "fixo": l["pronta"]})
            continue
        if l.get("pronta") in MODELO:  # 1.68.0: os quadros prontos (apps: o agora de cada app, {app: {linhas, total}})
            linhas = linhas_modelo(l["pronta"], estados, mapa, apps)
            if linhas:
                out.append({"id": l["id"], "titulo": l["nome"], "bloco": l["bloco"], "linhas": linhas, **_forma(l)})
            continue
        if l.get("pronta") == "tempo":
            linhas = linhas_tempo(estados, previsao)
            info = tempo_info(estados, previsao)
            if linhas and info:  # 1.53.0: o tempo para desenhar a previsão; as linhas ficam para quem lê texto
                out.append({"id": l["id"], "titulo": l["nome"], "bloco": l["bloco"], "linhas": linhas, "tempo": info})
                continue
        elif l.get("pronta") == "energia":
            pot = _potencias(estados, so, nomes)
            if pot:
                total = sum(p[2] for p in pot)
                linhas = [{"nome": "Agora", "valor": _w(total), "destaque": True}]
                linhas += [{"nome": n, "valor": _w(w), "n": round(w, 1)} for n, _, w in pot[:MAX_SENSORES - 1] if w > 0]
        elif l.get("pronta") == "comodos":
            soma = {}
            for _, eid, w in _potencias(estados, so, nomes):
                area = mapa.get(eid) or "Outros"
                soma[area] = soma.get(area, 0) + w
            ordem = sorted((a for a in soma if a != "Outros"), key=lambda a: -soma[a]) + (["Outros"] if "Outros" in soma else [])
            if any(a != "Outros" for a in soma):
                linhas = [{"nome": a, "valor": _w(soma[a]), "n": round(soma[a], 1)} for a in ordem[:MAX_SENSORES]]
        else:
            for s in l["sensores"]:
                e = por_id.get(s["id"])
                linhas.append({"nome": s.get("nome") or (_nome_de(e) if e else s["id"]), "valor": valor(e) if e else "não existe mais"})
            _barras(linhas, [por_id.get(s["id"]) for s in l["sensores"]])
        if linhas:
            pag = {"id": l["id"], "titulo": l["nome"], "bloco": l["bloco"], "linhas": linhas, **(_forma(l) if l.get("pronta") not in SEM_ESTILO else {})}
            if total is not None:  # 1.55.0: a Energia agora leva a soma de tudo (também do que não coube nas linhas), para a rosca
                pag["energia"] = {"total": round(total, 1), "valor": _w(total)}
            out.append(pag)
    return out


def _forma(l):
    """1.73.0: o estilo e as colunas que a página leva, só quando não são o de sempre; em cartões, o ícone do quadro
    (IC_PAGINA; uma lista da pessoa, o do sensor). 1.91.1: os cartões levam sempre as colunas; sem elas, a tela e a
    CronologIA desenham duas, e os cartões numa coluna só apareciam em duas."""
    e, c = estilo_de(l)
    p = l.get("pronta") or ""
    if e == "proprio":  # 1.97.0: o desenho de cada quadro (VIS); o do Ar-condicionado são os cartões, em 2 colunas
        return {"estilo": "proprio", "vis": VIS[p], "ic": IC_PAGINA.get(p, "sensor"), **({"colunas": c} if VIS[p] == "cartoes" else {})}
    return {**({"estilo": e, "ic": IC_PAGINA.get(p, "sensor")} if e != "linhas" else {}),
            **({"colunas": c} if c != 1 or e == "cartoes" else {})}


def _barras(linhas, estados):
    """1.50.0: as barras de uma lista da pessoa (o n de cada linha), só quando todos são números da mesma unidade, sem negativos:
    potência com potência, temperatura com temperatura. Outra mistura fica sem barras."""
    nums, uns = [], set()
    for e in estados:
        if not e:
            return
        n = _num(e.get("state"))
        if n is None or n < 0 or e.get("entity_id", "").split(".")[0] not in ("sensor", "number", "input_number", "counter"):
            return
        nums.append(n)
        uns.add(str((e.get("attributes") or {}).get("unit_of_measurement") or ""))
    if len(nums) < 2 or len(uns) != 1 or not max(nums):
        return
    for l, n in zip(linhas, nums):
        l["n"] = round(n, 3)


def sensores(estados, busca="", mapa=None, limite=40, potencia=False):
    """Os sensores para escolher: [{id, nome, valor, area}], pelo nome, o id ou a área (sem acento). potencia (1.50.0): só os
    de potência, para as listas prontas da energia."""
    mapa, pal = mapa or {}, re.findall(r"[a-z0-9]{2,}", dobrar(busca))
    estados = [s for s in estados or [] if isinstance(s, dict)]
    out = []
    for s in estados:
        eid = str(s.get("entity_id") or "") if isinstance(s, dict) else ""
        if not ID_RE.match(eid) or eid.split(".")[0] in FORA or (potencia and not _de_potencia(s)):
            continue
        nome, area = _nome_de(s), mapa.get(eid) or ""
        onde = dobrar(f"{nome} {eid.replace('_', ' ').replace('.', ' ')} {area}")
        if all(p in onde for p in pal):
            out.append({"id": eid, "nome": nome, "valor": valor(s), "area": area})
    out.sort(key=lambda x: (x["id"].split(".")[0] != "sensor", dobrar(x["nome"])))
    return out[:limite]


def modelos_texto(q, apps_ligados=None, desligados=()):
    """1.68.0: os quadros prontos que ainda dá para adicionar (para a IA): o nome e o que mostra; os dos apps, só com o app ligado.
    1.121.0: desligados, os tipos cujo recurso está desligado no app (SO_COM), também ficam de fora."""
    tem = {l.get("pronta") for l in limpar(q)["listas"]}
    livres = [m for m in MODELOS if m[0] not in tem and m[0] not in desligados and (not m[3] or apps_ligados is None or m[3] in apps_ligados)]
    return "Quadros prontos para adicionar (correria_mudar_quadro com lista = o nome): " +"; ".join(f"{m[1]} ({m[2]})" for m in livres) if livres else ""


def texto(q, estados, mapa=None, energia=None, previsao=None, apps=None, apps_ligados=None, desligados=()):
    """Para a IA (correria_quadro): as listas, ligadas ou não, com os sensores e os valores de agora."""
    q = limpar(q)
    pags = {p["id"]: p for p in paginas(dict(q, ligado=True, listas=[dict(l, ligada=True) for l in q["listas"]]), estados, mapa, energia, previsao, apps)}
    auto = "os aparelhos da Energia do Home Assistant" if automatico(energia)[0] else "todos os sensores de potência"
    tempo, mudos = tempo_txt, (apps or {}).get("correria:mudos") or {}
    out = [f"Quadro (as listas dos Gráficos do CorrerIA e da Tela cheia). Na Tela cheia: {'ligado' if q['ligado'] else 'desligado'}; "
           "nove blocos (três colunas, cada uma com o de cima, o do meio e o de baixo); cada bloco troca de lista no seu tempo. "
           "Acontecendo agora, A seguir, Depois, Tarefas do dia, a Folha do MemorIA e o Placar são do CronologIA e só aparecem na Tela cheia "
           "(o Placar também nos Gráficos); com o Acontecendo agora num bloco, o A seguir fica sem ele."]
    for b in BLOCOS:
        out.append(f"{NOME_BLOCO[b]} ({b}, troca a cada {tempo(q['trocas'][b])}):")
        for l in [l for l in q["listas"] if l["bloco"] == b] or [None]:
            if l is None:
                out.append("- nenhuma lista")
                continue
            p, mudo = pags.get(l["id"]), mudos.get(MODELO.get(l.get("pronta"), ("",) * 4)[3])  # 1.170.1: o app do quadro não respondeu
            n = len(l["sensores"])
            pronta = " (quadro pronto)" if l.get("pronta") in MODELO else "" if not l.get("pronta") or l["pronta"] in SEM_SENSORES else \
                f" (pronta, com {n} sensor{'es' if n != 1 else ''} escolhido{'s' if n != 1 else ''})" if n else f" (pronta, automática: {auto})"
            mostra = "o Placar do CronologIA" if l.get("pronta") == "placar" else \
                "o CronologIA desenha, só na Tela cheia e só com algo acontecendo" if l.get("pronta") == "agora" else \
                "o CronologIA desenha, só na Tela cheia" if l.get("pronta") in FIXOS else \
                "; ".join(f"{x['nome']} {x['valor']}".rstrip() for x in p["linhas"]) if p else \
                "desligado no app" if l.get("pronta") in desligados else \
                nao_respondeu([mudo]) if mudo else "o valor aparece só na tela" if l.get("pronta") in SO_NA_TELA else "nada para mostrar agora"
            out.append(f"- {l['nome']}{pronta}{'' if l['ligada'] else ' (desligada)'}: {mostra}")
    livres = modelos_texto(q, apps_ligados, desligados)
    return "\n".join(out + ([livres] if livres else []))


def achar_sensor(v, estados):
    """O id de um sensor pelo id ou pelo nome (sem acento); ValueError quando não acha ou há mais de um."""
    v = str(v or "").strip()
    por_id = {s.get("entity_id") for s in estados if isinstance(s, dict)}
    if v in por_id:
        return v
    achados = sensores(estados, v, limite=200)
    exatos = [a for a in achados if dobrar(a["nome"]) == dobrar(v)]
    achados = exatos or achados
    if len(achados) == 1:
        return achados[0]["id"]
    if not achados:
        raise ValueError(f"Não achei o sensor «{v}» no Home Assistant.")
    raise ValueError(f"Mais de um sensor com «{v}»: " + "; ".join(f"{a['nome']} ({a['id']})" for a in achados[:6]) + ". Mande o id.")


def mudar(q, args, estados):
    """correria_mudar_quadro: cria, muda ou apaga uma lista (ou liga e desliga o quadro, ou muda o tempo). Devolve (quadro, texto)."""
    q = limpar(q)
    feito = []
    if "ligado" in args:
        q["ligado"] = args["ligado"] is True
        feito.append("quadro ligado" if q["ligado"] else "quadro desligado")
    # 1.76.0: o tempo de um bloco (segundos com o bloco; sem ele, o de baixo da esquerda; segundos_meio, o de baixo do meio)
    alvo = BLOCO_ANTIGO.get(args.get("bloco"), args.get("bloco"))
    for k, b in (("segundos", alvo if alvo in BLOCOS else "esq_baixo"), ("segundos_meio", "meio_baixo")):
        if k in args:
            if not seg_ok(args[k]):
                raise ValueError(f"{k}: de {MIN_SEG} a {MAX_SEG} segundos.")
            q["trocas"][b] = args[k]
            feito.append(f"o bloco «{NOME_BLOCO[b]}» troca a cada {tempo_txt(args[k])}")
    nome = " ".join(str(args.get("lista") or "").split())
    if nome:
        atual = next((l for l in q["listas"] if dobrar(l["nome"]) == dobrar(nome) or l["id"] == nome), None)
        if args.get("apagar") is True:
            if not atual:
                raise ValueError(f"Não há a lista «{nome}».")
            if atual.get("pronta") in dict(PRONTAS):
                raise ValueError("Uma lista pronta não se apaga: mande ligada false para tirar do quadro.")
            q["listas"].remove(atual)
            feito.append(f"lista «{atual['nome']}» apagada")
        else:
            # 1.68.0: um quadro pronto (MODELOS) se adiciona pelo nome dele, sem sensores
            m = None if atual else next((m for m in MODELOS if dobrar(m[1]) == dobrar(nome) or m[0] == dobrar(nome)), None)
            if m:
                if len(q["listas"]) >= MAX_LISTAS:
                    raise ValueError(f"Já há {MAX_LISTAS} listas.")
                atual = {"id": m[0], "nome": m[1], "pronta": m[0], "bloco": "esq_baixo", "ligada": True, "sensores": []}
                q["listas"].append(atual)
                feito.append(f"quadro pronto «{m[1]}» adicionado")
            if not atual:
                if not args.get("sensores") or args.get("automatico") is True:
                    raise ValueError(f"Não há a lista «{nome}». Para criar, mande os sensores dela.")
                if len(q["listas"]) >= MAX_LISTAS:
                    raise ValueError(f"Já há {MAX_LISTAS} listas.")
                atual = {"id": novo_id(), "nome": _nome(nome, "Falta o nome."), "ligada": True, "sensores": []}
                q["listas"].append(atual)
                feito.append(f"lista «{atual['nome']}» criada")
            if sem_sensores(atual.get("pronta")) and ("sensores" in args or args.get("automatico") is True):
                raise ValueError(f"O {atual['nome']} não tem sensores: só muda de bloco (bloco), liga e desliga.")
            if args.get("automatico") is True:  # 1.50.0: a pronta volta a somar todos os sensores de potência
                if not atual.get("pronta"):
                    raise ValueError("automatico vale só nas listas prontas (Energia agora, Energia por cômodo).")
                atual["sensores"] = []
                feito.append(f"«{atual['nome']}» com todos os sensores de potência")
            elif "sensores" in args:
                pronta, teto = bool(atual.get("pronta")), MAX_PRONTA if atual.get("pronta") else MAX_SENSORES
                ids = []
                for v in args["sensores"] if isinstance(args["sensores"], list) else []:
                    sid = achar_sensor(v, [e for e in estados if isinstance(e, dict) and _de_potencia(e)] if pronta else estados)
                    if sid not in ids:
                        ids.append(sid)
                if not ids or len(ids) > teto:
                    raise ValueError(f"De 1 a {teto} sensores.")
                antes = {s["id"]: s for s in atual["sensores"]}
                atual["sensores"] = [antes.get(i, {"id": i}) for i in ids]
                feito.append(f"«{atual['nome']}» com {len(ids)} sensor{'es' if len(ids) != 1 else ''}")
            if "novo_nome" in args:
                if atual.get("pronta"):
                    raise ValueError("Uma lista pronta não muda de nome.")
                novo = _nome(args["novo_nome"], "novo_nome vazio.")
                if any(l is not atual and dobrar(l["nome"]) == dobrar(novo) for l in q["listas"]):
                    raise ValueError(f"Já há uma lista «{novo}».")
                atual["nome"] = novo
                feito.append(f"agora se chama «{novo}»")
            if "bloco" in args:
                if alvo not in BLOCOS:
                    raise ValueError(f"bloco: {', '.join(BLOCOS)}.")
                atual["bloco"] = alvo
                feito.append(f"«{atual['nome']}» no bloco «{NOME_BLOCO[alvo]}»")
            if "ligada" in args:
                atual["ligada"] = args["ligada"] is True
                feito.append(f"«{atual['nome']}» {'ligada' if atual['ligada'] else 'desligada'}")
            if "estilo" in args or "colunas" in args:  # 1.73.0: como mostrar e em quantas colunas
                if atual.get("pronta") in SEM_ESTILO:
                    raise ValueError(f"O {atual['nome']} tem o desenho dele: não muda o jeito de mostrar.")
                if "estilo" in args:
                    if args["estilo"] not in ESTILOS:
                        raise ValueError("estilo: proprio, linhas ou cartoes.")
                    if args["estilo"] == "proprio" and atual.get("pronta") not in VIS:  # 1.97.0
                        raise ValueError(f"O {atual['nome']} não tem um desenho próprio: linhas ou cartoes.")
                    atual["estilo"] = args["estilo"]
                    atual.pop("colunas", None) if "colunas" not in args else None
                if "colunas" in args:
                    if args["colunas"] not in COLUNAS or isinstance(args["colunas"], bool):
                        raise ValueError("colunas: 1, 2 ou 3.")
                    atual["colunas"] = args["colunas"]
                e, c = estilo_de(atual)
                feito.append(f"«{atual['nome']}» no desenho próprio" if e == "proprio" else f"«{atual['nome']}» em {'cartões' if e == 'cartoes' else 'linhas'}, {c} coluna{'s' if c > 1 else ''}")
            if "tamanho" in args:  # 1.76.0: o Placar compacto ou confortável
                if atual.get("pronta") != "placar":
                    raise ValueError("tamanho vale só no Placar.")
                if args["tamanho"] not in TAMANHOS:
                    raise ValueError("tamanho: conforto ou compacto.")
                atual["tamanho"] = args["tamanho"]
                feito.append(f"«{atual['nome']}» {'compacto' if args['tamanho'] == 'compacto' else 'confortável'}")
    elif any(k in args for k in ("sensores", "novo_nome", "ligada", "apagar", "automatico", "estilo", "colunas", "tamanho")) or ("bloco" in args and "segundos" not in args):
        raise ValueError("Falta a lista (o nome dela).")
    if not feito:
        raise ValueError("Nada a mudar: mande ligado, segundos (com o bloco) ou uma lista (com sensores, automatico, bloco, novo_nome, ligada ou apagar).")
    return limpar(q), "Quadro: " + "; ".join(feito) + "."
