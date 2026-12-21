"""User settings as JSON. Contains no secrets."""

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from vaani import config
from vaani.hotkey import HOTKEY_CHOICES


@dataclass
class Settings:
    default_lens: str = "plain"
    hotkey: str = "right_option"
    input_device: str | None = None  # None = system default mic
    history_enabled: bool = True
    custom_lenses: dict[str, str] = field(default_factory=dict)


class SettingsStore:
    def __init__(self, path: Path = config.SETTINGS_PATH) -> None:
        self._path = path

    def load(self) -> Settings:
        """Missing, corrupt or invalid values fall back to defaults; never raises."""
        defaults = Settings()
        try:
            raw = json.loads(self._path.read_text())
        except (OSError, ValueError):
            return defaults
        if not isinstance(raw, dict):
            return defaults

        def pick(name, kind, default):
            value = raw.get(name, default)
            return value if isinstance(value, kind) else default

        hotkey = pick("hotkey", str, defaults.hotkey)
        custom = pick("custom_lenses", dict, {})
        return Settings(
            default_lens=pick("default_lens", str, defaults.default_lens),
            hotkey=hotkey if hotkey in HOTKEY_CHOICES else defaults.hotkey,
            input_device=pick("input_device", (str, type(None)), None),
            history_enabled=pick("history_enabled", bool, defaults.history_enabled),
            custom_lenses={k: v for k, v in custom.items() if isinstance(k, str) and isinstance(v, str)},
        )

    def save(self, settings: Settings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(settings), indent=2))
        os.replace(tmp, self._path)  # atomic: never leaves a half-written file
