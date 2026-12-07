"""Stick/trigger shaping. Pure math, unit-testable."""
from __future__ import annotations

import math


def curve(v: float, exponent: float) -> float:
    if exponent == 1.0 or v == 0.0:
        return v
    return math.copysign(abs(v) ** exponent, v)


def radial_deadzone(x: float, y: float, dz: float, anti: float) -> tuple[float, float]:
    """Circular deadzone with optional anti-deadzone floor."""
    mag = math.hypot(x, y)
    if mag == 0.0:
        return 0.0, 0.0
    if mag <= dz:
        if anti <= 0.0:
            return 0.0, 0.0
        s = (mag / dz) * anti
        return x / mag * s, y / mag * s
    s = (mag - dz) / (1.0 - dz) if dz < 1.0 else 1.0
    s = anti + s * (1.0 - anti)
    return x / mag * s, y / mag * s


def shape_stick(x: float, y: float, prof: dict, side: str) -> tuple[float, float]:
    dz = float(prof["deadzone"][side])
    anti = float(prof["deadzone"][side + "_anti"])
    x, y = radial_deadzone(x, y, min(max(dz, 0.0), 0.95), min(max(anti, 0.0), 0.9))
    ex = max(float(prof["deadzone"]["curve"]), 0.1)
    x, y = curve(x, ex), curve(y, ex)
    inv = prof["invert"]
    if inv[f"{side}_x"]:
        x = -x
    if inv[f"{side}_y"]:
        y = -y
    return x, y


def shape_trigger(v: float, prof: dict) -> float:
    t = min(max(float(prof["deadzone"]["trigger"]), 0.0), 0.9)
    if v <= t:
        return 0.0
    return (v - t) / (1.0 - t)


def to_axis(v: float) -> int:
    return int(max(-32768, min(32767, round(v * 32767))))


def to_trigger(v: float) -> int:
    return int(max(0, min(255, round(v * 255))))
