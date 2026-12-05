"""Regras do sistema: junta o banco com as estruturas em memória.

O banco é a fonte da verdade. As estruturas são montadas a partir dele ao
iniciar e atualizadas a cada operação:

  Fila         ordens aguardando atendimento          (FIFO)
  Pilha        ações que podem ser desfeitas          (LIFO)
  ListaDupla   linha do tempo da ordem que está aberta (ida e volta)
  Vetor        resultado da consulta, ordenado à mão

O terminal (cli.py) e o front-end (servidor.py) usam esta mesma classe.
"""

import time
import unicodedata

import ordenacao
from banco import Banco
from estruturas import Fila, ListaDupla, Pilha


class ErroDeNegocio(Exception):
    """Operação inválida do ponto de vista do usuário (mensagem exibível)."""


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn").casefold()


# Campos disponíveis na consulta ordenada: rótulo e função que extrai a chave.
CAMPOS = {
    "id": ("Número", lambda o: o["id"]),
    "cliente": ("Cliente", lambda o: _sem_acento(o["cliente"])),
    "aparelho": ("Aparelho", lambda o: _sem_acento(o["aparelho"])),
    "valor": ("Valor", lambda o: o["valor_centavos"]),
    "status": ("Situação", lambda o: o["status"]),
}

SITUACOES = {
    "aguardando": "Na fila",
    "em_reparo": "Na bancada",
    "concluida": "Concluída",
}


def para_centavos(texto):
    """Converte '150', '150,5' ou '1.250,00' em centavos."""
    limpo = str(texto).strip().replace("R$", "").replace(" ", "")
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        valor = float(limpo)
    except ValueError:
        raise ErroDeNegocio("Valor inválido. Use algo como 150 ou 150,50.")
    if valor < 0 or valor != valor or valor == float("inf"):
        raise ErroDeNegocio("O valor não pode ser negativo.")
    return int(round(valor * 100))


