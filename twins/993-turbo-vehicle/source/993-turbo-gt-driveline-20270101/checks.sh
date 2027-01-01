#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
export PATH="$PWD/../../.venv-check/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
P=../993-turbo-gt-clearance-20270101
python powertrain.py --combined >powertrain.log
python check_seats.py >seats.log
python "$P"/crosscheck.py >secondary.log
python "$P"/audit_fixed.py >housing.log
python "$P"/induction_sweep.py >induction.log
python "$P"/sweep.py >sweep.log
python "$P"/internal.py >internal.log
cat powertrain.log seats.log secondary.log housing.log induction.log sweep.log internal.log
