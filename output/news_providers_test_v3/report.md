# NewsCatcher × Google News — experimento comparativo v3 (nova API, en)

- Executado em (UTC): 2026-12-25T14:58:22Z
- Janela Google (7 dias completos): 2026-12-18T00:00:00Z a 2026-12-25T00:00:00Z (início inclusivo, fim exclusivo)
- Janela NewsCatcher: `search_window: "7d"` (janela móvel a partir do instante de cada chamada)

Google News: 7 dias completos UTC com início inclusivo e fim exclusivo. NewsCatcher: search_window='7d' é uma janela móvel a partir do instante da chamada (validada manualmente); foi usada porque nenhum filtro de datas absolutas foi confirmado na documentação acessível. As janelas NÃO são equivalentes: artigos do NewsCatcher podem cobrir um intervalo deslocado (inclui parte do dia corrente e exclui parte do primeiro dia completo do Google).

> Experimento controlado, **não** produção. Coletores, normalização e deduplicação existentes não foram alterados. URLs do Google são intermediárias; URLs do NewsCatcher são preservadas como retornadas.

## 1. Consultas e parâmetros

### google:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"hl": "en", "after": "2026-12-18", "before": "2026-12-25"}`
- Retornados: 70; preservados: 70

### newscatcher:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"q": "new artificial intelligence model launch AI coding agent", "effort": "low", "limit": 50, "languages": ["en"], "search_window": "7d"}`
- Retornados: 50; preservados: 50
- Fora da janela completa de referência do Google: 3

### google:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"hl": "en", "after": "2026-12-18", "before": "2026-12-25"}`
- Retornados: 32; preservados: 32

### newscatcher:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"q": "major scientific discovery technological breakthrough impact", "effort": "low", "limit": 50, "languages": ["en"], "search_window": "7d"}`
- Retornados: 50; preservados: 50
- Fora da janela completa de referência do Google: 7

## 2. Resultados por provedor e tema

| Grupo | Artigos preservados | Domínios únicos | Veículos únicos |
|---|---|---|---|
| google:A | 70 | 45 | 45 |
| newscatcher:A | 50 | 39 | 39 |
| google:B | 32 | 29 | 29 |
| newscatcher:B | 50 | 43 | 43 |

## 3. Distribuição por veículo/domínio (top)

- **google:A** domínios: emergent.sh (13), felloai.com (5), venturebeat.com (3), finance.biggo.com (3), urdupoint.com (3), industryodisha.com (2), appdevelopermagazine.com (2), karlobag.eu (2), siliconangle.com (1), anthropic.com (1)
- **google:A** veículos: Emergent (13), Fello AI (5), VentureBeat (3), BigGo Finance (3), UrduPoint (3), Industry Odisha (2), App Developer Magazine (2), KarloBag.eu (2), SiliconANGLE (1), Anthropic (1)
- **newscatcher:A** domínios: dev.to (6), blogspot.com (3), indiatimes.com (2), yahoo.com (2), bloomberg.com (2), bloomberglaw.com (2), digit.in (1), venturebeat.com (1), analyticsinsight.net (1), wsj.com (1)
- **newscatcher:A** veículos: DEV Community (6), Shopping Blogspot (3), Indiatimes (2), Yahoo (2), Bloomberg (2), Bloomberg Law (2), Digit Insurance (1), VentureBeat (1), Artificial Intelligence, Big Data Analytics and Insight (1), The Wall Street Journal (1)
- **google:B** domínios: britannica.com (3), vietnam.vn (2), nsf.gov (1), anl.gov (1), smithsonianmag.com (1), hai.stanford.edu (1), nytimes.com (1), fairfieldsuntimes.com (1), livescience.com (1), scientificamerican.com (1)
- **google:B** veículos: Britannica (3), Vietnam.vn (2), U.S. National Science Foundation (.gov) (1), Argonne National Laboratory (.gov) (1), Smithsonian Magazine (1), Stanford HAI (1), The New York Times (1), Fairfield Sun Times (1), Live Science (1), Scientific American (1)
- **newscatcher:B** domínios: miragenews.com (3), bbc.com (3), indiatimes.com (2), unn.ua (2), chosun.com (2), ndtv.com (1), ibtimes.com (1), reuters.com (1), hindustantimes.com (1), cnn.com (1)
- **newscatcher:B** veículos: Mirage News (3), BBC News (3), Indiatimes (2), IA UNN (2), 조선일보 (2), NDTV (1), International Business Times (1), Reuters (1), Hindustan Times (1), CNN (1)

