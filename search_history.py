"""Storage and integration for parallel meta-search results in MilhaCerta."""

from __future__ import annotations

from datetime import datetime, date
import json
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4

from metasearch import CashQuote
from parallel_metasearch import ParallelSearchResults
from miles_calculator import estimate_ticket_miles
from platform_paths import data_dir
from ai.ai_engine import record_from_search, record_web_route_quote


_LOCK = Lock()


def search_history_path() -> Path:
    """Get path to search history storage."""
    return data_dir() / "search_history.json"


def _read_history() -> list[dict]:
    """Read search history from storage."""
    path = search_history_path()
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def _write_history(items: list[dict]) -> None:
    """Write search history to storage."""
    path = search_history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)


def save_search_result(
    kind: str,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    travelers: int,
    results: ParallelSearchResults,
) -> dict:
    """Save parallel search result to history.
    
    Args:
        kind: "flight", "hotel", "award"
        origin: Origin airport code
        destination: Destination airport code
        departure_date: YYYY-MM-DD
        return_date: YYYY-MM-DD (optional)
        travelers: Number of travelers
        results: ParallelSearchResults from parallel_metasearch()
    
    Returns:
        Saved entry with ID
    """
    search_id = str(uuid4())[:8]
    best_quote = results.best_quote()
    price_range = results.price_range()

    entry = {
        "id": search_id,
        "kind": kind,
        "origin": origin,
        "destination": destination,
        "departure_date": departure_date,
        "return_date": return_date,
        "travelers": travelers,
        "saved_at": datetime.now().isoformat(),
        "best_quote": {
            "source_id": best_quote.source_id,
            "price": best_quote.price,
            "estimated_miles": estimate_ticket_miles(best_quote.price)["estimated_miles"],
        } if best_quote else None,
        "price_range": {
            "min": price_range[0],
            "max": price_range[1],
            "spread": price_range[1] - price_range[0],
        } if price_range else None,
        "total_sources": results.total_sources,
        "successful_scrapes": results.successful_scrapes,
        "failed_scrapes": results.failed_scrapes,
        "duration_ms": results.total_duration_ms,
        "quotes": [
            {
                "source_id": q.source_id,
                "price": q.price,
                "estimated_miles": estimate_ticket_miles(q.price)["estimated_miles"],
            }
            for q in sorted(results.quotes, key=lambda q: q.price)
        ],
    }

    history = _read_history()
    history.insert(0, entry)
    # Keep only last 50 searches
    history = history[:50]
    _write_history(history)

    _feed_ai_from_search(entry, results)

    return entry


def _feed_ai_from_search(entry: dict, results: ParallelSearchResults | None = None) -> None:
    """Alimenta a IA de historico com os dados reais da web por rota.

    Usa o preco (em dinheiro) da melhor oferta encontrada na busca e a
    estimativa de milhas especifica de cada programa/companhia (via
    ``award_tables``) para registrar o CPM real por rota. Assim a IA compara
    o historico de tarifas por trecho usando valores observados na web.
    """
    best = entry.get("best_quote")
    if not best or not best.get("price"):
        return
    price = float(best["price"])
    route = f"{entry.get('origin', '')}-{entry.get('destination', '')}".strip("-")
    observed = (entry.get("departure_date") or date.today().isoformat())
    route_region = _infer_route_region(entry.get("origin", ""), entry.get("destination", ""))
    # Registro por programa usando o preco real da web e a estimativa por rota.
    record_web_route_quote(
        cash_price=price,
        route_region=route_region,
        cabin="economy",
        route=route,
        observed_on=observed,
        source="search",
    )


def _infer_route_region(origin: str, destination: str) -> str:
    """Infere a regiao da rota a partir dos IATAs (heuristica simples)."""
    domestic = {"GRU", "CGH", "GIG", "BSB", "REC", "SSA", "POA", "CNF", "FOR", "BEL", "SLZ", "FLN", "CWB", "VCP"}
    if origin in domestic and destination in domestic:
        return "brazil"
    intl_sa = {"EZE", "AEP", "SCL", "LIM", "BOG", "UIO", "ASU", "MVD", "CCS"}
    if destination in intl_sa or origin in intl_sa:
        return "south_america"
    return "north_america"


def save_assisted_search_result(
    kind: str,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    travelers: int,
    bot_result: dict,
) -> dict:
    """Save assisted bot/link search results with confidence metadata."""
    search_id = str(uuid4())[:8]
    results = bot_result.get("results", [])
    best_cash = bot_result.get("best_cash_result")
    best_miles = bot_result.get("best_miles_result")
    entry = {
        "id": search_id,
        "kind": kind,
        "origin": origin,
        "destination": destination,
        "departure_date": departure_date,
        "return_date": return_date,
        "travelers": travelers,
        "saved_at": datetime.now().isoformat(),
        "mode": "assisted_bot",
        "status": bot_result.get("status"),
        "loaded_count": bot_result.get("loaded_count", 0),
        "total_sources": bot_result.get("total_count", len(results)),
        "route_priority": bot_result.get("strategy", {}).get("route_priority", []),
        "best_quote": {
            "source_id": best_cash.get("tool"),
            "price": best_cash.get("cash_price"),
            "estimated_miles": estimate_ticket_miles(float(best_cash.get("cash_price")))["estimated_miles"],
            "confidence": best_cash.get("extraction_confidence"),
        } if best_cash and best_cash.get("cash_price") else None,
        "best_miles": {
            "source_id": best_miles.get("tool"),
            "miles": best_miles.get("miles"),
            "confidence": best_miles.get("extraction_confidence"),
        } if best_miles and best_miles.get("miles") else None,
        "sources": [
            {
                "source_id": item.get("tool"),
                "source_name": item.get("tool_name"),
                "status": item.get("status"),
                "cash_price": item.get("cash_price"),
                "miles": item.get("miles"),
                "automation_level": item.get("automation_level"),
                "reliability": item.get("reliability"),
                "extraction_confidence": item.get("extraction_confidence"),
                "extraction_status": item.get("extraction_status"),
                "url": item.get("url"),
            }
            for item in results
        ],
    }

    history = _read_history()
    history.insert(0, entry)
    history = history[:50]
    _write_history(history)

    _feed_ai_from_search(entry)

    return entry


