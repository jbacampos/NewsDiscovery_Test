# Relatório da coleta piloto — NewsDiscovery_Test

- **Data/hora da coleta (UTC):** 2026-12-25T12:59:03Z (janela de 7 dias)
- **Janela Google News:** `after:2026-12-19 before:2026-12-26`
- **Janela GDELT:** `startdatetime=20261218125903` → `enddatetime=20261225125903`
- **Configuração geográfica (Google News):** global — sem `gl`/`ceid`
- **Código:** nenhuma alteração em `src/`; coleta executada com os fetchers existentes.
  Git preservado em estado *staged*, sem commit.

## A. Estatísticas

### Consultas

| Fonte | Planejadas | Executadas | Não executadas | Registros |
|---|---:|---:|---:|---:|
| Google News | 8 | 8 | 0 | 125 |
| GDELT | 4 | 0 | 4 (1 erro 429 + 3 não tentadas) | 0 |
| **Total** | **12** | **8** | **4** | **125** |

### Google News — por idioma e tema

| Idioma | Tema A (IA) | Tema B (Ciência/Tecnologia) | Total |
|---|---:|---:|---:|
| pt | 25 | 0 | 25 |
| en | 25 | 25 | 50 |
| es | 25 | 0 | 25 |
| fr | 25 | 0 | 25 |
| **Total** | **100** | **25** | **125** |

### Qualidade dos metadados (Google News)

| Métrica | Valor |
|---|---:|
| Registros sem título | 0 |
| Registros sem URL | 0 |
| Registros sem URL canônica | 0 |
| Registros sem data | 0 |
| URLs canônicas únicas | 125 |
| Domínios únicos | 1 (`news.google.com`) |
| Links intermediários (`news.google.com/rss/articles/...`) | 125/125 (100%) |
| Títulos normalizados duplicados | 0 grupos |
| Intervalo de datas observado | 2026-12-19T08:00:00Z → 2026-12-25T10:23:44Z (dentro da janela) |
| Resumos (`summary`) vazios | 0 (os 125 têm descrição do feed) |

### GDELT

- Nenhum registro coletado: a primeira requisição (`pt`, com
  `sourcelang:portuguese`) retornou **HTTP 429** e a rodada foi
  interrompida conforme o protocolo; `en`, `es` e `fr` não foram tentadas.
- Os 0 resultados **não** indicam ausência de publicações — apenas que a
  rodada foi interrompida por rate limit antes de qualquer resposta útil.

### Comparação entre mecanismos

| Métrica | Valor |
|---|---:|
| Correspondências confirmadas (URL canônica exata) | 0 |
| Possíveis correspondências (título similar ≥ 0,6) | 0 |
| Exclusivas do Google News | 125 |
| Exclusivas do GDELT | 0 |

## B. Qualidade da descoberta (amostra representativa)

- **Relevância temática — Tema A (IA): alta.** Os títulos amostrados nos
  quatro idiomas tratam de lançamentos e agentes: “Introducing Claude
  Opus 5.6 and Claude Sonnet 5.6 - Anthropic”, “OpenAI desativa modelo de
  IA após ele criar um mundo virtual para um 'casamento' - BBC” (pt),
  “Amazon ouvre pour la première fois son site à un agent IA extérieur -
  Bourse Direct” (fr). A cobertura de agentes de programação/automação
  agêntica aparece na amostra francesa e espanhola.
- **Relevância temática — Tema B (Ciência/Tecnologia): mista e fraca.**
  Apenas `en/B` retornou resultados, e a amostra é dominada por
  **retrospectivas de fim de ano** (“The Ten Most Significant Science
  Stories of 2026 - Smithsonian Magazine”, “The 26 Coolest Scientific
  Achievements of 2026 - The New York Times”, “Argonne in 2026…”), ou
  seja, **republicações/resumos do ano**, não descobertas recentes.
  Nas demais combinações (pt/B, es/B, fr/B), **0 resultados** — provável
  efeito combinado dos operadores `after:/before:` restritivos e da
  formulação das consultas (termos genéricos como “surpreendente
  impacto” têm pouca ocorrência literal).
- **Novidade versus republicação:** dentro da janela de 7 dias, as datas
  são recentes (19→25 dez), mas o Tema B em inglês ilustra o risco de a
  janela temporal capturar **artigos de retrospectiva republicados**
  recentemente, não fatos novos. Não houve títulos duplicados na
  coleta (0 grupos), o que sugere baixa redundância literal.
