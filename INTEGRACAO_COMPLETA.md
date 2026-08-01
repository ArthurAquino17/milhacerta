# Integração Completa - Buscas Paralelas no MilhaCerta

## 🎯 O que foi integrado

Sistema completo de **buscas paralelas em meta-buscadores** com:
- ✅ Scraping automático de múltiplas fontes
- ✅ Histórico persistente de buscas
- ✅ Integração com motor de milhas
- ✅ Sugestão de programas baseada em preço
- ✅ Alertas de preço (scaffold pronto)

## 📦 Novos Módulos

### 1. `parallel_metasearch.py` (156 linhas)
Executa buscas paralelas em 4+ meta-buscadores simultaneamente.

**Funções principais:**
- `parallel_metasearch()` - Orquestra buscas paralelas
- `scrape_single_source()` - Scrapa uma única fonte
- `format_search_results()` - Formata para JSON

**Segurança:**
- Respeita robots.txt
- Timeout 15 segundos
- Máximo 2 MB por página
- Valida HTTPS apenas

### 2. `search_history.py` (267 linhas)
Armazena e gerencia histórico de buscas.

**Funções principais:**
- `save_search_result()` - Salva resultado da busca
- `get_search_history()` - Retorna histórico (últimas 50)
- `get_search_by_id()` - Busca específica
- `delete_search()` - Remove uma busca
- `clear_search_history()` - Limpa histórico
- `suggest_best_program()` - Sugere programa baseado em preço
- `create_decision_input()` - Converte para input do motor de decisão
- `get_alerts()` - Retorna alertas ativos (preparado para expansão)

**Storage:**
- Local: `%LOCALAPPDATA%\MilhaCerta\search_history.json`
- Ou: Variável `MILHACERTA_DATA_DIR`

## 🔌 Novos Endpoints

### Buscas Paralelas

#### `POST /api/parallel-search`
Busca paralela simples (sem histórico).

```bash
curl -X POST http://localhost:5000/api/parallel-search \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "flight",
    "origin": "GRU",
    "destination": "REC",
    "departure_date": "2024-08-20",
    "return_date": "2024-08-25",
    "travelers": 2,
    "search_urls": {
      "google_flights": "https://...",
      "skyscanner": "https://..."
    }
  }'
```

**Resposta:**
```json
{
  "kind": "flight",
  "summary": {
    "total_sources": 2,
    "successful": 2,
    "failed": 0,
    "duration_ms": 2500.5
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
  "quotes": [...],
  "detailed_results": [...]
}
```

#### `POST /api/parallel-search/with-history`
Busca paralela **com salvamento automático** no histórico.

Mesmo payload que acima, mas retorna além dos resultados:

```json
{
  "...resultados acima...",
  "saved_entry": {
    "id": "a1b2c3d4",
    "kind": "flight",
    "origin": "GRU",
    "destination": "REC",
    "departure_date": "2024-08-20",
    "return_date": "2024-08-25",
    "travelers": 2,
    "saved_at": "2024-08-20T15:30:00",
    "best_quote": {...},
    "price_range": {...}
  }
}
```

### Histórico de Buscas

#### `GET /api/search-history`
Lista todas as buscas (últimas 20 por padrão).

**Query params:**
- `kind` - Filtrar por tipo (flight, hotel, award)
- `limit` - Número máximo de resultados (padrão: 20)

```bash
curl "http://localhost:5000/api/search-history?kind=flight&limit=10"
```

**Resposta:**
```json
{
  "searches": [
    {
      "id": "a1b2c3d4",
      "kind": "flight",
      "origin": "GRU",
      "destination": "REC",
      "departure_date": "2024-08-20",
      "saved_at": "2024-08-20T15:30:00",
      "best_quote": {
        "source_id": "skyscanner",
        "price": 1300.00
      },
      "price_range": {...},
      "quotes": [...]
    }
  ],
  "count": 1,
  "stats": {
    "average_price": 1300.00,
    "min_price": 1300.00,
    "max_price": 1300.00
  }
}
```

#### `GET /api/search-history/<search_id>`
Detalhes de uma busca específica.

