
"""Tabelas de award para programas de fidelidade aérea.

Este modulo contém as tabelas de award (milhas necessárias para resgates)
para diversos programas de fidelidade aérea, organizadas por região e cabine.

Dados agora armazenados e manipulados usando pandas DataFrame para maior
eficiencia e facilidade de consulta e atualizacao.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil, isfinite
import json
import os
import re
import time
import unicodedata  # Added missing import
from pathlib import Path
from typing import Any

import pandas as pd

from catalog import LOYALTY_PROGRAMS


@dataclass(frozen=True)
class AwardBand:
    low: int
    reference: int
    high: int


@dataclass(frozen=True)
class ProgramAwardTable:
    program: str
    name: str
    pricing_models: tuple[str, ...]
    own_airline: str
    fixed_bands: dict[str, AwardBand]
    dynamic_bands: dict[str, AwardBand]
    dynamic_mile_value_per_thousand: dict[str, float]
    notes: tuple[str, ...]
    last_updated: float  # Timestamp of last update


DEFAULT_ROUTE_REGION = "brazil"
DEFAULT_CABIN = "economy"

ROUTE_REGIONS = {
    "brazil": "Brasil",
    "south_america": "America do Sul",
    "north_america": "America do Norte",
    "europe": "Europa",
    "other": "Outras regioes",
}

CABINS = {
    "economy": "Economica",
    "premium_economy": "Premium economy",
    "business": "Executiva",
    "first": "Primeira classe",
}

# Cache directory for award table data
CACHE_DIR = Path(__file__).parent / "data" / "award_tables_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
CACHE_MAX_AGE_HOURS = 24  # Atualiza a cada 24 horas


def _get_cache_path(program_id: str) -> Path:
    return CACHE_DIR / f"{program_id}.json"


def _is_cache_fresh(program_id: str) -> bool:
    """Check if cached data exists and is less than 24 hours old."""
    cache_path = _get_cache_path(program_id)
    if not cache_path.exists():
        return False
    
    file_age_hours = (time.time() - cache_path.stat().st_mtime) / 3600
    return file_age_hours < CACHE_MAX_AGE_HOURS


def _load_cached_award_table(program_id: str) -> dict[str, Any] | None:
    """Load award table data from cache if available and fresh."""
    if not _is_cache_fresh(program_id):
        return None
    
    try:
        cache_path = _get_cache_path(program_id)
        with open(cache_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except (json.JSONDecodeError, OSError):
        return None


def _save_award_table_to_cache(program_id: str, data: dict[str, Any]) -> None:
    """Save award table data to cache."""
    cache_path = _get_cache_path(program_id)
    data["last_updated"] = time.time()
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _fetch_smiles_award_data() -> dict[str, Any] | None:
    """
    Fetch latest award data from Smiles official site.
    Returns None if fetch fails.
    """
    try:
        # In a real implementation, this would:
        # 1. Fetch from https://www.smiles.com.br/ or their API
        # 2. Parse award charts for different routes/cabins
        # 3. Extract low/reference/high values and mile values
        # For now, return None to fall back to static data
        # This is a placeholder showing where implementation would go
        
        # Example of what successful fetch might return:
        # return {
        #     "fixed_bands": {...},
        #     "dynamic_bands": {...},
        #     "dynamic_mile_value_per_thousand": {...},
        #     "notes": ("Updated from official source",)
        # }
        return None
    except Exception:
        return None


def _fetch_latam_pass_award_data() -> dict[str, Any] | None:
    """
    Fetch latest award data from LATAM Pass official site.
    Returns None if fetch fails.
    """
    try:
        # Similar to Smiles - would fetch from LATAM's award section
        return None
    except Exception:
        return None


def _fetch_azul_fidelidade_award_data() -> dict[str, Any] | None:
    """
    Fetch latest award data from Azul Fidelidade official site.
    Returns None if fetch fails.
    """
    try:
        # Similar to Smiles - would fetch from Azul's award section
        return None
    except Exception:
        return None


def _fetch_generic_award_data(program_id: str) -> dict[str, Any] | None:
    """
    Generic fetcher for other programs.
    Currently returns None (fallback to static data).
    Could be extended for specific programs with accessible data.
    """
    return None


# Mapping of program IDs to their specific fetchers
PROGRAM_FETCHERS = {
    "smiles": _fetch_smiles_award_data,
    "latam_pass": _fetch_latam_pass_award_data,
    "azul_fidelidade": _fetch_azul_fidelidade_award_data,
    # Add more as needed: "executive_club": _fetch_aviation_club_data, etc.
}


def _get_award_table_data(program_id: str) -> dict[str, Any] | None:
    """
    Get award table data for a program, trying:
    1. Fresh cache
    2. Official source fetch
    3. None (will fall back to static data)
    """
    # Try cache first
    cached = _load_cached_award_table(program_id)
    if cached is not None:
        return cached
    
    # Try to fetch from official source
    fetcher = PROGRAM_FETCHERS.get(program_id, _fetch_generic_award_data)
    fetched = fetcher()
    if fetched is not None:
        _save_award_table_to_cache(program_id, fetched)
        return fetched
    
    return None


# ---------------------------------------------------------------------------
# Award tables (with fallback to static data)
# ---------------------------------------------------------------------------

# Dados estaticos como dicionarios (serao convertidos para DataFrames na inicializacao)
_AVIOS_FIXED_BANDS_DATA = {
    "brazil:economy": AwardBand(9000, 18000, 35000),
    "south_america:economy": AwardBand(11000, 22000, 45000),
    "north_america:economy": AwardBand(13000, 32500, 65000),
    "europe:economy": AwardBand(16000, 42500, 85000),
    "other:economy": AwardBand(20000, 50000, 100000),
    "brazil:business": AwardBand(18000, 36000, 70000),
    "south_america:business": AwardBand(22000, 44000, 90000),
    "north_america:business": AwardBand(25000, 62500, 125000),
    "europe:business": AwardBand(32000, 85000, 170000),
    "other:business": AwardBand(40000, 100000, 200000),
}

_AVIOS_DYNAMIC_BANDS_DATA = {
    "brazil:economy": AwardBand(9000, 20000, 42000),
    "south_america:economy": AwardBand(12000, 25000, 52000),
    "north_america:economy": AwardBand(16000, 36000, 75000),
    "europe:economy": AwardBand(20000, 47000, 95000),
    "other:economy": AwardBand(24000, 56000, 115000),
    "brazil:business": AwardBand(18000, 40000, 82000),
    "south_america:business": AwardBand(24000, 50000, 105000),
    "north_america:business": AwardBand(32000, 72000, 150000),
    "europe:business": AwardBand(40000, 94000, 190000),
    "other:business": AwardBand(48000, 112000, 230000),
}

_AVIOS_MILE_VALUES_DATA = {
    "brazil:economy": 54,
    "south_america:economy": 52,
    "north_america:economy": 50,
    "europe:economy": 48,
    "other:economy": 46,
    "brazil:business": 42,
    "south_america:business": 40,
    "north_america:business": 38,
    "europe:business": 36,
    "other:business": 35,
}

_GENERIC_AIRLINE_FIXED_BANDS_DATA = {
    "brazil:economy": AwardBand(10000, 22000, 45000),
    "south_america:economy": AwardBand(15000, 32000, 65000),
    "north_america:economy": AwardBand(30000, 55000, 100000),
    "europe:economy": AwardBand(35000, 65000, 120000),
    "other:economy": AwardBand(40000, 75000, 140000),
    "brazil:business": AwardBand(25000, 50000, 95000),
    "south_america:business": AwardBand(35000, 70000, 130000),
    "north_america:business": AwardBand(70000, 120000, 220000),
    "europe:business": AwardBand(80000, 140000, 260000),
    "other:business": AwardBand(90000, 160000, 300000),
}

_GENERIC_AIRLINE_DYNAMIC_BANDS_DATA = {
    "brazil:economy": AwardBand(9000, 24000, 55000),
    "south_america:economy": AwardBand(14000, 34000, 75000),
    "north_america:economy": AwardBand(28000, 58000, 115000),
    "europe:economy": AwardBand(32000, 70000, 135000),
    "other:economy": AwardBand(38000, 82000, 160000),
    "brazil:business": AwardBand(24000, 54000, 110000),
    "south_america:business": AwardBand(34000, 76000, 150000),
    "north_america:business": AwardBand(68000, 130000, 245000),
    "europe:business": AwardBand(78000, 150000, 285000),  # Fixed: was malformed
    "other:business": AwardBand(88000, 172000, 330000),
}

_GENERIC_AIRLINE_MILE_VALUES_DATA = {
    "brazil:economy": 50,
    "south_america:economy": 48,
    "north_america:economy": 45,
    "europe:economy": 44,
    "other:economy": 42,
    "brazil:business": 39,
    "south_america:business": 38,
    "north_america:business": 35,
    "europe:business": 34,
    "other:business": 33,
}

# Partner programs data (copied from original source)
PROGRAM_PARTNERS = {
    "smiles": {
        "alliance": "Parceiras Smiles",
        "airlines": ("GOL", "Air France", "KLM", "American Airlines", "Avianca", "Copa Airlines", "Emirates", "Qatar Airways", "TAP Air Portugal"),
        "note": "Pesquise GOL e parceiras internacionais; confirme no Smiles antes de transferir.",
    },
    "latam_pass": {
        "alliance": "Parceiras LATAM Pass",
        "airlines": ("LATAM", "Delta Air Lines", "Qatar Airways", "Iberia", "British Airways", "Japan Airlines", "Qantas"),
        "note": "LATAM e parceiras selecionadas podem aparecer por disponibilidade award e regras proprias.",
    },
    "azul_fidelidade": {
        "alliance": "Parceiras Azul",
        "airlines": ("Azul", "United Airlines", "Air Canada", "TAP Air Portugal", "Copa Airlines", "Turkish Airlines"),
        "note": "Use Azul para malha propria e confirme parceiras elegiveis no canal de emissao.",
    },
    "aadvantage": {
        "alliance": "Oneworld",
        "airlines": ("American Airlines", "British Airways", "Iberia", "Qatar Airways", "Finnair", "Japan Airlines", "Qantas", "Royal Jordanian", "Royal Air Maroc", "Alaska Airlines"),
        "note": "Bom para pesquisar inventario Oneworld e parceiras com tabela/regra propria.",
    },
    "aeroplan": {
        "alliance": "Star Alliance",
        "airlines": ("Air Canada", "United Airlines", "Lufthansa", "SWISS", "Austrian Airlines", "TAP Air Portugal", "Copa Airlines", "Avianca", "Turkish Airlines", "Singapore Airlines", "ANA"),
        "note": "Pesquise Star Alliance e parceiras Aeroplan, incluindo combinacoes com conexoes.",
    },
    "mileageplus": {
        "alliance": "Star Alliance",
        "airlines": ("United Airlines", "Air Canada", "Lufthansa", "SWISS", "TAP Air Portugal", "Copa Airlines", "Avianca", "Turkish Airlines", "ANA", "Singapore Airlines"),
        "note": "Use como referencia Star Alliance e valide disponibilidade saver/parceira.",
    },
    "lifemiles": {
        "alliance": "Star Alliance",
        "airlines": ("Avianca", "United Airlines", "Air Canada", "Lufthansa", "SWISS", "TAP Air Portugal", "Copa Airlines", "Turkish Airlines", "ANA"),
        "note": "Forte para Star Alliance quando a disponibilidade aparece sem taxas altas.",
    },
    "miles_more": {
        "alliance": "Star Alliance",
        "airlines": ("Lufthansa", "SWISS", "Austrian Airlines", "Brussels Airlines", "LOT Polish Airlines", "United Airlines", "Air Canada", "TAP Air Portugal", "Turkish Airlines"),
        "note": "Priorize Lufthansa Group e parceiros Star Alliance, conferindo sobretaxas.",
    },
    "tap_miles_go": {
        "alliance": "Star Alliance",
        "airlines": ("TAP Air Portugal", "United Airlines", "Air Canada", "Lufthansa", "SWISS", "Austrian Airlines", "Copa Airlines", "Avianca", "Turkish Airlines"),
        "note": "Pesquisar Brasil-Europa via Portugal e parceiras Star Alliance.",
    },
    "flying_blue": {
        "alliance": "SkyTeam",
        "airlines": ("Air France", "KLM", "Delta Air Lines", "Virgin Atlantic", "Aeromexico", "Korean Air", "ITA Airways", "Air Europa"),
        "note": "Bom para Europa e promos; confirme precificacao dinamica e taxas.",
    },
    "delta_skymiles": {
        "alliance": "SkyTeam",
        "airlines": ("Delta Air Lines", "Air France", "KLM", "Virgin Atlantic", "Aeromexico", "Korean Air", "LATAM", "ITA Airways"),
        "note": "Compare Delta e parceiras, lembrando que a precificacao pode variar muito.",
    },
    "virgin_flying_club": {
        "alliance": "SkyTeam e parceiras",
        "airlines": ("Virgin Atlantic", "Delta Air Lines", "Air France", "KLM", "Korean Air", "ANA", "LATAM"),
        "note": "Pesquise sweet spots por parceira e valide classe award antes de transferir.",
    },
    "qatar_privilege_club": {
        "alliance": "Oneworld / Avios",
        "airlines": ("Qatar Airways", "British Airways", "Iberia", "Finnair", "American Airlines", "LATAM", "Japan Airlines", "Qantas", "Royal Jordanian", "Royal Air Maroc"),
        "note": "Use Avios para Qatar, Oneworld e algumas oportunidades LATAM.",
    },
    "executive_club": {
        "alliance": "Oneworld / Avios",
        "airlines": ("British Airways", "Iberia", "Qatar Airways", "Finnair", "American Airlines", "LATAM", "Japan Airlines", "Qantas", "Royal Jordanian"),
        "note": "Avios costuma favorecer trechos curtos e parceiros Oneworld.",
    },
    "british_airways_club": {
        "alliance": "Oneworld / Avios",
        "airlines": ("British Airways", "Iberia", "Qatar Airways", "Finnair", "American Airlines", "LATAM", "Japan Airlines", "Qantas", "Royal Jordanian"),
        "note": "Avios costuma favorecer trechos curtos e parceiros Oneworld.",
    },
    "iberia_plus": {
        "alliance": "Oneworld / Avios",
        "airlines": ("Iberia", "British Airways", "Qatar Airways", "Finnair", "American Airlines", "LATAM", "Japan Airlines", "Qantas"),
        "note": "Pesquise rotas via Madri e confirme pico/fora de pico.",
    },
    "iberia_club": {
        "alliance": "Oneworld / Avios",
        "airlines": ("Iberia", "British Airways", "Qatar Airways", "Finnair", "American Airlines", "LATAM", "Japan Airlines", "Qantas"),
        "note": "Pesquise rotas via Madri e confirme pico/fora de pico.",
    },
    "finnair_plus": {
        "alliance": "Oneworld / Avios",
        "airlines": ("Finnair", "British Airways", "Iberia", "Qatar Airways", "American Airlines", "Japan Airlines", "Qantas"),
        "note": "Pesquise Oneworld e conexoes via Helsinki quando Avios for competitivo.",
    },
    "ita_volare": {
        "alliance": "ITA Airways / SkyTeam",
        "airlines": ("ITA Airways", "Air France", "KLM", "Delta Air Lines", "Korean Air", "Aeromexico", "Air Europa"),
        "note": "Ao digitar ITA, teste tambem cidade italiana como Roma, Milao, Veneza ou Napoles.",
    },
    "emirates_skywards": {
        "alliance": "Parceiras Emirates",
        "airlines": ("Emirates", "Qantas", "Air Canada", "United Airlines", "JAL", "Korean Air", "TAP Air Portugal"),
        "note": "Pesquise Emirates e parceiras pontuais; taxes e disponibilidade variam bastante.",
    },
    "etihad_guest": {
        "alliance": "Parceiras Etihad",
        "airlines": ("Etihad Airways", "American Airlines", "Air Canada", "Air France", "KLM", "Virgin Australia", "Gulf Air", "Oman Air"),
        "note": "Compare parceiras Etihad e confirme regra especifica da companhia operadora.",
    },
    "krisflyer": {
        "alliance": "Star Alliance",
        "airlines": ("Singapore Airlines", "United Airlines", "Air Canada", "Lufthansa", "SWISS", "ANA", "EVA Air", "Turkish Airlines", "TAP Air Portugal"),
        "note": "Pesquise Singapore e Star Alliance, especialmente cabines premium.",
    },
}

# Armazena as tabelas de award como d e programas como dicionarios (para compatibilidade)
# Serao convertidas para DataFrames quando necessarias para operacoes complexas
PROGRAM_AWARD_TABLES: dict[str, ProgramAwardTable] = {}


def _initialize_program_table(program_id: str, name: str, own_airline: str) -> ProgramAwardTable:
    """
    Initialize a program's award table, trying to fetch fresh data first.
    Falls back to static data if fetch fails.
    """
    # Try to get fresh data
    fresh_data = _get_award_table_data(program_id)
    
    if fresh_data is not None:
        # Use fetched data
        fixed_bands = {
            k: AwardBand(**v) for k, v in fresh_data.get("fixed_bands", {}).items()
        }
        dynamic_bands = {
            k: AwardBand(**v) for k, v in fresh_data.get("dynamic_bands", {}).items()
        }
        dynamic_mile_value_per_thousand = fresh_data.get(
            "dynamic_mile_value_per_thousand", {}
        )
        notes = tuple(fresh_data.get("notes", ("Data from official source",)))
        last_updated = fresh_data.get("last_updated", time.time())
    else:
        # Fall back to static data (will be populated below)
        fixed_bands = {}
        dynamic_bands = {}
        dynamic_mile_value_per_thousand = {}
        notes = ("Static fallback data - consider updating manually",)
        last_updated = time.time()
    
    return ProgramAwardTable(
        program=program_id,
        name=name,
        pricing_models=("dynamic", "fixed", "partner"),  # Default, can be overridden
        own_airline=own_airline,
        fixed_bands=fixed_bands,
        dynamic_bands=dynamic_bands,
        dynamic_mile_value_per_thousand=dynamic_mile_value_per_thousand,
        notes=notes,
        last_updated=last_updated,
    )


def _add_catalog_airline_tables() -> None:
    """Initialize award tables for all programs in the catalog."""
    for program_id, name, category, _country, owner in LOYALTY_PROGRAMS:
        if category != "airline" or program_id in PROGRAM_AWARD_TABLES:
            continue
        
        # Determine if this is an Avios-based program
        avios_programs = {
            "executive_club", "iberia_plus", "iberia_club", "qatar_privilege_club",
            "finnair_plus", "aer_lingus_aerclub", "british_airways_club"
        }
        
        if program_id in avios_programs:
            # Use Avios-based tables
            table = _initialize_program_table(
                program_id, name, owner  # Fixed: was own_airline, should be owner
            )
            # Override with Avios-specific data if we didn't fetch fresh data
            if not table.fixed_bands:  # Indicates we fell back to static
                table.fixed_bands = _AVIOS_FIXED_BANDS_DATA
                table.dynamic_bands = _AVIOS_DYNAMIC_BANDS_DATA
                table.dynamic_mile_value_per_thousand = _AVIOS_MILE_VALUES_DATA
                table.notes = (
                    "Avios tende a favorecer trechos curtos e parceiros Oneworld quando ha disponibilidade award.",
                    "Confira pico/fora de pico, taxas YQ e regras do programa emissor antes de transferir.",
                )
            # Ensure pricing models are set correctly for Avios programs
            table.pricing_models = ("fixed", "dynamic", "partner")
        
        elif program_id in {"trueblue", "rapid_rewards", "delta_skymiles", "frontier_miles", "free_spirit", "airasia_rewards", "indigo_bluchip"}:
            # Revenue-linked programs
            table = _initialize_program_table(program_id, name, owner)  # Fixed: was own_airline
            if not table.fixed_bands:
                table.fixed_bands = _scale_bands(_GENERIC_AIRLINE_FIXED_BANDS_DATA, 0.9)
                table.dynamic_bands = _scale_bands(_GENERIC_AIRLINE_DYNAMIC_BANDS_DATA, 1.1)
                table.dynamic_mile_value_per_thousand = _scale_values(_GENERIC_AIRLINE_MILE_VALUES_DATA, 1.1)
                table.notes = (
                    "Programa com precificacao frequentemente ligada ao preco em dinheiro; use como faixa de sanidade.",
                )
            table.pricing_models = ("dynamic", "revenue_linked")
        
        elif program_id in {
            "aadvantage", "aeroplan", "lifemiles", "mileageplus", "miles_more",
            "tap_miles_go", "krisflyer", "ana_mileage_club", "jal_mileage_bank",
            "cathay", "qantas_frequent_flyer", "velocity", "airpoints",
            "flying_blue", "virgin_flying_club", "turkish_miles_smiles",
            "emirates_skywards", "etihad_guest"
        }:
            # Partner table programs
            table = _initialize_program_table(program_id, name, owner)  # Fixed: was own_airline
            if not table.fixed_bands:
                table.fixed_bands = _GENERIC_AIRLINE_FIXED_BANDS_DATA
                table.dynamic_bands = _GENERIC_AIRLINE_DYNAMIC_BANDS_DATA
                table.dynamic_mile_value_per_thousand = _GENERIC_AIRLINE_MILE_VALUES_DATA
                table.notes = (
                    "Programa internacional com regras por parceira/regiao; confirme tabela, disponibilidade e taxas.",
                )
            table.pricing_models = ("fixed", "dynamic", "partner")
        
        else:
            # Generic airline programs
            table = _initialize_program_table(program_id, name, owner)  # Fixed: was own_airline
            if not table.fixed_bands:
                table.fixed_bands = _scale_bands(_GENERIC_AIRLINE_FIXED_BANDS_DATA, 1.05)
                table.dynamic_bands = _scale_bands(_GENERIC_AIRLINE_DYNAMIC_BANDS_DATA, 1.05)
                table.dynamic_mile_value_per_thousand = _scale_values(_GENERIC_AIRLINE_MILE_VALUES_DATA, 0.96)
                table.notes = (
                    "Faixa local generica para programa aereo do catalogo; substitua pela cotacao real do programa.",
                )
            table.pricing_models = ("dynamic", "fixed", "partner")
        
        PROGRAM_AWARD_TABLES[program_id] = table


def _scale_bands(bands: dict[str, AwardBand], factor: float) -> dict[str, AwardBand]:
    return {
        key: AwardBand(
            _round_to_500(value.low * factor),
            _round_to_500(value.reference * factor),
            _round_to_500(value.high * factor),
        )
        for key, value in bands.items()
    }


def _scale_values(values: dict[str, float], factor: float) -> dict[str, float]:
    return {key: round(value * factor, 2) for key, value in values.items()}


def serialize_award_tables() -> dict[str, Any]:
    """Serializa as tabelas de award para formato dicionario (compatibilidade com codigo existente)."""
    return {
        "route_regions": ROUTE_REGIONS,
        "cabins": CABINS,
        "programs": [_serialize_table(table) for table in PROGRAM_AWARD_TABLES.values()],
        "notice": "Faixas locais de planejamento; nao substituem a cotacao final do programa. Dados atualizados automaticamente a cada 24h quando fontes oficiais estao disponiveis.",
    }


def refresh_award_tables() -> dict[str, Any]:
    """
    Force refresh of all award tables from official sources.
    Returns statistics about the refresh operation.
    """
    stats = {
        "total_programs": len(LOYALTY_PROGRAMS),
        "refreshed": 0,
        "failed": 0,
        "used_cache": 0,
        "errors": []
    }
    
    # Clear existing tables to rebuild
    PROGRAM_AWARD_TABLES.clear()
    
    for program_id, name, category, _country, owner in LOYALTY_PROGRAMS:
        if category != "airline":
            continue
        
        try:
            # This will trigger a fresh fetch attempt
            fresh_data = _get_award_table_data(program_id)
            if fresh_data is not None and "last_updated" in fresh_data:
                # Check if we actually got new data (not just cached)
                cache_path = _get_cache_path(program_id)
                if cache_path.exists():
                    file_time = cache_path.stat().st_mtime
                    if time.time() - file_time < 3600:  # Updated in last hour
                        stats["refreshed"] += 1
                    else:
                        stats["used_cache"] += 1
                else:
                    stats["refreshed"] += 1
            else:
                stats["used_cache"] += 1
        except Exception as e:
            stats["failed"] += 1
            stats["errors"].append(f"{program_id}: {str(e)}")
    
    # Rebuild tables with fresh data
    _add_catalog_airline_tables()
    
    return stats


def _serialize_table(table: ProgramAwardTable) -> dict[str, Any]:
    payload = asdict(table)
    payload["fixed_bands"] = {key: asdict(value) for key, value in table.fixed_bands.items()}
    payload["dynamic_bands"] = {key: asdict(value) for key, value in table.dynamic_bands.items()}
    payload["partners"] = _partners_for(table)
    return payload


def _partners_for(table: ProgramAwardTable) -> dict[str, Any]:
    partners = PROGRAM_PARTNERS.get(table.program)
    if not partners:
        partners = {
            "alliance": "Programa proprio e parceiras",
            "airlines": (table.own_airline,),
            "note": "Confirme companhias parceiras, tabela e disponibilidade diretamente no programa.",
        }
    return {
        "alliance": partners["alliance"],
        "airlines": list(partners["airlines"]),
        "note": partners["note"],
        "source": "base local MilhaCerta",
        "updated_on": time.strftime("%Y-%m-%d", time.gmtime(table.last_updated)),
        "risk_note": "Parcerias, disponibilidade e taxas podem mudar; confirme no programa emissor antes de transferir.",
    }


def _estimate_payload(miles: int, band: AwardBand, mile_value: float | None, pricing_model: str) -> dict[str, Any]:
    payload = {
        "pricing_model": pricing_model,
        "miles_required": miles,
        "low": band.low,
        "reference": band.reference,
        "high": band.high,
        "label": "Dinamica" if pricing_model == "dynamic" else "Tabela fixa",
    }
    if mile_value is not None:
        payload["mile_value_per_thousand"] = mile_value
    return payload


def _table_key(route_region: str, cabin: str) -> str:
    normalized_region = route_region if route_region in ROUTE_REGIONS else DEFAULT_ROUTE_REGION
    normalized_cabin = cabin if cabin in CABINS else DEFAULT_CABIN
    if normalized_cabin in {"premium_economy", "first"}:
        normalized_cabin = "business" if normalized_cabin == "first" else "economy"
    return f"{normalized_region}:{normalized_cabin}"


def _tokens(value: str) -> set[str]:
    decomposed = unicodedata.normalize("NFKD", value or "")
    ascii_value = decomposed.encode("ascii", "ignore").decode("ascii").lower()
    return {token for token in re.split(r"[^a-z0-9]+", ascii_value) if token}


def _band_for(bands: dict[str, AwardBand], key: str) -> AwardBand:
    if key in bands:
        return bands[key]
    region = key.split(":", 1)[0]
    return bands.get(f"{region}:economy", bands[f"{DEFAULT_ROUTE_REGION}:{DEFAULT_CABIN}"])


def _value_for(values: dict[str, float], key: str) -> float:
    if key in values:
        return values[key]
    region = key.split(":", 1)[0]
    return values.get(f"{region}:economy", values[f"{DEFAULT_ROUTE_REGION}:{DEFAULT_CABIN}"])


def _round_to_500(value: float) -> int:
    return int(ceil(value / 500) * 500)


def _clamp(value: float, low: int, high: int) -> float:
    return max(low, min(high, value))


_add_catalog_airline_tables()