## 4. Créditos

Saldo inicial conhecido (assinatura v2, sem nova consulta nesta rodada): 9980 créditos no plano platform_free; credits_per_search {low: 1, medium: 5, high: 10}. Previsão: 2 buscas low = até 2 créditos. Consumo efetivo registrado somente se informado nas respostas.

- Créditos informados nas respostas: None
- Saldo inicial conhecido: 9980 (plano platform_free); saldo final não reconsultado nesta rodada.

## 5. Agrupamentos story

- **newscatcher:A**: 50 com story, 0 sem story; 32 IDs; maiores: [('20e99efbc35397313c86a590880ab071', 4), ('44e0a182504b8be5a2c83ba38325f79c', 3), ('1500178f974d0ffacec6d21aa6600d0c', 3), ('c7eda63103e4afe431ad7a30096a53ac', 3), ('35bba2457e7b2309f85302a27a084d05', 3), ('7dc5261f2710a6ed937c73dff1c52269', 3), ('f7a792dd8b8f05baff1299de66019d46', 3), ('e877450b60851ee80dfbd551bf7a5b63', 3), ('9bd622f8426327adfd00724c09c67265', 2), ('bca4f962dea9a47ed8f5de6b7447729f', 1)]; newsrooms informados: {'20e99efbc35397313c86a590880ab071': 44, '44e0a182504b8be5a2c83ba38325f79c': 13, '1500178f974d0ffacec6d21aa6600d0c': 7, 'bca4f962dea9a47ed8f5de6b7447729f': 3, 'c7eda63103e4afe431ad7a30096a53ac': 5, 'ea45a73f426a329498176d5c8a29e062': 1, 'c085452be7f0a8d10b5f820f0b254650': 5, 'b9666825a8b63f8b872c38236c78cff3': 2, '9cf886e86b5746c77b0d93d97f1a2231': 3, '35bba2457e7b2309f85302a27a084d05': 667, 'ef60695eb3fb7758923a87e4c1b39cda': 2, '4e9c72e5e7c46d40ddc399ab50e3f7bc': 1, '7d1a9901563df5aa3bd0fcbedf2b27ea': 1, '59550d9bc12af1f0687cf312e9b318ef': 1, '466dd9e696c0bfd498bf6a5bb637d4d7': 1, '7dc5261f2710a6ed937c73dff1c52269': 29, '95dd2bbbc46e3fba74ed2aeecc055f52': 1, '89fa1093e1e659aa809bd19f06b7d85e': 1, '369f1c0f87a1e964f284618e1a924da9': 1, 'be7c86d1e0e754be68378fff5f8b98a9': 1, 'f7a792dd8b8f05baff1299de66019d46': 18, 'ac470031193880ad837ebb9d93a38bcb': 5, 'ed2f0f292cc46ca3c400745bf1d7f42c': 1, 'e877450b60851ee80dfbd551bf7a5b63': 14, '302def68671bdc9945df3eed2db94cbf': 10, '2f337cf0f4f7bf657e85c1deb7dba686': 12, '9bd622f8426327adfd00724c09c67265': 82, 'c2d47e125f69e7b1c55827c2241e4df9': 61, '1bf4e7c69490fc0fc784e2cf8b40553e': 1, 'cfd4ca17e30bb807c0e08ab144d47a32': 1, '3137eec457cae1d78a4bcb8c261f4521': 13, 'b13636b9912df2741366d82fc03af0a5': 1}
- **newscatcher:B**: 50 com story, 0 sem story; 45 IDs; maiores: [('1875b433e9e528af6751b058e3465edb', 2), ('0c14f95a4cda16430ee6f134942c1560', 2), ('46b9023f4b87c57021c41f529e02bb3c', 2), ('6cf97716de9395b63514a21947f96cf6', 2), ('29ec4c278bac0934d5caaf2cb4b74e0c', 2), ('600f6782dae1b06ba58c4680e69d4759', 1), ('5e3627b2cf289b3c3d339d8353e6a9bb', 1), ('0cc45807cf35d118a75bf6b241762a5a', 1), ('f7a775988f000e28774c03b89e4e640c', 1), ('54e130bfa6b0684d077048cdc8101560', 1)]; newsrooms informados: {'1875b433e9e528af6751b058e3465edb': 29, '0c14f95a4cda16430ee6f134942c1560': 20, '46b9023f4b87c57021c41f529e02bb3c': 28, '6cf97716de9395b63514a21947f96cf6': 22, '600f6782dae1b06ba58c4680e69d4759': 4, '29ec4c278bac0934d5caaf2cb4b74e0c': 16, '5e3627b2cf289b3c3d339d8353e6a9bb': 18, '0cc45807cf35d118a75bf6b241762a5a': 2, 'f7a775988f000e28774c03b89e4e640c': 3, '54e130bfa6b0684d077048cdc8101560': 1, 'ef436e94a99553b29d43f0a504f6f6a1': 10, 'a7f7e4a7a367390dea9afa57cbdcfbbb': 12, '343899a24857560995a607e9170fa822': 1, '5e1b9e8769fa5cedfbcdd97bca0fbb9a': 3, 'e4a7f1f9faee91913985e855c2aff330': 3, 'd8a351e4e4906a1b4aa2abfddd6876e6': 6, 'adbf20b017f88ee492f4d8453b1221a1': 6, '60a4026d0cbd6e85c62947299502a8e4': 2, '8a4115d106e3bbc97362bb4241083097': 6, 'f7473d8d55496be29d227abc93415267': 4, '47a37a305db30cd6e0cc48b13c88aa1e': 1, 'df1e4da5e80661738df2853f6e572907': 10, '1e0192ed5edcdc3fec9c8bb09fd44040': 4, 'a65784903e56f345de4b604b4c6a5081': 3, 'f87e814e36fa451e99371fb0d50e2aa1': 1, '15f6f14db112f6fe0f45292bb54d805a': 3, '2880022683591cabfe8ad8a1e688827f': 1, '1d1accf5e5fdb38e6782369dbe705b68': 2, '5010b7e15a16e5afc77336b704375cf7': 2, '2344c7573d975537e23d72d4c0eb7e3e': 6, '937ab8fac69703dbd7f2c97d2f5c653c': 2, '6402d1f29186ad1eda7dae2e2ae177cf': 2, 'ecb6b5df5795559396149bfe523bd366': 4, '90656e83d2f12b43959c7d7ee168b50c': 1, '461e503f2991d18b9be057e41198e50f': 1, '6d1513bd1ef7091983a2a1b0924c80db': 1, 'f75f3505f301bcc2db0a27c0748ffd25': 4, '23c2c8718271b0e54465997c176c8656': 3, 'ddd1c714d9349013a04f7c4a5de950d6': 2, 'd5625a6dfdde0173c85cd6bbced3f2ed': 2, 'dde9a48cd903aefe84503ad225afee1d': 3, '30ce91abf150af278d2b2f42943766aa': 2, '159c45055e9dabcc7167d1fc4f8c33c9': 1, '69f77bcd27a34398e5a8fc24ae055a81': 1, 'dc65929228d50fdc35444555ea06d794': 2}

