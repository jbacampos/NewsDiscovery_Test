# NewsCatcher × Google News — experimento comparativo v4 (nova API, en)

- Executado em (UTC): 2026-12-26T11:33:32Z
- Período-alvo (7 dias completos, início inclusivo/fim exclusivo): **2026-11-27T00:00:00Z a 2026-12-04T00:00:00Z**
- Janela Google: operadores `after:2026-11-27 before:2026-12-04` (7 dias completos UTC).
- Janela NewsCatcher: `search_window: "30d"` (janela móvel de 30 dias a partir do instante de cada chamada) **+ filtro local** por `published_at` na janela-alvo. As janelas **não** são equivalentes: o limite de 50 truncou a coleta dentro dos 30 dias (ver §11).

> Experimento controlado, **não** produção. Coletores, normalização e deduplicação existentes não foram alterados. URLs do Google são intermediárias e não foram resolvidas por scraping; URLs do NewsCatcher são preservadas como retornadas. Nenhuma publicação foi descartada por similaridade de título ou story.

## 0. Decisão temporal do NewsCatcher (documentação oficial, consultada em 2026-12-26)

A documentação oficial atual foi consultada (páginas `news/quickstart`, `news/filters`, `news/response-fields`, `news/articles`, `news/stories`):

- **`POST /news-api/search` não documenta parâmetros de datas absolutas.** Os campos `from_date`/`to_date` existem **apenas** no endpoint `/articles` (consulta booleana, 5 créditos/página), não em `/search`. Nenhum parâmetro temporal absoluto foi inventado para `/search`.
- O parâmetro temporal de `/search` é **`search_window`** (relativo, contado a partir de "agora"; ex.: `15m`, `2h`, `1d`, `7d`, `30d`). Sem `search_window`, um filtro de data escrito em `q` (ex.: "last week") define a janela — não usado aqui, porque `q` deve ser reutilizado exatamente como na v3.
- O plano gratuito tem **30 dias de histórico**; `search_window` maior que 30 dias é recusado (422) e janela maior que o histórico é cortada (`clamped: true`).
- Como o período-alvo está a ~29–30 dias do instante da coleta, a janela mais ampla disponível que o comporta é **`search_window: "30d"`** (roda executada em 2026-12-26T11:33Z; `window.from ≈ 2026-11-26T11:33Z`, `window.to ≈ 2026-12-26T11:33Z`, conforme retornado). Os artigos foram **filtrados localmente** por `published_at ∈ [2026-11-27, 2026-12-04)`.
- **Limitação efetiva (observada):** ambas as buscas atingiram o teto de 50 dentro dos 30 dias, com forte viés de recência. Apenas **8/50 (Tema A)** e **9/50 (Tema B)** caíram na janela-alvo. A coleta é uma **amostra truncada por ranking**, não a cobertura completa do período — **não** se afirma equivalência com o Google. `search_window: "7d"` **não** foi usado: produziria janela móvel de 26 dez, sem relação com o período-alvo.

> Nota sobre a documentação: as páginas renderizadas são SPA (Mintlify) e devolvem o shell ao cliente sem navegador; os parâmetros acima foram lidos das páginas-fonte oficiais equivalentes. Nenhum parâmetro fora da documentação foi enviado à API.

## 1. Consultas e parâmetros

### google:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"hl": "en", "after": "2026-11-27", "before": "2026-12-04"}`
- Retornados: 64; dentro da janela-alvo: 54; fora (04 dez, borda do feed): 10

### newscatcher:A

- Consulta exata: `new artificial intelligence model launch AI coding agent`
- Parâmetros: `{"q": "new artificial intelligence model launch AI coding agent", "effort": "low", "limit": 50, "languages": ["en"], "search_window": "30d"}`
- Retornados: 50; dentro da janela-alvo (filtro local): 8; fora: 42
- `window` retornada: `{"search_window": "30d", "hours": 720.0, "from": "2026-11-26T11:33:24+00:00", "to": "2026-12-26T11:33:24+00:00"}`; `count: 50`; `took_ms: 823`; `effort: low`; créditos informados: nenhum

### google:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"hl": "en", "after": "2026-11-27", "before": "2026-12-04"}`
- Retornados: 42; dentro da janela-alvo: 36; fora (04 dez, borda): 6

### newscatcher:B

