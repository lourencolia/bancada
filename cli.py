"""Interface de terminal."""

import ordenacao
from sistema import CAMPOS, SITUACOES, ErroDeNegocio, formatar_valor

MENU = """
=== BANCADA · ordens de serviço ===
 1. Abrir ordem de serviço        (entra no fim da fila)
 2. Ver fila de espera
 3. Chamar próxima da fila        (sai do início da fila)
 4. Ver ordens na bancada
 5. Concluir ordem
 6. Anotar em uma ordem
 7. Desfazer última ação          (topo da pilha)
 8. Ver pilha de ações
 9. Navegar na linha do tempo     (lista duplamente encadeada)
10. Consulta ordenada             (ordenação manual)
 0. Sair
"""


def _linha_ordem(ordem):
    return "#{:<4} {:<22} {:<22} {:>12}  {}".format(
        ordem["id"],
        ordem["cliente"][:22],
        ordem["aparelho"][:22],
        formatar_valor(ordem["valor_centavos"]),
        SITUACOES[ordem["status"]],
    )


def _mostrar_ordens(ordens, vazio):
    if not ordens:
        print(vazio)
        return
    print("{:<5} {:<22} {:<22} {:>12}  {}".format(
        "Nº", "Cliente", "Aparelho", "Valor", "Situação"))
    print("-" * 78)
    for ordem in ordens:
        print(_linha_ordem(ordem))


def _escolher(titulo, opcoes, padrao):
    """Mostra opções numeradas e devolve a chave escolhida."""
    chaves = list(opcoes)
    print(titulo)
    for numero, chave in enumerate(chaves, start=1):
        marca = " (padrão)" if chave == padrao else ""
        print("  {}. {}{}".format(numero, opcoes[chave], marca))
    resposta = input("> ").strip()
    if resposta.isdigit() and 1 <= int(resposta) <= len(chaves):
        return chaves[int(resposta) - 1]
    return padrao


def _abrir(sistema):
    cliente = input("Cliente: ")
    aparelho = input("Aparelho: ")
    defeito = input("Defeito relatado: ")
    valor = input("Valor do orçamento (R$): ")
    ordem = sistema.abrir_ordem(cliente, aparelho, defeito, valor)
    print("OS #{} aberta. Posição na fila: {}.".format(
        ordem["id"], len(sistema.fila())))


def _ver_fila(sistema):
    fila = sistema.fila()
    print("Fila de espera ({} ordens). A primeira linha é a próxima a sair.".format(len(fila)))
    _mostrar_ordens(fila, "A fila está vazia.")


def _chamar(sistema):
    ordem = sistema.chamar_proxima()
    print("OS #{} ({}, {}) foi para a bancada.".format(
        ordem["id"], ordem["cliente"], ordem["aparelho"]))


def _ver_bancada(sistema):
    _mostrar_ordens(sistema.na_bancada(), "Nenhuma ordem na bancada.")


def _concluir(sistema):
    _ver_bancada(sistema)
    ordem = sistema.concluir(input("Número da ordem a concluir: "))
    print("OS #{} concluída.".format(ordem["id"]))


def _anotar(sistema):
    numero = input("Número da ordem: ")
    texto = input("Anotação: ")
    sistema.anotar(numero, texto)
    print("Anotação registrada.")


def _desfazer(sistema):
    print("Desfeito: " + sistema.desfazer())


def _ver_pilha(sistema):
    acoes = sistema.acoes()
    if not acoes:
        print("Nenhuma ação para desfazer.")
        return
    print("Pilha de ações ({}). A de cima é a próxima a ser desfeita.".format(len(acoes)))
    for indice, acao in enumerate(acoes):
        marca = "topo ->" if indice == 0 else "       "
        print("{} {}  [{}]".format(marca, acao["descricao"], acao["criado_em"].replace("T", " ")))


def _linha_do_tempo(sistema):
    estado = sistema.abrir_linha_do_tempo(input("Número da ordem: "))
    while True:
        ordem = estado["ordem"]
        evento = estado["evento"]
        print()
        print("OS #{} · {} · {}".format(ordem["id"], ordem["cliente"], ordem["aparelho"]))
        print("Evento {} de {}  [{}]".format(
            estado["posicao"], estado["total"], evento["criado_em"].replace("T", " ")))
        print("  " + evento["descricao"])
        opcoes = []
        if estado["tem_anterior"]:
            opcoes.append("(a)nterior")
        if estado["tem_proximo"]:
            opcoes.append("(p)róximo")
        opcoes.append("(s)air")
        comando = input("  ".join(opcoes) + " > ").strip().lower()
        if comando == "a":
            estado = sistema.mover_linha_do_tempo("anterior")
        elif comando == "p":
            estado = sistema.mover_linha_do_tempo("proximo")
        elif comando == "s":
            sistema.fechar_linha_do_tempo()
            return


def _consulta(sistema):
    campo = _escolher(
        "Ordenar por:", {chave: rotulo for chave, (rotulo, _) in CAMPOS.items()}, "id")
    sentido = _escolher(
        "Sentido:", {"crescente": "Crescente", "decrescente": "Decrescente"}, "crescente")
    algoritmo = _escolher(
        "Algoritmo:",
        {chave: "{} · {}".format(info["nome"], info["tempo"])
         for chave, info in ordenacao.ALGORITMOS.items()},
        "merge",
    )
    resultado = sistema.consultar(campo, sentido == "decrescente", algoritmo)
    print()
    _mostrar_ordens(resultado["ordens"], "Nenhuma ordem cadastrada.")
    print()
    print("{} · {} registros · {} comparações · {:.3f} ms".format(
        resultado["nome_algoritmo"], resultado["total"],
        resultado["comparacoes"], resultado["duracao_ms"]))
    print("Tempo {} · Espaço {}".format(resultado["tempo"], resultado["espaco"]))


OPCOES = {
    "1": _abrir,
    "2": _ver_fila,
    "3": _chamar,
    "4": _ver_bancada,
    "5": _concluir,
    "6": _anotar,
    "7": _desfazer,
    "8": _ver_pilha,
    "9": _linha_do_tempo,
    "10": _consulta,
}


def executar(sistema):
    while True:
        print(MENU)
        try:
            escolha = input("Opção: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if escolha == "0":
            return
        acao = OPCOES.get(escolha)
        if acao is None:
            print("Opção inválida.")
            continue
        print()
        try:
            acao(sistema)
        except ErroDeNegocio as erro:
            print("! " + str(erro))
        except (EOFError, KeyboardInterrupt):
            print()
            return
