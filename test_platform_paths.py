from pathlib import Path

import platform_paths


def test_linux_data_dir_uses_xdg(monkeypatch):
    monkeypatch.setattr(platform_paths.sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", "/tmp/xdg-data")
    monkeypatch.delenv("MILHACERTA_DATA_DIR", raising=False)
    assert platform_paths.data_dir() == Path("/tmp/xdg-data/milhacerta")


def test_explicit_data_dir_has_priority(monkeypatch):
    monkeypatch.setenv("MILHACERTA_DATA_DIR", "~/milhacerta-test")
    assert platform_paths.data_dir() == Path.home() / "milhacerta-test"


def test_linux_playwright_dir_uses_xdg_cache(monkeypatch):
    monkeypatch.setattr(platform_paths.sys, "platform", "linux")
    monkeypatch.setenv("XDG_CACHE_HOME", "/tmp/xdg-cache")
    monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH", raising=False)
    assert Path("/tmp/xdg-cache/ms-playwright") in platform_paths.playwright_browser_dirs()

def test_explicit_playwright_dir_has_priority(monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", "~/playwright-test")
    assert Path.home() / "playwright-test" in platform_paths.playwright_browser_dirs()  
    
