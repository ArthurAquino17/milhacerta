"""Rotas da API de IA de comparacao historica de tarifas.

Expoe o motor ``ai_engine`` por HTTP para que o front-end e outras integracoes
possam consultar ranking de programas, tendencias e insights em linguagem
natural, alem de registrar novos pontos de historico a partir de buscas.
"""

from __future__ import annotations

from flask import jsonify, request

from api.util import bad_request, decimal, integer, json_object, text
from ai.ai_engine import (
    ai_analyze,
    analyze_program,
    compare_programs,
    list_routes,
    list_tracked_programs,
    record_from_search,
    record_snapshot,
    record_web_route_quote,
    seed_from_catalog,
)


def register_ai(app) -> None:
    @app.get("/api/ai/tariff/status")
    def ai_tariff_status():
        route = text(request.args, "route")
        return jsonify({
            "programs": list_tracked_programs(route=route),
            "routes": list_routes(),
        })

    @app.post("/api/ai/tariff/seed")
    def ai_tariff_seed():
        created = seed_from_catalog(force=False)
        return jsonify({
            "seeded": created,
            "message": f"{created} pontos de historico criados a partir do catalogo.",
        })

    @app.post("/api/ai/tariff/record")
    def ai_tariff_record():
        try:
            payload = json_object()
            snapshot = record_snapshot(
                program_id=text(payload, "program_id"),
                program_name=text(payload, "program_name"),
                company=text(payload, "company"),
                cash_price=float(payload.get("cash_price", 0)),
                miles_required=int(payload.get("miles_required", 0)),
                taxes=float(payload.get("taxes", 0)),
                observed_on=text(payload, "observed_on") or None,
                route=text(payload, "route"),
                source=text(payload, "source", "manual"),
                notes=text(payload, "notes"),
            )
        except (ValueError, KeyError, TypeError) as error:
            return bad_request(error)
        return jsonify({"snapshot": snapshot.__dict__})

    @app.post("/api/ai/tariff/record-web")
    def ai_tariff_record_web():
        """Registra cotacoes reais da web por rota para todos os programas."""
        try:
            payload = json_object()
            snapshots = record_web_route_quote(
                cash_price=decimal(payload, "cash_price"),
                route_region=text(payload, "route_region", "brazil"),
                cabin=text(payload, "cabin", "economy"),
                route=text(payload, "route"),
                taxes=decimal(payload, "taxes"),
                observed_on=text(payload, "observed_on") or None,
                source=text(payload, "source", "search"),
            )
        except (ValueError, KeyError, TypeError) as error:
            return bad_request(error)
        return jsonify({
            "recorded": len(snapshots),
            "message": f"{len(snapshots)} pontos de historico por rota registrados.",
        })

    @app.post("/api/ai/analyze")
    def ai_analyze_route():
        payload = request.get_json(silent=True) or {}
        program_ids = payload.get("program_ids") or None
        if program_ids is not None and not isinstance(program_ids, list):
            return bad_request(ValueError("'program_ids' deve ser uma lista."))
        route = text(payload, "route")
        return jsonify(ai_analyze(program_ids, route=route))

    @app.get("/api/ai/compare")
    def ai_compare_route():
        ids = request.args.getlist("program_id")
        route = text(request.args, "route")
        result = compare_programs(ids or None, route=route)
        return jsonify(result)

    @app.get("/api/ai/program/<program_id>")
    def ai_program_route(program_id: str):
        route = text(request.args, "route")
        return jsonify(analyze_program(program_id, route=route))
