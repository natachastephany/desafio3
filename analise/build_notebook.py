"""Gera analise/analise.ipynb a partir das células abaixo.

Uso: .venv/Scripts/python analise/build_notebook.py
Depois: .venv/Scripts/jupyter nbconvert --to notebook --execute --inplace analise/analise.ipynb
"""
from pathlib import Path

import nbformat as nbf

cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Desafio 03 — O Mistério do Festival Ilha do Som

**Trilha:** Ciência de Dados · **Ferramenta:** Python (pandas, matplotlib, seaborn)

O festival (14 e 15/11/2026, São Luís) esgotou os ingressos, mas bares e praça de alimentação tiveram ~25% de prejuízo.
Objetivo: cruzar os **relatos do público** com as **vendas por horário** para achar a causa raiz e montar a aba **Resumo**.

Etapas (Passo 3 do desafio):

1. Tratar as vendas
2. Preparar os relatos (2.1: teste com relatos inventados)
3. Cruzar as duas bases
4. Mapas de calor
5. Variação das vendas
6. Ponto crítico, respostas e Resumo
7. Bônus
""")

code("""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

DADOS = Path('../dados')
IMAGENS = Path('../imagens')
IMAGENS.mkdir(exist_ok=True)

SETORES = ['Bar Central', 'Bar Lagoa', 'Bar Palco Principal', 'Praça de Alimentação']
FAIXAS = ['16h - 18h', '18h - 20h', '20h - 22h', '22h - 00h']
PROBLEMAS = ['Fila', 'Estoque', 'Pagamento']

pd.set_option('display.width', 200)
pd.set_option('display.max_columns', 30)
sns.set_theme(style='white')
""")

# ---------------------------------------------------------------- 1
md("""
## 1. Tratar as vendas

A base veio da produtora com problemas:

- setores escritos de formas diferentes (`bar central`, `Bar Principal`, `Praca de Alimentacao`);
- faixas horárias em dois formatos (`20:00-22:00` × `20h - 22h`);
- valor em texto (`"R$ 1.239,64"`);
- linhas repetidas;
- `estoque_zerado` com `Sim`/`SIM`/`Não`/`NÃO`.
""")

code("""
vendas_original = pd.read_csv(DADOS / 'vendas_original.csv')
print('linhas antes da limpeza:', len(vendas_original))
print(vendas_original['setor'].value_counts(), '\\n')
print(vendas_original['faixa_horaria'].value_counts())
vendas_original.head()
""")

code("""
vendas = vendas_original.copy()

# padroniza os nomes dos setores
vendas['setor'] = vendas['setor'].str.strip().replace({
    'bar central': 'Bar Central',
    'Bar Principal': 'Bar Palco Principal',
    'Praca de Alimentacao': 'Praça de Alimentação',
})

# padroniza as faixas horárias
vendas['faixa_horaria'] = vendas['faixa_horaria'].str.strip().replace({
    '16:00-18:00': '16h - 18h', '18:00-20:00': '18h - 20h',
    '20:00-22:00': '20h - 22h', '22:00-00:00': '22h - 00h',
})

# estoque_zerado: Sim/Não padronizado
vendas['estoque_zerado'] = vendas['estoque_zerado'].str.strip().str.capitalize()

# remove linhas repetidas (depois de padronizar, para pegar as cópias escritas diferente)
vendas = vendas.drop_duplicates().reset_index(drop=True)

# "R$ 1.100,11" -> 1100.11
vendas['valor_vendido'] = (vendas['valor_vendido']
    .str.replace('R$', '', regex=False).str.strip()
    .str.replace('.', '', regex=False)
    .str.replace(',', '.', regex=False)
    .astype(float))

vendas['data'] = pd.to_datetime(vendas['data'], format='%d/%m/%Y')
vendas.head()
""")

md("### Números de conferência (aba LEIA-ME)")

code("""
conferencia = pd.DataFrame({
    'esperado': [128, 4, 4, 225993.47, 339],
    'obtido': [len(vendas), vendas['setor'].nunique(), vendas['faixa_horaria'].nunique(),
               round(vendas['valor_vendido'].sum(), 2), vendas['transacoes_recusadas'].sum()],
}, index=['linhas', 'setores', 'faixas', 'soma valor_vendido', 'soma transacoes_recusadas'])
conferencia['ok'] = conferencia['esperado'] == conferencia['obtido']
assert conferencia['ok'].all(), conferencia
print(sorted(vendas['setor'].unique()))
print(sorted(vendas['faixa_horaria'].unique()))
conferencia
""")

code("""
saida = vendas.copy()
saida['data'] = saida['data'].dt.strftime('%d/%m/%Y')
saida.to_csv(DADOS / 'vendas_tratada.csv', index=False)
print('salvo: dados/vendas_tratada.csv', saida.shape)
""")

# ---------------------------------------------------------------- 2
md("""
## 2. Preparar os relatos

