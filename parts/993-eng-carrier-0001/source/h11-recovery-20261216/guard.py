"""Run one carrier stage with a time limit, sampled process-group memory and disk reserve."""

import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import time

import psutil

tag, seconds, gb, *args = sys.argv[1:]
log = pathlib.Path(tag)
peak = 0
start = time.monotonic()
with pathlib.Path(tag + ".log").open("x") as file:
    p = subprocess.Popen(
        args, start_new_session=True, stdout=file, stderr=subprocess.STDOUT
    )
    process = psutil.Process(p.pid)
    reason = None
    try:
        while p.poll() is None:
            try:
                rss = sum(
                    q.memory_info().rss
                    for q in [process] + process.children(recursive=True)
                    if q.is_running()
                )
                peak = max(peak, rss)
                if (
                    rss > float(gb) * 2**30
                    or time.monotonic() - start > float(seconds)
                    or shutil.disk_usage(log.parent).free < 8 * 2**30
                    or psutil.virtual_memory().available < 3 * 2**30
                ):
                    reason = "resource cap"
                    break
            except psutil.NoSuchProcess:
                pass
            time.sleep(0.4)
    finally:
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
        code = p.wait()
        result = dict(
            returncode=code,
            reason=reason,
            seconds=time.monotonic() - start,
            sampled_peak_rss=peak,
            limit_gib=float(gb),
            limit_seconds=int(seconds),
        )
        print(result)
        with pathlib.Path(tag + ".json").open("x") as result_file:
            json.dump(result, result_file, indent=2)
        sys.exit(code or int(bool(reason)))
