from __future__ import annotations

import os
import re
import random
import time
import unicodedata
from dataclasses import dataclass, asdict
from datetime import datetime, UTC
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from metasearch import build_route_search_url


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0",
]

VIEWPORTS = [
    {"width": 1366, "height": 768},
    {"width": 1440, "height": 900},
    {"width": 1536, "height": 864},
    {"width": 1920, "height": 1080},
    {"width": 1280, "height": 720},
]

LOCALES = ["pt-BR", "en-US", "en-GB"]

MONEY_PATTERN = re.compile(r"R\$\s*([0-9][0-9.]*,[0-9]{2}|[0-9]+(?:\.[0-9]{2})?)", re.I)
MILES_PATTERN = re.compile(r"([0-9][0-9.]*)\s*(?:milhas|pontos|milhas\s+necess[áa]rias|milhas\s+exigidas)", re.I)
BONUS_PATTERN = re.compile(r"([0-9]{1,3})\s*%\s*(?:de\s*)?b.{0,3}nus", re.I)
BLOCKED_PATTERNS = [
    re.compile(r"just a moment", re.I),
    re.compile(r"checking your browser", re.I),
    re.compile(r"cf-browser-verification", re.I),
    re.compile(r"attention required", re.I),
    re.compile(r"captcha", re.I),
    re.compile(r"access denied", re.I),
    re.compile(r"403 forbidden", re.I),
    re.compile(r"please complete the security check", re.I),
    re.compile(r"ddos protection", re.I),
    re.compile(r"you have been blocked", re.I),
]


@dataclass(frozen=True)
class StealthScrapeRequest:
    url: str
    kind: str = "any"
    source_id: str = ""
    origin: str = ""
    destination: str = ""
    departure_date: str = ""
    return_date: str = ""
    travelers: int = 1
    headless: bool = False
    stealth: bool = True
    timeout_ms: int = 30000
    wait_for_selector: str = ""
    wait_for_text: str = ""
    extract_money: bool = True
    extract_miles: bool = True
    extract_bonus: bool = True
    max_items: int = 50
    locale: str = ""


@dataclass(frozen=True)
class StealthScrapeResult:
    success: bool
    url: str
    final_url: str
    title: str
    blocked: bool
    block_type: str
    cloudflare_bypassed: bool
    items: list[dict[str, Any]]
    total_time_ms: int
    method: str
    error: str
    html_snippet: str
    page_text_length: int
    status: str


def _playwright_available() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def _browser_installed() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return bool(p.chromium.executable_path)
    except Exception:
        return False


def _configure_browser_path() -> None:
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")


def _random_user_agent() -> str:
    return random.choice(USER_AGENTS)


def _random_viewport() -> dict[str, int]:
    return random.choice(VIEWPORTS)


def _random_locale() -> str:
    return random.choice(LOCALES)


def _random_timezone() -> str:
    timezones = ["America/Sao_Paulo", "America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles"]
    return random.choice(timezones)


def stealth_browser_args(locale: str = "pt-BR") -> list[str]:
    return [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-web-security",
        "--disable-features=IsolateOrigins,site-per-process",
        "--disable-setuid-sandbox",
        f"--lang={(locale or 'pt-BR')[:2]}",
    ]


def stealth_context_options(locale: str = "") -> dict[str, Any]:
    resolved_locale = locale or _random_locale()
    return {
        "user_agent": _random_user_agent(),
        "viewport": _random_viewport(),
        "locale": resolved_locale,
        "timezone_id": _random_timezone(),
        "geolocation": {"latitude": -23.5505, "longitude": -46.6333},
        "permissions": ["geolocation"],
        "extra_http_headers": {
            "Accept-Language": f"{resolved_locale},en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Sec-Ch-Ua": '"Not/A)Brand";v="99", "Google Chrome";v="125", "Chromium";v="125"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
        },
    }


def _detect_blocked(page_text: str) -> tuple[bool, str]:
    for pattern in BLOCKED_PATTERNS:
        match = pattern.search(page_text)
        if match:
            text = match.group(0).lower()
            if "cloudflare" in text or "cf-" in text or "checking your browser" in text:
                return True, "cloudflare"
            if "captcha" in text:
                return True, "captcha"
            if "403" in text or "access denied" in text or "blocked" in text:
                return True, "access_denied"
            return True, "generic"
    return False, ""


