# Contas a pagar e conciliação bancária em SQL

Análise do contas a pagar de uma empresa **fictícia** usando só **SQL** (SQLite): quanto está pago, vencido e a vencer, onde está o gasto, quem é pago atrasado, e se o que o sistema diz que pagou bate com o que saiu do banco.

Os dados são gerados por um script com semente fixa ([`gerar_dados.py`](gerar_dados.py)): 18 fornecedores, 6 centros de custo e 11 meses (jan a nov de 2026). Alguns problemas comuns de um financeiro foram colocados de propósito, para as consultas acharem:

- pagamentos atrasados, com multa de 2% e juros de 1% ao mês;
- títulos vencidos que ninguém pagou;
- **o mesmo título pago duas vezes**;
- tarifas bancárias e débitos sem identificação no extrato;
- um boleto pago no último dia, que o banco só compensa no dia seguinte.

Os [testes](tests/test_consultas.py) conferem se as consultas acham exatamente esses problemas e se os números fecham entre si (por exemplo: pago + vencido + a vencer = total dos títulos).

## Modelo de dados

```mermaid
erDiagram
    fornecedores  ||--o{ titulos    : emite
    centros_custo ||--o{ titulos    : paga
    titulos       ||--o{ pagamentos : "é quitado por"
    pagamentos    |o--o| extrato    : "concilia com"
    fornecedores { int id PK
                   text nome
                   text categoria
                   int prazo_dias
                   text forma_pagamento }
    titulos      { int id PK
                   int fornecedor_id FK
                   int centro_custo_id FK
                   text competencia
                   text emissao
                   text vencimento
                   int valor_centavos }
    pagamentos   { int id PK
                   int titulo_id FK
                   text data_pagamento
                   int valor_pago_centavos
                   text forma }
    extrato      { int id PK
                   text data
                   text historico
                   int valor_centavos }
```

- **Título** é uma conta a pagar (uma nota ou fatura). **Pagamento** é a saída do dinheiro. **Extrato** é o que o banco mostra.
- Dinheiro fica em **centavos inteiros** para não ter erro de arredondamento.
- A **competência** é o mês a que a despesa pertence, que pode ser diferente do mês em que ela foi paga.

## Como a conciliação funciona

A view [`vw_conciliacao`](sql/views.sql) casa cada pagamento com uma linha do extrato pela regra:

1. o valor tem que ser **exatamente** o mesmo;
2. a data pode variar **até 3 dias** (o boleto compensa no dia seguinte);
3. cada pagamento casa com uma linha só, e cada linha com um pagamento só (`ROW_NUMBER`). No empate, vence a linha mais próxima que vem no mesmo dia ou depois do pagamento.

O que sobra dos dois lados é o que precisa de alguém olhando. Atenção: **a conciliação não pega pagamento duplicado**, porque o sistema e o banco registraram os dois. Por isso existe a consulta 08.

## Resultados

Data de corte: 30/11/2026. As tabelas abaixo são escritas pelo [`rodar.py`](rodar.py) a partir das consultas em [`sql/`](sql).

### 01. Na data de corte, quanto está pago, vencido e a vencer?
[`01_resumo_por_status.sql`](sql/01_resumo_por_status.sql) · `CASE`, `EXISTS`, `SUM() OVER ()` para a porcentagem

<!-- consulta:01 -->
| status | titulos | valor (R$) | % do valor |
|---|---:|---:|---:|
| Pago | 188 | 2.035.538,76 | 93,3 |
| Vencido | 3 | 10.645,97 | 0,5 |
| A vencer | 15 | 134.655,64 | 6,2 |
<!-- /consulta:01 -->

### 02. Quanto foi gasto por mês, e quanto variou?
[`02_evolucao_mensal.sql`](sql/02_evolucao_mensal.sql) · `LAG` para comparar com o mês anterior e média móvel de 3 meses

<!-- consulta:02 -->
| competencia | valor (R$) | variacao % | media 3 meses (R$) |
|---|---:|---:|---:|
| 2026-01 | 161.536,77 | — | 161.536,77 |
| 2026-02 | 173.807,69 | 7,6 | 167.672,23 |
| 2026-03 | 192.906,47 | 11,0 | 176.083,64 |
| 2026-04 | 220.073,27 | 14,1 | 195.595,81 |
| 2026-05 | 172.272,14 | -21,7 | 195.083,96 |
| 2026-06 | 204.206,68 | 18,5 | 198.850,70 |
| 2026-07 | 192.508,82 | -5,7 | 189.662,55 |
| 2026-08 | 221.968,60 | 15,3 | 206.228,03 |
| 2026-09 | 204.438,09 | -7,9 | 206.305,17 |
| 2026-10 | 256.989,52 | 25,7 | 227.798,74 |
| 2026-11 | 180.132,32 | -29,9 | 213.853,31 |
<!-- /consulta:02 -->

