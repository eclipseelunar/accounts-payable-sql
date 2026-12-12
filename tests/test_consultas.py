"""Testes que conferem se as consultas fecham entre si (python -m unittest -v)."""
import json
import os
import sys
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE)
import rodar  # noqa: E402


class TestConsultas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = rodar.criar_banco(":memory:")
        with open(os.path.join(BASE, "data", "problemas_inseridos.json"), encoding="utf-8") as f:
            cls.problemas = json.load(f)

    def consulta(self, prefixo):
        arquivo = next(a for a in rodar.consultas() if a.startswith(prefixo))
        colunas, linhas = rodar.rodar(self.con, arquivo)
        return [dict(zip(colunas, l)) for l in linhas]

    def escalar(self, sql):
        return self.con.execute(sql).fetchone()[0]

    def test_todas_as_consultas_rodam(self):
        for arquivo in rodar.consultas():
            with self.subTest(arquivo=arquivo):
                _, linhas = rodar.rodar(self.con, arquivo)
                self.assertTrue(linhas, f"{arquivo} não devolveu nada")

    def test_status_soma_o_total_dos_titulos(self):
        total = self.escalar("SELECT SUM(valor_centavos) FROM titulos") / 100
        soma = sum(l["valor_reais"] for l in self.consulta("01"))
        self.assertAlmostEqual(soma, total, places=2)

    def test_aging_bate_com_os_titulos_em_aberto(self):
        status = {l["status"]: l["valor_reais"] for l in self.consulta("01")}
        aberto = status.get("Vencido", 0) + status.get("A vencer", 0)
        aging = sum(l["valor_reais"] for l in self.consulta("04"))
        self.assertAlmostEqual(aging, aberto, places=2)

    def test_conciliacao_fecha_dos_dois_lados(self):
        pares = self.escalar("SELECT COUNT(*) FROM vw_conciliacao")
        sem_par = {l["situacao"]: l["linhas"] for l in self.consulta("06")}
        pagamentos = self.escalar("SELECT COUNT(*) FROM pagamentos")
        saidas = self.escalar("SELECT COUNT(*) FROM extrato WHERE valor_centavos < 0")
        self.assertEqual(pares + sem_par["Pago no sistema, ainda fora do extrato"], pagamentos)
        self.assertEqual(pares + sem_par["Saída no extrato sem pagamento no sistema"], saidas)

    def test_acha_o_pagamento_em_transito(self):
        sem_par = {l["situacao"]: l["linhas"] for l in self.consulta("06")}
        self.assertEqual(sem_par["Pago no sistema, ainda fora do extrato"], self.problemas["pagamentos_em_transito"])

    def test_cada_linha_casa_com_um_par_so(self):
        self.assertEqual(self.escalar("SELECT COUNT(DISTINCT pagamento_id) FROM vw_conciliacao"),
                         self.escalar("SELECT COUNT(DISTINCT extrato_id) FROM vw_conciliacao"))

    def test_acha_os_pagamentos_duplicados_inseridos(self):
        self.assertEqual(len(self.consulta("08")), self.problemas["pagamentos_duplicados"])

    def test_acha_os_debitos_sem_identificacao(self):
        tipos = {l["tipo"]: l["linhas"] for l in self.consulta("07")}
        self.assertEqual(tipos.get("Débito sem identificação"), self.problemas["debitos_sem_identificacao"])

    def test_curva_abc_fecha_em_100(self):
        linhas = self.consulta("09")
        self.assertEqual(linhas[-1]["pct_acumulado"], 100.0)
        self.assertLessEqual({l["classe"] for l in linhas}, {"A", "B", "C"})


if __name__ == "__main__":
    unittest.main()
