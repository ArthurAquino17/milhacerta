from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
from threading import Lock
import unicodedata
from typing import Any

from catalog import CARD_PROGRAMS, LOYALTY_PROGRAMS
from card_sources import GENERIC_BENEFIT_IDS, is_generic_benefit_list, official_profile_for_card
from platform_paths import data_dir


SCHEMA = "milhacerta.cards.v1"
_LOCK = Lock()


def cards_path() -> Path:
    return data_dir() / "cards.json"


def list_cards(program: str = "", query: str = "") -> list[dict[str, Any]]:
    cards = export_cards()["cards"]
    return _filter_cards(cards, program=program, query=query)


def export_cards() -> dict[str, Any]:
    with _LOCK:
        return _read_unlocked()


def import_cards(payload: dict[str, Any]) -> int:
    if payload.get("schema") != SCHEMA:
        raise ValueError("Base de cartoes invalida ou incompativel.")
    cards = payload.get("cards", [])
    if not isinstance(cards, list):
        raise ValueError("Base de cartoes deve conter uma lista.")
    normalized = [_normalize_card(card) for card in cards if isinstance(card, dict)]
    _validate_links(normalized)
    with _LOCK:
        _write_unlocked(_database_payload(normalized, source="import"))
    return len(normalized)


def reset_card_database() -> dict[str, Any]:
    with _LOCK:
        payload = _seed_database()
        _write_unlocked(payload)
        return payload


def card_database_info() -> dict[str, Any]:
    payload = export_cards()
    path = cards_path()
    return {
        "schema": payload["schema"],
        "path": str(path),
        "exists": path.exists(),
        "count": len(payload["cards"]),
        "seed_count": len(CARD_PROGRAMS),
        "updated_at": payload.get("updated_at", ""),
    }


def _read_unlocked() -> dict[str, Any]:
    path = cards_path()
    if not path.exists():
        payload = _seed_database()
        _write_unlocked(payload)
        return payload
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _seed_database()
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA:
        return _seed_database()
    cards = payload.get("cards", [])
    if not isinstance(cards, list):
        return _seed_database()
    normalized = [_normalize_card(card) for card in cards if isinstance(card, dict)]
    normalized = _merge_seed_cards(normalized)
    try:
        _validate_links(normalized)
    except ValueError:
        normalized = _seed_cards()
    migrated = _cards_changed(cards, normalized)
    result = {
        "schema": SCHEMA,
        "version": int(payload.get("version", 1) or 1),
        "updated_at": payload.get("updated_at", ""),
        "cards": normalized,
    }
    if migrated:
        result = _database_payload(normalized, source="migrate")
        _write_unlocked(result)
    return result


def _write_unlocked(payload: dict[str, Any]) -> None:
    path = cards_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def _seed_database() -> dict[str, Any]:
    return _database_payload(_seed_cards(), source="seed")


def _seed_cards() -> list[dict[str, Any]]:
    cards = [_normalize_card(card) for card in deepcopy(CARD_PROGRAMS)]
    _validate_links(cards)
    return cards


