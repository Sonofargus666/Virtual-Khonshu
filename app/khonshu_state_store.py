"""Load saved Khonshu progress without requiring manual JSON copying.

The application writes into a private OS user profile. If none exists,
look for a local legacy installation and migrate its latest active save.
The bundled JSON is an older *seed*, never a live or authoritative save.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SAVE_NAME = "khonshu_state.json"
SEED_NAME = "khonshu_state_seed.json"
MAX_SAVE_BYTES = 12_000_000


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        if not path.is_file() or path.stat().st_size > MAX_SAVE_BYTES:
            return None
        with path.open("r", encoding="utf-8-sig") as stream:
            content = json.load(stream)
        return content if isinstance(content, dict) else None
    except (OSError, ValueError, UnicodeError):
        return None


def _progress(state: dict[str, Any]) -> tuple[int, int, int]:
    """Tie-breaker for saves with the same last-modified time."""
    counters = ("chats", "prayers", "choices", "judgments", "coffee_breaks", "notifications", "blessings")
    values = []
    for key in counters:
        value = state.get(key, 0)
        values.append(value if isinstance(value, int) and value >= 0 else 0)
    history = state.get("chat_history", [])
    notes = state.get("memory_notes", [])
    return sum(values), len(history) if isinstance(history, list) else 0, len(notes) if isinstance(notes, list) else 0


def read_best_state(base_dir: Path) -> tuple[dict[str, Any], str]:
    """Current save wins. Otherwise auto-migrate from a sibling version, or seed.

    No source files are modified: copying is performed by the normal save
    function after the app starts. Corrupt files won't crash startup.
    """
    active = _read_json(base_dir / SAVE_NAME)
    if active is not None:
        return active, "current"

    candidates: list[tuple[tuple[int, int, int], float, Path, dict[str, Any]]] = []
    try:
        siblings = base_dir.parent.iterdir()
        for folder in siblings:
            if folder == base_dir or not folder.is_dir():
                continue
            if not folder.name.casefold().startswith("virtual_khonshu"):
                continue
            candidate_path = folder / SAVE_NAME
            data = _read_json(candidate_path)
            if data is not None:
                candidates.append((_progress(data), candidate_path.stat().st_mtime, candidate_path, data))
    except OSError:
        pass

    seed = _read_json(base_dir / SEED_NAME) or {}
    if candidates:
        # A later save can intentionally have reset counters. Trust its date;
        # activity totals only break ties between equally dated files.
        best = max(candidates, key=lambda entry: (entry[1], entry[0]))
        return best[3], f"migrated from {best[2]}"
    return seed, "bundled seed" if seed else "new profile"


def private_profile_dir():
    """Keep local progress outside the shareable application directory."""
    import os
    if os.name == 'nt':
        return Path(os.environ.get('LOCALAPPDATA') or (Path.home() / 'AppData' / 'Local')) / 'VirtualKhonshu'
    return Path(os.environ.get('XDG_DATA_HOME') or (Path.home() / '.local' / 'share')) / 'VirtualKhonshu'


def read_private_state(base_dir, save_file):
    """Private profile wins; migrate local legacy installations once if needed.
    Never remove old saves or copy them into the new application folder.
    """
    active = _read_json(save_file)
    if active is not None:
        return active, 'current'
    import sys
    if getattr(sys, 'frozen', False):
        installed_dir = Path(sys.executable).resolve().parent
        if installed_dir != Path(base_dir).resolve():
            legacy, origin = read_best_state(installed_dir)
            if origin == 'current' or origin.startswith('migrated from'):
                return legacy, 'migrated from ' + str(installed_dir) if origin == 'current' else origin
            seed = _read_json(Path(base_dir) / SEED_NAME) or {}
            return seed, 'bundled seed' if seed else 'new profile'
    return read_best_state(base_dir)
