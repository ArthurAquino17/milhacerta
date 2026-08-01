"""Helpers compartilhados pelas rotas da API.

Reúne a validação de payloads JSON, conversores de tipos e helpers de
resposta para evitar duplicação entre os módulos de rota.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any

from flask import jsonify, request
from math import isfinite
import re
import unicodedata


# ---------------------------------------------------------------------------
# Conversores de payload
# ---------------------------------------------------------------------------

def json_object() -> dict[str, Any]:
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValueError("Envie um objeto JSON valido.")
    return payload


def object_list(payload: dict[str, Any], field: str) -> list[dict[str, Any]]:
    value = payload.get(field, [])
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"O campo '{field}' deve ser uma lista de objetos.")
    return value


def integer(payload: dict[str, Any], field: str, default: int = 0) -> int:
    value = payload.get(field, default)
    if value in (None, ""):
        return default
    if isinstance(value, bool):
        raise ValueError(f"O campo '{field}' deve ser um numero inteiro.")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"O campo '{field}' deve ser um numero inteiro.") from error
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"O campo '{field}' deve ser um numero inteiro.")
    return parsed


def decimal(payload: dict[str, Any], field: str, default: float = 0) -> float:
    value = payload.get(field, default)
    if value in (None, ""):
        return default
    if isinstance(value, bool):
        raise ValueError(f"O campo '{field}' deve ser numerico.")
    try:
        parsed = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"O campo '{field}' deve ser numerico.") from error
    if not isfinite(parsed):
        raise ValueError(f"O campo '{field}' deve ser um numero finito.")
    return parsed


def text(payload: dict[str, Any], field: str, default: str = "") -> str:
    value = payload.get(field, default)
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValueError(f"O campo '{field}' deve ser texto.")
    return value.strip()


def boolean(payload: dict[str, Any], field: str, default: bool = False) -> bool:
    value = payload.get(field, default)
    if isinstance(value, bool):
        return value
    if value in ("true", "on", 1, "1"):
        return True
    if value in ("false", "off", 0, "0", None, ""):
        return False
    raise ValueError(f"O campo '{field}' deve ser verdadeiro ou falso.")


def optional_decimal(payload: dict[str, Any], field: str, default: float | None = None) -> float | None:
    """Retorna ``None`` quando o campo está vazio, senão o valor decimal."""
    if payload.get(field) in (None, ""):
        return default
    return decimal(payload, field)


def limit_from_args(default: int, maximum: int | None = None) -> int:
    """Lê e valida um parâmetro ``limit`` da query string."""
    raw = request.args.get("limit", default)
    try:
        value = int(raw)
    except (TypeError, ValueError) as error:
        raise ValueError("Limite invalido.") from error
    if maximum is not None and (value < 1 or value > maximum):
        raise ValueError(f"Limite deve ficar entre 1 e {maximum}.")
    return value


# ---------------------------------------------------------------------------
# Respostas de erro
# ---------------------------------------------------------------------------

def bad_request(error: ValueError):
    return jsonify({"error": str(error)}), 400


def internal_error(error: Exception):
    from flask import current_app
    current_app.logger.error("Falha interna em uma integracao: %s", type(error).__name__)
    return jsonify({"error": "Não foi possível concluir a operação por uma falha interna."}), 500


# ---------------------------------------------------------------------------
# Normalização de texto (busca)
# ---------------------------------------------------------------------------

def search_tokens(value: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return [token for token in re.split(r"[^a-z0-9]+", ascii_value) if token]


# ---------------------------------------------------------------------------
# Metadados de versão
# ---------------------------------------------------------------------------

APP_VERSION = "26.0.0"
APP_BUILD_TARGET = "Linux / Python 3.14.6"


__all__ = [
    "json_object",
    "object_list",
    "integer",
    "decimal",
    "text",
    "boolean",
    "optional_decimal",
    "limit_from_args",
    "bad_request",
    "internal_error",
    "search_tokens",
    "APP_VERSION",
    "APP_BUILD_TARGET",
    "asdict",
    "Decimal",
]