

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, UTC
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from metasearch import MetaSearchInput, build_seats_aero_url, build_source_search_urls
from scraper_stealth import apply_stealth_scripts, stealth_browser_args, stealth_context_options
from platform_paths import playwright_browser_dirs


SUPPORTED_TOOLS = {
    "seats_aero": {
        "name": "Seats.aero",
        "requires_login": False,
        "scope": "Abrir pesquisa award com navegador automatizado e validar carregamento da pagina.",
    },
    "awardfares": {
        "name": "AwardFares",
        "requires_login": False,
        "scope": "Abrir pesquisa award parametrizada para conferir disponibilidade e alertas.",
    },
    "seatspy": {
        "name": "SeatSpy",
        "requires_login": False,
        "scope": "Abrir pesquisa de disponibilidade por rota e data quando a ferramenta suportar a rota.",
    },
    "flightconnections": {
        "name": "FlightConnections",
        "requires_login": False,
        "scope": "Abrir mapa de rotas para validar conexoes e companhias possiveis.",
    },
    "google_flights": {
        "name": "Google Voos",
        "requires_login": False,
        "scope": "Abrir busca de voos em dinheiro com rota e data preenchidas.",
    },
    "ita_matrix": {
        "name": "ITA Matrix",
        "requires_login": False,
        "scope": "Abrir pesquisa tecnica de voos em dinheiro para validar tarifas e regras.",
    },
    "google_hotels": {
        "name": "Google Hoteis",
        "requires_login": False,
        "scope": "Abrir busca de hospedagem em dinheiro por destino e datas.",
    },
    "trivago": {
        "name": "trivago",
        "requires_login": False,
        "scope": "Abrir comparacao de hospedagem em dinheiro por destino e datas.",
    },
    "kayak_hotels": {
        "name": "KAYAK Hoteis",
        "requires_login": False,
        "scope": "Abrir busca de hospedagem em dinheiro por destino, datas e hospedes.",
    }
}

@dataclass(frozen=True)
class AwardBotRequest:
    origin: str
    destination: str
    departure_date: str
    kind: str = "award"
    return_date: str = ""
    travelers: int = 1
    cabin: str = ""
    airline: str = ""
    loyalty_program: str = ""
    partner_airlines: tuple[str, ...] = ()
    headless: bool = True
    javascript_stealth: bool = False
    timeout_ms: int = 8000


def bot_status() -> dict[str, Any]:
    installed = _playwright_available()
    browser = _browser_inventory()
    return {
        "enabled": installed,
        "browser_installed": bool(browser["available"]),
        "ready": installed and bool(browser["available"]),
        "provider": "Playwright",
        "mode": "browser_automation",
        "javascript_stealth_supported": True,
        "javascript_stealth_default": False,
        "tools": SUPPORTED_TOOLS,
        "browser": browser,
        "install_command": "pip install playwright && python -m playwright install chromium",
        "reinstall_supported": True,
        "source_matrix": bot_source_matrix(),
        "notice": "O bot abre paginas publicas sob demanda e nao tenta contornar login, CAPTCHA ou bloqueios.",
    }


def reinstall_browser() -> dict[str, Any]:
    if not _playwright_available():
        raise RuntimeError("Playwright nao esta instalado no ambiente atual.")
    env = os.environ.copy()
    env.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
    try:
        from playwright._impl._driver import compute_driver_executable, get_driver_env

        driver_executable, driver_cli = compute_driver_executable()
        command = [driver_executable, driver_cli, "install", "chromium"]
        env.update(get_driver_env())
        env.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
    except Exception:
        command = [sys.executable, "-m", "playwright", "install", "chromium"]
    completed = subprocess.run(command, env=env, capture_output=True, text=True, timeout=300)
    if completed.returncode != 0:
        raise RuntimeError((completed.stderr or completed.stdout or "Falha ao instalar o navegador do bot.").strip())
    return {
        "installed": True,
        "command": " ".join(command),
        "stdout": completed.stdout[-2000:],
        "status": bot_status(),
    }


