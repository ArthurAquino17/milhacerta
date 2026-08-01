"""Rotas de busca: metasearch, voos, trechos e histórico.

Centraliza os endpoints de planejamento de busca, verificação automática,
busca unificada, Google Flights (SerpApi) e histórico de pesquisas.

As funções ``search_google_flights`` e ``parallel_metasearch`` são
resolvidas dinamicamente a partir do módulo ``app`` para que os testes
possam substituí-las via ``monkeypatch.setattr("app.search_google_flights", ...)``.
"""

from __future__ import annotations

import sys
from flask import jsonify, request

from api.util import (
    bad_request,
    boolean,
    decimal,
    integer,
    internal_error,
    json_object,
    limit_from_args,
    text,
)
from metasearch import (
    CashQuote,
    MetaSearchInput,
    build_search_plan,
    build_source_search_urls,
    build_unified_search_sources,
    seats_aero_presets,
    source_urls_for_sources,
)
from parallel_metasearch import format_search_results
from serpapi_flights import FlightSearch, SerpApiError, api_configured
from assisted_search import route_airlines_for
from search_history import (
    clear_search_history,
    create_decision_input,
    delete_search,
    get_alerts,
    get_search_by_id,
    get_search_history,
    save_search_result,
    suggest_best_program,
)


def _app():
    return sys.modules["app"]


def _meta_search_input(payload: dict, travelers_default: int = 1) -> MetaSearchInput:
    return MetaSearchInput(
        kind=text(payload, "kind", "flight"),
        origin=text(payload, "origin"),
        destination=text(payload, "destination"),
        departure_date=text(payload, "departure_date"),
        return_date=text(payload, "return_date"),
        travelers=integer(payload, "travelers", travelers_default),
    )


def flight_search_fallback(payload: dict) -> dict:
    search_input = MetaSearchInput(
        kind="flight",
        origin=text(payload, "origin"),
        destination=text(payload, "destination"),
        departure_date=text(payload, "outbound_date"),
        return_date=text(payload, "return_date"),
        travelers=integer(payload, "adults", 1),
    )
    plan = build_search_plan(search_input)
    return {
        "fallback": "metasearch",
        "message": "Use estas fontes preenchidas para confirmar o preco manualmente.",
        "sources": plan["sources"],
        "search_urls": plan["search_urls"],
        "strategy": plan.get("strategy", {}),
    }


def add_flight_comparisons(result: dict, payload: dict) -> None:
    from api.decisions import add_flight_comparisons as _add
    _add(result, payload)


