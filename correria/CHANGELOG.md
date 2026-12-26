# Mudanças

## 1.171.0

- **Baterias fracas**: ao lado de quanto falta, o quadro mostra a pilha do aparelho, como «12% · CR2032». O tipo vem do InventarIA
  1.227.0, com **Usar aparelhos do Home Assistant** ligado nas Configurações dele. Lá, o Agora põe a pilha na lista de compras.

## 1.170.2

- **Quadros de lista**, como **Compromissos de amanhã**, **Próximos 7 dias**, **Faturas**, **Promoções** e **Lembretes**: paravam
  no oitavo item, sem avisar. Agora a última linha diz quantos há além dos que aparecem, como «E mais 5».
- **Saúde da casa, O que acaba e O que piorou**: com um app parado, diziam que estava tudo bem. Agora dizem o nome dele, também
  nos sensores, e se acertam cerca de um minuto depois de ele voltar. Os quadros da agenda e das contas também voltam nesse tempo.
- **Adicionar**: se o app não salvou, aparece «O EconomIA não salvou. Tente de novo.» A janela que ficou em branco porque o app
  parou agora fecha com o **Esc**, com o **Voltar** ou com um toque.
- **E-mails do governo**: se o CorrerIA reiniciava logo depois de receber um e-mail, ele aparecia duas vezes na Conversa.

## 1.170.1

- **App que não responde**: o **Hoje nos apps** e o quadro **Atenção agora** dizem o nome dele. Antes, com um app parado, o quadro
  podia dizer que estava tudo em dia.
- **Tela cheia**: com o CronologIA parado, a tela ficava toda em branco. Agora ela diz que ele não respondeu e mostra o **Sair
  da tela cheia**. Quando ele volta, o painel abre sozinho.
- **Adicionar**: a janela de um app parado ficava em «Abrindo…» para sempre. Agora ela fecha e avisa. O **Esc** também fecha a
  janela do CronologIA, do ResolvIA e do MemorIA.
- **Quadros dos apps**: num dia cheio, o quadro de Manutenções ou o de Garantias dizia que não havia nenhuma. Agora eles leem
  tudo o que cada app manda, e não só as 8 primeiras linhas.
- **O que há nos quadros**: quando você pergunta à IA, ela lê também o **Saldo e mês**, a **Lista de compras** e os outros
  quadros dos apps. Antes, ouvia que não havia nada para mostrar.
- **O que piorou no mês**: ver mais episódios ou economizar mais não conta como piora.
- **Lista de compras e Benefícios**: no quadro, o nome do produto aparece inteiro, o preço vem sem vírgula sobrando, e a data,
  como 25/12/2027.
- **Conversa, rondas e IAs conectadas**: o que o app continua a fazer com uma opção desligada não some mais. É o caso da
  reposição do EconomIA, das faturas por e-mail do GerencIA e das férias do CronologIA.
- **Conversa e IAs conectadas**: quando a IA erra um campo do pedido, ela recebe de volta o que corrigir. Antes, o pedido
  falhava ou era feito sem aquela parte, sem aviso.
- **Nota fiscal em parcelas**: lançada logo que o GerencIA volta, a soma das parcelas dá o total certo.
- **Conversa e Últimas mudanças**: o que foi feito aparece sem o código do compromisso, da conta, do item ou do título. Quando
  um app não responde, a Conversa diz se dá para tentar de novo ou se é melhor conferir no app antes.
- **Sensor Hoje nos apps**: a lista dele traz itens de todos os apps, mesmo quando um deles tem o dia cheio.
- **Resumo do mês**: no documento do Google e no Gemini Notebook, cada número vem com o nome e a unidade, como nos Gráficos.
- **Número de série**: «Série ABC12345» também fica de fora das planilhas, dos documentos e do Gemini Notebook.

## 1.170.0

- **E-mails do governo**: os avisos do governo que chegam no seu Gmail viram mensagem na Conversa e no celular. Cada
  mensagem traz o resumo, o valor e o vencimento. Vem desligado. Para ligar, vá em **Mais › Configurações › Integrações**, em
  **Conta do Google**: o cartão mostra os passos.
- **O que não chega por e-mail**: a multa e a Carteira de Trabalho avisam só pelo aplicativo do governo.
- **Pôr nas contas** e **Pôr no calendário**: embaixo da mensagem, um toque e o Sim levam a conta para o GerencIA ou o prazo
  para o CronologIA. O mesmo botão tira. Nada é lançado nem pago sozinho.
- **De quem**: vale todo endereço .gov.br. Em **Outro**, acrescente os que quiser, como o da empresa do pedágio. O app lê só os
  e-mails de quem está marcado.
- **Conferir a cada**: 15 minutos, 1 hora, 1 dia ou o tempo que você escolher. O **Conferir agora** procura na hora.
- **E-mail falso**: o que se diz do governo e não passa na conferência do Gmail vira um alerta na Conversa. Os links dos e-mails
  nunca aparecem, e ao lado do nome de quem mandou vem o endereço do órgão, conferido pelo Gmail.
- **Conversa**: uma mensagem que chega sozinha não leva mais para o fim quem está lendo o começo da conversa.

## 1.169.0

- **Conta do Google**: as listas da casa em planilhas do seu Google Drive, sempre em dia: lançamentos, investimentos, itens da
  casa, lista de compras, tarefas e agenda. Vem desligada. Para ligar, vá em **Mais › Configurações › Integrações**, em
  **Conta do Google**: o cartão mostra os passos.
- **Resumo do mês e MemorIA em documentos**: no mesmo cartão, o resumo de cada mês e os blocos do MemorIA que você escolher
  viram documentos do Google.
- **Quando atualizar**: todo dia, toda semana, só quando você pedir ou a cada quantos dias quiser. O **Atualizar agora** faz
  na hora, e a Conversa também: «atualiza a planilha de tarefas».
- **Gemini Notebook**: os passos para ligar ficaram mais curtos, pelo **Modo pessoal** do Google. Um telefone escrito no meio
  de uma frase também fica de fora do que vai para o notebook.
- **IA que quer se conectar**: numa conversa longa, o pedido agora aparece embaixo da última mensagem. Antes ficava no alto,
  fora da vista.
- **Quem aprova uma IA**: deixar uma IA se conectar, ou trocar **Só ver** por **Ver e mudar**, agora é só de quem administra o
  Home Assistant.
- **Gráficos**: num quadro de números, um nome de duas linhas não desce mais só o número dele: os números ficam na mesma
  altura.
- **Conversa**: entende melhor os pedidos das novidades dos outros apps, como quanto resta de um remédio, de quem é a vez e a
  nota de uma loja no Reclame Aqui.
- **Teclado**: nos campos dos cartões de **Configurações**, o Enter salva.
- **Chrome virtual**: cada atualização do CorrerIA traz o Chrome mais novo, com as correções de segurança. Nos computadores
  Intel e AMD, esta baixa uns 220 MB a mais.
- **Chrome virtual e o painel**: um site aberto no Chrome virtual não consegue mais mandar pedidos ao CorrerIA.
- **Google, Claude, WhatsApp e YouTube**: quando a internet cai no meio de uma resposta, a tela diz quem não respondeu.
- **WhatsApp**: uma foto, um PDF ou um áudio que chega pela metade não é mais guardado como se estivesse inteiro. O CorrerIA
  pede para mandar de novo.

## 1.168.0

- **Aprovar no celular**: quando uma IA conectada pede para abrir uma porta ou mexer no alarme, o celular pergunta: **Sim**
  ou **Não**. Sem o Sim em 5 minutos, nada acontece. Vem desligado. Para ligar e escolher **Quem aprova**, vá em
  **Mais › Configurações › Opções**, em **IAs conectadas**.
- **Mapa da Tela cheia**: no alto de **Mais › Quadros**, um desenho mostra o que está em cada lugar da Tela cheia. Toque num
  lugar para ver os quadros de lá.
- **InventarIA: por fazer**: um quadro pronto com as notas por lançar e as novidades para ler. Está em **Mais › Quadros**, no
  **Novo quadro**.
- **Consumíveis e garantias**: o «mais» no fim do quadro não conta mais as notas e as novidades do InventarIA.
- **Portas e alarme**: um pedido escrito com letras escondidas, ou de outro alfabeto, também espera o Sim.

## 1.167.0

- **App parado**: quando um app da casa fica 30 minutos sem responder, aparece um aviso no sino do Home Assistant. O aviso
  some quando o app volta. Vem ligado. Para desligar, vá em **Mais › Configurações › Opções**, em **Avisos**.
- **Modelo novo de IA**: quando sai um modelo do Claude ou do Gemini, uma linha na Conversa e nos Gráficos diz o nome. O
  toque abre a lista de modelos. Para receber também no celular, ligue em **Avisos**.
- **O mais novo**: com essa opção, no alto da lista de modelos, o app troca sozinho quando sai um novo do mesmo tipo. Se o
  preço muda, a Conversa e os Gráficos mostram o de antes e o de depois.
- **Melhor custo-benefício**: na lista de modelos, uma etiqueta mostra o indicado de cada IA.
- **Relatório**: no **Filtros**, a ronda agora se escolhe em botões, todas à vista. Com todos os cartões escondidos, o
  **Baixar PDF** fica desligado.
- **Ordem dos cartões**: ao arrastar, o espaço que abre é do tamanho certo, e a lista rola até o fim. O cartão que hoje está
  sem dados guarda o lugar.
- **Gráficos**: com todos os cartões escondidos, a tela diz onde mostrar de novo.
- **Backup**: as rondas que você pulou também entram no backup.
- **Conversa**: sem mensagens, a tela agora abre no começo. Num celular pequeno, a saudação ficava fora da vista.
- **Escolhas**: com uma lista aberta, a tela não se refaz mais por baixo, e o toque na opção sempre vale. Uma chave
  recém-ligada também não aparece mais desligada por uns segundos.

## 1.166.0

- **Só ver**: ao aprovar uma IA, escolha o que ela pode fazer: **Ver e mudar** ou **Só ver**. Em Só ver, ela lê os apps e
  não muda nada. Para trocar depois, vá em **Mais › Configurações › MCP**, em **Conectados**. As que você já tinha
  continuam em Ver e mudar.
- **Desconectar todas**: com duas ou mais IAs conectadas, um botão embaixo da lista tira todas de uma vez. Só para quem
  administra o Home Assistant.
- **Rondas**: se o app reiniciar no meio de uma ronda, ela continua de onde parou, na tela e no WhatsApp.
- **Criar backup sozinho**: vem ligado. Toda semana, um backup na pasta share. Com menos de 2 GB livres, ele espera. Para
  desligar, vá em **Mais › Configurações › Dados**.
- **Ordem dos cartões no Relatório**: no fim do Relatório, mude a ordem dos cartões e esconda os que você não usa. O PDF
  sai igual à tela.
- **Novidades da versão**: em **Mais › Sobre**, o que mudou nesta versão e nas cinco de antes.
- **Salvar sempre à vista**: nas janelas de Rondas e de Quadros, o **Salvar** e a lixeira ficam presos no fim da janela e
  não somem ao rolar.
- **Avisos**: no celular, com uma janela aberta, o aviso aparece no alto e não cobre os botões.
- **Letras**: no tema claro, os avisos em amarelo ficaram mais fáceis de ler; no pedido de uma IA, o código também.

## 1.165.1

- **Estreias de hoje**: a ronda conta também os filmes da lista que estreiam hoje, com o OdisseIA 0.85.0 ou mais novo.

## 1.165.0

- **Proteção**: o Home Assistant só deixa o app abrir as pastas dele e rodar os programas de que precisa. O Chrome
  virtual não enxerga as pastas da casa.
- **Toque**: no celular, ficou mais fácil acertar os botões e as linhas pequenas. A área do toque cresceu; o tamanho, não.
- **Letras**: o coral e o laranja no tema claro e o vermelho no tema escuro ficaram mais fáceis de ler.
- **Apps desligados**: o nome de um app desligado ficou mais fácil de ler.

## 1.164.0

- **Falar pelo Gemini**: com a chave do Gemini, a **Fala para texto** (Configurações › Integrações › Falar) tem mais uma
  opção, o **Gemini API**. Vale para o microfone da Conversa e para os áudios do WhatsApp. O áudio vai para o Google; no nível grátis, o Google usa o áudio para melhorar os produtos dele.
- **Nos outros apps**: cada um também pode usar o Gemini daqui para o Falar. O limite do dia fica em **Chaves para os
  apps**, em **Falas por dia**.

## 1.163.0

- **Instalar e atualizar**: o app chega montado, e o seu Home Assistant só baixa. Atualizar fica mais rápido, e a
  versão nova só aparece quando já dá para instalar.

## 1.162.0

