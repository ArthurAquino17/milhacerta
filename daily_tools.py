from __future__ import annotations

import csv
from datetime import date, datetime
import hashlib
import hmac
import json
from pathlib import Path
import secrets
from threading import Lock
from uuid import uuid4

from miles_calculator import estimate_ticket_miles
from award_tables import DEFAULT_CABIN, DEFAULT_ROUTE_REGION, estimate_program_awards, recommended_mile_value_per_thousand
from milhas_playbook import daily_playbook
from platform_paths import data_dir, open_directory


_LOCK = Lock()
PROGRAM_COLORS = {
    "smiles": "#6c3cff",
    "latam": "#ff3d61",
    "latam pass": "#ff3d61",
    "azul": "#1677ff",
    "azul fidelidade": "#1677ff",
    "livelo": "#ff7a00",
    "esfera": "#0aa879",
}


def wallet_path() -> Path:
    return data_dir() / "wallet.json"


def profiles_path() -> Path:
    return data_dir() / "profiles.json"


def comparison_history_path() -> Path:
    return data_dir() / "daily_comparisons.json"


def alert_settings_path() -> Path:
    return data_dir() / "alert_settings.json"


def backup_dir() -> Path:
    return data_dir() / "backups"


def export_daily_backup() -> dict:
    return {
        "schema": "milhacerta.backup.v1",
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "data_dir": str(data_dir()),
        "profiles": _read_json(profiles_path(), []),
        "wallet": _read_json(wallet_path(), []),
        "daily_comparisons": _read_json(comparison_history_path(), []),
    }


def write_auto_backup(reason: str = "manual") -> Path:
    backup_dir().mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = backup_dir() / f"milhacerta-auto-{reason}-{stamp}.json"
    _write_json(path, export_daily_backup())
    backups = sorted(backup_dir().glob("milhacerta-auto-*.json"), key=lambda item: item.stat().st_mtime, reverse=True)
    for old_backup in backups[10:]:
        try:
            old_backup.unlink()
        except OSError:
            pass
    return path


def import_daily_backup(data: dict) -> dict:
    if data.get("schema") != "milhacerta.backup.v1":
        raise ValueError("Backup invalido ou incompativel.")
    profiles = data.get("profiles", [])
    wallet = data.get("wallet", [])
    comparisons = data.get("daily_comparisons", [])
    if not isinstance(profiles, list) or not isinstance(wallet, list) or not isinstance(comparisons, list):
        raise ValueError("Backup deve conter listas de perfis, carteira e historico.")
    with _LOCK:
        _write_json(profiles_path(), [item for item in profiles if isinstance(item, dict)])
        _write_json(wallet_path(), [item for item in wallet if isinstance(item, dict)])
        _write_json(comparison_history_path(), [item for item in comparisons if isinstance(item, dict)][:200])
    return {
        "profiles": len(profiles),
        "wallet": len(wallet),
        "daily_comparisons": len(comparisons),
    }


def storage_summary() -> dict:
    paths = {
        "profiles": profiles_path(),
        "wallet": wallet_path(),
        "daily_comparisons": comparison_history_path(),
    }
    return {
        "data_dir": str(data_dir()),
        "files": {
            key: {
                "path": str(path),
                "exists": path.exists(),
                "bytes": path.stat().st_size if path.exists() else 0,
            }
            for key, path in paths.items()
        },
        "backup_dir": str(backup_dir()),
    }


def wallet_csv() -> str:
    rows = list_wallet()["items"]
    return _csv_text(["profile", "account_type", "program", "miles", "expires_on", "cost_cpm"], rows)


def history_csv() -> str:
    rows = list_comparison_history(limit=500)["items"]
    return _csv_text(["id", "route", "travel_date", "cash_price", "taxes", "estimated_miles", "cabin", "route_region", "created_at"], rows)


