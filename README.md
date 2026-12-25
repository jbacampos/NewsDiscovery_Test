# NewsDiscovery_Test

Projeto de teste para descoberta e comparação de notícias entre o
Google News e o GDELT.

## Como funciona

1. As consultas são lidas de `config/queries.json` (ou de `--query`).
   Cada consulta pode ser uma string simples ou um objeto com `text`,
   `language` (`pt`, `en`, `es` ou `fr`) e, opcionalmente, `edition`
   geográfica (`{"gl": ..., "ceid": ...}`) para o Google News.
2. Para cada consulta, busca notícias no Google News (RSS público de
   pesquisa) e no GDELT (API DOC, modo `ArtList`), aplicando uma janela
   temporal de 7 dias (padrão, ajustável com `--days`). Sem `edition`,
   o Google News é consultado em modo **global** (sem restrição ao
   Brasil) e o GDELT sem recorte geográfico; o filtro de idioma do
   GDELT usa o operador `sourcelang:` dentro da consulta — um parâmetro
   `language=` separado não é suportado pela API e não é enviado.
   Uma falha em uma fonte não impede a outra — o erro fica registrado
   no relatório.
3. Os artigos são normalizados (`src/normalize.py`): título sem
   acentos/pontuação, URL canônica (sem `www`/tracking), domínio, data
   em ISO 8601 UTC e o idioma bruto informado pela fonte. A
   deduplicação interna ocorre **somente** por URL canônica: artigos
   com títulos iguais e URLs diferentes são preservados.
4. As duas listas são comparadas (`src/compare.py`): igualdade exata de
   URL canônica é o único **match confirmado**; títulos semelhantes são
   registrados apenas como **possível correspondência**
   (`possible_matches`, com `confirmed: false`), preservando os dois
   registros para inspeção.
5. O relatório completo é gravado em `output/results.json` com idioma
   da consulta, configuração geográfica, período efetivamente
   consultado, quantidade de resultados por consulta e mecanismo,
   erros e consultas que não puderam ser executadas
   (`summary.by_query` e `not_executed`).

## Estrutura

```
NewsDiscovery_Test/
├── README.md
├── requirements.txt
├── config/
│   └── queries.json
├── src/
│   ├── main.py
│   ├── google_news.py
│   ├── gdelt.py
│   ├── normalize.py
│   └── compare.py
├── output/
│   └── .gitkeep
└── tests/
    ├── test_normalize.py
    ├── test_compare.py
    ├── test_parsers.py
    └── test_main.py
```

## Instalação

```bash
pip install -r requirements.txt
```

## Uso

```bash
# Usa as consultas de config/queries.json
python src/main.py

# Consultas informadas pela linha de comando (podem ser repetidas)
python src/main.py --query "inteligência artificial" --query "mercado financeiro"

# Idioma (pt/en/es/fr), edição geográfica opcional e janela de 7 dias
python src/main.py --query "mercado" --language en --gl US --ceid US:en --days 7

# Ajusta a similaridade mínima para possível correspondência (0–1, padrão 0.6)
python src/main.py --threshold 0.5 --output output/results.json
```

Edite `config/queries.json` para trocar as consultas: strings simples,
objetos `{"text", "language", "edition"}` são aceitos sob a chave
`queries`, ou uma lista JSON direta.

## Testes e verificação estática

```bash
python -m pytest tests -q
python -m ruff check src tests
python -m ruff format --check src tests
```

Os testes são 100% offline: os parsers são exercitados com fixtures
locais e o fluxo do CLI com fetchers injetados.
