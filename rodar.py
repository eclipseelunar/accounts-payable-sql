"""Monta o banco SQLite com os CSVs, roda as consultas de sql/ e guarda os resultados.

Uso: python rodar.py
- cria financeiro.db
- salva cada resultado em resultados/NN_nome.csv
- escreve as tabelas no README.md, entre os marcadores <!-- consulta:NN --> e <!-- /consulta:NN -->
"""
import csv
import os
import re
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
SQL = os.path.join(BASE, "sql")
TABELAS = ["centros_custo", "fornecedores", "titulos", "pagamentos", "extrato"]


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def criar_banco(caminho=os.path.join(BASE, "financeiro.db")):
    if caminho != ":memory:" and os.path.exists(caminho):
        os.remove(caminho)
    con = sqlite3.connect(caminho)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(ler(os.path.join(SQL, "schema.sql")))
    for tabela in TABELAS:
        with open(os.path.join(BASE, "data", f"{tabela}.csv"), encoding="utf-8", newline="") as f:
            leitor = csv.DictReader(f)
            colunas = leitor.fieldnames
            con.executemany(
                f"INSERT INTO {tabela} ({', '.join(colunas)}) VALUES ({', '.join('?' * len(colunas))})",
                ([linha[c] for c in colunas] for linha in leitor))
    con.executescript(ler(os.path.join(SQL, "views.sql")))
    con.commit()
    return con


def consultas():
    return sorted(a for a in os.listdir(SQL) if re.match(r"^\d\d_.+\.sql$", a))


def rodar(con, arquivo):
    cursor = con.execute(ler(os.path.join(SQL, arquivo)))
    colunas = [c[0] for c in cursor.description]
    return colunas, cursor.fetchall()


def cabecalho(coluna):
    c = coluna.replace("_reais", " (R$)").replace("pct_", "% ").replace("pct", "%")
    return c.replace("_", " ")


def formatar(valor, coluna):
    if valor is None:
        return "—"
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        casas = 2 if coluna.endswith("_reais") else (1 if isinstance(valor, float) else 0)
        texto = f"{valor:,.{casas}f}"
        return texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return str(valor)


def tabela_markdown(colunas, linhas):
    numericas = [all(isinstance(l[i], (int, float)) or l[i] is None for l in linhas) for i in range(len(colunas))]
    topo = "| " + " | ".join(cabecalho(c) for c in colunas) + " |"
    regua = "|" + "|".join("---:" if n else "---" for n in numericas) + "|"
    corpo = ["| " + " | ".join(formatar(v, c) for v, c in zip(l, colunas)) + " |" for l in linhas]
    return "\n".join([topo, regua, *corpo])


def main():
    con = criar_banco()
    os.makedirs(os.path.join(BASE, "resultados"), exist_ok=True)
    caminho_readme = os.path.join(BASE, "README.md")
    readme = ler(caminho_readme) if os.path.exists(caminho_readme) else ""
    for arquivo in consultas():
        colunas, linhas = rodar(con, arquivo)
        with open(os.path.join(BASE, "resultados", arquivo.replace(".sql", ".csv")), "w",
                  encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(colunas)
            w.writerows(linhas)
        num = arquivo[:2]
        bloco = f"<!-- consulta:{num} -->\n{tabela_markdown(colunas, linhas)}\n<!-- /consulta:{num} -->"
        readme = re.sub(rf"<!-- consulta:{num} -->.*?<!-- /consulta:{num} -->", lambda _: bloco, readme, flags=re.S)
        print(f"{arquivo}: {len(linhas)} linhas")
    if readme:
        with open(caminho_readme, "w", encoding="utf-8", newline="\n") as f:
            f.write(readme)
    con.close()


if __name__ == "__main__":
    main()
