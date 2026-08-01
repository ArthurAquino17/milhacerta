from __future__ import annotations

import json
from pathlib import Path
from typing import Any
import unicodedata
from uuid import uuid4


PROPERTY_DATA_PATH = Path("data") / "hotel_properties.json"

SEEDED_HOTEL_PROPERTIES: list[dict[str, Any]] = [
    {"id": "marriott_renaissance_sao_paulo", "name": "Renaissance Sao Paulo Hotel", "program_id": "marriott_bonvoy", "program_name": "Marriott Bonvoy", "brand": "Renaissance", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "city", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["negocios", "Avenida Paulista", "Marriott Bonvoy"], "booking_url": "https://www.marriott.com/"},
    {"id": "marriott_jw_rio", "name": "JW Marriott Hotel Rio de Janeiro", "program_id": "marriott_bonvoy", "program_name": "Marriott Bonvoy", "brand": "JW Marriott", "city": "Rio de Janeiro", "country": "BR", "region": "brazil", "property_type": "city_beach", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["praia", "luxo", "Copacabana"], "booking_url": "https://www.marriott.com/"},
    {"id": "marriott_sheraton_grand_rio", "name": "Sheraton Grand Rio Hotel & Resort", "program_id": "marriott_bonvoy", "program_name": "Marriott Bonvoy", "brand": "Sheraton", "city": "Rio de Janeiro", "country": "BR", "region": "brazil", "property_type": "resort", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["resort urbano", "familia", "praia"], "booking_url": "https://www.marriott.com/"},
    {"id": "hilton_barra_rio", "name": "Hilton Barra Rio de Janeiro", "program_id": "hilton_honors", "program_name": "Hilton Honors", "brand": "Hilton", "city": "Rio de Janeiro", "country": "BR", "region": "brazil", "property_type": "city", "point_hint": "dynamic_award", "cash_hint": "upper_midscale", "best_for": ["Barra", "eventos", "familia"], "booking_url": "https://www.hilton.com/"},
    {"id": "hilton_morumbi_sao_paulo", "name": "Hilton Sao Paulo Morumbi", "program_id": "hilton_honors", "program_name": "Hilton Honors", "brand": "Hilton", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "business", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["negocios", "Berrini", "eventos"], "booking_url": "https://www.hilton.com/"},
    {"id": "hilton_copan_rio", "name": "Hilton Copacabana Rio de Janeiro", "program_id": "hilton_honors", "program_name": "Hilton Honors", "brand": "Hilton", "city": "Rio de Janeiro", "country": "BR", "region": "brazil", "property_type": "city_beach", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["Copacabana", "praia", "vista"], "booking_url": "https://www.hilton.com/"},
    {"id": "hyatt_grand_sao_paulo", "name": "Grand Hyatt Sao Paulo", "program_id": "world_of_hyatt", "program_name": "World of Hyatt", "brand": "Grand Hyatt", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "business", "point_hint": "category_award", "cash_hint": "premium", "best_for": ["World of Hyatt", "negocios", "luxo"], "booking_url": "https://www.hyatt.com/"},
    {"id": "accor_fairmont_rio", "name": "Fairmont Rio de Janeiro Copacabana", "program_id": "all_accor", "program_name": "ALL - Accor Live Limitless", "brand": "Fairmont", "city": "Rio de Janeiro", "country": "BR", "region": "brazil", "property_type": "luxury", "point_hint": "fixed_cash_credit", "cash_hint": "luxury", "best_for": ["ALL", "luxo", "Copacabana"], "booking_url": "https://all.accor.com/"},
    {"id": "accor_pullman_ibirapuera", "name": "Pullman Sao Paulo Ibirapuera", "program_id": "all_accor", "program_name": "ALL - Accor Live Limitless", "brand": "Pullman", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "business", "point_hint": "fixed_cash_credit", "cash_hint": "premium", "best_for": ["Ibirapuera", "negocios", "ALL"], "booking_url": "https://all.accor.com/"},
    {"id": "accor_sofitel_ipanema", "name": "Sofitel Rio de Janeiro Ipanema", "program_id": "all_accor", "program_name": "ALL - Accor Live Limitless", "brand": "Sofitel", "city": "Rio de Janeiro", "country": "BR", "region": "brazil", "property_type": "luxury", "point_hint": "fixed_cash_credit", "cash_hint": "luxury", "best_for": ["Ipanema", "luxo", "ALL"], "booking_url": "https://all.accor.com/"},
    {"id": "ihg_intercontinental_sao_paulo", "name": "InterContinental Sao Paulo", "program_id": "ihg_one_rewards", "program_name": "IHG One Rewards", "brand": "InterContinental", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "business", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["Paulista", "IHG", "negocios"], "booking_url": "https://www.ihg.com/"},
    {"id": "ihg_holiday_inn_anhembi", "name": "Holiday Inn Parque Anhembi", "program_id": "ihg_one_rewards", "program_name": "IHG One Rewards", "brand": "Holiday Inn", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "business", "point_hint": "dynamic_award", "cash_hint": "midscale", "best_for": ["eventos", "familia", "IHG"], "booking_url": "https://www.ihg.com/"},
    {"id": "wyndham_gramado", "name": "Wyndham Gramado Termas Resort & Spa", "program_id": "wyndham_rewards", "program_name": "Wyndham Rewards", "brand": "Wyndham", "city": "Gramado", "country": "BR", "region": "brazil", "property_type": "resort", "point_hint": "tiered_award", "cash_hint": "resort", "best_for": ["familia", "resort", "serra gaucha"], "booking_url": "https://www.wyndhamhotels.com/"},
    {"id": "melia_jardim_europa", "name": "Melia Jardim Europa", "program_id": "melia_rewards", "program_name": "MeliaRewards", "brand": "Melia", "city": "Sao Paulo", "country": "BR", "region": "brazil", "property_type": "business", "point_hint": "variable_credit", "cash_hint": "upper_midscale", "best_for": ["Itaim", "negocios", "Melia"], "booking_url": "https://www.melia.com/"},
    {"id": "melia_iguazu", "name": "Gran Melia Iguazu", "program_id": "melia_rewards", "program_name": "MeliaRewards", "brand": "Gran Melia", "city": "Puerto Iguazu", "country": "AR", "region": "latin_america", "property_type": "luxury_nature", "point_hint": "variable_credit", "cash_hint": "luxury", "best_for": ["cataratas", "luxo", "natureza"], "booking_url": "https://www.melia.com/"},
    {"id": "hyatt_regency_orlando", "name": "Hyatt Regency Orlando", "program_id": "world_of_hyatt", "program_name": "World of Hyatt", "brand": "Hyatt Regency", "city": "Orlando", "country": "US", "region": "north_america", "property_type": "convention", "point_hint": "category_award", "cash_hint": "premium", "best_for": ["Orlando", "convencoes", "World of Hyatt"], "booking_url": "https://www.hyatt.com/"},
    {"id": "marriott_world_center", "name": "Orlando World Center Marriott", "program_id": "marriott_bonvoy", "program_name": "Marriott Bonvoy", "brand": "Marriott", "city": "Orlando", "country": "US", "region": "north_america", "property_type": "resort", "point_hint": "dynamic_award", "cash_hint": "resort", "best_for": ["familia", "resort", "parques"], "booking_url": "https://www.marriott.com/"},
    {"id": "hilton_bonnet_creek", "name": "Signia by Hilton Orlando Bonnet Creek", "program_id": "hilton_honors", "program_name": "Hilton Honors", "brand": "Signia by Hilton", "city": "Orlando", "country": "US", "region": "north_america", "property_type": "resort", "point_hint": "dynamic_award", "cash_hint": "resort", "best_for": ["Disney area", "familia", "resort"], "booking_url": "https://www.hilton.com/"},
    {"id": "accor_raflles_paris", "name": "Le Royal Monceau - Raffles Paris", "program_id": "all_accor", "program_name": "ALL - Accor Live Limitless", "brand": "Raffles", "city": "Paris", "country": "FR", "region": "europe", "property_type": "luxury", "point_hint": "fixed_cash_credit", "cash_hint": "luxury", "best_for": ["Paris", "luxo", "ALL"], "booking_url": "https://all.accor.com/"},
    {"id": "hilton_waldorf_versailles", "name": "Waldorf Astoria Versailles - Trianon Palace", "program_id": "hilton_honors", "program_name": "Hilton Honors", "brand": "Waldorf Astoria", "city": "Versailles", "country": "FR", "region": "europe", "property_type": "luxury", "point_hint": "dynamic_award", "cash_hint": "luxury", "best_for": ["Versailles", "luxo", "Hilton Honors"], "booking_url": "https://www.hilton.com/"},
    {"id": "hyatt_park_paris_vendome", "name": "Park Hyatt Paris-Vendome", "program_id": "world_of_hyatt", "program_name": "World of Hyatt", "brand": "Park Hyatt", "city": "Paris", "country": "FR", "region": "europe", "property_type": "luxury", "point_hint": "category_award", "cash_hint": "luxury", "best_for": ["Paris", "alto valor por ponto", "luxo"], "booking_url": "https://www.hyatt.com/"},
    {"id": "ihg_intercontinental_paris", "name": "InterContinental Paris - Le Grand", "program_id": "ihg_one_rewards", "program_name": "IHG One Rewards", "brand": "InterContinental", "city": "Paris", "country": "FR", "region": "europe", "property_type": "luxury", "point_hint": "dynamic_award", "cash_hint": "premium", "best_for": ["Paris", "Opera", "IHG"], "booking_url": "https://www.ihg.com/"},
    {"id": "marriott_st_regis_maldives", "name": "The St. Regis Maldives Vommuli Resort", "program_id": "marriott_bonvoy", "program_name": "Marriott Bonvoy", "brand": "St. Regis", "city": "Dhaalu Atoll", "country": "MV", "region": "asia", "property_type": "resort_luxury", "point_hint": "dynamic_award", "cash_hint": "luxury", "best_for": ["Maldivas", "resort", "luxo"], "booking_url": "https://www.marriott.com/"},
    {"id": "hilton_conrad_maldives", "name": "Conrad Maldives Rangali Island", "program_id": "hilton_honors", "program_name": "Hilton Honors", "brand": "Conrad", "city": "Rangali Island", "country": "MV", "region": "asia", "property_type": "resort_luxury", "point_hint": "dynamic_award", "cash_hint": "luxury", "best_for": ["Maldivas", "resort", "Hilton Honors"], "booking_url": "https://www.hilton.com/"},
]