def list_profiles() -> dict:
    profiles = _read_json(profiles_path(), [])
    profile_items = [_public_profile(item) for item in profiles if isinstance(item, dict)]
    names = [str(item.get("name", "")).strip() for item in profile_items if item.get("name")]
    for item in _read_wallet_items():
        profile = str(item.get("profile") or "Principal").strip()
        if profile:
            names.append(profile)
    unique = sorted(dict.fromkeys(["Principal", *[name for name in names if name]]), key=str.casefold)
    by_name = {item["name"].casefold(): item for item in profile_items if item.get("name")}
    return {
        "profiles": [by_name.get(name.casefold(), {"name": name, "username": name, "email": "", "has_password": False}) for name in unique],
        "active": unique[0] if unique else "Principal",
    }


def add_profile(data: dict) -> dict:
    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("Informe o nome do perfil.")
    if len(name) > 40:
        raise ValueError("O perfil deve ter ate 40 caracteres.")
    email = str(data.get("email", "") or "").strip().lower()
    username = str(data.get("username", "") or name).strip()
    password = str(data.get("password", "") or "")
    if email and ("@" not in email or len(email) > 120):
        raise ValueError("Informe um email valido.")
    if username and len(username) > 40:
        raise ValueError("O usuario deve ter ate 40 caracteres.")
    if password and len(password) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")
    with _LOCK:
        existing = list_profiles()["profiles"]
        if any(item["name"].casefold() == name.casefold() for item in existing):
            return next(item for item in existing if item["name"].casefold() == name.casefold())
        if email and any(str(item.get("email", "")).casefold() == email.casefold() for item in existing):
            raise ValueError("Ja existe usuario com esse email.")
        if username and any(str(item.get("username", "")).casefold() == username.casefold() for item in existing):
            raise ValueError("Ja existe usuario com esse nome de usuario.")
        profiles = _read_json(profiles_path(), [])
        profile = {"name": name, "username": username, "email": email, "created_at": datetime.now().isoformat(timespec="seconds")}
        if password:
            profile["password"] = _hash_password(password)
        profiles.append(profile)
        _write_json(profiles_path(), profiles)
    write_auto_backup("profile")
    return _public_profile(profile)


def login_profile(data: dict) -> dict:
    identifier = str(data.get("identifier") or data.get("email") or data.get("username") or data.get("name") or "").strip()
    password = str(data.get("password", "") or "")
    if not identifier:
        raise ValueError("Informe usuario ou email.")
    profiles = _read_json(profiles_path(), [])
    for item in profiles:
        if not isinstance(item, dict):
            continue
        candidates = [item.get("name", ""), item.get("username", ""), item.get("email", "")]
        if any(str(candidate).casefold() == identifier.casefold() for candidate in candidates if candidate):
            stored = item.get("password")
            if stored and not _verify_password(password, str(stored)):
                raise ValueError("Senha invalida.")
            return _public_profile(item)
    raise ValueError("Usuario nao encontrado.")


def rename_profile(old_name: str, new_name: str) -> dict:
    old_name = str(old_name or "").strip()
    new_name = str(new_name or "").strip()
    if not old_name or not new_name:
        raise ValueError("Informe o perfil atual e o novo nome.")
    if old_name.casefold() == "principal".casefold():
        raise ValueError("O perfil Principal nao pode ser renomeado.")
    if len(new_name) > 40:
        raise ValueError("O perfil deve ter ate 40 caracteres.")
    with _LOCK:
        profiles = _read_json(profiles_path(), [])
        names = [str(item.get("name", "")).strip() for item in profiles if isinstance(item, dict)]
        if any(name.casefold() == new_name.casefold() for name in names if name.casefold() != old_name.casefold()):
            raise ValueError("Ja existe um perfil com esse nome.")
        found = False
        for item in profiles:
            if isinstance(item, dict) and str(item.get("name", "")).casefold() == old_name.casefold():
                item["name"] = new_name
                item["updated_at"] = datetime.now().isoformat(timespec="seconds")
                found = True
        wallet = _read_json(wallet_path(), [])
        for item in wallet:
            if isinstance(item, dict) and str(item.get("profile") or "Principal").casefold() == old_name.casefold():
                item["profile"] = new_name
                found = True
        if not found:
            raise ValueError("Perfil nao encontrado.")
        _write_json(profiles_path(), profiles)
        _write_json(wallet_path(), wallet)
    write_auto_backup("profile")
    return {"name": new_name}


