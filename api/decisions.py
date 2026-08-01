"""Rotas de decisão de resgate e recomendação de programas.

Engloba o motor de decisão de milhas, carros, hotéis, compras e a
recomendação de programas de fidelidade com playbooks.
"""

from __future__ import annotations

from flask import jsonify, request

from api.util import (
    bad_request,
    boolean,
    decimal,
    integer,
    json_object,
    object_list,
    optional_decimal,
    text,
)
from decision_engine import BENCHMARKS, DecisionInput, analyze_redemption
from program_advisor import ProgramAdviceInput, ProgramQuote, rank_programs, suggest_research_programs
from hotel_engine import HotelDecisionInput, analyze_hotel
from car_rental_engine import CarRentalDecisionInput, analyze_car_rental
from card_engine import CardCpmInput, analyze_card_cpm
from shopping_engine import ShoppingRedemptionInput, analyze_shopping_redemption
from milhas_playbook import ADVANCED_PLAYBOOK_BASE, redemption_playbook, hotel_playbook
from knowledge_base import (
    AWARD_SEARCH_GUIDE,
    KNOWLEDGE_SOURCES,
    PROGRAM_RESEARCH_BASE,
    PUBLIC_RULE_VALIDATION,
    TERMS_GLOSSARY,
    VALUE_GENERATION_BASE,
)
from catalog import loyalty_catalog, search_tool_catalog
from metasearch import CashQuote, MetaSearchInput, build_search_plan
from miles_calculator import estimate_ticket_miles
from award_tables import DEFAULT_CABIN, DEFAULT_ROUTE_REGION


def add_flight_comparisons(result: dict, payload: dict) -> None:
    route_region = text(payload, "route_region", DEFAULT_ROUTE_REGION)
    cabin = text(payload, "travel_class", DEFAULT_CABIN)
    mile_value = optional_decimal(payload, "mile_value_per_thousand")
    for flight in result.get("flights", []):
        price = flight.get("price")
        if not price:
            continue
        estimate = estimate_ticket_miles(float(price), mile_value, route_region=route_region, cabin=cabin)
        flight["miles_estimate"] = estimate
        flight["comparison"] = {
            "cash_price": estimate["cash_price"],
            "estimated_miles": estimate["estimated_miles"],
            "estimated_value_cpm": estimate["value_cpm"],
            "mile_value_per_thousand": estimate["mile_value_per_thousand"],
            "decision_payload": {
                "cash_price": estimate["cash_price"],
                "miles_required": estimate["estimated_miles"],
                "taxes": 0,
                "acquisition_cost_cpm": 1.8,
                "category": "business" if cabin in {"business", "first"} else ("domestic" if route_region == "brazil" else "international"),
                "route_region": route_region,
                "cabin": cabin,
            },
        }