def run_seats_aero_bot(request: AwardBotRequest) -> dict[str, Any]:
    _validate(request)
    if not _playwright_available():
        raise RuntimeError("Playwright nao esta instalado. Instale com: pip install playwright && python -m playwright install chromium")

    _configure_browser_path()
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    url = build_seats_aero_url(
        request.origin,
        request.destination,
        request.departure_date,
        request.travelers,
        request.cabin,
    )
    started_at = datetime.now(UTC)

    with sync_playwright() as playwright:
        browser = _launch_browser(playwright, request)
        context = _new_browser_context(browser, request)
        page = context.new_page()
        try:
            _prepare_page(page, request)
            status, title, final_url, error = _load_page(page, url, request.timeout_ms, 5000, PlaywrightTimeoutError)
        finally:
            browser.close()

    return {
        "tool": "seats_aero",
        "status": status,
        "success": status in {"loaded", "partial"},
        "title": title,
        "url": final_url,
        "requested_url": url,
        "origin": request.origin.strip().upper(),
        "destination": request.destination.strip().upper(),
        "departure_date": request.departure_date,
        "travelers": request.travelers,
        "cabin": request.cabin,
        "airline": request.airline,
        "javascript_stealth": request.javascript_stealth,
        "browser_profile": "javascript_stealth" if request.javascript_stealth else "standard",
        "started_at": started_at.isoformat(),
        "error": error,
        "next_steps": [
            "Confirme disponibilidade e taxas no programa emissor.",
            "Valide cabine, quantidade de assentos e regra de cancelamento.",
            "Evite transferir pontos antes da confirmacao final no site oficial.",
        ],
        "notice": "Automacao de navegador executada sob demanda. Se houver CAPTCHA, login ou bloqueio, continue manualmente pelo link aberto.",
    }


def run_award_bot_round(request: AwardBotRequest) -> dict[str, Any]:
    return run_search_bot_round(replace(request, kind="award"))


def run_search_bot_round(request: AwardBotRequest) -> dict[str, Any]:
    _validate(request)
    if not _playwright_available():
        raise RuntimeError("Playwright nao esta instalado. Instale com: pip install playwright && python -m playwright install chromium")

    _configure_browser_path()
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    urls = _search_urls_for_request(request)
    started_at = datetime.now(UTC)
    results = []

    with sync_playwright() as playwright:
        browser = _launch_browser(playwright, request)
        context = _new_browser_context(browser, request)
        try:
            for tool_id, url in urls.items():
                results.append(_run_single_source(context, tool_id, url, request, PlaywrightTimeoutError))
        finally:
            browser.close()

    return _round_response(request, started_at, results)


def _search_urls_for_request(request: AwardBotRequest) -> dict[str, str]:
    search_input = MetaSearchInput(
        kind=request.kind,
        origin=request.origin,
        destination=request.destination,
        departure_date=request.departure_date,
        return_date=request.return_date,
        travelers=request.travelers,
    )
    urls = {} if request.kind == "award" else build_source_search_urls(search_input)
    if request.kind == "award":
        urls = {**_direct_award_urls(request), **urls}
    if request.kind == "flight":
        urls = {**urls, **_direct_flight_urls(request)}
    source_limit = 3 if request.kind == "award" else 8
    return dict(list(urls.items())[:source_limit])


def _run_single_source(context, tool_id: str, url: str, request: AwardBotRequest, timeout_error) -> dict[str, Any]:
    page = context.new_page()
    extracted: dict[str, Any] = {}
    connector_steps: list[dict[str, str]] = []
    try:
        _prepare_page(page, request)
        status, title, final_url, error = _load_page(page, url, request.timeout_ms, 1200, timeout_error)
        if status != "failed":
            connector_steps = _run_progressive_connector(page, tool_id, request) if _can_use_connector(tool_id, request.kind) else []
            if connector_steps and not _wait_network_idle(page, 2000, timeout_error):
                status = "partial"
            title = _page_title(page)
            final_url = _page_url(page, url)
            visible_text = _visible_page_text(page) or page.content()[:30000]
            extracted = _extract_candidate_values(request.kind, visible_text)
    except Exception as exc:
        status = "failed"
        title = ""
        final_url = url
        error = str(exc)
    finally:
        page.close()
    metadata = extraction_metadata(tool_id, status, extracted, connector_steps)
    return {
        "tool": tool_id,
        "tool_name": _source_name(tool_id),
        "status": status,
        "success": status in {"loaded", "partial"},
        "title": title,
        "url": final_url,
        "requested_url": url,
        "error": error,
        "cash_price": extracted.get("cash_price"),
        "miles": extracted.get("miles"),
        "summary": extracted.get("summary", ""),
        **metadata,
        "connector_steps": connector_steps,
        "connector": bool(connector_steps),
        "browser_profile": "javascript_stealth" if request.javascript_stealth else "standard",
        "prefilled": _prefilled_request(request),
    }


