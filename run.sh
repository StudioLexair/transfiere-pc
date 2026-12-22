#!/usr/bin/env bash
cd "$(dirname "$0")"
echo "Arrancando TransfierePC (servidor + túnel directo)..."
exec python3 lanzar.py "$@"