`story.newsrooms` é preservado como informado pela API: não é número de artigos retornados nem confirmação de que todas as publicações sobre o evento foram agrupadas. Publicação, evento, tema e story são conceitos distintos; nenhuma publicação foi descartada por similaridade.

## 6. Campos disponíveis/ausentes

- **google:A** (n=70): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, summary: 0
- **newscatcher:A** (n=50): title: 0, url: 0, source: 0, domain: 0, published_at: 0, crawled_at: 0, language: 0, id: 0, story: 0, story_id: 0, story_newsrooms: 0, score: 0, content_type: 0, country: 0, entities: 50, snippet: 1, summary: 0
- **google:B** (n=32): title: 0, url: 0, source: 0, domain: 0, published_at: 0, language: 0, summary: 0
- **newscatcher:B** (n=50): title: 0, url: 0, source: 0, domain: 0, published_at: 0, crawled_at: 0, language: 0, id: 0, story: 0, story_id: 0, story_newsrooms: 0, score: 0, content_type: 0, country: 0, entities: 50, snippet: 3, summary: 0

## 7. Amostra manual

Seleção por espalhamento no ranking (até 20 por grupo; máximo 80) em `sample.csv`:

- google:A: 20
- newscatcher:A: 20
- google:B: 20
- newscatcher:B: 20

## 8. Análise: exemplos, URLs, metadados e stories

### Observado vs. interpretado

