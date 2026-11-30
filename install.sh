#!/usr/bin/env bash
set -euo pipefail

echo "==> Installing Pavilion..."

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

if command -v pacman >/dev/null 2>&1; then
    echo "==> Detected Arch/CachyOS (pacman)."
    PKG_URL=$(python3 -c "
import json, urllib.request
try:
    data = json.load(urllib.request.urlopen('https://api.github.com/repos/soybi/pavilion/releases/latest'))
    print(next((a['browser_download_url'] for a in data.get('assets', []) if a['name'].endswith('.pkg.tar.zst')), ''))
except Exception:
    print('')
")
    if [ -n "$PKG_URL" ]; then
        echo "==> Installing prebuilt release package..."
        curl -fsSL "$PKG_URL" -o "$TMP_DIR/pavilion.pkg.tar.zst"
        sudo pacman -U --needed "$TMP_DIR/pavilion.pkg.tar.zst"
    else
        echo "==> No prebuilt release found yet; building from source via PKGBUILD..."
        curl -fsSL "https://github.com/soybi/pavilion/archive/refs/heads/main.tar.gz" | tar -xz -C "$TMP_DIR"
        cd "$TMP_DIR/pavilion-main/packaging/arch"
        makepkg -si --noconfirm
    fi
    echo "==> Pavilion installed successfully! Launch it from your menu or run: pavilion"
    exit 0
fi

if command -v apt-get >/dev/null 2>&1; then
    echo "==> Detected Debian/Ubuntu/Mint (apt). Installing GTK3 & XFCE dependencies..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-pip python3-setuptools python3-wheel python3-gi gir1.2-gtk-3.0 xfconf
elif command -v dnf >/dev/null 2>&1; then
    echo "==> Detected Fedora (dnf). Installing GTK3 & XFCE dependencies..."
    sudo dnf install -y python3 python3-pip python3-setuptools python3-wheel python3-gobject gtk3 xfconf
else
    echo "Warning: Unknown package manager. Ensure python3, PyGObject, GTK3, and xfconf are installed."
fi

echo "==> Downloading Pavilion..."
curl -fsSL "https://github.com/soybi/pavilion/archive/refs/heads/main.tar.gz" | tar -xz -C "$TMP_DIR"
cd "$TMP_DIR/pavilion-main"

python3 -m pip install --user --no-deps --no-build-isolation --ignore-installed --break-system-packages .
mkdir -p "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/scalable/apps"
install -Dm644 data/io.github.soybi.pavilion.desktop "$HOME/.local/share/applications/io.github.soybi.pavilion.desktop"
sed -i "s|^Exec=pavilion|Exec=$HOME/.local/bin/pavilion|" "$HOME/.local/share/applications/io.github.soybi.pavilion.desktop"
install -Dm644 data/io.github.soybi.pavilion.svg "$HOME/.local/share/icons/hicolor/scalable/apps/io.github.soybi.pavilion.svg"
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
        if [ -f "$rc" ] && ! grep -Fq "\$HOME/.local/bin" "$rc" && ! grep -Fq "$HOME/.local/bin" "$rc"; then
            printf '
export PATH="$HOME/.local/bin:$PATH"
' >> "$rc"
fi
done
if [ -f "$HOME/.config/fish/config.fish" ] && ! grep -Fq ".local/bin" "$HOME/.config/fish/config.fish"; then
printf '
fish_add_path "$HOME/.local/bin"
' >> "$HOME/.config/fish/config.fish"
fi
echo "==> Pavilion installed! Added ~/.local/bin to your shell config. Run: ~/.local/bin/pavilion (or open a new terminal and run: pavilion)"
else
echo "==> Pavilion installed successfully! Launch it from your menu or run: pavilion"
fi
