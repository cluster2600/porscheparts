#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PATH="$PWD/../../.venv-check/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
python electrical.py >electrical.log
python assemble.py >assembly.log
uv run --offline --no-project --with usd-core==26.11 python -B verify.py >verification.log
python powertrain.py --combined >powertrain.log
python audit.py >contacts.log
python placement.py >placement.log
python feed.py >feed.log
sh rerun.sh
cat assembly.log verification.log contacts.log