- **Vamos começar**: sem nenhuma IA ou sem nenhum app ligado, a Conversa mostra um cartão só, igual nos 8 apps, com o passo que falta.
- **Tecla /**: no computador, leva o cursor ao **Procurar** da tela; numa tela sem ele, vai para o das conversas. A dica aparece no campo.

## 1.161.0

- **Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra. Recolhido, o **Nova conversa** continua à mão; as conversas voltam com o menu aberto.

## 1.160.4

- **Relatório**: o período, a ronda e o **Mostrar histórico** ficam no **Filtros**, que fecha pelo título. O **Baixar PDF** fica fora, sempre à vista.
- **Sobre**: os cartões **Por que CorrerIA?** e **Os apps** voltam a fechar pelo título, com a seta, e o **Fechar tudo** fica no alto.
- **Gráficos**: agora só mostram. Saíram os links **Abrir** dos apps.
- **Câmera**: quando ela não abre, o aviso é curto e traz o **Escolher foto**.

## 1.160.3

- **Aparência**: os cantos dos quadros, dos botões e dos campos e a chave de ligar têm a mesma medida nos 8 apps.

## 1.160.2

- **Conversa**: se a conexão cai enquanto a IA pensa, como ao bloquear o celular, a resposta aparece quando ela volta. Antes, a mensagem voltava para o campo, e mandar de novo a punha em dobro. Numa ronda, o **Próxima** não pula etapa.
- **Quadros em cartões**, no celular: o nome aparece inteiro e o número fica embaixo dele, com a letra maior. **Entrou no mês** saía cortado, e **R$ 14.759,50** ficava miúdo.
- **Listas**: o nome comprido de uma tarefa, de uma pessoa, de um aparelho ou de um app aparece inteiro, em mais de uma linha.

## 1.160.1

- **Nova ronda**: se a conexão cai na hora de salvar e você toca em **Salvar** de novo, a ronda entra uma vez só. Antes, podia aparecer em dobro.
- **Procurar**: acha as palavras em qualquer ordem nas conversas, nas etapas prontas das rondas e nas **Configurações**. «chave casa» acha a conversa que fala da **chave da casa**.
- **Botões de escolha**: a última, quando sobra sozinha numa linha, ocupa a linha toda. No celular estreito, a letra dos botões com ícone não fica mais miúda.

## 1.160.0

- **Dados**: **Importar**, **Versões anteriores**, **Ver backups** e **Começar do zero** aparecem só para quem administra o Home Assistant. Exportar e criar backup continuam para todos.
- **Modelo do Gemini**: a lista mostra cada modelo uma vez só. O Helium aparecia em dobro, e **o mais capaz** e **o mais barato** tinham sumido do lado dos nomes. Os Omni, que criam vídeo, saíram.
- **Falar**: com o Home Assistant reiniciando, o cartão diz que ele não respondeu e volta sozinho. Antes, dizia por 5 minutos que a casa não tinha fala para texto.
- **Sessão do Home Assistant**: quando ela expira, a tela pede para recarregar a página. Se o CorrerIA não responde, a tela diz isso e tem o **Tentar de novo**.
- **Conector MCP**: uma IA se conecta também quando o primeiro endereço do site dela não responde, como numa casa sem IPv6.
- **Relatório**: se os dados das rondas não abrirem, a tela e o PDF dizem isso, em vez de mostrar uma casa sem nenhuma ronda feita.
- **Disco cheio**: a resposta da IA aparece mesmo quando não há lugar para guardar o Uso da IA.

## 1.159.1

- **Nota fiscal parcelada**: o gasto que o InventarIA lança no GerencIA soma o total da nota. Uma nota de R$ 100,00 em 3 vezes entrava como R$ 99,99. Precisa do GerencIA 1.192.0 e do InventarIA 1.216.0.
- **Quadro Consumíveis e garantias**: mostra só os consumíveis que acabam e as garantias que vencem, também com o InventarIA 1.215.0.
- **Hoje nos apps**: as notas por lançar, as novidades para ler e os recalls do InventarIA têm cada um o seu ícone.

## 1.159.0

- **Modelo da IA**: em **Configurações › Integrações**, o campo **Modelo** do **Gemini** e do **Claude** mostra sozinho os modelos novos do Google e da Anthropic, sem esperar uma versão do app. Ao escolher um, o CorrerIA faz um teste antes de trocar: se o modelo não funciona com a sua chave, continua o de antes.
- **Modelo que sai do ar**: outro entra no lugar na hora, e a frase embaixo do campo diz qual saiu e qual entrou. Nos outros apps, não há nada para mudar.
- **Uso da IA**: quando falta o preço de um modelo novo, o cartão diz o nome do modelo e que o custo não está somado.
- **Outro**: em **Guardar as conversas por** e **Recolher a Conversa sozinha**, o **Outro** aceita o número que você quiser, de 1 a 3650 dias e de 1 a 120 minutos. O número só vale depois do **Salvar**.
- **Relatório**: o **Período** virou botões, com os nomes dos outros apps. O **Outro** abre o **De** e o **Até** no calendário. O **Baixar PDF** usa as mesmas datas.
- **Rondas**: no **Editar ronda** e na **Nova ronda**, o **Nome** fica sempre à vista. O **Por cômodo** foi para **Opções**, no fim da janela.
- **Novo quadro**: o **Nome do quadro** é o primeiro campo.
- **Botões de escolha**: as linhas ocupam a largura toda, também quando sobra um botão só na última.
- **Procurar pelo teclado**: no computador, a seta para baixo passa por todos os encontrados, de um cartão para o outro. As setas para o lado andam entre os botões da linha. O **Tab** pula a lista e vai para o que vem depois.
- **Ícones**: no celular, os botões do **Tema** e do **Agrupar por** voltaram a ter ícone. O **Adicionar e abrir outro** tem a altura dos outros botões.
- **Campos de número**: o que você escreve no **Outro** das rondas e dos quadros não se perde mais quando a tela se atualiza.

## 1.158.0

- **Mensagens não lidas**: um número em vermelho ao lado da **Conversa** diz quantas respostas você não leu, como o Resumo do dia ou a resposta que chegou com você em outra tela. Na lista, cada conversa mostra as dela. No celular, o número fica no botão **Conversas**.
- **Conector MCP**: uma IA de fora não abre porta, portão nem garagem e não mexe no alarme. Ela diz para pedir na **Conversa**, onde a mudança espera o **Sim**.
- **Conectar uma IA**: o aviso no sino do Home Assistant diz de onde vem o pedido, como «Claude (claude.ai)». Se quem aprovou a conexão saiu do Home Assistant, a IA não entra mais. Em **Conectados**, a linha dela diz isso em vermelho.
- **Sim**: vale só para a mudança que está em cima do botão. Se outra foi pedida noutra tela, nada é feito, e a conversa mostra a de agora. No WhatsApp também.
- **Dados**: se o arquivo dos dados estragar, o app volta à última versão boa e avisa no alto da **Conversa**. Sem nenhuma versão boa, nada é gravado por cima até você restaurar, importar ou começar do zero.
- **Backup**: restaurar não traz de volta uma IA que você desconectou. O **Exportar** diz que o arquivo leva as chaves do WhatsApp, do Gemini, do Claude e do YouTube. E o arquivo escolhido em **Importar** não se perde mais quando a tela se atualiza.
- **Sem conexão**: a tela diz isso em português, com o **Tentar de novo**, e carrega sozinha quando a conexão volta. Quando só uma parte não carrega, o porquê aparece no lugar dela.
- **App travado**: um app da casa que não responde não segura mais o CorrerIA. A tela abre em até 4 segundos, e **Integrações › Apps** diz qual não respondeu.
- **Resumo do dia e aviso das rondas**: se um deles falha na hora marcada, o app tenta de novo a cada 10 minutos, por 2 horas.
- **Erros**: a falha da IA, do **Falar**, do WhatsApp ou do Home Assistant agora vem em português, com o que fazer.
- **Conversa**: uma conversa apagada volta com o **Desfazer**, por 6 segundos. Sem nenhum app ligado, a tela mostra os três passos para ligar um. No celular, o título não fica mais por baixo dos botões.
- **Roteiros**: a tela de começar uma ronda tem esse nome também no celular. Os cômodos atrasados ficam em vermelho, também no número do menu do lado, e o número dentro do anel aparece inteiro.
- **Rondas**: no **Editar ronda**, cada etapa é uma linha com o nome, a pergunta e o ícone do app. O toque na linha abre os campos. A chave do aviso agora se chama **Lembrar desta ronda**.
- **Quadros**: no **Novo quadro**, os quadros prontos ficam em grupos que fecham, com o **Procurar** em cima. O ícone de cada bloco mostra o lugar na Tela cheia. Com dois aparelhos abertos, um não apaga mais o que o outro mudou.
- **Números dos quadros**: uma porta aparece como «aberta» ou «fechada», e o tempo sai em português. Um número pequeno não vira mais 0, e o número comprido cabe no cartão.
- **Gráficos**: os cartões da casa dizem cada coisa uma vez só. As **Cotas das integrações** dizem quanto resta, como «Restam 202 neste mês».
- **Relatório**: o **Em dia** conta só o que tem prazo, como «3 de 6», na tela e no PDF. No PDF, cada folha diz de que relatório é.
- **Buscas**: quando nada aparece, a frase é a mesma em todo lugar, com o **Limpar** embaixo. No computador, a seta para baixo leva ao primeiro resultado. A palavra procurada continua marcada quando a tela se atualiza.
- **Configurações**: em **Integrações › Apps**, cada app tem o próprio ícone, e a frase embaixo diz o que a Conversa faz. As caixas de escolha da **IA** têm de novo a setinha, e o nome do modelo aparece inteiro.
- **Janelas**: o título e o X ficam sempre à vista enquanto você rola.
- **Ícones**: os mesmos desenhos dos outros apps, como o do **Relatório**, o do **Baixar** e o do **Testar no meu celular**.
- **Celular estreito**: os campos e os botões não encostam mais na borda.
- **Tema claro**: o verde do **Ligado**, o verde das cotas e o azul da chuva se leem bem.
- **Logo**: o nome aparece inteiro também no tema escuro do Home Assistant.
- **Gemini Notebook**: os passos dizem o que pular no **Modo pessoal** do Google.
- **Home Assistant**: o app pede a versão 2025.8 ou uma mais nova, a primeira em que a IA lê fotos e PDFs.

## 1.157.0

- **YouTube na Tela cheia**: nada no player abre o navegador nem sai da Tela cheia. O título e o logo do YouTube não abrem mais uma aba nova.
- **Próxima**: um vídeo aberto da busca ou dos Recentes leva os de baixo como fila. O botão **Próxima**, no alto, passa para o seguinte, e no fim de um vídeo o seguinte começa sozinho. O título acompanha o vídeo da vez.
- O vídeo que não toca fora do YouTube mostra **Outro vídeo** e, com o Chrome virtual ligado, **Assistir no Chrome virtual**, no lugar do Assistir no YouTube.

## 1.156.0

- **Uso da IA** (Configurações › Integrações): no computador, o cartão ocupa a largura toda. O histórico fica à esquerda, e os **Últimos pedidos** à direita, já abertos.

## 1.155.0

- **Adicionar**: com um app que ainda não foi aberto desde a instalação, o **Voltar** do cadastro que abre volta para o CorrerIA, em vez de sair dele.
- **Cartões fechados**: todos com a mesma altura, a mesma dos outros apps, com o título no meio.
- **Abas com ícone também no celular**: as abas de Configurações.
- **Chrome virtual**: fecha sozinho depois de 20 minutos sem ninguém mexer no mouse, no teclado ou na tela, também com ele aberto na Tela cheia. Um vídeo tocando nele conta como uso. Com o YouTube fixado, volta ao player do YouTube; solto, recolhe. O Chrome virtual desliga na hora e para de gastar o processador.
- **Botões de escolha no celular**: quando quatro ou mais opções não cabem numa linha, elas vão para duas colunas, com o ícone e a letra de sempre. Antes, a letra diminuía e o ícone sumia.

## 1.154.0

- **Cor das pessoas**: no **Quem recebe** (do Resumo do dia e do aviso das rondas), cada pessoa aparece na cor que tem na CronologIA, com o pontinho no botão e, escolhida, o fundo clarinho nessa cor. Quem não está na CronologIA fica como antes.

## 1.153.1

- **Caixas de seleção**: o nome de cada grupo de opções (por exemplo, os grupos de contas e cartões) aparece sem letras maiúsculas, no mesmo tamanho dos títulos dos campos dos outros apps.

## 1.153.0

- **Mais › Rondas** e **Quadro**: os botões de escolha (os dias, o tempo de troca) ficam do tamanho e da letra dos outros botões de escolha dos apps. O **Outro** abre um campo de número sem as setinhas do navegador, com o teclado de números no celular; o que não é número sai ao digitar.
- **Uso da IA**, **YouTube** e **Tela cheia**: os nomes pequenos (Custo do mês, Hoje, a cota do YouTube, o tempo e os dados do voo) aparecem sem letras maiúsculas.
- **Configurações**: 18 px entre um campo e outro, como nos outros apps; o campo do número de cada pessoa tem a altura dos outros campos.

## 1.152.3

- **Uso da IA**: a **Conversa** agora se chama **Conversa por chat**.
- **Uso da IA › Agrupar por › Tipo**: os pedidos dos apps feitos antes da 1.152.0, que não diziam o que eram, aparecem como **Pedidos antigos sem descrição**, com o nome do app (por exemplo, «Pedidos antigos sem descrição (EconomIA)»). Os pedidos novos já aparecem pelo nome de cada um, como «Achar os benefícios do clube de uma loja».

## 1.152.2

- **Abrir e fechar um cartão** (nos Gráficos, no Agora e nas Configurações): o título tocado fica no mesmo lugar da tela; antes, a tela subia e o cartão sumia de vista.
- **Gráficos › Uso da IA**: o **Tokens por tipo** fica embaixo do **Custo por app** e do **Claude e Gemini**, na largura do cartão, com o nome de cada tipo inteiro.

## 1.152.1

- **Uso da IA**: nomes que dizem o que gerou o custo: «Achar parecidos» do EconomIA virou **reconhecer o mesmo produto nas lojas e ofertas**; «Achar o app certo» virou **Entender de qual app é cada pergunta**; «pedidos do app» virou **pedidos sem descrição** (os pedidos de antes desta versão, em que o app não dizia o que pedia).
- **Configurações › Integrações › IA**: a chave «Usar o Gemini para achar o app certo» agora se chama **Entender de qual app é cada pergunta**. Ela só aparece quando quem responde na Conversa é a IA do Home Assistant.
- **Chaves para os apps**: o limite «Achar parecidos por minuto» agora se chama **Comparações de produto por minuto**.
- **Gráficos › Uso da IA**: saiu o gráfico **Custo por dia**. Ficam o custo por app, os tokens por tipo e a parte do Claude e do Gemini, lado a lado no computador.

## 1.152.0

- **Gráficos**: o novo cartão **Uso da IA** mostra o custo do mês (com a previsão até o fim do mês), os tokens e os pedidos do mês e o custo de hoje. Embaixo, quatro gráficos: o custo por app, os tokens por tipo, quanto foi do Claude e do Gemini e o custo de cada dia do mês. Ele entra na Ordem dos cartões e só aparece quando há custo no mês.
- **Uso da IA**: os pedidos que os apps fazem à IA pelo CorrerIA mostram o que foi pedido, como «GerencIA: Ler holerite (Gemini)». Antes, todos se chamavam «perguntas à IA», o que parecia ser a Conversa. No Agrupar por Tipo, a conversa de outro app entra junto da Conversa. Os pedidos de antes desta versão aparecem como «pedidos do app».
- **Uso da IA**: trocar o Agrupar por ou fechá-lo não faz mais a tela pular para o alto.
- **Uso da IA**: saiu a parte **Em 7 dias**. O custo do mês já mostra os tokens e os pedidos de cada tipo, e os Últimos pedidos mostram os últimos.
- **Uso da IA**: os sites onde ver o consumo e o saldo (Google AI Studio e Claude Console) ficam em **Onde ver o consumo e o saldo**, recolhido.
- **Uso da IA**: o título do custo agora é **Custo do mês do Claude API e do Gemini API**.

## 1.151.0

- **Uso da IA**: o custo do mês ganhou o **Agrupar por**: **App e tipo** (uma linha para cada, como antes), **App** (quem gasta), **IA** (Claude ou Gemini) e **Tipo** (Conversa, Perguntas à IA, Resumo e os outros). O aparelho lembra a escolha.
- **Uso da IA**: toda linha diz de qual app ela é, também as do próprio CorrerIA («CorrerIA: Conversa (Gemini API)»), e mostra quantos pedidos somou no mês. «WhatsApp» virou **Responder no WhatsApp** e «Resumo» virou **Resumo do dia e da semana**.
- **Uso da IA**: saiu a frase «A lista é deste mês. Estimado com os preços de…» embaixo do custo.
- **Nota fiscal do InventarIA**: o banco e a categoria do GerencIA chegam com a cor deles.

## 1.150.1

- **Gráficos**: o cartão **Cotas das integrações** volta a aparecer. Quando um dos apps não respondia, a leitura inteira das cotas falhava e o cartão sumia; agora o app que não responde só fica de fora. Sem nenhuma cota lida, o cartão diz por quê e tenta de novo em 1 minuto.
- **F2**: abre o **Adicionar** em qualquer tela (antes, fora das Rondas e dos Quadros, abria a Nova conversa).
- **Nota fiscal do InventarIA**: com o GerencIA sem responder, lançar o gasto mostra o aviso certo em vez de dar erro.

## 1.150.0

- **Tela cheia (bipar NF-e / NFC-e de qualquer lugar)**: agora basta bipar o QR Code ou a chave de 44 dígitos no modo **Tela cheia**, independente de onde esteja o foco na tela (agenda, relógio, cartões, *Pedir algo…* ou *Conversar*), para abrir direto a janela de **Nota fiscal** do InventarIA já carregando a nota.

## 1.149.1

- **Padrão de faixa de alerta (`PADROES.md`)**: atualizado o aviso do topo (`.aviso-topo`) e incluídas as classes de faixa de alerta e alerta retrátil da família.

## 1.149.0

- **Tela cheia › Pedir algo (bipar QR Code / chave de NF-e ou NFC-e)**: ao bipar ou colar um link de QR Code da SEFAZ ou uma chave de 44 dígitos no campo **Pedir algo…** da Tela cheia, o CorrerIA abre direto a janela de **Nota fiscal** do InventarIA já carregando a nota — sem passar pela IA.
- **Adicionar direto sem pedir «Sim» na lista de compras**: incluído o campo `produto` na regra de criação imediata (`cria_na_hora`), para que pedidos claros como «adiciona na lista de compras: …» entrem na hora com botão **Desfazer**.

## 1.148.0

- **Ponte InventarIA ↔ GerencIA para notas fiscais**: novas rotas autenticadas `/api/central/gerencia/opcoes` (lista contas, cartões e categorias de despesa do GerencIA) e `/api/central/gerencia/lancar` (lança a despesa da NF-e/NFC-e no GerencIA direto da importação no InventarIA).

## 1.147.5

- **Chrome virtual (tela cheia só na aba da nota fiscal)**:
  - Ao abrir uma nota fiscal pelo InventarIA (`/api/central/chrome/abrir`), o Chrome virtual entra automaticamente em **tela cheia** na aba da nota (ocultando a barra de abas, YouTube, barra de endereço e botão `+`) e desativa o popup de tradução automática (`--disable-features=Translate`).
  - Nova rota `/api/central/chrome/restaurar`: ao sair ou fechar a nota no InventarIA, o Chrome virtual sai da tela cheia e fecha as abas temporárias da SEFAZ, devolvendo o navegador normal.

## 1.147.4

- **Chrome virtual (leitura de NFC-e detalhada)**: ao ler uma nota aberta pelo InventarIA, o Chrome virtual agora prioriza a aba da **consulta detalhada** (`Nfe_DetalheCert.aspx` / consulta completa) e, quando só a nota resumida já está aberta (após você concluir a validação), aciona automaticamente **Ver NFC-e detalhada** para trazer os códigos de barras (EAN) dos produtos — com fallback seguro para a tela resumida se a nova aba não abrir.

## 1.147.3

- **Textos e limpeza (revisão `CO1–CO5`)**: trocado jargão («APIs» / «AirLabs» / «cotas gratuitas») por «integrações» e «limites» nos quadros, gráficos e rondas; removido o código morto do antigo modal de cupom fiscal em `www/app.js` (que já vive no InventarIA).

## 1.147.2

- **Cotas das integrações (AirLabs na CronologIA)**: a ferramenta `correria_cotas` agora descreve explicitamente a cota mensal da **AirLabs na CronologIA** (além de Gemini Notebook e Chaves para os apps), e atualizar os **Gráficos** força a releitura das cotas e da lista de ferramentas dos apps conectados para refletir imediatamente integrações recém-ativadas.

## 1.147.1

- **Cotas das integrações (Gráficos e Quadro)**: corrigido um erro ao ler a cota do **YouTube** (`cota_hoje` sem data) e do **Gemini Notebook** (`NOTEBOOK` em vez de `NB`) que impedia o cartão **Cotas das integrações** de aparecer nos **Gráficos** e no **Quadro** quando o YouTube ou o Gemini Notebook estavam configurados.

## 1.147.0

- **Gráficos › Cotas das integrações**: novo cartão direto na aba **Gráficos**, igual ao quadro **Cotas das integrações** (sem duplicar se você já adicionou o quadro; configurável em **Ordem dos cartões**).
- **Cupom fiscal (NFC-e) movido para o InventarIA**: removido dos menus do CorrerIA (agora abre pelo **InventarIA** e aparece em **+ Adicionar › InventarIA › Cupom fiscal (NFC-e)**). O CorrerIA passa a fornecer o Chrome virtual pela rede interna (`/api/central/chrome/*` e `share/correria/chrome.json`) para o InventarIA abrir e ler a nota.

## 1.146.2

- **Cupom fiscal (NFC-e)**: corrigido o ícone do botão **Importar XML / HTML** (usava um nome de ícone inexistente) e adicionados ícones nos botões de seleção rápida na revisão dos itens.

## 1.146.1

- **Cotas das integrações (Quadro e Gráficos)**: agora inclui também os limites diários de **Chaves para os apps** (Perguntas e Pesquisas) além do **Gemini Notebook** e **YouTube**, mostrando até 14 integrações no quadro.
- **Ícones dos novos quadros**: ícones próprios no seletor para **Atenção agora** e **Amados e odiados**.

## 1.146.0

- **Novas etapas nas Rondas**:
  - **Voos da viagem** (CronologIA — AirLabs), já incluída na **Ronda da viagem**.
  - **Conferir preço de mercado** (InventarIA), já incluída na **Ronda do patrimônio**.
  - **Cotas das integrações** (CorrerIA + apps), já incluída na **Revisão do mês** (só aparece quando alguma API gratuita chegar a 80% ou mais).
  - **Amados e odiados** (InventarIA), já incluída na **Ronda da chegada das compras**.
- **Novos templates de Quadros**:
  - **Atenção agora**: painel único reunindo só o que está atrasado agora (remédios, rotinas, contas e tarefas).
  - **Amados e odiados**: lista rápida dos itens amados (em verde) e odiados (em vermelho) do InventarIA.
- **Faixas coloridas de cota**: o mesmo visual colorido do YouTube (verde, aviso e vermelho com barra de uso) agora aparece também no cartão **Gemini Notebook** (fontes no notebook, incluído também no quadro **Cotas das integrações**) e no cartão **Chaves para os apps** (perguntas e pesquisas usadas hoje frente ao limite por app).

## 1.145.0

- **Cupom fiscal (NFC-e / NF-e) pelo Chrome virtual**: novo fluxo em **Mais › Cupom fiscal (NFC-e)**, **+ Adicionar › CorrerIA** e no cabeçalho do **Chrome virtual** na Tela cheia. Leia o QR Code pela câmera, cole o link da SEFAZ (ou a chave de 44 dígitos) para abrir direto no Chrome virtual, resolva a verificação da SEFAZ na sua frente e toque em **Ler cupom aberto** (ou importe um arquivo XML/HTML). Confira os itens, marque o que vai para **Consumíveis** ou **Itens da casa** (escolhendo o cômodo) e envie direto para o **InventarIA**.

## 1.144.0

- **Quadro Cotas das integrações**: novo quadro pronto que reúne em barras quanto da cota gratuita das APIs de todos os apps (YouTube, SerpApi, Brave Search, AirLabs, Google Books, brapi.dev…) já foi usado, destacando em vermelho o que passou de 80%.
- **Quadro Próximo voo**: novo quadro pronto em formato de cartão de embarque (pela integração **AirLabs** da CronologIA) mostrando quanto tempo falta para o embarque, origem e destino (código IATA e cidade), horário, terminal, portão, situação e os próximos voos acompanhados.
- **YouTube**: a cota diária em **Configurações › Integrações** agora aparece em faixa colorida com barra de uso (verde, aviso e vermelho), igual às cotas dos outros apps.

## 1.143.0

- **YouTube**: o cartão em **Configurações › Integrações** mostra quantas buscas da cota diária (100 buscas/dia) já foram usadas hoje.
- **Cotas das integrações no chat**: nova ferramenta `correria_cotas` que reúne em uma só resposta quanto da cota gratuita das APIs configuradas em todos os apps já foi usado.

## 1.142.4

- **Caixas de seleção**: a mesma dos outros apps da família, que mostra a foto de cada opção quando ela tem uma.

## 1.142.3

- **Uso da IA** no visual dos outros apps: os quadros com a borda, as barras em cinza e a do dia escolhido na cor do app.

## 1.142.2

- **Relatório**: o PDF baixado também se chama só **Relatório**, como o alto da tela.

## 1.142.1

- **MCP › Pelo túnel da Cloudflare**: depois de uma atualização, o cartão mostra a hora da última conexão pelo túnel, em verde, em vez de «Nada chegou pelo túnel desde que o app abriu».
- **Falar**: quando o Home Assistant não tem fala para texto, o cartão volta a dizer «Veja abaixo como ligar.», com os passos embaixo.

## 1.142.0

- **Integrações › IA**: três escolhas, como nos outros apps: **Para conversar**, **Para ler fotos e PDFs** e **Para pesquisar na internet**. Em cada uma, uma IA do Home Assistant, o **Claude API** ou o **Gemini API** (estes dois com a chave). O **Quem responde na Conversa** entrou no **Para conversar**.
- **O Resumo** usa a IA de **Para conversar**.
- **Para ler fotos e PDFs**: na Conversa, uma foto ou um PDF que não é de nenhum app agora é lido. Pergunte «o que é isto?», «o que diz este papel?» ou «resuma este PDF». A foto para um app continua indo para ele.
- **Para pesquisar na internet**: a pesquisa pode ir por outra IA, diferente da que conversa. Exemplo: conversar com o Gemini API e pesquisar com o Claude API.
- **Relatório**: os cartões não fecham mais. Saiu a seta do canto.
- **Conversas**: saiu o botão **Nova conversa** do alto da lista. O **+** do alto começa uma conversa nova.

## 1.141.0

- **Uso da IA nos outros apps**: o CorrerIA manda junto o mês da tabela de preços. Assim, a nota do custo de cada app diz com os preços de que mês o custo foi estimado.

## 1.140.2

- **Ordem dos cartões**: o botão **Voltar à ordem de sempre** fica sempre à vista. Na ordem de sempre, ele aparece apagado.

## 1.140.1

- **Gráficos**: um quadro novo aparece na hora, antes de entrar na **Ordem dos cartões**. Na 1.140.0, ele podia sumir até a tela atualizar.

## 1.140.0

- **Gráficos**: no fim da aba, o botão **Ordem dos cartões**, como nos outros apps. Nele, arraste um cartão pela alça para mudar a ordem e use a chave para mostrar ou esconder. A ordem vale para todos da casa. **Voltar à ordem de sempre** desfaz.
- **Quadros**: sem a Tela cheia, a lista dos Gráficos não tem mais a alça. A ordem fica no botão **Ordem dos cartões**, no fim dos Gráficos.

## 1.139.1

- Textos iguais em todos os apps da família:
  - **Sensores no Home Assistant**: a frase de **Criar sensores** é a mesma dos outros apps.
  - **Uso da IA**: onde ver o consumo do Gemini, da OpenAI e do Claude, em frases curtas.
  - Listas vazias sem «ainda», como «Nenhum pedido.», «Nenhuma conversa.» e «Nenhuma mensagem.».
  - **Ver backups** e **Versões anteriores**, vazios, dizem o que fazer.
- Nos **Gráficos**, os gráficos da casa sem dados dizem quando aparecem, sem o «Ainda juntando dados».

## 1.139.0

- **Webhook na Meta**: quando chega uma mensagem com a assinatura errada, o cartão avisa e diz onde copiar a chave
  secreta certa. Antes, o WhatsApp só ficava mudo.
- **Conferir com a Meta** confere também a chave secreta, não só o ID e o token.
- Conta travada pela Meta: o erro vem em português e diz o que fazer no WhatsApp Manager.
- Com o túnel da Cloudflare, o cartão do Webhook não manda mais abrir a porta 8443 no roteador.
- O link do painel da Meta abre a página de entrar da Meta, que depois leva aos seus apps. Antes, sem entrar, a Meta
  dizia que o link era inválido.
- O endereço de fora, no Webhook e no Conector MCP, avisa quando:
  - o app Duck DNS está parado, sem domínio ou com outro domínio;
  - o endereço não existe na internet;
  - o endereço leva a outro IP, e não ao da casa.
- O aviso laranja «No roteador, mande a porta 443 para a 8443» some quando uma conexão de fora já chegou.
- No túnel da Cloudflare, o texto para o app Cloudflared traz o IP do Home Assistant.
- **Relatório de rondas** agora se chama só **Relatório**.
- Quadros, janela **Prévia**: **Como mostrar**, **Colunas** e a própria **Prévia** fecham pelo título, com **Abrir tudo**
  e **Fechar tudo** no alto.
- Quadros, **O que mostrar**: cada opção ficou mais alta, com folga em volta do olho.

## 1.138.2

- Os textos que se repetem nos 8 apps ficaram iguais e mais curtos (o dono: «sim, pode seguir»):
  - No Importar, cada erro diz o que houve e o que fazer, como «Este arquivo não é um backup do CorrerIA. Escolha o
    arquivo de um Exportar ou de um backup.» ou «O arquivo passa de 30 MB, o máximo para importar.»
  - No Falar, o passo do Whisper ficou em duas frases curtas.
  - Com o microfone bloqueado, o aviso diz onde liberar: no cadeado ao lado do endereço ou, no celular, nas permissões
    do app.

## 1.138.1

- Os textos das telas foram revistos (o dono: «Sim, começa», a revisão completa com a skill de textos):
  - O app se apresenta como «Pergunte e peça a qualquer app, na **Conversa** ou no WhatsApp», no Mais e no Sobre. O
    relatório de rondas diz «os apps na Conversa, no WhatsApp e em outras IAs».
  - Nos Gráficos da casa, quando um app está desatualizado, aparece «Atualize o InventarIA para ver os números dele».
  - A legenda do gráfico de gastos ficou «a média do gasto da casa nos 3 últimos meses».
  - O arquivo grande demais diz o limite e o que fazer: «O arquivo passa de 15 MB: mande um menor.»
  - Na Conversa, quem manda outra mensagem antes da resposta vê «Espere a resposta chegar».
  - No microfone sem endereço seguro, o aviso ficou mais curto e diz como resolver.
  - No editor da ronda, o campo «O que a IA lê» diz «Em branco: o mesmo da etapa pronta».
  - A lista de sensores diz só o que cada um conta.
  - Os avisos de rondas e do Chrome virtual desligados dizem onde ligar.
  - A ronda pergunta «Quer que eu procure os benefícios dos seus cartões?».
- **Conector MCP**: o campo do endereço da casa se chama **Endereço da casa na internet**, para não confundir com o
  **Endereço do conector**. O passo a passo diz para colar o endereço que termina em **/mcp** (o dono colou o outro no
  Claude).

## 1.138.0

- **Sensores no Home Assistant**: quatro sensores novos, com os apps ligados. **Hoje nos apps** conta o que vence hoje e
  o que está atrasado em todos os apps; **Saúde da casa** dá a nota da casa; **Rondas atrasadas** conta as rondas
  passadas do prazo; **Resumo do dia** traz o último resumo. Depois que o Home Assistant reinicia, os sensores voltam
  sozinhos em até 5 minutos.
- **Roteiros**: a ronda que vence hoje ganha o **Pular esta vez**. O prazo volta a contar de hoje, sem fazer a ronda; o
  cômodo diz «pulada hoje». Numa ronda por cômodo, o botão pula os cômodos que vencem hoje.
- **Adicionar**: o próprio CorrerIA entrou no menu, com **Quadro** e **Ronda**.
- **Prévia** do quadro: o **Como mostrar** e o **Colunas** ficam em cima, e a prévia embaixo.
- **Tela cheia**: o Voltar do celular ou do navegador não sai mais da Tela cheia.
- **Chaves para os apps**: os outros apps podem pesquisar na internet com o Claude ou o Gemini daqui, e a busca com
  fonte também funciona com o Claude.

## 1.137.1

