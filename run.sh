#!/usr/bin/env bash
# Starts the currency converter.
# Creates the virtual environment and installs dependencies on first run.

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"

find_python() {
    # Prefer the Homebrew Python (modern Tk) over the outdated system Python on macOS.
    if command -v brew >/dev/null 2>&1; then
        local brew_python
        for brew_python in "$(brew --prefix)"/bin/python3.{13,12,11,10}; do
            if [ -x "$brew_python" ]; then
                echo "$brew_python"
                return
            fi
        done
    fi
    command -v python3
}

cd "$PROJECT_DIR"

if [ ! -f "$VENV_DIR/bin/activate" ]; then
    echo "Creating virtual environment..."
    rm -rf "$VENV_DIR"  # Remove an empty or broken leftover folder, if any.
    "$(find_python)" -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

if ! python -c "import tkinter" >/dev/null 2>&1; then
    echo "Error: tkinter is not available. On macOS run: brew install python-tk" >&2
    exit 1
fi

pip install --quiet --disable-pip-version-check -r requirements.txt

exec python -m currency_converter