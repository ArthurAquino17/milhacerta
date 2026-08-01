from __future__ import annotations

from datetime import date, datetime
import json
from pathlib import Path
from threading import Lock
from uuid import uuid4

from platform_paths import data_dir


_LOCK = Lock()


def storage_path() -> Path:
    return data_dir() / "promotions.json"


def list_promotions(include_expired: bool = True) -> dict:
    today = date.today()
    promotions = []
    for item in _read():
        starts = date.fromisoformat(item["starts_on"])
        expires = date.fromisoformat(item["expires_on"])
        if today < starts:
            status = "upcoming"
        elif today <= expires:
            status = "active"
        else:
            status = "expired"
        if not include_expired and status == "expired":
            continue
        enriched = {
            **item,
            "status": status,
            "days_remaining": (expires - today).days,
            "days_until_start": (starts - today).days,
        }
        promotions.append(enriched)
    priority = {"active": 0, "upcoming": 1, "expired": 2}
    promotions.sort(key=lambda item: (priority[item["status"]], item["expires_on"], -item["bonus_percent"]))
    alerts = [item for item in promotions if item["status"] == "active" and item["days_remaining"] <= 3]
    return {"promotions": promotions, "alerts": alerts}


def export_promotions() -> list[dict]:
    return _read()


def import_promotions(items: list[dict]) -> int:
    if not isinstance(items, list):
        raise ValueError("Promocoes do backup devem ser uma lista.")
    clean_items = [item for item in items if isinstance(item, dict)]
    with _LOCK:
        _write_unlocked(clean_items)
    return len(clean_items)


def add_promotion(data: dict) -> dict:
    starts = date.fromisoformat(data["starts_on"])
    expires = date.fromisoformat(data["expires_on"])
    if expires < starts:
        raise ValueError("A data final nao pode ser anterior ao inicio.")
    if not data["source_program"].strip() or not data["destination_program"].strip():
        raise ValueError("Informe os programas de origem e destino.")
    if not 0 < data["bonus_percent"] <= 500:
        raise ValueError("O bonus deve estar entre 0% e 500%.")
    if data["minimum_points"] < 0:
        raise ValueError("O minimo de pontos nao pode ser negativo.")
    item = {
        "id": uuid4().hex,
        "source_program": data["source_program"].strip(),
        "destination_program": data["destination_program"].strip(),
        "bonus_percent": data["bonus_percent"],
        "starts_on": starts.isoformat(),
        "expires_on": expires.isoformat(),
        "minimum_points": data["minimum_points"],
        "registration_required": bool(data["registration_required"]),
        "notes": data.get("notes", "").strip(),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    with _LOCK:
        items = _read_unlocked()
        items.append(item)
        _write_unlocked(items)
    return item


def delete_promotion(promotion_id: str) -> bool:
    with _LOCK:
        items = _read_unlocked()
        filtered = [item for item in items if item.get("id") != promotion_id]
        if len(filtered) == len(items):
            return False
        _write_unlocked(filtered)
    return True


def _read() -> list[dict]:
    with _LOCK:
        return _read_unlocked()


def _read_unlocked() -> list[dict]:
    path = storage_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _write_unlocked(items: list[dict]) -> None:
    path = storage_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)
