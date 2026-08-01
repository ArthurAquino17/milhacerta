from __future__ import annotations

import csv
import gzip
import io
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen


AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
DATA_PATH = Path(__file__).with_name("data") / "airports.csv.gz"


def sync_airports() -> dict:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(AIRPORTS_URL, timeout=60) as response:
        raw = response.read()
    temporary = DATA_PATH.with_suffix(".tmp")
    with gzip.open(temporary, "wb", compresslevel=9) as output:
        output.write(raw)
    temporary.replace(DATA_PATH)
    load_airports.cache_clear()
    return {"path": str(DATA_PATH), "source_bytes": len(raw), "airports": len(load_airports())}


@lru_cache(maxsize=1)
def load_airports() -> tuple[dict, ...]:
    if not DATA_PATH.exists():
        return ()
    airports = []
    with gzip.open(DATA_PATH, "rt", encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            iata = row.get("iata_code", "").strip()
            icao = row.get("ident", "").strip()
            if not iata and not icao:
                continue
            try:
                latitude = float(row["latitude_deg"])
                longitude = float(row["longitude_deg"])
            except (KeyError, TypeError, ValueError):
                continue
            airports.append({
                "id": row.get("id", ""),
                "name": row.get("name", ""),
                "type": row.get("type", ""),
                "iata": iata,
                "icao": icao,
                "city": row.get("municipality", ""),
                "country": row.get("iso_country", ""),
                "region": row.get("iso_region", ""),
                "latitude": latitude,
                "longitude": longitude,
                "scheduled_service": row.get("scheduled_service", "no") == "yes",
            })
    return tuple(airports)


def search_airports(query: str = "", country: str = "", limit: int = 500) -> dict:
    airports = load_airports()
    query = _normalize(query)
    country = country.upper().strip()
    limit = max(1, min(limit, 2000))
    matches = []
    for airport in airports:
        if country and airport["country"] != country:
            continue
        if query:
            searchable = _normalize(f"{airport['iata']} {airport['icao']} {airport['city']} {airport['name']}")
            if query not in searchable:
                continue
            iata = _normalize(airport["iata"])
            icao = _normalize(airport["icao"])
            city = _normalize(airport["city"])
            name = _normalize(airport["name"])
            if query in {iata, icao}:
                rank = 0
            elif query == city:
                rank = 1
            elif any(value.startswith(query) for value in (iata, icao, city, name)):
                rank = 2
            else:
                rank = 3
            matches.append((rank, airport))
            continue
        elif airport["type"] != "large_airport":
            continue
        matches.append(airport)
        if len(matches) >= limit:
            break
    if query:
        matches.sort(key=lambda item: (item[0], item[1]["iata"] == "", item[1]["name"]))
        selected = [airport for _, airport in matches[:limit]]
    else:
        selected = matches
    return {"available": bool(airports), "total_dataset": len(airports), "count": len(selected), "airports": selected}


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(character for character in decomposed if not unicodedata.combining(character)).casefold().strip()
