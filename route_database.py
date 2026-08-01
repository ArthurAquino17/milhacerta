"""Base de dados de rotas por companhia e comparativo de preco.

Este modulo cria e mantem um arquivo de base de dados (``route_database.json``)
que associa cada rota (origem -> destino) as companhias que a operam, aos
programas de fidelidade de cada uma e ao menor preco encontrado.

A descoberta de quais companhias operam cada rota usa duas fontes:
1. A base de conhecimento do MilhaCerta (``assisted_search.route_airlines_for``
   + ``airline_data``), que ja prioriza operadoras por regiao.
2. Opcionalmente, a web: para cada operadora, faz uma pesquisa no Google Voos
   (via ``web_scraping``) e extrai o melhor preco em dinheiro, alimentando o
   comparativo de "qual e a mais barata".

Tudo e persistido para que o comparativo fique disponivel offline e evolua a
cada nova pesquisa real.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from platform_paths import data_dir


_LOCK = Lock()

# Rotas brasileiras comuns usadas para semear a base de dados.
SEED_ROUTES = [
    ("GRU", "GIG"),
    ("GRU", "BSB"),
    ("GRU", "REC"),
    ("GRU", "SSA"),
    ("CGH", "GIG"),
    ("GRU", "EZE"),
    ("GRU", "SCL"),
    ("GRU", "LIM"),
    ("GRU", "MIA"),
    ("GRU", "JFK"),
    ("GRU", "LIS"),
    ("GRU", "MAD"),
    ("GRU", "CDG"),
    ("BSB", "GIG"),
    ("REC", "GIG"),
]


# ---------------------------------------------------------------------------
# Persistencia
# ---------------------------------------------------------------------------

def route_database_path() -> Path:
    return data_dir() / "route_database.json"


def _read_all() -> dict[str, dict]:
    path = route_database_path()
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_all(data: dict[str, dict]) -> None:
    path = route_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def _route_key(origin: str, destination: str) -> str:
    return f"{origin.strip().upper()}-{destination.strip().upper()}"


# ---------------------------------------------------------------------------
# Descoberta de companhias por rota
# ---------------------------------------------------------------------------

def _norm(value: str) -> str:
    import unicodedata
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold().strip()


def _discover_operators_web(origin: str, destination: str) -> list[dict[str, Any]]:
    """Descobre operadoras priorizando a web (Google Voos / pagina de busca).

    Faz o scraping da busca pela rota e procura, no texto da pagina, os nomes
    das companhias conhecidas (de ``airline_data``). Retorna a lista de
    operadoras encontradas na web (vazia se a web nao responder).
    """
    try:
        from web_scraping import scrape_public_page
        from airline_data import load_airlines
    except Exception:
        return []

    try:
        data = scrape_public_page(
            url="",
            kind="flight",
            origin=origin,
            destination=destination,
        )
    except Exception:
        return []

    text_blob = " ".join(item.get("summary", "") for item in data.get("items", []))
    text_blob = f"{data.get('source_title', '')} {text_blob}".lower()

    found: list[dict[str, Any]] = []
    seen: set[str] = set()
    for airline in load_airlines():
        name = airline.get("name", "")
        if not name:
            continue
        norm = _norm(name)
        if not norm or norm not in text_blob:
            continue
        aid = airline.get("id") or norm
        if aid in seen:
            continue
        seen.add(aid)
        program_names = airline.get("programs", [])
        found.append({
            "airline": name,
            "iata": airline.get("iata", ""),
            "icao": airline.get("icao", ""),
            "country": airline.get("country", ""),
            "program_ids": [
                p.get("id") for p in program_names if isinstance(p, dict) and p.get("id")
            ],
            "program_names": [
                p.get("name") for p in program_names if isinstance(p, dict) and p.get("name")
            ],
            "reason": f"Companhia encontrada na web para a rota {origin.upper()}-{destination.upper()}.",
            "cheapest_cash_price": None,
            "cheapest_found_on": None,
            "source": "web",
        })
    return found


def discover_operators(origin: str, destination: str, use_web: bool = True) -> list[dict[str, Any]]:
    """Descobre quais companhias operam a rota.

    A web e a fonte prioritaria: se ``use_web`` for verdadeiro, as operadoras
    encontradas na web aparecem primeiro; a base de conhecimento do MilhaCerta
    e usada como complemento (operadoras nao detectadas na web).
    """
    from assisted_search import route_airlines_for

    web_ops = _discover_operators_web(origin, destination) if use_web else []
    web_keys = {
        (o.get("iata") or _norm(o.get("airline", ""))) for o in web_ops
    }

    kb_ops: list[dict[str, Any]] = []
    for airline in route_airlines_for(origin, destination, limit=12).get("airlines", []):
        key = (airline.get("iata") or _norm(airline.get("name", "")))
        if key in web_keys:
            continue
        program_names = airline.get("programs", [])
        kb_ops.append({
            "airline": airline.get("name", ""),
            "iata": airline.get("iata", ""),
            "icao": airline.get("icao", ""),
            "country": airline.get("country", ""),
            "program_ids": [
                p.get("id") for p in program_names if isinstance(p, dict) and p.get("id")
            ],
            "program_names": [
                p.get("name") for p in program_names if isinstance(p, dict) and p.get("name")
            ],
            "reason": airline.get("reason", ""),
            "cheapest_cash_price": None,
            "cheapest_found_on": None,
            "source": "knowledge_base",
        })
    return web_ops + kb_ops


# ---------------------------------------------------------------------------
# Mapa de rotas por companhia (estilo FlightConnections)
# ---------------------------------------------------------------------------

def build_airline_route_map(
    airline_name: str = "",
    iata: str = "",
    via_web: bool = True,
    limit: int = 60,
) -> dict[str, Any]:
    """Constroi o mapa de rotas de uma companhia (nós + arestas).

    Combina a base de conhecimento (aeroportos e companhias do MilhaCerta) com
    a web (FlightConnections, quando ``via_web`` e True e a fonte responde).
    Retorna nos (aeroportos) e arestas (rotas diretas) operadas pela companhia.
    """
    from airline_data import load_airlines
    from airport_data import search_airports

    airline = None
    norm_name = _norm(airline_name or "")
    for candidate in load_airlines():
        if iata and candidate.get("iata", "").upper() == iata.upper():
            airline = candidate
            break
        if norm_name and _norm(candidate.get("name", "")) == norm_name:
            airline = candidate
            break
    if not airline and norm_name:
        # Fallback: correspondecia exata por token inicial (ex.: "GOL" -> "GOL Transportes").
        for candidate in load_airlines():
            cand_norm = _norm(candidate.get("name", ""))
            if cand_norm.startswith(norm_name + " ") or cand_norm == norm_name:
                airline = candidate
                break

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    seen_node: set[str] = set()
    seen_edge: set[tuple[str, str]] = set()

    def add_node(code: str, city: str = "", country: str = "") -> None:
        if not code or code in seen_node:
            return
        seen_node.add(code)
        nodes.append({"code": code, "city": city, "country": country})

    def add_edge(origin: str, destination: str) -> None:
        if not origin or not destination or origin == destination:
            return
        key = (origin, destination)
        if key in seen_edge:
            return
        seen_edge.add(key)
        edges.append({"from": origin, "to": destination})

    # 1) Base de conhecimento: rotas comuns a partir dos hubs da companhia.
    if airline:
        # Usa os aeroportos brasileiros/comuns como destinos potenciais.
        hubs = _airline_hubs(airline)
        for hub in hubs:
            add_node(hub["code"], hub.get("city", ""), hub.get("country", ""))
        dests = _common_destinations()
        for dest in dests:
            add_node(dest["code"], dest.get("city", ""), dest.get("country", ""))
            for hub in hubs:
                # Assume rota direta do hub para destinos da mesma regiao.
                add_edge(hub["code"], dest["code"])

    # 2) Web (FlightConnections) quando disponivel.
    if via_web:
        web_edges = _fetch_route_map_web(airline_name or (airline or {}).get("name", ""), iata)
        for edge in web_edges:
            add_node(edge["from"])
            add_node(edge["to"])
            add_edge(edge["from"], edge["to"])

    nodes.sort(key=lambda n: n["code"])
    edges.sort(key=lambda e: (e["from"], e["to"]))

    return {
        "airline": (airline or {}).get("name", airline_name or iata),
        "iata": (airline or {}).get("iata", iata),
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes[:limit],
        "edges": edges[:limit * 3],
        "source": "knowledge_base" if not via_web or not web_edges else "web",
    }


def _airline_hubs(airline: dict[str, Any]) -> list[dict[str, str]]:
    """Retorna aeroportos bases provaveis da companhia (heuristica simples)."""
    from airport_data import search_airports

    country = (airline.get("country") or "").strip()
    iso = _country_to_iso(country)
    if iso:
        result = search_airports("", country=iso, limit=6)
        hubs = [
            {"code": a.get("iata", ""), "city": a.get("city", ""), "country": a.get("country", "")}
            for a in result.get("airports", [])
            if a.get("iata")
        ]
        if hubs:
            return hubs
    # Fallback: grandes hubs brasileiros (companhias sem pais mapeado ou sem
    # aeroportos no dataset do pais de origem).
    return [
        {"code": "GRU", "city": "Sao Paulo", "country": "BR"},
        {"code": "GIG", "city": "Rio de Janeiro", "country": "BR"},
        {"code": "BSB", "city": "Brasilia", "country": "BR"},
    ]


def _country_to_iso(country: str) -> str | None:
    """Converte nome de pais (PT/EN) para ISO-2 usado em airport_data."""
    mapping = {
        "brasil": "BR", "brazil": "BR",
        "estados unidos": "US", "united states": "US", "usa": "US",
        "portugal": "PT",
        "espanha": "ES", "spain": "ES",
        "franca": "FR", "france": "FR",
        "paises baixos": "NL", "netherlands": "NL",
        "alemanha": "DE", "germany": "DE",
        "reino unido": "GB", "united kingdom": "GB", "uk": "GB",
        "catar": "QA", "qatar": "QA",
        "emirados arabes unidos": "AE", "united arab emirates": "AE",
        "turquia": "TR", "turkey": "TR",
        "chile": "CL", "argentina": "AR", "colombia": "CO", "peru": "PE",
        "italia": "IT", "italy": "IT",
    }
    return mapping.get(country.strip().lower())


def _common_destinations() -> list[dict[str, str]]:
    """Destinos comuns usados para montar o grafo inicial de rotas."""
    return [
        {"code": "BSB", "city": "Brasilia", "country": "BR"},
        {"code": "REC", "city": "Recife", "country": "BR"},
        {"code": "SSA", "city": "Salvador", "country": "BR"},
        {"code": "CNF", "city": "Belo Horizonte", "country": "BR"},
        {"code": "POA", "city": "Porto Alegre", "country": "BR"},
        {"code": "CWB", "city": "Curitiba", "country": "BR"},
        {"code": "EZE", "city": "Buenos Aires", "country": "AR"},
        {"code": "SCL", "city": "Santiago", "country": "CL"},
        {"code": "LIM", "city": "Lima", "country": "PE"},
        {"code": "BOG", "city": "Bogota", "country": "CO"},
        {"code": "MIA", "city": "Miami", "country": "US"},
        {"code": "JFK", "city": "Nova York", "country": "US"},
        {"code": "LIS", "city": "Lisboa", "country": "PT"},
        {"code": "MAD", "city": "Madri", "country": "ES"},
        {"code": "CDG", "city": "Paris", "country": "FR"},
        {"code": "FCO", "city": "Roma", "country": "IT"},
    ]


def _fetch_route_map_web(airline_name: str, iata: str) -> list[dict[str, str]]:
    """Tenta obter rotas diretas da companhia via FlightConnections (web).

    Procura codigos IATA (3 letras) no texto da pagina do FlightConnections e
    monta arestas a partir do hub principal da companhia. Retorna lista de
    {'from', 'to'}. Falhas retornam lista vazia (web opcional).
    """
    if not airline_name and not iata:
        return []
    try:
        from web_scraping import scrape_public_page
        from urllib.parse import quote_plus
    except Exception:
        return []
    query = quote_plus(f"FlightConnections {airline_name or iata} routes")
    try:
        data = scrape_public_page(url=f"https://www.google.com/search?q={query}", kind="flight")
    except Exception:
        return []
    import re
    iata_pattern = re.compile(r"\b([A-Z]{3})\b")
    # Tenta detectar o hub principal: primeiro codigo de 3 letras encontrado.
    text_blob = " ".join(item.get("summary", "") for item in data.get("items", []))
    codes = [m.group(1) for m in iata_pattern.finditer(text_blob) if m.group(1).isalpha()]
    codes = [c for c in codes if c not in {"THE", "AND", "FOR", "VOO", "VOS"}]
    if not codes:
        return []
    hub = codes[0]
    edges = [{"from": hub, "to": c} for c in codes[1:] if c != hub]
    return edges[:40]


# ---------------------------------------------------------------------------
# Pesquisa web (preco por companhia)
# ---------------------------------------------------------------------------

def _fetch_web_price(origin: str, destination: str, departure_date: str, source_id: str) -> float | None:
    """Tenta obter o melhor preco em dinheiro para uma companhia via web.

    Retorna o menor preco encontrado ou ``None`` se a web nao responder
    (bloqueio, offline, sem valor extraido). Falhas nao interrompem o fluxo.
    """
    try:
        from web_scraping import scrape_public_page
    except Exception:
        return None
    try:
        data = scrape_public_page(
            url="",
            kind="flight",
            origin=origin,
            destination=destination,
            departure_date=departure_date,
            source_id=source_id,
        )
        prices = [item.get("cash_price") for item in data.get("items", []) if item.get("cash_price")]
        return min(prices) if prices else None
    except Exception:
        return None


def research_route(
    origin: str,
    destination: str,
    departure_date: str = "",
    fetch_web: bool = True,
) -> dict[str, Any]:
    """Pesquisa na web quais companhias operam a rota e qual e a mais barata.

    Usa a web como fonte prioritaria para descobrir as operadoras e, se
    ``fetch_web`` for verdadeiro, tambem busca o menor preco de cada uma na
    web. Armazena o resultado na base de dados e retorna o comparativo.
    """
    key = _route_key(origin, destination)
    operators = discover_operators(origin, destination, use_web=fetch_web)
    observed = departure_date or date.today().isoformat()

    for op in operators:
        price = None
        if fetch_web:
            source_id = f"airline_{op['iata'].lower()}" if op.get("iata") else ""
            price = _fetch_web_price(origin, destination, observed, source_id) if source_id else None
        if price and price > 0:
            op["cheapest_cash_price"] = round(price, 2)
            op["cheapest_found_on"] = observed
            op["source"] = "web"

    # Persiste/atualiza a base de dados.
    db = _read_all()
    db[key] = {
        "origin": origin.strip().upper(),
        "destination": destination.strip().upper(),
        "updated_at": datetime.now().isoformat(),
        "departure_date": observed,
        "operators": operators,
    }
    _write_all(db)

    comparison = compare_operators(operators)
    return {
        "route": key,
        "departure_date": observed,
        "operators": operators,
        "comparison": comparison,
    }


def compare_operators(operators: list[dict[str, Any]]) -> dict[str, Any]:
    """Compara operadoras pela mais barata.

    Retorna o ranking por preco (as sem preco ficam por ultimo) e a companhia
    mais barata encontrada.
    """
    priced = [o for o in operators if o.get("cheapest_cash_price")]
    unpriced = [o for o in operators if not o.get("cheapest_cash_price")]
    priced.sort(key=lambda o: o["cheapest_cash_price"])

    for idx, op in enumerate(priced, start=1):
        op["price_rank"] = idx
    for op in unpriced:
        op["price_rank"] = None

    cheapest = priced[0] if priced else None
    return {
        "cheapest_airline": cheapest.get("airline") if cheapest else None,
        "cheapest_price": cheapest.get("cheapest_cash_price") if cheapest else None,
        "cheapest_program": cheapest.get("program_names", []) if cheapest else [],
        "priced_count": len(priced),
        "unpriced_count": len(unpriced),
        "ranking": [
            {
                "airline": o["airline"],
                "iata": o.get("iata"),
                "price": o.get("cheapest_cash_price"),
                "programs": o.get("program_names", []),
                "source": o.get("source"),
            }
            for o in priced
        ],
    }


# ---------------------------------------------------------------------------
# Consulta da base de dados
# ---------------------------------------------------------------------------

def get_route(origin: str, destination: str) -> dict | None:
    return _read_all().get(_route_key(origin, destination))


def list_routes() -> list[dict]:
    db = _read_all()
    out: list[dict] = []
    for key, entry in db.items():
        operators = entry.get("operators", [])
        cheapest = min(
            (o["cheapest_cash_price"] for o in operators if o.get("cheapest_cash_price")),
            default=None,
        )
        out.append({
            "route": key,
            "origin": entry.get("origin"),
            "destination": entry.get("destination"),
            "updated_at": entry.get("updated_at"),
            "operator_count": len(operators),
            "cheapest_price": cheapest,
            "cheapest_airline": next(
                (o["airline"] for o in operators if o.get("cheapest_cash_price") == cheapest),
                None,
            ) if cheapest is not None else None,
        })
    out.sort(key=lambda r: r["route"])
    return out


def build_route_database(fetch_web: bool = False) -> dict[str, Any]:
    """Semeia a base de dados com rotas comuns e suas operadoras.

    Se ``fetch_web`` for verdadeiro, tambem pesquisa precos na web para cada
    rota (pode ser lento e depender de acesso a internet).
    """
    built = 0
    for origin, destination in SEED_ROUTES:
        research_route(origin, destination, fetch_web=fetch_web)
        built += 1
    return {
        "built": built,
        "routes": list_routes(),
    }


def ensure_seeded(fetch_web: bool = False) -> None:
    db = _read_all()
    if not db:
        build_route_database(fetch_web=fetch_web)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def interactive_cli() -> None:
    ensure_seeded()
    print("\nMilhaCerta - Base de rotas por companhia\n")
    for route in list_routes():
        print(f"{route['route']}: {route['operator_count']} operadoras; mais barata: "
              f"{route['cheapest_airline']} ({route['cheapest_price']})" if route['cheapest_price']
              else f"{route['route']}: {route['operator_count']} operadoras (sem preco web)")


if __name__ == "__main__":
    interactive_cli()