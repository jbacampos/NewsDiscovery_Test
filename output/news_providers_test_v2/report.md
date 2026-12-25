# NewsCatcher × Google News — teste comparativo v2 (nova API, en)

- Executado em (UTC): 2026-12-25T14:49:47Z
- Janela (7 dias completos, início inclusivo/fim exclusivo): 2026-12-18T00:00:00Z a 2026-12-25T00:00:00Z
- Idioma: inglês (`en`)
- Limites: Google até 100; NewsCatcher até 50 por consulta (effort low, sem paginação adicional)

> Experimento controlado com a **nova News API**. Nenhum coletor de produção foi alterado além da correção estrita da integração NewsCatcher (header `x-api-key` + `post_json`). URLs do Google são intermediárias e não foram resolvidas por scraping.

## 1. Verificação inicial da assinatura

- Consulta: `GET https://api.newscatcherapi.com/news-api/subscription` (header `x-api-key`, uma única vez)
- HTTP: 200
- Resumo (plano/saldo/limites/stories): `{"plan": "platform_free", "daily_request_limit": null, "credits_per_search": {"low": 1, "medium": 5, "high": 10}, "story": {"enabled": true, "requests_per_second": 1, "credits_per_request": 1}, "credits_balance": 9980.0}`

## 2. Consultas e parâmetros

### google:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"hl": "en", "after": "2026-12-18", "before": "2026-12-25"}`
- Retornados: 70; dentro da janela: 70

### newscatcher:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"query": "new artificial intelligence model launch AI coding agent", "q": "new artificial intelligence model launch AI coding agent", "languages": ["en"], "lang": "en", "effort": "low", "limit": 50, "page_size": 50, "published_after": "2026-12-18T00:00:00Z", "published_before": "2026-12-25T00:00:00Z", "from": "2026-12-18T00:00:00Z", "to": "2026-12-25T00:00:00Z"}`
- Retornados: 0; dentro da janela: 0
- Erro: NewsCatcherError: HTTP 422: erro inesperado da API

### google:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"hl": "en", "after": "2026-12-18", "before": "2026-12-25"}`
- Retornados: 32; dentro da janela: 32

### newscatcher:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"query": "major scientific discovery technological breakthrough impact", "q": "major scientific discovery technological breakthrough impact", "languages": ["en"], "lang": "en", "effort": "low", "limit": 50, "page_size": 50, "published_after": "2026-12-18T00:00:00Z", "published_before": "2026-12-25T00:00:00Z", "from": "2026-12-18T00:00:00Z", "to": "2026-12-25T00:00:00Z"}`
- Retornados: 0; dentro da janela: 0
- Erro: NewsCatcherError: HTTP 422: erro inesperado da API

## 3. Resultados por provedor e tema

| Grupo | Artigos na janela | Domínios únicos |
|---|---|---|
| google:A | 70 | 45 |
| newscatcher:A | 0 | 0 |
| google:B | 32 | 29 |
| newscatcher:B | 0 | 0 |

## 4. Diversidade de fontes (top domínios)

- **google:A**: emergent.sh (13), felloai.com (5), venturebeat.com (3), finance.biggo.com (3), urdupoint.com (3), industryodisha.com (2), appdevelopermagazine.com (2), karlobag.eu (2), siliconangle.com (1), anthropic.com (1)
- **newscatcher:A**: —
- **google:B**: britannica.com (3), vietnam.vn (2), nsf.gov (1), anl.gov (1), smithsonianmag.com (1), hai.stanford.edu (1), nytimes.com (1), fairfieldsuntimes.com (1), livescience.com (1), scientificamerican.com (1)
- **newscatcher:B**: —

## 5. Créditos

Previsão: effort low = 1 crédito por busca concluída (página oficial de preços: low 1, medium 5, high 10 por chamada). O consumo efetivo só é registrado quando informado na resposta ou derivado do saldo de créditos antes/depois (saldo final somente se uma nova consulta de assinatura for autorizada — nesta rodada não há consulta extra).

