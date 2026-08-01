from __future__ import annotations

from html.parser import HTMLParser
import ipaddress
import re
import socket
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from metasearch import build_route_search_url


USER_AGENT = "MilhaCerta/1.0 (+local travel research; respects robots.txt)"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 15
MONEY_PATTERN = re.compile(r"R\$\s*([0-9][0-9.]*,[0-9]{2}|[0-9]+(?:\.[0-9]{2})?)", re.I)
MILES_PATTERN = re.compile(r"([0-9][0-9.]*)\s*(?:milhas|pontos)", re.I)
BONUS_PATTERN = re.compile(r"([0-9]{1,3})\s*%\s*(?:de\s*)?b.{0,3}nus", re.I)


class ScrapingError(RuntimeError):
    pass


class TextCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._ignored_depth = 0
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style", "noscript", "svg"}:
            self._ignored_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg"} and self._ignored_depth:
            self._ignored_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._ignored_depth:
            return
        text = " ".join(data.split())
        if not text:
            return
        if self._in_title:
            self.title = f"{self.title} {text}".strip()
        self.chunks.append(text)


class SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def validate_public_https_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Informe uma URL HTTPS pÃºblica, sem usuÃ¡rio ou senha.")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)}
    except socket.gaierror as error:
        raise ValueError("NÃ£o foi possÃ­vel localizar o domÃ­nio informado.") from error
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise ValueError("EndereÃ§os locais, privados ou reservados nÃ£o podem ser consultados.")
    return parsed.geturl()


def scrape_public_page(
    url: str,
    kind: str,
    origin: str = "",
    destination: str = "",
    departure_date: str = "",
    return_date: str = "",
    travelers: int = 1,
    source_id: str = "",
) -> dict:
    if kind not in {"flight", "hotel", "car", "promotion"}:
        raise ValueError("Tipo de scraping invÃ¡lido.")
    resolved_url = url.strip()
    if not resolved_url and kind in {"flight", "hotel", "car", "award"} and (origin.strip() or destination.strip() or departure_date.strip() or source_id.strip()):
        resolved_url = build_route_search_url(
            kind,
            origin,
            destination,
            departure_date,
            return_date,
            travelers,
            source_id,
        )
    if not resolved_url:
        raise ValueError("Informe uma URL ou os dados da rota para montar a busca.")
    url = validate_public_https_url(resolved_url)
    _respect_robots(url)
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    try:
        with build_opener(SafeRedirectHandler()).open(request, timeout=TIMEOUT_SECONDS) as response:
            content_type = response.headers.get_content_type()
            if content_type not in {"text/html", "application/xhtml+xml"}:
                raise ScrapingError("A fonte nÃ£o retornou uma pÃ¡gina HTML.")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ScrapingError("A pÃ¡gina excede o limite de 2 MB.")
            charset = response.headers.get_content_charset() or "utf-8"
            html = raw.decode(charset, errors="replace")
            final_url = response.geturl()
    except HTTPError as error:
        raise ScrapingError(f"A fonte respondeu com HTTP {error.code}.") from error
    except (URLError, TimeoutError, OSError) as error:
        raise ScrapingError("NÃ£o foi possÃ­vel acessar a fonte dentro do tempo limite.") from error

    parser = TextCollector()
    parser.feed(html)
    items = _extract_items(parser.chunks, kind)
    return {
        "source_url": final_url,
        "source_title": parser.title or urlparse(final_url).hostname,
        "kind": kind,
        "count": len(items),
        "items": items,
        "notice": "Dados extraÃ­dos automaticamente. Confirme preÃ§o, disponibilidade, cadastro e regras na fonte antes de decidir.",
    }


def _respect_robots(url: str) -> None:
    parsed = urlparse(url)
    robots_url = urljoin(f"{parsed.scheme}://{parsed.netloc}", "/robots.txt")
    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        parser.read()
    except (OSError, URLError, HTTPError):
        return
    if not parser.can_fetch(USER_AGENT, url):
        raise ScrapingError("A fonte nÃ£o permite coleta automatizada desta pÃ¡gina em robots.txt.")


def _extract_items(chunks: list[str], kind: str) -> list[dict]:
    results: list[dict] = []
    seen: set[tuple] = set()
    for index, chunk in enumerate(chunks):
        context = " ".join(chunks[max(0, index - 2): index + 3])
        money_match = MONEY_PATTERN.search(context)
        miles_match = MILES_PATTERN.search(context)
        bonus_match = BONUS_PATTERN.search(_ascii_text(context))
        if kind in {"flight", "hotel", "car"} and not (money_match or miles_match):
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
        results.append({"summary": context[:300], "cash_price": cash_price, "miles": miles, "bonus_percent": bonus})
        if len(results) >= 50:
            break
    return results


def _br_number(value: str) -> float:
    if "," in value:
        return float(value.replace(".", "").replace(",", "."))
    return float(value)


def _ascii_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return normalized.encode("ascii", "ignore").decode("ascii")
