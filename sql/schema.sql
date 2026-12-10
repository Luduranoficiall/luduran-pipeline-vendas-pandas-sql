-- Modelo relacional da pipeline de vendas da Luduranoficiall.
-- Dados 100% fictícios de demonstração. As regras que a limpeza já aplicou
-- no pandas são repetidas aqui como restrição do banco: se um dia a carga
-- vier de outra fonte, o banco continua recusando o que não faz sentido.

PRAGMA foreign_keys = ON;

CREATE TABLE clientes (
    cliente_id    INTEGER PRIMARY KEY,
    nome          TEXT NOT NULL,
    segmento      TEXT NOT NULL,
    estado        TEXT NOT NULL CHECK (length(estado) = 2),
    data_cadastro TEXT NOT NULL
);

CREATE TABLE produtos (
    produto_id     INTEGER PRIMARY KEY,
    nome           TEXT NOT NULL,
    categoria      TEXT NOT NULL,
    preco_lista    REAL NOT NULL CHECK (preco_lista > 0),
    custo_unitario REAL NOT NULL CHECK (custo_unitario >= 0 AND custo_unitario < preco_lista)
);

CREATE TABLE vendedores (
    vendedor_id INTEGER PRIMARY KEY,
    nome        TEXT NOT NULL,
    regiao      TEXT NOT NULL
);

CREATE TABLE pedidos (
    pedido_id   INTEGER PRIMARY KEY,
    cliente_id  INTEGER NOT NULL REFERENCES clientes (cliente_id),
    vendedor_id INTEGER REFERENCES vendedores (vendedor_id),
    canal       TEXT NOT NULL CHECK (canal IN
                    ('ecommerce', 'representante', 'marketplace', 'loja_fisica', 'nao_informado')),
    data_pedido TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('concluido', 'cancelado', 'devolvido'))
);

CREATE TABLE itens_pedido (
    pedido_id           INTEGER NOT NULL REFERENCES pedidos (pedido_id),
    produto_id          INTEGER NOT NULL REFERENCES produtos (produto_id),
    quantidade          INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario      REAL NOT NULL CHECK (preco_unitario > 0),
    desconto_percentual REAL NOT NULL CHECK (desconto_percentual BETWEEN 0 AND 60),
    PRIMARY KEY (pedido_id, produto_id)
);

CREATE INDEX idx_pedidos_data ON pedidos (data_pedido);
CREATE INDEX idx_pedidos_status_data ON pedidos (status, data_pedido);
CREATE INDEX idx_pedidos_cliente ON pedidos (cliente_id);
CREATE INDEX idx_pedidos_vendedor ON pedidos (vendedor_id);
CREATE INDEX idx_itens_produto ON itens_pedido (produto_id);