def get_search_history(limit: int = 20, kind: str = "") -> dict:
    """Get search history.
    
    Args:
        limit: Maximum number of results
        kind: Filter by kind ("flight", "hotel", "award"), or empty for all
    
    Returns:
        Dict with searches and stats
    """
    history = _read_history()
    
    if kind:
        history = [h for h in history if h["kind"] == kind]
    
    history = history[:limit]
    
    # Calculate stats
    if history:
        prices = [h["best_quote"]["price"] for h in history if h["best_quote"]]
        avg_price = sum(prices) / len(prices) if prices else 0
        min_price = min(prices) if prices else 0
        max_price = max(prices) if prices else 0
    else:
        avg_price = min_price = max_price = 0

    return {
        "searches": history,
        "count": len(history),
        "stats": {
            "average_price": round(avg_price, 2),
            "min_price": round(min_price, 2),
            "max_price": round(max_price, 2),
        },
    }


def get_search_by_id(search_id: str) -> dict | None:
    """Get single search by ID."""
    history = _read_history()
    for item in history:
        if item["id"] == search_id:
            return item
    return None


def delete_search(search_id: str) -> bool:
    """Delete search from history."""
    history = _read_history()
    original_len = len(history)
    history = [h for h in history if h["id"] != search_id]
    if len(history) < original_len:
        _write_history(history)
        return True
    return False


def clear_search_history(kind: str = "") -> int:
    """Clear search history.
    
    Args:
        kind: Clear only specific kind ("flight", "hotel", "award"), or all if empty
    
    Returns:
        Number of entries deleted
    """
    history = _read_history()
    original_len = len(history)
    
    if kind:
        history = [h for h in history if h["kind"] != kind]
    else:
        history = []
    
    _write_history(history)
    return original_len - len(history)


def suggest_best_program(best_quote_price: float) -> dict:
    """Suggest which loyalty program to use based on best found price.
    
    Args:
        best_quote_price: Best cash price found in search
    
    Returns:
        Dict with program recommendations
    """
    from catalog import loyalty_catalog
    
    suggestions = []
    
    # Get flight programs (Smiles, LATAM Pass, Azul)
    programs = loyalty_catalog("loyalty_program", "")
    
    for program in programs[:3]:  # Top 3 programs
        name = program.get("name")
        description = program.get("description", "")
        
        estimated_miles = estimate_ticket_miles(best_quote_price)["estimated_miles"]
        
        suggestions.append({
            "program": name,
            "estimated_miles": estimated_miles,
            "description": description,
            "reasoning": f"Com {best_quote_price:.2f}, estimamos ~{estimated_miles:,} milhas"
        })
    
    return {
        "best_cash_price": best_quote_price,
        "suggestions": suggestions,
        "recommendation": "Compare milhas vs dinheiro com a calculadora do MilhaCerta"
    }


def create_decision_input(search_result: dict) -> dict:
    """Convert search result to decision_engine input format.
    
    Args:
        search_result: From save_search_result()
    
    Returns:
        Dict ready for /api/flights/decision endpoint
    """
    if not search_result["best_quote"]:
        raise ValueError("No quotes found to create decision input")
    
    best_price = float(search_result["best_quote"]["price"])
    estimated_miles = int(search_result["best_quote"].get("estimated_miles") or estimate_ticket_miles(best_price)["estimated_miles"])
    category = "hotel" if search_result.get("kind") == "hotel" else "domestic"
    decision_input = {
        "cash_price": round(best_price, 2),
        "miles_required": estimated_miles,
        "taxes": 0,
        "current_balance": 0,
        "acquisition_cost_cpm": 0,
        "transferable_points": 0,
        "transfer_bonus_percent": 0,
        "expires_in_days": None,
        "category": category,
    }
    return {
        **decision_input,
        "fees": 0,
        "miles_price": estimated_miles,
        "origin": search_result.get("origin", ""),
        "destination": search_result.get("destination", ""),
        "date": search_result.get("departure_date", ""),
        "departure_date": search_result.get("departure_date", ""),
        "return_date": search_result.get("return_date", ""),
        "travelers": search_result.get("travelers", 1),
        "search_id": search_result.get("id", ""),
        "search_kind": search_result.get("kind", ""),
        "best_quote": search_result["best_quote"],
        "decision_payload": decision_input,
    }


class SearchAlert:
    """Price alert for meta-search monitoring."""
    
    def __init__(self, search_id: str, target_price: float):
        self.search_id = search_id
        self.target_price = target_price
        self.created_at = datetime.now()
        self.last_checked = None
        self.triggered = False
    
    def check(self, current_price: float) -> bool:
        """Check if alert should trigger."""
        self.last_checked = datetime.now()
        if current_price <= self.target_price and not self.triggered:
            self.triggered = True
            return True
        return False
    
    def to_dict(self) -> dict:
        return {
            "search_id": self.search_id,
            "target_price": self.target_price,
            "created_at": self.created_at.isoformat(),
            "last_checked": self.last_checked.isoformat() if self.last_checked else None,
            "triggered": self.triggered,
        }


def get_alerts() -> dict:
    """Get active price alerts (stub for future implementation)."""
    return {
        "alerts": [],
        "message": "Alertas de preço - em desenvolvimento"
    }