def _load_page(page, url: str, timeout_ms: int, idle_timeout_ms: int, timeout_error) -> tuple[str, str, str, str]:
    status = "loaded"
    error = ""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        if not _wait_network_idle(page, idle_timeout_ms, timeout_error):
            status = "partial"
    except Exception as exc:
        status = "failed"
        error = str(exc)
    return status, _page_title(page) if status != "failed" else "", _page_url(page, url) if status != "failed" else url, error


def _launch_browser(playwright, request: AwardBotRequest):
    if request.javascript_stealth:
        return playwright.chromium.launch(headless=request.headless, args=stealth_browser_args())
    return playwright.chromium.launch(headless=request.headless)


def _new_browser_context(browser, request: AwardBotRequest):
    if request.javascript_stealth:
        return browser.new_context(**stealth_context_options("pt-BR"))
    return browser.new_context(viewport={"width": 1366, "height": 900})


def _prepare_page(page, request: AwardBotRequest) -> None:
    if request.javascript_stealth:
        apply_stealth_scripts(page)


def _wait_network_idle(page, timeout_ms: int, timeout_error) -> bool:
    try:
        page.wait_for_load_state("networkidle", timeout=timeout_ms)
    except timeout_error:
        return False
    return True


def _page_title(page) -> str:
    try:
        return page.title()
    except Exception:
        return ""


def _page_url(page, fallback: str) -> str:
    try:
        return page.url
    except Exception:
        return fallback


def _prefilled_request(request: AwardBotRequest) -> dict[str, Any]:
    return {
        "origin": request.origin.strip().upper(),
        "destination": request.destination.strip().upper(),
        "departure_date": request.departure_date,
        "return_date": request.return_date,
        "travelers": request.travelers,
        "cabin": request.cabin,
        "airline": request.airline,
        "javascript_stealth": request.javascript_stealth,
        "browser_profile": "javascript_stealth" if request.javascript_stealth else "standard",
    }


def _round_response(request: AwardBotRequest, started_at: datetime, results: list[dict[str, Any]]) -> dict[str, Any]:
    loaded = sum(1 for item in results if item["success"])
    best_cash = _best_cash_result(results)
    best_miles = _best_miles_result(results)
    return {
        "tool": "search_round",
        "kind": request.kind,
        "status": "loaded" if loaded == len(results) else "partial" if loaded else "failed",
        "success": bool(loaded),
        "origin": request.origin.strip().upper(),
        "destination": request.destination.strip().upper(),
        "departure_date": request.departure_date,
        "return_date": request.return_date,
        "travelers": request.travelers,
        "cabin": request.cabin,
        "airline": request.airline,
        "javascript_stealth": request.javascript_stealth,
        "browser_profile": "javascript_stealth" if request.javascript_stealth else "standard",
        "started_at": started_at.isoformat(),
        "results": results,
        "best_cash_result": best_cash,
        "best_miles_result": best_miles,
        "loaded_count": loaded,
        "total_count": len(results),
        "strategy": search_strategy(request.kind, request.origin, request.destination),
        "next_steps": [
            "Abra os resultados carregados e refine filtros relevantes antes de comparar.",
            "Em dinheiro, confirme preco final com taxas, bagagem e regras de cancelamento.",
            "Em award, confirme disponibilidade e taxas no programa emissor antes de transferir pontos.",
            "Se alguma ferramenta mostrar bloqueio, continue manualmente pelo link ja preenchido.",
        ],
        "notice": "Rodada multi-fonte rapida com URLs preenchidas automaticamente. Sites com CAPTCHA, login ou protecao podem exigir continuidade manual.",
    }


def _playwright_available() -> bool:
    try:
        _configure_browser_path()
        import playwright.sync_api  # noqa: F401
    except Exception:
        return False
    return True


