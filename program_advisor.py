from __future__ import annotations

from dataclasses import asdict, dataclass
from math import ceil
from typing import Any


PROGRAMS = {
    "smiles": {
        "name": "Smiles",
        "route_affinity": {"brazil": 30, "south_america": 22, "north_america": 20, "europe": 22, "other": 16},
        "goal_affinity": {"lowest_points": 18, "premium": 20, "flexibility": 20, "family": 18},
        "strength": "Rede ampla de resgates; compare sempre taxas e trechos com parceiros.",
    },
    "latam_pass": {
        "name": "LATAM Pass",
        "route_affinity": {"brazil": 28, "south_america": 30, "north_america": 24, "europe": 24, "other": 18},
        "goal_affinity": {"lowest_points": 20, "premium": 24, "flexibility": 18, "family": 17},
        "strength": "Forte para rotas atendidas pela LATAM, especialmente Brasil e America do Sul.",
    },
    "azul_fidelidade": {
        "name": "Azul Fidelidade",
        "route_affinity": {"brazil": 30, "south_america": 18, "north_america": 22, "europe": 18, "other": 14},
        "goal_affinity": {"lowest_points": 18, "premium": 16, "flexibility": 19, "family": 22},
        "strength": "Especialmente relevante para cidades brasileiras e malha regional.",
    },
    "executive_club": {
        "name": "British Airways Executive Club",
        "route_affinity": {"brazil": 14, "south_america": 25, "north_america": 24, "europe": 29, "other": 22},
        "goal_affinity": {"lowest_points": 25, "premium": 24, "flexibility": 20, "family": 15},
        "strength": "Programa Avios forte para Oneworld, trechos curtos e algumas oportunidades com LATAM, Qatar e Finnair.",
    },
    "iberia_plus": {
        "name": "Iberia Plus",
        "route_affinity": {"brazil": 16, "south_america": 24, "north_america": 18, "europe": 30, "other": 20},
        "goal_affinity": {"lowest_points": 25, "premium": 23, "flexibility": 18, "family": 15},
        "strength": "Programa Avios especialmente util para emissoes via Madri e datas fora de pico.",
    },
    "qatar_privilege_club": {
        "name": "Qatar Privilege Club",
        "route_affinity": {"brazil": 14, "south_america": 20, "north_america": 23, "europe": 24, "other": 30},
        "goal_affinity": {"lowest_points": 22, "premium": 28, "flexibility": 21, "family": 14},
        "strength": "Programa Avios relevante para Qatar Airways, Oneworld e cabines premium quando houver award.",
    },
    "finnair_plus": {
        "name": "Finnair Plus",
        "route_affinity": {"brazil": 12, "south_america": 18, "north_america": 22, "europe": 27, "other": 22},
        "goal_affinity": {"lowest_points": 22, "premium": 23, "flexibility": 20, "family": 14},
        "strength": "Programa Avios para pesquisar Oneworld e conexoes via Helsinki quando a disponibilidade aparecer.",
    },
    "aer_lingus_aerclub": {
        "name": "Aer Lingus AerClub",
        "route_affinity": {"brazil": 10, "south_america": 15, "north_america": 25, "europe": 26, "other": 18},
        "goal_affinity": {"lowest_points": 23, "premium": 18, "flexibility": 17, "family": 14},
        "strength": "Programa Avios para investigar Irlanda, Reino Unido e rotas transatlanticas com taxas competitivas.",
    },
}

