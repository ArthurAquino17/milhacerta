"""Rotas dos bots de pesquisa e integrações externas (SerpApi, scraping)."""

from __future__ import annotations

import sys

from flask import jsonify, request

from api.util import bad_request, boolean, integer, json_object, text
from award_bot import AwardBotRequest, bot_status, reinstall_browser
from serpapi_flights import api_configured
from search_history import save_assisted_search_result


def _app():
    return sys.modules["app"]


def _bot_request(payload: dict) -> AwardBotRequest:
    return AwardBotRequest(
        kind=text(payload, "kind", "flight"),
        origin=text(payload, "origin"),
        destination=text(payload, "destination"),
        departure_date=text(payload, "departure_date"),
        return_date=text(payload, "return_date"),
        travelers=integer(payload, "travelers", 1),
        cabin=text(payload, "cabin"),
        airline=text(payload, "airline"),
        loyalty_program=text(payload, "loyalty_program"),
        partner_airlines=tuple(str(item) for item in payload.get("partner_airlines", []) if isinstance(item, str)),
        headless=boolean(payload, "headless", True),
        javascript_stealth=boolean(payload, "javascript_stealth", boolean(payload, "stealth_javascript", False)),
        timeout_ms=integer(payload, "timeout_ms", 15000),
    )


def register_bots(app) -> None:
    @app.get("/api/integrations/serpapi/status")
    def serpapi_status():
        return jsonify({"configured": api_configured(), "provider": "SerpApi Google Flights"})

    @app.post("/api/award-bot/seats-aero")
    def award_bot_seats_aero():
        try:
            payload = json_object()
            result = _app().run_seats_aero_bot(_bot_request(payload))
        except ValueError as error:
            return bad_request(error)
        except RuntimeError as error:
            return jsonify({"error": str(error), **bot_status()}), 422
        return jsonify(result)

    @app.post("/api/award-bot/round")
    def award_bot_round():
        try:
            payload = json_object()
            result = _app().run_award_bot_round(_bot_request(payload))
        except ValueError as error:
            return bad_request(error)
        except RuntimeError as error:
            return jsonify({"error": str(error), **bot_status()}), 422
        return jsonify(result)

    @app.post("/api/search-bot/round")
    def search_bot_round():
        try:
            payload = json_object()
            result = _app().run_search_bot_round(_bot_request(payload))
            saved_entry = save_assisted_search_result(
                kind=result["kind"],
                origin=result["origin"],
                destination=result["destination"],
                departure_date=result["departure_date"],
                return_date=result.get("return_date", ""),
                travelers=result["travelers"],
                bot_result=result,
            )
            result["history_id"] = saved_entry["id"]
        except ValueError as error:
            return bad_request(error)
        except RuntimeError as error:
            return jsonify({"error": str(error), **bot_status()}), 422
        return jsonify(result)

    @app.get("/api/integrations/bot/status")
    def award_bot_status():
        return jsonify(bot_status())

    @app.post("/api/integrations/bot/reinstall-browser")
    def award_bot_reinstall_browser():
        try:
            return jsonify(reinstall_browser())
        except RuntimeError as error:
            return jsonify({"error": str(error), "status": bot_status()}), 422