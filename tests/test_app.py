from app import app
import json

import serpapi_flights

from decision_engine import DecisionInput, analyze_redemption
from program_advisor import ProgramAdviceInput, ProgramQuote, rank_programs, suggest_research_programs
from metasearch import CashQuote, MetaSearchInput, build_route_search_url, build_search_plan, build_seats_aero_url, build_source_search_urls, build_unified_search_sources
from parallel_metasearch import ParallelSearchResults, ScrapeResult
from hotel_engine import HotelDecisionInput, analyze_hotel
from shopping_engine import ShoppingRedemptionInput, analyze_shopping_redemption
from car_rental_engine import CarRentalDecisionInput, analyze_car_rental
from airport_data import search_airports
from card_engine import CardCpmInput, analyze_card_cpm
from card_database import card_database_info, cards_path, list_cards, reset_card_database
from catalog import LOYALTY_PROGRAMS, loyalty_catalog, search_tool_catalog
from hotel_networks import list_hotel_networks, recommend_hotel_networks
from hotel_database import hotel_database_summary, list_hotel_programs
from hotel_properties import hotel_properties_summary, list_hotel_properties
from airline_data import search_airlines
from promotion_store import add_promotion, delete_promotion, list_promotions
from serpapi_flights import FlightSearch, airport_code, load_api_key, normalize_response
from miles_calculator import MilesCalculation, calculate_miles, estimate_ticket_miles
from search_history import create_decision_input
from web_scraping import _extract_items, validate_public_https_url
from award_bot import AwardBotRequest, _search_urls_for_request, bot_status
from assisted_search import extraction_metadata, route_airlines_for, route_profile, search_strategy, source_capability
from award_tables import search_programs_for_route
from scraper_stealth import StealthScrapeRequest


def test_home_page():
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "MilhaCerta" in html
    assert "Entrar no MilhaCerta" in html
    assert "Novo usuario" in html
    assert "Ja tenho usuario" in html
    assert "PAINEL DE DECISAO" in html
    assert "Termos, siglas, busca e geracao de valor" in html
    assert "Como gerar valor em cada programa" in html
    assert "value-program-grid" in html
    assert "Mapa essencial" in html
    assert "ESTIMATIVA AUTOMATICA" in html
    assert "CATALOGO ACOPLADO" in html
    assert "CALCULO DE CPM" in html
    assert "BOOKING NO PROGRAMA" in html
    assert "Abra a emissao com dados preenchidos" in html
    assert "PARCERIAS AEREAS" in html
    assert "GRU ou Sao Paulo" in html
    assert "9 adultos" in html
    assert "Usuario local" in html
    assert "Usuario ou email" in html
    assert "Adicionar usuario" in html
    assert "Criar usuario" in html
    assert "Como calcular CPM" in html
    assert "Quando transferir" in html
    assert "Sweet spot" in html
    assert "TABELAS POR COMPANHIA" in html
    assert "BUSCA POR TRECHO" in html
    assert "program-balance-board" in html
    assert "Valor do milheiro para estimar" in html
    assert "Comparador rapido" in html
    assert "CARTOES E CPM" in html
    assert "Custo automatico de pontos" in html
    assert "CARTEIRA REAL" in html
    assert "HISTORICO" in html
    assert "ALERTAS" in html
    assert "Controle financeiro integrado" in html
    assert "Pesquisar hoteis" in html
    assert "hotel-selector-form" in html
    assert "selected-hotel-context" in html
    assert "Cartoes e milhas" not in html
    assert "/fina/" not in html


def test_flight_offers_are_sorted_by_value():
    original = app.config["DEMO_MODE"]
    try:
        app.config["DEMO_MODE"] = True
        client = app.test_client()
        response = client.get("/api/offers?kind=flight&sort=value")
        data = response.get_json()
        values = [offer["cents_per_mile"] for offer in data["offers"]]
        assert response.status_code == 200
        assert values == sorted(values, reverse=True)
    finally:
        app.config["DEMO_MODE"] = original


def test_offer_search_ignores_punctuation():
    original = app.config["DEMO_MODE"]
    try:
        app.config["DEMO_MODE"] = True
        client = app.test_client()
        response = client.get("/api/offers?kind=flight&origin=Sao+Paulo,+GRU&destination=Recife,+REC")
        assert response.status_code == 200
        assert response.get_json()["count"] == 2
    finally:
        app.config["DEMO_MODE"] = original


def test_offers_are_empty_outside_demo_mode():
    original = app.config["DEMO_MODE"]
    try:
        app.config["DEMO_MODE"] = False
        response = app.test_client().get("/api/offers?kind=flight")
        assert response.status_code == 200
        assert response.get_json()["offers"] == []
        assert response.get_json()["demo_mode"] is False
    finally:
        app.config["DEMO_MODE"] = original


def test_transfer_quote_applies_top_bonus():
    client = app.test_client()
    response = client.post("/api/transfer/quote", json={"amount": 20000, "bonus_percent": 30})
    assert response.status_code == 200
    assert response.get_json()["received"] == 26000


def test_transfer_rejects_small_amount():
    client = app.test_client()
    response = client.post("/api/transfer/quote", json={"amount": 500})
    assert response.status_code == 400


def test_post_endpoints_reject_non_object_json():
    client = app.test_client()
    response = client.post("/api/decision", json=[])
    assert response.status_code == 400
    assert "objeto JSON" in response.get_json()["error"]


def test_transfer_uses_informed_bonus_not_amount():
    client = app.test_client()
    response = client.post("/api/transfer/quote", json={"amount": 50000, "bonus_percent": 10})
    assert response.status_code == 200
    assert response.get_json()["received"] == 55000


def test_miles_calculation_includes_transfer_bonus_and_value():
    result = calculate_miles(MilesCalculation(
        monthly_spend=5500,
        dollar_rate=5.5,
        points_per_dollar=2,
        transfer_bonus_percent=50,
        months=12,
        mile_value_per_thousand=20,
    ))
    assert result["monthly_base_points"] == 2000
    assert result["period_miles"] == 36000
    assert result["estimated_value"] == 720


def test_miles_calculation_matches_card_statement_formula():
    result = calculate_miles(MilesCalculation(
        monthly_spend=10000,
        dollar_rate=5.15,
        points_per_dollar=3,
        months=1,
    ))
    assert round(result["monthly_base_points"]) == 5825
    assert result["monthly_miles"] == result["monthly_base_points"]


def test_miles_calculation_api():
    response = app.test_client().post("/api/miles/calculate", json={
        "monthly_spend": 1000,
        "dollar_rate": 5,
        "points_per_dollar": 2,
        "transfer_bonus_percent": 100,
        "months": 1,
    })
    assert response.status_code == 200
    assert response.get_json()["period_miles"] == 800


