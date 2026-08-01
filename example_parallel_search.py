#!/usr/bin/env python3
"""Example: Using parallel meta-search for flight comparison."""

from metasearch import MetaSearchInput, CashQuote
from parallel_metasearch import (
    ParallelSearchResults,
    format_search_results,
    scrape_single_source,
)


def example_1_simulated_search():
    """Example 1: Simulated parallel search with mock results."""
    print("=" * 60)
    print("EXEMPLO 1: Busca Paralela Simulada")
    print("=" * 60)

    # Criar resultado simulado
    results = ParallelSearchResults(
        kind="flight",
        total_sources=4,
        successful_scrapes=3,
        failed_scrapes=1,
        quotes=[
            CashQuote(source_id="google_flights", price=1500.00),
            CashQuote(source_id="skyscanner", price=1300.00),
            CashQuote(source_id="kayak", price=1400.50),
        ],
        total_duration_ms=2800.5,
    )

    formatted = format_search_results(results)

    print(f"\nRota: GRU -> REC")
    print(f"Datas: 20/08/2024 a 25/08/2024")
    print(f"Viajantes: 2")
    print()
    print(f"📊 RESUMO:")
    print(f"   Total de fontes: {formatted['summary']['total_sources']}")
    print(f"   Sucessos: {formatted['summary']['successful']}")
    print(f"   Falhas: {formatted['summary']['failed']}")
    print(f"   Tempo total: {formatted['summary']['duration_ms']:.0f}ms")
    print()

    if formatted["best_quote"]:
        best = formatted["best_quote"]
        print(f"🏆 MELHOR OFERTA:")
        print(f"   Fonte: {best['source_id']}")
        print(f"   Preço: R$ {best['price']:.2f}")
    print()

    if formatted["price_range"]:
        price_range = formatted["price_range"]
        print(f"💰 FAIXA DE PREÇOS:")
        print(f"   Mínimo: R$ {price_range['min']:.2f}")
        print(f"   Máximo: R$ {price_range['max']:.2f}")
        print(f"   Diferença: R$ {price_range['spread']:.2f}")
    print()

    print("📋 CITAÇÕES POR FONTE:")
    for quote in formatted["quotes"]:
        print(f"   {quote['source_id']:20s} R$ {quote['price']:8.2f}")
    print()

    print("🔍 RESULTADOS DETALHADOS:")
    for detail in formatted["detailed_results"][:2]:  # Primeiras 2
        status = "✓" if detail["success"] else "✗"
        print(f"   {status} {detail['source_name']:20s} ({detail['duration_ms']:6.0f}ms)")


def example_2_real_search_urls():
    """Example 2: How to use real search URLs."""
    print("\n" + "=" * 60)
    print("EXEMPLO 2: URLs Reais para Busca")
    print("=" * 60)

    search_input = MetaSearchInput(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2024-08-20",
        return_date="2024-08-25",
        travelers=2,
    )

    print(f"\n🔍 BUSCA CONFIGURADA:")
    print(f"   Tipo: {search_input.kind}")
    print(f"   Origem: {search_input.origin}")
    print(f"   Destino: {search_input.destination}")
    print(f"   Ida: {search_input.departure_date}")
    print(f"   Volta: {search_input.return_date}")
    print(f"   Viajantes: {search_input.travelers}")
    print()

    search_urls = {
        "google_flights": "https://www.google.com/travel/flights/search",
        "skyscanner": "https://www.skyscanner.com.br/flights/",
        "kayak": "https://www.kayak.com.br/flights/",
    }

    print("🌐 URLS PARA SCRAPAR:")
    for source_id, url in search_urls.items():
        print(f"   {source_id:20s} {url}")
    print()

    print("⏳ COMO EXECUTAR:")
    print("""
    from parallel_metasearch import parallel_metasearch
    
    results = parallel_metasearch(
        search_input=search_input,
        search_urls=search_urls,
        max_workers=4
    )
    
    formatted = format_search_results(results)
    """)


def example_3_api_usage():
    """Example 3: Using HTTP API endpoints."""
    print("\n" + "=" * 60)
    print("EXEMPLO 3: Endpoints HTTP do Flask")
    print("=" * 60)

    print("\n1️⃣  LISTAR SOURCES POR TIPO:")
    print("""
    GET /api/metasearch/sources/flight
    
    Retorna todas as fontes disponíveis para voos.
    """)

    print("2️⃣  DEMO DO SISTEMA:")
    print("""
    GET /api/parallel-search/demo
    
    Mostra estrutura esperada e exemplos de payload.
    """)

    print("3️⃣  EXECUTAR BUSCA PARALELA:")
    print("""
    POST /api/parallel-search
    
    Payload:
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
            "kayak": "https://..."
        }
    }
    """)


def example_4_source_types():
    """Example 4: Understanding source types."""
    print("\n" + "=" * 60)
    print("EXEMPLO 4: Tipos de Busca e Fontes")
    print("=" * 60)

    from metasearch import SOURCES

    for kind, sources in SOURCES.items():
        print(f"\n📍 {kind.upper()}:")
        for source in sources:
            print(f"   • {source['name']:20s} ({source['id']:15s})")
            print(f"     👉 {source['best_for']}")


def example_5_error_handling():
    """Example 5: How errors are handled."""
    print("\n" + "=" * 60)
    print("EXEMPLO 5: Tratamento de Erros")
    print("=" * 60)

    print("""
Cada fonte é processada independentemente. Se uma falhar,
outras continuam e você recebe:

{
    "summary": {
        "total_sources": 4,
        "successful": 3,      ← 3 funcionaram
        "failed": 1,          ← 1 falhou
        "duration_ms": 2500
    },
    "quotes": [              ← Você ainda tem os outros preços
        {"source_id": "kayak", "price": 1400.50},
        {"source_id": "skyscanner", "price": 1300.00}
    ],
    "detailed_results": [
        {
            "source_id": "skyscanner",
            "success": true,
            "error": null
        },
        {
            "source_id": "momondo",
            "success": false,
            "error": "Timeout após 15 segundos"
        }
    ]
}

Possíveis erros:
  • Timeout após 15 segundos
  • Página excede limite de 2 MB
  • Não é HTML/XHTML
  • robots.txt bloqueia acesso
  • HTTP 403, 404, 500, etc
  • Endereço privado/local
    """)


if __name__ == "__main__":
    example_1_simulated_search()
    example_2_real_search_urls()
    example_3_api_usage()
    example_4_source_types()
    example_5_error_handling()

    print("\n" + "=" * 60)
    print("✅ Para mais informações, veja PARALLEL_METASEARCH.md")
    print("=" * 60 + "\n")
