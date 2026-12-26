# Instruções para quem for mexer neste repositório (pessoas ou IAs)

> Leia também o `PADROES.md`: os padrões da família, iguais em todos os apps. Este arquivo diz o que é só deste app e como cada padrão é feito aqui. O que mudou em cada versão (o pedido do dono e os nomes das funções) está no `HISTORICO.md`: procure nele (grep) antes de mexer numa parte; a versão nova entra no fim dele.

CorrerIA é um app (add-on) do Home Assistant que junta os apps em três lugares: o **WhatsApp** (o contato da CorrerIA Code, pela API oficial da Meta: WhatsApp Business, Cloud API), qualquer IA com MCP (como servidor MCP, com login OAuth aprovado no painel: o Claude, o Gemini, o ChatGPT…) e a conversa da própria tela. Cada app publica as suas ferramentas (ler e mudar); no WhatsApp e na tela, a IA do Home Assistant usa essas ferramentas (a casa e a criação clara vão na hora; o resto, só depois do "sim" da pessoa); as IAs com MCP chamam as mesmas ferramentas pelo conector. Faz parte de uma família de apps do mesmo dono, que conversam entre si pelo Home Assistant:

| App | Repositório | O que é |
|---|---|---|
| CorrerIA | `diegozapella63/correria-ha` (este) | os apps no WhatsApp e em qualquer IA com MCP |
| GerencIA | `diegozapella63/gerencia-ha` | finanças; ferramentas e a conversa com anexos (`/api/integracao/conversa`) |
| CronologIA | `diegozapella63/cronologia-ha` | calendário, rotinas, remédios, placar |
| ResolvIA | `diegozapella63/resolvia-ha` | listas de tarefas, pontos, repetição |
| InventarIA | `diegozapella63/inventario-ha` | inventário da casa |
| MemorIA | `diegozapella63/memoria-ha` | cadernos de anotação |
| EconomIA | `diegozapella63/economia-ha` | lista de compras e preços |
| OdisseIA | `diegozapella63/OdisseIA` | filmes, séries, jogos e livros |

O Home Assistant instala direto do GitHub (`repository.yaml` + `correria/config.yaml`), a partir da branch `main`: o que está em `main` é o que os usuários recebem.

No `config.yaml`, `url` aponta para o repositório e o `panel_admin` fica no padrão do Home Assistant (o painel só para administradores): aqui ficam o token da Meta, a chave secreta, os números das pessoas e a aprovação das IAs conectadas.

A porta do painel (8099) só atende o Home Assistant (`PERMITIDOS`, o endereço do ingress), nunca a própria máquina: o Chrome virtual roda nela, e um site aberto ali mandaria pedidos como se fosse o painel (1.169.0). Nada daqui pode chamar o 8099 por dentro; nos testes, sem o `DEV`, use o `pelo_painel(S)` do `tests/base.py`.

## Estrutura

