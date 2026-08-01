from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import quote_plus
import unicodedata
import pandas as pd


# =============================================================================
# Estruturas de dados usando DataFrame onde apropriado
# =============================================================================

@dataclass(frozen=True)
class SourceCapability:
    automation_level: str
    result_reading: str
    reliability: str
    role: str = "Fonte externa"
    warning: str = "Confirme o resultado antes de decidir."


@dataclass(frozen=True)
class RouteProfile:
    origin: str
    destination: str
    origin_region: str
    destination_region: str
    route_type: str


# Dados de regioes como DataFrame para facil consulta e manipulacao
REGION_CODES_DATA = {
    "brazil": {"GRU", "CGH", "VCP", "GIG", "SDU", "REC", "SSA", "FOR", "BSB", "CNF", "POA", "CWB", "FLN", "BEL", "MAO", "NAT", "MCZ", "AJU", "VIX", "GYN"},
    "europe": {"EUR", "LIS", "OPO", "MAD", "BCN", "CDG", "ORY", "AMS", "FCO", "MXP", "LIN", "VCE", "LHR", "LGW", "FRA", "MUC", "ZRH"},
    "north_america": {"MIA", "MCO", "JFK", "EWR", "BOS", "ATL", "IAH", "DFW", "ORD", "LAX", "SFO", "YYZ", "YUL", "UAH", "AAH"},
    "south_america": {"SAM", "EZE", "AEP", "SCL", "LIM", "BOG", "MVD", "ASU", "UIO", "GYE", "CCS", "CLO"},
    "middle_east": {"DOH", "DXB", "AUH", "IST", "TLV"},
    "asia": {"HND", "NRT", "ICN", "SIN", "BKK", "HKG", "PVG", "PEK", "TPE", "KUL", "ASA"},
}

# Converte para DataFrame para operacoes de consulta eficientes
REGION_CODES_DF = pd.DataFrame([
    (region, code) 
    for region, codes in REGION_CODES_DATA.items() 
    for code in codes
], columns=['region', 'airport_code'])

CITY_ALIASES = {
    "SAO PAULO": "GRU",
    "RIO DE JANEIRO": "GIG",
    "RECIFE": "REC",
    "SALVADOR": "SSA",
    "FORTALEZA": "FOR",
    "BRASILIA": "BSB",
    "BELO HORIZONTE": "CNF",
    "LISBOA": "LIS",
    "LISBON": "LIS",
    "MADRI": "MAD",
    "MADRID": "MAD",
    "PARIS": "CDG",
    "AMSTERDAM": "AMS",
    "ROMA": "FCO",
    "ROME": "FCO",
    "MILAO": "MXP",
    "LONDRES": "LHR",
    "LONDON": "LHR",
    "MIAMI": "MIA",
    "NOVA YORK": "JFK",
    "NEW YORK": "JFK",
    "ORLANDO": "MCO",
    "BUENOS AIRES": "EZE",
    "SANTIAGO": "SCL",
    "LIMA": "LIM",
    "BOGOTA": "BOG",
    "DOHA": "DOH",
    "DUBAI": "DXB",
    "ISTAMBUL": "IST",
    "TOKYO": "HND",
    "TOQUIO": "HND",
    "SEOUL": "ICN",
    "SINGAPURA": "SIN",
    "SINGAPORE": "SIN",
}

DEFAULT_CAPABILITY = SourceCapability("link_preenchido", "manual", "media")
AWARD_FALLBACK_CAPABILITY = SourceCapability("bot_assistido", "manual", "media", "Award direto")

