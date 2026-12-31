"""settings.py — lokasi output default & penyimpanan state aplikasi (JSON).

State GUI disimpan di ~/.config/texshrink/settings.json (dibuat otomatis).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "texshrink"
CONFIG_FILE = CONFIG_DIR / "settings.json"

# Folder penyimpanan default (bisa di-override di test dengan monkeypatch)
DEFAULT_OUTPUT_DIR = Path.home() / "Pictures" / "optimaize"


def load_settings() -> dict:
    """Baca state tersimpan; return {} kalau belum ada / rusak."""
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    """Tulis state secara atomik (tidak pernah melempar exception ke UI)."""
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_FILE.with_name(CONFIG_FILE.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CONFIG_FILE)
    except Exception:
        pass
