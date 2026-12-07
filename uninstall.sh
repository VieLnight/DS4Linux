#!/usr/bin/env bash
# Remove everything ./build.sh and the udev step put on this machine.
#   ./uninstall.sh              keep ~/.config/ds4linux
#   ./uninstall.sh --purge      also delete profiles and config
set -euo pipefail

PURGE=0
[ "${1:-}" = "--purge" ] && PURGE=1

RULES=/etc/udev/rules.d/60-ds4linux.rules
MODLOAD=/etc/modules-load.d/ds4linux.conf
CFG="${XDG_CONFIG_HOME:-$HOME/.config}/ds4linux"

say() { printf '\033[1;34m::\033[0m %s\n' "$*"; }

cd "$(dirname "$(readlink -f "$0")")"

# ---- udev rules ----------------------------------------------------------
if [ -e "$RULES" ] || [ -e "$MODLOAD" ]; then
  if [ "$(id -u)" -eq 0 ]; then
    SUDO=""
  elif command -v sudo >/dev/null; then
    SUDO="sudo"
  else
    SUDO=""
  fi
  if [ -n "$SUDO" ] || [ "$(id -u)" -eq 0 ]; then
    say "removing udev rules"
    $SUDO rm -f "$RULES" "$MODLOAD"
    $SUDO udevadm control --reload-rules || true
    $SUDO udevadm trigger || true
  else
    say "no sudo found — remove manually:"
    echo "    rm -f $RULES $MODLOAD"
    echo "    udevadm control --reload-rules && udevadm trigger"
  fi
else
  say "no udev rules installed, skipping"
fi

# ---- build artefacts -----------------------------------------------------
say "removing build/ and dist/"
rm -rf build dist

# ---- desktop entry, if you copied one yourself ---------------------------
if [ -e "$HOME/.local/share/applications/ds4linux.desktop" ]; then
  say "removing local desktop entry"
  rm -f "$HOME/.local/share/applications/ds4linux.desktop"
  update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
fi

# ---- config --------------------------------------------------------------
if [ "$PURGE" -eq 1 ]; then
  say "purging $CFG"
  rm -rf "$CFG"
else
  say "keeping profiles in $CFG (use --purge to delete)"
fi

say "done"
echo
echo "Notes:"
echo "  - uinput is still loaded; other things (Steam, etc.) may use it."
echo "    Unload it yourself only if you want to: sudo modprobe -r uinput"
echo "  - Any virtual pads the app created disappear on their own when the"
echo "    controller is unplugged or the session restarts."
echo "  - Nothing was ever pip-installed into system Python; the venv lived"
echo "    inside build/ and is already gone."