- Consulta exata: `major scientific discovery technological breakthrough impact`
- Parâmetros: `{"q": "major scientific discovery technological breakthrough impact", "effort": "low", "limit": 50, "languages": ["en"], "search_window": "30d"}`
- Retornados: 50; dentro da janela-alvo (filtro local): 9; fora: 41
- `window` retornada: `{"search_window": "30d", "hours": 720.0, "from": "2026-11-26T11:33:26+00:00", "to": "2026-12-26T11:33:26+00:00"}`; `count: 50`; `took_ms: 701`; `effort: low`; créditos informados: nenhum

Execução: exatamente 4 buscas (2 por provedor), sem retries, sem consultas exploratórias adicionais e sem nova consulta de assinatura. Nenhum HTTP 429; `stopped_429: false`. Todos os HTTP foram 200.

## 2. Resultados por provedor e tema

| Grupo | Retornados | Na janela-alvo | Fora | Veículos únicos* | Domínios únicos* |
|---|---|---|---|---|---|
| google:A | 64 | 54 | 10 | 40 | 40 (`source_url`) |
| newscatcher:A | 50 | 8 | 42 | 7 | 7 |
| google:B | 42 | 36 | 6 | 32 | 32 (`source_url`) |
| newscatcher:B | 50 | 9 | 41 | 8 | 8 |

\* Sobre os artigos **dentro** da janela-alvo. Google: `domain` = host da URL intermediária (`news.google.com`); veículo/domínio editorial = `source`/`source_url`. NewsCatcher: `source.name`/`source.domain`.

Filtro local NewsCatcher (30 dias): Tema A — 8 dentro (30 nov: 1; 01 dez: 4; 02 dez: 1; 03 dez: 2), 42 fora (08–26 dez); Tema B — 9 dentro (28 nov: 1; 30 nov: 1; 01 dez: 2; 02 dez: 1; 03 dez: 4), 41 fora. O ranking de 30 dias priorizou material recente — truncamento por ranking, não ausência de cobertura na fonte.

## 3. Distribuição por veículo/domínio (top)

- **google:A** (54 na janela): Emergent (9 na janela; 10 retornados), About Amazon (5; 6), SiliconANGLE (3), Unite.AI (2), Livemint (2), TechGig (2), UrduPoint (2), KarloBag.eu (2), RS Web Solutions (2) — mais IT Pro, Yahoo Finance, CNBC, Business Insider, TechRepublic, Bloomberg.com, Firstpost, MarkTechPost, Decrypt, App Developer Magazine, The Rundown AI, Beinsure, Chain Store Age, Business Standard, The Economic Times, Moneycontrol, YourStory, BigGo Finance, Pasquale Pillitteri, CoinDCX, Simplilearn, Appinventiv, ETV Bharat, ARNnet, IT Brief Australia, `thedigitalbriefnews.com` (40 veículos na janela).
- **google:B** (36 na janela): The News International (3), MIT Technology Review (2), The Guardian (2), Federation of American Scientists (1), Science | AAAS (1), Scientific American (1), PBS (1), AZoM (1), CNBC (1), NBC News (1), Forbes (1), Britannica (1), LinkedIn (1), Innovation News Network (1), Press Information Bureau (1), Emergent (1), TechGig (1), BigGo Finance (1), Energy Magazine (1), The Globe and Mail (1), Modern Ghana (1), LPU (1), Ohio State University (1); Reuters e The Washington Post retornaram em 04 dez (borda, fora). 32 veículos na janela.
- **newscatcher:A** (8 na janela; 50 em 30 dias): PYMNTS, India Today, Deccan Chronicle, heise online, Bloomberg, BigGo, edaily.co.kr (이데일리), UaNews. Em 30 dias: Bloomberg (4), DEV Community (4), NaturalNews.com (2), heise online (2), WSJ (2), Crypto Briefing (2), BigGo (2), Yahoo (2), Medium (2), Shopping Blogspot (2), TNW, 9to5Mac, VentureBeat, Semafor, PCMag e outros.
- **newscatcher:B** (9 na janela; 50 em 30 dias): Times Now, Axios, The Conversation, The Independent, POLITICO, ThePrint, India Today, Trend Hunter, Analytics India Magazine. Em 30 dias: WSJ (2), IA UNN (2), Yahoo (2), NewsBytes (2), Indiatimes (2), Mirage News (2), BBC/BBC News, NYT, Nature, El País, Barron's, IBTimes, Axios, Investing.com, The Conversation, The Independent, POLITICO, ThePrint, VICE, Newsweek, India Today, Business Insider, TUOI TRE ONLINE, Pravda EN, Kathimerini, Phys.org, TechRadar, TokenPost, Futu Securities, Mezha/Euronews, Business Recorder, UC San Diego, Electronics Weekly, Slashdot, IzRus, Lianhe Zaobao, MyJoyOnline/Joy 99.7 FM e outros.