Os números das seções 2–7 são **observados** (retornos das APIs nesta
rodada). As avaliações abaixo são **interpretações editoriais** sobre esses
registros, sem notas numéricas e sem declarar superioridade por volume.

### Relevância e novidade

- **Tema A (IA):** os dois provedores capturaram os mesmos acontecimentos
  centrais da semana — lançamento do Gemini Helium e do Muse Glimmer 1.5,
  agentes de programação (Perplexity, Devin, GitLab Duo) e a pausa do
  experimento de agentes da OpenAI. No Google, porém, o mesmo evento do
  Gemini Helium se repete em dezenas de veículos como publicações separadas;
  no NewsCatcher, essas republicações aparecem **agrupadas por story**
  (ver abaixo), o que facilita perceber a repetição sem precisar deduplicar
  manualmente. Exemplo relevante nos dois: Reuters (Google) sobre acesso
  restrito a modelos internos da OpenAI.
- **Tema B (Ciência/Tecnologia):** diferença qualitativa mais nítida. O
  Google predominou em **retrospectivas/previsões de fim de ano** e páginas
  de referência. O NewsCatcher retornou mais **acontecimentos datados e
  concretos** dentro da janela móvel — operação da fonte de fótons de alta
  energia da China, financiamento de Anthropic para pesquisa biológica,
  unidade de pesquisa científica da Mistral, descoberta de possível planeta
  anão com IA (CNN) — ainda que também haja itens tangenciais/promocionais
  (ex.: “Cross-Model Coding Apps” no Tema A; veículos como Blogspot/DEV no
  Tema A incluem conteúdo gerado por usuários/blogs, não jornalismo editorial
  tradicional — a verificar por `content_type`/veículo).
- **Atualidade:** por usar janela móvel de 7 dias, o NewsCatcher incluiu 3
  (Tema A) e 7 (Tema B) artigos **fora** da janela completa de referência do
  Google (parte do dia corrente de 25 dez e/ou deslocamento do início),
  conforme contagem registrada por consulta. A comparação temporal, portanto,
  não é perfeitamente equivalente (ver Limitações).

### Diversidade e distribuição

- Tema A: Google 70 artigos/45 domínios, com concentração em `emergent.sh`
  (13) e `felloai.com` (5). NewsCatcher 50/39, com concentração menor
  (`dev.to` 6, `blogspot.com` 3) — mas parte dessa diversidade é de
  blogs/plataformas, não necessariamente de veículos editoriais.
- Tema B: Google 32/29 (pouco volume, muitos domínios únicos, porém
  predominantemente retratos de fim de ano). NewsCatcher 50/43, com
  distribuição mais plana (máx. 3 por domínio: `miragenews.com`, `bbc.com`).
- Em ambos os temas do NewsCatcher, todos os 50 artigos trazem
  `content_type` (Tema A: 48 `news_report`, 2 `analysis`; Tema B: 42
  `news_report`, 4 `interview`, 4 `analysis`), `country` (predominância US,
  seguida de IN/GB/UA/CN no Tema B) e `score` de ranking — metadados ausentes
  no Google.

### Agrupamentos story (verificação cruzada)

- **Tema A:** 50/50 artigos com story, em 32 IDs. O maior grupo
  (`20e99e…`, 4 artigos retornados, `newsrooms=44`) reúne quatro manchetes
  distintas sobre o **mesmo** lançamento do Gemini Helium (Digit, Gadgets360,
  MarketScreener, SEE News) — agrupamento coerente. O segundo
  (`44e0a1…`, 3 artigos, `newsrooms=13`) reúne VentureBeat/Medium/Indiatimes
  sobre o mesmo Muse Glimmer 1.5 — também coerente, incluindo um texto de
  blog (Medium) sobre o mesmo evento.
- **Tema B:** 50/50 com story, em 45 IDs (grupos de no máximo 2 retornados).
  O grupo `0c14f9…` (IBTimes + News-Pravda, `newsrooms=20`) trata do mesmo
  fato — a entrada em operação da fonte de raios-X de alta energia da China —
  sob ângulos complementares.
- **Ressalvas observadas:** `story.newsrooms` varia de 1 a 667 (Tema A) e
  não corresponde à contagem de artigos retornados; um mesmo evento pode
  aparecer também fora do grupo principal ou com enquadramentos distintos
  (ex.: “casamento” dos agentes da OpenAI aparece em veículos com stories e
  contagens diferentes). Não foram encontrados, nesta amostra, IDs que
  misturem de forma evidente **assuntos distintos**; ainda assim, o
  agrupamento é tratado como informação do provedor, não como verdade de
  evento — publicação, evento, tema e story foram mantidos separados.

