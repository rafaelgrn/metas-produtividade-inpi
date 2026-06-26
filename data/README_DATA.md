# Dados — Descrição e Política de Anonimização

## Origem

Os dados foram extraídos via SQL do sistema administrativo interno do Instituto Nacional da Propriedade Industrial (INPI), compreendendo decisões publicadas entre janeiro de 2022 e fevereiro de 2026.

## Procedimentos de Anonimização

Em conformidade com a LGPD (Lei nº 13.709/2018) e as políticas internas do INPI, os seguintes procedimentos foram aplicados pelo script `anonimizar_dados.py`:

### 1. Remoção de identificadores pessoais e temporais

- **Nomes de servidores** (`EXAMINADOR`): removidos inteiramente. Nenhum identificador individual — nem mesmo anonimizado — consta no dataset público (ver nota sobre Modelo 2 abaixo).
- **Timestamps absolutos** (`DATA_HORA_DESPACHO`): removidos.
- **Variáveis temporais auxiliares** (`ANO_DESPACHO`, `MES_REF_RPI`): removidas. A variável analítica derivada relevante — `POSICAO_FILA` — é preservada sem referência temporal absoluta.
- **Padrão funcional** (`PADRAO`): removido. Em combinação com a classe funcional e o tempo de experiência, o padrão permite estreitar a identificação individual de servidores com progressão atípica.

### 2. k-Anonimidade (k = 5)

Para cada combinação única dos quasi-identificadores `(FAIXA_ETARIA, CLASSE, FAIXA_ANOS_XP, PGD)`, verificou-se o número de examinadores distintos. Grupos com menos de 5 examinadores distintos receberam tratamento em ordem progressiva:

| Nível | Tratamento | Categorias antes → depois | Violações resolvidas |
|-------|-----------|--------------------------|----------------------|
| L1 | Generalização — FAIXA_ETARIA | 6 → 3 categorias | 58 → 32 |
| L2 | Generalização — FAIXA_ANOS_XP | 6 → 3 categorias | 32 → 19 |
| L3 | Generalização — PGD | 3 → 2 categorias | 19 → 12 |
| L4 | Supressão (Opção A) | 12 combinações | 12 → 0 |

**Mapeamentos de generalização:**

*FAIXA_ETARIA* (L1 — 6 → 3):
- "Ate 45 anos" + "46-50 anos" → "Ate 50 anos"
- "51-55 anos" + "56-60 anos" → "51-60 anos"
- "61-65 anos" + "66+ anos" → "61+ anos"

*FAIXA_ANOS_XP* (L2 — 6 → 3):
- "<= 1 ano" + "> 1 e <= 5 anos" → "<= 5 anos"
- "> 5 e <= 10 anos" + "> 10 e <= 15 anos" → "> 5 e <= 15 anos"
- "> 15 e <= 20 anos" + "> 20 anos" → "> 15 anos"

*PGD* (L3 — 3 → 2):
- "PRESENCIAL" + "PARCIAL" → "NÃO-INTEGRAL"
- "INTEGRAL" → "INTEGRAL"

**Impacto da supressão:** 108.712 linhas removidas (9,99% do total), correspondendo a 12 combinações de quasi-identificadores que permaneceram com menos de 5 examinadores distintos mesmo após os três níveis de generalização.

### 3. Embaralhamento

Os registros foram embaralhados aleatoriamente (seed=42) para que a sequência dos dados não revele padrões individuais de comportamento.

## Nota sobre o Modelo 2 (identificador individual)

O artigo descreve dois modelos Random Forest:

- **Modelo 1** — variáveis do processo (APRESENTACAO, TIPO, DESPACHO, etc.): totalmente reproduzível com este dataset.
- **Modelo 2** — variáveis do processo + identificador individual do examinador: **não reproduzível com o dataset público**. O identificador individual é necessário para capturar o efeito fixo por examinador, que eleva o R² de ~0,10 para ~0,55. Esse resultado foi obtido com os dados administrativos completos, não disponíveis publicamente por restrições da LGPD. Pesquisadores interessados em replicar o Modelo 2 precisarão de acesso institucional a dados equivalentes.

## Formato

- Arquivo: `dados_anonimizados.parquet` (Apache Parquet, compressão snappy)
- Codificação: UTF-8
- Linhas: 979.508 (após supressão por k-anonimidade)
- Seed de embaralhamento: 42

## Dicionário de Variáveis

| Variável | Tipo | Descrição |
|---|---|---|
| `TEMPO_PROCESSO_MINUTOS` | float | Tempo bruto entre despachos consecutivos do mesmo examinador no mesmo dia (minutos) |
| `TEMPO_AJUSTADO` | float | Tempo de exame ajustado pelo fator PGD (INTEGRAL ÷ 1,3; PARCIAL ÷ 1,2) |
| `FAIXA_ANOS_XP` | categorical | Faixa de experiência em anos — **3 categorias após generalização L2**: `<= 5 anos`, `> 5 e <= 15 anos`, `> 15 anos` |
| `FAIXA_ETARIA` | categorical | Faixa etária — **3 categorias após generalização L1**: `Ate 50 anos`, `51-60 anos`, `61+ anos` |
| `CLASSE` | categorical | Classe funcional do servidor (B, C, S — do Plano de Carreiras) |
| `PGD` | categorical | Modalidade de participação no PGD — **2 categorias após generalização L3**: `INTEGRAL`, `NÃO-INTEGRAL` |
| `DESPACHO` | categorical | Tipo de decisão (Deferimento, Indeferimento, Sobrestamento, Exigência de mérito) |
| `TIPO` | categorical | Classificação quanto à oposição e natureza (Com Oposição, Sem Oposição, Coletiva, Certificação, Tridimensional, Marca de Posição, Sem Definição) |
| `APRESENTACAO` | categorical | Forma de apresentação da marca (Nominativa, Figurativa, Mista) |
| `TIPO_ESPECIFICACAO` | categorical | Tipo de especificação de produtos/serviços |
| `ADEQUA_ESPECIFICA` | categorical | Indicador de adequação da especificação |
| `VOLUME_CLASSE` | int | Volume de pedidos na classe NCL — proxy de complexidade do portfólio |
| `PALAVRAS_MARCA` | int | Número de palavras na marca |
| `MESMA_MARCA` | bool | Se a marca foi depositada anteriormente pelo mesmo examinador no mesmo dia |
| `POSICAO_FILA` | int | Posição do despacho na sequência diária do examinador (1 = primeiro do dia) |
| `PERIODO_DIA` | categorical | Período do dia do despacho (Manhã, Tarde) |

## Limitações para Reprodução

A versão anonimizada introduz três diferenças em relação ao dataset interno:

1. **Granularidade reduzida**: FAIXA_ETARIA (6 → 3), FAIXA_ANOS_XP (6 → 3) e PGD (3 → 2) foram generalizadas. Análises que dependam das categorias originais não são reproduzíveis.
2. **Supressão parcial**: ~10% dos registros foram removidos. Estimativas pontuais (médias, medianas) podem diferir marginalmente do artigo. Padrões qualitativos e direção dos efeitos são preservados.
3. **Modelo 2 indisponível**: ver nota acima.

## Reprodução

Para gerar o dataset anonimizado a partir dos dados brutos (uso interno):

```bash
python anonimizar_dados.py caminho/para/df_final_v1.parquet data/dados_anonimizados.parquet
```