```bash
curl http://localhost:5000/api/search-history/a1b2c3d4
```

#### `DELETE /api/search-history/<search_id>`
Remove uma busca do histórico.

```bash
curl -X DELETE http://localhost:5000/api/search-history/a1b2c3d4
```

Retorna `204 No Content` se sucesso.

#### `POST /api/search-history/clear`
Limpa o histórico (opcionalmente por tipo).

```bash
# Limpa todo o histórico
curl -X POST http://localhost:5000/api/search-history/clear

# Limpa apenas voos
curl -X POST http://localhost:5000/api/search-history/clear \
  -H "Content-Type: application/json" \
  -d '{"kind": "flight"}'
```

### Integração com Motor de Milhas

#### `POST /api/search-result/suggest-program`
Sugere programas baseado no melhor preço encontrado.

```bash
curl -X POST http://localhost:5000/api/search-result/suggest-program \
  -H "Content-Type: application/json" \
  -d '{"best_quote_price": 1300.00}'
```

**Resposta:**
```json
{
  "best_cash_price": 1300.00,
  "suggestions": [
    {
      "program": "Smiles",
      "estimated_miles": 130000,
      "description": "Principal programa de GOL",
      "reasoning": "Com 1300.00, estimamos ~130000 milhas"
    },
    {
      "program": "LATAM Pass",
      "estimated_miles": 130000,
      "description": "Programa LATAM",
      "reasoning": "Com 1300.00, estimamos ~130000 milhas"
    },
    {
      "program": "Azul Fidelidade",
      "estimated_miles": 130000,
      "description": "Programa Azul",
      "reasoning": "Com 1300.00, estimamos ~130000 milhas"
    }
  ],
  "recommendation": "Compare milhas vs dinheiro com a calculadora do MilhaCerta"
}
```

#### `POST /api/search-result/to-decision`
Converte resultado de busca para formato do motor de decisão.

```bash
curl -X POST http://localhost:5000/api/search-result/to-decision \
  -H "Content-Type: application/json" \
  -d '{"search_id": "a1b2c3d4"}'
```

**Resposta:**
```json
{
  "destination": "REC",
  "origin": "GRU",
  "date": "2024-08-20",
  "cash_price": 1300.00,
  "fees": 0,
  "miles_price": 0,
  "travelers": 2
}
```

Pode ser enviado direto para `POST /api/flights/decision` para análise.

### Alertas

#### `GET /api/alerts`
Retorna alertas de preço ativos.

```bash
curl http://localhost:5000/api/alerts
```

**Resposta:**
```json
{
  "alerts": [],
  "message": "Alertas de preço - em desenvolvimento"
}
```

## 🔄 Fluxo Completo no Frontend

```
┌─────────────────────────────────┐
│ Usuário entra na aba "Viagens"  │
└────────────┬────────────────────┘
             │
             ▼
┌──────────────────────────────────────┐
│ Formulário: Origem, Destino, Datas  │
│ + URLs dos meta-buscadores           │
└────────────┬─────────────────────────┘
             │
             ▼
┌──────────────────────────────────────┐
│ POST /api/parallel-search/with-history
│ (ou apenas /api/parallel-search)      │
└────────────┬─────────────────────────┘
             │
             ▼
┌──────────────────────────────────────┐
│ Exibir resultados:                   │
│ - Melhor preço                       │
│ - Faixa de preços                    │
│ - Citações por fonte                 │
│ - Tempo total de busca               │
└────────────┬─────────────────────────┘
             │
      ┌──────┴──────┐
      │             │
      ▼             ▼
   [Salvar]    [Analisar com milhas]
      │             │
      │             ▼
      │   ┌─────────────────────────┐
      │   │ POST /api/search-result/│
      │   │ to-decision             │
      │   └──────────┬──────────────┘
      │              │
      │              ▼
      │   ┌─────────────────────────┐
      │   │ POST /api/flights/      │
      │   │ decision                │
      │   │ (motor de decisão)      │
      │   └─────────────────────────┘
      │
      ▼
┌──────────────────────────────────────┐
│ GET /api/search-history              │
│ (Exibir histórico de buscas)         │
└──────────────────────────────────────┘
```

