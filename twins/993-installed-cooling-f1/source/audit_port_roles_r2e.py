"""Check only port roles and face ranges in a serial R2e v2406 ASCII boundary."""
import argparse
from pathlib import Path
import re


ROLES = dict.fromkeys(("inlet", "left1", "left2", "left3", "right1", "right2", "right3"), "patch")
ROLES["walls"] = "wall"


def check_boundary(text):
    # Accept the writer's fixed field order, without evaluating OpenFOAM directives.
    text = re.sub(r"/\*.*?\*/|//[^\n]*", " ", text, flags=re.S)
    text = " ".join(text.split())
    header = re.fullmatch(
        r'FoamFile \{ *version 2\.0; format ascii; (?:arch "[^"]+"; )?class polyBoundaryMesh; '
        r'(?:location "constant/polyMesh"; )?object boundary; *\} 8 \( *(.*) *\)', text)
    if not header:
        raise ValueError("Expected serial ASCII boundary with eight patches")
    body = header[1]
    seen = set()
    next_face = None
    while body:
        entry = re.match(
            r"(\w+) \{ *type (\w+); (?:inGroups 1\((\w+)\); )?"
            r"nFaces ([1-9]\d*); startFace (\d+); *\} *", body)
        if not entry:
            raise ValueError("Malformed or empty patch")
        name, kind, group, count, start = entry.groups()
        if name in seen or ROLES.get(name) != kind or group not in (None, kind):
            raise ValueError(f"Unexpected or repeated patch: {name} type={kind} group={group}")
        if next_face is not None and int(start) != next_face:
            raise ValueError(f"Non-contiguous face range at {name}")
        seen.add(name)
        next_face = int(start) + int(count)
        body = body[entry.end():]
    if seen != ROLES.keys():
        raise ValueError("Missing wall or port")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boundary", type=Path)
    args = parser.parse_args()
    try:
        check_boundary(args.boundary.read_text(encoding="ascii"))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("R2e boundary roles and ranges passed. Mesh quality and flow remain unverified.")