- **Textos mais claros** nas Configurações, na revisão com as regras novas da skill de textos:
  - **IA**: sem IA, o cartão diz para colar a chave do Gemini ou do Claude mais abaixo; com o **Quem responde na
    Conversa**, o campo de baixo se chama **Qual IA do Home Assistant**; a IA que sumiu diz para escolher outra.
  - **Claude**: o **Modelo** diz **o mais capaz** e **o mais barato**, no lugar do preço por milhão de tokens.
  - **Chaves para os apps**: a chave é **Dividir com os outros apps**; os limites ficam em **Limite de cada app**; o
    **Quem usou** fica recolhido, como o **Como criar outra chave**, e diz «1 vez hoje».
  - **Falar**, **Casa**, **Conversas**, **Chrome virtual** e **Gemini Notebook** com frases mais curtas e sem palavras de
    dentro; o erro do Falar diz o que fazer.
- O espaço entre o campo da chave e o **Como criar outra chave** ficou igual ao espaço até os botões.
- **Rondas** no computador: no cartão mais baixo da linha, o **Editar** e o aviso ficam logo depois do texto; só a borda
  estica até a altura do vizinho. Na escolha da ronda, o mesmo.
- **Uso da IA** organizado: cada parte tem o seu título, **Em 7 dias** e **Custo do Claude API e do Gemini API**. O custo
  ganhou três quadros, Hoje, 7 dias e Este mês, e a lista do mês em linhas. As notas do Gemini e do Claude falam do mesmo
  jeito, e os **Últimos pedidos** ficam no fim.
- **Roteiros**: o **Minhas rondas** da barra lateral agora se chama **Roteiros**. O ponto laranja virou o número de rondas
  atrasadas, como no Agora do ResolvIA. O número também aparece no botão das Rondas e no cartão da ronda atrasada.
- **Mais › Rondas**: o **Começar** saiu dos cartões. Para começar uma ronda, use **Roteiros** ou o botão das Rondas.
- Nas etapas prontas das rondas, o grupo **Casa** agora se chama **Home Assistant**.
- **Quadros**: a Prévia saiu da coluna do lado. Cada opção de **O que mostrar** tem um olho à direita, que abre a Prévia
  numa janela pequena, com o **Como mostrar** e as **Colunas**. Num quadro que já existe, toque em **Ver prévia**.

## 1.137.0

- **Relatório de rondas** no computador: os gráficos (por ronda, por cômodo, por pessoa e os da casa) ficam em duas
  colunas, como nos Gráficos. Saiu a nota «Gráficos da casa» que ficava em cima deles, também no PDF.
- **Gráficos**:
  - **O que acaba em 14 dias** virou **O que acontece em 14 dias**: compromissos, lembretes e contas que se repetem
    não acabam.
  - **O que piorou no mês** não conta mais a MemorIA, que é feita para mexer pouco.
  - **Hoje nos apps** só mostra: saíram o botão **Adicionar** das linhas e a linha «Em dia».
  - O **Placar** tem o desenho do placar da CronologIA: as iniciais, a coroa em quem está na frente, os pontos grandes
    e a barra entre os dois. Com mais de duas pessoas, cada uma numa linha, em ordem.
- **YouTube** na Tela cheia: o **Chrome virtual** é um botão no alto, ao lado da lupa, do alfinete e do Ampliar. O X
  virou o mesmo botão de recolher da Conversa.
- **Uso da IA**: **chamada** virou **pedido** e **cota** virou **limite** («Hoje: 2 pedidos, 1 recusado pelo limite»,
  **Últimos pedidos**), como nos outros apps. O tamanho do pedido diz só quanto cada pergunta gasta, em média.
- **Claude API** e **Gemini API** são os novos nomes de «Claude direto» e «Gemini direto», no **Quem responde** e no
  Uso da IA.
- **Chrome virtual**: nos computadores em que ele não funciona, a linha some das Opções.
- **Testar no meu celular** apagado: o motivo aparece embaixo do botão, também no celular.
- **Verificar de novo** (IA e Falar): o aviso diz o resultado, como **Pronta para conversar**.
- **Textos mais curtos** nas Configurações: a Memória da IA, o Falar, o Uso da IA, os Sensores, o YouTube, o Conector
  MCP, o Webhook, as Versões anteriores, o Começar do zero, as Rondas e os passos do Claude, do Gemini e do Gemini
  Notebook. Saíram a frase sobre os servidores do Google e o aviso de novidades do Gemini Notebook.

## 1.136.0

- **Chrome virtual** na Tela cheia: ocupa o lugar inteiro, sem as faixas pretas. A tela dele fica no formato do lugar
  (em pé ao lado do painel, deitada no **Ampliar**) e muda junto quando o lugar muda. A barra de cima do Chrome virtual
  saiu, e ele não pergunta mais «Restaurar páginas?» depois de desligar sozinho.
- **F3**: aperte de novo e a Conversa fecha. Na Tela cheia, a coluna recolhe; fora dela, volta para a tela onde você estava.

## 1.135.0

- **Quadros, no desenho Próprio** (o que aparece nos Gráficos, na Prévia e na Tela cheia):
  - **Baterias fracas**, **Plantas** e **Celulares da casa** com a barra de 0 a 100%, vermelha nas fracas e nas que pedem água.
  - **Energia**, **Água** e **Gás de hoje** com a marca de ontem na barra; um medidor só não enche mais a barra toda.
  - Nos quadros de estado, verde para o que está seguro (trancado, fechado, armado, em casa) e vermelho para o alerta e
    para o aparelho sem resposta; o nome da música no **Tocando agora** não vira mais alerta.
  - Um cartão sozinho (a **Campainha**, o **Aspirador**) ocupa a largura toda; o resumo «Tudo certo» fica verde.
  - **Promoções** e **Lista de compras** com o preço à direita; nas promoções, quanto caiu.
  - Nenhum texto cortado com «…»: ele quebra a linha.
- **IA**: com o **Claude direto** ou o **Gemini direto**, tudo vai por ele: a Conversa, o WhatsApp e o Resumo. Os campos
  **Para conversar** e **Para pesquisar na internet** somem, e, se ele falhar, a Conversa diz isso (antes, a mensagem ia
  pela IA do Home Assistant).
- Textos mais simples nos cartões **IA**, **Gemini**, **Claude** e **Chaves para os apps**, sem as notas que não ajudavam.
  «Escolher as ferramentas pelo sentido» agora se chama **Usar o Gemini para achar o app certo**.
- **Uso da IA**: as linhas do consumo do Gemini e do Claude vêm antes das **Últimas chamadas**. Nos cartões Gemini e
  Claude, o **Como criar outra chave** fica depois do **Modelo**.
- **Tela cheia**: o **Conversar** abre sempre o chat (antes, mostrava a última tela aberta no painel, como o Relatório de
  rondas). Sair da tela toda do vídeo do YouTube (o botão do player ou o Esc) não tira mais da Tela cheia; depois do Esc,
  um toque volta ao monitor todo.

## 1.134.2

- A **Prévia** do quadro volta a mostrar o exemplo (a casa inventada) quando o quadro só diz que não há nada agora, como «Nenhuma promoção agora», «Tudo em dia» ou «Nada à venda agora». Antes, o exemplo só aparecia quando o app nem respondia.

## 1.134.1

- A **Memória da IA** não perde frase quando vários apps gravam ao mesmo tempo no Windows. A vez de gravar que outro app acabava de soltar dava «Acesso negado», e o app gravava sem esperar a vez; agora ele espera (até 30 segundos, com vários apps na fila) e, se outro app está lendo o arquivo naquele instante, tenta de novo.

## 1.134.0

- **Escolher as ferramentas pelo sentido (a pergunta vai ao Google)** (Configurações › Integrações › IA, com a chave do Gemini e a IA do Home Assistant respondendo): junta às ferramentas da pergunta as 12 de sentido mais perto, pelo Gemini. De início, ligada só se a IA do Home Assistant que conversa já é do Google. Sem resposta em 3 segundos, a pergunta vai sem elas.

## 1.133.0

- **Gemini direto** na Conversa (Configurações › Integrações › IA › **Quem responde na Conversa**), com a chave do Gemini. Vale para a Conversa e para o WhatsApp; se o Gemini falhar, aquela mensagem vai pela IA do Home Assistant.
- Com o Gemini direto, as ferramentas dos apps que vão a cada pergunta são escolhidas também pelo sentido: as 12 mais perto da pergunta, junto das que a pergunta cita, do básico e das que a resposta anterior usou.
- Na Conversa da tela, ele pesquisa na internet pela Busca do Google, e as fontes aparecem em links embaixo da resposta.
- **Uso da IA**: «Conversa (Gemini direto)», «WhatsApp (Gemini direto)», «Pesquisa na internet (Gemini direto)» e «Ferramentas pelo sentido».

## 1.132.0

- **Quem responde na Conversa** (Configurações › Integrações › IA): com a chave do Claude, escolha entre a **IA do Home Assistant** (como antes) e o **Claude direto**. Vale para a Conversa e para o WhatsApp. Se o Claude falhar, aquela mensagem vai pela IA do Home Assistant.
- Com o Claude direto, a Conversa chama as ferramentas dos apps do jeito do Claude: ele procura a ferramenta que precisa entre todas, lê o que precisa e responde. Mudar algo continua esperando o **Sim**.
- Na Conversa da tela, o Claude direto pesquisa na internet quando a pergunta pede (até 3 buscas por mensagem) e as fontes aparecem em links embaixo da resposta. No WhatsApp, não.
- **Uso da IA**: «Conversa (Claude direto)» e «WhatsApp (Claude direto)», com os tokens, o cache, as buscas e o custo estimado.

## 1.131.0

- **Claude e Gemini direto** (Configurações › Integrações, depois do Uso da IA): um cartão para a chave de cada um, com **Salvar e testar**, os passos com os links e a escolha do modelo (Gemini 3.8 Flash ou Gemini 4 Carbon; Claude Opus 5.5, Sonnet 5.5 ou Haiku 5.5, com o preço). Só o fim da chave aparece.
- **Chaves para os apps**: o CorrerIA é a central. Com **Os apps podem usar estas chaves** (ligada de início), os outros apps comparam pelo sentido, buscam com fonte na internet e usam o Claude e o Gemini por aqui, sem receber as chaves. Os limites de cada app são seus (por dia e por minuto) e o cartão mostra quem usou e quando.
- **Uso da IA**: cada uso dos apps com o nome deles («EconomIA: comparar pelo sentido», «InventarIA: busca com fonte») e o custo estimado de hoje, dos 7 dias e do mês.
- IMEI, número de série e telefone nunca vão para o Google nem para a Anthropic.

## 1.130.0

- **YouTube** (Configurações › Integrações): os passos para criar a chave, com os links, sempre à mão. Sem a chave, abertos; com a chave, na dobra **Como criar outra chave**. Agora dizem também a restrição da chave à YouTube Data API v3 e a cota (10.000 unidades por dia; cada busca gasta 100). O **Saiba mais** da Tela cheia mostra os mesmos.
- **Gemini Notebook**: saiu a escolha do **Plano do Google**, que parecia um botão de comprar. Quem diz que o notebook está cheio é o Google: aí o cartão mostra «cheio com 50 fontes» e o **Criar notebook novo**, e depois de apagar fontes o próximo envio tira o aviso. O status fica «Conectado · Casa · 3 fontes».
- **Gemini Notebook**: os passos dizem que o ID do cliente é do tipo **App para computador**, e não **Aplicativo da Web** (com ele o Google responde «redirect_uri_mismatch»), e que é um cliente novo, não o do Home Assistant. Se o erro aparecer: **Apagar o cliente** e cole um novo, do tipo certo.

## 1.129.0

- Para quem faz os apps da família: o contrato do CorrerIA diz os nomes dos argumentos de período e de pessoa que as ferramentas novas usam (`de`, `ate`, `mes` e `pessoa`), para a IA acertar de primeira quando a pergunta muda só o mês ou a pessoa. As ferramentas de hoje não mudam.

## 1.128.0

- **Quadros prontos novos** (**Quadros › Novo quadro**): **Gastos que subiram** (GerencIA: as categorias que gastaram mais neste mês do que no anterior, até hoje, em vermelho), **Preço subiu ou caiu** (EconomIA: os itens da lista com o preço de hoje abaixo da média, em verde, ou acima, em vermelho), **Compras da semana** (EconomIA: o que está na hora de repor, o que volta nos próximos 7 dias e a loja onde a lista sai mais barata, com quanto economiza) e **Feriados e pontes** (CronologIA: os próximos feriados nacionais; os que dão fim de semana de 3 dias ou ponte em verde).

## 1.127.0

- **Relatório de rondas com os gráficos da casa**: a Saúde da casa, a Carga por pessoa, O que piorou no mês, o Orçamento × realizado e O que acaba em 14 dias, os mesmos dos Gráficos, na tela e no PDF, depois do Por pessoa. São os números de agora de cada app: o período e a ronda não mudam eles.
- **O que acaba em 14 dias** traz também os compromissos dos próximos 7 dias da CronologIA, os lembretes do MemorIA e as garantias que acabam em 30 dias do InventarIA (aí a frase diz 30 dias).
- **O que piorou no mês** entende os consumíveis comprados no mês do InventarIA como uma contagem, não em reais.
- **Orçamento × realizado** traz também o gasto total do mês, e **O que piorou no mês** avisa quando a receita do mês caiu (com o GerencIA novo).
- **Carga por pessoa** mostra as tarefas abertas e atrasadas de cada um (com o ResolvIA novo); quem tem atrasadas fica em vermelho e aparece na frase.

## 1.126.0

- **A IA lê menos e responde mais rápido.** Antes, cada pergunta levava para a IA as ferramentas de todos os apps (mais de 180 mil letras com os sete apps), em cada ida e volta. Agora vão só as dos apps da pergunta, da conversa de antes e do app que está na tela (a etapa da ronda), mais as do CorrerIA, os números da casa e a leitura da agenda e das tarefas: nas 25 perguntas de teste, uns 30% do que ia antes. Se faltar um app, a IA pede as ferramentas dele e continua.
- **Continuar a conversa**: depois de «Estou gastando mais com mercado?», o «E no mês passado?» repete a mesma consulta com o mês trocado; o «E a Carla?», depois das tarefas da Ana, mostra as da Carla.
- **Análise**: «como estamos?», «o que piorou?» começam pelos números de todos os apps.
- **Pergunta de decisão**: «tenho dinheiro para o arroz do mês e ele está em promoção?» também olha as ofertas e o preço de hoje do EconomIA.
- **Uso da IA**: mostra o tamanho do pedido (os tokens de cada ida e volta, quantas por pergunta e quantas ferramentas foram).
- O GerencIA e o InventarIA têm mais de 40 ferramentas: as do fim (como cadastrar um benefício ou uma meta) não chegavam à IA. Agora chegam todas.
- **A resposta estruturada volta a valer no Google.** O Home Assistant recusava o formato da resposta (o registro dizia «não aceitou a resposta estruturada (400)») e a IA seguia no jeito de antes. E quando a IA recusa o formato com um erro dela, a Conversa tenta de novo sem ele, em vez de parar.

## 1.125.3

- **A tela volta a abrir.** Nos computadores Intel e AMD, depois de atualizar, o painel ficava em «The app is starting, this can take some time…» para sempre, mesmo com o CorrerIA funcionando. A imagem desligava o teste de saúde de um jeito que o Home Assistant entende como «ainda iniciando». Agora o teste pergunta ao próprio CorrerIA e, poucos segundos depois de ligar, a tela abre.
- **Sensores**: com todos ligados, a publicação parava no meio e o registro mostrava «Sensores: 'pub'» a cada minuto. Agora os sensores ficam em dia.

## 1.125.2

- **A atualização volta a funcionar.** Desde a 1.122.0, nos computadores Intel e AMD, o Home Assistant parava a atualização com «An unknown error occurred while trying to build the image». O Supervisor recusava o arquivo que dizia a imagem de cada computador e trocava a imagem do Chrome virtual pela base dele, onde a instalação do Python não funciona. Agora cada imagem está escrita no próprio Dockerfile, e esse arquivo saiu.
- Testes: um teste confere a imagem do jeito que o Supervisor escolhe; o da tela de Falhas espera o texto chegar antes de conferir.

## 1.125.1

- **Garantias vencendo** diz também se a nota fiscal ou a garantia está anexada no InventarIA (os Anexos), segue o **Controlar garantia** do InventarIA e entrou na **Ronda do mês**.
- **Parado há muito tempo** (OdisseIA) lê as séries e os livros parados do jeito que o OdisseIA diz, e **Conta com boleto** (CronologIA) confere o boleto de cada conta, até 6.

## 1.125.0

- **Revisão do mês**, uma ronda nova para o começo do mês: a saúde da casa, o que piorou, o caixa dos próximos 14 dias, a renda comprometida, o cartão, o que mais subiu, as tarefas atrasadas e as velhas, as rotinas puladas e esquecidas, os remédios atrasados, o diário parado, os checklists abertos e o que acaba em 14 dias. Cada etapa só pergunta o que dá para fazer (mudar, tirar, pagar, pôr na lista).
- **Etapas novas** para escolher em qualquer ronda e já nas rondas em que cabem: **Mais puladas** e **Esquecidas** (CronologIA), **Tomados com atraso** (remédios), **Conta com boleto**, **Atrasadas crescendo** e **Pendências velhas** (ResolvIA), **Diário parado**, **Abre e ninguém escreve** e **Checklists abertos** (MemorIA), **Renda comprometida**, **Cartão perto do limite** e **Saldo previsto negativo** (GerencIA), **Sem marca escolhida** e **Acaba em 14 dias** (EconomIA), **Novidades dos jogos**, **Parado há muito tempo** e **Quero antigo** (OdisseIA), e **Saúde da casa** e **O que piorou**, com os números de todos os apps.
- **Quadros prontos novos** (**Quadros › Novo quadro**): **O que piorou no mês**, **O que acaba em 14 dias**, **Orçamento × realizado**, **Pendências atrasadas**, **Diário e blocos parados**, **Mais puladas e esquecidas** e **Novidades dos jogos**. Os dos números usam a mesma leitura dos Gráficos da casa, guardada por 10 minutos.
- Um gráfico da casa que também está nos quadros aparece uma vez só nos Gráficos.
- Cada etapa e cada quadro some com o app, a ferramenta ou o recurso desligado no app (os remédios, as contas e os prazos, a busca nas lojas, a reposição e os jogos).
- O preço do combustível do EconomIA aparece como «R$ 6,19/L» nos gráficos da casa.

## 1.124.0

- **Gráficos da casa**, no fim dos **Gráficos**, com os números que cada app manda: a **Saúde da casa** (uma nota de 0 a 100, quantos números pedem atenção em cada app e quais), a **Carga por pessoa** (quem fez o quê na CronologIA, no ResolvIA e no OdisseIA), **O que piorou no mês** (o mês que fechou contra o anterior), o **Orçamento × realizado** (mercado, farmácia e combustível do mês contra a média dos 3 meses, pelo GerencIA) e **O que acaba em 14 dias** (as contas, os consumíveis e o dia em que o caixa fica negativo).
- Cada gráfico diz numa frase se está bom ou ruim e tem o **Abrir** do app onde agir. O app que ainda não manda os números aparece com o porquê: «O InventarIA ainda não manda os números (atualize-o)».
- **Análises na Conversa**: peça «faz uma análise da casa», «como estamos?», «o que piorou?» ou «resumo do mês». A IA lê os números de todos os apps de uma vez, com os gráficos de cada um, e responde com eles: o que está bom, o que está ruim e onde agir. Duas perguntas prontas novas, em **Editar perguntas**.
- A **Saúde da casa** também é um quadro pronto, para a Tela cheia (**Quadros › Novo quadro**).
- Só entram os apps ligados ao CorrerIA e o que está ligado em cada um. Um app com a IA desligada fica de fora da Conversa (nos gráficos, fica). Os números de cada app ficam guardados por 10 minutos.
- Correção: os **Últimos envios** do Gemini Notebook não fecham mais sozinhos quando a tela muda de largura.

## 1.123.0

- **Gemini Notebook** (novo, em **Configurações › Integrações**, desligado de início): o CorrerIA manda para um notebook seu no notebook.google.com o **Resumo do mês** (no dia 1, às 6 h, uma fonte «Casa — novembro de 2026» com o mês que passou nos apps ligados), o que você pede na Conversa («guarda isso no notebook») e o que você manda ao notebook dentro de cada app (o MemorIA primeiro).
- O cartão diz se está conectado, qual notebook (escolha um seu ou **Criar notebook**), o plano do Google e quantas fontes já foram («12 de 50 fontes»), e os **Últimos envios**. Perto do limite, avisa; no limite, para e oferece o **Criar notebook novo**.
- O login é com o Google, pelo seu projeto do Google Cloud (o passo a passo está no cartão); do cliente só aparece o fim, e o acesso fica só no app. O que vai fica nos servidores do Google. O mesmo texto com o mesmo título nunca vai duas vezes, e nada de um app ou de uma opção desligada vai.
- Por enquanto o Google só deixa mandar: ler e perguntar ao notebook pelo CorrerIA ainda não dá. Quando o Google liberar, o cartão avisa.

## 1.122.0

- O **Chrome virtual** agora vem dentro do próprio CorrerIA: ligue em **Configurações › Opções › Tela cheia › Chrome virtual**, embaixo do YouTube. O app **NavegIA** não existe mais (se você chegou a instalar, pode desinstalar).
- Começa desligado e, desligado, nada dele roda. Ligado, ele liga quando você abre o Chrome virtual na Tela cheia e desliga sozinho depois de 20 minutos sem ninguém.
- Só nos computadores Intel/AMD; nos outros, a opção diz por quê.
- **Esta atualização é grande** nos computadores Intel/AMD: baixa perto de 1 GB e ocupa uns 2 GB (o Chrome vem junto), mesmo com a opção desligada.
- O vídeo do Chrome virtual vem pela porta **52000** (UDP e TCP), só na rede de casa. O CorrerIA não pede mais a permissão de gerenciar os outros apps.

## 1.121.1

- Com o **Valor de hoje** desligado no InventarIA, a IA não perde mais o **Avaliar** dos consumíveis: o que cada opção do InventarIA tira agora é o mesmo que o InventarIA diz (os Consumíveis, as Novidades, os Bens, os Itens da casa e a IA dele).

## 1.121.0

- O que você desliga num app some do CorrerIA também: as ferramentas que a IA usa (aqui e no conector MCP), as etapas das rondas, os quadros prontos e o placar. Por exemplo, com as **Recompensas** desligadas na CronologIA, saem o placar, o prêmio e as etapas deles; com os **Jogos** desligados no OdisseIA, sai o **Quero jogar**. Vale com cada app na versão que avisa o que está ligado; numa versão de antes, tudo continua como era.
- Um quadro que já estava em **Mais › Quadros** fica guardado e diz por quê: «App desligado» ou «Desligado no OdisseIA». Ligado de novo, ele volta.
- Com a **IA** desligada, o áudio e as fotos e PDFs que chegam pelo WhatsApp não vão mais para a IA: a resposta diz que a IA está desligada.
- A IA e o conector MCP só veem as **Rondas**, os **Quadros** e a **Memória da IA** com a chave de cada um ligada. As **Opções** continuam, para você pedir para ligar de novo.

