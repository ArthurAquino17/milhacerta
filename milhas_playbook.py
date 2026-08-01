from __future__ import annotations

from math import isfinite
from typing import Any
import unicodedata


AVIOS_PROGRAMS = {
    "executive_club",
    "british_airways_club",
    "iberia_plus",
    "iberia_club",
    "qatar_privilege_club",
    "finnair_plus",
    "aer_lingus_aerclub",
    "avios",
}

AEGEAN_PROGRAMS = {"aegean_miles_bonus", "miles+bonus", "aegean"}
REVOLUT_REFERENCE_CPM = 6.8
ROVE_STRONG_CPM = 3.5


ADVANCED_PLAYBOOK_BASE = {
    "source": "resumao_milhas_funil_avios.odt",
    "funnel": [
        "Objetivo: destino, datas, cabine, passageiros e teto de custo.",
        "Rotas: mapear voos diretos, hubs e conexoes alternativas.",
        "Companhias: identificar quem opera cada trecho.",
        "Parceiros: comparar programas que emitem a companhia escolhida.",
        "Geracao: comprar, transferir ou gerar pontos apenas depois da disponibilidade.",
    ],
    "avios": {
        "programs": ["Iberia Plus", "British Airways Executive Club", "Qatar Privilege Club", "Finnair Plus"],
        "rule": "Avios e ecossistema; compare o programa emissor, taxas, pico/fora de pico e disponibilidade antes de mover pontos.",
    },
    "stacking": {
        "rove_miles": "Hospedagem com multiplicador so vale quando o custo incremental compra milhas baratas e a viagem esta firme.",
        "revolut": "Compra recorrente entra como complemento de saldo, usando referencia local de R$ 68 por 1.000 pontos.",
        "aegean": "Aegean entra como pesquisa Star Alliance/Emirates; confirme disponibilidade, YQ e emissao por telefone.",
    },
    "guardrails": [
        "Nao transferir por bonus sem voo, data, classe e disponibilidade conferidos.",
        "Somar milhas, taxas, servico, cancelamento, cambio, IOF e risco operacional.",
        "Tratar valores do material como referencia de estudo, nao cotacao oficial.",
    ],
}


