"""Geração determinística dos dados brutos fictícios da demonstração.

Nenhum dado aqui vem de cliente real. Nomes são rótulos numerados, não há
documento, endereço, telefone ou e-mail, e os valores de venda são
inventados para a demonstração. A mesma semente produz sempre os mesmos
arquivos, o que torna a pipeline reproduzível e os testes estáveis.

A sujeira é controlada e intencional: duplicados, datas em dois formatos,
status com caixa e acento variados, valores em formato monetário brasileiro,
campos faltantes e um pequeno conjunto de linhas inválidas que a limpeza
precisa rejeitar e registrar.
"""

from __future__ import annotations

import calendar
import random
from datetime import date
from pathlib import Path

import pandas as pd

SEMENTE_PADRAO = 20261210

SEGMENTOS = ["varejo", "industria", "servicos", "educacao", "saude", "logistica"]
ESTADOS = ["SP", "RJ", "MG", "PR", "SC", "RS", "BA", "GO"]
CANAIS = ["ecommerce", "representante", "marketplace", "loja_fisica"]
PESOS_CANAIS = [0.38, 0.30, 0.18, 0.14]

CATALOGO = {
    "informatica": [
        ("Notebook Linha Corporativa", 4299.00), ("Monitor 24 Polegadas", 1199.00),
        ("Teclado Mecânico", 349.00), ("Mouse Sem Fio", 149.00),
        ("Dock Station USB C", 649.00), ("Headset de Atendimento", 289.00),
    ],
    "mobilia": [
        ("Mesa de Trabalho 140 cm", 1299.00), ("Cadeira Ergonômica", 1599.00),
        ("Armário de Aço", 999.00), ("Estante Modular", 749.00),
        ("Gaveteiro Volante", 529.00), ("Suporte de Monitor", 219.00),
    ],
    "papelaria": [
        ("Caixa de Papel A4", 189.00), ("Kit de Canetas", 59.00),
        ("Pasta Suspensa Pacote", 79.00), ("Etiqueta Adesiva Rolo", 45.00),
        ("Caderno Executivo", 69.00), ("Toner Compatível", 239.00),
    ],
    "embalagens": [
        ("Caixa de Papelão Pacote", 159.00), ("Fita Adesiva Caixa", 119.00),
        ("Plástico Bolha Rolo", 139.00), ("Envelope de Segurança Pacote", 89.00),
        ("Filme Stretch Rolo", 99.00), ("Cantoneira de Papelão Pacote", 129.00),
    ],
    "limpeza": [
        ("Detergente Profissional 5 L", 79.00), ("Álcool 70 Caixa", 149.00),
        ("Papel Toalha Fardo", 169.00), ("Sabonete Líquido 5 L", 89.00),
        ("Desinfetante Concentrado", 119.00), ("Luva Descartável Caixa", 49.00),
    ],
    "equipamentos": [
        ("Impressora de Etiquetas", 1499.00), ("Leitor de Código de Barras", 449.00),
        ("Balança de Bancada", 899.00), ("Coletor de Dados", 2299.00),
        ("Nobreak 1200 VA", 1099.00), ("Roteador Corporativo", 799.00),
    ],
}


