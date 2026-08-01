from __future__ import annotations

import csv
import gzip
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen

from catalog import LOYALTY_PROGRAMS


AIRLINES_URL = "https://raw.githubusercontent.com/jpatokal/openflights/master/data/airlines.dat"
DATA_PATH = Path(__file__).with_name("data") / "airlines.dat.gz"


AIRLINE_PROGRAM_RULES = {
    "gol": ["smiles"],
    "gol transportes aereos": ["smiles"],
    "latam": ["latam_pass"],
    "lan airlines": ["latam_pass"],
    "lan argentina": ["latam_pass"],
    "lan express": ["latam_pass"],
    "lan peru": ["latam_pass"],
    "azul": ["azul_fidelidade"],
    "aeromexico": ["aeromexico_rewards"],
    "copa airlines": ["connectmiles"],
    "avianca": ["lifemiles"],
    "aerolineas argentinas": ["aerolineas_plus"],
    "american airlines": ["aadvantage"],
    "air canada": ["aeroplan"],
    "alaska airlines": ["atmos_rewards"],
    "delta air lines": ["delta_skymiles"],
    "united airlines": ["mileageplus"],
    "jetblue": ["trueblue"],
    "southwest": ["rapid_rewards"],
    "spirit airlines": ["free_spirit"],
    "frontier airlines": ["frontier_miles"],
    "air france": ["flying_blue"],
    "klm": ["flying_blue"],
    "lufthansa": ["miles_more"],
    "swiss": ["miles_more"],
    "austrian airlines": ["miles_more"],
    "tap portugal": ["tap_miles_go"],
    "tap air portugal": ["tap_miles_go"],
    "british airways": ["british_airways_club"],
    "iberia": ["iberia_club"],
    "finnair": ["finnair_plus"],
    "scandinavian airlines": ["sas_eurobonus"],
    "virgin atlantic": ["virgin_flying_club"],
    "aegean airlines": ["aegean_miles_bonus"],
    "turkish airlines": ["turkish_miles_smiles"],
    "ita airways": ["ita_volare"],
    "lot polish airlines": ["lot_miles_more"],
    "emirates": ["emirates_skywards"],
    "etihad airways": ["etihad_guest"],
    "qatar airways": ["qatar_privilege_club"],
    "saudia": ["saudia_alfursan"],
    "royal jordanian": ["royal_club"],
    "ethiopian airlines": ["ethiopian_sheba_miles"],
    "south african airways": ["south_african_voyager"],
    "royal air maroc": ["royal_air_maroc_safar"],
    "egyptair": ["egyptair_plus"],
    "oman air": ["oman_air_sindbad"],
    "gulf air": ["gulf_air_falconflyer"],
    "singapore airlines": ["krisflyer"],
    "cathay pacific": ["cathay"],
    "all nippon airways": ["ana_mileage_club"],
    "ana": ["ana_mileage_club"],
    "japan airlines": ["jal_mileage_bank"],
    "korean air": ["korean_skypass"],
    "eva air": ["eva_infinity"],
    "air china": ["air_china_phoenix"],
    "china southern": ["china_southern_sky_pearl"],
    "china eastern": ["china_eastern_miles"],
    "thai airways": ["thai_royal_orchid"],
    "malaysia airlines": ["malaysia_enrich"],
    "garuda indonesia": ["garudamiles"],
    "air india": ["air_india_maharaja"],
    "indigo": ["indigo_bluchip"],
    "philippine airlines": ["philippine_mabuhay"],
    "vietnam airlines": ["vietnam_lotusmiles"],
    "bangkok airways": ["bangkok_flyerbonus"],
    "airasia": ["airasia_rewards"],
    "qantas": ["qantas_frequent_flyer"],
    "virgin australia": ["velocity"],
    "air new zealand": ["airpoints"],
}