def redemption_playbook(payload: dict[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    program = _program_key(payload.get("decision_program") or payload.get("program") or "")
    route_region = str(payload.get("route_region") or payload.get("region") or "").strip().lower()
    cabin = str(payload.get("cabin") or payload.get("category") or "").strip().lower()
    pricing_model = str(payload.get("decision_pricing_model") or payload.get("pricing_model") or "").strip().lower()
    cash_price = _number(payload.get("cash_price"))
    taxes = _number(payload.get("taxes"))
    miles_required = _integer(payload.get("miles_required"))
    current_balance = _integer(payload.get("current_balance"))
    transferable_points = _integer(payload.get("transferable_points"))
    transfer_bonus = _number(payload.get("transfer_bonus_percent"))
    acquisition_cpm = _number(payload.get("acquisition_cost_cpm"))
    value_cpm = _number(analysis.get("redemption_value_cpm"))
    target_cpm = _number(analysis.get("target_value_cpm"))
    savings = _number(analysis.get("estimated_savings"))
    shortage = max(miles_required - current_balance, 0)
    transferable_miles = int(transferable_points * (1 + transfer_bonus / 100)) if transfer_bonus > -100 else 0

    opportunities: list[dict[str, Any]] = []
    warnings: list[str] = []
    actions: list[str] = []
    flags: list[str] = []

    if value_cpm and target_cpm and value_cpm >= target_cpm:
        opportunities.append(_item(
            "value",
            "Valor por milha acima da referencia",
            f"O resgate entrega {value_cpm:.2f} cpm contra referencia de {target_cpm:.2f} cpm.",
        ))
    elif value_cpm:
        warnings.append("Valor por milha abaixo da referencia; procurar datas, hubs ou programa alternativo antes de emitir.")

    if pricing_model == "fixed":
        flags.append("fixed_table")
        opportunities.append(_item(
            "fixed_table",
            "Tabela fixa detectada",
            "Priorize confirmar disponibilidade e taxas, porque tabela fixa pode superar precificacao dinamica quando a tarifa em dinheiro esta alta.",
        ))

    if program in AVIOS_PROGRAMS:
        flags.append("avios")
        opportunities.append(_item(
            "avios_ecosystem",
            "Comparar Avios entre emissores",
            "Teste Iberia, British, Qatar e Finnair para a mesma rota; o custo pode mudar por tabela, distancia, parceiro e taxa.",
        ))
        actions.append("Salvar numero do voo, data, horario, cabine e classe award antes de tentar emissao por British, Finnair, Iberia ou Qatar.")
        warnings.append("Avios pode ter desagio na geracao e regras diferentes por emissor; nao trate todos os programas como iguais.")
        if route_region in {"south_america", "north_america", "brazil"}:
            opportunities.append(_item(
                "avios_partner_chat",
                "Pesquisar oportunidade parceira",
                "Para LATAM, American ou Alaska, valide se o assento foi liberado para parceiros antes de transferir Avios.",
            ))

    if _looks_international(route_region, cabin) and program not in AVIOS_PROGRAMS:
        opportunities.append(_item(
            "partner_search",
            "Pesquisar programas parceiros",
            "Antes de emitir no programa atual, compare nacionais com Avios, Aeroplan, LifeMiles, ConnectMiles ou AAdvantage conforme a rota.",
        ))

    if program in AEGEAN_PROGRAMS or ("business" in cabin and route_region in {"europe", "asia", "middle_east", "other"}):
        flags.append("aegean_research")
        opportunities.append(_item(
            "aegean_playbook",
            "Aegean como pesquisa Star Alliance/Emirates",
            "Use United ou Aeroplan como radar de disponibilidade, depois confirme com Miles+Bonus taxas, zonas e emissao por telefone.",
        ))
        warnings.append("Aegean pode repassar YQ e taxa de atendimento; some tudo antes de concluir que a tabela e barata.")

    if shortage:
        actions.append(f"Faltam {shortage:,} milhas; primeiro confirme disponibilidade, depois calcule a menor fonte de geracao.")
        if transferable_miles >= shortage:
            actions.append("Os pontos transferiveis podem cobrir a falta; usar bonus apenas se a emissao ja estiver validada.")
        revolut_cost = shortage * REVOLUT_REFERENCE_CPM / 100
        revolut_ok = savings > revolut_cost and value_cpm > REVOLUT_REFERENCE_CPM
        opportunities.append(_item(
            "revolut_completion",
            "Revolut como complemento de saldo",
            f"Referencia do documento: R$ 68 por 1.000 pontos. Completar {shortage:,} pontos custaria cerca de R$ {revolut_cost:.2f}.",
            viable=revolut_ok,
        ))
    else:
        warnings.append("Se o saldo ja cobre a emissao, nao transfira pontos apenas por causa de bonus.")

    if taxes and cash_price and taxes > cash_price * 0.35:
        warnings.append("Taxas acima de 35% do preco em dinheiro; conferir YQ, servico e bagagem antes de emitir.")
    if acquisition_cpm and value_cpm and acquisition_cpm > value_cpm:
        warnings.append("Custo historico da milha esta maior que o valor obtido; pagar em dinheiro pode preservar valor.")

    actions = _dedupe(actions + [
        "Comparar preco em dinheiro no Google Flights/ITA Matrix antes de mover pontos.",
        "Pesquisar disponibilidade award no Seats.aero e confirmar no programa emissor.",
        "Guardar prints de milhas, taxas, regras e prazo de cancelamento.",
    ])

    return {
        "source": ADVANCED_PLAYBOOK_BASE["source"],
        "flags": flags,
        "funnel": _funnel_status(cash_price, miles_required, program, shortage),
        "opportunities": opportunities,
        "warnings": _dedupe(warnings),
        "next_actions": actions,
    }


def daily_playbook(result: dict[str, Any]) -> dict[str, Any]:
    best = result.get("best_option") or {}
    payload = {
        "program": best.get("program", ""),
        "pricing_model": best.get("pricing_model", ""),
        "cash_price": result.get("cash_price", 0),
        "taxes": best.get("fees", result.get("taxes", 0)),
        "miles_required": best.get("miles_required", result.get("estimated_miles", 0)),
        "current_balance": 0,
        "route_region": result.get("route_region", ""),
        "cabin": result.get("cabin", ""),
    }
    analysis = {
        "redemption_value_cpm": best.get("value_cpm", 0),
        "target_value_cpm": result.get("mile_value_per_thousand", 0) / 10 if result.get("mile_value_per_thousand") else 0,
        "estimated_savings": best.get("estimated_savings_vs_cash", 0),
    }
    playbook = redemption_playbook(payload, analysis)
    playbook["quick_summary"] = "Ordene por valor por milha, mas so emita depois de confirmar disponibilidade e taxa no programa."
    return playbook


def hotel_playbook(payload: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    cash_total = _number(payload.get("cash_total"))
    alternative_cash_total = _number(payload.get("alternative_cash_total"))
    earned_points = _integer(payload.get("cash_points_earned"))
    earned_value_cpm = _number(payload.get("earned_point_value_cpm"))
    non_refundable = _bool(payload.get("non_refundable"))
    cashback_percent = _number(payload.get("cashback_percent"))

    warnings: list[str] = []
    opportunities: list[dict[str, Any]] = []
    actions = [
        "Comparar reserva direta, OTA, portal de milhas e cashback na mesma data.",
        "Confirmar se cupom externo invalida cashback ou pontos.",
        "Registrar regra de cancelamento, prazo de credito dos pontos e tarifa final.",
    ]

    if earned_points:
        earned_value = earned_points * earned_value_cpm / 100
        opportunities.append(_item(
            "hotel_points_machine",
            "Hospedagem como geradora de milhas",
            f"A reserva gera {earned_points:,} pontos com valor estimado de R$ {earned_value:.2f}.",
        ))
    if alternative_cash_total and earned_points:
        premium = max(cash_total - alternative_cash_total, 0)
        generated_cpm = premium * 100 / earned_points if earned_points else 0
        viable = premium == 0 or generated_cpm <= ROVE_STRONG_CPM
        opportunities.append(_item(
            "rove_style_multiplier",
            "Multiplicador estilo Rove",
            f"O custo incremental compra pontos a {generated_cpm:.2f} cpm; compare com o valor real do resgate futuro.",
            viable=viable,
        ))
        if not viable:
            warnings.append("Multiplicador de hospedagem ficou caro; nao pague diaria maior so para gerar pontos.")
    elif earned_points:
        warnings.append("Informe a tarifa alternativa comparavel para saber se o multiplicador realmente compra milhas baratas.")

    if non_refundable:
        warnings.append("Tarifa nao reembolsavel aumenta o risco; use apenas com viagem firme e retorno matematico claro.")
    if cashback_percent:
        warnings.append("Cashback precisa de rastreamento limpo; evite cupom ou app que anule a comissao.")

    return {
        "source": ADVANCED_PLAYBOOK_BASE["source"],
        "flags": ["hotel_multiplier"] if earned_points else [],
        "opportunities": opportunities,
        "warnings": _dedupe(warnings),
        "next_actions": actions,
        "cash_effective": result.get("cash_effective"),
    }


def _funnel_status(cash_price: float, miles_required: int, program: str, shortage: int) -> list[dict[str, str]]:
    return [
        _step("objective", "Objetivo e preco em dinheiro", bool(cash_price), "Defina rota, data, cabine, passageiros e teto em reais."),
        _step("route", "Rotas e hubs", True, "Mapeie voos diretos, hubs e conexoes alternativas antes de escolher programa."),
        _step("airlines", "Companhias operadoras", True, "Identifique quem voa cada trecho e quais aliancas/parceiras podem emitir."),
        _step("partners", "Programa emissor", bool(program), "Compare programa nacional, Avios e parceiros internacionais para a mesma rota."),
        _step("generation", "Geracao de milhas", bool(miles_required and not shortage), "Gere ou transfira pontos so depois de disponibilidade, milhas e taxas conferidas."),
    ]


def _step(step_id: str, label: str, ready: bool, detail: str) -> dict[str, str]:
    return {"id": step_id, "label": label, "status": "ready" if ready else "verify", "detail": detail}


def _item(item_id: str, title: str, detail: str, viable: bool | None = None) -> dict[str, Any]:
    item: dict[str, Any] = {"id": item_id, "title": title, "detail": detail}
    if viable is not None:
        item["viable"] = viable
    return item


def _looks_international(route_region: str, cabin: str) -> bool:
    return route_region in {"south_america", "north_america", "europe", "asia", "middle_east", "other"} or "business" in cabin


def _program_key(value: Any) -> str:
    text = _normalize(str(value or ""))
    aliases = {
        "british airways executive club": "executive_club",
        "executive club": "executive_club",
        "iberia plus": "iberia_plus",
        "qatar privilege club": "qatar_privilege_club",
        "privilege club": "qatar_privilege_club",
        "finnair plus": "finnair_plus",
        "miles bonus": "aegean_miles_bonus",
        "miles+bonus": "aegean_miles_bonus",
    }
    return aliases.get(text, text.replace(" ", "_").replace("-", "_"))


def _normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(ascii_text.lower().strip().split())


def _number(value: Any) -> float:
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return 0.0
    return number if isfinite(number) else 0.0


def _integer(value: Any) -> int:
    return max(0, int(_number(value)))


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").lower() in {"1", "true", "yes", "on", "sim"}


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        if item and item not in seen:
            result.append(item)
            seen.add(item)
    return result