`dados/relatos.csv` segue o contrato de entrada (`id_relato, autor, data_hora, estrelas, local, tag, comentario`):
são as 49 mensagens da página de feedback do site, no mesmo formato que a Automação grava na aba Relatos.

Criamos `hora` e `faixa_horaria` a partir de `data_hora` e separamos os **relatos de problema**
(Fila, Estoque, Pagamento) dos 4 pontos de venda.
""")

code("""
relatos = pd.read_csv(DADOS / 'relatos.csv', dtype={'id_relato': str})
relatos['data_hora'] = pd.to_datetime(relatos['data_hora'], format='%d/%m/%Y às %H:%M')
relatos['dia'] = relatos['data_hora'].dt.strftime('%d/%m')
relatos['hora'] = relatos['data_hora'].dt.hour
relatos['faixa_horaria'] = pd.cut(relatos['hora'], bins=[16, 18, 20, 22, 24], right=False,
                                  labels=FAIXAS).astype(str)
print('total de relatos:', len(relatos))
print(relatos['tag'].value_counts(), '\\n')
print(relatos['local'].value_counts())
relatos.head()
""")

md("""
Atenção: relatos antes das 16h não existem para pontos de venda (o de 17:20 é da Entrada).
Os relatos fora dos 4 pontos de venda (palcos, Entrada, Saída, Área Kids) são todos Elogio/Outro.
""")

code("""
problemas = relatos[relatos['tag'].isin(PROBLEMAS) & relatos['local'].isin(SETORES)].copy()
problemas = problemas.rename(columns={'local': 'setor'})
print('relatos de problema nos pontos de venda:', len(problemas), '(conferência: 39)')
assert len(problemas) == 39
problemas['faixa_horaria'].value_counts().reindex(FAIXAS, fill_value=0)
""")

md("""
### 2.1 Teste com relatos inventados

Enquanto a Automação coletava os relatos, montamos o passo a passo com **15 relatos inventados**
(`dados/relatos_teste.csv`, todos marcados com `[TESTE]`), no mesmo formato do contrato de entrada.

O passo a passo virou três funções — preparar os relatos, cruzar com as vendas e seguir o roteiro
"Do mapa ao ponto crítico" — para depois aplicar **exatamente o mesmo código** aos relatos reais
(a conferência está no fim da etapa 6).

Os relatos de teste foram pensados para exercitar o roteiro: o quadro com mais relatos (Bar Central, 20h - 22h)
teve vendas em alta, então o roteiro precisa pular para o próximo quadro.
""")

code("""
def preparar_relatos(relatos_brutos):
    \"\"\"data_hora -> faixa_horaria; só Fila/Estoque/Pagamento dos 4 pontos de venda; local -> setor.\"\"\"
    r = relatos_brutos.copy()
    r['data_hora'] = pd.to_datetime(r['data_hora'], format='%d/%m/%Y às %H:%M')
    r['faixa_horaria'] = pd.cut(r['data_hora'].dt.hour, bins=[16, 18, 20, 22, 24], right=False,
                                labels=FAIXAS).astype(str)
    r = r[r['tag'].isin(PROBLEMAS) & r['local'].isin(SETORES)]
    return r.rename(columns={'local': 'setor'})


def cruzar(vendas, problemas):
    \"\"\"Resume vendas e relatos por setor + faixa, junta e calcula a variação vs. faixa anterior.\"\"\"
    chaves = ['setor', 'faixa_horaria']
    v = vendas.groupby(chaves, as_index=False).agg(valor_vendido=('valor_vendido', 'sum'))
    p = problemas.groupby(chaves, as_index=False).agg(relatos_problema=('id_relato', 'count'))
    c = v.merge(p, on=chaves, how='left').fillna({'relatos_problema': 0})
    c['relatos_problema'] = c['relatos_problema'].astype(int)
    c['faixa_horaria'] = pd.Categorical(c['faixa_horaria'], FAIXAS, ordered=True)
    c = c.sort_values(chaves).reset_index(drop=True)
    c['venda_faixa_anterior'] = c.groupby('setor')['valor_vendido'].shift(1)
    c['variacao'] = (c['valor_vendido'] / c['venda_faixa_anterior'] - 1) * 100
    return c


