# Desafio 03 — O Mistério do Festival Ilha do Som

O festival Ilha do Som (São Luís, 14 e 15/11/2026) esgotou os ingressos, mas os bares e a praça de alimentação
tiveram prejuízo de ~25%. Cruzamos os relatos do público com as vendas por horário para achar a causa raiz.

## Squad

| Integrante | Trilha |
|---|---|
| Natacha Stephany Sousa da Silva | Ciência de Dados |
| Jeanderson Chaves Melo | Ciência de Dados |
| Jean Kaio da Silva Furtado | Ciência de Dados |
| João Matheus Araújo Braga Martins | Ciência de Dados |
| Sergio Murilo Santos da Silva | Ciência de Dados |
| Klemerson Sousa Mendes | Automação e AI |

## Ferramenta usada

**Python** (pandas, matplotlib, seaborn) em Jupyter Notebook: [`analise/analise.ipynb`](analise/analise.ipynb) (já executado).

**Planilha do squad:** [Planilha do squad – Desafio 03 (Festival Ilha do Som)](https://docs.google.com/spreadsheets/d/1d3iAO0x5l0-ynDqcG0X5OTloIj-ikMxHJZ7w0E9BDNs/edit?usp=sharing)
(abas Relatos, Vendas, Cruzamento com os mapas de calor, e Resumo preenchidas; gerada por
[`analise/gera_planilha_squad.py`](analise/gera_planilha_squad.py)).

## Estrutura

```
dados/vendas_original.csv   base de vendas como veio da produtora (134 linhas)
dados/relatos.csv           49 relatos do site (contrato de entrada)
dados/relatos_teste.csv     15 relatos inventados, usados para testar o passo a passo
dados/vendas_tratada.csv    vendas depois da limpeza (128 linhas)
dados/cruzamento.csv        vendas x relatos por setor e faixa (16 linhas)
dados/resumo.csv            os 5 campos da aba Resumo
analise/analise.ipynb       notebook executado
analise/requirements.txt    bibliotecas
analise/gera_planilha_squad.py   preenche a planilha do squad a partir de dados/
Planilha modelo do squad – Desafio 03 (Festival Ilha do Som).xlsx   planilha do squad preenchida (.xlsx)
imagens/                    mapas de calor e gráficos bônus
```

Para rodar de novo:

```bash
pip install -r analise/requirements.txt
cd analise && jupyter nbconvert --to notebook --execute --inplace analise.ipynb
```

## Como fizemos

1. **Tratamento das vendas:** padronizamos os setores (`bar central`, `Bar Principal`, `Praca de Alimentacao`) e as faixas
   (`20:00-22:00` → `20h - 22h`), convertemos `"R$ 1.239,64"` em número e removemos 6 linhas repetidas.
   Conferência: 128 linhas, 4 setores, 4 faixas, soma **R$ 225.993,47**, 339 transações recusadas.
2. **Preparação dos relatos:** criamos `faixa_horaria` a partir de `data_hora` (`pd.cut` nas horas 16/18/20/22/24) e
   separamos os **39 relatos de problema** (Fila, Estoque, Pagamento) dos 4 pontos de venda.
   **Teste:** antes dos relatos reais, montamos o passo a passo com 15 relatos inventados
   ([`dados/relatos_teste.csv`](dados/relatos_teste.csv)); o mesmo código, aplicado depois aos relatos reais,
   chega ao mesmo Resumo da análise.
3. **Cruzamento:** resumimos vendas e relatos por `setor` + `faixa_horaria` (`groupby`) e juntamos com
   `merge(how='left')` → 16 linhas (Bar Central, 16h - 18h = R$ 5.665,44, como na conferência).
4. **Mapas de calor:** `pivot_table` (setor × faixa) + `sns.heatmap`, um de vendas e um de relatos.
5. **Variação:** `groupby('setor').shift(1)` compara cada faixa com a anterior do mesmo local.
6. **Ponto crítico:** roteiro "Do mapa ao ponto crítico" — quadro com mais relatos e variação negativa — e confirmação
   com `estoque_zerado`, `transacoes_recusadas` e `caixas_abertos`.

## Mapas de calor

Cor forte = vendeu mais.

![Mapa de vendas](imagens/mapa_vendas.png)

Cor forte = mais reclamações.

![Mapa de relatos](imagens/mapa_relatos.png)

![Variação das vendas](imagens/mapa_variacao.png)

## Respostas

**1. Em qual horário e setor houve mais reclamação?**
Na **Praça de Alimentação, 20h - 22h**: **10** dos 39 relatos de problema. A faixa **20h - 22h** concentra
**22 de 39** relatos (56%) no festival todo.

**2. Qual foi o principal motivo das reclamações em cada local?**

| Local | Principal motivo | Relatos de problema |
|---|---|---|
| Bar Central | Fila (5) | 12 |
| Bar Lagoa | Fila e Pagamento empatados (3 cada) | 7 |
| Bar Palco Principal | Pagamento (4) | 9 |
| Praça de Alimentação | Estoque (5) | 11 |

**3. Onde e quando as reclamações coincidem com a queda nas vendas?**
Na **Praça de Alimentação, 20h - 22h**: o quadro com mais reclamações é também um em que as vendas **caíram 18,5%**
em relação às 18h - 20h (R$ 33.803,26 → R$ 27.538,66, menos R$ 6.264,60), em plena hora do jantar.
A base de vendas conta a mesma história dos relatos:

- `estoque_zerado = Sim` em **todos os 8 blocos** de 30 min da faixa nos dois dias (antes das 20h, nenhum);
- às **21h** as transações recusadas saltaram para **26 e 25** e as vendas do bloco caíram 75%–79%
  (perda estimada de **R$ 6.747** só nesse bloco);
- os caixas abertos caíram de 6 para 4 em parte da faixa.

A tag mais frequente no festival é **Fila** (14 de 39), mas o problema que mais custou dinheiro foi **Estoque**
na Praça de Alimentação, agravado pela queda do sistema de pagamento.

## Resumo (aba Resumo)

| campo | valor |
|---|---|
| ponto_critico | Praça de Alimentação, 20h - 22h |
| principal_motivo | Estoque |
| qtd_relatos_ponto_critico | 10 |
| variacao_vendas | -18,5% |
| recomendacoes | as 3 recomendações abaixo (1, 2 e 3), no mesmo texto da célula E2 |

## Recomendações para a diretoria

1) Reforçar o estoque e a reposição da Praça de Alimentação antes das 20h, priorizando os pratos regionais mais pedidos
(arroz de cuxá, camarão, peixe frito, caranguejo): o estoque zerou em todos os 8 blocos de 30 min entre 20h e 22h nos
dois dias e Estoque é o motivo de 4 dos 10 relatos do ponto crítico.