- Créditos informados nas respostas de busca: None
- Saldo inicial (assinatura): {"plan": "platform_free", "daily_request_limit": null, "credits_per_search": {"low": 1, "medium": 5, "high": 10}, "story": {"enabled": true, "requests_per_second": 1, "credits_per_request": 1}, "credits_balance": 9980.0}
- Saldo final: não consultado novamente nesta rodada (sem consultas extras).

## 6. Agrupamentos story (NewsCatcher, como informados)

- **newscatcher:A**: 0 com story, 0 sem story; 0 IDs; maiores: —
- **newscatcher:B**: 0 com story, 0 sem story; 0 IDs; maiores: —

IDs de story são preservados como fornecidos, sem serem tratados como verdade definitiva de evento. Nenhuma publicação foi descartada por similaridade de título.

## 7. Campos ausentes

- **google:A** (n=70): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, summary: 0
- **newscatcher:A** (n=0): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, id: 0, story: 0, content_type: 0, country: 0, entities: 0, summary: 0
- **google:B** (n=32): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, summary: 0
- **newscatcher:B** (n=0): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, id: 0, story: 0, content_type: 0, country: 0, entities: 0, summary: 0

## 8. Amostra manual

Seleção por espalhamento no ranking (até 20 por grupo) em `sample.csv`:

- google:A: 20
- newscatcher:A: 0
- google:B: 20
- newscatcher:B: 0

## 9. Comparação com o experimento anterior

- Google anterior (v1): {"google:A": {"returned_count": 70, "in_window_count": 70, "error": null, "unique_domains": 45}, "newscatcher:A": {"returned_count": 0, "in_window_count": 0, "error": "NewsCatcherAuthError: HTTP 401: autenticação/permissão.", "unique_domains": 0}, "google:B": {"returned_count": 32, "in_window_count": 32, "error": null, "unique_domains": 29}, "newscatcher:B": {"returned_count": 0, "in_window_count": 0, "error": "NewsCatcherAuthError: HTTP 401: autenticação/permissão.", "unique_domains": 0}}
- NewsCatcher anterior (v1): 0 artigos em ambos os temas (HTTP 401 no endpoint legado v3).
- Esta rodada (v2): Google atual e NewsCatcher novo devem ser lidos separadamente; não misturar contagens entre rodadas.

## 10. Análise qualitativa, avaliação de stories e conclusão

### Verificação da assinatura (nova API)

A consulta única `GET /news-api/subscription` retornou **HTTP 200** nesta
rodada, com o resumo sanitizado registrado na seção 1: plano
`platform_free`, `credits_balance` 9980.0, `credits_per_search`
{low: 1, medium: 5, high: 10}, `daily_request_limit` nulo e
`story: {enabled: true, requests_per_second: 1, credits_per_request: 1}`.
Isso confirma empiricamente que a autenticação `x-api-key` na nova API
funciona para esta chave e que o recurso `story` está habilitado na conta.
A chave não foi registrada em nenhum arquivo.

### Buscas do NewsCatcher: HTTP 422

Apesar da assinatura válida, as duas buscas `POST /news-api/search`
(**Tema A** e **Tema B**) retornaram **HTTP 422** e nenhum artigo.
O payload enviado continha, além dos campos exigidos
(`languages: ["en"]`, `effort: "low"`, limite 50, janela de 7 dias),
também chaves usuais de sinônimos (`query`/`q`, `lang`, `page_size`,
`published_after`/`published_before`, `from`/`to`) — incluídas porque os
nomes exatos de janela/limite **não** puderam ser extraídos das páginas
renderizadas da documentação oficial (SPA Mintlify redireciona para a home
sem navegador). Um HTTP 422 típico indica payload rejeitado por validação
(campo obrigatório ausente, nome/formato distinto ou campo desconhecido),
mas o corpo do erro não foi registrado pelo cliente (por desenho, apenas
código/tipo são expostos) e, pelas restrições desta rodada — **sem retries,
sem alterar parâmetros e repetir, sem consultas extras para investigar** —
as chamadas não foram repetidas com outras hipóteses. Créditos informados
nas respostas: nenhum. Saldo final não foi reconsultado (sem consulta extra);
a previsão de custo de até 2 créditos (2 buscas low × 1) **não** se confirmou
como consumo efetivo, pois nenhuma busca foi concluída/parametrizada com
sucesso — o consumo efetivo registrado é, portanto, **indisponível/nulo nas
respostas**.

