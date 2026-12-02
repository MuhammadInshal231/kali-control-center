#!/usr/bin/env bash
# Kali Linux Control Center - Application Launcher
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
export PYTHONPATH="$DIR:$PYTHONPATH"
exec python3 "$DIR/app.py" "$@"

