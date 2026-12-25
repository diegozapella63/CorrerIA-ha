"""1.168.0 (CO-R44): aprovar no celular o que uma IA conectada (o conector MCP) pede para abrir. O pedido que a casa.precisa_sim
segura (abrir, destrancar, o alarme) vira um aviso do app Home Assistant com Sim e Não, e só com o Sim o CorrerIA o faz. Com
a chave desligada, que é o de início, a recusa de sempre (mcp.SO_NA_CONVERSA).

As travas, cada uma com o teste dela em tests/test_aprovar.py:
- o segredo de cada aviso (128 bits, um por celular) só existe nesta memória e nos dois botões dele; a IA nunca o recebe;
- só vale o toque de quem aprova: o login do evento (o context.user_id, que o Home Assistant põe pelo aplicativo do celular)
  tem de ser o da pessoa daquele celular;
- um pedido vale uma vez, por 5 minutos, para aquele texto e aquela IA: o toque repetido, o velho e o de um pedido que acabou
  não fazem nada, e outro texto é outro pedido;
- o texto do aviso é, letra por letra, o que vai ser feito, e cabe inteiro nele;
- na hora do Sim, tudo é conferido de novo: a chave, a IA conectada, quem aprova;
- cada IA tem um pedido aberto por vez, POR_HORA por hora, e nenhum aviso novo por 5 minutos depois de um Não.

Os pedidos ficam só na memória: o app reiniciou, acabaram, e nada acontece. Só biblioteca padrão."""
import re
import secrets
import threading
import time
import unicodedata
from datetime import datetime, timedelta

import avisos
import casa

EVENTO = "mobile_app_notification_action"  # o toque num botão de aviso, no Android e no iPhone
VALE = 300        # segundos: quanto um pedido vale; e a pausa depois de um Não
ESPERA = 45       # segundos que a chamada da IA espera pela resposta: o programa dela desiste em 60, e a Cloudflare, em 100
MAX_PEDIDO = 80   # letras: o pedido inteiro à vista no aviso, sem precisar abri-lo
POR_HORA = 6      # avisos por hora, de cada IA
JUNTAS = 4        # chamadas do mesmo pedido que esperam juntas; as outras recebem a situação na hora
ACAO = re.compile(r"CORRERIA_(SIM|NAO)_([0-9a-f]{32})")
BRANCAS = re.compile("[\u115f\u1160\u2800\u3164\uffa0]")  # letras coreanas e braile que não desenham nada: viram espaço

NA_CONVERSA = "Diga para a pessoa pedir na Conversa do CorrerIA."
VENCEU = "Não fiz: ninguém respondeu no celular em 5 minutos."
SEM_CELULAR = "Não fiz: falta um celular para aprovar. Diga para a pessoa conferir Quem aprova no CorrerIA, em Configurações › Opções."
SEM_CASA = "Não fiz: não consegui falar com o Home Assistant para mandar o aviso. Diga isso e tente de novo mais tarde."
NAO_FOI = "Não fiz: o aviso não chegou a nenhum celular. " + NA_CONVERSA
TITULO_TESTE = "🔐 Aprovar no celular"


def limpar(texto):
    """O pedido como vai no aviso e, igual, para o Assist: sem o que esconderia uma parte dele (letra invisível, quebra de
    linha, texto da direita para a esquerda, HTML, acento solto por cima da letra, fila de letras em branco) e sem as aspas
    do aviso."""
    t = unicodedata.normalize("NFC", BRANCAS.sub(" ", str(texto or "")))
    return casa.a_vista("".join(c for c in t if c not in "<>&«»" and unicodedata.category(c) not in ("Mn", "Me")))


def corpo(titulo, mensagem, tag, url=None, segredo=None):
    """O aviso, com os dois botões quando há segredo. O Sim pede o celular desbloqueado (authenticationRequired); no Android, o
    toque no texto abre o app sem dispensar o aviso (sticky), que sai sozinho quando o pedido vence (timeout)."""
    c = avisos.corpo(titulo, mensagem, tag, url, grupo="correria-aprovar", canal="Aprovar no celular")
    c["data"].update(importance="high", priority="high", ttl=0, push={"interruption-level": "time-sensitive"})
    if segredo:
        c["data"].update(sticky="true", timeout=VALE, actions=[{"action": f"CORRERIA_SIM_{segredo}", "title": "Sim", "authenticationRequired": True},
                                                               {"action": f"CORRERIA_NAO_{segredo}", "title": "Não"}])
    return c


def tirar(tag):
    """O pedido acabou: o aviso sai do celular."""
    return {"message": "clear_notification", "data": {"tag": tag}}


