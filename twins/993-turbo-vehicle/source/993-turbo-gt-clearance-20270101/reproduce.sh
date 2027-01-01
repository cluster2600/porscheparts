#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PATH="$PWD/../../.venv-check/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
python evidence.py >evidence.log
python brief.py
python performance.py >performance.log
python awd.py >awd.log
uv run --offline --no-project --with scikit-learn python -B learning.py >learning.log
python powertrain.py >powertrain.log
python twins.py >twins.log
python powertrain.py --combined >>powertrain.log
python check_seats.py >seats.log
python crosscheck.py >secondary.log
python audit_fixed.py >housing.log
python induction_sweep.py >induction.log
python sweep.py >sweep.log
python internal.py >internal.log
uv run --offline --no-project --with usd-core==26.11 python -B verify.py >verification.log
python viewer.py >viewer.log
uv run --offline --no-project --with playwright python -B browser_check.py >ui.log
python review.py >review.log
cat sweep.log internal.log secondary.log housing.log seats.log induction.log verification.log ui.log
python - <<'PY'
from pathlib import Path
from hashlib import file_digest
with open('SHA256SUMS','w') as out:
    for p in sorted(Path('.').iterdir()):
        if p.is_file() and p.name!='SHA256SUMS' and not p.name.startswith('.'):
            with p.open('rb') as f:print(file_digest(f,'sha256').hexdigest(),p,sep='  ',file=out)
PY
shasum -a 256 -c SHA256SUMS >/dev/null