### URLs e metadados

- **URLs:** Google = intermediárias (`news.google.com/rss/articles/...`,
  102/102), úteis como ponte, mas inferior para identificação direta do
  veículo/fonte sem resolução. NewsCatcher = URLs originais retornadas pela
  API em 100/100 registros, com `source.domain`/`source.name` explícitos —
  vantagem prática de proveniência e deduplicação futura por URL canônica.
- **Metadados NewsCatcher (observado):** `id`, `title`, `url`,
  `source.domain`, `source.name`, `published_at`, `crawled_at`, `language`,
  `content_type`, `story.id`, `story.newsrooms`, `score`, `country`,
  `snippet` (49/50 no Tema A; demais grupos completos) e `summary` presentes;
  **único campo sistematicamente ausente: `entities` (0/100 nos dois temas)**.
  A resposta traz ainda `count`, `effort`, `query`, `results`, `sort_by`,
  `took_ms` e `window` no nível raiz.
- **Metadados Google (observado):** título, URL, veículo, domínio derivado,
  data e descrição presentes; sem `content_type`, país, entidades, score ou
  agrupamento; idioma apenas o da consulta.

## 9. Limitações

- **Janelas não equivalentes:** Google = 7 dias completos UTC
  (18–25 dez, fim exclusivo); NewsCatcher = `search_window:"7d"` móvel.
  Observado: 3 (Tema A) e 7 (Tema B) artigos do NewsCatcher fora da janela
  completa de referência. Nenhum filtro absoluto foi inventado.
- **Limite de 50 no NewsCatcher:** ambas as buscas atingiram o teto
  (`limit: 50`), portanto há truncamento por ranking — contagens não
  representam o total existente na janela.
- **Effort low:** ranking e cobertura podem diferir de effort medium/high
  (5/10 créditos); esta rodada mede apenas o modo econômico.
- **Entities ausentes:** campo documentado, mas ausente em 100/100 registros
  retornados nesta rodada.
- **Story como dado do provedor:** agrupamentos foram verificados por
  títulos/veículos, sem confirmação editorial independente de eventos;
  `story.newsrooms` não foi interpretado como contagem de artigos.
- **Janela sazonal:** coleta em 25 dez (fim de ano), com retrospectivas/
  previsões predominando no Google (Tema B) — janela atípica.
- **Créditos:** nenhuma resposta informou consumo; saldo final não
  reconsultado (sem consulta extra, por restrição). Previsão de até
  2 créditos permanece não confirmada empiricamente.
- **Amostra:** 20 por grupo por espalhamento (80 total); grupos com menos
  resultados usariam todos — não ocorreu (todos atingiram 20).

## 10. Conclusão comparativa

**Houve ganho perceptível do NewsCatcher nesta rodada, mas circunscrito.**
Diferentemente de v1 (401 legado) e v2 (422 com payload incorreto), a v3
obteve respostas completas e utilizáveis nos dois temas. O ganho observado
**não** é de volume (50 está truncado pelo limite; Google retornou 70/32),
e sim de **organização e proveniência**: URLs originais com veículo/domínio
explícitos, metadados ricos e consistentes (`content_type`, `country`,
`score`, `crawled_at`, `summary`/`snippet`) e, principalmente, agrupamentos
`story` coerentes nos casos verificados — que tornam visível a repetição do
mesmo evento (Gemini Helium, Muse Glimmer, fonte de raios-X chinesa) sem
exigir deduplicação manual, preservando cada publicação.

No Tema B, o NewsCatcher também apresentou acontecimentos mais concretos e
datados, enquanto o Google predominou em balanços/previsões de fim de ano.
Em contrapartida, o NewsCatcher incluiu blogs/plataformas (DEV, Blogspot,
Medium) entre os resultados e não entregou `entities` nesta rodada; e a
janela móvel impede equivalência temporal estrita com o Google.

Recomendação para a decisão: **aprofundar a avaliação** do NewsCatcher como
fonte complementar (especialmente por story, URL original e metadados),
com uma rodada adicional fora do período de fim de ano, esforço a definir e,
se possível, limites absolutos de data documentados — sem que esta rodada,
isolada e sazonal, sustente por si só uma decisão de contratação.
