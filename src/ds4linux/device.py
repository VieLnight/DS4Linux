"""Device discovery, grab, and the per-device pump loop."""
from __future__ import annotations

import os
import threading
import time

import pyudev
from evdev import InputDevice, ecodes as e, list_devices

from .constants import (
    DS4_PRODUCTS, DS4_VENDOR, HOTPLUG_POLL_SEC, PROFILE_DS4,
    PROFILE_PASSTHROUGH, VIRTUAL_PROFILES,
)
from .hidraw import HidRaw
from .mapper import shape_stick, shape_trigger, to_axis, to_trigger
from .reader import Reader, blank_state
from .virtualpad import VirtualMouse, VirtualPad


def find_hidraw(dev_node: str) -> str | None:
    ctx = pyudev.Context()
    try:
        dev = pyudev.Devices.from_device_file(ctx, dev_node)
    except pyudev.DeviceNotFoundError:
        return None
    for parent in dev.ancestors:
        if parent.subsystem == "hid":
            for sib in parent.children:
                if sib.subsystem == "hidraw":
                    return sib.device_node
    return None


def is_bluetooth(dev_node: str) -> bool:
    ctx = pyudev.Context()
    try:
        dev = pyudev.Devices.from_device_file(ctx, dev_node)
    except pyudev.DeviceNotFoundError:
        return False
    return dev.properties.get("ID_BUS") == "bluetooth"


def list_ds4() -> list[tuple[str, int, str]]:
    out = []
    virtual_bus = getattr(e, "BUS_VIRTUAL", 0x06)

    for path in list_devices():
        d = None
        try:
            d = InputDevice(path)

            # Never treat our own virtual controllers as physical DS4s.
            if d.info.bustype == virtual_bus:
                continue

            if (
                d.info.vendor == DS4_VENDOR
                and d.info.product in DS4_PRODUCTS
                and e.BTN_SOUTH in d.capabilities().get(e.EV_KEY, [])
            ):
                out.append((path, d.info.product, d.name))

        except (OSError, PermissionError):
            continue
        finally:
            if d is not None:
                d.close()

    return out


