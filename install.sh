#!/usr/bin/env sh
set -eu

RESET="$(printf '\033[0m')"
TITLE="$(printf '\033[1;38;5;51m')"
BORDER="$(printf '\033[1;38;5;45m')"
PROMPT="$(printf '\033[1;38;5;220m')"
SUCCESS="$(printf '\033[1;32m')"
ERROR="$(printf '\033[1;31m')"
BYLINE="$(printf '\033[1;38;5;214m')"

paint() {
  printf '%s%s%s\n' "$1" "$2" "$RESET"
}

banner() {
  printf '\033[2J\033[H'
  paint "$BORDER" '+------------------------------------------------------------+'
  paint "$BORDER" '|                  TG-WS VPS INSTALLER                       |'
  paint "$BORDER" '+------------------------------------------------------------+'
  paint "$TITLE" ' _____ ____      __        ______    __     ______  ____  '
  paint "$TITLE" '|_   _/ ___|     \ \      / / ___|   \ \   / /  _ \/ ___| '
  paint "$TITLE" '  | || |  _ _____ \ \ /\ / /\___ \____\ \ / /| |_) \___ \ '
  paint "$TITLE" '  | || |_| |_____ |\ V  V /  ___) |____\ V / |  __/ ___) |'
  paint "$TITLE" '  |_| \____|       \_/\_/  |____/      \_/  |_|   |____/ '
  paint "$BYLINE" '                         by soslaxx'
  paint "$BORDER" '+------------------------------------------------------------+'
  printf '\n'
}

fail() {
  paint "$ERROR" "Error: $1"
  exit 1
}

step() {
  paint "$PROMPT" "==> $1"
}

banner

if [ "$(id -u)" -ne 0 ]; then
  fail 'run as root: sudo ./install.sh'
fi

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

step 'Checking Python'
if ! command -v python3 >/dev/null 2>&1; then
  step 'Installing Python through apt'
  apt-get update
  apt-get install -y python3
fi

step 'Starting Python installer'
python3 "$SCRIPT_DIR/install.py"

paint "$SUCCESS" 'Done. Open the control panel with: sudo tgws'
