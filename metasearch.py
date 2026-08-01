"""Modulo de meta-busca para configuracao de fontes e construção de URLs de pesquisa.

Este arquivo contém a funcionalidade original de metasearch.py,
agora organizado como modulo separado.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from typing import Any
from urllib.parse import quote_plus, urlencode

import pandas as pd
from assisted_search import (
    airline_catalog_search_sources, 
    enrich_source, 
    flight_sources_for_route, 
    search_strategy
)


# Fontes de busca padronizadas - agora como DataFrame para facil manipulacao
SOURCES_DATA = {
    "flight": [
        {"id": "google_flights", "name": "Google Voos", "url": "https://www.google.com/travel/flights", "best_for": "Calendario de precos, datas flexiveis e acompanhamento."},
        {"id": "ita_matrix", "name": "ITA Matrix", "url": "https://matrix.itasoftware.com/", "best_for": "Pesquisa tecnica de tarifas, disponibilidade, rotas e regras para validar o preco em dinheiro."},
    ],
    "hotel": [
        {"id": "google_hotels", "name": "Google Hoteis", "url": "https://www.google.com/travel/hotels", "best_for": "Mapa, datas e comparacao rapida por localizacao."},
        {"id": "trivago", "name": "trivago", "url": "https://www.trivago.com.br/", "best_for": "Comparacao de precos entre sites de hospedagem."},
        {"id": "kayak_hotels", "name": "KAYAK Hoteis", "url": "https://www.kayak.com.br/hotels", "best_for": "Filtros, mapa e comparacao de acomodacoes."},
    ],
    "car": [
        {"id": "localiza", "name": "Localiza", "url": "https://www.localiza.com/brasil/pt-br", "best_for": "Comparação direta de tarifas, proteções e disponibilidade."},
        {"id": "movida", "name": "Movida", "url": "https://www.movida.com.br/", "best_for": "Tarifas diretas, categorias e condições da locadora."},
        {"id": "unidas", "name": "Unidas", "url": "https://www.unidas.com.br/", "best_for": "Comparação direta de veículos e proteções."},
        {"id": "kayak_cars", "name": "KAYAK Carros", "url": "https://www.kayak.com.br/cars", "best_for": "Comparar locadoras, aeroportos e categorias."},
        {"id": "rentalcars", "name": "Rentalcars.com", "url": "https://www.rentalcars.com/", "best_for": "Comparação internacional de locadoras e políticas."},
    ],
    "award": [
        {"id": "programs_direct", "name": "Programas e companhias", "url": "#", "best_for": "Busca award direto no programa emissor e nas companhias parceiras mapeadas."},
    ],
}

# Converte para DataFrame para operacoes de consulta e filtragem eficientes
SOURCES_DF = pd.DataFrame([
    {
        'kind': kind,
        'source_id': source['id'],
        'source_name': source['name'],
        'url': source['url'],
        'best_for': source['best_for']
    }
    for kind, sources in SOURCES_DATA.items()
    for source in sources
])


SEATS_AERO_PRESETS = [
    {
        "id": "brasil-europa",
        "name": "Brasil -> Europa",
        "origin": "GRU",
        "destination": "EUR",
        "cabin": "business",
        "airlines": ["TAP Air Portugal", "LATAM", "Iberia", "Air France", "KLM", "ITA Airways"],
        "note": "Comece por GRU/GIG e destino EUR; depois refine por Lisboa, Madri, Paris, Amsterdam ou Roma.",
    },
    {
        "id": "brasil-eua",
        "name": "Brasil -> EUA",
        "origin": "GRU",
        "destination": "UAH",
        "cabin": "economy",
        "airlines": ["LATAM", "American Airlines", "Delta Air Lines", "United Airlines", "Azul"],
        "note": "Use UAH para grandes hubs dos EUA e refine por MIA, JFK, ATL, IAH ou ORD.",
    },
    {
        "id": "america-sul",
        "name": "America do Sul",
        "origin": "GRU",
        "destination": "SAM",
        "cabin": "economy",
        "airlines": ["LATAM", "GOL", "Azul", "Avianca", "Copa Airlines"],
        "note": "Bom para testar disponibilidade regional antes de comparar dinheiro.",
    },
    {
        "id": "avios-oneworld",
        "name": "Avios / Oneworld",
        "origin": "GRU",
        "destination": "EUR",
        "cabin": "business",
        "airlines": ["British Airways", "Iberia", "Qatar Airways", "Finnair", "LATAM"],
        "note": "Pesquise disponibilidade Oneworld e valide a emissao no programa Avios escolhido.",
    },
    {
        "id": "ita-italia",
        "name": "ITA / Italia",
        "origin": "GRU",
        "destination": "FCO",
        "cabin": "business",
        "airlines": ["ITA Airways", "Air France", "KLM", "Delta Air Lines"],
        "note": "Use FCO para Roma; teste tambem MXP/LIN para Milao e VCE para Veneza.",
    },
]


@dataclass(frozen=True)
class CashQuote:
    source_id: str
    price: float


@dataclass(frozen=True)
class MetaSearchInput:
    kind: str
    origin: str
    destination: str
    departure_date: str
    return_date: str = ""
    travelers: int = 1
    quotes: list[CashQuote] | None = None

    def __post_init__(self) -> None:
        _validate(self)


def build_search_plan(data: MetaSearchInput) -> dict[str, Any]:
    _validate(data)
    sources = _sources_for_search(data)
    valid_ids = {source["id"] for source in sources}
    quotes = [quote for quote in (data.quotes or []) if quote.source_id in valid_ids and quote.price > 0]
    quotes.sort(key=lambda quote: quote.price)

    best_quote = asdict(quotes[0]) if quotes else None
    spread = round(quotes[-1].price - quotes[0].price, 2) if len(quotes) > 1 else 0
    route = f"{data.origin} -> {data.destination}" if data.kind in {"flight", "award"} else data.destination
    date_text = data.departure_date
    if data.return_date:
        date_text += f" a {data.return_date}"

    checklist = [
        "Compare o preco final, nao apenas a primeira tarifa exibida.",
        "Abra a oferta e confirme disponibilidade antes de transferir pontos.",
        "Confira cancelamento, alteracao e forma de pagamento.",
    ]
    if data.kind in {"flight", "award"}:
        checklist.extend([
            "Padronize bagagem, assento, aeroportos e numero de conexoes.",
            "Depois da busca, confirme a disponibilidade no programa que fara a emissao.",
        ])
        if data.kind == "award":
            checklist.extend([
                "No Seats.aero, teste multiplos IATAs ou codigos multi-cidade para ampliar origem e destino.",
                "Filtre cabine, numero de assentos, companhia especifica e Date Range antes de criar alerta.",
                "Use Fare Class Viewer ou o programa emissor para validar classe tarifaria e taxas.",
            ])
    elif data.kind == "hotel":
        checklist.extend([
            "Padronize impostos, cafe da manha e politica de cancelamento.",
            "Confira o preco direto com o hotel antes de reservar.",
        ])
    else:
        checklist.extend([
            "Padronize categoria, proteção, franquia, quilometragem e politica de combustível.",
            "Confirme caução, taxas de aeroporto e devolução em outra cidade.",
        ])

    # Usa enrich_source que ja retorna dicionario enriquecido
    enriched_sources = [enrich_source(source) for source in sources]
    return {
        "kind": data.kind,
        "route": route,
        "date_text": date_text,
        "travelers": data.travelers,
        "search_text": f"{route} | {date_text} | {data.travelers} viajante(s)",
        "sources": enriched_sources,
        "search_urls": build_source_search_urls(data),
        "best_cash_quote": best_quote,
        "price_spread": spread,
        "strategy": search_strategy(data.kind, data.origin, data.destination, [source["name"] for source in sources]),
        "checklist": checklist,
    }


def build_unified_search_sources(
    data: MetaSearchInput,
    include_airlines: bool = False,
    airline_limit: int = 2000,
) -> list[dict[str, str]]:
    _validate(data)
    sources = [dict(source) for source in _sources_for_search(data)]
    if include_airlines and data.kind in {"flight", "award"}:
        seen = {source["id"] for source in sources}
        for source in airline_catalog_search_sources(data.origin, data.destination, data.departure_date, airline_limit):
            if source["id"] in seen:
                continue
            sources.append(source)
            seen.add(source["id"])
    return [enrich_source(source) for source in sources]


def build_source_search_urls(data: MetaSearchInput) -> dict[str, str]:
    _validate(data)
    origin = quote_plus(data.origin.strip())
    destination = quote_plus(data.destination.strip())
    departure = data.departure_date
    returning = data.return_date
    travelers = data.travelers
    if data.kind == "flight":
        urls = {
            "google_flights": f"https://www.google.com/travel/flights?q={quote_plus(f'voos de {data.origin} para {data.destination} em {departure}')}",
            "ita_matrix": f"https://matrix.itasoftware.com/search?{urlencode({'origin': data.origin.strip(), 'destination': data.destination.strip(), 'departure': departure, 'return': returning, 'adults': travelers})}",
        }
        # Usa flight_sources_for_route que ja retorna lista de dicts
        for source in flight_sources_for_route(data.origin, data.destination):
            if source["id"] not in urls:
                urls[source["id"]] = source["url"]
        return urls
    if data.kind == "hotel":
        location = destination
        query = quote_plus(f"hoteis em {data.destination} {departure} {returning}".strip())
        return {
            "google_hotels": f"https://www.google.com/travel/hotels?q={query}",
            "trivago": f"https://www.trivago.com.br/pt-BR/srl/hotels-{location}?search=200-0;dr-{departure}-{returning or departure}",
            "kayak_hotels": f"https://www.kayak.com.br/hotels/{location},{departure}/{returning or departure}/{travelers}guests",
        }
    if data.kind == "car":
        location = destination
        return {
            "localiza": f"https://www.localiza.com/brasil/pt-br/busca?local={location}&dataRetirada={departure}&dataDevolucao={returning or departure}",
            "movida": f"https://www.movida.com.br/?local={location}&data_retirada={departure}&data_devolucao={returning or departure}",
            "unidas": f"https://www.unidas.com.br/reserva?local={location}&retirada={departure}&devolucao={returning or departure}",
            "kayak_cars": f"https://www.kayak.com.br/cars/{location}/{departure}/{returning or departure}",
            "rentalcars": f"https://www.rentalcars.com/SearchResults.do?location={location}&dropLocation={location}&puDay={departure[-2:]}",
        }
    if data.kind == "award":
        return {"programs_direct": "#"}
    return {}


def build_route_search_url(
    kind: str,
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str = "",
    travelers: int = 1,
    source_id: str = "",
) -> str:
    search_input = MetaSearchInput(
        kind=kind,
        origin=origin,
        destination=destination,
        departure_date=departure_date,
        return_date=return_date,
        travelers=travelers,
    )
    urls = build_source_search_urls(search_input)
    if source_id:
        selected = urls.get(source_id, "")
        if selected and selected != "#":
            return selected
    for url in urls.values():
        if url and url != "#":
            return url
    return ""


def source_urls_for_sources(sources: list[dict[str, str]]) -> dict[str, str]:
    return {
        source["id"]: source["url"]
        for source in sources
        if source.get("url") and source.get("url") != "#"
    }


def _sources_for_search(data: MetaSearchInput) -> list[dict[str, str]]:
    # Filtra o DataFrame de fontes pelo tipo de busca
    mask = SOURCES_DF['kind'] == data.kind
    filtered_df = SOURCES_DF[mask]
    # Converte de volta para lista de dicionarios
    return filtered_df[['source_id', 'source_name', 'url', 'best_for']].to_dict('records')


def build_seats_aero_url(origin: str, destination: str, departure_date: str, travelers: int = 1, cabin: str = "") -> str:
    params = {
        "origin": origin.strip().upper(),
        "destination": destination.strip().upper(),
        "date": departure_date,
        "adults": travelers,
    }
    if cabin:
        params["cabin"] = cabin
    return f"https://seats.aero/search?{urlencode(params)}"


def seats_aero_presets(departure_date: str = "", travelers: int = 1) -> list[dict[str, Any]]:
    date_value = departure_date or date.today().isoformat()
    traveler_count = max(1, min(int(travelers or 1), 9))
    return [
        {
            **preset,
            "url": build_seats_aero_url(
                preset["origin"],
                preset["destination"],
                date_value,
                traveler_count,
                preset["cabin"],
            ),
        }
        for preset in SEATS_AERO_PRESETS
    ]


def _validate(data: MetaSearchInput) -> None:
    if data.kind not in SOURCES_DATA:
        raise ValueError("Tipo de busca invalido.")
    if not data.destination.strip():
        raise ValueError("Informe o destino.")
    if data.kind in {"flight", "award"} and not data.origin.strip():
        raise ValueError("Informe a origem do voo.")
    if data.travelers < 1 or data.travelers > 9:
        raise ValueError("Informe entre 1 e 9 viajantes.")
    try:
        departure = date.fromisoformat(data.departure_date)
        returning = date.fromisoformat(data.return_date) if data.return_date else None
    except ValueError as error:
        raise ValueError("Informe as datas no formato correto.") from error
    if returning and returning < departure:
        raise ValueError("A data de volta nao pode ser anterior a ida.")
    for quote in data.quotes or []:
        if quote.price < 0:
            raise ValueError("O preco encontrado nao pode ser negativo.")

--- End of metasearch.py ---
```python
--- File: parallel_metasearch.py ---
"""Parallel meta-search scraping for flights, hotels, and awards.