AIRLINE_SEARCH_ALIASES = {
    "ita airways": "italia italy roma rome fiumicino milao milan malpensa linate veneza venice napoles naples florenca turim",
}


def sync_airlines() -> dict:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(AIRLINES_URL, timeout=60) as response:
        raw = response.read()
    temporary = DATA_PATH.with_suffix(".tmp")
    with gzip.open(temporary, "wb", compresslevel=9) as output:
        output.write(raw)
    temporary.replace(DATA_PATH)
    load_airlines.cache_clear()
    return {"path": str(DATA_PATH), "source_bytes": len(raw), "airlines": len(load_airlines())}


@lru_cache(maxsize=1)
def load_airlines() -> tuple[dict, ...]:
    if not DATA_PATH.exists():
        return ()
    programs = {row[0]: {"id": row[0], "name": row[1], "category": row[2]} for row in LOYALTY_PROGRAMS}
    airlines = []
    with gzip.open(DATA_PATH, "rt", encoding="utf-8", errors="replace", newline="") as source:
        for row in csv.reader(source):
            if len(row) < 8:
                continue
            name = _clean(row[1])
            if not name:
                continue
            program_ids = _program_ids_for(name)
            airlines.append({
                "id": _clean(row[0]),
                "name": name,
                "alias": _clean(row[2]),
                "iata": _clean(row[3]),
                "icao": _clean(row[4]),
                "callsign": _clean(row[5]),
                "country": _clean(row[6]),
                "active": row[7].strip().upper() == "Y",
                "programs": [programs[item] for item in program_ids if item in programs],
            })
    if not any(_normalize(airline["name"]) == "ita airways" for airline in airlines):
        airlines.append({
            "id": "local-ita-airways",
            "name": "ITA Airways",
            "alias": "Italia Trasporto Aereo",
            "iata": "AZ",
            "icao": "ITY",
            "callsign": "ITARROW",
            "country": "Italy",
            "active": True,
            "programs": [programs["ita_volare"]] if "ita_volare" in programs else [],
        })
    return tuple(airlines)


def search_airlines(query: str = "", active: str = "active", limit: int = 500) -> dict:
    airlines = load_airlines()
    query = _normalize(query)
    limit = max(1, min(limit, 2000))
    matches = []
    for airline in airlines:
        if active == "active" and not airline["active"]:
            continue
        if active == "inactive" and airline["active"]:
            continue
        if query:
            iata = _normalize(airline["iata"])
            icao = _normalize(airline["icao"])
            name = _normalize(airline["name"])
            aliases = _alias_text_for(name)
            searchable = _normalize(f"{airline['name']} {airline['alias']} {airline['iata']} {airline['icao']} {airline['callsign']} {airline['country']} {aliases}")
            if not all(token in searchable for token in query.split()):
                continue
            rank = 0 if query in {iata, icao} else 1 if query == name else 2 if name.startswith(query) else 3
            matches.append((rank, airline))
        else:
            matches.append((0, airline))
    matches.sort(key=lambda item: (item[0], item[1]["name"]))
    selected = [airline for _, airline in matches[:limit]]
    return {"available": bool(airlines), "total_dataset": len(airlines), "count": len(selected), "airlines": selected}


def _program_ids_for(airline_name: str) -> list[str]:
    normalized = _normalize(airline_name)
    result = []
    for fragment, program_ids in AIRLINE_PROGRAM_RULES.items():
        if fragment == normalized or (len(fragment) > 4 and fragment in normalized):
            result.extend(program_ids)
    return list(dict.fromkeys(result))


def _alias_text_for(normalized_airline_name: str) -> str:
    for fragment, aliases in AIRLINE_SEARCH_ALIASES.items():
        if fragment == normalized_airline_name or fragment in normalized_airline_name:
            return aliases
    return ""


def _clean(value: str) -> str:
    value = value.strip()
    return "" if value == r"\N" else value


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(character for character in decomposed if not unicodedata.combining(character)).casefold().strip()
