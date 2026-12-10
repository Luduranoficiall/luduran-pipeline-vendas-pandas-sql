# Dicionário de indicadores

Tudo neste projeto usa as definições abaixo, no pandas, nas views SQL, nos CSV e no dashboard. Todos os valores da demonstração são fictícios.

## Base

**Pedido válido.** Pedido que passou pela limpeza: data real, status dentro do domínio, cliente existente e pelo menos um item válido.

**Venda.** Item de pedido com status concluído. Cancelado e devolvido nunca entram em receita, ticket, margem ou itens vendidos.

**Receita bruta.** Quantidade vezes preço unitário do item, antes do desconto.

**Receita líquida.** Receita bruta menos o desconto percentual do item. Líquida aqui significa líquida de desconto. Não há imposto, frete nem taxa de canal no cálculo.

**Descontos concedidos.** Receita bruta menos receita líquida.

**Custo total.** Quantidade vezes custo unitário atual do produto.

## Indicadores do resumo

| Indicador | Definição |
| --- | --- |
| Receita líquida | Soma da receita líquida de todos os itens de pedidos concluídos |
| Pedidos concluídos | Contagem de pedidos válidos com status concluído |
| Ticket médio | Receita líquida dividida pelos pedidos concluídos |
| Margem bruta | Receita líquida menos custo total dos produtos |
| Margem percentual | Margem bruta dividida pela receita líquida, em percentual |
| Itens vendidos | Soma das quantidades dos itens de pedidos concluídos |
| Clientes ativos | Clientes distintos com pelo menos um pedido concluído |
| Clientes recorrentes | Clientes ativos com dois ou mais pedidos concluídos |
| Recorrência percentual | Clientes recorrentes divididos pelos clientes ativos |
| Pedidos por cliente ativo | Pedidos concluídos divididos pelos clientes ativos |
| Taxa de cancelamento | Pedidos cancelados divididos por todos os pedidos válidos |
| Taxa de devolução | Pedidos devolvidos divididos pela soma de concluídos e devolvidos, porque só devolve quem recebeu |

## Recortes

Nos recortes por mês, canal, produto, categoria, vendedor e segmento, as colunas seguem a mesma regra. `pedidos` é a contagem de pedidos distintos daquele recorte. `ticket_medio` é a receita líquida do recorte dividida pelos pedidos distintos do recorte, então o ticket de um produto é a receita daquele produto por pedido que o contém, e não o valor do pedido inteiro. `participacao_percentual` é a fatia do recorte na receita líquida total. `margem_percentual` é a margem bruta do recorte sobre a receita do recorte.

Na evolução mensal, `variacao_receita_percentual` compara o mês com o mês anterior da série e fica vazia no primeiro mês. `receita_acumulada` é a soma corrida da receita líquida. As colunas `cancelado` e `devolvido` contam os pedidos daquele mês nesses status, para a leitura do mês não esconder o que não virou receita.

Na recorrência, as faixas são um pedido, dois a três, quatro a seis e sete ou mais pedidos concluídos por cliente ativo, com a participação de cada faixa na receita.

Pedido sem vendedor aparece no recorte de vendedores como "Sem vendedor informado". Pedido sem canal aparece como `nao_informado`. Eu mostro o buraco em vez de distribuir o valor entre os outros.

## Conferência cruzada

Receita líquida, pedidos concluídos, ticket médio, margem percentual e itens vendidos são calculados duas vezes: uma em pandas, outra só em SQL sobre a view `vw_itens_vendas`. A tolerância é de 0,01, para absorver arredondamento de ponto flutuante e nada além disso. Divergência maior interrompe a execução com erro nomeando o indicador.