## 4. Créditos

- Saldo inicial conhecido (assinatura consultada apenas na v2, sem nova consulta nesta rodada): **9980 créditos**, plano `platform_free`; `credits_per_search {low: 1, medium: 5, high: 10}`.
- Previsão: 2 buscas `effort: low` = **até 2 créditos**.
- Créditos informados nas respostas v4: **nenhum** (as respostas trazem `count`, `took_ms`, `effort` e `window`, mas nenhum campo de créditos). Consumo efetivo **não confirmado empiricamente**; saldo final não reconsultado (sem consulta extra, por restrição).

## 5. Classificação editorial dos veículos

> Categorias editoriais; **não** são juízos de confiabilidade por artigo. Reputação geral do veículo, qualidade do artigo individual e relevância para o tema são avaliados separadamente (§6–§8). Nenhuma avaliação de confiabilidade foi inventada sem evidência nos registros.

| Categoria | Exemplos observados | Observação |
|---|---|---|
| Veículo jornalístico generalista | Google: CNBC, Business Insider, Bloomberg.com, Yahoo Finance, The Guardian, NBC News, Forbes, PBS, India Today, Firstpost, Business Standard, The Economic Times, Livemint, Moneycontrol, TechGig, The News International, The Globe and Mail. NewsCatcher: Bloomberg, WSJ, BBC, NYT, El País, Barron's, Newsweek, VICE, India Today, Times Now, POLITICO, The Independent, ThePrint. | Redações generalistas. |
| Veículo jornalístico especializado | Google: MIT Technology Review, Science \| AAAS, Scientific American, SiliconANGLE, TechRepublic, IT Pro, Decrypt, Chain Store Age, Energy Magazine, AZoM. NewsCatcher: heise online, TNW, 9to5Mac, VentureBeat (30d), PCMag (30d), PYMNTS, Semafor, Phys.org (30d), Slashdot (30d), Electronics Weekly (30d). | Cobertura setorial. |
| Publicação científica ou acadêmica | Google: Ohio State University, LPU (institucional), Britannica (referência). NewsCatcher: The Conversation, UC San Diego (30d). | Institucional/acadêmica; nem sempre notícia datada. |
| Publicação técnica ou profissional | Google: Unite.AI, MarkTechPost, App Developer Magazine, KarloBag.eu, Appinventiv, Simplilearn, Coursera. NewsCatcher: BigGo, Analytics India Magazine, runtimewire.com (30d), MLQ.ai (30d). | Análise técnica/guias comerciais adjacentes. |
| Blog independente | Google: Pasquale Pillitteri, Emergent (boletim/SEO de IA). NewsCatcher: Medium, Trend Hunter. | Qualidade varia por autor. |
| Plataforma de publicação aberta | NewsCatcher: DEV Community (dev.to, 4/50 em 30d), Medium (2), Shopping Blogspot (blogspot.com, 2). Google: LinkedIn (1). | UGC, não redação. |
| Site corporativo ou comunicado empresarial | Google: About Amazon (6 retornados em A), Ohio State, LPU. NewsCatcher: — na janela (Futu Securities em 30d). | Fonte primária; não é cobertura independente. |
| Agregador ou republicador | NewsCatcher: Yahoo, Mirage News, NewsBytes, Indiatimes, IA UNN, UaNews (republica CNBC), BigGo. Google: Yahoo Finance, BigGo Finance, UrduPoint, KarloBag.eu. | Mesmo texto em vários domínios. |
| Outros / indeterminado | Google: CoinDCX, Beinsure, Convergence Now. NewsCatcher: NaturalNews.com, principia-scientific.com (30d). | Indeterminado/fora do escopo principal. |

