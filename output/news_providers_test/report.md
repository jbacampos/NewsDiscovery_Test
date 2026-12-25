# NewsCatcher × Google News — primeiro teste comparativo (en)

- Executado em (UTC): 2026-12-25T14:22:38Z
- Período pesquisado (7 dias completos): 2026-12-18T00:00:00Z a 2026-12-25T00:00:00Z (limites em UTC, fim exclusivo)
- Idioma: inglês (`en`)
- Limite por tema/provedor: 100 artigos; amostra manual: até 20 por grupo

> Experimento controlado, **não** implementação de produção. Nenhum módulo existente foi alterado; nenhuma URL do Google News foi resolvida por scraping/navegação nesta etapa.

## 1. Consultas e parâmetros

### google:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"hl": "en", "after": "2026-12-18", "before": "2026-12-25"}`
- Retornados: 70; dentro da janela: 70

### google:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"hl": "en", "after": "2026-12-18", "before": "2026-12-25"}`
- Retornados: 32; dentro da janela: 32

### newscatcher:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"q": "new artificial intelligence model launch AI coding agent", "lang": "en", "page_size": 100}`
- Retornados: 0; dentro da janela: 0
- Erro: NewsCatcherAuthError: HTTP 401: autenticação/permissão.

### newscatcher:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"q": "major scientific discovery technological breakthrough impact", "lang": "en", "page_size": 100}`
- Retornados: 0; dentro da janela: 0
- Erro: NewsCatcherAuthError: HTTP 401: autenticação/permissão.

## 2. Resultados por provedor e tema

| Grupo | Artigos na janela | Veículos (domínios únicos) |
|---|---|---|
| google:A | 70 | 45 |
| google:B | 32 | 29 |
| newscatcher:A | 0 | 0 |
| newscatcher:B | 0 | 0 |

## 3. Diversidade de fontes (top domínios por grupo)

- **google:A**: emergent.sh (13), felloai.com (5), venturebeat.com (3), finance.biggo.com (3), urdupoint.com (3), industryodisha.com (2), appdevelopermagazine.com (2), karlobag.eu (2), siliconangle.com (1), anthropic.com (1)
- **google:B**: britannica.com (3), vietnam.vn (2), nsf.gov (1), anl.gov (1), smithsonianmag.com (1), hai.stanford.edu (1), nytimes.com (1), fairfieldsuntimes.com (1), livescience.com (1), scientificamerican.com (1)
- **newscatcher:A**: —
- **newscatcher:B**: —

## 4. Créditos (NewsCatcher)

Página oficial de preços consultada em 2026-12-25: NewsCatcher cobra por busca conforme o nível de esforço — low 1 crédito/chamada, medium 5, high 10. O exemplo oficial do POST v3 não inclui parâmetro de esforço; créditos consumidos são registrados somente se a própria resposta informar esse campo.

- Créditos informados nas respostas: None

## 5. Agrupamentos de stories (NewsCatcher, como informados pela API)

- **newscatcher:A**: 0 com story, 0 sem story; 0 IDs distintos; maiores: —
- **newscatcher:B**: 0 com story, 0 sem story; 0 IDs distintos; maiores: —

Os IDs de story/cluster são preservados **como fornecidos pelo provedor**, sem serem tratados como verdade definitiva sobre a identidade dos eventos. Publicações sobre o mesmo evento, análises independentes sobre o mesmo assunto, eventos distintos do mesmo tema e republicações foram mantidas separadas — nenhuma publicação foi descartada por similaridade de título.

## 6. Campos ausentes (contagem de ausências)

- **google:A** (n=70): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, summary: 0
- **google:B** (n=32): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, summary: 0
- **newscatcher:A** (n=0): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, id: 0, story: 0, content_type: 0, country: 0, entities: 0, summary: 0
- **newscatcher:B** (n=0): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, id: 0, story: 0, content_type: 0, country: 0, entities: 0, summary: 0

## 7. Amostra para avaliação manual

