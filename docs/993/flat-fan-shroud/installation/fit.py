"""Private obstruction check for the 300 mm flat-fan concepts."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
COOL = ROOT / "twins/993-installed-cooling-f1"
PET = "993-ca-turbo-intake-manifold-pet-0001"


def read(p):
    return json.loads(p.read_text())


def verify(p, sha):
    if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
        raise ValueError(f"Changed input: {p.name}")


def intersections(file, groups):
    """Two independent point-in-mesh tests on the original, checked 1 mm shroud."""
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(file))
    reader.Update()
    surface = reader.GetOutput()
    distance = vtk.vtkImplicitPolyDataDistance()
    distance.SetInput(surface)
    result = {}
    for name, xyz in groups.items():
        pts = vtk.vtkPoints()
        pts.SetData(numpy_to_vtk(np.ascontiguousarray(xyz), deep=True))
        cloud = vtk.vtkPolyData()
        cloud.SetPoints(pts)
        inside = vtk.vtkSelectEnclosedPoints()
        inside.SetCheckSurface(True)
        inside.SetTolerance(1e-7)
        inside.SetInputData(cloud)
        inside.SetSurfaceData(surface)
        inside.Update()
        hits = [i for i in range(len(xyz)) if inside.IsInside(i) and distance.EvaluateFunction(xyz[i]) < -1.]
        result[name] = dict(samples=len(xyz), deeper_than_1mm=len(hits))
    return result


def drive_parts(folder):
    case = read(folder/"input/inputs.json")
    assert not case["calibrated"] and not case["manufacturing_authorized"]
    f = folder/"input/drive.npz"
    verify(f, case["drive_frame_sha256"])
    scan = np.load(f, allow_pickle=False)
    v = scan["v"]
    # Provisional yaw based on the acquired far end. This is not a fitted shaft datum.
    distal = v[np.linalg.norm(v[:, :2], axis=1) > 320]
    yaw = -np.pi/2 - np.arctan2(*distal.mean(axis=0)[:2][::-1])
    turn = trimesh.transformations.rotation_matrix(yaw, [0, 0, 1])
    drive = trimesh.Trimesh(v, scan["f"], process=False).apply_transform(turn)
    receipt = read(folder/"checks/checks.json")
    verify(folder/"corrected/assembly.json", receipt["assembly_sha256"])
    assert not receipt["physical_fit"] and not receipt["manufacturing_authorized"]
    parts = {}
    assembly = read(folder/"corrected/assembly.json")
    verify(folder/"input/inputs.json", assembly["trace"]["case"])
    for name, record in assembly["parts"].items():
        if name == "Wheel":
            continue
        path = folder/"corrected"/(name+".stl")
        verify(path, record["sha256"])
        assert record["mesh_pass"]
        parts[name] = trimesh.load_mesh(path).apply_transform(turn)
    assert len(parts)==42
    return drive, parts, float(np.degrees(yaw)), float(-np.mean(distal[:,2]))


def run(components, shrouds, out):
    out.mkdir(mode=0o700, exist_ok=False)
    checks = read(HERE.parent/"checks.json")
    contract = read(COOL/"interface-contract.json")
    assert not contract["functional_acceptance"]
    pet = ROOT/"parts"/PET
    intake = pet/"derived"/(PET+"-picogk.stl")
    verify(intake, read(intake.with_suffix(".json"))["published_sha256"])
    param = read(pet/"source/picogk.json")["parameters"]
    dx = 292 - param["bank_port_y_mm"]["value"]
    dy = 120 - param["cylinder_pitch_mm"]["value"]
    radius = param["runner_bore_mm"]["value"]/2 + param["wall_mm"]["value"]
    drum = read(HERE.parent.parent/"flat-fan-study/results.json")["300"]["model"]["hub"] - 3
    manifold = trimesh.load_mesh(intake)
    assert manifold.is_volume
    manifold.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,0,1]))
    # The nominal cooling port and intake flange planes are assumed coincident.
    g = read(COOL/"study-r2d.json")["geometry"]
    review = read(COOL/"derived/geometry-review.json")
    assert review["measured_fit"] is False
    envelopes = {}
    for side in (-1,1):
        for y in g["outlet_y_mm"]:
            key = f"native/engine-envelope-{side}-{y}.stl.gz"
            p = COOL/"derived"/key
            verify(p, review["output_hashes"][key])
            m = trimesh.load_mesh(io.BytesIO(gzip.decompress(p.read_bytes())), file_type="stl")
            assert m.is_volume
            envelopes[f"Bank{side}_{y}"] = m.apply_translation([0,-120,-g["outlet_z_mm"]])
    assert len(envelopes)==6
    drive, parts, yaw, offset = drive_parts(components)
    radial = max(float(np.linalg.norm(p.vertices[:,:2],axis=1).max()) for p in parts.values())
    report = dict(status="rejected_installation_hypotheses", fit_verified=False, manufacturing_authorized=False,
                  interfaces={i["id"]:i["measured_geometry"] for i in contract["interfaces"]},
                  intake_offset_xy_mm=[dx,dy], intake_axis_to_well_mm=float(np.hypot(dx,dy)),
                  intake_radial_allowance_mm=26-radius,
                  gap_to_bank_envelope_mm=-max(m.bounds[1,2] for m in envelopes.values()),
                  yaw_deg=yaw, distal_drop_mm=offset, radial_reach_mm=radial, gap_to_rotor_mm=drum-radial,
                  carrier_radial_interference_at_base_mm=radial-56, cases={})
    for label in ("low","tall","oval"):
        folder = label + "-1"
        if label == "tall" and not (shrouds/folder).exists():
            folder = "r3"  # Original private archive name
        seat = checks[label+"-1"]["shroud"]["bounds"][5]
        file = shrouds/folder/"shroud-checked.stl"
        verify(file, checks[label+"-1"]["shroud"]["checked_sha256"])
        # Align the midpoint of the old wheel clamp land with the new 48 mm band.
        shoulder = seat+60+32-(5.35+16.25)/2
        shift = [0,0,shoulder]
        groups = {"intake":manifold.vertices, "drive_wheel_height":drive.vertices[::50]+shift,
                  "drive_tunnel_height":drive.vertices[::50]+[0,0,offset]}
        hits = intersections(file, groups)
        report["cases"][label] = dict(shoulder_z_mm=shoulder, vertical_mismatch_mm=shoulder-offset,
                                       shell_intersections=hits)
        if not all(test["deeper_than_1mm"] > 0 for test in hits.values()):
            raise ValueError("Inconclusive obstruction screen. Review mesh and placement.")
        print(label, report["cases"][label],flush=True)
        if label == "low":
            # Reduced review scene is separate from the full-resolution collision tests.
            scene = trimesh.load_scene(shrouds/folder/"shroud-300.glb")
            assert len(scene.geometry)==3
            turn = trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0])
            def add(name, mesh, colour):
                mesh.visual.face_colors = colour
                scene.add_geometry(mesh.apply_scale(.001), geom_name=name, node_name=name, transform=turn)
            for name,m in envelopes.items():
                add(name,m.copy(),[148,157,170,255])
            for name,m in parts.items():
                add(name,m.copy().apply_translation(shift),[51,158,136,255])
            add("Intake",manifold.copy(),[186,54,42,255])
            add("Drive_observed",drive.copy().apply_translation(shift),[69,98,159,255])
            scene.export(out/"rejected-assembly.glb")
            assert len(trimesh.load_scene(out/"rejected-assembly.glb").geometry)==53
    (out/"installation.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