def _extract_items(page_text: str, kind: str, max_items: int) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    seen: set[tuple] = set()
    lines = [line.strip() for line in page_text.split("\n") if line.strip()]

    for i, line in enumerate(lines):
        context_start = max(0, i - 3)
        context_end = min(len(lines), i + 4)
        context = " ".join(lines[context_start:context_end])

        money_match = MONEY_PATTERN.search(context) if kind in {"any", "flight", "hotel", "car", "promotion"} else None
        miles_match = MILES_PATTERN.search(context) if kind in {"any", "flight", "hotel", "promotion"} else None
        bonus_match = BONUS_PATTERN.search(_ascii_text(context)) if kind in {"any", "promotion"} else None

        if kind != "any" and kind != "promotion" and not (money_match or miles_match):
            continue
        if kind == "promotion" and not bonus_match:
            continue

        cash_price = _br_number(money_match.group(1)) if money_match else None
        miles = int(miles_match.group(1).replace(".", "")) if miles_match else None
        bonus = int(bonus_match.group(1)) if bonus_match else None

        key = (cash_price, miles, bonus, context[:100])
        if key in seen:
            continue
        seen.add(key)

        results.append({
            "summary": context[:300],
            "cash_price": cash_price,
            "miles": miles,
            "bonus_percent": bonus,
        })
        if len(results) >= max_items:
            break

    return results


def _br_number(value: str) -> float:
    if "," in value:
        return float(value.replace(".", "").replace(",", "."))
    return float(value)


def _ascii_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return normalized.encode("ascii", "ignore").decode("ascii")


def _apply_stealth(page) -> None:
    """Injecta scripts stealth para evitar deteccao de bot."""
    page.add_init_script("""
        // Overwrite navigator.webdriver
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });

        // Overwrite chrome.runtime
        window.chrome = {
            runtime: {
                onMessage: { addListener: () => {} },
                onConnect: { addListener: () => {} },
                onInstalled: { addListener: () => {} }
            }
        };

        // Overwrite permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );

        // Overwrite plugins array
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });

        // Overwrite languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['pt-BR', 'pt', 'en-US', 'en']
        });

        // Overwrite platform
        Object.defineProperty(navigator, 'platform', {
            get: () => 'Win32'
        });

        // Overwrite hardwareConcurrency
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 8
        });

        // Overwrite deviceMemory
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8
        });

        // Remove webdriver trace
        for (const prop of Object.getOwnPropertyNames(navigator.constructor.prototype)) {
            if (prop === 'webdriver') {
                delete navigator.constructor.prototype[prop];
            }
        }
    """)


def apply_stealth_scripts(page) -> None:
    _apply_stealth(page)


def _wait_for_content(page, request: StealthScrapeRequest, timeout_ms: int) -> None:
    """Aguarda o conteudo carregar de forma inteligente."""
    if request.wait_for_selector:
        try:
            page.wait_for_selector(request.wait_for_selector, timeout=timeout_ms)
            return
        except Exception:
            pass

    if request.wait_for_text:
        try:
            page.wait_for_function(
                f'document.body.innerText.includes("{request.wait_for_text}")',
                timeout=timeout_ms
            )
            return
        except Exception:
            pass

    # Espera generica: aguarda rede ficar ociosa
    try:
        page.wait_for_load_state("networkidle", timeout=timeout_ms)
    except Exception:
        try:
            page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
        except Exception:
            pass


def _resolve_target_url(request: StealthScrapeRequest) -> str:
    if request.url.strip():
        return request.url.strip()
    if request.kind in {"flight", "hotel", "car", "award"} and (request.origin.strip() or request.destination.strip() or request.departure_date.strip() or request.source_id.strip()):
        return build_route_search_url(
            request.kind,
            request.origin,
            request.destination,
            request.departure_date,
            request.return_date,
            request.travelers,
            request.source_id,
        )
    return ""


