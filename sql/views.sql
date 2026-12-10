-- Views analíticas. A definição de receita mora aqui, em um lugar só:
-- receita é pedido concluído, líquida de desconto, sem cancelado e sem
-- devolvido. O pandas usa a mesma definição e a conferência cruzada prova
-- que os dois caminhos chegam ao mesmo número.

CREATE VIEW vw_itens_vendas AS
SELECT
    p.pedido_id,
    p.cliente_id,
    p.vendedor_id,
    p.canal,
    p.data_pedido,
    substr(p.data_pedido, 1, 7) AS mes,
    i.produto_id,
    pr.nome AS produto,
    pr.categoria,
    i.quantidade,
    i.quantidade * i.preco_unitario AS receita_bruta,
    i.quantidade * i.preco_unitario * (1 - i.desconto_percentual / 100.0) AS receita_liquida,
    i.quantidade * pr.custo_unitario AS custo_total,
    i.quantidade * i.preco_unitario * (1 - i.desconto_percentual / 100.0)
        - i.quantidade * pr.custo_unitario AS margem_bruta
FROM pedidos p
JOIN itens_pedido i ON i.pedido_id = p.pedido_id
JOIN produtos pr ON pr.produto_id = i.produto_id
WHERE p.status = 'concluido';

CREATE VIEW vw_pedidos_concluidos AS
SELECT
    pedido_id,
    cliente_id,
    vendedor_id,
    canal,
    data_pedido,
    mes,
    SUM(receita_liquida) AS receita_liquida,
    SUM(margem_bruta) AS margem_bruta,
    SUM(quantidade) AS itens
FROM vw_itens_vendas
GROUP BY pedido_id, cliente_id, vendedor_id, canal, data_pedido, mes;

CREATE VIEW vw_resumo_mensal AS
SELECT
    mes,
    COUNT(DISTINCT pedido_id) AS pedidos_concluidos,
    SUM(receita_liquida) AS receita_liquida,
    SUM(receita_liquida) / COUNT(DISTINCT pedido_id) AS ticket_medio,
    SUM(margem_bruta) / SUM(receita_liquida) AS margem_percentual
FROM vw_itens_vendas
GROUP BY mes;
