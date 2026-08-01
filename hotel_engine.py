from __future__ import annotations

from dataclasses import asdict, dataclass
from math import floor
from typing import Any


@dataclass(frozen=True)
class HotelDecisionInput:
    cash_total: float
    nights: int
    points_per_night: int
    point_cost_cpm: float
    taxes_on_points: float = 0
    cash_taxes_fees: float = 0
    resort_fee_total: float = 0
    cashback_percent: float = 0
    cash_points_earned: int = 0
    earned_point_value_cpm: float = 0
    status_benefit_value: float = 0
    breakfast_value: float = 0
    upgrade_value: float = 0
    late_checkout_value: float = 0
    fifth_night_free: bool = False
    booking_channel: str = "direct"
    alternative_cash_total: float = 0
    alternative_cash_taxes_fees: float = 0
    alternative_refundable: bool = True
    non_refundable: bool = False
    cancellation_risk_value: float = 0
    points_refundable: bool = True


def analyze_hotel(data: HotelDecisionInput) -> dict[str, Any]:
    _validate(data)
    free_nights = floor(data.nights / 5) if data.fifth_night_free else 0
    charged_nights = data.nights - free_nights
    points_required = data.points_per_night * charged_nights
    cash_gross = data.cash_total + data.cash_taxes_fees + data.resort_fee_total
    cashback = cash_gross * data.cashback_percent / 100
    earned_points_value = data.cash_points_earned * data.earned_point_value_cpm / 100
    benefit_value = data.status_benefit_value + data.breakfast_value + data.upgrade_value + data.late_checkout_value
    risk_penalty = _risk_penalty(data)
    cash_effective = cash_gross - cashback - earned_points_value - benefit_value + risk_penalty
    award_cash_component = data.taxes_on_points + data.resort_fee_total
    points_opportunity_cost = points_required * data.point_cost_cpm / 100
    points_effective = points_opportunity_cost + award_cash_component - benefit_value
    if not data.points_refundable:
        points_effective += max(points_effective, 0) * 0.03
    savings_with_points = cash_effective - points_effective
    comparable_cash = data.alternative_cash_total + data.alternative_cash_taxes_fees if data.alternative_cash_total > 0 else cash_gross
    value_per_point = max(comparable_cash - award_cash_component, 0) * 100 / points_required
    max_points_to_break_even = int(max(cash_effective - award_cash_component + benefit_value, 0) / max(data.point_cost_cpm, 0.01) * 100)
    break_even_points_per_night = int(max_points_to_break_even / charged_nights) if charged_nights else 0
    reasons = [
        f"O custo efetivo em dinheiro cai para R$ {cash_effective:.2f} depois de cashback, pontos gerados e beneficios informados.",
        f"O resgate usa {points_required:,} pontos e entrega {value_per_point:.2f} centavos por ponto.",
    ]
    warnings: list[str] = []
    mileage_generation: dict[str, Any] = {
        "enabled": data.cash_points_earned > 0,
        "earned_points": data.cash_points_earned,
        "earned_points_value": round(earned_points_value, 2),
    }
    options = [
        _option("cash", "Pagar em dinheiro", cash_gross, cash_effective, data.nights, {
            "cashback_value": round(cashback, 2),
            "earned_points_value": round(earned_points_value, 2),
            "benefit_value": round(benefit_value, 2),
            "risk_penalty": round(risk_penalty, 2),
        }),
        _option("points", "Usar pontos", award_cash_component, points_effective, data.nights, {
            "points_required": points_required,
            "points_opportunity_cost": round(points_opportunity_cost, 2),
            "value_per_point_cpm": round(value_per_point, 2),
            "free_nights": free_nights,
        }),
    ]

    if free_nights:
        reasons.append(f"O beneficio de noite gratis retirou {free_nights} diaria(s) da cobranca em pontos.")
    if data.booking_channel == "third_party":
        warnings.append("Reservas por terceiros podem nao gerar status, noites qualificaveis ou beneficios da rede.")
    if data.alternative_cash_total > 0 and data.cash_points_earned > 0:
        alternative_gross = data.alternative_cash_total + data.alternative_cash_taxes_fees + data.resort_fee_total
        alternative_risk = 0 if data.alternative_refundable else max(data.cancellation_risk_value, alternative_gross * 0.05)
        alternative_effective = alternative_gross + alternative_risk
        options.append(_option("alternative_cash", "Tarifa alternativa", alternative_gross, alternative_effective, data.nights, {
            "risk_penalty": round(alternative_risk, 2),
            "refundable": data.alternative_refundable,
        }))
        premium = max(cash_gross - alternative_gross, 0)
        generated_cpm = premium * 100 / data.cash_points_earned if data.cash_points_earned else 0
        mileage_generation.update({
            "alternative_cash_total": round(alternative_gross, 2),
            "incremental_cost": round(premium, 2),
            "generated_cpm": round(generated_cpm, 2),
            "viable": premium == 0 or generated_cpm <= data.earned_point_value_cpm,
        })
        reasons.append(f"Comparado com a tarifa alternativa, os pontos gerados custam {generated_cpm:.2f} centavos cada.")
        if premium > 0:
            options.append(_option("mileage_multiplier", "Pagar mais para gerar pontos", cash_gross, cash_effective, data.nights, {
                "incremental_cost": round(premium, 2),
                "generated_cpm": round(generated_cpm, 2),
                "earned_points": data.cash_points_earned,
                "viable": premium == 0 or generated_cpm <= data.earned_point_value_cpm,
            }))
    elif data.alternative_cash_total > 0:
        alternative_gross = data.alternative_cash_total + data.alternative_cash_taxes_fees + data.resort_fee_total
        alternative_risk = 0 if data.alternative_refundable else max(data.cancellation_risk_value, alternative_gross * 0.05)
        options.append(_option("alternative_cash", "Tarifa alternativa", alternative_gross, alternative_gross + alternative_risk, data.nights, {
            "risk_penalty": round(alternative_risk, 2),
            "refundable": data.alternative_refundable,
        }))
    elif data.cash_points_earned > 0:
        warnings.append("Informe uma tarifa alternativa equivalente para medir o custo real das milhas geradas.")
    if data.non_refundable:
        warnings.append("Tarifa nao reembolsavel so deve entrar quando a viagem estiver firme e o retorno matematico compensar o risco.")
    if data.cashback_percent:
        warnings.append("Confirme se cupons externos, aplicativo ou outra sessao invalidam o cashback.")
    if benefit_value:
        warnings.append("O valor de status/beneficios e subjetivo; use apenas beneficios que voce realmente utilizara.")

    options.sort(key=lambda item: (item["effective_total"], item["cash_due"]))
    for position, option in enumerate(options, start=1):
        option["position"] = position
    best = options[0]
    if best["id"] == "points":
        recommendation = "USE_POINTS"
        title = "Use pontos na hospedagem"
    elif best["id"] == "mileage_multiplier":
        recommendation = "PAY_CASH_MULTIPLIER"
        title = "Pague em dinheiro pelo multiplicador"
    elif len(options) > 1 and abs(options[0]["effective_total"] - options[1]["effective_total"]) <= max(options[0]["effective_total"], 1) * 0.08:
        recommendation = "COMPARE_FLEXIBILITY"
        title = "Custos proximos: compare flexibilidade"
    else:
        recommendation = "PAY_CASH"
        title = "Pague em dinheiro" if best["id"] == "alternative_cash" else "Pague em dinheiro e acumule"

    return {
        "recommendation": recommendation,
        "title": title,
        "cash_effective": round(cash_effective, 2),
        "points_effective": round(points_effective, 2),
        "best_option": best,
        "options": options,
        "points_required": points_required,
        "free_nights": free_nights,
        "charged_nights": charged_nights,
        "cash_gross": round(cash_gross, 2),
        "award_cash_component": round(award_cash_component, 2),
        "cashback_value": round(cashback, 2),
        "earned_points_value": round(earned_points_value, 2),
        "benefit_value": round(benefit_value, 2),
        "risk_penalty": round(risk_penalty, 2),
        "value_per_point_cpm": round(value_per_point, 2),
        "break_even": {
            "max_points_total": max_points_to_break_even,
            "max_points_per_night": break_even_points_per_night,
            "point_cost_cpm": data.point_cost_cpm,
        },
        "estimated_savings": round(savings_with_points, 2),
        "mileage_generation": mileage_generation,
        "reasons": reasons,
        "warnings": warnings,
        "input": asdict(data),
    }


