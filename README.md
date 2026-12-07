# DS4Linux

Free & Open Source (FOSS)

A Linux controller configuration and emulation utility inspired by DS4Windows.

Features:

    DualShock 4 USB and Bluetooth support.

    Virtual DualShock 4 output.

    Xbox 360, Xbox One and Xbox Series output options.

    Customizable L3/R3 dead zones.

    RGB light bar and brightness.

    Controller profiles.

    Touchpad and rumble support.

Installation
bash

git clone https://github.com/VieLnight/DS4Linux.git
cd DS4Linux
chmod +x build.sh
./build.sh

Running from source
bash

PYTHONPATH=src build/venv/bin/python -m ds4linux

Running the AppImage
bash

chmod +x dist/DS4Linux-x86_64.AppImage
./dist/DS4Linux-x86_64.AppImage

License: GPL-2.0-or-later.

## Build
```sh
./build.sh