Este arquivo contém a funcionalidade original de parallel_metasearch.py,
agora organizado como modulo separado e com uso de pandas DataFrame
para processamento eficiente de resultados de busca.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Callable
import time

import pandas as pd
from metasearch import SOURCES, CashQuote, MetaSearchInput, build_unified_search_sources
from web_scraping import ScrapingError, scrape_public_page
from miles_calculator import estimate_ticket_miles


@dataclass(frozen=True)
class ScrapeResult:
    """Result of scraping a single meta-search source."""
    source_id: str
    source_name: str
    success: bool
    data: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: float = 0.0


@dataclass
class ParallelSearchResults:
    """Aggregated results from parallel meta-search."""
    kind: str
    total_sources: int
    successful_scrapes: int = 0
    failed_scrapes: int = 0
    results: list[ScrapeResult] = field(default_factory=list)
    quotes: list[CashQuote] = field(default_factory=list)
    total_duration_ms: float = 0.0

    def best_quote(self) -> CashQuote | None:
        """Return the lowest priced quote found."""
        if not self.quotes:
            return None
        return min(self.quotes, key=lambda q: q.price)

    def price_range(self) -> tuple[float, float] | None:
        """Return (min_price, max_price) or None if no quotes."""
        if not self.quotes:
            return None
        prices = [q.price for q in self.quotes]
        return (min(prices), max(prices))


