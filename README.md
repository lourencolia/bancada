# Bancada

Sistema de ordens de serviço para uma assistência técnica de eletrônicos.
Projeto Integrador da disciplina Estruturas Lineares (UMC, Prof. Leonardo Torres).

**Grupo:** _nome 1_, _nome 2_, _nome 3_

> Este README segue uma estrutura própria. Quando o template do professor
> estiver em mãos, o conteúdo abaixo deve ser encaixado nas seções dele.

## O problema

Uma assistência técnica recebe aparelhos ao longo do dia e precisa:

1. atender na ordem de chegada, sem ninguém furar a vez;
2. corrigir enganos do balcão (ordem aberta errada, aparelho chamado por engano);
3. consultar o histórico de cada aparelho, indo e voltando entre os eventos;
4. listar todas as ordens organizadas por cliente, valor ou situação.

Cada necessidade pede uma estrutura linear diferente.

## Como rodar

Precisa apenas de Python 3.9 ou superior. Não há dependências para instalar
e o banco SQLite (`bancada.db`) é criado sozinho na primeira execução, a
partir do `schema.sql`.

```bash
python3 main.py --demo     # opcional: cadastra 10 ordens de exemplo
python3 main.py            # menu no terminal
python3 main.py --web      # front-end em http://127.0.0.1:8000
python3 -m unittest discover -s tests   # testes
```

O terminal e o front-end usam o mesmo banco. Use um de cada vez: cada um
mantém as próprias estruturas em memória.

## Estruturas lineares

| Estrutura | Onde é usada | Por que é necessária | Operações e custo |
|---|---|---|---|
| **Fila** (`estruturas/fila.py`) | Ordens aguardando atendimento | O atendimento é por ordem de chegada (FIFO). Com nós encadeados e ponteiros para início e fim, entrar e sair custam O(1). Numa lista do Python, tirar o primeiro custa O(n). | enfileirar O(1), desenfileirar O(1), espiar O(1) |
| **Pilha** (`estruturas/pilha.py`) | Ações que podem ser desfeitas | Desfazer só faz sentido da ação mais recente para a mais antiga (LIFO): não dá para desfazer a abertura de uma ordem que já foi chamada sem antes desfazer a chamada. | empilhar O(1), desempilhar O(1), topo O(1) |
| **Lista duplamente encadeada** (`estruturas/lista_dupla.py`) | Linha do tempo de uma ordem | O técnico lê um evento por vez e anda nos dois sentidos. Com ponteiros para o anterior e o próximo, cada passo custa O(1). Numa lista simples, voltar custaria O(n). | avançar O(1), voltar O(1), inserir no fim O(1) |
| **Vetor** (lista do Python) | Resultado da consulta | Os algoritmos de ordenação precisam de acesso por índice em O(1). | acesso O(1) |

Espaço: as três estruturas encadeadas ocupam O(n), um nó por elemento.

Duas operações fogem do O(1) e existem só para o desfazer:
`Fila.remover` é O(n) (desfazer a abertura de uma ordem que está no meio da
fila) e `Fila.devolver_ao_inicio` é O(1) (desfazer uma chamada: a ordem
volta para a frente, onde estava).

## Ordenação

A consulta "Todas as ordens" busca os registros com `SELECT * FROM ordens`,
sem `ORDER BY`, e ordena na aplicação com algoritmos escritos à mão em
`ordenacao.py`. Não há `sort()` nem `sorted()` no projeto. O usuário escolhe
o campo, o sentido e o algoritmo, e o sistema mostra quantas comparações
foram feitas.

| Algoritmo | Tempo | Espaço | Estável |
|---|---|---|---|
| **Merge Sort** (padrão) | O(n log n) em qualquer caso | O(n) | sim |
| Quick Sort | O(n log n) médio, O(n²) no pior caso | O(log n) | não |
| Insertion Sort | O(n²), O(n) se já ordenado | O(1) | sim |

O Merge Sort é o padrão por dois motivos: o tempo não piora com dados
repetidos (ordenar por situação tem só três valores possíveis, o pior
cenário para o Quick Sort) e, por ser estável, ordens com a mesma chave
continuam na ordem em que foram abertas. Os outros dois ficam disponíveis
para comparar o número de comparações na apresentação.

O mesmo Merge Sort reconstrói a fila e a pilha quando o sistema inicia,
colocando as linhas do banco em ordem de criação.

## Banco de dados

SQLite, modelo relacional, três tabelas (`schema.sql`):

- `ordens`: cliente, aparelho, defeito, valor (em centavos) e situação
  (`aguardando`, `em_reparo`, `concluida`);
- `eventos`: a linha do tempo de cada ordem;
- `acoes`: a pilha de desfazer, para que ela sobreviva ao fechar o programa.

O banco é a fonte da verdade. Ao iniciar, o sistema monta a fila com as
ordens `aguardando` e a pilha com as `acoes`. Cada operação grava no banco
dentro de uma transação e depois atualiza a estrutura em memória.

## Organização do código

```
main.py          ponto de entrada (terminal, --web, --demo)
cli.py           menu do terminal
servidor.py      servidor HTTP e API JSON do front-end
web/index.html   front-end (HTML, CSS e JavaScript, sem bibliotecas)
sistema.py       regras: liga o banco às estruturas
banco.py         acesso ao SQLite
schema.sql       esquema do banco
ordenacao.py     Merge Sort, Quick Sort e Insertion Sort
estruturas/      Fila, Pilha e ListaDupla
tests/           testes automatizados
```

## Roteiro para a apresentação (terminal)

1. `python3 main.py --demo` e depois `python3 main.py`.
2. Opção **1**: abrir duas ordens. Opção **2**: elas aparecem no fim da fila.
3. Opção **3**: chamar a próxima. Sai a mais antiga (FIFO).
4. Opção **6**: anotar na ordem chamada. Opção **8**: a anotação está no topo da pilha.
5. Opção **7** duas vezes: desfaz a anotação e depois a chamada (LIFO); a ordem volta para a frente da fila.
6. Opção **9**: abrir a linha do tempo da OS 1 e andar com `a` e `p`.
7. Opção **10**: ordenar por cliente com Merge Sort e repetir com Insertion Sort para comparar as comparações.
8. Sair, abrir de novo e mostrar que fila e pilha voltaram do banco.
