#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PYTHONDONTWRITEBYTECODE=1
python drive.py >drive.log
python defrost.py >winter.log
python clearance.py >clearance.log
python operate.py >operate.log
python targets.py
python winter.py >cold.log
python glass.py >glass.log
python integrate.py
python -c "from ports import readback; readback()" >ports.log
uv run --offline --no-project --with usd-core==26.11 python -B verify.py >verification.log
uv run --offline --no-project --python 3.11 --with bpy==4.5.3 python -B render.py >render.log 2>&1
python review.py
uv run --offline --no-project --with playwright python -B browser_check.py >ui.log
cat winter.log cold.log glass.log ports.log verification.log ui.log
python - <<'PY'
from pathlib import Path
from hashlib import file_digest
with open('SHA256SUMS','w') as out:
    for p in sorted(Path('.').iterdir()):
        if p.is_file() and p.name!='SHA256SUMS' and not p.name.startswith('.'):
            with p.open('rb') as f:print(file_digest(f,'sha256').hexdigest(),p,sep='  ',file=out)
PY
shasum -a 256 -c SHA256SUMS >/dev/null
