"""Algoritmos de ordenação escritos à mão.

Nenhuma função daqui usa list.sort(), sorted() ou ordenação do banco.
Todas recebem um vetor, uma função `chave` que extrai o valor comparado e
o sentido, e devolvem (novo_vetor, numero_de_comparacoes). O vetor original
não é alterado.
"""


def _comparador(chave, decrescente):
    """Cria a função `vem_antes(a, b)` e um contador de comparações."""
    contagem = [0]

    def vem_antes(a, b):
        contagem[0] += 1
        if decrescente:
            return chave(a) > chave(b)
        return chave(a) < chave(b)

    return vem_antes, contagem


def merge_sort(itens, chave, decrescente=False):
    """Divide ao meio, ordena cada metade e intercala.

    Tempo O(n log n) em qualquer caso. Espaço O(n) para os vetores auxiliares.
    Estável: registros com a mesma chave mantêm a ordem em que vieram.
    """
    vem_antes, contagem = _comparador(chave, decrescente)

    def ordenar(vetor):
        if len(vetor) <= 1:
            return vetor
        meio = len(vetor) // 2
        esquerda = ordenar(vetor[:meio])
        direita = ordenar(vetor[meio:])

        resultado = []
        i = j = 0
        while i < len(esquerda) and j < len(direita):
            # Só tira da direita se ela vier estritamente antes: é isso que
            # mantém o algoritmo estável.
            if vem_antes(direita[j], esquerda[i]):
                resultado.append(direita[j])
                j += 1
            else:
                resultado.append(esquerda[i])
                i += 1
        while i < len(esquerda):
            resultado.append(esquerda[i])
            i += 1
        while j < len(direita):
            resultado.append(direita[j])
            j += 1
        return resultado

    return ordenar(list(itens)), contagem[0]


def quick_sort(itens, chave, decrescente=False):
    """Escolhe um pivô, separa menores e maiores e repete em cada lado.

    Tempo O(n log n) em média e O(n²) no pior caso (muitas chaves repetidas
    ou pivôs ruins). Espaço O(log n) de pilha de chamadas: a recursão vai
    sempre para o lado menor e o lado maior é tratado no laço. Não é estável.
    """
    vem_antes, contagem = _comparador(chave, decrescente)
    vetor = list(itens)

    def particionar(inicio, fim):
        meio = (inicio + fim) // 2
        vetor[meio], vetor[fim] = vetor[fim], vetor[meio]
        pivo = vetor[fim]
        fronteira = inicio
        for k in range(inicio, fim):
            if vem_antes(vetor[k], pivo):
                vetor[k], vetor[fronteira] = vetor[fronteira], vetor[k]
                fronteira += 1
        vetor[fronteira], vetor[fim] = vetor[fim], vetor[fronteira]
        return fronteira

    def ordenar(inicio, fim):
        while inicio < fim:
            p = particionar(inicio, fim)
            if p - inicio < fim - p:
                ordenar(inicio, p - 1)
                inicio = p + 1
            else:
                ordenar(p + 1, fim)
                fim = p - 1

    ordenar(0, len(vetor) - 1)
    return vetor, contagem[0]


def insertion_sort(itens, chave, decrescente=False):
    """Insere cada elemento na posição certa da parte já ordenada.

    Tempo O(n²) no pior caso e O(n) se o vetor já está ordenado.
    Espaço O(1) além da cópia. Estável.
    """
    vem_antes, contagem = _comparador(chave, decrescente)
    vetor = list(itens)

    for i in range(1, len(vetor)):
        atual = vetor[i]
        j = i - 1
        while j >= 0 and vem_antes(atual, vetor[j]):
            vetor[j + 1] = vetor[j]
            j -= 1
        vetor[j + 1] = atual

    return vetor, contagem[0]


ALGORITMOS = {
    "merge": {
        "nome": "Merge Sort",
        "funcao": merge_sort,
        "tempo": "O(n log n)",
        "espaco": "O(n)",
    },
    "quick": {
        "nome": "Quick Sort",
        "funcao": quick_sort,
        "tempo": "O(n log n) médio, O(n²) pior caso",
        "espaco": "O(log n)",
    },
    "insertion": {
        "nome": "Insertion Sort",
        "funcao": insertion_sort,
        "tempo": "O(n²)",
        "espaco": "O(1)",
    },
}
