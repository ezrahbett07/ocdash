#!/bin/bash
set -e

OCDASH_DIR="$(cd "$(dirname "$0")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
SCRIPT="${OCDASH_DIR}/ocdash.py"
LINK="${BIN_DIR}/ocdash"

echo "==> ocdash installer"
echo ""

# --- Check opencode ---
if ! command -v opencode &>/dev/null; then
    echo "Error: opencode not found in PATH."
    echo "Install it first from https://opencode.ai"
    exit 1
fi
echo "[OK] opencode found: $(command -v opencode)"

# --- Check Python ---
PYTHON=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
        VER=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null)
        if [ "$("$cmd" -c "import sys; print(sys.version_info.major)" 2>/dev/null)" = "3" ]; then
            PYTHON="$cmd"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Error: Python 3 not found. Install it first."
    exit 1
fi
echo "[OK] Python found: $PYTHON $VER"

# --- Check / install tkinter ---
if ! $PYTHON -c "import tkinter" 2>/dev/null; then
    echo "[..] tkinter not found — attempting to install..."

    if [ -f /etc/debian_version ]; then
        PKG="python3-tk"
        CMD="sudo apt install -y $PKG"
    elif [ -f /etc/redhat-release ]; then
        PKG="python3-tkinter"
        CMD="sudo dnf install -y $PKG"
    elif [ -f /etc/arch-release ] || [ -f /etc/manjaro-release ]; then
        PKG="tk"
        CMD="sudo pacman -S --noconfirm $PKG"
    elif [ -f /etc/SuSE-release ] || [ -f /etc/opensuse-release ]; then
        PKG="python3-tk"
        CMD="sudo zypper install -y $PKG"
    else
        echo "Warning: Could not detect distro. Install tkinter manually:"
        echo "  Debian/Ubuntu: sudo apt install python3-tk"
        echo "  Fedora:        sudo dnf install python3-tkinter"
        echo "  Arch:          sudo pacman -S tk"
        exit 1
    fi

    echo "  Running: $CMD"
    if ! $CMD; then
        echo "Error: Failed to install tkinter. Install it manually."
        exit 1
    fi

    if ! $PYTHON -c "import tkinter" 2>/dev/null; then
        echo "Error: tkinter still not available after install."
        exit 1
    fi
    echo "[OK] tkinter installed"
else
    echo "[OK] tkinter available"
fi

# --- Install ocdash ---
mkdir -p "$BIN_DIR"
chmod +x "$SCRIPT"
ln -sf "$SCRIPT" "$LINK"

echo ""
echo "==> Installation complete!"
echo "    Run:  ocdash"
echo "    Help: ocdash --help"
echo "    Path: $LINK"