### 03. Qual área gasta mais?
[`03_gasto_por_centro_de_custo.sql`](sql/03_gasto_por_centro_de_custo.sql) · `JOIN`, `GROUP BY`, participação no total

<!-- consulta:03 -->
| centro de custo | titulos | valor (R$) | % do total | media mensal (R$) |
|---|---:|---:|---:|---:|
| Marketing | 39 | 749.252,46 | 34,4 | 68.113,86 |
| Facilities | 55 | 527.965,59 | 24,2 | 47.996,87 |
| Pessoas | 15 | 489.826,68 | 22,5 | 44.529,70 |
| Financeiro | 17 | 161.187,27 | 7,4 | 14.653,39 |
| Tecnologia | 33 | 150.644,81 | 6,9 | 13.694,98 |
| Administrativo | 47 | 101.963,56 | 4,7 | 9.269,41 |
<!-- /consulta:03 -->

### 04. Aging: há quanto tempo está vencido o que ninguém pagou?
[`04_aging_em_aberto.sql`](sql/04_aging_em_aberto.sql) · faixas com `CASE` e diferença de datas com `julianday`

<!-- consulta:04 -->
| faixa | titulos | valor (R$) | % |
|---|---:|---:|---:|
| A vencer | 15 | 134.655,64 | 92,7 |
| Vencido de 1 a 30 dias | 1 | 2.136,80 | 1,5 |
| Vencido de 31 a 60 dias | 1 | 1.248,53 | 0,9 |
| Vencido há mais de 90 dias | 1 | 7.260,64 | 5,0 |
<!-- /consulta:04 -->

### 05. Quem é pago atrasado, e quanto isso custa?
[`05_atrasos_e_juros.sql`](sql/05_atrasos_e_juros.sql) · `ROW_NUMBER` para ignorar os pagamentos duplicados

<!-- consulta:05 -->
| fornecedor | pagamentos | pagos com atraso | % com atraso | atraso medio dias | multa e juros (R$) |
|---|---:|---:|---:|---:|---:|
| Benefícios Mu | 11 | 2 | 18,2 | 16,5 | 2.173,97 |
| Imobiliária Ômega | 11 | 3 | 27,3 | 14,3 | 2.081,33 |
| Consultoria Xi | 5 | 2 | 40,0 | 9,0 | 1.180,62 |
| Agência Lambda | 18 | 2 | 11,1 | 13,5 | 359,89 |
| Advocacia Eta | 8 | 1 | 12,5 | 22,0 | 312,76 |
| Limpeza Sigma | 10 | 2 | 20,0 | 14,0 | 222,93 |
| Segurança Kappa | 10 | 1 | 10,0 | 1,0 | 159,13 |
| Fretes Pi | 18 | 3 | 16,7 | 14,0 | 97,71 |
| Águas do Vale | 11 | 2 | 18,2 | 16,0 | 51,89 |
| Telecom Gama | 11 | 1 | 9,1 | 21,0 | 50,49 |
| Papelaria Iota | 15 | 1 | 6,7 | 23,0 | 25,39 |
<!-- /consulta:05 -->

### 06. A conciliação fecha?
[`06_conciliacao_resumo.sql`](sql/06_conciliacao_resumo.sql) · `UNION ALL` com os dois lados que sobraram

<!-- consulta:06 -->
| situacao | linhas | valor (R$) |
|---|---:|---:|
| Conciliado (sistema = banco) | 190 | 2.084.533,51 |
| Pago no sistema, ainda fora do extrato | 1 | 6.057,97 |
| Saída no extrato sem pagamento no sistema | 53 | 11.357,04 |
<!-- /consulta:06 -->

### 07. O que saiu do banco e não está no sistema?
[`07_extrato_sem_par.sql`](sql/07_extrato_sem_par.sql) · cada tipo de diferença sugere uma ação

<!-- consulta:07 -->
| tipo | acao | linhas | valor (R$) |
|---|---|---:|---:|
| Débito sem identificação | Investigar com o banco e as áreas | 2 | 9.948,14 |
| Tarifa bancária | Lançar como despesa bancária | 51 | 1.408,90 |
<!-- /consulta:07 -->

### 08. Algum título foi pago duas vezes?
[`08_pagamentos_duplicados.sql`](sql/08_pagamentos_duplicados.sql) · `GROUP BY` + `HAVING COUNT(*) > 1`

