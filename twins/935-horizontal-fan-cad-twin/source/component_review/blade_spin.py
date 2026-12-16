"""935 isolated blade. Centrifugally tensioned short-span beam sensitivity only."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.linalg import eigh


def cut_properties(v, f, radii):
    """Linearly interpolate each oriented facet in (radius, angle, z)."""
    rv = np.linalg.norm(v[:, :2], axis=1)
    theta = np.arctan2(v[:, 1], v[:, 0])
    t0 = np.angle(np.exp(1j*theta).mean())
    theta = (theta-t0+np.pi) % (2*np.pi)-np.pi
    bounds = rv[f].min(axis=1), rv[f].max(axis=1)
    rows = []
    for r in radii:
        tri = f[(bounds[0] < r) & (bounds[1] >= r)]
        q = rv[tri]
        p = np.stack((r*theta[tri], v[tri, 2]), axis=2)
        below = q < r

        def edge(mask):
            k, i = np.where(mask)
            j = (i+1) % 3
            t = (r-q[k, i])/(q[k, j]-q[k, i])
            return p[k, i]+t[:, None]*(p[k, j]-p[k, i])

        a = edge(below & ~np.roll(below, -1, axis=1))
        b = edge(~below & np.roll(below, -1, axis=1))
        if len(tri) < 3 or np.linalg.norm((a-b).sum(axis=0)) > 1e-7:
            raise ValueError("unclosed section")
        x, y = a.T
        u, w = b.T
        d = x*w-u*y
        d *= np.sign(d.sum())
        area = d.sum()/2
        centroid = (d[:, None]*(a+b)).sum(axis=0)/(6*area)
        xx = d@(x*x+x*u+u*u)/12
        yy = d@(y*y+y*w+w*w)/12
        xy = d@(2*x*y+2*u*w+x*w+u*y)/24
        moment = np.array([[xx, xy], [xy, yy]])-area*np.outer(centroid, centroid)
        if area <= 0 or not np.all(np.linalg.eigvalsh(moment) > 0):
            raise ValueError("invalid section")
        rows.append((area, moment))
    return np.array([a for a, _ in rows]), np.array([i for _, i in rows])


def beam(edges, areas, moments, density, young):
    """SI matrices. Four DOFs per node, last two scaled by element length."""
    n = len(areas)
    h = edges[1]-edges[0]
    if h <= 0 or not np.allclose(np.diff(edges), h):
        raise ValueError("use equal radial steps")
    bend, mass, spin = np.zeros((3, 4*(n+1), 4*(n+1)))
    xi, wi = np.polynomial.legendre.leggauss(4)
    load = density*areas*np.diff(edges**2)/2
    outboard = np.cumsum(load[::-1])[::-1]-load
    for i in range(n):
        s = slice(4*i, 4*i+8)
        for t, weight in zip((xi+1)/2, h*wi/2):
            a = np.array([1-3*t**2+2*t**3, t-2*t**2+t**3, 3*t**2-2*t**3, t**3-t**2])
            b = np.array([-6*t+6*t*t, 1-4*t+3*t*t, 6*t-6*t*t, 3*t*t-2*t])/h
            c = np.array([-6+12*t, -4+6*t, 6-12*t, 6*t-2])/h**2
            mu = density*areas[i]
            force = outboard[i]+mu*(edges[i+1]**2-(edges[i]+h*t)**2)/2
            bend[s, s] += weight*young*np.kron(np.outer(c, c), moments[i])
            mass[s, s] += weight*mu*np.kron(np.outer(a, a), np.eye(2))
            spin[s, s] += weight*(force*np.kron(np.outer(b, b), np.eye(2))
                                  - mu*np.kron(np.outer(a, a), np.diag([1, 0])))
    return bend[4:, 4:], mass[4:, 4:], spin[4:, 4:], float(load.sum())


def modes(k, m, spin, rpm):
    omega = rpm*np.pi/30
    a = k+omega**2*spin
    values, vectors = eigh(a, m, subset_by_index=(0, 1))
    err = np.linalg.norm(a@vectors-(m@vectors)*values, axis=0)
    residual = np.max(err/np.linalg.norm(a@vectors, axis=0))
    if np.min(values) <= 0 or not residual < 1e-5:
        raise ValueError("invalid eigenpair")
    return np.sqrt(values)/(2*np.pi), float(residual)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def blade(folder):
    import manifold3d as manifold
    from assemble import solid

    path = folder/"Wheel.stl"
    entry = json.loads((folder/"assembly.json").read_text())["parts"]["Wheel"]
    if entry["sha256"] != digest(path) or not entry["mesh_pass"] or entry["bodies"] != 1:
        raise ValueError("wheel changed")
    wheel = solid(path)[0]
    core = manifold.Manifold.cylinder(140, 92, circular_segments=360, center=True)
    blades = (wheel-core).decompose()
    volumes = [b.volume() for b in blades]
    if len(blades) != 9 or np.ptp(volumes)/np.mean(volumes) > .001:
        raise ValueError("blade count or spread")
    # Select the blade extending furthest along the positive X axis.
    i = int(np.argmax([b.bounding_box()[3] for b in blades]))
    mesh = blades[i].to_mesh64()
    return mesh.vert_properties[:, :3], mesh.tri_verts, volumes, i


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("assembly", "materials", "output"):
        cli.add_argument(key, type=Path)
    a = cli.parse_args()
    v, f, volumes, i = blade(a.assembly)
    tip = np.linalg.norm(v[:, :2], axis=1).max()
    cards = json.loads(a.materials.read_text())["materials"]
    rows = []
    for count in (8, 16, 32):
        edges = np.linspace(92., tip, count+1)
        mid = .5*(edges[1:]+edges[:-1])
        area, moment = cut_properties(v, f, mid)
        volume = float(area@np.diff(edges))
        error = volume/volumes[i]-1
        if abs(error) > .01:
            raise ValueError("area integral disagrees with isolated volume")
        runs = []
        for card in cards:
            rho = card["density_g_cm3"]*1000
            e = card["young_modulus_GPa"]*1e9
            k, m, spin, load = beam(edges*.001, area*1e-6, moment*1e-12, rho, e)
            for rpm in (0, 3000, 6000, 9000, 12000):
                freq, res = modes(k, m, spin, rpm)
                force = load*(rpm*np.pi/30)**2
                runs.append(dict(material=card["id"], rpm=rpm, frequency_Hz=freq.tolist(),
                                 relative_residual=res, root_radial_load_N=force,
                                 first_cell_nominal_MPa=force/area[0], one_per_rev_Hz=rpm/60,
                                 nine_per_rev_Hz=rpm*9/60, margin_to_9x_Hz=freq[0]-rpm*9/60))
        rows.append(dict(cells=count, volume_mm3=volume, volume_relative_error=error,
                         radii_mm=mid.tolist(), area_mm2=area.tolist(), moment_mm4=moment.tolist(),
                         runs=runs))
    delta = max(abs(x["frequency_Hz"][0]/y["frequency_Hz"][0]-1)
                for x, y in zip(rows[-2]["runs"], rows[-1]["runs"]))
    results = dict(model="isolated_radial_beam_only", manufacturing_authorized=False,
                   safe_rpm=None, verified_resonance_margin=None, calibrated=False,
                   source_sha256=digest(Path(__file__)), materials_sha256=digest(a.materials),
                   assembly_sha256=digest(a.assembly/"assembly.json"),
                   wheel_sha256=digest(a.assembly/"Wheel.stl"), all_volumes_mm3=volumes,
                   selected_blade=i, tip_mm=tip, root_mm=92., runs=rows,
                   max_first_mode_relative_change=delta)
    a.output.mkdir(parents=True, mode=0o700, exist_ok=False)
    (a.output/"result.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")
    print(tip, error, delta)
    for r in rows[-1]["runs"]:
        print(r["material"], r["rpm"], r["frequency_Hz"], r["root_radial_load_N"])


if __name__ == "__main__":
    main()
