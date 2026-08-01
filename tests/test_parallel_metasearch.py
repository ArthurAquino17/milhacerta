"""Tests for parallel meta-search module."""

from __future__ import annotations

import pytest

from metasearch import MetaSearchInput
from parallel_metasearch import (
    ParallelSearchResults,
    ScrapeResult,
    format_search_results,
    parallel_metasearch,
)


class TestScrapeResult:
    """Tests for ScrapeResult dataclass."""

    def test_successful_result(self):
        """Test creating a successful scrape result."""
        result = ScrapeResult(
            source_id="google_flights",
            source_name="Google Voos",
            success=True,
            data={"items": [{"cash_price": 1500.00}]},
            duration_ms=250.5,
        )
        assert result.success
        assert result.source_id == "google_flights"
        assert result.error is None

    def test_failed_result(self):
        """Test creating a failed scrape result."""
        result = ScrapeResult(
            source_id="skyscanner",
            source_name="Skyscanner",
            success=False,
            error="Timeout after 15 seconds",
            duration_ms=15000.0,
        )
        assert not result.success
        assert result.error == "Timeout after 15 seconds"


class TestParallelSearchResults:
    """Tests for ParallelSearchResults aggregation."""

    def test_empty_results(self):
        """Test with no results or quotes."""
        results = ParallelSearchResults(kind="flight", total_sources=4)
        assert results.best_quote() is None
        assert results.price_range() is None
        assert results.successful_scrapes == 0

    def test_single_quote(self):
        """Test with single price quote."""
        from metasearch import CashQuote

        results = ParallelSearchResults(
            kind="flight",
            total_sources=4,
            quotes=[CashQuote(source_id="google_flights", price=1500.00)],
        )
        best = results.best_quote()
        assert best.source_id == "google_flights"
        assert best.price == 1500.00

    def test_multiple_quotes_range(self):
        """Test price range with multiple quotes."""
        from metasearch import CashQuote

        results = ParallelSearchResults(
            kind="flight",
            total_sources=4,
            quotes=[
                CashQuote(source_id="google_flights", price=1500.00),
                CashQuote(source_id="skyscanner", price=1300.00),
                CashQuote(source_id="kayak", price=1600.00),
            ],
        )
        price_range = results.price_range()
        assert price_range[0] == 1300.00  # min
        assert price_range[1] == 1600.00  # max
        assert results.best_quote().price == 1300.00

    def test_counts_only_requested_sources(self, monkeypatch):
        search = MetaSearchInput(
            kind="flight",
            origin="GRU",
            destination="REC",
            departure_date="2026-08-20",
        )

        def fake_scrape(source, search_url, kind):
            return ScrapeResult(source["id"], source["name"], True, {"items": []})

        monkeypatch.setattr("parallel_metasearch.scrape_single_source", fake_scrape)
        results = parallel_metasearch(search, {"google_flights": "https://example.com"})
        assert results.total_sources == 1
        assert results.successful_scrapes == 1
        assert results.failed_scrapes == 0

    def test_counts_route_airline_sources(self, monkeypatch):
        search = MetaSearchInput(
            kind="flight",
            origin="GRU",
            destination="REC",
            departure_date="2026-08-20",
        )

        def fake_scrape(source, search_url, kind):
            return ScrapeResult(source["id"], source["name"], True, {"items": [{"cash_price": 1200}]})

        monkeypatch.setattr("parallel_metasearch.scrape_single_source", fake_scrape)
        results = parallel_metasearch(search, {"airline_gol": "https://example.com/gol"})
        assert results.total_sources == 1
        assert results.successful_scrapes == 1
        assert results.best_quote().source_id == "airline_gol"


class TestFormatSearchResults:
    """Tests for result formatting."""

    def test_format_empty_results(self):
        """Test formatting empty results."""
        results = ParallelSearchResults(
            kind="flight",
            total_sources=4,
            successful_scrapes=0,
            failed_scrapes=4,
        )
        formatted = format_search_results(results)

        assert formatted["kind"] == "flight"
        assert formatted["summary"]["total_sources"] == 4
        assert formatted["summary"]["successful"] == 0
        assert formatted["summary"]["failed"] == 4
        assert formatted["best_quote"] is None
        assert formatted["price_range"] is None

    def test_format_with_quotes(self):
        """Test formatting results with prices."""
        from metasearch import CashQuote

        results = ParallelSearchResults(
            kind="flight",
            total_sources=4,
            successful_scrapes=3,
            failed_scrapes=1,
            total_duration_ms=1500.5,
            quotes=[
                CashQuote(source_id="kayak", price=1600.00),
                CashQuote(source_id="google_flights", price=1500.00),
                CashQuote(source_id="skyscanner", price=1300.00),
            ],
        )
        formatted = format_search_results(results)

        assert len(formatted["quotes"]) == 3
        # Quotes sorted by price ascending
        assert formatted["quotes"][0]["price"] == 1300.00
        assert formatted["quotes"][-1]["price"] == 1600.00
        # Best quote
        assert formatted["best_quote"]["price"] == 1300.00
        assert formatted["best_quote"]["estimated_miles"] < 30000
        # Price range
        assert formatted["price_range"]["spread"] == 300.00

    def test_format_detailed_results(self):
        """Test that detailed results include source info."""
        from metasearch import CashQuote

        scrape_result = ScrapeResult(
            source_id="google_flights",
            source_name="Google Voos",
            success=True,
            data={"items": [{"cash_price": 1500.00}]},
            duration_ms=250.0,
        )

        results = ParallelSearchResults(
            kind="flight",
            total_sources=1,
            successful_scrapes=1,
            failed_scrapes=0,
            results=[scrape_result],
            quotes=[CashQuote(source_id="google_flights", price=1500.00)],
        )
        formatted = format_search_results(results)

        detailed = formatted["detailed_results"][0]
        assert detailed["source_name"] == "Google Voos"
        assert detailed["success"] is True
        assert detailed["item_count"] == 1


class TestMetaSearchInput:
    """Tests for MetaSearchInput validation."""

    def test_valid_flight_search(self):
        """Test creating valid flight search input."""
        search = MetaSearchInput(
            kind="flight",
            origin="GRU",
            destination="REC",
            departure_date="2024-08-20",
            return_date="2024-08-25",
            travelers=2,
        )
        assert search.kind == "flight"
        assert search.origin == "GRU"

    def test_valid_hotel_search(self):
        """Test hotel search doesn't require origin."""
        search = MetaSearchInput(
            kind="hotel",
            origin="",
            destination="São Paulo",
            departure_date="2024-08-20",
            travelers=1,
        )
        assert search.kind == "hotel"

    def test_valid_car_search(self):
        search = MetaSearchInput(
            kind="car",
            origin="",
            destination="Recife",
            departure_date="2026-08-20",
            return_date="2026-08-25",
            travelers=1,
        )
        assert search.kind == "car"

    def test_invalid_date_format(self):
        """Test that invalid dates raise error."""
        with pytest.raises(ValueError, match="formato"):
            MetaSearchInput(
                kind="flight",
                origin="GRU",
                destination="REC",
                departure_date="20-08-2024",  # Wrong format
                travelers=1,
            )

    def test_return_before_departure(self):
        """Test that return before departure raises error."""
        with pytest.raises(ValueError, match="volta"):
            MetaSearchInput(
                kind="flight",
                origin="GRU",
                destination="REC",
                departure_date="2024-08-25",
                return_date="2024-08-20",  # Before departure
                travelers=1,
            )
