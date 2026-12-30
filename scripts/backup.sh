#!/usr/bin/env bash
# Saves a copy of the live database to backups/ (git-ignored). Asks for the address, so it
# never lands in your shell history or the process list. The file holds patient data: keep it private.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v mongodump >/dev/null || { echo "mongodump is missing: brew install mongodb-database-tools"; exit 1; }
umask 077
read -rsp "Database address (mongodb+srv://...): " uri; echo
settings=$(mktemp); trap 'rm -f "$settings"' EXIT
printf 'uri: "%s"\n' "$uri" > "$settings"
mkdir -p backups
file="backups/carelingo-$(date +%Y%m%d-%H%M%S).gz"
mongodump --config "$settings" --db carelingo --archive="$file" --gzip
echo "Saved $file"
