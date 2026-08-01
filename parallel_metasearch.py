"""Parallel meta-search scraping for flights, hotels, and awards."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Callable
import time

from web_scraping import ScrapingError, scrape_public_page
from miles_calculator import estimate_ticket_miles


@dataclass(frozen=True)
class ScrapeResult:
    """Result of scraping a single meta-search source."""
    source_id: str
    source_name: str
    success: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: float = 0.0


@dataclass
class ParallelSearchResults:
    """Aggregated results from parallel meta-search."""
    kind: str
    total_sources: int
    successful_scrapes: int = 0
    failed_scrapes: int = 0
    results: list[ScrapeResult] = field(default_factory=list)
    quotes: list[CashQuote] = field(default_factory=list)
    total_duration_ms: float = 0.0

    def best_quote(self) -> CashQuote | None:
        """Return the lowest priced quote found."""
        if not self.quotes:
            return None
        return min(self.quotes, key=lambda q: q.price)

    def price_range(self) -> tuple[float, float] | None:
        """Return (min_price, max_price) or None if no quotes."""
        if not self.quotes:
            return None
        prices = [q.price for q in self.quotes]
        return (min(prices), max(prices))


def scrape_single_source(
    source: dict[str, Any],
    search_url: str,
    kind: str,
) -> ScrapeResult:
    """Scrape a single meta-search source with timing."""
    source_id = source["id"]
    source_name = source["name"]
    start_time = time.time()

    try:
        data = scrape_public_page(search_url, kind)
        duration = (time.time() - start_time) * 1000
        return ScrapeResult(
            source_id=source_id,
            source_name=source_name,
            success=True,
            data=data,
            duration_ms=duration,
        )
    except (ScrapingError, ValueError) as error:
        duration = (time.time() - start_time) * 1000
        return ScrapeResult(
            source_id=source_id,
            source_name=source_name,
            success=False,
            error=str(error),
            duration_ms=duration,
        )


def parallel_metasearch(
    search_input: MetaSearchInput,
    search_urls: dict[str, str],
    max_workers: int = 4,
) -> ParallelSearchResults:
    """
    Scrape multiple meta-search sources in parallel.

    Args:
        search_input: Input with destination, dates, travelers
        search_urls: Dict mapping source_id to search URL (e.g., {"google_flights": "https://..."})
        max_workers: Maximum number of concurrent requests

    Returns:
        ParallelSearchResults with aggregated data and quotes
    """
    if search_input.kind not in SOURCES:
        raise ValueError(f"Invalid search kind: {search_input.kind}")

    available_sources = build_unified_search_sources(search_input)
    sources = [source for source in available_sources if source["id"] in search_urls]
    results = ParallelSearchResults(
        kind=search_input.kind,
        total_sources=len(sources),
    )

    start_time = time.time()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for source in sources:
            source_id = source["id"]
            url = search_urls[source_id]
            future = executor.submit(scrape_single_source, source, url, search_input.kind)
            futures[future] = source_id

        for future in as_completed(futures):
            result = future.result()
            results.results.append(result)

            if result.success and result.data:
                items = result.data.get("items", [])
                for item in items:
                    cash_price = item.get("cash_price")
                    if cash_price and cash_price > 0:
                        quote = CashQuote(source_id=result.source_id, price=cash_price)
                        results.quotes.append(quote)
                        break

    results.total_duration_ms = (time.time() - start_time) * 1000
    results.successful_scrapes = sum(1 for r in results.results if r.success)
    results.failed_scrapes = len(results.results) - results.successful_scrapes
    return results


def format_search_results(results: ParallelSearchResults) -> dict[str, Any]:
    """Format parallel search results for API response."""
    best = results.best_quote()
    price_range = results.price_range()

    return {
        "kind": results.kind,
        "summary": {
            "total_sources": results.total_sources,
            "successful": results.successful_scrapes,
            "failed": results.failed_scrapes,
            "duration_ms": round(results.total_duration_ms, 1),
        },
        "quotes": [
            {
                "source_id": q.source_id,
                "price": q.price,
                "estimated_miles": estimate_ticket_miles(q.price)["estimated_miles"],
            }
            for q in sorted(results.quotes, key=lambda q: q.price)
        ],
        "best_quote": {
            "source_id": best.source_id,
            "price": best.price,
            "estimated_miles": estimate_ticket_miles(best.price)["estimated_miles"],
        } if best else None,
        "price_range": {
            "min": price_range[0],
            "max": price_range[1],
            "spread": price_range[1] - price_range[0],
        } if price_range else None,
        "detailed_results": [
            {
                "source_id": r.source_id,
                "source_name": r.source_name,
                "success": r.success,
                "duration_ms": round(r.duration_ms, 1),
                "error": r.error,
                "item_count": len(r.data.get("items", [])) if r.data else 0,
            }
            for r in results.results
        ],
    }