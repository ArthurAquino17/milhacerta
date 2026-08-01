"""Motor de IA de comparacao historica de tarifas por programa/companhia.

Este modulo implementa uma "IA" heuristica (sem dependencias externas) que:

1. Mantem um historico temporal (serie temporal) do valor entregue por milha
   (CPM - centavos por milha) de cada programa de fidelidade ou companhia,
   alimentado pelos dados do catalogo e pelas buscas reais do usuario.
2. Compara programas/companhias ao longo do tempo, detectando tendencias,
   volatilidade, melhores janelas e o programa com melhor custo-beneficio
   no momento.
3. Gera insights em linguagem natural (a parte "inteligente") explicando a
   evolucao e recomendando quando usar cada programa.

O valor de referencia usado e o CPM: quanto maior, melhor o valor entregue
ao usuario (cada milha "vale" mais centavos). A serie e semeada a partir do
catalogo para que a analise tenha dados imediatos, e depois e enriquecida
pelas buscas reais salvas em ``search_history``.

Dados agora armazenados e manipulados usando pandas DataFrame para maior
eficiencia e facilidade de analise.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from platform_paths import data_dir


# ---------------------------------------------------------------------------
# Estruturas de dados
# ---------------------------------------------------------------------------

@dataclass
class TariffSnapshot:
    """Um ponto da serie temporal de valor de um programa/companhia."""

    program_id: str
    program_name: str
    company: str
    observed_on: str          # YYYY-MM-DD
    cpm: float                # centavos por milha (valor entregue)
    cash_price: float
    miles_required: int
    route: str = ""
    source: str = "manual"    # "seed" | "search" | "manual"
    notes: str = ""


# ---------------------------------------------------------------------------
# Persistencia com DataFrame
# ---------------------------------------------------------------------------

def tariff_history_path() -> Path:
    return data_dir() / "tariff_history.pkl"


def _load_history() -> pd.DataFrame:
    """Carrega o historico de tarifas como DataFrame."""
    path = tariff_history_path()
    if not path.exists():
        # Retorna DataFrame vazio com colunas esperadas
        return pd.DataFrame(columns=[
            'program_id', 'program_name', 'company', 'observed_on',
            'cpm', 'cash_price', 'miles_required', 'route', 'source', 'notes'
        ])
    try:
        return pd.read_pickle(path)
    except (pd.errors.PickleError, OSError):
        # Se corrompido, retorna vazio
        return pd.DataFrame(columns=[
            'program_id', 'program_name', 'company', 'observed_on',
            'cpm', 'cash_price', 'miles_required', 'route', 'source', 'notes'
        ])


def _save_history(df: pd.DataFrame) -> None:
    """Salva o historico de tarifas em formato pickle."""
    path = tariff_history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_pickle(path)


def _program_baselines() -> list[dict[str, Any]]:
    """Retorna a lista de programas do catalogo com um CPM base estimado.

    O CPM base e derivado das faixas de referencia do motor de decisao e
    das caracteristicas do programa (tipo e regiao). E apenas uma semente:
    os dados reais de busca ajustam a serie ao longo do tempo.
    """
    from catalog import LOYALTY_PROGRAMS

    baselines: list[dict[str, Any]] = []
    for entry in LOYALTY_PROGRAMS:
        program_id, name, kind, country, company = entry[:5]
        # CPM de referencia por tipo de programa (centavos/milha).
        if kind == "airline":
            base_cpm = 2.2 if country == "BR" else 2.6
        elif kind == "hotel":
            base_cpm = 1.8
        else:  # flexible
            base_cpm = 2.0
        baselines.append({
            "program_id": program_id,
            "program_name": name,
            "company": company,
            "kind": kind,
            "country": country,
            "base_cpm": base_cpm,
        })
    return baselines


def _deterministic_jitter(seed_key: str, index: int) -> float:
    """Pequena variacao deterministica para o seeding (sem random global)."""
    h = hash((seed_key, index)) & 0xFFFF
    return ((h / 0xFFFF) - 0.5) * 0.6  # +-0,30 cpm


# ---------------------------------------------------------------------------
# Escrita de snapshots
# ---------------------------------------------------------------------------

def record_snapshot(
    program_id: str,
    program_name: str,
    company: str,
    cash_price: float,
    miles_required: int,
    taxes: float = 0,
    observed_on: str | None = None,
    route: str = "",
    source: str = "manual",
    notes: str = "",
) -> TariffSnapshot:
    """Registra um ponto de historico para um programa/companhia.

    O CPM e calculado como ``(cash_price - taxes) * 100 / miles_required``.
    """
    if cash_price <= 0:
        raise ValueError("O preco em dinheiro deve ser maior que zero.")
    if miles_required <= 0:
        raise ValueError("A quantidade de milhas deve ser maior que zero.")
    if taxes < 0 or taxes >= cash_price:
        raise ValueError("As taxas devem ser positivas e menores que o preco.")

    cpm = round((cash_price - taxes) * 100 / miles_required, 2)
    observed = observed_on or date.today().isoformat()
    snapshot = TariffSnapshot(
        program_id=program_id,
        program_name=program_name,
        company=company,
        observed_on=observed,
        cpm=cpm,
        cash_price=round(cash_price, 2),
        miles_required=int(miles_required),
        route=route,
        source=source,
        notes=notes,
    )

    # Carrega historico atual
    df = _load_history()
    
    # Converte snapshot para dict e adiciona como nova linha
    new_row = asdict(snapshot)
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    
    # Evita duplicar exatamente o mesmo dia/rota da mesma fonte
    # (mantem apenas a primeira ocorrencia de duplicatas exatas)
    dup_mask = (
        (df['observed_on'] == observed) &
        (df['route'] == route) &
        (df['source'] == source) &
        (df['program_id'] == program_id)
    )
    if dup_mask.sum() > 1:
        # Mantem a primeira ocorrencia (mais antiga) e remove as posteriores
        first_dup_idx = df[dup_mask].index[0]
        df = df.drop(df[dup_mask & (df.index != first_dup_idx)].index)
    
    # Ordena por data para consistencia
    df = df.sort_values('observed_on').reset_index(drop=True)
    
    # Salva historico atualizado
    _save_history(df)
    return snapshot


def record_from_search(
    program_id: str,
    program_name: str,
    company: str,
    cash_price: float,
    miles_required: int,
    taxes: float = 0,
    route: str = "",
    observed_on: str | None = None,
) -> TariffSnapshot | None:
    """Registra um snapshot a partir de uma busca real (sem quebrar o fluxo)."""
    try:
        return record_snapshot(
            program_id=program_id,
            program_name=program_name,
            company=company,
            cash_price=cash_price,
            miles_required=miles_required,
            taxes=taxes,
            observed_on=observed_on,
            route=route,
            source="search",
            notes="Coletado de busca real do usuario.",
        )
    except ValueError:
        return None


def record_web_route_quote(
    cash_price: float,
    route_region: str = "brazil",
    cabin: str = "economy",
    route: str = "",
    taxes: float = 0,
    observed_on: str | None = None,
    source: str = "search",
) -> list[TariffSnapshot]:
    """Registra pontos de historico por programa a partir de um preco real da web.

    Usa ``estimate_program_awards`` (de ``award_tables``) para obter a estimativa
    de milhas especifica de cada programa/companhia para a rota e cabine informadas,
    e calcula o CPM real (preco da web / milhas). Isso faz a IA comparar o
    historico de tarifas por rota usando valores observados na web.
    """
    from award_tables import estimate_program_awards

    if cash_price <= 0:
        raise ValueError("O preco em dinheiro deve ser maior que zero.")
    if taxes < 0 or taxes >= cash_price:
        raise ValueError("As taxas devem ser positivas e menores que o preco.")

    estimates = estimate_program_awards(cash_price, taxes, route_region, cabin)
    snapshots: list[TariffSnapshot] = []
    for est in estimates:
        miles = int(est.get("dynamic", {}).get("miles_required") or 0)
        if miles <= 0:
            continue
        snap = record_snapshot(
            program_id=est["program"],
            program_name=est["name"],
            company=est.get("own_airline", ""),
            cash_price=cash_price,
            miles_required=miles,
            taxes=taxes,
            observed_on=observed_on,
            route=route or route_region,
            source=source,
            notes=f"Preco da web por rota ({route_region}/{cabin}); milhas estimadas do programa.",
        )
        snapshots.append(snap)
    return snapshots


def list_routes() -> list[str]:
    """Retorna as rotas distintas presentes no historico."""
    df = _load_history()
    if df.empty:
        return []
    return sorted(df['route'].dropna().unique().tolist())


def seed_from_catalog(force: bool = False) -> int:
    """Cria o historico inicial a partir do catalogo.

    Gera ``SEED_MONTHS`` pontos mensais por programa usando o CPM base do
    catalogo com uma variacao deterministica, para que a IA ja tenha uma
    serie temporal para comparar. Se ja houver dados e ``force`` for falso,
    apenas completa programas ausentes.
    """
    df = _load_history()
    if not df.empty and not force:
        # Se ja tem dados e nao forca, apenas garante que programas do catalogo estejam presentes
        existing_programs = set(df['program_id'].unique())
    else:
        existing_programs = set()
    
    created = 0
    today = date.today()
    for base in _program_baselines():
        pid = base["program_id"]
        if pid in existing_programs and not force:
            continue
        series: list[dict] = []
        for i in range(SEED_MONTHS, 0, -1):
            obs = (today - timedelta(days=30 * i)).replace(day=1)
            observed = obs.isoformat()
            jitter = _deterministic_jitter(pid, i)
            # Pequena tendencia de melhora ao longo dos meses (jitter negativo)
            trend = (SEED_MONTHS - i) * 0.02
            cpm = round(max(0.5, base["base_cpm"] + jitter - trend), 2)
            snap = TariffSnapshot(
                program_id=pid,
                program_name=base["program_name"],
                company=base["company"],
                observed_on=observed,
                cpm=cpm,
                cash_price=round(cpm * 1000 / 100, 2),  # preco ficticio de referencia
                miles_required=1000,
                route="seed",
                source="seed",
                notes="Ponto sintetico de referencia a partir do catalogo.",
            )
            series.append(asdict(snap))
        if series:
            new_df = pd.DataFrame(series)
            df = pd.concat([df, new_df], ignore_index=True)
            created += len(series)
    
    if not df.empty:
        # Ordena e remove duplicatas (mantendo primeira ocorrencia)
        df = df.sort_values('observed_on').reset_index(drop=True)
        dup_mask = df.duplicated(
            subset=['program_id', 'observed_on', 'route', 'source'], 
            keep='first'
        )
        df = df[~dup_mask].reset_index(drop=True)
        _save_history(df)
    
    return created


# ---------------------------------------------------------------------------
# Leitura e estatistica
# ---------------------------------------------------------------------------

def get_program_history(program_id: str) -> pd.DataFrame:
    """Retorna o historico de um programa como DataFrame."""
    df = _load_history()
    if df.empty:
        return pd.DataFrame()
    return df[df['program_id'] == program_id].sort_values('observed_on').reset_index(drop=True)


def list_tracked_programs(route: str = "") -> list[dict]:
    """Resumo dos programas com historico disponivel.

    Se ``route`` for informada, considera apenas pontos daquela rota.
    """
    df = _load_history()
    if df.empty:
        return []
    
    if route:
        df = df[df['route'] == route]
    
    if df.empty:
        return []
    
    # Agrupa por programa para obter estatisticas
    grouped = df.groupby('program_id').agg({
        'program_name': 'first',
        'company': 'first',
        'observed_on': ['min', 'max'],
        'cpm': 'last'
    }).reset_index()
    
    # Achata as colunas multi-nivel
    grouped.columns = [
        'program_id', 'program_name', 'company', 
        'first_seen', 'last_seen', 'latest_cpm'
    ]
    
    grouped['points'] = df.groupby('program_id').size().values
    
    # Converte para lista de dicionarios
    out = grouped.to_dict('records')
    out.sort(key=lambda p: (p["program_name"] or ""))
    return out


def _linear_trend(values: list[float]) -> float:
    """Retorna a inclinacao (slope) por ponto da serie (minimos quadrados)."""
    n = len(values)
    if n < 2:
        return 0.0
    xs = list(range(n))
    mean_x = sum(xs) / n
    mean_y = sum(values) / n
    num = sum((xs[i] - mean_x) * (values[i] - mean_y) for i in range(n))
    den = sum((xs[i] - mean_x) ** 2 for i in range(n))
    if den == 0:
        return 0.0
    return num / den


def _rolling_trend(values: list[float], window: int = 6) -> float:
    """Calculate linear trend over the last `window` points (better for short-term trends)."""
    if len(values) < window:
        return 0.0
    recent = values[-window:]
    xs = list(range(len(recent)))
    mean_x = sum(xs) / len(xs)
    mean_y = sum(recent) / len(recent)
    num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, recent))
    den = sum((x - mean_x) ** 2 for x in xs)
    return num / den if den != 0 else 0.0


def _exponential_smoothing(values: list[float], alpha: float = 0.3) -> float:
    """Calculate exponential smoothing trend coefficient."""
    if not values:
        return 0.0
    smoothed = [values[0]]
    for v in values[1:]:
        smoothed.append(alpha * v + (1 - alpha) * smoothed[-1])
    return _linear_trend(smoothed)


def _stats(values: list[float]) -> dict[str, float]:
    if not values:
        return {"min": 0.0, "max": 0.0, "avg": 0.0, "std": 0.0, "volatility": 0.0}
    mn = min(values)
    mx = max(values)
    avg = sum(values) / len(values)
    variance = sum((v - avg) ** 2 for v in values) / len(values)
    std = math.sqrt(variance)
    volatility = (std / avg * 100) if avg else 0.0
    return {
        "min": round(mn, 2),
        "max": round(mx, 2),
        "avg": round(avg, 2),
        "std": round(std, 2),
        "volatility": round(volatility, 1),
    }


def analyze_program(program_id: str, route: str = "") -> dict[str, Any]:
    """Analisa um programa usando operacoes de DataFrame para maior eficiencia."""
    df = get_program_history(program_id)
    if df.empty:
        return {"program_id": program_id, "available": False}
    
    if route:
        df = df[df['route'] == route]
    
    if df.empty:
        return {"program_id": program_id, "available": False}
    
    # Extrai CPM como lista para compatibilidade com funcoes existentes
    cpms = df['cpm'].tolist()
    latest = df.iloc[-1]
    stats = _stats(cpms)
    
    # Calcula tendencias usando operacoes de DataFrame quando possivel
    # Nota: As funcoes de tendencia ainda trabalham com listas por compatibilidade
    # mas poderiam ser otimizadas para DataFrame no futuro
    slope_full = _linear_trend(cpms)
    slope_rolling = _rolling_trend(cpms, window=6)
    slope_ema = _exponential_smoothing(cpms)

    # Direcao baseada na tendencia rolling (mais sensivel a mudancas recentes)
    if slope_rolling > 0.01:
        direction = "subindo"
    elif slope_rolling < -0.01:
        direction = "caindo"
    else:
        direction = "estavel"

    return {
        "program_id": program_id,
        "program_name": latest.get("program_name"),
        "company": latest.get("company"),
        "available": True,
        "points": len(df),
        "latest_cpm": latest.get("cpm"),
        "first_seen": df.iloc[0].get("observed_on"),
        "last_seen": latest.get("observed_on"),
        "stats": stats,
        "trend_slope": round(slope_full, 4),
        "trend_direction": direction,
        "trend_slope_rolling": round(slope_rolling, 4),
        "trend_slope_ema": round(slope_ema, 4),
        "series": df.to_dict('records'),  # Mantem compatibilidade com codigo existente
    }


# ---------------------------------------------------------------------------
# Comparacao e "IA"
# ---------------------------------------------------------------------------

def compare_programs(program_ids: list[str] | None = None, route: str = "") -> dict[str, Any]:
    """Compara varios programas/companhias ao longo do tempo usando DataFrame."""
    df = _load_history()
    if df.empty:
        return {
            "compared": [],
            "dates": [],
            "ranking": [],
            "details": []
        }
    
    if not program_ids:
        program_ids = df['program_id'].unique().tolist()
    
    # Filtra por programas solicitados
    df = df[df['program_id'].isin(program_ids)]
    
    if route:
        df = df[df['route'] == route]
    
    if df.empty:
        return {
            "compared": program_ids,
            "dates": [],
            "ranking": [],
            "details": [{"program_id": pid, "available": False} for pid in program_ids]
        }
    
    # Agrupa por programa para analise
    rows = []
    for pid in program_ids:
        program_df = df[df['program_id'] == pid]
        if program_df.empty:
            rows.append({"program_id": pid, "available": False})
        else:
            # Reutiliza analyze_program mas evitando recarregar dados
            analysis = analyze_program(pid, route)
            rows.append(analysis)
    
    # Ranking: maior CPM atual = melhor valor entregue
    available_rows = [r for r in rows if r.get("available")]
    ranking = sorted(
        available_rows,
        key=lambda r: (r.get("latest_cpm") or 0),
        reverse=True,
    )
    for idx, r in enumerate(ranking, start=1):
        r["rank"] = idx
    
    # Datas unicas para alinhar as series
    all_dates = sorted(df['observed_on'].unique().tolist())
    
    return {
        "compared": program_ids,
        "dates": all_dates,
        "ranking": [
            {
                "rank": r["rank"],
                "program_id": r["program_id"],
                "program_name": r.get("program_name"),
                "company": r.get("company"),
                "latest_cpm": r.get("latest_cpm"),
                "avg_cpm": r["stats"]["avg"],
                "trend_direction": r["trend_direction"],
                "volatility": r["stats"]["volatility"],
            }
            for r in ranking
        ],
        "details": rows,
    }


def ai_analyze(program_ids: list[str] | None = None, route: str = "") -> dict[str, Any]:
    """Gera a analise inteligente comparando o historico dos programas."""
    comparison = compare_programs(program_ids, route=route)
    ranking = comparison.get("ranking", [])
    details = {d["program_id"]: d for d in comparison.get("details", [])}
    insights: list[str] = []

    if not ranking:
        return {
            "available": False,
            "message": "Ainda nao ha historico de tarifas para comparar. Execute o seeding a partir do catalogo ou faca buscas.",
            "comparison": comparison,
            "insights": insights,
            "recommendation": None,
        }

    best = ranking[0]
    insights.append(
        f"Hoje o programa com melhor valor entregue por milha e "
        f"{best['program_name']} ({best['company']}), com {best['latest_cpm']:.2f} "
        f"centavos por milha em media recente."
    )

    # Programa em alta (maior slope positivo entre os disponiveis).
    rising = [
        d for d in details.values()
        if d.get("available") and d.get("trend_direction") == "subindo"
    ]
    if rising:
        top_rising = max(rising, key=lambda d: d.get("trend_slope", 0))
        insights.append(
            f"{top_rising.get('program_name')} esta em tendencia de alta "
            f"(ganho de ~{top_rising.get('trend_slope', 0):.3f} cpm por ponto); "
            f"pode valer a pena antecipar resgates antes que o valor caia."
        )

    # Programa em queda.
    falling = [
        d for d in details.values()
        if d.get("available") and d.get("trend_direction") == "caindo"
    ]
    if falling:
        top_falling = min(falling, key=lambda d: d.get("trend_slope", 0))
        insights.append(
            f"{top_falling.get('program_name')} apresenta tendencia de queda "
            f"(~{top_falling.get('trend_slope', 0):.3f} cpm por ponto); "
            f"comparar com dinheiro pode ser melhor no momento."
        )

    # Volatilidade.
    volatile = max(
        ranking, key=lambda r: r.get("volatility", 0)
    ) if ranking else None
    if volatile and volatile.get("volatility", 0) > 8:
        insights.append(
            f"{volatile['program_name']} e o mais volatil "
            f"({volatile['volatility']:.1f}% de variacao); usar com alertas de preco."
        )

    # Menor CPM.
    worst = ranking[-1]
    if worst["program_id"] != best["program_id"]:
        insights.append(
            f"Para o mesmo trajeto, {worst['program_name']} tem o menor valor "
            f"({worst['latest_cpm']:.2f} cpm); evite resgates puras nele sem bonus."
        )

    recommendation = {
        "best_program_id": best["program_id"],
        "best_program_name": best["program_name"],
        "best_cpm": best["latest_cpm"],
        "reason": (
            f"Maior CPM medio recente ({best['latest_cpm']:.2f}) entre os programas comparados."
        ),
    }

    return {
        "available": True,
        "generated_at": datetime.now().isoformat(),
        "comparison": comparison,
        "insights": insights,
        "recommendation": recommendation,
    }


# ---------------------------------------------------------------------------
# CLI / utilitario
# ---------------------------------------------------------------------------

def ensure_seeded() -> None:
    """Garante que o historico basicao existe (usado na inicializacao)."""
    df = _load_history()
    if df.empty:
        seed_from_catalog()


def interactive_cli() -> None:
    ensure_seeded()
    print("\nMilhaCerta - IA de historico de tarifas\n")
    result = ai_analyze()
    if not result.get("available"):
        print(result.get("message"))
        return
    print("Ranking atual (maior CPM = melhor valor):")
    for r in result["comparison"]["ranking"]:
        print(
            f"  {r['rank']}. {r['program_name']} ({r['company']}) - "
            f"{r['latest_cpm']:.2f} cpm | tendencia {r['trend_direction']}"
        )
    print("\nInsights da IA:")
    for insight in result["insights"]:
        print(f"  - {insight}")
    rec = result["recommendation"]
    if rec:
        print(f"\nRecomendacao: use {rec['best_program_name']} ({rec['best_cpm']:.2f} cpm).")


if __name__ == "__main__":
    interactive_cli()