# Parallel Meta-Search Scraping

Sistema robusto para buscas automáticas e paralelas em múltiplos meta-buscadores (Google Flights, Skyscanner, KAYAK, momondo, trivago, etc).

## Características

✅ **Buscas paralelas** - Múltiplas fontes em simultâneo com `ThreadPoolExecutor`  
✅ **Segurança** - Respeita `robots.txt`, limita tamanho, timeout configurable  
✅ **Agregação de dados** - Extrai preços e os ordena automaticamente  
✅ **Detecção de melhor oferta** - Identifica e retorna o preço mais baixo  
✅ **Relatórios detalhados** - Rastreamento por fonte (tempo, sucesso, erro)

## Uso Básico

### 1. Fazer busca paralela com URLs

```python
from metasearch import MetaSearchInput
from parallel_metasearch import parallel_metasearch, format_search_results

# Definir o que buscar
search_input = MetaSearchInput(
    kind="flight",
    origin="GRU",
    destination="REC",
    departure_date="2024-08-20",
    return_date="2024-08-25",
    travelers=2,
)

# Fornecer URLs de busca para cada meta-buscador
search_urls = {
    "google_flights": "https://www.google.com/travel/flights/search?...",
    "skyscanner": "https://www.skyscanner.com.br/flights/...",
    "kayak": "https://www.kayak.com.br/flights/...",
}

# Executar buscas em paralelo
results = parallel_metasearch(
    search_input=search_input,
    search_urls=search_urls,
    max_workers=4,
)

# Formatar para retorno na API
formatted = format_search_results(results)
```

### 2. Endpoint HTTP

```python
# POST /api/parallel-search
{
    "kind": "flight",
    "origin": "GRU",
    "destination": "REC",
    "departure_date": "2024-08-20",
    "return_date": "2024-08-25",
    "travelers": 2,
    "search_urls": {
        "google_flights": "https://...",
        "skyscanner": "https://...",
    }
}

# Resposta
{
    "kind": "flight",
    "summary": {
        "total_sources": 2,
        "successful": 2,
        "failed": 0,
        "duration_ms": 3500.5
    },
    "best_quote": {
        "source_id": "skyscanner",
        "price": 1300.00
    },
    "price_range": {
        "min": 1300.00,
        "max": 1500.00,
        "spread": 200.00
    },
    "quotes": [
        {"source_id": "skyscanner", "price": 1300.00},
        {"source_id": "google_flights", "price": 1500.00}
    ],
    "detailed_results": [
        {
            "source_id": "skyscanner",
            "source_name": "Skyscanner",
            "success": true,
            "duration_ms": 1750.2,
            "error": null,
            "item_count": 3
        },
        ...
    ]
}
```

### 3. Listar fontes disponíveis

```python
# GET /api/metasearch/sources/flight
{
    "kind": "flight",
    "count": 4,
    "sources": [
        {
            "id": "google_flights",
            "name": "Google Voos",
            "url": "https://www.google.com/travel/flights",
            "best_for": "Calendario de precos, datas flexiveis e acompanhamento."
        },
        ...
    ]
}
```

### 4. Demo com exemplos

```python
# GET /api/parallel-search/demo
```

Retorna estrutura esperada e exemplos de payload.

## Classes Principais

### `ScrapeResult`
Resultado de scraping de uma única fonte.

```python
@dataclass(frozen=True)
class ScrapeResult:
    source_id: str         # "google_flights", "skyscanner", etc
    source_name: str       # "Google Voos", "Skyscanner", etc
    success: bool          # Sucesso ou falha
    data: dict | None      # HTML parseado com items encontrados
    error: str | None      # Mensagem de erro (se falhou)
    duration_ms: float     # Tempo decorrido em milissegundos
```

### `ParallelSearchResults`
Agregação de resultados de múltiplas fontes.

```python
@dataclass
class ParallelSearchResults:
    kind: str                   # "flight", "hotel", "award"
    total_sources: int          # Total de fontes
    successful_scrapes: int     # Quantas conseguiram
    failed_scrapes: int         # Quantas falharam
    results: list[ScrapeResult] # Resultados detalhados
    quotes: list[CashQuote]     # Preços encontrados
    total_duration_ms: float    # Tempo total

    def best_quote(self) -> CashQuote | None:
        """Menor preço encontrado."""

    def price_range(self) -> tuple[float, float] | None:
        """(min, max) ou None."""
```

### `CashQuote`
Um preço encontrado.