def achar_ponto_critico(cruzado, problemas):
    \"\"\"Roteiro: do quadro com mais relatos para o próximo, até achar um com vendas em queda.\"\"\"
    ranking = cruzado[cruzado['relatos_problema'] > 0].sort_values(
        ['relatos_problema', 'variacao'], ascending=[False, True])
    for _, q in ranking.iterrows():
        if pd.notna(q['variacao']) and q['variacao'] < 0:
            rel = problemas[(problemas['setor'] == q['setor']) &
                            (problemas['faixa_horaria'] == q['faixa_horaria'])]
            return {'ponto_critico': f"{q['setor']}, {q['faixa_horaria']}",
                    'principal_motivo': rel['tag'].value_counts().idxmax(),
                    'qtd_relatos_ponto_critico': len(rel),
                    'variacao_vendas': f"{q['variacao']:.1f}%".replace('.', ',')}
    return None
""")

code("""
relatos_teste = pd.read_csv(DADOS / 'relatos_teste.csv', dtype={'id_relato': str})
problemas_teste = preparar_relatos(relatos_teste)
cruzado_teste = cruzar(vendas, problemas_teste)
print('relatos de teste:', len(relatos_teste), '| de problema nos pontos de venda:', len(problemas_teste))
cruzado_teste.query('relatos_problema > 0').sort_values('relatos_problema', ascending=False).round(1)
""")

code("""
resultado_teste = achar_ponto_critico(cruzado_teste, problemas_teste)
assert resultado_teste['ponto_critico'] == 'Bar Lagoa, 22h - 00h'  # Bar Central 20h-22h foi pulado (vendas +84,7%)
pd.Series(resultado_teste, name='Resumo com relatos de TESTE (não é a resposta)')
""")

# ---------------------------------------------------------------- 3
md("""
## 3. Cruzar as duas bases

As duas bases têm várias linhas por setor + faixa, então primeiro resumimos cada uma
(`groupby`) e depois juntamos os resumos com `merge(how='left')` — horários sem reclamação ficam com 0.
""")

code("""
chaves = ['setor', 'faixa_horaria']

vendas_resumo = vendas.groupby(chaves, as_index=False).agg(
    valor_vendido=('valor_vendido', 'sum'),
    transacoes_recusadas=('transacoes_recusadas', 'sum'),
    media_caixas_abertos=('caixas_abertos', 'mean'),
    blocos_estoque_zerado=('estoque_zerado', lambda s: (s == 'Sim').sum()),
)

relatos_resumo = problemas.groupby(chaves, as_index=False).agg(
    relatos_problema=('id_relato', 'count'),
    relatos_fila=('tag', lambda s: (s == 'Fila').sum()),
    relatos_estoque=('tag', lambda s: (s == 'Estoque').sum()),
    relatos_pagamento=('tag', lambda s: (s == 'Pagamento').sum()),
    media_estrelas=('estrelas', 'mean'),
)

cruzado = pd.merge(vendas_resumo, relatos_resumo, on=chaves, how='left')
cols_contagem = ['relatos_problema', 'relatos_fila', 'relatos_estoque', 'relatos_pagamento']
cruzado[cols_contagem] = cruzado[cols_contagem].fillna(0).astype(int)

# mantém a ordem da aba Cruzamento da planilha modelo
cruzado['setor'] = pd.Categorical(cruzado['setor'], SETORES, ordered=True)
cruzado['faixa_horaria'] = pd.Categorical(cruzado['faixa_horaria'], FAIXAS, ordered=True)
cruzado = cruzado.sort_values(chaves).reset_index(drop=True)

assert len(cruzado) == 16
bc16 = cruzado.query("setor == 'Bar Central' and faixa_horaria == '16h - 18h'")['valor_vendido'].item()
print(f'Conferência Bar Central, 16h - 18h: R$ {bc16:,.2f} (esperado R$ 5.665,44)')
assert round(bc16, 2) == 5665.44
cruzado
""")

# ---------------------------------------------------------------- 4
md("""
## 4. Mapas de calor