def list_hotel_properties(
    query: str = "",
    program_id: str = "",
    brand: str = "",
    city: str = "",
    country: str = "",
    region: str = "",
    limit: int = 80,
) -> list[dict[str, Any]]:
    query_norm = _normalize(query)
    brand_norm = _normalize(brand)
    city_norm = _normalize(city)
    country_norm = country.strip().upper()
    items = _all_properties()
    results = []
    for item in items:
        if program_id and item.get("program_id") != program_id:
            continue
        if region and item.get("region") != region:
            continue
        if country_norm and item.get("country", "").upper() != country_norm:
            continue
        if brand_norm and brand_norm not in _normalize(item.get("brand", "")):
            continue
        if city_norm and city_norm not in _normalize(item.get("city", "")):
            continue
        haystack = _normalize(" ".join([
            item.get("name", ""),
            item.get("program_name", ""),
            item.get("brand", ""),
            item.get("city", ""),
            item.get("country", ""),
            " ".join(item.get("best_for", [])),
        ]))
        if query_norm and query_norm not in haystack:
            continue
        results.append(item)
        if len(results) >= limit:
            break
    return results


def hotel_properties_summary() -> dict[str, Any]:
    items = _all_properties()
    return {
        "count": len(items),
        "seed_count": len(SEEDED_HOTEL_PROPERTIES),
        "custom_count": max(0, len(items) - len(SEEDED_HOTEL_PROPERTIES)),
        "programs": sorted({item.get("program_id", "") for item in items if item.get("program_id")}),
        "countries": sorted({item.get("country", "") for item in items if item.get("country")}),
        "regions": sorted({item.get("region", "") for item in items if item.get("region")}),
        "source": "seed local + data/hotel_properties.json",
        "coverage_note": "A camada suporta hoteis individuais por rede; listas completas devem ser importadas de fontes oficiais/exportacoes atualizadas.",
    }


