from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil, floor
from typing import Any


BENCHMARKS = {
    "domestic": {"label": "Voo nacional", "target_cpm": 2.0},
    "international": {"label": "Voo internacional economica", "target_cpm": 2.5},
    "business": {"label": "Executiva ou primeira classe", "target_cpm": 4.0},
    "hotel": {"label": "Hospedagem", "target_cpm": 1.8},
}


@dataclass(frozen=True)
class DecisionInput:
    cash_price: float
    miles_required: int
    taxes: float = 0
    current_balance: int = 0
    acquisition_cost_cpm: float = 0
    transferable_points: int = 0
    transfer_bonus_percent: float = 0
    expires_in_days: int | None = None
    category: str = "domestic"
    mixed_miles_required: int = 0
    mixed_cash_amount: float = 0
    card_name: str = ""
    card_net_cost: float = 0
    card_benefit_value: float = 0
    card_minimum_spend: float = 0
    card_period_points: int = 0


@dataclass(frozen=True)
class DecisionResult:
    recommendation: str
    title: str
    score: int
    cash_price: float
    miles_required: int
    redemption_value_cpm: float
    target_value_cpm: float
    effective_miles_cost: float
    effective_redemption_cost: float
    estimated_savings: float
    miles_shortage: int
    points_to_transfer: int
    mixed_enabled: bool
    mixed_miles_required: int
    mixed_cash_amount: float
    mixed_value_cpm: float
    mixed_effective_cost: float
    mixed_savings: float
    mixed_miles_shortage: int
    mixed_points_to_transfer: int
    reasons: list[str]
    warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def analyze_redemption(data: DecisionInput) -> DecisionResult:
    _validate(data)

    benchmark = BENCHMARKS.get(data.category, BENCHMARKS["domestic"])
    target = benchmark["target_cpm"]
    warnings: list[str] = []
    reasons: list[str] = []

    if data.expires_in_days is not None and data.expires_in_days <= 30:
        target *= 0.75
        warnings.append("Milhas vencem em ate 30 dias; o criterio foi ajustado para evitar perda total.")
    elif data.expires_in_days is not None and data.expires_in_days <= 90:
        target *= 0.85
        warnings.append("Milhas vencem em ate 90 dias; vale aceitar um resgate um pouco menos eficiente.")

    net_cash_value = max(data.cash_price - data.taxes, 0)
    redemption_value = net_cash_value * 100 / data.miles_required
    effective_miles_cost = data.miles_required * data.acquisition_cost_cpm / 100
    effective_redemption_cost = data.taxes + effective_miles_cost
    savings = data.cash_price - effective_redemption_cost

    transferable_miles = floor(
        data.transferable_points * (1 + data.transfer_bonus_percent / 100)
    )
    shortage = max(data.miles_required - data.current_balance, 0)
    can_cover = data.current_balance + transferable_miles >= data.miles_required
    points_to_transfer = 0
    if shortage and data.transfer_bonus_percent > -100:
        points_to_transfer = ceil(shortage / (1 + data.transfer_bonus_percent / 100))

    mixed_enabled = data.mixed_miles_required > 0 and data.mixed_cash_amount > 0
    mixed_value = 0.0
    mixed_effective_cost = 0.0
    mixed_savings = 0.0
    mixed_shortage = 0
    mixed_points_to_transfer = 0
    mixed_can_cover = False
    if mixed_enabled:
        mixed_value = max(data.cash_price - data.mixed_cash_amount, 0) * 100 / data.mixed_miles_required
        mixed_effective_cost = data.mixed_cash_amount + data.mixed_miles_required * data.acquisition_cost_cpm / 100
        mixed_savings = data.cash_price - mixed_effective_cost
        mixed_shortage = max(data.mixed_miles_required - data.current_balance, 0)
        mixed_can_cover = data.current_balance + transferable_miles >= data.mixed_miles_required
        if mixed_shortage:
            mixed_points_to_transfer = ceil(mixed_shortage / (1 + data.transfer_bonus_percent / 100))

    value_ratio = redemption_value / target
    score = round(max(0, min(100, 50 + (value_ratio - 1) * 45)))
    if savings <= 0:
        score = min(score, 35)
    if shortage and not can_cover:
        score = min(score, 25)

    reasons.append(
        f"Cada milha gera {redemption_value:.2f} centavos de valor; a referencia para {benchmark['label'].lower()} e {target:.2f}."
    )
    if data.acquisition_cost_cpm > 0:
        reasons.append(
            f"Considerando o custo de aquisicao, o resgate custa R$ {effective_redemption_cost:.2f} e economiza R$ {savings:.2f}."
        )
    else:
        reasons.append(
            "O custo historico das milhas nao foi informado; a economia considera apenas as taxas."
        )
    if data.card_name:
        reasons.append(
            f"CPM alimentado pelo cartao {data.card_name}: custo liquido R$ {data.card_net_cost:.2f}, beneficios abatidos R$ {data.card_benefit_value:.2f} e {data.card_period_points:,} pontos no periodo."
        )
        if data.card_minimum_spend > 0:
            reasons.append(f"Gasto minimo considerado para desconto/isencao do cartao: R$ {data.card_minimum_spend:.2f} por mes.")

    if shortage and can_cover:
        reasons.append(
            f"Faltam {shortage:,} milhas; transfira aproximadamente {points_to_transfer:,} pontos com bonus de {data.transfer_bonus_percent:.0f}%."
        )
    elif shortage:
        warnings.append(
            f"O saldo, mesmo apos a transferencia, nao cobre as {shortage:,} milhas que faltam."
        )

    pure_qualifies = can_cover and redemption_value >= target and savings > 0
    mixed_qualifies = (
        mixed_enabled
        and mixed_can_cover
        and mixed_value >= target * 0.8
        and mixed_savings > 0
        and mixed_effective_cost < data.cash_price
    )
    choose_mixed = mixed_qualifies and (not pure_qualifies or mixed_effective_cost < effective_redemption_cost)

    if choose_mixed:
        recommendation = "USE_MILES_AND_CASH"
        title = "Use milhas + dinheiro"
        score = round(max(0, min(100, 50 + (mixed_value / target - 1) * 45)))
        reasons.append(
            f"A opcao mista custa R$ {mixed_effective_cost:.2f}, usa {data.mixed_miles_required:,} milhas e economiza R$ {mixed_savings:.2f}."
        )
        if mixed_shortage:
            reasons.append(f"Para a opcao mista, transfira aproximadamente {mixed_points_to_transfer:,} pontos.")
    elif not can_cover:
        recommendation = "INSUFFICIENT_BALANCE"
        title = "Saldo insuficiente"
    elif redemption_value >= target and savings > 0 and shortage:
        recommendation = "TRANSFER_AND_USE"
        title = "Transfira e emita com milhas"
    elif redemption_value >= target and savings > 0:
        recommendation = "USE_MILES"
        title = "Use as milhas"
    elif redemption_value < target * 0.8 or savings <= 0:
        recommendation = "PAY_CASH"
        title = "Pague em dinheiro"
    else:
        recommendation = "WAIT_OR_COMPARE"
        title = "Compare outras datas"
        reasons.append("O valor esta perto da referencia, mas ainda nao e uma oportunidade clara.")

    if mixed_enabled and not mixed_can_cover:
        warnings.append("O saldo e os pontos transferiveis nao cobrem a quantidade exigida na opcao milhas + dinheiro.")
    elif mixed_enabled and not mixed_qualifies:
        warnings.append("A opcao milhas + dinheiro nao supera o custo ou o valor minimo das alternativas.")

    if data.transfer_bonus_percent and shortage == 0:
        warnings.append("Nao transfira pontos apenas por causa do bonus: o saldo atual ja cobre a emissao.")
    if data.taxes > data.cash_price * 0.35:
        warnings.append("As taxas representam mais de 35% do preco; confira se a emissao realmente inclui tudo.")

    return DecisionResult(
        recommendation=recommendation,
        title=title,
        score=score,
        cash_price=round(data.cash_price, 2),
        miles_required=data.miles_required,
        redemption_value_cpm=round(redemption_value, 2),
        target_value_cpm=round(target, 2),
        effective_miles_cost=round(effective_miles_cost, 2),
        effective_redemption_cost=round(mixed_effective_cost if choose_mixed else effective_redemption_cost, 2),
        estimated_savings=round(mixed_savings if choose_mixed else savings, 2),
        miles_shortage=shortage,
        points_to_transfer=points_to_transfer if shortage else 0,
        mixed_enabled=mixed_enabled,
        mixed_miles_required=data.mixed_miles_required,
        mixed_cash_amount=round(data.mixed_cash_amount, 2),
        mixed_value_cpm=round(mixed_value, 2),
        mixed_effective_cost=round(mixed_effective_cost, 2),
        mixed_savings=round(mixed_savings, 2),
        mixed_miles_shortage=mixed_shortage,
        mixed_points_to_transfer=mixed_points_to_transfer,
        reasons=reasons,
        warnings=warnings,
    )