def test_card_catalog_is_linked_to_loyalty_catalog(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    loyalty_ids = {program_id for program_id, *_rest in LOYALTY_PROGRAMS}
    cards = list_cards()
    assert cards
    assert {"latam_pass", "azul_fidelidade", "smiles"} <= {card["linked_program_id"] for card in cards}
    assert {card["linked_program_id"] for card in cards} <= loyalty_ids


def test_card_database_is_created_from_seed(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    reset_card_database()
    cards = list_cards()
    info = card_database_info()
    assert cards_path().exists()
    assert info["count"] == len(cards)
    assert len(cards) >= 100
    latam = next(card for card in cards if card["id"] == "itau_latam_pass_black")
    assert latam["fee_policy"]["minimum_spend"] > 0
    assert latam["benefits"]
    assert latam["source_program"] == "LATAM Pass"
    assert latam["source_url"].startswith("https://")
    assert any("LATAM" in benefit["label"] or "upgrade" in benefit["label"].lower() for benefit in latam["benefits"])
    assert all(0 <= benefit["cash_equivalent_factor"] <= 1 for benefit in latam["benefits"])
    assert any(benefit["valuation_basis"] for benefit in latam["benefits"])
    azul = next(card for card in cards if card["id"] == "itau_azul_infinite")
    assert azul["source_program"] == "Azul Fidelidade"
    assert any("Azul" in benefit["label"] or "Bagagem" in benefit["label"] for benefit in azul["benefits"])
    revolut = next(card for card in cards if card["id"] == "revolut_ultra_credit")
    assert revolut["linked_program_id"] == "revpoints"
    assert revolut["earning_unit"] == "USD"
    assert revolut["earning_rate"] == 3.0
    assert revolut["source_program"] == "Revolut Brasil / RevPoints"
    assert revolut["source_url"] == "https://www.revolut.com/pt-BR/credit-cards/"
    assert any("Qatar" in benefit["label"] and "Iberia" in benefit["label"] for benefit in revolut["benefits"])
    xp = next(card for card in cards if card["id"] == "xp_infinite")
    assert xp["source_program"] == "XP Visa Infinite"
    assert xp["source_url"] == "https://www.xpi.com.br/produtos/cartao-de-credito/"
    assert any(benefit["id"] == "xp_investback" for benefit in xp["benefits"])
    assert any(benefit["id"] == "visa_concierge" for benefit in xp["benefits"])
    novas_fontes = {
        "azul_skyline": "https://www.voeazul.com.br/br/pt/programa-fidelidade/azul-itau",
        "banestes_absoluto": "https://ri.banestes.com.br/o-banestes/a-companhia",
        "porto_bank_visa_infinite": "https://www.portoseguro.com.br/cartao-de-credito/visa",
        "sicoob_zenith": "https://www.sicoob.com.br/web/sicoob/visa-zenith",
        "xp_legacy": "https://www.xpi.com.br/produtos/cartao-de-credito/",
    }
    for card_id, source_url in novas_fontes.items():
        card = next(item for item in cards if item["id"] == card_id)
        assert card["source_url"] == source_url
        assert card["source_program"]


def test_existing_card_database_gets_official_benefits(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    path = cards_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": "milhacerta.cards.v1",
        "version": 1,
        "updated_at": "2026-06-01T00:00:00",
        "cards": [{
            "id": "itau_azul_infinite",
            "name": "Azul Itau Visa Infinite",
            "issuer": "Itau",
            "network": "Visa",
            "tier": "Infinite",
            "linked_program_id": "azul_fidelidade",
            "linked_program": "Azul Fidelidade",
            "earning_rate": 3,
            "earning_unit": "USD",
            "annual_fee": 1200,
            "benefit_value": 0,
            "transfer_partners": ["azul_fidelidade"],
            "notes": "",
            "benefits": [{"id": "co_branded_travel", "label": "Beneficios Azul Fidelidade", "estimated_value": 240}],
        }],
    }), encoding="utf-8")
    cards = list_cards()
    azul = next(card for card in cards if card["id"] == "itau_azul_infinite")
    assert azul["source_url"] == "https://www.voeazul.com.br/br/pt/programa-fidelidade/azul-itau"
    assert all(benefit["id"] != "co_branded_travel" for benefit in azul["benefits"])
    assert any(benefit["id"] == "azul_10_discount" for benefit in azul["benefits"])
    assert any(card["id"] == "itau_azul_gold" for card in cards)