def _validate(data: HotelDecisionInput) -> None:
    if data.cash_total <= 0 or data.nights <= 0 or data.points_per_night <= 0:
        raise ValueError("Preco, noites e pontos por noite devem ser maiores que zero.")
    if data.booking_channel not in {"direct", "third_party"}:
        raise ValueError("Canal de reserva invalido.")
    values = [data.point_cost_cpm, data.taxes_on_points, data.cash_taxes_fees, data.resort_fee_total,
              data.cashback_percent, data.cash_points_earned, data.earned_point_value_cpm,
              data.status_benefit_value, data.breakfast_value, data.upgrade_value,
              data.late_checkout_value, data.alternative_cash_total, data.alternative_cash_taxes_fees,
              data.cancellation_risk_value]
    if any(value < 0 for value in values):
        raise ValueError("Custos, pontos e beneficios nao podem ser negativos.")
    if data.cashback_percent > 100:
        raise ValueError("Cashback nao pode superar 100%.")


def _risk_penalty(data: HotelDecisionInput) -> float:
    if not data.non_refundable:
        return 0
    return max(data.cancellation_risk_value, (data.cash_total + data.cash_taxes_fees + data.resort_fee_total) * 0.05)


def _option(option_id: str, label: str, cash_due: float, effective_total: float, nights: int, details: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": option_id,
        "label": label,
        "cash_due": round(cash_due, 2),
        "effective_total": round(effective_total, 2),
        "effective_per_night": round(effective_total / nights, 2),
        "details": details,
    }
