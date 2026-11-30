#!/bin/sh
# Seeds the demo store on first start, then serves it. One replica only:
# the store is a single SQLite file with one writer (ADR 0003).
set -eu
if [ ! -f "$PRAXIS_DATA_DIR/praxis.db" ]; then
  praxis init
  praxis demo seed
fi
exec praxis serve --host 0.0.0.0 --port 8000