def scrape_stealth(request: StealthScrapeRequest) -> StealthScrapeResult:
    """Executa scraping com tecnicas anti-bloqueio usando Playwright."""
    target_url = _resolve_target_url(request)
    if not _playwright_available():
        return StealthScrapeResult(
            success=False,
            url=target_url or request.url,
            final_url=target_url or request.url,
            title="",
            blocked=False,
            block_type="",
            cloudflare_bypassed=False,
            items=[],
            total_time_ms=0,
            method="unavailable",
            error="Playwright nao esta instalado. Execute: pip install playwright && python -m playwright install chromium",
            html_snippet="",
            page_text_length=0,
            status="failed",
        )

    if not _browser_installed():
        return StealthScrapeResult(
            success=False,
            url=target_url or request.url,
            final_url=target_url or request.url,
            title="",
            blocked=False,
            block_type="",
            cloudflare_bypassed=False,
            items=[],
            total_time_ms=0,
            method="unavailable",
            error="Navegador Chromium nao encontrado. Execute: python -m playwright install chromium",
            html_snippet="",
            page_text_length=0,
            status="failed",
        )

    _configure_browser_path()
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    started_at = datetime.now(UTC)
    locale = request.locale or _random_locale()
    if not target_url:
        return StealthScrapeResult(
            success=False,
            url=request.url,
            final_url=request.url,
            title="",
            blocked=False,
            block_type="",
            cloudflare_bypassed=False,
            items=[],
            total_time_ms=0,
            method="playwright_stealth",
            error="Informe uma URL ou os dados da rota para montar a busca.",
            html_snippet="",
            page_text_length=0,
            status="failed",
        )

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=request.headless,
                args=stealth_browser_args(locale),
            )

            context = browser.new_context(
                **stealth_context_options(locale),
            )

            page = context.new_page()

            if request.stealth:
                apply_stealth_scripts(page)

            status = "loaded"
            error_msg = ""
            final_url = target_url
            title = ""
            page_text = ""
            html_snippet = ""

            try:
                response = page.goto(
                    target_url,
                    wait_until="domcontentloaded",
                    timeout=request.timeout_ms,
                )

                if response:
                    final_url = response.url
                    status_code = response.status
                    if status_code >= 400:
                        status = "failed"
                        error_msg = f"HTTP {status_code}"
                    elif status_code >= 300:
                        final_url = response.headers.get("location", final_url)

                # Aguarda conteudo carregar
                _wait_for_content(page, request, min(request.timeout_ms, 15000))

                # Pega o texto da pagina
                try:
                    page_text = page.inner_text("body")
                except Exception:
                    page_text = page.content()[:50000]

                title = page.title() or urlparse(final_url).hostname or ""

                # Detecta bloqueio
                blocked, block_type = _detect_blocked(page_text)

                if blocked:
                    status = "blocked"
                else:
                    # Tenta pegar HTML snippet para debug
                    try:
                        html_snippet = page.content()[:5000]
                    except Exception:
                        html_snippet = ""

            except PlaywrightTimeoutError:
                status = "timeout"
                error_msg = "Tempo limite excedido ao carregar a pagina"
                try:
                    page_text = page.inner_text("body")
                    title = page.title() or ""
                except Exception:
                    pass
            except Exception as exc:
                status = "failed"
                error_msg = str(exc)

            finally:
                browser.close()

            elapsed = int((datetime.now(UTC) - started_at).total_seconds() * 1000)

            # Extrai itens
            items = []
            if page_text and status != "failed":
                items = _extract_items(page_text, request.kind, request.max_items)

            cloudflare_bypassed = status == "loaded" and not blocked

            return StealthScrapeResult(
                success=status in {"loaded", "partial", "timeout"},
                url=target_url,
                final_url=final_url,
                title=title,
                blocked=blocked,
                block_type=block_type,
                cloudflare_bypassed=cloudflare_bypassed,
                items=items,
                total_time_ms=elapsed,
                method="playwright_stealth",
                error=error_msg,
                html_snippet=html_snippet[:2000],
                page_text_length=len(page_text),
                status=status,
            )

    except Exception as exc:
        elapsed = int((datetime.now(UTC) - started_at).total_seconds() * 1000)
        return StealthScrapeResult(
            success=False,
            url=request.url,
            final_url=request.url,
            title="",
            blocked=False,
            block_type="",
            cloudflare_bypassed=False,
            items=[],
            total_time_ms=elapsed,
            method="playwright_stealth",
            error=f"Falha ao iniciar navegador: {exc}",
            html_snippet="",
            page_text_length=0,
            status="failed",
        )


def stealth_status() -> dict[str, Any]:
    """Retorna status do modulo stealth scraper."""
    return {
        "available": _playwright_available(),
        "browser_installed": _browser_installed(),
        "ready": _playwright_available() and _browser_installed(),
        "method": "playwright_stealth",
        "stealth_techniques": [
            "user_agent_rotation",
            "viewport_randomization",
            "locale_spoofing",
            "timezone_spoofing",
            "geolocation_spoofing",
            "webdriver_undetect",
            "chrome_runtime_spoof",
            "permissions_spoof",
            "plugins_spoof",
            "languages_spoof",
            "platform_spoof",
            "hardware_concurrency_spoof",
            "device_memory_spoof",
            "automation_controlled_disable",
            "network_idle_wait",
        ],
        "block_detection": [
            "cloudflare",
            "captcha",
            "access_denied",
            "generic",
        ],
        "extraction": ["money_brl", "miles_points", "bonus_percent"],
        "install_command": "pip install playwright && python -m playwright install chromium",
    }