def register_decisions(app) -> None:
    @app.post("/api/decision")
    def decision():
        try:
            payload = json_object()
            analysis = analyze_redemption(DecisionInput(
                cash_price=decimal(payload, "cash_price"),
                miles_required=integer(payload, "miles_required"),
                taxes=decimal(payload, "taxes"),
                current_balance=integer(payload, "current_balance"),
                acquisition_cost_cpm=decimal(payload, "acquisition_cost_cpm"),
                transferable_points=integer(payload, "transferable_points"),
                transfer_bonus_percent=decimal(payload, "transfer_bonus_percent"),
                expires_in_days=integer(payload, "expires_in_days") if payload.get("expires_in_days") not in (None, "") else None,
                category=text(payload, "category", "domestic"),
                mixed_miles_required=integer(payload, "mixed_miles_required"),
                mixed_cash_amount=decimal(payload, "mixed_cash_amount"),
                card_name=text(payload, "card_name"),
                card_net_cost=decimal(payload, "card_net_cost"),
                card_benefit_value=decimal(payload, "card_benefit_value"),
                card_minimum_spend=decimal(payload, "card_minimum_spend"),
                card_period_points=integer(payload, "card_period_points"),
            ))
        except ValueError as error:
            return bad_request(error)
        result = analysis.to_dict()
        result["playbook"] = redemption_playbook(payload, result)
        return jsonify(result)

    @app.post("/api/shopping/decision")
    def shopping_decision():
        try:
            payload = json_object()
            analysis = analyze_shopping_redemption(ShoppingRedemptionInput(
                cash_value=decimal(payload, "cash_value"),
                miles_required=integer(payload, "miles_required"),
                cash_copay=decimal(payload, "cash_copay"),
                shipping_cost=decimal(payload, "shipping_cost"),
                acquisition_cost_cpm=decimal(payload, "acquisition_cost_cpm"),
                minimum_value_cpm=decimal(payload, "minimum_value_cpm", 1.2),
            ))
        except ValueError as error:
            return bad_request(error)
        return jsonify(analysis.to_dict())

    @app.post("/api/programs/recommendation")
    def program_recommendation():
        try:
            payload = json_object()
            region = text(payload, "region", "brazil")
            goal = text(payload, "goal", "lowest_points")
            quotes = [ProgramQuote(
                program=text(item, "program"),
                miles_required=integer(item, "miles_required"),
                current_balance=integer(item, "current_balance"),
                bonus_percent=decimal(item, "bonus_percent"),
            ) for item in object_list(payload, "quotes")]
            rankings = rank_programs(ProgramAdviceInput(
                region=region,
                goal=goal,
                bank_points=integer(payload, "bank_points"),
                quotes=quotes,
            ))
        except ValueError as error:
            return bad_request(error)
        alternatives = suggest_research_programs(region, goal)
        return jsonify({
            "rankings": [ranking.to_dict() for ranking in rankings],
            "research_alternatives": alternatives,
        })

    @app.get("/api/knowledge")
    def knowledge():
        return jsonify({
            "benchmarks": BENCHMARKS,
            "award_search": AWARD_SEARCH_GUIDE,
            "advanced_playbook": ADVANCED_PLAYBOOK_BASE,
            "program_research": PROGRAM_RESEARCH_BASE,
            "public_rule_validation": PUBLIC_RULE_VALIDATION,
            "terms_glossary": TERMS_GLOSSARY,
            "value_generation": VALUE_GENERATION_BASE,
            "sources": KNOWLEDGE_SOURCES,
        })

    @app.post("/api/hotels/decision")
    def hotel_decision():
        try:
            payload = json_object()
            result = analyze_hotel(HotelDecisionInput(
                cash_total=decimal(payload, "cash_total"),
                nights=integer(payload, "nights"),
                points_per_night=integer(payload, "points_per_night"),
                point_cost_cpm=decimal(payload, "point_cost_cpm"),
                taxes_on_points=decimal(payload, "taxes_on_points"),
                cash_taxes_fees=decimal(payload, "cash_taxes_fees"),
                resort_fee_total=decimal(payload, "resort_fee_total"),
                cashback_percent=decimal(payload, "cashback_percent"),
                cash_points_earned=integer(payload, "cash_points_earned"),
                earned_point_value_cpm=decimal(payload, "earned_point_value_cpm"),
                status_benefit_value=decimal(payload, "status_benefit_value"),
                breakfast_value=decimal(payload, "breakfast_value"),
                upgrade_value=decimal(payload, "upgrade_value"),
                late_checkout_value=decimal(payload, "late_checkout_value"),
                fifth_night_free=boolean(payload, "fifth_night_free"),
                booking_channel=text(payload, "booking_channel", "direct"),
                alternative_cash_total=decimal(payload, "alternative_cash_total"),
                alternative_cash_taxes_fees=decimal(payload, "alternative_cash_taxes_fees"),
                alternative_refundable=boolean(payload, "alternative_refundable", True),
                non_refundable=boolean(payload, "non_refundable"),
                cancellation_risk_value=decimal(payload, "cancellation_risk_value"),
                points_refundable=boolean(payload, "points_refundable", True),
            ))
        except ValueError as error:
            return bad_request(error)
        result["playbook"] = hotel_playbook(payload, result)
        return jsonify(result)

    @app.post("/api/cars/decision")
    def car_rental_decision():
        try:
            payload = json_object()
            result = analyze_car_rental(CarRentalDecisionInput(
                cash_base_total=decimal(payload, "cash_base_total"),
                days=integer(payload, "days"),
                points_required=integer(payload, "points_required"),
                point_cost_cpm=decimal(payload, "point_cost_cpm"),
                cash_taxes_fees=decimal(payload, "cash_taxes_fees"),
                points_taxes_fees=decimal(payload, "points_taxes_fees"),
                insurance_per_day=decimal(payload, "insurance_per_day"),
                additional_driver_total=decimal(payload, "additional_driver_total"),
                fuel_estimate=decimal(payload, "fuel_estimate"),
                parking_tolls=decimal(payload, "parking_tolls"),
                cashback_percent=decimal(payload, "cashback_percent"),
                cash_points_earned=integer(payload, "cash_points_earned"),
                earned_point_value_cpm=decimal(payload, "earned_point_value_cpm"),
                card_benefit_value=decimal(payload, "card_benefit_value"),
                expected_km=integer(payload, "expected_km"),
                included_km=integer(payload, "included_km"),
                excess_km_rate=decimal(payload, "excess_km_rate"),
                unlimited_mileage=boolean(payload, "unlimited_mileage", True),
                booking_channel=text(payload, "booking_channel", "direct"),
            ))
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)

    @app.post("/api/cards/cpm")
    def card_cpm():
        try:
            payload = json_object()
            result = analyze_card_cpm(CardCpmInput(
                card_id=text(payload, "card_id"),
                monthly_spend=decimal(payload, "monthly_spend"),
                months=integer(payload, "months", 12),
                dollar_rate=decimal(payload, "dollar_rate", 5.5),
                annual_fee=optional_decimal(payload, "annual_fee"),
                benefit_value=decimal(payload, "benefit_value"),
                earning_rate=optional_decimal(payload, "earning_rate"),
                earning_unit=text(payload, "earning_unit") if payload.get("earning_unit") not in (None, "") else None,
                minimum_spend=optional_decimal(payload, "minimum_spend"),
                annual_fee_discount_percent=optional_decimal(payload, "annual_fee_discount_percent"),
                discount_months=integer(payload, "discount_months") if payload.get("discount_months") not in (None, "") else None,
                use_catalog_benefits=boolean(payload, "use_catalog_benefits", True),
                transfer_bonus_percent=decimal(payload, "transfer_bonus_percent"),
                mile_value_per_thousand=decimal(payload, "mile_value_per_thousand", 20),
            ))
        except ValueError as error:
            return bad_request(error)
        return jsonify(result)