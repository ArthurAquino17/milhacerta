"""Rotas de scraping público e scraping anti-bloqueio (stealth)."""

from __future__ import annotations

import sys

from flask import jsonify, request

from api.util import bad_request, boolean, integer, json_object, text
from scraper_stealth import StealthScrapeRequest, stealth_status as scraper_stealth_status
from web_scraping import ScrapingError


def _app():
    return sys.modules["app"]


def register_scraping(app) -> None:
    @app.get("/api/integrations/scraping/status")
    def scraping_status():
        return jsonify({
            "enabled": True,
            "scope": "public_https",
            "robots_txt": True,
            "max_response_bytes": 2 * 1024 * 1024,
        })

    @app.post("/api/scraping/search")
    def scraping_search():
        try:
            payload = json_object()
            result = _app().scrape_public_page(
                text(payload, "url"),
                text(payload, "kind"),
                text(payload, "origin"),
                text(payload, "destination"),
                text(payload, "departure_date"),
                text(payload, "return_date"),
                integer(payload, "travelers", 1),
                text(payload, "source_id"),
            )
        except ValueError as error:
            return bad_request(error)
        except ScrapingError as error:
            return jsonify({"error": str(error)}), 422
        return jsonify(result)

    @app.get("/api/scrape/stealth/status")
    def scrape_stealth_status():
        """Status do modulo de scraping anti-bloqueio."""
        return jsonify(scraper_stealth_status())

    @app.post("/api/scrape/stealth")
    def scrape_stealth_endpoint():
        """Executa scraping com tecnicas anti-bloqueio usando Playwright."""
        try:
            payload = json_object()
            request_obj = StealthScrapeRequest(
                url=text(payload, "url"),
                kind=text(payload, "kind", "any"),
                source_id=text(payload, "source_id"),
                origin=text(payload, "origin"),
                destination=text(payload, "destination"),
                departure_date=text(payload, "departure_date"),
                return_date=text(payload, "return_date"),
                travelers=integer(payload, "travelers", 1),
                headless=boolean(payload, "headless", False),
                stealth=boolean(payload, "stealth", True),
                timeout_ms=integer(payload, "timeout_ms", 30000),
                wait_for_selector=text(payload, "wait_for_selector"),
                wait_for_text=text(payload, "wait_for_text"),
                extract_money=boolean(payload, "extract_money", True),
                extract_miles=boolean(payload, "extract_miles", True),
                extract_bonus=boolean(payload, "extract_bonus", True),
                max_items=integer(payload, "max_items", 50),
                locale=text(payload, "locale"),
            )
            result = _app().scrape_stealth(request_obj)
        except ValueError as error:
            return bad_request(error)

        status_code = 200 if result.success else 422
        return jsonify({
            "success": result.success,
            "url": result.url,
            "final_url": result.final_url,
            "title": result.title,
            "blocked": result.blocked,
            "block_type": result.block_type,
            "cloudflare_bypassed": result.cloudflare_bypassed,
            "items": result.items,
            "total_time_ms": result.total_time_ms,
            "method": result.method,
            "error": result.error,
            "html_snippet": result.html_snippet,
            "page_text_length": result.page_text_length,
            "status": result.status,
        }), status_code