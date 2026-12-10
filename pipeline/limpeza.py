"""Limpeza e validação com pandas.

Princípio da etapa: nada some em silêncio. Toda linha descartada ou ajustada
vira uma linha do relatório de qualidade, com tabela, regra e quantidade.
Linha inválida é rejeitada, não corrigida por chute. Campo opcional faltante,
como vendedor, continua faltante e o indicador trata isso de forma explícita.
"""

from __future__ import annotations

import unicodedata

import pandas as pd

STATUS_VALIDOS = {"concluido", "cancelado", "devolvido"}
MAPA_CANAIS = {
    "ecommerce": "ecommerce",
    "e-commerce": "ecommerce",
    "loja online": "ecommerce",
    "representante": "representante",
    "marketplace": "marketplace",
    "loja_fisica": "loja_fisica",
    "loja fisica": "loja_fisica",
    "": "nao_informado",
}
DESCONTO_MAXIMO = 60.0


class RelatorioQualidade:
    def __init__(self) -> None:
        self.linhas: list[dict] = []

    def registrar(self, tabela: str, regra: str, registros: int) -> None:
        if registros:
            self.linhas.append({"tabela": tabela, "regra": regra, "registros": int(registros)})

    def dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self.linhas, columns=["tabela", "regra", "registros"])


def sem_acento(texto: str) -> str:
    normalizado = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in normalizado if not unicodedata.combining(c))


def normalizar_texto(serie: pd.Series) -> pd.Series:
    return serie.fillna("").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)


def converter_moeda(serie: pd.Series) -> pd.Series:
    """Aceita 1234.56, 1.234,56 e R$ 1.234,56 na mesma coluna."""
    def converter(valor) -> float | None:
        texto = str(valor).strip().replace("R$", "").strip()
        if not texto:
            return None
        if "," in texto:
            texto = texto.replace(".", "").replace(",", ".")
        try:
            return float(texto)
        except ValueError:
            return None

    return serie.map(converter).astype("Float64")


def converter_data(serie: pd.Series) -> pd.Series:
    """Datas ISO e brasileiras na mesma coluna. Data impossível vira NaT."""
    return pd.to_datetime(normalizar_texto(serie), format="mixed", dayfirst=True, errors="coerce")


def _inteiro(serie: pd.Series) -> pd.Series:
    return pd.to_numeric(normalizar_texto(serie), errors="coerce").astype("Int64")


def _rejeitar(df, mascara_valida, relatorio, tabela, regra):
    relatorio.registrar(tabela, regra, int((~mascara_valida).sum()))
    return df[mascara_valida].copy()


def _deduplicar(df, chaves, relatorio, tabela):
    antes = len(df)
    df = df.drop_duplicates(subset=chaves, keep="first").copy()
    relatorio.registrar(tabela, f"duplicado por {', '.join(chaves)}", antes - len(df))
    return df


