"""Rotas principais: ofertas demonstrativas, câmbio de milhas, calculadora.

Inclui o modelo ``Offer``, os dados de demonstração e os endpoints de
cálculo de milhas/transferência usados no painel inicial.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from flask import jsonify, render_template, request

from api.util import (
    APP_VERSION,
    bad_request,
    boolean,
    decimal,
    integer,
    json_object,
    search_tokens,
    text,
)
from daily_tools import storage_summary
from miles_calculator import MilesCalculation, calculate_miles, estimate_ticket_miles
from award_tables import DEFAULT_CABIN, DEFAULT_ROUTE_REGION, search_programs_for_route, serialize_award_tables


@dataclass(frozen=True)
class Offer:
    id: int
    kind: str
    provider: str
    title: str
    subtitle: str
    cash_price: float
    miles_price: int
    fees: float
    departure: str
    arrival: str
    duration: str

    @property
    def cents_per_mile(self) -> float:
        if not self.miles_price:
            return 0
        return round((self.cash_price - self.fees) * 100 / self.miles_price, 2)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["cents_per_mile"] = self.cents_per_mile
        return data


SAMPLE_BALANCES = [
    {"program": "Smiles", "miles": 84250, "expires": "15/12/2026", "color": "#6c3cff"},
    {"program": "LATAM Pass", "miles": 47600, "expires": "03/02/2027", "color": "#ff3d61"},
    {"program": "Azul Fidelidade", "miles": 31900, "expires": "28/08/2026", "color": "#1677ff"},
]

SAMPLE_OFFERS = [
    Offer(1, "flight", "Smiles", "Sao Paulo (GRU) -> Recife (REC)", "GOL - direto", 1189.90, 23800, 46.80, "08:20", "11:25", "3h05"),
    Offer(2, "flight", "LATAM Pass", "Sao Paulo (GRU) -> Recife (REC)", "LATAM - direto", 1329.00, 28900, 52.10, "10:45", "13:50", "3h05"),
    Offer(3, "flight", "Azul Fidelidade", "Campinas (VCP) -> Recife (REC)", "Azul - direto", 1098.40, 25500, 49.90, "06:15", "09:20", "3h05"),
    Offer(4, "flight", "Smiles", "Sao Paulo (GRU) -> Rio de Janeiro (GIG)", "GOL - direto", 489.90, 9800, 39.70, "14:10", "15:15", "1h05"),
    Offer(5, "flight", "LATAM Pass", "Sao Paulo (CGH) -> Brasilia (BSB)", "LATAM - direto", 679.00, 14200, 42.80, "09:30", "11:15", "1h45"),
    Offer(6, "hotel", "Livelo", "Hotel Atlantico Premium", "Recife - 4 estrelas - cafe incluso", 1780.00, 41200, 0, "20/09", "24/09", "4 noites"),
    Offer(7, "hotel", "Smiles", "Boa Viagem Suites", "Recife - 4 estrelas - frente ao mar", 2140.00, 46500, 0, "20/09", "24/09", "4 noites"),
    Offer(8, "hotel", "Livelo", "Pousada Marco Zero", "Recife - 3 estrelas - cafe incluso", 1230.00, 31800, 0, "20/09", "24/09", "4 noites"),
]

SAMPLE_ACTIVITY = [
    {"type": "credit", "description": "Compra no cartao", "program": "Smiles", "miles": 3240, "date": "12/06/2026"},
    {"type": "debit", "description": "Emissao GRU - SSA", "program": "LATAM Pass", "miles": -18200, "date": "04/06/2026"},
    {"type": "credit", "description": "Clube mensal", "program": "Azul Fidelidade", "miles": 2000, "date": "01/06/2026"},
]


def matches_search(offer: Offer, value: str) -> bool:
    tokens = search_tokens(value)
    haystack = " ".join(search_tokens(f"{offer.title} {offer.subtitle}"))
    return all(token in haystack for token in tokens)


def register_core(app) -> None:
    @app.get("/")
    def index():
        from daily_tools import list_wallet
        wallet = list_wallet()
        balances = [
            {
                "program": item["program"],
                "miles": item["miles"],
                "expires": item.get("expires_on") or "sem vencimento",
                "color": item.get("color", "#6c3cff"),
            }
            for item in wallet["items"]
        ]
        if app.config["DEMO_MODE"] and not balances:
            balances = SAMPLE_BALANCES
        return render_template(
            "index.html",
            balances=balances,
            activity=SAMPLE_ACTIVITY if app.config["DEMO_MODE"] else [],
            total=sum(item["miles"] for item in balances),
            demo_mode=app.config["DEMO_MODE"],
            app_version=APP_VERSION,
        )

    @app.get("/api/offers")
    def get_offers():
        kind = request.args.get("kind", "flight")
        origin = request.args.get("origin", "").strip().lower()
        destination = request.args.get("destination", "").strip().lower()
        sort = request.args.get("sort", "value")

        if kind not in {"flight", "hotel"}:
            return jsonify_error("Tipo de oferta invalido."), 400
        if sort not in {"value", "miles", "cash"}:
            return jsonify_error("Ordenacao invalida."), 400

        results = [offer for offer in SAMPLE_OFFERS if offer.kind == kind] if app.config["DEMO_MODE"] else []
        if origin:
            results = [offer for offer in results if matches_search(offer, origin)]
        if destination:
            results = [offer for offer in results if matches_search(offer, destination)]

        if sort == "miles":
            results.sort(key=lambda item: item.miles_price)
        elif sort == "cash":
            results.sort(key=lambda item: item.cash_price)
        else:
            results.sort(key=lambda item: item.cents_per_mile, reverse=True)

        message = "Ofertas demonstrativas." if app.config["DEMO_MODE"] else (
            "Nenhuma oferta local. Use a pesquisa assistida e informe os valores reais na calculadora."
        )
        return jsonify({
            "count": len(results),
            "offers": [offer.to_dict() for offer in results],
            "demo_mode": app.config["DEMO_MODE"],
            "message": message,
        })

    @app.post("/api/transfer/quote")
    def transfer_quote():
        try:
            payload = json_object()
            amount = integer(payload, "amount")
            bonus_percent = decimal(payload, "bonus_percent")
        except ValueError as error:
            return bad_request(error)

        if amount < 1000:
            return jsonify_error("A transferencia minima e de 1.000 milhas."), 400
        if not 0 <= bonus_percent <= 500:
            return jsonify_error("O bonus deve estar entre 0% e 500%."), 400

        multiplier = Decimal("1") + Decimal(str(bonus_percent)) / Decimal("100")
        received = int(Decimal(amount) * multiplier)
        return jsonify({
            "sent": amount,
            "received": received,
            "bonus_percent": bonus_percent,
            "estimated_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        })

    @app.post("/api/miles/calculate")
    def miles_calculation():
        try:
            payload = json_object()
            result = calculate_miles(MilesCalculation(
                monthly_spend=decimal(payload, "monthly_spend"),
                dollar_rate=decimal(payload, "dollar_rate", 5.5),
                points_per_dollar=decimal(payload, "points_per_dollar", 1.0),
                transfer_bonus_percent=decimal(payload, "transfer_bonus_percent"),
                months=integer(payload, "months", 12),
                mile_value_per_thousand=decimal(payload, "mile_value_per_thousand"),
            ))
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.post("/api/miles/estimate-ticket")
    def ticket_miles_estimate():
        try:
            payload = json_object()
            result = estimate_ticket_miles(
                cash_price=decimal(payload, "cash_price"),
                mile_value_per_thousand=decimal(payload, "mile_value_per_thousand") if payload.get("mile_value_per_thousand") not in (None, "") else None,
                taxes=decimal(payload, "taxes"),
                route_region=text(payload, "route_region", DEFAULT_ROUTE_REGION),
                cabin=text(payload, "cabin", DEFAULT_CABIN),
            )
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.get("/api/award-tables")
    def award_tables():
        return jsonify(serialize_award_tables())

    @app.get("/api/award-tables/route-search")
    def award_tables_route_search():
        try:
            limit = integer({"limit": request.args.get("limit", 12)}, "limit")
        except ValueError as error:
            return bad_request(error)
        return jsonify(search_programs_for_route(
            query=request.args.get("query", ""),
            route_region=request.args.get("route_region", DEFAULT_ROUTE_REGION),
            cabin=request.args.get("cabin", DEFAULT_CABIN),
            limit=limit,
        ))


def jsonify_error(message: str):
    from flask import jsonify
    return jsonify({"error": message})