def _merge_seed_cards(cards: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {card["id"]: card for card in cards if card.get("id")}
    seed_cards = _seed_cards()
    for seed_card in seed_cards:
        by_id.setdefault(seed_card["id"], seed_card)
    seed_order = [card["id"] for card in seed_cards]
    seed_ids = set(seed_order)
    custom_cards = [card_id for card_id in by_id if card_id not in seed_ids]
    return [by_id[card_id] for card_id in seed_order if card_id in by_id] + [by_id[card_id] for card_id in custom_cards]


def _cards_changed(original: list[Any], normalized: list[dict[str, Any]]) -> bool:
    return json.dumps(original, sort_keys=True, ensure_ascii=False) != json.dumps(normalized, sort_keys=True, ensure_ascii=False)


def _database_payload(cards: list[dict[str, Any]], source: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "version": 1,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "source": source,
        "cards": cards,
    }


def _normalize_card(card: dict[str, Any]) -> dict[str, Any]:
    transfer_partners = card.get("transfer_partners", [])
    if not isinstance(transfer_partners, list):
        transfer_partners = []
    annual_fee = float(card.get("annual_fee", 0) or 0)
    benefit_value = float(card.get("benefit_value", 0) or 0)
    source_program = str(card.get("source_program", "")).strip()
    source_url = str(card.get("source_url", "")).strip()
    source_checked_at = str(card.get("source_checked_at", "")).strip()
    source_confidence = str(card.get("source_confidence", "")).strip()
    normalized = {
        "id": str(card.get("id", "")).strip(),
        "name": str(card.get("name", "")).strip(),
        "issuer": str(card.get("issuer", "")).strip(),
        "network": str(card.get("network", "")).strip(),
        "tier": str(card.get("tier", "")).strip(),
        "linked_program_id": str(card.get("linked_program_id", "")).strip(),
        "linked_program": str(card.get("linked_program", "")).strip(),
        "earning_rate": float(card.get("earning_rate", 0) or 0),
        "earning_unit": str(card.get("earning_unit", "USD")).strip().upper(),
        "annual_fee": annual_fee,
        "benefit_value": benefit_value,
        "transfer_partners": [str(item).strip() for item in transfer_partners if str(item).strip()],
        "notes": str(card.get("notes", "")).strip(),
        "source_program": source_program,
        "source_url": source_url,
        "source_checked_at": source_checked_at,
        "source_confidence": source_confidence,
    }
    profile = official_profile_for_card(normalized)
    if profile:
        normalized["source_program"] = str(profile.get("source_program", "")).strip()
        normalized["source_url"] = str(profile.get("source_url", "")).strip()
        normalized["source_checked_at"] = str(profile.get("source_checked_at", "")).strip()
        normalized["source_confidence"] = str(profile.get("source_confidence", "official")).strip()
        normalized["earning_rate"] = _number(profile.get("earning_rate"), normalized["earning_rate"])
        normalized["annual_fee"] = _number(profile.get("annual_fee"), normalized["annual_fee"])
    normalized["fee_policy"] = _normalize_fee_policy(card.get("fee_policy", {}), normalized, profile)
    normalized["benefits"] = _normalize_benefits(card.get("benefits"), normalized, profile)
    if not normalized["id"] or not normalized["name"]:
        raise ValueError("Cartao deve ter id e nome.")
    if normalized["earning_unit"] not in {"USD", "EUR", "BRL"}:
        raise ValueError("Unidade de pontuacao do cartao deve ser USD, EUR ou BRL.")
    if normalized["earning_rate"] < 0 or normalized["annual_fee"] < 0 or normalized["benefit_value"] < 0:
        raise ValueError("Pontuacao, anuidade e beneficios do cartao nao podem ser negativos.")
    return normalized


def _normalize_fee_policy(policy: Any, card: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    source = policy if isinstance(policy, dict) else {}
    default = _default_fee_policy(card)
    profile_policy = profile.get("fee_policy", {}) if profile else {}
    if isinstance(profile_policy, dict):
        default = {**default, **profile_policy}
    if profile:
        source = {**source, **profile_policy}
    annual_fee = _number(source.get("annual_fee"), card["annual_fee"])
    return {
        "annual_fee": annual_fee,
        "monthly_fee": _number(source.get("monthly_fee"), round(annual_fee / 12, 2)),
        "minimum_spend": _number(source.get("minimum_spend"), default["minimum_spend"]),
        "partial_discount_minimum_spend": _number(source.get("partial_discount_minimum_spend"), default["partial_discount_minimum_spend"]),
        "waiver_discount_percent": _number(source.get("waiver_discount_percent"), default["waiver_discount_percent"]),
        "partial_discount_percent": _number(source.get("partial_discount_percent"), default["partial_discount_percent"]),
        "discount_quantity": int(_number(source.get("discount_quantity"), default["discount_quantity"])),
        "minimum_spend_period": str(source.get("minimum_spend_period", "monthly")).strip() or "monthly",
        "notes": str(source.get("notes", default["notes"])).strip(),
    }


def _normalize_benefits(benefits: Any, card: dict[str, Any], profile: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    profile_benefits = profile.get("benefits", []) if profile else []
    source_url = str((profile or {}).get("source_url", card.get("source_url", ""))).strip()
    source_program = str((profile or {}).get("source_program", card.get("source_program", ""))).strip()
    source_checked_at = str((profile or {}).get("source_checked_at", card.get("source_checked_at", ""))).strip()
    source_confidence = str((profile or {}).get("source_confidence", card.get("source_confidence", ""))).strip()
    if profile_benefits and is_generic_benefit_list(benefits):
        source = profile_benefits
    elif profile_benefits and isinstance(benefits, list):
        official_ids = {str(item.get("id", "")).strip() for item in profile_benefits if isinstance(item, dict)}
        custom_benefits = [
            item for item in benefits
            if isinstance(item, dict)
            and str(item.get("id", "")).strip() not in official_ids | GENERIC_BENEFIT_IDS
        ]
        source = [*profile_benefits, *custom_benefits]
    else:
        source = benefits if isinstance(benefits, list) else _default_benefits(card)
    normalized = []
    for index, item in enumerate(source):
        if not isinstance(item, dict):
            continue
        benefit = {
            "id": str(item.get("id", f"benefit_{index + 1}")).strip(),
            "label": str(item.get("label", "")).strip(),
            "category": str(item.get("category", "travel")).strip(),
            "estimated_value": _number(item.get("estimated_value"), 0),
            "quantity": int(_number(item.get("quantity"), 1)),
            "discount_percent": _number(item.get("discount_percent"), 0),
            "minimum_spend": _number(item.get("minimum_spend"), 0),
            "period_months": int(_number(item.get("period_months"), 12)),
            "feeds_decision": bool(item.get("feeds_decision", True)),
            "source_url": str(item.get("source_url", source_url)).strip(),
            "source_program": str(item.get("source_program", source_program)).strip(),
            "source_checked_at": str(item.get("source_checked_at", source_checked_at)).strip(),
            "source_confidence": str(item.get("source_confidence", source_confidence)).strip(),
            "notes": str(item.get("notes", "")).strip(),
        }
        benefit["cash_equivalent_factor"] = _cash_equivalent_factor(item, benefit)
        benefit["valuation_basis"] = str(item.get("valuation_basis", _valuation_basis(benefit))).strip()
        if benefit["label"] and benefit["estimated_value"] >= 0 and benefit["period_months"] > 0:
            normalized.append(benefit)
    return normalized


def _default_fee_policy(card: dict[str, Any]) -> dict[str, Any]:
    annual_fee = card["annual_fee"]
    if annual_fee <= 0:
        minimum_spend = 0
    elif "Platinum" in card["tier"]:
        minimum_spend = 8000
    elif "Infinite" in card["tier"] or "Black" in card["tier"] or "Diners" in card["tier"]:
        minimum_spend = 20000
    else:
        minimum_spend = 12000
    return {
        "minimum_spend": minimum_spend,
        "partial_discount_minimum_spend": round(minimum_spend * 0.5, 2) if minimum_spend else 0,
        "waiver_discount_percent": 100 if minimum_spend else 0,
        "partial_discount_percent": 50 if minimum_spend else 0,
        "discount_quantity": 12,
        "notes": "Politica estimada para simulacao; confirme anuidade, isencao e gasto minimo no banco.",
    }


def _default_benefits(card: dict[str, Any]) -> list[dict[str, Any]]:
    benefits = []
    name = card["name"].casefold()
    tier = card["tier"].casefold()
    linked = card["linked_program"]
    if "black" in tier or "infinite" in tier or "diners" in tier or "platinum" in name:
        benefits.extend([
            {
                "id": "airport_lounge",
                "label": "Sala VIP / lounge",
                "category": "travel",
                "estimated_value": 300,
                "quantity": 4,
                "notes": "Valor anual de referencia para acessos usados; ajuste se seu pacote for ilimitado ou pago.",
            },
            {
                "id": "travel_insurance",
                "label": "Seguro viagem e protecoes",
                "category": "travel",
                "estimated_value": 180,
                "quantity": 1,
                "notes": "Use apenas se voce realmente dispensaria outro seguro equivalente.",
            },
        ])
    if any(token in name for token in ("latam", "azul", "smiles", "aadvantage")):
        benefits.append({
            "id": "co_branded_travel",
            "label": f"Beneficios {linked}",
            "category": "program",
            "estimated_value": 240,
            "quantity": 1,
            "notes": "Referencia para bagagem, embarque, upgrade, status ou campanhas do programa; confirme elegibilidade.",
        })
    if card["linked_program_id"] in {"livelo", "esfera", "membership_rewards"}:
        benefits.append({
            "id": "flexible_transfer",
            "label": "Flexibilidade de transferencia",
            "category": "transfer",
            "estimated_value": 120,
            "quantity": 1,
            "notes": "Valor de referencia por poder escolher programa e esperar bonus.",
        })
    if card["annual_fee"] <= 0:
        benefits.append({
            "id": "no_annual_fee",
            "label": "Sem anuidade",
            "category": "fee",
            "estimated_value": 0,
            "quantity": 1,
            "notes": "Sem custo fixo de anuidade informado.",
        })
    return benefits


def _number(value: Any, default: float) -> float:
    if value in (None, ""):
        return float(default)
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _cash_equivalent_factor(item: dict[str, Any], benefit: dict[str, Any]) -> float:
    informed = item.get("cash_equivalent_factor")
    if informed not in (None, ""):
        return max(0, min(_number(informed, 0), 1))
    category = benefit["category"].casefold()
    benefit_id = benefit["id"].casefold()
    if category in {"fee", "cashback"} or "cashback" in benefit_id:
        return 1.0
    if category in {"airline", "hotel", "travel"}:
        return 0.5
    if category == "transfer":
        return 0.45
    if category == "program":
        return 0.35
    if category == "status":
        return 0.25
    if category == "notice":
        return 0.0
    return 0.3


def _valuation_basis(benefit: dict[str, Any]) -> str:
    factor = benefit.get("cash_equivalent_factor", 0)
    if benefit["category"] == "notice" or factor == 0:
        return "Informativo: nao reduz CPM."
    if factor >= 1:
        return "Valor abatido integralmente por ter equivalencia direta em dinheiro."
    return "Valor abatido parcialmente para evitar superestimar beneficios condicionais."


def _validate_links(cards: list[dict[str, Any]]) -> None:
    loyalty_ids = {program_id for program_id, *_rest in LOYALTY_PROGRAMS}
    for card in cards:
        linked = card["linked_program_id"]
        if linked not in loyalty_ids:
            raise ValueError(f"Cartao {card['id']} aponta para programa inexistente: {linked}.")


def _filter_cards(cards: list[dict[str, Any]], program: str = "", query: str = "") -> list[dict[str, Any]]:
    query_tokens = _tokens(query)
    program_id = program.strip()
    results = []
    for card in cards:
        partners = card.get("transfer_partners", [])
        if program_id and program_id not in {card.get("linked_program_id"), *partners}:
            continue
        searchable = _tokens(
            f"{card['id']} {card['name']} {card['issuer']} {card['network']} "
            f"{card['tier']} {card['linked_program']} {' '.join(partners)} {card['notes']}"
        )
        if query_tokens and not all(token in searchable for token in query_tokens):
            continue
        results.append(card)
    return results


def _tokens(value: str) -> set[str]:
    decomposed = unicodedata.normalize("NFKD", value)
    normalized = "".join(character for character in decomposed if not unicodedata.combining(character)).casefold()
    return {token for token in normalized.replace("_", " ").replace("-", " ").split() if token}