def limpar(brutos: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    relatorio = RelatorioQualidade()

    clientes = brutos["clientes"].copy()
    clientes["cliente_id"] = _inteiro(clientes["cliente_id"])
    clientes["nome"] = normalizar_texto(clientes["nome"])
    clientes["segmento"] = normalizar_texto(clientes["segmento"]).map(
        lambda v: sem_acento(v).lower())
    clientes["estado"] = normalizar_texto(clientes["estado"]).str.upper()
    clientes["data_cadastro"] = converter_data(clientes["data_cadastro"])
    clientes = _rejeitar(clientes, clientes["cliente_id"].notna() & clientes["data_cadastro"].notna()
                         & (clientes["nome"] != ""), relatorio, "clientes",
                         "id, nome ou data de cadastro inválidos")
    clientes = _deduplicar(clientes, ["cliente_id"], relatorio, "clientes")

    produtos = brutos["produtos"].copy()
    produtos["produto_id"] = _inteiro(produtos["produto_id"])
    produtos["nome"] = normalizar_texto(produtos["nome"])
    produtos["categoria"] = normalizar_texto(produtos["categoria"]).map(
        lambda v: sem_acento(v).lower())
    produtos["preco_lista"] = converter_moeda(produtos["preco_lista"]).astype(float)
    produtos["custo_unitario"] = converter_moeda(produtos["custo_unitario"]).astype(float)
    produtos = _rejeitar(produtos, produtos["produto_id"].notna() & (produtos["preco_lista"] > 0)
                         & (produtos["custo_unitario"] >= 0)
                         & (produtos["custo_unitario"] < produtos["preco_lista"]),
                         relatorio, "produtos", "preço ou custo inválidos")
    produtos = _deduplicar(produtos, ["produto_id"], relatorio, "produtos")

    vendedores = brutos["vendedores"].copy()
    vendedores["vendedor_id"] = _inteiro(vendedores["vendedor_id"])
    vendedores["nome"] = normalizar_texto(vendedores["nome"])
    vendedores["regiao"] = normalizar_texto(vendedores["regiao"]).map(
        lambda v: sem_acento(v).lower())
    vendedores = _rejeitar(vendedores, vendedores["vendedor_id"].notna(),
                           relatorio, "vendedores", "id inválido")
    vendedores = _deduplicar(vendedores, ["vendedor_id"], relatorio, "vendedores")

    pedidos = brutos["pedidos"].copy()
    pedidos["pedido_id"] = _inteiro(pedidos["pedido_id"])
    pedidos["cliente_id"] = _inteiro(pedidos["cliente_id"])
    pedidos["vendedor_id"] = _inteiro(pedidos["vendedor_id"])
    pedidos["data_pedido"] = converter_data(pedidos["data_pedido"])
    pedidos["status"] = normalizar_texto(pedidos["status"]).map(lambda v: sem_acento(v).lower())
    canal_bruto = normalizar_texto(pedidos["canal"]).map(lambda v: sem_acento(v).lower())
    pedidos["canal"] = canal_bruto.map(MAPA_CANAIS)
    pedidos = _rejeitar(pedidos, pedidos["pedido_id"].notna() & pedidos["data_pedido"].notna(),
                        relatorio, "pedidos", "id ou data do pedido inválidos")
    pedidos = _rejeitar(pedidos, pedidos["status"].isin(STATUS_VALIDOS),
                        relatorio, "pedidos", "status fora do domínio")
    pedidos = _rejeitar(pedidos, pedidos["canal"].notna(),
                        relatorio, "pedidos", "canal fora do domínio")
    pedidos = _rejeitar(pedidos, pedidos["cliente_id"].isin(clientes["cliente_id"]),
                        relatorio, "pedidos", "cliente inexistente")
    vendedor_desconhecido = pedidos["vendedor_id"].notna() & ~pedidos["vendedor_id"].isin(
        vendedores["vendedor_id"])
    relatorio.registrar("pedidos", "vendedor desconhecido tratado como faltante",
                        int(vendedor_desconhecido.sum()))
    pedidos.loc[vendedor_desconhecido, "vendedor_id"] = pd.NA
    pedidos = _deduplicar(pedidos, ["pedido_id"], relatorio, "pedidos")
    # Faltantes são contados depois da deduplicação, sobre a base que fica.
    relatorio.registrar("pedidos", "vendedor faltante mantido como nulo",
                        int(pedidos["vendedor_id"].isna().sum()))
    relatorio.registrar("pedidos", "canal faltante classificado como nao_informado",
                        int((pedidos["canal"] == "nao_informado").sum()))

    itens = brutos["itens"].copy()
    itens["pedido_id"] = _inteiro(itens["pedido_id"])
    itens["produto_id"] = _inteiro(itens["produto_id"])
    itens["quantidade"] = _inteiro(itens["quantidade"])
    itens["preco_unitario"] = converter_moeda(itens["preco_unitario"]).astype(float)
    itens["desconto_percentual"] = pd.to_numeric(
        normalizar_texto(itens["desconto_percentual"]).str.replace(",", ".", regex=False),
        errors="coerce")
    # Regra de negócio antes da deduplicação: uma linha ruim com a mesma chave
    # de uma linha boa nunca derruba a linha boa.
    itens = _rejeitar(itens, (itens["quantidade"] > 0) & (itens["preco_unitario"] > 0)
                      & itens["desconto_percentual"].between(0, DESCONTO_MAXIMO),
                      relatorio, "itens", "quantidade, preço ou desconto fora da regra")
    itens = _rejeitar(itens, itens["pedido_id"].isin(pedidos["pedido_id"]),
                      relatorio, "itens", "pedido inexistente")
    itens = _rejeitar(itens, itens["produto_id"].isin(produtos["produto_id"]),
                      relatorio, "itens", "produto inexistente")
    itens = _deduplicar(itens, ["pedido_id", "produto_id"], relatorio, "itens")

    # Pedido sem nenhum item válido não entra na base analítica.
    pedidos = _rejeitar(pedidos, pedidos["pedido_id"].isin(itens["pedido_id"]),
                        relatorio, "pedidos", "pedido sem item válido")

    limpos = {
        "clientes": clientes.sort_values("cliente_id").reset_index(drop=True),
        "produtos": produtos.sort_values("produto_id").reset_index(drop=True),
        "vendedores": vendedores.sort_values("vendedor_id").reset_index(drop=True),
        "pedidos": pedidos.sort_values("pedido_id").reset_index(drop=True),
        "itens": itens.sort_values(["pedido_id", "produto_id"]).reset_index(drop=True),
    }
    return limpos, relatorio.dataframe()