def test_card_database_status_api(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    response = app.test_client().get("/api/cards/database")
    data = response.get_json()
    assert response.status_code == 200
    assert data["count"] >= 20
    assert data["path"].endswith("cards.json")


def test_card_cpm_uses_catalog_defaults_and_bonus(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    result = analyze_card_cpm(CardCpmInput(
        card_id="itau_latam_pass_black",
        monthly_spend=11000,
        months=12,
        dollar_rate=5.5,
        transfer_bonus_percent=100,
    ))
    assert result["period_points"] == 168000
    assert result["acquisition_cost_cpm"] < 1
    assert result["catalog_benefits"]["total_value"] > 0
    assert result["catalog_benefits"]["total_nominal_value"] > result["catalog_benefits"]["total_value"]
    assert result["fee_discount"]["minimum_spend"] > 0
    assert result["fee_discount"]["next_discount_gap"] == 9000
    assert result["suggested_wallet_item"]["program"] == "LATAM Pass"
    assert any("fator conservador" in warning for warning in result["warnings"])


def test_card_cpm_api(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    response = app.test_client().post("/api/cards/cpm", json={
        "card_id": "bb_smiles_infinite",
        "monthly_spend": 10000,
        "months": 12,
        "dollar_rate": 5,
        "benefit_value": 300,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["card"]["linked_program_id"] == "smiles"
    assert data["acquisition_cost_cpm"] >= 0
    assert data["decision_context"]["card_name"] == "GOL Smiles Banco do Brasil Visa Infinite"


def test_revolut_ultra_credit_cpm_uses_brazil_source_rate(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    result = analyze_card_cpm(CardCpmInput(
        card_id="revolut_ultra_credit",
        monthly_spend=6000,
        months=12,
        dollar_rate=6.0,
    ))
    assert result["card"]["earning_unit"] == "USD"
    assert result["period_points"] == 36000
    assert result["card"]["source_url"] == "https://www.revolut.com/pt-BR/credit-cards/"


def test_decision_api_explains_card_context():
    response = app.test_client().post("/api/decision", json={
        "cash_price": 1500,
        "miles_required": 25000,
        "taxes": 50,
        "current_balance": 30000,
        "acquisition_cost_cpm": 1.2,
        "card_name": "LATAM Pass Itau Mastercard Black",
        "card_net_cost": 720,
        "card_benefit_value": 600,
        "card_minimum_spend": 20000,
        "card_period_points": 120000,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert any("LATAM Pass Itau Mastercard Black" in reason for reason in data["reasons"])


def test_decision_api_adds_avios_and_revolut_playbook():
    response = app.test_client().post("/api/decision", json={
        "cash_price": 9000,
        "miles_required": 50000,
        "taxes": 500,
        "current_balance": 30000,
        "acquisition_cost_cpm": 2,
        "transferable_points": 25000,
        "transfer_bonus_percent": 0,
        "category": "business",
        "route_region": "europe",
        "cabin": "business",
        "decision_program": "iberia_plus",
        "decision_pricing_model": "fixed",
    })
    data = response.get_json()
    assert response.status_code == 200
    assert "playbook" in data
    assert {"avios", "fixed_table"} <= set(data["playbook"]["flags"])
    assert any(item["id"] == "avios_ecosystem" for item in data["playbook"]["opportunities"])
    assert any(item["id"] == "revolut_completion" for item in data["playbook"]["opportunities"])


def test_ticket_price_is_estimated_in_miles():
    result = estimate_ticket_miles(1500, mile_value_per_thousand=20, taxes=50)
    assert result["estimated_miles"] == 72500
    assert result["value_cpm"] == 2


def test_ticket_miles_estimate_api():
    response = app.test_client().post("/api/miles/estimate-ticket", json={
        "cash_price": 1200,
        "mile_value_per_thousand": 24,
    })
    assert response.status_code == 200
    assert response.get_json()["estimated_miles"] == 50000


def test_ticket_miles_default_uses_award_tables():
    result = estimate_ticket_miles(1500, taxes=50)
    assert result["estimated_miles"] < 35000
    assert result["mile_value_per_thousand"] > 50
    names = {item["name"] for item in result["program_estimates"]}
    assert {"Smiles", "LATAM Pass", "Azul Fidelidade", "British Airways Executive Club"} <= names


def test_award_tables_api_includes_fixed_dynamic_and_avios():
    response = app.test_client().get("/api/award-tables")
    data = response.get_json()
    assert response.status_code == 200
    programs = {item["program"]: item for item in data["programs"]}
    assert programs["smiles"]["dynamic_bands"]["brazil:economy"]["reference"] == 16000
    assert programs["executive_club"]["fixed_bands"]["europe:business"]["reference"] == 85000
    assert "fixed" in programs["iberia_plus"]["pricing_models"]
    assert "Qatar Airways" in programs["executive_club"]["partners"]["airlines"]
    assert programs["ita_volare"]["partners"]["alliance"] == "ITA Airways / SkyTeam"


def test_award_tables_cover_all_airline_loyalty_programs():
    data = app.test_client().get("/api/award-tables").get_json()
    table_programs = {item["program"] for item in data["programs"]}
    catalog_airlines = {program_id for program_id, _name, category, _country, _owner in LOYALTY_PROGRAMS if category == "airline"}
    assert catalog_airlines <= table_programs


def test_route_search_suggests_relevant_award_programs():
    result = search_programs_for_route("GRU REC GOL", route_region="brazil", cabin="economy", limit=5)
    programs = [item["program"] for item in result["items"]]
    assert "smiles" in programs
    assert result["items"][0]["dynamic"]["reference"] > 0


def test_route_search_api():
    response = app.test_client().get("/api/award-tables/route-search?query=TAP+Europa&route_region=europe&cabin=business")
    data = response.get_json()
    assert response.status_code == 200
    assert any(item["program"] == "tap_miles_go" for item in data["items"])
    assert data["route_region"] == "europe"


def test_catalog_allows_ita_with_city_alias():
    results = loyalty_catalog("airline", "ita roma")
    assert any(item["id"] == "ita_volare" for item in results)


def test_catalog_allows_tap_miles_go_with_portuguese_alias():
    results = loyalty_catalog("airline", "miles e go")
    assert any(item["id"] == "tap_miles_go" for item in results)


def test_airline_catalog_allows_ita_with_city_alias():
    results = search_airlines("ita roma", active="all", limit=20)
    assert any(item["name"] == "ITA Airways" and item["programs"][0]["id"] == "ita_volare" for item in results["airlines"])


def test_flight_search_includes_miles_estimate(monkeypatch):
    monkeypatch.setattr("app.search_google_flights", lambda search: {
        "flights": [{"price": 1000, "currency": "BRL"}],
    })
    response = app.test_client().post("/api/flights/search", json={
        "origin": "GRU",
        "destination": "REC",
        "outbound_date": "2026-08-20",
        "adults": 1,
        "travel_class": "economy",
        "mile_value_per_thousand": 20,
    })
    assert response.status_code == 200
    assert response.get_json()["flights"][0]["miles_estimate"]["estimated_miles"] == 50000
    assert response.get_json()["flights"][0]["comparison"]["estimated_miles"] == 50000
    assert response.get_json()["flights"][0]["comparison"]["decision_payload"]["cash_price"] == 1000
    assert response.get_json()["flights"][0]["comparison"]["decision_payload"]["route_region"] == "brazil"
    assert response.get_json()["flights"][0]["comparison"]["decision_payload"]["category"] == "domestic"


def test_flight_search_marks_business_cabin_as_business(monkeypatch):
    monkeypatch.setattr("app.search_google_flights", lambda search: {
        "flights": [{"price": 2200, "currency": "BRL"}],
    })
    response = app.test_client().post("/api/flights/search", json={
        "origin": "GRU",
        "destination": "LIS",
        "outbound_date": "2026-08-20",
        "adults": 1,
        "travel_class": "business",
        "route_region": "europe",
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["flights"][0]["comparison"]["decision_payload"]["category"] == "business"
    assert data["flights"][0]["comparison"]["decision_payload"]["cabin"] == "business"
    assert data["flights"][0]["comparison"]["decision_payload"]["route_region"] == "europe"


def test_scraping_extracts_flight_prices_miles_and_promotions():
    flight = _extract_items(["Oferta GRU REC", "por R$ 1.234,56", "ou 25.000 milhas"], "flight")
    promotion = _extract_items(["Livelo para Smiles", "100% de bÃ´nus", "atÃ© domingo"], "promotion")
    assert any(item["cash_price"] == 1234.56 for item in flight)
    assert any(item["miles"] == 25000 for item in flight)
    assert promotion[0]["bonus_percent"] == 100


def test_scraping_rejects_local_urls():
    try:
        validate_public_https_url("https://127.0.0.1/private")
    except ValueError as error:
        assert "locais" in str(error)
    else:
        raise AssertionError("URL local deveria ser rejeitada")


def test_offers_reject_invalid_filter():
    client = app.test_client()
    assert client.get("/api/offers?kind=car").status_code == 400


def test_parallel_search_returns_stable_internal_error(monkeypatch, caplog):
    def fail(**kwargs):
        raise RuntimeError("detail that must not leak")

    monkeypatch.setattr("app.parallel_metasearch", fail)
    with caplog.at_level("ERROR"):
        response = app.test_client().post("/api/parallel-search", json={
            "kind": "flight",
            "origin": "GRU",
            "destination": "REC",
            "departure_date": "2026-08-20",
            "travelers": 1,
            "search_urls": {"google_flights": "https://example.com"},
        })
    assert response.status_code == 500
    assert "detail that must not leak" not in response.get_data(as_text=True)
    assert "detail that must not leak" not in caplog.text
    assert "Traceback" not in caplog.text


def test_engine_recommends_miles_for_high_value_redemption():
    result = analyze_redemption(DecisionInput(
        cash_price=1500,
        miles_required=25000,
        taxes=50,
        current_balance=30000,
        acquisition_cost_cpm=1.8,
        category="domestic",
    ))
    assert result.recommendation == "USE_MILES"
    assert result.cash_price == 1500
    assert result.miles_required == 25000
    assert result.redemption_value_cpm == 5.8
    assert result.estimated_savings == 1000


def test_engine_recommends_cash_for_weak_redemption():
    result = analyze_redemption(DecisionInput(
        cash_price=500,
        miles_required=40000,
        taxes=50,
        current_balance=50000,
        acquisition_cost_cpm=2,
    ))
    assert result.recommendation == "PAY_CASH"


def test_engine_calculates_transfer_with_bonus():
    result = analyze_redemption(DecisionInput(
        cash_price=1200,
        miles_required=30000,
        taxes=50,
        current_balance=10000,
        transferable_points=10000,
        transfer_bonus_percent=100,
    ))
    assert result.recommendation == "TRANSFER_AND_USE"
    assert result.points_to_transfer == 10000


def test_engine_can_recommend_miles_and_cash():
    result = analyze_redemption(DecisionInput(
        cash_price=2000,
        miles_required=80000,
        taxes=100,
        current_balance=30000,
        acquisition_cost_cpm=2,
        mixed_miles_required=25000,
        mixed_cash_amount=700,
    ))
    assert result.recommendation == "USE_MILES_AND_CASH"
    assert result.mixed_effective_cost == 1200


def test_decision_api_validates_payload():
    client = app.test_client()
    response = client.post("/api/decision", json={"cash_price": 100, "miles_required": 0})
    assert response.status_code == 400


def test_daily_compare_orders_fixed_and_dynamic_quotes(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    response = app.test_client().post("/api/daily/compare", json={
        "route": "GRU -> REC",
        "travel_date": "2026-09-10",
        "cash_price": 1500,
        "taxes": 50,
        "mile_value_per_thousand": 20,
        "quotes": [
            {"program": "Programa Dinamico", "miles_required": 40000, "pricing_model": "dynamic", "fees": 50},
            {"program": "Tabela Fixa", "miles_required": 25000, "pricing_model": "fixed", "fees": 50},
        ],
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["estimated_miles"] == 72500
    assert data["best_option"]["program"] == "Tabela Fixa"
    assert data["options"][0]["label"] == "Tabela fixa"
    assert data["playbook"]["opportunities"]
    assert data["history_id"]


def test_daily_history_and_wallet_are_persisted(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    client = app.test_client()
    wallet_response = client.post("/api/wallet", json={
        "program": "Smiles",
        "miles": 12000,
        "expires_on": "2026-07-10",
        "cost_cpm": 1.4,
    })
    assert wallet_response.status_code == 201
    wallet = client.get("/api/wallet").get_json()
    assert wallet["total_miles"] == 12000
    assert wallet["items"][0]["program"] == "Smiles"
    assert wallet["items"][0]["profile"] == "Principal"
    assert wallet["items"][0]["account_type"] == "program"
    history = client.get("/api/daily/history").get_json()
    assert history["count"] == 0


def test_wallet_supports_profiles_and_bank_balances(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    client = app.test_client()
    profile = client.post("/api/profiles", json={"name": "Familia"})
    assert profile.status_code == 201
    response = client.post("/api/wallet", json={
        "profile": "Familia",
        "account_type": "bank",
        "program": "Livelo",
        "miles": 40000,
        "cost_cpm": 1.2,
    })
    assert response.status_code == 201
    wallet = client.get("/api/wallet?profile=Familia").get_json()
    assert wallet["total_miles"] == 40000
    assert wallet["totals_by_type"]["bank"] == 40000
    assert wallet["items"][0]["profile"] == "Familia"
    assert client.get("/api/wallet?profile=Principal").get_json()["items"] == []
    profiles = client.get("/api/profiles").get_json()["profiles"]
    assert any(item["name"] == "Familia" and item["username"] == "Familia" for item in profiles)


def test_profiles_support_local_user_email_and_password(tmp_path, monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    client = app.test_client()
    created = client.post("/api/profiles", json={
        "name": "Paulo",
        "username": "paulo",
        "email": "paulo@example.com",
        "password": "segredo1",
    })
    data = created.get_json()
    assert created.status_code == 201
    assert data["name"] == "Paulo"
    assert data["email"] == "paulo@example.com"
    assert data["has_password"] is True
    assert "password" not in data

    login = client.post("/api/profiles/login", json={"identifier": "paulo@example.com", "password": "segredo1"})
    assert login.status_code == 200
    assert login.get_json()["name"] == "Paulo"

    bad_login = client.post("/api/profiles/login", json={"identifier": "paulo", "password": "errada"})
    assert bad_login.status_code == 400


def test_daily_alerts_include_wallet_expiration(tmp_path, monkeypatch):
    from datetime import date, timedelta
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    expires = (date.today() + timedelta(days=10)).isoformat()
    client = app.test_client()
    client.post("/api/wallet", json={"program": "LATAM Pass", "miles": 5000, "expires_on": expires})
    response = client.get("/api/alerts")
    data = response.get_json()
    assert response.status_code == 200
    assert any(item["type"] == "wallet_expiration" for item in data["alerts"])


def test_program_ranking_accounts_for_transfer_bonus():
    rankings = rank_programs(ProgramAdviceInput(
        region="brazil",
        goal="lowest_points",
        bank_points=20000,
        quotes=[
            ProgramQuote("smiles", miles_required=30000, bonus_percent=100),
            ProgramQuote("latam_pass", miles_required=28000, bonus_percent=20),
            ProgramQuote("azul_fidelidade", miles_required=35000, bonus_percent=50),
        ],
    ))
    assert rankings[0].program == "smiles"
    assert rankings[0].points_to_transfer == 15000
    assert rankings[0].can_issue is True


def test_program_ranking_warns_against_speculative_transfer():
    result = rank_programs(ProgramAdviceInput(
        region="europe",
        goal="premium",
        bank_points=50000,
        quotes=[ProgramQuote("smiles", bonus_percent=100)],
    ))[0]
    assert any("especulativa" in warning for warning in result.warnings)


def test_program_recommendation_api():
    client = app.test_client()
    response = client.post("/api/programs/recommendation", json={
        "region": "south_america",
        "goal": "flexibility",
        "bank_points": 25000,
        "quotes": [{"program": "latam_pass", "miles_required": 20000, "bonus_percent": 0}],
    })
    assert response.status_code == 200
    assert response.get_json()["rankings"][0]["name"] == "LATAM Pass"


def test_program_recommendation_accepts_avios_programs():
    rankings = rank_programs(ProgramAdviceInput(
        region="europe",
        goal="lowest_points",
        bank_points=60000,
        quotes=[
            ProgramQuote("executive_club", miles_required=34000, bonus_percent=0),
            ProgramQuote("qatar_privilege_club", miles_required=52000, bonus_percent=30),
        ],
    ))
    assert rankings[0].program == "executive_club"
    assert rankings[0].can_issue is True


def test_research_programs_include_international_alternatives():
    suggestions = suggest_research_programs("europe", "premium")
    names = {item["name"] for item in suggestions}
    assert "Aeroplan" in names


def test_research_programs_include_odt_programs():
    suggestions = suggest_research_programs("south_america", "lowest_points", limit=8)
    names = {item["name"] for item in suggestions}
    assert "ConnectMiles" in names
    assert "Executive Club" in names


def test_metasearch_selects_lowest_cash_quote():
    plan = build_search_plan(MetaSearchInput(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2026-09-10",
        return_date="2026-09-17",
        quotes=[CashQuote("google_flights", 1200), CashQuote("ita_matrix", 1080)],
    ))
    assert plan["best_cash_quote"] == {"source_id": "ita_matrix", "price": 1080}
    assert plan["price_spread"] == 120
    assert "ita_matrix" in plan["search_urls"]
    assert "origin=GRU" in plan["search_urls"]["ita_matrix"]


def test_metasearch_builds_automatic_source_urls():
    urls = build_source_search_urls(MetaSearchInput(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2026-09-10",
        return_date="2026-09-17",
        travelers=2,
    ))
    assert {"google_flights", "ita_matrix", "airline_gol", "airline_latam", "airline_azul", "program_smiles", "program_latam_pass", "program_azul_fidelidade"}.issubset(urls)


def test_unified_search_sources_can_include_airline_catalog():
    sources = build_unified_search_sources(MetaSearchInput(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2026-09-10",
    ), include_airlines=True, airline_limit=10)
    assert any(source["id"] == "airline_gol" for source in sources)
    assert any(source["id"].startswith("airline_catalog_") for source in sources)


def test_unified_search_endpoint_declares_compliant_scraping():
    response = app.test_client().post("/api/search/unified", json={
        "kind": "flight",
        "origin": "GRU",
        "destination": "REC",
        "departure_date": "2026-09-10",
        "include_airlines": True,
        "airline_limit": 5,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["compliance"]["robots_txt"] is True
    assert data["compliance"]["bypass_supported"] is False
    assert "voos+de+GRU+para+REC" in data["search_urls"]["google_flights"]
    assert data["source_count"] >= len(data["plan"]["sources"])


def test_award_metasearch_uses_direct_programs_placeholder():
    urls = build_source_search_urls(MetaSearchInput(
        kind="award",
        origin="gru",
        destination="fco",
        departure_date="2026-09-10",
        travelers=2,
    ))
    assert urls == {"programs_direct": "#"}
    assert build_seats_aero_url("sao paulo", "roma", "2026-09-10", 1, "business").endswith("origin=SAO+PAULO&destination=ROMA&date=2026-09-10&adults=1&cabin=business")


def test_metasearch_auto_check_uses_generated_urls(monkeypatch):
    def fake_parallel(search_input, search_urls, max_workers=4):
        assert search_input.kind == "flight"
        assert "ita_matrix" in search_urls
        return ParallelSearchResults(
            kind="flight",
            total_sources=1,
            successful_scrapes=1,
            failed_scrapes=0,
            results=[ScrapeResult("ita_matrix", "ITA Matrix", True, {"items": [{"cash_price": 1234.56}]}, duration_ms=10)],
            quotes=[CashQuote("ita_matrix", 1234.56)],
            total_duration_ms=10,
        )

    monkeypatch.setattr("app.parallel_metasearch", fake_parallel)
    response = app.test_client().post("/api/metasearch/auto-check", json={
        "kind": "flight",
        "origin": "GRU",
        "destination": "REC",
        "departure_date": "2026-09-10",
        "return_date": "2026-09-17",
        "travelers": 1,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["best_quote"]["price"] == 1234.56
    assert "search_urls" in data


def test_metasearch_auto_check_rejects_award_values():
    response = app.test_client().post("/api/metasearch/auto-check", json={
        "kind": "award",
        "origin": "GRU",
        "destination": "EUR",
        "departure_date": "2026-09-10",
    })
    assert response.status_code == 400


def test_metasearch_rejects_invalid_date_range():
    client = app.test_client()
    response = client.post("/api/metasearch/plan", json={
        "kind": "hotel",
        "destination": "Recife",
        "departure_date": "2026-10-10",
        "return_date": "2026-10-01",
    })
    assert response.status_code == 400


def test_award_search_plan_uses_direct_programs_and_keeps_checklist():
    plan = build_search_plan(MetaSearchInput(
        kind="award",
        origin="GRU",
        destination="EUR",
        departure_date="2026-10-10",
    ))
    assert any(source["id"] == "programs_direct" for source in plan["sources"])
    assert any("Date Range" in item for item in plan["checklist"])
    assert any("Fare Class Viewer" in item for item in plan["checklist"])


def test_assisted_search_plan_exposes_strategy_and_reliability():
    plan = build_search_plan(MetaSearchInput(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2026-10-10",
    ))
    assert plan["strategy"]["title"] == "Dinheiro confiavel"
    assert plan["strategy"]["levels"][0]["name"] == "Links preenchidos"
    assert plan["sources"][0]["automation_level"] == "link_preenchido"
    assert plan["sources"][0]["reliability"] == "alta"
    assert {source["id"] for source in plan["sources"]} >= {"airline_gol", "airline_latam", "airline_azul", "program_smiles"}


def test_bot_status_exposes_source_matrix():
    status = bot_status()
    names = {item["name"] for item in status["source_matrix"]}
    assert "Google Voos" in names
    assert "ITA Matrix" in names
    assert "Smiles" in names
    assert status["javascript_stealth_supported"] is True


def test_assisted_search_capabilities_are_centralized():
    google = source_capability("google_flights")
    assert google.automation_level == "link_preenchido"
    assert google.reliability == "alta"

    unknown_program = source_capability("program_custom")
    assert unknown_program.automation_level == "bot_assistido"
    assert unknown_program.result_reading == "manual"


def test_assisted_search_extraction_metadata_is_deterministic():
    assert extraction_metadata("google_flights", "loaded", {"cash_price": 1200}, {})["extraction_confidence"] == "alta"
    assert extraction_metadata("google_flights", "partial", {"cash_price": 1200}, {})["extraction_confidence"] == "media"
    assert extraction_metadata("program_smiles", "loaded", {}, [{"step": "origem", "status": "ok"}])["extraction_status"] == "preenchido_sem_valor"
    assert extraction_metadata("program_smiles", "failed", {}, {})["extraction_confidence"] == "bloqueada"


def test_assisted_search_strategy_prioritizes_route():
    strategy = search_strategy("flight", "GRU", "REC")
    assert strategy["title"] == "Dinheiro confiavel"
    assert strategy["route_priority"][:2] == ["Google Voos", "ITA Matrix"]


def test_assisted_search_route_profile_uses_destination_not_any_airport_match():
    strategy = search_strategy("flight", "GRU", "FCO")
    assert strategy["route_profile"]["route_type"] == "international"
    assert strategy["route_profile"]["destination_region"] == "europe"
    assert "TAP Miles&Go" in strategy["route_priority"]
    assert strategy["route_priority"] != ["Google Voos", "ITA Matrix", "GOL", "LATAM", "Azul", "Smiles", "LATAM Pass", "Azul Fidelidade"]


def test_assisted_search_route_profile_accepts_city_names():
    profile = route_profile("Sao Paulo", "Roma")
    assert profile.origin == "GRU"
    assert profile.destination == "FCO"
    assert profile.destination_region == "europe"


def test_build_route_search_url_uses_route_context():
    google_url = build_route_search_url("flight", "GRU", "LIS", "2026-08-20", travelers=2)
    ita_url = build_route_search_url("flight", "GRU", "LIS", "2026-08-20", travelers=2, source_id="ita_matrix")
    assert "google.com/travel/flights" in google_url
    assert "GRU" in google_url and "LIS" in google_url
    assert "matrix.itasoftware.com/search" in ita_url
    assert "adults=2" in ita_url


def test_route_airlines_for_prioritizes_region_matches(monkeypatch):
    def fake_search_airlines(query="", active="active", limit=500):
        airline = {
            "id": query.lower().replace(" ", "_"),
            "name": query,
            "iata": (query[:2] or "XX").upper(),
            "icao": ((query[:3] or "XXX").upper() + "X")[:4],
            "country": "BR",
            "active": True,
            "programs": [{"name": "Programa"}],
        }
        return {"airlines": [airline], "available": True, "total_dataset": 1, "count": 1}

    monkeypatch.setattr("airline_data.search_airlines", fake_search_airlines)
    result = route_airlines_for("GRU", "LIS", limit=3)
    assert result["route_profile"]["destination_region"] == "europe"
    assert result["airlines"]
    assert result["airlines"][0]["name"] in {"TAP Air Portugal", "Air France", "KLM", "Iberia", "British Airways", "Lufthansa", "Swiss", "ITA Airways", "Turkish Airlines"}


def test_unified_search_sources_prioritize_route_airlines(monkeypatch):
    def fake_search_airlines(query="", active="active", limit=500):
        return {
            "airlines": [{
                "id": query.lower().replace(" ", "_"),
                "name": query,
                "iata": (query[:2] or "XX").upper(),
                "icao": ((query[:3] or "XXX").upper() + "X")[:4],
                "country": "BR",
                "active": True,
                "programs": [{"name": "Programa"}],
            }],
            "available": True,
            "total_dataset": 1,
            "count": 1,
        }

    monkeypatch.setattr("airline_data.search_airlines", fake_search_airlines)
    sources = build_unified_search_sources(
        MetaSearchInput(kind="flight", origin="GRU", destination="LIS", departure_date="2026-08-20"),
        include_airlines=True,
        airline_limit=4,
    )
    first_airline_source = next(source for source in sources if source["id"].startswith("airline_catalog_"))
    assert first_airline_source["name"] == "TAP Air Portugal"


def test_scraping_search_passes_route_context(monkeypatch):
    captured = {}

    def fake_scrape(url, kind, origin="", destination="", departure_date="", return_date="", travelers=1, source_id=""):
        captured.update({
            "url": url,
            "kind": kind,
            "origin": origin,
            "destination": destination,
            "departure_date": departure_date,
            "return_date": return_date,
            "travelers": travelers,
            "source_id": source_id,
        })
        return {"source_url": url, "kind": kind, "count": 0, "items": []}

    monkeypatch.setattr("app.scrape_public_page", fake_scrape)
    response = app.test_client().post("/api/scraping/search", json={
        "kind": "flight",
        "url": "",
        "origin": "GRU",
        "destination": "LIS",
        "departure_date": "2026-08-20",
        "return_date": "",
        "travelers": 2,
        "source_id": "ita_matrix",
    })
    assert response.status_code == 200
    assert captured["origin"] == "GRU"
    assert captured["destination"] == "LIS"
    assert captured["source_id"] == "ita_matrix"


def test_scrape_stealth_endpoint_passes_route_context(monkeypatch):
    captured = {}

    def fake_scrape(request):
        assert isinstance(request, StealthScrapeRequest)
        captured.update({
            "url": request.url,
            "kind": request.kind,
            "source_id": request.source_id,
            "origin": request.origin,
            "destination": request.destination,
            "departure_date": request.departure_date,
            "return_date": request.return_date,
            "travelers": request.travelers,
        })
        return type("Result", (), {
            "success": True,
            "url": "https://example.com",
            "final_url": "https://example.com",
            "title": "Example",
            "blocked": False,
            "block_type": "",
            "cloudflare_bypassed": False,
            "items": [],
            "total_time_ms": 1,
            "method": "playwright_stealth",
            "error": "",
            "html_snippet": "",
            "page_text_length": 0,
            "status": "loaded",
        })()

    monkeypatch.setattr("app.scrape_stealth", fake_scrape)
    response = app.test_client().post("/api/scrape/stealth", json={
        "kind": "flight",
        "url": "",
        "source_id": "google_flights",
        "origin": "GRU",
        "destination": "LIS",
        "departure_date": "2026-08-20",
        "return_date": "",
        "travelers": 2,
        "stealth": True,
        "headless": False,
        "timeout_ms": 30000,
        "wait_for_selector": "",
        "wait_for_text": "",
        "locale": "pt-BR",
        "max_items": 25,
    })
    assert response.status_code == 200
    assert captured["kind"] == "flight"
    assert captured["source_id"] == "google_flights"
    assert captured["origin"] == "GRU"
    assert captured["destination"] == "LIS"
    assert captured["travelers"] == 2


def test_search_bot_cash_round_uses_direct_airline_sources():
    urls = _search_urls_for_request(AwardBotRequest(
        kind="flight",
        origin="GRU",
        destination="REC",
        departure_date="2026-10-10",
    ))
    assert list(urls)[:2] == ["google_flights", "ita_matrix"]
    assert "airline_gol" in urls
    assert "airline_latam" in urls
    assert "airline_azul" in urls
    assert "program_smiles" in urls
    assert len(urls) == 8


def test_search_bot_round_saves_assisted_history(tmp_path, monkeypatch):
    def fake_bot(request):
        assert request.javascript_stealth is True
        return {
            "tool": "search_round",
            "kind": request.kind,
            "status": "loaded",
            "success": True,
            "origin": request.origin,
            "destination": request.destination,
            "departure_date": request.departure_date,
            "return_date": request.return_date,
            "travelers": request.travelers,
            "cabin": request.cabin,
            "airline": request.airline,
            "started_at": "2026-06-27T12:00:00+00:00",
            "results": [{
                "tool": "google_flights",
                "tool_name": "Google Voos",
                "status": "loaded",
                "success": True,
                "cash_price": 1234.56,
                "miles": None,
                "automation_level": "link_preenchido",
                "reliability": "alta",
                "extraction_confidence": "alta",
                "extraction_status": "valor_lido",
                "url": "https://www.google.com/travel/flights",
            }],
            "best_cash_result": {
                "tool": "google_flights",
                "cash_price": 1234.56,
                "extraction_confidence": "alta",
            },
            "best_miles_result": None,
            "loaded_count": 1,
            "total_count": 1,
            "strategy": {"route_priority": ["Google Voos", "ITA Matrix"]},
            "next_steps": [],
            "notice": "teste",
        }

    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    monkeypatch.setattr("app.run_search_bot_round", fake_bot)
    response = app.test_client().post("/api/search-bot/round", json={
        "kind": "flight",
        "origin": "GRU",
        "destination": "REC",
        "departure_date": "2026-10-10",
        "travelers": 1,
        "javascript_stealth": True,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["history_id"]
    history = app.test_client().get("/api/search-history?kind=flight").get_json()
    assert history["searches"][0]["mode"] == "assisted_bot"
    assert history["searches"][0]["best_quote"]["confidence"] == "alta"


def test_knowledge_api_exposes_new_pdf_sources():
    response = app.test_client().get("/api/knowledge")
    data = response.get_json()
    assert response.status_code == 200
    source_files = {source["file"] for source in data["sources"]}
    assert "Seats.Aero - MindMeister Mapa mental.pdf" in source_files
    assert "Slides--Modulo--1.pdf" in source_files
    assert "seats_aero" in data["award_search"]
    assert data["award_search"]["seats_aero"]["multi_city_codes"]["EUR"] == "grandes aeroportos da Europa"


def test_knowledge_api_exposes_odt_base_sources():
    response = app.test_client().get("/api/knowledge")
    data = response.get_json()
    source_files = {source["file"] for source in data["sources"]}
    assert "Azul.odt" in source_files
    assert "Estudo milhas 1.odt" in source_files
    assert "latampass.odt" in source_files
    assert "metabuscadores.odt" in source_files
    assert "program_research" in data
    assert "value_generation" in data
    assert data["advanced_playbook"]["source"] == "resumao_milhas_funil_avios.odt"
    assert "revolut" in data["advanced_playbook"]["stacking"]
    assert "Executive Club" in data["program_research"]["region_playbooks"]["south_america"]["research_programs"]
    assert any("Booking.com" in item for item in data["value_generation"]["hotel_channels"])
    assert "geraçao de valor em todos os programas.odt" in source_files
    assert any(item["program"] == "TAP Miles&Go" for item in data["value_generation"]["program_value_paths"])
    assert len(data["value_generation"]["program_value_paths"]) >= 40


def test_knowledge_api_exposes_public_rule_validation():
    response = app.test_client().get("/api/knowledge")
    data = response.get_json()
    assert response.status_code == 200
    assert data["public_rule_validation"]["checked_on"] == "2026-06-23"
    programs = {item["program"] for item in data["public_rule_validation"]["shopping_and_buying_miles"]}
    hotels = {item["program"] for item in data["public_rule_validation"]["hotel_rules"]}
    assert {"LATAM Pass", "Smiles", "Azul Fidelidade", "Livelo"} <= programs
    assert {"Marriott Bonvoy", "Hilton Honors", "IHG Ambassador", "ALL Accor"} <= hotels


def test_knowledge_api_exposes_terms_glossary_and_seats_codes():
    response = app.test_client().get("/api/knowledge")
    data = response.get_json()
    assert response.status_code == 200
    terms = {item["term"] for item in data["terms_glossary"]["core_terms"]}
    acronyms = {item["code"] for item in data["terms_glossary"]["acronyms"]}
    seats_codes = {item["code"] for item in data["terms_glossary"]["seats_aero_codes"]}
    assert {"Milheiro", "CPM", "Award"} <= terms
    assert {"IATA", "YQ", "OW"} <= acronyms
    assert {"AAH", "UAH", "EUR", "SAM"} <= seats_codes


def test_shopping_engine_recommends_cash_for_weak_product_redemption():
    result = analyze_shopping_redemption(ShoppingRedemptionInput(
        cash_value=600,
        miles_required=60000,
        cash_copay=40,
        shipping_cost=20,
        acquisition_cost_cpm=1.4,
        minimum_value_cpm=1.2,
    ))
    assert result.recommendation == "PAY_CASH_FOR_PRODUCT"
    assert result.value_cpm == 0.9
    assert result.estimated_savings < 0


def test_shopping_api_can_recommend_miles_for_strong_voucher():
    response = app.test_client().post("/api/shopping/decision", json={
        "cash_value": 1000,
        "miles_required": 50000,
        "cash_copay": 0,
        "shipping_cost": 0,
        "acquisition_cost_cpm": 1,
        "minimum_value_cpm": 1.2,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert data["recommendation"] == "USE_MILES_FOR_SHOPPING"
    assert data["value_cpm"] == 2


def test_shopping_api_rejects_copay_larger_than_product():
    response = app.test_client().post("/api/shopping/decision", json={
        "cash_value": 100,
        "miles_required": 1000,
        "cash_copay": 90,
        "shipping_cost": 10,
    })
    assert response.status_code == 400


def test_hotel_engine_accounts_for_fifth_night_and_cashback():
    result = analyze_hotel(HotelDecisionInput(
        cash_total=5000,
        nights=5,
        points_per_night=20000,
        point_cost_cpm=2,
        cashback_percent=10,
        fifth_night_free=True,
    ))
    assert result["points_required"] == 80000
    assert result["free_nights"] == 1
    assert result["cash_effective"] == 4500
    assert result["recommendation"] == "USE_POINTS"


def test_hotel_engine_prices_mileage_multiplier():
    result = analyze_hotel(HotelDecisionInput(
        cash_total=6000,
        alternative_cash_total=5200,
        nights=3,
        points_per_night=30000,
        point_cost_cpm=2,
        cash_points_earned=100000,
        earned_point_value_cpm=3,
        non_refundable=True,
    ))
    assert result["mileage_generation"]["generated_cpm"] == 0.8
    assert result["mileage_generation"]["viable"] is True
    assert result["options"][0]["id"] in {"cash", "mileage_multiplier", "points"}
    assert result["break_even"]["max_points_per_night"] > 0
    assert any("nao reembolsavel" in warning for warning in result["warnings"])


def test_hotel_api_adds_rove_style_playbook():
    response = app.test_client().post("/api/hotels/decision", json={
        "cash_total": 6000,
        "alternative_cash_total": 5200,
        "nights": 3,
        "points_per_night": 30000,
        "point_cost_cpm": 2,
        "cash_points_earned": 100000,
        "earned_point_value_cpm": 3,
        "non_refundable": True,
    })
    data = response.get_json()
    assert response.status_code == 200
    assert "hotel_multiplier" in data["playbook"]["flags"]
    assert any(item["id"] == "rove_style_multiplier" for item in data["playbook"]["opportunities"])


def test_hotel_api_rejects_zero_nights():
    client = app.test_client()
    response = client.post("/api/hotels/decision", json={
        "cash_total": 1000, "nights": 0, "points_per_night": 10000,
    })
    assert response.status_code == 400


def test_car_rental_engine_includes_insurance_and_excess_mileage():
    result = analyze_car_rental(CarRentalDecisionInput(
        cash_base_total=1000,
        days=5,
        points_required=50000,
        point_cost_cpm=1,
        cash_taxes_fees=100,
        insurance_per_day=40,
        expected_km=700,
        included_km=500,
        excess_km_rate=1.5,
        unlimited_mileage=False,
    ))
    assert result["insurance_total"] == 200
    assert result["excess_km"] == 200
    assert result["excess_km_cost"] == 300
    assert result["cash_gross"] == 1600
    assert result["daily_cash_effective"] == 320


def test_car_rental_api_can_recommend_points():
    response = app.test_client().post("/api/cars/decision", json={
        "cash_base_total": 2000,
        "days": 4,
        "points_required": 40000,
        "point_cost_cpm": 1,
        "cash_taxes_fees": 100,
        "points_taxes_fees": 50,
        "unlimited_mileage": True,
        "booking_channel": "direct",
    })
    assert response.status_code == 200
    assert response.get_json()["recommendation"] == "USE_POINTS"


def test_car_rental_api_rejects_invalid_days():
    response = app.test_client().post("/api/cars/decision", json={
        "cash_base_total": 1000,
        "days": 0,
        "points_required": 30000,
        "point_cost_cpm": 1,
    })
    assert response.status_code == 400


def test_global_catalogs_are_searchable():
    assert loyalty_catalog(query="Aeroplan")[0]["id"] == "aeroplan"
    assert search_tool_catalog(category="award_flight")


def test_airport_database_finds_iata_and_city():
    result = search_airports(query="GRU", limit=20)
    assert result["available"] is True
    assert any(item["iata"] == "GRU" for item in result["airports"])


def test_hotel_network_catalog_filters_brazil():
    results = list_hotel_networks(region="brazil")
    assert any(item["id"] == "all_accor" for item in results)


def test_hotel_database_has_program_models_and_brands():
    summary = hotel_database_summary()
    assert summary["count"] >= 20
    assert summary["brands_count"] >= 100
    assert "category_award" in summary["point_models"]
    hyatt = list_hotel_programs(query="Park Hyatt")[0]
    assert hyatt["id"] == "world_of_hyatt"


def test_hotel_database_api_filters_point_model():
    response = app.test_client().get("/api/hotel-database?point_model=fixed_cash_credit")
    data = response.get_json()
    assert response.status_code == 200
    assert data["summary"]["count"] >= 20
    assert {item["id"] for item in data["items"]} == {"all_accor"}


def test_hotel_properties_searches_individual_hotels():
    summary = hotel_properties_summary()
    assert summary["count"] >= 20
    results = list_hotel_properties(query="Park Hyatt", region="europe")
    assert results[0]["id"] == "hyatt_park_paris_vendome"
    assert results[0]["program_id"] == "world_of_hyatt"


def test_hotel_properties_api_and_import(tmp_path, monkeypatch):
    monkeypatch.setattr("hotel_properties.PROPERTY_DATA_PATH", tmp_path / "hotel_properties.json")
    client = app.test_client()
    response = client.post("/api/hotel-properties/import", json={
        "replace": True,
        "items": [{
            "id": "test_hotel",
            "name": "Teste Hotel Completo",
            "program_id": "marriott_bonvoy",
            "program_name": "Marriott Bonvoy",
            "brand": "Marriott",
            "city": "Curitiba",
            "country": "BR",
            "region": "brazil",
        }],
    })
    assert response.status_code == 200
    data = client.get("/api/hotel-properties?query=Teste%20Hotel").get_json()
    assert any(item["id"] == "test_hotel" for item in data["items"])


def test_hotel_recommendation_accounts_for_fifth_night():
    results = recommend_hotel_networks("global", "points", 5, "direct")
    assert any(item["id"] in {"marriott_bonvoy", "hilton_honors"} for item in results[:3])


def test_airline_database_prioritizes_exact_iata():
    result = search_airlines("AA", active="active", limit=20)
    assert result["airlines"][0]["iata"] == "AA"
    assert any(program["id"] == "aadvantage" for program in result["airlines"][0]["programs"])


def test_promotion_alerts_are_persisted(tmp_path, monkeypatch):
    from datetime import date, timedelta
    monkeypatch.setenv("MILHACERTA_DATA_DIR", str(tmp_path))
    today = date.today()
    item = add_promotion({
        "source_program": "Livelo", "destination_program": "Smiles",
        "bonus_percent": 80, "starts_on": today.isoformat(),
        "expires_on": (today + timedelta(days=2)).isoformat(),
        "minimum_points": 1000, "registration_required": True, "notes": "Teste",
    })
    result = list_promotions()
    assert result["alerts"][0]["id"] == item["id"]
    assert delete_promotion(item["id"]) is True


def test_serpapi_airport_code_accepts_form_labels():
    assert airport_code("Sao Paulo (GRU)") == "GRU"
    assert airport_code("Recife, REC") == "REC"


def test_serpapi_airport_code_resolves_city_names():
    assert airport_code("Recife") == "REC"
    assert airport_code("Sao Paulo") == "GRU"


def test_serpapi_response_is_normalized():
    result = normalize_response({"best_flights": [{
        "price": 1200,
        "total_duration": 180,
        "flights": [{
            "airline": "GOL", "flight_number": "G3 1000", "travel_class": "Economy",
            "departure_airport": {"id": "GRU", "time": "2026-09-10 08:00"},
            "arrival_airport": {"id": "REC", "time": "2026-09-10 11:00"},
        }],
    }]}, "BRL")
    assert result["flights"][0]["price"] == 1200
    assert result["flights"][0]["departure_airport"] == "GRU"


def test_search_result_to_decision_payload_is_compatible():
    payload = create_decision_input({
        "id": "search123",
        "kind": "flight",
        "origin": "GRU",
        "destination": "REC",
        "departure_date": "2026-09-10",
        "return_date": "2026-09-17",
        "travelers": 2,
        "best_quote": {"source_id": "google_flights", "price": 1500, "estimated_miles": 75000},
    })
    assert payload["cash_price"] == 1500
    assert payload["miles_required"] == 75000
    assert payload["miles_price"] == 75000
    assert payload["decision_payload"]["cash_price"] == 1500
    assert payload["decision_payload"]["category"] == "domestic"
    assert payload["origin"] == "GRU"


def test_serpapi_key_can_be_loaded_from_file(tmp_path, monkeypatch):
    key_file = tmp_path / "apiserp"
    key_file.write_text("test_key_abcdefghijklmnopqrstuvwxyz123456", encoding="utf-8")
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
    monkeypatch.setenv("SERPAPI_KEY_FILE", str(key_file))
    assert load_api_key().startswith("test_key_")


def test_serpapi_key_can_be_loaded_next_to_bundle_executable(tmp_path, monkeypatch):
    bundle_root = tmp_path / "bundle"
    bundle_root.mkdir()
    executable = bundle_root / "MilhaCerta"
    executable.write_text("", encoding="utf-8")
    (bundle_root / "apiserp").write_text("test_key_bundle_abcdefghijklmnopqrstuvwxyz123456", encoding="utf-8")
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
    monkeypatch.delenv("SERPAPI_KEY_FILE", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(serpapi_flights.sys, "executable", str(executable))
    monkeypatch.setattr(serpapi_flights, "__file__", str(tmp_path / "frozen" / "_internal" / "serpapi_flights.py"))
    assert load_api_key().startswith("test_key_bundle_")


def test_system_shutdown_endpoint_is_available():
    original_testing = app.testing
    try:
        app.config["TESTING"] = True
        response = app.test_client().post("/api/system/shutdown")
        assert response.status_code == 200
        assert response.get_json()["shutting_down"] is False
    finally:
        app.config["TESTING"] = original_testing

