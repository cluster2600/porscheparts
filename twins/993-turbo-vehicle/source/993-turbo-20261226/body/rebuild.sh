#!/bin/sh
# Run inside a disposable copy. This overwrites derived review files and leaves gpu993 untouched.
set -eu
umask 077
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
(cd ../gpu993 && shasum -a 256 -c SHA256SUMS >/dev/null)
for job in road/compare.py road/energy.py road/shift.py reconstruct.py surface.py sections.py projection.py assemble.py check.py
do
    uv run --offline --no-project --with numpy --with scipy --with pillow --with trimesh --with usd-core --with scikit-image --with ezdxf python -B "$job"
done
usdchecker 993-Turbo.usdc
(cd ../gpu993 && shasum -a 256 -c SHA256SUMS >/dev/null)
