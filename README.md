# CorrerIA para Home Assistant

![CorrerIA](correria/logo.png)

Um App do Home Assistant que junta os apps da família num lugar só: a **Conversa** da própria tela, o **WhatsApp** (um contato da CorrerIA Code, pela API oficial do WhatsApp Business) e qualquer IA que aceite um **conector MCP**. Pergunte ("quanto gastei com mercado este mês?", "o que tem na agenda amanhã?") e peça ("lança 45 de mercado", "marca a tarefa do lixo como feita"): a IA usa as ferramentas de cada app, e as mudanças nos apps só acontecem com o seu **Sim**.

<p align="center">
  <img src="docs/conversa.png" width="19%" alt="A Conversa com a IA: perguntar, lançar com o Sim e a agenda de amanhã">
  <img src="docs/rondas.png" width="19%" alt="A Ronda da casa na Sala: o que o app tem e uma pergunta de cada vez">
  <img src="docs/apps.png" width="19%" alt="Configurações › Integrações: os apps da família e o que cada um faz">
  <img src="docs/whatsapp.png" width="19%" alt="Configurações › WhatsApp: a conta da Meta e quem conversa">
  <img src="docs/claude-gemini.png" width="19%" alt="Configurações › MCP: o pedido de conexão com o código">
</p>

## Instalação

Precisa do Home Assistant 2025.8 ou mais novo.

1. No Home Assistant: **Configurações → Aplicativos → Loja de aplicativos**.
2. No menu **⋮ → Repositórios**, adicione:
   ```
   https://github.com/diegozapella63/CorrerIA-ha
   ```
3. Procure **CorrerIA** na loja, toque em **Instalar** e depois em **Iniciar**.
4. Ative **Mostrar na barra lateral** e siga a aba **Documentação** (a conta na Meta, o Duck DNS, a porta 8443 no roteador e o conector MCP).
5. Em cada app da família, ligue **Mais › Configurações › Integrações › CorrerIA**.

