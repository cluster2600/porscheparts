"""935 flexible-disc clearance and a separate, fully bonded plane-stress witness."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def section(folder, manifest, name, z):
    import trimesh
    from shapely import Polygon

    path = folder/(name+".stl")
    row = manifest["parts"][name]
    if not row["mesh_pass"] or row["bodies"] != 1 or row["sha256"] != digest(path):
        raise ValueError("unaudited "+name)
    mesh = trimesh.load_mesh(path)
    if not mesh.is_volume:
        raise ValueError("open volume")
    cut = mesh.section([0, 0, 1], [0, 0, z])
    loops = [Polygon(x[:, :2]) for x in cut.discrete]
    if not all(loop.is_valid for loop in loops):
        raise ValueError("bad section")
    return sorted(loops, key=lambda x: -x.area)


def takeup(radius, clearance):
    """One-direction relative angle when both opposed pairs close equal radial gaps."""
    if not 0 <= clearance < radius:
        raise ValueError("gap")
    return float(np.degrees(4*np.arcsin(clearance/(2*radius))))


def geometry(folder):
    from shapely import Polygon

    manifest = json.loads((folder/"assembly.json").read_text())
    entry = manifest["parts"]["Coupling"]
    bottom, top = np.asarray(entry["bounds_mm"])[:, 2]
    z, thickness = (top+bottom)/2, top-bottom
    outer, window, *holes = section(folder, manifest, "Coupling", z)
    if len(holes) != 4 or abs(thickness-9.5) > .01:
        raise ValueError("unexpected disc")
    gaps, ordered = {}, []
    for label in "ABCD":
        stud, = section(folder, manifest, "Stud"+label, z)
        od, bore = section(folder, manifest, "Sleeve"+label, z)
        hole = min(holes, key=lambda x: x.centroid.distance(stud.centroid))
        if not (hole.contains(od) and bore.contains(stud)):
            raise ValueError("changed contact")
        gaps[label] = dict(radius_mm=float(np.linalg.norm(stud.centroid.coords[0])),
                           outer_gap_mm=hole.boundary.distance(od.boundary),
                           inner_gap_mm=bore.boundary.distance(stud.boundary))
        ordered.append(hole)
    loops = [outer, window, *ordered]
    polygon = Polygon(outer.exterior, [x.exterior for x in loops[1:]])
    fraction = thickness*polygon.area/entry["signed_volume_mm3"] - 1
    if not polygon.is_valid or abs(fraction) > .01:
        raise ValueError("inconsistent section")
    radius = float(np.mean([g["radius_mm"] for g in gaps.values()]))
    return loops, dict(thickness_mm=thickness, mean_radius_mm=radius, gaps=gaps,
                       prismatic_volume_relative_error=fraction,
                       takeup_locked_sleeve_deg=takeup(radius, .27),
                       takeup_loose_sleeve_deg=takeup(radius, .27+.32))


def triangulate(loops, pitch):
    import gmsh

    gmsh.initialize([], readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber("Mesh.MeshSizeMax", pitch)
        gmsh.option.setNumber("Mesh.Algorithm", 6)
        model = gmsh.model
        model.add("disc")
        geo = model.geo
        curves, rings = [], []
        for polygon in loops:
            xy = polygon.simplify(.01).exterior.coords[:-1]
            if polygon.exterior.is_ccw != (len(rings) == 0):
                xy = xy[::-1]
            ids = [geo.addPoint(x, y, 0, pitch) for x, y in xy]
            curves.append([geo.addLine(i, j) for i, j in zip(ids, ids[1:]+ids[:1])])
            rings.append(geo.addCurveLoop(curves[-1]))
        face = geo.addPlaneSurface(rings)
        geo.synchronize()
        model.mesh.generate(2)
        tags, points, _ = model.mesh.getNodes()
        order = np.argsort(tags)

        def lookup(ids):
            return np.searchsorted(tags[order], ids)

        triangles = lookup(model.mesh.getElementsByType(2, face)[1]).reshape(-1, 3)
        groups = []
        for ring in curves[2:]:
            ids = [model.mesh.getNodes(1, c, True)[0] for c in ring]
            groups.append(lookup(np.unique(np.concatenate(ids))))
        return points.reshape(-1, 3)[order, :2], triangles, groups
    finally:
        gmsh.finalize()


def stiffness(xy, faces, thickness, young, poisson):
    """Linear triangles, engineering shear strain. Inputs in N and mm."""
    v = xy[faces]
    delta = np.roll(v, -1, axis=1)-np.roll(v, 1, axis=1)
    twice = np.sum(v[:, :, 0]*delta[:, :, 1], axis=1)
    if not np.all(twice > 0):
        raise ValueError("nonpositive area")
    dx = delta[:, :, 1]/twice[:, None]
    dy = -delta[:, :, 0]/twice[:, None]
    b = np.zeros((len(faces), 3, 6))
    b[:, 0, ::2], b[:, 1, 1::2] = dx, dy
    b[:, 2, ::2], b[:, 2, 1::2] = dy, dx
    d = young/(1-poisson**2)*np.array([[1, poisson, 0], [poisson, 1, 0],
                                        [0, 0, (1-poisson)/2]])
    local = (thickness*twice/2)[:, None, None]*(b.transpose(0, 2, 1)@d@b)
    dofs = (faces[:, :, None]*2+[0, 1]).reshape(-1, 6)
    row = np.repeat(dofs, 6, axis=1).ravel()
    col = np.tile(dofs, (1, 6)).ravel()
    matrix = coo_matrix((local.ravel(), (row, col)), shape=(2*len(xy),)*2).tocsr()
    return matrix, b, dofs, twice/2


def solve(xy, faces, groups, thickness, young=10., poisson=.49):
    matrix, b, dofs, area = stiffness(xy, faces, thickness, young, poisson)
    drive = np.r_[groups[0], groups[2]]
    fixed = np.r_[groups[1], groups[3]]
    free = np.ones(len(xy), bool)
    free[np.r_[drive, fixed]] = False
    free = np.repeat(free, 2)
    tangent = np.c_[-xy[:, 1], xy[:, 0]]
    u = np.zeros_like(xy)
    u[drive] = tangent[drive]
    disp = u.ravel()
    disp[free] = spsolve(matrix[free][:, free], -(matrix@disp)[free])
    residual = matrix@disp
    reaction = residual.reshape(-1, 2)
    moment = (tangent*reaction).sum(axis=1)
    torque = moment[drive].sum()
    moment_error = abs(1 + moment[fixed].sum()/torque)
    force_error = np.linalg.norm(reaction[np.r_[drive, fixed]].sum(axis=0))/np.linalg.norm(reaction)
    error = np.linalg.norm(residual[free])/np.linalg.norm(residual)
    if not (torque > 0 and max(moment_error, force_error, error) < 1e-7):
        raise ValueError("failed reaction check")
    strain = (b@disp[dofs, None]).squeeze(-1)
    equivalent = np.sqrt(strain[:, 0]**2 + strain[:, 1]**2 + .5*strain[:, 2]**2)
    rms = np.sqrt(np.average(equivalent**2, weights=area))
    receipt = dict(triangles=len(faces), nodes=len(xy), area_mm2=area.sum(),
                   min_area_mm2=area.min(), stiffness_Nm_rad=torque/1000,
                   relative_moment_error=moment_error, relative_force_error=force_error,
                   relative_residual=error, rms_strain_per_rad=rms)
    return receipt, disp.reshape(-1, 2), equivalent


def jaw_angles(folder):
    """Sample relative clocking separately from rotation of the entire assembly."""
    import fcl
    import trimesh
    from insertion import surface

    manifest = json.loads((folder/"assembly.json").read_text())
    parts = {}
    for name in ("Hub", "Carrier", "StrapAC", "StrapBD"):
        src = folder/(name+".stl")
        row = manifest["parts"][name]
        if not row["mesh_pass"] or row["sha256"] != digest(src):
            raise ValueError("changed jaw or strap")
        mesh = trimesh.load_mesh(src)
        parts[name] = surface(mesh.vertices, mesh.faces)[0]
    results = []
    query = fcl.CollisionRequest(num_max_contacts=1)
    for one, two in (("Hub", "Carrier"), ("StrapAC", "StrapBD")):
        for sign in (1, -1):
            previous = None
            for i in range(0, 91):
                angle = sign*i*.5
                c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
                parts[one].setRotation(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]))
                if fcl.collide(parts[one], parts[two], query, fcl.CollisionResult()):
                    results.append(dict(pair=[one, two], last_clear_deg=previous,
                                        first_crossing_deg=angle))
                    break
                previous = angle
    if len(results) != 4 or any(x["last_clear_deg"] is None for x in results):
        raise ValueError("missing relative clocking controls")
    return results


def scenarios(solution, radius):
    """Linear extrapolations for comparison only, including large unphysical twists."""
    rows = []
    for young in (5, 10, 20):
        k = solution["stiffness_Nm_rad"]*young/10
        for torque in (5, 10, 20):
            angle = torque/k
            rows.append(dict(E_MPa=young, torque_Nm=torque, stiffness_Nm_rad=k,
                             twist_deg=np.degrees(angle), arc_mm=radius*angle,
                             rms_strain=angle*solution["rms_strain_per_rad"],
                             equivalent_force_per_pin_N=torque*1000/(2*radius)))
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assembly", type=Path)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    loops, info = geometry(a.assembly)
    checks = jaw_angles(a.assembly)
    rows = []
    for pitch in (.8, .4, .2):
        xy, faces, groups = triangulate(loops, pitch)
        row, u, strain = solve(xy, faces, groups, info["thickness_mm"])
        rows.append(dict(pitch_mm=pitch, **row))
    delta = abs(rows[-2]["stiffness_Nm_rad"]/row["stiffness_Nm_rad"]-1)
    if delta >= .01:
        raise ValueError("stiffness not converged")
    result = dict(model="bonded_plane_stress_sensitivity_only", calibrated=False,
                  manufacturing_authorized=False, torque_capacity_Nm=None,
                  measured_stiffness_Nm_rad=None, assembly_sha256=digest(a.assembly/"assembly.json"),
                  source_sha256=digest(Path(__file__)), geometry=info, sampled_angles=checks,
                  reference_E_MPa=10, poisson=.49, meshes=rows, final_relative_change=delta,
                  scenarios=scenarios(row, info["mean_radius_mm"]),
                  versions={n:version(n) for n in ("numpy", "scipy", "gmsh", "trimesh",
                                                    "shapely", "python-fcl")})
    a.output.mkdir(parents=True, mode=0o700, exist_ok=False)
    np.savez_compressed(a.output/"field.npz", xy_mm=xy, triangles=faces,
                        disp_mm_per_rad=u, strain_norm_per_rad=strain)
    result["field_sha256"] = digest(a.output/"field.npz")
    (a.output/"result.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(checks, row, delta)


if __name__ == "__main__":
    main()