2) Montar contingência de pagamento na Praça de Alimentação para o pico das 21h (internet redundante, maquininhas com
4G/modo offline e caixa de fichas reserva): às 21h as transações recusadas saltaram para 26 e 25 e as vendas do bloco
caíram entre 75% e 79% em relação aos blocos vizinhos.

3) Manter os 6 caixas abertos e separar compra e retirada na Praça de Alimentação entre 20h e 22h: os caixas caíram de
6 para 4 nesse horário e os 3 relatos de Fila falam de espera longa e desistência de compra.

## Bônus

- **Média de estrelas:** relatos de problema têm média baixa em todo lugar; o pior é Bar Lagoa 22h - 00h (1,0).
  ![Média de estrelas](imagens/mapa_estrelas.png)
- **Autores:** 49 relatos de 49 autores diferentes — ninguém concentra reclamações.
- **Gráfico da noite:** o vale da Praça de Alimentação às 21h aparece nos dois dias.
  ![Gráfico da noite](imagens/grafico_noite.png)
- **Correlação** com a variação das vendas (12 quadros com faixa anterior): relatos de Estoque **-0,58**,
  relatos de problema **-0,35**, Pagamento **-0,30**, Fila **+0,09**. Mais relatos de estoque andam junto com queda nas vendas.
  ![Correlação](imagens/correlacao.png)