def _validate(data: DecisionInput) -> None:
    if data.cash_price <= 0:
        raise ValueError("O preco em dinheiro deve ser maior que zero.")
    if data.miles_required <= 0:
        raise ValueError("A quantidade de milhas deve ser maior que zero.")
    if data.taxes < 0 or data.current_balance < 0 or data.transferable_points < 0:
        raise ValueError("Taxas e saldos nao podem ser negativos.")
    if data.taxes >= data.cash_price:
        raise ValueError("As taxas devem ser menores que o preco em dinheiro.")
    if data.acquisition_cost_cpm < 0:
        raise ValueError("O custo por milha nao pode ser negativo.")
    if data.transfer_bonus_percent < 0:
        raise ValueError("O bonus de transferencia nao pode ser negativo.")
    if data.mixed_miles_required < 0 or data.mixed_cash_amount < 0:
        raise ValueError("Milhas e dinheiro da opcao mista nao podem ser negativos.")
    if data.card_net_cost < 0 or data.card_benefit_value < 0 or data.card_minimum_spend < 0 or data.card_period_points < 0:
        raise ValueError("Dados do cartao nao podem ser negativos.")
    if bool(data.mixed_miles_required) != bool(data.mixed_cash_amount):
        raise ValueError("Informe milhas e dinheiro juntos para analisar a opcao mista.")
    if data.mixed_cash_amount >= data.cash_price:
        raise ValueError("A parcela em dinheiro da opcao mista deve ser menor que a tarifa integral.")
    if data.category not in BENCHMARKS:
        raise ValueError("Categoria de viagem invalida.")


