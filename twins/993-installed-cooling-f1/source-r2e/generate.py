"""Build the local-corner variant using the frozen R2d launcher and project."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "source-r2d"
STUDY = HERE.parent / "study-r2e.json"


def pinned(name, expected):
    data = (BASE / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"R2d input changed: {name}")
    return data.decode()


def program():
    source = pinned("Program.cs", "40667099267608948dd33fd61f6c880ea35d756e0b72e330de5b2bc907c1991e")
    # Only the shared-plane/side mean changes. Keep the cylinder union and cones untouched.
    local = """float peak = P("local_corner_blend_mm");
        if (peak != 18 || c != 12 || cl != 12 || ar != 70 || zf != 180 || voxel != 1.5f)
            throw new ArgumentException("Unexpected R2e study parameters");
        float centreX = MathF.Sqrt(70f * 70f - 45f * 45f);
        float LocalMean(Vector3 p, float box, float side)
        {
            float d = new Vector3(MathF.Abs(p.X) - centreX, p.Y - ay, p.Z - 225f).Length();
            float u = p.Y - ay;
            if (d >= 36f) return SideMean(u, box, side, c, cl);
            float wide = SideMean(u, box, side, peak, peak);
            if (d <= 12f) return wide;
            float original = SideMean(u, box, side, c, cl);
            float t = (36f - d) / 24f;
            return original + (wide - original) * (t * t * (3f - 2f * t));
        }
        """
    source = source.replace("float DeliveryR2c(Vector3 p)", local + "float DeliveryR2c(Vector3 p)")
    source = source.replace("cl > 0 ? SideMean(p.Y-ay,box,side,c,cl) : PlaneMean(p.Y-ay,box,side,c)",
                            "LocalMean(p,box,side)")
    source = source.replace('geometry_revision=cl > 0 ? "R2d"', 'local_corner_blend_mm=peak,geometry_revision=cl > 0 ? "R2e"')
    return source.replace("DeliveryR2d", "DeliveryR2e")


def main(picogk, native, build, output):
    if hashlib.sha256(STUDY.read_bytes()).hexdigest() != "b94ed9e63a2a986c34a1acded64fc514b219f76950bd1bc8883f3bcc24e37523":
        raise ValueError("Use the frozen R2e study")
    project = pinned("DeliveryR2d.csproj", "4547cc4b8d2314f47e00ec93739b4f16ccb2f25e72d51acb3f13f6955bd791ae")
    launcher = pinned("generate.py", "a009ccc84d525a8d35fc0deba5bcf090b2ce40b006096c55a7c1c96e05fd3516")
    # Build beside the original project so its relative includes and PicoGK lock still apply.
    with tempfile.TemporaryDirectory(dir=HERE.parent) as stage:
        folder = Path(stage)
        source = program().encode()
        (folder / "Program.cs").write_bytes(source)
        (folder / "DeliveryR2e.csproj").write_text(project.replace("DeliveryR2d", "DeliveryR2e"))
        (folder / "generate.py").write_text(launcher.replace("DeliveryR2d", "DeliveryR2e"))
        subprocess.run([sys.executable, folder / "generate.py", "--picogk", picogk, "--native", native,
                        "--study", STUDY, "--bin", build, "--output", output], check=True)
        path = Path(output) / "runtime-receipt.json"
        data = json.loads(path.read_text())
        hashes = data["source_hashes"]
        root = HERE.parents[2]
        data["generated_sources"] = {}
        for name in ("Program.cs", "DeliveryR2e.csproj"):
            digest = hashes.pop(str((folder / name).relative_to(root)))
            data["generated_sources"][name] = digest
            (Path(build) / name).write_bytes((folder / name).read_bytes())
        data["program_sha256"] = hashlib.sha256(source).hexdigest()
        hashes[str(Path(__file__).resolve().relative_to(root))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit("usage: generate.py PicoGK.dll native-library-directory new-build-dir new-output-dir")
    main(*sys.argv[1:])