Separação obrigatória (observado): veículo generalista pode publicar artigo tangencial/promocional; blog pode publicar análise relevante; site corporativo é fonte primária. Por isso relevância/novidade são avaliadas por artigo (§6), não por veículo isolado.

## 6. Avaliação qualitativa dos artigos (amostra)

Amostra por espalhamento no ranking (`sample.csv`): google:A 20/54, newscatcher:A 8/8, google:B 20/36, newscatcher:B 9/9 — **57 artigos** (máx. 80). Sem notas numéricas.

### Tema A (IA) — Google (54 na janela)

- **Relevância/novidade:** núcleo forte e datado em torno do **AWS re:Invent (01 dez)**: lançamento do modelo aberto **Amazon Ergo** (1,1T parâmetros) e da família **NVIDIA Nemotron 4** — dezenas de manchetes sobre os mesmos dois anúncios (IT Pro, SiliconANGLE, Yahoo Finance, CNBC, Business Standard, Livemint, TechGig, UrduPoint, MarkTechPost, ETV Bharat). Também: Anthropic nega treinar Claude para sabotar usuários (Unite.AI, 27 nov), parcerias AWS–Anthropic/OpenAI (About Amazon), Kiro (TechRepublic), Cursor→Grok Build (Moneycontrol, KarloBag.eu, UrduPoint).
- **Problemas observados:** (i) concentração em `emergent.sh` (10/64 retornados — SEO/boletim com títulos-isca e temas tangenciais: salários por IA, "AI bionic eye"); (ii) About Amazon (6) = comunicados, fonte primária repetida; (iii) guias evergreen ("20 New Technology Trends in 2027", Simplilearn; "AI Crypto Coins", CoinDCX) — não são acontecimentos; (iv) 10/64 caíram em 04 dez (borda do feed, §11).
- **Atualidade:** datas 27 nov–03 dez com hora `08:00:00Z` quase uniforme (granularidade de dia do RSS).

### Tema A (IA) — NewsCatcher (8 na janela; 50 em 30 dias)

- **Na janela (8):** Cognition USD 78 bi (PYMNTS), Nemotron 4 (India Today + UaNews/CNBC, mesma story), ferramenta open-source AutoSE do IIIT-Hyderabad (Deccan Chronicle), Cursor→Grok Build (heise online), MiniMax para chips chineses (Bloomberg), entrevista CTO da Ramp (BigGo), modelo interno KT Corp (edaily). Todos datados e relevantes; nenhum evergreen óbvio na janela.
- **Fora da janela (42/50):** meados/fim de dezembro — Gemini Helium (18 dez), Muse Glimmer 1.5 (19–20 dez), Perplexity for Engineering (18 dez), Proton Lumo Code (11 dez), Moonshot/Anthropic/Astra (21–22 dez), além de UGC (DEV/Medium/Blogspot). Boa cobertura, mas fora do período comparável — não computada em §9.
- **Atualidade:** `published_at` com hora fina UTC em 50/50; `crawled_at` em 50/50.

### Tema B (Ciência/Tecnologia) — Google (36 na janela)

- **Relevância/novidade:** núcleo em torno de uma **alegação de ruptura criptográfica por IA** (Anthropic/Claude teria enfraquecido RSA) amplificada 28 nov–03 dez: Scientific American, MIT Technology Review, The Guardian, CNBC, NBC News, PBS, Forbes, BigGo Finance, The News International, Emergent, TechGig — muitos explicadores sobre o **mesmo tópico não confirmado**. Sólidos: ímã supercondutor 6T do Berkeley Lab (AZoM, 03 dez); descoberta microscópica p/ armazenamento de energia (Energy Magazine). Tangenciais/ruído: "Ohio State rankings" (institucional), "Britannica — Biology" (referência), "MIT 2027 Innovators" (chamada de prêmio), "Tesla/SpaceX merger", "Binance withdrawal issue".
- **Retrospectivas/previsões:** menor que na v3 (pré-Natal); persistem na borda fora da janela (Coursera "AI Trends 2027"; NewsGram "3 major AI breakthroughs in 2026", 04 dez). Dentro da janela predomina explicador de rumor.

### Tema B (Ciência/Tecnologia) — NewsCatcher (9 na janela; 50 em 30 dias)

