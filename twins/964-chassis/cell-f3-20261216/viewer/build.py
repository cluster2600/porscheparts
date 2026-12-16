"""Bundle the F3 display buffers and a pinned, locally supplied three.js archive."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import tarfile

HERE = Path(__file__).resolve().parent
ARCHIVE = "ad66d724565ee29a2467277fa84daa5ed0211d6b8d446e9ef29f6bae0cd14144"


def bundle(buffers, archive, output):
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("Expected three 0.180.0")
    data = json.loads(buffers.read_bytes())
    proof = json.loads((HERE.parent / "stage.json").read_bytes())
    if (sha256((HERE.parent / "F3.usdc").read_bytes()).hexdigest() != proof["sha256"]
            or data["stage"] != proof["sha256"]
            or {k: len(v) for k, v in data["scenes"].items()} != proof["visible_meshes"]
            or set(data["meshes"]) != set().union(*data["scenes"].values())
            or any(len(m["indices"]) % 3 or len(m["travel"]) != 3 for m in data["meshes"].values())):
        raise ValueError("Unexpected stage or display buffers")
    with tarfile.open(archive, "r:gz") as package:
        def read(name):
            return package.extractfile("package/" + name).read().decode()

        def module(name):
            src = read(name).replace('from"./three.core.min.js"', 'from"three-core"')
            return "data:text/javascript;base64," + base64.b64encode(src.encode()).decode()

        refs = {"imports": {"three-core": module("build/three.core.min.js"),
                            "three": module("build/three.module.min.js"),
                            "orbit": module("examples/jsm/controls/OrbitControls.js")}}
        licence = "<!-- three.js r180\n" + read("LICENSE") + "-->"
    html = (HERE / "template.html").read_text().replace("<!--LICENSE-->", licence)
    html = html.replace("IMPORTMAP", json.dumps(refs))
    geometry = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    html = html.replace("GEOMETRY", geometry).replace("VIEWER_JS", (HERE / "scene.js").read_text())
    with output.open("x") as f:
        f.write(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("buffers", "archive", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    bundle(args.buffers, args.archive, args.output)