SOURCE_CAPABILITIES: dict[str, SourceCapability] = {
    "google_flights": SourceCapability(
        automation_level="link_preenchido",
        result_reading="parcial",
        reliability="alta",
        role="Dinheiro",
        warning="Use como referencia e confirme preco final, bagagem e regras no site da companhia.",
    ),
    "ita_matrix": SourceCapability(
        automation_level="link_preenchido",
        result_reading="parcial",
        reliability="alta",
        role="Dinheiro tecnico",
        warning="Bom para validar tarifa e rota; normalmente nao compra passagem.",
    ),
    "programs_direct": SourceCapability(
        automation_level="bot_assistido",
        result_reading="manual",
        reliability="media",
        role="Award direto",
        warning="Sites de programas podem exigir login, CAPTCHA ou calendario visual.",
    ),
    "google_hotels": SourceCapability(
        automation_level="link_preenchido",
        result_reading="parcial",
        reliability="media",
        role="Hotel",
        warning="Confirme impostos, taxas e politica de cancelamento.",
    ),
    "trivago": SourceCapability(
        automation_level="link_preenchido",
        result_reading="manual",
        reliability="media",
        role="Hotel",
        warning="Compare o preco final depois do redirecionamento.",
    ),
    "kayak_hotels": SourceCapability(
        automation_level="link_preenchido",
        result_reading="manual",
        reliability="media",
        role="Hotel",
        warning="Compare taxas e politica de pagamento.",
    ),
    "program_smiles": SourceCapability("conector_progressivo", "parcial", "media", "Award direto"),
    "program_latam_pass": SourceCapability("conector_progressivo", "parcial", "media", "Award direto"),
    "program_azul_fidelidade": SourceCapability("conector_progressivo", "parcial", "media", "Award direto"),
    "airline_gol": SourceCapability("conector_progressivo", "parcial", "media", "Companhia direta"),
    "airline_latam": SourceCapability("conector_progressivo", "parcial", "media", "Companhia direta"),
    "airline_azul": SourceCapability("conector_progressivo", "parcial", "media", "Companhia direta"),
}

# Converte capacidades de fontes para DataFrame para analises estatisticas
SOURCE_CAPABILITIES_DF = pd.DataFrame([
    {
        'source_id': source_id,
        'automation_level': cap.automation_level,
        'result_reading': cap.result_reading,
        'reliability': cap.reliability,
        'role': cap.role,
        'warning': cap.warning
    }
    for source_id, cap in SOURCE_CAPABILITIES.items()
])

BOT_STATUS_SOURCES = (
    ("google_flights", "Google Voos"),
    ("ita_matrix", "ITA Matrix"),
    ("program_smiles", "Smiles"),
    ("program_latam_pass", "LATAM Pass"),
    ("program_azul_fidelidade", "Azul Fidelidade"),
    ("airline_gol", "GOL"),
    ("airline_latam", "LATAM"),
    ("airline_azul", "Azul"),
)

STRATEGY_TITLES = {
    "flight": "Dinheiro confiavel",
    "award": "Award direto",
    "default": "Pesquisa assistida",
}

STRATEGY_LEVELS = {
    "flight": [
        {"level": 1, "name": "Links preenchidos", "sources": ["Google Voos", "ITA Matrix"]},
        {"level": 2, "name": "Bot assistido", "sources": ["Navegador abre as fontes e tenta ler valores"]},
        {"level": 3, "name": "Motor de decisao", "sources": ["Valor extraido ou confirmado manualmente"]},
    ],
    "award": [
        {"level": 1, "name": "Seats.aero e links diretos", "sources": ["Presets e programa emissor"]},
        {"level": 2, "name": "Conectores progressivos", "sources": ["Programas e companhias mapeadas"]},
        {"level": 3, "name": "Confirmacao oficial", "sources": ["Milhas, taxas e assentos no emissor"]},
    ],
    "default": [
        {"level": 1, "name": "Links preenchidos", "sources": []},
        {"level": 2, "name": "Confirmacao manual", "sources": ["Preco final, impostos e politica"]},
        {"level": 3, "name": "Motor de decisao", "sources": ["Valor informado pelo usuario"]},
    ],
}

# Dados de prioridade por regiao como DataFrame
REGION_PRIORITIES_DATA = {
    "domestic_brazil": ["Google Voos", "ITA Matrix", "GOL", "LATAM", "Azul", "Smiles", "LATAM Pass", "Azul Fidelidade"],
    "europe": ["ITA Matrix", "Google Voos", "TAP Miles&Go", "Flying Blue", "Avios", "LATAM Pass", "Smiles"],
    "north_america": ["Google Voos", "ITA Matrix", "American", "United", "Delta", "LATAM", "Smiles"],
    "south_america": ["Google Voos", "ITA Matrix", "LATAM", "GOL", "Avianca", "Copa", "Smiles", "LATAM Pass"],
    "middle_east": ["ITA Matrix", "Google Voos", "Qatar Airways", "Emirates", "Etihad Guest", "Avios"],
    "asia": ["ITA Matrix", "Google Voos", "Qatar Airways", "Emirates", "Aeroplan", "MileagePlus"],
    "default": ["Google Voos", "ITA Matrix", "site oficial da companhia", "programa emissor oficial"],
}

# Converte para DataFrame
REGION_PRIORITIES_DF = pd.DataFrame([
    {'region_type': region, 'priority': priority, 'order': idx}
    for region, priorities in REGION_PRIORITIES_DATA.items()
    for idx, priority in enumerate(priorities, 1)
])