- **Na janela (9):** análise Times Now sobre suposto quebra de código (28 nov), **Discovery Loop USD 1,2 bi** (Axios + Analytics India Magazine, mesma story), The Conversation (IA e perguntas existenciais), The Independent (revelação Anthropic/criptografia), POLITICO (transparência em pesquisa médica — tangencial), ThePrint (ChatGPT reduz tempo de pesquisa), India Today (suposta brecha RSA), Trend Hunter (tangencial). Amostra pequena por truncamento; sem evergreen dominante.
- **Fora da janela (41/50):** Anthropic bio-descobertas (BBC/Joy, 18 dez), HEPS China (24 dez), fraude em artigos por IA (NYT/Slashdot), retrospectivas 22–25 dez. Fora do período comparável.

### Resumos

- **NewsCatcher:** `summary` abstrativo presente em 17/17 na janela; `snippet` 15/17. Summaries fiéis aos títulos nos casos lidos (ex.: "Amazon released Ergo [...] on December 1"), úteis para triagem. Sem verificação contra texto completo (fora de escopo).
- **Google:** descrição do feed com HTML/link p/ URL intermediária (90/90 na janela), menos informativa, sem distinção título/corpo.

## 7. Agrupamentos `story` (análise aprofundada)

Método: até 20 agrupamentos por tema examinados (ID, nº de artigos retornados, `story.newsrooms`, títulos, veículos, mesmo acontecimento?, independentes/republicações/análises). `story.newsrooms` ≠ nº de artigos retornados (documentado: nº de publishers distintos que cobrem a story; parte do ranking) — mantidos separados. Situações: **A** coerente, **B** excessivamente amplo, **C** fragmentação.

Cobertura: Tema A — 50/50 com story, **46 IDs** (retorno 30 dias); 4 grupos com n=2. Tema B — 50/50 com story, **44 IDs**; maior grupo n=3. Na janela-alvo: A 8 artigos/7 stories; B 9 artigos/8 stories. Foram examinados todos os grupos multi-artigo (A: 4; B: 5), os pares da janela e singletons com `newsrooms` alto — ≥20 por tema incluindo singletons amostrados.

### Tema A — grupos multi-artigo

| # | Story ID | n | newsrooms | Títulos (veículo) | Avaliação |
|---|---|---|---|---|---|
| A1 | `b13636b9` | 2 | 35 | "Amazon Releases Free Open-Weight AI Model Ergo..." (NaturalNews, 04 dez); "Amazon Releases Free Coding AI Tool Ergo..." (NaturalNews, 05 dez) | **A (coerente), republicação:** mesmo lançamento Ergo (01 dez); mesmo veículo, variante da mesma matéria. Fora da janela. |
| A2 | `c7eda631` | 2 | 17 | "Perplexity launches a coding agent that swaps AI models mid-task" (TNW, 18 dez); "Perplexity wades into the AI coding wars..." (THE DECODER, 18 dez) | **A (coerente):** mesmo produto, veículos independentes. Fora. (ID já presente na v3.) |
| A3 | `1500178f` | 2 | 6 | "Meta Unveils Muse Glimmer 1.5..." (Analytics Insight, 19 dez); "Meta's new AI model... runs locally" (NewsBytes, 19 dez) | **A (coerente):** mesmo anúncio (18 dez). Fora. (ID já presente na v3.) |
| A4 | `069d0de2` | 2 | 11 | "Nvidia launches Nemotron 4..." (India Today, 01 dez); "Nvidia unveils open AI models — CNBC" (UaNews, 01 dez) | **A (coerente), republicação CNBC na UaNews. Dentro da janela** — único multi da janela em A. |

### Tema B — grupos multi-artigo

