from __future__ import annotations

import socket
import os
from threading import Timer
import webbrowser

from werkzeug.serving import make_server

from app import app


HOST = "127.0.0.1"
PREFERRED_PORT = 5050


def available_port(start: int = PREFERRED_PORT, attempts: int = 20) -> int:
    for port in range(start, start + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind((HOST, port))
            except OSError:
                continue
            return port
    raise RuntimeError("Nenhuma porta local disponivel para iniciar o MilhaCerta.")


def main() -> None:
    port = available_port()
    url = f"http://{HOST}:{port}"
    server = make_server(HOST, port, app, threaded=True)
    if os.getenv("MILHACERTA_NO_BROWSER", "").lower() not in {"1", "true", "yes"}:
        Timer(1, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