ROUTE_AIRLINE_HINTS = {
    "domestic_brazil": ["GOL", "LATAM", "Azul", "Avianca"],
    "south_america": ["LATAM", "GOL", "Azul", "Avianca", "Copa Airlines", "Aerolineas Argentinas"],
    "north_america": ["American Airlines", "Delta Air Lines", "United Airlines", "Air Canada", "AeroMexico", "Alaska Airlines"],
    "europe": ["TAP Air Portugal", "Air France", "KLM", "Iberia", "British Airways", "Lufthansa", "Swiss", "ITA Airways", "Turkish Airlines"],
    "middle_east": ["Qatar Airways", "Emirates", "Etihad Airways", "Turkish Airlines", "Saudia"],
    "asia": ["Singapore Airlines", "All Nippon Airways", "Japan Airlines", "Korean Air", "Cathay Pacific", "EVA Air", "Thai Airways"],
    "default": ["GOL", "LATAM", "Azul", "TAP Air Portugal", "American Airlines", "Delta Air Lines", "United Airlines", "Air France", "KLM", "Iberia"],
}

DIRECT_SEARCH_SOURCES = {
    "Google Voos": {
        "id": "google_flights",
        "name": "Google Voos",
        "url": "https://www.google.com/travel/flights",
        "best_for": "Calendario de precos, datas flexiveis e acompanhamento.",
    },
    "ITA Matrix": {
        "id": "ita_matrix",
        "name": "ITA Matrix",
        "url": "https://matrix.itasoftware.com/",
        "best_for": "Pesquisa tecnica de tarifas, disponibilidade, rotas e regras para validar o preco em dinheiro.",
    },
    "GOL": {
        "id": "airline_gol",
        "name": "GOL",
        "url": "https://www.voegol.com.br/",
        "best_for": "Preco direto da companhia, regras de bagagem e tarifas nacionais.",
    },
    "LATAM": {
        "id": "airline_latam",
        "name": "LATAM",
        "url": "https://www.latamairlines.com/br/pt",
        "best_for": "Preco direto LATAM, familias tarifarias e combinacao dinheiro/pontos.",
    },
    "Azul": {
        "id": "airline_azul",
        "name": "Azul",
        "url": "https://www.voeazul.com.br/br/pt/home",
        "best_for": "Preco direto Azul, tarifas nacionais e rotas via VCP.",
    },
    "Smiles": {
        "id": "program_smiles",
        "name": "Smiles",
        "url": "https://www.smiles.com.br/home",
        "best_for": "Comparar dinheiro, milhas e opcoes GOL/Parceiras quando disponiveis.",
    },
    "LATAM Pass": {
        "id": "program_latam_pass",
        "name": "LATAM Pass",
        "url": "https://www.latamairlines.com/br/pt",
        "best_for": "Comparar tarifa em dinheiro e alternativas LATAM Pass.",
    },
    "Azul Fidelidade": {
        "id": "program_azul_fidelidade",
        "name": "Azul Fidelidade",
        "url": "https://www.voeazul.com.br/br/pt/home",
        "best_for": "Comparar dinheiro e pontos Azul Fidelidade.",
    },
    "TAP Miles&Go": {
        "id": "program_tap_miles_go",
        "name": "TAP Miles&Go",
        "url": "https://www.flytap.com/pt-br/miles-and-go",
        "best_for": "Rotas Brasil-Europa e validacao TAP.",
    },
    "Flying Blue": {
        "id": "program_flying_blue",
        "name": "Flying Blue",
        "url": "https://www.flyingblue.com/",
        "best_for": "Rotas Air France/KLM e disponibilidade SkyTeam.",
    },
    "Avios": {
        "id": "program_executive_club",
        "name": "Avios",
        "url": "https://www.britishairways.com/travel/redeem/execclub/_gf/en_gb",
        "best_for": "Oneworld e emissoes com Avios.",
    },
    "American": {
        "id": "airline_american_airlines",
        "name": "American Airlines",
        "url": "https://www.aa.com/",
        "best_for": "Preco direto e rotas Oneworld para os EUA.",
    },
    "United": {
        "id": "airline_united_airlines",
        "name": "United Airlines",
        "url": "https://www.united.com/",
        "best_for": "Preco direto e rotas Star Alliance para os EUA.",
    },
    "Delta": {
        "id": "airline_delta_air_lines",
        "name": "Delta Air Lines",
        "url": "https://www.delta.com/",
        "best_for": "Preco direto e rotas SkyTeam para os EUA.",
    },
    "Qatar Airways": {
        "id": "airline_qatar_airways",
        "name": "Qatar Airways",
        "url": "https://www.qatarairways.com/",
        "best_for": "Rotas via Doha e conexoes para Oriente Medio/Asia.",
    },
    "Emirates": {
        "id": "airline_emirates",
        "name": "Emirates",
        "url": "https://www.emirates.com/br/portuguese/",
        "best_for": "Rotas via Dubai e conexoes para Oriente Medio/Asia.",
    },
    "Aeroplan": {
        "id": "program_aeroplan",
        "name": "Aeroplan",
        "url": "https://www.aircanada.com/aeroplan",
        "best_for": "Star Alliance e rotas internacionais para comparar award.",
    },
    "MileagePlus": {
        "id": "program_mileageplus",
        "name": "MileagePlus",
        "url": "https://www.united.com/en/us/fly/mileageplus/awards.html",
        "best_for": "Star Alliance e validacao em United MileagePlus.",
    },
}