def scrape_single_source(
    source: dict[str, Any],
    search_url: str,
    kind: str,
) -> ScrapeResult:
    """Scrape a single meta-search source with timing."""
    source_id = source["id"]
    source_name = source["name"]
    start_time = time.time()

    try:
        data = scrape_public_page(search_url, kind)
        duration = (time.time() - start_time) * 1000
        return ScrapeResult(
            source_id=source_id,
            source_name=source_name,
            success=True,
            data=data,
            duration_ms=duration,
        )
    except (ScrapingError, ValueError) as error:
        duration = (time.time() - start_time) * 1000
        return ScrapeResult(
            source_id=source_id,
            source_name=source_name,
            success=False,
            error=str(error),
            duration_ms=duration,
        )


def parallel_metasearch(
    search_input: MetaSearchInput,
    search_urls: dict[str, str],
    max_workers: int = 4,
) -> ParallelSearchResults:
    """
    Scrape multiple meta-search sources in parallel.

    Args:
        search_input: Input with destination, dates, travelers
        search_urls: Dict mapping source_id to search URL (e.g., {"google_flights": "https://..."})
        max_workers: Maximum number of concurrent requests

    Returns:
        ParallelSearchResults with aggregated data and quotes
    """
    if search_input.kind not in SOURCES:
        raise ValueError(f"Invalid search kind: {search_input.kind}")

    # Usa build_unified_search_sources que retorna lista de dicts
    available_sources = build_unified_search_sources(search_input)
    # Filtra apenas as fontes que temos URLs para buscar
    sources = [source for source in available_sources if source["id"] in search_urls]
    results = ParallelSearchResults(
        kind=search_input.kind,
        total_sources=len(sources),
    )

    start_time = time.time()

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for source in sources:
            source_id = source["id"]
            url = search_urls[source_id]
            future = executor.submit(scrape_single_source, source, url, search_input.kind)
            futures[future] = source_id

        for future in as_completed(futures):
            result = future.result()
            results.results.append(result)

            if result.success and result.data:
                # Extrai precos em dinheiro dos resultados
                items = result.data.get("items", [])
                for item in items:
                    cash_price = item.get("cash_price")
                    if cash_price and cash_price > 0:
                        quote = CashQuote(source_id=result.source_id, price=cash_price)
                        results.quotes.append(quote)
                        break  # Pega apenas o primeiro preco valido por fonte

    results.total_duration_ms = (time.time() - start_time) * 1000
    results.successful_scrapes = sum(1 for r in results.results if r.success)
    results.failed_scrapes = len(results.results) - results.successful_scrapes
    return results


