"""Conditional split shell. The drive and the 42 upper parts remain disconnected."""
import json
from pathlib import Path
import sys

import igl
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import vtk_to_numpy

from fit import drive_parts, read, verify

AXES = np.array([(x, y, 0.) for x in (-215, 215) for y in (-118, 0, 118)])


def evaluate(folder, drive, parts):
    path = folder / "shroud-checked.stl"
    check = read(folder / "checks.json")["shroud"]
    assert check == read(Path(__file__).parents[1]/"checks.json")[folder.name]["shroud"]
    verify(path, check["checked_sha256"])
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    mesh = reader.GetOutput()
    assert mesh.GetNumberOfCells() == check["triangles"]
    assert check["regions"] == 1 and check["open_or_nonmanifold"] == 0
    v = vtk_to_numpy(mesh.GetPoints().GetData()).astype(float)
    f = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray()).reshape(-1, 3).astype(np.int64)
    points = np.vstack([drive.vertices] + [m.vertices for m in parts.values()])
    d = igl.signed_distance(points, v, f, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    assert np.isfinite(d).all()
    nd = len(drive.vertices)
    print(folder.name, "minimum signed distances", d[:nd].min(), d[nd:].min(), flush=True)
    # A point in a drive triangle is at most its longest edge from each corner.
    # Signed distance cannot drop faster than distance travelled in space.
    lower = float("inf")
    for i in range(0, len(drive.faces), 100000):
        tri = drive.faces[i:i+100000]
        xyz = points[tri]
        longest = np.linalg.norm(xyz - xyz[:, [1, 2, 0]], axis=2).max(axis=1)
        lower = min(lower, float(np.min(d[tri].max(axis=1) - longest)))
    # Infinite straight cylinders. Distance to each axis uses all projected
    # triangles, including the projections that collapse to lines or points.
    v[:, 2] = 0.
    clear = np.sqrt(igl.point_mesh_squared_distance(AXES, v, f)[0]) - 23.
    return dict(checked_shell_sha256=check["checked_sha256"],
                drive_vertices=nd, drive_inside=int(np.sum(d[:nd] < 0)),
                min_vertex_mm=float(d[:nd].min()), drive_triangle_lower_bound_mm=lower,
                upper_parts_vertices=len(points)-nd, upper_inside=int(np.sum(d[nd:] < 0)),
                upper_min_vertex_mm=float(d[nd:].min()),
                dry_tube_clearances_mm=clear.tolist())


def review(path, drive, parts, out):
    """Disconnected GLB with design reservations shown separately. Units are metres."""
    scene = trimesh.load_scene(path)
    assert set(scene.geometry) == {"rotor", "stator", "shroud"}
    turn = trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0])
    scene.metadata["status"] = "Disconnected study. No shaft extension or intake manifold."
    scene.metadata["unsupported_offset_mm"] = read(out/"clearance.json")["unsupported_offset_mm"]

    def add(name, mesh, colour):
        mesh.visual.face_colors = colour
        scene.add_geometry(mesh.apply_scale(.001), geom_name=name, node_name=name, transform=turn)

    add("Drive_disconnected", drive, [69, 98, 159, 255])
    for name, part in parts.items():
        add("Unsupported_" + name, part, [51, 158, 136, 255])
    for x, y, _ in AXES:
        # Finite display of the infinite reservations. No runner wall or flange implied.
        tube = trimesh.creation.cylinder(radius=23, height=200, sections=96)
        add(f"Reservation_{int(x)}_{int(y)}", tube.apply_translation([x, y, 90]), [173, 81, 95, 255])
    scene.export(out/"disconnected-split.glb")
    checked = trimesh.load_scene(out/"disconnected-split.glb")
    assert len(checked.geometry) == 52
    sections(checked, out)


def sections(scene, out):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.collections import LineCollection

    fig, axes = plt.subplots(2, 1, figsize=(12, 12), layout="constrained")
    for name, mesh in scene.geometry.items():
        mesh.apply_transform(scene.graph[name][0])
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2, [1, 0, 0]))
        mesh.apply_scale(1000)
        colour = {"shroud": "#bd780f", "Drive": "#1d6ebb", "Unsupported": "#008673",
                  "Reservation": "#bd2445"}.get(name.split("_")[0], "#273445")
        for j, ax in enumerate(axes):
            normal = np.eye(3)[1-j]
            lines = trimesh.intersections.mesh_plane(mesh, normal, .2*normal)
            if len(lines):
                ax.add_collection(LineCollection(lines[:, :, [j, 2]], colors=colour, linewidths=1.25))
    for j, ax in enumerate(axes):
        ax.set_aspect("equal")
        ax.set_ylim(-155, 345)
        ax.set_xlim(-370, 370 if j == 0 else 345)
        ax.set_ylabel("Height above shroud base (mm)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.axhline(0, color="#777777", ls=":", lw=.8)
        ax.grid(alpha=.11)
    axes[0].set_title("A    Transverse section    /    Straight Ø46 reservations only", loc="left", weight="bold")
    axes[0].set_xlabel("Transverse X (mm)")
    axes[0].text(215, 204, "Ø46", ha="center", color="#bd2445")
    axes[0].text(-215, 204, "Ø46", ha="center", color="#bd2445")
    axes[1].set_title("B    Longitudinal section    /    Missing drive connection", loc="left", weight="bold")
    axes[1].set_xlabel("Longitudinal Y (mm)")
    report = read(out/"clearance.json")
    space = report["unsupported_axial_space_mm"]
    z = report["drive_max_z_mm"]
    axes[1].annotate("", xy=(0, z), xytext=(0, z+space),
                     arrowprops={"arrowstyle": "<->", "color": "#bd2445"})
    axes[1].annotate(f"{space:.1f} mm open", xy=(0, z+space/2), xytext=(200, 204),
                     arrowprops={"arrowstyle": "-", "color": "#bd2445"}, color="#bd2445")
    axes[1].text(-304, 100, "Donor drive", color="#1d6ebb")
    axes[1].text(196, 284, "Unsupported joint", color="#008673")
    fig.suptitle("993 Turbo    /    Split shroud    •    Disconnected study", fontsize=16, weight="bold")
    fig.savefig(out/"split-sections.png", dpi=160)


def run(components, shrouds, out):
    out.mkdir(mode=0o700, exist_ok=False)
    drive, parts, yaw, offset = drive_parts(components)
    shoulder = offset - 10.
    wheel = read(Path(__file__).with_name("results.json"))["cases"]["low"]["shoulder_z_mm"]
    drive.apply_translation([0, 0, shoulder])
    for m in parts.values():
        m.apply_translation([0, 0, wheel])
    report = dict(status="disconnected_design_reservations", fit_verified=False,
                  manufacturing_authorized=False, transmission_defined=False,
                  manifold_included=False, drive_yaw_deg=yaw, drive_shoulder_mm=shoulder,
                  wheel_shoulder_mm=wheel, unsupported_offset_mm=wheel-shoulder,
                  unsupported_axial_space_mm=min(m.bounds[0, 2] for m in parts.values())-drive.bounds[1, 2],
                  upper_max_z_mm=max(m.bounds[1, 2] for m in parts.values()),
                  drive_max_z_mm=drive.bounds[1, 2], tube_axes_mm=AXES[:, :2].tolist(), cases={})
    for name in ("split-1", "split-1.5", "tuned-1", "tuned-1.5"):
        report["cases"][name] = evaluate(shrouds/name, drive, parts)
        (out/"clearance.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    review(shrouds/"split-1/shroud-300.glb", drive, parts, out)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
