# NewsCatcher — preparação da integração

> **Estado atual: infraestrutura corrigida para a nova News API.**
> O cliente usa `POST https://api.newscatcherapi.com/news-api/search` com o
> header `x-api-key`. O endpoint legado v3 (`v3-api.newscatcherapi.com`,
> `x-api-token`) é incompatível com as chaves atuais e não deve ser usado.
> A coleta experimental vive em scripts temporários fora de produção; nenhum
> coletor de produção foi integrado ao CLI.

## Finalidade da integração

O NewsCatcher é uma fonte complementar potencial para o NewsDiscovery_Test,
ao lado dos coletores existentes (Google News via RSS e GDELT). Esta etapa
**não** adiciona uma terceira fonte de coleta: apenas prepara credenciais,
configuração e transporte HTTP para que uma primeira consulta experimental
possa ser implementada depois, sem tocar nos coletores, na normalização,
na comparação ou na deduplicação atuais.

## Arquitetura dos módulos

```
local_secrets.example.py   modelo versionado (chave vazia)
local_secrets.py           cópia local com a chave real — ignorado pelo Git
src/newscatcher_config.py  leitura/validação da chave + base_url/timeout
src/newscatcher_client.py  transporte HTTP (headers, timeout, erros tipados)
tests/test_newscatcher.py  testes offline (sessão fake, sem rede)
```

Separação de responsabilidades:

- **`src/newscatcher_config.py`** — independente dos coletores. Lê
  `NEWSCATCHER_API_KEY` de `local_secrets.py`, valida a configuração
  (chave não vazia, `base_url` https, timeout positivo) e expõe
  `NewsCatcherConfig` (imutável) com `auth_headers` e `masked_api_key`.
  O `repr` da configuração **nunca** inclui a chave.
- **`src/newscatcher_client.py`** — cliente HTTP mínimo sobre a sessão
  injetável `requests` (mesmo padrão de `google_news.py`/`gdelt.py`).
  Monta o header `x-api-key`, aplica o timeout configurável, traduz
  códigos HTTP para exceções tipadas e **não** faz retries automáticos.
  Expõe `get_json` (ex.: assinatura `GET /news-api/subscription`) e
  `post_json` (ex.: busca `POST /news-api/search`) como transporte genérico,
  sem implementar parâmetros de busca ou parsing de artigos.
- **Credenciais** vivem apenas em `local_secrets.py` (raiz do projeto,
  fora do Git). O módulo `secrets.py` da biblioteca padrão **não** é
  usado, para evitar conflito de nomes.

Fluxo para experimentos (scripts temporários, fora de produção):

```
local_secrets.py ──> NewsCatcherConfig ──> NewsCatcherClient
                                              ├─ get_json("/news-api/subscription")
                                              └─ post_json("/news-api/search", payload)
                                                │
                        (script do experimento: parâmetros + mapeamento)
```

## Como configurar a API key

1. Obtenha uma chave no painel do NewsCatcher:
   <https://platform.newscatcherapi.com>
2. Na raiz do projeto, copie o modelo versionado para o arquivo local:

   ```powershell
   Copy-Item local_secrets.example.py local_secrets.py
   ```

   (O arquivo `local_secrets.py` já foi criado vazio nesta preparação;
   basta preencher a variável abaixo.)
3. Em `local_secrets.py`, preencha somente a cópia local:

   ```python
   NEWSCATCHER_API_KEY = "sua-chave-real"
   ```

4. Nunca coloque a chave em `local_secrets.example.py`, em código
   versionado, em logs ou em mensagens de erro. `local_secrets.py` está
   no `.gitignore` — verifique com `git check-ignore local_secrets.py`.

## Como executar os testes offline

```bash
python -m pytest tests -q
python -m pytest tests/test_newscatcher.py -q   # somente NewsCatcher
```

Os testes de `tests/test_newscatcher.py` são 100% offline: usam sessão
HTTP fake e chave sintética. Eles verificam leitura da configuração,
detecção de chave ausente/vazia/inválida, construção do header
`x-api-key`, timeout configurável, mapeamento de HTTP
401/403/429/5xx/outros e de falhas de conexão, ausência de retries e a
garantia de que a chave nunca aparece em `repr`, logs ou mensagens de erro.

## Endpoint e autenticação

Referência oficial consultada em 2026-12-25:

- Documentação: <https://docs.newscatcherapi.com>
- Autenticação: <https://docs.newscatcherapi.com/docs/get-started/authentication>
- Referência da News API: <https://docs.newscatcherapi.com/docs/api-reference/search/search-news>
- Migração da v3: <https://docs.newscatcherapi.com/docs/resources/migrate-from-v3>

O que a documentação oficial atual confirma:

- A API migrou da arquitetura v3 para a nova News API, com endpoints
  `/search`, `/stories/{story_id}` e `/articles` (além do produto Agent).
- Ambos os produtos usam **uma única API key** e um único saldo de créditos.

Infraestrutura atual (nova API):

- **Base URL:** `https://api.newscatcherapi.com`, configurável em
  `NewsCatcherConfig.base_url` (`DEFAULT_BASE_URL`).
- **Autenticação:** cabeçalho HTTP `x-api-key: <chave>` (nova API).
- **Busca:** `POST /news-api/search` — parâmetros exigidos pelo experimento:
  `languages: ["en"]`, janela temporal de 7 dias completos, `effort: "low"`,
  limite de até 50 artigos, sem paginação adicional.
- **Assinatura:** `GET /news-api/subscription` (plano/saldo/limites/stories)
  deve ser consultada uma única vez antes das buscas; se falhar, interromper.

> ⚠️ As páginas renderizadas da documentação oficial (SPA Mintlify)
> redirecionam para a home quando acessadas sem navegador; os nomes exatos
> dos campos de janela temporal/limite da nova API devem ser reconfirmados
> nas referências acima. O endpoint legado v3 **não** deve ser usado: ele
> retorna HTTP 401 para chaves da nova API (observado no experimento v1).

## Limitações e funcionalidades ainda não implementadas

- Nenhuma consulta implementada: sem parâmetros de busca, paginação,
  filtros de idioma/data ou parsing de artigos.
- Nenhum módulo de coleta NewsCatcher integrado ao CLI (`src/main.py`)
  e nenhuma alteração em Google News/GDELT, normalização, comparação
  ou deduplicação.
- Retries automáticos **não** implementados (decisão deliberada desta
  etapa): cada `get_json` executa no máximo uma requisição.
- Sem tratamento de rate limits além do mapeamento do HTTP 429 para
  `NewsCatcherRateLimitError`; nenhuma política de espera/backoff.
- Sem lógica editorial, agrupamento de eventos ou uso de créditos da API.

## Próximos passos (experimentos futuros)

1. Inserir a API key em `local_secrets.py` e rodar os testes offline.
2. Revalidar host/versão/autenticação na documentação oficial.
3. Implementar a primeira consulta mínima (endpoint + parâmetros) em um
   módulo de coleta separado, mantendo o cliente apenas como transporte.
4. Somente então avaliar a integração ao fluxo de normalização/comparação.