<!-- consulta:08 -->
| titulo | fornecedor | valor titulo (R$) | vezes pago | primeiro pagamento | ultimo pagamento | pago a mais (R$) |
|---:|---|---:|---:|---|---|---:|
| 186 | Benefícios Mu | 42.019,00 | 2 | 2026-10-23 | 2026-10-25 | 42.019,00 |
| 167 | Licenças Beta Software | 3.168,76 | 2 | 2026-11-17 | 2026-11-19 | 3.168,76 |
| 110 | Licenças Beta Software | 3.148,85 | 2 | 2026-08-13 | 2026-08-15 | 3.148,85 |
<!-- /consulta:08 -->

### 09. Curva ABC: poucos fornecedores concentram o gasto?
[`09_curva_abc_fornecedores.sql`](sql/09_curva_abc_fornecedores.sql) · soma acumulada com `SUM() OVER (ORDER BY ...)`

<!-- consulta:09 -->
| fornecedor | valor (R$) | % | % acumulado | classe |
|---|---:|---:|---:|---|
| Benefícios Mu | 463.399,83 | 21,2 | 21,2 | A |
| Agência Lambda | 353.778,61 | 16,2 | 37,5 | A |
| Imobiliária Ômega | 308.000,00 | 14,1 | 51,6 | A |
| Mídia Digital Theta | 245.957,63 | 11,3 | 62,9 | A |
| Eventos Épsilon | 149.516,22 | 6,9 | 69,7 | A |
| Consultoria Xi | 100.687,27 | 4,6 | 74,3 | A |
| Nuvem Alfa Serviços de TI | 95.066,24 | 4,4 | 78,7 | A |
| Segurança Kappa | 86.347,61 | 4,0 | 82,7 | A |
| Energia Delta | 71.855,31 | 3,3 | 86,0 | B |
| Advocacia Eta | 61.367,56 | 2,8 | 88,8 | B |
| Contabilidade Zeta | 60.500,00 | 2,8 | 91,5 | B |
| Limpeza Sigma | 49.305,37 | 2,3 | 93,8 | B |
| Licenças Beta Software | 34.654,02 | 1,6 | 95,4 | B |
| Treinamentos Nu | 26.426,85 | 1,2 | 96,6 | C |
| Fretes Pi | 24.805,23 | 1,1 | 97,7 | C |
| Telecom Gama | 20.924,55 | 1,0 | 98,7 | C |
| Papelaria Iota | 15.790,77 | 0,7 | 99,4 | C |
| Águas do Vale | 12.457,30 | 0,6 | 100,0 | C |
<!-- /consulta:09 -->

## O que os números mostram

- **O maior risco é o pagamento duplicado**, não o atraso: um único vale-refeição pago duas vezes (R$ 42.019,00) custou mais de 6 vezes o total de multas e juros do ano (R$ 6.716,11). E ele passa pela conciliação sem aparecer.
- A conciliação deixa pouca coisa sem par: tarifas (que só precisam ser lançadas como despesa), dois débitos que ninguém reconhece e um boleto que ainda vai compensar.
- **Marketing** é o centro de custo que mais gasta (34%), e 8 dos 18 fornecedores (classe A) concentram 83% do valor: é onde negociar dá mais retorno.

## Como rodar

Só precisa de Python 3.10 ou mais novo (nenhuma biblioteca extra).

```bash
python gerar_dados.py                    # cria os CSVs em data/
python rodar.py                          # monta financeiro.db, roda as consultas e atualiza este README
python -m unittest discover -s tests -v  # confere se os números fecham
```

Para explorar à mão, abra o `financeiro.db` no [DB Browser for SQLite](https://sqlitebrowser.org/) ou no DBeaver.

## Estrutura

```
gerar_dados.py      dados fictícios com semente fixa
rodar.py            monta o banco, roda as consultas e escreve os resultados
sql/schema.sql      tabelas, chaves e regras (CHECK)
sql/views.sql       a regra da conciliação
sql/01..09_*.sql    uma pergunta por arquivo
data/               CSVs gerados
resultados/         saída de cada consulta em CSV
tests/              testes com unittest
```

**Tecnologias:** SQL (SQLite) com CTEs, window functions (`ROW_NUMBER`, `LAG`, `SUM OVER`), `CASE`, views e restrições `CHECK`; Python (`sqlite3`, `csv`, `unittest`); GitHub Actions rodando os testes a cada push.

<sub>Dados fictícios: empresa e fornecedores são inventados. Feito com o Claude Code como apoio na escrita e na revisão do código.</sub>