def _moeda_br(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _data_bruta(rng: random.Random, dia: date) -> str:
    """Mistura ISO e formato brasileiro, como acontece em exportações reais."""
    return dia.isoformat() if rng.random() < 0.6 else dia.strftime("%d/%m/%Y")


def gerar_tabelas(semente: int = SEMENTE_PADRAO) -> dict[str, pd.DataFrame]:
    rng = random.Random(semente)

    clientes = []
    for numero in range(1, 521):
        cadastro = date(rng.randint(2022, 2025), rng.randint(1, 12), rng.randint(1, 28))
        segmento = rng.choice(SEGMENTOS)
        if numero % 17 == 0:
            segmento = f"  {segmento.upper()} "
        clientes.append({
            "cliente_id": numero,
            "nome": f"Cliente Fictício {numero:03d}",
            "segmento": segmento,
            "estado": rng.choice(ESTADOS),
            "data_cadastro": _data_bruta(rng, cadastro),
        })

    produtos = []
    produto_id = 0
    for categoria, itens in CATALOGO.items():
        for nome, preco in itens:
            produto_id += 1
            custo = round(preco * rng.uniform(0.55, 0.74), 2)
            produtos.append({
                "produto_id": produto_id,
                "nome": nome,
                "categoria": categoria,
                "preco_lista": _moeda_br(preco) if produto_id % 5 == 0 else preco,
                "custo_unitario": custo,
                "_preco": preco,
            })

    vendedores = [
        {"vendedor_id": n, "nome": f"Vendedor Fictício {n:02d}",
         "regiao": ["sudeste", "sul", "centro_oeste", "nordeste"][(n - 1) % 4]}
        for n in range(1, 9)
    ]

    # Meses de janeiro de 2025 a novembro de 2026, com crescimento e
    # sazonalidade simples para a evolução mensal não ser uma linha reta.
    meses = []
    ano, mes = 2025, 1
    while (ano, mes) <= (2026, 11):
        meses.append((ano, mes))
        mes += 1
        if mes == 13:
            ano, mes = ano + 1, 1
    pesos_meses = []
    for indice, (_, mes) in enumerate(meses):
        sazonal = 1.25 if mes in (11, 12) else 0.85 if mes == 1 else 1.0
        pesos_meses.append((1.0 + indice * 0.025) * sazonal)

    # Uma parte dos clientes compra bem mais que a média, para a recorrência
    # e a concentração aparecerem nos indicadores.
    pesos_clientes = [8.0 if n <= 30 else 3.0 if n <= 150 else 1.0 for n in range(1, 521)]

    pedidos, itens_pedido = [], []
    variacoes_status = {
        "concluido": ["concluido", "Concluído", " CONCLUIDO ", "concluído"],
        "cancelado": ["cancelado", "Cancelado", "CANCELADO"],
        "devolvido": ["devolvido", "Devolvido", " DEVOLVIDO"],
    }
    variacoes_canal = {
        "ecommerce": ["ecommerce", "E-commerce", "Loja online"],
        "representante": ["representante", "Representante"],
        "marketplace": ["marketplace", "Marketplace"],
        "loja_fisica": ["loja_fisica", "Loja física"],
    }

    for pedido_id in range(1, 1801):
        ano, mes = rng.choices(meses, weights=pesos_meses)[0]
        dia = date(ano, mes, rng.randint(1, calendar.monthrange(ano, mes)[1]))
        sorteio = rng.random()
        status = "concluido" if sorteio < 0.91 else "cancelado" if sorteio < 0.97 else "devolvido"
        canal = rng.choices(CANAIS, weights=PESOS_CANAIS)[0]
        pedidos.append({
            "pedido_id": pedido_id,
            "cliente_id": rng.choices(range(1, 521), weights=pesos_clientes)[0],
            "vendedor_id": None if rng.random() < 0.03 else rng.randint(1, 8),
            "canal": "" if rng.random() < 0.015 else rng.choice(variacoes_canal[canal]),
            "data_pedido": _data_bruta(rng, dia),
            "status": rng.choice(variacoes_status[status]),
        })
        for produto in rng.sample(produtos, rng.randint(1, 5)):
            preco = round(produto["_preco"] * rng.uniform(0.95, 1.08), 2)
            itens_pedido.append({
                "pedido_id": pedido_id,
                "produto_id": produto["produto_id"],
                "quantidade": rng.randint(1, 12),
                "preco_unitario": _moeda_br(preco) if rng.random() < 0.12 else preco,
                "desconto_percentual": round(rng.choice([0, 0, 3, 5, 8, 10, 12, 15, 18]) + rng.uniform(0, 1.5), 2),
            })

    tabelas = {
        "clientes": pd.DataFrame(clientes),
        "produtos": pd.DataFrame(produtos).drop(columns=["_preco"]),
        "vendedores": pd.DataFrame(vendedores),
        "pedidos": pd.DataFrame(pedidos),
        "itens": pd.DataFrame(itens_pedido),
    }
    return _adicionar_sujeira_controlada(tabelas)


def _adicionar_sujeira_controlada(tabelas: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Duplicados e linhas inválidas em quantidade conhecida."""
    t = {nome: df.copy() for nome, df in tabelas.items()}
    t["clientes"] = pd.concat([t["clientes"], t["clientes"].head(5)], ignore_index=True)
    t["pedidos"] = pd.concat([t["pedidos"], t["pedidos"].head(10)], ignore_index=True)
    t["itens"] = pd.concat([t["itens"], t["itens"].head(15)], ignore_index=True)

    pedidos_invalidos = pd.DataFrame([
        {"pedido_id": 999001, "cliente_id": 1, "vendedor_id": 1, "canal": "ecommerce",
         "data_pedido": "31/02/2026", "status": "concluido"},
        {"pedido_id": 999002, "cliente_id": 888888, "vendedor_id": 1, "canal": "ecommerce",
         "data_pedido": "2026-03-10", "status": "concluido"},
        {"pedido_id": 999003, "cliente_id": 2, "vendedor_id": 2, "canal": "marketplace",
         "data_pedido": "2026-04-11", "status": "em analise"},
    ])
    t["pedidos"] = pd.concat([t["pedidos"], pedidos_invalidos], ignore_index=True)

    itens_invalidos = pd.DataFrame([
        {"pedido_id": 999999, "produto_id": 1, "quantidade": 2,
         "preco_unitario": 100.0, "desconto_percentual": 0.0},
        {"pedido_id": 1, "produto_id": 36, "quantidade": 0,
         "preco_unitario": 100.0, "desconto_percentual": 0.0},
        {"pedido_id": 2, "produto_id": 36, "quantidade": 1,
         "preco_unitario": 100.0, "desconto_percentual": 90.0},
        {"pedido_id": 3, "produto_id": 777777, "quantidade": 1,
         "preco_unitario": 100.0, "desconto_percentual": 0.0},
    ])
    # Os itens inválidos de pedidos reais usam produto que pode já existir no
    # pedido. A limpeza rejeita por regra de negócio antes da deduplicação,
    # então a linha boa nunca é derrubada pela linha ruim.
    t["itens"] = pd.concat([t["itens"], itens_invalidos], ignore_index=True)
    return t


def salvar_brutos(tabelas: dict[str, pd.DataFrame], destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, df in tabelas.items():
        df.to_csv(destino / f"{nome}.csv", index=False)


def ler_brutos(origem: Path) -> dict[str, pd.DataFrame]:
    """Lê tudo como texto, para a limpeza ser a única dona dos tipos."""
    nomes = ["clientes", "produtos", "vendedores", "pedidos", "itens"]
    return {nome: pd.read_csv(origem / f"{nome}.csv", dtype=str, keep_default_na=False)
            for nome in nomes}
