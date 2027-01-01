#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PATH="$PWD/../../.venv-check/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
python engine_check.py GTSleeper.usdc >engine_check.log
python engine_check.py GTAlternative.usdc >>engine_check.log
python drive_contacts.py >drive_contacts.log
python check_seats.py >seats.log
P=../993-turbo-gt-clearance-20270101
python "$P/sweep.py" >sweep.log
python "$P/internal.py" >internal.log
python "$P/induction_sweep.py" >induction.log
cat engine_check.log drive_contacts.log sweep.log internal.log induction.log seats.log
