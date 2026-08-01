#!/usr/bin/env python3
"""Quick test script for parallel metasearch module."""

from metasearch import MetaSearchInput, CashQuote, SOURCES
from parallel_metasearch import (
    ParallelSearchResults,
    ScrapeResult,
    format_search_results,
)


def test_scrape_result():
    """Test ScrapeResult creation."""
    result = ScrapeResult(
        source_id="google_flights",
        source_name="Google Voos",
        success=True,
        data={"items": [{"cash_price": 1500.00}]},
        duration_ms=250.5,
    )
    assert result.success
    assert result.source_id == "google_flights"
    print("✓ ScrapeResult test passed")


def test_parallel_results():
    """Test ParallelSearchResults aggregation."""
    results = ParallelSearchResults(
        kind="flight",
        total_sources=4,
        quotes=[
            CashQuote(source_id="kayak", price=1600.00),
            CashQuote(source_id="google_flights", price=1500.00),
            CashQuote(source_id="skyscanner", price=1300.00),
        ],
    )
    best = results.best_quote()
    assert best.price == 1300.00
    assert results.price_range() == (1300.00, 1600.00)
    print("✓ ParallelSearchResults test passed")


def test_format_results():
    """Test result formatting."""
    result = ScrapeResult(
        source_id="google_flights",
        source_name="Google Voos",
        success=True,
        data={"items": [{"cash_price": 1500.00}]},
        duration_ms=250.0,
    )
    results = ParallelSearchResults(
        kind="flight",
        total_sources=4,
        successful_scrapes=1,
        failed_scrapes=3,
        results=[result],
        quotes=[CashQuote(source_id="google_flights", price=1500.00)],
        total_duration_ms=250.0,
    )
    formatted = format_search_results(results)

    assert formatted["kind"] == "flight"
    assert formatted["summary"]["total_sources"] == 4
    assert formatted["summary"]["successful"] == 1
    assert len(formatted["detailed_results"]) == 1
    print("✓ format_search_results test passed")


def test_sources_available():
    """Test that all source types are available."""
    for kind in ["flight", "hotel", "award"]:
        assert kind in SOURCES
        sources = SOURCES[kind]
        assert len(sources) > 0
        for source in sources:
            assert "id" in source
            assert "name" in source
            assert "url" in source
            assert "best_for" in source
    print(f"✓ SOURCES test passed ({len(SOURCES)} types available)")


def test_meta_search_input():
    """Test MetaSearchInput validation."""
    search = MetaSearchInput(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2024-08-20",
        return_date="2024-08-25",
        travelers=2,
    )
    assert search.kind == "flight"
    print("✓ MetaSearchInput validation test passed")


if __name__ == "__main__":
    try:
        test_scrape_result()
        test_parallel_results()
        test_format_results()
        test_sources_available()
        test_meta_search_input()
        print("\n✅ All tests passed!")
    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        exit(1)
