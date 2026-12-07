"""Profile storage in ~/.config/ds4linux/profiles.json"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

from .constants import PROFILE_DS4

CFG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "ds4linux"
CFG_FILE = CFG_DIR / "profiles.json"

DEFAULT_PROFILE = {
    "label": "Default",
    "mode": PROFILE_DS4,
    "lightbar": {"color": [0, 90, 255], "brightness": 1.0, "effect": "solid", "speed": 50},
    "light_enabled": True,
    "deadzone": {
        "left": 0.08, "right": 0.08,
        "left_anti": 0.0, "right_anti": 0.0,
        "curve": 1.0, "trigger": 0.05,
    },
    "invert": {"left_x": False, "left_y": False, "right_x": False, "right_y": False},
    "touchpad_mouse": False,
    "rumble": True,
    "grab": True,
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


class Config:
    def __init__(self) -> None:
        self.profiles: dict[str, dict] = {"default": copy.deepcopy(DEFAULT_PROFILE)}
        self.active = "default"
        self.load()

    def load(self) -> None:
        try:
            raw = json.loads(CFG_FILE.read_text())
        except (OSError, ValueError):
            return
        for name, prof in (raw.get("profiles") or {}).items():
            self.profiles[name] = _merge(DEFAULT_PROFILE, prof)
        self.active = raw.get("active", "default")
        if self.active not in self.profiles:
            self.active = "default"

    def save(self) -> None:
        CFG_DIR.mkdir(parents=True, exist_ok=True)
        tmp = CFG_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(
            {"version": 1, "active": self.active, "profiles": self.profiles}, indent=2
        ))
        tmp.replace(CFG_FILE)

    def active_profile(self) -> dict:
        return self.profiles.get(self.active, self.profiles["default"])

    def add_profile(self, name: str) -> dict:
        self.profiles[name] = copy.deepcopy(DEFAULT_PROFILE)
        self.profiles[name]["label"] = name
        return self.profiles[name]