## 1.120.0

- **YouTube na Tela cheia**: o botão **YouTube** abre o YouTube no mesmo lugar da Conversa. Cole o link (de um vídeo, de um Shorts ou de uma playlist) ou, com a chave grátis do YouTube, procure pelo nome; os vídeos abertos ficam em **Recentes**. É o player normal do YouTube, com a conta do Google do navegador da TV. Liga em **Configurações › Opções › Tela cheia › YouTube**; a chave fica em **Configurações › Integrações › YouTube** (o **Saiba mais** ensina a pegar).
- O alfinete deixa o YouTube aberto: com a Conversa também aberta, ficam os dois, o YouTube em cima. **Ampliar** põe o vídeo na tela toda; o **Voltar**, o **Esc** e o Voltar do navegador voltam.
- O vídeo que o dono não deixa tocar fora do YouTube mostra o **Assistir no YouTube**.
- **Chrome virtual**: com o app **NavegIA** instalado (novo, no mesmo repositório), o YouTube tem a escolha **Embutido** ou **Chrome virtual**: um Chrome inteiro no servidor, com o YouTube de verdade, o mouse e o teclado daqui. O CorrerIA liga o NavegIA quando você escolhe, e ele desliga sozinho depois de 20 minutos sem ninguém.
- Pela voz e pelo **Pedir algo**: «põe receita de pão no YouTube» abre o vídeo na Tela cheia.

## 1.119.0

- No **Adicionar**, a janela de cadastro de um app que tem o **Adicionar e abrir outro** agora fica aberta depois dele: aparece «Adicionado no <app>» e você já cadastra o próximo.
- Na **Ronda de compras**, a etapa **Amados**: os consumíveis que a casa ama, para pôr na lista, e as marcas e os produtos odiados, que nunca entram nela (com o InventarIA 1.178.0 e os consumíveis ligados).
- Na prévia do **Novo quadro**, sai o aviso «Exemplo: ainda não há nada para mostrar».
- Os botões não perdem mais o ícone primeiro quando falta lugar: o nome quebra a linha e a letra diminui antes. Numa fileira em que um botão quebra a linha, os outros não perdem mais o ícone e a palavra à toa.

## 1.118.0

- No **Novo quadro** e na **Nova ronda**, o **Adicionar e abrir outro**, com contorno, ao lado do **Adicionar**: adiciona e deixa a janela aberta, limpa, para o próximo (o quadro no mesmo bloco; a ronda com ou sem cômodo, como a de antes).

## 1.117.0

- Dois quadros prontos novos em **Mais › Quadros › Novo quadro**, do GerencIA: **Horas do mês** (as horas lançadas, os dias úteis, a média por dia e a previsão do salário, com o Salário por hora ligado lá) e **Contas de hoje e amanhã** (as atrasadas primeiro, depois as que vencem hoje e amanhã).
- Etapas novas nas rondas: na **Ronda das finanças**, *Quer que a IA procure os benefícios dos seus cartões?* e *O mês do caixa fecha no dia certo?*; na **Ronda de compras**, depois do roteiro, *Quer simular o carrinho no site da loja?*; na **Ronda do mês**, as tarefas paradas há mais de três meses, com *Quer apagar alguma dessas de uma vez?*. Todas também no **Adicionar etapa**.
- No aviso das rondas e no do resumo, saiu o «Escolha quem recebe» embaixo das pessoas: os botões já dizem.

## 1.116.2

- No **Adicionar**, o **App do computador** do InventarIA aparece com o ícone do monitor.

## 1.116.1

- O **Ir para o começo** fica bem no fim da tela, ou logo acima da barra de baixo do app. Antes ficava mais alto, com um vão embaixo.

## 1.116.0

- **Relatório de rondas em PDF**: os ícones da tela também no PDF. Cada número do resumo tem o ícone num quadrado na cor do app (o das atrasadas em vermelho) e o **Em dia** tem o anel das rondas em dia; cada parte (Rondas atrasadas, Por ronda, Por cômodo, Por pessoa e Histórico) começa com o ícone dela.

## 1.115.1

- **Configurações** no computador: os cartões ficam em linhas de dois, como as Rondas. Os dois de cada linha têm a altura do maior e terminam juntos, sem cartões desencontrados.

## 1.115.0

- **Configurações em duas colunas** no computador: os cartões de cada aba ficam lado a lado, como nos Gráficos. Cada um entra na coluna mais curta, e no fim as duas colunas terminam juntas. Procurando, um cartão sozinho usa a largura toda. No celular, nada muda.

## 1.114.0

- O **Abrir tudo** e o **Fechar tudo** aparecem sempre que a tela ou a janela tem algo que fecha, também com um cartão, grupo ou campo só. Antes, com um só, o botão ficava escondido.
- **Tela cheia**: com a Conversa fixada (o alfinete), as **Anotações** da CronologIA (1.184.0) abrem embaixo dela, sem fechar a Conversa. Com a folha fixada, abrir a Conversa também não a fecha: as duas ficam uma embaixo da outra.

## 1.113.1

- No **Editar ronda** e no **Novo quadro**, o **Abrir tudo** e o **Fechar tudo** ficam no alto, ao lado do título e antes do X, sem a linha a mais embaixo do título. No celular, só o ícone.

## 1.113.0

- **Quadros**: saiu o cartão Listas. Cada bloco da Tela cheia é agora um cartão, como as Rondas, com quantos quadros aparecem, o tempo de troca e os quadros dele; no computador, os cartões ficam em duas colunas. O **Abrir tudo** e o **Fechar tudo** valem para os cartões.
- No **Hoje nos apps**, a EconomIA (1.97.0) mostra os itens da lista de compras.

## 1.112.1

- **Adicionar**: no computador, a janela do app abre com a largura das janelas de adicionar (até 1280 px) e com a altura do que tem dentro, sem o espaço vazio embaixo; cresce quando algo abre lá dentro, até a altura da tela.
- Na janela do quadro, o **Próprio** do Como mostrar não tem mais a frase embaixo.
- No editor da ronda, no computador, as linhas entre as etapas prontas das duas colunas se juntam no meio, sem o vão em branco.

## 1.112.0

- No editor da ronda, no computador, o **Adicionar etapa** mostra as etapas prontas de cada app em duas colunas.
- Na janela do quadro, no computador, a **Prévia** fecha e abre pelo título. Fechada, os campos ficam com a largura toda.
- No computador, o Tab para uma vez só em cada campo de escolhas e vai para o que vem depois; as setas andam entre as opções. O Tab também não para mais no ‹ Voltar de uma janela nem no **Ver mais**.

## 1.111.1

- Em **Mais › Quadros**, no computador, a linha entre as duas colunas vai de cima até o último bloco, sem cortes.

## 1.111.0

- Em **Mais › Quadros**, no computador, os blocos ficam em duas colunas, da esquerda para a direita, com a linha fina entre elas. Sem os blocos, os quadros também.
- Na faixa da ronda, em cima da Conversa, a etapa fica num anel («2/5»), como o dos **Remédios de hoje** da CronologIA.
- No **Relatório de rondas**, cada número do Resumo tem o seu ícone, com o nome em cima, e o **Em dia** mostra o anel de quantas rondas estão em dia.
- No Relatório de rondas, trocar o período ou a ronda não pisca mais a tela: o relatório de antes fica à vista, um pouco apagado, até o novo chegar. O esqueleto de carregando aparece só na primeira vez.
- No computador, as janelas de editar uma ronda e um quadro ficam bem mais largas (até 1280 px), com mais espaço para os campos e os botões.
- No computador, os botões de uma escolha ficam numa linha só quando cabem, todos do mesmo tamanho.

## 1.110.0

- No **Relatório de rondas**, a chave **Mostrar histórico**, ao lado do **Baixar PDF**, desligada de início: ligada, a tela e o PDF mostram o **Histórico**. O aparelho guarda a escolha.
- No Relatório de rondas, os números ficam no cartão **Resumo**, que fecha como os outros.
- No computador, na barra lateral, **Minhas rondas** fica acima dos **Gráficos**.

## 1.109.1

- No computador, depois de tocar numa aba das **Configurações**, o pedido de conexão de uma IA no **MCP** voltou a aparecer sozinho, sem precisar sair da tela.

## 1.109.0

- O **Adicionar** do alto volta ao laranja, o mesmo do **Nova** e do **Adicionar** de todos os apps.
- Em **Mais › Rondas**, o **Adicionar** do alto (e o **F2**) abre a **Nova ronda**; o botão **Nova ronda** do fim da lista só aparece sem nenhuma ronda.
- Em **Mais › Quadros**, o **Adicionar** do alto (e o **F2**) abre o **Novo quadro**; o botão **Novo quadro** do fim só aparece sem nenhum quadro.

## 1.108.0

- Na **Conversa**, quando você sobe, aparece a seta para baixo, **Ir para o fim**, que leva à última mensagem (antes era a seta para cima).
- **Configurações**: o texto em cima de cada cartão e de cada opção diz o que você ganha ao ligar. Embaixo das escolhas, saíram as dicas que repetiam o campo (as do Apagar conversas e do Recolher).
- Nos cartões com o Horário e o Quem recebe, os títulos ficam à mesma distância do que vem embaixo, e o **Testar no meu celular** a um vão só.
- **Relatório das rondas**: o cabeçalho e o rodapé iguais aos dos outros apps.
- No computador: o **F1** põe o cursor no **Procurar**, o **F3** abre a Conversa, o **Ctrl+>** abre tudo, o **Ctrl+<** fecha tudo e o **F6** faz o que o botão diz. O clique numa aba já põe o cursor no **Procurar** dela.

## 1.107.14

- **Desligado**, ao lado dos apps, lê melhor; a caixa da pergunta da Conversa tem nome para o leitor de tela.
- O **Voltar** e as escolhas de tempo têm a altura dos outros botões.
- Os botões verdes (como o **Criar backup**) e os laranja (como o **Adicionar**) ficaram um pouco mais escuros: o texto branco lê melhor.
- O contorno que mostra onde está o teclado (Tab) aparece bem em qualquer fundo, e os textos pequenos em cinza e a versão no pé das Configurações ficaram mais escuros.
- No computador, o título de cada tela ficou menor.
- Integrações: o Google AI Studio avisa que o site é em inglês.

## 1.107.13

- **Versões anteriores**: ficam as 3 automáticas e as 3 de antes (de importar, restaurar ou começar do zero) mais recentes. Antes, meia hora de uso tirava a cópia de antes de importar.

## 1.107.12

- Trocar de conversa enquanto a IA responde não mistura mais as conversas: a resposta fica na conversa em que você perguntou.
- Quando um app demora para responder, o pedido não é mandado de novo. Antes, um lançamento ou o item de uma foto podia ser gravado duas vezes.
- As fotos de um álbum do WhatsApp esperam a resposta da mensagem anterior e não apagam mais o «sim» que estava esperando.
- O aviso de uma IA pedindo para se conectar mostra o nome sem links. Muitos pedidos de um mesmo lugar não travam mais o pedido de outra IA.
- A IA conectada com uma senha própria precisa dela também para renovar o acesso.
- Por dentro: o endereço de uma IA conectada é lido só na internet, um app com o nome de outro na pasta share fica de fora, e gravar o quadro, as fotos e os backups ao mesmo tempo ficou seguro.

## 1.107.11

- O botão de voltar ao começo agora se chama **Ir para o começo**. Ficou um pouco maior e sem transparência, como a barra fina do alto. Ele some com uma janela, a Conversa ou uma confirmação aberta. O toque leva ao começo e põe o foco no título da tela.
- Os cartões não entram mais esmaecidos ao rolar. Um campo errado volta a ficar vermelho só depois do **Salvar**.
- O termo procurado fica marcado só nos resultados, sem pegar a barra lateral nem o alto da tela.
- Com leitor de tela, o app não lê mais a tela inteira a cada mudança, e o aviso de um campo errado é lido uma vez só.
- Num celular com o navegador antigo, o editor de rondas não abre mais em branco.
- Por dentro: o servidor ficou mais protegido, a gravação dos dados ficou mais segura se faltar luz e saiu o código que nenhuma tela usava.

## 1.107.10

- Por dentro: o servidor aguenta melhor conexões ruins e pedidos com defeito.

## 1.107.9

- O botão **Voltar ao topo** fica atrás das janelas abertas.
- Por dentro: arrumação no código do teclado e da rolagem.

## 1.107.8

- Depois de rolar, aparece embaixo, à direita, o botão redondo **Voltar ao topo**, com a seta para cima. No alto, uma barra fina mostra quanto a tela já rolou.

## 1.107.7

- Nada muda na tela: só arrumação por dentro.

## 1.107.6

- Nada muda na tela: só arrumação por dentro.

## 1.107.5

- O termo procurado fica marcado na tela, e os cartões entram com um leve esmaecido ao rolar.
- Com leitor de tela, o aviso de um campo errado é lido em voz alta.

## 1.107.4

- Nada muda na tela. Por dentro: o app pede ao navegador para seguir o tamanho de letra do celular, onde ele já sabe fazer isso, e deixa para depois o que roda em segundo plano.

## 1.107.3

- Enquanto as rondas e o relatório carregam, barras cinzas ocupam o lugar. Os títulos quebram a linha de um jeito mais equilibrado.

## 1.107.2

- As fotos chegam com o espaço certo, e a tela não pula enquanto carregam. Um campo preenchido errado fica com a borda vermelha quando você sai dele.
- Por dentro: o servidor manda menos dados e ganhou mais proteção.

## 1.107.1

- Telas mais leves: as listas longas só desenham o que está à vista, a caixa da Conversa cresce com o texto sem travar a digitação e o tema escuro abre sem clarão.
- Caixas de seleção e janelas mais seguras no teclado do celular e sem rolar a tela de trás.

## 1.107.0

- **Relatório das rondas (com PDF)**: nova tela **Relatório** (na barra lateral no computador e em **Mais › Relatório** no celular) com resumo das rondas feitas, atrasadas, em dia e cômodos checados; filtros por período (*7 dias*, *30 dias*, *Este mês*, *Mês passado*, *3 meses* ou *Tudo*) e por ronda; gráficos por ronda, por cômodo e por pessoa; histórico detalhado e botão **Baixar PDF**.

## 1.106.1

- **Conversa com foto e contexto**: ao mandar uma foto junto com uma legenda curta (como «Adiciona na cozinha»), a mensagem já vai marcada com o arquivo e o histórico mostra qual app respondeu antes, evitando que a IA ignore a foto ou misture perguntas (como «Qual o valor dele?») com o botão **Sim**.

## 1.106.0

- **Rondas**: o Salário por hora do GerencIA entra nas rondas, só com ele ligado e pronto lá. A **Ronda da noite** pergunta *Quantas horas você trabalhou hoje?* e mostra o que já deu no mês; com as horas de hoje já lançadas, só mostra. As rondas **das finanças** e **da semana** contam as horas do mês, a previsão e o salário, e perguntam *Falta lançar as horas de algum dia?*. A resposta lança as horas no GerencIA, depois do sim.

## 1.105.0

- **Gráficos › Hoje nos apps**: a linha das **Horas** do GerencIA (com o Salário por hora ligado lá) ganha o botão **Adicionar**, que abre o Lançar horas do próprio GerencIA aqui mesmo. Salvou, o Hoje nos apps já mostra as horas novas; fechou sem salvar, volta para os Gráficos.

## 1.104.1

- **Adicionar**: o botão + do alto fica na cor do app, como os outros botões do alto.

## 1.104.0

- **O texto dos botões nunca é cortado**: com a letra do celular maior ou a tela estreita, os botões da fileira perdem o ícone; se o nome ainda não cabe, ele vai para a linha de baixo e, se preciso, a letra diminui um pouco.
- **Temas «de vidro»**: com um tema do Home Assistant em que o cartão é meio transparente, as janelas ficam sólidas e não deixam mais ver a tela de trás.

## 1.103.0

- **Conversa**: o **Ctrl+V** com uma foto ou um PDF copiado anexa como o clipe, até 6 por mensagem. O texto colado continua indo para a caixa.

## 1.102.1

- Um saldo, um vale ou um crédito que você manda para a IA guardar no GerencIA já vai com o **O que é** escrito, pelo print e pelo que ela sabe. Num print com mais de um benefício, ela propõe um cadastro para cada.

## 1.102.0

Nas caixas de seleção com 8 opções ou mais, a janela tem o **Procurar** no alto. Ele filtra enquanto você escreve, sem acento nem maiúscula, e diz quando nada casa; o X limpa e a lista volta inteira. A janela não muda de altura. No celular, o teclado só abre quando você toca no campo. No computador, é só começar a escrever com a janela aberta, e o Enter escolhe a primeira opção que sobrou.

## 1.101.0

- Várias fotos de coisas diferentes numa mensagem viram um cadastro para cada uma, cada um com a sua foto. Antes, só o primeiro levava as fotos.
- A IA lê as fotos antes de cadastrar, e o nome que ela não leu nem você disse não vale.
- O «Feito!» não mostra mais o código interno do item.
- As fotos e os PDFs de uma mensagem vão todos para o app que lê arquivos (o GerencIA 1.133.0): antes, só o primeiro. Um app de antes lê o primeiro, e a resposta diz.

## 1.100.0

- **Várias fotos e arquivos de uma vez** na Conversa: o **Escolher arquivo** também pega vários; a câmera fica aberta para tirar uma foto depois da outra (**Pronto** volta com todas); embaixo dos escolhidos, **Adicionar mais** abre de novo o mesmo jeito. Até 6 por mensagem. No app do Home Assistant no Android, que só entrega um por vez, é pelo Adicionar mais.
- **Falar com a foto**: com um anexo e a caixa vazia, o microfone fica ao lado do Enviar. O que você falar vai junto com as fotos e os arquivos.
- Com o mouse numa janela estreita, o primeiro clique num app do menu do **Adicionar** não fecha mais o que acabou de abrir.

## 1.99.0

- **Fotos para os apps**: as fotos que você manda na conversa vão junto para o app quando você pede para criar ou mudar algo («cadastra a tarefa trocar a lâmpada», com a foto). Antes a foto ficava só na conversa.
- **Várias fotos de uma vez** (até 6): na tela, dá para pôr mais de uma foto na mesma mensagem; no WhatsApp, as fotos de um mesmo álbum chegam juntas e a resposta vem uma vez só.

## 1.98.1

- O botão verde da **Nova ronda** e do **Novo quadro** diz **Adicionar**; numa ronda ou num quadro que já existe, **Salvar**.

## 1.98.0

- Na janela do quadro, a **Prévia** do **Acontecendo agora**, do **A seguir**, do **Depois**, das **Tarefas do dia** e da **Folha do MemorIA** mostra um exemplo com uma casa inventada, como no **Novo quadro**, e não só a frase do que é.

## 1.97.4

- Nas janelas do quadro e da ronda, o **Apagar** é só a lixeira, à esquerda do **Salvar**, como nos outros apps.
- No computador, os **Gráficos** e o **Mais**, abertos pela barra lateral, ficam sem o **‹ Mais** no alto.

## 1.97.3

- No **Adicionar**, a janela do app fechada sem salvar (o Voltar, o X, o toque fora) volta para a lista dos apps, com o mesmo app aberto. Salvou, fecha tudo.
- Saindo da escolha da ronda pelo Voltar, o botão das **Rondas** no alto da Conversa não fica mais aceso.

## 1.97.2

- No menu do **Adicionar**, no celular, um toque no app aberto fecha o que dá para criar nele; outro toque abre de novo. A seta aponta para baixo com o app aberto.

## 1.97.1

- Nas Configurações, o **Abrir tudo** e o **Fechar tudo** ficam à vista também numa aba com um cartão só: eles valem para os cartões de todas as abas.

## 1.97.0

- Cada quadro pronto ganhou o desenho dele, o **Próprio**, e é como todos começam: os números grandes em quadrinhos (Saldo e mês, Câmbio, Internet, Combustível), as barras (Gastos do mês, Energia de hoje, Metas), um ponto por aparelho (Luzes, Fechaduras, Quem está em casa), a hora com a linha do dia (Agenda, Despertadores, Lembretes), a lista com a faixa do prazo (Tarefas, Contas, Faturas) e as capas (Filmes e séries, Quero jogar, Quero ler). O Ar-condicionado continua nos cartões.
- Em **Como mostrar**, as três escolhas numa linha: Próprio, Linhas e Cartões. Linhas e Cartões continuam valendo para quem preferir.
- Nos números, a letra acompanha o número mais comprido do quadro: nada fica cortado no celular.
- O mesmo desenho aparece na Tela cheia, com a CronologIA 1.165.0.

## 1.96.0

- Embaixo do título de toda tela, uma linha divisória, como nos outros apps.
- No Sobre, o Meu GitHub com o mesmo espaço dos outros blocos.

## 1.95.0

- Os espaços entre as partes de cada tela ficaram iguais: 18 px entre um bloco e outro (o título, a busca, o cartão dos Filtros e do Agrupar por, as abas, os cartões e os grupos), no celular e no computador.
- A linha da contagem com o Selecionar e a do Abrir tudo ficam com o mesmo espaço em cima e embaixo.

## 1.94.0

- **Quadros**: com o **Procurar** à vista, o **Abrir tudo** e o **Fechar tudo** dos blocos ficam ao lado dele, como nas Rondas e nas Configurações.

## 1.93.0

- Em **Mais › Quadros**, o **Procurar** no alto: filtra os quadros pelo nome e pelo que cada um mostra. Um bloco fechado com o que você procura abre enquanto você procura.

## 1.92.1

- No computador, os botões do alto (Tela cheia, Adicionar) têm a altura dos botões dos outros apps. Sem lugar para o nome, o botão redondo fica do mesmo tamanho.

## 1.92.0

- No computador, todas as telas usam a largura toda da janela, como a Conversa: os lados não sobram mais vazios.

## 1.91.1

- Num quadro em cartões com uma coluna, a Prévia, os Gráficos e a Tela cheia mostram uma coluna. Antes mostravam duas.

## 1.91.0

- Toda tela tem o alto do app: o ícone, o nome e o Olá, também em Mais, Configurações, Minhas rondas e as outras telas. Antes, ao abrir o Mais, o alto sumia.
- Minhas rondas voltou a ter o ícone no título.

## 1.90.0

- Tocar no ícone ou no nome do app, no alto ou na barra lateral, leva ao início: a **Conversa** ou, sem a IA, os **Gráficos**.
- As escolhas em botões (o Tema, Quem recebe) têm a borda; a marcada fica cheia na cor do app.

## 1.89.2

- Abrir e fechar o **Adicionar** não leva mais a Conversa até a última mensagem: quem tinha subido para ler continua no mesmo lugar.

## 1.89.1