def _configure_browser_path() -> None:
    local_browsers = _package_browser_path()
    if local_browsers and local_browsers.exists():
        os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")


def _browser_inventory() -> dict[str, Any]:
    candidates = []
    try:
        import playwright

        package_dir = Path(playwright.__file__).resolve().parent
        candidates.append(package_dir / "driver" / "package" / ".local-browsers")
    except Exception:
        package_dir = None
    candidates.extend(playwright_browser_dirs())
    found = []
    for candidate in candidates:
        if candidate.exists():
            found.extend([item.name for item in candidate.iterdir() if item.is_dir() and "chromium" in item.name.lower()])
    return {
        "available": bool(found),
        "chromium": sorted(set(found)),
        "paths_checked": [str(item) for item in candidates],
    }


def _package_browser_path() -> Path | None:
    try:
        import playwright

        return Path(playwright.__file__).resolve().parent / "driver" / "package" / ".local-browsers"
    except Exception:
        return None


def _visible_page_text(page) -> str:
    try:
        text = page.locator("body").inner_text(timeout=2000)
    except Exception:
        return ""
    return " ".join(text.split())[:20000]


def _extract_candidate_values(kind: str, text: str) -> dict[str, Any]:
    if not text:
        return {}
    money_values = [_parse_money(match.group(0)) for match in _money_pattern(kind).finditer(text)]
    money_values = [value for value in money_values if value and _reasonable_money(kind, value)]
    miles_values = []
    for match in re.finditer(r"(?i)(\d{1,3}(?:[.,]\d{3})+|\d{4,7})\s*(?:milhas|miles|pontos|points|pts)", text):
        value = int(re.sub(r"\D", "", match.group(1)))
        if 1_000 <= value <= 2_000_000:
            miles_values.append(value)
    result: dict[str, Any] = {}
    if money_values:
        result["cash_price"] = min(money_values)
    if miles_values:
        result["miles"] = min(miles_values)
    if result:
        result["summary"] = text[:220]
    return result


def _money_pattern(kind: str) -> re.Pattern:
    if kind == "hotel":
        return re.compile(r"(?i)(?:R\$\s*\d[\d.]*,\d{2}|US\$\s*\d[\d,]*(?:\.\d{2})?|\$\s*\d[\d,]*(?:\.\d{2})?)")
    return re.compile(r"(?i)(?:R\$\s*\d[\d.]*,\d{2}|BRL\s*\d[\d.]*,\d{2}|US\$\s*\d[\d,]*(?:\.\d{2})?|\$\s*\d[\d,]*(?:\.\d{2})?)")


def _parse_money(value: str) -> float | None:
    text = value.upper().replace("BRL", "").replace("R$", "").replace("US$", "").replace("$", "").strip()
    try:
        if "," in text and "." in text:
            return float(text.replace(".", "").replace(",", "."))
        if "," in text:
            return float(text.replace(".", "").replace(",", "."))
        return float(text.replace(",", ""))
    except ValueError:
        return None


def _reasonable_money(kind: str, value: float) -> bool:
    if kind == "hotel":
        return 50 <= value <= 500_000
    return 100 <= value <= 100_000


