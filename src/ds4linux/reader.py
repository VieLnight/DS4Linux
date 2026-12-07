"""evdev normalization for DualShock 4 / DualSense."""
from __future__ import annotations

import threading

from evdev import ecodes as e

from .constants import LOGICAL_BUTTONS

BUTTON_CODES = {
    e.BTN_SOUTH: "cross", e.BTN_EAST: "circle",
    e.BTN_NORTH: "triangle", e.BTN_WEST: "square",
    e.BTN_TL: "l1", e.BTN_TR: "r1", e.BTN_TL2: "l2", e.BTN_TR2: "r2",
    e.BTN_SELECT: "share", e.BTN_START: "options", e.BTN_MODE: "ps",
    e.BTN_THUMBL: "l3", e.BTN_THUMBR: "r3",
}


def blank_state() -> dict:
    return {
        "buttons": set(),
        "x": 0.0, "y": 0.0, "rx": 0.0, "ry": 0.0,
        "z": 0.0, "rz": 0.0, "hx": 0, "hy": 0,
        "touches": {},
    }


def _norm(v: int) -> float:
    return max(-1.0, min(1.0, v / 32767.0))


class Reader(threading.Thread):
    def __init__(self, dev, state: dict, lock: threading.Lock, dirty) -> None:
        super().__init__(daemon=True)
        self.dev = dev
        self.state = state
        self.lock = lock
        self.dirty = dirty

    def run(self) -> None:
        try:
            for ev in self.dev.read_loop():
                if not self._apply(ev):
                    continue
                self.dirty.set()
        except (OSError, ValueError):
            return

    def _apply(self, ev) -> bool:
        s = self.state
        with self.lock:
            if ev.type == e.EV_KEY:
                name = BUTTON_CODES.get(ev.code)
                if name is None:
                    return False
                if ev.value:
                    s["buttons"].add(name)
                else:
                    s["buttons"].discard(name)
                return True
            if ev.type == e.EV_ABS:
                c = ev.code
                if c == e.ABS_X:
                    s["x"] = _norm(ev.value)
                elif c == e.ABS_Y:
                    s["y"] = _norm(ev.value)
                elif c == e.ABS_RX:
                    s["rx"] = _norm(ev.value)
                elif c == e.ABS_RY:
                    s["ry"] = _norm(ev.value)
                elif c == e.ABS_Z:
                    s["z"] = ev.value / 255.0
                elif c == e.ABS_RZ:
                    s["rz"] = ev.value / 255.0
                elif c == e.ABS_HAT0X:
                    s["hx"] = ev.value
                elif c == e.ABS_HAT0Y:
                    s["hy"] = ev.value
                elif c == e.ABS_MT_SLOT:
                    s["slot"] = ev.value
                elif c == e.ABS_MT_TRACKING_ID:
                    slot = s.get("slot", 0)
                    if ev.value < 0:
                        s["touches"].pop(slot, None)
                    else:
                        s["touches"][slot] = [ev.value, 0, 0]
                elif c in (e.ABS_MT_POSITION_X, e.ABS_MT_POSITION_Y):
                    slot = s.get("slot", 0)
                    if slot in s["touches"]:
                        s["touches"][slot][1 if c == e.ABS_MT_POSITION_X else 2] = ev.value
                else:
                    return False
                return True
            return False
