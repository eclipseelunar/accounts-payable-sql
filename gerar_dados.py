"""Gera os dados fictícios do projeto: fornecedores, títulos a pagar, pagamentos e extrato bancário.

A empresa, os fornecedores e os valores são inventados. A semente é fixa, então o resultado é
sempre o mesmo. Problemas reais de um contas a pagar foram colocados de propósito:
pagamentos atrasados com multa e juros, títulos vencidos em aberto, pagamentos duplicados,
tarifas bancárias, débitos sem identificação e pagamentos que ainda não caíram no extrato.

Uso: python gerar_dados.py   (grava os CSVs em data/)
"""
import csv
import json
import os
import random
from datetime import date, timedelta

R = random.Random(42)
HOJE = date(2026, 11, 30)          # data de corte da análise
MESES = [(2026, m) for m in range(1, 12)]
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

CENTROS = ["Administrativo", "Financeiro", "Marketing", "Tecnologia", "Facilities", "Pessoas"]

# nome, categoria, centro de custo, prazo (dias), forma, títulos por mês (min, max), valor (min, max) em reais
FORNECEDORES = [
    ("Nuvem Alfa Serviços de TI", "Nuvem e hospedagem", "Tecnologia", 30, "PIX", (1, 1), (7800, 9200)),
    ("Licenças Beta Software", "Software", "Tecnologia", 30, "PIX", (1, 1), (3100, 3200)),
    ("Telecom Gama", "Internet e telefonia", "Tecnologia", 15, "Boleto", (1, 1), (1850, 1950)),
    ("Energia Delta", "Energia elétrica", "Facilities", 10, "Boleto", (1, 1), (5200, 7400)),
    ("Águas do Vale", "Água e esgoto", "Facilities", 10, "Boleto", (1, 1), (950, 1300)),
    ("Imobiliária Ômega", "Aluguel", "Facilities", 5, "TED", (1, 1), (28000, 28000)),
    ("Limpeza Sigma", "Limpeza", "Facilities", 30, "PIX", (1, 1), (4400, 4600)),
    ("Segurança Kappa", "Vigilância", "Facilities", 30, "PIX", (1, 1), (7700, 7900)),
    ("Agência Lambda", "Publicidade", "Marketing", 45, "TED", (1, 3), (3000, 25000)),
    ("Mídia Digital Theta", "Anúncios online", "Marketing", 30, "PIX", (1, 1), (12000, 30000)),
    ("Eventos Épsilon", "Eventos", "Marketing", 30, "TED", (0, 1), (5000, 40000)),
    ("Contabilidade Zeta", "Contabilidade", "Financeiro", 15, "PIX", (1, 1), (5500, 5500)),
    ("Consultoria Xi", "Consultoria", "Financeiro", 30, "TED", (0, 1), (8000, 30000)),
    ("Advocacia Eta", "Jurídico", "Administrativo", 30, "PIX", (0, 1), (3000, 15000)),
    ("Papelaria Iota", "Material de escritório", "Administrativo", 30, "PIX", (1, 2), (200, 1500)),
    ("Fretes Pi", "Logística", "Administrativo", 20, "PIX", (1, 3), (300, 2500)),
    ("Benefícios Mu", "Vale-refeição", "Pessoas", 10, "Boleto", (1, 1), (41000, 43500)),
    ("Treinamentos Nu", "Capacitação", "Pessoas", 30, "PIX", (0, 1), (2000, 12000)),
]

P_ATRASO, P_SEM_PAGAR = 0.10, 0.04       # chance de pagar atrasado e de não pagar um título vencido
DUPLICADOS, DESCONHECIDOS = 3, 2         # problemas colocados de propósito


def centavos(reais):
    return int(round(reais * 100))


def nome_banco(texto, n=28):
    """O extrato traz o nome em maiúsculas e cortado, como num banco de verdade."""
    return texto.upper()[:n]