def register_search(app) -> None:
    @app.post("/api/metasearch/plan")
    def metasearch_plan():
        try:
            payload = json_object()
            quotes = [CashQuote(
                source_id=text(item, "source_id"),
                price=decimal(item, "price"),
            ) for item in payload.get("quotes", [])]
            plan = build_search_plan(_meta_search_input(payload, 1))
        except ValueError as error:
            return bad_request(error)
        return jsonify(plan)

    @app.post("/api/metasearch/auto-check")
    def metasearch_auto_check():
        try:
            payload = json_object()
            if text(payload, "kind", "flight") == "award":
                raise ValueError("Busca award nao tem preco em dinheiro comparavel. Use Seats.aero para disponibilidade e confirme no programa emissor.")
            search_input = _meta_search_input(payload, 1)
            search_urls = build_source_search_urls(search_input)
            if not search_urls:
                raise ValueError("Nao ha fontes automaticas configuradas para este tipo de busca.")
            results = _app().parallel_metasearch(search_input, search_urls, max_workers=4)
        except ValueError as error:
            return bad_request(error)
        return jsonify({
            **format_search_results(results),
            "search_urls": search_urls,
            "notice": "Verificacao automatica em paginas publicas. Fontes que bloqueiam coleta, exigem login/CAPTCHA ou renderizam por JavaScript podem nao retornar preco.",
        })

    @app.post("/api/search/unified")
    def unified_search():
        try:
            payload = json_object()
            search_input = _meta_search_input(payload, 1)
            include_airlines = bool(payload.get("include_airlines"))
            airline_limit = integer(payload, "airline_limit", 2000)
            sources = build_unified_search_sources(search_input, include_airlines=include_airlines, airline_limit=airline_limit)
            search_urls = {**source_urls_for_sources(sources), **build_source_search_urls(search_input)}
            response = {
                "plan": build_search_plan(search_input),
                "sources": sources,
                "source_count": len(sources),
                "search_urls": search_urls,
                "compliance": {
                    "robots_txt": True,
                    "bypass_supported": False,
                    "notice": "A coleta automatica respeita robots.txt; fontes bloqueadas ficam como link assistido para confirmacao manual.",
                },
            }
            if payload.get("scrape"):
                scrape_urls = {
                    source_id: url
                    for source_id, url in search_urls.items()
                    if not source_id.startswith("airline_catalog_")
                }
                results = _app().parallel_metasearch(search_input, scrape_urls, max_workers=4)
                response["auto_check"] = format_search_results(results)
        except ValueError as error:
            return bad_request(error)
        return jsonify(response)

    @app.get("/api/seats-aero/presets")
    def seats_presets():
        try:
            travelers = int(request.args.get("travelers", 1))
        except ValueError:
            return jsonify({"error": "Viajantes invalido."}), 400
        return jsonify({"items": seats_aero_presets(
            departure_date=request.args.get("departure_date", ""),
            travelers=travelers,
        )})

    @app.post("/api/flights/search")
    def live_flight_search():
        try:
            payload = json_object()
            result = _app().search_google_flights(FlightSearch(
                origin=text(payload, "origin"),
                destination=text(payload, "destination"),
                outbound_date=text(payload, "outbound_date"),
                return_date=text(payload, "return_date"),
                adults=integer(payload, "adults", 1),
                travel_class=text(payload, "travel_class", "economy"),
                currency=text(payload, "currency", "BRL"),
                non_stop=boolean(payload, "non_stop"),
            ))
            add_flight_comparisons(result, payload)
            if not result.get("flights"):
                result.update(flight_search_fallback(payload))
                result["message"] = "Google Flights nao retornou tarifas comparaveis. Use as fontes preenchidas para confirmar manualmente."
        except ValueError as error:
            return bad_request(error)
        except SerpApiError as error:
            status = 503 if not api_configured() else 502
            fallback = {}
            try:
                fallback = flight_search_fallback(payload)
            except ValueError:
                fallback = {"fallback": "metasearch"}
            return jsonify({"error": str(error), **fallback}), status
        return jsonify(result)

    @app.get("/api/route/airlines")
    def route_airlines():
        try:
            limit = limit_from_args(12)
            result = route_airlines_for(
                origin=request.args.get("origin", ""),
                destination=request.args.get("destination", ""),
                limit=limit,
            )
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.post("/api/parallel-search")
    def parallel_search():
        """Execute parallel scraping across multiple meta-search engines."""
        try:
            payload = json_object()
            search_urls = payload.get("search_urls", {})
            if not isinstance(search_urls, dict):
                raise ValueError("O campo 'search_urls' deve ser um objeto.")
            results = _app().parallel_metasearch(
                search_input=_meta_search_input(payload),
                search_urls=search_urls,
                max_workers=4,
            )
            return jsonify(format_search_results(results))
        except ValueError as error:
            return bad_request(error)
        except Exception as error:  # noqa: BLE001 - resposta interna estável
            return internal_error(error)

    @app.get("/api/parallel-search/demo")
    def parallel_search_demo():
        """Demo endpoint showing parallel search structure and capabilities."""
        demo_urls = {
            "google_flights": "https://www.google.com/travel/flights/search?tfs=CBwQARoCHJUBAgoJL20vMDh0YzA5D0gB&tfu=CnwqCgoJL20vMDh0YzA5EAEaD0gBKhAKDDIwMjQtMDgtMDkQAA&hl=en",
            "skyscanner": "https://www.skyscanner.com.br/flights/sao-paulo-to-rio-de-janeiro/220808/",
        }
        return jsonify({
            "message": "Busca paralela em meta-buscadores",
            "how_to_use": {
                "endpoint": "POST /api/parallel-search",
                "payload": {
                    "kind": "flight|hotel|award",
                    "origin": "codigo_iata",
                    "destination": "codigo_iata",
                    "departure_date": "YYYY-MM-DD",
                    "return_date": "YYYY-MM-DD (opcional)",
                    "travelers": 1,
                    "search_urls": {"source_id": "https://url-da-busca"},
                },
                "example": {
                    "kind": "flight",
                    "origin": "GRU",
                    "destination": "REC",
                    "departure_date": "2024-08-20",
                    "return_date": "2024-08-25",
                    "travelers": 2,
                    "search_urls": demo_urls,
                },
            },
            "response_includes": {
                "best_quote": "Melhor preco encontrado",
                "price_range": "Diferenca min/max",
                "quotes": "Lista de precos por fonte",
                "summary": "Total de fontes, sucessos, falhas e duracao",
                "detailed_results": "Resultado detalhado por fonte",
            },
        })

    @app.get("/api/metasearch/sources/<kind>")
    def metasearch_sources(kind: str):
        """List all available meta-search sources for a given kind."""
        if kind not in {"flight", "hotel", "car", "award"}:
            return jsonify({"error": "Tipo invalido. Escolha entre: flight, hotel, car, award"}), 400
        origin = request.args.get("origin", "")
        destination = request.args.get("destination", "REC")
        departure_date = request.args.get("departure_date", "")
        return_date = request.args.get("return_date", "")
        travelers = integer({"travelers": request.args.get("travelers", 1)}, "travelers")
        include_airlines = request.args.get("include_airlines", "").lower() in {"1", "true", "yes"}
        airline_limit = integer({"airline_limit": request.args.get("airline_limit", 2000)}, "airline_limit")
        try:
            search_input = MetaSearchInput(
                kind=kind,
                origin=origin,
                destination=destination,
                departure_date=departure_date,
                return_date=return_date,
                travelers=travelers,
            )
            sources = build_unified_search_sources(search_input, include_airlines=include_airlines, airline_limit=airline_limit)
        except ValueError as error:
            return bad_request(error)
        return jsonify({
            "kind": kind,
            "count": len(sources),
            "include_airlines": include_airlines,
            "sources": [
                {
                    "id": s["id"],
                    "name": s["name"],
                    "url": s["url"],
                    "best_for": s["best_for"],
                    "automation_level": s.get("automation_level", ""),
                    "result_reading": s.get("result_reading", ""),
                    "reliability": s.get("reliability", ""),
                }
                for s in sources
            ],
        })

    @app.get("/api/search-history")
    def search_history_list():
        """Get search history with optional filtering."""
        try:
            kind = request.args.get("kind", "")
            limit = limit_from_args(20)
            result = get_search_history(limit=limit, kind=kind)
            return jsonify(result)
        except ValueError as error:
            return bad_request(error)

    @app.get("/api/search-history/<search_id>")
    def search_history_detail(search_id: str):
        """Get details of a specific search."""
        result = get_search_by_id(search_id)
        if not result:
            return jsonify({"error": "Busca nao encontrada."}), 404
        return jsonify(result)

    @app.delete("/api/search-history/<search_id>")
    def search_history_delete(search_id: str):
        """Delete a search from history."""
        if delete_search(search_id):
            return "", 204
        return jsonify({"error": "Busca nao encontrada."}), 404

    @app.post("/api/search-history/clear")
    def search_history_clear():
        """Clear search history, optionally by kind."""
        try:
            payload = json_object() if request.data else {}
            kind = text(payload, "kind", "")
            count = clear_search_history(kind=kind)
            return jsonify({"deleted": count, "message": f"{count} buscas removidas."})
        except ValueError as error:
            return bad_request(error)

    @app.post("/api/search-result/suggest-program")
    def suggest_program():
        """Get program suggestions based on best found price."""
        try:
            payload = json_object()
            best_price = decimal(payload, "best_quote_price")
            result = suggest_best_program(best_price)
            return jsonify(result)
        except ValueError as error:
            return bad_request(error)

    @app.post("/api/search-result/to-decision")
    def search_to_decision():
        """Convert search result to decision engine input format."""
        try:
            payload = json_object()
            search_id = text(payload, "search_id")
            search_result = get_search_by_id(search_id)
            if not search_result:
                return jsonify({"error": "Busca nao encontrada."}), 404
            decision_input = create_decision_input(search_result)
            return jsonify(decision_input)
        except ValueError as error:
            return bad_request(error)

    @app.post("/api/parallel-search/with-history")
    def parallel_search_with_history():
        """Execute parallel search and save to history automatically."""
        try:
            payload = json_object()
            search_urls = payload.get("search_urls", {})
            if not isinstance(search_urls, dict):
                raise ValueError("O campo 'search_urls' deve ser um objeto.")
            search_input = _meta_search_input(payload)
            results = _app().parallel_metasearch(
                search_input=search_input,
                search_urls=search_urls,
                max_workers=4,
            )
            saved_entry = save_search_result(
                kind=search_input.kind,
                origin=search_input.origin,
                destination=search_input.destination,
                departure_date=search_input.departure_date,
                return_date=search_input.return_date,
                travelers=search_input.travelers,
                results=results,
            )
            formatted = format_search_results(results)
            formatted["saved_entry"] = saved_entry
            return jsonify(formatted)
        except ValueError as error:
            return bad_request(error)
        except Exception as error:  # noqa: BLE001 - resposta interna estável
            return internal_error(error)