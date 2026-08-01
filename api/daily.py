"""Rotas do dia a dia: perfis, carteira, comparações e alertas.

Agrupa os endpoints de comparação diária, histórico de comparações,
carteira de milhas, perfis de usuário e alertas.
"""

from __future__ import annotations

from flask import Response, jsonify, request

from api.util import bad_request, integer, json_object, text
from daily_tools import (
    add_profile,
    add_wallet_item,
    alert_settings,
    compare_daily_options,
    daily_alerts,
    delete_comparison,
    delete_profile,
    delete_wallet_item,
    history_csv,
    list_comparison_history,
    list_profiles,
    list_wallet,
    login_profile,
    rename_profile,
    save_alert_settings,
    wallet_csv,
)
from promotion_store import list_promotions
from search_history import get_alerts


def register_daily(app) -> None:
    @app.post("/api/daily/compare")
    def daily_compare():
        try:
            payload = json_object()
            result = compare_daily_options(payload)
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.get("/api/daily/history")
    def daily_history():
        try:
            limit = integer({"limit": request.args.get("limit", 20)}, "limit")
            result = list_comparison_history(
                limit,
                route=request.args.get("route", ""),
                program=request.args.get("program", ""),
                date_from=request.args.get("date_from", ""),
                date_to=request.args.get("date_to", ""),
            )
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.patch("/api/daily/history/<comparison_id>")
    def daily_history_update(comparison_id: str):
        try:
            item = update_comparison(comparison_id, json_object())
        except ValueError as error:
            return bad_request(error)
        if not item:
            return jsonify({"error": "Comparacao nao encontrada."}), 404
        return jsonify(item)

    @app.delete("/api/daily/history/<comparison_id>")
    def daily_history_delete(comparison_id: str):
        if not delete_comparison(comparison_id):
            return jsonify({"error": "Comparacao nao encontrada."}), 404
        return "", 204

    @app.get("/api/daily/history.csv")
    def daily_history_csv():
        return Response(history_csv(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=milhacerta-historico.csv"})

    @app.get("/api/wallet.csv")
    def wallet_csv_export():
        return Response(wallet_csv(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=milhacerta-carteira.csv"})

    @app.get("/api/alert-settings")
    def alert_settings_get():
        return jsonify(alert_settings())

    @app.post("/api/alert-settings")
    def alert_settings_post():
        try:
            settings = save_alert_settings(json_object())
        except ValueError as error:
            return bad_request(error)
        return jsonify(settings)

    @app.get("/api/wallet")
    def wallet_list():
        return jsonify(list_wallet(request.args.get("profile", "")))

    @app.post("/api/wallet")
    def wallet_create():
        try:
            item = add_wallet_item(json_object())
        except ValueError as error:
            return bad_request(error)
        return jsonify(item), 201

    @app.get("/api/profiles")
    def profiles_list():
        return jsonify(list_profiles())

    @app.post("/api/profiles")
    def profiles_create():
        try:
            profile = add_profile(json_object())
        except ValueError as error:
            return bad_request(error)
        return jsonify(profile), 201

    @app.post("/api/profiles/login")
    def profiles_login():
        try:
            profile = login_profile(json_object())
        except ValueError as error:
            return bad_request(error)
        return jsonify(profile)

    @app.patch("/api/profiles/<path:name>")
    def profiles_rename(name: str):
        try:
            payload = json_object()
            profile = rename_profile(name, text(payload, "name"))
        except ValueError as error:
            return bad_request(error)
        return jsonify(profile)

    @app.delete("/api/profiles/<path:name>")
    def profiles_delete(name: str):
        try:
            delete_wallet = request.args.get("delete_wallet", "false").lower() in {"1", "true", "yes"}
            deleted = delete_profile(name, delete_wallet=delete_wallet)
        except ValueError as error:
            return bad_request(error)
        if not deleted:
            return jsonify({"error": "Perfil nao encontrado."}), 404
        return "", 204

    @app.delete("/api/wallet/<item_id>")
    def wallet_delete(item_id: str):
        if not delete_wallet_item(item_id):
            return jsonify({"error": "Saldo nao encontrado."}), 404
        return "", 204

    @app.get("/api/alerts")
    def alerts_list():
        """Get active day-to-day alerts."""
        promotion_data = list_promotions(include_expired=False)
        price_alerts = get_alerts().get("alerts", [])
        alerts = daily_alerts(promotion_data.get("promotions", []))["alerts"] + price_alerts
        return jsonify({"alerts": alerts, "count": len(alerts)})