Local nas linhas, faixa horária nas colunas. Legenda: **cor forte = vendeu mais** (vendas) e
**cor forte = mais reclamações** (relatos).
""")

code("""
mapa_vendas = cruzado.pivot_table(index='setor', columns='faixa_horaria', values='valor_vendido',
                                  aggfunc='sum', observed=False)
mapa_relatos = cruzado.pivot_table(index='setor', columns='faixa_horaria', values='relatos_problema',
                                   aggfunc='sum', observed=False)

fig, ax = plt.subplots(figsize=(9, 4.5))
rotulos = mapa_vendas.map(lambda v: f'{v:,.0f}'.replace(',', '.'))  # 33.803 (formato brasileiro)
sns.heatmap(mapa_vendas, annot=rotulos, fmt='', cmap='Oranges', linewidths=.5,
            cbar_kws={'label': 'R$ vendidos (cor forte = vendeu mais)'}, ax=ax)
ax.set_title('Vendas por setor e faixa horária (R$, 14 + 15/11)')
ax.set_xlabel('faixa horária'); ax.set_ylabel('')
plt.tight_layout()
plt.savefig(IMAGENS / 'mapa_vendas.png', dpi=150)
plt.show()
""")

code("""
fig, ax = plt.subplots(figsize=(9, 4.5))
sns.heatmap(mapa_relatos, annot=True, fmt='.0f', cmap='Reds', linewidths=.5,
            cbar_kws={'label': 'relatos de problema (cor forte = mais reclamações)'}, ax=ax)
ax.set_title('Relatos de problema (Fila, Estoque, Pagamento) por setor e faixa horária')
ax.set_xlabel('faixa horária'); ax.set_ylabel('')
plt.tight_layout()
plt.savefig(IMAGENS / 'mapa_relatos.png', dpi=150)
plt.show()
""")

# ---------------------------------------------------------------- 5
md("""
## 5. Variação das vendas

Compara cada faixa com a faixa anterior **do mesmo local** (`groupby('setor').shift(1)`).
Negativo = as vendas caíram. A primeira faixa (16h - 18h) não tem faixa anterior.
""")

code("""
cruzado = cruzado.sort_values(chaves).reset_index(drop=True)
cruzado['venda_faixa_anterior'] = cruzado.groupby('setor', observed=True)['valor_vendido'].shift(1)
cruzado['variacao'] = ((cruzado['valor_vendido'] / cruzado['venda_faixa_anterior'] - 1) * 100).round(1)

colunas_cruzamento = ['setor', 'faixa_horaria', 'valor_vendido', 'transacoes_recusadas',
                      'relatos_problema', 'relatos_estoque', 'media_estrelas',
                      'venda_faixa_anterior', 'variacao']
cruzado[colunas_cruzamento + ['relatos_fila', 'relatos_pagamento',
                              'media_caixas_abertos', 'blocos_estoque_zerado']]
""")

code("""
mapa_variacao = cruzado.pivot_table(index='setor', columns='faixa_horaria', values='variacao',
                                    aggfunc='sum', observed=False, dropna=False)
mapa_variacao[FAIXAS[0]] = float('nan')
fig, ax = plt.subplots(figsize=(9, 4.5))
sns.heatmap(mapa_variacao, annot=True, fmt='+.1f', cmap='RdYlGn', center=0, linewidths=.5,
            cbar_kws={'label': 'variação vs. faixa anterior (%)'}, ax=ax)
ax.set_title('Variação das vendas em relação à faixa anterior (%)')
ax.set_xlabel('faixa horária'); ax.set_ylabel('')
plt.tight_layout()
plt.savefig(IMAGENS / 'mapa_variacao.png', dpi=150)
plt.show()
""")

code("""
cruzado[colunas_cruzamento].to_csv(DADOS / 'cruzamento.csv', index=False)
print('salvo: dados/cruzamento.csv')
""")

# ---------------------------------------------------------------- 6
md("""
## 6. Do mapa ao ponto crítico

Roteiro do tutorial:

1. Começar pelo quadro com **mais relatos de problema**.
2. Se a variação for **negativa**, é o ponto crítico.
3. Se for positiva (ou não houver faixa anterior), passar ao próximo quadro mais forte.
4. `principal_motivo` = tag mais frequente ali; `qtd_relatos_ponto_critico` = total Fila + Estoque + Pagamento.
5. Confirmar com `estoque_zerado`, `transacoes_recusadas` e `caixas_abertos` da base de vendas.