def delete_profile(name: str, delete_wallet: bool = False) -> bool:
    name = str(name or "").strip()
    if not name:
        raise ValueError("Informe o perfil.")
    if name.casefold() == "principal".casefold():
        raise ValueError("O perfil Principal nao pode ser excluido.")
    with _LOCK:
        profiles = _read_json(profiles_path(), [])
        filtered_profiles = [item for item in profiles if not (isinstance(item, dict) and str(item.get("name", "")).casefold() == name.casefold())]
        wallet = _read_json(wallet_path(), [])
        has_wallet = any(isinstance(item, dict) and str(item.get("profile") or "Principal").casefold() == name.casefold() for item in wallet)
        if has_wallet and not delete_wallet:
            raise ValueError("Perfil possui saldos. Marque exclusao de saldos ou mova-os antes.")
        filtered_wallet = [item for item in wallet if not (isinstance(item, dict) and str(item.get("profile") or "Principal").casefold() == name.casefold())]
        changed = len(filtered_profiles) != len(profiles) or len(filtered_wallet) != len(wallet)
        if not changed:
            return False
        _write_json(profiles_path(), filtered_profiles)
        _write_json(wallet_path(), filtered_wallet)
    write_auto_backup("profile")
    return True


def list_wallet(profile: str = "") -> dict:
    profile = str(profile or "").strip()
    items = _read_wallet_items()
    if profile:
        items = [item for item in items if str(item.get("profile") or "Principal").casefold() == profile.casefold()]
    by_type: dict[str, int] = {}
    for item in items:
        account_type = str(item.get("account_type") or "program")
        by_type[account_type] = by_type.get(account_type, 0) + int(item.get("miles", 0))
    return {
        "items": items,
        "total_miles": sum(int(item.get("miles", 0)) for item in items),
        "profiles": list_profiles()["profiles"],
        "totals_by_type": by_type,
    }


def _read_wallet_items() -> list[dict]:
    items = _read_json(wallet_path(), [])
    items = [item for item in items if isinstance(item, dict)]
    for item in items:
        item.setdefault("profile", "Principal")
        item.setdefault("account_type", "program")
        item.setdefault("institution", item.get("program", ""))
    items.sort(key=lambda item: (item.get("expires_on") or "9999-12-31", item.get("program", "")))
    return items


