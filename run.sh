#!/bin/sh
# Run from any working directory, including folders containing spaces.
set -eu
cd -- "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
    echo 'Нужен Python 3.8 или новее.' >&2
    exit 1
fi
if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
    echo 'Не найден Tkinter. Ubuntu/Debian: sudo apt install python3-tk' >&2
    echo 'Fedora: sudo dnf install python3-tkinter; Arch: sudo pacman -S tk' >&2
    echo 'MOS12 / ROSA: sudo dnf install tkinter3' >&2
    exit 1
fi
exec python3 -m logic_linux "$@"