A amostra completa (até 20 por grupo, seleção por espalhamento no ranking) está em `sample.csv`. Quantidades na amostra:

- google:A: 20
- google:B: 20
- newscatcher:A: 0
- newscatcher:B: 0

## 8. Análise qualitativa, exemplos e conclusão

### Resultado da coleta

- **Google News:** Tema A (IA) retornou 70 artigos dentro da janela, de 45
  domínios distintos; Tema B (Ciência/Tecnologia) retornou 32 artigos, de 29
  domínios. Todos os 102 registros preservados têm título, URL, veículo,
  domínio, data e resumo (descrição do RSS) preenchidos — sem campos ausentes
  nesses itens. As URLs são **intermediárias** (`news.google.com/rss/articles/...`),
  não resolvidas nesta etapa, conforme o desenho do experimento.
- **NewsCatcher:** as duas buscas retornaram **HTTP 401** e nenhum artigo.
  A chave local está presente (43 caracteres, nunca exibida), portanto o 401
  indica rejeição da credencial e/ou incompatibilidade entre a chave atual e
  o host/formato v3 usado a partir do exemplo oficial
  (`POST https://v3-api.newscatcherapi.com/api/search`, header `x-api-token`).
  Pelas restrições da tarefa (sem retries; exatamente 4 buscas), as chamadas
  **não** foram repetidas com outras hipóteses de host/autenticação. Créditos
  informados nas respostas: nenhum (respostas 401 não trazem esse campo).
  Segundo a página oficial de preços, buscas custam 1 (low), 5 (medium) ou
  10 (high) créditos por chamada; o esforço efetivamente aplicado não pôde
  ser confirmado porque nenhuma busca foi concluída.

### Relevância, novidade e atualidade (Google News)

- **Tema A** mostrou boa aderência ao tema — lançamentos e agentes de
  programação — mas com forte repetição do **mesmo evento** (o lançamento do
  Gemini Helium) em dezenas de veículos, e do lançamento do Muse Glimmer 1.5
  em vários outros. Há também concentração de fonte (`emergent.sh`: 13/70),
  conteúdo de blogs/SEO e guias (“The 2026 Ultimate Guide to AI Coding”),
  além de comunicados de empresas (Anthropic, OpenAI, Meta AI, blog.google).
  Exemplos relevantes: Reuters sobre acesso restrito a modelos internos da
  OpenAI; The Hacker News sobre Claude Opus/Sonnet 5.6; VentureBeat sobre o
  Muse Glimmer 1.5 offline. Exemplo de repetição: múltiplas manchetes quase
  idênticas sobre o Gemini Helium (CNBC, The Decoder, IBT, Industry Odisha,
  VentureBeat, BigGo Finance e outros) dentro de 18–20 dez.
- **Tema B** retornou poucos acontecimentos novos e de fato científicos:
  predominam **retrospectivas e previsões de fim de ano** (“Ten Most
  Significant Science Stories of 2026”, “26 Coolest Scientific Achievements”,
  “What Will Happen in AI in 2027?”, “Technology@2026”), páginas de referência
  (Britannica) e itens tangenciais (rastreador de demissões, regra
  administrativa chinesa). Exemplos mais próximos de novidade concreta:
  Science Daily sobre nova tecnologia de som; notícia sobre financiamento de
  até USD 1,5 mi em ciência/tecnologia no Vietnã (The Detroit News). Isso
  sugere que a consulta, na janela de fim de ano, capturou o ruído sazonal de
  “balanços do ano” mais do que descobertas recentes.

### Metadados e agrupamentos

- No Google News, os metadados úteis são título, veículo, data e descrição
  curta; não há idioma por item (registrado aqui como idioma da consulta),
  tipo de conteúdo confiável, país, entidades ou agrupamento de eventos.
  Veículo/domínio vêm do campo `source` do RSS.
