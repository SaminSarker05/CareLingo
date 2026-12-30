#!/usr/bin/env bash
# One-time setup: Python and Node packages, plus backend/.env with a random secret.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v mongod >/dev/null || { echo "MongoDB is missing: brew tap mongodb/brew && brew install mongodb-community"; exit 1; }
if command -v uv >/dev/null; then
  [ -d backend/.venv ] || uv venv --python 3.12 backend/.venv
  uv pip install --python backend/.venv/bin/python -r backend/requirements-dev.txt
else
  [ -d backend/.venv ] || python3 -m venv backend/.venv
  backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt
fi
npm install
npm --prefix frontend install
if [ ! -f backend/.env ]; then
  secret=$(openssl rand -hex 32)
  sed "s/^SECRET_KEY=.*/SECRET_KEY=$secret/" backend/.env.example > backend/.env
  chmod 600 backend/.env
fi
echo "Ready. Run: npm run dev"