def add_wallet_item(data: dict) -> dict:
    program = str(data.get("program", "")).strip()
    if not program:
        raise ValueError("Informe o programa ou banco.")
    profile = str(data.get("profile") or "Principal").strip() or "Principal"
    account_type = str(data.get("account_type") or "program").strip()
    if account_type not in {"program", "bank", "hotel", "flexible", "card"}:
        raise ValueError("Tipo de saldo invalido.")
    miles = int(data.get("miles", 0) or 0)
    if miles < 0:
        raise ValueError("O saldo nao pode ser negativo.")
    expires_on = str(data.get("expires_on", "") or "").strip()
    if expires_on:
        date.fromisoformat(expires_on)
    cost_cpm = float(data.get("cost_cpm", 0) or 0)
    if cost_cpm < 0:
        raise ValueError("O custo medio nao pode ser negativo.")
    item = {
        "id": uuid4().hex,
        "profile": profile,
        "account_type": account_type,
        "institution": str(data.get("institution") or program),
        "program": program,
        "miles": miles,
        "expires_on": expires_on,
        "cost_cpm": cost_cpm,
        "color": str(data.get("color") or _program_color(program)),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    with _LOCK:
        items = _read_json(wallet_path(), [])
        items.append(item)
        _write_json(wallet_path(), items)
    add_profile({"name": profile})
    write_auto_backup("wallet")
    return item


def delete_wallet_item(item_id: str) -> bool:
    with _LOCK:
        items = _read_json(wallet_path(), [])
        filtered = [item for item in items if item.get("id") != item_id]
        if len(filtered) == len(items):
            return False
        _write_json(wallet_path(), filtered)
    write_auto_backup("wallet")
    return True


def compare_daily_options(data: dict) -> dict:
    cash_price = float(data.get("cash_price", 0) or 0)
    taxes = float(data.get("taxes", 0) or 0)
    if cash_price <= 0:
        raise ValueError("Informe o valor em dinheiro.")
    if taxes < 0 or taxes >= cash_price:
        raise ValueError("As taxas devem ser menores que o valor em dinheiro.")
    route_region = str(data.get("route_region", DEFAULT_ROUTE_REGION) or DEFAULT_ROUTE_REGION)
    cabin = str(data.get("cabin", DEFAULT_CABIN) or DEFAULT_CABIN)
    mile_value_per_thousand = float(data.get("mile_value_per_thousand") or recommended_mile_value_per_thousand(route_region, cabin))
    estimate = estimate_ticket_miles(cash_price, mile_value_per_thousand, taxes, route_region, cabin)
    quotes = data.get("quotes", [])
    if not isinstance(quotes, list):
        raise ValueError("As cotacoes devem ser uma lista.")

    options = []
    for quote in quotes:
        if not isinstance(quote, dict):
            continue
        program = str(quote.get("program", "")).strip()
        miles_required = int(quote.get("miles_required", 0) or 0)
        if not program or miles_required <= 0:
            continue
        fees = float(quote.get("fees", 0) or 0)
        if fees < 0 or fees >= cash_price:
            raise ValueError("Taxas das cotacoes devem ser menores que o valor em dinheiro.")
        pricing_model = str(quote.get("pricing_model", "dynamic") or "dynamic").strip().lower()
        value_cpm = (cash_price - fees) * 100 / miles_required
        options.append({
            "program": program,
            "pricing_model": pricing_model,
            "miles_required": miles_required,
            "fees": round(fees, 2),
            "value_cpm": round(value_cpm, 2),
            "estimated_savings_vs_cash": round(cash_price - fees - (miles_required * mile_value_per_thousand / 1000), 2),
            "label": _pricing_label(pricing_model),
        })

    options.sort(key=lambda item: (item["value_cpm"], -item["miles_required"]), reverse=True)
    best = options[0] if options else None
    table_estimates = estimate_program_awards(cash_price, taxes, route_region, cabin)
    result = {
        "route": str(data.get("route", "")).strip(),
        "travel_date": str(data.get("travel_date", "")).strip(),
        "route_region": route_region,
        "cabin": cabin,
        "cash_price": round(cash_price, 2),
        "taxes": round(taxes, 2),
        "estimated_miles": estimate["estimated_miles"],
        "mile_value_per_thousand": mile_value_per_thousand,
        "table_estimates": table_estimates,
        "options": options,
        "best_option": best,
        "recommendation": _recommendation(best, estimate["estimated_miles"]),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    result["playbook"] = daily_playbook(result)
    if data.get("save_history", True):
        result["history_id"] = save_comparison(result)["id"]
    return result


def save_comparison(result: dict) -> dict:
    entry = {"id": uuid4().hex[:8], **result}
    with _LOCK:
        items = _read_json(comparison_history_path(), [])
        items.insert(0, entry)
        _write_json(comparison_history_path(), items[:50])
    write_auto_backup("comparison")
    return entry


def list_comparison_history(limit: int = 20, route: str = "", program: str = "", date_from: str = "", date_to: str = "") -> dict:
    items = _read_json(comparison_history_path(), [])
    filtered = []
    route_key = route.casefold().strip()
    program_key = program.casefold().strip()
    start = date.fromisoformat(date_from) if date_from else None
    end = date.fromisoformat(date_to) if date_to else None
    for item in items:
        if route_key and route_key not in str(item.get("route", "")).casefold():
            continue
        if program_key:
            options = item.get("options", [])
            if not any(program_key in str(option.get("program", "")).casefold() for option in options if isinstance(option, dict)):
                continue
        travel_date = str(item.get("travel_date", "") or "")
        if travel_date:
            try:
                parsed = date.fromisoformat(travel_date)
            except ValueError:
                parsed = None
            if parsed is None:
                filtered.append(item)
                continue
            if start and parsed < start:
                continue
            if end and parsed > end:
                continue
        filtered.append(item)
    return {"items": filtered[:limit], "count": min(limit, len(filtered)), "total_matches": len(filtered)}


def update_comparison(comparison_id: str, data: dict) -> dict | None:
    editable = {"route", "travel_date", "cash_price", "taxes", "estimated_miles", "recommendation"}
    with _LOCK:
        items = _read_json(comparison_history_path(), [])
        for item in items:
            if item.get("id") == comparison_id:
                for key in editable:
                    if key in data:
                        item[key] = data[key]
                item["updated_at"] = datetime.now().isoformat(timespec="seconds")
                _write_json(comparison_history_path(), items)
                updated = dict(item)
                break
        else:
            return None
    write_auto_backup("comparison")
    return updated


def delete_comparison(comparison_id: str) -> bool:
    with _LOCK:
        items = _read_json(comparison_history_path(), [])
        filtered = [item for item in items if item.get("id") != comparison_id]
        if len(filtered) == len(items):
            return False
        _write_json(comparison_history_path(), filtered)
    write_auto_backup("comparison")
    return True


def alert_settings() -> dict:
    settings = _read_json(alert_settings_path(), {})
    return {
        "wallet_days": int(settings.get("wallet_days", 60) or 60),
        "promotion_days": int(settings.get("promotion_days", 3) or 3),
        "enabled": bool(settings.get("enabled", True)),
    }


def save_alert_settings(data: dict) -> dict:
    settings = {
        "wallet_days": max(1, min(int(data.get("wallet_days", 60) or 60), 365)),
        "promotion_days": max(1, min(int(data.get("promotion_days", 3) or 3), 60)),
        "enabled": bool(data.get("enabled", True)),
    }
    _write_json(alert_settings_path(), settings)
    return settings


def daily_alerts(promotions: list[dict] | None = None) -> dict:
    settings = alert_settings()
    if not settings["enabled"]:
        return {"alerts": [], "settings": settings}
    today = date.today()
    wallet_alerts = []
    for item in list_wallet()["items"]:
        expires_on = item.get("expires_on")
        if not expires_on:
            continue
        days = (date.fromisoformat(expires_on) - today).days
        if 0 <= days <= settings["wallet_days"]:
            wallet_alerts.append({
                "type": "wallet_expiration",
                "severity": "high" if days <= 15 else "medium",
                "message": f"{item['program']} tem {int(item['miles']):,} milhas vencendo em {days} dia(s).",
                "days_remaining": days,
            })
    promotion_alerts = []
    for promo in promotions or []:
        if promo.get("status") == "active" and int(promo.get("days_remaining", 99)) <= settings["promotion_days"]:
            promotion_alerts.append({
                "type": "promotion_expiration",
                "severity": "medium",
                "message": f"Promocao {promo['source_program']} -> {promo['destination_program']} termina em {promo['days_remaining']} dia(s).",
                "days_remaining": promo["days_remaining"],
            })
    return {"alerts": wallet_alerts + promotion_alerts, "settings": settings}


def open_data_directory() -> bool:
    return open_directory(data_dir())


def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def _csv_text(fields: list[str], rows: list[dict]) -> str:
    from io import StringIO
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return output.getvalue()


def _program_color(program: str) -> str:
    normalized = program.strip().lower()
    for key, color in PROGRAM_COLORS.items():
        if key in normalized:
            return color
    return "#6c3cff"


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 120_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        method, salt, digest = stored.split("$", 2)
    except ValueError:
        return False
    if method != "pbkdf2_sha256":
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("ascii"), 120_000).hex()
    return hmac.compare_digest(check, digest)


def _public_profile(item: dict) -> dict:
    name = str(item.get("name", "") or "").strip()
    username = str(item.get("username", "") or name).strip()
    return {
        "name": name,
        "username": username,
        "email": str(item.get("email", "") or "").strip(),
        "has_password": bool(item.get("password")),
    }


def _pricing_label(value: str) -> str:
    labels = {
        "fixed": "Tabela fixa",
        "dynamic": "Dinamica",
        "promo": "Promocao",
        "partner": "Parceira",
    }
    return labels.get(value, value.title() or "Dinamica")


def _recommendation(best: dict | None, estimated_miles: int) -> str:
    if not best:
        return "Use a estimativa automatica como referencia e consulte a tabela do programa."
    if best["miles_required"] <= estimated_miles:
        return "Melhor cotacao em milhas esta abaixo da estimativa; priorize validar disponibilidade e taxas."
    return "Cotacao em milhas esta acima da estimativa; compare com dinheiro antes de emitir."
