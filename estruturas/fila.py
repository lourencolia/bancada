"""Fila (FIFO) implementada com nós encadeados.

Guarda as ordens de serviço que aguardam atendimento. Quem chega primeiro
é atendido primeiro, então as duas operações do dia a dia (entrar no fim e
sair pelo início) precisam ser O(1). Uma lista do Python faria a saída pelo
início em O(n), porque desloca todos os elementos restantes.
"""


class FilaVazia(Exception):
    pass


class _No:
    __slots__ = ("valor", "proximo")

    def __init__(self, valor):
        self.valor = valor
        self.proximo = None


class Fila:
    def __init__(self):
        self._inicio = None
        self._fim = None
        self._tamanho = 0

    def enfileirar(self, valor):
        """Insere no fim. O(1)."""
        no = _No(valor)
        if self._fim is None:
            self._inicio = no
        else:
            self._fim.proximo = no
        self._fim = no
        self._tamanho += 1

    def desenfileirar(self):
        """Remove e devolve o primeiro. O(1)."""
        if self._inicio is None:
            raise FilaVazia("a fila está vazia")
        no = self._inicio
        self._inicio = no.proximo
        if self._inicio is None:
            self._fim = None
        self._tamanho -= 1
        return no.valor

    def espiar(self):
        """Devolve o primeiro sem remover. O(1)."""
        if self._inicio is None:
            raise FilaVazia("a fila está vazia")
        return self._inicio.valor

    def devolver_ao_inicio(self, valor):
        """Recoloca um item na frente. O(1).

        Só é usado ao desfazer uma chamada: a ordem que acabou de sair volta
        para a posição que ocupava, que era a primeira.
        """
        no = _No(valor)
        no.proximo = self._inicio
        self._inicio = no
        if self._fim is None:
            self._fim = no
        self._tamanho += 1

    def remover(self, condicao):
        """Remove o primeiro item que satisfaz a condição. O(n).

        Só é usado ao desfazer a abertura de uma ordem, que pode estar em
        qualquer ponto da fila. Devolve o item removido ou None.
        """
        anterior = None
        atual = self._inicio
        while atual is not None:
            if condicao(atual.valor):
                if anterior is None:
                    self._inicio = atual.proximo
                else:
                    anterior.proximo = atual.proximo
                if atual is self._fim:
                    self._fim = anterior
                self._tamanho -= 1
                return atual.valor
            anterior = atual
            atual = atual.proximo
        return None

    def esta_vazia(self):
        return self._tamanho == 0

    def __len__(self):
        return self._tamanho

    def __iter__(self):
        """Percorre do primeiro ao último, sem remover. O(n)."""
        atual = self._inicio
        while atual is not None:
            yield atual.valor
            atual = atual.proximo
