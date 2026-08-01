"""Rotas de sistema: status, logs, backup, atualização e saúde."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import sys
from importlib import metadata
from threading import Thread
from time import sleep
from urllib.request import urlopen

from flask import Response, jsonify, request

from api.util import APP_VERSION, bad_request, json_object
from daily_tools import export_daily_backup, import_daily_backup, open_data_directory, storage_summary
from promotion_store import export_promotions, import_promotions
from card_database import card_database_info, export_cards, import_cards
from award_bot import bot_status
from airport_data import search_airports
from airline_data import search_airlines


def configure_file_logging(app) -> str:
    if "pytest" in sys.modules or os.getenv("MILHACERTA_DISABLE_FILE_LOG", "").lower() in {"1", "true", "yes"}:
        app.logger.setLevel(20)  # INFO
        return ""
    log_dir = storage_summary()["data_dir"]
    log_path = os.path.join(log_dir, "logs", "milhacerta.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    from logging.handlers import RotatingFileHandler
    handler = RotatingFileHandler(log_path, maxBytes=500_000, backupCount=3, encoding="utf-8")
    handler.setLevel(20)
    handler.setFormatter(logging_fmt())
    if not any(getattr(item, "baseFilename", "") == log_path for item in app.logger.handlers):
        app.logger.addHandler(handler)
    app.logger.setLevel(20)
    return log_path


def logging_fmt():
    from logging import Formatter
    return Formatter("%(asctime)s %(levelname)s %(message)s")


def _file_sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _version_tuple(value: str) -> tuple[int, ...]:
    parts = []
    for part in re.split(r"[^0-9]+", value):
        if part:
            parts.append(int(part))
    return tuple(parts or [0])


def _about(app, log_path: str):
    packages = {}
    for package in ("Flask", "PyInstaller", "Werkzeug", "Jinja2", "playwright"):
        try:
            packages[package.lower()] = metadata.version(package)
        except metadata.PackageNotFoundError:
            packages[package.lower()] = ""
    airports = search_airports(limit=1)
    airlines = search_airlines(limit=1)
    return jsonify({
        "app": "MilhaCerta",
        "version": APP_VERSION,
        "build_target": app.config.get("BUILD_TARGET", ""),
        "python": {"version": sys.version.split()[0], "executable": sys.executable},
        "platform": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
        "packages": packages,
        "storage": storage_summary(),
        "cards_database": card_database_info(),
        "logs": {"path": log_path},
        "bot": bot_status(),
        "data_sources": {
            "airports_available": bool(airports.get("available")),
            "airports_total": airports.get("total_dataset", 0),
            "airlines_available": bool(airlines.get("available")),
            "airlines_total": airlines.get("total_dataset", 0),
        },
        "demo_mode": app.config["DEMO_MODE"],
    })


def register_system(app) -> None:
    @app.get("/api/system/about")
    def system_about():
        return _about(app, getattr(app, "log_path", ""))

    @app.post("/api/system/open-data-dir")
    def system_open_data_dir():
        if not open_data_directory():
            return jsonify({"error": "Nao foi possivel abrir a pasta de dados."}), 500
        return jsonify({"opened": True})

    @app.post("/api/system/shutdown")
    def system_shutdown():
        if app.testing or os.getenv("MILHACERTA_DISABLE_SHUTDOWN", "").lower() in {"1", "true", "yes"}:
            return jsonify({"shutting_down": False, "testing": True})

        shutdown = request.environ.get("werkzeug.server.shutdown")

        def _shutdown() -> None:
            sleep(0.2)
            if callable(shutdown):
                shutdown()
                return
            os._exit(0)

        Thread(target=_shutdown, daemon=True).start()
        return jsonify({"shutting_down": True})

    @app.get("/api/system/logs")
    def system_logs():
        log_path = getattr(app, "log_path", "")
        entries = []
        if log_path and os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8", errors="replace") as source:
                entries = source.readlines()[-80:]
        return jsonify({"path": log_path, "entries": [item.rstrip() for item in entries]})

    @app.get("/api/system/update-check")
    def system_update_check():
        update_url = os.getenv("MILHACERTA_UPDATE_URL", "").strip()
        if not update_url:
            return jsonify({
                "configured": False,
                "current_version": APP_VERSION,
                "message": "Verificacao online nao configurada. Defina MILHACERTA_UPDATE_URL com um JSON de release.",
            })
        try:
            with urlopen(update_url, timeout=10) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception as error:  # noqa: BLE001
            return jsonify({
                "configured": True,
                "current_version": APP_VERSION,
                "error": f"Nao foi possivel consultar atualizacao: {error}",
            }), 502
        latest = str(payload.get("version", "")).strip()
        return jsonify({
            "configured": True,
            "current_version": APP_VERSION,
            "latest_version": latest,
            "update_available": _version_tuple(latest) > _version_tuple(APP_VERSION),
            "download_url": payload.get("download_url", ""),
            "notes": payload.get("notes", ""),
        })

    @app.get("/api/system/backup")
    def system_backup_export():
        backup = export_daily_backup()
        backup["promotions"] = export_promotions()
        backup["cards"] = export_cards()
        return jsonify(backup)

    @app.post("/api/system/backup/import")
    def system_backup_import():
        try:
            payload = json_object()
            result = import_daily_backup(payload)
            if "promotions" in payload:
                result["promotions"] = import_promotions(payload["promotions"])
            if "cards" in payload:
                result["cards"] = import_cards(payload["cards"])
        except ValueError as error:
            return bad_request(error)
        return jsonify({"imported": result})

    @app.get("/api/system/release-checklist")
    def release_checklist():
        installer_dir = os.path.join(os.getcwd(), "release")
        installers = []
        if os.path.isdir(installer_dir):
            for name in sorted(os.listdir(installer_dir), reverse=True):
                if name.lower().endswith((".tar.gz", ".appimage", ".deb")):
                    path = os.path.join(installer_dir, name)
                    installers.append({"name": name, "bytes": os.path.getsize(path), "sha256": _file_sha256(path)})
        return jsonify({
            "version": APP_VERSION,
            "installers": installers[:5],
            "items": [
                {"id": "python_compile", "label": "Compilar modulos Python", "command": "python -m py_compile app.py desktop.py award_bot.py award_tables.py catalog.py card_database.py card_engine.py airline_data.py metasearch.py"},
                {"id": "js_syntax", "label": "Validar sintaxe do cliente", "command": "node --check static/app.js"},
                {"id": "html_render", "label": "Renderizar pagina principal", "command": "python -c \"from app import app; assert app.test_client().get('/').status_code == 200\""},
                {"id": "unit_tests", "label": "Rodar testes automatizados", "command": "python -m pytest"},
                {"id": "build", "label": "Gerar pacote Linux", "command": "./build.sh"},
                {"id": "health", "label": "Smoke test do pacote", "command": "GET /health no executavel empacotado"},
            ],
        })

    @app.get("/health")
    def health():
        from datetime import date
        return {"status": "ok", "version": APP_VERSION, "date": date.today().isoformat()}