def import_hotel_properties(records: list[dict[str, Any]], replace: bool = False) -> dict[str, Any]:
    if not isinstance(records, list):
        raise ValueError("A importacao deve receber uma lista de hoteis.")
    normalized = [_normalize_record(record) for record in records]
    custom = [] if replace else _load_custom_properties()
    by_id = {item["id"]: item for item in custom}
    for item in normalized:
        by_id[item["id"]] = item
    _save_custom_properties(list(by_id.values()))
    return {"imported": len(normalized), "custom_count": len(by_id), "total_count": len(_all_properties())}


def _all_properties() -> list[dict[str, Any]]:
    by_id = {item["id"]: dict(item) for item in SEEDED_HOTEL_PROPERTIES}
    for item in _load_custom_properties():
        by_id[item["id"]] = item
    return sorted(by_id.values(), key=lambda item: (_normalize(item.get("country", "")), _normalize(item.get("city", "")), _normalize(item.get("name", ""))))


def _load_custom_properties() -> list[dict[str, Any]]:
    if not PROPERTY_DATA_PATH.exists():
        return []
    try:
        payload = json.loads(PROPERTY_DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    records = payload.get("items", payload if isinstance(payload, list) else [])
    if not isinstance(records, list):
        return []
    valid = []
    for record in records:
        try:
            valid.append(_normalize_record(record))
        except ValueError:
            continue
    return valid


def _save_custom_properties(records: list[dict[str, Any]]) -> None:
    PROPERTY_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROPERTY_DATA_PATH.write_text(json.dumps({"items": records}, ensure_ascii=False, indent=2), encoding="utf-8")


def _normalize_record(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("Cada hotel deve ser um objeto.")
    name = str(record.get("name", "")).strip()
    program_id = str(record.get("program_id", "")).strip()
    brand = str(record.get("brand", "")).strip()
    city = str(record.get("city", "")).strip()
    country = str(record.get("country", "")).strip().upper()
    if not name or not program_id or not brand or not city or len(country) != 2:
        raise ValueError("Hotel precisa de name, program_id, brand, city e country ISO-2.")
    item_id = str(record.get("id", "")).strip() or f"hotel_{uuid4().hex}"
    best_for = record.get("best_for", [])
    if isinstance(best_for, str):
        best_for = [best_for]
    if not isinstance(best_for, list):
        best_for = []
    return {
        "id": item_id,
        "name": name,
        "program_id": program_id,
        "program_name": str(record.get("program_name", program_id)).strip(),
        "brand": brand,
        "city": city,
        "country": country,
        "region": str(record.get("region", "")).strip(),
        "property_type": str(record.get("property_type", "")).strip(),
        "point_hint": str(record.get("point_hint", "")).strip(),
        "cash_hint": str(record.get("cash_hint", "")).strip(),
        "best_for": [str(item).strip() for item in best_for if str(item).strip()],
        "booking_url": str(record.get("booking_url", "")).strip(),
    }


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold().strip()
