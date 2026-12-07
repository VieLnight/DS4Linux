"""DS4Linux graphical configuration interface."""

from PySide6.QtCore import Qt, QTimer, Signal, QObject, QSignalBlocker
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QFormLayout, QGroupBox, QLabel, QComboBox,
    QSlider, QPushButton, QCheckBox, QTextEdit,
    QColorDialog
)

from ..constants import PROFILE_LABELS
from ..device import DeviceManager


class LogBridge(QObject):
    message = Signal(str)


class MainWindow(QMainWindow):

    def __init__(self, cfg):
        super().__init__()

        self.cfg = cfg
        self.bridge = LogBridge()
        self.bridge.message.connect(self.log_message)

        self.manager = DeviceManager(
            cfg, self.bridge.message.emit
        )

        self.setWindowTitle("DS4Linux")
        self.resize(760, 760)

        self.build_ui()
        self.load_profile()

        self.manager.start()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_devices)
        self.timer.start(1500)

        self.log_message("DS4Linux initialized.")

    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        title = QLabel("DS4Linux")
        title.setStyleSheet(
            "font-size: 27px; font-weight: bold;"
        )
        layout.addWidget(title)

        layout.addWidget(
            QLabel("DualShock 4 Controller Configuration")
        )

        # Controller status
        group = QGroupBox("Connected controllers")
        box = QVBoxLayout(group)

        self.devices_label = QLabel("Searching...")
        self.devices_label.setWordWrap(True)
        box.addWidget(self.devices_label)

        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh_devices)
        box.addWidget(refresh)

        layout.addWidget(group)

        # Output mode
        group = QGroupBox("Controller output")
        form = QFormLayout(group)

        self.mode = QComboBox()

        for key, label in PROFILE_LABELS.items():
            self.mode.addItem(label, key)

        self.mode.currentIndexChanged.connect(
            self.change_mode
        )

        form.addRow("Output device:", self.mode)
        layout.addWidget(group)

        # Stick settings
        group = QGroupBox("Analog stick configuration")
        form = QFormLayout(group)

        self.left_dz = self.make_slider(0, 95)
        self.right_dz = self.make_slider(0, 95)

        self.left_anti = self.make_slider(0, 90)
        self.right_anti = self.make_slider(0, 90)

        self.curve = self.make_slider(50, 250)

        self.left_label = QLabel()
        self.right_label = QLabel()
        self.left_anti_label = QLabel()
        self.right_anti_label = QLabel()
        self.curve_label = QLabel()

        form.addRow(
            "L3 dead zone:",
            self.slider_row(self.left_dz, self.left_label)
        )
        form.addRow(
            "R3 dead zone:",
            self.slider_row(self.right_dz, self.right_label)
        )
        form.addRow(
            "L3 anti-deadzone:",
            self.slider_row(self.left_anti, self.left_anti_label)
        )
        form.addRow(
            "R3 anti-deadzone:",
            self.slider_row(self.right_anti, self.right_anti_label)
        )
        form.addRow(
            "Response curve:",
            self.slider_row(self.curve, self.curve_label)
        )

        self.invert = {}

        for side in ("left", "right"):
            for axis in ("x", "y"):
                check = QCheckBox(
                    f"Invert {side.capitalize()} {axis.upper()}"
                )
                check.stateChanged.connect(
                    lambda _, s=side, a=axis:
                    self.save_invert(s, a)
                )
                self.invert[(side, axis)] = check
                form.addRow(check)

        self.left_dz.valueChanged.connect(
            lambda v: self.save_deadzone("left", v)
        )
        self.right_dz.valueChanged.connect(
            lambda v: self.save_deadzone("right", v)
        )
        self.left_anti.valueChanged.connect(
            lambda v: self.save_anti("left", v)
        )
        self.right_anti.valueChanged.connect(
            lambda v: self.save_anti("right", v)
        )
        self.curve.valueChanged.connect(self.save_curve)

        layout.addWidget(group)

        # Light bar
        group = QGroupBox("DualShock 4 light bar")
        form = QFormLayout(group)

        self.rgb = [0, 90, 255]

        self.color_button = QPushButton("Choose color")
        self.color_button.clicked.connect(self.choose_color)

        self.brightness = self.make_slider(0, 100)
        self.brightness_label = QLabel()

        self.brightness.valueChanged.connect(
            self.save_brightness
        )

        form.addRow("RGB color:", self.color_button)
        form.addRow(
            "Brightness:",
            self.slider_row(
                self.brightness, self.brightness_label
            )
        )

        layout.addWidget(group)

        # Application log
        group = QGroupBox("Application log")
        box = QVBoxLayout(group)

        self.logs = QTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setMaximumHeight(125)

        box.addWidget(self.logs)
        layout.addWidget(group)

        self.statusBar().showMessage("Ready")

    @staticmethod
    def make_slider(minimum, maximum):
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        return slider

    @staticmethod
    def slider_row(slider, label):
        row = QHBoxLayout()
        row.addWidget(slider, 1)
        row.addWidget(label)
        return row

    def load_profile(self):
        p = self.cfg.active_profile()
        dz = p["deadzone"]

        controls = [
            (self.mode, self.mode.findData(p["mode"])),
            (self.left_dz, round(dz["left"] * 100)),
            (self.right_dz, round(dz["right"] * 100)),
            (self.left_anti, round(dz["left_anti"] * 100)),
            (self.right_anti, round(dz["right_anti"] * 100)),
            (self.curve, round(dz["curve"] * 100)),
            (self.brightness,
             round(p["lightbar"]["brightness"] * 100)),
        ]

        for control, value in controls:
            blocker = QSignalBlocker(control)
            if isinstance(control, QComboBox):
                control.setCurrentIndex(value)
            else:
                control.setValue(value)
            del blocker

        for (side, axis), check in self.invert.items():
            blocker = QSignalBlocker(check)
            check.setChecked(
                p["invert"][f"{side}_{axis}"]
            )
            del blocker

        self.rgb = list(p["lightbar"]["color"])
        self.update_color()

        self.update_labels()

    def update_labels(self):
        self.left_label.setText(f"{self.left_dz.value()}%")
        self.right_label.setText(f"{self.right_dz.value()}%")
        self.left_anti_label.setText(
            f"{self.left_anti.value()}%"
        )
        self.right_anti_label.setText(
            f"{self.right_anti.value()}%"
        )
        self.curve_label.setText(
            f"{self.curve.value() / 100:.2f}"
        )
        self.brightness_label.setText(
            f"{self.brightness.value()}%"
        )

    def change_mode(self, index):
        if index < 0:
            return

        mode = self.mode.currentData()
        p = self.cfg.active_profile()

        if p["mode"] == mode:
            return

        p["mode"] = mode
        self.cfg.save()

        try:
            self.manager.apply_all()
            self.log_message(f"Output mode: {mode}")
        except Exception as exc:
            self.log_message(f"Output error: {exc}")

    def save_deadzone(self, side, value):
        self.cfg.active_profile()["deadzone"][side] = (
            value / 100
        )
        self.cfg.save()
        self.update_labels()

    def save_anti(self, side, value):
        self.cfg.active_profile()["deadzone"][
            side + "_anti"
        ] = value / 100
        self.cfg.save()
        self.update_labels()

    def save_curve(self, value):
        self.cfg.active_profile()["deadzone"]["curve"] = (
            value / 100
        )
        self.cfg.save()
        self.update_labels()

    def save_invert(self, side, axis):
        self.cfg.active_profile()["invert"][
            f"{side}_{axis}"
        ] = self.invert[(side, axis)].isChecked()
        self.cfg.save()

    def choose_color(self):
        selected = QColorDialog.getColor(
            QColor(*self.rgb), self, "Controller light bar"
        )

        if not selected.isValid():
            return

        self.rgb = [
            selected.red(),
            selected.green(),
            selected.blue()
        ]

        self.cfg.active_profile()["lightbar"]["color"] = (
            self.rgb
        )
        self.cfg.save()

        self.update_color()
        self.apply_lightbar()

    def update_color(self):
        r, g, b = self.rgb

        self.color_button.setStyleSheet(
            f"background-color: rgb({r},{g},{b});"
            "color: white; padding: 8px;"
        )

    def save_brightness(self, value):
        self.cfg.active_profile()["lightbar"][
            "brightness"
        ] = value / 100

        self.cfg.save()
        self.update_labels()
        self.apply_lightbar()

    def apply_lightbar(self):
        for device in list(self.manager.devices.values()):
            try:
                device.apply_profile()
            except Exception as exc:
                self.log_message(f"Light bar error: {exc}")

    def refresh_devices(self):
        devices = list(self.manager.devices.values())

        if not devices:
            self.devices_label.setText(
                "No supported controller detected."
            )
            return

        lines = []

        for device in devices:
            connection = (
                "Bluetooth" if device.is_bt else "USB"
            )

            battery = ""
            if device.battery is not None:
                battery = f" | Battery: {device.battery:.0f}%"

            lines.append(
                f"{device.name} | {connection}{battery}"
            )

        self.devices_label.setText("\n".join(lines))

    def log_message(self, message):
        self.logs.append(str(message))

    def closeEvent(self, event):
        self.timer.stop()
        self.manager.close()
        event.accept()