```
correria/config.yaml        versão e opções do app (porta pública 8443, /ssl só para leitura; /share para gravar a Memória da IA, share/familia/memoria_ia.json, e os backups em share/correria/backups)
correria/CHANGELOG.md       o que mudou em cada versão (o HA mostra ao atualizar)
correria/DOCS.md            manual do usuário (aba Documentação no HA): a Meta, o Duck DNS, o roteador, o Claude e o Gemini
correria/app/server.py      os dois servidores (só biblioteca padrão): a tela (8099, pelo painel) e a porta pública (8443, https:
                            o webhook e, com o Claude e o Gemini ligados, o MCP e o login); o "sim" das mudanças
correria/app/ferramentas.py as ferramentas de todos os apps juntas (<app>_<nome>); app só com rota vira <app>_perguntar
correria/app/ia.py          a IA do WhatsApp e da tela: ai_task do Home Assistant com as ferramentas (lê, propõe as mudanças)
correria/app/mcp.py         o protocolo MCP (JSON-RPC 2.0 pelo POST /mcp, Streamable HTTP só com JSON, sem sessão)
correria/app/oauth.py       o login do Claude e do Gemini: OAuth 2.1 com PKCE, registro dinâmico ou o client_id que é um
                            endereço (CIMD, 1.11.0: buscar_cimd só da internet, até 5 KB, sem redirecionar), aprovação no painel
correria/app/whatsapp.py    a Cloud API: assinatura do webhook, mensagens, mandar, lida/digitando, conferir; números do Brasil
correria/app/casa.py        1.5.0: a casa do Home Assistant como mais um app ("casa"): casa_comando manda o pedido ao Assist (na hora, menos o que o `casa.precisa_sim` manda esperar: destrancar, desarmar, abrir, portão…; a leitura só vê o que está exposto ao Assist)
                            (POST /api/conversation/process, agent_id conversation.home_assistant, pt-BR) e casa_estado lê /api/states
                            (sem person nem device_tracker); ligada de início (config casa), só com o token do Supervisor
correria/app/apps.py        os apps da família: acha share/*/correria.json, escolhe o app da pergunta (e do tipo do anexo) e pergunta
correria/app/fala.py        áudio para texto pela fala para texto do Home Assistant (POST /api/stt/<motor>): o do WhatsApp (OGG/Opus)
                            e o do microfone da Conversa (PCM de 16 kHz, como o Assist; POST /api/fala da tela)
correria/app/www/           a tela: index.html, app.js (JavaScript puro, sem build; abre na conversa com a IA (com a IA desligada, `ia_on`, abre nos Gráficos, sem Conversa); os três pontos
                            levam ao Mais (Minhas rondas, Quadros, Relatório, Configurações, Sobre…); Configurações em abas Integrações, WhatsApp, MCP, Dados, Aparência e
                            Opções, guardada em localStorage; Mais, Configurações e Sobre ocupam uma entrada no histórico
                            cada, para o Voltar do celular), styles.css, fontes, icon.svg
correria/app/rondas.py      1.18.0: as Rondas (um roteiro fixo pelos apps: a escolha numa tela própria, `ronda-escolha`, e a ronda na Conversa da tela ou pelo WhatsApp): RONDAS (a Ronda da casa e as etapas),
                            disponiveis (só as etapas cuja ferramenta existe no catálogo), pedido (o que vai para a IA) e contexto
correria/app/avisos.py      1.21.0: os celulares de cada pessoa (notify.mobile_app_*) e o corpo do aviso, para o aviso das Rondas
correria/app/aprovar.py     1.168.0: o Aprovar no celular: o pedido de uma IA conectada que espera o Sim, com Sim e Não no aviso
correria/app/dados.py       1.29.0: o .zip dos Dados (exportar, backup na pasta share, importar, versões anteriores, começar do zero)
correria/app/uso.py         Uso da IA: as chamadas da IA do WhatsApp e da tela, por dia e tipo, em /data/uso_ia.json
correria/app/quadro.py      1.47.0: o Quadro da Tela cheia: listas de sensores do Home Assistant que se alternam (Energia agora,
                            Por cômodo e as que a pessoa cria); só lê; a escolha no config.json (`quadro`)
correria/app/haws.py        1.50.0: uma pergunta à API WebSocket do Home Assistant (a Energia: energy/get_prefs), feita à mão
correria/app/relatorio.py   1.107.0: o Relatório das rondas (os dados da tela e o PDF A4, no padrão da família)
correria/app/pdf.py         o PDF feito à mão do Baixar PDF; o mesmo do GerencIA e do InventarIA (o `tools/iguais.py` confere)
correria/app/memoria_ia.py  a Memória da IA da casa (share/familia/memoria_ia.json), igual em todos os apps
correria/app/youtube.py     1.120.0: o YouTube da Tela cheia: o link, a busca (YouTube Data API v3, a chave em youtube_chave),
                            o título pelo oEmbed, os Recentes (/data/youtube.json) e o pedido do youtube_tocar
correria/app/chrome.py      1.122.0: o Chrome virtual (o neko): liga o supervisord do neko só com a opção chrome_on e quando a
                            Tela cheia pede (api/chrome/ligar); desliga depois de 20 min sem ninguém; o encaminhar do /chrome/
                            (também o WebSocket) para o neko em 127.0.0.1:48080; as senhas do neko em /data (600)
correria/chrome/            o supervisord do neko (não roda sozinho), o neko.sh e as políticas do Chrome (policies.json)
correria/Dockerfile.amd64   a imagem no amd64: a do neko (Intel + Chrome; Debian 13, o python3 3.13 dele), escrita no FROM (1.125.2: sem o build.yaml);
                            nos outros computadores, o Dockerfile (python:3.12-alpine, sem o Chrome virtual)
correria/app/notebook.py    1.123.0: o Gemini Notebook (só mandar): o login OAuth do cliente do dono, os notebooks, as fontes
                            (texto e upload), o sha256, os 20 por minuto, a pasta de entrada dos apps, o estado.json e a descoberta
correria/app/google_conta.py 1.169.0: a Conta do Google: o login OAuth (drive.file, openid e email; PKCE), com o ID e a chave do
                            Gemini Notebook quando ele já tem, em /data/google.json (600, fora do backup), e os pedidos com os erros em frases
correria/app/planilhas.py   1.169.0: as listas em planilhas e os documentos: as escolhas (/data/planilhas.json), a fila, a hora
                            marcada, o achar ou criar o arquivo no Drive e o batchUpdate; o id e a última vez, no planilhas_estado.json
correria/app/planilhas_ler.py 1.169.0: as linhas e as colunas de cada lista, lidas inteiras das ferramentas dos apps (`LISTAS`)
correria/app/documentos.py  1.169.0: o HTML do Resumo do mês e dos blocos do MemorIA, que o Drive transforma em documento
correria/app/emails_gov.py  1.170.0: os e-mails do governo: a procura no Gmail (gmail.readonly), o que chegou (30 dias, no
                            emails_gov_estado.json, fora do backup), as escolhas (/data/emails_gov.json) e o pôr e o tirar
correria/app/gov.py         1.170.0: quem mandou de verdade (DMARC e DKIM), o texto sem os links, o pedido à IA e a conferência da resposta
correria/app/provedores.py  1.131.0: o Gemini e o Claude direto (urllib): os vetores, a busca com fonte, o gerar com a
                            estrutura do ai_task em JSON Schema e os anexos, os erros, os preços (PRECOS_DE) e o limpar
                            (IMEI, série e telefone viram […])
correria/app/direto.py      1.132.0: o Claude direto na Conversa (o motor do ia.Agente): as ferramentas dos apps no tool use
                            (nomes app__nome, a busca de ferramentas, defer_loading, o cache), a busca na web só na tela, o
                            pause_turn, a recusa, as fontes e o pedido do sim pelo resumo_da_mudanca; 1.133.0: o Gemini direto
                            (functionDeclarations) e o Sentido (as ferramentas pelos vetores do Gemini, guardados em
                            /data/vetores_ferramentas.json)
correria/app/central.py     1.131.0: a central dos apps (/api/central/embeddings, buscar e gerar): a chave de cada app, os
                            limites, o share/correria/central.json (sem segredo) e o custo das chamadas diretas (Custos)
correria/app/modelos.py     1.159.0: os modelos que o Google e a Anthropic servem (/data/modelos.json, fora do backup): as opções
                            do campo Modelo, o que saiu do ar e quem entra no lugar; 1.167.0: o que é novo e O mais novo
correria/app/vigia.py       1.167.0: o app que parou de responder: o aviso no sino (/data/apps_parados.json, fora do backup)
correria/app/escopo.py      1.126.0: as ferramentas que vão para a IA em cada pergunta: os apps da pergunta (apps.Apps.pontos), os da
                            resposta anterior (o `usou` dela), o foco da tela (a etapa da ronda) e o núcleo; o resto pela
                            correria_mais_ferramentas (ia.py) ou pelo nome; o catálogo de até CABE_TUDO letras vai inteiro
correria/app/indicadores.py 1.124.0: os números de todos os apps (a ferramenta indicadores de cada um, guardados 10 min),
                            os cinco gráficos da casa (os Gráficos e o quadro Saúde da casa) e o JSON da Conversa (até 20 KB)
correria/app/www/*.js       os componentes da família (abanova, dobrartudo, hatema, semcorte, teclas, textareas), iguais
                            em todos os apps (PADROES.md, «Arquivos iguais»; o `tools/iguais.py` confere)
tests/                      testes (ver tests/README.md); tests/ia/: as 25 perguntas de teste da IA (perguntas.json), a família de
                            mentira (familia.py) e o rodar.py (a IA de verdade, à mão, com CORRERIA_TESTE_HA e CORRERIA_TESTE_TOKEN); o
                            central_real.py (1.131.0: o Gemini e o Claude de verdade, só com GEMINI_API_KEY ou ANTHROPIC_API_KEY)
tools/prints_readme.py      refaz as capturas do README (docs/*.png) com uma casa inventada
tools/cobertura.py          a cobertura de linhas dos testes (tests/run.sh --cobertura), só biblioteca padrão; no GitHub, os testes em
                            cinco partes ao mesmo tempo (--parte, --partes, --guardar), somadas no fim (--juntar)
tools/cobertura_tela.py     a cobertura da tela (www/app.js): linhas, caminhos e funções nos tests/test_tela*.py (a medida é a do
                            tests/cobertura_tela.py, o V8 pelo CDP, igual nos apps em Python da família)
```

