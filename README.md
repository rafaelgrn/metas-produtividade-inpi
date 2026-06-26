# Metas e Produtividade no Serviço Público: Uma Avaliação Quantitativa da Atividade dos Examinadores de Marca do INPI

## Descrição

Este repositório contém o código-fonte, dados anonimizados e materiais complementares do estudo que avalia quantitativamente a produtividade dos examinadores de marcas do Instituto Nacional da Propriedade Industrial (INPI), publicado como capítulo no livro do MBA em Ciência de Dados e Inteligência Artificial Aplicadas da ENAP (2026).

**Autor:** Rafael Gerardo Rodrigues do Nascimento  
**Instituição:** ENAP — Escola Nacional de Administração Pública  
**Programa:** MBA em Ciência de Dados e IA Aplicadas (2024–2026)

## Estrutura do Repositório

```
├── README.md                        # Este arquivo
├── requirements.txt                 # Dependências Python
├── anonimizar_dados.py              # Script de anonimização (uso interno)
├── data/
│   ├── README_DATA.md               # Dicionário de variáveis e política de anonimização
│   └── dados_anonimizados.parquet   # Dataset anonimizado — Zenodo: https://doi.org/10.5281/zenodo.20878000
├── notebooks/
│   ├── 00_consolidacao.ipynb        # Extração, limpeza e consolidação dos dados
│   ├── 01_eda.ipynb                 # Análise exploratória e testes estatísticos
│   └── 02_5_predicao.ipynb          # Modelagem preditiva (Random Forest + SHAP)
└── figures/                         # Figuras geradas pelos notebooks
```

## Dados

### Disponibilidade

Os dados administrativos utilizados neste estudo são de natureza funcional e contêm informações sobre a atividade de servidores públicos. Em conformidade com a LGPD (Lei nº 13.709/2018) e as diretrizes internas do INPI, **os dados brutos não podem ser disponibilizados publicamente**.

Para fins de reprodutibilidade, disponibiliza-se neste repositório uma **versão anonimizada** do dataset (~1,08 milhão de registros), depositada no Zenodo:

> **DOI:** https://doi.org/10.5281/zenodo.20878000  
> **Zenodo:** https://zenodo.org/records/20878000

Procedimentos de anonimização detalhados em `data/README_DATA.md` e no script `anonimizar_dados.py`.

### Dicionário de Variáveis

Ver `data/README_DATA.md` para descrição completa de cada variável.

## Reprodução dos Resultados

### Pré-requisitos

- Python 3.10+
- Bibliotecas listadas em `requirements.txt`

### Instalação

```bash
git clone https://github.com/rafaelgrn/metas-produtividade-inpi.git
cd metas-produtividade-inpi
pip install -r requirements.txt
```

### Execução

Os notebooks devem ser executados na seguinte ordem:

**1. `00_consolidacao.ipynb`**  
Carrega os CSVs anuais (2022–2026), aplica filtros de qualidade, calcula variáveis derivadas (TEMPO_PROCESSO_MINUTOS pelo método groupby+diff, faixas de experiência/etárias, posição na fila diária, ajuste PGD). Gera o arquivo `df_final_v1.parquet`.  
*Com os dados anonimizados: use diretamente `dados_anonimizados.parquet`.*

**2. `01_eda.ipynb`**  
Análise exploratória completa:
- Diagnóstico de aderência à meta vigente (17 pts/dia)
- Análise por faixa de experiência: testes Kruskal-Wallis e correlação de Spearman
- Análise por faixa etária: estratificação por classe funcional
- Dinâmica intradiária: Mann-Whitney, regressão log-linear, qui-quadrado
- Cálculo de tamanhos de efeito (Cohen *d*)
- Simulação de metas progressivas com ITP=70% (336 min produtivos/dia)

**3. `02_5_predicao.ipynb`**  
Modelagem preditiva:
- Modelo 1: variáveis do processo (GroupKFold por examinador)
- Modelo 2: variáveis do processo + examinador (KFold)
- 4 estratégias de amostragem (A, B, C, D)
- Análise SHAP (importância global, beeswarm, dependência)

### Nota sobre reprodutibilidade

Os resultados exatos do artigo foram obtidos com os dados administrativos completos do INPI. A versão anonimizada disponibilizada pode produzir resultados ligeiramente diferentes em magnitudes absolutas, mas os padrões e tendências são preservados.

## Testes Estatísticos Utilizados

| Teste | Finalidade | Implementação |
|---|---|---|
| Kruskal-Wallis | Comparação entre múltiplos grupos | `scipy.stats.kruskal` |
| Mann-Whitney U | Comparação entre dois grupos | `scipy.stats.mannwhitneyu` |
| Spearman ρ | Correlação de postos | `scipy.stats.spearmanr` |
| Qui-quadrado | Independência em tabelas de contingência | `scipy.stats.chi2_contingency` |
| Cohen *d* | Tamanho de efeito | Implementação própria |
| Random Forest | Modelagem preditiva | `sklearn.ensemble.RandomForestRegressor` |
| GroupKFold / KFold | Validação cruzada | `sklearn.model_selection` |
| SHAP | Interpretabilidade do modelo | `shap.TreeExplainer` |

## Uso de Inteligência Artificial

Ferramentas de IA generativa (Claude/Anthropic e Gemini/Google) foram utilizadas como apoio iterativo na geração e depuração de código Python e na revisão técnica do manuscrito. Todas as decisões analíticas, interpretações e conclusões são de autoria exclusiva do pesquisador.

## Citação

```bibtex
@incollection{nascimento2026metas,
  author    = {Nascimento, Rafael Gerardo Rodrigues do},
  title     = {Metas e produtividade no serviço público: uma avaliação quantitativa
               da atividade dos examinadores de marca do {INPI}},
  booktitle = {MBA em Ciência de Dados e Inteligência Artificial Aplicadas},
  publisher = {ENAP},
  year      = {2026},
  address   = {Brasília}
}
```

## Licença

[Creative Commons Atribuição Não-Comercial 4.0 Internacional (CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/)
