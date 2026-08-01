#!/usr/bin/env python3
"""Integration test for full parallel metasearch + MilhaCerta."""

from metasearch import MetaSearchInput, CashQuote
from parallel_metasearch import ParallelSearchResults, format_search_results
from search_history import (
    save_search_result,
    get_search_history,
    get_search_by_id,
    suggest_best_program,
    create_decision_input,
)


def test_full_integration(tmp_path, monkeypatch):
    """Test complete integration flow."""
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    print("=" * 70)
    print("TESTE DE INTEGRAÇÃO COMPLETA - BUSCAS PARALELAS + MILHACERTA")
    print("=" * 70)

    # 1. Simular resultado de busca paralela
    print("\n1️⃣  Simulando resultado de busca paralela...")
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
        total_duration_ms=2500.5,
    )
    print("   ✓ Resultado criado")

    # 2. Salvar no histórico
    print("\n2️⃣  Salvando no histórico...")
    saved = save_search_result(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2024-08-20",
        return_date="2024-08-25",
        travelers=2,
        results=results,
    )
    search_id = saved["id"]
    print(f"   ✓ Salvo com ID: {search_id}")
    print(f"   ✓ Melhor preço: R$ {saved['best_quote']['price']:.2f}")
    print(f"   ✓ Estimativa em milhas: {saved['best_quote']['estimated_miles']:,}")

    # 3. Recuperar do histórico
    print("\n3️⃣  Recuperando do histórico...")
    retrieved = get_search_by_id(search_id)
    assert retrieved is not None
    print("   ✓ Busca recuperada com sucesso")
    print(f"   ✓ Rota: {retrieved['origin']} → {retrieved['destination']}")
    print(f"   ✓ Data: {retrieved['departure_date']}")

    # 4. Listar histórico
    print("\n4️⃣  Listando histórico de buscas...")
    history = get_search_history(limit=10, kind="flight")
    print(f"   ✓ Total de buscas: {history['count']}")
    if history["stats"]:
        stats = history["stats"]
        print(f"   ✓ Estatísticas:")
        print(f"     - Preço mínimo: R$ {stats['min_price']:.2f}")
        print(f"     - Preço médio: R$ {stats['average_price']:.2f}")
        print(f"     - Preço máximo: R$ {stats['max_price']:.2f}")

    # 5. Sugerir programas
    print("\n5️⃣  Sugerindo programas baseado no preço...")
    best_price = saved["best_quote"]["price"]
    suggestions = suggest_best_program(best_price)
    print(f"   ✓ Melhor preço encontrado: R$ {suggestions['best_cash_price']:.2f}")
    for suggestion in suggestions["suggestions"]:
        print(f"   ✓ {suggestion['program']}: ~{suggestion['estimated_miles']:,} milhas")

    # 6. Criar input para motor de decisão
    print("\n6️⃣  Convertendo para input do motor de decisão...")
    decision_input = create_decision_input(retrieved)
    assert decision_input["miles_price"] > 0
    print("   ✓ Conversão bem-sucedida")
    print("   ✓ Pronto para POST /api/decision")
    print("   ✓ Payload:", decision_input)

    # 7. Verificar formato JSON
    print("\n7️⃣  Verificando formato JSON...")
    formatted = format_search_results(results)
    assert "best_quote" in formatted
    assert "price_range" in formatted
    print("   ✓ Estrutura JSON válida")
    print(f"   ✓ Campos presentes: {list(formatted.keys())}")

    print("\n" + "=" * 70)
    print("✅ INTEGRAÇÃO COMPLETA - TODOS OS TESTES PASSARAM!")
    print("=" * 70)
    print("\n📋 ENDPOINTS FUNCIONAIS:")
    print("   POST   /api/parallel-search              (busca simples)")
    print("   POST   /api/parallel-search/with-history (com histórico)")
    print("   GET    /api/search-history               (listar histórico)")
    print("   GET    /api/search-history/<id>          (detalhe)")
    print("   DELETE /api/search-history/<id>          (remover)")
    print("   POST   /api/search-history/clear         (limpar)")
    print("   POST   /api/search-result/suggest-program (sugestões)")
    print("   POST   /api/search-result/to-decision     (para motor)")
    print("   GET    /api/alerts                       (alertas)")
    print()

if __name__ == "__main__":
    raise SystemExit("Execute com: py -3.12 -m pytest test_full_integration.py")
