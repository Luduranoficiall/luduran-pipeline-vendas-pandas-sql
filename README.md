# Pipeline de Vendas com pandas e SQL

Projeto de portfólio de engenharia de dados da **Luduranoficiall**.

Eu construí esta pipeline para resolver um problema que eu vejo em empresa de verdade: a exportação do sistema de vendas chega suja, cada pessoa calcula a receita de um jeito e o dashboard vira discussão em vez de decisão. Aqui eu mostro o caminho completo e conferido, da exportação bruta até a tabela pronta para dashboard, com pandas e SQL trabalhando juntos e um conferindo o outro.

> **Dados 100% fictícios.** Clientes, vendedores, produtos, pedidos e todos os valores de venda deste projeto foram gerados por código, com semente fixa. Não há dado de cliente real, documento, endereço, telefone ou e-mail em lugar nenhum. Nenhum valor aqui é faturamento real de empresa alguma.

## O que este projeto prova

1. **Limpeza séria com pandas.** Duplicados, datas em dois formatos, status com caixa e acento variados, moeda em formato brasileiro e internacional na mesma coluna, canal escrito de três jeitos, vendedor faltante, pedido de cliente inexistente, item órfão, quantidade zero e desconto fora da regra. Nada some em silêncio: cada ocorrência entra no relatório de qualidade com tabela, regra e quantidade.
2. **Modelagem relacional com SQL de verdade.** Schema em arquivo `.sql` com chaves primárias, chaves estrangeiras, restrições de domínio e índices. As regras da limpeza são repetidas como restrição do banco, então uma carga futura de outra fonte continua sendo recusada quando não faz sentido.
3. **Definição única de indicador.** Receita é pedido concluído, líquida de desconto. Cancelado e devolvido não entram na receita e aparecem nas próprias taxas. A definição mora nas views SQL e no dicionário de indicadores, não na cabeça de quem monta o gráfico.
4. **Conferência cruzada que derruba a pipeline.** Eu recalculo receita, pedidos, ticket médio, margem e itens só com SQL e comparo com o pandas. Se divergir mais de um centavo, a execução para com erro em vez de publicar número errado.
5. **Saída pronta para decisão.** Tabelas agregadas em CSV, consultas analíticas em SQL virando CSV e uma página HTML estática gerada dos próprios dados, sem JavaScript e sem biblioteca de gráfico.

## Resultado da demonstração fictícia

Período fictício de janeiro de 2025 a novembro de 2026, com 520 clientes fictícios cadastrados, 36 produtos, 8 vendedores fictícios e 5.374 itens de pedido válidos após a limpeza.

| Indicador fictício | Valor |
| --- | --- |
| Receita líquida fictícia | R$ 16.614.959,55 |
| Pedidos concluídos | 1.644 de 1.800 válidos |
| Ticket médio | R$ 10.106,42 |
| Margem bruta | 31,08% |
| Itens vendidos | 32.004 |
| Clientes ativos | 459 |
| Recorrência | 75,82% dos clientes ativos com 2 ou mais pedidos |
| Taxa de cancelamento | 5,28% |
| Taxa de devolução | 3,58% |
| Ocorrências de qualidade registradas | 106 |
| Indicadores conferidos entre pandas e SQL | 5, diferença máxima de 0,0031 |

Estes números saem da execução real da pipeline sobre a base fictícia de semente fixa. Rodando de novo, eu chego exatamente aos mesmos números.

## Como rodar

Requer Python 3.11 ou mais novo e uma única dependência, o pandas. O SQLite já vem na biblioteca padrão.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m pipeline.cli
python3 -m unittest discover -s tests -v
```

A execução gera os dados brutos fictícios, limpa, cria o banco em `dados/processados/vendas.db`, calcula os indicadores, confere pandas contra SQL e escreve tudo em `saidas/`, incluindo `saidas/index.html`, que abre direto no navegador.

Para rodar sobre uma exportação real com as mesmas colunas, eu coloco os cinco CSV em `dados/brutos/` e uso `python3 -m pipeline.cli --sem-gerar`. O passo a passo completo está em [docs/instalacao-e-uso.md](docs/instalacao-e-uso.md).

## Estrutura

```text
pipeline/
  geracao.py      dados fictícios determinísticos, com sujeira controlada
  limpeza.py      normalização, validação, rejeição e relatório de qualidade
  banco.py        carga no SQLite e execução dos arquivos SQL
  indicadores.py  junções, indicadores em pandas e conferência cruzada
  dashboard.py    página HTML estática gerada das tabelas
  cli.py          linha de comando de ponta a ponta
sql/
  schema.sql              tabelas, chaves, restrições e índices
  views.sql               definição única de receita e views analíticas
  consultas_analiticas.sql conferência, canais, clientes, cancelamentos
tests/
  test_pipeline.py  9 testes com valores calculados à mão
docs/
  arquitetura.md
  dicionario-de-indicadores.md
  instalacao-e-uso.md
dados/brutos/   cinco CSV de entrada da demonstração fictícia
saidas/         tabelas agregadas, qualidade, conferência e dashboard
```

## Saídas geradas

`resumo_geral.csv`, `evolucao_mensal.csv`, `canais.csv`, `produtos.csv`, `categorias.csv`, `vendedores.csv`, `segmentos.csv` e `recorrencia.csv` vêm do pandas. `receita_por_canal_sql.csv`, `top_clientes_sql.csv`, `cancelamentos_por_mes_sql.csv` e `produtos_sem_venda_sql.csv` vêm direto das consultas SQL. `qualidade_dados.csv` registra tudo que a limpeza rejeitou ou tratou, e `conferencia_pandas_sql.csv` mostra os dois caminhos lado a lado.

## Decisões e limites, sem maquiagem

Eu rejeito linha inválida em vez de corrigir por chute, e registro a rejeição. Vendedor faltante continua nulo e aparece como recorte próprio no indicador, porque inventar vendedor distorce comissão. A pipeline é reproduzível e recria o banco do zero a cada execução: para o volume desta demonstração isso é o certo, e carga incremental com histórico de alteração é outro projeto, com outra necessidade. O SQLite foi escolhido porque o projeto precisa rodar em qualquer máquina sem servidor; o SQL escrito aqui é portável para PostgreSQL com ajustes pequenos de tipo e função de data. Os limites completos estão em [docs/arquitetura.md](docs/arquitetura.md).

## Contato

Eu adapto esta estrutura para a exportação real da sua empresa, com as suas regras de negócio e o dashboard que a sua gestão precisa. Fale comigo direto no WhatsApp em https://wa.me/5512996262600 e me conte como os seus dados chegam hoje.

## Valor para contratar

Eu implanto esta pipeline de vendas na operação do cliente a partir de R$ 2.497. O escopo inicial cobre a exportação de vendas combinada, limpeza com relatório de qualidade, modelagem SQL, definição única dos indicadores, conferência cruzada entre pandas e SQL e tabelas prontas para dashboard. Mais fontes, API, ERP, carga incremental, agendamento em servidor, PostgreSQL em produção ou regras fiscais sobem o valor conforme o escopo. Contrato PJ, sigilo, LGPD e Nota Fiscal pelo CNPJ MEI 65.222.435/0001-26.