Desempate (mesmo número de relatos): maior queda de vendas primeiro.
""")

code("""
ranking = cruzado.sort_values(['relatos_problema', 'variacao'], ascending=[False, True])
decisoes = []
ponto = None
for _, linha in ranking.iterrows():
    if linha['relatos_problema'] == 0:
        break
    if ponto is not None:
        decisao = 'não precisa olhar'
    elif pd.isna(linha['variacao']):
        decisao = 'sem faixa anterior: próximo'
    elif linha['variacao'] < 0:
        decisao = 'PONTO CRÍTICO'
        ponto = linha
    else:
        decisao = 'vendas subiram: próximo'
    decisoes.append({'setor': linha['setor'], 'faixa_horaria': linha['faixa_horaria'],
                     'relatos_problema': linha['relatos_problema'],
                     'venda_anterior': linha['venda_faixa_anterior'], 'venda': linha['valor_vendido'],
                     'variacao_%': linha['variacao'], 'decisao': decisao})
pd.DataFrame(decisoes)
""")

code("""
setor_pc, faixa_pc = ponto['setor'], ponto['faixa_horaria']
relatos_pc = problemas[(problemas['setor'] == setor_pc) & (problemas['faixa_horaria'] == faixa_pc)]
print(f'Ponto crítico: {setor_pc}, {faixa_pc}')
print(relatos_pc['tag'].value_counts(), '\\n')
relatos_pc[['id_relato', 'autor', 'data_hora', 'estrelas', 'tag', 'comentario']]
""")

md("### Confirmação com a base de vendas (blocos de 30 min no ponto crítico e na faixa anterior)")

code("""
idx = FAIXAS.index(faixa_pc)
faixas_olhar = FAIXAS[max(idx - 1, 0): idx + 1]
detalhe = vendas[(vendas['setor'] == setor_pc) & (vendas['faixa_horaria'].isin(faixas_olhar))]
detalhe[['data', 'horario', 'faixa_horaria', 'caixas_abertos', 'qtd_vendas', 'valor_vendido',
         'transacoes_recusadas', 'estoque_zerado']]
""")

code("""
comparativo = (vendas.groupby(['setor', 'faixa_horaria'])
               .agg(valor=('valor_vendido', 'sum'),
                    recusadas=('transacoes_recusadas', 'sum'),
                    caixas=('caixas_abertos', 'mean'),
                    estoque_zerado=('estoque_zerado', lambda s: (s == 'Sim').sum()))
               .round(1))
comparativo.loc[setor_pc]
""")

md("""
O que a base de vendas mostra no ponto crítico:

- **Estoque:** `estoque_zerado = Sim` em **todos** os 8 blocos de 30 min das 20h às 22h (nos dois dias) — antes das 20h, nenhum.
- **Pagamento:** às **21h** dos dois dias as transações recusadas saltam para 26 e 25 e as vendas do bloco despencam.
- **Fila:** os caixas abertos caem de 6 para 4 em parte da faixa (20h30 do dia 14 e 20h do dia 15).

Quanto o bloco das 21h perdeu em relação à média dos blocos vizinhos (20h30 e 21h30):
""")

code("""
pc = vendas[(vendas['setor'] == setor_pc)].set_index(['data', 'horario'])['valor_vendido']
perdas = []
for dia in vendas['data'].unique():
    vizinhos = pc.loc[(dia, ['20:30', '21:30'])].mean()
    real = pc.loc[(dia, '21:00')]
    perdas.append({'dia': pd.Timestamp(dia).strftime('%d/%m'), 'media_vizinhos': round(vizinhos, 2),
                   'venda_21h': real, 'perda_estimada': round(vizinhos - real, 2),
                   'queda_%': round((real / vizinhos - 1) * 100, 1)})
