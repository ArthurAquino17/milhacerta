from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any

from card_database import list_cards


@dataclass(frozen=True)
class CardCpmInput:
    card_id: str
    monthly_spend: float
    months: int = 12
    dollar_rate: float = 5.5
    annual_fee: float | None = None
    benefit_value: float = 0
    earning_rate: float | None = None
    earning_unit: str | None = None
    minimum_spend: float | None = None
    annual_fee_discount_percent: float | None = None
    discount_months: int | None = None
    use_catalog_benefits: bool = True
    transfer_bonus_percent: float = 0
    mile_value_per_thousand: float = 20


def analyze_card_cpm(data: CardCpmInput) -> dict[str, Any]:
    card = _card_by_id(data.card_id)
    earning_rate = data.earning_rate if data.earning_rate is not None else float(card["earning_rate"])
    earning_unit = (data.earning_unit or str(card["earning_unit"])).upper()
    annual_fee = data.annual_fee if data.annual_fee is not None else float(card["annual_fee"])
    fee_policy = card.get("fee_policy", {})

    _validate(data, earning_rate, earning_unit, annual_fee)

    monthly_base_points = _monthly_points(data.monthly_spend, data.dollar_rate, earning_rate, earning_unit)
    period_base_points = monthly_base_points * data.months
    period_points = period_base_points * (1 + data.transfer_bonus_percent / 100)
    gross_cost = annual_fee * (data.months / 12)
    fee_discount = _fee_discount(data, annual_fee, fee_policy)
    catalog_benefits = _catalog_benefit_value(data, card)
    manual_benefit_value = data.benefit_value * (data.months / 12)
    total_benefit_value = catalog_benefits["total_value"] + manual_benefit_value
    discounted_fee = max(gross_cost - fee_discount["discount_value"], 0)
    net_cost = max(discounted_fee - total_benefit_value, 0)
    cpm = round(net_cost * 100 / period_points, 2) if period_points else 0
    cost_per_thousand = round(cpm * 10, 2)
    estimated_value = round(period_points / 1000 * data.mile_value_per_thousand, 2)
    net_gain = round(estimated_value - net_cost, 2)

    warnings = []
    if period_points <= 0:
        warnings.append("Sem pontos estimados; informe gasto mensal e pontuacao maiores que zero.")
    if data.benefit_value > annual_fee:
        warnings.append("Beneficios informados superam a anuidade; o CPM foi zerado para evitar custo negativo.")
    if fee_discount["minimum_spend"] and data.monthly_spend < fee_discount["minimum_spend"]:
        warnings.append("Gasto mensal abaixo do minimo para desconto integral da anuidade.")
    if fee_discount["next_discount_gap"] > 0:
        warnings.append(
            f"Faltam R$ {fee_discount['next_discount_gap']:.2f} por mes para o proximo nivel de desconto da anuidade."
        )
    if catalog_benefits["total_nominal_value"] > catalog_benefits["total_value"]:
        warnings.append("Beneficios oficiais foram abatidos com fator conservador, nao pelo valor nominal cheio.")
    if earning_unit == "BRL":
        warnings.append("Cartao pontuando por real/cashback: confirme se a conversao vira milhas antes de transferir.")
    if earning_unit == "EUR":
        warnings.append("Cartao pontuando por euro: use a cotacao do EUR no campo de cotacao ao simular CPM.")
    if data.transfer_bonus_percent:
        warnings.append("Bonus de transferencia e promocional; confirme prazo, limite e elegibilidade antes de mover pontos.")

    return {
        "card": card,
        "input": asdict(data),
        "monthly_base_points": round(monthly_base_points, 2),
        "period_base_points": round(period_base_points, 2),
        "period_points": round(period_points, 2),
        "gross_cost": round(gross_cost, 2),
        "fee_discount": fee_discount,
        "discounted_fee": round(discounted_fee, 2),
        "catalog_benefits": catalog_benefits,
        "manual_benefit_value": round(manual_benefit_value, 2),
        "benefit_value": round(total_benefit_value, 2),
        "net_cost": round(net_cost, 2),
        "acquisition_cost_cpm": cpm,
        "cost_per_thousand": cost_per_thousand,
        "estimated_value": estimated_value,
        "net_gain": net_gain,
        "transfer_bonus_percent": round(data.transfer_bonus_percent, 2),
        "warnings": warnings,
        "suggested_wallet_item": {
            "account_type": "card",
            "program": card["linked_program"],
            "miles": int(round(period_points)),
            "cost_cpm": cpm,
            "source": card["name"],
        },
        "decision_context": {
            "card_id": card["id"],
            "card_name": card["name"],
            "linked_program": card["linked_program"],
            "linked_program_id": card["linked_program_id"],
            "annual_fee": round(annual_fee, 2),
            "gross_cost": round(gross_cost, 2),
            "fee_discount_value": fee_discount["discount_value"],
            "minimum_spend": fee_discount["minimum_spend"],
            "discount_percent": fee_discount["discount_percent"],
            "benefit_value": round(total_benefit_value, 2),
            "nominal_benefit_value": catalog_benefits["total_nominal_value"],
            "net_cost": round(net_cost, 2),
            "period_points": round(period_points, 2),
            "acquisition_cost_cpm": cpm,
        },
    }


