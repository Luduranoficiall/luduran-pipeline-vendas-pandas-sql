"""Página HTML estática gerada a partir das tabelas da pipeline.

Sem biblioteca de gráfico e sem JavaScript: barras são divs proporcionais e
o arquivo abre direto no navegador, inclusive fora da internet.
"""

from __future__ import annotations

import html
from pathlib import Path

import pandas as pd

WHATSAPP = "https://wa.me/5512996262600"
ROTULOS_CANAL = {
    "ecommerce": "E-commerce", "representante": "Representante",
    "marketplace": "Marketplace", "loja_fisica": "Loja física",
    "nao_informado": "Não informado",
    "informatica": "Informática", "mobilia": "Mobília",
    "papelaria": "Papelaria", "embalagens": "Embalagens",
    "limpeza": "Limpeza", "equipamentos": "Equipamentos",
}


def reais(valor: float) -> str:
    texto = f"{float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def numero(valor: float) -> str:
    return f"{int(valor):,}".replace(",", ".")


def percentual(valor: float) -> str:
    return f"{float(valor):.2f}%".replace(".", ",")


def _barras(df: pd.DataFrame, rotulo: str, valor: str, formato=reais) -> str:
    maximo = float(df[valor].max()) or 1.0
    linhas = []
    for _, linha in df.iterrows():
        largura = max(1.0, 100 * float(linha[valor]) / maximo)
        nome = ROTULOS_CANAL.get(str(linha[rotulo]), str(linha[rotulo]).replace("_", " ").title())
        linhas.append(
            f'<div class="barra"><span class="rotulo">{html.escape(nome)}</span>'
            f'<span class="trilho"><span class="preenchimento" style="width:{largura:.1f}%"></span></span>'
            f'<span class="valor">{formato(linha[valor])}</span></div>')
    return "\n".join(linhas)


def _tabela(df: pd.DataFrame, colunas: list[tuple[str, str, object]]) -> str:
    cabecalho = "".join(f"<th>{titulo}</th>" for _, titulo, _ in colunas)
    corpo = []
    for _, linha in df.iterrows():
        celulas = []
        for campo, _, formato in colunas:
            valor = linha[campo]
            celulas.append(f"<td>{html.escape(str(formato(valor)))}</td>")
        corpo.append(f"<tr>{''.join(celulas)}</tr>")
    return f"<table><thead><tr>{cabecalho}</tr></thead><tbody>{''.join(corpo)}</tbody></table>"


def gerar_dashboard(resumo: dict, tabelas: dict[str, pd.DataFrame],
                    qualidade: pd.DataFrame, conferencia: pd.DataFrame,
                    destino: Path) -> Path:
    mensal = tabelas["evolucao_mensal"]
    periodo = f"{mensal['mes'].iloc[0]} a {mensal['mes'].iloc[-1]}"
    cartoes = [
        ("Receita líquida fictícia", reais(resumo["receita_liquida"])),
        ("Pedidos concluídos", numero(resumo["pedidos_concluidos"])),
        ("Ticket médio", reais(resumo["ticket_medio"])),
        ("Margem bruta", percentual(resumo["margem_percentual"])),
        ("Clientes ativos", numero(resumo["clientes_ativos"])),
        ("Recorrência", percentual(resumo["recorrencia_percentual"])),
        ("Cancelamento", percentual(resumo["taxa_cancelamento_percentual"])),
        ("Devolução", percentual(resumo["taxa_devolucao_percentual"])),
    ]
    html_cartoes = "".join(
        f'<div class="cartao"><small>{titulo}</small><strong>{valor}</strong></div>'
        for titulo, valor in cartoes)
    rejeitados = int(qualidade["registros"].sum()) if len(qualidade) else 0

    pagina = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pipeline de Vendas com pandas e SQL | Luduranoficiall</title>
