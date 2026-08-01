from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
import os
from pathlib import Path
import re
import unicodedata
from threading import Lock
from time import monotonic
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from assisted_search import CITY_ALIASES
from airport_data import search_airports
from platform_paths import data_dir


SERPAPI_URL = "https://serpapi.com/search.json"
CACHE_TTL_SECONDS = 10 * 60
TRAVEL_CLASSES = {"economy": 1, "premium_economy": 2, "business": 3, "first": 4}
_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_CACHE_LOCK = Lock()


class SerpApiError(RuntimeError):
    pass


@dataclass(frozen=True)
class FlightSearch:
    origin: str
    destination: str
    outbound_date: str
    return_date: str = ""
    adults: int = 1
    travel_class: str = "economy"
    currency: str = "BRL"
    non_stop: bool = False


def api_configured() -> bool:
    return bool(load_api_key())


def load_api_key() -> str:
    environment_key = os.getenv("SERPAPI_API_KEY", "").strip()
    if environment_key:
        return environment_key

    candidates = []
    configured_file = os.getenv("SERPAPI_KEY_FILE", "").strip()
    if configured_file:
        candidates.append(Path(configured_file))
    candidates.append(data_dir() / "apiserp")
    module_path = Path(__file__).resolve()
    executable_path = Path(sys.executable).resolve()
    candidates.extend([
        Path.cwd() / "apiserp",
        module_path.with_name("apiserp"),
        module_path.parent.parent / "apiserp",
        executable_path.with_name("apiserp"),
    ])

    for path in dict.fromkeys(candidates):
        try:
            content = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if not content:
            continue
        raw_match = re.fullmatch(r"[A-Za-z0-9_-]{32,}", content)
        if raw_match:
            return content
        assignment = re.search(r"(?:SERPAPI_API_KEY|api_key)\s*=\s*['\"]([^'\"]+)['\"]", content)
        if assignment:
            return assignment.group(1).strip()
    return ""