def _card_by_id(card_id: str) -> dict[str, Any]:
    for card in list_cards():
        if card["id"] == card_id:
            return card
    raise ValueError("Cartao nao encontrado no catalogo.")


def _monthly_points(monthly_spend: float, dollar_rate: float, earning_rate: float, earning_unit: str) -> float:
    if earning_unit in {"USD", "EUR"}:
        return monthly_spend / dollar_rate * earning_rate
    if earning_unit == "BRL":
        return monthly_spend * earning_rate
    raise ValueError("Unidade de pontuacao invalida.")


def _fee_discount(data: CardCpmInput, annual_fee: float, policy: dict[str, Any]) -> dict[str, Any]:
    minimum_spend = data.minimum_spend if data.minimum_spend is not None else float(policy.get("minimum_spend", 0) or 0)
    partial_minimum = float(policy.get("partial_discount_minimum_spend", 0) or 0)
    full_discount = data.annual_fee_discount_percent if data.annual_fee_discount_percent is not None else float(policy.get("waiver_discount_percent", 0) or 0)
    partial_discount = float(policy.get("partial_discount_percent", 0) or 0)
    discount_months = data.discount_months if data.discount_months is not None else int(policy.get("discount_quantity", 12) or 12)
    discount_months = max(0, min(discount_months, data.months))
    discount_percent = 0.0
    next_discount_label = ""
    next_discount_gap = 0.0
    if minimum_spend <= 0 and full_discount:
        discount_percent = full_discount
    elif minimum_spend and data.monthly_spend >= minimum_spend:
        discount_percent = full_discount
    elif partial_minimum and data.monthly_spend >= partial_minimum:
        discount_percent = partial_discount
        next_discount_label = "desconto integral"
        next_discount_gap = max(minimum_spend - data.monthly_spend, 0)
    elif partial_minimum:
        next_discount_label = "desconto parcial"
        next_discount_gap = max(partial_minimum - data.monthly_spend, 0)
    elif minimum_spend:
        next_discount_label = "desconto integral"
        next_discount_gap = max(minimum_spend - data.monthly_spend, 0)
    discount_percent = max(0, min(discount_percent, 100))
    monthly_fee = annual_fee / 12 if annual_fee else 0
    discount_value = monthly_fee * discount_months * discount_percent / 100
    effective_monthly_fee = max(monthly_fee - (monthly_fee * discount_percent / 100), 0)
    return {
        "minimum_spend": round(minimum_spend, 2),
        "partial_discount_minimum_spend": round(partial_minimum, 2),
        "discount_percent": round(discount_percent, 2),
        "discount_months": discount_months,
        "discount_value": round(discount_value, 2),
        "next_discount_label": next_discount_label,
        "next_discount_gap": round(next_discount_gap, 2),
        "effective_monthly_fee": round(effective_monthly_fee, 2),
        "policy_notes": str(policy.get("notes", "")),
    }