def gerar():
    titulos, pagamentos, extrato = [], [], []

    for ano, mes in MESES:
        for f_id, (nome, _, centro, prazo, _, (qmin, qmax), (vmin, vmax)) in enumerate(FORNECEDORES, 1):
            for _ in range(R.randint(qmin, qmax)):
                emissao = date(ano, mes, R.randint(1, 26))
                valor = centavos(R.uniform(vmin, vmax))
                titulos.append({
                    "id": len(titulos) + 1, "fornecedor_id": f_id,
                    "centro_custo_id": CENTROS.index(centro) + 1,
                    "competencia": f"{ano}-{mes:02d}", "emissao": emissao,
                    "vencimento": emissao + timedelta(days=prazo), "valor_centavos": valor,
                })

    def pagar(t, quando, valor):
        forma = FORNECEDORES[t["fornecedor_id"] - 1][4]
        pagamentos.append({"id": len(pagamentos) + 1, "titulo_id": t["id"], "data_pagamento": quando,
                           "valor_pago_centavos": valor, "forma": forma})

    for t in titulos:
        if t["vencimento"] > HOJE:
            continue                                        # ainda vai vencer: fica em aberto
        sorte = R.random()
        if sorte < P_SEM_PAGAR:
            continue                                        # venceu e ninguém pagou
        if sorte < P_SEM_PAGAR + P_ATRASO:
            dias = R.randint(1, 25)
            quando = t["vencimento"] + timedelta(days=dias)
            if quando > HOJE:
                continue
            fator = 1 + 0.02 + 0.01 * dias / 30              # multa de 2% + juros de 1% ao mês
            pagar(t, quando, int(round(t["valor_centavos"] * fator)))
        else:
            quando = max(t["emissao"], t["vencimento"] - timedelta(days=R.randint(0, 3)))
            pagar(t, quando, t["valor_centavos"])

    # pagamentos duplicados: o mesmo título pago duas vezes, poucos dias depois
    for p in R.sample([p for p in pagamentos if p["data_pagamento"] < HOJE - timedelta(days=10)], DUPLICADOS):
        pagamentos.append({**p, "id": len(pagamentos) + 1,
                           "data_pagamento": p["data_pagamento"] + timedelta(days=R.randint(1, 3))})

    # um boleto pago na data de corte: o banco só compensa amanhã, então ainda não está no extrato
    pagos = {p["titulo_id"] for p in pagamentos}
    for t in titulos:
        if t["id"] not in pagos and t["vencimento"] >= HOJE and FORNECEDORES[t["fornecedor_id"] - 1][4] == "Boleto":
            pagar(t, HOJE, t["valor_centavos"])
            break

    # extrato bancário: cada pagamento vira um débito (boleto compensa no dia seguinte)
    def lancar(data, historico, valor):
        if data <= HOJE:
            extrato.append({"data": data, "historico": historico, "valor_centavos": valor})

    for p in pagamentos:
        nome = FORNECEDORES[titulos[p["titulo_id"] - 1]["fornecedor_id"] - 1][0]
        if p["forma"] == "Boleto":
            lancar(p["data_pagamento"] + timedelta(days=1), "PAGTO BOLETO " + nome_banco(nome), -p["valor_pago_centavos"])
        elif p["forma"] == "TED":
            lancar(p["data_pagamento"], "TED ENVIADA " + nome_banco(nome), -p["valor_pago_centavos"])
            lancar(p["data_pagamento"], "TARIFA TED", -1050)
        else:
            lancar(p["data_pagamento"], "PIX ENVIADO " + nome_banco(nome), -p["valor_pago_centavos"])

    for ano, mes in MESES:
        lancar(date(ano, mes, 1), "APORTE DA MATRIZ", 32_000_000)
        lancar(date(ano, mes, 5), "TARIFA PACOTE DE SERVICOS", -8990)
        lancar(date(ano, mes, 28), "RENDIMENTO APLICACAO", centavos(R.uniform(900, 1600)))

    for _ in range(DESCONHECIDOS):
        lancar(date(2026, R.randint(3, 10), R.randint(1, 27)), "PIX ENVIADO SEM IDENTIFICACAO",
               -centavos(R.uniform(1500, 6000)))

    extrato.sort(key=lambda e: (e["data"], e["historico"]))
    for i, e in enumerate(extrato, 1):
        e["id"] = i
    return titulos, pagamentos, extrato


def gravar(nome, linhas, campos):
    with open(os.path.join(PASTA, nome), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for linha in linhas:
            w.writerow({k: (v.isoformat() if isinstance(v, date) else v) for k, v in linha.items() if k in campos})


def main():
    os.makedirs(PASTA, exist_ok=True)
    titulos, pagamentos, extrato = gerar()
    gravar("centros_custo.csv", [{"id": i, "nome": n} for i, n in enumerate(CENTROS, 1)], ["id", "nome"])
    gravar("fornecedores.csv",
           [{"id": i, "nome": f[0], "categoria": f[1], "prazo_dias": f[3], "forma_pagamento": f[4]}
            for i, f in enumerate(FORNECEDORES, 1)],
           ["id", "nome", "categoria", "prazo_dias", "forma_pagamento"])
    gravar("titulos.csv", titulos,
           ["id", "fornecedor_id", "centro_custo_id", "competencia", "emissao", "vencimento", "valor_centavos"])
    gravar("pagamentos.csv", pagamentos, ["id", "titulo_id", "data_pagamento", "valor_pago_centavos", "forma"])
    gravar("extrato.csv", extrato, ["id", "data", "historico", "valor_centavos"])
    with open(os.path.join(PASTA, "problemas_inseridos.json"), "w", encoding="utf-8") as f:
        json.dump({"data_de_corte": HOJE.isoformat(), "pagamentos_duplicados": DUPLICADOS,
                   "debitos_sem_identificacao": DESCONHECIDOS, "pagamentos_em_transito": 1},
                  f, ensure_ascii=False, indent=2)
    print(f"{len(titulos)} títulos, {len(pagamentos)} pagamentos, {len(extrato)} linhas de extrato")


if __name__ == "__main__":
    main()
