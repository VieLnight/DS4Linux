# 🎮 DS4Linux

**A free and open-source PlayStation controller configuration and emulation tool for Linux.**

DS4Linux brings controller customization to Linux, inspired by the functionality of DS4Windows.

Configure your controller, customize its light bar, adjust stick sensitivity, and choose how your controller is recognized by games.

---

## 📑 Table of Contents

- [✨ Features](#-features)
- [📋 Requirements](#-requirements)
- [🚀 Installation](#-installation)
- [▶️ Running DS4Linux](#️-running-ds4linux)
- [📦 Running the AppImage](#-running-the-appimage)
- [🔧 Rebuilding](#-rebuilding)
- [🧪 Running Tests](#-running-tests)
- [🎮 Controller Permissions](#-controller-permissions)
- [🛠️ Troubleshooting](#️-troubleshooting)
- [💻 Development](#-development)
- [📜 License](#-license)

---

## ✨ Features

- 🎮 DualShock 4 USB and Bluetooth support.
- 🔄 Virtual DualShock 4 output.
- 🎯 Xbox 360, Xbox One and Xbox Series output options.
- 🕹️ Customizable left and right stick dead zones.
- 🎚️ Anti-deadzone and response curve settings.
- 💡 RGB controller light bar customization.
- ☀️ Adjustable light bar brightness.
- 🎨 Saved controller profiles.
- 🖱️ Touchpad mouse support.
- 📳 Controller rumble support.
- 🔌 Automatic controller detection.

---

## 📋 Requirements

Before installing, make sure you have:

- A Linux distribution.
- Python 3.
- Git.
- Access to the required controller devices.
- Internet access during the initial build.

---

## 🚀 Installation

Getting started is simple!

Open a terminal and run:

```bash
git clone https://github.com/VieLnight/DS4Linux.git
```

Enter the project directory:

```bash
cd DS4Linux
```

Make the build script executable:

```bash
chmod +x build.sh
```

Run the build script:

```bash
./build.sh
```

The build script prepares the Python environment and installs the project's dependencies.

**That's it!** You're ready to launch DS4Linux.

---

## ▶️ Running DS4Linux

### Option 1: Run from source (recommended)

From the project directory, execute:

```bash
PYTHONPATH="$PWD/src" build/venv/bin/python -m ds4linux
```

This launches DS4Linux using the Python environment created during installation.

### Option 2: Create a convenient launch command

If you don't want to type the full command every time, you can create a shortcut.

Run:

```bash
mkdir -p ~/.local/bin
```

Create the launcher:

```bash
cat > ~/.local/bin/ds4linux <<'EOF'
#!/bin/bash
cd "$HOME/Projects/ds4linux/DS4Linux" || exit 1
exec "$PWD/build/venv/bin/python" -m ds4linux
EOF
```

Make it executable:

```bash
chmod +x ~/.local/bin/ds4linux
```

Now you can launch DS4Linux by typing:

```bash
ds4linux
```

Make sure `~/.local/bin` is included in your `PATH`.

> **Note:** This shortcut assumes the project is located at `~/Projects/ds4linux/DS4Linux`. If you cloned it somewhere else, update the path in the launcher.

---

## 📦 Running the AppImage

If a prebuilt AppImage is available in the `dist` directory, you can run it without manually launching the Python module.

Make it executable:

```bash
chmod +x dist/DS4Linux-x86_64.AppImage
```

Launch it:

```bash
./dist/DS4Linux-x86_64.AppImage
```

The AppImage is optional. If you don't have one, use the source installation instructions above.

---

## 🔧 Rebuilding

If you change the source code or want to recreate the build environment, run:

```bash
./build.sh
```

Then launch the application again:

```bash
PYTHONPATH="$PWD/src" build/venv/bin/python -m ds4linux
```

---

## 🧪 Running Tests

You can check that the project is working correctly with:

```bash
python3 -m compileall -q src/ds4linux
```

Run the mapper smoke test:

```bash
PYTHONPATH=src build/venv/bin/python tests/smoke_test.py
```

Check for whitespace errors in your changes:

```bash
git diff --check
```

---

## 🎮 Controller Permissions

Linux may restrict access to controller input and HID devices.

If DS4Linux detects your controller but cannot access its light bar or create a virtual controller, check the udev rules provided in:

```text
packaging/60-ds4linux.rules
```

Install the rules if necessary:

```bash
sudo cp packaging/60-ds4linux.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Reconnect your controller after applying the rules.

Depending on your Linux distribution and device permissions, you may need to log out and back in.

---

## 🛠️ Troubleshooting

### DS4Linux doesn't launch

Make sure you've completed the installation:

```bash
./build.sh
```

Then try launching it again:

```bash
PYTHONPATH="$PWD/src" build/venv/bin/python -m ds4linux
```

### Python dependency errors

Recreate the build environment:

```bash
./build.sh
```

### Controller not detected

- Check your USB connection or Bluetooth pairing.
- Make sure your controller is supported.
- Check your device permissions and udev rules.
- Try reconnecting the controller.

### Light bar doesn't respond

- Check HIDRAW device permissions.
- Make sure the controller is connected.
- Check that controller lighting is enabled.

### Virtual controller doesn't appear

- Check `/dev/uinput` permissions.
- Make sure the required kernel support is available.
- Check that the selected output mode is not passthrough.

---

## 💻 Development

Contributions, bug reports, suggestions and improvements are welcome!

To work on DS4Linux:

```bash
git clone https://github.com/VieLnight/DS4Linux.git
cd DS4Linux
./build.sh
```

After making changes, run the tests:

```bash
python3 -m compileall -q src/ds4linux
PYTHONPATH=src build/venv/bin/python tests/smoke_test.py
git diff --check
```

---

## 🔮 What to expect in the future?

Well cool stuff I guess? I'm going to add support for other controllers too, like PS5, Nintendo, Steam Controller, etc to the app. I'm also going to make the UI better with time making it easier to use and navigate. also making the app run easier and being more user friendly because more beginners noobs are joining the Linux force that don't want to see the terminal so I have those people in mind. But I do want people to contribute as much as possible since I only use free models of AIs and I can't make much progress.
Its not in my plan to discontinue this project any time soon I will put time for it until its stable enough.

## 📜 License

DS4Linux is free and open-source software licensed under:

**GPL-2.0-or-later**

Lots of thanks to https://github.com/ds4windowsapp/DS4Windows and https://github.com/kozec/sc-controller

Made with ❤️ for Linux users like myself.

**Thanks for trying out DS4Linux. Enjoy gaming and playing games outside of Steam! 🎮**
