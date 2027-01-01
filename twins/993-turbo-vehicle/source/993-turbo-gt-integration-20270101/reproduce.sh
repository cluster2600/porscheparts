#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PATH="$PWD/../../.venv-check/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
(cd ../993-turbo-gt-driveline-20270101 && shasum -a 256 -c SHA256SUMS >/dev/null)
python engine.py
python shell.py
python drive_replay.py
sh compose.sh
python engine_fit.py >engine_fit.log
python mass.py
python flat_charge.py >flat_charge.log
python flat_alternator.py >flat_alternator.log
python flat_check.py >flat_check.log
python tie_search.py >tie_search.log
python rear_check.py >rear_check.log
python cooling_check.py >cooling_check.log
python viewer.py >viewer.log
uv run --offline --no-project --with playwright python -B browser_check.py >ui.log
python review.py
sh checksum.sh
