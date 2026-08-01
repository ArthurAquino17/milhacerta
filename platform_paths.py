from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


APP_DIRECTORY = "MilhaCerta"


def data_dir() -> Path:
    """Return the per-user writable data directory for the current platform."""
    configured = os.getenv("MILHACERTA_DATA_DIR", "").strip()
    if configured:
        return Path(configured).expanduser()
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA", Path.home())) / APP_DIRECTORY
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_DIRECTORY
    configured_xdg = os.getenv("XDG_DATA_HOME", "").strip()
    base = Path(configured_xdg).expanduser() if configured_xdg else Path.home() / ".local" / "share"
    return base / APP_DIRECTORY.lower()


def playwright_browser_dirs() -> list[Path]:
    """Return standard Playwright browser locations for the current platform."""
    configured = os.getenv("PLAYWRIGHT_BROWSERS_PATH", "").strip()
    candidates = [Path(configured).expanduser()] if configured and configured != "0" else []
    if sys.platform == "win32":
        candidates.append(Path(os.getenv("LOCALAPPDATA", Path.home())) / "ms-playwright")
    elif sys.platform == "darwin":
        candidates.append(Path.home() / "Library" / "Caches" / "ms-playwright")
    else:
        configured_xdg = os.getenv("XDG_CACHE_HOME", "").strip()
        cache = Path(configured_xdg).expanduser() if configured_xdg else Path.home() / ".cache"
        candidates.append(cache / "ms-playwright")
    return list(dict.fromkeys(candidates))


def open_directory(path: Path) -> bool:
    """Open a directory using the desktop integration available on the OS."""
    path.mkdir(parents=True, exist_ok=True)
    try:
        if sys.platform == "win32":
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return False
    return True