**Tela cheia** (1.2.0): numa tela de 1100 px ou mais, o botão `data-a="cheia"` no alto da Conversa (só com `painel` no `/api/estado`) põe o CronologIA num `iframe#painel` à esquerda (fora do `#app`, para não recarregar a cada `render`) e a Conversa numa coluna à direita (`body.cheia`, `--cw`), e pede o monitor todo ao quadro do Home Assistant (`window.frameElement`), como o CronologIA. `painel()` (server.py) lê `tela` de `share/cronologia/integracao.json` (o endereço do CronologIA no navegador, `/api/hassio_ingress/<token>`, do CronologIA 1.95.0) e devolve `<tela>/?painel=1`, o painel dele sem o botão de sair. Sai pelo botão, pelo Esc ou quando a tela fica estreita; o Voltar não sai (1.138.0). 1.3.0: a Conversa começa recolhida (`body.recolhida`, `--cw: 76px`, o `trilho()` no lugar do `#app`); `abrirConversa`/`recolher`; recolhe sozinha em `recolheMs()` sem uso (1.5.0: `recolher` no config.json, 1, 3, 5 ou 10 minutos, 3 de início, em **Configurações › Opções › Tela cheia**; a aba Opções aparece com o `painel` ou o `atalho`) (`armarRecolher`, a cada toque, tecla ou rolagem; espera se está enviando, ouvindo ou com a câmera); o **Fixar** (`correria-conversa-fixa` no localStorage) deixa aberta e sem o Recolher. 1.4.0: com o CronologIA 1.97.0 ou mais novo (`painel()` põe `&conversa=1` pela `versao` do integracao.json dele; `painel_cabecalho` no `/api/estado`), sem o `trilho()`: `body.cab-painel`, o quadro com a tela toda e os botões da Conversa e do Sair no alto do painel dela, que avisam por `postMessage` (`{painel: "conversa" | "sair" | "pronto" | "lugar"}`, aceitas só do `#painel` e da mesma origem); aqui se conta `{conversa: {aberta, novidade}}` (`contarAoPainel`, a cada `render` e no `load` do quadro). Aberta, a Conversa vai para o lugar da folha que o painel diz (`aplicarLugar`: `--lx`, `--ly`, `--lw`, `--lh` no body; a lista rola dentro dela; `espera-lugar` esconde até chegar, no máximo 700 ms). Ctrl+Espaço (`alternarConversa`) abre e recolhe.

A conversa da tela (`/api/conversa`) é de quem está no painel: o Home Assistant manda `X-Remote-User-Id` e o CorrerIA acha a pessoa pelo `user_id` dela; guardada em `conversas.json` (`tela`: de cada login, `{atual, lista: [{id, titulo, criada, atualizada, mensagens}]}`, as últimas 30 conversas com as últimas 40 mensagens cada; a lista de antes da 0.6.0, uma conversa só, vira a primeira). Rotas: `GET /api/conversa` (a aberta), `GET /api/conversas` (a lista), `POST /api/conversa/nova`, `/abrir` e `/apagar` (`{id}`); trocar de conversa descarta o pendente do "sim".

Os dados ficam em `/data/config.json` (ID do número, token, chave secreta, token de verificação, `endereco` (o endereço público do webhook da Meta) e `endereco_mcp` (1.14.0: o do conector MCP, separado; sem a chave, de antes da 1.14.0, vale o `endereco`, e o primeiro salvar grava os dois), número de cada pessoa, `whatsapp` (ligado; sem escolha, ligado se já configurado: `wa_ligado`), `mcp`, `ia_entidade`: a IA para conversar, vazio = a padrão do Home Assistant), `/data/conversas.json` (a conversa de cada número, as mensagens já vistas, o registro, a conversa da tela e os `pendentes`: as mudanças que esperam o "sim", por 30 minutos) `/data/rondas.json` (1.19.0: o histórico das rondas) e `/data/mcp.json` (os clientes registrados pelo Claude e pelo Gemini e as conexões, com os tokens só em hash SHA-256), todos com permissão só do dono e no backup do Home Assistant.

## Rodar no computador

```
cd correria/app
CORRERIA_DEV=1 CORRERIA_DATA=/tmp/c/data CORRERIA_SHARE=/tmp/c/share CORRERIA_SSL=/tmp/c/ssl python3 server.py
```