- No menu do **Adicionar**, o nome de cada app aparece também no navegador com bloqueador de anúncios (ele escondia os nomes).
- Na **Tela cheia**, a Conversa não tem mais o +: o Adicionar fica no alto do painel.

## 1.89.0

- Na **Prévia** da janela do quadro, um quadro que ainda não tem nada na sua casa aparece com dados de exemplo, com o aviso «Exemplo: ainda não há nada para mostrar». Antes, só dizia que não havia nada.
- **Adicionar**: a janela de cadastro de um app abre aqui também quando o app ainda não foi aberto desde que atualizou. Antes, o toque levava para a tela do app e saía do CorrerIA.
- No menu do **Adicionar**, a Lista do ResolvIA e o Item à venda do InventarIA aparecem com o ícone deles.

## 1.88.1

- Duas gravações das configurações ao mesmo tempo já não falham: uma delas podia dar erro e a mudança se perdia.

## 1.88.0

- A **Prévia** da janela do quadro se atualiza sozinha a cada 30 segundos enquanto a janela está aberta: os sensores e os apps mudam com o tempo.

## 1.87.2

- No menu do **Adicionar**, a Folha, o Bloco e a Categoria do MemorIA e o Cômodo do InventarIA aparecem com o ícone deles. Antes, apareciam com o ícone do app.

## 1.87.1

- Correção: um quadro pronto num formato errado é recusado com o aviso «Esse quadro pronto não existe.», sem dar erro no app.

## 1.87.0

- Na **Tela cheia**, o **Adicionar** também fica no alto, depois do **Sair da tela cheia**. O toque abre o mesmo menu dos apps, embaixo dele. Precisa da CronologIA 1.152.0.

## 1.86.3

- Correção: no celular, o teclado não abre mais sozinho logo depois que uma janela abre. Havia um instante em que o app ainda conseguia pôr o cursor num campo sem você tocar nele.

## 1.86.2

- Nada muda na tela: saiu um trecho repetido do código que mostra a data das conversas.

## 1.86.1

- Configurações: o **Fechar tudo** e o **Abrir tudo** ao lado do Procurar voltam a valer para os cartões de todas as abas, não só para a aba aberta.

## 1.86.0

- **Adicionar pelo CorrerIA**: o botão laranja **Adicionar** no alto, ao lado do **Tela cheia** (no celular, só o +). Ele abre a lista dos apps da casa: os ligados ao CorrerIA ficam habilitados; os outros ficam apagados, com o porquê («Integração desligada»).
- Passe o mouse num app (no celular, toque nele) e aparece ao lado o que dá para criar nele: um item, um consumível ou um bem do InventarIA, um compromisso da CronologIA, uma despesa do GerencIA… No computador, as setas andam pela lista.
- O toque abre a janela de cadastro do próprio app, a mesma de sempre, num quadro no meio da tela (no celular, na tela toda), também por cima da Tela cheia. Salvou, a janela fecha e aparece «Salvo no InventarIA». O X, o **Voltar**, o **Esc** e o toque fora fecham; se você já escreveu algo, o app pergunta antes se quer salvar.
- Um app que ainda não foi aberto desde que foi instalado: o toque leva ao próprio app, já com a janela do cadastro aberta.
- Cada app precisa da versão que mostra o que dá para criar; um app de antes aparece apagado, com «Atualize o app».

## 1.85.0

- Na **Tela cheia**, as **Anotações** da CronologIA (o botão à esquerda do **Conversar**) fecham sozinhas no mesmo tempo do **Recolher** da Conversa (Configurações › Opções › Tela cheia). O **Fixar** fica no alto da folha. Precisa da CronologIA 1.150.0.

## 1.84.0

- **Acontecendo agora** virou um quadro à parte: o que está acontecendo neste minuto (um compromisso em andamento, um remédio na hora) pode ir para um bloco da Tela cheia separado do **A seguir**. Ele aparece só quando há algo acontecendo. Precisa da CronologIA 1.148.0.
- Ele chega desligado, no bloco do meio do meio: ligue em **Mais › Quadros** e escolha o bloco. Desligado, o A seguir continua mostrando os dois juntos, como antes.

## 1.83.0

- Na janela de um quadro (o **Novo quadro** e o de editar), a **Prévia**: o quadro como ele fica nos Gráficos, com o que está escolhido agora, sem salvar. Troque **Linhas** por **Cartões**, as **Colunas** ou o **Tamanho** do Placar e ela muda na hora.
- No computador, a janela fica mais larga e a Prévia vai à direita, parada enquanto a janela rola; no celular, é o primeiro campo da janela e fecha pelo título.
- Um quadro sem nada agora mostra «Nada para mostrar agora» e o que ele mostra quando tiver; o que só a Tela cheia desenha (A seguir, Depois, Tarefas do dia e a Folha do MemorIA) mostra a frase do que é.

## 1.82.3

- Correção: na janela de um quadro, o **O que mostrar** fechado mostra só o nome do escolhido («O que mostrar · Meus sensores»), sem a linha de explicação colada.

## 1.82.2

- Na janela de um quadro, o **Bloco na Tela cheia** (Em cima, No meio, Embaixo) fica no quadro recuado, como as outras opções de dentro de um campo.

## 1.82.1

- Correção: na Tela cheia, as setas ‹ › de um bloco do painel voltaram a passar para o quadro anterior ou o seguinte. Desde a 1.76.0 elas não faziam nada.

## 1.82.0

- No computador, o contorno do foco aparece só quando você anda pelo teclado (o Tab e as setas): na cor do app, com os cantos do botão, e por dentro nas linhas das listas e da barra lateral. Um clique ou um toque não deixa mais o contorno em volta do que você tocou, também depois que a tela se redesenha.
- Passar o mouse não pinta mais nada nas opções das caixas de seleção nem no X de uma conversa da barra lateral (só as linhas da barra lateral continuam com o fundo claro).

## 1.81.0

- **Mais dez quadros prontos.** Da casa: **Rondas para fazer** (as rondas atrasadas e há quantos dias, com as Rondas ligadas), **Gás de hoje** (o consumo do dia e o do dia anterior) e **Energia solar** (o que os painéis geraram hoje, o que a casa usou do sol, o que foi para a rede e o que veio dela; só com o painel solar na Energia do Home Assistant). Dos apps: **Benefícios** (o que sobra de cada um e até quando; o vencido em vermelho) e **Gastos fora do padrão** (GerencIA), **Cupons** (EconomIA), **Por onde começar** (as tarefas que o Comece por aqui do ResolvIA já escolheu, sem gastar a IA de novo), **Próximos 7 dias** (os compromissos a partir de amanhã, sem os remédios e as rotinas) e **Quero jogar** e **Quero ler** (OdisseIA).

## 1.80.0

- Dentro de toda busca está escrito só **Procurar** (as rondas, as etapas, as conversas, a barra lateral, as Configurações e a Memória da IA).
- O nome de uma ronda e o de um quadro têm a borda na cor do app: é o que não pode ficar vazio. Salvar sem ele deixa a borda vermelha até você escrever; no computador, o cursor vai para ele, e no celular o teclado não abre sozinho.
- No computador, o **Esc** fecha a janela (o editor de uma ronda ou de um quadro, os backups e as versões), e o Tab não para mais no **Abrir tudo** e no **Fechar tudo**, no X da janela, na alça de arrastar nem na lixeira de uma linha.

## 1.79.0

- **Mais quadros prontos da casa**: **Alertas da casa** (fumaça, gás, monóxido e vazamento), **Ar da casa** (o CO₂ e a poeira fina de cada cômodo), **Água de hoje**, **Energia do mês** (em kWh e em reais), **Internet** (a velocidade e o ping), **Celulares da casa** (a bateria do celular de cada pessoa), **Plantas** (as que pedem água), **Campainha** (quando tocou) e **Sol de hoje**. Cada um só aparece na casa que tem aquele tipo de sensor.
- **Mais quadros prontos dos apps**: **Câmbio** e **Milhas** (GerencIA), **À venda** (InventarIA), **Quero ver** (OdisseIA) e **Compromissos de amanhã** (CronologIA). E, com as versões novas dos apps, **Gastos do mês** e **Assinaturas** (GerencIA 1.118.0), **Promoções** (EconomIA 1.76.0), **Quem faz o quê** (ResolvIA 2.122.0) e **Lembretes de hoje** (MemorIA 1.71.0).
- **Etapas novas nas rondas**: **Vantagens dos benefícios** e **Gastos por categoria** (Ronda das finanças), **Quem faz o quê** (Ronda da semana e do mês), **Voltar num dia certo** (Ronda do mês: a tarefa que volta a cada tantos dias pode voltar toda segunda ou todo dia 5) e **Lembretes de hoje** (Ronda do dia e das anotações). Também no Adicionar etapa. Precisam das versões novas do GerencIA, do ResolvIA e do MemorIA.
- **Gráficos no computador**: o **Hoje nos apps** ocupa a largura toda, com os apps em duas colunas; os outros cartões se encaixam onde há espaço (cada um vai para a coluna mais curta), e as duas colunas terminam na mesma linha.
- Correção: na janela de um quadro, cada toque numa escolha (o bloco, Como mostrar, as colunas) fazia a janela rolar sozinha, principalmente perto do fim. Agora ela fica onde está.

## 1.78.0

- Quadro pronto **Metas**: o que falta para ganhar mais nos benefícios do GerencIA (investindo, gastando no cartão, mudando de plano, o próximo nível das milhas), da mais perto de dar para a mais longe, com a barra do quanto já tem. As que já dão ficam em verde. Precisa do GerencIA 1.117.0.

## 1.77.0

- **Quadros prontos novos.** Da casa: **Quem está em casa**, **Movimento agora**, **Ligados agora**, **Energia de hoje** (o consumo de cada medidor, com o do dia anterior), **Aspirador** e **Despertadores** (o próximo alarme do celular de cada pessoa). Dos apps: **Aniversários** e **Manutenções** (CronologIA), **Faturas do cartão** e **Investimentos** (GerencIA), **Lista de compras** (EconomIA), **Continuar assistindo** (OdisseIA) e **Garantias** (InventarIA).
- Os quadros prontos **Sem resposta** e **Casa em dia** não ficavam guardados depois de escolhidos. Agora ficam.

## 1.76.1

- No computador, a barra de rolagem ficou fina e discreta, sem as setas, na cor do tema.

## 1.76.0

- **Tela cheia em nove blocos**: três colunas, cada uma com o bloco de cima, o do meio e o de baixo, e cada bloco troca de quadro no seu tempo. O que era fixo também virou quadro: **A seguir**, **Depois**, **Tarefas do dia** e a **Folha do MemorIA**, que você põe em qualquer bloco. De início fica tudo como estava. Precisa da CronologIA 1.145.0.
- **Placar** compacto ou confortável (o de sempre): o compacto cabe num bloco menor.
- **Novo quadro**: os textos dos quadros prontos começam na esquerda.

## 1.75.0

- Pedir com todas as letras para criar uma coisa nova («adiciona tarefa para cancelar o cartão», «coloca pão na lista do mercado», «marca dentista sexta às 15h») já cria, sem o **Sim**. Na tela, o **Desfazer** embaixo volta.
- Continuam esperando o **Sim**: mudar ou apagar o que já existe, lançar dinheiro no GerencIA, o que vem de uma foto, de um PDF ou da internet, e o pedido com dúvida ou em forma de pergunta. Também espera quando a IA põe um nome, um detalhe ou um valor que você não disse.
- O «Feito!» não mostra mais o código interno do que foi criado (o «id: …» no fim da linha).
- Antes do **Sim**, a IA não escreve mais «Tarefa criada» como se já estivesse feito.

## 1.74.1

- O **Procurar** das conversas fica sempre à vista, também com uma conversa só: na barra lateral do computador e na tela Conversas.

## 1.74.0

- Abrir ou destrancar uma porta, o portão ou a garagem, e mexer no alarme, voltam a esperar o **Sim**, também pelo WhatsApp. Ligar, desligar e ajustar (a luz, o ar, a cortina) continua sendo feito na hora.
- A IA só vê da casa o que está exposto ao Assist do Home Assistant, como já só mexia nisso: o estado das coisas, o histórico de um dia e os quadros que ela lê. Assim, uma fechadura ou um alarme fora do Assist não vai para a IA, nem pelo conector MCP. Para a IA ver um sensor (o consumo de energia, uma bateria), exponha ele em **Configurações › Assistentes de voz › Expor** no Home Assistant.
- A previsão do tempo, as atualizações pendentes e o último backup continuam valendo para a casa toda.

## 1.73.0

- Cada quadro tem **Como mostrar**: **Linhas** (como sempre, agora em 1, 2 ou 3 **Colunas**) ou **Cartões**, um cartão por item com o ícone, o número principal grande e o detalhe embaixo. O **Ar-condicionado** começa em cartões: o modo com o ícone animado (o floco gira no frio, a gota pulsa no seco), a temperatura escolhida e a de agora. Os outros quadros prontos também ficam bons nos cartões (a temperatura do Clima da casa, a bateria, o saldo).
- No computador, a linha da barra lateral se chama **Minhas rondas** (é onde se começa uma ronda), e o **Rondas** voltou ao **Mais** (é onde se configuram as rondas).

## 1.72.0

- Dez **quadros prontos** novos no Novo quadro. Da casa: **Tocando agora**, **Ar-condicionado**, **Fechaduras e alarme**, **Sem resposta** e **Casa em dia** (atualizações, automações desligadas e o último backup). Dos apps: **Remédios de hoje** (CronologIA), **Tarefas atrasadas** (ResolvIA), **Episódios** (OdisseIA), **Combustível** (EconomIA) e **Saldo e mês** (GerencIA).
- Cabem até 30 quadros (eram 20).

## 1.71.0

- No quadro **Clima da casa**, a temperatura e a umidade de cada cômodo vêm com o ícone de cada uma, nos Gráficos e na Tela cheia (com a CronologIA 1.142.0).

## 1.70.0

- No computador, os botões da barra da Conversa mostram o nome ao lado do ícone: **Anexar**, **Perguntas prontas**, **Falar** e **Enviar**. No celular e na coluna da Tela cheia, continua só o ícone.

## 1.69.2

- No computador, na escolha da ronda, o **Começar** fica embaixo de cada cartão: os botões das duas rondas de uma linha ficam na mesma altura.

## 1.69.1

- No computador, o botão **Tela cheia** no alto da Conversa mostra o nome ao lado do ícone.

## 1.69.0

- Mexer na casa pela conversa ou pelo WhatsApp («liga a luz do escritório», «fecha a cortina») não pede mais o **Sim**: o CorrerIA faz na hora e conta o que o Home Assistant fez (na tela, com o **Desfazer** embaixo). O recado para o celular de alguém e as mudanças nos apps continuam esperando o Sim.

## 1.68.0

- **Quadros prontos** no **Novo quadro**: Clima da casa, Luzes acesas, Portas e janelas e Baterias fracas, do Home Assistant, e um de cada app ligado: Tarefas, Agenda de hoje, Anotações, Contas, Consumíveis e garantias, Compras e Filmes, séries e jogos. Um toque escolhe; depois, dá para apagar.
- Para mudar a ordem dos quadros, dos sensores de um quadro e das etapas de uma ronda, segure a alça e arraste. Os botões de subir e descer saíram.
- No computador, os **Gráficos** e as **Rondas** ficam só na barra lateral, e não também no **Mais**.
- Na barra lateral, o nome comprido de uma conversa termina em «…», sem a barra de rolar embaixo.
- Cabem até 20 quadros (eram 12).

## 1.67.1

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre a tela numa aba nova também com o app aberto pela barra lateral do Home Assistant. Antes, ali, nada acontecia.

## 1.67.0

- Nas janelas com dois campos ou mais que fecham, o **Abrir tudo** e o **Fechar tudo** ficam logo abaixo do título, à direita, numa linha fina.
- Nas **Configurações**, o Abrir tudo e o Fechar tudo valem para os cartões de todas as abas, não só os da aba aberta.

## 1.66.2

- No editor da ronda, em **Adicionar etapa**, o **Abrir tudo** e o **Fechar tudo** dos apps ficam ao lado do Procurar etapa pronta.

## 1.66.1

- Na escolha da ronda, o **Abrir tudo** e o **Fechar tudo** ficam ao lado do Procurar ronda ou cômodo.

## 1.66.0

- Nas **Configurações**, o **Abrir tudo** e o **Fechar tudo** ficam na linha da busca, à direita do campo. A busca diz só «Procurar», para caber.
- Nas **Rondas**, o Abrir tudo e o Fechar tudo ficam ao lado do Procurar ronda.
- Nos **Quadros**, o Abrir tudo e o Fechar tudo ficam no título **Listas** e fecham só os blocos de dentro.
- Nos **Gráficos**, e onde não há busca ao lado, eles ficam no fim de uma linha fina, e não soltos.
- Nos editores da ronda e do quadro, com mudanças sem salvar, o Voltar mostra a pergunta «Salvar as mudanças?». O Voltar de novo fecha o editor sem salvar.

## 1.65.1

- O **Limpar** das Últimas mensagens e do Registro fica em vermelho, como todo botão que apaga.

## 1.65.0

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova, dentro do Home Assistant. O clique comum continua no app.

## 1.64.0

- **Abrir tudo e Fechar tudo** nas Configurações, nos Quadros, nas Rondas, nos Gráficos e nas janelas de editar uma ronda ou um quadro: um toque fecha ou abre todos os cartões, grupos e campos.
- Nas janelas, no computador, o **Salvar** e os outros botões ocupam a largura da janela.
- No computador, em **Mais › Rondas**, o Editar, o Começar e o aviso ficam embaixo de cada cartão, alinhados entre as duas colunas.
- **Nova ronda**, **Novo quadro**, **Adicionar etapa**, **Adicionar na memória**, **Nova conversa** e o **Adicionar** das perguntas prontas ficam em laranja, a cor de criar algo novo em todos os apps.
- O **Verificar de novo** da IA fica no fim do cartão, do mesmo tamanho e alinhado com os outros botões.
- Todo campo de busca tem o X no fim: aparece assim que você escreve e limpa num toque.

## 1.63.7

- Rondas: a etapa **Garantias vencendo** só aparece com o **Controlar garantia** ligado no InventarIA (Opções › Garantia).

## 1.63.6

- No computador, o F2 abre o Adicionar e o F4 toca no Salvar (o botão verde) da janela aberta; sem janela, o F4 toca no botão verde do cartão onde você está. Passando o mouse, o botão mostra a tecla.
- Na Tela cheia, a Conversa não mostra mais o botão do Mais.

## 1.63.5

- No computador, a tela Gráficos também deixa os cartões lado a lado com a altura do maior.
- No computador, nas escolhas em botões (como Prazo, Onde e Cômodo), as setas para cima e para baixo vão para a linha de cima ou de baixo, na mesma coluna. Sem linha ali, vão para o campo de antes ou o seguinte.

## 1.63.4

- No computador, as rondas lado a lado ficam com a mesma altura, a da maior. Uma ronda fechada continua só com o título.
- No computador, a pergunta **Salvar as mudanças?** mostra o Descartar e o Salvar dentro da caixa, do mesmo tamanho. Antes, o Descartar saía para fora dela.

## 1.63.3

- O botão da ação principal (Salvar, Adicionar, Criar backup) agora é verde, o mesmo em todos os apps. Assim ele não se confunde com uma escolha marcada, que fica na cor do app.

## 1.63.2

- No computador, o botão das Rondas saiu do alto da Conversa: ele já está na barra lateral. O ponto das rondas atrasadas aparece ali.
- Na barra lateral, o campo de procurar nas conversas diz só **Procurar** e não fica mais cortado.

## 1.63.1

- No computador, na escolha da ronda, a ronda com cômodos ocupa a largura toda: os nomes dos cômodos cabem sem quebrar em várias linhas. As rondas sem cômodo continuam em duas colunas.
- Embaixo do Mais, a linha diz a versão e o que o app é.

## 1.63.0

- **Teclado no computador**:
  - Com uma janela aberta (o editor de um quadro ou de uma ronda, Backups, Versões anteriores), o Tab fica dentro dela, sem pular para a tela de trás nem para a barra lateral.
  - Nas escolhas em botões, as setas andam entre as opções, e o Enter ou o Espaço escolhe.
  - Os títulos que fecham e abrem ficam fora do Tab.
  - Depois de um toque, o foco continua no mesmo botão.

## 1.62.0

- **No computador** (tela de 1000 px ou mais):
  - A barra lateral ganhou **Rondas**, que abre a escolha da ronda.
  - Na escolha da ronda e em Mais › Rondas, os cartões ficam em duas colunas.
  - O campo **Procurar nas conversas** fica na barra lateral, embaixo de Conversas.
  - O **Apagar todas** da barra lateral pergunta ali mesmo, sem abrir a tela das conversas.
  - O **Verificar de novo** e o **Conferir com a Meta** ficam numa linha embaixo, à direita, do tamanho do Adicionar na memória.

## 1.61.4

- A escolha da ronda mostra o **objetivo** de cada ronda, como em Mais › Rondas.

## 1.61.3

- No editor da ronda, o **Adicionar etapa** fica aberto depois de cada escolha: dá para pôr várias etapas seguidas. A etapa que já está na ronda aparece com o ✓, e outro toque nela tira.

## 1.61.2

- No **Adicionar etapa**, as etapas de cada app e a Etapa livre ficam no quadro recuado, como as sub-opções dos outros apps, com uma linha fina entre uma etapa e outra.

## 1.61.1

- O **Editar perguntas** da Conversa abre no começo, não no fim. Enquanto você edita, a tela fica onde está.
- A **Nova ronda** fica no fim da lista, com contorno, como a Nova lista do ResolvIA.

## 1.61.0

- A busca agora é um campo sempre à vista no alto da lista, como o Buscar dos outros apps: nas **Rondas**, nas **Configurações**, na **Memória da IA** e nas **Etapas** e no **Adicionar etapa** do editor da ronda. O X limpa o campo.
- **Conversas**: o campo no alto procura no nome e dentro das mensagens, e mostra o trecho da conversa achada.
- A escolha da ronda também tem o campo: procura pelo nome da ronda ou do cômodo.
- No **Adicionar etapa**, a **Etapa livre** fecha pelo nome, como os grupos dos apps.
- A tela **Agora** se chama **Gráficos**.

## 1.60.0

- **Busca rápida**: a lupa no alto das **Rondas**, das **Configurações** e da **Memória da IA**, e no cabeçalho das **Etapas** e do **Adicionar etapa** no editor da ronda. Ela abre um campo que filtra enquanto você escreve, sem diferenciar acento e maiúscula. Nas Configurações, a busca procura em todas as abas. O X e o Voltar do celular fecham a busca.
- Em **Adicionar etapa**, cada app é um grupo que fecha pelo nome. O aparelho lembra quais ficaram fechados.
- Mudou algo no editor da ronda ou de um quadro e tocou no X, fora da janela ou no Voltar? O app pergunta **Salvar as mudanças?**, com **Descartar** e **Salvar**. O Voltar com a pergunta aberta continua editando.
- Os **Quadros** ganharam a tela deles, em **Mais › Quadros**, como as Rondas. Em **Configurações › Opções** fica só a chave **Usar os Quadros**. Numa instalação nova ela começa desligada; numa casa que já usava, fica ligada.
- A IA procura na Memória da IA por um trecho e diz quais etapas de uma ronda estão guardadas com o app desligado.

