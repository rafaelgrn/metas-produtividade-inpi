# -*- coding: utf-8 -*-
"""
Script de anonimização dos dados para publicação Open Science.
Executar sobre df_final_v1.parquet antes do upload ao Zenodo.

Procedimentos aplicados:
  1. Remoção de identificadores pessoais e temporais absolutos
  2. k-Anonimidade (k=5) por quasi-identificadores, com generalização
     progressiva (Opção B) e supressão residual (Opção A)
  3. Embaralhamento dos registros

Uso:
    python anonimizar_dados.py <input.parquet> <output.parquet>

Exemplo:
    python anonimizar_dados.py df_final_v1.parquet data/dados_anonimizados.parquet
"""

import sys
import pandas as pd
import numpy as np

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
K = 5
QUASI_IDS = ['FAIXA_ETARIA', 'CLASSE', 'FAIXA_ANOS_XP', 'PGD']

# Colunas a manter no dataset público (sem qualquer identificador)
COLUNAS_PUBLICAS = [
    'TEMPO_PROCESSO_MINUTOS',
    'TEMPO_AJUSTADO',
    'FAIXA_ANOS_XP',
    'FAIXA_ETARIA',
    'CLASSE',
    'PGD',
    'DESPACHO',
    'TIPO',
    'APRESENTACAO',
    'TIPO_ESPECIFICACAO',
    'ADEQUA_ESPECIFICA',
    'VOLUME_CLASSE',
    'PALAVRAS_MARCA',
    'MESMA_MARCA',
    'POSICAO_FILA',       # renomeada de POSICAO_NA_FILA_DIARIA
    'PERIODO_DIA',
]

# Hierarquias de generalização (do mais para o menos granular)
# Nível 1: FAIXA_ETARIA 6 → 3 categorias (merge de faixas adjacentes)
ETARIA_GEN_L1 = {
    'Ate 45 anos':  'Ate 50 anos',
    '46-50 anos':   'Ate 50 anos',
    '51-55 anos':   '51-60 anos',
    '56-60 anos':   '51-60 anos',
    '61-65 anos':   '61+ anos',
    '66+ anos':     '61+ anos',
}

# Nível 2: FAIXA_ANOS_XP 6 → 3 categorias (merge de faixas adjacentes)
XP_GEN_L2 = {
    '<= 1 ano':          '<= 5 anos',
    '> 1 e <= 5 anos':   '<= 5 anos',
    '> 5 e <= 10 anos':  '> 5 e <= 15 anos',
    '> 10 e <= 15 anos': '> 5 e <= 15 anos',
    '> 15 e <= 20 anos': '> 15 anos',
    '> 20 anos':         '> 15 anos',
}

# Nível 3: PGD 3 → 2 categorias (PARCIAL e PRESENCIAL têm perfil análogo)
PGD_GEN_L3 = {
    'PRESENCIAL': 'NÃO-INTEGRAL',
    'PARCIAL':    'NÃO-INTEGRAL',
    'INTEGRAL':   'INTEGRAL',
}


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------

def _contar_violacoes(df: pd.DataFrame, qi: list[str], k: int, examiner_col: str):
    """Retorna os grupos com menos de k examinadores distintos."""
    counts = df.groupby(qi)[examiner_col].nunique()
    return counts[counts < k]


def _aplicar_generalizacao(df: pd.DataFrame, coluna: str, mapa: dict) -> pd.DataFrame:
    """Aplica o mapa de generalização a uma coluna, retornando novo DataFrame."""
    df = df.copy()
    df[coluna] = df[coluna].map(mapa).fillna(df[coluna])
    return df