perdas = pd.DataFrame(perdas)
print(f"Perda estimada só no bloco das 21h (2 dias): R$ {perdas['perda_estimada'].sum():,.2f}")
perdas
""")

md("## Respostas às 3 perguntas")

code("""
# Pergunta 1: horário e setor com mais reclamação
top = cruzado.sort_values('relatos_problema', ascending=False).head(5)
print('P1 - quadros com mais relatos de problema:')
print(top[['setor', 'faixa_horaria', 'relatos_problema']].to_string(index=False))
print('\\nPor faixa horária:', problemas['faixa_horaria'].value_counts().reindex(FAIXAS, fill_value=0).to_dict())
print('Por setor:', problemas['setor'].value_counts().to_dict())
""")

code("""
# Pergunta 2: principal motivo em cada local
motivos = pd.crosstab(problemas['setor'], problemas['tag']).reindex(SETORES)
motivos['principal_motivo'] = motivos[PROBLEMAS].idxmax(axis=1)
motivos['empate'] = motivos[PROBLEMAS].eq(motivos[PROBLEMAS].max(axis=1), axis=0).sum(axis=1) > 1
print('No festival inteiro:', problemas['tag'].value_counts().to_dict())
motivos
""")

code("""
# Pergunta 3: onde reclamações coincidem com queda nas vendas
queda = cruzado[(cruzado['relatos_problema'] > 0) & (cruzado['variacao'] < 0)]
queda[['setor', 'faixa_horaria', 'relatos_problema', 'relatos_fila', 'relatos_estoque',
       'relatos_pagamento', 'variacao', 'transacoes_recusadas', 'blocos_estoque_zerado']]
""")

md("## Resumo (contrato de saída)")

md("""
**Recomendações** (escritas a partir dos números acima: uma ação, o local, o horário e o número que justifica).
""")

code("""
RECOMENDACOES = (
    '1) Reforçar o estoque e a reposição da Praça de Alimentação antes das 20h, priorizando os pratos '
    'regionais mais pedidos (arroz de cuxá, camarão, peixe frito, caranguejo): o estoque zerou em todos os '
    '8 blocos de 30 min entre 20h e 22h nos dois dias e Estoque é o motivo de 4 dos 10 relatos do ponto crítico.\\n'
    '2) Montar contingência de pagamento na Praça de Alimentação para o pico das 21h (internet redundante, '
    'maquininhas com 4G/modo offline e caixa de fichas reserva): às 21h as transações recusadas saltaram '
    'para 26 e 25 e as vendas do bloco caíram entre 75% e 79% em relação aos blocos vizinhos.\\n'
    '3) Manter os 6 caixas abertos e separar compra e retirada na Praça de Alimentação entre 20h e 22h: '
    'os caixas caíram de 6 para 4 nesse horário e os 3 relatos de Fila falam de espera longa e desistência de compra.'
)
print(RECOMENDACOES)
""")

code("""
if pd.isna(ponto['venda_faixa_anterior']):
    variacao_pc = 'sem faixa anterior'
else:
    v = (ponto['valor_vendido'] / ponto['venda_faixa_anterior'] - 1) * 100
    variacao_pc = f'{v:.1f}%'.replace('.', ',')
contagem_pc = relatos_pc['tag'].value_counts()

resumo = pd.DataFrame([{
    'ponto_critico': f'{setor_pc}, {faixa_pc}',
    'principal_motivo': contagem_pc.idxmax(),
    'qtd_relatos_ponto_critico': len(relatos_pc),
    'variacao_vendas': variacao_pc,
    'recomendacoes': RECOMENDACOES,
}])
resumo.to_csv(DADOS / 'resumo.csv', index=False)
resumo.T
""")

md("""
**Conferência:** as funções montadas no teste (etapa 2.1), aplicadas agora aos relatos reais,
chegam ao mesmo Resumo da análise passo a passo.
""")

code("""
resultado_real = achar_ponto_critico(cruzar(vendas, preparar_relatos(pd.read_csv(DADOS / 'relatos.csv'))),
                                     preparar_relatos(pd.read_csv(DADOS / 'relatos.csv')))
esperado = resumo.drop(columns='recomendacoes').iloc[0].to_dict()
assert resultado_real == esperado, (resultado_real, esperado)
pd.DataFrame({'funções do teste': resultado_real, 'passo a passo': esperado})
""")

md("""
### Conclusão

- **P1 — mais reclamação:** **Praça de Alimentação, 20h - 22h**, com **10** dos 39 relatos de problema.
  No festival todo, a faixa **20h - 22h** concentra **22 de 39** relatos (56%).
- **P2 — motivo por local:** Bar Central → **Fila** (5 de 12); Bar Lagoa → **Fila** e **Pagamento** empatados (3 cada, de 7);
  Bar Palco Principal → **Pagamento** (4 de 9); Praça de Alimentação → **Estoque** (5 de 11).
