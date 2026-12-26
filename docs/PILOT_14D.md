# Piloto prospectivo de 14 dias — Google News × NewsCatcher

> **Estado: implementação pronta, piloto NÃO iniciado.** Nenhuma coleta real foi
> executada durante a implementação e nenhuma tarefa agendada foi criada.
> A inicialização (`init`) e o agendamento exigem autorização separada.

## Objetivo

Avaliar por 14 dias consecutivos a **capacidade de descoberta incremental** do
Google News e do NewsCatcher (acontecimentos exclusivos/compartilhados), e não o
volume bruto de artigos. Coleta diária, em inglês, sobre dois temas fixos.

## Protocolo congelado

| Item | Valor |
|---|---|
| Dias-alvo | **2026-12-25 a 2027-01-07** (14 dias UTC completos, inclusivo) |
| Execução diária | **09:00 (America/Sao_Paulo, UTC−3) do dia seguinte** = 12:00 UTC; mira o dia UTC completo anterior |
| Tema A | `new artificial intelligence model launch AI coding agent` |
| Tema B | `major scientific discovery technological breakthrough impact` |
| Google News | RSS `hl=en` global, `after:<D> before:<D+1>`, `limit=100` (janela exata do dia) |
| NewsCatcher | `POST /news-api/search`, `x-api-key`, `{q, effort:"low", limit:50, languages:["en"], search_window:"2d"}` + filtro local `published_at ∈ [D, D+1)` |
| Consultas/dia | 4 (2 temas × 2 provedores) → **56 em 14 dias** (28 NC × 1 crédito nominal `low` = **28 previstos**) |
| Retries | Nenhum automático; 1 requisição por slot; HTTP 429 interrompe os slots NC do dia |

## Comparabilidade temporal (leitura obrigatória)

O endpoint `/news-api/search` **não documenta datas absolutas** (`from_date`/`to_date`
são apenas de `/articles`, não utilizado neste piloto). Por isso:

- A janela **pretendida** (de análise) é idêntica nos dois provedores:
  `[D 00:00:00Z, D+1 00:00:00Z)`, aplicada por filtro local sobre `published_at`.
- O Google adquire **exatamente** essa janela; o NewsCatcher adquire um
  **superconjunto** móvel de 2 dias a partir das 12:00 UTC do dia seguinte
  (`[D−1 12:00Z, hoje 12:00Z)`), que contém a janela pretendida.
- **Truncamento:** se um slot retornar o limite (50 NC / 100 Google),
  `truncation_risk:true` é registrado. Retornar **menos** que o limite
  **não prova cobertura completa** (o ranking pode ter omitido itens da janela).
  As comparações devem usar apenas artigos com `in_intended_window:true` e
  manter a ressalva de truncamento onde sinalizada.
- Cada `run.json` registra: horários de início/fim da coleta e de cada slot,
  `reference_now_utc`, janela pretendida, janela Google construída e janela NC
  **reportada pela resposta** (`window.from/to`). Cada artigo guarda
  `published_at` e `collected_at`.
- **Backfill:** coleta executada >48h após o horário previsto (12:00 UTC do dia
  seguinte ao alvo) **não** é feita automaticamente: o dia é registrado como
  lacuna (`status:"gap"`, `gap_reason:"late_beyond_48h_no_backfill"`) no
  manifesto. Não alargar `search_window` silenciosamente.

## Código

| Arquivo | Papel |
|---|---|
| `src/pilot_config.py` | Configuração congelada (datas, consultas, janelas, `run_id`); puro, sem rede/segredo |
| `src/newscatcher_search.py` | Payload documentado + mapping da resposta para o registro curado; usa `NewsCatcherClient.post_json` existente |
| `src/pilot_daily.py` | Runner diário (`init`/`status`/`run`, `--dry-run`, `--resume`, `--retry-failed`); reutiliza `google_news`/`normalize`/`newscatcher_*` sem alterá-los |
| `tests/test_pilot_config.py`, `tests/test_newscatcher_search.py`, `tests/test_pilot_daily.py` | Testes 100% offline (fakes, `tmp_path`, zero rede) |