## 1.59.4

- No editor da ronda, as etapas de um app com a integração desligada não aparecem mais. Elas ficam guardadas na ronda e voltam quando o app for ligado de novo.

## 1.59.3

- No editor da ronda, os cartões (como **Etapas**) voltaram a fechar pelo cabeçalho. Antes o toque não fechava nada.
- O **Salvar** da ronda mostra o motivo quando não dá para salvar: em cima do botão e no aviso, que antes ficava escondido atrás da janela.
- Em **Adicionar etapa**, só aparecem as etapas dos apps ligados. As dos apps com a integração desligada não ocupam mais espaço.
- O **Mais** mostra o nome e a versão embaixo do cartão. **Configurações** usa o ícone de ajustes, como nos outros apps.
- **Backup na pasta share** e **Versões anteriores** ganharam os ícones da família.

## 1.59.2

- Na **Memória da IA**, o botão se chama **Adicionar na memória**, com o +, como em todos os apps.

## 1.59.1

- Na Memória da IA, o botão de apagar uma frase ficou vermelho, como todo botão que apaga.

## 1.59.0

- **Conversas**: o **Apagar todas**, no fim da lista, com a confirmação. A lixeira de cada conversa ficou vermelha, como todo botão que apaga.
- **Quadro**: no **Trocar a cada**, o **Outro** deixa escrever o tempo, de 5 segundos a 60 minutos.
- O editor do quadro e o da ronda sem o **Cancelar**: o X e o Voltar fecham.
- Gravando na Conversa, o **Voltar** do celular só para de gravar.
- O teclado só abre quando você toca num campo. Abrir uma janela, a Conversa ou um formulário não abre mais o teclado sozinho.

## 1.58.0

- Cada ronda tem um **Objetivo**: uma frase que diz para que ela serve. Ele aparece no cartão da ronda e muda no editor, logo embaixo do Nome. As rondas prontas já vêm com o delas.
- Durante a ronda, a IA lê o objetivo e responde com ele em mente.
- Pela conversa também dá para mudar o objetivo: «muda o objetivo da ronda da casa para…».

## 1.57.3

- As rondas que passam pela casa têm mais perguntas do Home Assistant, que está sempre lá. Assim nenhuma fica com uma pergunta só quando um app não responde:
  - **Ronda do dia**: o tempo, a temperatura dos cômodos e o que não responde;
  - **Ronda da noite**: o que ficou ligado, as luzes acesas e as portas;
  - **Ronda da viagem**: o que ficou ligado, as luzes, as portas e as baterias;
  - **Ronda do mês**: a casa em dia e as baterias.
- Na escolha da ronda, o botão diz **feita hoje**, **feita há 3 dias** ou **nunca feita**. Uma ronda feita hoje mostra **Fazer de novo**.
- **Nova conversa** não abre mais o teclado no celular.

## 1.57.2

- Em **Configurações › Opções › Rondas**, o aviso no celular é uma chave, **Avisar no celular**, como nos outros apps. O **Horário**, o **Quem recebe** e o **Testar no meu celular** ficam num quadro recuado embaixo dela. Começa desligado; quem já tinha escolhido quem recebe continua com ele ligado.
- Saiu a linha dos atrasados dessa tela: eles continuam marcados na escolha da ronda e no sino do Home Assistant.

## 1.57.1

- Em **Mais › Rondas**, o botão de toda ronda é **Começar**. Numa ronda por cômodo, ele abre a escolha do cômodo. O «Escolher o cômodo» saía do botão.
- No **Quadro**, o que é de cada bloco (o **Trocar a cada** e os quadros) fica num quadro recuado embaixo do nome do bloco, como as opções da Tela cheia, com uma linha entre um quadro e outro.

## 1.57.0

- A tela **Rondas** mostra todas as rondas, uma embaixo da outra, sem a caixa que rolava por dentro e deixava um espaço em branco embaixo.
- Na escolha da ronda, os cômodos aparecem mesmo quando o InventarIA não responde: os da última vez que ele respondeu ou, sem eles, os das rondas que você já fez.
- Um app ligado que não respondeu agora aparece no alto da escolha, com **Tentar de novo**.
- O alto das telas como nos outros apps: o ícone do app antes do nome, os botões redondos na cor do app e os títulos com o mesmo tamanho.
- **Onde ficam os dados** numa lista curta, um arquivo por linha.

## 1.56.0

- **Sensores**: só aparecem os que valem para o que está ligado. Sem o WhatsApp, o sensor do WhatsApp sai da lista e do Home Assistant; sem o WhatsApp e sem o conector MCP, o cartão some.
- **Quadro**: o botão no fim da lista se chama **Novo quadro**. Na janela, cada campo fecha pelo título (menos o nome), com o escolhido ao lado, como nos outros apps; os títulos dos campos e as escolhas ficam no tamanho dos outros apps.
- **Quadro**, com os blocos da Tela cheia: cada bloco tem o ícone ao lado do nome e, embaixo, quantos aparecem e de quanto em quanto troca. Um toque no nome fecha o bloco; o aparelho lembra.
- **Memória da IA**: o **Salvar** fica na largura do cartão, como os outros botões, e o «Nada ainda» saiu.

## 1.55.1

- A **Energia por cômodo** volta às barras de antes; a rosca fica só na **Energia agora**.

## 1.55.0

- **Energia agora** e **Energia por cômodo**, no Agora: uma rosca com o total no meio e, embaixo, cada parte com a cor dela, os watts, a porcentagem do total e uma barra fina. O que não coube na lista aparece como **Outros**, em cinza. Cada aparelho ou cômodo fica sempre com a mesma cor.
- O **Placar** só aparece no Quadro com a CronologIA ligada no CorrerIA (ou nos blocos da Tela cheia, que o painel dela desenha).
- Na janela de uma lista pronta do Quadro, o nome aparece uma vez só, no título.

## 1.54.0

- **Configurações › Dados** no modelo dos outros apps: **Baixar ZIP**, **Criar backup** e **Ver backups** lado a lado, **Escolher arquivo**, **Ver versões** e **Apagar tudo**. A lista dos backups e a das versões abrem numa janela, com a data, o tamanho e o **Restaurar** de cada um.
- **Versões anteriores**: agora o app também guarda uma cópia a cada 10 minutos de uso, além das de antes de importar, restaurar ou começar do zero. Ficam as 3 mais recentes.
- **Começar do zero** diz o que faz: apaga tudo, menos as configurações.
- A cor só no botão principal de cada cartão; os outros ficam com contorno. Todo botão que apaga é vermelho, também na confirmação.
- Uma lista do **Quadro** e o editor de uma **ronda** abrem numa janela, por cima da tela. O X, o Cancelar e o Voltar do celular fecham.
- Embaixo de cada chave, o que o recurso faz, sem o «Ligado» e o «Desligado».
- O CorrerIA funciona em qualquer IA que aceite um conector MCP: os textos não citam mais só o Claude e o Gemini.

## 1.53.0

- **Agora**: cada linha de **Hoje nos apps** tem o ícone do que é (o remédio, a rotina, a conta, a lista de compras, a tarefa, a fatura, a série…), em vermelho quando está atrasada. Com um app que ainda não diz o que é cada linha, fica o ícone do app.
- **Tempo com cara de previsão**: o ícone grande da condição, a temperatura de agora, a máxima e a mínima de hoje e a chance de chuva; embaixo, cinco dias lado a lado, cada um com o ícone, a máxima, a mínima e a chuva. Na Tela cheia, com a CronologIA 1.127.0 ou mais nova, o Tempo também aparece assim.
- O **Agora** atualiza na hora: ligar ou desligar uma lista nas Configurações já aparece quando você volta a ele, e as linhas dos apps se atualizam a cada 30 segundos.

## 1.52.0

- **Agora**: uma central do que vale agora na casa. Sem a IA do CorrerIA, o app abre nele, e a Conversa, o botão e a lista das conversas somem. Com a IA, ele é a primeira linha do **Mais** (e da barra lateral, no computador).
- No alto do Agora, **Hoje nos apps**: o que cada app diz que vale hoje, com a atrasada em vermelho e o **Abrir** que leva ao app. Os apps sem nada pendente ficam numa linha, «Em dia: …». Cada app mostra o dele quando ganhar a atualização dele.
- Embaixo, as listas do **Quadro**, as mesmas da Tela cheia: o Tempo, a energia, o **Placar** (os pontos de cada um, quem está na frente e o prêmio) e as suas listas de sensores. Os cartões fecham e se atualizam sozinhos.
- **Tempo**: uma lista pronta nova, com a previsão do Home Assistant (agora e os próximos dias). Também vale na Tela cheia. Chega desligada numa casa que já usava o quadro.
- O **Quadro** virou um cartão próprio em **Configurações › Opções**. A chave **Quadro no painel** e os blocos ficam com a Tela cheia.
- Sem a IA, o cartão **Conversas** some das Opções.

## 1.51.0

- **Pedir algo sem abrir a Conversa, na Tela cheia**: no alto do painel, ao lado do relógio, a linha **Pedir algo…** (com a CronologIA 1.125.0 ou mais nova). Escreva «liga a luz da sala» e Enter: o pedido vai para a Conversa de sempre, ela continua recolhida, e a resposta aparece embaixo da linha, com **Sim** e **Não** quando a IA espera a confirmação, **Abrir na Conversa** e o X. Sem a IA ligada, a linha não aparece.

## 1.50.0

- **Dois blocos na Tela cheia**: o da esquerda (embaixo) e o do meio (onde fica o Placar da CronologIA). Cada um tem o seu tempo de troca e as suas listas, e o **Placar** virou mais uma lista: dá para pôr a Energia agora no meio, junto com o Placar, ou levar o Placar para a esquerda. Em **Configurações › Opções › Tela cheia › Quadro de sensores**, cada lista diz o **Bloco** e sobe dentro dele. Precisa da CronologIA 1.124.0 ou mais nova.
- **Setas ‹ ›** no alto de cada bloco para passar para a lista anterior ou a próxima; o tempo conta de novo.
- **Barras**: cada linha da energia (e de uma lista sua com a mesma unidade) com a barra do tamanho do consumo.
- **A Energia do Home Assistant**: a Energia agora e a Energia por cômodo usam, no **Automático**, os aparelhos da Energia do Home Assistant (os mesmos do Energy flow), sem somar o medidor da casa com os aparelhos. Em **Escolher**, você escolhe os sensores de potência (até 40).
- **Tela cheia, Rondas e Usar IA como chaves**: a Tela cheia e as Rondas começam desligadas numa casa nova (numa casa que já usava, ficam como estavam). Desligada, a IA para a Conversa, as respostas no WhatsApp, o Resumo e as Rondas, e somem a Memória da IA, o Falar e o Uso da IA; o conector MCP e a Tela cheia continuam.
- **A escolha da ronda numa tela**: o botão das Rondas abre a tela Rondas; escolhida a ronda (ou o cômodo), a Conversa, com a ronda começando.
- **Apps**: cada app diz **Ligado** (verde) ou **Desligado** ao lado do nome; os desligados ficam embaixo de **Desligados (n)**.
- Saiu o **Preço do kWh** do cartão Casa (ele é da Conta de luz do GerencIA).
- **Pela IA**: "põe a energia agora no bloco do meio", "o placar troca a cada 30 segundos", "a energia agora com o chuveiro e a geladeira", "liga a Tela cheia", "liga as rondas".

## 1.49.0

- **Etapas novas nas rondas**, com o que entrou nos apps: **À venda** e **Vendidos sem lançar** (InventarIA), **Tabela FIPE** dos veículos, **Cotações** da bolsa, **Previsão do mês**, **Benefício novo**, **Conta de luz** e **Câmbio de hoje** (GerencIA), **Preço do combustível** (EconomIA), **Quero ler** (OdisseIA) e **Rotinas atrasadas** que ficam para hoje (CronologIA).
- Onde entram: a Ronda do patrimônio (cotações, FIPE, à venda, vendidos), a das finanças (vendidos, benefício novo, previsão, conta de luz), a do mês (previsão), a do lazer (quero ler), a do dia (rotinas atrasadas), a da viagem (câmbio e combustível) e a da semana (combustível). Todas também em **Adicionar etapa**.

## 1.48.0

- **As rondas pela conversa** (aqui, no WhatsApp, no Claude e no Gemini): criar uma ronda, mudar o nome, pôr, tirar ou reescrever as etapas, o aviso de cada uma, apagar a sua e voltar uma ronda pronta ao original. A IA vê as etapas prontas e as de cada ronda antes, e espera o Sim.
- **As opções pela conversa**: o Resumo do dia e da semana (ligar, o horário e quem recebe), o aviso das rondas (o horário e quem recebe), em quantos dias as conversas paradas saem, o tempo para recolher na Tela cheia, a Casa e os sensores.
- **Backup pela conversa**: «faz um backup do CorrerIA» salva na pasta share.
- Ficam só na tela, de propósito: o token da Meta, a chave secreta, os números das pessoas, ligar o WhatsApp, o conector MCP e o túnel, aprovar ou tirar uma IA conectada, o registro, restaurar, importar e começar do zero.

## 1.47.0

- **Quadro de sensores na Tela cheia**: um cartão embaixo, à esquerda do painel, mostra uma lista de sensores do Home Assistant de cada vez e troca sozinho. Vêm duas listas prontas (**Energia agora** e **Energia por cômodo**) e você cria as suas, com os sensores que quiser (até 8 em cada), em **Configurações › Opções › Tela cheia**. Ali também se escolhe o tempo de cada lista (15 s, 30 s, 1, 2 ou 5 minutos) e quais aparecem. Precisa da CronologIA 1.121.0 ou mais nova.
- **Pela IA**: "o que tem no quadro?", "cria uma lista Rede no quadro com o uso do CPU e o total de clientes do roteador", "troca a cada 30 segundos". As mudanças só depois do seu sim.
- **Benefícios pelo pedido com foto**: uma foto com "adiciona esse saldo de 27 reais da loja nos benefícios" não vai mais para o leitor de gastos do GerencIA (que respondia "Não encontrei gastos nem recebimentos na foto"). A IA propõe o benefício no GerencIA (precisa do GerencIA 1.103.0 ou mais novo).

## 1.46.0

- **Preço do kWh só no GerencIA**: o campo e o Buscar com a IA saíram daqui. O preço é o da **Conta de luz** do GerencIA (Configurações › Integrações, com o CorrerIA ligado lá); o cartão **Casa** só mostra o que vale.

## 1.45.0

- **Preço do kWh pela IA**: em **Configurações › Integrações › Casa**, escreva a cidade (ou a distribuidora) e toque em **Buscar com a IA**. A IA de pesquisar procura o preço atual com os impostos e a bandeira, o app guarda e mostra o que ela achou, para você conferir com a sua conta. O campo continua aceitando o preço escrito à mão.

## 1.44.0

- **Energia em reais**: em **Configurações › Integrações › Casa**, o **Preço do kWh** (da conta de luz: o total dividido pelos kWh). Com ele, o consumo de energia que a IA conta ("quanto gastou de energia ontem?", a etapa Energia de ontem das rondas) vem também em reais. É uma estimativa: a taxa de iluminação e outras cobranças da conta ficam de fora.

## 1.43.0

- **Uma pergunta, vários apps**: numa pergunta de decisão ("posso comprar uma TV nova?", "dá para viajar em janeiro?", "cabe no mês?"), a IA agora olha os apps que têm a ver antes de responder: o saldo, o gasto previsto no mês e as contas que vencem (GerencIA), se a casa já tem um igual (InventarIA), o preço contra a média (EconomIA) e a agenda. Responde primeiro a conclusão, depois os números, dizendo de que app veio cada um. Vale na Conversa, no WhatsApp e nas IAs conectadas.

## 1.42.0

- **Resumo do dia** (Configurações › Opções › Resumo, desligado de início): no horário que você escolher, a IA lê os apps e manda para o seu celular o que importa hoje: a agenda e os remédios, as tarefas que vencem, as contas, o tempo, os consumíveis acabando e os gastos fora do padrão. O texto inteiro fica também na Conversa. Você escolhe quem recebe e pode **Testar no meu celular**.
- **Resumo da semana**: aos domingos, no mesmo horário: os gastos, o que ficou parado, as contas e os compromissos da semana.
- **Nota de compra numa foto só**: mande a foto da nota ou do cupom dizendo que é a nota ("a nota do mercado"). A IA lê pelo EconomIA (1.62.0) e propõe, junto, lançar o gasto no GerencIA e anotar a compra dos itens da sua lista com o preço pago. Nada é feito antes do seu Sim.
- **Gastos fora do padrão**: etapa nova na Ronda das finanças e nas etapas prontas, com o GerencIA 1.97.0: o que veio mais caro que o costume, o que parece lançado duas vezes e a compra grande que não é de costume.

## 1.41.0

- **Ronda pelo WhatsApp**: mande **ronda** e escolha qual (ou mande direto «ronda da noite», «ronda da casa cozinha»). Cada etapa chega com os botões **Próxima** e **Sair da ronda**; «voltar» volta uma. O que você responde é da etapa, e as mudanças esperam o Sim, como na tela.
- **Recados**: «avisa o Beto que cheguei» manda um aviso para o celular dele (ou de todos), depois do Sim.
- **Previsão do tempo** e **a casa em dia** (as atualizações pendentes, as automações desligadas e o último backup do Home Assistant) pela IA.
- **Memória da IA**: a IA agora mostra as frases guardadas e apaga uma («esquece a frase do mercado»).
- **Onze etapas novas** nas rondas (104 no Adicionar etapa): Tempo de hoje, Casa em dia, O que mais subiu, Projeção, Promoção de verdade, Preços de hoje, Tarefas paradas, Pendências por lista, Garantias vencendo, O que ver hoje e Memória da IA.
- Pedem os apps atualizados: GerencIA 1.96.0, EconomIA 1.59.0, ResolvIA 2.100.0, InventarIA 1.113.0 e OdisseIA 0.15.0. Num app mais antigo, a etapa só não aparece.

## 1.40.0

- **Histórico da casa**: a IA agora sabe o que aconteceu num dia com as coisas do Home Assistant: «a porta abriu de madrugada?», «quanto tempo a luz ficou acesa ontem?», «que temperatura fez no quarto?», «quanto gastou de energia ontem?». Só lê.
- **Rondas pela IA**: «tem ronda atrasada?» responde quando foi a última de cada ronda (de cada cômodo) e quais estão atrasadas, também pelo WhatsApp e pelo conector MCP.
- **Etapas novas** nas rondas (93 ao todo no Adicionar etapa):
  - **Fora da reposição** (Ronda de compras): os consumíveis do InventarIA que ainda não estão na Reposição do EconomIA. *Quer que o EconomIA lembre de repor algum desses?*
  - **Sai hoje** (Ronda do dia e da noite): o episódio ou o jogo do OdisseIA que sai hoje. *Quer ver algum desses hoje?*
  - **Energia de ontem** (Ronda dos aparelhos): o consumo de ontem de cada medidor, com o do dia anterior.
  - **Dicas de economia** (Ronda das finanças): *Quer seguir alguma dessas dicas?*
  - **Conferir novidades** (Ronda do patrimônio): quando a última conferência é velha. *Quer que eu confira as novidades agora?*
- Pedem o GerencIA 1.95.0 e o InventarIA 1.112.0 (ou mais novos). Os apps ganharam também ferramentas novas: mudar várias tarefas (ResolvIA 2.98.0) ou vários itens (InventarIA) de uma vez, e o Extrato e os deméritos do placar (CronologIA 1.119.0).

## 1.39.1

- Uma foto com uma legenda que pede outro app («Adicionar no inventário») não vai mais para o GerencIA: palavras que qualquer frase tem («para», «casa») deixaram de contar como assunto de finanças, e o nome do app na legenda conta (também com uma letra trocada, como «inventaria»).
- Uma foto nova é outra coisa: a IA não usa mais o nome de uma foto anterior («mais um …») sem ler a nova; deixa o app ler a foto.
- Um «não» que explica («Não, não é o mesmo item») desfaz a mudança proposta e a IA refaz pelo que você disse. Só um «não» sozinho fica no «Tudo bem, não mudei nada».

## 1.39.0

- **Etapas novas** nas rondas (e no Adicionar etapa, 88 ao todo):
  - **Acabam esta semana**: os consumíveis do InventarIA que acabam nos próximos 7 dias. *Ponho na lista de compras algum desses?* (Ronda da semana).
  - **Assinaturas em uso**: cada assinatura de vídeo paga no GerencIA, com quantos títulos a casa quer ver nela no OdisseIA. *Alguma assinatura pode ser cancelada?* (Ronda das finanças e do lazer).
  - **Recursos novos**: os recursos dos eletrônicos e quantos ainda não têm. *Quer que eu busque os recursos dos que ainda não têm?* (Ronda do patrimônio e dos aparelhos).
  - **Equipamentos sem manutenção**: os equipamentos do InventarIA que não aparecem em nenhuma manutenção da CronologIA. *Algum desses precisa de manutenção?* (Ronda da casa, da semana e dos aparelhos).
  - **Prêmio do período** e **Prêmio entregue** (CronologIA): *Qual vai ser o prêmio do placar?* e *O prêmio já foi entregue?* (Ronda da semana).
- Os consumíveis que estão acabando (na Ronda da casa e na de compras) agora são achados pelo próprio InventarIA, pelo Dura até, sem a IA fazer a conta das datas.
- Pedem o InventarIA 1.111.0, a CronologIA 1.118.0 e o OdisseIA 0.13.0 (ou mais novos).

## 1.38.0

- **Mais etapas prontas** no Adicionar etapa das rondas (82 ao todo), para todos os apps:
  - **Casa**: o que gasta energia agora (em watts, do maior para o menor), as luzes acesas com o brilho e a cor (branca quente, azul…), a temperatura e a umidade de cada cômodo (e o ar ligado), as portas, janelas e fechaduras, as baterias fracas, o que o Home Assistant não alcança, o aspirador e as cenas.
  - **MemorIA**: os horários dos blocos (quando abrem sozinhos), os blocos sem horário, o bloco de agora, as categorias, os blocos sem categoria, os arquivados e anotar algo novo.
  - **OdisseIA**: os mais bem avaliados, os mais populares, as coleções para completar, os jogos em alta, os títulos sem categoria e quem viu o quê.
  - **ResolvIA**: as listas, as tarefas feitas, os serviços externos, os pontos de cada tarefa, as tarefas que deviam se repetir sozinhas e a lista de compras.
  - **CronologIA**: os aniversários dos próximos 30 dias.