def _best_cash_result(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = [item for item in results if item.get("cash_price")]
    if not candidates:
        return None
    return min(candidates, key=lambda item: float(item["cash_price"]))


def _best_miles_result(results: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = [item for item in results if item.get("miles")]
    if not candidates:
        return None
    return min(candidates, key=lambda item: int(item["miles"]))


CONNECTOR_SOURCES = {
    "program_smiles",
    "program_latam_pass",
    "program_azul_fidelidade",
    "program_flying_blue",
    "program_executive_club",
    "program_tap_miles_go",
    "program_lifemiles",
    "program_aeroplan",
    "program_mileageplus",
    "airline_gol",
    "airline_latam",
    "airline_azul",
    "airline_american_airlines",
    "airline_delta_air_lines",
    "airline_united_airlines",
    "airline_tap_air_portugal",
    "airline_qatar_airways",
    "airline_emirates",
}


def _can_use_connector(source_id: str, kind: str) -> bool:
    return kind in {"award", "flight"} and source_id in CONNECTOR_SOURCES


def _run_progressive_connector(page, source_id: str, request: AwardBotRequest) -> list[dict[str, str]]:
    if source_id not in CONNECTOR_SOURCES:
        return []
    steps: list[dict[str, str]] = []
    _connector_step(steps, "abrir_site", "ok", "Site direto aberto.")
    _try_click_text(page, steps, "cookies", ["Aceitar", "Aceito", "Concordo", "Accept", "Allow all", "Permitir"])
    if request.kind == "award":
        _try_click_text(page, steps, "modo_milhas", ["milhas", "pontos", "resgatar", "usar pontos", "passagens com pontos"])
    else:
        _try_click_text(page, steps, "modo_dinheiro", ["comprar", "passagens", "voos", "reservar", "ida e volta", "somente ida"])
    origin_ok = _try_fill_field(page, steps, "origem", ["origem", "from", "saindo", "de"], request.origin.strip().upper())
    destination_ok = _try_fill_field(page, steps, "destino", ["destino", "to", "chegando", "para"], request.destination.strip().upper())
    date_ok = _try_fill_field(page, steps, "ida", ["ida", "data", "departure", "partida"], request.departure_date)
    travelers_ok = _try_fill_field(page, steps, "passageiros", ["passageiros", "adults", "adultos", "viajantes"], str(request.travelers))
    if not (origin_ok and destination_ok):
        _try_fill_generic_inputs(page, steps, request)
    _try_click_text(page, steps, "buscar", ["Buscar", "Pesquisar", "Procurar", "Search", "Find flights", "Continuar"])
    if not any(step["step"] == "buscar" and step["status"] == "ok" for step in steps):
        _connector_step(steps, "buscar", "manual", "Bot nao encontrou botao de busca confiavel.")
    if not date_ok:
        _connector_step(steps, "ida", "manual", "Data pode exigir calendario visual do site.")
    if not travelers_ok:
        _connector_step(steps, "passageiros", "manual", "Passageiros podem exigir seletor visual do site.")
    return steps


def _connector_step(steps: list[dict[str, str]], step: str, status: str, detail: str) -> None:
    if not any(item["step"] == step and item["status"] == status for item in steps):
        steps.append({"step": step, "status": status, "detail": detail})


def _try_click_text(page, steps: list[dict[str, str]], step: str, labels: list[str]) -> bool:
    for label in labels:
        try:
            page.get_by_text(re.compile(label, re.I)).first.click(timeout=300)
            _connector_step(steps, step, "ok", f"Clicou em '{label}'.")
            return True
        except Exception:
            continue
        try:
            page.get_by_role("button", name=re.compile(label, re.I)).first.click(timeout=300)
            _connector_step(steps, step, "ok", f"Clicou no botao '{label}'.")
            return True
        except Exception:
            continue
    return False


def _try_fill_field(page, steps: list[dict[str, str]], step: str, labels: list[str], value: str) -> bool:
    if not value:
        return False
    for label in labels:
        pattern = re.compile(label, re.I)
        locators = [
            page.get_by_label(pattern).first,
            page.get_by_placeholder(pattern).first,
            page.locator(f"input[aria-label*='{label}' i]").first,
            page.locator(f"input[name*='{label}' i]").first,
            page.locator(f"input[id*='{label}' i]").first,
        ]
        for locator in locators:
            try:
                locator.fill(value, timeout=300)
                try:
                    locator.press("Enter", timeout=250)
                except Exception:
                    pass
                _connector_step(steps, step, "ok", f"Preencheu {step}: {value}.")
                return True
            except Exception:
                continue
    return False


def _try_fill_generic_inputs(page, steps: list[dict[str, str]], request: AwardBotRequest) -> None:
    values = [request.origin.strip().upper(), request.destination.strip().upper(), request.departure_date]
    try:
        inputs = page.locator("input:visible").all()
    except Exception:
        return
    used = 0
    for locator in inputs[:8]:
        if used >= len(values):
            break
        try:
            current = locator.input_value(timeout=300)
            if current:
                continue
            locator.fill(values[used], timeout=300)
            try:
                locator.press("Enter", timeout=250)
            except Exception:
                pass
            _connector_step(steps, f"campo_generico_{used + 1}", "ok", f"Preencheu campo visivel com {values[used]}.")
            used += 1
        except Exception:
            continue


PROGRAM_DIRECT_URLS = {
    "smiles": ("Smiles", "https://www.smiles.com.br/home"),
    "latam_pass": ("LATAM Pass", "https://www.latamairlines.com/br/pt"),
    "azul_fidelidade": ("Azul Fidelidade", "https://www.voeazul.com.br/br/pt/home"),
    "flying_blue": ("Flying Blue", "https://www.flyingblue.com/"),
    "executive_club": ("British Airways Club", "https://www.britishairways.com/travel/redeem/execclub/_gf/en_gb"),
    "british_airways_club": ("British Airways Club", "https://www.britishairways.com/travel/redeem/execclub/_gf/en_gb"),
    "iberia_plus": ("Iberia Plus", "https://www.iberia.com/br/iberiaplus/use-avios/"),
    "iberia_club": ("Iberia Club", "https://www.iberia.com/br/iberiaplus/use-avios/"),
    "qatar_privilege_club": ("Qatar Privilege Club", "https://www.qatarairways.com/pt-br/Privilege-Club.html"),
    "finnair_plus": ("Finnair Plus", "https://www.finnair.com/br-en/finnair-plus/use-avios"),
    "tap_miles_go": ("TAP Miles&Go", "https://www.flytap.com/pt-br/miles-and-go"),
    "lifemiles": ("LifeMiles", "https://www.lifemiles.com/"),
    "aeroplan": ("Aeroplan", "https://www.aircanada.com/aeroplan"),
    "mileageplus": ("MileagePlus", "https://www.united.com/en/us/fly/mileageplus/awards.html"),
    "ita_volare": ("Volare", "https://www.ita-airways.com/en_us/volare.html"),
    "virgin_flying_club": ("Virgin Flying Club", "https://www.virginatlantic.com/flying-club"),
    "emirates_skywards": ("Emirates Skywards", "https://www.emirates.com/br/portuguese/skywards/"),
    "etihad_guest": ("Etihad Guest", "https://www.etihadguest.com/"),
}

DEFAULT_AWARD_PROGRAMS = ("smiles", "latam_pass", "azul_fidelidade")

AIRLINE_DIRECT_URLS = {
    "GOL": "https://www.voegol.com.br/",
    "LATAM": "https://www.latamairlines.com/br/pt",
    "Azul": "https://www.voeazul.com.br/br/pt/home",
    "Air France": "https://wwws.airfrance.com.br/",
    "KLM": "https://www.klm.com.br/",
    "American Airlines": "https://www.aa.com/",
    "Avianca": "https://www.avianca.com/",
    "Copa Airlines": "https://www.copaair.com/",
    "Emirates": "https://www.emirates.com/br/portuguese/",
    "Qatar Airways": "https://www.qatarairways.com/",
    "TAP Air Portugal": "https://www.flytap.com/",
    "Delta Air Lines": "https://www.delta.com/",
    "Iberia": "https://www.iberia.com/br/",
    "British Airways": "https://www.britishairways.com/",
    "Japan Airlines": "https://www.jal.co.jp/ar/en/",
    "Qantas": "https://www.qantas.com/",
    "United Airlines": "https://www.united.com/",
    "Air Canada": "https://www.aircanada.com/",
    "Turkish Airlines": "https://www.turkishairlines.com/",
    "ITA Airways": "https://www.ita-airways.com/",
    "Virgin Atlantic": "https://www.virginatlantic.com/",
    "Finnair": "https://www.finnair.com/",
    "Lufthansa": "https://www.lufthansa.com/",
    "SWISS": "https://www.swiss.com/",
}

DIRECT_FLIGHT_LABELS = {
    "GOL": ("airline_gol", AIRLINE_DIRECT_URLS["GOL"]),
    "LATAM": ("airline_latam", AIRLINE_DIRECT_URLS["LATAM"]),
    "Azul": ("airline_azul", AIRLINE_DIRECT_URLS["Azul"]),
    "Smiles": ("program_smiles", PROGRAM_DIRECT_URLS["smiles"][1]),
    "LATAM Pass": ("program_latam_pass", PROGRAM_DIRECT_URLS["latam_pass"][1]),
    "Azul Fidelidade": ("program_azul_fidelidade", PROGRAM_DIRECT_URLS["azul_fidelidade"][1]),
    "TAP Miles&Go": ("program_tap_miles_go", PROGRAM_DIRECT_URLS["tap_miles_go"][1]),
    "Flying Blue": ("program_flying_blue", PROGRAM_DIRECT_URLS["flying_blue"][1]),
    "Avios": ("program_executive_club", PROGRAM_DIRECT_URLS["executive_club"][1]),
    "American": ("airline_american_airlines", AIRLINE_DIRECT_URLS["American Airlines"]),
    "United": ("airline_united_airlines", AIRLINE_DIRECT_URLS["United Airlines"]),
    "Delta": ("airline_delta_air_lines", AIRLINE_DIRECT_URLS["Delta Air Lines"]),
    "Qatar Airways": ("airline_qatar_airways", AIRLINE_DIRECT_URLS["Qatar Airways"]),
    "Emirates": ("airline_emirates", AIRLINE_DIRECT_URLS["Emirates"]),
    "Aeroplan": ("program_aeroplan", PROGRAM_DIRECT_URLS["aeroplan"][1]),
    "MileagePlus": ("program_mileageplus", PROGRAM_DIRECT_URLS["mileageplus"][1]),
}


def _direct_flight_urls(request: AwardBotRequest) -> dict[str, str]:
    urls: dict[str, str] = {}
    for label in route_priority(request.origin, request.destination):
        source = DIRECT_FLIGHT_LABELS.get(label)
        if not source:
            continue
        source_id, url = source
        urls[source_id] = _with_direct_search_context(url, request)
    return urls


def _direct_award_urls(request: AwardBotRequest) -> dict[str, str]:
    urls: dict[str, str] = {}
    program_ids = [request.loyalty_program] if request.loyalty_program in PROGRAM_DIRECT_URLS else list(DEFAULT_AWARD_PROGRAMS)
    for program_id in program_ids:
        name, url = PROGRAM_DIRECT_URLS[program_id]
        urls[f"program_{program_id}"] = _with_award_query(url, name, request)

    partner_airlines = list(request.partner_airlines)
    if not partner_airlines:
        partner_airlines = ["GOL", "LATAM", "Azul"]
    for airline in partner_airlines[:3]:
        url = AIRLINE_DIRECT_URLS.get(airline)
        if not url:
            continue
        source_id = "airline_" + re.sub(r"[^a-z0-9]+", "_", airline.lower()).strip("_")
        urls[source_id] = _with_award_query(url, airline, request)
    return urls


def _source_name(source_id: str) -> str:
    if source_id in SUPPORTED_TOOLS:
        return SUPPORTED_TOOLS[source_id]["name"]
    if source_id.startswith("program_"):
        program_id = source_id.removeprefix("program_")
        if program_id in PROGRAM_DIRECT_URLS:
            return PROGRAM_DIRECT_URLS[program_id][0]
    if source_id.startswith("airline_"):
        key = source_id.removeprefix("airline_")
        for airline in AIRLINE_DIRECT_URLS:
            if re.sub(r"[^a-z0-9]+", "_", airline.lower()).strip("_") == key:
                return airline
    return source_id.replace("_", " ").title()


def _with_award_query(url: str, label: str, request: AwardBotRequest) -> str:
    return url


def _with_direct_search_context(url: str, request: AwardBotRequest) -> str:
    return url


def _validate(request: AwardBotRequest) -> None:
    if request.kind not in {"flight", "hotel", "award"}:
        raise ValueError("Tipo de busca invalido para o bot.")
    if request.kind in {"flight", "award"} and not request.origin.strip():
        raise ValueError("Informe a origem.")
    if not request.destination.strip():
        raise ValueError("Informe o destino.")
    if not request.departure_date.strip():
        raise ValueError("Informe a data de ida.")
    if request.travelers < 1 or request.travelers > 9:
        raise ValueError("Informe entre 1 e 9 viajantes.")
    if request.timeout_ms < 5000 or request.timeout_ms > 60000:
        raise ValueError("Timeout do bot deve ficar entre 5 e 60 segundos.")