| # | Story ID | n | newsrooms | Títulos (veículo) | Avaliação |
|---|---|---|---|---|---|
| B1 | `1875b433` | 3 | 47 | "Anthropic unveils hundreds of potential biological AI discoveries" (BBC, 18 dez) + idem (Joy/MyJoyOnline, 18 dez) + "Claude... tens of thousands of potential scientific discoveries in genetics" (IA UNN, 18 dez) | **A (coerente), republicação BBC/Joy (manchete idêntica); IA UNN = enquadramento distinto do mesmo fato. Fora. (ID da v3.) |
| B2 | `9eb4cb23` | 2 | 17 | "AI Can Be New Beginning For Science, Say Nobel Medicine Laureates" (Barron's, 06 dez) + idem (Phys.org, 06 dez) | **A (coerente):** mesma declaração, veículos distintos. Fora. |
| B3 | `0c14f95a` | 2 | 14 | "China's High Energy Photon Source Begins Full Operation..." (IBTimes, 24 dez); "China opens world's brightest X-ray source..." (Pravda EN, 24 dez) | **A (coerente):** mesmo fato HEPS, ângulos complementares. Fora. (ID da v3.) |
| B4 | `df1e4da5` | 2 | 11 | "A.I. Discovers Possible Errors or Fraud in Hundreds of Science Papers" (NYT, 15 dez); idem (Slashdot, 16 dez) | **A (coerente).** Fora. |
| B5 | `e48f48bd` | 2 | 14 | "Discovery Loop [...] raises $1.2 billion" (Axios, 02 dez); "Jeff Dean's Discovery Loop Raises $1.2 Bn..." (Analytics India Magazine, 03 dez) | **A (coerente). Dentro da janela** — único multi da janela em B. |

### Fragmentação (situação C) e excesso (situação B)

- **C — Glimmer sob 2 IDs (Tema A):** Muse Glimmer 1.5 aparece em `1500178f` (19 dez, nr=6) **e** `44e0a182` (VentureBeat, 20 dez, "brings offline agents to a 32GB MacBook", nr=9). Mesmo lançamento (18 dez), enquadramentos anúncio vs. disponibilidade local mantidos separados. Fragmentação por ângulo, não erro grosseiro.
- **C — RSA sob 3–4 IDs (Tema B):** `76c18028` (India Today, 30 nov, nr=5), `78cb31e5` (The Independent, 01 dez, nr=2), `21316f6b` (Times Now análise, 28 nov, nr=11); fora: `6734793c` (WSJ, 05 dez, nr=6). Mesmo tópico-fato, enquadramentos revelação/análise/reação separados. "Story" ≠ "tópico".
- **Singletons com `newsrooms` alto:** A — `35bba245` (26 dez, nr=215, n=1), `9bd622f8` (Times Now, 21 dez, nr=75), `7dc5261f` (Bloomberg, 21 dez, nr=15). Indica cobertura ampla **fora** do retorno truncado a 50 (e `collapse=diverse` já rebaixa repetições) — limite do retorno, não necessariamente fragmentação interna.
- **B — excessivamente amplo:** nenhum grupo multi examinado misturou acontecimentos distintos. Candidatos são republicações (A1 mesmo veículo; B1 manchete idêntica BBC/Joy) — comportamento documentado ("Copies of one article are always one result").
- **Leitura:** agrupamento coerente onde verificável por títulos/summaries; granularidade por acontecimento+enquadramento. Em `effort: high` haveria merge de stories do mesmo evento (documentado), a 10 créditos/busca. Sem `/stories/{id}` (custo/buscas extras vedadas), a composição interna completa não foi verificada.

## 8. Campos disponíveis/ausentes

- **google:A** (54 na janela): title/url/source/domain/published_at/language/summary — 0 ausentes em cada campo.
- **newscatcher:A** (8 na janela): 0 ausentes em title/url/source/domain/published_at/crawled_at/language/id/story/score/content_type/country/summary; `entities` 8 ausentes; `snippet` 1 ausente.
- **google:B** (36): idem Google, 0 ausentes.
- **newscatcher:B** (9): idem NC; `entities` 9 ausentes; `snippet` 1 ausente.

`entities` 0/100 nos 30 dias é **consistente com a documentação**: campo **Enterprise** (requer `include: ["entities"]`); não é falha de coleta. `content_type` em 30d — A: 47 `news_report`, 2 `interview`, 1 `analysis`; B: 36/6/8. `country` — A: US 35, IN 6, DE 3...; B: US 17, GB 8, IN 8.... `score` em 100/100 (A 16,96–33,08; B 0,61–1,91; apenas a ordem importa).

## 9. Cobertura incremental (por acontecimento, dentro da janela-alvo)

Comparação por acontecimento (títulos/veículos/fatos), sem deduplicação destrutiva; publicações individuais preservadas. O Google não tem `story.id` — a correspondência é por análise de títulos/fatos.

### Tema A

| Acontecimento | Google | NewsCatcher | Quem encontrou |
|---|---|---|---|
| Amazon Ergo + AWS re:Invent | Sim — dezenas (IT Pro, SiliconANGLE, Yahoo Finance, About Amazon, Business Standard, Livemint, TechGig, UrduPoint, MarkTechPost, ETV Bharat) | **Não** na janela (NaturalNews 04–05 dez fora; `b13636b9` nr=35 indica cobertura na fonte, mas o retorno truncado não incluiu) | **Só Google** |
| NVIDIA Nemotron 4 | Sim (CNBC, Firstpost, Livemint) | Sim (India Today; UaNews/CNBC) — `069d0de2` | **Ambos** |
| AWS Kiro/agentes; Anthropic nega sabotagem; parcerias AWS–Anthropic/OpenAI | Sim | Não na janela | **Só Google** |
| Cursor → Grok Build | Sim (Moneycontrol, KarloBag.eu, UrduPoint) | Sim (heise) — `911dfa7b` | **Ambos** |
| Cognition USD 78 bi; AutoSE IIIT-Hyderabad; MiniMax chips CN; KT Corp; CTO Ramp | Não | Sim (PYMNTS; Deccan Chronicle; Bloomberg; edaily; BigGo) | **Só NewsCatcher** |
| Baseten USD 3 bi; SOV-Omni Salesforce; Savant Subquadratic | Sim (borda 04 dez/02 dez) | Não | **Só Google** |

### Tema B

| Acontecimento | Google | NewsCatcher | Quem encontrou |
|---|---|---|---|
| Alegação Anthropic/Claude enfraquece RSA + alarme NSA/Big Tech | Sim — núcleo dominante (SciAm, MIT TR, Guardian, CNBC, NBC, PBS, Forbes, BigGo, News Intl, Emergent, TechGig); Reuters/WaPo 04 dez (borda) | Sim, parcial (India Today; The Independent; Times Now análise) — 3 stories | **Ambos** (Google mais amplo) |
| Discovery Loop USD 1,2 bi | Não | Sim (Axios; Analytics India Mag.) — `e48f48bd` | **Só NewsCatcher** |
| ChatGPT reduz tempo de pesquisa | Não | Sim (ThePrint) | **Só NewsCatcher** |
| Ímã 6T Berkeley Lab; Aviamost ChatGPT-cientistas; VinFuture | Sim | Não na janela | **Só Google** |
| Plano Trump transparência médica | Não | Sim (POLITICO) — tangencial | **Só NewsCatcher** |
| Retrospectivas/previsões 2026/2027 | Fora (Coursera, NewsGram 04 dez) | Fora (DeepMind review; Euronews 22–25 dez) | Fora — não comparável |

**Síntese:** na janela, o Google cobriu densamente Ergo/re:Invent perdido pelo retorno truncado do NC; o NC capturou 5–6 exclusivos datados por tema. Nemotron, Cursor→Grok e RSA foram de ambos. Ganho complementar real, pequeno e assimétrico — contaminado pelo truncamento (NC tem Ergo em 30d sob `b13636b9`). Sem coleta completa, sem superioridade afirmável.

## 10. URLs e metadados

- **URLs:** Google = intermediárias (`news.google.com/rss/articles/...`, 106/106 retornadas). NewsCatcher = originais como retornadas (100/100 em 30d; 17/17 na janela), com `source.domain/name` coerentes com o host nos casos verificados. Vantagem de proveniência persiste.
- **Metadados NC:** `id/title/url/source{domain,name}/published_at/crawled_at/language/content_type/story{id,newsrooms}/score/country/snippet/summary` em ~100% (`snippet` 98/100 em 30d; `entities` 0/100 Enterprise). Raiz: `query/effort/sort_by/took_ms/window{search_window,hours,from,to}/count/results`.
- **Metadados Google:** título, URL intermediária, veículo, `source_url`, data (dia, `08:00:00Z`), descrição HTML; sem `content_type`/país/score/story; idioma só o da consulta. Todos os 100 artigos NC têm `language: "en"` (filtro efetivo).

## 11. Limitações metodológicas

- **Não-equivalência estrutural:** Google = 7 dias completos absolutos. `/search` não tem datas absolutas documentadas (`from_date`/`to_date` só em `/articles`, consulta booleana, 5 cr/página — fora do endpoint fixado para esta rodada). Usado `search_window: "30d"` + filtro local. **Truncamento:** teto de 50/30d capturou 8 (A) e 9 (B) na janela, com viés de recência. Nenhuma equivalência afirmada.
- **Borda do feed Google:** 16/106 retornadas em 04 dez (`08:00:00Z`), fora por 8h sob leitura UTC estrita apesar de `after:/before:`. Tratadas como fora (conservador), preservadas em `articles_outside_window`.
- **Effort low:** medium/high podem diferir (high mescla stories do mesmo evento; 10 cr). Mede-se só o econômico. `collapse=diverse` (padrão, inalterado) rebaixa repetições — `n` por story subestima cobertura.
- **`entities` Enterprise:** exige plano pago via `include`; ausência esperada no gratuito.
- **Story como dado do provedor:** verificado por títulos/summaries; sem leitura integral nem `/stories/{id}` (custo/buscas extras vedadas). `newsrooms` ≠ artigos retornados.
- **Classificação editorial:** por nome/domínio + evidências nos títulos; sem verificação externa artigo a artigo. Categoria ≠ confiabilidade.
- **Créditos:** não informados nas respostas; saldo não reconsultado. Previsão ≤2 cr não confirmada.
- **Histórico:** coleta a 29,5 dias do início — no limite dos 30 dias do plano gratuito; coleta posterior cortaria o início (`clamped`).

## 12. Conclusão comparativa com a v3

**Persiste (consistente fora do Natal):**

1. **Metadados/URLs:** URLs originais + metadados ricos do NC; summaries úteis; `entities` ausente (agora explicado como Enterprise).
2. **Stories coerentes e estáveis:** IDs de dezembro (Helium, Glimmer, Perplexity, HEPS, bio-Anthropic) reapareceram no retorno de 30d da v4 com composição coerente.
3. **Google repete sem agrupar:** Ergo/re:Invent em dezenas de veículos como publicações separadas, como Gemini Helium na v3 — custo editorial sem `story`.

**Não se confirmou / mudou:**

4. **"Acontecimentos mais concretos" no Tema B não virou superioridade demonstrável:** com 30d, a coleta NC foi tão truncada (9/50) que nenhuma superioridade de cobertura pode ser afirmada; na interseção, ambos capturaram RSA, com exclusivos pontuais dos dois lados. Na v3, parte dessa vantagem era artefato da janela móvel centrada no presente.
5. **Equivalência histórica via `/search` inviável:** sem datas absolutas, retrospecto a 29 dias + teto de 50 torna a comparação assimétrica por construção (42 e 41 fora vs. 3 e 7 na v3).
6. **Fragmentação por enquadramento** (não explícita na v3): Glimmer 2 IDs, RSA 3–4 IDs. Em `high` haveria merge (documentado), a 10× o custo.

**Resposta aos objetivos:** o Google **acrescenta valor complementar claro** (único a cobrir Ergo/re:Invent densamente na janela e itens datados do Tema B perdidos pelo truncamento). O NewsCatcher oferece **ganho incremental real, pequeno e não demonstrável como superioridade** (5–6 exclusivos datados/tema, summaries, proveniência, stories coerentes), parte do qual é mais publicações sobre os mesmos acontecimentos (republicações agrupadas). **Sem recomendação de contratação** nesta rodada: seria preciso avaliar `/articles` com `from_date/to_date` (retrospecto paginável documentado) **ou** coleta prospectiva com janela curta, e repetir fora de sazonalidade. A v4 confirma que a vantagem v3 de organização/proveniência persiste; a de cobertura histórica via `/search`, não sobrevive à equivalência temporal.

## 13. Arquivos desta rodada

- `output/news_providers_test_v4/results.json` — metadados, buscas (na janela + fora preservados), diversidade, stories, campos ausentes, amostra.
- `output/news_providers_test_v4/sample.csv` — 57 artigos (20/8/20/9), espalhamento, só dentro da janela-alvo.
- `output/news_providers_test_v4/report.md` — este relatório.
- Temporários (`.collector_v4.py`, `.analyze_v4.py`, `.build_outputs.py`, `_raw.json`) mantidos para reprodutibilidade; nenhum coletor de produção criado ou alterado.






