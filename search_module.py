"""Módulo combinado de pesquisa assistida, bot de award, meta-busca e busca paralela.
Este arquivo contém as funcionalidades de:
- assisted_search.py
- award_bot.py
- metasearch.py
- parallel_metasearch.py
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import quote_plus
import unicodedata