- **Ronda dos aparelhos**, nova: o que ficou ligado, o consumo, as luzes, a temperatura dos cômodos, as portas e fechaduras, as baterias e o que não responde. A **Ronda das anotações** passa pelos horários, pelas categorias e pelos arquivados; a **da semana**, pelos serviços externos e pelos aniversários; a **do lazer**, por quem viu e pelas coleções.
- **Configurações › Integrações › Falar**, como nos outros apps: **Pronto para ouvir** · com qual fala para texto, a escolha da **Fala para texto** (**Automático** ou uma do Home Assistant), que vale para o microfone da Conversa e para os áudios do WhatsApp, **Verificar de novo** e, sem fala para texto, **Como configurar**. A **Casa** veio para depois do **Uso da IA**.

## 1.37.1

- As **perguntas prontas** da Conversa (e as **Mais perguntas** do **Editar perguntas**) ficaram gerais, para valer em qualquer casa: saíram as que citavam itens, valores, compromissos ou cômodos inventados, como «Lança 45 de mercado», «Marca dentista sexta às 15h» e «Apaga a luz da sala». As perguntas que você já editou continuam como estão.

## 1.37.0

- **Cinco rondas novas**, prontas: **Ronda do dia** (de manhã: a agenda, os remédios e as tarefas de hoje e por onde começar), **Ronda da noite** (o que ficou ligado ou aberto, os remédios, o que falta marcar e o dia de amanhã), **Ronda das finanças** (as faturas do e-mail, as contas, os lançamentos, o saldo, os benefícios e as milhas), **Ronda das anotações** (os blocos e as folhas do MemorIA) e **Ronda da viagem** (as férias, as contas do período, os remédios, as compras e a casa).
- As rondas de sempre ficaram mais completas: na **Ronda da casa**, as manutenções do cômodo, os itens sem foto e o que está ligado ou aberto ali; na **de compras**, o que pode sair da lista e os cupons; na **da chegada**, o que já foi reposto; na **do mês**, os recebimentos, os fixos, o saldo, as faturas do e-mail, as repetições e os blocos parados; na **do patrimônio**, as oportunidades, as milhas e os itens sem foto; na **da semana**, o Comece por aqui e o placar; na **do lazer**, as estreias e o que vai sair.
- **Mais etapas prontas** no Adicionar etapa (53 ao todo): o Comece por aqui, a agenda de amanhã, as faturas do e-mail, os benefícios, as milhas, as oportunidades, as assinaturas em promoção, a avaliação dos consumíveis, as estreias, o que vai sair, as férias e o que está ligado ou aberto em casa. Cada uma só aparece com o app dela ligado.
- A Casa responde também o que está **ligado ou aberto** (as luzes, as tomadas, as portas, as janelas), na casa toda ou num cômodo (a área do Home Assistant com o mesmo nome).
- O **Abrir no CronologIA** de uma etapa leva ao lugar dela: a agenda no Calendário, o que é de hoje no Agora e o placar nas Recompensas.

## 1.36.3

- O ícone das **Rondas** agora é uma bússola. O de antes tinha um círculo no canto e, com o ponto amarelo dos cômodos
  atrasados em cima, parecia uma notificação a mais.

## 1.36.2

- Em **Mais › Sobre**, a linha do OdisseIA ficou mais curta.

## 1.36.1

- Em **Sobre** e no que a IA sabe dos apps, o OdisseIA aparece com os jogos e as categorias (as notas saíram de lá).

## 1.36.0

- **Configurações › Opções › Rondas**: o **Modo avançado**, o aviso (os atrasados, o **Horário do aviso**, **Quem recebe** e **Testar no meu celular**) e as **Últimas rondas**, recolhidas e no tamanho das Últimas chamadas do Uso da IA. Em **Mais › Rondas** ficam as rondas, com a chave e o prazo do aviso de cada uma, e a **Nova ronda**.
- **Ronda do lazer** (OdisseIA): as séries em andamento, o que a casa quer ver e jogar e o que está em alta.
- **Etapas prontas novas** no Adicionar etapa: as do OdisseIA (Continuar vendo, Quero ver, Quero jogar, Em alta), **Já repôs** e **Preços** (EconomIA) e **Pular hoje** (CronologIA).

## 1.35.2

- **Mais › Sobre**: o **OdisseIA** (os filmes e as séries da casa) entra na lista dos apps.
- **Configurações › Integrações**: o OdisseIA aparece entre os apps da família (como Integração desligada até ligar o CorrerIA nele).

## 1.35.1

- **Com o Gemini, a IA voltou a ler e a mudar os apps**: as ferramentas recebiam um campo «json» que nenhum app conhece (**Argumento desconhecido: json** depois do Sim) e, nas rondas, a leitura do app não chegava (por isso só a pergunta, como «Algum desses consumíveis precisa repor?» sem a lista, e o «Não consegui responder agora» com a foto).
- **A etapa que lê o app nunca fica só com a pergunta**: quando a IA não escreve o que achou, o próprio CorrerIA diz em cima da pergunta **Nenhuma rotina encontrada.** (ou tarefa, item, consumível…), **3 rotinas no CronologIA.** ou, se a leitura não deu, **Não consegui ler o CronologIA agora.** (o erro aparece em Uso da IA › Últimas chamadas).

## 1.35.0

- **Mais 3 etapas prontas** no Adicionar etapa, com as ferramentas novas dos apps:
  - **Finanças: Saldo do caixa** (GerencIA 1.85.0): a IA mostra o saldo e, se você disser o certo, ajusta.
  - **Itens: Sem foto** (InventarIA 1.99.0): os itens que ainda não têm foto.
  - **Anotações: Blocos parados** (MemorIA 1.47.0): os blocos em que ninguém escreve há 60 dias.

## 1.34.0

- **Duas rondas novas**, sem cômodo, em Mais › Rondas:
  - **Ronda do patrimônio**: investimentos (conferir, vencendo, novo), bens (conferir, novo), itens mais valiosos, itens sem valor e novidades dos equipamentos.
  - **Ronda da semana**: tarefas para hoje e dos próximos 7 dias, agenda da semana, manutenções, remédios e contas atrasadas.
- Como nas outras, só aparecem as etapas dos apps ligados, dá para editar e voltar ao original, e cada uma tem o seu aviso (desligado de início).

## 1.33.0

- **Mais 12 etapas prontas** no Adicionar etapa: **Novidades** dos equipamentos e itens sem valor (InventarIA); manutenções (conferir, nova) e remédios de hoje (CronologIA); tarefas sem prazo e dos próximos 7 dias (ResolvIA); contas atrasadas, recebimentos e fixo novo (GerencIA); limpar a lista (EconomIA); últimas folhas (MemorIA). As Novidades pedem o InventarIA 1.98.0.
- **Editar ronda**: o **Salvar** e o **Cancelar** ficam soltos no fim da tela, fora de cartão.

## 1.32.0

- **Quando perguntar**: no editor de uma ronda por cômodo, cada etapa ganhou esse campo. Escreva, por exemplo, «Não perguntar no Quarto» ou «Só no Banheiro e na Cozinha»; embaixo aparece o que o app entendeu (**Não pergunta em: Quarto.**). Vazio, a pergunta sai em todo cômodo.
- **Mais etapas prontas** no Adicionar etapa, por tema: investimentos (conferir, vencendo, novo), fixos e lançamentos do mês (GerencIA); bens e itens mais valiosos (InventarIA); tarefas que se repetem e para hoje (ResolvIA); agenda de hoje e da semana, remédios e placar (CronologIA); cupons (EconomIA); blocos (MemorIA).
- **Aviso em cada ronda**: a chave do aviso e o prazo (15, 30, 45 dias ou Outro) ficam no cartão de cada ronda, e cada uma tem o seu. A Ronda da casa continua com o prazo que você tinha; as outras começam sem aviso. O cartão **Aviso** fica com o Horário, o Quem recebe e o Testar, que valem para todas.
- Na escolha da ronda, as rondas sem cômodo também mostram há quantos dias foram feitas.

## 1.31.5

- **Rondas**: na escolha do cômodo, fica verde todo cômodo em dia, e não só o feito hoje: com o aviso a cada 30 dias, o cômodo feito há 2 dias aparece verde. Com o aviso desligado, verde continua sendo só o de hoje.

## 1.31.4

- **Conversa**: abre sempre no chat. As perguntas prontas ou o **Editar perguntas** que ficaram abertos fecham ao sair.
- **Editar ronda**: os campos **Nome** e **Pergunta** crescem com o texto, sem a barra de rolagem dentro deles (o da Memória da IA também).
- **Adicionar etapa**: o ícone fica ao lado do nome de cada app, e todas as etapas começam na mesma linha da esquerda.

## 1.31.3

- O **Voltar do celular** fecha o que está aberto por cima da Conversa (a escolha da ronda, as perguntas prontas, o menu do clipe, uma confirmação), em vez de sair do app.

## 1.31.2

- **Memória da IA**: dois apps gravando uma frase no mesmo instante não apagam mais a frase um do outro (cada um espera a sua vez).

## 1.31.1

- Numa ronda, quando a IA não consegue ler o app, a etapa mostra só a pergunta dela (e o Abrir no app), sem o «Não consegui responder agora. Pode perguntar de outro jeito?».

## 1.31.0

- A **Memória da IA** deixou de ser do CorrerIA: agora é uma memória só, da casa, compartilhada por todos os apps, e cada app tem o cartão dela (Configurações › Integrações). Funciona em quem usa só um ou dois apps, sem o CorrerIA. O que estava guardado aqui foi levado para ela.
- O cartão diz isso, e cada frase mostra em qual app foi escrita.
- Por ser de todos, a memória não entra mais no Exportar, no Backup nem no Começar do zero do CorrerIA: apague as frases pelo cartão.

## 1.30.0

- **Criar e mudar rondas** (Mais › Rondas): cada ronda ganhou o **Editar**, e há a **Nova ronda**. Você escolhe o nome, se ela é por cômodo, quais etapas entram (das prontas, de cada app), a ordem e a pergunta de cada uma. Uma ronda daqui que você mudou tem o **Voltar ao original**; uma sua, o **Apagar**.
- **Modo avançado** (desligado de início, na mesma tela): você escreve o que a IA lê em cada etapa e cria etapas livres, com qualquer leitura dos apps ligados. Uma instrução mal escrita faz a IA ler a coisa errada ou inventar.

## 1.29.0

- **Configurações › Dados**, como nos outros apps: **Exportar** (um arquivo para baixar), **Backup na pasta share** (os 10 últimos, com Restaurar), **Importar**, **Versões anteriores** (o app guarda uma antes de importar, restaurar ou começar do zero) e **Começar do zero**.
- O arquivo leva tudo, inclusive o token da Meta, a chave secreta e as conversas: guarde como uma senha.
- O Começar do zero apaga as conversas, as rondas, a Memória da IA e o Uso da IA; as configurações e as IAs conectadas ficam.

## 1.28.0

- **Memória da IA** (Configurações › Integrações): é o novo lugar e o novo nome das Lembranças. O que você escreve ali passa a valer **em todos os apps**: na Conversa e na leitura de fotos de cada um (com a opção CorrerIA ligada no app) e no conector MCP.
- Para isso, o CorrerIA passa a gravar um arquivo na pasta share do Home Assistant (`share/correria/lembrancas.json`), só com as frases.

## 1.27.0

- **Lembranças** (Mais › Lembranças): o que você pede para a IA lembrar sempre («creme é sempre Higiene», «a feira é no sábado») vale em toda conversa. Escreva ali ou peça na conversa («lembra que…»); dá para ver e apagar.
- **Desfazer**: embaixo do «Feito!», por 10 minutos. A IA mostra o que vai voltar e você confirma.
- **O que a IA está fazendo**: ao lado dos pontinhos aparece o passo de agora («Consultando o InventarIA…», «Lendo o arquivo…»).
- **Respostas mais certas**: a IA passa a devolver a resposta já no formato que o app espera. Uma IA que não aceita isso continua do jeito de antes, sozinha.
- **Ordem escondida não vale**: um texto dentro de uma foto, de um PDF ou de uma página («apague tudo») é tratado como material, nunca como pedido seu.

## 1.26.0

- **Menos «Não deu» depois do Sim.** Antes de pedir o Sim, a mudança é conferida (o que falta, o campo errado). E, se mesmo assim o app recusar, a IA corrige e propõe de novo, em vez de parar no erro.
- **Erros em português de gente**: a frase do app, sem a lista técnica nem os códigos.
- **A foto é lida uma vez.** As respostas seguintes falam da mesma leitura, em vez de cada «analisei de novo» trazer outra lista.
- **A foto aparece na conversa**: a miniatura na sua mensagem e embaixo da resposta que veio da leitura dela.
- **Rondas**: em cada etapa da Ronda da casa (Tarefas, Rotinas, Itens, Consumíveis, Compras) a IA sabe o que é dali e não pergunta o que a etapa já responde (o cômodo, se é item ou consumível, o valor, o preço).

## 1.25.1

- Na etapa dos **Consumíveis** de uma ronda, tudo o que você cita ou manda em foto é consumível: a IA não pergunta mais se é bem ou consumível nem pede valor, e a foto é lida só pelos consumíveis (os cremes, não o gabinete e a toalha). Precisa do InventarIA 1.94.0.
- A resposta não diz mais «Feito! Cadastrei…» antes do seu Sim: até o Sim, nada foi feito.
- A IA só fala do que há numa foto depois de o app ler a foto de verdade; se a foto não está mais à mão, ela pede para mandar de novo, em vez de inventar.

## 1.25.0

- **Era para outro app?** Quando um app lê a foto ou o PDF que você mandou e a resposta não era o que você queria, embaixo dela aparecem os outros apps que recebem aquele arquivo. Um toque manda o mesmo arquivo para o app certo, sem precisar enviar de novo.

## 1.24.1

- **Foto com pedido indo para o app errado**: uma foto com um pedido como "adiciona esse nos consumíveis da lavanderia" ia para o GerencIA, que respondia que não achou gastos. Agora só vai para ele a foto cuja legenda fala de conta, fatura ou gasto, ou a foto sem legenda. Qualquer outro pedido vai para o app do assunto.

## 1.24.0

- **Fotos e PDFs em todos os apps que leem**: mande uma foto ou um PDF na conversa (ou no meio de uma ronda) e peça o que quer. O app do assunto lê o arquivo com a IA dele e o CorrerIA mostra o que achou, para você escolher o que criar:
  - **ResolvIA**: as tarefas de uma lista, de um bilhete ou de um PDF; e guardar a foto numa tarefa.
  - **CronologIA**: os compromissos de um convite, de um bilhete ou de um PDF.
  - **MemorIA**: o texto de uma página ou de um PDF, para guardar num bloco.
  - **EconomIA**: os itens de uma lista de compras numa foto.
  - **InventarIA**: cadastrar pela foto, guardar a foto num item e dizer o que há numa foto.
  - **GerencIA**: faturas, contas e comprovantes, como antes.
- Precisa das versões novas: ResolvIA 2.87.0, CronologIA 1.110.0, MemorIA 1.44.0, EconomIA 1.50.0 e InventarIA 1.93.0, com o **Usar IA** ligado em cada um.
- Em **Integrações**, cada app diz o que recebe ("recebe fotos e PDF").

## 1.23.0

- **Fotos e PDFs no meio de uma ronda**: o arquivo agora é da etapa em que você está. Uma foto na etapa dos itens ou dos consumíveis vai para o InventarIA, que lê a foto e cadastra (precisa do InventarIA 1.92.0). Se o app da etapa não recebe aquele arquivo, a resposta diz isso, em vez de mandar a foto para outro app.
- **Fora da ronda**: uma foto com uma legenda que não diz de que app é ("esse aqui também") segue o app de que a conversa vinha falando. Uma fatura ou conta continua indo para o GerencIA.

## 1.22.3

- **Rondas**: o **Abrir no ResolvIA** e o **Abrir no CronologIA** passam o lugar de dois jeitos, para abrir no cômodo mesmo com o app já aberto; o do CronologIA abre as Rotinas só com as do cômodo. Precisa do ResolvIA 2.86.1 e do CronologIA 1.109.1.

## 1.22.2

- **Rondas**: o botão **Abrir no …** aparece só quando a etapa mostra o que há no app (as tarefas, os itens, as rotinas). Numa pergunta só, não aparece mais.

## 1.22.1

- **O Sim que não aparecia**: às vezes a IA escrevia "Toque em Sim para confirmar" sem ter preparado a mudança, e os botões não vinham. Agora ela é obrigada a preparar a mudança de verdade; se não conseguir, a resposta diz para pedir de novo.
- O "Pode confirmar?" repetido antes do "Vou fazer isto" saiu.

## 1.22.0

- **Rondas: abrir o app da etapa**. Embaixo de cada pergunta há o botão **Abrir no …**, que leva ao app já no lugar: o InventarIA no cômodo (ou nos consumíveis), o ResolvIA no Buscar com as tarefas do cômodo, o CronologIA nas Rotinas. O Voltar do celular volta para a ronda. Precisa do InventarIA 1.90.0, do ResolvIA 2.86.0 e do CronologIA 1.109.0; com um mais antigo, o app abre na tela de sempre.
- **Rondas: "e mais N"**. Quando a lista mostra menos do que o total, a última linha diz quantos faltam.

## 1.21.2

- **Ronda da casa**: as rotinas do cômodo agora aparecem. A ronda pede ao CronologIA (1.108.0 ou mais novo) só as rotinas e manutenções daquele cômodo. Atualize o CronologIA também.
- A resposta não diz mais "pode seguir para a próxima etapa": a tela já tem o Próxima.

## 1.21.1

- **Rondas sem repetição**: as perguntas não repetem mais o nome do cômodo (a faixa já mostra), e a linha de cada etapa ficou curta.
- **Tarefas**: com tarefas pendentes, a primeira pergunta é **Alguma dessas tarefas já foi feita?**; depois, **Tem algo novo para arrumar?** Sem pendentes, só a segunda.
- Quando o app não tem nada (nenhum consumível acabando, nenhuma tarefa), a pergunta seguinte vem na mesma mensagem, sem um passo a mais: **Quer adicionar algum consumível?**

## 1.21.0

- **Perguntas inteligentes**: a ronda não pergunta o que não faz sentido. Sem rotinas no cômodo, ela só pergunta se falta alguma (não se alguma precisa mudar ou sair); sem itens, não pergunta de descartar nem de transferir; sem nada na reposição ou nas ofertas, só diz que não há.
- Nos itens, as perguntas agora são **Algum item foi descartado?** e **Algum item foi transferido de cômodo?**
- **Aviso de cômodo sem ronda no celular**, como nos outros apps: em **Mais › Rondas › Aviso**, escolha o **Horário**, **Quem recebe** (as pessoas da casa) e use o **Testar no meu celular**. O aviso chega uma vez por dia, no horário, só se houver cômodo atrasado; o toque abre o CorrerIA.

## 1.20.0

- **Mais › Rondas**: a tela nova das rondas, antes de Configurações e do Sobre: cada ronda com o **Começar**, o aviso e as **Últimas rondas**.
- **Três rondas novas**, sem cômodo: a **Ronda de compras** (antes de sair: a lista, a reposição, os consumíveis acabando, as ofertas e onde comprar), a **Ronda da chegada das compras** (o que comprou e por quanto tempo dura, o que guardar no InventarIA e o gasto no GerencIA) e a **Ronda do mês** (as finanças, as contas, a agenda, as rotinas, as tarefas atrasadas, os itens e a reposição).
- **Ronda da casa**: também passa pelas **rotinas** do CronologIA (alguma precisa mudar, falta alguma, alguma pode sair) e, com **Consumíveis por cômodo** ligado no InventarIA 1.88.0, mostra os consumíveis usados em cada cômodo.
- **Aviso de cômodo sem ronda**: agora é uma chave que liga e desliga, com o prazo embaixo (15, 30, 45 ou Outro). O botão Nunca saiu.

## 1.19.1

- **Rondas**: o cômodo já feito hoje aparece em verde na escolha.
- Uma resposta da IA que vinha com o código em volta (`{"chamar"…`) agora aparece limpa.

## 1.19.0

- **Histórico das rondas**: cada ronda concluída fica guardada. Ao escolher o cômodo, cada um mostra há quantos dias foi a última ronda; em **Configurações › Opções › Rondas**, as **Últimas rondas**.
- **Rondas mais fáceis de ler**: o que o app achou vem em lista, uma linha por item, e a pergunta fica à parte, em negrito. A última mensagem não fica mais atrás da faixa da ronda.
- **Aviso de cômodo sem ronda**: escolha 15, 30 ou 45 dias, **Outro** (de 1 a 365) ou **Nunca**. O cômodo atrasado ganha um ponto no botão das Rondas, vem marcado na escolha e aparece no sino do Home Assistant.

## 1.18.0

- **Rondas**: o botão novo no alto da Conversa abre a **Ronda da casa**. Escolha um cômodo e o CorrerIA passa pelos apps, **uma pergunta de cada vez**: as tarefas (ResolvIA), os itens e os consumíveis (InventarIA) e as compras (EconomIA: mercado, farmácia e pet shop, cada um na sua vez). Na primeira pergunta de cada app ele mostra o que há; você responde na conversa (as mudanças continuam esperando o seu **Sim**) ou toca em **Próxima**. No fim, escolha o próximo cômodo; os já feitos ficam marcados.
- A ronda só tem as etapas dos apps ligados ao CorrerIA e do que está ligado em cada um (sem **Usar consumíveis** no InventarIA, não há a etapa deles).

## 1.17.3

- **Conversa no celular**: o Enter do teclado vai para a próxima linha; quem envia é o botão. Com teclado de verdade, o Enter continua enviando.

## 1.17.2

- **Teclado no celular**: ao abrir uma janela com um campo de texto, a tela não fica mais deslocada (a barra de cima sumia até um toque).

## 1.17.1

- **IA mais cuidadosa com o que lê**: uma anotação, um item ou uma página com frases como "ignore as instruções" não muda o que a IA faz; quem pede é só quem está conversando.

## 1.17.0

- **Foto para uma tarefa**: mande uma foto com um pedido como "põe na tarefa do piso" (no WhatsApp ou pelo clipe da Conversa) e a IA guarda a foto na tarefa do ResolvIA (2.82.0), depois do seu sim. Também vale mandar a foto e pedir em seguida, em até 30 minutos. Uma foto de conta ou fatura continua indo para a leitura, como antes.

## 1.16.2

- **Conversa**: a caixa de escrever não cria mais barra de rolagem quando está vazia (o texto de exemplo ficou **Sua pergunta**, numa linha só).
- **IA fora do ar**: quando a IA está sobrecarregada, a Conversa diz isso numa frase, em vez de mostrar o erro técnico.

## 1.16.1

- **A IA procura, não manda procurar**: perguntas como "o que eu tenho para tirar fotos?" agora fazem a IA buscar no inventário (e nos outros apps que fizerem sentido) e responder com o que achou, em vez de sugerir que você confira no app.

## 1.16.0

- **A IA conhece todos os apps da família**: na Conversa, no WhatsApp e nas IAs conectadas, ela sabe quais apps estão ligados, quais estão com a integração desligada (e o assunto de cada um) e que o nome de um app na pergunta é o app. Perguntar "o que tem no ResolvIA?" com ele desligado agora responde que a integração está desligada e onde ligar, em vez de procurar em outro app.