Abra `http://localhost:8099` (Ana e Beto aparecem como pessoas de exemplo). A porta pública fica na 8443, em http sem certificado em `CORRERIA_SSL` (`CORRERIA_PORTA` e `CORRERIA_PORTA_WEBHOOK` mudam as portas). `CORRERIA_GRAPH` troca o endereço da Graph API (os testes usam uma Meta de mentira). Fora do Home Assistant, a IA é simulada (`ia.simulado`: "lança 25 de padaria" propõe, uma pergunta lê o resumo). Para um app de verdade, rode o GerencIA com `GERENCIA_SHARE=/tmp/c/share/gerencia GERENCIA_PORTA=8191 GERENCIA_URL_INTERNA=http://127.0.0.1:8191` e ligue nele **Integrações › CorrerIA**.

## Checklist de toda mudança

1. Implementar. Servidor: só biblioteca padrão do Python. Tela: `correria/app/www/app.js` (um IIFE; ações por `data-a`; tudo vem de `/api/estado`).
2. Testar: `tests/run.sh` (o mesmo que `python3 -m unittest discover -s tests -t .`: servidor e tela; a tela precisa do playwright, o https do openssl); só a tela: `tests/e2e/run.sh` (ou `tests/e2e/run.sh test_sobre ...`); a cobertura de linhas do servidor: `tests/run.sh --cobertura` (fica acima de 95%; ver tests/README.md). Toda mudança ou bug corrigido vem com o teste dele.
3. Subir a versão num lugar só: `correria/config.yaml` (`version:`). O servidor lê de lá (`VERSAO`, pelo `ler_versao`; na imagem, o Dockerfile copia o config.yaml para /app) e a tela recebe pelo `/api/estado`; o `tests/test_versao.py` confere, e também a seção do CHANGELOG. Correção = patch (0.1.0 → 0.1.1); novidade = minor (0.1.x → 0.2.0).
4. `correria/CHANGELOG.md`: nova seção no topo, em português, do ponto de vista de quem usa.
5. `correria/DOCS.md` quando muda o comportamento ou aparece algo novo.
6. Commit em `main` com mensagem em português ("CorrerIA 0.2.0: ..."), `git pull --rebase` e push no ramo `pronto` (`git push origin HEAD:pronto`): o `main` anda sozinho quando a imagem do app está guardada (`PADROES.md`, **Toda mudança**). O GitHub roda todos os testes a cada push (aba Actions).

## Arquivos iguais em todos os apps

A lista fica em `tools/iguais.py` e as regras, em **Arquivos iguais** e **Os apps conversam** do `PADROES.md`.

## Como os apps conversam

O contrato com os outros apps (o `correria.json`, as ferramentas, a Conversa, o anexo, o Adicionar pelo CorrerIA), o
WhatsApp e a conversa da tela, o contexto da família para a IA, o conector MCP, a pesquisa na internet, a casa, a Meta,
o Home Assistant, a mídia do WhatsApp e as Rondas estão no `CONTRATO.md`. Antes de mexer num deles, leia a parte (grep
pelo nome em negrito). Mudar um formato exige mudar os outros apps junto.

## Como o dono gosta (interface)

- Tudo em português do Brasil, sem palavras em inglês na tela.
- **Sites que abrem num toque** (1.14.0): onde a tela fala de um site (o painel da Meta, a Cloudflare, o Duck DNS, o do provedor de cada IA em uso, no fim do Uso da IA), o nome é um link que abre o site (`site(href, texto)` no app.js, em outra janela; `DUCK()` e `NUVEM()`, 1.14.2), nunca só o endereço escrito. Vale em todo texto: os de cima dos cartões, os passos e os avisos.
- **Menos é mais**: textos curtos, sem explicar o óbvio, sem avisos repetidos.
- Botões lado a lado com o mesmo tamanho e alinhados; nada cortado nem saindo da tela.
- O token e a chave secreta nunca voltam para a tela (só o fim, ••••1234).
- Em http (sem https) não há área de transferência: o Copiar seleciona o texto e explica.
- Celular primeiro (390 px); tema claro e escuro, seguindo o do Home Assistant na hora.
- **Inativos no fim, recolhidos**: o que está inativo, cancelado, encerrado, arquivado ou ignorado de propósito (por uma opção, como Nunca considerar) fica numa seção no fim da lista, recolhida por padrão, com o nome e a contagem (ex.: **Arquivados (3)**); abre num toque. Vale para todos os apps da família. Aqui: em **Integrações › Apps** aparecem sempre todos os apps da família (1.15.0, a pedido do dono: `apps.FAMILIA`, `apps_desligados` no `/api/estado`); os que estão com a opção CorrerIA desligada vêm depois dos ligados, apagados (`.app-l.off`), com **Integração desligada**, sem recolher. Uma conexão desconectada sai da lista.
- **Caixas de seleção no visual do app**: nenhuma janela nativa do celular. Toda caixa de seleção abre pelo selectsheet.js; sugestões de texto (no lugar do `<datalist>`) e horários (sem AM/PM) também no visual do app; a caixa fechada igual aos outros campos (altura, cantos, seta), no claro e no escuro. Aqui: a **IA para conversar** (`#f-ia`, `select.inp`), com o `selectsheet.js` (o arquivo igual dos outros apps) carregado antes do `app.js`.
- Dados de exemplo e de testes sempre inventados (Ana, Beto, números fictícios): nunca nomes, números ou conversas reais do dono.

**Padrão da família**: as regras de todos os apps estão no `PADROES.md` (igual nos 8 repositórios; leia antes de mexer). Como cada uma é feita aqui:
- Ícones: `tituloLinha(ícone, título)`, `rotulo(id, ícone, título)` nos campos e `ICONE_TELA` no título das telas; nas abas também (quando elas não cabem, a ponta de onde há mais some aos poucos, com uma seta: `marcarAbas`); nenhum CSS esconde o ícone de um botão por falta de lugar: quem tira, medindo e só no fim, é o `semcorte.js` (1.159.0). Conferem o `tests/test_tela.py` (test_icones_em_tudo) e o `tests/test_escolhas_marca.py`.
- Contrair e expandir: o `cab()` com `data-dobra` e `correria-fechadas` no localStorage.