def aplicar_k_anonimidade(df: pd.DataFrame, examiner_col: str, k: int = K):
    """
    Aplica k-anonimidade sobre os quasi-identificadores QUASI_IDS.

    Estratégia:
      Nível 1 — Generaliza FAIXA_ETARIA (6 → 3 categorias)
      Nível 2 — Generaliza FAIXA_ANOS_XP (6 → 3 categorias)
      Nível 3 — Generaliza PGD (3 → 2 categorias)
      Nível 4 — Supressão das linhas cujas combinações ainda violam k=5

    Retorna (df_resultado, relatorio_dict).
    """
    relatorio = {}
    viol_inicial = _contar_violacoes(df, QUASI_IDS, k, examiner_col)
    relatorio['grupos_total']                = int(df.groupby(QUASI_IDS).ngroups)
    relatorio['violacoes_iniciais']          = len(viol_inicial)
    relatorio['linhas_iniciais']             = len(df)
    relatorio['generalizacoes_aplicadas']    = []
    relatorio['generalizacoes_por_nivel']    = {}

    print(f"\n[k-anonimidade] k={k} | quasi-ids: {QUASI_IDS}")
    print(f"  Grupos totais       : {relatorio['grupos_total']}")
    print(f"  Violações iniciais  : {relatorio['violacoes_iniciais']} grupos")

    # --- Nível 1: FAIXA_ETARIA ---
    if len(_contar_violacoes(df, QUASI_IDS, k, examiner_col)) > 0:
        df = _aplicar_generalizacao(df, 'FAIXA_ETARIA', ETARIA_GEN_L1)
        viol_apos = _contar_violacoes(df, QUASI_IDS, k, examiner_col)
        resolvidos = relatorio['violacoes_iniciais'] - len(viol_apos)
        relatorio['generalizacoes_aplicadas'].append('FAIXA_ETARIA: 6 -> 3 categorias')
        relatorio['generalizacoes_por_nivel']['FAIXA_ETARIA'] = {
            'categorias_antes': 6, 'categorias_depois': 3,
            'violacoes_resolvidas': resolvidos,
        }
        print(f"  [L1] FAIXA_ETARIA 6->3 | violacoes restantes: {len(viol_apos)}")

    # --- Nível 2: FAIXA_ANOS_XP ---
    if len(_contar_violacoes(df, QUASI_IDS, k, examiner_col)) > 0:
        df = _aplicar_generalizacao(df, 'FAIXA_ANOS_XP', XP_GEN_L2)
        viol_apos = _contar_violacoes(df, QUASI_IDS, k, examiner_col)
        resolvidos_l1 = relatorio['generalizacoes_por_nivel'].get('FAIXA_ETARIA', {}).get('violacoes_resolvidas', 0)
        relatorio['generalizacoes_aplicadas'].append('FAIXA_ANOS_XP: 6 -> 3 categorias')
        relatorio['generalizacoes_por_nivel']['FAIXA_ANOS_XP'] = {
            'categorias_antes': 6, 'categorias_depois': 3,
            'violacoes_resolvidas': (relatorio['violacoes_iniciais'] - resolvidos_l1) - len(viol_apos),
        }
        print(f"  [L2] FAIXA_ANOS_XP 6->3 | violacoes restantes: {len(viol_apos)}")

    # --- Nível 3: PGD ---
    if len(_contar_violacoes(df, QUASI_IDS, k, examiner_col)) > 0:
        df = _aplicar_generalizacao(df, 'PGD', PGD_GEN_L3)
        viol_apos = _contar_violacoes(df, QUASI_IDS, k, examiner_col)
        relatorio['generalizacoes_aplicadas'].append('PGD: 3 -> 2 categorias (NAO-INTEGRAL / INTEGRAL)')
        relatorio['generalizacoes_por_nivel']['PGD'] = {
            'categorias_antes': 3, 'categorias_depois': 2,
            'violacoes_resolvidas': None,  # calculado ao fim
        }
        print(f"  [L3] PGD 3->2        | violacoes restantes: {len(viol_apos)}")

    # --- Nível 4: Supressão residual ---
    viol_final = _contar_violacoes(df, QUASI_IDS, k, examiner_col)
    linhas_suprimidas = 0
    combinacoes_suprimidas = []
    if len(viol_final) > 0:
        # Identifica linhas pertencentes a combinações que ainda violam
        mask_supr = df.set_index(QUASI_IDS).index.isin(viol_final.index)
        mask_supr_arr = pd.Series(mask_supr, index=df.index)
        linhas_suprimidas = int(mask_supr_arr.sum())
        combinacoes_suprimidas = [list(idx) for idx in viol_final.index]
        df = df[~mask_supr_arr].copy()
        print(f"  [L4] Supressão      | {linhas_suprimidas} linhas removidas "
              f"({len(viol_final)} combinações)")

    relatorio['violacoes_finais']       = int(len(_contar_violacoes(df, QUASI_IDS, k, examiner_col)))
    relatorio['linhas_suprimidas']      = linhas_suprimidas
    relatorio['combinacoes_suprimidas'] = combinacoes_suprimidas
    relatorio['linhas_finais']          = len(df)

    return df, relatorio


# ---------------------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------------------

