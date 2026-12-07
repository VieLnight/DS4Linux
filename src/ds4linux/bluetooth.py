"""BlueZ pairing through bluetoothctl (no D-Bus binding needed)."""
from __future__ import annotations

import re
import subprocess
import threading

LINE = re.compile(r"Device ([0-9A-F]{2}(?::[0-9A-F]{2}){5}) (.+)")


class BluetoothManager:
    def __init__(self, on_found=None, on_done=None) -> None:
        self.on_found = on_found
        self.on_done = on_done
        self._proc = None

    def scan(self, seconds: int = 20) -> None:
        threading.Thread(target=self._scan, args=(seconds,), daemon=True).start()

    def _scan(self, seconds: int) -> None:
        try:
            self._proc = subprocess.Popen(
                ["bluetoothctl", "--timeout", str(seconds), "scan", "on"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            )
            for line in self._proc.stdout:
                m = LINE.search(line)
                if m and self.on_found:
                    self.on_found(m.group(1), m.group(2).strip())
        except FileNotFoundError:
            if self.on_done:
                self.on_done("bluetoothctl not found — install bluez-utils")
            return
        if self.on_done:
            self.on_done(None)

    def stop(self) -> None:
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()

    def pair(self, mac: str) -> None:
        def run():
            for cmd in (["pair", mac], ["trust", mac], ["connect", mac]):
                subprocess.run(["bluetoothctl"] + cmd, capture_output=True, text=True)
            if self.on_done:
                self.on_done(f"pairing finished for {mac}")
        threading.Thread(target=run, daemon=True).start()
