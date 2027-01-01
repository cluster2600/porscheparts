"""Rasterize every oriented crossing to compare free vertical paths below roofs.

The datum is the lowest STL vertex in each pose. Angles are geometric screens,
not process limits. Integrated gap is the volume of packed columns and says
nothing about support material fraction, contact design or removability.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import layers
import numpy as np
from face_check import NEW_SHA
from roll import rotation

PITCH = 0.125
PHASE = np.array([0.381966, 0.643594])
FLAT = "roll-135_tilt+0_yaw+45"
# Positive cone code is a downward entry. A negative value is an upward exit.
SCREENS = ("50", "45_including_ties", "45", "40")
EVENT = np.dtype([("id", "i4"), ("z", "f8"), ("code", "i1")])


def classify(tri, up):
    """Use unrotated edges to preserve the cone ties in tilt.py."""
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]) / 2
    area = np.linalg.norm(normal, axis=1)
    if not np.all(area > 0):
        raise ValueError("Invalid surface triangle")
    down = -(normal @ up)
    eps = 8 * np.finfo(float).eps
    code = np.sign(down).astype(np.int8)
    for i, angle in enumerate((50, 45, 45, 40), 2):
        offset = -eps if i == 3 else eps
        code[down > area * (math.cos(math.radians(angle)) + offset)] = i
    return code, down


def crossings(tri, codes, origin, width, pitch):
    """Emit one event per transverse hit. Reject edge hits instead of double counting."""
    uv = (tri[:, :, :2] - origin) / pitch
    low = np.ceil(uv.min(1)).astype(int)
    span = np.maximum(0, np.floor(uv.max(1)).astype(int) - low + 1)
    counts = span.prod(1)
    if counts.sum() > 2_000_000:
        raise ValueError("Unexpected triangle extent")
    ids = np.repeat(np.arange(len(tri)), counts)
    offset = np.arange(len(ids)) - np.repeat(counts.cumsum() - counts, counts)
    i, j = low[ids].T
    i += offset % span[ids, 0]
    j += offset // span[ids, 0]
    a, b, c = tri[ids].transpose(1, 0, 2)
    ux, uy, uz = (b - a).T
    vx, vy, vz = (c - a).T
    dx, dy = origin[0] + i * pitch - a[:, 0], origin[1] + j * pitch - a[:, 1]
    det = ux * vy - uy * vx
    with np.errstate(divide="ignore", invalid="ignore"):
        u = (dx * vy - dy * vx) / det
        v = (dy * ux - dx * uy) / det
        margin = np.minimum(np.minimum(u, v), 1 - u - v)
    if np.any((det != 0) & (np.abs(margin) <= 1e-12)):
        raise ValueError("Ambiguous ray through edge or vertex")
    hit = (det != 0) & (margin > 0)
    out = np.empty(hit.sum(), dtype=EVENT)
    out["id"] = i[hit] * width + j[hit]
    out["z"] = a[hit, 2] + u[hit] * uz[hit] + v[hit] * vz[hit]
    out["code"] = codes[ids[hit]]
    if not np.all(det[hit] * out["code"] < 0):
        raise ValueError("Orientation mismatch")
    return out


def intervals(events, base):
    """From the datum upwards require paired entries and exits on every ray."""
    if not len(events) or len(events) % 2 or not np.isfinite(events["z"]).all():
        raise ValueError("Invalid event roster")
    order = np.lexsort((events["z"], events["id"]))
    bottom, top = events[order[::2]], events[order[1::2]]
    if not (
        np.array_equal(bottom["id"], top["id"])
        and np.all(bottom["code"] > 0)
        and np.all(top["code"] < 0)
        and np.all(top["z"] > bottom["z"])
    ):
        raise ValueError("Invalid winding along vertical ray")
    first = np.r_[True, np.diff(bottom["id"]) != 0]
    lower = np.roll(top["z"], 1)
    lower[first] = base
    gap = bottom["z"] - lower
    if not np.all(gap >= 0) or (gap[~first] <= 0).any():
        raise ValueError("Coincident layers or invalid gaps")
    return bottom, first, gap, float(np.sum(top["z"] - bottom["z"]))


def fixture_contacts(x, y, z, frame):
    """Test sampled points against the six nominal H8 patch envelopes."""
    px, py, pz = (x * axis[0] + y * axis[1] + z * axis[2] for axis in frame.T)
    mask = (np.abs(py - 36) < 1e-7) & (
        (np.abs(px) - 374) ** 2 + (pz - 19) ** 2 <= 15**2
    )
    for cx, cy in ((69.75, 32.25), (68, -26.25)):
        mask |= (np.abs(pz) < 1e-7) & ((np.abs(px) - cx) ** 2 + (py - cy) ** 2 <= 12**2)
    return mask


def summarize(gap, first, selected, area):
    out = {}
    for name, domain in (("datum", first), ("stock", ~first)):
        use = selected & domain
        g = gap[use]
        out[name] = {
            "hits": len(g),
            "projected_mm2": len(g) * area,
            "packed_gap_cm3": float(g.sum() * area / 1000),
            "range_mm": [float(g.min()), float(g.max())] if len(g) else None,
            "projected_area_over_500mm_mm2": int((g > 500).sum()) * area,
        }
    return out


def probe(tri, record, frame, volume):
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    for k in range(0, len(tri), 30000):
        points = tri[k : k + 30000].reshape(-1, 3).astype(float) @ frame.T
        low = np.minimum(low, points.min(0))
        high = np.maximum(high, points.max(0))
    if not np.allclose(high - low, record["envelope_mm"], rtol=0, atol=1e-8):
        raise ValueError("Wrong projection envelope")
    origin = low[:2] + PHASE * PITCH
    shape = np.ceil((high[:2] - low[:2]) / PITCH).astype(int)
    if shape.prod() > np.iinfo(np.int32).max:
        raise ValueError("Projected grid is too large")
    blocks = []
    projected = np.zeros(len(SCREENS))
    for k in range(0, len(tri), 30000):
        block = tri[k : k + 30000].astype(float)
        code, down = classify(block, frame[2])
        for idx in range(len(SCREENS)):
            projected[idx] += down[code >= idx + 2].sum()
        rotated = np.einsum("ijk,lk->ijl", block, frame, optimize=False)
        blocks.append(crossings(rotated, code, origin, shape[1], PITCH))
    if not math.isclose(projected[2], record["projected_mm2"], rel_tol=0, abs_tol=1e-6):
        raise ValueError("Cone projection differs from the reference")
    events = np.concatenate(blocks)
    del blocks
    bottom, first, gap, depth = intervals(events, low[2])
    del events
    ix, iy = np.divmod(bottom["id"], shape[1])
    px, py = origin[0] + ix * PITCH, origin[1] + iy * PITCH
    roof = fixture_contacts(px, py, bottom["z"], frame)
    floor = fixture_contacts(px, py, bottom["z"] - gap, frame) & ~first
    del px, py
    phase = (ix % 2) * 2 + iy % 2
    area = PITCH**2
    masks = {}
    for j, key in enumerate(SCREENS):
        mask = bottom["code"] >= j + 2
        row = summarize(gap, first, mask, area)
        row.update(
            facet_projection_mm2=projected[j],
            sampled_projection_mm2=mask.sum().item() * area,
            projected_area_on_fixture_roof_mm2=int((mask & roof).sum()) * area,
            projected_area_on_fixture_floor_mm2=int((mask & floor).sum()) * area,
            coarse_phase=[
                summarize(gap, first, mask & (phase == k), 4 * area) for k in range(4)
            ],
        )
        masks[key] = row
    # Collapse to one colour per pixel for display only. A stock landing
    # has priority over all clear-to-datum entries in the same column.
    picture = np.zeros(shape, dtype=np.uint8)
    colors = np.where(
        bottom["code"] >= 4,
        np.where(~first, 5, np.where(gap > 500, 4, 3)),
        np.where(bottom["code"] == 3, 2, 1),
    )
    np.maximum.at(picture, (ix, iy), colors.astype(np.uint8))
    error = depth * area / volume - 1
    if not math.isfinite(error) or abs(error) > 0.001:
        raise ValueError("Check raster volume against CGAL")
    result = {
        "frame": frame.tolist(),
        "datum_mm": float(low[2]),
        "ray_origin_xy_mm": origin.tolist(),
        "grid_shape": shape.tolist(),
        "occupied_columns": int(first.sum()),
        "intervals": len(first),
        "raster_volume_mm3": depth * area,
        "volume_error_pct": 100 * error,
        "screens": masks,
    }
    return result, (picture, origin)


def run(folder, nearby):
    stl = folder / "retained.stl"
    raw = (folder / "reread.json").read_bytes()
    audit = json.loads(raw)
    orientation_raw = (folder / "orientation.json").read_bytes()
    nearby_raw = nearby.read_bytes()
    sweep = json.loads(orientation_raw)
    r177 = json.loads(nearby_raw)
    with stl.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    if not (
        sha == NEW_SHA == sweep["stl_sha256"] == r177["stl_sha256"]
        and hashlib.sha256(raw).hexdigest() == sweep["surface_json_sha256"]
        and audit["genus"] == 0
        and audit["self_intersection_pairs_capped_64"] == 0
    ):
        raise ValueError("Wrong nominal stock")
    tri = layers.mesh(stl, audit)
    (original,) = [d for d in sweep["rows"] if d["label"] == "roll+180_tilt+75"]
    (flat,) = [d for d in sweep["rows"] if d["label"] == FLAT]
    r177["projected_mm2"] = r177["projected_mm2_by_cone_degrees"]["45"]
    z = math.sqrt(0.5)
    diagonal = np.array([[z, 0.5, -0.5], [z, -0.5, 0.5], [0, -z, -z]])
    report = {
        "nearby_sha256": hashlib.sha256(nearby_raw).hexdigest(),
        "orientation_sha256": hashlib.sha256(orientation_raw).hexdigest(),
        "datum_definition": "Build Z minimum of the mesh. No allowance for a plate or stand-off.",
        "fixture_definition": "R15 on both Y=36 end planes, R12 on Z=0 above all four bosses, tolerance 1e-7 mm along the plane normal.",
        "scope": "Geometric ray screen only. The datum is the minimum build Z of the stock. No supports, machine job or material properties.",
        "manufacturing_authorized": False,
        "stl_sha256": sha,
        "audit_sha256": hashlib.sha256(raw).hexdigest(),
        "reference_volume_mm3": audit["signed_volume_mm3"],
        "pitch_mm": PITCH,
        "phase": PHASE.tolist(),
        "coarse_pitch_mm": 2 * PITCH,
        "coarse_phases": [
            ((PHASE + [i, j]) / 2).tolist() for i in range(2) for j in range(2)
        ],
        "cone_rule": "Strict cosine test with 8 machine epsilons of margin. The tie-inclusive view admits the 45-degree band.",
        "method": "Projected areas count every selected entry with multiplicity. Vertical paths end at the nearest prior exit or datum. Packed volume integrates all such free lengths. Fixture radii enclose H8 patches. Coarse phases interleave to form the fine grid.",
        "poses": {},
    }
    images = []
    for name, record, expected in (
        ("R180", original, rotation(180)),
        ("R177", r177, rotation(177)),
        ("flat", flat, diagonal),
    ):
        frame = np.array(record["part_to_build"])
        if not np.allclose(frame, expected, atol=1e-14, rtol=0):
            raise ValueError("Unexpected rotation")
        result, picture = probe(tri, record, frame, audit["signed_volume_mm3"])
        report["poses"][name] = result
        images.append(picture)
        print(
            name,
            "volume error %",
            result["volume_error_pct"],
            "strict 45°",
            result["screens"]["45"]["datum"],
            flush=True,
        )
    return report, images


def render(report, images, destination):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch

    ink, slate, paper = "#10324a", "#496579", "#f4f8fa"
    colors = [paper, "#c7d6df", "#e8ac3f", "#007e78", "#d94d21", "#663fa1"]
    labels = [
        "Other stock",
        "45° ties",
        "To datum",
        "To datum over 500 mm",
        "Intercepted by stock",
    ]
    fig = plt.figure(figsize=(15, 8), facecolor=paper)

    def text(x, y, s, size=11, color=ink, bold=False):
        fig.text(
            x, y, s, fontsize=size, color=color, weight="bold" if bold else "normal"
        )

    text(0.038, 0.92, "Where vertical paths land", 25, bold=True)
    text(
        0.039,
        0.866,
        "Build XY   /   0.125 mm ray spacing   /   45° cone from downward vertical   /   lowest vertex sets the datum",
        13,
        slate,
    )
    text(0.779, 0.922, "993 TURBO     /     993 115 021 53", 11, slate, True)
    layouts = [
        (0.041, 0.530, 0.264, 0.239, "75° tilt   ·   180° roll", 50),
        (0.041, 0.212, 0.264, 0.239, "75° tilt   ·   177° roll", 50),
        (0.332, 0.211, 0.296, 0.558, "Flat   ·   −135° roll   ·   45° yaw", 100),
    ]
    for (raster, origin), (x, y, w, h, title, span) in zip(
        images, layouts, strict=True
    ):
        ax = fig.add_axes([x, y, w, h])
        left, bottom = origin - PITCH / 2
        right, top = origin - PITCH / 2 + PITCH * np.array(raster.shape)
        ax.imshow(
            raster.T,
            origin="lower",
            extent=[left, right, bottom, top],
            vmin=0,
            vmax=5,
            cmap=ListedColormap(colors),
            interpolation="nearest",
            interpolation_stage="data",
        )
        ax.set_axis_off()
        text(x, y + h + 0.014, title, 13, bold=True)
        x0, y0 = left + 0.025 * (right - left), top - 0.065 * (top - bottom)
        ax.plot([x0, x0 + span], [y0, y0], color=ink, lw=2)
        ax.text(
            x0 + span / 2,
            y0 - 0.023 * (top - bottom),
            f"{span} mm",
            ha="center",
            va="top",
            color=slate,
            size=9,
        )
    text(0.667, 0.786, "Packed gap volume  (cm³)", 14, bold=True)
    ax = fig.add_axes([0.722, 0.207, 0.24, 0.54], facecolor=paper)
    keys = ["40", "45", "45_including_ties", "50"]
    for pos, (name, data) in enumerate(report["poses"].items()):
        top = 12.6 - 5 * pos
        ax.text(
            -520,
            top + 1,
            name.replace("flat", "Flat"),
            color=ink,
            weight="bold",
            fontsize=12,
        )
        for k, key in enumerate(keys):
            s = data["screens"][key]
            v = s["datum"]["packed_gap_cm3"] + s["stock"]["packed_gap_cm3"]
            ax.barh(top - k, v, height=0.69, color=[slate, ink, colors[2], slate][k])
            ax.text(v + 55, top - k, f"{v:,.1f}", va="center", color=ink, fontsize=10)
            ax.text(
                -65,
                top - k,
                ["40°", "45°", "45° + ties", "50°"][k],
                ha="right",
                va="center",
                color=slate,
                size=10,
            )
    ax.set(xlim=(0, 2930), ylim=(-0.95, 14.2))
    ax.set_axis_off()
    fig.legend(
        handles=[
            Patch(color=c, label=l) for c, l in zip(colors[1:], labels, strict=True)
        ],
        loc="lower left",
        bbox_to_anchor=(0.032, 0.103),
        fontsize=11,
        ncol=5,
        labelcolor=ink,
        frameon=False,
    )
    text(
        0.038,
        0.060,
        "A clear path stops at the datum. An intercepted path stops at the surface below. Maps show one category per ray.",
        11,
        slate,
    )
    text(
        0.038,
        0.026,
        "Packed volume sums the vertical gaps below selected facets. Actual support geometry and material use remain open.",
        11,
        slate,
    )
    fig.savefig(destination, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "nearby", "output", "image"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.image.exists() or args.image == args.output:
        raise FileExistsError("Choose new output paths")
    report, images = run(args.folder, args.nearby)
    render(report, images, args.image)
    with args.output.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
