# Arquitetura

## Fluxo

```text
dados/brutos/*.csv
      |
      v
limpeza com pandas  --->  saidas/qualidade_dados.csv
      |
      v
SQLite (schema.sql + views.sql)  --->  consultas_analiticas.sql ---> CSV
      |                                        |
      v                                        v
indicadores com pandas  ---------->  conferência cruzada (para se divergir)
      |
      v
saidas/*.csv + saidas/index.html
```

Cada etapa tem uma responsabilidade só e pode ser lida e testada separada. A geração fictícia é uma etapa substituível: com `--sem-gerar`, a pipeline lê os CSV que já estão em `dados/brutos/` e o resto do caminho é exatamente o mesmo.

## Por que pandas e SQL juntos

Eu uso o pandas onde ele é forte: ler texto sujo, normalizar formato, validar regra linha a linha e montar recorte analítico com junção validada por cardinalidade. Eu uso o SQL onde ele é forte: guardar o modelo com chave e restrição, fixar a definição de receita em view e responder consulta agregada perto do dado.

O ganho de manter os dois é a conferência. Receita calculada por um caminho só pode estar errada de forma silenciosa, por exemplo com uma junção que duplica item. Com dois caminhos independentes e tolerância de um centavo, esse erro aparece na execução, não na reunião.

## Modelo de dados

Cinco tabelas: `clientes`, `produtos`, `vendedores`, `pedidos` e `itens_pedido`. O item tem chave primária composta de pedido e produto, o que torna duplicidade de item impossível no banco. Pedido referencia cliente de forma obrigatória e vendedor de forma opcional, porque vendedor faltante é fato da operação e não erro de cadastro. Status e canal têm domínio fechado por restrição. Quantidade, preço, custo e desconto têm faixa válida por restrição. Há índice por data, por status com data, por cliente, por vendedor e por produto do item, que são os caminhos reais das consultas do projeto.

As views são três. `vw_itens_vendas` é a definição única de venda: item de pedido concluído com receita bruta, receita líquida, custo e margem já calculados. `vw_pedidos_concluidos` agrega por pedido. `vw_resumo_mensal` agrega por mês. Consulta nova nasce sobre a view, não sobre a tabela crua, e por isso não inventa outra definição de receita.

## Regras da limpeza

A leitura traz tudo como texto, para a limpeza ser a única dona dos tipos. Moeda aceita `R$ 1.234,56`, `1.234,56` e `1234.56` na mesma coluna. Data aceita formato brasileiro e ISO, e data impossível vira rejeição registrada. Status e canal são normalizados sem acento e sem caixa, com mapa explícito de sinônimos, como loja online virando ecommerce. Canal vazio vira `nao_informado`, que é um recorte honesto, e não um canal chutado.

A ordem importa em dois pontos. Regra de negócio do item roda antes da deduplicação, para uma linha ruim com a mesma chave de uma linha boa nunca derrubar a linha boa. Faltantes são contados depois da deduplicação, sobre a base que fica, para o relatório de qualidade não contar duplicado duas vezes.

Pedido sem nenhum item válido sai da base analítica. Item de pedido ou produto inexistente é rejeitado. Vendedor desconhecido vira nulo com registro, porque o pedido em si é válido e a receita dele é real dentro da demonstração.

## Junções validadas

Toda junção do pandas declara a cardinalidade esperada com `validate`. Item para pedido é muitos para um, item para produto é muitos para um, pedido para cliente é muitos para um. Se um dia a dimensão vier com chave duplicada, o pandas levanta erro em vez de multiplicar receita em silêncio. Este é o erro mais caro e mais comum em pipeline de vendas, e aqui ele é impossível de passar despercebido.

## Decisões

1. **Rejeitar e registrar, nunca corrigir por chute.** Linha inválida sai com regra e quantidade no relatório. Quem conhece a operação decide o que fazer com a origem do erro.
2. **Banco recriado do zero a cada execução.** Para exportação completa e volume deste porte, reprodução total é mais simples e mais confiável que carga incremental. O resultado da mesma entrada é sempre o mesmo.
3. **SQLite da biblioteca padrão.** Zero servidor, zero credencial, roda em qualquer máquina. O SQL é portável com ajustes pequenos.
4. **Uma dependência só.** Pandas. Teste com `unittest` da biblioteca padrão e dashboard sem JavaScript e sem biblioteca de gráfico, para o projeto não quebrar por dependência abandonada.
5. **Semente fixa nos dados fictícios.** Demonstração que muda de número a cada execução não prova nada.

## Limitações honestas

1. Não há carga incremental, histórico de alteração de cadastro nem tratamento de pedido que muda de status entre exportações. A entrada esperada é a exportação completa do período.
2. O custo usado na margem é o custo atual do produto, não o custo da época da venda. Com histórico de custo, a margem mensal fica mais precisa e a estrutura aceita isso com uma tabela a mais.
3. Devolução é tratada no nível do pedido inteiro. Devolução parcial de item pede tabela própria de devoluções.
4. Não há imposto, frete, taxa de marketplace nem comissão no cálculo. Margem aqui é margem bruta de produto, e o dicionário diz isso com todas as letras.
5. O volume da demonstração é pequeno de propósito. A estrutura aguenta bem mais em pandas, mas exportação de dezenas de milhões de linhas pede leitura em partes ou o cálculo pesado dentro do banco, e eu prefiro dizer isso a prometer escala que eu não medi aqui.
6. A página HTML é estática e gerada na execução. Dashboard com filtro interativo e atualização agendada é a etapa seguinte natural, sobre as mesmas tabelas.