`src/main.py` (Google+GDELT) e os experimentos anteriores permanecem intocados.
Sem dependências novas (stdlib + `requests` já existente). Campos Enterprise
(como `entities`) não são solicitados nem armazenados.

## Armazenamento

```
output/pilot_prospective_14d/
  pilot_manifest.json            # criado pelo init; versionável
  runs/                          # IGNORADO pelo Git (.gitignore) — resultados locais
    pilot14_AAAA-MM-DD/
      run.json                   # envelope: janelas, horários, 4 slots, créditos nominais
      articles.jsonl             # 1 registro curado por publicação retornada
      articles.csv               # tabela achatada para inspeção manual
      raw/google_news_A.json     # itens crus do RSS + URL/parâmetros (+ curated_articles)
      raw/google_news_B.json
      raw/newscatcher_A.json     # resposta integral (results + window/count/took_ms/effort)
      raw/newscatcher_B.json
```

Registro curado por publicação: `record_key, run_id, day_index, provider, theme,
query_text, rank, provider_article_id, title, url_raw, url_type, canonical_url,
normalized_title, source_name, source_domain, published_at, collected_at,
crawled_at, language_reported, query_language, country, content_type, score,
snippet, summary, story_id, story_newsrooms, in_intended_window`. Publicação ≠
acontecimento ≠ tema: `story_id` é preservado **como informado pelo provedor**,
nunca como identidade definitiva de acontecimento; nenhuma deduplicação por
similaridade é aplicada. Sem texto integral, HTML, imagens ou embeddings.
Créditos: as respostas de busca **não informam** consumo — registra-se o nominal
(1 por slot NC tentado, somando `attempts`) e `reported:null`.

## Operação diária, retomada e agendamento

```powershell
# 1) Inicializar (cria manifesto; idempotente) — executar UMA vez, com autorização
python src/pilot_daily.py init

# 2) Coleta manual do dia (padrão: ontem UTC completo)
python src/pilot_daily.py run
python src/pilot_daily.py run --target-date 2026-12-25
python src/pilot_daily.py run --dry-run            # plano, zero rede
python src/pilot_daily.py run --resume             # só slots faltantes/falhados
python src/pilot_daily.py run --retry-failed       # só slots falhados
python src/pilot_daily.py status
```

- Slots `ok` **nunca** são re-consultados (reexecução do mesmo dia = zero chamadas).
- Falha de um slot não bloqueia os demais; HTTP 429 interrompe os slots NC restantes.
- **Agendamento (NÃO criado nesta etapa):** comando pronto para o Agendador de
  Tarefas do Windows, diário às 09:00 locais (ajustado pelo caminho absoluto do
  projeto na sua máquina). Criar somente com autorização:

```powershell
schtasks /Create /TN "NewsDiscovery Pilot14 Daily" /SC DAILY /ST 09:00 `
  /TR "powershell.exe -NoProfile -Command \"Set-Location 'CAMINHO_DO_PROJETO'; python src/pilot_daily.py run\"" /F
```

  Se o PC estiver desligado às 09:00, o dia só será coletado em retomada manual
  dentro do limite de 48h; depois disso vira lacuna registrada (sem backfill).

## Limitações conhecidas

- Truncamento por ranking (teto 50/100) mesmo com janela curta — sinalizado por slot.
- Google: datas com granularidade de dia e borda ocasional do `before:` (v4);
  filtro local sobre `published_at` reportado mitiga, não elimina.
- Ranking não reproduzível: re-consultar retornaria outro conjunto; slots concluídos
  são imutáveis por desenho.
- Créditos reais não verificáveis pela busca (sem consulta de assinatura no piloto).
- `story` do NC fragmenta por enquadramento (v4: Glimmer/RSA sob múltiplos IDs).