def source_capability(source_id: str) -> SourceCapability:
    capability = SOURCE_CAPABILITIES.get(source_id)
    if capability:
        return capability
    if source_id.startswith("program_"):
        return AWARD_FALLBACK_CAPABILITY
    if source_id.startswith("airline_"):
        return SourceCapability("conector_progressivo", "parcial", "media", "Companhia direta")
    return DEFAULT_CAPABILITY


def capability_payload(source_id: str) -> dict[str, str]:
    return asdict(source_capability(source_id))


def enrich_source(source: dict[str, str]) -> dict[str, str]:
    capability = capability_payload(source["id"])
    capability["reads_result"] = capability["result_reading"]
    return {**source, **capability}


def bot_source_matrix() -> list[dict[str, str]]:
    return [
        {"id": source_id, "name": name, **capability_payload(source_id)}
        for source_id, name in BOT_STATUS_SOURCES
    ]


def search_strategy(kind: str, origin: str, destination: str, source_names: list[str] | None = None) -> dict[str, Any]:
    profile = route_profile(origin, destination)
    return {
        "title": STRATEGY_TITLES.get(kind, STRATEGY_TITLES["default"]),
        "levels": _strategy_levels(kind, source_names),
        "route_priority": route_priority(origin, destination, profile),
        "route_profile": asdict(profile),
    }


def flight_sources_for_route(origin: str, destination: str) -> list[dict[str, str]]:
    sources = []
    seen = set()
    for label in route_priority(origin, destination):
        source = DIRECT_SEARCH_SOURCES.get(label)
        if not source or source["id"] in seen:
            continue
        sources.append(dict(source))
        seen.add(source["id"])
    return sources


def airline_catalog_search_sources(
    origin: str,
    destination: str,
    departure_date: str = "",
    limit: int = 2000,
) -> list[dict[str, str]]:
    from airline_data import search_airlines

    route_rows = route_airlines_for(origin, destination, limit=min(max(limit, 1), 12)).get("airlines", [])
    airline_rows = search_airlines(active="active", limit=limit).get("airlines", [])
    sources: list[dict[str, str]] = []
    seen: set[str] = set()
    for airline in route_rows + airline_rows:
        source_id = _airline_source_id(airline)
        if source_id in seen:
            continue
        seen.add(source_id)
        search_text = " ".join(
            part
            for part in (
                airline.get("name", ""),
                "site oficial passagem",
                origin.strip(),
                destination.strip(),
                departure_date.strip(),
            )
            if part
        )
        sources.append({
            "id": source_id,
            "name": airline.get("name", ""),
            "url": f"https://www.google.com/search?q={quote_plus(search_text)}",
            "best_for": "Encontrar o site oficial da companhia quando nao ha conector direto mapeado.",
            "catalog_scope": "all_active_airlines",
            "iata": airline.get("iata", ""),
            "icao": airline.get("icao", ""),
            "country": airline.get("country", ""),
        })
    return sources


def _airline_source_id(airline: dict[str, Any]) -> str:
    raw = airline.get("iata") or airline.get("icao") or airline.get("id") or airline.get("name", "")
    normalized = _normalize_text(str(raw)).replace(" ", "_")
    token = "".join(character for character in normalized if character.isalnum() or character == "_")
    return f"airline_catalog_{token or 'unknown'}"


def _strategy_levels(kind: str, source_names: list[str] | None) -> list[dict[str, Any]]:
    key = kind if kind in STRATEGY_LEVELS else "default"
    levels = [dict(level) for level in STRATEGY_LEVELS[key]]
    if key == "default":
        levels[0]["sources"] = source_names or []
    return levels


