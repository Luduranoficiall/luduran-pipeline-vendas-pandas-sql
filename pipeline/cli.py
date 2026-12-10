"""Linha de comando da pipeline, de ponta a ponta.

Uso:
    python3 -m pipeline.cli
    python3 -m pipeline.cli --semente 42 --diretorio /tmp/demo
    python3 -m pipeline.cli --sem-gerar

Com --sem-gerar, a pipeline lê os CSV que já estão em dados/brutos em vez de
gerar a demonstração fictícia. É assim que a mesma estrutura roda sobre uma
exportação real com as mesmas colunas.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .banco import criar_banco, executar_consultas
from .dashboard import gerar_dashboard
from .geracao import SEMENTE_PADRAO, gerar_tabelas, ler_brutos, salvar_brutos
from .indicadores import calcular_tudo, conferir_com_sql
from .limpeza import limpar

RAIZ = Path(__file__).resolve().parent.parent


def executar(diretorio: Path = RAIZ, semente: int = SEMENTE_PADRAO,
             gerar: bool = True) -> dict:
    brutos_dir = diretorio / "dados" / "brutos"
    saidas = diretorio / "saidas"
    saidas.mkdir(parents=True, exist_ok=True)

    if gerar:
        salvar_brutos(gerar_tabelas(semente), brutos_dir)
    limpos, qualidade = limpar(ler_brutos(brutos_dir))

    conexao = criar_banco(limpos, diretorio / "dados" / "processados" / "vendas.db")
    try:
        consultas_sql = executar_consultas(conexao)
    finally:
        conexao.close()

    resumo, tabelas = calcular_tudo(limpos)
    conferencia = conferir_com_sql(resumo, consultas_sql.pop("conferencia_geral"))

    qualidade.to_csv(saidas / "qualidade_dados.csv", index=False)
    conferencia.to_csv(saidas / "conferencia_pandas_sql.csv", index=False)
    for nome, df in {**tabelas, **consultas_sql}.items():
        df.to_csv(saidas / f"{nome}.csv", index=False)
    pagina = gerar_dashboard(resumo, tabelas, qualidade, conferencia, saidas / "index.html")

    return {
        "resumo": resumo,
        "linhas_limpas": {nome: len(df) for nome, df in limpos.items()},
        "ocorrencias_qualidade": int(qualidade["registros"].sum()) if len(qualidade) else 0,
        "indicadores_conferidos": int(len(conferencia)),
        "dashboard": str(pagina),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline de vendas com pandas e SQL da Luduranoficiall. "
                    "Dados da demonstração são 100% fictícios.")
    parser.add_argument("--diretorio", type=Path, default=RAIZ,
                        help="pasta do projeto ou da execução (padrão: raiz do projeto)")
    parser.add_argument("--semente", type=int, default=SEMENTE_PADRAO,
                        help="semente dos dados fictícios")
    parser.add_argument("--sem-gerar", action="store_true",
                        help="não gera dados; lê os CSV existentes em dados/brutos")
    argumentos = parser.parse_args()
    resultado = executar(argumentos.diretorio, argumentos.semente,
                         gerar=not argumentos.sem_gerar)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
