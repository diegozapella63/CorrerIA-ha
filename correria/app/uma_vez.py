"""Um pedido que demora acontece uma vez só. Igual no GerencIA, no OdisseIA e no CorrerIA.

A IA leva segundos ou minutos. Nesse meio tempo o celular bloqueia, a rede troca ou o endereço de fora da casa corta a espera: a
resposta se perde no caminho, mas o servidor fez o que foi pedido e guardou. A tela manda de novo, com o mesmo número (`pedido`), e
aqui o que está em andamento responde aos dois, o que já acabou não se refaz, e o que deu erro pode ser tentado outra vez."""
import threading
import time

GUARDA = 30 * 60  # segundos que um pedido que já acabou fica lembrado
ESPERA = 10 * 60  # quanto o segundo espera pelo primeiro (um arquivo grande leva uns minutos)
NAO_ACABOU = "A resposta está demorando. Espere um pouco e abra a Conversa de novo."


class UmaVez:
    def __init__(self, guarda=GUARDA, espera=ESPERA, relogio=time.monotonic):
        self.guarda, self.espera, self.relogio = guarda, espera, relogio
        self._trava = threading.Lock()
        self._pedidos = {}  # (de quem, o número) -> {acabou: Event, erro, em}; só na memória: reiniciou, começa do zero

    def fazer(self, quem, pedido, funcao, agora):
        """Faz a `funcao` uma vez por número; sem número (uma tela de antes), sempre. Quem repete recebe o `agora()`, a situação
        lida na hora, e não uma cópia da resposta: no meio, outra tela pode ter mudado a conversa."""
        pedido = str(pedido or "")[:80]
        if not pedido:
            return funcao()
        chave = (quem, pedido)
        with self._trava:
            for k in [k for k, x in self._pedidos.items() if x["em"] is not None and self.relogio() - x["em"] > self.guarda]:
                del self._pedidos[k]
            x = self._pedidos.get(chave)
            primeiro = x is None
            if primeiro:
                x = self._pedidos[chave] = {"acabou": threading.Event(), "erro": None, "em": None}
        if primeiro:
            try:
                return funcao()
            except BaseException as e:
                x["erro"] = e
                with self._trava:
                    self._pedidos.pop(chave, None)
                raise
            finally:
                x["em"] = self.relogio()
                x["acabou"].set()
        if not x["acabou"].wait(self.espera):
            raise ValueError(NAO_ACABOU)
        if x["erro"] is not None:
            raise x["erro"]
        return agora()
