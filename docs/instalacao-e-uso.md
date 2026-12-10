# Instalação e uso

## Requisitos

Python 3.11 ou mais novo. A única dependência externa é o pandas, declarada em `requirements.txt`. O SQLite e o framework de testes vêm na biblioteca padrão do Python. Não há credencial, chave de API nem serviço externo em nenhuma etapa.

## Instalação

```bash
cd luduran-pipeline-vendas
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No Windows, a ativação do ambiente é `.venv\Scripts\activate` e o restante dos comandos é igual, trocando `python3` por `python` quando necessário.

## Execução da demonstração fictícia

```bash
python3 -m pipeline.cli
```

A execução faz tudo de uma vez: gera os cinco CSV fictícios em `dados/brutos/`, limpa e valida, cria `dados/processados/vendas.db` a partir dos arquivos de `sql/`, executa as consultas analíticas, calcula os indicadores com pandas, confere os dois caminhos e escreve as tabelas e o dashboard em `saidas/`. O resumo da execução sai em JSON no terminal. Para ver o dashboard, basta abrir `saidas/index.html` no navegador.

## Opções da linha de comando

```bash
python3 -m pipeline.cli --help
python3 -m pipeline.cli --semente 42
python3 -m pipeline.cli --diretorio /tmp/minha-execucao
python3 -m pipeline.cli --sem-gerar
```

`--semente` troca a semente dos dados fictícios. Com a mesma semente, o resultado é idêntico, número por número. `--diretorio` roda a execução em outra pasta, útil para testar sem tocar nas saídas do projeto. `--sem-gerar` pula a geração e lê os CSV que já estão em `dados/brutos/`.

## Rodando sobre uma exportação real

A entrada são cinco CSV com estas colunas exatas:

| Arquivo | Colunas |
| --- | --- |
| `clientes.csv` | cliente_id, nome, segmento, estado, data_cadastro |
| `produtos.csv` | produto_id, nome, categoria, preco_lista, custo_unitario |
| `vendedores.csv` | vendedor_id, nome, regiao |
| `pedidos.csv` | pedido_id, cliente_id, vendedor_id, canal, data_pedido, status |
| `itens.csv` | pedido_id, produto_id, quantidade, preco_unitario, desconto_percentual |

Status aceitos depois da normalização: concluido, cancelado e devolvido, com ou sem acento e em qualquer caixa. Canais aceitos: ecommerce, e-commerce, loja online, representante, marketplace, loja_fisica, loja física e vazio, que vira nao_informado. Canal ou status fora dessa lista é rejeitado e registrado no relatório de qualidade, o que costuma ser o primeiro diagnóstico útil de uma exportação nova. Desconto válido vai de 0 a 60 por cento. Vendedor pode vir vazio.

Com os arquivos no lugar:

```bash
python3 -m pipeline.cli --sem-gerar
```

Antes de olhar qualquer indicador, eu leio `saidas/qualidade_dados.csv`. Ele diz o que a exportação tinha de errado e em que quantidade. Indicador bom começa aí.

## Testes

```bash
python3 -m unittest discover -s tests -v
```

São 9 testes: conversores de moeda e data, limpeza com rejeição e normalização, junção trazendo só item de pedido concluído, indicadores conferidos contra valores calculados à mão, SQL conferindo com pandas, banco recusando chave estrangeira inválida e quantidade zero, conferência derrubando a pipeline quando diverge, geração determinística e execução completa gerando saídas e dashboard.

## Consultando o banco na mão

```bash
sqlite3 dados/processados/vendas.db "SELECT * FROM vw_resumo_mensal LIMIT 5;"
```

As views `vw_itens_vendas`, `vw_pedidos_concluidos` e `vw_resumo_mensal` são o ponto de partida certo para qualquer consulta nova, porque já carregam a definição única de receita.