def formatar_valor(centavos):
    inteiro = "{:,}".format(centavos // 100).replace(",", ".")
    return "R$ {},{:02d}".format(inteiro, centavos % 100)


def _por_id(linhas):
    """Põe linhas do banco em ordem de criação (o id só cresce)."""
    ordenadas, _ = ordenacao.merge_sort(linhas, lambda linha: linha["id"])
    return ordenadas


class Sistema:
    def __init__(self, caminho_banco="bancada.db"):
        self.banco = Banco(caminho_banco)
        self._fila = Fila()
        self._acoes = Pilha()
        self._linha = None
        self._linha_ordem_id = None

        for ordem in _por_id(self.banco.listar_ordens("aguardando")):
            self._fila.enfileirar(ordem)
        for acao in _por_id(self.banco.listar_acoes()):
            self._acoes.empilhar(acao)

    # --- operações -----------------------------------------------------

    def abrir_ordem(self, cliente, aparelho, defeito, valor):
        cliente = str(cliente or "").strip()
        aparelho = str(aparelho or "").strip()
        defeito = str(defeito or "").strip()
        if not cliente or not aparelho or not defeito:
            raise ErroDeNegocio("Preencha cliente, aparelho e defeito.")
        centavos = para_centavos(valor)

        with self.banco.transacao():
            ordem_id = self.banco.inserir_ordem(cliente, aparelho, defeito, centavos)
            acao = self._registrar(
                "abrir",
                ordem_id,
                "Ordem aberta. Defeito relatado: " + defeito,
                "Abriu a OS #{} ({}, {})".format(ordem_id, cliente, aparelho),
            )
        ordem = self.banco.buscar_ordem(ordem_id)
        self._fila.enfileirar(ordem)
        self._acoes.empilhar(acao)
        return ordem

    def chamar_proxima(self):
        if self._fila.esta_vazia():
            raise ErroDeNegocio("Não há ordens na fila.")
        ordem = self._fila.espiar()

        with self.banco.transacao():
            self.banco.atualizar_status(ordem["id"], "em_reparo")
            acao = self._registrar(
                "chamar",
                ordem["id"],
                "Saiu da fila e foi para a bancada.",
                "Chamou a OS #{} para a bancada".format(ordem["id"]),
            )
        self._fila.desenfileirar()
        self._acoes.empilhar(acao)
        self._atualizar_linha(ordem["id"])
        return self.banco.buscar_ordem(ordem["id"])

    def concluir(self, ordem_id):
        ordem = self._ordem_existente(ordem_id)
        if ordem["status"] != "em_reparo":
            raise ErroDeNegocio(
                "Só dá para concluir uma ordem que está na bancada."
            )
        with self.banco.transacao():
            self.banco.atualizar_status(ordem["id"], "concluida")
            acao = self._registrar(
                "concluir",
                ordem["id"],
                "Reparo concluído.",
                "Concluiu a OS #{}".format(ordem["id"]),
            )
        self._acoes.empilhar(acao)
        self._atualizar_linha(ordem["id"])
        return self.banco.buscar_ordem(ordem["id"])

    def anotar(self, ordem_id, texto):
        ordem = self._ordem_existente(ordem_id)
        texto = str(texto or "").strip()
        if not texto:
            raise ErroDeNegocio("Escreva a anotação.")
        with self.banco.transacao():
            acao = self._registrar(
                "anotar",
                ordem["id"],
                texto,
                "Anotou na OS #{}".format(ordem["id"]),
            )
        self._acoes.empilhar(acao)
        self._atualizar_linha(ordem["id"])
        return ordem

    def desfazer(self):
        """Desfaz a ação do topo da pilha e devolve a descrição dela."""
        if self._acoes.esta_vazia():
            raise ErroDeNegocio("Não há ações para desfazer.")
        acao = self._acoes.topo()
        tipo = acao["tipo"]
        ordem_id = acao["ordem_id"]

        with self.banco.transacao():
            if tipo == "abrir":
                self.banco.excluir_ordem(ordem_id)  # os eventos vão junto
            else:
                self.banco.excluir_evento(acao["evento_id"])
                if tipo == "chamar":
                    self.banco.atualizar_status(ordem_id, "aguardando")
                elif tipo == "concluir":
                    self.banco.atualizar_status(ordem_id, "em_reparo")
            self.banco.excluir_acao(acao["id"])

        self._acoes.desempilhar()
        if tipo == "abrir":
            self._fila.remover(lambda o: o["id"] == ordem_id)
            if self._linha_ordem_id == ordem_id:
                self.fechar_linha_do_tempo()
        elif tipo == "chamar":
            self._fila.devolver_ao_inicio(self.banco.buscar_ordem(ordem_id))
        self._atualizar_linha(ordem_id)
        return acao["descricao"]

    # --- leituras ------------------------------------------------------

    def fila(self):
        return list(self._fila)

    def na_bancada(self):
        return _por_id(self.banco.listar_ordens("em_reparo"))

    def acoes(self):
        """Ações que podem ser desfeitas, do topo para a base."""
        return list(self._acoes)

    def resumo(self):
        contagem = {"aguardando": 0, "em_reparo": 0, "concluida": 0}
        for ordem in self.banco.listar_ordens():
            contagem[ordem["status"]] += 1
        return contagem

    def consultar(self, campo="id", decrescente=False, algoritmo="merge"):
        """Busca todas as ordens no banco e ordena na aplicação."""
        if campo not in CAMPOS:
            raise ErroDeNegocio("Campo de ordenação desconhecido.")
        if algoritmo not in ordenacao.ALGORITMOS:
            raise ErroDeNegocio("Algoritmo desconhecido.")
        info = ordenacao.ALGORITMOS[algoritmo]
        chave = CAMPOS[campo][1]

        ordens = self.banco.listar_ordens()
        inicio = time.perf_counter()
        ordenadas, comparacoes = info["funcao"](ordens, chave, decrescente)
        duracao_ms = (time.perf_counter() - inicio) * 1000

        return {
            "ordens": ordenadas,
            "campo": campo,
            "decrescente": decrescente,
            "algoritmo": algoritmo,
            "nome_algoritmo": info["nome"],
            "tempo": info["tempo"],
            "espaco": info["espaco"],
            "total": len(ordenadas),
            "comparacoes": comparacoes,
            "duracao_ms": duracao_ms,
        }

    # --- linha do tempo ------------------------------------------------

    def abrir_linha_do_tempo(self, ordem_id):
        ordem = self._ordem_existente(ordem_id)
        self._linha_ordem_id = ordem["id"]
        self._montar_linha()
        return self.linha_do_tempo()

    def fechar_linha_do_tempo(self):
        self._linha = None
        self._linha_ordem_id = None

    def mover_linha_do_tempo(self, direcao):
        if self._linha is None:
            raise ErroDeNegocio("Nenhuma linha do tempo aberta.")
        if direcao == "anterior":
            self._linha.voltar()
        elif direcao == "proximo":
            self._linha.avancar()
        elif direcao == "inicio":
            self._linha.ir_para_inicio()
        elif direcao == "fim":
            self._linha.ir_para_fim()
        else:
            raise ErroDeNegocio("Direção desconhecida.")
        return self.linha_do_tempo()

    def linha_do_tempo(self):
        if self._linha is None:
            return None
        return {
            "ordem": self.banco.buscar_ordem(self._linha_ordem_id),
            "evento": self._linha.atual(),
            "posicao": self._linha.posicao() + 1,
            "total": len(self._linha),
            "tem_anterior": self._linha.tem_anterior(),
            "tem_proximo": self._linha.tem_proximo(),
        }

    # --- internos ------------------------------------------------------

    def _ordem_existente(self, ordem_id):
        try:
            ordem_id = int(ordem_id)
        except (TypeError, ValueError):
            raise ErroDeNegocio("Número de ordem inválido.")
        ordem = self.banco.buscar_ordem(ordem_id)
        if ordem is None:
            raise ErroDeNegocio("A OS #{} não existe.".format(ordem_id))
        return ordem

    def _registrar(self, tipo, ordem_id, texto_evento, texto_acao):
        """Grava o evento na linha do tempo e a ação que permite desfazê-lo."""
        evento_id = self.banco.inserir_evento(ordem_id, tipo, texto_evento)
        acao_id = self.banco.inserir_acao(tipo, ordem_id, evento_id, texto_acao)
        return self.banco.buscar_acao(acao_id)

    def _montar_linha(self):
        self._linha = ListaDupla()
        for evento in _por_id(self.banco.listar_eventos(self._linha_ordem_id)):
            self._linha.inserir_no_fim(evento)
        self._linha.ir_para_fim()

    def _atualizar_linha(self, ordem_id):
        if self._linha is not None and self._linha_ordem_id == ordem_id:
            self._montar_linha()