def anonimizar(input_path: str, output_path: str, seed: int = 42) -> pd.DataFrame:
    print(f"Carregando {input_path}...")
    df = pd.read_parquet(input_path)
    print(f"  {len(df):,} linhas, {len(df.columns)} colunas originais")

    rng = np.random.RandomState(seed)

    # --- Etapa 1: Remover colunas proibidas ------------------------------------
    colunas_remover = ['DATA_HORA_DESPACHO', 'ANO_DESPACHO', 'MES_REF_RPI', 'PADRAO',
                       'POSICAO', 'CLASSES', 'SITUCACAO_CLASSE', 'OPCAO',
                       'FLAG_INTERVALO', 'GRUPO_TRAMITE_DIA', 'GRUPO_TRAMITE_VIZINHO',
                       'INATIVIDADE']
    df = df.drop(columns=[c for c in colunas_remover if c in df.columns])

    # Renomear POSICAO_NA_FILA_DIARIA → POSICAO_FILA
    if 'POSICAO_NA_FILA_DIARIA' in df.columns:
        df = df.rename(columns={'POSICAO_NA_FILA_DIARIA': 'POSICAO_FILA'})

    # --- Etapa 2: k-Anonimidade ------------------------------------------------
    if 'EXAMINADOR' not in df.columns:
        raise ValueError("Coluna EXAMINADOR não encontrada — necessária para k-anonimidade.")

    df, relatorio = aplicar_k_anonimidade(df, examiner_col='EXAMINADOR', k=K)

    # --- Etapa 3: Remover identificadores individuais --------------------------
    # EXAMINADOR removido após uso para k-anonimidade; não vai ao dataset público
    df = df.drop(columns=['EXAMINADOR'], errors='ignore')

    # --- Etapa 4: Selecionar apenas colunas públicas ---------------------------
    colunas_disponiveis = [c for c in COLUNAS_PUBLICAS if c in df.columns]
    colunas_ausentes    = [c for c in COLUNAS_PUBLICAS if c not in df.columns]
    if colunas_ausentes:
        print(f"\n  Aviso: colunas ausentes (ignoradas): {colunas_ausentes}")
    df = df[colunas_disponiveis].copy()

    # --- Etapa 5: Embaralhar registros -----------------------------------------
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True)

    # --- Etapa 6: Salvar -------------------------------------------------------
    df.to_parquet(output_path, index=False)

    # --- Relatório de verificação ----------------------------------------------
    _imprimir_relatorio(df, relatorio, output_path, colunas_ausentes)

    return df


def _imprimir_relatorio(df: pd.DataFrame, rel: dict, output_path: str, colunas_ausentes: list):
    sep = "=" * 65

    print(f"\n{sep}")
    print("RELATORIO DE VERIFICACAO DE ANONIMIZACAO")
    print(sep)

    print("\n[A] k-Anonimidade (k=5) -- quasi-identificadores:")
    print(f"    {QUASI_IDS}")
    print(f"    Grupos totais (antes)    : {rel['grupos_total']}")
    print(f"    Violacoes iniciais       : {rel['violacoes_iniciais']}")
    print(f"    Generalizacoes aplicadas :")
    for g in rel['generalizacoes_aplicadas']:
        print(f"      * {g}")
    print(f"    Violacoes finais         : {rel['violacoes_finais']}")
    if rel['combinacoes_suprimidas']:
        print(f"    Combinacoes suprimidas   : {len(rel['combinacoes_suprimidas'])}")
        for combo in rel['combinacoes_suprimidas']:
            print(f"      - {dict(zip(QUASI_IDS, combo))}")

    print(f"\n[B] Linhas:")
    print(f"    Antes                    : {rel['linhas_iniciais']:>10,}")
    print(f"    Suprimidas (Opcao A)     : {rel['linhas_suprimidas']:>10,}")
    print(f"    Dataset final            : {rel['linhas_finais']:>10,}")
    pct = rel['linhas_suprimidas'] / rel['linhas_iniciais'] * 100
    print(f"    Taxa de supressao        : {pct:.2f}%")

    print(f"\n[C] Verificacao de seguranca:")
    # Exact-match checklist — evita falsos positivos como TEMPO_PROCESSO_MINUTOS
    COLUNAS_PROIBIDAS = {
        'EXAMINADOR', 'SERVIDOR', 'NOME', 'CPF', 'DATA_HORA_DESPACHO',
        'ANO_DESPACHO', 'MES_REF_RPI', 'PADRAO', 'EXAMINER_ID',
        'NUM_PROCESSO', 'PROCESSO', 'RPI', 'NUM_RPI',
    }
    cols_risco = [c for c in df.columns if c.upper() in COLUNAS_PROIBIDAS]
    if cols_risco:
        print(f"    ATENCAO -- colunas identificadoras encontradas: {cols_risco}")
    else:
        print(f"    OK -- nenhuma coluna identificadora presente")
    print(f"    Colunas no dataset final : {list(df.columns)}")
    if colunas_ausentes:
        print(f"    Colunas ausentes no input: {colunas_ausentes}")

    print(f"\n[D] Arquivo gerado: {output_path}")
    print(f"    Linhas  : {len(df):,}")
    print(f"    Colunas : {len(df.columns)}")
    print(f"\n{sep}\n")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python anonimizar_dados.py <input.parquet> <output.parquet>")
        sys.exit(1)
    anonimizar(sys.argv[1], sys.argv[2])