- Do NewsCatcher, **nada pôde ser avaliado empiricamente** nesta rodada
  (401): nem `id`, `story`/cluster, `content_type`, `country`, `entities`
  ou resumo da API foram obtidos. A página oficial do produto documenta
  esses campos (entidades, sentimento, temas, `content_type`, story/cluster
  com tamanho), e o exemplo oficial de resposta traz `totalHits`, `clusters`
  e linhas com `source/domain/published/title/desc/lang/entities/topic/
  sentiment/clusterSize` — mas trata-se de documentação/exemplo, não de
  resultado observado neste experimento. Portanto, a qualidade/utilidade dos
  agrupamentos de stories **não** foi demonstrada aqui.

### Conclusão sobre ganho perceptível

**Não foi possível demonstrar ganho perceptível do NewsCatcher sobre o
Google News nesta rodada**, porque nenhuma busca do NewsCatcher foi concluída
(401 nas duas tentativas permitidas). Do lado observado, o Google News entregou
cobertura ampla e atual no Tema A, ao custo de repetição intensa do mesmo
evento e presença de conteúdo promocional/de SEO; no Tema B, entregou volume
baixo com predominância de retrospectivas/previsões. Nenhuma conclusão de
superioridade por volume é feita — e, sem respostas do NewsCatcher, também
não há base para afirmar superioridade em agrupamento, metadados ou descoberta.
A evidência produzida é, sobretudo, de **bloqueio de integração**: antes de
comparar qualidade editorial, é preciso revalidar host/versão/autenticação
atuais da conta e repetir o desenho com respostas válidas.

## 9. Limitações do experimento

- **Bloqueio 401 no NewsCatcher:** chave presente, porém rejeitada no host v3
  do exemplo oficial; sem retries e sem testar hipóteses alternativas de
  host/header/versão, por restrição expressa da tarefa. A comparação de
  provedores ficou, portanto, incompleta.
- **Documentação oficial parcialmente inacessível:** as páginas de referência
  (SPA Mintlify) redirecionaram para a home em acessos sem navegador. Foram
  confirmados, em páginas oficiais do produto/preços: endpoint POST v3,
  header `x-api-token`, corpo `q/lang/page_size`, resposta clássica em
  `articles[]`, campos enriquecidos documentados e custo por esforço
  (1/5/10 créditos). **Não** foram confirmados nas páginas acessíveis: nomes
  exatos dos parâmetros de intervalo de datas e de esforço no POST v3, nem
  paginação além de `page_size`. Por isso o período foi aplicado por filtro
  local sobre a data de publicação e nenhum parâmetro de esforço foi enviado.
- **Cliente atual é somente GET:** `NewsCatcherClient.get_json` não implementa
  o POST oficial. O experimento usou sessão POST local reaproveitando
  configuração e exceções tipadas, **sem modificar** o módulo de produção —
  limitação registrada em vez de improvisar alteração no cliente.
- **HTTP 429 inicial do Google News:** nas duas primeiras tentativas da
  rodada (com janelas incorretas, corrigidas em seguida), o Google retornou
  429 na primeira busca e a rodada foi interrompida sem retries, conforme a
  regra. A rodada válida posterior retornou 70 (Tema A) e 32 (Tema B) artigos.
- **Janela sazonal:** a coleta em 25 dez capturou forte efeito de
  retrospectivas/previsões de fim de ano, sobretudo no Tema B — não é uma
  janela típica para avaliar descoberta de novidades científicas.
- **URLs do Google não resolvidas:** comparação de identidade de eventos não
  pôde usar a URL original do Google (intermediária preservada, sem scraping);
  títulos repetidos foram mantidos e observados qualitativamente, sem
  deduplicação por similaridade.
- **Amostra:** 20 artigos por grupo do Google (espalhamento no ranking);
  grupos do NewsCatcher têm amostra zero por ausência de resultados válidos.
- **Créditos:** nenhum valor informado nas respostas (401); custo estimado
  pela tabela oficial somente se aplica a buscas concluídas, o que não ocorreu.