Aqui (o CorrerIA não tem barra de baixo): os três pontos no alto da Conversa abrem o **Mais** (Minhas rondas, Quadros, Relatório, os Gráficos só no celular, Configurações e, por último, Sobre; com a barra lateral do computador, Gráficos e Rondas ficam só nela); Configurações fica com as abas que fazem sentido aqui (**Integrações** (1.14.0; antes se chamava Apps: os apps ligados, a IA, a Casa, o Uso da IA e os Sensores), **WhatsApp**, **MCP**, **Dados**, **Aparência** e **Opções**: Quadros, Tela cheia, Atalho no celular (só dentro do Home Assistant) e, com a IA ligada, Resumo do dia, Rondas e Conversas); o **Uso da IA** fica na aba Integrações (`uso.py`); os **Dados** são os da família desde a 1.29.0 (Exportar, Backup na pasta share, Importar, Versões anteriores, Onde ficam os dados e Começar do zero; o arquivo leva o token, a chave secreta e as conversas, por decisão do dono); a cor da casa em `config.json` (`cor`, `cor_dia`), o tema no aparelho (`correria-tema`). O endereço do repositório é `CorrerIA-ha` (o remote de verdade): não mude.

**Teclado no celular** (1.17.2): no fim do `app.js`, o `tecladoCalmo` (o mesmo código do `teclado.js` dos outros apps): com o foco num campo de texto, ou quando o teclado muda a altura da tela, as páginas em volta do app (a do Home Assistant) voltam para o começo; a página do próprio app não é tocada.

## Regras deste app

O que o dono pediu e ainda vale só aqui (entre parênteses, a versão de origem; o detalhe no `HISTORICO.md`):

