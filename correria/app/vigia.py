"""1.167.0 (CO-R46, a ideia que o dono aprovou: «Avisar quando um app da família para de responder»): meia hora seguida sem
resposta de um app que respondia → um aviso no sino do Home Assistant, que sai sozinho quando o app volta.

O server.py pergunta a cada 5 minutos e entrega aqui quem respondeu. Um app reiniciar, atualizar ou parar para o backup leva
menos que isso, e abrir o CorrerIA recomeça a conta: nada disso avisa. O tempo é contado pelo relógio que só anda para a frente
(o do Raspberry pula quando acerta a hora). O arquivo, fora do backup, guarda quem já respondeu e quem já foi avisado: um app
que não voltou depois de o aparelho reiniciar também avisa, e a mesma parada não avisa duas vezes."""
import threading
import time
from datetime import datetime

import central as C

PARADO_SEG = 30 * 60


def texto(nome, desde):
    """A frase do aviso; desde: a hora da primeira vez sem resposta (HH:MM)."""
    return f"O {nome} não responde desde {'a' if desde.startswith('01:') else 'as'} {desde}. Abra Configurações › Aplicativos e veja se está ligado."


class Vigia:
    def __init__(self, arq, log=print, relogio=time.monotonic, agora=datetime.now):
        self.arq, self.log, self.relogio, self.agora = arq, log, relogio, agora
        self.sem = {}  # app -> (o relógio, a hora) da primeira vez sem resposta desta parada
        self.trava = threading.Lock()

    def _ler(self):
        """{ligados: quem já respondeu, avisados: {app: desde}}, só com o que vale (o arquivo pode ter estragado)."""
        d = C._ler_json(self.arq)
        lig, av = d.get("ligados"), d.get("avisados")
        return {"ligados": sorted({x for x in lig if isinstance(x, str)}) if isinstance(lig, list) else [],
                "avisados": {str(k): str(v) for k, v in av.items()} if isinstance(av, dict) else {}}

    def _gravar(self, d, antes):
        if d != antes:
            try:
                C._gravar_json(self.arq, d)
            except OSError as e:
                self.log("Apps parados: não consegui guardar:", e)

    def conferir(self, respostas, criar, tirar):
        """respostas: {app: (o nome, respondeu)} dos apps com a opção CorrerIA ligada. criar(app, texto) põe o aviso no sino e
        tirar(app) tira; cada um diz se o Home Assistant aceitou, e o que não foi aceito fica para a próxima volta."""
        with self.trava:
            antes = self._ler()
            ligados, avisados = set(antes["ligados"]), dict(antes["avisados"])
            for app, (nome, respondeu) in respostas.items():
                if respondeu:
                    self.sem.pop(app, None)
                    ligados.add(app)
                    if app in avisados and tirar(app):
                        self.log(f"{nome}: voltou a responder")
                        del avisados[app]
                    continue
                desde, hora = self.sem.setdefault(app, (self.relogio(), self.agora().strftime("%H:%M")))
                if app in ligados and app not in avisados and self.relogio() - desde >= PARADO_SEG and criar(app, texto(nome, hora)):
                    self.log(f"{nome}: sem resposta desde {hora}, avisado no sino")
                    avisados[app] = hora
            for app in (set(self.sem) | ligados | set(avisados)) - set(respostas):  # a opção CorrerIA foi desligada no app
                self.sem.pop(app, None)
                ligados.discard(app)
                if app in avisados and tirar(app):
                    del avisados[app]
            self._gravar({"ligados": sorted(ligados), "avisados": avisados}, antes)

    def parar(self, tirar):
        """A chave foi desligada: os avisos saem do sino, e a conta recomeça quando ela voltar."""
        with self.trava:
            self.sem.clear()
            antes = self._ler()
            self._gravar({"ligados": antes["ligados"], "avisados": {a: h for a, h in antes["avisados"].items() if not tirar(a)}}, antes)
