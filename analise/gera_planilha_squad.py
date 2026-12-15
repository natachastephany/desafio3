"""Preenche a planilha do squad (cópia da modelo, na raiz do projeto) no próprio arquivo.

Uso (na raiz do projeto): .venv/Scripts/python analise/gera_planilha_squad.py

- Relatos: 49 relatos do contrato de entrada + fórmulas de hora (H) e faixa_horaria (I).
- Vendas: base tratada (128 linhas) + valor_numero (J).
- Cruzamento: fórmulas do tutorial (C a I) + mapas de calor de vendas e relatos (K a P).
- Resumo: os 5 campos do contrato de saída (A2:E2), vindos de dados/resumo.csv.
"""
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / 'dados'
SETORES = ['Bar Central', 'Bar Lagoa', 'Bar Palco Principal', 'Praça de Alimentação']
FAIXAS = ['16h - 18h', '18h - 20h', '20h - 22h', '22h - 00h']

PLANILHA = RAIZ / 'Planilha modelo do squad – Desafio 03 (Festival Ilha do Som).xlsx'
# parte sempre da modelo vazia, para o script poder rodar de novo
wb = openpyxl.load_workbook(DADOS / 'fontes' / 'planilha_modelo.xlsx')
titulo = Font(bold=True, size=12)

# ---------------------------------------------------------------- Relatos
relatos = pd.read_csv(DADOS / 'relatos.csv', dtype={'id_relato': str})
ws = wb['Relatos']
for i, r in enumerate(relatos.itertuples(index=False), start=2):
    ws.cell(i, 1, r.id_relato).number_format = '@'
    ws.cell(i, 2, r.autor)
    ws.cell(i, 3, r.data_hora).number_format = '@'
    ws.cell(i, 4, int(r.estrelas))
    ws.cell(i, 5, r.local)
    ws.cell(i, 6, r.tag)
    ws.cell(i, 7, r.comentario)
    ws.cell(i, 8, f'=VALUE(MID(C{i},15,2))')
    ws.cell(i, 9, f'=IF(H{i}<18,"16h - 18h",IF(H{i}<20,"18h - 20h",IF(H{i}<22,"20h - 22h","22h - 00h")))')

# ---------------------------------------------------------------- Vendas
vendas = pd.read_csv(DADOS / 'vendas_tratada.csv')
ws = wb['Vendas']
ws.delete_rows(2, ws.max_row)
for i, r in enumerate(vendas.itertuples(index=False), start=2):
    ws.cell(i, 1, r.data).number_format = '@'
    ws.cell(i, 2, r.setor)
    ws.cell(i, 3, r.horario).number_format = '@'
    ws.cell(i, 4, r.faixa_horaria)
    ws.cell(i, 5, int(r.caixas_abertos))
    ws.cell(i, 6, None if pd.isna(r.qtd_vendas) else int(r.qtd_vendas))
    # coluna G volta ao texto original "R$ 1.239,64"; J é o número
    ws.cell(i, 7, 'R$ ' + f'{r.valor_vendido:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.'))
    ws.cell(i, 8, int(r.transacoes_recusadas))
    ws.cell(i, 9, r.estoque_zerado)
    ws.cell(i, 10, float(r.valor_vendido)).number_format = '#,##0.00'

# ---------------------------------------------------------------- Cruzamento
ws = wb['Cruzamento']
for i in range(2, 18):
    ws[f'C{i}'] = f'=SUMIFS(Vendas!J:J,Vendas!B:B,A{i},Vendas!D:D,B{i})'
    ws[f'D{i}'] = f'=SUMIFS(Vendas!H:H,Vendas!B:B,A{i},Vendas!D:D,B{i})'
    ws[f'E{i}'] = (f'=COUNTIFS(Relatos!E:E,A{i},Relatos!I:I,B{i},'
                   f'Relatos!F:F,"<>Elogio",Relatos!F:F,"<>Outro")')
    ws[f'F{i}'] = f'=COUNTIFS(Relatos!E:E,A{i},Relatos!I:I,B{i},Relatos!F:F,"Estoque")'
    ws[f'G{i}'] = f'=IFERROR(AVERAGEIFS(Relatos!D:D,Relatos!E:E,A{i},Relatos!I:I,B{i}),"")'
    ws[f'H{i}'] = f'=IF(B{i}="16h - 18h","",C{i - 1})'
    ws[f'I{i}'] = f'=IF(H{i}="","",(C{i}-H{i})/H{i})'
    for col in 'CH':
        ws[f'{col}{i}'].number_format = '#,##0.00'
    ws[f'G{i}'].number_format = '0.0'
    ws[f'I{i}'].number_format = '0.0%'


def mapa(linha0, rotulo, coluna_valor, legenda, cor_max, formato):
    """Grade setor x faixa em K:O a partir de linha0, com escala de cores."""
    ws.cell(linha0, 11, rotulo).font = titulo
    ws.cell(linha0 + 1, 11, 'setor \\ faixa').font = Font(bold=True)
    for j, faixa in enumerate(FAIXAS):
        ws.cell(linha0 + 1, 12 + j, faixa).font = Font(bold=True)
    for k, setor in enumerate(SETORES):
        lin = linha0 + 2 + k
        ws.cell(lin, 11, setor)
        for j in range(4):
            col = openpyxl.utils.get_column_letter(12 + j)
            c = ws.cell(lin, 12 + j,
                        f'=SUMIFS(${coluna_valor}$2:${coluna_valor}$17,$A$2:$A$17,$K{lin},'
                        f'$B$2:$B$17,{col}${linha0 + 1})')
            c.number_format = formato
            c.alignment = Alignment(horizontal='center')
    faixa_cf = f'L{linha0 + 2}:O{linha0 + 5}'
    ws.conditional_formatting.add(faixa_cf, ColorScaleRule(start_type='min', start_color='FFFFFF',
                                                           end_type='max', end_color=cor_max))
    ws.cell(linha0 + 6, 11, legenda).font = Font(italic=True, size=9)


mapa(1, 'Mapa de vendas (R$, 14 + 15/11)', 'C', 'Cor forte = vendeu mais.', 'E8590C', '#,##0')
mapa(9, 'Mapa de relatos de problema (Fila, Estoque, Pagamento)', 'E',
     'Cor forte = mais reclamações.', 'C92A2A', '0')
ws.column_dimensions['K'].width = 24
for col in 'LMNO':
    ws.column_dimensions[col].width = 12

# ---------------------------------------------------------------- Resumo
resumo = pd.read_csv(DADOS / 'resumo.csv').iloc[0]
ws = wb['Resumo']
for j, campo in enumerate(['ponto_critico', 'principal_motivo', 'qtd_relatos_ponto_critico',
                           'variacao_vendas', 'recomendacoes'], start=1):
    valor = resumo[campo]
    c = ws.cell(2, j, int(valor) if campo == 'qtd_relatos_ponto_critico' else str(valor))
    if campo == 'variacao_vendas':
        c.number_format = '@'
    c.alignment = Alignment(wrap_text=True, vertical='top')
ws.column_dimensions['A'].width = 32
ws.column_dimensions['E'].width = 90

saida = PLANILHA
wb.save(saida)
print('salvo:', saida)