def route_priority(origin: str, destination: str, profile: RouteProfile | None = None) -> list[str]:
    profile = profile or route_profile(origin, destination)
    key = profile.route_type if profile.route_type == "domestic_brazil" else profile.destination_region
    return REGION_PRIORITIES.get(key, REGION_PRIORITIES["default"])


def route_profile(origin: str, destination: str) -> RouteProfile:
    normalized_origin = _first_route_code(origin)
    normalized_destination = _first_route_code(destination)
    origin_region = _region_for_code(normalized_origin)
    destination_region = _region_for_code(normalized_destination)
    if origin_region == "brazil" and destination_region == "brazil":
        route_type = "domestic_brazil"
    elif origin_region == destination_region and origin_region != "unknown":
        route_type = f"intra_{origin_region}"
    elif origin_region == "unknown" and destination_region == "unknown":
        route_type = "unknown"
    else:
        route_type = "international"
    return RouteProfile(
        origin=normalized_origin,
        destination=normalized_destination,
        origin_region=origin_region,
        destination_region=destination_region,
        route_type=route_type,
    )


def route_airlines_for(origin: str, destination: str, limit: int = 12) -> dict[str, Any]:
    from airline_data import search_airlines

    profile = route_profile(origin, destination)
    hints = ROUTE_AIRLINE_HINTS.get(profile.route_type if profile.route_type == "domestic_brazil" else profile.destination_region, ROUTE_AIRLINE_HINTS["default"])
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for hint in hints:
        matches = search_airlines(hint, active="active", limit=10).get("airlines", [])
        if not matches:
            continue
        airline = next((item for item in matches if item["id"] not in seen), None)
        if not airline:
            continue
        seen.add(airline["id"])
        selected.append({
            "id": airline.get("id", ""),
            "name": airline.get("name", ""),
            "iata": airline.get("iata", ""),
            "icao": airline.get("icao", ""),
            "country": airline.get("country", ""),
            "active": airline.get("active", True),
            "programs": [program.get("name", "") for program in airline.get("programs", [])],
            "reason": f"Priorizada para a rota {profile.origin} -> {profile.destination} ({profile.route_type}).",
        })
        if len(selected) >= max(1, min(limit, 20)):
            break
    if not selected:
        fallback = search_airlines(active="active", limit=limit).get("airlines", [])[:limit]
        selected = [{
            "id": airline.get("id", ""),
            "name": airline.get("name", ""),
            "iata": airline.get("iata", ""),
            "icao": airline.get("icao", ""),
            "country": airline.get("country", ""),
            "active": airline.get("active", True),
            "programs": [program.get("name", "") for program in airline.get("programs", [])],
            "reason": f"Base ativa, sem prioridade mapeada para {profile.origin} -> {profile.destination}.",
        } for airline in fallback]
    return {
        "route_profile": asdict(profile),
        "route_priority": route_priority(origin, destination, profile),
        "count": len(selected),
        "airlines": selected,
    }


def _first_route_code(value: str) -> str:
    text = _normalize_text(value)
    for alias, code in CITY_ALIASES.items():
        if alias in text:
            return code
    tokens = ["".join(character for character in token if character.isalnum()) for token in text.split()]
    for token in tokens:
        if len(token) == 3 and token.isalpha():
            return token
    return tokens[0] if tokens else ""


def _normalize_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return " ".join(ascii_text.upper().replace("-", " ").replace(">", " ").replace("/", " ").split())


def _region_for_code(code: str) -> str:
    # Usa DataFrame para consulta eficiente
    match = REGION_CODES_DF[REGION_CODES_DF['airport_code'] == code]
    if not match.empty:
        return match.iloc[0]['region']
    return "unknown"


def extraction_metadata(
    source_id: str,
    status: str,
    extracted: dict[str, Any],
    connector_steps: list[dict[str, str]],
) -> dict[str, str]:
    capability = source_capability(source_id)
    has_value = bool(extracted.get("cash_price") or extracted.get("miles"))
    if status == "failed":
        extraction_status = "bloqueado"
        confidence = "bloqueada"
    elif has_value:
        extraction_status = "valor_lido"
        confidence = "alta" if capability.reliability == "alta" and status == "loaded" else "media"
    elif connector_steps:
        extraction_status = "preenchido_sem_valor"
        confidence = "precisa_confirmar" if any(step["status"] == "ok" for step in connector_steps) else "manual"
    else:
        extraction_status = "aberto_para_confirmar"
        confidence = "manual"
    return {
        "automation_level": capability.automation_level,
        "result_reading": capability.result_reading,
        "reliability": capability.reliability,
        "extraction_confidence": confidence,
        "extraction_status": extraction_status,
    }