- **Diversidade de fontes/países:** o campo `source` do feed mostra
  veículos de vários países (Exame, G1, Times Brasil | CNBC, BBC,
  Databricks, Smithsonian, NYT; MacGeneration/Developpez.com na
  amostra francesa). **Concentração excessiva não observada** por
  veículo: o maior é `OrcaRouter` (8), seguido de `El Ecosistema
  Startup` (5) e `Fello AI`/`Emergent`/`Unite.AI` (4 cada) — cauda longa
  de ~100 veículos em 125 registros. Ressalva: essa diversidade vem do
  metadado `source` do RSS; o `domain` normalizado é uniformemente
  `news.google.com` (ver limitações).
- **Resultados irrelevantes:** na amostra inspecionada (30 registros,
  6 por grupo), não se observou ruído grosseiro no Tema A. No Tema B/en,
  há deslocamento temático (retrospectivas em vez de descobertas).
- **Notícias importantes ausentes em uma das fontes:** não é possível
  avaliar — o GDELT não retornou dados nesta rodada (429 imediato).

## C. Comparação entre mecanismos — limitações observadas

- **Links do Google News são intermediários:** 125/125 URLs são
  `https://news.google.com/rss/articles/...` (redirect do Google), não a
  URL da publicação original. Consequências diretas:
  - `canonical_url` == URL do Google para todos os registros; o domínio
    normalizado é sempre `news.google.com` (1 domínio único), mascarando
    o veículo real;
  - a comparação por URL canônica com o GDELT fica **estruturalmente
    inviável** — mesmo quando as duas fontes cobrirem a mesma notícia,
    as URLs jamais coincidirão;
  - a possível correspondência por título também retornou 0, mas isso
    reflete sobretudo a ausência de registros do GDELT (0), não uma
    conclusão sobre sobreposição real entre as fontes.
- **GDELT:** HTTP 429 já na primeira requisição da rodada (após 5 s de
  espera inicial), coerente com o rate limit frequentemente observado
  em sondas anteriores (~1 requisição/minuto por IP, com 429 intercalados).
  Sem registros, não há como avaliar `sourcelang:`, metadados ou datas
  do GDELT nesta rodada.
- **Idioma:** no Google News, o idioma segue o `hl` configurado por
  consulta (pt/en/es/fr) e a amostra confirma títulos no idioma esperado;
  o campo `language` normalizado fica vazio para o Google News (fonte não
  informa idioma) — ao contrário do GDELT, que informa (ex.:
  “Portuguese”). Não foram observados problemas de idioma na amostra.
- **Datas:** todas as 125 datas do Google News estão dentro da janela
  solicitada e nenhuma está ausente — o filtro `after:/before:` funcionou
  nesta rodada para o Google News. Para o Tema B (pt/es/fr), porém, o
  retorno zero indica que o operador pode estar eliminando resultados
  válidos quando combinado a termos de baixa ocorrência; sem uma rodada
  comparativa sem os operadores não é possível separar o efeito.
- **Quantidade ≠ qualidade:** os 125 registros do Google News refletem
  sobretudo o teto de 25 por consulta e a abundância de cobertura sobre
  IA na semana; não indicam superioridade editorial sobre o GDELT, que
  não pôde ser observado. As três consultas do Tema B com 0 resultados
  mostram que volume depende fortemente da formulação da consulta.

## Erros e limitações da rodada

1. **GDELT 429 imediato** → rodada GDELT interrompida, 0 registros,
   nenhuma conclusão sobre `sourcelang:` ou sobreposição entre fontes.
2. **Tema B sem resultados em pt/es/fr** no Google News (0/25), apesar de
   existirem publicações científicas na janela — hipóteses: operadores de
   data restritivos, termos genéricos nas consultas ou cobertura menor.
3. **Links intermediários do Google News** (100%) impedem deduplicação e
   comparação por URL e ocultam o domínio real da publicação.
4. **Tema B/en dominado por retrospectivas** de fim de ano (republicação),
   não por descobertas recentes.

## Arquivos produzidos

- `output/pilot_results.json` — registros coletados, metadados das
  consultas, comparação por idioma e estatísticas (sem textos integrais).
- `output/pilot_sample.csv` — amostra consolidada (30 registros: 6 por
  grupo idioma×tema do Google News) para inspeção.
- `output/pilot_report.md` — este relatório.