class ManagedDevice:
    def __init__(self, node: str, profile_provider, log) -> None:
        self.node = node
        self.profile_provider = profile_provider
        self.log = log
        self.dev = InputDevice(node)
        self.name = self.dev.name
        self.product = self.dev.info.product
        self.is_bt = is_bluetooth(node)
        self.state = blank_state()
        self.lock = threading.Lock()
        self.dirty = threading.Event()
        self.stop = threading.Event()
        self.hid: HidRaw | None = None
        self.vpad: VirtualPad | None = None
        self.mouse: VirtualMouse | None = None
        self.grabbed = False
        self.battery = None
        self.charging = None

    def start(self) -> None:
        node = find_hidraw(self.node)
        if node:
            try:
                self.hid = HidRaw(node, self.is_bt, self.product)
                self.hid.on_battery_change = self._battery
                self.hid.start()
            except (OSError, PermissionError):
                self.hid = None
                self.log(f"{self.name}: no hidraw access, light bar disabled")

        prof = self.profile_provider()
        if prof["mode"] in VIRTUAL_PROFILES:
            self.vpad = VirtualPad(prof["mode"])
            if prof["rumble"]:
                self.vpad.on_rumble = self._rumble
            if prof["touchpad_mouse"]:
                self.mouse = VirtualMouse()
            if prof["grab"]:
                try:
                    self.dev.grab()
                    self.grabbed = True
                except OSError:
                    self.log(f"{self.name}: grab failed (already grabbed?)")
        self.apply_profile()
        Reader(self.dev, self.state, self.lock, self.dirty).start()
        threading.Thread(target=self._pump, daemon=True).start()

    def _battery(self, level: float, charging: bool) -> None:
        self.battery, self.charging = level, charging
        self.log(f"{self.name}: battery {level:.0f}%{' (charging)' if charging else ''}")

    def _rumble(self, small: int, large: int) -> None:
        if self.hid:
            self.hid.set_rumble(small, large)

    def apply_profile(self) -> None:
        prof = self.profile_provider()
        if self.hid:
            lb = prof["lightbar"]
            brightness = (
                float(lb["brightness"])
                if prof.get("light_enabled", True) else 0.0
            )
            self.hid.set_lightbar(tuple(lb["color"]), brightness)

    def set_mode(self) -> None:
        """Rebuild the virtual pad after a profile mode change."""
        if self.vpad:
            self.vpad.close()
            self.vpad = None
        if self.mouse:
            self.mouse.close()
            self.mouse = None
        prof = self.profile_provider()
        if prof["mode"] in VIRTUAL_PROFILES:
            self.vpad = VirtualPad(prof["mode"])
            if prof["rumble"]:
                self.vpad.on_rumble = self._rumble
            if prof["touchpad_mouse"]:
                self.mouse = VirtualMouse()
            if prof["grab"] and not self.grabbed:
                try:
                    self.dev.grab()
                    self.grabbed = True
                except OSError:
                    self.log(f"{self.name}: grab failed")
            elif not prof["grab"] and self.grabbed:
                try:
                    self.dev.ungrab()
                except OSError:
                    pass
                self.grabbed = False
        elif self.grabbed:
            try:
                self.dev.ungrab()
            except OSError:
                pass
            self.grabbed = False
        self.apply_profile()

    def _pump(self) -> None:
        last = 0.0
        while not self.stop.is_set():
            if not self.dirty.wait(0.25):
                continue
            self.dirty.clear()
            prof = self.profile_provider()
            if prof["mode"] == PROFILE_PASSTHROUGH:
                continue
            with self.lock:
                s = {k: (v.copy() if isinstance(v, (set, dict)) else v) for k, v in self.state.items()}
            x, y = shape_stick(s["x"], s["y"], prof, "left")
            rx, ry = shape_stick(s["rx"], s["ry"], prof, "right")
            z = shape_trigger(s["z"], prof)
            rz = shape_trigger(s["rz"], prof)
            if self.vpad:
                for name in ("cross", "circle", "triangle", "square", "l1", "r1",
                             "l2", "r2", "share", "options", "ps", "l3", "r3"):
                    self.vpad.button(name, name in s["buttons"])
                self.vpad.axes(to_axis(x), to_axis(y), to_axis(rx), to_axis(ry),
                               to_trigger(z), to_trigger(rz), s["hx"], s["hy"])
                if prof["mode"] == PROFILE_DS4:
                    for slot, (tid, px, py) in s["touches"].items():
                        self.vpad.touch(slot, tid, px, py)
                self.vpad.syn()
            if self.mouse and prof["mode"] == PROFILE_DS4:
                now = time.monotonic()
                if s["touches"] and now - last > 0.008:
                    _, px, py = next(iter(s["touches"].values()))
                    self.mouse.move(int((px - 960) / 18), int((py - 470) / 18))
                    last = now

    def close(self) -> None:
        self.stop.set()
        if self.grabbed:
            try:
                self.dev.ungrab()
            except OSError:
                pass
        if self.hid:
            self.hid.set_lightbar((0, 0, 0), 0.0)
            self.hid.close()
        if self.vpad:
            self.vpad.close()
        if self.mouse:
            self.mouse.close()


class DeviceManager:
    def __init__(self, config, log) -> None:
        self.config = config
        self.log = log
        self.devices: dict[str, ManagedDevice] = {}
        self._stop = threading.Event()

    def profile_provider(self):
        return self.config.active_profile()

    def start(self) -> None:
        self.rescan()
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self) -> None:
        while not self._stop.wait(HOTPLUG_POLL_SEC):
            self.rescan()

    def rescan(self) -> None:
        present = {p for p, _, _ in list_ds4()}
        for node in list(self.devices):
            if node not in present:
                self.log(f"disconnected: {self.devices[node].name}")
                self.devices.pop(node).close()
        for node in present - set(self.devices):
            try:
                md = ManagedDevice(node, self.profile_provider, self.log)
                md.start()
            except (OSError, PermissionError) as exc:
                self.log(f"{node}: {exc}")
                continue
            self.devices[node] = md
            self.log(f"connected: {md.name} ({'bluetooth' if md.is_bt else 'usb'})")

    def apply_all(self) -> None:
        for md in self.devices.values():
            md.set_mode()

    def close(self) -> None:
        self._stop.set()
        for md in self.devices.values():
            md.close()
        self.devices.clear()
