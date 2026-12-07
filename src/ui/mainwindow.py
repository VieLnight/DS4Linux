from __future__ import annotations

import os

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox,
    QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
    QListWidget, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QSlider, QTabWidget, QVBoxLayout, QWidget,
)

from .. import APP_NAME, __version__
from ..bluetooth import BluetoothManager
from ..constants import PROFILE_LABELS, PROFILE_PASSTHROUGH
from ..device import DeviceManager


class MainWindow(QMainWindow):
    log_signal = Signal(str)

    def __init__(self, config) -> None:
        super().__init__()
        self.config = config
        self.setWindowTitle(f"{APP_NAME} {__version__}")
        self.resize(760, 620)
        self.manager = DeviceManager(config, self.log_signal.emit)
        self.bt = BluetoothManager(
            on_found=self._bt_found,
            on_done=lambda err: self.log(err) if err else None,
        )
        self.log_signal.connect(self._append_log)

        tabs = QTabWidget()
        tabs.addTab(self._tab_devices(), "Devices")
        tabs.addTab(self._tab_mapping(), "Sticks & Triggers")
        tabs.addTab(self._tab_light(), "Light Bar")
        tabs.addTab(self._tab_bluetooth(), "Bluetooth")
        self.log_view = QPlainTextEdit(readOnly=True)
        tabs.addTab(self.log_view, "Log")
        self.setCentralWidget(tabs)

        QTimer.singleShot(0, self.manager.start)
        QTimer.singleShot(200, self._refresh_devices)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh_devices)
        self._timer.start(2000)

    # ---------- tabs -----------------------------------------------------
    def _tab_devices(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.device_list = QListWidget()
        lay.addWidget(QLabel("Connected controllers"))
        lay.addWidget(self.device_list)
        self.profile_box = QComboBox()
        for key, label in PROFILE_LABELS.items():
            self.profile_box.addItem(label, key)
        self.profile_box.currentIndexChanged.connect(self._mode_changed)
        lay.addWidget(QLabel("Emulation mode for this profile"))
        lay.addWidget(self.profile_box)
        self.rumble_check = QCheckBox("Forward rumble to the controller")
        self.rumble_check.toggled.connect(self._save)
        lay.addWidget(self.rumble_check)
        self.touch_check = QCheckBox("Touchpad controls the mouse pointer")
        self.touch_check.toggled.connect(self._save)
        lay.addWidget(self.touch_check)
        lay.addStretch(1)
        return w

    def _tab_mapping(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.sliders = {}
        for side, label in (("left", "Left stick (L3)"), ("right", "Right stick (R3)")):
            box = QGroupBox(label)
            form = QFormLayout(box)
            for key, text, mx in (
                (f"{side}", "Deadzone", 0.95),
                (f"{side}_anti", "Anti-deadzone", 0.90),
            ):
                s = QSlider(Qt.Horizontal)
                s.setRange(0, int(mx * 100))
                s.valueChanged.connect(self._save)
                form.addRow(text, s)
                self.sliders[key] = s
            lay.addWidget(box)
        trig = QGroupBox("Triggers")
        tf = QFormLayout(trig)
        ts = QSlider(Qt.Horizontal)
        ts.setRange(0, 90)
        ts.valueChanged.connect(self._save)
        tf.addRow("Trigger deadzone", ts)
        self.sliders["trigger"] = ts
        lay.addWidget(trig)
        curve = QGroupBox("Response curve (1.0 = linear)")
        cf = QFormLayout(curve)
        cs = QDoubleSpinBox()
        cs.setRange(0.4, 3.0)
        cs.setSingleStep(0.05)
        cs.valueChanged.connect(self._save)
        cf.addRow("Exponent", cs)
        self.curve_box = cs
        lay.addWidget(curve)
        inv = QGroupBox("Invert")
        il = QHBoxLayout(inv)
        self.invert_boxes = {}
        for key, text in (("left_x", "L X"), ("left_y", "L Y"), ("right_x", "R X"), ("right_y", "R Y")):
            cb = QCheckBox(text)
            cb.toggled.connect(self._save)
            il.addWidget(cb)
            self.invert_boxes[key] = cb
        lay.addWidget(inv)
        lay.addStretch(1)
        return w

    def _tab_light(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.swatch = QLabel("      ")
        self.swatch.setFixedHeight(48)
        lay.addWidget(self.swatch)
        pick = QPushButton("Pick colour…")
        pick.clicked.connect(self._pick_colour)
        lay.addWidget(pick)
        bright = QGroupBox("Brightness")
        bl = QVBoxLayout(bright)
        self.bright_slider = QSlider(Qt.Horizontal)
        self.bright_slider.setRange(0, 100)
        self.bright_slider.valueChanged.connect(self._save)
        bl.addWidget(self.bright_slider)
        lay.addWidget(bright)
        eff = QGroupBox("Effect")
        el = QFormLayout(eff)
        self.effect_box = QComboBox()
        self.effect_box.addItems(["solid", "battery"])
        self.effect_box.currentTextChanged.connect(self._save)
        el.addRow("Mode", self.effect_box)
        lay.addWidget(eff)
        lay.addStretch(1)
        return w

    def _tab_bluetooth(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.bt_list = QListWidget()
        lay.addWidget(QLabel("Hold SHARE + PS until the bar double-flashes, then scan."))
        lay.addWidget(self.bt_list)
        row = QHBoxLayout()
        scan = QPushButton("Scan")
        scan.clicked.connect(lambda: self.bt.scan(20))
        pair = QPushButton("Pair selected")
        pair.clicked.connect(self._bt_pair)
        row.addWidget(scan)
        row.addWidget(pair)
        lay.addLayout(row)
        lay.addStretch(1)
        return w

    # ---------- helpers --------------------------------------------------
    def _append_log(self, msg: str) -> None:
        self.log_view.appendPlainText(msg)

    def _profile(self) -> dict:
        return self.config.active_profile()

    def _refresh_devices(self) -> None:
        self.device_list.clear()
        for md in self.manager.devices.values():
            bat = f"{md.battery:.0f}%" if md.battery is not None else "n/a"
            self.device_list.addItem(f"{md.name} — {'BT' if md.is_bt else 'USB'} — battery {bat}")

    def _bt_found(self, mac: str, name: str) -> None:
        self.bt_list.addItem(f"{mac}  {name}")

    def _bt_pair(self) -> None:
        item = self.bt_list.currentItem()
        if item:
            self.bt.pair(item.text().split()[0])
            self.log_signal.emit("pairing…")

    def _pick_colour(self) -> None:
        c = QColorDialog.getColor()
        if c.isValid():
            self._profile()["lightbar"]["color"] = [c.red(), c.green(), c.blue()]
            self._paint()
            self._save()

    def _paint(self) -> None:
        r, g, b = self._profile()["lightbar"]["color"]
        self.swatch.setStyleSheet(f"background: rgb({r},{g},{b}); border: 1px solid #888;")

    def _mode_changed(self) -> None:
        self._profile()["mode"] = self.profile_box.currentData()
        self._save()
        self.manager.apply_all()

    def load_profile(self) -> None:
        p = self._profile()
        self.profile_box.blockSignals(True)
        self.profile_box.setCurrentIndex(self.profile_box.findData(p["mode"]))
        self.profile_box.blockSignals(False)
        for key, s in self.sliders.items():
            s.blockSignals(True)
            s.setValue(int(p["deadzone"][key] * 100))
            s.blockSignals(False)
        self.curve_box.blockSignals(True)
        self.curve_box.setValue(float(p["deadzone"]["curve"]))
        self.curve_box.blockSignals(False)
        for key, cb in self.invert_boxes.items():
            cb.blockSignals(True)
            cb.setChecked(bool(p["invert"][key]))
            cb.blockSignals(False)
        self.bright_slider.blockSignals(True)
        self.bright_slider.setValue(int(p["lightbar"]["brightness"] * 100))
        self.bright_slider.blockSignals(False)
        self.effect_box.blockSignals(True)
        self.effect_box.setCurrentText(p["lightbar"]["effect"])
        self.effect_box.blockSignals(False)
        self.rumble_check.blockSignals(True)
        self.rumble_check.setChecked(bool(p["rumble"]))
        self.rumble_check.blockSignals(False)
        self.touch_check.blockSignals(True)
        self.touch_check.setChecked(bool(p["touchpad_mouse"]))
        self.touch_check.blockSignals(False)
        self._paint()

    def _save(self) -> None:
        p = self._profile()
        for key, s in self.sliders.items():
            p["deadzone"][key] = s.value() / 100.0
        p["deadzone"]["curve"] = self.curve_box.value()
        for key, cb in self.invert_boxes.items():
            p["invert"][key] = cb.isChecked()
        p["lightbar"]["brightness"] = self.bright_slider.value() / 100.0
        p["lightbar"]["effect"] = self.effect_box.currentText()
        p["rumble"] = self.rumble_check.isChecked()
        p["touchpad_mouse"] = self.touch_check.isChecked()
        self.config.save()
        for md in self.manager.devices.values():
            md.apply_profile()

    def closeEvent(self, ev) -> None:
        self.manager.close()
        self.config.save()
        super().closeEvent(ev)
