"""Rotas da API de base de dados de rotas por companhia.

Expoe o modulo ``route_database`` para descobrir quais companhias operam cada
rota e comparar qual e a mais barata (com busca de preco na web quando desejado).
"""

from __future__ import annotations

from flask import jsonify, request

from api.util import bad_request, boolean, integer, text
from route_database import (
    build_airline_route_map,
    build_route_database,
    compare_operators,
    get_route,
    list_routes,
    research_route,
)


def register_routes(app) -> None:
    @app.get("/api/routes")
    def routes_list():
        return jsonify({"routes": list_routes()})

    @app.get("/api/routes/<origin>/<destination>")
    def route_detail(origin: str, destination: str):
        entry = get_route(origin, destination)
        if not entry:
            return jsonify({
                "route": f"{origin.upper()}-{destination.upper()}",
                "found": False,
                "message": "Rota ainda nao pesquisada. Use POST /api/routes/research para pesquisar.",
            })
        return jsonify({"found": True, **entry})

    @app.post("/api/routes/research")
    def route_research():
        try:
            payload = request.get_json(silent=True) or {}
            origin = text(payload, "origin")
            destination = text(payload, "destination")
            if not origin or not destination:
                raise ValueError("Informe 'origin' e 'destination' (codigos IATA).")
            departure_date = text(payload, "departure_date")
            # A web e a fonte prioriratia: usa True por padrao, a menos que o
            # usuario desative explicitamente com fetch_web=false.
            fetch_web = boolean(payload, "fetch_web", True)
            result = research_route(origin, destination, departure_date, fetch_web=fetch_web)
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.post("/api/routes/build")
    def routes_build():
        fetch_web = boolean(request.args, "web", False) or boolean(
            (request.get_json(silent=True) or {}), "web", False
        )
        result = build_route_database(fetch_web=fetch_web)
        return jsonify(result)

    @app.post("/api/routes/compare")
    def routes_compare():
        payload = request.get_json(silent=True) or {}
        operators = payload.get("operators")
        if not isinstance(operators, list):
            return bad_request(ValueError("Informe uma lista de 'operators'."))
        return jsonify(compare_operators(operators))

    @app.get("/api/routes/airline-map")
    def airline_route_map():
        airline = text(request.args, "airline")
        iata = text(request.args, "iata")
        via_web = boolean(request.args, "web", True)
        if not airline and not iata:
            return bad_request(ValueError("Informe 'airline' ou 'iata' da companhia."))
        try:
            result = build_airline_route_map(
                airline_name=airline,
                iata=iata,
                via_web=via_web,
                limit=integer(request.args, "limit", 60),
            )
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)
