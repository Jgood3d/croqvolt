#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=========================================="
echo " Build Croq'Volt (Linux)"
echo "=========================================="

if ! command -v python3 >/dev/null 2>&1; then
    echo "[ERREUR] python3 introuvable. Installez Python 3.10+ (ex: sudo apt install python3 python3-venv python3-pip)"
    exit 1
fi

if [ ! -d venv ]; then
    echo "[1/4] Création de l'environnement virtuel..."
    python3 -m venv venv
fi

echo "[2/4] Activation de l'environnement virtuel..."
# shellcheck source=/dev/null
source venv/bin/activate

echo "[3/4] Installation des dépendances..."
python -m pip install --upgrade pip
pip install -r requirements-dev.txt

echo "[4/4] Compilation avec PyInstaller..."
pyinstaller --noconfirm --clean CroqVolt.spec

echo
echo "=========================================="
echo " Build terminé avec succès"
echo " Exécutable : dist/CroqVolt/CroqVolt"
echo " Lancement  : ./dist/CroqVolt/CroqVolt"
echo "=========================================="
