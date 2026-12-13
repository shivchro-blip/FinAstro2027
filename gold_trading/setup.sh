#!/usr/bin/env bash
# Installs the Aurum trading engine (github.com/zero-was-here/tradingbot, MIT) at the commit in
# gold_trading/AURUM_COMMIT, in its own environment build/gold_trading/venv (git-ignored).
# FinAstro's own Python is not touched. Run from the repository root:  bash gold_trading/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
COMMIT=$(tr -d '[:space:]' < gold_trading/AURUM_COMMIT)
python3 -m venv build/gold_trading/venv
build/gold_trading/venv/bin/pip install -q --upgrade pip
build/gold_trading/venv/bin/pip install -q "aurum @ git+https://github.com/zero-was-here/tradingbot@${COMMIT}"
build/gold_trading/venv/bin/python -c "import aurum, sys; print('Aurum', aurum.__version__ if hasattr(aurum, '__version__') else '', 'ready at', sys.prefix)"
