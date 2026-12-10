-- Consultas analíticas executadas pela pipeline.
-- Cada consulta começa com o marcador "consulta: nome" e vira um CSV em saidas/.

-- consulta: conferencia_geral
SELECT
    SUM(receita_liquida) AS receita_liquida,
    COUNT(DISTINCT pedido_id) AS pedidos_concluidos,
    SUM(receita_liquida) / COUNT(DISTINCT pedido_id) AS ticket_medio,
    SUM(margem_bruta) / SUM(receita_liquida) AS margem_percentual,
    SUM(quantidade) AS itens_vendidos
FROM vw_itens_vendas;

-- consulta: receita_por_canal_sql
SELECT
    canal,
    COUNT(DISTINCT pedido_id) AS pedidos,
    ROUND(SUM(receita_liquida), 2) AS receita_liquida,
    ROUND(SUM(receita_liquida) / COUNT(DISTINCT pedido_id), 2) AS ticket_medio,
    ROUND(100.0 * SUM(receita_liquida) / (SELECT SUM(receita_liquida) FROM vw_itens_vendas), 2)
        AS participacao_percentual
FROM vw_itens_vendas
GROUP BY canal
ORDER BY receita_liquida DESC;

-- consulta: top_clientes_sql
SELECT
    c.cliente_id,
    c.nome,
    c.segmento,
    COUNT(DISTINCT v.pedido_id) AS pedidos,
    ROUND(SUM(v.receita_liquida), 2) AS receita_liquida,
    MIN(v.data_pedido) AS primeira_compra,
    MAX(v.data_pedido) AS ultima_compra
FROM vw_itens_vendas v
JOIN clientes c ON c.cliente_id = v.cliente_id
GROUP BY c.cliente_id, c.nome, c.segmento
ORDER BY receita_liquida DESC
LIMIT 20;

-- consulta: cancelamentos_por_mes_sql
SELECT
    substr(data_pedido, 1, 7) AS mes,
    COUNT(*) AS pedidos,
    SUM(status = 'cancelado') AS cancelados,
    SUM(status = 'devolvido') AS devolvidos,
    ROUND(100.0 * SUM(status = 'cancelado') / COUNT(*), 2) AS taxa_cancelamento_percentual
FROM pedidos
GROUP BY mes
ORDER BY mes;

-- consulta: produtos_sem_venda_sql
SELECT pr.produto_id, pr.nome, pr.categoria
FROM produtos pr
LEFT JOIN vw_itens_vendas v ON v.produto_id = pr.produto_id
WHERE v.produto_id IS NULL
ORDER BY pr.produto_id;
