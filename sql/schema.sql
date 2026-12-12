-- Modelo de dados do contas a pagar.
-- Dinheiro é guardado em centavos (INTEGER) para não ter erro de arredondamento.

CREATE TABLE centros_custo (
    id    INTEGER PRIMARY KEY,
    nome  TEXT NOT NULL UNIQUE
);

CREATE TABLE fornecedores (
    id               INTEGER PRIMARY KEY,
    nome             TEXT NOT NULL UNIQUE,
    categoria        TEXT NOT NULL,
    prazo_dias       INTEGER NOT NULL,
    forma_pagamento  TEXT NOT NULL CHECK (forma_pagamento IN ('PIX', 'TED', 'Boleto'))
);

-- Título = uma conta a pagar (uma nota ou fatura de fornecedor)
CREATE TABLE titulos (
    id               INTEGER PRIMARY KEY,
    fornecedor_id    INTEGER NOT NULL REFERENCES fornecedores (id),
    centro_custo_id  INTEGER NOT NULL REFERENCES centros_custo (id),
    competencia      TEXT NOT NULL,              -- mês a que a despesa pertence (AAAA-MM)
    emissao          TEXT NOT NULL,              -- datas no formato ISO (AAAA-MM-DD)
    vencimento       TEXT NOT NULL,
    valor_centavos   INTEGER NOT NULL CHECK (valor_centavos > 0),
    CHECK (vencimento >= emissao)
);

CREATE TABLE pagamentos (
    id                   INTEGER PRIMARY KEY,
    titulo_id            INTEGER NOT NULL REFERENCES titulos (id),
    data_pagamento       TEXT NOT NULL,
    valor_pago_centavos  INTEGER NOT NULL CHECK (valor_pago_centavos > 0),
    forma                TEXT NOT NULL
);

-- Extrato do banco: débito negativo, crédito positivo
CREATE TABLE extrato (
    id              INTEGER PRIMARY KEY,
    data            TEXT NOT NULL,
    historico       TEXT NOT NULL,
    valor_centavos  INTEGER NOT NULL
);

CREATE INDEX ix_titulos_fornecedor ON titulos (fornecedor_id);
CREATE INDEX ix_pagamentos_titulo  ON pagamentos (titulo_id);
CREATE INDEX ix_extrato_valor      ON extrato (valor_centavos, data);
