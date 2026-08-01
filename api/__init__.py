"""Pacote de rotas da API MilhaCerta.

Cada submódulo expõe uma função ``register_<grupo>(app)`` que registra as
rotas relacionadas a um domínio. ``register_all`` aplica todos os grupos na
ordem correta, mantendo o ``app`` do Flask como ponto de entrada único.
"""

from __future__ import annotations
from . import views


def register_blueprints(app):
    app.register_blueprint(views.ai_bp)
def register_all(app) -> None:
    from api.core import register_core
    from api.decisions import register_decisions
    from api.search import register_search
    from api.daily import register_daily
    from api.catalog import register_catalog
    from api.system import register_system
    from api.bots import register_bots
    from api.scraping import register_scraping
    from api.ai import register_ai
    from api.routes import register_routes

    register_core(app)
    register_decisions(app)
    register_search(app)
    register_daily(app)
    register_catalog(app)
    register_system(app)
    register_bots(app)
    register_scraping(app)
    register_ai(app)
    register_routes(app)
