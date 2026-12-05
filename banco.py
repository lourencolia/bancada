"""Acesso ao banco SQLite.

Nenhuma consulta daqui pede ordenação ao banco: as linhas voltam na ordem
que o SQLite quiser e quem ordena é a aplicação (ordenacao.py).

Os métodos de escrita não confirmam a transação. Quem chama usa
`with banco.transacao():` para que uma operação inteira seja gravada ou
desfeita de uma vez.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

ESQUEMA = Path(__file__).with_name("schema.sql")


def agora():
    return datetime.now().isoformat(timespec="seconds")


class Banco:
    def __init__(self, caminho="bancada.db"):
        self._conexao = sqlite3.connect(str(caminho))
        self._conexao.row_factory = sqlite3.Row
        self._conexao.execute("PRAGMA foreign_keys = ON")
        self._conexao.executescript(ESQUEMA.read_text(encoding="utf-8"))
        self._conexao.commit()

    def transacao(self):
        """Confirma ao sair do bloco ou desfaz tudo se houver erro."""
        return self._conexao

    def fechar(self):
        self._conexao.close()

    def _linhas(self, sql, parametros=()):
        return [dict(linha) for linha in self._conexao.execute(sql, parametros)]

    # --- ordens ---------------------------------------------------------

    def inserir_ordem(self, cliente, aparelho, defeito, valor_centavos):
        cursor = self._conexao.execute(
            "INSERT INTO ordens (cliente, aparelho, defeito, valor_centavos, criado_em)"
            " VALUES (?, ?, ?, ?, ?)",
            (cliente, aparelho, defeito, valor_centavos, agora()),
        )
        return cursor.lastrowid

    def buscar_ordem(self, ordem_id):
        linhas = self._linhas("SELECT * FROM ordens WHERE id = ?", (ordem_id,))
        return linhas[0] if linhas else None

    def listar_ordens(self, status=None):
        if status is None:
            return self._linhas("SELECT * FROM ordens")
        return self._linhas("SELECT * FROM ordens WHERE status = ?", (status,))

    def atualizar_status(self, ordem_id, status):
        self._conexao.execute(
            "UPDATE ordens SET status = ? WHERE id = ?", (status, ordem_id)
        )

    def excluir_ordem(self, ordem_id):
        self._conexao.execute("DELETE FROM ordens WHERE id = ?", (ordem_id,))

    # --- eventos (linha do tempo) --------------------------------------

    def inserir_evento(self, ordem_id, tipo, descricao):
        cursor = self._conexao.execute(
            "INSERT INTO eventos (ordem_id, tipo, descricao, criado_em)"
            " VALUES (?, ?, ?, ?)",
            (ordem_id, tipo, descricao, agora()),
        )
        return cursor.lastrowid

    def listar_eventos(self, ordem_id):
        return self._linhas("SELECT * FROM eventos WHERE ordem_id = ?", (ordem_id,))

    def excluir_evento(self, evento_id):
        self._conexao.execute("DELETE FROM eventos WHERE id = ?", (evento_id,))

    # --- ações (pilha de desfazer) -------------------------------------

    def inserir_acao(self, tipo, ordem_id, evento_id, descricao):
        cursor = self._conexao.execute(
            "INSERT INTO acoes (tipo, ordem_id, evento_id, descricao, criado_em)"
            " VALUES (?, ?, ?, ?, ?)",
            (tipo, ordem_id, evento_id, descricao, agora()),
        )
        return cursor.lastrowid

    def buscar_acao(self, acao_id):
        linhas = self._linhas("SELECT * FROM acoes WHERE id = ?", (acao_id,))
        return linhas[0] if linhas else None

    def listar_acoes(self):
        return self._linhas("SELECT * FROM acoes")

    def excluir_acao(self, acao_id):
        self._conexao.execute("DELETE FROM acoes WHERE id = ?", (acao_id,))
