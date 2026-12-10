"""Testes da pipeline com valores calculados à mão.

A base pequena abaixo tem resultado conhecido: receita líquida de 480,
2 pedidos concluídos, ticket de 240, margem de 220 e 7 itens. Cancelado e
devolvido existem na base justamente para provar que não entram na receita.
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from pipeline.banco import criar_banco, executar_consultas
from pipeline.cli import executar
from pipeline.geracao import gerar_tabelas
from pipeline.indicadores import base_analitica, calcular_tudo, conferir_com_sql
from pipeline.limpeza import converter_data, converter_moeda, limpar


def brutos_de_teste():
    return {
        "clientes": pd.DataFrame([
            {"cliente_id": "1", "nome": "Cliente Fictício 001", "segmento": " VAREJO ",
             "estado": "sp", "data_cadastro": "10/01/2024"},
            {"cliente_id": "2", "nome": "Cliente Fictício 002", "segmento": "industria",
             "estado": "RJ", "data_cadastro": "2024-02-01"},
            {"cliente_id": "1", "nome": "Cliente Fictício 001", "segmento": "varejo",
             "estado": "SP", "data_cadastro": "2024-01-10"},
        ]),
        "produtos": pd.DataFrame([
            {"produto_id": "1", "nome": "Produto A", "categoria": "informatica",
             "preco_lista": "R$ 100,00", "custo_unitario": "60.00"},
            {"produto_id": "2", "nome": "Produto B", "categoria": "papelaria",
             "preco_lista": "50.00", "custo_unitario": "20,00"},
        ]),
        "vendedores": pd.DataFrame([
            {"vendedor_id": "1", "nome": "Vendedor Fictício 01", "regiao": "sudeste"}]),
        "pedidos": pd.DataFrame([
            {"pedido_id": "1", "cliente_id": "1", "vendedor_id": "1", "canal": "Loja online",
             "data_pedido": "10/01/2026", "status": " Concluído "},
            {"pedido_id": "2", "cliente_id": "1", "vendedor_id": "", "canal": "",
             "data_pedido": "2026-01-20", "status": "CONCLUIDO"},
            {"pedido_id": "3", "cliente_id": "2", "vendedor_id": "1", "canal": "Marketplace",
             "data_pedido": "2026-02-05", "status": "cancelado"},
            {"pedido_id": "4", "cliente_id": "2", "vendedor_id": "1", "canal": "marketplace",
             "data_pedido": "2026-02-06", "status": "devolvido"},
            {"pedido_id": "5", "cliente_id": "999", "vendedor_id": "1", "canal": "ecommerce",
             "data_pedido": "2026-02-07", "status": "concluido"},
            {"pedido_id": "6", "cliente_id": "1", "vendedor_id": "1", "canal": "ecommerce",
             "data_pedido": "31/02/2026", "status": "concluido"},
        ]),
        "itens": pd.DataFrame([
            {"pedido_id": "1", "produto_id": "1", "quantidade": "2",
             "preco_unitario": "R$ 100,00", "desconto_percentual": "10"},
            {"pedido_id": "1", "produto_id": "2", "quantidade": "4",
             "preco_unitario": "50.00", "desconto_percentual": "0"},
            {"pedido_id": "2", "produto_id": "1", "quantidade": "1",
             "preco_unitario": "100.00", "desconto_percentual": "0"},
            {"pedido_id": "3", "produto_id": "1", "quantidade": "10",
             "preco_unitario": "100.00", "desconto_percentual": "0"},
            {"pedido_id": "4", "produto_id": "2", "quantidade": "2",
             "preco_unitario": "50.00", "desconto_percentual": "0"},
            {"pedido_id": "1", "produto_id": "1", "quantidade": "2",
             "preco_unitario": "100.00", "desconto_percentual": "10"},
            {"pedido_id": "999", "produto_id": "1", "quantidade": "1",
             "preco_unitario": "100.00", "desconto_percentual": "0"},
            {"pedido_id": "2", "produto_id": "2", "quantidade": "0",
             "preco_unitario": "50.00", "desconto_percentual": "0"},
        ]),
    }


class TesteConversores(unittest.TestCase):
    def test_moeda_nos_tres_formatos(self):
        valores = converter_moeda(pd.Series(["R$ 1.234,56", "1.234,56", "1234.56", "lixo"]))
        self.assertEqual([round(float(v), 2) for v in valores[:3]], [1234.56] * 3)
        self.assertTrue(pd.isna(valores[3]))

    def test_datas_misturadas_e_data_impossivel(self):
        datas = converter_data(pd.Series(["10/01/2026", "2026-01-10", "31/02/2026"]))
        self.assertEqual(datas[0], datas[1])
        self.assertTrue(pd.isna(datas[2]))


class TesteLimpezaEIndicadores(unittest.TestCase):
    def setUp(self):
        self.limpos, self.qualidade = limpar(brutos_de_teste())

    def test_limpeza_rejeita_e_normaliza(self):
        self.assertEqual(len(self.limpos["clientes"]), 2)
        self.assertEqual(len(self.limpos["pedidos"]), 4)
        self.assertEqual(len(self.limpos["itens"]), 5)
        pedidos = self.limpos["pedidos"].set_index("pedido_id")
        self.assertEqual(pedidos.loc[1, "canal"], "ecommerce")
        self.assertEqual(pedidos.loc[1, "status"], "concluido")
        self.assertEqual(pedidos.loc[2, "canal"], "nao_informado")
        self.assertTrue(pd.isna(pedidos.loc[2, "vendedor_id"]))
        self.assertEqual(self.limpos["clientes"].iloc[0]["segmento"], "varejo")
        regras = set(self.qualidade["regra"])
        self.assertIn("cliente inexistente", regras)
        self.assertIn("pedido inexistente", regras)

    def test_juncao_so_traz_item_de_pedido_concluido(self):
        base = base_analitica(self.limpos)
        self.assertEqual(len(base), 3)
        self.assertEqual(sorted(base["pedido_id"].unique().tolist()), [1, 2])

    def test_indicadores_calculados_a_mao(self):
        resumo, tabelas = calcular_tudo(self.limpos)
        self.assertEqual(resumo["receita_liquida"], 480.00)
        self.assertEqual(resumo["receita_bruta"], 500.00)
        self.assertEqual(resumo["descontos_concedidos"], 20.00)
        self.assertEqual(resumo["pedidos_concluidos"], 2)
        self.assertEqual(resumo["ticket_medio"], 240.00)
        self.assertEqual(resumo["margem_bruta"], 220.00)
        self.assertEqual(resumo["margem_percentual"], 45.83)
        self.assertEqual(resumo["itens_vendidos"], 7)
        self.assertEqual(resumo["recorrencia_percentual"], 100.00)
        self.assertEqual(resumo["taxa_cancelamento_percentual"], 25.00)
        self.assertEqual(resumo["taxa_devolucao_percentual"], 33.33)
        self.assertAlmostEqual(float(tabelas["canais"]["receita_liquida"].sum()), 480.00)
        self.assertAlmostEqual(float(tabelas["recorrencia"]["receita_liquida"].sum()), 480.00)
        self.assertEqual(tabelas["evolucao_mensal"].iloc[0]["mes"], "2026-01")

    def test_sql_confere_com_pandas_e_banco_recusa_invalido(self):
        with tempfile.TemporaryDirectory() as pasta:
            conexao = criar_banco(self.limpos, Path(pasta) / "vendas.db")
            try:
                consultas = executar_consultas(conexao)
                resumo, _ = calcular_tudo(self.limpos)
                conferencia = conferir_com_sql(resumo, consultas["conferencia_geral"])
                self.assertTrue(bool(conferencia["confere"].all()))
                self.assertEqual(len(conferencia), 5)
                with self.assertRaises(sqlite3.IntegrityError):
                    conexao.execute(
                        "INSERT INTO pedidos VALUES (99, 777, 1, 'ecommerce', "
                        "'2026-01-01', 'concluido')")
                with self.assertRaises(sqlite3.IntegrityError):
                    conexao.execute(
                        "INSERT INTO itens_pedido VALUES (2, 2, 0, 10.0, 0.0)")
            finally:
                conexao.close()

    def test_conferencia_derruba_pipeline_se_divergir(self):
        resumo, _ = calcular_tudo(self.limpos)
        sql_errado = pd.DataFrame([{
            "receita_liquida": 999.0, "pedidos_concluidos": 2, "ticket_medio": 240.0,
            "margem_percentual": 0.4583, "itens_vendidos": 7}])
        with self.assertRaises(RuntimeError):
            conferir_com_sql(resumo, sql_errado)


class TesteGeracaoEPipelineCompleta(unittest.TestCase):
    def test_geracao_e_deterministica(self):
        primeira = gerar_tabelas(123)
        segunda = gerar_tabelas(123)
        for nome in primeira:
            pd.testing.assert_frame_equal(primeira[nome], segunda[nome])

    def test_ponta_a_ponta_gera_saidas_e_dashboard(self):
        with tempfile.TemporaryDirectory() as pasta:
            resultado = executar(Path(pasta))
            saidas = Path(pasta) / "saidas"
            for arquivo in ["resumo_geral.csv", "evolucao_mensal.csv", "canais.csv",
                            "produtos.csv", "qualidade_dados.csv",
                            "conferencia_pandas_sql.csv", "top_clientes_sql.csv",
                            "index.html"]:
                self.assertTrue((saidas / arquivo).exists(), arquivo)
            pagina = (saidas / "index.html").read_text(encoding="utf-8")
            self.assertIn("https://wa.me/5512996262600", pagina)
            self.assertIn("100% fictícios", pagina)
            self.assertNotIn("\u2014", pagina)
            self.assertNotIn("\u2013", pagina)
            self.assertEqual(resultado["indicadores_conferidos"], 5)
            self.assertGreater(resultado["resumo"]["receita_liquida"], 0)


if __name__ == "__main__":
    unittest.main()