### Google News desta rodada vs. anterior

- **Google atual (v2):** Tema A = 70 artigos/45 domínios; Tema B = 32/29 —
  contagens idênticas às da v1 porque a janela, as consultas e o instante
  de coleta são essencialmente os mesmos (7 dias completos encerrados em
  25 dez, fim de ano).
- **Google anterior (v1):** os mesmos 70/32, com amostra de 20 por tema.
  A repetição confirma estabilidade do feed RSS para esta janela, não ganho
  novo de descoberta.
- Qualitativamente, persistem os achados da v1: Tema A com boa aderência mas
  repetição intensa do mesmo evento (lançamento Gemini Helium) e concentração
  em `emergent.sh` (13/70); Tema B dominado por retrospectivas/previsões de
  fim de ano. URLs permanecem intermediárias, sem resolução por scraping.

### Metadados, URLs originais e stories

- **NewsCatcher:** nenhum artigo foi obtido, logo **não foi possível avaliar**
  empiricamente URL original, `id`, `story`, `content_type`, `country`,
  `entities` ou resumo. A assinatura confirma apenas que `story` está
  habilitado e custa 1 crédito/requisição quando usado.
- **Google:** título, veículo, domínio (via `source_url`/URL), data e
  descrição curta presentes nos 102 registros; sem idioma por item, tipo de
  conteúdo, país, entidades ou agrupamento. A qualidade da “URL original”
  do Google não é avaliável sem resolvê-la (fora de escopo).

### Conclusão sobre o ganho efetivo

**Não foi possível demonstrar ganho efetivo do NewsCatcher nesta rodada.**
O que esta rodada comprova é mais estreito e ainda assim útil: (1) a nova
API autentica com `x-api-key` (assinatura 200, plano/saldo/stories
confirmados); (2) o payload de busca usado foi rejeitado com 422 — sem
respostas válidas, não há base para comparar relevância, diversidade,
metadados ou qualidade de stories. A próxima rodada precisa, **antes** das
buscas comparativas, fixar o payload exato da documentação renderizada
(campo de texto, janela e limite) — sem experimentar às cegas durante a
comparação.

## 11. Limitações

- **Payload da busca rejeitado (422):** os nomes exatos dos campos de texto,
  janela temporal e limite da nova API não foram extraíveis das páginas
  renderizadas da documentação oficial (SPA Mintlify → home sem navegador).
  O payload combinado (campos exigidos + sinônimos usuais) foi rejeitado;
  sem retries e sem consultas extras, não houve nova tentativa com outro
  payload nesta rodada.
- **Cliente não registra corpo de erro:** por desenho (sigilo), apenas
  código HTTP e tipo da exceção são expostos; a mensagem detalhada do 422
  não está disponível para diagnóstico fino.
- **Saldo final não reconsultado:** uma segunda consulta de assinatura
  caracterizaria consulta extra; o consumo efetivo é, portanto, inferido
  como não informado nas respostas.
- **Comparação incompleta:** sem artigos do NewsCatcher, relevância,
  diversidade, metadados, URLs originais e stories não puderam ser avaliados
  empiricamente — apenas a habilitação do recurso `story` na assinatura.
- **Janela sazonal:** mesma janela de fim de ano da v1 (18–25 dez), com
  retrospectivas/previsões predominando no Tema B do Google.
- **Amostra:** 20 por grupo do Google atual e anterior; grupos do NewsCatcher
  (v1 e v2) têm amostra zero por ausência de resultados válidos.
