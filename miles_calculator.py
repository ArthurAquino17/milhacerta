from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil, isfinite

from award_tables import (
    DEFAULT_CABIN,
    DEFAULT_ROUTE_REGION,
    estimate_program_awards,
    recommended_mile_value_per_thousand,
)


@dataclass(frozen=True)
class MilesCalculation:
    monthly_spend: float
    dollar_rate: float
    points_per_dollar: float
    transfer_bonus_percent: float = 0
    months: int = 12
    mile_value_per_thousand: float = 0


def calculate_miles(data: MilesCalculation) -> dict:
    values = (
        data.monthly_spend,
        data.dollar_rate,
        data.points_per_dollar,
        data.transfer_bonus_percent,
        data.mile_value_per_thousand,
    )
    if any(not isfinite(value) for value in values):
        raise ValueError("Os valores do calculo devem ser finitos.")
    if data.monthly_spend < 0 or data.points_per_dollar < 0 or data.mile_value_per_thousand < 0:
        raise ValueError("Gasto, pontuacao e valor das milhas nao podem ser negativos.")
    if data.dollar_rate <= 0:
        raise ValueError("A cotacao do dolar deve ser maior que zero.")
    if not 1 <= data.months <= 60:
        raise ValueError("O periodo deve ficar entre 1 e 60 meses.")
    if not 0 <= data.transfer_bonus_percent <= 500:
        raise ValueError("O bonus deve ficar entre 0% e 500%.")

    monthly_base_points = data.monthly_spend / data.dollar_rate * data.points_per_dollar
    monthly_miles = monthly_base_points * (1 + data.transfer_bonus_percent / 100)
    period_base_points = monthly_base_points * data.months
    period_miles = monthly_miles * data.months
    estimated_value = period_miles / 1000 * data.mile_value_per_thousand
    return {
        **asdict(data),
        "monthly_base_points": round(monthly_base_points, 2),
        "monthly_miles": round(monthly_miles, 2),
        "period_base_points": round(period_base_points, 2),
        "period_miles": round(period_miles, 2),
        "estimated_value": round(estimated_value, 2),
    }


def estimate_ticket_miles(
    cash_price: float,
    mile_value_per_thousand: float | None = None,
    taxes: float = 0,
    route_region: str = DEFAULT_ROUTE_REGION,
    cabin: str = DEFAULT_CABIN,
    include_program_estimates: bool = True,
) -> dict:
    if mile_value_per_thousand in (None, 0):
        mile_value_per_thousand = recommended_mile_value_per_thousand(route_region, cabin)
    values = (cash_price, mile_value_per_thousand, taxes)
    if any(not isfinite(value) for value in values):
        raise ValueError("Os valores da passagem devem ser finitos.")
    if cash_price <= 0:
        raise ValueError("O preco da passagem deve ser maior que zero.")
    if mile_value_per_thousand <= 0:
        raise ValueError("O valor de 1.000 milhas deve ser maior que zero.")
    if taxes < 0 or taxes >= cash_price:
        raise ValueError("As taxas devem ser positivas e menores que o preco da passagem.")

    net_price = cash_price - taxes
    exact_miles = net_price / mile_value_per_thousand * 1000
    estimated_miles = int(ceil(exact_miles / 100) * 100)
    result = {
        "cash_price": round(cash_price, 2),
        "taxes": round(taxes, 2),
        "mile_value_per_thousand": round(mile_value_per_thousand, 2),
        "value_cpm": round(mile_value_per_thousand / 10, 2),
        "estimated_miles": estimated_miles,
        "route_region": route_region,
        "cabin": cabin,
        "notice": "Estimativa de referencia; confirme a tarifa em milhas no programa antes de transferir pontos.",
    }
    if include_program_estimates:
        result["program_estimates"] = estimate_program_awards(cash_price, taxes, route_region, cabin)
    return result
