"""Extract native C3D4 stresses after checking both complete H10 DAT identities."""
import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import time

for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import numpy as np

N = 20083501
PIN = '9ad14fa903c40739a5217e2d853086c1381318ccb37d22da78b149471afa7d4b'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def extract(path, out, receipt):
    raw = hashlib.sha256()
    size = 0
    check(path.stat().st_size == receipt['encoded_bytes'] and sha(path) == receipt['encoded_sha256'],
          'Unexpected archive')
    with lzma.open(path, 'rb') as f, out.open('xb') as g:
        def read(k):
            nonlocal size
            data = f.read(k)
            size += len(data)
            raw.update(data)
            return data

        intro = b' stresses (elem, integ.pnt.,sxx,syy,szz,sxy,sxz,syz) for set BODY'
        before = 89*(5039930+14064)
        while before:
            n = min(4194304, before)
            check(len(read(n)) == n, 'Truncated before stresses')
            before -= n
        header = read(2048)
        start = header.index(b'\n\n', header.index(intro)) + 2
        head = header[start:]
        width = head.index(b'\n') + 1
        print('native row width', width, flush=True)
        check(width == 171, 'Stress record changed')
        np.lib.format.write_array_header_1_0(g, dict(descr='<f8', fortran_order=False, shape=(N,6)))
        for lo in range(0, N, 32768):
            hi = min(N, lo+32768)
            count = hi-lo
            block = head + read(width*count - len(head))
            head = b''
            check(block[width-1::width] == b'\n'*count, 'Stress row offsets')
            nums = np.fromstring(block, sep=' ', dtype='<f8').reshape(count,8)
            check(np.array_equal(nums[:,0], np.arange(lo+1, hi+1)) and np.all(nums[:,1] == 1),
                  'Missing or out-of-order element')
            check(np.isfinite(nums).all(), 'Nonfinite stresses')
            g.write(nums[:,2:].tobytes())
            if lo % (100*32768) == 0:
                print('Stress records', hi, flush=True)
        while read(4194304):
            pass
    check(size == receipt['raw_bytes'] and raw.hexdigest() == receipt['raw_sha256'], 'Wrong decoded DAT')
    return dict(cells=N, stress_npy_sha256=sha(out), native_sha256=raw.hexdigest(),
                encoded_sha256=receipt['encoded_sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    archive = Path('docs/reports/carrier-h10-native-results-20261107/results.json')
    check(sha(archive) == PIN, 'Changed public release')
    rows = json.loads(archive.read_text())['cases']
    args.output.mkdir(mode=0o700)
    records = {}
    for name, index in (('gravity','048'), ('combined','049')):
        source = args.data / f'scientific-{name}-{index}/current-{name}.dat.xz'
        records[name] = extract(source, args.output / f'stress-{name}.npy', rows[name]['recovery'])
        print(records[name], flush=True)
    with (args.output / 'extraction.json').open('x') as f:
        json.dump(dict(cases=records, script_sha256=sha(Path(__file__)), public_receipt_sha256=PIN,
                       elapsed_seconds=time.monotonic()-start), f, indent=2)
        f.write('\n')
