#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PYTHONDONTWRITEBYTECODE=1
python geometry.py >input-check.log
python selection.py >initial.log
python routes.py >routing.log
python air.py
python wheels.py >tyres.log
python spare.py >spare.log
python performance.py >performance.log
python twin.py
python review.py
uv run --offline --no-project --with usd-core==26.11 python -B verify.py >verification.log
uv run --offline --no-project --with playwright python -B browser_check.py >ui.log
uv run --offline --no-project --python 3.11 --with bpy==4.5.3 python -B render.py >render.log 2>&1
cat verification.log ui.log spare.log
