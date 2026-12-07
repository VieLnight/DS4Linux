"""uinput devices: virtual DS4, virtual Xbox pads, virtual mouse."""
from __future__ import annotations

import copy
import threading

from evdev import AbsInfo, UInput, ecodes as e

from .constants import PROFILE_DS4, PROFILE_X360, PROFILE_XONE, PROFILE_XSERIES

STICK = AbsInfo(0, -32768, 32767, 0, 0, 0)
TRIG = AbsInfo(0, 0, 255, 0, 0, 0)
HAT = AbsInfo(0, -1, 1, 0, 0, 0)

XBOX_IDS = {
    PROFILE_X360: (0x045E, 0x028E, "Microsoft X-Box 360 pad"),
    PROFILE_XONE: (0x045E, 0x02D1, "Microsoft X-Box One pad"),
    PROFILE_XSERIES: (0x045E, 0x0B13, "Microsoft Xbox Series X|S pad"),
}

XBOX_BUTTONS = {
    "cross": e.BTN_A, "circle": e.BTN_B, "square": e.BTN_X, "triangle": e.BTN_Y,
    "l1": e.BTN_TL, "r1": e.BTN_TR, "l2": e.BTN_TL2, "r2": e.BTN_TR2,
    "share": e.BTN_SELECT, "options": e.BTN_START, "ps": e.BTN_MODE,
    "l3": e.BTN_THUMBL, "r3": e.BTN_THUMBR,
}

DS4_BUTTONS = {
    "cross": e.BTN_SOUTH, "circle": e.BTN_EAST, "square": e.BTN_WEST, "triangle": e.BTN_NORTH,
    "l1": e.BTN_TL, "r1": e.BTN_TR, "l2": e.BTN_TL2, "r2": e.BTN_TR2,
    "share": e.BTN_SELECT, "options": e.BTN_START, "ps": e.BTN_MODE,
    "l3": e.BTN_THUMBL, "r3": e.BTN_THUMBR,
}

TOUCH = AbsInfo(0, 0, 1919, 0, 0, 0)
TOUCH_Y = AbsInfo(0, 0, 941, 0, 0, 0)


class VirtualPad:
    def __init__(self, profile: str) -> None:
        self.profile = profile
        self.ui = None
        self.mouse = None
        self._ff: dict[int, tuple[int, int]] = {}
        self._ff_thread: threading.Thread | None = None
        self.on_rumble = None
        self._build()

    def _build(self) -> None:
        keys = set()
        events = {
            e.EV_ABS: {
                e.ABS_X: STICK, e.ABS_Y: STICK, e.ABS_RX: STICK, e.ABS_RY: STICK,
                e.ABS_Z: TRIG, e.ABS_RZ: TRIG,
                e.ABS_HAT0X: HAT, e.ABS_HAT0Y: HAT,
            },
        }
        if self.profile == PROFILE_DS4:
            keys = set(DS4_BUTTONS.values()) | {e.BTN_TOUCH}
            events[e.EV_ABS].update({
                e.ABS_MT_SLOT: AbsInfo(0, 0, 1, 0, 0, 0),
                e.ABS_MT_TRACKING_ID: AbsInfo(0, 0, 65535, 0, 0, 0),
                e.ABS_MT_POSITION_X: TOUCH,
                e.ABS_MT_POSITION_Y: TOUCH_Y,
            })
            vendor, product, name, version = 0x054C, 0x09CC, "Wireless Controller", 0x0100
        else:
            keys = set(XBOX_BUTTONS.values())
            vendor, product, name = XBOX_IDS[self.profile]
            version = 0x0110
        events[e.EV_KEY] = sorted(keys)
        events[e.EV_FF] = [e.FF_RUMBLE]
        events[e.EV_SYN] = []

        self.ui = UInput(
            events, name=name, vendor=vendor, product=product,
            version=version, bustype=getattr(e, "BUS_VIRTUAL", 0x06),
        )
        self._ff_thread = threading.Thread(target=self._ff_loop, daemon=True)
        self._ff_thread.start()

    def _ff_loop(self) -> None:
        try:
            for ev in self.ui.device.read_loop():
                if ev.type == e.EV_UINPUT and ev.code == e.UI_FF_UPLOAD:
                    up = self.ui.begin_upload(ev.value)
                    try:
                        up.ff_effect = copy.copy(up.ff_effect)
                        up.ff_effect.id = up.effect_id
                        r = up.ff_effect.u.rumble
                        self._ff[up.effect_id] = (r.strong_magnitude, r.weak_magnitude)
                    finally:
                        self.ui.end_upload(up)
                elif ev.type == e.EV_FF:
                    if self.on_rumble:
                        strong, weak = self._ff.get(ev.code, (0, 0))
                        if ev.value:
                            self.on_rumble(weak >> 8, strong >> 8)
                        else:
                            self.on_rumble(0, 0)
        except (OSError, ValueError):
            pass

    def button(self, name: str, pressed: bool) -> None:
        table = DS4_BUTTONS if self.profile == PROFILE_DS4 else XBOX_BUTTONS
        code = table.get(name)
        if code is not None:
            self.ui.write(e.EV_KEY, code, 1 if pressed else 0)

    def axes(self, x: int, y: int, rx: int, ry: int, z: int, rz: int, hx: int, hy: int) -> None:
        for code, val in (
            (e.ABS_X, x), (e.ABS_Y, y), (e.ABS_RX, rx), (e.ABS_RY, ry),
            (e.ABS_Z, z), (e.ABS_RZ, rz), (e.ABS_HAT0X, hx), (e.ABS_HAT0Y, hy),
        ):
            self.ui.write(e.EV_ABS, code, val)

    def touch(self, slot: int, tid: int, px: int, py: int) -> None:
        if self.profile != PROFILE_DS4:
            return
        self.ui.write(e.EV_ABS, e.ABS_MT_SLOT, slot)
        self.ui.write(e.EV_ABS, e.ABS_MT_TRACKING_ID, tid)
        if tid >= 0:
            self.ui.write(e.EV_ABS, e.ABS_MT_POSITION_X, px)
            self.ui.write(e.EV_ABS, e.ABS_MT_POSITION_Y, py)

    def syn(self) -> None:
        self.ui.syn()

    def close(self) -> None:
        try:
            self.ui.close()
        except OSError:
            pass


class VirtualMouse:
    def __init__(self) -> None:
        caps = {e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL], e.EV_KEY: [e.BTN_LEFT, e.BTN_RIGHT]}
        self.ui = UInput(caps, name="DS4Linux Touchpad Mouse")

    def move(self, dx: int, dy: int) -> None:
        self.ui.write(e.EV_REL, e.REL_X, dx)
        self.ui.write(e.EV_REL, e.REL_Y, dy)
        self.ui.syn()

    def click(self, pressed: bool, right: bool = False) -> None:
        self.ui.write(e.EV_KEY, e.BTN_RIGHT if right else e.BTN_LEFT, 1 if pressed else 0)
        self.ui.syn()

    def close(self) -> None:
        try:
            self.ui.close()
        except OSError:
            pass
