"""Pilha (LIFO) implementada com nós encadeados.

Guarda as ações feitas no sistema para permitir desfazer. A última ação
feita é sempre a primeira a ser desfeita, e desfazer fora dessa ordem
deixaria os dados inconsistentes (não dá para desfazer a abertura de uma
ordem que já foi chamada sem antes desfazer a chamada).
"""


class PilhaVazia(Exception):
    pass


class _No:
    __slots__ = ("valor", "abaixo")

    def __init__(self, valor, abaixo):
        self.valor = valor
        self.abaixo = abaixo


class Pilha:
    def __init__(self):
        self._topo = None
        self._tamanho = 0

    def empilhar(self, valor):
        """Coloca no topo. O(1)."""
        self._topo = _No(valor, self._topo)
        self._tamanho += 1

    def desempilhar(self):
        """Remove e devolve o topo. O(1)."""
        if self._topo is None:
            raise PilhaVazia("a pilha está vazia")
        no = self._topo
        self._topo = no.abaixo
        self._tamanho -= 1
        return no.valor

    def topo(self):
        """Devolve o topo sem remover. O(1)."""
        if self._topo is None:
            raise PilhaVazia("a pilha está vazia")
        return self._topo.valor

    def esta_vazia(self):
        return self._tamanho == 0

    def __len__(self):
        return self._tamanho

    def __iter__(self):
        """Percorre do topo para a base, sem remover. O(n)."""
        atual = self._topo
        while atual is not None:
            yield atual.valor
            atual = atual.abaixo