<style>
  :root {{ color-scheme: dark; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
         background: #0b0e14; color: #e8ecf3; line-height: 1.55; }}
  main {{ max-width: 1080px; margin: 0 auto; padding: 32px 20px 64px; }}
  h1 {{ font-size: 1.9rem; margin: 0 0 8px; }}
  h2 {{ font-size: 1.2rem; margin: 40px 0 14px; color: #f0c35c; }}
  p {{ color: #b9c2d4; max-width: 72ch; }}
  .aviso {{ border: 1px solid #f0c35c; border-radius: 10px; padding: 12px 16px;
            background: #1a1608; color: #f3d998; }}
  .cartoes {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
              gap: 12px; margin-top: 24px; }}
  .cartao {{ background: #141926; border: 1px solid #242d42; border-radius: 12px; padding: 16px; }}
  .cartao small {{ display: block; color: #93a0b8; margin-bottom: 6px; }}
  .cartao strong {{ font-size: 1.35rem; }}
  .barra {{ display: grid; grid-template-columns: 170px 1fr 140px; gap: 12px;
            align-items: center; margin: 7px 0; font-size: .92rem; }}
  .trilho {{ background: #1c2334; border-radius: 6px; height: 16px; overflow: hidden; }}
  .preenchimento {{ display: block; height: 100%; background: linear-gradient(90deg, #b98a1e, #f0c35c); }}
  .valor {{ text-align: right; color: #cfd7e6; }}
  table {{ width: 100%; border-collapse: collapse; font-size: .92rem; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #242d42; }}
  th {{ color: #93a0b8; font-weight: 600; }}
  .rolagem {{ overflow-x: auto; }}
  .botao {{ display: inline-block; margin-top: 20px; background: #1faa55; color: #ffffff;
            text-decoration: none; font-weight: 700; padding: 14px 22px; border-radius: 10px; }}
  footer {{ margin-top: 48px; color: #7f8ba3; font-size: .9rem; }}
  @media (max-width: 640px) {{ .barra {{ grid-template-columns: 110px 1fr 105px; }} }}
</style>
</head>
<body>
<main>
  <h1>Pipeline de Vendas com pandas e SQL</h1>
  <p>Eu construí esta pipeline para mostrar, com código aberto e número conferido, como eu
  transformo exportação suja de vendas em base analítica confiável: limpeza com pandas, modelo
  relacional em SQLite com SQL de verdade, indicadores de negócio e conferência cruzada entre
  os dois caminhos antes de qualquer número virar dashboard.</p>
  <p class="aviso"><strong>Demonstração com dados 100% fictícios.</strong> Clientes, vendedores,
  produtos e todos os valores de venda desta página foram gerados por código, com semente fixa.
  Nenhum número aqui é faturamento real de empresa alguma. Período fictício: {periodo}.</p>

  <div class="cartoes">{html_cartoes}</div>

  <h2>Receita líquida fictícia por mês</h2>
  {_barras(mensal, "mes", "receita_liquida")}

  <h2>Receita por canal</h2>
  {_barras(tabelas["canais"], "canal", "receita_liquida")}

  <h2>Receita por categoria</h2>
  {_barras(tabelas["categorias"], "categoria", "receita_liquida")}

  <h2>Dez produtos de maior receita fictícia</h2>
  <div class="rolagem">{_tabela(tabelas["produtos"].head(10), [
      ("produto", "Produto", str), ("categoria", "Categoria", str),
      ("pedidos", "Pedidos", numero), ("itens_vendidos", "Itens", numero),
      ("receita_liquida", "Receita líquida", reais),
      ("margem_percentual", "Margem", percentual)])}</div>

  <h2>Recorrência de clientes</h2>
  <div class="rolagem">{_tabela(tabelas["recorrencia"], [
      ("faixa", "Faixa", str), ("clientes", "Clientes", numero),
      ("receita_liquida", "Receita líquida", reais),
      ("participacao_receita_percentual", "Participação", percentual)])}</div>

  <h2>Qualidade e conferência</h2>
  <p>A limpeza registrou {numero(rejeitados)} ocorrências entre duplicados removidos, linhas
  inválidas rejeitadas e campos faltantes tratados, cada uma com tabela e regra no arquivo
  qualidade_dados.csv. Depois da carga, eu recalculo receita, pedidos, ticket médio, margem e
  itens só com SQL e comparo com o pandas: {len(conferencia)} indicadores conferidos, diferença
  máxima de {float(conferencia["diferenca_absoluta"].max()):.4f}. Se divergir, a pipeline para
  com erro em vez de publicar número errado.</p>

  <h2>Quer isso nos dados da sua empresa?</h2>
  <p>Eu adapto esta estrutura para a sua exportação real, com as suas regras de negócio e o
  dashboard que a sua gestão precisa. Fale comigo direto no WhatsApp, em um toque:</p>
  <a class="botao" href="{WHATSAPP}">Chamar a Luduranoficiall no WhatsApp</a>

  <footer>Luduranoficiall. Página estática gerada pela própria pipeline, sem JavaScript e sem
  biblioteca de gráfico. Dados e valores 100% fictícios de demonstração.</footer>
</main>
</body>
</html>
"""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(pagina, encoding="utf-8")
    return destino
