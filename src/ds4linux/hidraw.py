"""Raw /dev/hidraw output: light bar, rumble, battery parsing."""
from __future__ import annotations

import os
import select
import threading
import time

DS4_USB_LEN = 32
DS4_BT_LEN = 78
DS_LEN = 78


class HidRaw:
    def __init__(self, node: str, is_bt: bool, product: int) -> None:
        self.node = node
        self.is_bt = is_bt
        self.dualsense = product == 0x0CE6
        self._lock = threading.Lock()
        self._fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
        self._r, self._g, self._b = 0, 90, 255
        self._brightness = 1.0
        self._small = 0
        self._large = 0
        self.battery: float | None = None
        self.charging: bool | None = None
        self.on_battery_change = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._read_loop, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        try:
            os.close(self._fd)
        except OSError:
            pass

    # ---- output ---------------------------------------------------------
    def _ds4_report(self, flags: int) -> bytearray:
        n = DS4_BT_LEN if self.is_bt else DS4_USB_LEN
        buf = bytearray(n)
        if self.is_bt:
            buf[0], buf[1], buf[2] = 0x11, 0x80, 0xFF
            buf[3] = flags
            buf[6], buf[7] = self._small, self._large
            buf[8], buf[9], buf[10] = self._scaled_rgb()
        else:
            buf[0], buf[1], buf[2] = 0x05, 0xFF, 0x00
            buf[3] = flags
            buf[4], buf[5] = self._small, self._large
            buf[6], buf[7], buf[8] = self._scaled_rgb()
        return buf

    def _ds_report(self) -> bytearray:
        buf = bytearray(DS_LEN)
        if self.is_bt:
            buf[0], buf[1] = 0x31, 0x02
        else:
            buf[0] = 0x02
        buf[1], buf[2] = 0xFF, 0xF7
        buf[3] = self._small
        buf[4] = self._large
        buf[45], buf[46], buf[47] = self._scaled_rgb()
        return buf

    def _write(self, buf: bytearray) -> None:
        with self._lock:
            try:
                os.write(self._fd, bytes(buf))
            except OSError:
                pass

    def _scaled_rgb(self) -> tuple[int, int, int]:
        return tuple(
            int(channel * self._brightness)
            for channel in (self._r, self._g, self._b)
        )

    def _b(self) -> int:
        return int(self._b * self._brightness)

    def set_lightbar(self, rgb: tuple[int, int, int], brightness: float = 1.0) -> None:
        self._r, self._g, self._b = (max(0, min(255, c)) for c in rgb)
        self._brightness = max(0.0, min(1.0, brightness))
        self._write(self._ds_report() if self.dualsense else self._ds4_report(0x02))

    def set_rumble(self, small: int, large: int) -> None:
        self._small = max(0, min(255, small))
        self._large = max(0, min(255, large))
        self._write(self._ds_report() if self.dualsense else self._ds4_report(0x01))

    # ---- input ----------------------------------------------------------
    def _read_loop(self) -> None:
        while not self._stop.is_set():
            try:
                r, _, _ = select.select([self._fd], [], [], 0.5)
            except (OSError, ValueError):
                return
            if not r:
                continue
            try:
                data = os.read(self._fd, 128)
            except OSError:
                return
            if not data:
                continue
            self._parse_battery(data)

    def _parse_battery(self, data: bytes) -> None:
        # DualShock 4: 0x01 (USB) / 0x11 (BT), battery nibble at 30/32
        try:
            if data[0] == 0x11 and len(data) > 32:
                byte = data[32]
            elif data[0] == 0x01 and len(data) > 30:
                byte = data[30]
            else:
                return
        except IndexError:
            return
        level = byte & 0x0F
        cable = (byte >> 4) & 0x01
        new = min(100.0, level * 10.0) if level <= 10 else 100.0
        if new != self.battery or bool(cable) != self.charging:
            self.battery, self.charging = new, bool(cable)
            if self.on_battery_change:
                self.on_battery_change(new, bool(cable))
