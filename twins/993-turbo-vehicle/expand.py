"""Expand the shared source files in a clean checkout without touching existing studies."""
import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source"


def expand(work):
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "."], cwd=SOURCE)
    files = {Path(p): SOURCE / p for p in tracked.decode().split("\0") if p}
    stages = {path.parts[0] for path in files}
    if not stages or any(not name.startswith("993-turbo-") for name in stages):
        raise ValueError("Expected tracked 993 Turbo source folders")
    for name, groups in json.loads((HERE / "copies.json").read_text()).items():
        for owner, names in groups.items():
            for relative in names:
                src = Path(owner) / relative
                dst = Path(name) / relative
                if (name not in stages or owner not in stages or dst.is_absolute()
                        or ".." in dst.parts or dst in files or src not in files):
                    raise ValueError(f"Invalid shared file mapping for {dst}")
                files[dst] = files[src]
    for path in set(files.values()):
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(SOURCE):
            raise ValueError(f"Missing or redirected source file {path}")
    for stage in stages:
        if (work / stage).exists() or (work / stage).is_symlink():
            raise FileExistsError(f"Use a clean checkout. Preserving {work / stage}")
    work.mkdir(mode=0o700, exist_ok=True)
    for stage in sorted(stages):
        (work / stage).mkdir(mode=0o700)
    for path, src in files.items():
        dest = work / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dest)
    return len(stages), len(files)


if __name__ == "__main__":
    count, paths = expand(HERE.parents[1] / "work")
    print(f"Expanded {paths} source and documentation files in {count} stages under work/")