RESEARCH_PROGRAMS = {
    "aadvantage": {"name": "AAdvantage", "regions": {"north_america": 30, "europe": 22, "other": 24}, "goals": {"premium": 28, "lowest_points": 21}, "note": "Pesquisar Oneworld, parceiras elegiveis e possiveis tabelas fixas antes de transferir."},
    "aeroplan": {"name": "Aeroplan", "regions": {"north_america": 28, "europe": 27, "other": 28}, "goals": {"premium": 28, "flexibility": 25}, "note": "Pesquisar combinacoes internacionais, conexoes e stopover quando permitido."},
    "mileageplus": {"name": "MileagePlus", "regions": {"north_america": 30, "europe": 25, "other": 24}, "goals": {"premium": 25, "flexibility": 24}, "note": "Usar como programa coringa para Star Alliance, United e rotas parceiras visiveis em ferramentas award."},
    "tap_miles_go": {"name": "TAP Miles&Go", "regions": {"europe": 30, "other": 18}, "goals": {"premium": 22, "flexibility": 24}, "note": "Pesquisar especialmente itinerarios entre Brasil e Europa via Portugal."},
    "avios": {"name": "Programas Avios", "regions": {"europe": 29, "other": 21}, "goals": {"lowest_points": 27, "premium": 23}, "note": "Pesquisar trechos curtos, voos elegiveis e possibilidade de combinar Avios."},
    "executive_club": {"name": "Executive Club", "regions": {"south_america": 25, "europe": 28, "other": 22}, "goals": {"lowest_points": 25, "premium": 24}, "note": "Pesquisar Oneworld, LATAM, Qatar, Finnair e rotas em que Avios ofereca custo competitivo."},
    "iberia_plus": {"name": "Iberia Plus", "regions": {"south_america": 24, "europe": 29, "other": 20}, "goals": {"lowest_points": 25, "premium": 23}, "note": "Pesquisar emissao via Madri, Oneworld e combinacao de Avios quando a rota favorece Iberia."},
    "qatar_privilege_club": {"name": "Privilege Club", "regions": {"europe": 24, "north_america": 23, "other": 28}, "goals": {"premium": 27, "lowest_points": 22}, "note": "Pesquisar Qatar, Avios e oportunidades LATAM em alta temporada quando houver disponibilidade."},
    "finnair_plus": {"name": "Finnair Plus", "regions": {"europe": 26, "north_america": 22, "other": 22}, "goals": {"premium": 23, "lowest_points": 22}, "note": "Pesquisar Oneworld e conexoes via Helsinki quando Avios for competitivo."},
    "aer_lingus_aerclub": {"name": "Aer Lingus AerClub", "regions": {"north_america": 25, "europe": 26, "other": 18}, "goals": {"lowest_points": 23, "premium": 18}, "note": "Pesquisar Irlanda, Reino Unido e transatlanticos quando taxas e disponibilidade favorecerem Avios."},
    "lifemiles": {"name": "LifeMiles", "regions": {"north_america": 24, "europe": 25, "other": 26}, "goals": {"lowest_points": 24, "premium": 25}, "note": "Pesquisar tabelas award e disponibilidade internacional nas companhias elegiveis."},
    "miles_more": {"name": "Miles&More", "regions": {"europe": 28, "north_america": 18, "other": 22}, "goals": {"premium": 28, "flexibility": 20}, "note": "Pesquisar Lufthansa Group e Star Alliance, especialmente quando cabine premium ou primeira classe entrar no objetivo."},
    "mileage_plan": {"name": "Mileage Plan", "regions": {"north_america": 28, "south_america": 20, "other": 23}, "goals": {"premium": 25, "lowest_points": 23}, "note": "Pesquisar Oneworld, LATAM e oportunidades com parceiras quando houver tabela favoravel."},
    "flying_blue": {"name": "Flying Blue", "regions": {"europe": 28, "north_america": 20, "other": 18}, "goals": {"premium": 24, "lowest_points": 22}, "note": "Pesquisar oportunidades e tarifas promocionais para Europa."},
    "virgin_flying_club": {"name": "Virgin Flying Club", "regions": {"europe": 27, "north_america": 24, "other": 20}, "goals": {"premium": 25, "lowest_points": 24}, "note": "Pesquisar oportunidades em parceiras SkyTeam, LATAM, Delta e AF/KLM quando a rota aparecer."},
    "connectmiles": {"name": "ConnectMiles", "regions": {"brazil": 22, "south_america": 28, "north_america": 25, "europe": 23, "other": 20}, "goals": {"lowest_points": 26, "premium": 23}, "note": "Pesquisar Copa, GOL, Azul e Star Alliance como alternativa quando a cotacao em milhas for competitiva."},
    "atmos_rewards": {"name": "Atmos Rewards", "regions": {"north_america": 27, "europe": 24, "other": 23}, "goals": {"premium": 24, "lowest_points": 23}, "note": "Pesquisar Oneworld e parceiras como Aer Lingus quando houver classe award elegivel."},
    "suma": {"name": "SUMA", "regions": {"europe": 23, "south_america": 18, "other": 18}, "goals": {"lowest_points": 21, "premium": 20}, "note": "Pesquisar Air Europa e conexoes SkyTeam quando o material indicar oportunidade, confirmando disponibilidade atual."},
}


@dataclass(frozen=True)
class ProgramQuote:
    program: str
    miles_required: int = 0
    current_balance: int = 0
    bonus_percent: float = 0


@dataclass(frozen=True)
class ProgramAdviceInput:
    region: str
    goal: str
    bank_points: int
    quotes: list[ProgramQuote]


