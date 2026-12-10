"""Indicadores de negócio com pandas e conferência cruzada com o SQL.

Definições únicas, as mesmas das views em sql/views.sql:
receita é pedido concluído, líquida de desconto. Cancelado e devolvido não
entram na receita e aparecem nas próprias taxas. Ticket médio é receita por
pedido concluído. Margem bruta é receita menos custo do produto, sobre a
receita. O dicionário completo está em docs/dicionario-de-indicadores.md.
"""

from __future__ import annotations

import pandas as pd

TOLERANCIA = 0.01


def base_analitica(limpos: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Itens de pedidos concluídos já juntados com pedido, produto e cliente."""
    pedidos = limpos["pedidos"][limpos["pedidos"]["status"] == "concluido"]
    base = (
        limpos["itens"]
        .merge(pedidos, on="pedido_id", how="inner", validate="many_to_one")
        .merge(limpos["produtos"].add_suffix("_produto").rename(
            columns={"produto_id_produto": "produto_id"}),
            on="produto_id", how="inner", validate="many_to_one")
        .merge(limpos["clientes"][["cliente_id", "segmento", "estado"]],
               on="cliente_id", how="inner", validate="many_to_one")
    )
    base["mes"] = base["data_pedido"].dt.strftime("%Y-%m")
    base["receita_bruta"] = base["quantidade"].astype(float) * base["preco_unitario"]
    base["receita_liquida"] = base["receita_bruta"] * (1 - base["desconto_percentual"] / 100.0)
    base["custo_total"] = base["quantidade"].astype(float) * base["custo_unitario_produto"]
    base["margem_bruta"] = base["receita_liquida"] - base["custo_total"]
    return base


def _agrupar(base: pd.DataFrame, chaves: list[str]) -> pd.DataFrame:
    grupo = base.groupby(chaves, dropna=False).agg(
        pedidos=("pedido_id", "nunique"),
        receita_liquida=("receita_liquida", "sum"),
        margem_bruta=("margem_bruta", "sum"),
        itens_vendidos=("quantidade", "sum"),
    ).reset_index()
    grupo["ticket_medio"] = grupo["receita_liquida"] / grupo["pedidos"]
    grupo["margem_percentual"] = 100 * grupo["margem_bruta"] / grupo["receita_liquida"]
    grupo["participacao_percentual"] = 100 * grupo["receita_liquida"] / grupo["receita_liquida"].sum()
    numericas = grupo.select_dtypes("number").columns
    grupo[numericas] = grupo[numericas].round(2)
    return grupo


def resumo_geral(limpos: dict[str, pd.DataFrame], base: pd.DataFrame) -> dict[str, float]:
    pedidos = limpos["pedidos"]
    total = len(pedidos)
    concluidos = int((pedidos["status"] == "concluido").sum())
    cancelados = int((pedidos["status"] == "cancelado").sum())
    devolvidos = int((pedidos["status"] == "devolvido").sum())
    receita = float(base["receita_liquida"].sum())
    pedidos_por_cliente = base.groupby("cliente_id")["pedido_id"].nunique()
    return {
        "receita_liquida": round(receita, 2),
        "receita_bruta": round(float(base["receita_bruta"].sum()), 2),
        "descontos_concedidos": round(float(base["receita_bruta"].sum() - receita), 2),
        "pedidos_concluidos": concluidos,
        "pedidos_totais_validos": total,
        "ticket_medio": round(receita / concluidos, 2),
        "margem_bruta": round(float(base["margem_bruta"].sum()), 2),
        "margem_percentual": round(100 * float(base["margem_bruta"].sum()) / receita, 2),
        "itens_vendidos": int(base["quantidade"].sum()),
        "clientes_ativos": int(base["cliente_id"].nunique()),
        "clientes_recorrentes": int((pedidos_por_cliente >= 2).sum()),
        "recorrencia_percentual": round(100 * float((pedidos_por_cliente >= 2).mean()), 2),
        "pedidos_por_cliente_ativo": round(concluidos / base["cliente_id"].nunique(), 2),
        "taxa_cancelamento_percentual": round(100 * cancelados / total, 2),
        "taxa_devolucao_percentual": round(100 * devolvidos / (concluidos + devolvidos), 2),
        "pedidos_cancelados": cancelados,
        "pedidos_devolvidos": devolvidos,
    }


def evolucao_mensal(limpos: dict[str, pd.DataFrame], base: pd.DataFrame) -> pd.DataFrame:
    mensal = _agrupar(base, ["mes"]).sort_values("mes")
    pedidos = limpos["pedidos"].copy()
    pedidos["mes"] = pedidos["data_pedido"].dt.strftime("%Y-%m")
    status = pedidos.groupby("mes")["status"].value_counts().unstack(fill_value=0)
    for coluna in ("cancelado", "devolvido"):
        if coluna not in status:
            status[coluna] = 0
    mensal = mensal.merge(status[["cancelado", "devolvido"]].reset_index(), on="mes", how="left")
    mensal["variacao_receita_percentual"] = (
        100 * mensal["receita_liquida"].pct_change()).round(2)
    mensal["receita_acumulada"] = mensal["receita_liquida"].cumsum().round(2)
    return mensal.reset_index(drop=True)


def recorrencia(base: pd.DataFrame) -> pd.DataFrame:
    por_cliente = base.groupby("cliente_id").agg(
        pedidos=("pedido_id", "nunique"),
        receita_liquida=("receita_liquida", "sum"),
        primeira_compra=("data_pedido", "min"),
        ultima_compra=("data_pedido", "max"),
    ).reset_index()
    faixas = pd.cut(por_cliente["pedidos"], bins=[0, 1, 3, 6, 10**9],
                    labels=["1 pedido", "2 a 3 pedidos", "4 a 6 pedidos", "7 ou mais pedidos"])
    tabela = por_cliente.groupby(faixas, observed=True).agg(
        clientes=("cliente_id", "nunique"),
        receita_liquida=("receita_liquida", "sum"),
    ).reset_index().rename(columns={"pedidos": "faixa"})
    tabela["participacao_receita_percentual"] = (
        100 * tabela["receita_liquida"] / tabela["receita_liquida"].sum()).round(2)
    tabela["receita_liquida"] = tabela["receita_liquida"].round(2)
    return tabela


def calcular_tudo(limpos: dict[str, pd.DataFrame]) -> tuple[dict, dict[str, pd.DataFrame]]:
    base = base_analitica(limpos)
    if base.empty:
        raise RuntimeError("Base analítica vazia: nenhum pedido concluído válido.")
    resumo = resumo_geral(limpos, base)

    produtos = _agrupar(base, ["produto_id", "nome_produto", "categoria_produto"]).rename(
        columns={"nome_produto": "produto", "categoria_produto": "categoria"})
    vendedores_base = base.merge(limpos["vendedores"][["vendedor_id", "nome"]].rename(
        columns={"nome": "vendedor"}), on="vendedor_id", how="left", validate="many_to_one")
    vendedores_base["vendedor"] = vendedores_base["vendedor"].fillna("Sem vendedor informado")

    tabelas = {
        "resumo_geral": pd.DataFrame(
            [{"indicador": k, "valor": v} for k, v in resumo.items()]),
        "evolucao_mensal": evolucao_mensal(limpos, base),
        "canais": _agrupar(base, ["canal"]).sort_values("receita_liquida", ascending=False),
        "produtos": produtos.sort_values("receita_liquida", ascending=False),
        "categorias": _agrupar(base, ["categoria_produto"]).rename(
            columns={"categoria_produto": "categoria"}).sort_values(
            "receita_liquida", ascending=False),
        "vendedores": _agrupar(vendedores_base, ["vendedor"]).sort_values(
            "receita_liquida", ascending=False),
        "segmentos": _agrupar(base, ["segmento"]).sort_values(
            "receita_liquida", ascending=False),
        "recorrencia": recorrencia(base),
    }
    return resumo, {nome: df.reset_index(drop=True) for nome, df in tabelas.items()}


def conferir_com_sql(resumo: dict, conferencia_sql: pd.DataFrame) -> pd.DataFrame:
    """Compara pandas e SQL e derruba a pipeline se os números divergirem."""
    sql = conferencia_sql.iloc[0]
    comparacoes = [
        ("receita_liquida", resumo["receita_liquida"], float(sql["receita_liquida"])),
        ("pedidos_concluidos", resumo["pedidos_concluidos"], float(sql["pedidos_concluidos"])),
        ("ticket_medio", resumo["ticket_medio"], float(sql["ticket_medio"])),
        ("margem_percentual", resumo["margem_percentual"], 100 * float(sql["margem_percentual"])),
        ("itens_vendidos", resumo["itens_vendidos"], float(sql["itens_vendidos"])),
    ]
    linhas = []
    for nome, pandas_valor, sql_valor in comparacoes:
        diferenca = abs(float(pandas_valor) - sql_valor)
        linhas.append({
            "indicador": nome,
            "pandas": round(float(pandas_valor), 2),
            "sql": round(sql_valor, 2),
            "diferenca_absoluta": round(diferenca, 4),
            "confere": diferenca <= TOLERANCIA,
        })
    tabela = pd.DataFrame(linhas)
    if not tabela["confere"].all():
        divergentes = tabela[~tabela["confere"]]["indicador"].tolist()
        raise RuntimeError(f"Pandas e SQL divergem em: {', '.join(divergentes)}")
    return tabela
