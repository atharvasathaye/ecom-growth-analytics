#!/usr/bin/env bash
set -e

echo "======================================="
echo "E-Commerce Analytics — Unix Setup"
echo "======================================="

echo
echo "[1/5] Creating virtual environment..."
python3 -m venv .venv
source .venv/bin/activate

echo
echo "[2/5] Upgrading pip..."
pip install --upgrade pip

echo
echo "[3/5] Installing Python dependencies..."
pip install -r requirements.txt

echo
echo "[4/5] Setting up dbt profiles..."
mkdir -p ~/.dbt
if [ ! -f ~/.dbt/profiles.yml ]; then
    cp dbt/profiles.yml.example ~/.dbt/profiles.yml
    echo "Copied profiles.yml to ~/.dbt/profiles.yml"
else
    echo "profiles.yml already exists — skipping."
fi

echo
echo "[5/5] Installing dbt packages..."
cd dbt && dbt deps && cd ..

echo
echo "======================================="
echo "Setup complete!"
echo "======================================="
echo
echo "Next steps:"
echo "  1. source .venv/bin/activate"
echo "  2. cd dbt && dbt run"
echo "  3. cd dbt && dbt test"
echo "  4. jupyter lab"