def interactive_cli() -> None:
    print("\nMilhaCerta - Motor de decisao\n")
    print("Categorias: domestic, international, business, hotel")
    category = input("Categoria [domestic]: ").strip() or "domestic"
    values = DecisionInput(
        cash_price=float(input("Preco em dinheiro (R$): ").replace(",", ".")),
        miles_required=int(input("Milhas exigidas: ")),
        taxes=float((input("Taxas (R$) [0]: ") or "0").replace(",", ".")),
        current_balance=int(input("Saldo atual [0]: ") or "0"),
        acquisition_cost_cpm=float((input("Custo por milha em centavos [0]: ") or "0").replace(",", ".")),
        transferable_points=int(input("Pontos transferiveis [0]: ") or "0"),
        transfer_bonus_percent=float((input("Bonus de transferencia (%) [0]: ") or "0").replace(",", ".")),
        expires_in_days=int(input("Dias ate o vencimento [365]: ") or "365"),
        category=category,
        mixed_miles_required=int(input("Milhas na opcao mista [0]: ") or "0"),
        mixed_cash_amount=float((input("Dinheiro na opcao mista (R$) [0]: ") or "0").replace(",", ".")),
    )
    result = analyze_redemption(values)
    print(f"\nDECISAO: {result.title}")
    print(f"Nota da oportunidade: {result.score}/100")
    print(f"Valor obtido: {result.redemption_value_cpm:.2f} centavos por milha")
    print(f"Economia estimada: R$ {result.estimated_savings:.2f}")
    for reason in result.reasons:
        print(f"- {reason}")
    for warning in result.warnings:
        print(f"! {warning}")


if __name__ == "__main__":
    interactive_cli()
