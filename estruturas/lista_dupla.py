"""Lista duplamente encadeada com cursor.

Guarda a linha do tempo de uma ordem de serviço. O técnico lê um evento
por vez e anda para frente e para trás; com os dois ponteiros em cada nó,
cada passo em qualquer direção é O(1). Numa lista simplesmente encadeada,
voltar um evento exigiria percorrer tudo desde o início, O(n).
"""


class _No:
    __slots__ = ("valor", "anterior", "proximo")

    def __init__(self, valor):
        self.valor = valor
        self.anterior = None
        self.proximo = None


class ListaDupla:
    def __init__(self):
        self._inicio = None
        self._fim = None
        self._cursor = None
        self._posicao = -1
        self._tamanho = 0

    def inserir_no_fim(self, valor):
        """Insere depois do último. O(1)."""
        no = _No(valor)
        if self._fim is None:
            self._inicio = no
        else:
            no.anterior = self._fim
            self._fim.proximo = no
        self._fim = no
        self._tamanho += 1

    def ir_para_inicio(self):
        """Leva o cursor ao primeiro. O(1)."""
        self._cursor = self._inicio
        self._posicao = 0 if self._inicio is not None else -1

    def ir_para_fim(self):
        """Leva o cursor ao último. O(1)."""
        self._cursor = self._fim
        self._posicao = self._tamanho - 1

    def avancar(self):
        """Move o cursor um nó à frente. O(1). Devolve False se já é o último."""
        if self._cursor is None or self._cursor.proximo is None:
            return False
        self._cursor = self._cursor.proximo
        self._posicao += 1
        return True

    def voltar(self):
        """Move o cursor um nó para trás. O(1). Devolve False se já é o primeiro."""
        if self._cursor is None or self._cursor.anterior is None:
            return False
        self._cursor = self._cursor.anterior
        self._posicao -= 1
        return True

    def atual(self):
        return None if self._cursor is None else self._cursor.valor

    def posicao(self):
        """Índice do cursor, começando em 0 (ou -1 se a lista está vazia)."""
        return self._posicao

    def tem_anterior(self):
        return self._cursor is not None and self._cursor.anterior is not None

    def tem_proximo(self):
        return self._cursor is not None and self._cursor.proximo is not None

    def __len__(self):
        return self._tamanho

    def __iter__(self):
        atual = self._inicio
        while atual is not None:
            yield atual.valor
            atual = atual.proximo