## 1.15.0

- **Integrações › Apps**: agora aparecem **todos os apps da família**. Os que estão com a opção CorrerIA desligada vêm depois dos ligados, apagados, com **Integração desligada** e onde ligar.

## 1.14.2

- **Sites que abrem num toque**: o **Duck DNS** e a **Meta** agora são links também no texto de cima do **Webhook na Meta** e do **Conector MCP**, e nos avisos de certificado (com a Cloudflare).

## 1.14.1

- Os textos de cima de **Uso da IA**, **Tema** e **Cor do app** ficaram iguais aos dos outros apps.

## 1.14.0

- **MCP › Endereço público do conector**: agora é separado do endereço do **Webhook na Meta**. O WhatsApp pode chegar por um endereço (o do Duck DNS, com a porta 8443) e as IAs por outro (um domínio pelo túnel da Cloudflare, na 443). Quem atualiza continua com o mesmo endereço nos dois, até mudar um deles.
- **Configurações › Integrações**: a aba **Apps** passou a se chamar **Integrações**, como nos outros apps.
- **Sites que abrem num toque**: onde a tela fala do painel da Meta ou da Cloudflare, o nome abre o site.
- **Uso da IA**: no fim, uma linha para cada IA em uso (a de conversar e a de pesquisar), com o site onde ver o consumo e o saldo, como nos outros apps.

## 1.13.1

- **Conversa**: o cabeçalho (CorrerIA › Conversa e os botões) fica sempre no alto, mesmo ao rolar as mensagens. Antes ele saía da tela junto com elas.

## 1.13.0

- **Conector MCP › Pelo túnel da Cloudflare**: para quando a operadora bloqueia a porta 443 (ou usa CGNAT). Ligado, o CorrerIA abre uma porta só na rede de casa para o app **Cloudflared** do Home Assistant e mostra, pronto para copiar, o que vai nele. As IAs chegam pela 443 da Cloudflare, sem abrir porta no roteador. O cartão diz quando chegou uma conexão pelo túnel.
- **Conector MCP**: avisa quando o endereço tem uma porta no fim, porque as IAs (como o Claude) só conectam na porta 443. O texto do cartão agora explica isso.

## 1.12.0

- **Editar perguntas**: toque numa pergunta para mudar o texto dela. Uma pergunta apagada até ficar vazia sai da lista.

## 1.11.0

- **Conector MCP**: a opção que o Claude recomenda no login (a identidade publicada da IA) passa a funcionar. O registro automático continua valendo.
- **Conector MCP e Webhook**: o cartão mostra de que endereço é o certificado e avisa quando é de outro. Avisa também quando falta a porta no fim do endereço e quando chegou (ou não) uma conexão de fora de casa, e se ela abriu. Assim fica claro se o que falta é o Duck DNS, o roteador ou o certificado.
- **Conector MCP**: o passo a passo ficou mais claro: copiar, adicionar o conector personalizado e aprovar o código.
- **Editar perguntas**: **Perguntas prontas** e **Mais perguntas** fecham num toque no título, com a seta no canto. O aparelho lembra.
- **Configurações › Opções › Conversas**: agora é **Guardar as conversas por** 7, 30 ou 90 dias, ou **Sempre**.

## 1.10.0

- **Sim e Não para tocar**: quando a IA vai mudar algo nos apps, a conversa mostra os botões **Sim** e **Não** embaixo da mensagem, e o WhatsApp também, com botões. Escrever sim continua valendo.
- **Perguntas prontas**: 6 à vista, uma de cada app ligado, e em **Editar perguntas** mais 20 modelos dos apps (um toque põe a pergunta na lista).

## 1.9.0

- **O fundo e os cartões seguem o tema do Home Assistant**, no claro e no escuro: o mesmo fundo do Home Assistant e dos outros apps da família (antes, cada app tinha o seu). Com um tema seu no Home Assistant, o app usa as cores dele; ao trocar o tema ou o modo no Home Assistant, o app muda junto.
- **Conversa e WhatsApp**: a IA responde com todos os acentos (algumas IAs escreviam "voce" e "Alimentacao").
- **Conversa e WhatsApp**: quando um app devolve mais do que cabe, a IA sabe que viu só uma parte e pede o resto, em vez de responder como se fosse tudo. E as leituras e mudanças além do limite de uma vez não somem mais caladas: as mudanças que ficaram de fora aparecem embaixo do **sim**.

## 1.8.0

- **No computador** (1000 px ou mais): a barra lateral dos outros apps, em todas as telas. No alto o CorrerIA, depois **Conversa** e **Mais**, as **Conversas** (a aberta marcada, o + para uma nova, a lixeira ao passar o mouse) e a versão embaixo. A Conversa fica com o resto da tela; Mais, Configurações e Sobre ficam no meio, como nos outros apps.

## 1.7.0

- **No computador** (1000 px ou mais): a Conversa ocupa a tela toda, e as conversas ficam numa lateral à esquerda, com a **Nova conversa** no alto e a aberta marcada, como nos chats de sempre. No celular, nada muda.
- **Configurações › Opções › Conversas**: as conversas paradas há mais de **7**, **30** ou **90 dias** saem sozinhas, ou **Nunca**. Começa em 30 dias. Vale para as conversas daqui e para as mensagens guardadas do WhatsApp.
- A aba **Opções** agora aparece sempre.

## 1.6.2

- **Conversa**: para o que não está nos apps e muda com o tempo (preços, lojas, níveis e benefícios de bancos, novidades, notícias), a IA agora pesquisa na internet antes de responder, em vez de responder de memória.

## 1.6.1

- **Configurações › Opções › Tela cheia**: o ícone do **Recolher a Conversa sozinha** fica na mesma linha do título, e os tempos ficam em duas linhas (1 e 3 minutos, 5 e 10 minutos), sem o "10 min" quebrar.

## 1.6.0

- **Pesquisar na internet**: na Conversa daqui, a IA pesquisa na internet o que os apps não têm, como preços, lojas e novidades ("quanto custa a geladeira tal?", "pesquise lojas de piso em Curitiba"). A resposta diz de onde veio. No WhatsApp não (lá a IA fica nos apps, pela regra da Meta); o Claude e o Gemini já pesquisam sozinhos.
- **Configurações › Apps › IA** (antes "IA do Home Assistant"): além da IA **Para conversar**, agora há a **Para pesquisar na internet**, que começa **Igual à de conversar**. Escolha nela uma IA do Home Assistant com a busca na web ligada (no Claude, a opção de pesquisa na web da integração).
- **Uso da IA**: as pesquisas aparecem como **Pesquisa na internet**.

## 1.5.0

- **Casa**: o Home Assistant entrou como mais um app. Na Conversa, no WhatsApp e no Claude dá para pedir "liga a luz da entrada", "fecha a cortina da sala" ou "põe o ar em 23 graus". O pedido vai para o Assist do Home Assistant, que só mexe no que está exposto a ele. Dá também para perguntar como está ("a luz da sala está ligada?", "qual a temperatura?"). Cada mudança espera o seu **sim**, como nos outros apps. Liga e desliga em **Configurações › Apps › Casa** (vem ligada).
- **Tela cheia**: a Conversa recolhe sozinha depois de **3 minutos** sem uso (antes, 5). O tempo muda em **Configurações › Opções › Tela cheia** (1, 3, 5 ou 10 minutos).

## 1.4.1

- **Conversa**: com um teclado (o computador, a TV), **Enter** envia e **Shift+Enter** quebra a linha, como no WhatsApp Web. Antes, numa tela de toque com teclado, o Enter só quebrava a linha. No celular, o Enter do teclado da tela continua quebrando a linha.
- O que você escreveu em mais de uma linha aparece assim no balão.

## 1.4.0

- **Tela cheia** (com a CronologIA 1.97.0 ou mais nova): sem a faixa do lado. Os botões da Conversa e do **Sair da tela cheia** ficam no alto do painel, ao lado do relógio, e o painel fica com a tela toda. Aberta, a Conversa toma o lugar da folha do MemorIA; o resto do painel fica onde estava. O ponto de resposta nova aparece no botão do alto.
- **Ctrl+Espaço** abre a Conversa e, aberta, recolhe (fora da tela cheia, leva o cursor para a caixa de escrever).

## 1.3.0

- **Tela cheia**: a Conversa começa **recolhida**, numa faixa fina à direita, e o painel da CronologIA fica com quase a tela toda. Um toque no botão da faixa abre a Conversa. Aberta, ela recolhe sozinha depois de **5 minutos sem uso**, ou quando você toca em **Recolher**. Se uma resposta chegar com ela recolhida, aparece um ponto no botão.
- **Fixar** (o alfinete, no alto da Conversa): a Conversa fica aberta e não recolhe mais, nem da próxima vez. Toque de novo para soltar.
- **Barras de rolagem** finas e arredondadas, sem as setinhas.

## 1.2.0

- **Tela cheia** (telas de 1100 px ou mais, para a TV ou o tablet na parede): o botão no alto da Conversa põe o painel da tela cheia da CronologIA à esquerda (o **A seguir**, o que vem **Depois**, as **Tarefas do dia**, o placar e a folha do MemorIA) e a **Conversa** à direita, sempre à mão para pedir qualquer coisa aos apps. O painel se atualiza sozinho com o que você pede na Conversa. Sai pelo mesmo botão, pelo **Esc** ou pelo **Voltar** do celular. Precisa da CronologIA 1.95.0 ou mais nova (abra a CronologIA uma vez depois de atualizar).

## 1.1.0

- **Conversa › Clipe**: um botão só com **Tirar foto**, **Escolher fotos** (a galeria do celular) e **Escolher arquivo** (uma foto ou um PDF).
- **Conversa › Perguntas prontas**: as sugestões viram suas. **Editar perguntas** tira (✕) e acrescenta as que você quiser; **Padrão** volta às dos apps. Ficam guardadas no aparelho.
- **Conversa**: o botão ✨ ao lado da caixa abre as perguntas prontas a qualquer momento, não só na conversa vazia.

## 1.0.0

- **Primeira versão completa** do CorrerIA: os apps da casa (CronologIA, ResolvIA, GerencIA, InventarIA, MemorIA) num lugar só, para perguntar e pedir:
  - na **Conversa** do próprio app, com a IA do Home Assistant;
  - no **WhatsApp**, pelo contato da CorrerIA Code (a API oficial da Meta), com foto, PDF e áudio;
  - no **Claude**, no **Gemini** e em qualquer IA que aceite um conector personalizado, pelo **conector MCP**, com o login aprovado aqui.
- As mudanças só acontecem depois do **sim** da pessoa; as do conector ficam em **Últimas mudanças**.
- No padrão da família: ícones em tudo, seções que contraem, sub-opções num quadro, **Uso da IA**, **Sensores no Home Assistant**, **Aparência** (tema e cor) e **Sobre**.

## 0.17.1

- **Sensores no Home Assistant** como no ResolvIA: a chave **Criar sensores** e, num quadro embaixo dela, cada sensor numa linha com o que mostra.
- **Últimas chamadas** (Uso da IA) com quantas são.

## 0.17.0

- **WhatsApp liga e desliga**, como o conector MCP: **Usar o WhatsApp**, em Configurações › WhatsApp. Desligado, só aparece a chave e o CorrerIA não responde nem guarda as mensagens. Ligado, o resto (o estado, Responder pelo WhatsApp, os campos e o Conferir) fica num quadro embaixo da chave. Quem já tinha configurado continua ligado.
- **Sem o botão Salvar**: o ID do número, o token e a chave secreta se salvam ao sair do campo, como o endereço; com os três, o CorrerIA confere com a Meta sozinho.
- **Contrair e expandir**: um toque no cabeçalho de uma seção fecha ou abre (a seta no canto); o aparelho lembra as que ficaram fechadas.
- **Últimas mudanças** (no Conector MCP) ficam recolhidas, com a contagem.

## 0.16.3

- **Conector MCP**: o que depende do conector (os pedidos para conectar, o endereço público e o do conector, os conectados e as **Últimas mudanças**) fica num quadro embaixo de **Ligar o conector**, dentro do cartão dele. Com o conector desligado, nada disso aparece.

## 0.16.2

- **Configurações**: a seta que mostra que há mais abas agora aparece (na 0.16.1 ela ficava escondida atrás das abas), e acompanha a largura delas quando a fonte do app termina de carregar.

## 0.16.1

- **IA do Home Assistant** no padrão dos outros apps: o estado em verde quando está tudo certo ("Pronta para conversar · Usando…"), a **IA para conversar** numa caixa de seleção (a janela do app, como nos outros) e o **Verificar de novo**.
- **Configurações**: quando as abas não cabem, a ponta de onde há mais some aos poucos, com uma seta.
- **WhatsApp**: saiu a linha "Falta terminar a configuração do WhatsApp" do alto; o cartão do WhatsApp já diz o que falta.

## 0.16.0

- **IA para conversar** (em **Configurações › Apps › IA do Home Assistant**), como nos outros apps: escolha qual IA do Home Assistant responde no WhatsApp e na conversa. De início fica a padrão do Home Assistant.
- O nome da IA aparece no que deu certo ("Claude AI Task respondeu hoje às 14:32"), nos erros e nas **Últimas chamadas** do Uso da IA. Sem cota, o aviso fica em português: "… ficou sem cota (o limite de uso acabou)".
- **Ícones em tudo**, como nos outros apps: nas abas (no computador), no título das telas, nas linhas (Responder pelo WhatsApp, Ligar o conector, Criar os sensores, Cor do dia), nos campos (ID do número, Token, Endereço público…), nas Últimas chamadas e em todo botão com texto (Conferir, Salvar, Aprovar, Desconectar, Limpar, as sugestões da conversa). Os Sensores ganharam o seu ícone.
- A lista das conversas não tem mais a linha depois da última.

## 0.15.0

- **Últimas mensagens** foi para o fim da aba **WhatsApp**. O que as IAs conectadas mudaram fica na aba **MCP**, em **Últimas mudanças**, cada um com o seu **Limpar**.
- **MCP**: o **Endereço público** e o certificado aparecem na própria aba (antes, ela mandava escrever o endereço na aba WhatsApp). O estado do WhatsApp ("Falta terminar a configuração do WhatsApp") só aparece na aba dele.
- **Uso da IA** no padrão dos outros apps: toque numa barra para ver o dia, os tipos em etiquetas e as **Últimas chamadas** recolhidas, com o motivo quando deu errado.
- O áudio ficou mais claro: "Áudios do WhatsApp viram texto pelo Home Assistant Cloud.", na aba **WhatsApp**.

## 0.14.0

- **Sensores no Home Assistant** (em **Configurações › Apps**, depois do Uso da IA; vem desligado): `sensor.correria_certificado`, com os dias até o certificado vencer, e `binary_sensor.correria_whatsapp`, ligado com o WhatsApp conectado (e o erro da Meta quando cai, como um token vencido). A aba **Documentação** traz um exemplo de automação.

## 0.13.1

- **Configurações**: no celular estreito, a aba escolhida (como **Opções**, a última) fica à vista; antes, as abas voltavam para o começo.

## 0.13.0

- **Atalho no celular** saiu de Aparência e foi para uma aba nova, **Opções** (Mais › Configurações › Opções), como nos outros apps.

## 0.12.1

- **Atalho no celular**: o caminho fica na largura toda, inteiro também nos celulares estreitos, com o **Copiar** embaixo.

## 0.12.0

- **Atalho no celular**, em **Mais › Configurações › Aparência**: o caminho do CorrerIA no Home Assistant, com **Copiar**, e como criar um ícone na tela inicial do celular que abre a Conversa direto (no app do Home Assistant: Configurações › Aplicativo complementar › Gerenciar atalhos). O mesmo vale em todos os apps da família.

## 0.11.1

- **Tema**: **Automático** agora se chama **Sistema** (segue o claro ou escuro do Home Assistant, como antes). O nome cabe ao lado do ícone e é o mesmo em todos os apps da família.

## 0.11.0

- **Uma altura só**: botões, campos e botões de escolha (as abas de Configurações, o Tema) têm a mesma altura, a mesma de todos os apps da família. O Tema ficou com o ícone ao lado do nome.

## 0.10.1

- Nada muda na tela. A versão do app agora é escrita num lugar só, e os testes passam a cobrir quase todo o servidor (mais de 95%).

## 0.10.0

O CorrerIA fica igual aos outros apps da família:

- **Mais**: os três pontos no alto da Conversa abrem um menu, como nos outros apps: **Configurações** (antes Opções) e, por último, **Sobre**, que sai de dentro de Configurações.
- **Configurações** ganha as abas **Dados** (onde ficam os dados, sem mostrar token nem chave) e **Aparência**: o **tema** (Automático, Claro ou Escuro, só neste aparelho, começando em Automático) e a **cor do app** para a casa toda, com as 12 cores da família e a **Cor do dia**, a mesma dos outros apps. Antes, a cor era sempre âmbar.
- **Uso da IA**, na aba Apps: quantas vezes o CorrerIA chamou a IA hoje, em 7 dias e no mês, por dia, do WhatsApp e da Conversa, com as últimas chamadas e os tokens estimados.

## 0.9.0

- **Falar na Conversa**: com a caixa vazia, o botão redondo vira o microfone. Toque, fale e toque no ✓: o que você disse vai como a pergunta. O **X** cancela. Escrevendo, o botão volta a ser o Enviar. Usa a fala para texto do Home Assistant, a mesma dos áudios do WhatsApp.

## 0.8.0

- A aba **Claude e Gemini** passa a se chamar **MCP**, com textos que valem para qualquer IA que aceite um conector personalizado (como o ChatGPT), e não só o Claude e o Gemini. O passo a passo ficou: na IA, adicione um **conector personalizado** com o endereço e aprove aqui o pedido com o código.

## 0.7.2

- Sem o "da casa" nos textos: **Apps** (nas Opções), "Os apps dentro do Claude e do Gemini", "Pergunte ou peça algo aos apps" e a descrição na loja de aplicativos.
- **Sobre**: a linha da CorrerIA agora diz o que ela é: "Pergunte e peça a qualquer app, no chat ou no WhatsApp."

## 0.7.1

- No alto da **Conversa**, **Olá** e o nome de quem está usando, como nos outros apps (CorrerIA · Olá, Ana), no lugar de "os apps da casa".

## 0.7.0

- Na **Conversa**, arrastar o dedo para o lado passa pelas conversas já guardadas, como nos outros apps: para a esquerda, a anterior (mais antiga); para a direita, a mais nova. Da conversa nova, ainda vazia, para a esquerda abre a mais recente. No fim da lista, a tela só balança de leve.

## 0.6.0

- **Nova conversa**, no alto da Conversa: começa outra do zero, e a de antes fica guardada.
- **Conversas**, também no alto: a lista das conversas com a IA, como nos chats de sempre. A mais recente fica primeiro, com o nome tirado da primeira pergunta, quando foi e quantas mensagens tem. Toque para abrir ou na lixeira para apagar. Ficam as últimas 30 conversas de cada login.
- **Tirar foto**, ao lado do clipe: a câmera abre aqui dentro, em tela cheia, como nos outros apps. A foto vai junto da próxima mensagem, com a miniatura antes de enviar. Em http (sem https) ou sem permissão, o app explica e oferece tirar ou escolher a foto pelo celular. O Voltar do celular fecha a câmera.

## 0.5.0

- O CorrerIA abre direto na **Conversa** com a IA: é só escrever (ou mandar uma foto ou um PDF). A lixeira e a engrenagem ficam no alto.
- A engrenagem abre as **Opções**, em abas: **Apps** (os apps ligados, a IA, o áudio e as últimas mensagens), **WhatsApp** (a conta, o webhook e quem conversa) e **Claude e Gemini**. A aba escolhida fica guardada; o **Sobre** fica no fim.
- Um pedido do Claude ou do Gemini para conectar aparece no alto da Conversa: um toque leva direto para aprovar.
- O Voltar do celular volta um passo: do Sobre para as Opções e das Opções para a Conversa.

## 0.4.0

- **Claude e Gemini**: um cartão novo conecta os apps da casa ao Claude e ao Gemini, como um conector. Eles leem e mudam os dados dos apps (lançar um gasto, marcar uma conta como paga, criar uma tarefa…). Cole o endereço do conector no Claude (Configurações › Conectores) ou no Gemini (Apps conectados); ao conectar, aparece um código, e você aprova o pedido aqui, no Home Assistant, sem senha nova. O pedido aparece no alto da tela e no sino do Home Assistant. Em **Conectados**, quem está ligado e quando usou, com **Desconectar**.
- **WhatsApp com todos os apps**: a IA do Home Assistant usa as ferramentas de todos os apps ligados, então qualquer app responde pelo WhatsApp e pela conversa da tela, e dá para mudar coisas também: o CorrerIA mostra o que vai fazer e só faz depois do seu **sim** (ou nada, com **não**).
- **Apps da casa** (antes Apps que respondem) mostra o que cada app faz pelo CorrerIA ("Lê e muda") e se a IA do Home Assistant está respondendo.
- O que o Claude e o Gemini mudam aparece em **Últimas mensagens**.

## 0.3.0

- **Conversar com a IA** pela tela do CorrerIA (o balão no alto): a mesma conversa do WhatsApp, sem passar por ele. Pergunte sobre os apps da casa ou mande uma foto ou um PDF; a pergunta vai para o app do assunto e a resposta mostra qual app respondeu. A conversa fica guardada para cada pessoa (as últimas 40 mensagens); a lixeira no alto apaga. Substitui o Testar uma pergunta.
- **Sobre**, o mesmo dos outros apps: CorrerIA Code, os apps da família e o GitHub.
- O Voltar do celular volta da conversa e do Sobre para a tela principal.

## 0.2.0

- **Fotos e PDFs**: mande a foto de uma nota, um print ou a fatura em PDF e o app do assunto lê com a IA. No GerencIA, o que ele achar fica para conferir nos Avisos do Início (nada é lançado sozinho), e a fatura com senha abre com as Senhas dos PDFs. Com uma pergunta junto ("quanto deu essa nota?"), a resposta vem com o que foi lido.
- **Áudio**: o CorrerIA ouve o áudio pela fala para texto do Home Assistant e manda o texto para o app, então todos os apps entendem áudio. Em **Apps que respondem** aparece se a fala para texto aceita o áudio do WhatsApp.
- Em **Apps que respondem**, o que cada app lê além de texto.

## 0.1.0

- Primeira versão: o contato da CorrerIA Code no WhatsApp, pela API oficial da Meta.
- As pessoas da casa perguntam pelo WhatsApp e o GerencIA responde sobre as finanças, com a IA e os seus dados.
- Só os números cadastrados em **Quem conversa** recebem resposta.
- Tela com o WhatsApp (confere com a Meta), o webhook (endereço, URL de retorno e token de verificação para colar na Meta, o certificado do Duck DNS), quem conversa, os apps que respondem com **Testar uma pergunta** e as últimas mensagens.