class Pedido:
    """estado: esperando (o toque), fazendo (alguém disse Sim) ou acabou (disse: o texto para a IA e se é erro)."""

    def __init__(self, quem, texto, vence, ate, teste=False):
        self.quem, self.texto, self.vence, self.ate, self.teste = quem, texto, vence, ate, teste
        self.tag = "correria-aprovar-" + secrets.token_hex(4)  # para tirar o aviso; não é segredo nem serve de resposta
        self.celulares, self.nomes, self.estado, self.disse, self.juntas, self.troca = [], "", "esperando", None, 0, None
        self.sinal = threading.Event()


class Aprovacoes:
    """O que vem do server.py: ligado() -> a chave vale agora?; quem_aprova(quem) -> [{id, nome, usuario, celulares}];
    mandar(celular, corpo) -> o Home Assistant aceitou?; fazer(texto, quem) -> (o que o Assist disse, erro); vale(quem, pessoa) ->
    "" ou o que mudou desde o pedido; anotar(quem, texto, resposta, erro); ouvir(pronto, chegou, segue) (haws.ouvir); url() ->
    a tela que o toque abre. quem: a conexão da IA, {id, cliente, pessoa}."""

    def __init__(self, *, ligado, quem_aprova, mandar, fazer, vale, anotar, ouvir, url, log, relogio=time.monotonic, hora=datetime.now, espera=ESPERA):
        self.ligado, self.quem_aprova, self.mandar, self.fazer, self.vale = ligado, quem_aprova, mandar, fazer, vale
        self.anotar, self.ouvir, self.url, self.log, self.relogio, self.hora, self.espera = anotar, ouvir, url, log, relogio, hora, espera
        self.trava = threading.Lock()
        self.pedidos = {}  # a conexão (ou «teste» e o login) -> o Pedido dela
        self.avisos = {}   # o segredo -> (o Pedido, as pessoas daquele celular)
        self.idas = {}     # a conexão -> quando cada aviso dela foi, na última hora
        self.nao = {}      # a conexão -> (quando, quem) do último Não
        self.linha, self.pronto = None, threading.Event()  # quem ouve o Home Assistant; a escuta está de pé

    # ---- a IA pede

    def pedir(self, quem, texto):
        """O pedido de uma IA conectada: (o texto para ela, erro, se quem chamou anota nas Últimas mudanças), ou None com a chave
        desligada. O mesmo pedido, chamado de novo, entra no que está aberto ou traz a resposta que ninguém tinha esperado."""
        if not self.ligado():
            return None
        ate, con, texto, novo = self.relogio() + self.espera, str(quem.get("id") or ""), limpar(texto), False
        if not texto or len(texto) > MAX_PEDIDO:
            return f"Não fiz: para o aviso no celular, o pedido tem até {MAX_PEDIDO} letras. Peça de novo, mais curto.", True, True
        with self.trava:
            p, agora = self.pedidos.get(con), self.relogio()
            igual = bool(p) and casa.dobrar(p.texto) == casa.dobrar(texto)
            if p and p.estado == "acabou":  # a resposta veio sem ninguém esperando por ela
                del self.pedidos[con]
                if igual and agora < p.vence:
                    return (*p.disse, False)
                p = None
            if p and not igual:
                return f"Não fiz: «{p.texto}» está esperando a resposta no celular, até {p.ate}. Um pedido de cada vez.", True, True
            if not p:
                nega = self._nega(con, agora)
                if nega:
                    return nega, True, True
                p, novo = self._novo(con, quem, texto), True
        if novo:
            falha = self._mandar_aviso(p)
            if falha and self._acabar(p, falha, True, sem_toque=True):
                return falha, True, True
        return self._esperar(con, p, ate)

    def _nega(self, con, agora):
        """A IA que insiste: a frase, ou None. O pedido repetido até alguém tocar em Sim por engano ou cansaço é o jeito mais
        velho de passar por um aviso destes."""
        quando, nome = self.nao.get(con) or (None, "")
        if quando is not None and agora - quando < VALE:
            volta = (self.hora() + timedelta(seconds=VALE - (agora - quando) + 59)).strftime("%H:%M")
            return f"Não fiz: {nome} disse Não há pouco. Outro aviso, só depois das {volta}. {NA_CONVERSA}"
        self.idas[con] = [t for t in self.idas.get(con, []) if agora - t < 3600]
        return f"Não fiz: já foram {POR_HORA} avisos em uma hora. {NA_CONVERSA}" if len(self.idas[con]) >= POR_HORA else None

    def _novo(self, chave, quem, texto, teste=False):
        """Guarda o lugar do pedido (com a trava) antes de falar com o Home Assistant: dois ao mesmo tempo não mandam dois avisos."""
        p = self.pedidos[chave] = Pedido(quem, texto, self.relogio() + VALE, (self.hora() + timedelta(seconds=VALE)).strftime("%H:%M"), teste)
        return p

    def _mandar_aviso(self, p, gente=None):
        """Manda o aviso a cada celular de quem aprova, cada um com o segredo dele: None quando algum foi; senão, a frase."""
        try:
            gente = [x for x in (self.quem_aprova(p.quem) if gente is None else gente) if x["usuario"] and x["celulares"]]
        except Exception as e:  # noqa: BLE001 - o que ninguém previu também tem de acabar o pedido
            self.log("Aprovar no celular: não consegui ver os celulares das pessoas:", repr(e))
            return SEM_CASA
        if not gente:
            return SEM_CELULAR
        if not self._ouvindo():
            return SEM_CASA
        donos, foram = {}, 0  # um celular ligado a duas pessoas recebe um aviso só, e vale o login de qualquer uma das duas
        for x in gente:
            for cel in x["celulares"]:
                donos.setdefault(cel, []).append(x)
        p.nomes = " ou ".join(x["nome"] for x in gente)
        titulo, texto = self._texto(p)
        for cel, pessoas in donos.items():
            segredo = secrets.token_hex(16)
            with self.trava:
                if p.estado != "esperando":  # já responderam noutro celular
                    break
                self.avisos[segredo] = (p, pessoas)
                p.celulares.append(cel)
            foram += bool(self.mandar(cel, corpo(titulo, texto, p.tag, self.url(), segredo)))
        with self.trava:
            if not foram and p.estado == "esperando":
                return NAO_FOI
            if not p.teste:
                self.idas.setdefault(str(p.quem.get("id") or ""), []).append(self.relogio())
            acabou = p.estado == "acabou"
        if acabou:  # a resposta chegou antes de o último aviso sair daqui
            self._limpar_celulares(p)
        return None

    def _texto(self, p):
        if p.teste:
            return TITULO_TESTE, "Teste: toque em Sim ou em Não. Nada vai ser feito."
        ia, nome = limpar(p.quem.get("cliente"))[:40] or "Uma IA", limpar((p.quem.get("pessoa") or {}).get("nome"))[:40]
        return f"🔐 {ia} pede o seu Sim", f"«{p.texto}».{f' IA conectada por {nome}.' if nome else ''} Vale até {p.ate}."

    def _esperar(self, chave, p, ate):
        """Segura a chamada da IA até a resposta ou até a hora dela; aí, a situação, e a resposta fica guardada para a próxima."""
        with self.trava:
            junto = p.estado != "acabou" and p.juntas < JUNTAS
            p.juntas += junto
        if junto:
            p.sinal.wait(max(0.0, ate - self.relogio()))
        with self.trava:
            p.juntas -= junto
            if p.estado == "acabou":
                if self.pedidos.get(chave) is p:
                    del self.pedidos[chave]
                return (*p.disse, False)
            como = (f"Esperando o Sim de {p.nomes or 'quem aprova'} no celular, até {p.ate}. Nada foi feito." if p.estado == "esperando" else
                    "Alguém disse Sim no celular, e o pedido está sendo feito.")
        return como + " Para saber a resposta, chame esta ferramenta de novo com o mesmo pedido.", False, False

    # ---- a pessoa responde

    def responder(self, evento):
        """Um toque num botão de aviso (o evento do Home Assistant). True quando ele valeu; qualquer outro não faz nada."""
        dados, contexto = (evento.get(k) if isinstance(evento.get(k), dict) else {} for k in ("data", "context"))
        acao, usuario = ACAO.fullmatch(str(dados.get("action") or "")), str(contexto.get("user_id") or "")
        if not acao:
            return False
        sim = acao[1] == "SIM"
        with self.trava:
            p, pessoas = self.avisos.get(acao[2]) or (None, [])
            if not p or p.estado != "esperando" or self.relogio() >= p.vence:
                return False
            quem = next((x for x in pessoas if usuario and x["usuario"] == usuario), None)
            if quem:  # daqui em diante, nenhum outro toque deste pedido vale
                p.estado = "fazendo"
                self._esquecer_avisos(p)
                if not sim and not p.teste:
                    self.nao[str(p.quem.get("id") or "")] = (self.relogio(), quem["nome"])
        if not quem:
            self.log("Aprovar no celular: o toque veio de outro login do Home Assistant e não vale.")
            if p.teste:
                self._solto(self._acabar, p, "", True, None, (p.celulares, TITULO_TESTE, "Teste: este celular entrou no Home Assistant com outro login. A resposta não vale."))
            return False
        self._solto(self._respondido, p, quem, sim)  # quem ouve o Home Assistant segue ouvindo
        return True

    def _respondido(self, p, quem, sim):
        if p.teste:
            return self._acabar(p, "", False, None, (p.celulares, TITULO_TESTE, f"Teste: recebi o {'Sim' if sim else 'Não'}. Está tudo certo."))
        nome, hora = quem["nome"], self.hora().strftime("%H:%M")
        if not sim:
            return self._acabar(p, f"Não fiz: {nome} disse Não no celular às {hora}. Diga isso e não peça de novo.", True, f"{nome} disse Não")
        try:
            mudou = self.vale(p.quem, quem["id"])
            texto, erro = (f"Nada foi feito: {mudou}.", True) if mudou else self.fazer(p.texto, p.quem)
        except Exception as e:  # noqa: BLE001 - o que ninguém previu também tem de acabar o pedido
            self.log("Aprovar no celular: não deu certo:", repr(e))
            texto, erro = "Não deu certo agora.", True
        # quem tocou em Sim fica sabendo do que não deu certo, também quando a IA já não espera
        troca = ([c for c in p.celulares if c in quem["celulares"]], "🔐 Não deu certo", f"«{p.texto}». {texto}") if erro else None
        self._acabar(p, f"{nome} disse Sim no celular às {hora}. {texto}", erro, f"{nome} disse Sim" + (", e não deu certo" if erro else ""), troca)

    def _acabar(self, p, texto, erro, resposta=None, troca=None, sem_toque=False):
        """O pedido acabou, uma vez só: a IA que espera recebe a resposta, o aviso sai dos celulares (ou muda, na troca: (os
        celulares, o título, a mensagem)) e as Últimas mudanças guardam quem pediu, o quê e a resposta. Sem a resposta (None),
        quem chamou é que anota. sem_toque: só se ninguém respondeu neste instante. True quando foi agora que acabou."""
        with self.trava:
            if p.estado == "acabou" or (sem_toque and p.estado != "esperando"):
                return False
            p.estado, p.disse, p.troca, p.vence = "acabou", (texto, erro), troca, self.relogio() + VALE
            self._esquecer_avisos(p)
            if p.juntas or resposta is None:  # senão, a resposta fica para a próxima chamada do mesmo pedido
                self.pedidos = {k: x for k, x in self.pedidos.items() if x is not p}
        p.sinal.set()
        if resposta:
            self.anotar(p.quem, p.texto, resposta, erro)
        self._limpar_celulares(p)
        return True

    def _esquecer_avisos(self, p):
        self.avisos = {s: v for s, v in self.avisos.items() if v[0] is not p}

    def _limpar_celulares(self, p):
        trocam, titulo, mensagem = p.troca or ([], "", "")
        for cel in list(p.celulares):
            self.mandar(cel, corpo(titulo, mensagem, p.tag, self.url()) if cel in trocam else tirar(p.tag))

    @staticmethod
    def _solto(fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    # ---- quem ouve o Home Assistant, só enquanto há pedido aberto

    def _ouvindo(self, limite=8):
        """A escuta de pé antes de o aviso sair: sem ela, o Sim da pessoa se perderia."""
        with self.trava:
            if not self.linha or not self.linha.is_alive():
                self.linha = threading.Thread(target=self._laco, daemon=True)
                self.linha.start()
        return self.pronto.wait(limite)

    def _laco(self):
        caiu = None
        while True:
            antes, caiu = caiu, None
            try:
                self.ouvir(self.pronto.set, self.responder, self._segue)
            except Exception as e:  # noqa: BLE001 - o Home Assistant reiniciou, a conexão caiu: liga de novo
                caiu = repr(e)
            self.pronto.clear()
            if caiu:
                if not antes:  # uma linha por queda, e não uma por tentativa
                    self.log("Aprovar no celular: a conexão com o Home Assistant caiu:", caiu)
                time.sleep(0.5)
            self._segue()
            with self.trava:
                if not self._abertos():
                    self.linha = None
                    return

    def _abertos(self):
        return [p for p in self.pedidos.values() if p.estado == "esperando"]

    def _segue(self):
        """De segundo em segundo: o pedido que venceu acaba. False sem nenhum esperando: a escuta fecha, e quem pedir a partir
        daqui espera a próxima."""
        with self.trava:
            abertos, agora = self._abertos(), self.relogio()
            segue = any(agora < p.vence for p in abertos)
            if not segue:
                self.pronto.clear()
        for p in abertos:
            if agora >= p.vence:
                self._acabar(p, VENCEU, True, None if p.teste else "Sem resposta no celular", sem_toque=True)
        return segue

    # ---- o Testar no meu celular

    def testar(self, eu):
        """Um aviso com os dois botões, sem nada para fazer, só para quem está na tela; a resposta volta para o mesmo celular.
        A frase quando não deu, ou None."""
        chave = "teste " + eu["usuario"]
        with self.trava:
            velho, p = self.pedidos.get(chave), self._novo(chave, {"id": chave}, "", teste=True)
        if velho:  # o teste novo toma o lugar do de antes
            self._acabar(velho, "", False)
        falha = self._mandar_aviso(p, [eu])
        return falha if falha and self._acabar(p, "", True, sem_toque=True) else None