```python
@dataclass(frozen=True)
class CashQuote:
    source_id: str  # Fonte que retornou este preço
    price: float    # Valor em reais
```

## Funções

### `parallel_metasearch()`
Executa buscas paralelas em múltiplas fontes.

```python
def parallel_metasearch(
    search_input: MetaSearchInput,
    search_urls: dict[str, str],
    max_workers: int = 4,
) -> ParallelSearchResults:
    """
    Args:
        search_input: Input validado com destino, datas, viajantes
        search_urls: Mapa de source_id -> URL de busca
        max_workers: Máximo de requisições simultâneas

    Returns:
        ParallelSearchResults com dados agregados
    """
```

### `scrape_single_source()`
Scrapa uma única fonte (usado internamente).

```python
def scrape_single_source(
    source: dict[str, Any],
    search_url: str,
    kind: str,
) -> ScrapeResult:
    """
    Scrapa uma fonte com timing e tratamento de erros.

    Respeita robots.txt, limita tamanho a 2MB, timeout 15s.
    """
```

### `format_search_results()`
Formata resultados para API JSON.

```python
def format_search_results(
    results: ParallelSearchResults
) -> dict[str, Any]:
    """
    Prepara resultados para retorno no Flask.
    Inclui resumo, melhor preço, faixa e detalhes por fonte.
    """
```

## Configuração

### Segurança
- **robots.txt**: Respeita automaticamente
- **Redirects**: Valida HTTPS
- **Tamanho**: Máximo 2 MB por página
- **Timeout**: 15 segundos por fonte
- **Paralelismo**: 4 workers padrão (configurável)

### Validação
```python
# Kind válidos
valid_kinds = {"flight", "hotel", "award"}

# Formato de datas
departure_date="2024-08-20"  # YYYY-MM-DD

# Número de viajantes
1 <= travelers <= 9

# Return date deve ser >= departure
```

## Exemplos

### Voo interno
```python
search = MetaSearchInput(
    kind="flight",
    origin="GRU",        # São Paulo
    destination="REC",   # Recife
    departure_date="2024-08-20",
    return_date="2024-08-25",
    travelers=1,
)
```

### Hotel em uma cidade
```python
search = MetaSearchInput(
    kind="hotel",
    origin="",           # Não necessário para hotel
    destination="São Paulo",
    departure_date="2024-08-20",
    return_date="2024-08-25",
    travelers=2,
)
```

### Award em programa de milhas
```python
search = MetaSearchInput(
    kind="award",
    origin="GRU",
    destination="MIA",
    departure_date="2024-09-15",
    travelers=1,
)
```

## Tratamento de Erros

Cada fonte é processada independentemente. Se falhar:

```python
result = ScrapeResult(
    source_id="skyscanner",
    source_name="Skyscanner",
    success=False,
    error="Timeout após 15 segundos",  # Mensagem legível
    duration_ms=15000.0,
)
```

Possíveis erros:
- `"A página excede o limite de 2 MB."`
- `"A fonte não retornou uma página HTML."`
- `"Não foi possível acessar a fonte dentro do tempo limite."`
- `"A fonte respondeu com HTTP 403."`
- `"A fonte não permite coleta automatizada em robots.txt."`
- `"Endereços locais, privados ou reservados não podem ser consultados."`

## Performance

### Timings Esperados
- **Sucesso**: 500-2000ms por fonte
- **Timeout**: ~15000ms se lento
- **Paralelo 4 workers**: ~Max(individual timings)

### Exemplo com 3 fontes
```
google_flights: 800ms
skyscanner: 1200ms     }
kayak: 950ms           } Paralelo = ~1200ms total

Serial seria ~3000ms
```

## Testes

```bash
# Testes básicos
python test_quick.py

# Com pytest (quando instalado)
python -m pytest tests/test_parallel_metasearch.py -v
```

## Integração com MilhaCerta

O módulo integra-se ao fluxo:

1. Usuário fornece URLs de busca no frontend
2. Endpoint POST /api/parallel-search valida e executa
3. Preços extraídos são retornados em formato padrão
4. Melhor oferta pode ser enviada direto para calculadora de milhas
5. Histórico mantém referências de comparação

## Próximos Passos

- [ ] Cache de resultados com TTL
- [ ] Retry automático para falhas transitórias
- [ ] Proxy rotation para respeitar rate limits
- [ ] Suporte a JavaScript rendering (Selenium/Puppeteer)
- [ ] Machine learning para detectar padrões de preço
