# CorrerIA

Os apps da CorrerIA Code em três lugares:

- no **WhatsApp**, num contato da CorrerIA Code: as pessoas da casa perguntam ("quanto gastei com mercado este mês?", "o que tem na agenda amanhã?") e pedem ("lança 45 de mercado", "marca a tarefa do lixo como feita");
- em outras IAs, como um **conector MCP**;
- na conversa da própria tela do CorrerIA.

Cada app, com a opção **CorrerIA** ligada nele (Mais › Configurações › Integrações), publica as suas ferramentas: o que dá para ler e mudar nele. O CorrerIA junta as ferramentas de todos e a IA usa as que precisa.

Usa a **API oficial do WhatsApp Business** (da Meta): sem risco de o número ser bloqueado, como acontece com os jeitos não oficiais.

Sem nenhuma IA ou sem nenhum app ligado, a **Conversa** mostra **Vamos começar**, com o passo que falta.

## Do que precisa

- Uma conta na Meta para desenvolvedores, com um app do tipo **Empresa** e o produto **WhatsApp**. Para começar, a Meta dá um **número de teste**, que conversa com até 5 números cadastrados. Para todo mundo conversar, depois, um número só do CorrerIA (um chip que não esteja no WhatsApp comum).
- O CorrerIA acessível pela internet com **https**: o app **Duck DNS** (com o Let's Encrypt) e, no roteador, a porta de fora **443** encaminhada para a **8443** do Home Assistant (o Claude só conecta na 443); ou o **túnel da Cloudflare**, sem abrir porta (veja Conector MCP). O Home Assistant Cloud não serve, porque ele não chega nos apps.
- Nos apps, a opção **CorrerIA** ligada (GerencIA 1.39.0, CronologIA 1.60.0, ResolvIA 2.49.0, InventarIA 1.37.0 e MemorIA 1.8.0 ou mais novos).
- Para o WhatsApp e a conversa da tela, uma IA no Home Assistant (uma integração com tarefas de IA, como Anthropic, Google Gemini, OpenAI ou Ollama). Em **Configurações › Integrações › IA › Para conversar** você escolhe qual; de início fica a padrão do Home Assistant (Configurações › Sistema › IA). Em **Para pesquisar na internet** fica a IA que pesquisa na web na Conversa daqui (começa **Igual à de conversar**): escolha uma com a busca na web ligada no Home Assistant (no Claude, a pesquisa na web da integração; no Gemini, a pesquisa do Google). Ela só pesquisa na Conversa da tela: no WhatsApp a IA fica nos apps, pela regra da Meta, e o Claude e o Gemini pelo conector já pesquisam sozinhos. Sem a busca ligada, a IA avisa que não consegue pesquisar, em vez de responder de memória. O estado fica verde quando está tudo certo; **Verificar de novo** busca de novo a lista das IAs e esquece o erro da última chamada.

## Passo a passo

### 1. Na Meta (developers.facebook.com)

1. **Meus apps › Criar app**, tipo **Empresa**, e adicione o produto **WhatsApp**.
2. Em **WhatsApp › Configuração da API**, anote o **ID do número de telefone** e cadastre o seu celular como destinatário do número de teste (chega um código pelo WhatsApp).
3. Token que não vence: em **business.facebook.com › Configurações › Usuários do sistema**, adicione um usuário **Administrador**, dê a ele o app e o WhatsApp como ativos e toque em **Gerar token**, com as permissões `whatsapp_business_messaging` e `whatsapp_business_management` e validade **Nunca**. (O token da tela de Configuração da API vence em 24 horas.)
4. Em **Configurações do app › Básico**, copie a **Chave secreta do aplicativo**. Ela confere que cada mensagem veio mesmo da Meta.

### 2. No Home Assistant e no roteador

1. Instale o app **Duck DNS** (loja oficial). Crie um nome em duckdns.org (ex.: `casa-exemplo.duckdns.org`), cole o token do Duck DNS e ligue o **Let's Encrypt** (aceitar os termos). Ele gera o certificado em `/ssl` e renova sozinho; o CorrerIA usa o novo sem reiniciar.
2. No roteador, encaminhe a porta **8443** (TCP) para o IP do Home Assistant, porta 8443. Para usar outra porta de fora, mude a porta do CorrerIA em **Configurações › Aplicativos › CorrerIA › Rede**.
3. Só o endereço do webhook fica aberto na internet: a tela do CorrerIA continua só pelo painel do Home Assistant, e qualquer mensagem sem a assinatura da Meta é recusada.

### 3. No CorrerIA

O CorrerIA abre na **Conversa**. Numa tela grande (1100 px ou mais), com o CronologIA 1.95.0 ou mais novo, o botão **Tela cheia** no alto da Conversa põe o painel do CronologIA à esquerda (o **A seguir**, o que vem **Depois**, as **Tarefas do dia**, o placar e a folha do MemorIA) e a Conversa à direita, para a TV ou o tablet na parede: dá para pedir qualquer coisa aos apps a qualquer momento, e o painel mostra a mudança na hora. Quando o navegador deixa, ocupa o monitor todo. A Conversa começa recolhida, numa faixa fina à direita: um toque no botão abre. Com o CronologIA 1.97.0 ou mais novo não há faixa: os botões da Conversa e do **Sair da tela cheia** ficam no alto do painel, ao lado do relógio, e a Conversa aberta toma o lugar da folha do MemorIA. **Ctrl+Espaço** abre e recolhe a Conversa (fora da tela cheia, leva o cursor para a caixa de escrever). Com um teclado, **Enter** envia e **Shift+Enter** quebra a linha. Aberta, ela recolhe sozinha depois de 3 minutos sem uso (o tempo muda em **Configurações › Opções › Tela cheia**: 1, 3, 5 ou 10 minutos, ou o **Outro**, de 1 a 120) ou no **Recolher**; com o **Fixar** (o alfinete), fica sempre aberta, também nas próximas vezes, até você soltar. Com o CronologIA 1.150.0 ou mais novo, o botão **Anotações**, à esquerda do **Conversar**, abre a folha do MemorIA no mesmo lugar da Conversa (abrir uma fecha a outra; com o CronologIA 1.184.0, com uma das duas fixada, ficam as duas, a Conversa em cima e a folha embaixo); ela fecha no mesmo tempo do Recolher (no máximo, em uma hora), e o **Fixar** no alto da folha deixa ela aberta. Sai pelo mesmo botão (**Sair da tela cheia**) ou pelo **Esc**. Se o botão não aparecer, abra o CronologIA uma vez (é assim que o CorrerIA fica sabendo o endereço dele). Com o CronologIA parado, a tela diz que ele não respondeu, com o **Sair da tela cheia** embaixo, e o painel abre sozinho quando ele volta. Os três pontos no alto abrem o **Mais**, um menu como nos outros apps: **Configurações** e, por último, **Sobre**. **Configurações** tem as abas **Apps** (os apps ligados, a IA, o **Uso da IA** e os **Sensores no Home Assistant**), **WhatsApp** (a conta, o áudio, o webhook, quem conversa e as **Últimas mensagens**), **MCP** (o conector, o endereço público e as **Últimas mudanças**), **Dados** (onde ficam os dados), **Aparência** (o tema e a cor do app) e **Opções** (o **Atalho no celular**; só dentro do Home Assistant). A aba escolhida fica guardada. Um toque no cabeçalho de uma seção fecha ou abre (o aparelho lembra). O Voltar do celular volta um passo de cada vez.

**Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra. Recolhido, o **Nova conversa** continua à mão; as conversas voltam com o menu aberto.

**Adicionar pelo CorrerIA**: o botão **Adicionar** no alto, em laranja, ao lado do **Tela cheia** (no celular, só o +; aparece com algum app ligado ao CorrerIA), abre a lista dos apps da casa. O primeiro é o próprio CorrerIA, com **Quadro** (enquanto cabe mais um) e **Ronda** (com as Rondas ligadas), que abrem o **Novo quadro** e a **Nova ronda**. Em **Mais › Rondas** o botão abre direto a **Nova ronda**, e em **Mais › Quadros**, o **Novo quadro**. Os ligados ao CorrerIA ficam habilitados; os outros ficam apagados, com o porquê: **Integração desligada** (ligue a opção CorrerIA no app), **Atualize o app** (uma versão de antes) ou **Abra pelo Home Assistant**. Passe o mouse num app, ou toque nele no celular, e aparece ao lado (no celular, embaixo) o que dá para criar nele: um item, um consumível ou um bem do InventarIA, um compromisso ou um remédio do CronologIA, uma despesa do GerencIA, uma tarefa do ResolvIA… Um toque abre a janela de cadastro do próprio app, a mesma do + dele, num quadro no meio da tela (no celular, na tela toda), também por cima da Tela cheia. Salvou, a janela fecha e aparece «Salvo no InventarIA». No **Adicionar e abrir outro** do app, a janela fica aberta, limpa, e aparece «Adicionado no InventarIA». O X do app, o **Voltar**, o **Esc** e o toque fora fecham; se você já escreveu algo, o app pergunta antes se quer salvar. Fechada sem salvar, a janela volta para a lista dos apps, com o mesmo app aberto; o Voltar seguinte fecha a lista. Se o app não responder, a janela fecha sozinha e aparece «O InventarIA não respondeu agora». Se ele parar com a janela aberta e ela ficar em branco, o **Esc**, o **Voltar** ou um toque a fecham. Se ele não conseguir salvar, aparece «O InventarIA não salvou. Tente de novo.» Se o app ainda não disse o endereço da tela dele (não foi aberto desde que atualizou), o CorrerIA pergunta ao Home Assistant e abre a janela aqui do mesmo jeito; só sem essa resposta o toque leva ao próprio app, já com a janela do cadastro aberta. No computador, as setas andam pela lista: para cima e para baixo, os apps; para o lado, o que criar no app.

**No celular**: o teclado só abre quando você toca num campo. Gravando, o Voltar do celular só para de gravar; com o menu do clipe aberto na Conversa, ele fecha só o menu.

**Gráficos**: uma central do que vale agora na casa. Sem a IA do CorrerIA, é onde o app abre (a Conversa e as conversas somem); com a IA, é a primeira linha do **Mais** (e da barra lateral, no computador). No alto, **Hoje nos apps**: o que cada app ligado diz que vale hoje (remédios, rotinas, contas, tarefas…, cada um com o ícone do que é; a atrasada em vermelho). São até 8 linhas de cada app, e embaixo o nome do app que não respondeu. Os Gráficos só mostram: para lançar alguma coisa, use o **Adicionar** do alto. Embaixo, as listas ligadas dos **Quadros**, as mesmas da Tela cheia: o **Tempo** (com cara de previsão: agora, grande, e cinco dias lado a lado, pela previsão do Home Assistant), a energia, o **Placar** do CronologIA, no desenho do placar dele (com duas pessoas, as iniciais, a coroa em quem está na frente, os pontos grandes e a barra entre os dois; com mais, uma linha por pessoa, em ordem; embaixo, quem está na frente e por quantos pontos, e o prêmio) e as suas listas de sensores. Cada cartão fecha num toque; tudo se atualiza sozinho a cada 30 segundos, e o que você liga nas Configurações aparece na hora.

**Uso da IA nos Gráficos** (1.152.0): com custo no mês, o cartão Uso da IA traz o custo do mês (e a previsão até o fim dele), os tokens e os pedidos do mês e o custo de hoje; embaixo, o custo por app e a parte do Claude e a do Gemini, lado a lado no computador (1.152.1: sem o custo de cada dia), e os tokens por tipo numa linha só, com o nome inteiro (1.152.2). Os nomes são os do Agrupar por do Uso da IA.

**Ordem dos cartões** (1.140.0): o botão no fim dos Gráficos abre a lista dos cartões (Hoje nos apps, os quadros e os gráficos da casa). Arraste um pela alça para mudar a ordem; a chave mostra ou esconde. A ordem vale para todos da casa, e **Voltar à ordem de sempre**, sempre no fim da lista, desfaz (na ordem de sempre, ele fica apagado). A chave de um quadro é a mesma dele nos **Quadros**: escondido, ele some também da Tela cheia.

**Gráficos da casa** (1.124.0): no fim dos Gráficos, cinco gráficos com os números que cada app manda (a ferramenta `indicadores` de cada um). A **Saúde da casa** dá uma nota de 0 a 100 (a parte dos números de agora que não estão ruins), quantos pedem atenção em cada app e os três primeiros. A **Carga por pessoa** mostra quem fez o quê nos apps que dizem (o CronologIA, o ResolvIA, o OdisseIA); com 70% ou mais numa pessoa só, a frase diz que dá para dividir melhor. Com o ResolvIA 2.162.0, também as tarefas abertas e as atrasadas de cada um: quem tem atrasadas fica em vermelho e vai na frase («Atrasadas: Ana (2).»). **O que piorou no mês** compara o mês que fechou com o anterior (sem o MemorIA, feito para mexer pouco) (5 pontos num percentual; nos outros números, 10% e pelo menos 1). O **Orçamento × realizado** põe o mercado, a farmácia, o combustível e o gasto total deste mês (do GerencIA) contra a média dos 3 meses fechados: o traço é a média, e o que já passou dela fica vermelho. **O que acontece em 14 dias** (até a 1.136.0, O que acaba em 14 dias) junta as contas e os compromissos dos próximos 7 dias do CronologIA, os lembretes do MemorIA, as garantias que acabam em 30 dias e os consumíveis do InventarIA, o que os outros apps mandarem como `*_14_dias`, `*_7_dias` ou `*_30_dias` (com um de 30 dias, a frase diz 30 dias) e o dia em que o caixa do GerencIA fica negativo. Cada um tem a frase do bom ou do ruim (a bolinha verde, cinza ou vermelha). O app que ainda não manda os números aparece embaixo, com o porquê («O InventarIA ainda não manda os números (atualize-o)»); sem nenhum app com os números, fica um cartão só, **Gráficos da casa**, com quem falta. Os números de cada app ficam guardados por 10 minutos (a tela lê de novo a cada 5). Um app ligado que não respondeu aparece pelo nome, nos Gráficos e nos quadros, e a leitura sem ele vale um minuto só. A **Saúde da casa** também é um quadro pronto (**Mais › Quadros › Novo quadro**); com ele ligado, ela não aparece duas vezes nos Gráficos.

**Quadros dos números** (1.125.0): em **Quadros › Novo quadro**, **O que piorou no mês**, **O que acaba em 14 dias**, **Orçamento × realizado** (GerencIA), **Pendências atrasadas** (ResolvIA), **Diário e blocos parados** (MemorIA), **Mais puladas e esquecidas** (CronologIA) e **Novidades dos jogos** (OdisseIA). Os quatro primeiros e a **Saúde da casa** usam a leitura dos Gráficos da casa, guardada por 10 minutos: o painel não espera os apps. Um gráfico da casa que também é um quadro ligado aparece uma vez só nos Gráficos. Com o recurso desligado no app (os prazos do ResolvIA, os jogos do OdisseIA), o quadro fica indisponível e sai das páginas. Nenhum deles entra sozinho no quadro de uma casa.

**Mais quadros dos apps** (1.128.0): **Gastos que subiram** (GerencIA: o total deste mês até hoje contra o anterior e as categorias que gastaram mais, em vermelho), **Preço subiu ou caiu** (EconomIA: os itens da lista com o preço de hoje contra a média dos dias guardados; abaixo em verde, acima em vermelho), **Compras da semana** (EconomIA: em cima, a loja onde a lista sai mais barata e quanto economiza contra a mais cara com os mesmos itens; embaixo, o que está na hora de repor, em vermelho, e o que volta nos próximos 7 dias) e **Feriados e pontes** (CronologIA: os próximos feriados nacionais; na segunda ou na sexta, o fim de semana de 3 dias, e na terça ou na quinta, a ponte, em verde). Com os feriados desligados no CronologIA, o último fica indisponível.

**InventarIA: por fazer** (1.168.0): em **Quadros › Novo quadro**, um quadro pronto com as **Notas por lançar** e as **Novidades** para ler do InventarIA 1.215.0 ou mais novo, com o nome das duas primeiras. Um aviso de recall fica em vermelho; sem nada por fazer, aparece **Em dia**. Com os itens da casa, os consumíveis e as novidades desligados no InventarIA, o quadro não aparece para escolher.

**Mapa da Tela cheia** (1.168.0): no alto de **Mais › Quadros**, com os quadros na Tela cheia, um desenho dos nove lugares com o nome do que está em cada um. O que ocupa mais de um lugar aparece maior, como na Tela cheia, e um lugar tracejado está vazio. Um toque leva ao cartão do lugar; com um teclado, as setas andam no desenho. Só entram os quadros ligados.

**Quadros** (em **Mais › Quadros**, com **Usar os Quadros** ligado em **Configurações › Opções**; numa instalação nova, começa desligado): as listas dos Gráficos e da Tela cheia, num lugar só. Cada lista tem a chave (aparece ou não) e, com a Tela cheia, a alça: segure e arraste para mudar a ordem no quadro. A ordem dos Gráficos fica na **Ordem dos cartões**, no fim deles. Cada quadro tem **Como mostrar**: **Próprio** (nos quadros prontos, o desenho feito para ele: os números grandes em quadrinhos no Saldo e no Câmbio, as barras nos Gastos e na Energia, um ponto por aparelho nas Luzes e nas Fechaduras, a hora com a linha do dia na Agenda, a lista com a faixa do prazo nas Tarefas, as capas nos Filmes e nos Livros, os cartões no Ar-condicionado; é como todo quadro pronto começa), **Linhas** (em 1, 2 ou 3 **Colunas**) ou **Cartões** (um por item, com o ícone, o número grande e o detalhe). Nos Números, a letra acompanha o número mais comprido, para nada ficar cortado. O mesmo desenho aparece na Tela cheia, com o CronologIA 1.165.0. O **Novo quadro** começa pelo **Nome do quadro** e pelo **O que mostrar**: **Meus sensores** ou um quadro pronto, que não pede nome nem sensores e se apaga quando quiser. Os prontos ficam em grupos (**Casa**, **Agenda**, **Dinheiro**, **Compras** e **Lazer**), que fecham pelo nome, com o **Procurar** em cima; escolhido um, a lista fecha e aparece o resto da janela (o título abre de novo). Os da casa vêm do Home Assistant: **Clima da casa** (a temperatura e a umidade de cada cômodo), **Luzes acesas**, **Portas e janelas** (o que está aberto ou destrancado), **Baterias fracas** (20% ou menos; com o InventarIA, também a pilha de cada aparelho), **Tocando agora** (o que cada TV ou caixa de som toca), **Ar-condicionado** (os ligados, com o modo e a temperatura), **Fechaduras e alarme**, **Sem resposta** (os aparelhos que o Home Assistant não alcança) e **Casa em dia** (as atualizações, as automações desligadas e o último backup). Os dos apps vêm do resumo de agora de cada um, só com o app ligado aqui: **Tarefas** (ResolvIA), **Agenda de hoje** (CronologIA), **Anotações** (MemorIA), **Contas** (GerencIA), **Consumíveis e garantias** (InventarIA), **Compras** (EconomIA) e **Filmes, séries e jogos** (OdisseIA), e mais **Remédios de hoje** (CronologIA), **Tarefas atrasadas** (ResolvIA), **Episódios** (OdisseIA), **Combustível** (o preço médio e o menor de cada um na sua cidade, pela pesquisa da ANP do EconomIA) e **Saldo e mês** (o saldo de hoje, o que entrou e saiu no mês e a previsão de gastos do GerencIA; lidos de 10 em 10 minutos). Da casa, também: **Quem está em casa** (cada pessoa e onde está), **Movimento agora** (os sensores de movimento ligados, por cômodo), **Ligados agora** (as tomadas, os interruptores e os ventiladores), **Energia de hoje** (o consumo do dia de cada medidor e o do dia anterior), **Aspirador** e **Despertadores** (o próximo alarme do celular de cada pessoa, pelo app do Home Assistant; o nome do aparelho não aparece). Dos apps, também: **Aniversários** (os da agenda nos próximos 7 dias) e **Manutenções** (CronologIA), **Faturas do cartão** e **Investimentos** (GerencIA), **Lista de compras** (EconomIA), **Continuar assistindo** (OdisseIA), **Garantias** (InventarIA) e **Metas** (o que falta para ganhar mais nos benefícios do GerencIA 1.117.0, com a barra do quanto já tem). Mais da casa: **Alertas da casa** (fumaça, gás, monóxido e vazamento; em vermelho quando disparam), **Ar da casa** (o CO₂ e a poeira fina de cada cômodo, bom, médio ou ruim), **Água de hoje**, **Energia do mês** (pelas estatísticas do Home Assistant, em kWh e em reais pelo preço do kWh do GerencIA), **Internet** (o teste de velocidade do Home Assistant), **Celulares da casa** (a bateria do celular de cada pessoa), **Plantas** (abaixo de 25% de umidade da terra, pedem água), **Campainha** e **Sol de hoje**. Mais dos apps: **Câmbio**, **Milhas**, **Gastos do mês** e **Assinaturas** (GerencIA; os dois últimos com o 1.118.0), **À venda** (InventarIA), **Quero ver** (OdisseIA), **Compromissos de amanhã** (CronologIA), **Promoções** (EconomIA 1.76.0), **Quem faz o quê** (ResolvIA 2.122.0) e **Lembretes de hoje** (MemorIA 1.71.0). E ainda: **Rondas para fazer** (as atrasadas, com as Rondas ligadas), **Gás de hoje**, **Energia solar** (pela Energia do Home Assistant: o gerado hoje, o usado do sol, o que foi e o que veio da rede), **Benefícios** e **Gastos fora do padrão** (GerencIA), **Cupons** (EconomIA), **Por onde começar** (o Comece por aqui do ResolvIA), **Próximos 7 dias** (CronologIA, sem os remédios e as rotinas; com mais de oito, a última linha diz quantos ficaram de fora, como no **Compromissos de amanhã**) e **Quero jogar** e **Quero ler** (OdisseIA). Com a Tela cheia ligada, o **Quadro no painel** (no cartão da Tela cheia) põe as listas nos blocos do painel do CronologIA, que trocam sozinhos. Com o CronologIA 1.145.0, são nove: três colunas, cada uma com o bloco de cima, o do meio e o de baixo, e o que era fixo no painel também é uma lista (**A seguir**, **Depois**, **Tarefas do dia** e a **Folha do MemorIA**, que só entra quando há uma folha agora), cada uma começando onde estava. Com o CronologIA 1.148.0, o **Acontecendo agora** (o compromisso em andamento ou o remédio na hora, que fica em cima do A seguir) também é uma lista: começa desligada, no bloco **Centro**; ligada, ele sai de cima do A seguir e vai para o bloco escolhido, e só aparece quando há algo acontecendo. Numa CronologIA de antes, são dois blocos: o de baixo da esquerda e o de baixo do meio, onde fica o **Placar**; aí cada bloco é um cartão, como as Rondas (um toque no título fecha; embaixo do título, quantos aparecem e o tempo) e, em cada bloco, você escolhe quais listas aparecem, na ordem (segure a alça e arraste), e, com duas ou mais à vista, de quanto em quanto tempo ele troca (15 s, 30 s, 1, 2 ou 5 minutos, ou **Outro**: de 5 segundos a 60 minutos). Os nove se chamam pelo lugar: **Superior esquerdo**, **Meio esquerdo**, **Inferior esquerdo**, **No alto, no meio**, **Centro**, **Embaixo, no meio**, **Superior direito**, **Meio direito** e **Inferior direito**, e o ícone de cada um marca onde ele fica. Um toque no nome abre a lista numa janela: o **Bloco** dela (numa grade: em cima, no meio ou embaixo, na esquerda, no meio ou na direita) e os sensores. O **Placar** tem o **Tamanho**: **Confortável** (o de sempre) ou **Compacto**, que cabe num bloco menor. Quatro listas vêm prontas: o **Tempo** (desligado numa casa que já usava o quadro), **Energia agora** (o total e os que mais gastam), **Energia por cômodo** (a soma por área do Home Assistant; o que não tem área vai em Outros) e o **Placar** (só com o CronologIA ligado no CorrerIA, ou nos blocos da Tela cheia). Nos Gráficos, a Energia agora é uma rosca com o total no meio e, embaixo, cada parte com a cor, os watts e a porcentagem; o que não coube vira Outros. Na Energia, o **Automático** usa os aparelhos da Energia do Home Assistant (Configurações › Painéis › Energia › Aparelhos individuais, os mesmos do Energy flow), sem somar o medidor da casa com os aparelhos; em **Escolher**, você escolhe os sensores de potência (até 40). **Novo quadro** cria um seu: um nome e os sensores (procure pelo nome, pelo cômodo ou pelo sensor; até 8). Cada sensor aparece com o valor de agora: um número menor que 10 com até duas casas, o que é em reais como **R$ 1.234,56**, e uma porta como **aberta** ou **fechada**. Na janela, cada campo fecha pelo título (menos o nome), com o escolhido ao lado. A **Prévia** mostra o quadro como ele fica nos Gráficos, com o que está escolhido agora na janela, sem salvar: troque **Linhas** por **Cartões**, as **Colunas** ou o **Tamanho** e ela muda na hora. Ela abre numa janela pequena, por cima: pelo olho à direita de cada opção de **O que mostrar** (que também escolhe a opção) ou, com o quadro já escolhido, pelo **Ver prévia** no alto. A janela pequena tem o **Como mostrar** e as **Colunas** (ou o **Tamanho**, no Placar), os mesmos de baixo; o X, o Esc, o Voltar e o toque fora fecham só ela. Um quadro que agora não tem nada na sua casa aparece com uma casa de exemplo (Ana, Beto, aparelhos e apps inventados); nada disso é gravado; o que só a Tela cheia desenha (Acontecendo agora, A seguir, Depois, Tarefas do dia e a Folha do MemorIA) também mostra um exemplo inventado, com a frase do que é. Num quadro seu com números da mesma unidade, as barras também aparecem. As setas **‹ ›** no alto de cada bloco passam para a lista anterior ou a próxima. Uma lista sem nada para mostrar não aparece; o Placar, só com o placar ligado no CronologIA. A IA também muda o quadro ("põe a energia agora no bloco do meio", "o meio troca a cada 30 segundos"). No computador, os cartões dos blocos (ou, sem eles, os quadros do cartão Nos Gráficos) ficam em duas colunas.

**Adicionar e abrir outro**: no **Novo quadro** e na **Nova ronda**, este botão (com contorno, ao lado do **Adicionar**) adiciona e deixa a janela aberta, limpa, para o próximo.

**Pedir algo** (com o CronologIA 1.125.0 ou mais novo): na Tela cheia, a linha **Pedir algo…** no alto do painel, ao lado do relógio, manda um pedido curto («liga a luz da sala», «o que tem amanhã?») para a Conversa sem abri-la; a resposta aparece embaixo da linha, com **Sim** e **Não** quando é uma mudança, **Abrir na Conversa** e o X (sozinha, some em 40 segundos). Só com a IA ligada.

**YouTube na Tela cheia** (com o CronologIA 1.97.0 ou mais novo): ligue em **Configurações › Opções › Tela cheia › YouTube**. Na Tela cheia, o botão **YouTube** (no alto do painel, com o CronologIA que já tem o botão; antes disso, no alto da Conversa) abre o YouTube no lugar da Conversa. Cole o link no campo (de um vídeo, de um Shorts, de uma playlist ou do youtu.be; o tempo do link vale) e toque em **Abrir**, ou escolha um dos **Recentes** (o X tira da lista). Para procurar pelo nome, falta a chave grátis do YouTube: em **Configurações › Integrações › YouTube**, o passo a passo (um projeto no Google Cloud, a YouTube Data API v3 ativada e uma chave de API); **Salvar e testar** confere com o YouTube antes de guardar, e só o fim da chave aparece depois. A chave dá umas 100 buscas por dia; colar o link funciona sempre, sem ela. É o player normal do YouTube (com a conta do Google do navegador da TV, o Premium e o histórico); o botão de tela toda do próprio player funciona quando o navegador deixa, e o **Ampliar** do alto põe o vídeo na tela toda do CorrerIA (o **Voltar**, apagadinho no canto, o **Esc** e o Voltar do navegador voltam). Nada no player abre o navegador nem sai da Tela cheia: o título e o logo do YouTube não abrem aba. Um vídeo aberto da busca ou dos **Recentes** leva os de baixo como fila: o botão **Próxima**, no alto, passa para o seguinte, e no fim de um vídeo o seguinte começa sozinho. Um vídeo que o dono não deixa tocar fora do YouTube mostra **Outro vídeo** e, com o Chrome virtual ligado, **Assistir no Chrome virtual**; numa fila, ele dá a vez ao seguinte. O **Fixar** (o alfinete) deixa o YouTube aberto, também quando a Tela cheia abre de novo; sem ele, abrir a Conversa fecha o YouTube e abrir o YouTube recolhe a Conversa (com um dos dois fixado, ficam os dois: o YouTube em cima e a Conversa embaixo). A IA também abre: «põe receita de pão no YouTube», «abre o YouTube», pela voz, pelo **Pedir algo** ou pela Conversa.

**A chave do YouTube** (Configurações › Integrações › YouTube; sem ela, cole o link do vídeo): é grátis e vale até 100 buscas por dia (o limite do Google é de 10.000 unidades por dia, e cada busca gasta 100).

1. No [Google Cloud](https://console.cloud.google.com/projectcreate), crie um projeto (qualquer nome; pode ser o mesmo do Gemini Notebook).
2. Ative a [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) nele.
3. Em [Credenciais](https://console.cloud.google.com/apis/credentials), toque em **Criar credenciais › Chave de API**.
4. Em **Editar chave de API › Restrições de API**, escolha só a **YouTube Data API v3** e salve. A restrição de aplicativo não precisa.
5. Cole no cartão e toque em **Salvar e testar**.

Com a chave salva, os passos ficam na dobra **Como criar outra chave**; o **Saiba mais** da Tela cheia mostra os mesmos.

**Chrome virtual** (só nos computadores Intel/AMD; nos outros, a linha nem aparece nas Opções): um Chrome inteiro rodando dentro do CorrerIA, no servidor do Home Assistant, mostrado na Tela cheia pelo mesmo lugar do YouTube, com o mouse, o teclado e o som daqui. Serve para o YouTube de verdade (as inscrições, os comentários, o login uma vez só e ele fica). Ligue em **Configurações › Opções › Tela cheia › Chrome virtual**, embaixo do YouTube: começa desligado e, desligado, nada dele roda. Ligado, o alto do YouTube ganha o botão do **Chrome virtual** (aceso quando você está nele; tocado de novo, volta ao player do YouTube), e o aparelho lembra a escolha. O botão de recolher, o mesmo da Conversa, fecha o YouTube. Escolhido o Chrome virtual, o CorrerIA liga o Chrome (aparece **Ligando o Chrome virtual…**, uns segundos na primeira vez), com a tela dele no formato do lugar (ocupa o lugar inteiro, também no **Ampliar**), e fecha sozinho depois de 20 minutos sem uso: ninguém mexeu no mouse, no teclado ou na tela, nem há vídeo tocando nele. Com o YouTube fixado, volta ao player do YouTube; solto, recolhe. Sem ninguém vendo, desliga também depois de 20 minutos. A senha do Google você digita lá dentro, no próprio Chrome: o CorrerIA não vê nem guarda (o perfil do Chrome fica em `/data/chrome`, só do CorrerIA, e vai no backup do Home Assistant, sem o cache). Com a placa de vídeo da Intel, ela codifica o vídeo (o log do CorrerIA diz **codificação: Intel**); sem ela, o processador. Netflix, Prime Video e Disney+ não tocam nele: o vídeo protegido (DRM) desses serviços não passa. O Chrome virtual usa o [neko](https://github.com/m1k1o/neko) (Apache-2.0).

**A porta do Chrome virtual**: o vídeo vem do servidor direto para a TV pela porta **52000** (UDP; quando o UDP não passa, TCP), só na rede de casa. Não encaminhe essa porta no roteador e não mude o número dela em **Configurações › Aplicativos › CorrerIA › Configuração › Rede**: o CorrerIA avisa o Chrome desse número, e outro número deixa a tela preta. A tela, o teclado e o mouse vão pelo próprio CorrerIA (o painel do Home Assistant).

**Na primeira atualização com o Chrome virtual (1.122.0)**, o Home Assistant baixa perto de **1 GB** nos computadores Intel/AMD, que ocupa uns **3 GB** (o Chrome vem na imagem do CorrerIA), mesmo com a opção desligada. Desde a 1.169.0, cada atualização do CorrerIA traz também o Chrome mais novo, com as correções de segurança: quando saiu um, são uns **220 MB** a mais. Para conferir se tudo funciona: ligue **Chrome virtual** em Configurações › Opções › Tela cheia; na Tela cheia, abra o YouTube e escolha **Chrome virtual**; no **Log** do CorrerIA, procure **codificação: Intel**; confira o vídeo, o teclado, o mouse e o som; entre na sua conta do Google, lá dentro; e deixe 20 minutos sem ninguém (o log diz **20 minutos sem ninguém: desligando**).

**De início, o básico**: a **Tela cheia**, o **YouTube** dela e as **Rondas** começam desligados; cada uma liga pela chave dela em **Configurações › Opções**. A **IA** (a Conversa e as respostas no WhatsApp) começa ligada e tem a chave **Usar IA** em **Configurações › Integrações › IA**: desligada, a Conversa mostra só o que já houve, o WhatsApp responde que a IA está desligada, o Resumo e as Rondas param, e somem a Memória da IA, o Falar e o Uso da IA. O conector MCP (Claude, Gemini) e a Tela cheia continuam.

**Uso da IA** (na aba Integrações), como nos outros apps: quantos pedidos o CorrerIA fez à IA hoje, em 7 dias e no mês, uma barra por dia (toque numa barra para ver aquele dia) e quanto cada pergunta gasta, em média (das últimas perguntas desde que o app ligou; o registro mostra as idas e voltas e as ferramentas); em **Custo do mês do Claude API e do Gemini API**, o custo estimado de hoje, de 7 dias e do mês e a lista do mês, uma linha por app e tipo (cada uma com o nome do app e quantos pedidos somou; os pedidos dos apps com o que foi pedido, como «GerencIA: Ler holerite (Gemini)», 1.152.0), com o **Agrupar por** App e tipo, App, IA ou Tipo (1.151.0); no fim, recolhidos, **Onde ver o consumo e o saldo** e os **Últimos pedidos**, com o tempo, os tokens estimados e, quando deu errado, o motivo. Um pedido recusado porque o limite da IA acabou aparece como **recusado pelo limite**. O Home Assistant não informa o consumo exato: ele fica no painel do provedor da IA, e o fim do cartão traz, para cada IA em uso (a de conversar e a de pesquisar), o site onde ver o consumo e o saldo (o Google AI Studio, o Claude Console ou o da OpenAI). No computador, o cartão ocupa a largura toda: o histórico à esquerda e os **Últimos pedidos** à direita, já abertos (1.156.0).

**Aparência**: o **tema** (Sistema, Claro ou Escuro) vale só para o aparelho e começa em **Sistema**, que segue o do Home Assistant; o fundo e os cartões são os do tema do Home Assistant, os mesmos dos outros apps. A **cor do app** vale para a casa toda: são as 12 cores da família, com os mesmos nomes dos outros apps. Com a **Cor do dia** ligada (vem assim), a cor muda todo dia, a mesma em todos os apps; escolher uma cor desliga.

**Dados**: tudo fica na pasta `/data` do app, que entra no backup do Home Assistant. O token, a chave secreta e as chaves das IAs nunca voltam para a tela.

1. **WhatsApp** (aba WhatsApp): ligue **Usar o WhatsApp** e cole o ID do número, o token e a chave secreta (cada um se salva ao sair do campo). Com os três, o app confere com a Meta e mostra o número e o nome; **Conferir com a Meta** confere de novo. Desligado, o CorrerIA não responde nem guarda as mensagens do WhatsApp. O token e a chave não aparecem mais (só o fim, como ••••1234); para trocar, cole outro.
2. **Webhook na Meta**: escreva o **Endereço público** (ex.: `https://casa-exemplo.duckdns.org:8443`). Na Meta, em **WhatsApp › Configuração › Webhook**, toque em Editar, cole a **URL de retorno** e o **Token de verificação** que o CorrerIA mostra e toque em **Verificar e salvar**. Depois, em Campos do webhook, assine **messages**. O cartão mostra quando a Meta confirmou o endereço e a última mensagem que chegou. Se chegar uma mensagem com a assinatura errada, o cartão avisa: a **Chave secreta do aplicativo** não é a do app da Meta (copie de novo em **Configurações do app › Básico**). Com o **túnel da Cloudflare** ligado na aba MCP, use no webhook o mesmo endereço do conector, sem porta: as mensagens chegam pelo túnel, sem abrir porta no roteador.
3. **Quem conversa**: escreva o WhatsApp de cada pessoa da casa (as pessoas do Home Assistant). Só esses números recebem resposta; os outros aparecem em Últimas mensagens como "sem cadastro", sem resposta.
4. Em cada app, ligue **Mais › Configurações › Integrações › CorrerIA**. A aba **Integrações** mostra todos os apps da família: os ligados primeiro, com o que a Conversa faz em cada um («A Conversa consulta e muda.» ou «A Conversa só consulta.»), e os outros em **Desligados**. O que você desliga num app (as Recompensas do CronologIA, os Jogos do OdisseIA, os Benefícios do GerencIA…) some do CorrerIA também: a IA não usa, a ronda pula a etapa, e o quadro pronto dele fica apagado em **Mais › Quadros** («Desligado no OdisseIA»), sem aparecer nos Gráficos nem na Tela cheia.
5. A **Conversa** (onde o CorrerIA abre) fala com os apps pela tela, sem passar pela Meta: bom para conferir antes de terminar a parte da Meta.

Pronto: mande "oi" do seu WhatsApp para o número do CorrerIA.

## Sensores no Home Assistant

Com **Criar sensores** ligado (em **Configurações › Integrações › Sensores no Home Assistant**; vem desligado, e desligar tira os sensores), o CorrerIA cria os que valem para o que está ligado (sem o WhatsApp nem o conector MCP, nenhum; o cartão some):

- `sensor.correria_certificado` (com o WhatsApp ou o conector MCP ligado): quantos dias faltam para o certificado de `/ssl` vencer (o do Duck DNS, que renova sozinho), com `vence`, `dominio` e `arquivo`; sem certificado, fica desconhecido. Um certificado vencido derruba o WhatsApp e o conector.
- `sensor.correria_hoje_nos_apps` (com algum app ligado; 1.138.0): quantos itens vencem hoje ou estão atrasados nos apps, com `atrasadas`, `por_app` `itens` (até 20, cada um com o app, o nome e quando vence) e `sem_resposta` (os apps que não responderam, que ficam fora da conta).
- `sensor.correria_saude_da_casa` (com algum app ligado): a nota da casa, de 0 a 100 %, a mesma dos Gráficos, com `frase`, `piores` (os pontos que mais tiram nota), `por_app` e `sem_resposta` (os apps que não responderam, que ficam fora da nota).
- `sensor.correria_rondas_atrasadas` (com as Rondas ligadas): quantas rondas ou cômodos passaram do prazo, com `itens` (a ronda, o cômodo, há quantos dias e o prazo).
- `sensor.correria_resumo_do_dia` (com o resumo do dia e a IA ligados): quando saiu o último resumo, com o `texto` dele.
- Depois que o Home Assistant reinicia, o CorrerIA percebe em até 5 minutos e cria os sensores de novo.
- `binary_sensor.correria_whatsapp` (só com o WhatsApp ligado; desligar o WhatsApp tira o sensor do Home Assistant): ligado com a conta do WhatsApp conferida na Meta (a cada 30 minutos), com `nome`, `respondendo` (o **Responder pelo WhatsApp** ligado), `erro` (o que a Meta disse, como um token vencido), `conferido_em` e `ultima_mensagem`.

Exemplo de automação:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.correria_certificado
    below: 15
  - trigger: state
    entity_id: binary_sensor.correria_whatsapp
    to: "off"
    for: "01:00:00"
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      title: CorrerIA
      message: >-
        {% if is_state('binary_sensor.correria_whatsapp', 'off') %}O WhatsApp desconectou: {{ state_attr('binary_sensor.correria_whatsapp', 'erro') }}
        {% else %}O certificado vence em {{ states('sensor.correria_certificado') }} dias.{% endif %}
```

Outro, que avisa quando alguma ronda passa do prazo e, de manhã, o que vence hoje nos apps:

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.correria_rondas_atrasadas
    above: 0
  - trigger: time
    at: "08:00:00"
conditions:
  - condition: numeric_state
    entity_id: sensor.correria_hoje_nos_apps
    above: 0
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      title: Hoje nos apps
      message: "{{ states('sensor.correria_hoje_nos_apps') }} para hoje, {{ state_attr('sensor.correria_hoje_nos_apps', 'atrasadas') }} atrasados."
```

## Como responde

- Recebeu, o CorrerIA marca como lida, mostra "digitando…" e passa a pergunta para a IA do Home Assistant, com as ferramentas dos apps: ela lê o que precisa nos apps e responde. A resposta volta no jeito do WhatsApp (negrito com *asterisco*), em partes se for longa.
- **Para mudar algo** ("lança 32,50 de feira", "paguei a internet"), o CorrerIA responde o que vai fazer ("Vou fazer isto: Lançar R$ 32,50 de Feira hoje"), com os botões **Sim** e **Não** embaixo (na conversa e no WhatsApp), e só faz depois do **Sim** (escrever "sim", "pode", "ok" ou "confirmo" também vale). **Não** cancela; outra pergunta também. O pedido espera até 30 minutos. O **Sim** vale para a mudança que está em cima dele: se você já pediu outra (no celular e na TV, ou numa mensagem mais antiga do WhatsApp), o CorrerIA avisa e mostra a de agora. Mexer na casa («liga a luz do escritório», «fecha a cortina») não espera o Sim: o CorrerIA faz na hora e conta o que o Home Assistant fez (na tela, o **Desfazer** embaixo volta). Abrir ou destrancar uma porta, o portão ou a garagem e mexer no alarme esperam o Sim, como o recado para o celular de alguém.
- **Criar uma coisa nova** pedindo com todas as letras («adiciona tarefa para cancelar o cartão», «coloca pão na lista do mercado») também não espera o Sim: o CorrerIA cria na hora e, na tela, mostra o **Desfazer**. Esperam o Sim: mudar ou apagar o que já existe, lançar dinheiro no GerencIA, o que vem de uma foto, de um PDF ou da internet, o pedido em forma de pergunta ou com dúvida («acho que…», «será que…») e o nome, o detalhe ou o valor que você não disse.
- **A casa** (1.5.0): "liga a luz da entrada", "fecha a cortina da sala", "põe o ar em 23 graus" vão para o Assist do Home Assistant, que só mexe no que está exposto a ele (no Home Assistant, **Configurações › Assistentes de voz › Expor**). Também dá para perguntar como algo está ("a luz da sala está ligada?", "qual a temperatura da sala?", "o que ficou ligado ou aberto?", "o que está ligado na cozinha?": o cômodo é a área com esse nome no Home Assistant). A IA só vê o que está exposto ao Assist, como só mexe nisso: uma fechadura ou um alarme fora do Assist fica fora das respostas, também pelo conector MCP. Para ela ver um sensor (o consumo de energia, uma bateria), exponha ele no mesmo lugar. A previsão do tempo, as atualizações pendentes e o último backup valem para a casa toda. Ligar, desligar e ajustar é feito na hora; abrir ou destrancar uma porta, o portão ou a garagem e mexer no alarme esperam o **sim**. Funciona também no Claude e nas outras IAs pelo conector MCP. Liga e desliga em **Configurações › Integrações › Casa** (vem ligada).
- A conversa de cada pessoa vai junto com a pergunta (as últimas mensagens de até 12 horas atrás), para a IA lembrar do que se falou. Depois disso, recomeça.
- **Fotos e PDFs**: mande a foto de uma nota, um print ou a fatura em PDF (com ou sem uma pergunta na legenda). O CorrerIA passa para o app do assunto que lê aquele tipo (na aba **Integrações** aparece o que cada um lê). No GerencIA, a IA lê como no Ler com IA: o que ela achar fica para conferir nos **Avisos do Início** ("Enviado por Ana · Pelo WhatsApp · 4 lançamentos") e a resposta lista o que foi lido; nada é lançado sozinho. A fatura em PDF com senha abre com as **Senhas dos PDFs** do GerencIA; se nenhuma abrir, a resposta pede para cadastrar e mandar de novo. Com uma pergunta junto ("quanto deu essa nota?"), a resposta vem com o que foi lido. Até 20 MB.
- **Áudio**: o CorrerIA ouve pela fala para texto do Home Assistant (Configurações › Assistentes de voz; a do Home Assistant Cloud primeiro) e manda o texto para o app, como se a pessoa tivesse escrito. O WhatsApp grava em OGG: na aba **WhatsApp**, a linha "Áudios do WhatsApp viram texto pelo …" mostra qual fala para texto é usada (ou por que os áudios não viram texto). Se não aceitar, a resposta pede para escrever.
- **Foto para uma tarefa**: mande a foto com um pedido na legenda ("põe na tarefa do piso") e a IA guarda a foto na tarefa do ResolvIA, depois do seu sim. Também dá para mandar a foto e pedir logo em seguida (em até 30 minutos). Vale no WhatsApp e no clipe da Conversa. A IA não vê a foto, só a guarda onde você disser.
- **Várias fotos e arquivos de uma vez** (até 6): no WhatsApp, mande as fotos juntas (um álbum, com o pedido na legenda da primeira); na Conversa, escolha várias em **Escolher fotos** ou vários em **Escolher arquivo**, ou tire uma depois da outra na câmera (ela fica aberta; **Pronto** volta com todas). Embaixo dos escolhidos, **Adicionar mais** abre de novo o mesmo jeito (a câmera, as fotos ou os arquivos). No computador, o **Ctrl+V** com uma foto ou um PDF copiado também anexa (o texto colado vai para a caixa, como sempre). Com um anexo e a caixa vazia, o microfone fica ao lado do Enviar: fale o pedido e o que você disse vai junto com os anexos. Ao criar uma tarefa com as fotos ("cria a tarefa de trocar a lâmpada", "põe na lista de compras"), elas vão junto para a tarefa do ResolvIA. No InventarIA, o item novo pela foto e o pôr foto num item guardam todas. As fotos da galeria vão com até 1600 px, como as da câmera. No app do Home Assistant no Android, o **Escolher fotos** e o **Escolher arquivo** pegam um por vez (escolhendo vários, o app não entrega nenhum): toque em **Adicionar mais** para pôr o próximo.
- Vídeo, figurinha e localização recebem "Por enquanto eu entendo texto, áudio, foto e PDF".
- Pelo WhatsApp, a IA fala só dos apps: é a regra do WhatsApp para contatos de empresas (assistente para qualquer assunto não é permitido).
- Sem nenhuma IA no Home Assistant, as perguntas vão para o GerencIA, que responde com a IA dele (só responde).
- **Responder pelo WhatsApp**, no cartão WhatsApp, pausa as respostas sem desligar nada.
- Fotos e PDFs vão para o app que lê aquele tipo (hoje, o GerencIA); áudio vira texto antes.
- **Últimas mensagens** (aba WhatsApp, no fim) mostra o que chegou, o que foi respondido, os números sem cadastro e os erros (como "Passaram mais de 24 horas": o WhatsApp só deixa responder até 24 horas depois da última mensagem da pessoa).

## Claude API e Gemini API

Em **Configurações › Integrações**, depois do **Uso da IA**, ficam os cartões **Gemini** e **Claude** (1.131.0): a chave de
API de cada um fica só no CorrerIA e serve para os outros apps da família também, sem eles receberem a chave.

- **Gemini**: crie a chave no [Google AI Studio](https://aistudio.google.com/apikey) (**Criar chave de API**), cole e
  toque em **Salvar e testar** (faz uma chamada pequena antes de guardar). Para a pesquisa na internet funcionar e o
  Google não usar os textos, ligue o faturamento do projeto (o passo 3).
- **Claude**: crie a chave no [Claude Console](https://platform.claude.com/settings/keys) (**API Keys › Create Key**; a
  conta é separada da do claude.ai), cole e toque em **Salvar e testar** (lê a lista de modelos, que não gasta).
- **Modelo**, nos dois cartões (1.159.0): a lista vem do Google e da Anthropic, e um modelo novo aparece sozinho, sem esperar
  uma versão do app. O CorrerIA lê a lista ao ligar, a cada 12 horas e no **Salvar e testar**. Sem internet, fica a última
  que veio.
  - Do Claude, aparece o mais novo de cada linha (Fable, Opus, Sonnet e Haiku). Do Gemini, o mais novo de cada família, sem
    as prévias e sem os de uso especial, como os de imagem e de voz. O modelo escolhido fica na lista enquanto funciona.
  - Uma chave nova começa no **Gemini Helium** ou no **Claude Opus 5.6**.
  - Os preços em dezembro de 2026, em US$ por milhão de tokens de entrada e de saída: Gemini Helium 1,50 e 7,50, 4 Neon 3 e
    15 (só com o faturamento), 4 Carbon 4 e 20, 3.8 Flash 0,75 e 3,75, 3.5 Flash-Lite 0,30 e 2,50; Claude Fable 5.2 8 e 40,
    Opus 5.6 4 e 20, Sonnet 5.6 2 e 10, Haiku 5.5 0,10 e 0,50 (0,50 e 2,50 num pedido com mais de 100 mil tokens).
  - Ao escolher outro, o CorrerIA faz um pedido pequeno com o modelo novo antes de trocar. Se o modelo novo não funciona com
    a sua chave, continua o de antes, e o aviso diz isso.
  - Quando o modelo escolhido sai do ar ou não vale mais para a sua chave, entra o mais novo da mesma linha (no Gemini, o
    Helium). A frase embaixo do campo diz qual saiu e qual entrou.
  - Os outros apps usam o modelo escolhido aqui. Não há nada para mudar em cada um.
  - **O mais novo**, no alto da lista (1.167.0), troca sozinho quando sai um novo do mesmo tipo: um Flash pelo Flash seguinte,
    um Sonnet pelo Sonnet seguinte. Antes de trocar, o CorrerIA faz o mesmo pedido pequeno. Sem resposta, continua o de antes,
    e o CorrerIA tenta de novo no dia seguinte. Escolher um modelo da lista desliga O mais novo.
  - A etiqueta **Melhor custo-benefício** mostra o indicado de cada lista: o Claude Sonnet 5.6 e, no Gemini, o 3.8 Flash até o
    fim de 2026. Em 1º de janeiro de 2027, o 3.8 Flash passa a custar o mesmo que o Helium, e a etiqueta vai para o Helium. O
    indicado é revisto a cada versão do app, pela nota nos testes públicos contra o preço.
  - Quando sai um modelo, uma linha na Conversa e no alto dos Gráficos diz o nome («Saiu o Gemini 4 Flash.»). O toque abre a
    lista, e a linha some. Se O mais novo trocou e o preço mudou, a linha mostra o de antes e o de depois. As listas do Google e da
    Anthropic não trazem o preço: enquanto o app não souber o do modelo novo, a linha manda conferir no site.
- Só o fim da chave aparece depois (••••1234); **Apagar** tira a chave. Os passos com os links ficam abertos sem a chave e
  na dobra **Como criar outra chave** com ela.
- **Chaves para os apps** (aparece com uma das chaves): **Dividir com os outros apps** (ligada de início): os outros
  apps usam o Claude e o Gemini daqui, sem você colar a chave em cada um. Eles usam para reconhecer o mesmo produto (o EconomIA acha o mesmo
  produto com nomes diferentes nas lojas e nas ofertas), pesquisar na internet (o InventarIA acha o manual e a garantia), passar a fala para texto (o **Falar** de cada app, quando você escolhe lá o Gemini) e fazer perguntas à IA,
  que aparece nas caixas de seleção das IAs de cada app como **Claude (pelo CorrerIA)** e **Gemini (pelo CorrerIA)**. Os
  **Limite de cada app**: **Perguntas por dia** 200, **Pesquisas por dia** 30, **Falas por dia** 100 e **Comparações de produto por minuto** 600
  vezes; embaixo, recolhido, o **Quem usou** (cada app, o que usou, quando e quantas vezes hoje). Desligada, os apps voltam às IAs do Home Assistant. Ela não muda a IA do
  próprio CorrerIA (abaixo).
- **Falar pelo Gemini**: com a chave do Gemini, a **Fala para texto** do cartão **Falar** tem também o **Gemini API**, para o
  microfone da Conversa e os áudios do WhatsApp. O automático continua o do Home Assistant. O áudio vai para o Google; no
  nível grátis, o Google usa o áudio para melhorar os produtos dele.
- **As três escolhas da IA** (1.142.0, no cartão **IA**, como nos outros apps):
  - **Para conversar**: uma IA do Home Assistant (de início, a padrão de lá), o **Claude API** ou o **Gemini API** (estes dois aparecem com a chave). Vale para a Conversa, o WhatsApp e o Resumo.
  - **Para ler fotos e PDFs**: começa **Igual à de conversar**. Na Conversa da tela, a foto ou o PDF que não é de nenhum app é lido por ela («o que é isto?», «o que diz este papel?»). A foto para um app continua indo para ele, que a lê com a IA dele. Pela IA do Home Assistant, ela precisa ler foto (as outras aparecem apagadas, «só texto») e o arquivo passa pela pasta media e sai logo depois.
  - **Para pesquisar na internet**: começa **Igual à de conversar**. Pela IA do Home Assistant, ela precisa da busca na web ligada lá. Pelo Claude API, é a busca na web dele; pelo Gemini API, a Busca do Google. No WhatsApp, a IA não pesquisa nem lê o que não é dos apps (a regra do WhatsApp).
- **Quem responde na Conversa** (1.132.0; desde a 1.142.0, dentro do **Para conversar**): **IA do Home Assistant** (o
  padrão, como antes) ou **Claude API**, com o modelo escolhido no cartão **Claude**. Vale para a Conversa, para o
  WhatsApp e, desde a 1.135.0, para o Resumo. O Claude recebe a conversa e as ferramentas de todos os apps ligados e
  procura a que precisa; ler é na hora, e mudar algo continua esperando o **Sim**, como sempre. Com ele escolhido, os
  campos **Qual IA do Home Assistant** (o **Para conversar**, quando não há o **Quem responde**) e **Para pesquisar na internet** somem: a IA do Home Assistant não entra no lugar dele. Se o
  Claude não responder (fora do ar, sem crédito, limite), a Conversa diz isso, e o registro diz por quê. Na Conversa da
  tela, ele pesquisa na internet sozinho quando a pergunta pede (até 3 buscas por mensagem, US$ 10 por mil buscas) e as
  fontes aparecem em links embaixo da resposta; no WhatsApp, não (a regra do WhatsApp). No **Uso da IA**: «Conversa
  por chat (Claude API)», «Responder no WhatsApp (Claude API)» e «Resumo do dia e da semana (Claude API)», com os tokens, o cache e as buscas. Sem a chave
  do Claude, volta sozinho para a IA do Home Assistant.
- **Gemini API** (1.133.0, aparece com a chave do Gemini): o mesmo, com o modelo do cartão **Gemini**. As ferramentas que
  vão a cada pergunta são as que a pergunta cita, o básico, as que a resposta anterior usou e as 12 de assunto mais perto
  da pergunta (o Google faz o vetor de cada ferramenta uma vez, guardado no app, e o da pergunta a cada mensagem; IMEI,
  série e telefone saem antes). Na tela, ele pesquisa na internet pela Busca do Google (US$ 14 por mil buscas, depois das
  5.000 grátis do mês; só com o faturamento ligado) e as fontes aparecem em links; no WhatsApp, não. Se o Gemini falhar, a
  Conversa diz isso.
- **Entender de qual app é cada pergunta** (1.134.0; até a 1.152.0, «Usar o Gemini para achar o app certo»; no cartão **IA**, com a chave do Gemini e a **IA do Home Assistant**
  respondendo): a cada pergunta, a IA do Home Assistant recebe só parte das ações dos apps; ligada, a pergunta passa pelo
  Gemini, que junta as ações de assunto mais perto, e a IA usa o app do assunto. Cada pergunta também vai para o
  Google. De início, ligada só se a IA que conversa já é do Google (o nome dela tem Google ou Gemini). Se o Google não
  responder em 3 segundos, ou os vetores das ações ainda não estiverem prontos (eles ficam prontos em segundo plano), a
  pergunta vai sem essa ajuda. O registro mostra o tamanho do pedido antes e depois. Com o Claude API ou o Gemini API, ela
  some (eles já fazem isso).
- No **Uso da IA**, cada uso dos apps aparece com o nome deles («EconomIA: reconhecer o mesmo produto nas lojas e ofertas», «InventarIA: pesquisa na
  internet», «GerencIA: Ler holerite (Gemini)»; os pedidos feitos antes de o CorrerIA guardar o que cada um era, «pedidos antigos sem descrição», com o nome do app) e o «Entender de qual app é cada pergunta (Gemini API)», com os tokens e o custo estimado (pela
  tabela de preços de 2026-12; o Gemini 3.8 Flash dobra de preço em janeiro de 2027). Um modelo novo pode chegar antes do
  preço dele na tabela: os tokens contam, e o cartão diz «Sem preço na tabela», com o nome do modelo. O custo de verdade é o
  do Console da Anthropic e do Google AI Studio.
- O IMEI, o número de série e o telefone saem de todo texto antes de ir para o Google ou para a Anthropic; uma busca com
  um deles na pergunta não vai.

## Gemini Notebook

Em **Configurações › Integrações › Gemini Notebook** (desligado de início), o CorrerIA manda para um notebook seu do
[Gemini Notebook](https://notebook.google.com) (o antigo NotebookLM). Pela API do Google, por enquanto, **só dá para
mandar**: cada envio é uma fonte nova no notebook, e nada se troca nem se apaga por ela. O que vai fica nos servidores do
Google.

**Ligar, uma vez só** (com uma conta pessoal do Google: contas do Google Workspace, de empresa ou escola, ainda não usam a API):

1. Abra o [notebook.google.com](https://notebook.google.com) uma vez com a conta (sem isso, o Google responde «conta não encontrada»).
2. No [Modo pessoal](https://console.cloud.google.com/auth/overview/personal) do Google Cloud, escolha **App para computador**, aceite os termos e toque em **Continuar**. Aparecem o **ID do cliente** e a **chave secreta**: cole os dois no cartão e toque em **Salvar**. Não tem custo, só a sua conta entra, e o acesso não vence.
3. Ative a [API do Gemini Notebook](https://console.cloud.google.com/flows/enableapi?apiid=notebook.googleapis.com) no mesmo projeto.
4. Toque em **Entrar com o Google**, escolha a conta e toque em **Continuar**. No fim, a página não abre, e tudo bem: copie o endereço inteiro da barra (começa com `http://127.0.0.1`), cole em **Endereço copiado** e toque em **Concluir**.
5. Escolha o notebook (o único da conta já fica escolhido) ou toque em **Criar notebook** («Casa»).

**Já tem um projeto no Google Cloud?** No lugar do passo 2, crie nele, em [Credenciais](https://console.cloud.google.com/apis/credentials), um **ID do cliente OAuth** do tipo **App para computador** (não **Aplicativo da Web**, e um novo, não o do Home Assistant). Em [Público-alvo](https://console.cloud.google.com/auth/audience), deixe o app **Em produção** (sem verificar, para uso próprio): em **Teste**, o Google desliga o acesso em 7 dias.

Se aparecer **redirect_uri_mismatch**: crie outro ID do cliente, do tipo **App para computador**, e cole o ID e a chave novos (no cartão, **Apagar o ID do cliente** e depois o novo; o login do cliente velho sai junto).

**O que vai** (cada um com a chave no cartão):

- **Resumo do mês**: no dia 1, às 6 h, uma fonte «Casa — novembro de 2026» com o mês que passou: de cada app ligado, os indicadores (ou o resumo, ou o agora dele), e do CorrerIA as rondas feitas, o Uso da IA e os apps ligados (e quais não responderam). Uma fonte por mês: 50 fontes duram 4 anos.
- **Guardar pela Conversa**: quando você pede («guarda isso no notebook»), a IA usa a ferramenta `notebook_guardar`. Ela só aparece com o notebook conectado.
- **O que os apps mandam**: dentro de cada app, o «Mandar ao Gemini Notebook» (o MemorIA primeiro) deixa o arquivo na pasta dele, e o CorrerIA manda em até um minuto.

O mesmo texto com o mesmo título nunca vai duas vezes. Quem diz que o notebook está cheio é o Google (cada plano dele tem um
limite de fontes): aí o cartão mostra «O notebook está cheio com 50 fontes: apague fontes antigas em notebook.google.com ou
crie um notebook novo», com o **Criar notebook novo**, e o que os apps mandam espera na pasta (tenta de novo a cada meia
hora); depois de apagar fontes, o primeiro envio que der certo tira o aviso. Nada de um app ou de uma opção desligada vai, e nunca o IMEI, o número de série nem um telefone. O
login (o ID e a chave do cliente e o acesso do Google) fica só em `/data/notebook.json`, fora do backup do CorrerIA: num
backup restaurado, entre com o Google de novo.

**Ler e perguntar, mais tarde**: uma vez por dia o CorrerIA confere os métodos da API do Google; quando aparecer algo
novo (ler, perguntar, apagar), o registro diz «Gemini Notebook: métodos novos na API» (1.137.0: o aviso saiu do cartão).
A leitura entra como a ferramenta `notebook_perguntar`, ao lado da `notebook_guardar` (no `server.py`, em `NOTEBOOK_F`,
com a chamada nova no `notebook.py`).

## Conta do Google: as listas em planilhas

Em **Configurações › Integrações › Conta do Google** (desligada de início), cada lista da casa que você escolher vira uma
planilha no seu Google Drive, sempre a mesma, e o CorrerIA põe em dia sozinho. O **Resumo do mês** e os blocos do MemorIA que
você escolher viram documentos do Google. O CorrerIA só enxerga os arquivos que ele mesmo criou: o resto do seu Drive fica fora
do alcance dele.

**Ligar, uma vez só** (com uma conta pessoal do Google):

1. Ligue **Listas em planilhas**. Se o Gemini Notebook já está ligado, o cartão usa o mesmo ID do cliente: vá direto ao passo 4.
2. No [Modo pessoal](https://console.cloud.google.com/auth/overview/personal) do Google Cloud, escolha **App para computador**, aceite os termos e toque em **Continuar**. Aparecem o **ID do cliente** e a **chave secreta**. Não tem custo, só a sua conta entra, e o acesso não vence.
3. Cole os dois no cartão e toque em **Salvar**.
4. Ative o [Google Planilhas](https://console.cloud.google.com/flows/enableapi?apiid=sheets.googleapis.com) e o [Google Drive](https://console.cloud.google.com/flows/enableapi?apiid=drive.googleapis.com) no mesmo projeto.
5. Toque em **Entrar com o Google**, escolha a conta, marque todas as caixas e toque em **Continuar**.
6. No fim, a página não abre, e tudo bem: copie o endereço inteiro da barra (começa com `http://127.0.0.1`), cole em **Endereço copiado** e toque em **Concluir**.

**Já tem um projeto no Google Cloud?** No lugar do passo 2, crie nele, em [Credenciais](https://console.cloud.google.com/apis/credentials), um **ID do cliente OAuth** do tipo **App para computador**. Em [Público-alvo](https://console.cloud.google.com/auth/audience), deixe o app **Em produção**: em **Teste**, o acesso vence em 7 dias. Se aparecer **redirect_uri_mismatch**, o cliente é de outro tipo: toque em **Apagar o ID do cliente** e crie outro.

**Quais listas**: toque em cada uma que você quer; o mesmo toque tira. A planilha é criada na hora. Só aparecem as listas dos
apps que estão ligados.

| Lista | De onde vem | O que tem |
|---|---|---|
| **Lançamentos** | GerencIA | os lançamentos do ano, uma aba por mês; até março, também os três últimos meses do ano passado |
| **Investimentos** | GerencIA | cada investimento, com o valor de hoje, o rendimento e o vencimento |
| **Itens da casa** | InventarIA | os itens, com o cômodo, o valor, a garantia e com quem está; sem os consumíveis |
| **Lista de compras** | EconomIA | cada produto, com a loja mais barata e o preço da última busca |
| **Tarefas** | ResolvIA | as tarefas por fazer, com o prazo; sem as listas ocultas |
| **Agenda** | CronologIA | os próximos 30 dias; sem as rotinas da casa e sem os remédios |

- **Resumo do mês**: um documento por mês, com os números do mês que passou, como a casa estava no dia em que ele foi feito e uma linha para cada mês de antes. Se um app não responder na hora, o documento diz qual: o **Atualizar agora** faz o do mês de novo.
- **Blocos do MemorIA**: um documento para cada bloco que você escolher, com todas as folhas.

**Quando atualizar**: **Todo dia**, **Toda semana**, **Só quando eu pedir** ou **Outro** (de 1 a 365 dias), no **Horário** que
você escolher. O **Atualizar agora** faz tudo na hora. Pela Conversa, peça «atualiza a planilha de tarefas» ou «qual é o link da
planilha de compras?».

**O que você escreve na planilha**: as abas do CorrerIA são refeitas a cada vez, e o que você escrever nelas se perde. Para as
suas contas, crie uma aba sua na mesma planilha: ele não mexe nela, e as colunas dele nunca mudam de lugar. Dá para mudar o nome
da planilha, mudar de pasta e compartilhar. Com um ID do cliente de outro projeto do Google, ele cria planilhas novas, e as de
antes ficam no seu Drive. Num documento, o texto todo é trocado quando algo muda no app. Se você apagar uma
planilha ou um documento, na próxima vez ele cria outro e avisa.

**O que nunca vai**: telefones, IMEI e números de série. No lugar do número aparece «•••».

**Quando algo não dá certo**, a linha da lista diz o que houve e o que fazer, e a planilha fica como estava: uma lista nunca vai
pela metade. Sem internet, com o Google fora do ar ou com pedidos demais, ele tenta de novo sozinho. Se o login vencer, uma linha
na Conversa avisa: toque nela e entre com o Google de novo.

**Sair da conta** esquece o login; as planilhas e os documentos continuam no seu Drive. O Gemini Notebook tem o login dele e
continua ligado. O login fica só em `/data/google.json`, fora do backup do CorrerIA: num backup restaurado, as suas escolhas
voltam, e você entra com o Google de novo.

## Conta do Google: os e-mails do governo

No mesmo cartão, a chave **E-mails do governo** (desligada de início) traz para o CorrerIA os avisos que os órgãos mandam para o
seu Gmail. Cada um vira uma mensagem na Conversa e um aviso no celular, com o resumo, o valor e o vencimento.

**O que chega por e-mail**: o do pedágio eletrônico e os avisos de muitos órgãos. A multa e a Carteira de Trabalho avisam pelo
aplicativo (o **CNH do Brasil** e o **Carteira de Trabalho Digital**) e não aparecem aqui.

**Ligar**:

1. Ligue **E-mails do governo**.
2. Na primeira vez, faça os passos 2 a 6 de cima. No passo 4, ative o [Gmail](https://console.cloud.google.com/flows/enableapi?apiid=gmail.googleapis.com).
3. Se você já entrou para as planilhas, o cartão diz **Falta permitir o Gmail**. Ative o Gmail no mesmo projeto, toque em **Entrar com o Google**, escolha a mesma conta e marque todas as caixas. Sem essa permissão, as planilhas continuam do mesmo jeito.

Vale o que chegar depois de ligar. O CorrerIA só lê: no Gmail nada muda, nem o «não lido».

- **De quem**: o **Todo endereço .gov.br** já vem marcado. Em **Outro**, escreva um endereço, ou só o que vem depois do @, como o da empresa do pedágio. Cada um vira um botão, e o mesmo toque tira. São até 12.
- **Conferir a cada**: **15 min**, **30 min**, **1 hora**, **6 horas**, **1 dia** ou **Outro** (de 1 a 168 horas). O **Conferir agora** procura na hora.
- **Quem recebe**: a mensagem na Conversa e o aviso no celular vão só para quem está marcado. O **Testar no meu celular** manda um exemplo só para você.

**Embaixo de cada mensagem**:

- **Pôr nas contas**: leva a conta para o GerencIA, como uma despesa a pagar, com o valor e o vencimento.
- **Pôr no calendário**: leva o prazo para o CronologIA. Sem o GerencIA, a conta também vai para lá, no dia do vencimento.
- **Dispensar**: tira os botões, para todos que recebem. A mensagem fica na Conversa.

Os dois primeiros aparecem com o app ligado, e nada vai para ele antes do seu **Sim**. O botão marcado (**Nas contas** ou **No
calendário**) tira o que foi posto. Nada é lançado nem pago sozinho, e um e-mail não vira duas contas.

Quem está em **Quem recebe** também pergunta pela Conversa («chegou algo do governo?») e pede «põe o IPVA nas contas». Uma IA
conectada em **Só ver** só lê.

**Golpe por e-mail**: o CorrerIA só acredita em quem o Gmail conferiu. O e-mail que se diz do governo e não passa vira um alerta na
Conversa (com a IA desligada, nos **Gráficos**), no máximo um por dia de cada remetente, sem o assunto e sem aviso no celular.
Nenhum link de e-mail aparece no CorrerIA: para pagar ou responder, abra o site ou o aplicativo do órgão. Ao lado do nome de quem
mandou vem o domínio que o Gmail conferiu, como em «Detran (detran.exemplo.gov.br)»: confira por ele, porque no nome cada um escreve
o que quer.

**O que vai para a IA e o que fica guardado**: a IA da Conversa lê o texto do e-mail para fazer o resumo. Ela lê sem ferramenta
nenhuma: uma ordem escrita no e-mail não faz nada. O CPF e os números compridos, como o do código de barras, não vão. Se a IA não
responde, o CorrerIA tenta de novo sozinho; depois de três vezes, a mensagem chega só com o assunto. No **Uso da IA**, a linha é
**Resumir os e-mails do governo**. Ficam guardados, por
30 dias, quem mandou, o assunto, o dia e o resumo; o texto do e-mail, nunca. A mensagem fica na Conversa, como as outras. Com a IA
desligada, nada vai para ela: o assunto, quem mandou e o dia aparecem no alto dos **Gráficos** e no celular.

**Quando algo não dá certo**, o cartão diz o que houve e o que fazer. Sem internet ou com o Google fora do ar, o CorrerIA tenta de
novo sozinho. As escolhas entram no backup. O login e o que chegou ficam de fora: num backup restaurado, valem os e-mails que
chegarem dali em diante.

## Conector MCP

A aba **MCP** (em Configurações) liga os apps em outras IAs, como um conector: o padrão MCP, com login. Serve para qualquer IA que aceite um conector personalizado remoto (como Claude, ChatGPT e Gemini). A IA vê as ferramentas de todos os apps ligados, lê os dados e, se você deixar, muda: "quanto gastei com mercado em outubro?", "lança 45,90 de mercado no cartão", "o que tem na agenda amanhã?". Antes de mudar algo, ela mostra o que vai fazer.

**A porta 443.** O Claude (e outras IAs) só conectam num endereço na porta 443, a do https, sem porta no fim (`https://casa-exemplo.duckdns.org/mcp`, nunca `…:8443/mcp`). Há dois jeitos:

- **Pelo roteador**: encaminhe a porta de fora **443** para o IP do Home Assistant, porta **8443**, e escreva o endereço público sem a porta. Algumas operadoras bloqueiam a 443 de entrada em casa; aí use o túnel.
- **Pelo túnel da Cloudflare**: sem abrir porta no roteador (veja abaixo).

1. Ligue **Ligar o conector** e escreva o **Endereço da casa na internet** (ex.: `https://casa-exemplo.duckdns.org`), ali mesmo na aba MCP. É separado do endereço do webhook do WhatsApp (mudar um não muda o outro): pode ser o mesmo, com o mesmo certificado, que o cartão também mostra, ou outro, como um domínio pelo túnel da Cloudflare enquanto a Meta continua chegando pelo Duck DNS na porta 8443; só o endereço do conector e o login ficam abertos, e só com essa opção ligada.
2. Copie o **Endereço do conector** (ex.: `https://casa-exemplo.duckdns.org/mcp`).
3. Na IA, nas configurações de conectores (ou apps conectados), adicione um **conector personalizado**: dê um nome (CorrerIA), cole o endereço que termina em `/mcp`, deixe o login em **OAuth**, sem cliente, e conecte. Em geral isso é feito no site da IA e passa a valer também no app do celular; algumas pedem um plano pago ou um modo de desenvolvedor ligado. Se ela perguntar como entrar, escolha entrar agora (OAuth); para o cliente, vale tanto a identidade publicada da IA (o endereço do documento dela, CIMD) quanto o registro automático.
4. Abre uma página do CorrerIA com um **código**. Abra o CorrerIA no Home Assistant: o pedido aparece na Conversa, embaixo da última mensagem (e no sino do Home Assistant). Toque nele e confira o código e o endereço de quem pede (o do Claude é `claude.ai`). Está certo? Escolha o que ela pode fazer, **Ver e mudar** ou **Só ver**, e toque em **Aprovar**: a página volta sozinha para a IA. Se não foi você que pediu, toque em **Recusar**.

**Se a IA não consegue chegar** ("não consegui conferir o servidor"), o cartão ajuda a achar o que falta:

- **O certificado é de outro endereço**: no app Duck DNS, o domínio não é o do endereço público do conector. Confira e reinicie o CorrerIA.
- **As IAs só conectam na porta 443**: o endereço tem outra porta no fim. Tire a porta do endereço e, no roteador, mande a 443 para a 8443 (ou use o túnel).
- **Sem :8443 no fim do endereço**: só chega se o roteador mandar a porta 443 para a 8443. O aviso some quando uma conexão de fora já chegou.
- **O app Duck DNS está parado**, **sem domínio** ou **atualiza outro domínio**: em **Configurações › Aplicativos › Duck DNS**, inicie o app ou, na **Configuração** dele, ponha o domínio do endereço e reinicie.
- **O endereço leva a outro IP**: o nome leva a um IP que não é o da casa na internet (o CorrerIA confere a cada 10 minutos). Reinicie o app Duck DNS e confira o domínio e o token dele.
- **O endereço não existe na internet**: confira o nome.
- **Nenhuma conexão de fora desde que o app abriu**: pelo celular, com o Wi-Fi desligado, abra `https://seu-endereço/.well-known/oauth-authorization-server` (aparece um texto com "issuer" quando chega). Se continuar assim, nada de fora está chegando: confira o IP do domínio no Duck DNS (o app Duck DNS do Home Assistant atualiza sozinho), o encaminhamento no roteador e a porta em **Configurações › Aplicativos › CorrerIA › Rede**. Se o IP do roteador for diferente do IP que os sites mostram, a operadora usa CGNAT, e é preciso pedir a ela um IP público (ou usar o túnel). Se a 8443 abre de fora e a 443 não, a operadora bloqueia a 443: use o túnel.
- **Chegou de fora, mas não abriu**: chegou, mas o https não fechou (por exemplo, o aparelho recusou o certificado).

### Túnel da Cloudflare (sem abrir porta)

Para quando a operadora bloqueia a porta 443 (ou usa CGNAT): o Home Assistant sai para a internet pelo túnel e a Cloudflare recebe as IAs na 443 dela, com o certificado dela. Nenhuma porta fica aberta no roteador, e o Duck DNS deixa de ser necessário para o conector.

Precisa de um **domínio seu** com o DNS na Cloudflare (o do Duck DNS não serve) e de uma conta na Cloudflare.

1. **Na Cloudflare**: crie a conta, ponha o seu domínio (ex.: `casa-exemplo.com.br`) e, no lugar onde comprou o domínio, troque os servidores DNS pelos dois que a Cloudflare indicar. Ligue os **WebSockets** do domínio (Rede).
2. **No CorrerIA › MCP**: escreva o **Endereço da casa na internet** com um nome no seu domínio, sem porta (ex.: `https://correria.casa-exemplo.com.br`), e ligue **Pelo túnel da Cloudflare**. Aparece, pronto para copiar, o que vai no app Cloudflared: o seu endereço e o serviço `http://IP-do-Home-Assistant:8444` (a porta do túnel, só na rede de casa: não encaminhe essa porta no roteador).
3. **No Home Assistant**: em **Configurações › Aplicativos › Loja de aplicativos › ⋮ › Repositórios**, adicione `https://github.com/homeassistant-apps/app-cloudflared` e instale o **Cloudflared** (não inicie ainda). Na aba **Configuração**, deixe **External Home Assistant Hostname** vazio (ou ponha um nome para o próprio Home Assistant) e, em **Additional Hosts**, cole o que o CorrerIA mostrou (no modo YAML do app, fica embaixo de `additional_hosts:`). Salve e inicie. No **Registro** do Cloudflared aparece um endereço de autorização: abra num navegador e autorize o seu domínio. O app cria o túnel e o nome no DNS sozinho.
4. **Confira**: pelo celular, abra `https://correria.casa-exemplo.com.br/.well-known/oauth-authorization-server` (aparece um texto com "issuer"). No CorrerIA › MCP, o cartão mostra **Chegou uma conexão pelo túnel**.
5. **Na IA**: o conector é o **Endereço do conector** (ex.: `https://correria.casa-exemplo.com.br/mcp`), como no passo a passo acima.

O webhook do WhatsApp pode usar o mesmo endereço (a URL de retorno muda junto). Com o túnel funcionando, o encaminhamento da 8443 no roteador pode sair.

**Aprovar no celular** (1.168.0; vem desligado). Em **Configurações › Opções › IAs conectadas**, com o conector e a **Casa** ligados. O pedido de uma IA para abrir uma porta ou mexer no alarme vira um aviso no celular, com o nome da IA, o pedido inteiro e os botões **Sim** e **Não**. O Sim pede o celular desbloqueado, e o CorrerIA faz só o que está escrito no aviso, uma vez. Com Não, ou sem resposta em 5 minutos, nada acontece. Nos dois casos, a IA recebe a resposta.

- **Quem aprova**: escolha as pessoas da casa. Com **Quem conectou a IA**, o aviso vai para a pessoa que aprovou a conexão. Com mais de uma pessoa, vale a primeira resposta, e o aviso sai dos outros celulares. Se a pessoa escolhida sai do Home Assistant, o pedido é recusado até você escolher outra.
- **O que precisa**: o aplicativo do Home Assistant no celular, com o login da própria pessoa, e o celular ligado a essa pessoa no Home Assistant (**Configurações › Pessoas**). O toque num celular com outro login não vale. O **Testar no meu celular** manda um aviso igual, sem nada para fazer, e responde se está certo.
- **Contra a insistência**: cada IA tem um pedido por vez e até 6 avisos por hora. Depois de um Não, fica 5 minutos sem mandar outro. Um pedido com mais de 80 letras volta para a IA encurtar.
- **O que fica guardado**: em **Últimas mudanças**, quem pediu, o quê e a resposta.
- No iPhone, segure o aviso para ver os botões. Depois de ligar, comece uma conversa nova na IA, porque algumas só percebem a mudança aí. Uma IA em **Só ver** não pede nada.

**Ver e mudar ou Só ver.** Em **Ver e mudar**, a IA lê os apps e faz o que você pedir. Em **Só ver**, ela só lê: o que grava, apaga ou mexe na casa (também o aviso no celular e o vídeo na TV) nem aparece para ela e, se ela tentar, o CorrerIA recusa. Para trocar, toque na outra em **Conectados**: vale na hora, mas algumas IAs só percebem numa conversa nova. As IAs que você já tinha conectado continuam em Ver e mudar.

Quem administra o Home Assistant aprova, recusa e escolhe entre **Só ver** e **Ver e mudar**. A conexão fica com a pessoa que aprovou (as mudanças são registradas no nome dela). Em **Conectados** aparecem as IAs conectadas e quando usaram; **Desconectar** tira na hora. Perdeu o celular ou desconfiou de algo? Com duas ou mais, o **Desconectar todas**, embaixo da lista, tira todas de uma vez, e cada uma pede para conectar de novo. Ele só aparece para quem administra o Home Assistant. Se quem aprovou sai do Home Assistant, a IA dele não entra mais, e a linha dela em **Conectados** avisa. O que elas mudam aparece em **Últimas mudanças** (recolhidas), embaixo do conector; no que mexe na casa, com o que a IA pediu. Abrir ou destrancar uma porta, o portão ou a garagem e mexer no alarme só saem por aqui com o **Aprovar no celular** ligado; sem ele, a IA responde para você pedir na **Conversa** do CorrerIA, que espera o **Sim**. Desligado, o endereço do conector some da internet (as conexões voltam a valer quando ligar de novo).

O que a IA lê vai para a empresa dela, como qualquer conversa com ela.

## Conversar com a IA

O CorrerIA abre na **Conversa** com os apps, do mesmo jeito que pelo WhatsApp, mas sem passar por ele (e sem a regra de só falar dos apps). Pergunte ("quanto gastei este mês?"), peça uma mudança (com o **sim**, como no WhatsApp), ou mande uma foto ou um PDF pelo clipe: **Tirar foto** (a câmera abre aqui dentro; em http, sem https, dá para tirar ou escolher a foto pelo celular), **Escolher fotos** (a galeria) ou **Escolher arquivo** (uma foto ou um PDF); embaixo de cada resposta aparece qual app foi usado. Para **falar**, toque no microfone (o botão redondo, com a caixa vazia), fale e toque no ✓: o que você disse vai como a pergunta; o **X** cancela. Até 2 minutos de cada vez. Usa a fala para texto do Home Assistant (Configurações › Assistentes de voz), a escolhida em **Configurações › Integrações › Falar** (ou a automática), que vale também para os áudios do WhatsApp; sem ela, o microfone não aparece e o cartão **Falar** diz por quê e como configurar. O microfone só funciona com o Home Assistant aberto por https (como o Home Assistant Cloud ou o seu endereço externo). Com a conversa vazia, aparecem 6 **perguntas prontas**, uma de cada app ligado: é só tocar. Depois, o botão ✨ ao lado da caixa abre as mesmas a qualquer momento. Em **Editar perguntas**, toque numa pergunta para mudar o texto, o ✕ tira uma pergunta e **Adicionar** põe outra; embaixo, **Mais perguntas** traz até 20 modelos dos apps ligados (um toque põe na lista); **Padrão** volta às dos apps ligados. **Perguntas prontas** e **Mais perguntas** fecham e abrem num toque no título, e o aparelho lembra. Ficam guardadas no aparelho. Quando a IA vai mudar algo, os botões **Sim** e **Não** aparecem embaixo da mensagem.

As conversas são de quem está usando a tela (o login do Home Assistant, ligado à pessoa) e ficam guardadas: fechou, abre de onde parou. No alto, **Nova conversa** começa outra (a de antes fica guardada) e **Conversas** abre a lista, como nos chats de sempre: a mais recente primeiro, com o nome tirado da primeira pergunta; toque para abrir ou na lixeira (vermelha) para apagar (o aviso que aparece tem o **Desfazer**, por alguns segundos); na tela **Conversas**, o **+** do alto começa uma nova; no fim da lista, **Apagar todas** apaga todas, depois de confirmar. Na conversa, arrastar o dedo para o lado passa para as outras: para a esquerda, a anterior (mais antiga); para a direita, a mais nova. Ficam as últimas 30 conversas, cada uma com as últimas 40 mensagens. Nas Opções e no Sobre, o Voltar do celular volta um passo.

No computador (a partir de 1000 px de largura), fica a barra lateral dos outros apps: **Conversa**, **Mais** e as **Conversas** (a aberta marcada, o + para uma nova). A Conversa ocupa o resto da tela. No celular, o botão **Conversas** no alto abre a lista.

**Mensagens não lidas**: um número em vermelho ao lado da **Conversa** diz quantas respostas você não leu: o Resumo do dia, ou a resposta que chegou com você em outra tela ou em outro aparelho. Na lista, cada conversa mostra as dela. No celular, o número fica no botão **Conversas** (e no **‹ Conversa** das outras telas); na Tela cheia, no botão que abre a Conversa. Ele some quando você abre a conversa.

**Atalhos no computador**: o **F2** abre o Adicionar (nas Rondas, a Nova ronda; nos Quadros, o Novo quadro); o **F4** toca no botão verde (o **Salvar**, o **Adicionar**) da janela aberta ou, sem janela, no do cartão onde você está. Passando o mouse no botão, ele mostra a tecla. O **F1** põe o cursor no **Procurar** da janela aberta ou da tela; a tecla **/** faz o mesmo na tela e, sem o campo ali, vai para o das conversas; o **F3** abre a Conversa e, aberta, fecha; o **Ctrl+>** é o **Abrir tudo**, o **Ctrl+<** é o **Fechar tudo** e o **F6** faz o que o botão diz. No computador, o clique numa aba já põe o cursor no **Procurar** dela. O **Esc** fecha a janela aberta. O Tab passa pelos campos e botões, mas não pelo **Abrir tudo**, pelo **Fechar tudo**, pelo X das janelas, pela alça de arrastar nem pela lixeira de uma linha. O contorno do foco só aparece quando você anda pelo teclado; um clique não deixa contorno.

**Campo obrigatório**: o nome de uma ronda e o de um quadro têm a borda na cor do app. Tocar em **Salvar** com ele vazio deixa a borda vermelha até você escrever; no computador, o cursor vai para ele; no celular, o teclado não abre sozinho.

Para não guardar conversas para sempre, em **Configurações › Opções › Conversas**, em **Guardar as conversas por**, escolha por quanto tempo sem uso uma conversa fica: **7**, **30** (o de início) ou **90 dias**, **Sempre** ou **Outro**, de 1 a 3650 dias (o número do Outro só vale depois do **Salvar** ao lado dele). Vale para as conversas daqui e para as mensagens do WhatsApp guardadas no CorrerIA (as do celular de cada pessoa continuam no WhatsApp dela).

## Dados: exportar, backup, importar e começar do zero

Em **Configurações › Dados** (o **Importar**, as **Versões anteriores**, o **Ver backups** e o **Começar do zero** aparecem só para quem administra o Home Assistant; exportar e criar backup são de todos):

- **Exportar** baixa um arquivo .zip com o que o CorrerIA guarda: as configurações, as suas chaves (o token e a chave secreta do WhatsApp, as do Gemini, do Claude e do YouTube), as IAs conectadas, as conversas, as rondas (as feitas, as que você pulou e as que você criou) e o Uso da IA. Quem tem esse arquivo usa as suas contas: guarde como uma senha. Não vão a Memória da IA (é de todos os apps e fica na pasta share), nem o login do Gemini Notebook e o da Conta do Google (entre com o Google de novo), nem a ronda que está no meio.
- **Backup na pasta share**: o **Criar backup** grava o mesmo arquivo em `share/correria/backups` (os 10 últimos); o **Ver backups** abre a lista, cada um com a data, o tamanho e o **Restaurar**.
- **Criar backup sozinho**, no mesmo cartão (ligado de início): um backup por semana, o mesmo arquivo, quando há o que guardar. Um backup criado pelo botão também conta. Ficam os 10 últimos. Com menos de 2 GB livres no Home Assistant, ele espera, e o cartão avisa; o **Criar backup** continua valendo.
- **Importar**: o **Escolher arquivo** troca tudo o que há agora pelo arquivo escolhido.
- **Versões anteriores**: uma cópia a cada 10 minutos de uso e antes de importar, restaurar ou começar do zero (ficam as 3 automáticas e as 3 de antes mais recentes: uma cópia automática nunca tira a de antes de uma mudança). O **Ver versões** abre a lista, com o porquê de cada uma e o **Restaurar**.
- **As IAs conectadas** não mudam ao restaurar ou importar: a que você desconectou não volta com um backup antigo. Só numa instalação nova, que nunca teve uma, vêm as do backup.
- **Começar do zero** (o **Apagar tudo**) apaga tudo, menos as configurações: as conversas, as rondas (as feitas, as que você pulou e as que você criou) e o Uso da IA. A Conta do Google sai, com as listas escolhidas; as planilhas continuam no seu Drive. Os E-mails do governo desligam. Ficam as configurações (o WhatsApp, os números, a aparência) e as IAs conectadas. A Memória da IA também fica: é de todos os apps (apague as frases pelo cartão).

O **Backup na pasta share** também sai pela conversa («faz um backup do CorrerIA»). Restaurar, importar e começar do zero, só aqui.

Se um arquivo dos dados estragar (a luz que caiu no meio de uma gravação, o cartão com defeito), o CorrerIA guarda uma cópia dele ao lado (`config.json.ruim-20261222-221000`, que ele nunca apaga), volta sozinho à versão anterior mais nova que abre e avisa onde o app começa: **Os dados não abriram**, com o **Ver versões** e o **Entendi**. Sem nenhuma versão que abra, nada é gravado por cima até você restaurar um backup, importar um arquivo ou começar do zero; até lá, o Exportar e o Criar backup ficam desligados.

## Memória da IA, Desfazer e o passo de agora

**Configurações › Integrações › Memória da IA** guarda o que a IA deve lembrar em toda conversa (até 60 frases, da casa toda): escreva ali ou peça na conversa («lembra que a feira é no sábado»; ela guarda depois do seu Sim). Apagar é ali mesmo. É **uma memória só, da casa, compartilhada por todos os apps**: cada app tem o mesmo cartão, o que se escreve num vale em todos (cada frase mostra o app), e ela funciona também em quem não usa o CorrerIA. Fica na pasta share do Home Assistant (`share/familia/memoria_ia.json`), fora dos apps.

Embaixo de um «Feito!» aparece o **Desfazer**, por 10 minutos: a IA propõe o contrário (apagar o que criou) e você confirma. O que foi editado só volta se a conversa mostra como era antes; ela diz o que não deu para desfazer.

Enquanto a IA trabalha, ao lado dos pontinhos aparece o que ela está fazendo. A resposta chega inteira (a IA do Home Assistant não manda o texto aos poucos).

## O que vai para a IA em cada pergunta

A IA não recebe as ferramentas de todos os apps a cada pergunta: vão as dos apps que a pergunta cita (pelas palavras dela: «saldo» é do GerencIA, «onde está…» é do InventarIA, «lista de compras» é do EconomIA), as da resposta anterior quando a pergunta continua o assunto («e no mês passado?», «e a Carla?»), as do app da etapa da ronda e, sempre, as de ler do CorrerIA, os números da casa, a Memória da IA, a pesquisa na internet e a leitura da agenda e das tarefas. Pergunta larga ou sem pista («resumo da semana», «oi») leva o resumo de cada app. Se faltar um app, a IA pede as ferramentas dele (ou chama uma delas pelo nome) e elas vêm na ida e volta seguinte. Com poucos apps e poucas ferramentas, vai tudo. O registro do app mostra, a cada pergunta, quantas idas e voltas foram, o tamanho do pedido e quantas ferramentas foram; o **Uso da IA** mostra a média.

A resposta guarda as ferramentas que chamou e com quê, e a pergunta seguinte as vê: «E no mês passado?» repete a mesma consulta com o mês trocado. Vale na Conversa e no WhatsApp.

## Uma pergunta, vários apps

Numa pergunta de decisão, que nenhum app responde sozinho ("posso comprar uma TV nova?", "dá para viajar em janeiro?", "vale a pena trocar a geladeira?"), a IA lê primeiro os apps ligados que têm a ver: o saldo, o gasto previsto no mês e as contas que ainda vencem (GerencIA), se a casa já tem um igual ou parecido (InventarIA), o preço de hoje contra a média, as ofertas da lista e o preço em cada loja (EconomIA), a agenda e as tarefas. A resposta vem com a conclusão primeiro, depois os números, cada um com o app de onde veio. Precisa de pelo menos dois apps ligados; sem o preço do que você quer comprar, ela pergunta.

## Análise da casa

Peça na Conversa ou pelo WhatsApp «faz uma análise da casa», «como estamos?», «o que piorou?» ou «resumo do mês». A IA chama primeiro `correria_indicadores_da_casa`, que lê de uma vez a ferramenta `indicadores` de cada app ligado, com os gráficos de cada um, e manda tudo junto em até 20 KB: os números de agora com o sinal (bom, ruim ou neutro, que o app decide), os 12 meses, os gráficos de cada app e os cinco da casa. A IA responde com os números, diz o que está bom e o que está ruim e em qual app agir.

Fica de fora o que está desligado no app e o app com o **Usar IA** desligado. O app que ainda não manda os números vai com o porquê, e a IA diz isso. Só vão números e os nomes das pessoas que já estão nos apps. As perguntas prontas «Faz uma análise da casa: como estamos?» e «O que piorou neste mês?» estão em **Editar perguntas**.

## Resumo do dia e da semana

Em **Mais › Configurações › Opções › Resumo** há duas chaves, desligadas de início:

- **Resumo do dia**: todo dia, no **Horário** escolhido (de meia em meia hora; 07:30 de início), a IA do Home Assistant lê os apps ligados e manda um aviso curto para o celular de **Quem recebe**: os compromissos e os remédios de hoje, as tarefas que vencem ou estão atrasadas, as contas de hoje e dos próximos 3 dias, o tempo, os consumíveis que acabam na semana e os gastos fora do padrão. O que não tem nada fica de fora. Com o CronologIA instalado, cada pessoa do **Quem recebe** (aqui e no aviso das rondas) aparece na cor que tem lá.
- **Resumo da semana**: aos domingos, no mesmo horário: os gastos do mês contra o anterior, as contas e os compromissos dos próximos 7 dias, as tarefas atrasadas e paradas, o placar e a energia.
- Se a IA ou o Home Assistant não respondem na hora, o CorrerIA tenta de novo a cada 10 minutos, por até 2 horas (o aviso das rondas também).

O texto inteiro fica também na Conversa de cada pessoa, e dali dá para seguir perguntando. O resumo é um para a casa: uma chamada à IA por dia (duas aos domingos, com os dois ligados), que aparece no Uso da IA como **Resumo**. Ele só lê: nada muda nos apps. Vai pelo aviso do app Home Assistant, não pelo WhatsApp. **Testar no meu celular** monta o resumo de hoje na hora e manda só para você.

**Nota de compra**: mande na Conversa a foto da nota ou do cupom dizendo que é a nota ("a nota do mercado", "nota fiscal da farmácia"). Com o EconomIA 1.62.0, a IA lê a loja, o dia, o total e os preços e propõe, num pedido só, lançar o gasto no GerencIA e anotar a compra dos itens da sua lista com o preço pago. Você confere e responde Sim.

Pela conversa dá para ver e mudar as opções: ligar o resumo, o horário e quem recebe, o horário e quem recebe o aviso das rondas, em quantos dias as conversas paradas saem, o aviso de app parado, o de modelo novo de IA e quem recebe, O mais novo do Claude e do Gemini, a Casa e os sensores. O WhatsApp, o conector MCP, o Aprovar no celular, o túnel, os tokens e os números das pessoas mudam só aqui na tela.

## Avisos

Em **Mais › Configurações › Opções › Avisos**:

- **App parado** (ligado de início): depois de 30 minutos seguidos sem resposta de um app, aparece um aviso no sino do Home Assistant: «O GerencIA não responde desde as 14:10. Abra Configurações › Aplicativos e veja se está ligado.» É um aviso por parada, e ele some sozinho quando o app volta. Reiniciar o Home Assistant ou o CorrerIA e atualizar um app levam menos que isso e não avisam. Um app com a opção **CorrerIA** desligada não é conferido.
- **Modelo novo de IA** (desligado de início; aparece com a chave do Claude ou do Gemini): quando sai um modelo, um aviso no celular de **Quem recebe**, e o toque abre a lista de modelos. Contam só os modelos que a lista oferece: prévias e modelos de imagem ou de voz não avisam. **Testar no meu celular** manda um exemplo só para você.

## Rondas

**Revisão do mês e as etapas dos números** (1.125.0): a **Revisão do mês** é uma ronda para o começo do mês (para o lembrete, ponha 30 dias no prazo dela, em **Rondas**). Ela lê os números de cada app (a mesma ferramenta `indicadores` dos Gráficos da casa) e passa pela saúde da casa, pelo que piorou, pelo caixa dos próximos 14 dias, pela renda comprometida, pelo cartão, pelo que mais subiu, pelas tarefas atrasadas e velhas, pelas rotinas puladas e esquecidas, pelos remédios tomados com atraso, pelo diário parado, pelos checklists abertos e pelo que acaba em 14 dias. Cada etapa só pergunta o que dá para fazer: com nada para fazer (o TOTAL 0), a pergunta não aparece. As mesmas etapas estão no **Adicionar etapa** e nas rondas em que cabem (a da semana, a das finanças, a das anotações, a de compras e a do lazer). Uma etapa some quando o app não tem a ferramenta dela (as **Mais puladas** e as **Esquecidas** precisam do CronologIA 1.191.0; a **Conta com boleto**, dos Anexos 1.193.0) ou quando o recurso está desligado no app (os remédios, as contas, os prazos do ResolvIA, a busca nas lojas e a reposição do EconomIA, os jogos do OdisseIA). A **Garantias vencendo** (nas rondas do mês, do patrimônio e na Revisão do mês) diz também se a nota fiscal ou a garantia está anexada no InventarIA (Anexos, 1.180.0) e some com o **Controlar garantia** desligado lá.

**Relatório** (em **Mais**; no computador, na barra lateral, logo abaixo de **Roteiros** e dos **Gráficos**): em cima, o **Filtros**, que fecha pelo título, com o **Período** (**Últimos 7 dias**, **Este mês**, **Mês passado**, **Últimos 30 dias**, **Últimos 3 meses**, **Tudo** ou **Outro**, que abre o **De** e o **Até** no calendário), a **Ronda** (**Todas** ou uma delas) e a chave **Mostrar histórico** (desligada de início; o aparelho guarda); embaixo dele, sempre à vista, o **Baixar PDF** (desligado com todos os cartões escondidos), que sai igual à tela, com os mesmos ícones e o anel do Em dia. Embaixo, o cabeçalho, o cartão **Resumo** com os números (os cartões do Relatório não fecham; o **Em dia** conta só o que tem prazo: cada ronda com o aviso ligado e, na Ronda da casa, cada cômodo), as rondas atrasadas, as barras por ronda, por cômodo e por pessoa, os **Gráficos da casa** (os cinco dos Gráficos, com os números de agora de cada app: o período e a ronda não mudam eles; no PDF também); no computador, as barras e os gráficos da casa ficam em duas colunas, como nos Gráficos e, com o Mostrar histórico ligado, o **Histórico** das rondas feitas.

No fim do Relatório, **Ordem dos cartões** abre a lista: os números (**Resumo**), as rondas atrasadas, as barras, cada gráfico da casa e o **Histórico**. Arraste um cartão pela alça para mudar a ordem e desligue a chave dele para escondê-lo. Vale para a casa toda e para o PDF; a chave do Histórico é a mesma do **Mostrar histórico**, só deste aparelho. A ordem dos Gráficos é outra: mudar uma não muda a outra.

### Criar e mudar rondas

Em **Mais › Rondas**, cada ronda tem o **Editar**, e o **Adicionar** do alto cria a **Nova ronda** (sem nenhuma ronda, o botão **Nova ronda** fica no fim da lista). O editor abre numa janela, por cima da lista (o X e o Voltar do celular fecham):

- **Nome** (sempre à vista) e **Objetivo** (para que serve a ronda, numa frase; aparece no cartão dela e a IA lê durante a ronda; as prontas já vêm com o delas).
- **Etapas**: as que entram, na ordem. Cada uma é uma linha, com o ícone do app dela e a pergunta; um toque abre os campos, e o **Abrir tudo**, ao lado do **Procurar**, abre todas. A **Pergunta** você pode reescrever (uma pergunta só, terminando com «?»; `{onde}` vira o cômodo). Arraste pela alça para mudar a ordem; a lixeira tira a etapa.
- **Quando perguntar** (só numa ronda por cômodo): escreva em quais cômodos a pergunta vale, com o nome do cômodo como está no InventarIA. «Não perguntar no Quarto» tira a pergunta do Quarto; «Só no Banheiro e na Cozinha» deixa a pergunta só neles. Embaixo do campo aparece o que o app entendeu (**Não pergunta em: Quarto.**). Vazio, pergunta sempre. Quem decide é o app, pelos nomes dos cômodos na frase, não a IA.
- **Adicionar etapa** mostra as etapas prontas, por app: as das rondas do app e outras por tema (investimentos, fixos, lançamentos, recebimentos, contas atrasadas e saldo do caixa do GerencIA; bens, itens mais valiosos, itens sem valor, itens sem foto e novidades dos equipamentos do InventarIA; tarefas que se repetem, de hoje, da semana e sem prazo do ResolvIA; agenda de hoje e da semana, remédios, manutenções e placar do CronologIA; cupons e limpar a lista do EconomIA; blocos, blocos parados, últimas folhas, horários, blocos sem horário, bloco de agora, categorias, blocos sem categoria e arquivados do MemorIA; mais bem avaliados, populares, coleções, jogos em alta, títulos sem categoria e quem viu do OdisseIA; listas, tarefas feitas, serviços externos, pontos e a lista de compras do ResolvIA; aniversários do CronologIA; os consumíveis que acabam esta semana, os recursos dos eletrônicos e os equipamentos sem manutenção (InventarIA, com o CronologIA); o prêmio do placar e o prêmio entregue (CronologIA); as assinaturas em uso (GerencIA com o OdisseIA); e da Casa, pelo Home Assistant: o que gasta energia agora, as luzes acesas com a cor, a temperatura e a umidade de cada cômodo, as portas e fechaduras, as baterias fracas, o que não responde, o aspirador e as cenas). As Novidades pedem o InventarIA 1.98.0 ou mais novo, com as Novidades ligadas nele. A de um app desligado fica inativa.
- **Opções**, no fim da janela: **Por cômodo** (a ronda pergunta o cômodo ao começar). Fechado, o título diz o que está ligado.

Uma ronda do app que você mudou tem o **Voltar ao original**; uma criada por você, a lixeira ao lado do **Salvar** (Apagar ronda).

Entre as etapas prontas estão também as vendas e a FIPE do InventarIA, as cotações, a previsão do mês, a conta de luz e o câmbio do GerencIA, o combustível do EconomIA, os livros do OdisseIA e as rotinas atrasadas do CronologIA.

Pela conversa (aqui, no WhatsApp ou numa IA com o conector MCP) também dá: «cria uma ronda da manhã com as tarefas de hoje e a lista do mercado», «tira a etapa da farmácia da ronda da casa», «muda o aviso da ronda da semana para 15 dias», «volta a ronda da casa ao original». A IA mostra o que vai mudar e espera o **Sim**. O modo avançado (O que a IA lê e as etapas livres) fica só aqui na tela.

O **Modo avançado** (em **Mais › Configurações › Opções › Rondas**, desligado de início) deixa escrever **O que a IA lê** em cada etapa e criar **etapas livres**, com qualquer leitura dos apps ligados. É mais poderoso e é onde a IA mais pode errar: uma instrução mal escrita faz ela ler a coisa errada ou inventar. Desligar o modo não apaga o que foi escrito.

Uma ronda é um roteiro pronto que passa pelos apps, **uma pergunta de cada vez**, dentro da Conversa da tela do CorrerIA e também pelo **WhatsApp**. Comece por **Roteiros**: o botão no alto da Conversa ou, no computador, a linha da barra lateral. Em **Mais › Rondas** ficam todas as rondas, para editar, e o aviso de cada uma. O Modo avançado, o horário do aviso, quem recebe e as **Últimas rondas** ficam em **Mais › Configurações › Opções › Rondas**.

Na primeira pergunta de cada assunto, o CorrerIA mostra antes o que já há no app (ou diz que não achou nada, ou que não conseguiu ler o app agora). Uma pergunta que só vale quando há alguma coisa (mudar ou tirar uma rotina, descartar um item) não aparece se o app não tem nada ali. Responda escrevendo ou falando; cada mudança espera o seu **Sim**. **Próxima** segue, **Voltar** repete a pergunta anterior e o **X** sai. **Fotos e PDFs**: mande pelo clipe e diga o que quer. O app do assunto lê o arquivo com a IA dele (tarefas no ResolvIA, compromissos no CronologIA, texto no MemorIA, lista de compras no EconomIA, itens no InventarIA, contas no GerencIA) e o CorrerIA mostra o que achou antes de criar qualquer coisa; cada app precisa do Usar IA dele ligado. A foto que você manda aparece em miniatura na conversa, e a resposta que veio da leitura dela mostra qual foi. A foto é lida uma vez: para outra leitura, mande a foto de novo. Se o app que respondeu não era o do assunto, toque no app certo em **Era para outro app?**, embaixo da resposta: o mesmo arquivo vai para ele. No meio de uma ronda, uma foto ou um PDF que você manda é da etapa: na dos itens e dos consumíveis, o InventarIA lê a foto e cadastra; numa etapa cujo app não recebe o arquivo, a resposta diz isso. Quando a etapa mostra o que há no app, **Abrir no …** leva a ele, já no lugar (o cômodo no InventarIA, as tarefas do cômodo no ResolvIA, as Rotinas no CronologIA); o Voltar do celular volta para a ronda. Uma lista maior do que cabe termina em **e mais N**.

Se o app reiniciar no meio da ronda (uma atualização, a luz que caiu), ela continua de onde parou. A que ficou parada por mais de 12 horas sai sozinha.

Os cômodos vêm do InventarIA. Se ele não responder na hora, a escolha usa os cômodos da última vez que ele respondeu ou os das rondas que você já fez, e diz no alto qual app não respondeu, com **Tentar de novo**. As perguntas desse app ficam de fora até ele voltar.

**Ronda da casa** (escolha o cômodo):

1. **Tarefas** (ResolvIA): *Alguma dessas tarefas já foi feita?* (com tarefas pendentes) · *Tem algo novo para arrumar?*
2. **Rotinas** (CronologIA): *Falta alguma rotina?* · *Alguma rotina precisa mudar?* · *Alguma rotina pode sair?*
3. **Manutenção** (CronologIA): *Alguma dessas manutenções já foi feita?* (com manutenções no cômodo)
4. **Itens** (InventarIA): *Chegou algum item novo?* · *Algum item foi descartado?* · *Algum item foi transferido de cômodo?* · *Quer mandar a foto de algum desses itens?* (com itens sem foto)
5. **Consumíveis** (InventarIA): *Algum desses consumíveis precisa repor?* (com algum acabando) · *Quer adicionar algum consumível?* Com **Consumíveis por cômodo** ligado no InventarIA, aparecem os usados naquele cômodo; sem isso, todos.
6. **Compras** (EconomIA): *Precisa de algo do mercado?* · *Da farmácia?* · *Do pet shop?*
7. **Ligado ou aberto** (a casa do Home Assistant): *Quer mexer em algum desses?* (com algo ligado ou aberto na área do Home Assistant com o nome do cômodo)

Depois da última pergunta, escolha o próximo cômodo: o que está em dia (feito hoje ou dentro do prazo do aviso) fica verde e cada um mostra há quantos dias foi a última ronda.

**Ronda de compras** (antes de sair): a lista (e o que pode sair dela), o que está na hora de repor, os consumíveis acabando, os amados (e os odiados, que nunca entram na lista) (e os que ainda não estão na Reposição do EconomIA), as ofertas, os cupons e em qual loja a lista sai mais em conta, com o carrinho simulado no site dela (*Quer simular o carrinho no site da loja?*).

**Ronda da chegada das compras**: o que da lista foi comprado (e por quanto tempo vai durar, para a reposição e para o InventarIA), o que veio fora da lista, o que já foi reposto, os consumíveis e os itens novos para cadastrar e o gasto para lançar no GerencIA.

**Ronda do mês**: os gastos, as contas a pagar, os recebimentos, os fixos, o saldo do caixa e as faturas do e-mail (GerencIA), os compromissos e as rotinas (CronologIA), as tarefas atrasadas, as que se repetem e as paradas há mais de três meses, para apagar de uma vez (ResolvIA), os itens que saíram (InventarIA), a reposição (EconomIA) e os blocos parados (MemorIA).

**Ronda do patrimônio**: os investimentos (conferir, os que vencem, um novo), as oportunidades de investimento e as milhas (GerencIA), os bens, os itens mais valiosos, os sem valor, os sem foto, as novidades (e conferir de novo quando a última conferência é velha) e os recursos dos equipamentos (InventarIA; com a pergunta *Quer que eu busque os recursos dos que ainda não têm?*).

**Ronda da semana**: as tarefas de hoje, por onde começar, as dos próximos 7 dias e os serviços externos (ResolvIA), a agenda da semana, os aniversários, as manutenções, os equipamentos sem manutenção (com o InventarIA), os remédios, o placar, o prêmio do período (*Qual vai ser o prêmio do placar?*) e o prêmio que falta entregar (CronologIA), os consumíveis que acabam nos próximos 7 dias (InventarIA; *Ponho na lista de compras algum desses?*, com o EconomIA), as contas atrasadas e as horas do mês do Salário por hora (GerencIA).

**Ronda do lazer** (OdisseIA): as séries em andamento (*Viu algum episódio novo?*), os episódios e os jogos que vão sair (um lembrete no CronologIA), o que a casa quer ver (*Já viu algum desses?*) e jogar (*Já jogou algum desses?*), o que está em alta (*Quer pôr algum desses na lista?*), as estreias e as assinaturas em uso (com o GerencIA).

**Ronda do dia** (de manhã): o tempo e a temperatura dos cômodos (Home Assistant), a agenda e os remédios de hoje (CronologIA), as tarefas de hoje e por onde começar (ResolvIA), o que não vai acontecer hoje (**Pular hoje**), o que sai hoje no OdisseIA e o que não responde na casa.

**Ronda da noite** (antes de dormir): o que ficou ligado ou aberto na casa, as luzes acesas e as portas e fechaduras (pelo Home Assistant), os remédios que faltam, as horas de hoje (com o Salário por hora ligado no GerencIA: *Quantas horas você trabalhou hoje?*), o que ficou sem marcar hoje, o que sai hoje no OdisseIA e os compromissos de amanhã.

A IA também responde sobre as rondas («tem ronda atrasada?») e sobre o **histórico da casa**: o que aconteceu num dia com uma luz, uma porta, um sensor ou o consumo de energia (hoje, ontem ou uma data, até 30 dias atrás). Só lê. Com o **Preço do kWh** na **Conta de luz** do GerencIA (lá, Configurações › Integrações; o CorrerIA precisa estar ligado nele), o consumo de energia vem também em reais, como estimativa. O cartão **Casa** daqui mostra o preço que está valendo.

**Ronda das finanças**: as faturas do e-mail para conferir, as contas atrasadas, os lançamentos e os recebimentos do mês, as horas do mês do Salário por hora (*Falta lançar as horas de algum dia?*), o saldo do caixa, os benefícios (e a procura pela IA dos benefícios dos cartões que ainda não têm), quando o mês do caixa fecha, as milhas, as dicas de economia, as assinaturas em promoção e as **assinaturas em uso**: cada assinatura de vídeo paga com quantos títulos a casa quer ver nela no OdisseIA (*Alguma assinatura pode ser cancelada?*).

**Ronda das anotações** (MemorIA): os blocos, as últimas folhas, os horários (quando cada bloco abre sozinho) e os blocos sem horário, os sem categoria, os parados há mais de 60 dias e os arquivados.

**Ronda dos aparelhos** (a casa no Home Assistant): o que ficou ligado ou aberto, o que gasta energia agora (os sensores de consumo, em watts), a energia de ontem (o consumo de cada medidor, com o do dia anterior), as luzes acesas com o brilho e a cor, a temperatura e a umidade de cada cômodo (pelas áreas do Home Assistant), as portas, janelas e fechaduras, as baterias fracas (20% ou menos), o que o Home Assistant não alcança, o aspirador, os equipamentos sem manutenção no CronologIA e os recursos dos eletrônicos (InventarIA).

**Ronda da viagem**: o modo férias (CronologIA), as contas do período (GerencIA), os remédios para levar e as compras para a viagem (EconomIA) e a casa: o que ficou ligado ou aberto, as luzes, as portas e as baterias fracas.

No **Adicionar etapa** do editor também há etapas prontas soltas, de todos os apps: os investimentos, as oportunidades, os fixos, os lançamentos, o saldo do caixa, os recebimentos, as faturas do e-mail, os benefícios, as milhas e as assinaturas em promoção (GerencIA); os bens, os itens mais valiosos, sem valor e sem foto, as novidades e a **Avaliação** dos consumíveis (InventarIA); as repetições, as tarefas de hoje, sem prazo e dos próximos 7 dias e o **Comece por aqui** (ResolvIA); a agenda de hoje, de amanhã e da semana, **Pular hoje**, os remédios, as manutenções, o placar e as férias (CronologIA); os cupons, limpar a lista, **Já repôs** e **Preços** (EconomIA); os blocos, as últimas folhas e os blocos parados (MemorIA); as do OdisseIA (as estreias e o que vai sair); e o que está ligado ou aberto na casa (o Home Assistant).

Cada ronda só mostra as etapas que dá para fazer: o app precisa estar com a opção **CorrerIA** ligada (Mais › Configurações › Integrações, em cada app), e a etapa dos consumíveis pede **Usar consumíveis** ligado no InventarIA. Os cômodos vêm do InventarIA; sem ele, você escreve o nome do cômodo. Sem **Usar cômodos** no ResolvIA, a etapa das tarefas procura o cômodo no nome das tarefas.

**Pelo WhatsApp** (1.41.0): mande **ronda** e o CorrerIA mostra as rondas; responda com o número ou o nome (ou mande direto **ronda da noite**, **ronda da casa cozinha**). Cada etapa chega com os botões **Próxima** e **Sair da ronda**; **voltar** volta uma etapa. O que você responder no meio é da etapa, e as mudanças esperam o **Sim**, como na tela. A ronda feita por lá conta nas Últimas rondas e no aviso. Parada por duas horas, ela acaba sozinha.

Etapas da 1.79.0: **Vantagens dos benefícios** e **Gastos por categoria** (finanças; GerencIA 1.117.0 e 1.118.0), **Quem faz o quê** (semana e mês; ResolvIA 2.122.0), **Voltar num dia certo** (mês: as tarefas que voltam a cada tantos dias, para voltarem toda segunda ou todo dia 5; ResolvIA 2.119.0) e **Lembretes de hoje** (dia e anotações; MemorIA 1.71.0).

Etapas da 1.41.0: **Tempo de hoje** (Ronda do dia; precisa de uma previsão do tempo no Home Assistant), **Casa em dia** (Ronda dos aparelhos: as atualizações pendentes, as automações desligadas e o último backup), **O que mais subiu** e **Projeção** (finanças), **Promoção de verdade** e **Preços de hoje** (compras), **Tarefas paradas** e **Pendências por lista** (semana), **Garantias vencendo** (patrimônio), **O que ver hoje** (lazer e noite) e **Memória da IA** (mês).

A IA também manda **recados** («avisa o Beto que cheguei»: vai para o celular dele, pelo app Home Assistant, depois do Sim), diz a **previsão do tempo** e mostra e apaga as frases da **Memória da IA**.

**Aviso** (Mais › Rondas): cada ronda tem a sua chave no pé do cartão, **Lembrar desta ronda** (na Ronda da casa, **Lembrar de cada cômodo**), com o prazo embaixo: 15, 30 ou 45 dias, ou **Outro** (de 1 a 365). A Ronda da casa começa com 30 dias; as outras, sem aviso. Numa ronda por cômodo, um cômodo atrasado vem marcado na escolha, e o número de atrasados aparece no botão dos **Roteiros**, na linha da barra lateral e no cartão da ronda, e o que está dentro do prazo fica verde; numa ronda sem cômodo, o aviso vale para a ronda inteira (também quando ela nunca foi feita). **Pular** (1.138.0): no dia em que a ronda vence, o cartão dela em **Roteiros** mostra **Pular esta vez** (numa ronda por cômodo, **Pular Sala desta vez**, ou os cômodos que vencem hoje). O prazo volta a contar desse dia sem a ronda ser feita; o cômodo diz «pulada hoje», e o histórico e o relatório não mudam. Os atrasados aparecem no sino do Home Assistant (conferido de hora em hora). No celular: em **Mais › Configurações › Opções › Rondas**, ligue **Avisar no celular** (desligado de início; ligar sem ninguém escolhido começa com você). Embaixo da chave ficam o **Horário** e **Quem recebe**, que valem para todas as rondas; cada pessoa escolhida recebe um aviso por dia, nesse horário, nos celulares ligados a ela no Home Assistant (Configurações › Pessoas), só quando há algo atrasado. **Testar no meu celular** manda um aviso de exemplo para você. Um cômodo que nunca teve ronda só conta depois da primeira vez daquela ronda.

## Atalho no celular

Para abrir o CorrerIA direto da tela inicial do celular (Android), sem passar pelo menu do Home Assistant: em **Mais › Configurações › Opções › Atalho no celular**, toque em **Copiar** embaixo do **Caminho** (algo como `/app/a1b2c3d4_correria`). No app do Home Assistant, abra **Configurações › Aplicativo complementar › Gerenciar atalhos** e, em **Atalho fixado**, escolha o tipo **Painel**, cole o caminho, dê o nome e adicione à tela inicial. O ícone abre o CorrerIA na Conversa. O mesmo cartão existe em todos os apps da família.

## Sobre

Em **Mais**, por último, **Sobre**: a CorrerIA Code, as **Novidades da versão** (o que mudou nesta e, em **Versões anteriores**, nas cinco de antes), os apps da família (com o link de cada um no GitHub) e o meu GitHub. É o mesmo Sobre dos outros apps.

## Custo e privacidade

- A Meta não cobra as mensagens que as pessoas mandam. As respostas do CorrerIA são grátis até 1.000 por mês por número (regra da Meta desde outubro de 2026); depois disso, alguns centavos cada.
- As perguntas e as respostas do WhatsApp passam pelos servidores da Meta. A IA é a do Home Assistant.
- O login das IAs conectadas fica em `/data/mcp.json` (os tokens só como hash), também no backup.
- A ronda que está no meio fica em `/data/ronda_agora.json`, fora dos backups, e some quando ela acaba.
- As chaves do Gemini e do Claude ficam em `/data/config.json` (só para o app; a tela mostra só o fim); o custo estimado do Claude API e do Gemini API, em `/data/custo_ia.json`; a lista de modelos, em `/data/modelos.json` (fora do backup: o app lê de novo). O que os apps mandam pela central vai para o Google ou para a Anthropic, sem IMEI, número de série nem telefone.
- A configuração e as conversas ficam em `/data` (config.json e conversas.json, só para o app) e entram no backup do Home Assistant.

## Busca rápida e mudanças sem salvar

**Abrir tudo e Fechar tudo**: na linha do campo de busca das Configurações, à direita, um toque fecha todos os cartões abertos, de todas as abas (**Fechar tudo**), ou abre todos (**Abrir tudo**); o aparelho lembra, como no toque em cada um. Nas janelas com um campo que fecha, ele fica no alto, à direita do título. Nas Rondas, na escolha da ronda e, no editor, nas Etapas e no Adicionar etapa, ele fica ao lado da busca; nos Quadros, ao lado do **Procurar** (com dois quadros ou mais; com um, numa linha fina no alto), e fecha os cartões dos blocos; nos Gráficos e no **Editar perguntas**, no fim de uma linha fina.

O campo de busca fica no alto das **Rondas**, da escolha da ronda (pelo nome da ronda ou do cômodo), das **Conversas**, das **Configurações** e da **Memória da IA**, e no alto das **Etapas** e do **Adicionar etapa**, no editor da ronda. Ele filtra enquanto você escreve, sem diferenciar acento e maiúscula. Nas Configurações, procura nos cartões de todas as abas. Nas Conversas, procura também dentro das mensagens e mostra o trecho achado. O X limpa o campo e a lista volta inteira.

**Os botões de uma janela** (o **Salvar**, o **Adicionar**, a lixeira) ficam presos no fim dela (1.166.0): numa janela comprida, não precisa rolar até eles.

No editor de uma ronda e no de um quadro, se você mudou algo e toca no X, fora da janela ou no Voltar, o app pergunta **Salvar as mudanças?**: **Descartar** fecha sem salvar e **Salvar** salva. Tocar fora da pergunta continua editando; o Voltar de novo fecha sem salvar.

**Aba nova pela barra lateral**: no computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova do navegador, dentro do Home Assistant.

## Segurança

O Home Assistant só deixa o CorrerIA abrir as pastas dele (`/data`, `share/correria` e `media/correria`), a Memória da IA (`share/familia`), o certificado em `ssl`, só para ler, e o que os outros apps deixam em `share` para ele. O Chrome virtual só abre o perfil dele: não enxerga as pastas da casa.