def search_google_flights(search: FlightSearch) -> dict[str, Any]:
    _validate(search)
    api_key = load_api_key()
    if not api_key:
        raise SerpApiError("SerpApi nao configurada. Defina SERPAPI_API_KEY e reinicie o aplicativo.")

    params = {
        "engine": "google_flights",
        "departure_id": airport_code(search.origin),
        "arrival_id": airport_code(search.destination),
        "outbound_date": search.outbound_date,
        "type": 1 if search.return_date else 2,
        "travel_class": TRAVEL_CLASSES[search.travel_class],
        "adults": search.adults,
        "currency": search.currency.upper(),
        "hl": "pt-br",
        "gl": "br",
    }
    if search.return_date:
        params["return_date"] = search.return_date
    if search.non_stop:
        params["stops"] = 1

    cache_key = urlencode(sorted(params.items()))
    with _CACHE_LOCK:
        cached = _CACHE.get(cache_key)
        if cached and monotonic() - cached[0] < CACHE_TTL_SECONDS:
            return {**cached[1], "cached": True}

    request_url = f"{SERPAPI_URL}?{urlencode({**params, 'api_key': api_key})}"
    try:
        with urlopen(request_url, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        message = _http_error_message(error)
        raise SerpApiError(f"SerpApi respondeu com erro HTTP {error.code}: {message}") from error
    except (URLError, TimeoutError) as error:
        raise SerpApiError("Nao foi possivel conectar a SerpApi. Verifique a internet e tente novamente.") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SerpApiError("A SerpApi retornou uma resposta invalida.") from error

    if payload.get("error"):
        raise SerpApiError(str(payload["error"]))
    result = normalize_response(payload, search.currency.upper())
    with _CACHE_LOCK:
        _CACHE[cache_key] = (monotonic(), result)
    return result


def normalize_response(payload: dict[str, Any], currency: str = "BRL") -> dict[str, Any]:
    itineraries = []
    for group_name, field in (("best", "best_flights"), ("other", "other_flights")):
        for index, item in enumerate(payload.get(field, []) or []):
            segments = item.get("flights", []) or []
            if not segments:
                continue
            first = segments[0]
            last = segments[-1]
            airlines = list(dict.fromkeys(str(segment.get("airline", "")).strip() for segment in segments if segment.get("airline")))
            flight_numbers = [str(segment.get("flight_number", "")).strip() for segment in segments if segment.get("flight_number")]
            departure = first.get("departure_airport", {}) or {}
            arrival = last.get("arrival_airport", {}) or {}
            price = _price_from_item(item)
            itineraries.append({
                "id": f"{group_name}-{index}",
                "group": group_name,
                "price": price,
                "currency": currency,
                "airlines": airlines,
                "flight_numbers": flight_numbers,
                "departure_airport": departure.get("id", ""),
                "arrival_airport": arrival.get("id", ""),
                "departure_time": departure.get("time", ""),
                "arrival_time": arrival.get("time", ""),
                "duration_minutes": item.get("total_duration", 0),
                "stops": max(len(segments) - 1, len(item.get("layovers", []) or [])),
                "travel_class": first.get("travel_class", ""),
                "extensions": item.get("extensions", []) or [],
                "booking_token": item.get("booking_token", ""),
            })
    itineraries.sort(key=lambda item: (item["price"] is None, item["price"] or 0))
    insights = payload.get("price_insights", {}) or {}
    metadata = payload.get("search_metadata", {}) or {}
    return {
        "source": "SerpApi Google Flights",
        "cached": False,
        "count": len(itineraries),
        "flights": itineraries,
        "price_insights": {
            "lowest_price": insights.get("lowest_price"),
            "price_level": insights.get("price_level", ""),
            "typical_price_range": insights.get("typical_price_range", []),
        },
        "search_id": metadata.get("id", ""),
    }


def airport_code(value: str) -> str:
    value = value.strip()
    normalized = _normalize_airport_label(value)
    parenthesized = re.search(r"\(([A-Za-z0-9]{3,4})\)\s*$", value)
    if parenthesized:
        return parenthesized.group(1).upper()
    if normalized in CITY_ALIASES:
        return CITY_ALIASES[normalized]
    final_part = normalized.rsplit(",", 1)[-1].strip().upper()
    if re.fullmatch(r"[A-Z0-9]{3}", final_part):
        return final_part
    if re.fullmatch(r"[A-Z0-9]{4}", final_part):
        return final_part
    if re.fullmatch(r"[A-Z0-9]{3}", normalized):
        return normalized
    if re.fullmatch(r"[A-Z0-9]{4}", normalized):
        return normalized
    matches = search_airports(query=value, limit=5).get("airports", [])
    for airport in matches:
        if airport.get("iata"):
            return str(airport["iata"]).upper()
    for airport in matches:
        if airport.get("icao"):
            return str(airport["icao"]).upper()
    raise ValueError("Use um codigo IATA/ICAO ou nome de cidade/aeroporto reconhecido, como GRU ou Recife.")


def _normalize_airport_label(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(character for character in decomposed if not unicodedata.combining(character))
    return "".join(character for character in stripped.upper() if character.isalnum() or character in {" ", ",", "(", ")"})


def _price_from_item(item: dict[str, Any]) -> float | None:
    candidates = [item.get("price")]
    for option in item.get("booking_options", []) or []:
        if isinstance(option, dict):
            candidates.append(option.get("price"))
            candidates.append(option.get("total_price"))
    for candidate in candidates:
        parsed = _parse_price(candidate)
        if parsed is not None:
            return parsed
    return None


def _parse_price(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if value > 0 else None
    if isinstance(value, dict):
        for key in ("value", "amount", "price"):
            parsed = _parse_price(value.get(key))
            if parsed is not None:
                return parsed
        return None
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    if not normalized:
        return None
    normalized = re.sub(r"[^\d,.-]", "", normalized)
    if not normalized:
        return None
    if "," in normalized and "." in normalized:
        normalized = normalized.replace(".", "").replace(",", ".")
    elif "," in normalized:
        normalized = normalized.replace(",", ".")
    try:
        parsed = float(normalized)
    except ValueError:
        return None
    return parsed if parsed > 0 else None


def _validate(search: FlightSearch) -> None:
    airport_code(search.origin)
    airport_code(search.destination)
    try:
        outbound = date.fromisoformat(search.outbound_date)
        returning = date.fromisoformat(search.return_date) if search.return_date else None
    except ValueError as error:
        raise ValueError("Datas da busca sao invalidas.") from error
    if returning and returning < outbound:
        raise ValueError("A volta nao pode ser anterior a ida.")
    if not 1 <= search.adults <= 9:
        raise ValueError("Informe entre 1 e 9 adultos.")
    if search.travel_class not in TRAVEL_CLASSES:
        raise ValueError("Classe de viagem invalida.")
    if not re.fullmatch(r"[A-Za-z]{3}", search.currency):
        raise ValueError("Moeda deve usar codigo de tres letras, como BRL.")


def _http_error_message(error: HTTPError) -> str:
    try:
        payload = json.loads(error.read().decode("utf-8"))
        return str(payload.get("error", "falha na consulta"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "falha na consulta"
