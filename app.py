"""MilhaCerta - entrypoint da aplicação Flask.

Este módulo é o ponto de entrada da aplicação. Ele cria a instância do
Flask, aplica a configuração base, configura o log e registra todas as
rotas a partir do pacote :mod:`api`, que organiza os endpoints por
domínio (core, decisões, busca, dia a dia, catálogo, sistema, bots e
scraping).

Nomes de módulo preservados para compatibilidade com os testes:
``search_google_flights`` e ``parallel_metasearch`` são expostos aqui
para que possam ser substituídos via ``monkeypatch`` pelas rotas do
pacote ``api`` (que os resolvem dinamicamente a partir deste módulo).
"""

from __future__ import annotations

import os
import platform

from flask import Flask

from api.util import APP_BUILD_TARGET, APP_VERSION
from api.system import configure_file_logging
from api import register_all


app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024
app.config["DEMO_MODE"] = os.getenv("MILHACERTA_DEMO", "").lower() in {"1", "true", "yes"}
app.config["BUILD_TARGET"] = f"{platform.system()} / Python 3.14.6"

# Re-exportações usadas pelos testes (monkeypatch) e resolvidas
# dinamicamente pelas rotas nos módulos de api.
from serpapi_flights import search_google_flights  # noqa: E402
from parallel_metasearch import parallel_metasearch  # noqa: E402
from web_scraping import scrape_public_page  # noqa: E402
from scraper_stealth import scrape_stealth  # noqa: E402
from award_bot import run_search_bot_round  # noqa: E402

LOG_PATH = configure_file_logging(app)
app.log_path = LOG_PATH

register_all(app)


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "").lower() in {"1", "true", "yes"})