- **P3 — onde custou dinheiro:** no quadro mais forte do mapa de relatos, a **Praça de Alimentação às 20h - 22h**, as vendas
  caíram **18,5%** (R$ 33.803,26 → R$ 27.538,66, menos R$ 6.264,60) justamente na hora do jantar. Ali o estoque zerou
  em todos os blocos e o sistema de pagamento caiu às 21h nos dois dias (perda estimada de R$ 6.747 só nesse bloco).
  O principal motivo dos relatos no ponto crítico é **Estoque** (4 de 10).
- A tag mais frequente no festival inteiro é **Fila** (14), mas não é ela que mais custou: o ponto crítico é dominado por
  **Estoque**, agravado por **Pagamento**.
""")

# ---------------------------------------------------------------- 7
md("## 7. Bônus")

md("### Média de estrelas por local e horário (relatos de problema)")

code("""
mapa_estrelas = cruzado.pivot_table(index='setor', columns='faixa_horaria', values='media_estrelas',
                                    observed=False, dropna=False)
fig, ax = plt.subplots(figsize=(9, 4.5))
sns.heatmap(mapa_estrelas, annot=True, fmt='.1f', cmap='RdYlGn', vmin=1, vmax=5, linewidths=.5,
            cbar_kws={'label': 'média de estrelas (vermelho = pior)'}, ax=ax)
ax.set_title('Média de estrelas dos relatos de problema')
ax.set_xlabel('faixa horária'); ax.set_ylabel('')
plt.tight_layout()
plt.savefig(IMAGENS / 'mapa_estrelas.png', dpi=150)
plt.show()
""")

md("### Poucos autores concentram as reclamações?")

code("""
por_autor = relatos['autor'].value_counts()
print('relatos:', len(relatos), '| autores diferentes:', relatos['autor'].nunique(),
      '| máximo de relatos de um mesmo autor:', por_autor.max())
por_autor.head()
""")

md("### Gráfico da noite: vendas a cada 30 minutos")

code("""
noite = vendas.copy()
noite['dia'] = noite['data'].dt.strftime('%d/%m')
fig, axes = plt.subplots(1, 2, figsize=(14, 4.5), sharey=True)
for ax, (dia, d) in zip(axes, noite.groupby('dia')):
    sns.lineplot(data=d, x='horario', y='valor_vendido', hue='setor', hue_order=SETORES,
                 marker='o', ax=ax, legend=(dia == '15/11'))
    for i in (4, 8, 12):
        ax.axvline(i - .5, color='grey', lw=.6, ls='--')
    ax.set_title(f'Vendas por bloco de 30 min — {dia}')
    ax.set_xlabel('horário'); ax.set_ylabel('R$ vendidos')
    ax.tick_params(axis='x', rotation=60)
axes[1].legend(bbox_to_anchor=(1.01, 1), loc='upper left')
plt.tight_layout()
plt.savefig(IMAGENS / 'grafico_noite.png', dpi=150)
plt.show()
""")

md("### Correlação entre reclamações e queda nas vendas")

code("""
com_variacao = cruzado.dropna(subset=['variacao'])
corr = com_variacao[['relatos_problema', 'relatos_fila', 'relatos_estoque', 'relatos_pagamento',
                     'transacoes_recusadas', 'variacao']].corr()['variacao'].drop('variacao')
print('Correlação de Pearson com a variação das vendas (12 quadros com faixa anterior):')
print(corr.round(2))

fig, ax = plt.subplots(figsize=(7, 4.5))
sns.regplot(data=com_variacao, x='relatos_problema', y='variacao', ax=ax)
for _, r in com_variacao.iterrows():
    ax.annotate(f"{r['setor'].split()[-1]} {r['faixa_horaria'][:3]}", (r['relatos_problema'], r['variacao']),
                fontsize=7, xytext=(3, 3), textcoords='offset points')
ax.axhline(0, color='grey', lw=.6)
ax.set_title('Relatos de problema × variação das vendas')
ax.set_xlabel('relatos de problema'); ax.set_ylabel('variação vs. faixa anterior (%)')
plt.tight_layout()
plt.savefig(IMAGENS / 'correlacao.png', dpi=150)
plt.show()
""")

nb = nbf.v4.new_notebook()
nb['cells'] = cells
nb['metadata'] = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'},
                  'language_info': {'name': 'python'}}
out = Path(__file__).with_name('analise.ipynb')
nbf.write(nb, out)
print('notebook gerado:', out)