## 📝 Exemplo de Uso Completo (Python)

```python
import requests

BASE_URL = "http://localhost:5000"

# 1. Executar busca paralela com histórico
search_response = requests.post(
    f"{BASE_URL}/api/parallel-search/with-history",
    json={
        "kind": "flight",
        "origin": "GRU",
        "destination": "REC",
        "departure_date": "2024-08-20",
        "return_date": "2024-08-25",
        "travelers": 2,
        "search_urls": {
            "google_flights": "https://www.google.com/travel/flights/...",
            "skyscanner": "https://www.skyscanner.com.br/flights/...",
        }
    }
)

search_data = search_response.json()
best_price = search_data["best_quote"]["price"]
search_id = search_data["saved_entry"]["id"]

# 2. Sugerir programas
programs = requests.post(
    f"{BASE_URL}/api/search-result/suggest-program",
    json={"best_quote_price": best_price}
).json()

print(f"Melhor preço: R$ {best_price}")
print(f"Programas sugeridos: {programs['suggestions']}")

# 3. Converter para motor de decisão
decision_input = requests.post(
    f"{BASE_URL}/api/search-result/to-decision",
    json={"search_id": search_id}
).json()

# 4. Análise com milhas
decision = requests.post(
    f"{BASE_URL}/api/flights/decision",
    json={
        **decision_input,
        "miles_price": 25000,
        "point_cost_cpm": 1.2,
    }
).json()

print(f"Análise: {decision['recommendation']}")

# 5. Ver histórico
history = requests.get(
    f"{BASE_URL}/api/search-history?kind=flight"
).json()

print(f"Total de buscas: {history['count']}")
print(f"Preço médio: R$ {history['stats']['average_price']}")
```

## 🛡️ Validações e Segurança

✅ **Validação de entrada:**
- Datas em formato YYYY-MM-DD
- Origem/destino: 3 letras (IATA)
- Viajantes: 1-9
- URLs: HTTPS obrigatório

✅ **Segurança de scraping:**
- robots.txt respeitado
- Apenas endereços públicos
- Máximo 2 MB por página
- Timeout 15s por fonte

✅ **Isolamento de erros:**
- Falha em 1 fonte não afeta outras
- Erro em scraping não quebra API
- Todas as exceções tratadas

## 📊 Armazenamento

### Search History
**Arquivo:** `%LOCALAPPDATA%\MilhaCerta\search_history.json`

**Exemplo:**
```json
[
  {
    "id": "a1b2c3d4",
    "kind": "flight",
    "origin": "GRU",
    "destination": "REC",
    "departure_date": "2024-08-20",
    "return_date": "2024-08-25",
    "travelers": 2,
    "saved_at": "2024-08-20T15:30:00.123456",
    "best_quote": {
      "source_id": "skyscanner",
      "price": 1300.00
    },
    "price_range": {
      "min": 1300.00,
      "max": 1500.00,
      "spread": 200.00
    },
    "total_sources": 4,
    "successful_scrapes": 3,
    "failed_scrapes": 1,
    "duration_ms": 2500.5,
    "quotes": [...]
  }
]
```

**Limite:** Últimas 50 buscas (depois apaga as mais antigas)

## 🚀 Próximas Melhorias

- [ ] Dashboard com gráficos de tendência de preço
- [ ] Alertas com notificações (email, push)
- [ ] Cache com TTL para respostas
- [ ] Retry automático com backoff
- [ ] Suporte a renderização JavaScript
- [ ] API de exportação (CSV, PDF)
- [ ] Machine learning para previsão de preço
- [ ] Integração com cartão de crédito para cashback

## 🧪 Testes

```bash
# Teste rápido
python example_parallel_search.py

# Suite completa
python -m pytest tests/test_parallel_metasearch.py -v
```

## 📞 Suporte

Para problemas ou perguntas:
- Verifique `.copilot_integration_report.txt`
- Leia `PARALLEL_METASEARCH.md`
- Consulte `example_parallel_search.py`
