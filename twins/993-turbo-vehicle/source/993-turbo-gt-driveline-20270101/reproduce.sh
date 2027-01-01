#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PATH="$PWD/../../.venv-check/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
(cd ../993-turbo-gt-clearance-20270101 && shasum -a 256 -c SHA256SUMS >/dev/null)
python performance.py >performance.log
python awd.py >awd.log
python shafts.py
python coupling.py
python assemble.py >assemble.log
uv run --offline --no-project --with usd-core==26.11 python -B verify.py >verification.log
python clutch_fit.py >fit.log &
fit=$!
sh checks.sh
wait "$fit"
python viewer.py >viewer.log
uv run --offline --no-project --with playwright python -B browser_check.py >ui.log
cat awd.log assemble.log fit.log verification.log
python review.py >review.log
cat review.log
sh checksum.sh
