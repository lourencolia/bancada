-- Esquema do banco SQLite. É aplicado automaticamente na primeira execução.

CREATE TABLE IF NOT EXISTS ordens (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente        TEXT    NOT NULL,
    aparelho       TEXT    NOT NULL,
    defeito        TEXT    NOT NULL,
    valor_centavos INTEGER NOT NULL CHECK (valor_centavos >= 0),
    status         TEXT    NOT NULL DEFAULT 'aguardando'
                   CHECK (status IN ('aguardando', 'em_reparo', 'concluida')),
    criado_em      TEXT    NOT NULL
);

-- Linha do tempo de cada ordem.
CREATE TABLE IF NOT EXISTS eventos (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ordem_id  INTEGER NOT NULL REFERENCES ordens (id) ON DELETE CASCADE,
    tipo      TEXT    NOT NULL,
    descricao TEXT    NOT NULL,
    criado_em TEXT    NOT NULL
);

-- Ações que ainda podem ser desfeitas (a pilha, persistida).
CREATE TABLE IF NOT EXISTS acoes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo      TEXT    NOT NULL,
    ordem_id  INTEGER NOT NULL,
    evento_id INTEGER,
    descricao TEXT    NOT NULL,
    criado_em TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ordens_status ON ordens (status);
CREATE INDEX IF NOT EXISTS idx_eventos_ordem ON eventos (ordem_id);
