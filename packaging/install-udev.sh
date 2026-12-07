#!/bin/sh
set -eu
[ "$(id -u)" -eq 0 ] || { echo "run as root"; exit 1; }
install -m644 60-ds4linux.rules /etc/udev/rules.d/60-ds4linux.rules
install -m644 modules-load.conf /etc/modules-load.d/ds4linux.conf
modprobe uinput || true
udevadm control --reload-rules
udevadm trigger
echo "udev rules installed. Replug the controller."
