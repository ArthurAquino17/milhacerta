"""Rotas de catálogo e bases de dados de programas, cartões e hotéis."""

from __future__ import annotations

from flask import jsonify, request

from api.util import bad_request, boolean, integer, json_object, limit_from_args, text
from catalog import loyalty_catalog, search_tool_catalog
from card_database import card_database_info, list_cards, reset_card_database
from hotel_networks import hotel_database_summary, list_hotel_networks, recommend_hotel_networks
from hotel_properties import hotel_properties_summary, import_hotel_properties, list_hotel_properties
from airport_data import search_airports
from airline_data import search_airlines


def register_catalog(app) -> None:
    @app.get("/api/catalog/programs")
    def catalog_programs():
        return jsonify({"items": loyalty_catalog(
            request.args.get("category", ""), request.args.get("query", "")
        )})

    @app.get("/api/catalog/search-tools")
    def catalog_search_tools():
        return jsonify({"items": search_tool_catalog(
            request.args.get("category", ""), request.args.get("query", "")
        )})

    @app.get("/api/cards/catalog")
    def cards_catalog():
        return jsonify({"items": list_cards(
            program=request.args.get("program", ""),
            query=request.args.get("query", ""),
        )})

    @app.get("/api/cards/database")
    def cards_database_status():
        return jsonify(card_database_info())

    @app.post("/api/cards/database/reset")
    def cards_database_reset():
        return jsonify(reset_card_database())

    @app.get("/api/airports")
    def airports():
        try:
            limit = int(request.args.get("limit", 500))
        except ValueError:
            return jsonify({"error": "Limite invalido."}), 400
        country = request.args.get("country", "").strip()
        if country and (len(country) != 2 or not country.isalpha()):
            return jsonify({"error": "Pais deve usar codigo ISO de duas letras."}), 400
        return jsonify(search_airports(
            query=request.args.get("query", ""),
            country=country,
            limit=limit,
        ))

    @app.get("/api/hotel-networks")
    def hotel_networks():
        return jsonify({"summary": hotel_database_summary(), "items": list_hotel_networks(
            query=request.args.get("query", ""),
            region=request.args.get("region", ""),
            goal=request.args.get("goal", ""),
            point_model=request.args.get("point_model", ""),
        )})

    @app.get("/api/hotel-database")
    def hotel_database():
        return jsonify({"summary": hotel_database_summary(), "properties_summary": hotel_properties_summary(), "items": list_hotel_networks(
            query=request.args.get("query", ""),
            region=request.args.get("region", ""),
            goal=request.args.get("goal", ""),
            point_model=request.args.get("point_model", ""),
        )})

    @app.get("/api/hotel-properties")
    def hotel_properties():
        try:
            limit = limit_from_args(80, maximum=500)
        except ValueError as error:
            return bad_request(error)
        return jsonify({"summary": hotel_properties_summary(), "items": list_hotel_properties(
            query=request.args.get("query", ""),
            program_id=request.args.get("program_id", ""),
            brand=request.args.get("brand", ""),
            city=request.args.get("city", ""),
            country=request.args.get("country", ""),
            region=request.args.get("region", ""),
            limit=limit,
        )})

    @app.post("/api/hotel-properties/import")
    def hotel_properties_import():
        try:
            payload = json_object()
            records = payload.get("items", [])
            if not isinstance(records, list):
                raise ValueError("O campo 'items' deve ser uma lista.")
            result = import_hotel_properties(records, replace=boolean(payload, "replace"))
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.post("/api/hotel-networks/recommend")
    def hotel_network_recommendation():
        try:
            payload = json_object()
            items = recommend_hotel_networks(
                region=text(payload, "region", "global"),
                goal=text(payload, "goal", "footprint"),
                nights=integer(payload, "nights", 1),
                booking_channel=text(payload, "booking_channel", "direct"),
            )
        except ValueError as error:
            return bad_request(error)
        return jsonify({"items": items})

    @app.get("/api/catalog/airlines")
    def catalog_airlines():
        try:
            limit = int(request.args.get("limit", 500))
        except ValueError:
            return jsonify({"error": "Limite invalido."}), 400
        active = request.args.get("category", "active")
        if active not in {"active", "inactive", "all"}:
            return jsonify({"error": "Filtro de atividade invalido."}), 400
        return jsonify(search_airlines(
            query=request.args.get("query", ""),
            active=active,
            limit=limit,
        ))