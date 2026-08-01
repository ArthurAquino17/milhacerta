from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any


@dataclass(frozen=True)
class CarRentalDecisionInput:
    cash_base_total: float
    days: int
    points_required: int
    point_cost_cpm: float
    cash_taxes_fees: float = 0
    points_taxes_fees: float = 0
    insurance_per_day: float = 0
    additional_driver_total: float = 0
    fuel_estimate: float = 0
    parking_tolls: float = 0
    cashback_percent: float = 0
    cash_points_earned: int = 0
    earned_point_value_cpm: float = 0
    card_benefit_value: float = 0
    expected_km: int = 0
    included_km: int = 0
    excess_km_rate: float = 0
    unlimited_mileage: bool = True
    booking_channel: str = "direct"


def analyze_car_rental(data: CarRentalDecisionInput) -> dict[str, Any]:
    _validate(data)
    insurance = data.insurance_per_day * data.days
    excess_km = 0 if data.unlimited_mileage else max(data.expected_km - data.included_km, 0)
    excess_cost = excess_km * data.excess_km_rate
    common_extras = insurance + data.additional_driver_total + data.fuel_estimate + data.parking_tolls + excess_cost
    cash_gross = data.cash_base_total + data.cash_taxes_fees + common_extras
    cashback = (data.cash_base_total + data.cash_taxes_fees) * data.cashback_percent / 100
    earned_points_value = data.cash_points_earned * data.earned_point_value_cpm / 100
    cash_effective = max(cash_gross - cashback - earned_points_value - data.card_benefit_value, 0)

    points_opportunity_cost = data.points_required * data.point_cost_cpm / 100
    points_effective = max(points_opportunity_cost + data.points_taxes_fees + common_extras - data.card_benefit_value, 0)
    savings_with_points = cash_effective - points_effective
    value_per_point = max(data.cash_base_total + data.cash_taxes_fees - data.points_taxes_fees, 0) * 100 / data.points_required

    reasons = [
        f"O custo total em dinheiro é R$ {cash_effective:.2f}, incluindo extras e descontando benefícios informados.",
        f"O resgate usa {data.points_required:,} pontos e entrega {value_per_point:.2f} centavos por ponto.",
        f"Seguro e adicionais somam R$ {common_extras:.2f} nas duas alternativas.",
    ]
    warnings: list[str] = []
    if data.booking_channel == "third_party":
        warnings.append("Confirme diretamente com a locadora a cobertura, caução, política de combustível e assistência da reserva por terceiro.")
    if not data.unlimited_mileage and excess_km:
        warnings.append(f"A estimativa excede a franquia em {excess_km:,} km, adicionando R$ {excess_cost:.2f}.")
    if data.card_benefit_value:
        warnings.append("Seguro ou benefício do cartão depende de elegibilidade, pagamento integral e recusa das coberturas incompatíveis da locadora.")
    warnings.append("Confirme caução, franquia do seguro, condutor adicional, combustível, pedágios e taxas de devolução em outra cidade.")

    if points_effective < cash_effective:
        recommendation, title = "USE_POINTS", "Use pontos na locação"
    elif abs(points_effective - cash_effective) <= cash_effective * 0.08:
        recommendation, title = "COMPARE_FLEXIBILITY", "Custos próximos: compare proteção e flexibilidade"
    else:
        recommendation, title = "PAY_CASH", "Pague em dinheiro e preserve os pontos"

    return {
        "recommendation": recommendation,
        "title": title,
        "cash_gross": round(cash_gross, 2),
        "cash_effective": round(cash_effective, 2),
        "points_effective": round(points_effective, 2),
        "points_required": data.points_required,
        "daily_cash_effective": round(cash_effective / data.days, 2),
        "daily_points": round(data.points_required / data.days),
        "insurance_total": round(insurance, 2),
        "common_extras": round(common_extras, 2),
        "excess_km": excess_km,
        "excess_km_cost": round(excess_cost, 2),
        "cashback_value": round(cashback, 2),
        "earned_points_value": round(earned_points_value, 2),
        "value_per_point_cpm": round(value_per_point, 2),
        "estimated_savings": round(savings_with_points, 2),
        "reasons": reasons,
        "warnings": warnings,
        "input": asdict(data),
    }


def _validate(data: CarRentalDecisionInput) -> None:
    numeric = [value for value in asdict(data).values() if isinstance(value, (int, float)) and not isinstance(value, bool)]
    if any(not isfinite(float(value)) for value in numeric):
        raise ValueError("Os valores da locação devem ser finitos.")
    if data.cash_base_total <= 0 or data.days <= 0 or data.points_required <= 0:
        raise ValueError("Preço, dias e pontos necessários devem ser maiores que zero.")
    if any(value < 0 for value in numeric):
        raise ValueError("Custos, pontos e quilometragem não podem ser negativos.")
    if data.cashback_percent > 100:
        raise ValueError("Cashback não pode superar 100%.")
    if data.booking_channel not in {"direct", "third_party"}:
        raise ValueError("Canal de reserva inválido.")