@dataclass(frozen=True)
class ProgramRanking:
    program: str
    name: str
    score: int
    position: int
    miles_required: int
    bonus_percent: float
    miles_after_bonus_per_1000: int
    points_to_transfer: int
    can_issue: bool
    status: str
    strength: str
    reasons: list[str]
    warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def rank_programs(data: ProgramAdviceInput) -> list[ProgramRanking]:
    _validate(data)
    drafts: list[dict[str, Any]] = []

    for quote in data.quotes:
        profile = PROGRAMS[quote.program]
        shortage = max(quote.miles_required - quote.current_balance, 0)
        points_needed = ceil(shortage / (1 + quote.bonus_percent / 100)) if shortage else 0
        can_issue = quote.miles_required > 0 and points_needed <= data.bank_points
        score = profile["route_affinity"][data.region] + profile["goal_affinity"][data.goal]
        reasons = [profile["strength"]]
        warnings: list[str] = []

        if quote.miles_required:
            score += 12
            if shortage == 0:
                score += 22
                reasons.append("O saldo atual ja cobre a emissao; nao e necessario transferir pontos.")
            elif can_issue:
                score += 14
                reasons.append(
                    f"Com bonus de {quote.bonus_percent:.0f}%, transfira cerca de {points_needed:,} pontos para completar o saldo."
                )
            else:
                score -= 18
                warnings.append("Os pontos bancarios informados nao completam esta emissao.")
        else:
            warnings.append("Informe quantas milhas o programa esta cobrando para comparar o custo real.")
            if quote.bonus_percent:
                warnings.append("Bonus sem emissao encontrada e transferencia especulativa; os pontos podem ficar presos no programa.")

        if quote.bonus_percent >= 80:
            score += 10
            reasons.append("O bonus reduz bastante a quantidade de pontos bancarios necessaria.")
        elif quote.bonus_percent >= 30:
            score += 5

        drafts.append({
            "quote": quote,
            "profile": profile,
            "points_needed": points_needed,
            "can_issue": can_issue,
            "score": score,
            "reasons": reasons,
            "warnings": warnings,
        })

    quoted = [item for item in drafts if item["quote"].miles_required > 0]
    if quoted:
        lowest_points = min(item["points_needed"] for item in quoted)
        for item in quoted:
            if item["points_needed"] == lowest_points:
                item["score"] += 20
                item["reasons"].append("E a opcao que consome menos pontos bancarios nesta comparacao.")
            elif lowest_points > 0:
                penalty = min(15, round((item["points_needed"] / lowest_points - 1) * 20))
                item["score"] -= penalty

    drafts.sort(key=lambda item: (item["can_issue"], item["score"]), reverse=True)
    results: list[ProgramRanking] = []
    for position, item in enumerate(drafts, start=1):
        quote = item["quote"]
        if not quote.miles_required:
            status = "Falta cotacao"
        elif item["can_issue"]:
            status = "Emissao viavel"
        else:
            status = "Saldo insuficiente"
        results.append(ProgramRanking(
            program=quote.program,
            name=item["profile"]["name"],
            score=max(0, min(100, item["score"])),
            position=position,
            miles_required=quote.miles_required,
            bonus_percent=quote.bonus_percent,
            miles_after_bonus_per_1000=round(1000 * (1 + quote.bonus_percent / 100)),
            points_to_transfer=item["points_needed"],
            can_issue=item["can_issue"],
            status=status,
            strength=item["profile"]["strength"],
            reasons=item["reasons"],
            warnings=item["warnings"],
        ))
    return results


def suggest_research_programs(region: str, goal: str, limit: int = 3) -> list[dict[str, Any]]:
    suggestions = []
    for program_id, profile in RESEARCH_PROGRAMS.items():
        score = profile["regions"].get(region, 12) + profile["goals"].get(goal, 12)
        suggestions.append({
            "program": program_id,
            "name": profile["name"],
            "research_score": score,
            "note": profile["note"],
            "warning": "Confirme parceiros, tabela, taxas e disponibilidade atuais antes de transferir.",
        })
    suggestions.sort(key=lambda item: item["research_score"], reverse=True)
    return suggestions[:limit]


def _validate(data: ProgramAdviceInput) -> None:
    if data.region not in {"brazil", "south_america", "north_america", "europe", "other"}:
        raise ValueError("Regiao invalida.")
    if data.goal not in {"lowest_points", "premium", "flexibility", "family"}:
        raise ValueError("Objetivo invalido.")
    if data.bank_points < 0:
        raise ValueError("O saldo de pontos bancarios nao pode ser negativo.")
    if not data.quotes:
        raise ValueError("Informe ao menos um programa.")
    for quote in data.quotes:
        if quote.program not in PROGRAMS:
            raise ValueError("Programa de fidelidade invalido.")
        if min(quote.miles_required, quote.current_balance, quote.bonus_percent) < 0:
            raise ValueError("Milhas, saldo e bonus nao podem ser negativos.")