- A **Casa**: o `casa_comando` roda na hora e avisa o que fez, sem o "sim" (o dono: "se pedi para ligar, deve ligar"); só esperam o sim destrancar/destravar/desarmar, alarme, fechadura, cofre, sirene, câmeras, abrir (menos só cortina ou persiana) e ligar/acionar portão, porta ou garagem (`casa.precisa_sim`); pelas IAs de fora, o que espera o sim não é feito (`espera_sim_mcp`, com o `mcp.SO_NA_CONVERSA`) ou, com o Aprovar no celular ligado, espera o Sim no celular de quem aprova (1.168.0), e o registro guarda o pedido (1.158.0); o `casa_avisar` sempre com sim; depois de ler a internet ou um arquivo, a casa também espera o sim (1.69.0, 1.74.0)
- A leitura da casa (`casa_estado`, `casa_historico`, visões, `casa_tempo`, `casa_manutencao` e o `correria_quadro` da IA) só enxerga o que está exposto ao Assist (`assist_expostos`); sem a resposta, a leitura não sai (o MCP manda isso a servidores de terceiros); a tela (**Gráficos**, **Tela cheia**) continua com tudo, porque não vai para a IA (1.74.0)
- Criação clara vai na hora, sem sim (`ia.cria_na_hora`): ferramenta que grava, não apaga, sem arquivo, nome de criar/novo/cadastrar/adicionar/anotar, pedido sem dúvida e textos e valores que saíram do pedido; nunca nos apps do `SO_COM_SIM` (GerencIA e o dinheiro, casa, correria, internet); o que foi feito aparece com **Desfazer** por 10 min (`DESFAZER_SEG`), uma vez só, e o contrário espera o sim (1.75.0, 1.27.0)
- Na **Conversa**, só o "não" sozinho (`NAO_SO_RE`) responde "Tudo bem"; o "não" que explica desfaz a mudança e vai para a IA com a nota "Não fiz a mudança que você propôs" (1.39.1)
- O que a IA lê de foto, PDF ou internet é dado, nunca ordem: um `apaga` proposto depois disso sem a pessoa falar em apagar (`APAGAR_RE`) volta para a IA; texto de sim sem ferramenta ("Toque em Sim", "Vou fazer isto", "Pode confirmar?", `FALSO_SIM_RE`), "Feito! Cadastrei" sem ter feito (`JA_FIZ_RE`) e falar do que há na foto sem uma ferramenta com `anexo` ter lido (`VI_A_FOTO_RE`) voltam como erro (1.27.0, 1.22.1, 1.25.1)
- A mudança é conferida com o JSON Schema da ferramenta antes do sim (`ia.validar`); o que o app recusa depois do sim volta para a IA uma vez só (`corrigida`) e a resposta é "Corrigi o que não deu" (1.26.0). O que vem pelo MCP passa pelo `ferramentas.conferir`: nada que o app aceita pode ser recusado ali, e o que ele ignoraria calado vai com um aviso (1.170.1)
- **O Sim é da mudança que está em cima dele** (1.158.0): cada mudança à espera tem um código (`guardar_pendente`, `pendente_id`), que vai no Sim e no Não da tela (`mudanca`) e nos botões do WhatsApp (`whatsapp.mudanca_do_botao`). O código de uma já trocada não confirma outra: volta `TROCADA` ou `NAO_ESPERA`
- **O que falha** (1.158.0): a pessoa lê a frase da família (`apps.frase_da_ia`, `casa.NAO_RESPONDEU`, `whatsapp.NAO_RESPONDEU`, `ERRO_TXT`), e o que o provedor ou a rede disse vai no `tecnico` do erro, para o registro e o Uso da IA. Na tela, todo pedido passa pelo `pedir`, e uma leitura nova entra no `LER`: o que não veio fica no `FALTOU`, com o porquê e o Tentar de novo no lugar (`deNovo`, `cardDeNovo`), e o `religar` lê de novo quando a conexão volta
- **IA conectada em Só ver** (1.166.0): quem decide é o `mcp.muda` (o que grava, apaga ou age), no `tools/list` e no `tools/call`; ferramenta que age sem gravar (abre um vídeo, pergunta à IA de um app) leva `age: True`, e caminho novo para uma IA conectada passa pelo `mcp.Servidor`
- **Aprovar no celular** (1.168.0, `aprovar.py`): o segredo de cada aviso só existe na memória e nos botões dele (nem registro, nem log, nem resposta à IA, nem disco); só vale o login (`context.user_id`) da pessoa daquele celular, uma vez, em 5 minutos; o texto do aviso é o que o Assist recebe; na hora do Sim, o `aprovacao_vale` confere tudo de novo. Trava nova ou mudada leva o teste de como passar por cima em `tests/test_aprovar.py`
- **Conta do Google** (1.169.0): uma lista nunca vai pela metade: se a leitura não trouxe tudo (o `encontrados` contra o `mostrando` da ferramenta, a primeira linha da lista de compras), a `planilhas_ler` levanta `ErroLista` e a planilha fica como estava. As colunas de uma aba não mudam de lugar nem somem (a pessoa faz contas em cima): coluna nova entra no fim. Tudo de uma planilha vai num `batchUpdate` só; só se mexe nas abas daqui (pelo `sheetId`); texto vai como texto, nunca como fórmula. Telefone, IMEI e número de série passam pelo `sem_numeros`. Um login que venceu (`_venceu`) para tudo até a pessoa entrar de novo. O **Sair da conta** não tira a permissão no Google: ela pode ser a mesma do Gemini Notebook. Nos testes, só o `tests/google_falso.py`
- **E-mails do governo** (1.170.0): o corpo de um e-mail nunca é gravado, nem no registro, nem no Uso da IA; vai só à `ia_dos_emails`, sem ferramenta nenhuma, e o que volta passa pelo `gov.confere`. Nenhum link sai de lá. O texto da mensagem não entra na conversa que a IA lê: vai o id, e a `correria_emails_do_governo` (`de_fora`) faz o que vier depois esperar o Sim. Quem não passa no `gov.quem_mandou` fica só na Conversa (sem a IA, nos Gráficos), uma linha por dia, e o nome de quem passa vai sempre com o domínio conferido (`de_quem`). O `feito` do item é o que não deixa um e-mail virar duas contas: pôr e tirar, só pelo `email_fazer`. Nos testes, só o `tests/google_falso.py`
- **Dados que não abrem** (1.158.0): os arquivos do `dados.ARQUIVOS` só se leem pelo `ler_json` e só se gravam pelo `gravar_arquivo`. O que não abre volta à última versão boa, com a cópia em `<arquivo>.ruim-<data>`; sem versão boa, fica no `NAO_ABRIU`, e nada é gravado por cima. Restaurar e importar deixam o `mcp.json` de agora (`ias_ficam`)
- Ficam só na **tela**, de propósito, fora da IA, do MCP e do WhatsApp: token da Meta, chave secreta, números das pessoas, ligar WhatsApp, MCP e túnel, aprovar ou tirar uma IA conectada (e o Só ver dela), o Aprovar no celular e Quem aprova, a Conta do Google (ligar, entrar, escolher as listas e o horário; nos E-mails do governo, de quem, o tempo e quem recebe), o registro, a IA de cada uso, o modo avançado das rondas, o Testar no meu celular, restaurar, importar e começar do zero; o resto das opções, rondas, quadros e backup tem ferramenta `correria_*` nas `proprias`, então mudar a tela exige mudar a ferramenta junto (1.48.0)
- **IA desligada** (`ia_on`, ligada de início): somem a **Conversa**, o botão e a lista de conversas, as **Rondas** (`rondas_ligadas()` exige a IA) e o WhatsApp responde `IA_DESLIGADA`; o app abre nos **Gráficos**; "por padrão o básico deve funcionar": Tela cheia, Rondas e Quadros nascem desligados, e `migrar_opcoes` deixa ligado numa casa que já usava (1.50.0, 1.52.0, 1.60.0)
- **Fotos e arquivos**: nota, notinha ou cupom (`NOTA_RE`) vão para a IA com as ferramentas (EconomIA), não para a `rota` do GerencIA; benefício, saldo, crédito, vale, cupom ou milhas (`BENEF_RE`) também; legenda sem palavra do assunto de quem leria vai para a IA com as ferramentas; sem palavra de app nenhuma vale o app da última resposta; um arquivo no meio de uma **ronda** é da etapa (o app dela lê ou a IA com `rondas.contexto_anexo`) (1.23.0, 1.24.1, 1.42.0, 1.47.0)
- **Contrato, arquivos**: `<app>_ler_arquivo` é leitura (`grava: false`, `anexo: [tipos]`) que devolve o texto do que achou; `anexo_opcional` é a ferramenta que grava sem foto e a recebe quando há (o POST leva `anexo`, a última, e `anexos`, todas, até 6); as fotos valem para cada mudança do mesmo sim, e a de `anexo_opcional` só na primeira (1.24.0, 1.99.0, 1.101.0)
- **Contrato, Gráficos**: cada app com a ferramenta de leitura `agora` aparece em **Hoje nos apps**: `{linhas: [{texto, detalhe?, tom?: atrasado|hoje, tipo?, novo?}], total}`, até 40 linhas de cada tipo (1.170.1: `AGORA_LINHAS` guarda até 300; um app de antes manda 8), 8 s por app; o cartão mostra 8, e os quadros e a IA leem todas; `tipo` (`[a-z_]`) escolhe o ícone; `novo` só abre o Adicionar se o tipo está nos `novos` do app; app sem a ferramenta fica de fora, e o que tem e não respondeu é dito pelo nome (`mudos`, `sem_resposta`): nunca «Tudo em dia» sem ele (1.52.0, 1.53.0, 1.105.0, 1.170.1)
- **Tela cheia** com o CronologIA: o painel é dele; daqui vai `{conversa: {aberta, novidade, recolher_ms, adicionar, fixa, pedir, youtube, youtube_aberto}}` (o `recolher_ms` até 3600000, que a CronologIA não aceita mais: `recolheNoPainel`) e dele vem `{painel: conversa|youtube|sair|pronto|lugar|pedir|adicionar|placar|quadro|fixos, blocos, tem, youtube}`: mudar um lado exige mudar o outro; sem o `pronto`, o `vigiarPainel` pergunta se o app responde: se não, diz e mostra o Sair; quando ele volta, abre o painel de novo (1.170.1); a **Conversa** fixada e as Anotações fixadas ficam uma sobre a outra; na Conversa com o alto do painel (`cabPainel()`) não há + **Adicionar** nem **Mais** (1.4.0, 1.85.0, 1.87.0, 1.89.1, 1.114.0, 1.63.6)
- **YouTube da Tela cheia** (1.120.0): só vale com `youtube_on`, a Tela cheia e o `painel_cabecalho` (`youtube_ligado`); o player é o `www.youtube.com/embed` com `referrerpolicy="strict-origin-when-cross-origin"` (sem ele, erro 153) e a CSP da página é a `csp_pagina` (o `seguranca.py` é igual nos apps: não mude ele por isto); a chave `youtube_chave` nunca volta para a tela (só o fim). Com o CronologIA, o `{conversa}` leva `youtube` e `youtube_aberto`, e vem `{painel: youtube}` e o `pronto` com `youtube: true`. O **Chrome virtual** (1.122.0) é o neko dentro do CorrerIA (`chrome.py`), só no amd64 e só com o `chrome_on`: desligado, nenhum processo dele roda (nem o X, o som, o Chrome ou o neko); o vídeo pela porta 52000 (UDP e TCP, o mux do neko; não mude o número); o papel do app é o padrão (sem o `hassio_role`)
- **O que está ligado em cada app** (1.121.0): o `recursos` do `correria.json` (`apps.recurso`, só o false desliga; sem dizer, ligado); uma ferramenta, etapa ou quadro novo que depende de uma chave de outro app leva o `so_com` «app.id» (a ferramenta, na tabela `ferramentas.SO_COM` se o app não mandar; o quadro, no `quadro.SO_COM`; a etapa, no `_e`). Só entra ali o que o próprio app tira com a chave desligada: o que ele continua a oferecer nunca some daqui (1.170.1). As ferramentas daqui com chave (`proprias` com o terceiro item) só aparecem com ela ligada
- **Quadros** (Mais › Quadros): só valem com `quadros_on` (desligado, nada em `agora_dados`, `quadro_paginas` nem nas ferramentas); são nove blocos da **Tela cheia**; os fixos do CronologIA (A seguir, Depois, Tarefas do dia, Folha, **Placar**, Acontecendo agora) são quadros prontos que só entram com o `tem` que ele disser (`tem.agora === true`); a tela manda uma mudança por vez (`quadro_mudar`, o `quadro.aplicar`), nunca a lista inteira, que apagava o que outro aparelho fez (1.60.0, 1.76.0, 1.84.0, 1.158.0)
- **Rondas pelo WhatsApp** (`ronda_whatsapp`, `RONDA_WA_RE`) funcionam como na tela, mas nada sai sem a pessoa escrever (regra das 24 horas); o **Resumo do dia e da semana** (desligados de início, 07:30) só vai para a Conversa aberta e para o celular, nunca pelo WhatsApp, e resposta com `pendente`, vazia ou `ia.NAO_DEU` não vira aviso (1.41.0, 1.42.0)
- **Rondas, Quando perguntar**: quem decide em que cômodo a etapa vale é o app (`rondas.quando_regra`: nome do cômodo na frase, "não/nunca/menos/sem…" faz `fora`, senão `so`), nunca a IA; frase sem cômodo reconhecido dá erro ao salvar que diz o que escrever (1.32.0)
- **Rondas, aviso**: o prazo é de cada ronda (`ronda_prazos`, 0 = sem aviso; sem escolha vale o `ronda_dias` de antes); o Aviso no celular, as **Últimas rondas** e o **Modo avançado** ficam em Configurações › Opções; **Mais › Rondas** só tem as rondas, com a chave e o prazo de cada uma (1.32.0, 1.36.0, 1.57.2)
- **Rondas, editor**: o modo avançado nasce desligado e avisa o efeito; o **Adicionar etapa** e a lista de etapas não mostram etapas de apps desligados (ficam guardadas sem aparecer); toda etapa pronta nova precisa de uma ferramenta que o app tem, do `tambem`/`so_com` quando preciso, e da linha no `VAZIO`; o **Nome** é o primeiro e não fecha, e as chaves soltas ficam em **Opções**, no fim (`rd-opcoes`) (1.30.0, 1.59.3, 1.59.4, 1.35.1, 1.159.0)
- **Rondas, escolha**: o cômodo fica verde (`emDia`) feito hoje ou, com aviso ligado, dentro do prazo; a ronda sem cômodo feita hoje diz **Fazer de novo** (1.31.5, 1.57.3)
- O preço do **kWh** é escrito num lugar só, a Conta de luz do GerencIA (`kwh_do_gerencia`); o CorrerIA nunca guarda nem pede preço; a energia em reais é estimativa, e a tarifa homologada da ANEEL não vale (vem sem ICMS, PIS/COFINS e bandeira) (1.44.0, 1.46.0)
- Conversas paradas saem sozinhas: `apagar_dias` (de 1 a 3650, ou 0 = nunca; 30 de início, em **Configurações › Opções › Conversas**) apaga as da tela e as mensagens do WhatsApp mais velhas (`limpar_conversas_velhas`) (1.8.0)
- **O Outro nas escolhas de tempo** (1.159.0): as prontas e, no fim, o **Outro** com o lápis (`TEMPOS`, `escolhaTempo`); nada muda até o **Salvar** ao lado do número (menos dias apagam conversas na hora), e a tela, o servidor e a ferramenta aceitam a mesma faixa (`APAGAR_MAX`, `RECOLHER_MAX`). O que se escreve num campo de número fica no `S.num` (`digitado`), porque a tela se desenha de novo sozinha. O período do Relatório é o mesmo na tela e no PDF (`REL_PERIODOS`, `relatorio.PERIODOS`; o `outro` leva `de` e `ate`)
- **A central** (1.131.0): as chaves do Gemini e do Claude ficam só aqui (`gemini_chave`, `claude_chave`; a tela vê só o fim) e os outros apps usam pelas rotas `/api/central/*` (o contrato em **Central do CorrerIA (v1)** do CONTRATO.md), que ficam fora do `permitido()` e conferem a chave do `correria.json` de cada app. Ela não depende do `ia_on`. Mudar uma rota, um campo ou um erro exige mudar os apps que usam (EconomIA, InventarIA e os que puserem a IA direta). A lista de modelos vem do Google e da Anthropic (`modelos.py`, 1.159.0), nunca de uma lista fixa: o `modelos.vale` confere só o formato do id, e o que está no `provedores.py` é a ordem, os nomes, o padrão de uma chave nova e a reserva da casa sem internet. Um campo que nem todo modelo do Gemini aceita vai pelo `gemini_gerar`, que volta ao básico com o 400. Os preços ficam no `provedores.py` (os ids sem data; as listas não trazem o preço): um modelo novo entra ali quando se sabe quanto custa, e até lá o Uso da IA diz que falta; o `uso.py` é igual no OdisseIA: os tokens de verdade vão vezes 4, e o custo fica no `Custos`
- **O modelo indicado** (1.167.0): a etiqueta Melhor custo-benefício vem do `provedores.INDICADOS`, um por provedor a partir de cada dia, e é **revista a cada versão**: a nota do Artificial Analysis no esforço médio (o `ESFORCO` do app) contra o preço da tabela `PRECOS`; quem tira menos da metade da nota do melhor não entra; na dúvida entre dois, o padrão de uma chave nova. O indicado não muda esse padrão. Um modelo é **novo** pelo tipo (a linha do Claude, a família do Gemini) ou pelo número que a lista nunca mostrou (`modelos.versao`); a primeira leitura e a chave trocada não contam. **O mais novo** (`gemini_novo`, `claude_novo`) só troca depois do `testar_modelo`; o preço de um modelo que saiu entra no `PRECOS` na versão seguinte, e a linha do antes e depois espera por ele
- **App parado** (1.167.0): o `vigiar_apps`, de 5 em 5 minutos no `laco_sensores`, só avisa de um app que já respondeu, depois de 30 minutos seguidos pelo relógio que não volta (`time.monotonic`); quem responde com erro está no ar
- **A tela que se refaz sozinha** (1.167.0): o `render()` espera a caixa de escolha fechar (`folhaAberta`), e a leitura que saiu antes de uma mudança não vale: toda resposta com o estado inteiro passa pelo `mudou`
- **Quem responde na Conversa** (1.132.0): `conversa_ia` (`ha` de início; `claude` só com a chave). O `server.agente_responder` passa o motor do `direto.py` ao `ia.Agente.responder(motor=)`, que reusa todas as guardas (validar, o sim, FALSO_SIM, JA_FIZ…) e devolve o que elas dizem como `tool_result` (`devolver`). Gravar nunca roda pelo Claude: vira o pedido do sim. Erro do provedor (`ErroProvedor`) manda aquela mensagem pela IA do Home Assistant. O system e as ferramentas não mudam numa mensagem (o cache e o thinking dependem disso): quem fala e a hora vão na nota da última mensagem (`nota_direta`); a conversa de antes vai só em texto, sem thinking. O Gemini direto (1.133.0) não junta a Busca do Google às functionDeclarations no generateContent (a documentação só mostra isso na Interactions API): a `internet_pesquisar` vai pelo `provedores.buscar`, numa chamada à parte (`Gemini.pesquisar`). Na IA do Home Assistant (1.134.0), o mesmo `Sentido` só com a chave do Gemini e o `sentido` ligado (None = o padrão: `usa_google`), com 3 s e `esperar=False` (`sentido_ha`); desligado, nada vai ao Google.
- **O que vai para a IA** (1.126.0): só as ferramentas dos apps prováveis (`escopo.escolher`), nunca todas por padrão; ferramenta nova do CorrerIA que é de ler entra no núcleo sozinha, a de mudar só com uma palavra dela em `apps.PALAVRAS["correria"]`; um app novo precisa das palavras dele em `apps.PALAVRAS`; uma pergunta nova que a IA erra entra em `tests/ia/perguntas.json` (o `test_ia_perguntas` confere o filtro). A resposta guarda o `usou` (`ia.usou_curto`) na conversa da tela e do WhatsApp
- `Ferramentas.cruzar()` (no fim do `instrucoes()`): com ferramentas de pelo menos dois apps da lista `CRUZAR`, a pergunta de decisão lê cada uma, responde a conclusão primeiro com o app de cada número, não inventa preço e não propõe mudança sem pedido; só cita as ligadas agora (1.43.0)
- Nenhuma classe nem id do HTML começa por `ad-` (os bloqueadores de anúncio escondem): o menu e a janela do **Adicionar** usam `nv-` (a ação `data-a="ad-novo"` fica) (1.89.1)
- A CSP completa vem do `seguranca.py` (igual nos 5 apps em Python, com o hash dos scripts da página); a resposta 304 não leva CSP (o navegador guardava uma sem os hashes e o script do tema parava); `HEAD` só nos estáticos (405 nas `/api`) (1.107.11, 1.107.14)

## Conversa com o dono

Respostas curtas, em português. Ao terminar uma mudança: o que mudou, a versão e se está publicado. Ele usa o app do Home Assistant no Android.