[![Adicionar o repositório ao Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdiegozapella63%2FCorrerIA-ha)

## O que tem

- **Conversa**: perguntas e pedidos para todos os apps de uma vez, com fotos e PDFs (o app do assunto lê), o **Falar** e as perguntas prontas. Cada mudança nos apps mostra o que vai fazer e espera o **Sim**; o **Desfazer** volta atrás. Numa pergunta de decisão ("posso comprar uma TV nova?"), a IA junta o saldo, o inventário, os preços e a agenda.
- **A casa**: "liga a luz da sala", "o que ficou ligado?" vão para o Assist do Home Assistant. A IA só vê e só muda o que está exposto ao Assist. Ligar, desligar e ajustar é feito na hora; abrir ou destrancar uma porta, o portão ou a garagem e mexer no alarme esperam o Sim. A IA também diz a previsão do tempo e conta o que uma luz ou um sensor fez num dia. Ela manda recados para o celular de alguém, depois do Sim.
- **Rondas**: um roteiro pronto pelos apps, **uma pergunta de cada vez**, com o que cada app já tem antes da pergunta. A **Ronda da casa** passa cômodo por cômodo (tarefas, rotinas, manutenções, itens, consumíveis, compras e o que ficou ligado); há também as do dia, da noite, da semana, do mês, das compras, da chegada das compras, das finanças, do patrimônio, das anotações, do lazer, dos aparelhos (o consumo, as luzes, a temperatura dos cômodos e as baterias, pelo Home Assistant) e da viagem. Dá para fazer na tela ou pelo WhatsApp, mudar qualquer uma, criar as suas e receber o aviso no celular quando uma ficar atrasada. A **Revisão do mês** passa pelos números de todos os apps e pergunta só o que dá para fazer.
- **Gráficos**: o que vale agora na casa. O que cada app diz para hoje, o tempo, a energia (uma rosca com o total), o placar do CronologIA e os seus quadros. No fim, os gráficos da casa, com os números de todos os apps: a saúde da casa, quem faz o quê, o que piorou no mês, o orçamento e o que acaba em 14 dias. Sem a IA, o CorrerIA abre aqui.
- **Análise da casa**: na Conversa, «como estamos?» ou «o que piorou?» e a IA responde com os números de todos os apps.
- **Quadros**: os seus sensores e quadros prontos (Clima da casa, Luzes acesas, Ar-condicionado, Baterias fracas, Remédios de hoje, Saldo e mês, Combustível…), em linhas ou em cartões. Aparecem nos Gráficos e na Tela cheia. E os dos números dos apps: O que piorou, O que acaba em 14 dias, Orçamento × realizado, Pendências atrasadas, Diário parado, Rotinas puladas, Novidades dos jogos, Gastos que subiram, Preço subiu ou caiu, Compras da semana, Feriados e pontes e InventarIA: por fazer. O Mapa da Tela cheia mostra o que está em cada lugar.
- **Tela cheia**: num monitor ou tablet, o painel do CronologIA com a Conversa ao lado e os quadros trocando sozinhos. A linha **Pedir algo…** manda um pedido curto sem abrir a Conversa. O botão **YouTube** abre o YouTube no lugar da Conversa (o link, a busca e os Recentes), ou o **Chrome virtual**: um Chrome inteiro no servidor, com a sua conta (nos computadores Intel/AMD, pelo [neko](https://github.com/m1k1o/neko)).
- **Adicionar pelo CorrerIA**: o botão **Adicionar** mostra os apps da casa e o que dá para criar em cada um (um item do InventarIA, um compromisso do CronologIA, uma despesa do GerencIA…); um toque abre a janela de cadastro do próprio app ali mesmo.
- **Resumo do dia e da semana**: a IA lê os apps e manda um aviso curto para o celular de quem você escolher.
- **Avisos**: no sino do Home Assistant, quando um app para de responder; no celular de quem você escolher, quando sai um modelo novo do Claude ou do Gemini.
- **WhatsApp**: as pessoas da casa conversam com os apps pelo WhatsApp, também por áudio e foto.
- **Qualquer IA com MCP**: o conector, com login aprovado no painel do Home Assistant (pela porta 443 do roteador ou pelo túnel da Cloudflare). Você escolhe se cada uma pode mudar os apps ou só ver. Com o **Aprovar no celular**, abrir uma porta ou mexer no alarme espera o Sim no celular de quem você escolher.
- **Memória da IA**: uma memória só, da casa, compartilhada por todos os apps.
- **Gemini Notebook**: o resumo do mês, o que você pede na Conversa e o que os apps mandam vão para um notebook seu do Google (por enquanto, só mandar).
- **Conta do Google**: as listas da casa (lançamentos, investimentos, itens, compras, tarefas e agenda) em planilhas do seu Google Drive, e o Resumo do mês e os blocos do MemorIA em documentos, sempre em dia.
- **E-mails do governo**: os avisos do governo que chegam no seu Gmail viram mensagem na Conversa e no celular, com o valor e o vencimento. Um toque e o Sim põem a conta no GerencIA ou o prazo no CronologIA.
- **Uso da IA**: quantas vezes o app chamou a IA, com os tokens estimados, o tamanho do pedido e o site onde ver o consumo. A cada pergunta, só vão para a IA as ferramentas dos apps que ela cita, e a conversa continua do ponto em que parou («e no mês passado?»).
- **Sensores no Home Assistant**: o que vence hoje nos apps, a nota da casa, as rondas atrasadas, o resumo do dia, o certificado e a conta do WhatsApp, para usar nas automações.
- **Dados**: exportar, backup na pasta share (um por semana, sozinho), importar, versões anteriores e começar do zero.

A Tela cheia, as Rondas e os Quadros começam desligados: cada um liga em **Configurações › Opções**. Sem a IA, o CorrerIA continua com os Gráficos, a Tela cheia e o conector MCP.

## Os apps da família

| App | O que é |
|---|---|
| [CronologIA](https://github.com/diegozapella63/cronologia-ha) | agenda da família, remédios, rotinas e placar |
| [ResolvIA](https://github.com/diegozapella63/resolvia-ha) | listas de tarefas com prazos, pontos e repetição |
| [GerencIA](https://github.com/diegozapella63/gerencia-ha) | finanças: caixa, cartões, investimentos |
| [InventarIA](https://github.com/diegozapella63/inventario-ha) | inventário da casa: cômodos, itens e valores |
| [EconomIA](https://github.com/diegozapella63/economia-ha) | lista de compras com o melhor preço perto de casa |
| [MemorIA](https://github.com/diegozapella63/memoria-ha) | cadernos de anotação que abrem na hora certa |
| [OdisseIA](https://github.com/diegozapella63/OdisseIA) | filmes, séries, jogos e livros: o que ver, jogar, ler e onde |

## Estrutura

```
repository.yaml               repositório de apps
correria/                     o app (config, Dockerfile, ícone, documentação)
correria/app/server.py        servidor (só biblioteca padrão do Python): a tela e a porta pública
correria/app/apps.py          acha os apps da casa e fala com eles
correria/app/ferramentas.py   as ferramentas de todos os apps juntas
correria/app/ia.py            a IA da Conversa e do WhatsApp
correria/app/mcp.py           o conector MCP
correria/app/oauth.py         o login do conector, aprovado no painel
correria/app/whatsapp.py      o WhatsApp (a API oficial da Meta)
correria/app/casa.py          a casa: o Assist e os aparelhos do Home Assistant
correria/app/rondas.py        as Rondas
correria/app/quadro.py        os Quadros
correria/app/indicadores.py   os gráficos da casa, com os números de todos os apps
correria/app/relatorio.py     o Relatório e o PDF
correria/app/youtube.py       o YouTube da Tela cheia
correria/app/notebook.py      o Gemini Notebook
correria/app/google_conta.py  a Conta do Google (o login)
correria/app/planilhas.py     as listas da casa em planilhas do Google (com planilhas_ler.py e documentos.py)
correria/app/emails_gov.py    os E-mails do governo, no Gmail (com gov.py)
correria/app/dados.py         exportar, backup, importar e começar do zero
correria/app/www/             interface (HTML, CSS e JavaScript, sem etapa de build)
correria/chrome/              o Chrome virtual (só nos computadores Intel/AMD)
docs/                         telas de exemplo do README (tools/prints_readme.py refaz)
tests/                        testes: tests/run.sh (servidor e tela)
```

## Desenvolvimento

Rodar no computador, os testes e as capturas deste README (`python3 tools/prints_readme.py`, com uma casa inventada): veja o [AGENTS.md](AGENTS.md) e o [tests/README.md](tests/README.md).

## Créditos

Ícones [Lucide](https://lucide.dev) (ISC), fontes [Barlow](https://fonts.google.com/specimen/Barlow) e [Barlow Condensed](https://fonts.google.com/specimen/Barlow+Condensed) (SIL Open Font License). O Chrome virtual é o [neko](https://github.com/m1k1o/neko) (Apache-2.0). Licença do app: [MIT](LICENSE).

Feito por **CorrerIA Code** · desenvolvimento de softwares.
