from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ShoppingRedemptionInput:
    cash_value: float
    miles_required: int
    cash_copay: float = 0
    shipping_cost: float = 0
    acquisition_cost_cpm: float = 0
    minimum_value_cpm: float = 1.2


@dataclass(frozen=True)
class ShoppingRedemptionResult:
    recommendation: str
    title: str
    value_cpm: float
    minimum_value_cpm: float
    net_value: float
    effective_cost: float
    estimated_savings: float
    reasons: list[str]
    warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def analyze_shopping_redemption(data: ShoppingRedemptionInput) -> ShoppingRedemptionResult:
    _validate(data)
    net_value = max(data.cash_value - data.cash_copay - data.shipping_cost, 0)
    value_cpm = net_value * 100 / data.miles_required
    effective_cost = data.cash_copay + data.shipping_cost + data.miles_required * data.acquisition_cost_cpm / 100
    savings = data.cash_value - effective_cost
    reasons = [
        f"Cada milha gera {value_cpm:.2f} centavos de valor liquido na compra.",
        "Compare o mesmo produto, voucher ou servico com o preco final em dinheiro antes de resgatar.",
    ]
    warnings = [
        "Produtos, vouchers e ofertas de shopping mudam com frequencia; confirme o checkout no parceiro.",
    ]

    if data.acquisition_cost_cpm > 0:
        reasons.append(f"Com o custo informado, o resgate custa R$ {effective_cost:.2f} e economiza R$ {savings:.2f}.")
    else:
        warnings.append("Sem custo de aquisicao informado, a conta mede valor de uso, nao lucro financeiro.")

    if data.cash_copay or data.shipping_cost:
        warnings.append("Coparticipacao em dinheiro e frete reduzem o valor real das milhas.")

    if value_cpm >= data.minimum_value_cpm and savings > 0:
        recommendation = "USE_MILES_FOR_SHOPPING"
        title = "Resgate aceitavel para compra"
    elif value_cpm >= data.minimum_value_cpm * 0.85 and savings > 0:
        recommendation = "COMPARE_BEFORE_REDEEMING"
        title = "Compare antes de resgatar"
        warnings.append("O valor esta perto do minimo, mas pode ser pior que guardar milhas para viagem.")
    else:
        recommendation = "PAY_CASH_FOR_PRODUCT"
        title = "Pague em dinheiro"
        warnings.append("O valor por milha ficou abaixo do minimo definido para compras.")

    return ShoppingRedemptionResult(
        recommendation=recommendation,
        title=title,
        value_cpm=round(value_cpm, 2),
        minimum_value_cpm=round(data.minimum_value_cpm, 2),
        net_value=round(net_value, 2),
        effective_cost=round(effective_cost, 2),
        estimated_savings=round(savings, 2),
        reasons=reasons,
        warnings=warnings,
    )


def _validate(data: ShoppingRedemptionInput) -> None:
    if data.cash_value <= 0:
        raise ValueError("O valor em dinheiro deve ser maior que zero.")
    if data.miles_required <= 0:
        raise ValueError("A quantidade de milhas deve ser maior que zero.")
    if min(data.cash_copay, data.shipping_cost, data.acquisition_cost_cpm, data.minimum_value_cpm) < 0:
        raise ValueError("Valores da compra nao podem ser negativos.")
    if data.cash_copay + data.shipping_cost >= data.cash_value:
        raise ValueError("Coparticipacao e frete devem ser menores que o valor do produto.")