def format_search_results(results: ParallelSearchResults) -> dict[str, Any]:
    """Format parallel search results for API response."""
    best = results.best_quote()
    price_range = results.price_range()

    # Converte quotes para DataFrame para analises estatisticas (opcional)
    quotes_df = pd.DataFrame([
        {'source_id': q.source_id, 'price': q.price}
        for q in results.quotes
    ]) if results.quotes else pd.DataFrame()

    return {
        "kind": results.kind,
        "summary": {
            "total_sources": results.total_sources,
            "successful": results.successful_scrapes,
            "failed": results.failed_scrapes,
            "duration_ms": round(results.total_duration_ms, 1),
        },
        "quotes": [
            {
                "source_id": q.source_id,
                "price": q.price,
                "estimated_miles": estimate_ticket_miles(q.price)["estimated_miles"],
            }
            for q in sorted(results.quotes, key=lambda q: q.price)
        ],
        "best_quote": {
            "source_id": best.source_id,
            "price": best.price,
            "estimated_miles": estimate_ticket_miles(best.price)["estimated_miles"],
        } if best else None,
        "price_range": {
            "min": price_range[0],
            "max": price_range[1],
            "spread": price_range[1] - price_range[0],
        } if price_range else None,
        "detailed_results": [
            {
                "source_id": r.source_id,
                "source_name": r.source_name,
                "success": r.success,
                "duration_ms": round(r.duration_ms, 1),
                "error": r.error,
                "item_count": len(r.data.get("items", [])) if r.data else 0,
            }
            for r in results.results
        ],
    }