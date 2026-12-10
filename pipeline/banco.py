"""Carga no SQLite e execução dos arquivos SQL do projeto."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PASTA_SQL = RAIZ / "sql"

TABELAS = {
    "clientes": "clientes",
    "produtos": "produtos",
    "vendedores": "vendedores",
    "pedidos": "pedidos",
    "itens": "itens_pedido",
}


def _preparar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for coluna in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[coluna]):
            df[coluna] = df[coluna].dt.strftime("%Y-%m-%d")
        elif str(df[coluna].dtype) in ("Int64", "Float64"):
            df[coluna] = df[coluna].astype(object).where(df[coluna].notna(), None)
    return df


def criar_banco(limpos: dict[str, pd.DataFrame], caminho: Path) -> sqlite3.Connection:
    """Recria o banco do zero. A pipeline é reproduzível, não incremental."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if caminho.exists():
        caminho.unlink()
    conexao = sqlite3.connect(caminho)
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.executescript((PASTA_SQL / "schema.sql").read_text(encoding="utf-8"))
    for nome, tabela in TABELAS.items():
        _preparar(limpos[nome]).to_sql(tabela, conexao, if_exists="append", index=False)
    conexao.executescript((PASTA_SQL / "views.sql").read_text(encoding="utf-8"))
    conexao.commit()
    violacoes = conexao.execute("PRAGMA foreign_key_check").fetchall()
    if violacoes:
        raise RuntimeError(f"Chaves estrangeiras violadas após a carga: {violacoes}")
    return conexao


def ler_consultas(caminho: Path | None = None) -> dict[str, str]:
    texto = (caminho or PASTA_SQL / "consultas_analiticas.sql").read_text(encoding="utf-8")
    partes = re.split(r"--\s*consulta:\s*(\w+)\s*\n", texto)
    consultas = {}
    for indice in range(1, len(partes), 2):
        sql = partes[indice + 1].strip().rstrip(";")
        consultas[partes[indice]] = sql
    if not consultas:
        raise RuntimeError("Nenhuma consulta nomeada encontrada no arquivo SQL.")
    return consultas


def executar_consultas(conexao: sqlite3.Connection) -> dict[str, pd.DataFrame]:
    return {nome: pd.read_sql_query(sql, conexao) for nome, sql in ler_consultas().items()}
