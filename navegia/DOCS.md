# NavegIA

Um Chrome inteiro rodando no servidor do Home Assistant, mostrado na **Tela cheia** do CorrerIA (o **Chrome virtual** do YouTube dela). É o YouTube de verdade, com a sua conta, as inscrições e os comentários, com o mouse, o teclado e o som da TV. Por baixo, é o [neko](https://github.com/m1k1o/neko) (Apache-2.0), com o Google Chrome.

## Do que precisa

- O **CorrerIA 1.120.0** ou mais novo, com a **Tela cheia** e o **YouTube** dela ligados (**Configurações › Opções › Tela cheia**).
- Um servidor **amd64** (um computador com processador Intel ou AMD). A placa de vídeo da Intel codifica o vídeo quando responde; sem ela, o processador faz o trabalho (mais pesado).
- A TV e o servidor na **mesma rede de casa**. Fora de casa, o vídeo não chega.

## Instalar

1. **Configurações › Aplicativos › Loja de aplicativos**, procure **NavegIA** (do repositório do CorrerIA) e toque em **Instalar**. A primeira instalação baixa a imagem do Chrome (uns 2 GB) e leva alguns minutos.
2. **Não precisa ligar.** Na Tela cheia do CorrerIA, abra o **YouTube** e escolha **Chrome virtual**: o CorrerIA liga o NavegIA (aparece **Ligando o Chrome virtual…**) e abre o Chrome no mesmo lugar. A escolha fica guardada no aparelho.
3. Na primeira vez, entre na sua conta do Google no YouTube (digitando você mesmo). O login fica guardado no NavegIA, também depois de desligar.

Sem ninguém vendo por 20 minutos, o NavegIA desliga sozinho. Da próxima vez, o CorrerIA liga de novo. Dá para abrir também pelo painel do NavegIA (**Abrir a interface**), com ele ligado.

## Opções

- **Página inicial**: `youtube` (o site do YouTube, com o mouse e o teclado; a barra de endereço fica, para ir a outro site) ou `youtube_tv` (o YouTube na TV: a tela grande, pelas setas e o Enter; o login é pelo código que aparece na tela, digitado no celular em youtube.com/activate). No `youtube_tv`, o Chrome se apresenta como uma TV para todos os sites.
- **Desligar depois de**: os minutos sem ninguém vendo (de 5 a 240; 20 de início).
- **Porta do vídeo (WebRTC)**: a porta do servidor (UDP e TCP) por onde o vídeo vai direto para a TV (52000 de início). Só na rede de casa: **não encaminhe no roteador**. Troque se outro app já usa essa porta.
- **Codificação do vídeo**: `automatica` (a placa da Intel quando ela responde; senão, o processador), `intel` ou `processador`.
- **Resolução**: `1920x1080` ou `1280x720` (mais leve no servidor e na rede).
- **Endereço do servidor na rede**: só se o vídeo não abrir (a tela fica preta, com o som ou sem nada). O endereço do Home Assistant na rede de casa, por exemplo `192.168.0.10`. Vazio, o NavegIA pergunta ao Home Assistant.

## O que não funciona

- **Netflix, Prime Video, Disney+** e outros serviços com vídeo protegido (DRM) não tocam: o vídeo protegido não passa pelo Chrome virtual. Use o app da própria TV.
- **Fora de casa**: o vídeo vai direto do servidor para a TV pela rede de casa; pelo Nabu Casa ou por outro acesso de fora, a tela não abre.
- **Baixar arquivos** e as **ferramentas de desenvolvedor** ficam desligados. O Chrome **não guarda senhas**.

## Segurança

- Só quem entrou no Home Assistant chega ao NavegIA (pelo ingress). As senhas internas do neko são criadas sozinhas, ficam só no NavegIA e nunca aparecem.
- O perfil do Chrome (o login do Google, os cookies) fica na pasta do app no Home Assistant e vai no backup dele (sem os caches).
- Para ligar o NavegIA, o CorrerIA pede ao Home Assistant a permissão de gerenciar os apps (`hassio_role: manager`); ele só liga o NavegIA e pergunta o estado dele. O NavegIA só desliga a si mesmo.

## Depois de instalar, confira

1. Na Tela cheia do CorrerIA, **YouTube › Chrome virtual**: o Chrome abre em até um minuto (na primeira vez, mais).
2. **O som**: toque um vídeo. Sem som, clique uma vez no vídeo (o navegador da TV pede um toque para liberar o som).
3. **O teclado e o mouse**: clique no campo de busca do YouTube e digite.
4. **A placa da Intel**: no **Registro** do NavegIA, a linha «codificação: Intel (VAAPI, /dev/dri/renderD128)». Se disser «processador», o vídeo continua, só pesa mais; com a opção `intel`, o registro diz se a placa não respondeu.
5. **O vídeo travando ou a tela preta**: confira a **Porta do vídeo** (outro app usando a mesma) e, se o servidor tem mais de uma rede, o **Endereço do servidor na rede**.
6. **Desligar sozinho**: feche o Chrome virtual e, depois do tempo das opções, o NavegIA aparece desligado.
7. **O botão de tela toda do YouTube** (o embutido, no CorrerIA): se não funcionar no navegador da TV, use o **Ampliar** do alto.