def _catalog_benefit_value(data: CardCpmInput, card: dict[str, Any]) -> dict[str, Any]:
    benefits = []
    total = 0.0
    nominal_total = 0.0
    if not data.use_catalog_benefits:
        return {"enabled": False, "total_value": 0, "total_nominal_value": 0, "items": []}
    for benefit in card.get("benefits", []):
        if not benefit.get("feeds_decision", True):
            continue
        minimum_spend = float(benefit.get("minimum_spend", 0) or 0)
        eligible = not minimum_spend or data.monthly_spend >= minimum_spend
        quantity = max(int(benefit.get("quantity", 1) or 1), 1)
        cash_factor = max(0, min(float(benefit.get("cash_equivalent_factor", 1) or 0), 1))
        annual_nominal_value = float(benefit.get("estimated_value", 0) or 0) * quantity
        annual_value = annual_nominal_value * cash_factor
        period_months = max(int(benefit.get("period_months", 12) or 12), 1)
        period_value = annual_value * data.months / period_months if eligible else 0
        nominal_period_value = annual_nominal_value * data.months / period_months if eligible else 0
        total += period_value
        nominal_total += nominal_period_value
        benefits.append({
            "id": benefit.get("id", ""),
            "label": benefit.get("label", ""),
            "category": benefit.get("category", ""),
            "eligible": eligible,
            "minimum_spend": round(minimum_spend, 2),
            "quantity": quantity,
            "estimated_value": round(float(benefit.get("estimated_value", 0) or 0), 2),
            "cash_equivalent_factor": round(cash_factor, 2),
            "nominal_period_value": round(nominal_period_value, 2),
            "period_value": round(period_value, 2),
            "source_url": benefit.get("source_url", ""),
            "source_program": benefit.get("source_program", ""),
            "source_checked_at": benefit.get("source_checked_at", ""),
            "source_confidence": benefit.get("source_confidence", ""),
            "valuation_basis": benefit.get("valuation_basis", ""),
            "notes": benefit.get("notes", ""),
        })
    return {
        "enabled": True,
        "total_value": round(total, 2),
        "total_nominal_value": round(nominal_total, 2),
        "items": benefits,
    }


def _validate(data: CardCpmInput, earning_rate: float, earning_unit: str, annual_fee: float) -> None:
    values = (
        data.monthly_spend,
        data.dollar_rate,
        data.benefit_value,
        data.minimum_spend or 0,
        data.annual_fee_discount_percent or 0,
        data.transfer_bonus_percent,
        data.mile_value_per_thousand,
        earning_rate,
        annual_fee,
    )
    if any(not isfinite(value) for value in values):
        raise ValueError("Os valores do cartao devem ser finitos.")
    if data.monthly_spend < 0:
        raise ValueError("Gasto mensal nao pode ser negativo.")
    if not 1 <= data.months <= 60:
        raise ValueError("Periodo deve ficar entre 1 e 60 meses.")
    if data.dollar_rate <= 0:
        raise ValueError("Cotacao do dolar deve ser maior que zero.")
    if earning_rate < 0:
        raise ValueError("Pontuacao do cartao nao pode ser negativa.")
    if earning_unit not in {"USD", "EUR", "BRL"}:
        raise ValueError("Unidade de pontuacao deve ser USD, EUR ou BRL.")
    if annual_fee < 0 or data.benefit_value < 0:
        raise ValueError("Anuidade e beneficios nao podem ser negativos.")
    if data.minimum_spend is not None and data.minimum_spend < 0:
        raise ValueError("Gasto minimo nao pode ser negativo.")
    if data.annual_fee_discount_percent is not None and not 0 <= data.annual_fee_discount_percent <= 100:
        raise ValueError("Desconto de anuidade deve ficar entre 0% e 100%.")
    if data.discount_months is not None and not 0 <= data.discount_months <= 60:
        raise ValueError("Quantidade de meses com desconto deve ficar entre 0 e 60.")
    if not 0 <= data.transfer_bonus_percent <= 500:
        raise ValueError("Bonus deve ficar entre 0% e 500%.")
    if data.mile_value_per_thousand < 0:
        raise ValueError("Valor do milheiro nao pode ser negativo.")
