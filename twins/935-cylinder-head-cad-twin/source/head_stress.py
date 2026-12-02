#!/usr/bin/env python3
"""Mechanical screen of the 935 head: cold assembly and hot firing, every candidate alloy (#703, #704, #705).

The rules were committed before any stress existed (commit 8597675c): params/mechanical-load-case.json
(loads, holds, temperatures, H21 to H26), params/head-alloy-properties.json (strength, fatigue and elastic
values of seven candidate conditions), params/head-stress-convergence-rule.json (three mesh levels, the
studied locations, the convergence classes, the fatigue screen) and params/alloy-compromise-rule.json
(the lexicographic pick). This module carries them out; it changes none of them.

Chain, one level at a time (L0 3.5 mm; L1 and L2 refine spheres about every location studied on L0):

    head_stress.py thermal HP_WORK PARAMS_DIR OUT_DIR K [K ...]
        (cadsim image) the heat-path field of the ranking variant, solved again at each alloy
        conductivity K on the committed calibrated coefficients, kept at the head-alloy nodes
    head_stress.py solid BODY_DIR PARAMS_DIR OUT_DIR
        the reference surface: body occupancy minus guides and plugs, smoothed by the declared Gaussian (H21)
    head_stress.py remesh REFERENCE OUT_STL REPORT SIZE_MM [MAX_DIST_MM] [ZONES_JSON]
        (recon image, pymeshlab) isotropic remeshing, refinement spheres first
    head_stress.py tetmesh SURFACE OUT_NPZ REPORT SIZE_MAX_MM
        (cadsim image, Gmsh HXT) linear tetrahedra inside one level surface
    head_stress.py prepare TETS_NPZ PARAMS_DIR HP_WORK THERMAL_DIR OUT_NPZ REPORT
        (cadsim image) load faces, holds, and every candidate field interpolated at the vertices
    head_stress.py solve LEVEL_NPZ PARAMS_DIR OUT_NPZ REPORT [mumps|mumps-ooc|gamg] [BUDGET_GB]
        (DOLFINx image, mpirun) the unit cases on one stiffness: MUMPS Cholesky (stops after the analysis
        if the memory estimate exceeds the budget) or conjugate gradients on algebraic multigrid, which
        the head's levels use (record: solver); resumes at the first unsolved case
    head_stress.py witness OUT [SIZE_MM] [SOLVER]
        (DOLFINx image, mpirun) thick cylinder under pressure, heated ring, free block: closed forms
    head_stress.py screen PARAMS_DIR WORK OUT_DIR [THERMAL_DIR]
        on L0: the studied locations and the refinement zones; on three levels: the screen
    head_stress.py record PARAMS_DIR WORK WITNESS_DIR THERMAL_DIR RECORD [CROSSCHECK_DIR]
        the screen, the witness acceptance and the solver cross-check written to params/head-stress-screen.json
    head_stress.py render PARAMS_DIR WORK RECORD MEDIA_DIR
        (host, PyVista under xvfb with llvmpipe) media/head-stress.png and its provenance entry

A peak that keeps rising with refinement at a corner is reported as a singular corner, never as a
stress. Fatigue uses only the fatigue points of params/head-alloy-properties.json, read by straight
lines between published temperatures; no life is stated.

Nothing here is a measurement, a qualification or a release: the head needs professional review
(Wolfe Classics, by owner decision of 2026-11-22) and physical validation before any use.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

THERMAL_VARIANT = "published_loading_oil"
LOAD_CASE = "mechanical-load-case.json"


def load_case(params) -> dict:
    return json.loads((Path(params) / LOAD_CASE).read_text())


def components(params) -> dict:
    """Valves, guides and plugs about the fitted axes (assembly_thermal.build_components)."""

    import assembly_thermal as at

    params = Path(params)
    base = json.loads((params / "assembly-case.json").read_text())
    return at.build_components(base, json.loads((params / "feature-fits.json").read_text()))


def cavity_mask(points, comps) -> np.ndarray:
    """Volume the head alloy does not hold in the mechanical model: the pressed-in guides and the plugs.

    The seat inserts stay head alloy, as in the thermal screens (H05, H10): no insert outside diameter is
    acquired, and inserts one millimetre wider than the valve heads would already overlap at the valve bridge.
    """

    import assembly_thermal as at

    out = np.zeros(len(points), dtype=bool)
    for v in comps["valves"].values():
        out |= at.guide_mask(points, v)
    for p in comps["plugs"].values():
        out |= at.plug_mask(points, p)
    return out


# ---------------------------------------------------------------- the head alloy as a smooth solid

def solid(body_dir, params, out_dir) -> None:
    """Body occupancy minus the declared cavities, smoothed, and its 0.5 iso-surface: the reference surface.

    The 0.25 mm occupancy of the v2 body is a binary grid. Its marching-cubes surface is a staircase whose
    steps are re-entrant corners at the voxel scale: a stress peak on them would measure the grid. The
    indicator is therefore smoothed by a Gaussian of declared width before the iso-surface is taken, which
    keeps flat faces where they are and rounds every edge and corner. That rounding is a hypothesis of
    this screen (its id is in the load case): no corner radius of the head is acquired.
    """

    import pyvista as pv
    from scipy import ndimage

    body_dir, params, out_dir = Path(body_dir), Path(params), Path(out_dir)
    lc = load_case(params)
    geo = lc["geometry"]
    sigma_mm = float(geo["smoothing"]["sigma_mm"]["value"])
    block = int(geo["smoothing"]["reference_block"])
    comps = components(params)
    grid = json.loads((body_dir / "occupancy-grid.json").read_text())
    body = np.load(body_dir / grid["array"], mmap_mode="r")
    h = grid["pitch_mm"]
    shape = body.shape
    x = grid["x0"] + h * np.arange(shape[0])
    y = grid["y0"] + h * np.arange(shape[1])
    field = np.zeros(shape, dtype=np.float32)
    removed = 0
    for k0 in range(0, shape[2], 8):
        k1 = min(k0 + 8, shape[2])
        z = grid["z0"] + h * np.arange(k0, k1)
        slab = np.asarray(body[:, :, k0:k1]) > 0.5
        points = np.stack(np.meshgrid(x, y, z, indexing="ij"), axis=-1).reshape(-1, 3)
        cav = cavity_mask(points, comps).reshape(slab.shape)
        removed += int((slab & cav).sum())
        field[:, :, k0:k1] = slab & ~cav
    ndimage.gaussian_filter(field, sigma=sigma_mm / h, output=field, mode="constant", cval=0.0, truncate=3.0)
    sx, sy, sz = (s // block * block for s in shape)
    coarse = field[:sx, :sy, :sz].reshape(sx // block, block, sy // block, block, sz // block, block).mean(axis=(1, 3, 5))
    del field
    coarse = np.pad(coarse, 1, constant_values=0.0)
    hc = h * block
    origin = np.array([grid["x0"], grid["y0"], grid["z0"]]) + h * (block - 1) / 2.0 - hc
    image = pv.ImageData(dimensions=coarse.shape, spacing=(hc, hc, hc), origin=origin)
    image.point_data["f"] = coarse.ravel(order="F")
    surf = image.contour([0.5], scalars="f", method="flying_edges").triangulate().clean()
    parts = surf.connectivity("largest")
    faces = parts.faces.reshape(-1, 4)[:, 1:]
    import trimesh

    mesh = trimesh.Trimesh(np.asarray(parts.points, dtype=float), faces, process=True)
    if mesh.volume < 0:
        mesh.invert()
    out_dir.mkdir(parents=True, exist_ok=True)
    mesh.export(out_dir / "reference.stl")
    report = {"source_grid": str(body_dir / grid["array"]), "pitch_mm": h, "sigma_mm": sigma_mm,
              "reference_pitch_mm": hc, "iso_level": 0.5, "cavity_volume_removed_mm3": round(removed * h ** 3, 1),
              "triangles": int(len(mesh.faces)), "watertight": bool(mesh.is_watertight),
              "winding_consistent": bool(mesh.is_winding_consistent), "genus": int(round(1 - mesh.euler_number / 2)),
              "volume_mm3": round(float(mesh.volume), 1), "components_discarded": int(surf.connectivity("all").point_data["RegionId"].max())}
    (out_dir / "solid-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


# ---------------------------------------------------------------- thermal field, solved again

def thermal(hp_work, params, out_dir, *ks) -> None:
    """Solve the heat-path deck of the ranking variant at each conductivity and keep the head-alloy field.

    The mesh, the film groups and the joints are the prepared heat-path mesh (assembly_heat_paths.py
    prepare); the calibrated gas-side coefficients are the committed ones of the record. The solver
    run of 2026-11-20 kept no field, so the field is solved again; the peak must reproduce the record.
    """

    import assembly_heat_paths as ahp
    import sim_thermal

    hp_work, params, out_dir = Path(hp_work), Path(params), Path(out_dir)
    record = json.loads((params / "assembly-heat-paths.json").read_text())
    variant = record["variants"][THERMAL_VARIANT]
    prepared = json.loads((hp_work / "prepared.json").read_text())
    factor = {j: prepared["joints"][j]["area_factor"] for j in ahp.JOINTS if j in prepared["joints"]}
    npz = np.load(hp_work / "prepared.npz", allow_pickle=False)
    d = {k: npz[k] for k in ("joint", "group", "b_fid", "material", "split", "source", "xyz")}
    xyz = d["xyz"][d["source"]]
    node_mat = np.full(len(xyz), -1, dtype=np.int8)
    for i in range(len(ahp.MATERIALS)):
        node_mat[np.unique(d["split"][d["material"] == i])] = i
    alloy = np.flatnonzero(node_mat == 0)
    films = {name: (None if f is None else dict(f)) for name, f in variant["films"].items()}
    joints = {j: variant["joints_W_per_m2K"][j] * factor.get(j, 1.0) * 1.0e-6 for j in ahp.JOINTS}
    by_k = {r["alloy_conductivity_W_per_mK"]: r for r in variant["by_conductivity"]}
    out_dir.mkdir(parents=True, exist_ok=True)
    for k in (float(x) for x in ks):
        folder = out_dir / f"k{k:g}"
        folder.mkdir(parents=True, exist_ok=False)
        conductivity = {"alloy": k, **variant["conductivity_W_per_mK"]}
        ahp.write_job(folder / "head.inp", str(hp_work / "mesh.inc"), d, conductivity, films, joints)
        t0 = time.time()
        done = subprocess.run(["ccx", "-i", "head"], cwd=folder, capture_output=True, text=True,
                              env={"OMP_NUM_THREADS": "1", "CCX_NPROC_EQUATION_SOLVER": "1", "PATH": "/usr/bin:/bin"})
        (folder / "ccx.log").write_text(done.stdout[-20000:] + done.stderr[-20000:])
        if done.returncode or not (folder / "head.frd").exists():
            raise SystemExit(f"k{k:g}: ccx returned {done.returncode}")
        temps = sim_thermal.read_frd_temperatures(folder / "head.frd")
        for name in ("head.frd", "head.dat", "head.12d", "head.cvg", "head.sta"):
            (folder / name).unlink(missing_ok=True)
        if len(temps) != len(xyz):
            raise SystemExit(f"k{k:g}: {len(temps)} temperatures for {len(xyz)} nodes")
        t_alloy = temps[alloy]
        np.savez_compressed(folder / "alloy-field.npz", xyz=xyz[alloy].astype(np.float32),
                            temperature_C=t_alloy.astype(np.float32))
        recorded = by_k.get(k, {}).get("peak_C", {}).get("alloy")
        report = {"alloy_conductivity_W_per_mK": k, "alloy_nodes": int(len(alloy)),
                  "peak_alloy_C": round(float(t_alloy.max()), 2), "mean_alloy_C": round(float(t_alloy.mean()), 2),
                  "peak_alloy_at_mm": [round(float(x), 1) for x in xyz[alloy][int(np.argmax(t_alloy))]],
                  "recorded_peak_alloy_C": recorded,
                  "reproduces_record_within_C": None if recorded is None else round(abs(float(t_alloy.max()) - recorded), 3),
                  "ccx_s": round(time.time() - t0, 1)}
        (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report), flush=True)


def remesh(reference, out_stl, report, size_mm, max_dist_mm="0.2", zones_json="") -> None:
    """Isotropic remeshing of the reference surface (pymeshlab, recon image): one mesh level.

    Every vertex is reprojected onto the reference, and no edge collapse may leave it by more than the
    declared surface distance. ``zones_json`` lists refinement zones {"centre": [x, y, z], "radius_mm",
    "size_mm"}; the faces of each zone are remeshed first at its size (smallest size first), then the rest
    at ``size_mm``; the border of a zone is kept, so the levels nest.
    """

    import pymeshlab

    size = float(size_mm)
    zones = json.loads(Path(zones_json).read_text()) if zones_json else []
    max_dist = float(max_dist_mm)
    t0 = time.time()

    def within(zone_list):
        def test(c):
            out = np.zeros(len(c), dtype=bool)
            for z in zone_list:
                out |= np.linalg.norm(c - np.asarray(z["centre"]), axis=1) <= z["radius_mm"]
            return out
        return test

    def once(zone_list):
        ms = pymeshlab.MeshSet()
        ms.load_new_mesh(str(reference))

        def remesh_where(target, select):
            mm = ms.current_mesh()
            v, f = mm.vertex_matrix(), mm.face_matrix()
            if select is not None:
                chosen = select(v[f].mean(axis=1))
                if not chosen.any():
                    return
                ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v, face_matrix=f, f_scalar_array=chosen.astype(float)), "work")
                ms.compute_selection_by_condition_per_face(condselect="(fq > 0.5)")
            ms.meshing_isotropic_explicit_remeshing(iterations=8, adaptive=False, selectedonly=select is not None,
                                                    targetlen=pymeshlab.PureValue(target), featuredeg=60.0,
                                                    checksurfdist=True, maxsurfdist=pymeshlab.PureValue(max_dist),
                                                    reprojectflag=True)

        # Smallest size first, every zone of one size in one pass; each pass leaves out the faces of
        # smaller zones, already remeshed.
        ordered = sorted(zone_list, key=lambda z: z["size_mm"])
        for zsize in sorted({float(z["size_mm"]) for z in ordered}):
            same = [z for z in ordered if float(z["size_mm"]) == zsize]
            finer = [z for z in ordered if float(z["size_mm"]) < zsize]
            remesh_where(zsize, lambda c, sz=same, fz=finer: within(sz)(c) & ~within(fz)(c))
        remesh_where(size, (lambda c: ~within(ordered)(c)) if ordered else None)
        ms.meshing_remove_duplicate_vertices()
        ms.meshing_remove_unreferenced_vertices()
        ms.compute_selection_by_self_intersections_per_face()
        mm = ms.current_mesh()
        sel = mm.face_selection_array()
        return ms, mm.vertex_matrix()[mm.face_matrix()[sel]].mean(axis=1)

    # Where two faces cross (two close surfaces, an edge longer than the gap), the faces within 4 mm are
    # remeshed at half the size and the level is built again from the reference; the repairs are recorded.
    repairs = []
    for attempt in range(5):
        ms, crossing = once(zones + repairs)
        if not len(crossing):
            break
        for c in crossing:
            if not any(np.linalg.norm(c - np.asarray(r["centre"])) < 2.0 for r in repairs):
                repairs.append({"centre": [round(float(x), 2) for x in c], "radius_mm": 4.0,
                                "size_mm": round(min(size / 2.0, 1.0), 3), "why": "self-intersection repair"})
    topo = ms.get_topological_measures()
    ms.save_current_mesh(str(out_stl), binary=True)
    mm = ms.current_mesh()
    v, f = mm.vertex_matrix(), mm.face_matrix()
    edges = np.linalg.norm(v[f[:, [1, 2, 0]]] - v[f], axis=2).ravel()
    rep = {"reference": str(reference), "size_mm": size, "zones": zones, "repairs": repairs, "attempts": attempt + 1,
           "max_surface_distance_mm": max_dist, "faces": mm.face_number(),
           "edge_mm_p5_p50_p95": [round(float(x), 3) for x in np.percentile(edges, [5, 50, 95])],
           "boundary_edges": topo["boundary_edges"], "non_manifold_edges": topo["non_two_manifold_edges"],
           "genus": topo.get("genus"), "self_intersecting_faces": int(len(crossing)), "remesh_s": round(time.time() - t0, 1)}
    Path(report).write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps(rep))
    if len(crossing):
        raise SystemExit("self-intersections left after the repairs")


def tetmesh(surface, out_npz, report, size_max_mm) -> None:
    """Gmsh HXT tetrahedra inside a remeshed level surface (cadsim or DOLFINx image): linear tets, P1 geometry."""

    import gmsh

    t0 = time.time()
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("General.NumThreads", 4)
    gmsh.merge(str(surface))
    surf = gmsh.model.getEntities(2)
    loop = gmsh.model.geo.addSurfaceLoop([s[1] for s in surf])
    gmsh.model.geo.addVolume([loop])
    gmsh.model.geo.synchronize()
    gmsh.option.setNumber("Mesh.MeshSizeMax", float(size_max_mm))
    gmsh.option.setNumber("Mesh.MeshSizeMin", 0.1)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 1)
    gmsh.option.setNumber("Mesh.Algorithm3D", 10)
    gmsh.option.setNumber("Mesh.Optimize", 1)
    gmsh.model.mesh.generate(3)
    tag, nodes, _ = gmsh.model.mesh.getNodes()
    order = np.argsort(tag)
    tag = np.asarray(tag)[order]
    xyz = nodes.reshape(-1, 3)[order]
    etypes, etags, enodes = gmsh.model.mesh.getElements(3)
    i = list(etypes).index(4)
    tets = np.searchsorted(tag, np.asarray(enodes[i], dtype=np.int64).reshape(-1, 4))
    q = np.asarray(gmsh.model.mesh.getElementQualities(np.asarray(etags[i]).tolist(), "minSICN"))
    gmsh.finalize()
    used = np.unique(tets)
    remap = np.full(len(xyz), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    xyz, tets = xyz[used], remap[tets]
    p = xyz[tets]
    vol = np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), p[:, 3] - p[:, 0]) / 6.0
    flip = vol < 0
    tets[flip] = tets[flip][:, [0, 2, 1, 3]]
    pairs = np.sort(np.concatenate([tets[:, [a, b]] for a, b in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))]), axis=1)
    edges = np.unique(pairs[:, 0] * len(xyz) + pairs[:, 1])
    np.savez_compressed(out_npz, xyz=xyz, tets=tets.astype(np.int32))
    rep = {"surface": str(surface), "size_max_mm": float(size_max_mm), "nodes": int(len(xyz)), "tets": int(len(tets)),
           "edges": int(len(edges)), "p2_dofs": int(3 * (len(xyz) + len(edges))),
           "volume_mm3": round(float(np.abs(vol).sum()), 1), "minSICN_p1": round(float(np.percentile(q, 1)), 4),
           "share_minSICN_below_0p1": round(float((q < 0.1).mean()), 6), "min_minSICN": round(float(q.min()), 5),
           "mesh_s": round(time.time() - t0, 1)}
    Path(report).write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps(rep))


# ---------------------------------------------------------------- linear elasticity in DOLFINx: P2 tetrahedra

E_REF = 70000.0       # MPa: the modulus of every unit case; the stress of a force case does not depend on it
ALPHA_REF = 1.0e-5    # 1/K: the expansion of every thermal unit case; a thermal stress scales with E alpha
T_REF = 20.0          # degC: the strain-free temperature (assembly at room temperature)
REF_VERTICES = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
VOIGT = ((0, 0), (1, 1), (2, 2), (0, 1), (1, 2), (0, 2))     # xx yy zz xy yz xz


class Elastic:
    """Small-strain isotropic elasticity on P1-geometry tetrahedra with quadratic displacement.

    One stiffness, factorised once; unit load cases are right-hand sides: pressures and tractions on
    tagged boundary faces, a thermal strain from a nodal temperature field, zero displacement on
    tagged faces and at named vertices. Stresses are returned at the vertices, averaged over the cells
    that share a vertex with the cell volume as weight.
    """

    def __init__(self, xyz, tets, faces, face_group, n_groups, nu, solver="mumps", log=None):
        from mpi4py import MPI
        from petsc4py import PETSc
        import basix.ufl
        import ufl
        from dolfinx import fem, graph, io, mesh as dmesh
        import dolfinx.fem.petsc as fpetsc

        self.MPI, self.PETSc, self.fem, self.fpetsc, self.ufl = MPI, PETSc, fem, fpetsc, ufl
        self.comm = comm = MPI.COMM_WORLD
        self.rank = comm.rank
        t_start = time.time()
        self.log = log or (lambda msg: print(f"[{time.time() - t_start:8.1f} s] {msg}", flush=True) if comm.rank == 0 else None)
        self.n_nodes = len(xyz) if self.rank == 0 else 0
        self.n_nodes = comm.bcast(self.n_nodes, root=0)
        element = basix.ufl.element("Lagrange", "tetrahedron", 1, shape=(3,))
        cells = np.asarray(tets, dtype=np.int64) if self.rank == 0 else np.zeros((0, 4), dtype=np.int64)
        points = np.asarray(xyz, dtype=np.float64) if self.rank == 0 else np.zeros((0, 3))
        self.mesh = msh = dmesh.create_mesh(comm, cells, element, points)
        tdim = 3
        msh.topology.create_connectivity(tdim - 1, tdim)
        msh.topology.create_connectivity(tdim, 0)
        msh.topology.create_connectivity(0, tdim)
        cmap = msh.topology.index_map(tdim)
        self.nc_owned = cmap.size_local
        self.nc_local = cmap.size_local + cmap.num_ghosts
        self.gmap = np.asarray(msh.geometry.input_global_indices, dtype=np.int64)
        self.geo = np.asarray(msh.geometry.dofmaps[0][:self.nc_local])
        self.cell_vertex = np.asarray(msh.topology.connectivity(tdim, 0).array, dtype=np.int32).reshape(-1, 4)[:self.nc_local]

        # boundary faces by input vertex ids -> local facet tags
        f_in = np.asarray(faces, dtype=np.int64) if self.rank == 0 else np.zeros((0, 3), dtype=np.int64)
        v_in = np.asarray(face_group, dtype=np.int32) if self.rank == 0 else np.zeros(0, dtype=np.int32)
        ent, val = io.distribute_entity_data(msh, tdim - 1, f_in, v_in)
        self.tags = dmesh.meshtags_from_entities(msh, tdim - 1, graph.adjacencylist(ent.astype(np.int32)),
                                                 np.asarray(val, dtype=np.int32))
        self.V = V = fem.functionspace(msh, ("Lagrange", 2, (3,)))
        self.S = S = fem.functionspace(msh, ("Lagrange", 1))
        sd = np.asarray(S.dofmap.list[:self.nc_local])
        n_s = S.dofmap.index_map.size_local + S.dofmap.index_map.num_ghosts
        self.s_in = np.full(n_s, -1, dtype=np.int64)
        self.s_in[sd.ravel()] = self.gmap[self.geo.ravel()]
        assert (self.s_in >= 0).all()
        self.T = fem.Function(S)
        self.T.x.array[:] = T_REF
        self.alpha = fem.Constant(msh, 0.0)
        self.p = [fem.Constant(msh, 0.0) for _ in range(n_groups + 1)]
        self.q = [fem.Constant(msh, np.zeros(3)) for _ in range(n_groups + 1)]
        mu = E_REF / (2.0 * (1.0 + nu))
        lam = E_REF * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
        eye = ufl.Identity(3)

        def eps(w):
            return ufl.sym(ufl.grad(w))

        def sig(w):
            return 2.0 * mu * eps(w) + lam * ufl.tr(eps(w)) * eye

        u, v = ufl.TrialFunction(V), ufl.TestFunction(V)
        self.u = fem.Function(V)
        th = (3.0 * lam + 2.0 * mu) * self.alpha * (self.T - T_REF) * eye
        n = ufl.FacetNormal(msh)
        ds = ufl.Measure("ds", domain=msh, subdomain_data=self.tags)
        dx = ufl.Measure("dx", domain=msh)
        L = ufl.inner(th, eps(v)) * dx
        for g in range(1, n_groups + 1):
            L += ufl.inner(-self.p[g] * n + self.q[g], v) * ds(g)
        self.a = fem.form(ufl.inner(sig(u), eps(v)) * dx)
        self.L = fem.form(L)
        self.x_stress = fem.Expression(sig(self.u) - th, REF_VERTICES)
        self.bcs = []
        self.solver = solver

    def local_vertex(self, input_ids):
        """Local vertex entities of the given input vertices that this process holds."""

        want = np.asarray(input_ids, dtype=np.int64)
        hit = np.isin(self.gmap[self.geo], want)
        return np.unique(self.cell_vertex[hit]).astype(np.int32)

    def fix(self, face_groups=(), component_faces=(), vertices=()):
        """Zero displacement: ``component_faces`` = [(component, group)], ``vertices`` = [(input id, components)]."""

        fem = self.fem
        V = self.V
        zero = self.PETSc.ScalarType(0.0)
        for c, g in component_faces:
            facets = self.tags.find(g)
            dofs = fem.locate_dofs_topological(V.sub(c), 2, facets)
            self.bcs.append(fem.dirichletbc(zero, dofs, V.sub(c)))
        for node, comps in vertices:
            ents = self.local_vertex([node])
            for c in comps:
                dofs = fem.locate_dofs_topological(V.sub(c), 0, ents)
                self.bcs.append(fem.dirichletbc(zero, dofs, V.sub(c)))

    def factorise(self, budget_mb=None):
        """MUMPS Cholesky (METIS ordering in serial, PT-Scotch in parallel), or conjugate gradients on
        algebraic multigrid with the rigid-body modes as near null space (``solver = "gamg"``).

        MUMPS runs in two phases called through the PETSc library itself (petsc4py does not expose the
        symbolic phase): the analysis, whose memory estimate (INFOG 16 and 17) is recorded and checked
        against ``budget_mb`` before the factorisation allocates anything; then the factorisation.
        If 1.5 times the in-core estimate exceeds the budget but 1.5 times the out-of-core estimate (INFOG 26
        and 27: the factors are written to disk, MUMPS_OOC_TMPDIR) fits, the factorisation runs out of core:
        the same factors, held on disk. ``solver = "mumps-ooc"`` forces that mode (for the witness). A level
        whose estimates both exceed the budget stops with ``self.over_budget`` set and no factor.
        """

        PETSc, fpetsc = self.PETSc, self.fpetsc
        t0 = time.time()
        self.A = fpetsc.assemble_matrix(self.a, bcs=self.bcs)
        self.A.assemble()
        self.dofs = self.V.dofmap.index_map.size_global * 3
        self.log(f"assembled {self.dofs} dofs in {time.time() - t0:.1f} s")
        self.over_budget = False
        self.mumps = None
        opts = PETSc.Options()
        if self.solver.startswith("mumps"):
            import ctypes

            # Sequential analysis with METIS on every process count: the same ordering and fill whatever the
            # number of processes (a parallel PT-Scotch analysis gave 1.6 times the fill on the witness).
            opts["mat_mumps_icntl_28"] = 1
            opts["mat_mumps_icntl_7"] = 5
            opts["mat_mumps_icntl_14"] = 50
            self.A.setOption(PETSc.Mat.Option.SPD, True)
            lib_path = next(line.split()[-1] for line in open("/proc/self/maps") if "libpetsc.so" in line)
            lib = ctypes.CDLL(lib_path, mode=ctypes.RTLD_GLOBAL)
            pc = PETSc.PC().create(self.comm)
            pc.setOperators(self.A)
            pc.setType("cholesky")
            pc.setFactorSolverType("mumps")
            pc.setFactorSetUpSolverType()
            self.F = F = pc.getFactorMatrix()
            self._pc = pc
            handle = lambda m: ctypes.c_void_p(m.handle)
            t1 = time.time()
            err = lib.MatCholeskyFactorSymbolic(handle(F), handle(self.A), None, None)
            assert err == 0 and F.getMumpsInfog(1) >= 0, (err, F.getMumpsInfog(1), F.getMumpsInfog(2))
            entries = F.getMumpsInfog(3)
            self.mumps = {"analysis_s": round(time.time() - t1, 1),
                          "estimated_factor_entries": int(entries if entries >= 0 else -entries * 1_000_000),
                          "estimated_MB_in_core_max_process": int(F.getMumpsInfog(16)),
                          "estimated_MB_in_core_all_processes": int(F.getMumpsInfog(17)),
                          "estimated_MB_out_of_core_max_process": int(F.getMumpsInfog(26)),
                          "estimated_MB_out_of_core_all_processes": int(F.getMumpsInfog(27)),
                          "estimated_flops": float(F.getMumpsRinfog(1)),
                          "workspace_relaxation_percent": 50,
                          "ordering": "METIS, sequential analysis"}
            self.log(f"mumps analysis: {self.mumps}")
            ooc = self.solver == "mumps-ooc"
            if budget_mb is not None and self.mumps["estimated_MB_in_core_all_processes"] * 1.5 > float(budget_mb):
                if self.mumps["estimated_MB_out_of_core_all_processes"] * 1.5 > float(budget_mb):
                    self.over_budget = True
                    self.factor_s = time.time() - t0
                    return
                ooc = True
            self.mumps["out_of_core"] = ooc
            if ooc:
                F.setMumpsIcntl(22, 1)
                self.mumps["ooc_tmpdir"] = __import__("os").environ.get("MUMPS_OOC_TMPDIR")
            t1 = time.time()
            err = lib.MatCholeskyFactorNumeric(handle(F), handle(self.A), None)
            assert err == 0 and F.getMumpsInfog(1) >= 0, (err, F.getMumpsInfog(1), F.getMumpsInfog(2))
            entries = F.getMumpsInfog(29)
            self.mumps.update({"factorisation_s": round(time.time() - t1, 1),
                               "factor_entries": int(entries if entries >= 0 else -entries * 1_000_000),
                               "MB_in_core_max_process": int(F.getMumpsInfog(18)),
                               "MB_in_core_all_processes": int(F.getMumpsInfog(19))})
            self.factor_s = time.time() - t0
            self.log(f"mumps factorised: {self.mumps}")
            return
        self.ksp = ksp = PETSc.KSP().create(self.comm)
        ksp.setOperators(self.A)
        pc = ksp.getPC()
        ksp.setType("cg")
        ksp.setTolerances(rtol=1.0e-10, atol=1.0e-30, max_it=5000)
        ksp.setNormType(PETSc.KSP.NormType.UNPRECONDITIONED)     # stop on |b - A x| / |b|, the residual recorded
        pc.setType("gamg")
        opts["pc_gamg_threshold"] = 0.01
        opts["mg_levels_ksp_type"] = "chebyshev"
        opts["mg_levels_pc_type"] = "jacobi"
        opts["mg_levels_ksp_max_it"] = 3
        x = self.V.tabulate_dof_coordinates()
        own = self.V.dofmap.index_map.size_local
        modes = []
        for k in range(6):
            vec = self.A.createVecLeft()
            block = np.zeros((own, 3))
            xo = x[:own]
            if k < 3:
                block[:, k] = 1.0
            else:
                i, j = [(1, 2), (2, 0), (0, 1)][k - 3]
                block[:, i], block[:, j] = -xo[:, j], xo[:, i]
            vec.setArray(block.ravel())
            vec.assemble()
            modes.append(vec)
        for i, v in enumerate(modes):
            for w in modes[:i]:
                v.axpy(-v.dot(w), w)
            v.normalize()
        self.A.setNearNullSpace(PETSc.NullSpace().create(vectors=modes, comm=self.comm))
        ksp.setFromOptions()
        ksp.setUp()
        self.factor_s = time.time() - t0
        self.log(f"{self.solver}: set up {self.dofs} dofs in {self.factor_s:.1f} s")

    def set_temperature(self, by_input_node):
        self.T.x.array[:] = np.asarray(by_input_node)[self.s_in]

    def solve(self, pressures=None, tractions=None, thermal=False):
        """One unit case: pressures {group: MPa}, tractions {group: vector MPa}, thermal strain on or off."""

        PETSc, fpetsc = self.PETSc, self.fpetsc
        for c in self.p:
            c.value = 0.0
        for c in self.q:
            c.value = np.zeros(3)
        for g, val in (pressures or {}).items():
            self.p[g].value = float(val)
        for g, val in (tractions or {}).items():
            self.q[g].value = np.asarray(val, dtype=float)
        self.alpha.value = ALPHA_REF if thermal else 0.0
        b = fpetsc.assemble_vector(self.L)
        fpetsc.apply_lifting(b, [self.a], bcs=[self.bcs])
        b.ghostUpdate(addv=PETSc.InsertMode.ADD, mode=PETSc.ScatterMode.REVERSE)
        fpetsc.set_bc(b, self.bcs)
        t0 = time.time()
        self.last_its = None
        if self.solver.startswith("mumps"):
            self.F.solve(b, self.u.x.petsc_vec)
            assert self.F.getMumpsInfog(1) >= 0, self.F.getMumpsInfog(1)
        else:
            self.ksp.solve(b, self.u.x.petsc_vec)
            assert self.ksp.getConvergedReason() > 0, self.ksp.getConvergedReason()
            self.last_its = int(self.ksp.getIterationNumber())
        self.u.x.scatter_forward()
        r = b.copy()
        self.A.mult(self.u.x.petsc_vec, r)
        r.axpy(-1.0, b)
        rel = r.norm() / max(b.norm(), 1e-300)
        b.destroy()
        r.destroy()
        return time.time() - t0, rel

    def vertex_stress(self):
        """Six stress components at every input vertex (rank 0; None elsewhere), volume-weighted over cells."""

        cells = np.arange(self.nc_owned, dtype=np.int32)
        vals = self.x_stress.eval(self.mesh, cells).reshape(len(cells), 4, 3, 3)
        six = np.stack([vals[:, :, i, j] for i, j in VOIGT], axis=-1)            # (cells, 4, 6)
        x = self.mesh.geometry.x[self.geo[:self.nc_owned]]
        vol = np.abs(np.einsum("ij,ij->i", np.cross(x[:, 1] - x[:, 0], x[:, 2] - x[:, 0]), x[:, 3] - x[:, 0])) / 6.0
        ids = self.gmap[self.geo[:self.nc_owned]]
        parts = self.comm.gather((ids, six.astype(np.float64), vol), root=0)
        if self.rank:
            return None
        acc = np.zeros((self.n_nodes, 6))
        wsum = np.zeros(self.n_nodes)
        for ids, six, vol in parts:
            w = np.repeat(vol, 4)
            np.add.at(acc, ids.ravel(), six.reshape(-1, 6) * w[:, None])
            np.add.at(wsum, ids.ravel(), w)
        return acc / np.maximum(wsum, 1e-300)[:, None]

    def displacement_at(self, input_ids):
        """Displacement of the P2 field at given input vertices (rank 0)."""

        from dolfinx import geometry
        if self.rank == 0:
            pts = None
        out = []
        V1 = self.fem.functionspace(self.mesh, ("Lagrange", 1, (3,)))
        u1 = self.fem.Function(V1)
        u1.interpolate(self.u)
        vd = np.asarray(V1.dofmap.list[:self.nc_local])
        node_in = np.full(V1.dofmap.index_map.size_local + V1.dofmap.index_map.num_ghosts, -1, dtype=np.int64)
        node_in[vd.ravel()] = self.gmap[self.geo.ravel()]
        arr = u1.x.array.reshape(-1, 3)
        own = V1.dofmap.index_map.size_local
        sel = np.isin(node_in[:own], np.asarray(input_ids))
        parts = self.comm.gather((node_in[:own][sel], arr[:own][sel].copy()), root=0)
        if self.rank:
            return None
        got = {}
        for ids, vals in parts:
            for i, val in zip(ids, vals):
                got[int(i)] = val
        return np.array([got[int(i)] for i in input_ids])


def von_mises(s):
    s = np.asarray(s)
    return np.sqrt(0.5 * ((s[..., 0] - s[..., 1]) ** 2 + (s[..., 1] - s[..., 2]) ** 2 + (s[..., 2] - s[..., 0]) ** 2)
                   + 3.0 * (s[..., 3] ** 2 + s[..., 4] ** 2 + s[..., 5] ** 2))


def principal(s):
    """Largest and smallest principal stresses of Voigt rows (xx yy zz xy yz xz)."""

    s = np.asarray(s)
    m = np.empty(s.shape[:-1] + (3, 3))
    for k, (i, j) in enumerate(VOIGT):
        m[..., i, j] = s[..., k]
        m[..., j, i] = s[..., k]
    w = np.linalg.eigvalsh(m)
    return w[..., -1], w[..., 0]


def boundary_faces(tets):
    """Faces that belong to one tetrahedron, oriented outward."""

    t = np.asarray(tets, dtype=np.int64)
    local = ((1, 2, 3), (0, 3, 2), (0, 1, 3), (0, 2, 1))       # outward for a positively oriented tet
    f = np.concatenate([t[:, list(l)] for l in local])
    key = np.sort(f, axis=1)
    _, inverse, counts = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    return f[counts[inverse.ravel()] == 1]


def face_geometry(xyz, faces):
    p = xyz[faces]
    cr = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    area = 0.5 * np.linalg.norm(cr, axis=1)
    return p.mean(axis=1), cr / np.maximum(2.0 * area, 1e-300)[:, None], area


# ---------------------------------------------------------------- one mesh level: load faces, holds, temperatures

GROUPS = ("support", "nut_x_minus_y_minus", "nut_x_minus_y_plus", "nut_x_plus_y_minus", "nut_x_plus_y_plus",
          "chamber", "seat_inlet", "seat_exhaust", "guide_inlet", "guide_exhaust", "thread_plug_x_plus",
          "thread_plug_x_minus")
STUDS = ("stud_x_minus_y_minus", "stud_x_minus_y_plus", "stud_x_plus_y_minus", "stud_x_plus_y_plus")


def stud_seats(params) -> list:
    """Axis and nut-seat level of each head stud, from the fitted passages and counterbores (feature-fits.json)."""

    fits = {r["id"]: r["fit"] for r in json.loads((Path(params) / "feature-fits.json").read_text())["regions"]}
    out = []
    for s in STUDS:
        cb, ps = fits[f"{s}_counterbore"], fits[f"{s}_passage"]
        d = np.asarray(cb["axis_direction"], dtype=float)
        ends = [np.asarray(cb["axis_point"]) + t * d for t in cb["station_range_mm"]]
        floor = min(ends, key=lambda e: e[2])
        out.append({"stud": s, "axis_xy": [float(floor[0]), float(floor[1])], "floor_z_mm": float(floor[2]),
                    "passage_radius_mm": 0.5 * ps["diameter_mm"], "counterbore_radius_mm": 0.5 * cb["diameter_mm"]})
    return out


def classify_faces(xyz, faces, params) -> tuple:
    """Group of every boundary face (index into GROUPS + 1; 0 = free surface) and the rule values used."""

    import assembly_thermal as at

    lc = load_case(params)
    hold = lc["holds"]
    comps = components(params)
    c, n, area = face_geometry(xyz, faces)
    group = np.zeros(len(faces), dtype=np.int32)
    rho0 = np.hypot(c[:, 0], c[:, 1])
    z_floor, r_bore, r_collar = (hold["register_floor_z_mm"]["value"], hold["bore_radius_mm"]["value"],
                                 hold["collar_radius_mm"]["value"])
    support = (np.abs(c[:, 2] - z_floor) < 0.75) & (n[:, 2] < -0.9) & (rho0 > r_bore + 0.3) & (rho0 < r_collar - 0.3)
    group[support] = GROUPS.index("support") + 1
    r_nut = 0.5 * lc["studs"]["nut_bearing_diameter_mm"]["value"]
    seats = stud_seats(params)
    for s in seats:
        rs = np.hypot(c[:, 0] - s["axis_xy"][0], c[:, 1] - s["axis_xy"][1])
        sel = (n[:, 2] > 0.9) & (rs > s["passage_radius_mm"] + 0.25) & (rs < r_nut) & (np.abs(c[:, 2] - s["floor_z_mm"]) < 2.0)
        group[sel & (group == 0)] = GROUPS.index("nut_" + s["stud"][5:]) + 1
    chamber = (rho0 < r_bore - 0.3) & (c[:, 2] > z_floor - 0.5) & (c[:, 2] < lc["gas"]["chamber_z_max_mm"]["value"]) & (n[:, 2] < 0.3)
    behind = np.zeros(len(faces), dtype=bool)
    for name, v in comps["valves"].items():
        d = np.asarray(v["direction"])
        t, rho = at.axis_coordinates(c, v["origin"], d)
        behind |= (rho < v["r_head"] + 0.3) & (t > v["t_face"] - 1.0)
        radial = (c - np.asarray(v["origin"]) - np.outer(t, d)) / np.maximum(rho, 1e-9)[:, None]
        seat = ((rho > v["r_throat"] - 0.5) & (rho < v["r_head"] + 0.3) & (t > v["t_face"] - 1.0) & (t < v["t_inner"] + 1.5)
                & (n @ d < -0.2) & (np.einsum("ij,ij->i", n, radial) < 0.0))
        group[seat & (group == 0)] = GROUPS.index(f"seat_{v['role']}") + 1
        g0, g1 = v["guide_stations"]
        guide = (np.abs(rho - v["r_guide"]) < 0.6) & (t > g0 + 0.5) & (t < g1 - 0.5) & (np.einsum("ij,ij->i", n, radial) < -0.7)
        group[guide & (group == 0)] = GROUPS.index(f"guide_{v['role']}") + 1
    for name, p in comps["plugs"].items():
        d = np.asarray(p["direction"])
        t, rho = at.axis_coordinates(c, p["origin"], d)
        behind |= (rho < p["r_thread"] + 1.5) & (t > p["t_tip"] - 1.5)
        radial = (c - np.asarray(p["origin"]) - np.outer(t, d)) / np.maximum(rho, 1e-9)[:, None]
        thread = (np.abs(rho - p["r_thread"]) < 0.7) & (t > p["t_tip"]) & (t < p["t_seat"]) & (np.einsum("ij,ij->i", n, radial) < -0.7)
        group[thread & (group == 0)] = GROUPS.index(f"thread_{name}") + 1
    group[chamber & ~behind & (group == 0)] = GROUPS.index("chamber") + 1
    areas = {g: round(float(area[group == i + 1].sum()), 1) for i, g in enumerate(GROUPS)}
    return group, areas, seats, comps


def barycentric_field(points, nodes, tets, values):
    """Linear interpolation of a nodal field of a tetrahedral mesh; points outside every tet take the
    value of the nearest node that carries a value (NaN marks a node without one). Returns (values, share
    of points outside, distances of those points to the node they took)."""

    from scipy.spatial import cKDTree

    cen = nodes[tets].mean(axis=1)
    tree = cKDTree(cen)
    out = np.full(len(points), np.nan)
    _, cand = tree.query(points, k=12)
    for j in range(cand.shape[1]):
        todo = np.isnan(out)
        if not todo.any():
            break
        tt = tets[cand[todo, j]]
        p = nodes[tt]
        m = np.stack([p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], p[:, 3] - p[:, 0]], axis=2)
        lam = np.linalg.solve(m, (points[todo] - p[:, 0])[:, :, None])[:, :, 0]
        bary = np.column_stack([1.0 - lam.sum(axis=1), lam])
        inside = (bary > -1e-6).all(axis=1)
        idx = np.flatnonzero(todo)[inside]
        out[idx] = (bary[inside] * values[tt[inside]]).sum(axis=1)
    miss = np.isnan(out)
    dist = np.zeros(0)
    if miss.any():
        valid = np.flatnonzero(np.isfinite(values))
        dist, near = cKDTree(nodes[valid]).query(points[miss])
        out[miss] = values[valid[near]]
    return out, float(miss.mean()), dist


def prepare_level(tets_npz, params, hp_work, thermal_dir, out_npz, report) -> None:
    """Load faces, holds and the temperature of every candidate field at the vertices of one mesh level."""

    import assembly_heat_paths as ahp

    d = np.load(tets_npz)
    xyz, tets = d["xyz"], d["tets"].astype(np.int64)
    faces = boundary_faces(tets)
    group, areas, seats, comps = classify_faces(xyz, faces, params)
    lc = load_case(params)
    hold = lc["holds"]
    r_mid = 0.5 * (hold["bore_radius_mm"]["value"] + hold["collar_radius_mm"]["value"])
    sup_nodes = np.unique(faces[group == GROUPS.index("support") + 1])
    pick = lambda q: int(sup_nodes[np.argmin(np.linalg.norm(xyz[sup_nodes] - np.asarray(q), axis=1))])
    z_floor = hold["register_floor_z_mm"]["value"]
    a_node, b_node = pick((r_mid, 0.0, z_floor)), pick((-r_mid, 0.0, z_floor))
    # temperatures: the heat-path field of each conductivity, interpolated in the head-alloy tetrahedra
    hp = np.load(Path(hp_work) / "prepared.npz", allow_pickle=False)
    split, material, source = hp["split"], hp["material"], hp["source"]
    hx = hp["xyz"][source]
    alloy_tets = split[material == ahp.MATERIALS.index("alloy")].astype(np.int64)
    fields, outside = {}, {}
    for folder in sorted(Path(thermal_dir).glob("k*")):
        f = np.load(folder / "alloy-field.npz")
        full = np.full(len(hx), np.nan)
        node_mat = np.full(len(hx), -1, dtype=np.int8)
        for i in range(len(ahp.MATERIALS)):
            node_mat[np.unique(split[material == i])] = i
        alloy = np.flatnonzero(node_mat == 0)
        assert np.allclose(hx[alloy], f["xyz"], atol=1e-3)
        full[alloy] = f["temperature_C"]
        # tets of the alloy whose nodes are all alloy nodes carry a field everywhere
        ok = ~np.isnan(full[alloy_tets]).any(axis=1)
        vals, miss, dist = barycentric_field(xyz, hx, alloy_tets[ok], full)
        assert np.isfinite(vals).all()
        fields[folder.name] = vals.astype(np.float32)
        outside[folder.name] = {"share": round(miss, 5), "distance_to_nearest_alloy_node_mm_p50_p95_max":
                                [round(float(x), 3) for x in (np.percentile(dist, [50, 95]).tolist() + [dist.max()])] if len(dist) else None}
    np.savez_compressed(out_npz, xyz=xyz, tets=tets.astype(np.int32), faces=faces.astype(np.int32), group=group,
                        hold_a=a_node, hold_b=b_node, **{f"T_{k}": v for k, v in fields.items()})
    rep = {"tets_npz": str(tets_npz), "vertices": int(len(xyz)), "tets": int(len(tets)), "boundary_faces": int(len(faces)),
           "group_area_mm2": areas, "studs": seats, "hold_vertices": {"a": xyz[a_node].round(3).tolist(), "b": xyz[b_node].round(3).tolist()},
           "fields": {k: {"min_C": round(float(v.min()), 2), "max_C": round(float(v.max()), 2), "mean_C": round(float(v.mean()), 2),
                          "vertices_outside_the_thermal_alloy": outside[k]} for k, v in fields.items()},
           "hp_work": str(hp_work), "thermal_dir": str(thermal_dir)}
    Path(report).write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps(rep, indent=1))


def memory_receipt(comm) -> dict:
    """Peak resident memory of every process (getrusage) and the container's cgroup peak, if readable."""

    import resource

    rss = comm.gather(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, root=0)
    out = None
    if comm.rank == 0:
        out = {"max_rss_MB_per_process": [round(x, 1) for x in rss], "max_rss_MB_sum": round(sum(rss), 1)}
        for name in ("/sys/fs/cgroup/memory.peak", "/sys/fs/cgroup/memory/memory.max_usage_in_bytes"):
            try:
                out["cgroup_peak_MB"] = round(int(Path(name).read_text().split()[0]) / 2 ** 20, 1)
                break
            except (OSError, ValueError):
                continue
    return out


def net_force(faces_xyz, faces, group, pressures=None, tractions=None) -> list:
    """Resultant of the applied surface loads of one unit case, N (MPa x mm2)."""

    c, n, area = face_geometry(faces_xyz, faces)
    total = np.zeros(3)
    for g, p in (pressures or {}).items():
        sel = group == g
        total += -float(p) * (n[sel] * area[sel, None]).sum(axis=0)
    for g, q in (tractions or {}).items():
        total += np.asarray(q) * float(area[group == g].sum())
    return [round(float(x), 2) for x in total]


def solve_level(level_npz, params, out_npz, report, solver="mumps", budget_gb="") -> None:
    """Unit cases on one mesh level (DOLFINx, MPI): stud force, gas pressure, guide fits, each thermal field.

    Each unit case is written as soon as it is solved (``OUT.partial.npz``, renamed to ``OUT`` when all are
    done), so a run that is stopped resumes at the first missing case; the factorisation is repeated.
    ``budget_gb``: the run stops after the MUMPS analysis, before the factorisation allocates, if 1.5 times
    the estimated in-core memory of all processes exceeds it (``"stopped"`` in the report, exit code 3).
    """

    from mpi4py import MPI

    comm = MPI.COMM_WORLD
    t0 = time.time()
    lc = load_case(params)
    out_npz, report = Path(out_npz), Path(report)
    partial = out_npz.with_name(out_npz.name.replace(".npz", ".partial.npz"))
    data, done, rep = None, {}, {}
    if comm.rank == 0:
        d = np.load(level_npz)
        data = {k: d[k] for k in d.files}
        if out_npz.exists():
            done = {k: v for k, v in np.load(out_npz).items()}
        elif partial.exists():
            done = {k: v for k, v in np.load(partial).items()}
        if report.exists():
            rep = json.loads(report.read_text())
    meta = comm.bcast(None if data is None else {"hold_a": int(data["hold_a"]), "hold_b": int(data["hold_b"]),
                                                  "fields": sorted(k for k in data if k.startswith("T_")),
                                                  "done": sorted(done)}, root=0)
    xyz = data["xyz"] if data else None
    el = Elastic(xyz, data["tets"] if data else None, data["faces"] if data else None, data["group"] if data else None,
                 len(GROUPS), float(lc["material_model"]["poisson_ratio"]["value"]), solver=solver)
    gi = {g: i + 1 for i, g in enumerate(GROUPS)}
    el.fix(component_faces=[(2, gi["support"])], vertices=[(meta["hold_a"], (0, 1)), (meta["hold_b"], (1,))])
    el.factorise(budget_mb=float(budget_gb) * 1024.0 if budget_gb else None)
    # face areas and projections on rank 0, for the unit loads
    loads = None
    if comm.rank == 0:
        comps = components(params)
        c, n, area = face_geometry(data["xyz"], data["faces"])
        grp = data["group"]
        loads = {"stud": {}, "gas_p": {gi["chamber"]: 1.0}, "gas_q": {}}
        for s in STUDS:
            g = gi["nut_" + s[5:]]
            loads["stud"][g] = 1000.0 / float(area[grp == g].sum())         # 1 kN per stud, MPa on the seat
        for name, v in comps["valves"].items():
            g = gi[f"seat_{v['role']}"]
            sel = grp == g
            dvec = np.asarray(v["direction"])
            force = np.pi * v["r_seat"] ** 2                                # 1 MPa on the valve face inside the seat
            loads["gas_p"][g] = force / float((area[sel] * np.abs(n[sel] @ dvec)).sum())
        for name, p in comps["plugs"].items():
            g = gi[f"thread_{name}"]
            force = np.pi * p["r_thread"] ** 2
            loads["gas_q"][g] = (force / float(area[grp == g].sum()) * np.asarray(p["direction"])).tolist()
    loads = comm.bcast(loads, root=0)
    cases = [("stud_1kN_each", {"pressures": loads["stud"]}),
             ("gas_1MPa", {"pressures": loads["gas_p"], "tractions": loads["gas_q"]}),
             ("guide_fit_inlet_1MPa", {"pressures": {gi["guide_inlet"]: 1.0}}),
             ("guide_fit_exhaust_1MPa", {"pressures": {gi["guide_exhaust"]: 1.0}})]
    cases += [(f"thermal_{key[2:]}", {"thermal": key}) for key in meta["fields"]]
    if comm.rank == 0:
        rep.update({"level": str(level_npz), "processes": comm.size, "solver": solver, "dofs": int(el.dofs),
                    "factorise_s": round(el.factor_s, 1), "mumps": el.mumps, "unit_loads": loads,
                    "units": {"stud": "1 kN on each of the four nut seats", "gas": "1 MPa", "guide": "1 MPa on the bore",
                              "thermal": f"E {E_REF:g} MPa, alpha {ALPHA_REF:g} /K, from {T_REF:g} degC"},
                    "net_applied_force_N": {label: (net_force(data["xyz"], data["faces"], data["group"], kw.get("pressures"),
                                                              kw.get("tractions")) if "thermal" not in kw else [0.0, 0.0, 0.0])
                                            for label, kw in cases},
                    "net_force_note": "the in-plane part of a unit case's resultant is what the two point holds carry; "
                                      "the support takes the normal part"})
        rep.setdefault("cases", {})
        rep.setdefault("runs", []).append({"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
                                           "resumed_with": meta["done"]})
    if el.over_budget:
        if comm.rank == 0:
            rep["stopped"] = (f"MUMPS estimate {el.mumps['estimated_MB_in_core_all_processes']} MB in core for all processes; "
                              f"1.5 times that exceeds the budget of {float(budget_gb):g} GB: not factorised")
            rep["memory"] = memory_receipt(comm)
            report.write_text(json.dumps(rep, indent=2) + "\n")
            print(rep["stopped"], flush=True)
        else:
            memory_receipt(comm)
        comm.Barrier()
        raise SystemExit(3)
    for label, kw in cases:
        if label in meta["done"]:
            continue
        if "thermal" in kw:
            el.set_temperature(comm.bcast(data[kw["thermal"]] if data else None, root=0))
            s, rel = el.solve(thermal=True)
        else:
            s, rel = el.solve(**kw)
        sig = el.vertex_stress()
        if comm.rank == 0:
            done[label] = sig.astype(np.float32)
            rep["cases"][label] = {"solve_s": round(s, 2), "relative_residual": rel, "iterations": el.last_its}
            tmp = partial.with_name(partial.name + ".tmp.npz")
            np.savez_compressed(tmp, **done)
            tmp.replace(partial)
            rep["wall_s_this_run"] = round(time.time() - t0, 1)
            report.write_text(json.dumps(rep, indent=2) + "\n")
            el.log(f"{label}: solved in {s:.1f} s, relative residual {rel:.2e}, iterations {el.last_its}")
    mem = memory_receipt(comm)
    if comm.rank == 0:
        if partial.exists():
            partial.replace(out_npz)
        rep["memory"] = mem
        rep["wall_s_this_run"] = round(time.time() - t0, 1)
        rep["complete"] = sorted(done) == sorted(label for label, _ in cases)
        report.write_text(json.dumps(rep, indent=2) + "\n")
        print(json.dumps({k: v for k, v in rep.items() if k not in ("unit_loads",)}, indent=1), flush=True)


# ---------------------------------------------------------------- the screen: cases, locations, margins, rank

HOLD_EXCLUSION_MM = 5.0        # vertices this close to a point hold are left out of the peak search (see screen)
LOCATION_APART_MM = 15.0       # params/head-stress-convergence-rule.json
PEAK_RADIUS_MM = 3.0
ZONE_SPHERES = ((12.0, 1.75), (6.0, 0.875))     # L1, then L2: radius and size about each studied location
LAME_ALPHA = {"head": 23.0e-6, "insert": 12.0e-6}   # us5586530a, as the load case quotes it


def table(points, t):
    """Straight line between published temperatures; None outside them (never extrapolated)."""

    keys = sorted(float(k) for k in points)
    if not keys or t < keys[0] - 1e-9 or t > keys[-1] + 1e-9:
        return None
    vals = [float(points[f"{k:g}"]) if f"{k:g}" in points else float(points[str(int(k))]) for k in keys]
    return float(np.interp(t, keys, vals))


def quality_at(prop, t):
    """Data quality of a value read at temperature t: the worse of the two published points it lies between."""

    q = prop.get("quality")
    if not isinstance(q, dict):
        return q
    keys = sorted(float(k) for k in q)
    lo = max([k for k in keys if k <= t + 1e-9], default=keys[0])
    hi = min([k for k in keys if k >= t - 1e-9], default=keys[-1])
    return max(q[f"{lo:g}"], q[f"{hi:g}"])           # "Q2" > "Q1"


def loads_of(lc, overrides=None):
    o = overrides or {}
    st, gas = lc["studs"], lc["gas"]
    pre = o.get("preload_kN", st["preload_kN"]["value"])
    hot = pre * (1.0 + o.get("hot_force_factor", st["hot_force_factor"]["value"]))
    p = o.get("peak_pressure_MPa", gas["peak_pressure_MPa"]["value"])
    share = o.get("gas_load_share", st["gas_load_share"]["value"])
    gas_per_stud_kN = p * np.pi / 4.0 * gas["bore_mm"]["value"] ** 2 / 1000.0 / st["count"]["value"]
    return {"preload_kN": pre, "hot_kN": hot, "p_MPa": p, "firing_stud_kN": hot + share * gas_per_stud_kN,
            "gas_force_per_stud_kN": gas_per_stud_kN}


def thermal_scale(cand):
    """Factor from the thermal unit case (E_REF, ALPHA_REF) to the candidate's E alpha."""

    return cand["modulus_GPa"]["value"] * 1000.0 * cand["expansion_per_K"]["value"] / (E_REF * ALPHA_REF)


def case_tensors(U, cand, lc, overrides=None):
    """Cold assembly, hot assembled and hot firing stress (Voigt rows) of one candidate."""

    L = loads_of(lc, overrides)
    scale = thermal_scale(cand)
    th = U[f"thermal_k{cand['field_conductivity_W_per_mK']:g}"]
    cold = L["preload_kN"] * U["stud_1kN_each"]
    hot0 = L["hot_kN"] * U["stud_1kN_each"] + scale * th
    hot1 = L["firing_stud_kN"] * U["stud_1kN_each"] + scale * th + L["p_MPa"] * U["gas_1MPa"]
    return cold, hot0, hot1


def pick_locations(xyz, vm, allowed, n=3):
    """The vertex of highest von Mises, then the highest farther than 15 mm from every one taken, n times."""

    order = np.argsort(-np.where(allowed, vm, -np.inf))
    out = []
    for i in order:
        if not allowed[i]:
            break
        if all(np.linalg.norm(xyz[i] - xyz[j]) > LOCATION_APART_MM for j in out):
            out.append(int(i))
        if len(out) == n:
            break
    return out


def status_of(p):
    """Convergence class of a peak read on L0, L1, L2 (params/head-stress-convergence-rule.json, status)."""

    p0, p1, p2 = p
    d01, d12 = p1 - p0, p2 - p1
    slope = float(np.log(p2 / p1) / np.log(2.0)) if p1 > 0 and p2 > 0 else None
    if d01 > 0 and d12 > 0 and d12 >= 0.7 * d01:
        s = "diverging"
    elif abs(d12) <= 0.05 * p2 and abs(d12) <= 0.5 * abs(d01):
        s = "converged"
    else:
        s = "not_converged"
    return {"status": s, "d01_MPa": round(d01, 2), "d12_MPa": round(d12, 2), "log_log_slope": None if slope is None else round(slope, 3),
            "rising": bool(d12 > 0)}


def support_check(lv, sig):
    """Normal stress on the support faces (tension positive), from face-averaged vertex stresses."""

    sel = lv["group"] == GROUPS.index("support") + 1
    f = lv["faces"][sel]
    c, n, area = face_geometry(lv["xyz"], f)
    s = sig[f].mean(axis=1)
    m = np.zeros((len(s), 3, 3))
    for k, (i, j) in enumerate(VOIGT):
        m[:, i, j] = s[:, k]
        m[:, j, i] = s[:, k]
    sn = np.einsum("fi,fij,fj->f", n, m, n)
    return {"support_area_mm2": round(float(area.sum()), 1), "share_of_area_in_tension": round(float(area[sn > 0].sum() / area.sum()), 4),
            "largest_tension_MPa": round(float(sn.max()), 2), "net_normal_force_kN": round(float((sn * area).sum()) / 1000.0, 3),
            "sign": "net force of the support on the head along the outward normal: negative = compression (the barrel pushes), positive = the support pulls"}


def read_levels(work):
    work = Path(work)
    levels = []
    for name in ("L0", "L1", "L2"):
        if not (work / f"unit-{name}.npz").exists():
            break
        lv = np.load(work / f"level-{name}.npz")
        un = np.load(work / f"unit-{name}.npz")
        levels.append({"name": name, "xyz": lv["xyz"].astype(np.float64), "faces": lv["faces"], "group": lv["group"], "tets": lv["tets"],
                       "holds": [int(lv["hold_a"]), int(lv["hold_b"])], "T": {k[2:]: lv[k] for k in lv.files if k.startswith("T_")},
                       "U": {k: un[k].astype(np.float64) for k in un.files},
                       "report": json.loads((work / f"solve-{name}.json").read_text()),
                       "prepare": json.loads((work / f"prepare-{name}.json").read_text()) if (work / f"prepare-{name}.json").exists() else None})
    return levels


def local_mesh(lv, centre, radius=PEAK_RADIUS_MM):
    """The mesh where a peak is read: median surface edge and the worst tetrahedron (6 sqrt(2) V / l_rms^3,
    1 for a regular one) with a vertex within ``radius`` of the location."""

    xyz = lv["xyz"]
    near = np.linalg.norm(xyz - np.asarray(centre), axis=1) <= radius
    f = lv["faces"][near[lv["faces"]].any(axis=1)]
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    el = np.linalg.norm(xyz[edges[:, 0]] - xyz[edges[:, 1]], axis=1)
    t = lv["tets"][near[lv["tets"]].any(axis=1)]
    p = xyz[t]
    vol = np.abs(np.einsum("ij,ij->i", p[:, 1] - p[:, 0], np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 0]))) / 6.0
    pairs = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
    lrms = np.sqrt(sum(np.sum((p[:, a] - p[:, b]) ** 2, axis=1) for a, b in pairs) / 6.0)
    q = 6.0 * np.sqrt(2.0) * vol / lrms ** 3
    return {"surface_edge_mm_median": round(float(np.median(el)), 3) if len(el) else None,
            "tets": int(len(t)), "tet_quality_min": round(float(q.min()), 4) if len(q) else None}


def allowed_of(lv):
    ok = np.ones(len(lv["xyz"]), dtype=bool)
    for h in lv["holds"]:
        ok &= np.linalg.norm(lv["xyz"] - lv["xyz"][h], axis=1) > HOLD_EXCLUSION_MM
    return ok


def choose_locations(base, props, lc):
    """Studied locations of every case, chosen on L0 only (the rule): cold assembly, and hot firing of each candidate."""

    allowed0 = allowed_of(base)
    cases = {"cold": pick_locations(base["xyz"], von_mises(loads_of(lc)["preload_kN"] * base["U"]["stud_1kN_each"]), allowed0)}
    for c in props:
        _, _, hot1 = case_tensors(base["U"], c, lc)
        cases[f"hot:{c['id']}"] = pick_locations(base["xyz"], von_mises(hot1), allowed0)
    return cases


def zone_files(base, cases, out_dir):
    """Zones (locations closer than 15 mm share one) and the refinement spheres of L1 and L2 about every location."""

    zones, unique = [], []
    for key, locs in cases.items():
        for i in locs:
            p = base["xyz"][i]
            hit = [z for z in zones if np.linalg.norm(p - np.asarray(z["centre"])) < LOCATION_APART_MM]
            if hit:
                hit[0]["locations"].append({"case": key, "vertex_L0": int(i)})
            else:
                zones.append({"centre": [round(float(x), 3) for x in p], "locations": [{"case": key, "vertex_L0": int(i)}]})
            if i not in unique:
                unique.append(int(i))
    spheres = {r: [{"centre": [round(float(x), 3) for x in base["xyz"][i]], "radius_mm": r, "size_mm": s} for i in unique]
               for r, s in ZONE_SPHERES}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "zones.json").write_text(json.dumps({"zones": zones, "locations": cases, "unique_vertices_L0": unique}, indent=1) + "\n")
    (out_dir / "zones-L1.json").write_text(json.dumps(spheres[12.0], indent=1) + "\n")
    (out_dir / "zones-L2.json").write_text(json.dumps(spheres[12.0] + spheres[6.0], indent=1) + "\n")
    return zones, unique


def lame_guide_pressure(comps, cand, nu):
    """Contact pressure of a bronze guide (fitted bore and outside radii) in an infinite body of the candidate,
    per 0.01 mm of diametral interference (Lame); bronze 110.3 GPa (load case), Poisson 0.33 for both (H25)."""

    out = {}
    e_g = 110300.0
    e_h = cand["modulus_GPa"]["value"] * 1000.0
    for v in comps["valves"].values():
        a, b = v["r_stem"], v["r_guide"]
        compliance = b * ((1.0 + nu) / e_h + ((b * b + a * a) / (b * b - a * a) - nu) / e_g)
        out[v["role"]] = {"bore_radius_mm": round(a, 3), "outside_radius_mm": round(b, 3),
                          "pressure_MPa_per_0p01mm": round(0.005 / compliance, 2)}
    return out


def screen(params, work, out_dir, thermal_dir=""):
    """Combine the unit cases of the three levels into every candidate's cases; locations, convergence,
    margins, fatigue, the rank of the compromise rule. ``work`` holds L0, L1, L2 (level-*.npz, unit-*.npz,
    solve-*.json, prepare-*.json). With L0 only it chooses the studied locations and writes the zone files;
    with three levels it writes the screen to ``out_dir/screen.json`` and returns it. ``thermal_dir`` holds the
    regenerated fields (k*/report.json)."""

    params, work, out_dir = Path(params), Path(work), Path(out_dir)
    lc = load_case(params)
    props = json.loads((params / "head-alloy-properties.json").read_text())["candidates"]
    rule = json.loads((params / "alloy-compromise-rule.json").read_text())
    levels = read_levels(work)
    base = levels[0]
    cases = choose_locations(base, props, lc)
    zones, unique = zone_files(base, cases, out_dir)
    if len(levels) < 3:
        print(json.dumps({"levels": len(levels), "zones": len(zones), "locations": len(unique)}, indent=1))
        return None
    allowed = [allowed_of(lv) for lv in levels]
    L2 = levels[-1]
    nu = float(lc["material_model"]["poisson_ratio"]["value"])
    comps = components(params)

    def peaks(key, field_of):
        """Peak von Mises within 3 mm of each location of a case, on each level, and the L2 vertex it sits on."""

        out = []
        fields = [field_of(lv) for lv in levels]
        for i in cases[key]:
            centre = base["xyz"][i]
            vals, at = [], []
            for lv, f, ok in zip(levels, fields, allowed):
                near = np.flatnonzero((np.linalg.norm(lv["xyz"] - centre, axis=1) <= PEAK_RADIUS_MM) & ok)
                vm = von_mises(f[near])
                vals.append(float(vm.max()))
                at.append(int(near[int(np.argmax(vm))]))
            row = {"location_mm": [round(float(x), 2) for x in centre], "peak_MPa": [round(v, 2) for v in vals],
                   "vertex_on_L2": at[-1], "peak_at_mm_L2": [round(float(x), 2) for x in L2["xyz"][at[-1]]], **status_of(vals),
                   "mesh_within_3_mm": [local_mesh(lv, centre) for lv in levels]}
            row["quoted"] = row["status"] != "diverging"
            out.append(row)
        return out

    def location_peak_L2(centre, sig):
        near = np.flatnonzero((np.linalg.norm(L2["xyz"] - np.asarray(centre), axis=1) <= PEAK_RADIUS_MM) & allowed[-1])
        vm = von_mises(sig[near])
        return float(vm.max()), int(near[int(np.argmax(vm))])

    result = {"cases": {}, "candidates": {}, "support": {}, "sensitivity": {}}
    cold_rows = peaks("cold", lambda lv: loads_of(lc)["preload_kN"] * lv["U"]["stud_1kN_each"])
    result["cases"]["cold_assembly"] = cold_rows
    thermal_reports = {}
    for c in props:
        rep_path = Path(thermal_dir) / f"k{c['field_conductivity_W_per_mK']:g}" / "report.json" if thermal_dir else None
        thermal_reports[c["id"]] = json.loads(rep_path.read_text()) if rep_path and rep_path.exists() else None
    hp_record = json.loads((params / "assembly-heat-paths.json").read_text())["variants"][THERMAL_VARIANT]["by_conductivity"]
    hp_by_k = {r["alloy_conductivity_W_per_mK"]: r for r in hp_record}
    cold_quoted = [r for r in cold_rows if r["quoted"]]
    for c in props:
        cid = c["id"]
        hot_rows = peaks(f"hot:{cid}", lambda lv, c=c: case_tensors(lv["U"], c, lc)[2])
        result["cases"][f"hot_firing:{cid}"] = hot_rows
        cold2, hot0_2, hot1_2 = case_tensors(L2["U"], c, lc)
        T2 = L2["T"][f"k{c['field_conductivity_W_per_mK']:g}"]
        y20 = table(c["yield_MPa"]["points"], 20.0)
        cold_m = []
        for r in cold_rows:
            cold_m.append({"location_mm": r["location_mm"], "status": r["status"], "von_mises_MPa": r["peak_MPa"][-1] if r["quoted"] else None,
                           "margin": round(y20 / r["peak_MPa"][-1], 3) if r["quoted"] else None,
                           "bound": "at most" if (r["quoted"] and r["status"] == "not_converged" and r["rising"]) else None})
        hot_m, fat = [], []
        for r in hot_rows:
            j = r["vertex_on_L2"]
            t = float(T2[j])
            y = table(c["yield_MPa"]["points"], t)
            u = table(c["tensile_MPa"]["points"], t)
            vm = r["peak_MPa"][-1]
            ok = r["quoted"]
            hot_m.append({"location_mm": r["location_mm"], "temperature_C": round(t, 1), "status": r["status"],
                          "von_mises_MPa": vm if ok else None, "yield_at_T_MPa": None if y is None else round(y, 1),
                          "yield_quality": None if y is None else quality_at(c["yield_MPa"], t),
                          "margin": None if (y is None or not ok) else round(y / vm, 3),
                          "computable": bool(y is not None and ok),
                          "bound": "at most" if (ok and y is not None and r["status"] == "not_converged" and r["rising"]) else None,
                          "elastic_stress_above_hot_yield": None if (y is None or not ok) else bool(vm > y)})
            rng = hot1_2[j] - hot0_2[j]
            mean = 0.5 * (hot1_2[j] + hot0_2[j])
            amp = 0.5 * float(von_mises(rng))
            m = float(von_mises(mean)) * (1.0 if (mean[0] + mean[1] + mean[2]) >= 0 else -1.0)
            pts = c["fatigue_amplitude_MPa"]["points"]
            f_status, sa, n_f = "not_computable", None, None
            why = c["fatigue_amplitude_MPa"].get("blocker")
            if not ok:
                why = "singular corner: no stress is quoted there"
            elif pts:
                keys = sorted(float(k) for k in pts)
                sa = table(pts, t)
                if sa is None and t > keys[-1]:
                    sa, f_status = float(pts[f"{keys[-1]:g}"]), "upper_bound"
                    why = f"the location ({t:.0f} degC) is hotter than the hottest published fatigue point ({keys[-1]:g} degC)"
                elif sa is not None:
                    f_status, why = "computed", None
                if sa is not None and u is None:
                    f_status, why, sa = "not_computable", "no published tensile strength at the location's temperature", None
                if sa is not None:
                    n_f = 1.0 / (amp / sa + max(m, 0.0) / u)
            shake = None
            if y is not None and ok:
                rng_sc = float(von_mises(hot1_2[j] - cold2[j]))
                shake = {"start_stop_range_MPa": round(rng_sc, 1), "limit_MPa": round(y20 + y, 1),
                         "elastic_shakedown_possible": bool(rng_sc <= y20 + y)}
            fat.append({"location_mm": r["location_mm"], "temperature_C": round(t, 1), "amplitude_MPa": round(amp, 2),
                        "mean_MPa": round(m, 2), "fatigue_amplitude_at_T_MPa": None if sa is None else round(sa, 1),
                        "tensile_at_T_MPa": None if u is None else round(u, 1), "goodman_factor": None if n_f is None else round(n_f, 3),
                        "status": f_status, "why_not_computed": why,
                        "bound": "at most" if (n_f is not None and r["status"] == "not_converged" and r["rising"]) else None,
                        "mean_above_hot_yield": None if (y is None or not ok) else bool(abs(m) > y),
                        "run_out_cycles": c["fatigue_amplitude_MPa"].get("run_out_cycles"), "start_stop": shake})
        k = c["field_conductivity_W_per_mK"]
        trep = thermal_reports[cid]
        result["candidates"][cid] = {
            "alloy": c["alloy"], "condition": c["condition"], "field_conductivity_W_per_mK": k,
            "modulus_GPa": c["modulus_GPa"], "expansion_per_K": c["expansion_per_K"], "thermal_scale_to_unit_case": round(thermal_scale(c), 4),
            "cold": cold_m, "hot": hot_m, "fatigue": fat,
            "peak_field_C": trep["peak_alloy_C"] if trep else hp_by_k[k]["peak_C"]["alloy"],
            "peak_field_C_from": "the regenerated field (its report reproduces the heat-path record)" if trep else "the heat-path record"}
        # support check, every case of this candidate on L2
        result["support"][cid] = {"hot_assembled": support_check(L2, hot0_2), "hot_firing": support_check(L2, hot1_2)}
        # sensitivity to the declared sweeps, at the same locations (not chosen again)
        sens = []
        st, gas = lc["studs"], lc["gas"]
        sweeps = ([("preload_kN", v) for v in st["preload_kN"]["range"]] + [("peak_pressure_MPa", v) for v in gas["peak_pressure_MPa"]["range"]]
                  + [("hot_force_factor", v) for v in st["hot_force_factor"]["sweep"]] + [("gas_load_share", v) for v in st["gas_load_share"]["sweep"]])
        for name, val in sweeps:
            cold_s, hot0_s, hot1_s = case_tensors(L2["U"], c, lc, {name: val})
            rows = []
            for r in hot_rows:
                if not r["quoted"]:
                    continue
                vm_s, j = location_peak_L2(r["location_mm"], hot1_s)
                y = table(c["yield_MPa"]["points"], float(T2[j]))
                rows.append({"von_mises_MPa": round(vm_s, 1), "margin": None if y is None else round(y / vm_s, 3)})
            cold_vm = [round(location_peak_L2(r["location_mm"], cold_s)[0], 1) for r in cold_quoted]
            hm = [x["margin"] for x in rows if x["margin"] is not None]
            sens.append({"value": name, "set_to": val, "cold_von_mises_MPa": cold_vm,
                         "cold_margin_min": round(y20 / max(cold_vm), 3) if cold_vm else None,
                         "hot_firing": rows, "hot_margin_min": min(hm) if hm else None,
                         "support_hot_firing": support_check(L2, hot1_s)})
        result["sensitivity"][cid] = sens
    result["support"]["cold_assembly"] = support_check(L2, loads_of(lc)["preload_kN"] * L2["U"]["stud_1kN_each"])
    # how much of the applied cold load the integral of the smoothed vertex stresses recovers on the support:
    # the reaction gathers at the support's edges, where vertex averaging loses it, so the net forces above are
    # read for their sign only and the share of area in tension is the quantity the record uses
    applied = loads_of(lc)["preload_kN"] * L2["report"]["net_applied_force_N"]["stud_1kN_each"][2] / 1000.0
    result["support"]["cold_load_check"] = {
        "applied_normal_load_kN": round(applied, 2), "integrated_kN": result["support"]["cold_assembly"]["net_normal_force_kN"],
        "recovered_share": round(result["support"]["cold_assembly"]["net_normal_force_kN"] / applied, 3),
        "reading": "the net normal forces of this block are not quoted as reactions; the share of area in tension is read as a sign pattern"}
    # what the hold exclusion leaves out: the largest von Mises within HOLD_EXCLUSION_MM of a point hold
    near = {}
    for key, fn in [("cold_assembly", lambda lv: loads_of(lc)["preload_kN"] * lv["U"]["stud_1kN_each"])] + [
            (f"hot_firing:{c['id']}", lambda lv, c=c: case_tensors(lv["U"], c, lc)[2]) for c in props]:
        near[key] = [round(float(von_mises(fn(lv)[~ok]).max()), 2) if (~ok).any() else None for lv, ok in zip(levels, allowed)]
    result["near_point_holds_MPa_L0_L1_L2"] = near
    # guide press fit: unit case on each level, scaled by the Lame contact pressure per 0.01 mm
    guides = {}
    for role in ("inlet", "exhaust"):
        g = GROUPS.index(f"guide_{role}") + 1
        per_level = []
        for lv in levels:
            vid = np.unique(lv["faces"][lv["group"] == g])
            vm = von_mises(lv["U"][f"guide_fit_{role}_1MPa"][vid])
            per_level.append({"level": lv["name"], "bore_vertices": int(len(vid)), "von_mises_per_MPa_median": round(float(np.median(vm)), 3),
                              "von_mises_per_MPa_p95": round(float(np.percentile(vm, 95)), 3), "von_mises_per_MPa_max": round(float(vm.max()), 3)})
        guides[role] = {"unit_case": per_level}
    for c in props:
        lame = lame_guide_pressure(comps, c, nu)
        for role in ("inlet", "exhaust"):
            p = lame[role]["pressure_MPa_per_0p01mm"]
            u2 = guides[role]["unit_case"][-1]
            guides[role].setdefault("by_candidate", {})[c["id"]] = {
                **lame[role], "head_von_mises_MPa_per_0p01mm_median": round(p * u2["von_mises_per_MPa_median"], 1),
                "head_von_mises_MPa_per_0p01mm_p95": round(p * u2["von_mises_per_MPa_p95"], 1)}
    result["guide_press_fit"] = {"what": lc["press_fits"]["guides"]["unit_case"], "interference": None,
                                 "blocker": lc["press_fits"]["guides"]["interference_diametral_mm"]["blocker"],
                                 "closed_form_check": "a bore in an infinite body under pressure p carries von Mises sqrt(3) p = 1.732 p", **guides}
    # seat inserts: loss of interference when hot (computed, not solved)
    seat = lc["press_fits"]["seat_inserts"]
    loss = []
    for c in props:
        k = c["field_conductivity_W_per_mK"]
        for role in ("inlet_seat", "exhaust_seat"):
            t = hp_by_k[k]["peak_C"][role]
            loss.append({"candidate": c["id"], "zone": role, "zone_peak_C": t,
                         "loss_mm_at_insert_OD": {f"{d:g}": round((LAME_ALPHA["head"] - LAME_ALPHA["insert"]) * d * (t - T_REF), 3) for d in (40.0, 50.0, 60.0)}})
    result["seat_insert_hot_check"] = {"rule": seat["hot_check"], "published_interference_mm": seat["interference_diametral_mm"]["published"],
                                       "insert_OD": "not acquired (H05); the loss is given at 40, 50 and 60 mm, the ends of the published bands",
                                       "temperature": "the zone's peak in the heat-path record at the candidate conductivity (an upper value for the ring)",
                                       "rows": loss}
    result["ranking"] = rank(props, result, rule)
    out_dir.mkdir(parents=True, exist_ok=True)
    full = {"zones": zones, "locations": cases, **result}
    (out_dir / "screen.json").write_text(json.dumps(full, indent=1) + "\n")
    print(json.dumps(result["ranking"], indent=1)[:6000])
    return full


def rank(props, result, rule):
    """The compromise rule of params/alloy-compromise-rule.json, step by step."""

    import functools

    rows = []
    for c in props:
        r = result["candidates"][c["id"]]
        cold = [x for x in r["cold"] if x["margin"] is not None]
        hot_quoted = [x for x in r["hot"] if x["status"] != "diverging"]
        hot_c = [x for x in hot_quoted if x["computable"]]
        fat_q = [f for f, h in zip(r["fatigue"], r["hot"]) if h["status"] != "diverging"]
        f_rank = {"computed": 0, "upper_bound": 1, "not_computable": 2}
        f_status = max((f["status"] for f in fat_q), key=lambda s: f_rank[s]) if fat_q else "not_computable"
        f_vals = [f["goodman_factor"] for f in fat_q if f["goodman_factor"] is not None]
        machines = c["machines_listing_it"]
        c4 = 2 if any(m.startswith("Eplus3D EP-M300") for m in machines) else (1 if machines else 0)
        rows.append({
            "id": c["id"],
            "C1_cold_margin_min": min(x["margin"] for x in cold) if cold else None,
            "C1_bound": "at most" if any(x["bound"] for x in cold) else None,
            "C1_locations_quoted": len(cold),
            "hot_locations_quoted": len(hot_quoted),
            "C2_computable_at": len(hot_c),
            "C2_margin_min": min(x["margin"] for x in hot_c) if hot_c else None,
            "C2_bound": "at most" if any(x["bound"] for x in hot_c) else None,
            "C2_quality": (max(x["yield_quality"] for x in hot_c) if hot_c else None),
            "C3_fatigue_status": f_status,
            "C3_goodman_min": None if f_status == "not_computable" else (min(f_vals) if f_vals else None),
            "C3_bound": "at most" if any(f.get("bound") for f in fat_q) else None,
            "C4_printability": c4, "C5_peak_temperature_C": r["peak_field_C"], "C6_density_g_per_cm3": c["density_g_per_cm3"]["value"]})
    # step 1 excludes on a computed margin below 1.0 only; a cold case whose every location is a singular
    # corner has no margin, which the rule does not make a reason to exclude (it is flagged instead)
    excluded = [r for r in rows if r["C1_cold_margin_min"] is not None and r["C1_cold_margin_min"] < 1.0]
    kept = [r for r in rows if r not in excluded]
    for r in rows:
        r["step1"] = ("excluded: cold margin below 1.0" if r in excluded
                      else "kept: no cold margin computable (every cold location a singular corner)" if r["C1_cold_margin_min"] is None
                      else "kept")
        r["tier"] = None if r in excluded else ("A" if r["hot_locations_quoted"] and r["C2_computable_at"] == r["hot_locations_quoted"] else "B")

    def tiebreak(a, b):
        q = {"Q1": 0, "Q2": 1, None: 2}
        f = {"computed": 0, "upper_bound": 1, "not_computable": 2}
        keys = [(q[a["C2_quality"]], q[b["C2_quality"]]),
                ((f[a["C3_fatigue_status"]], -(a["C3_goodman_min"] or 0.0)), (f[b["C3_fatigue_status"]], -(b["C3_goodman_min"] or 0.0))),
                (-a["C4_printability"], -b["C4_printability"]), (a["C5_peak_temperature_C"], b["C5_peak_temperature_C"]),
                (a["C6_density_g_per_cm3"], b["C6_density_g_per_cm3"])]
        for x, y in keys:
            if x != y:
                return -1 if x < y else 1
        return 0

    def cmp_a(a, b):
        ma, mb = a["C2_margin_min"], b["C2_margin_min"]
        if abs(ma - mb) >= 0.1 * max(ma, mb):
            return -1 if ma > mb else 1
        return tiebreak(a, b)

    def cmp_b(a, b):
        if a["C2_computable_at"] != b["C2_computable_at"]:
            return -1 if a["C2_computable_at"] > b["C2_computable_at"] else 1
        ma, mb = a["C2_margin_min"], b["C2_margin_min"]
        if ma is not None and mb is not None and ma != mb:
            return -1 if ma > mb else 1
        if (ma is None) != (mb is None):
            return -1 if ma is not None else 1
        return tiebreak(a, b)

    tier_a = sorted([r for r in kept if r["tier"] == "A"], key=functools.cmp_to_key(cmp_a))
    tier_b = sorted([r for r in kept if r["tier"] == "B"], key=functools.cmp_to_key(cmp_b))
    order = tier_a + tier_b
    ties = []
    for x, y in zip(tier_a, tier_a[1:]):
        if abs(x["C2_margin_min"] - y["C2_margin_min"]) < 0.1 * max(x["C2_margin_min"], y["C2_margin_min"]):
            ties.append([x["id"], y["id"]])
    pick = order[0] if order else None
    verdict = None
    if pick is None:
        verdict = "no candidate passes step 1: every one has a cold margin below 1.0"
    elif pick["C2_margin_min"] is None:
        verdict = ("the first candidate has no hot margin computable at any studied location: the rule names it as the least "
                   "unknown, not as an alloy fit for the head; the data cannot decide on strength at temperature")
    elif pick["C2_margin_min"] < 1.0:
        bound = bool(pick["C2_bound"])
        verdict = (f"the pick does not survive the screened temperature: its smallest hot margin is {'at most ' if bound else ''}"
                   f"{pick['C2_margin_min']:.2f}, a deficit of {'at least ' if bound else ''}{100 * (1 - pick['C2_margin_min']):.0f} % "
                   "of the stress; it names the least deficit under the rule, not an alloy fit for the head")
    else:
        verdict = f"the pick's smallest hot margin is {pick['C2_margin_min']:.2f}{' (at most)' if pick['C2_bound'] else ''}"
    return {"rule": "params/alloy-compromise-rule.json", "rows": rows, "order": [r["id"] for r in order],
            "excluded": [r["id"] for r in excluded], "tier_A": [r["id"] for r in tier_a], "tier_B": [r["id"] for r in tier_b],
            "ties_within_10_percent_in_tier_A": ties, "pick": pick["id"] if pick else None, "verdict": verdict,
            "what_the_pick_is": rule["what_the_pick_is"]}


def witness_acceptance(witness_dir, params, prefix="witness-h1") -> dict:
    """The solver witness against params/head-stress-convergence-rule.json (solver_witness.acceptance).

    ``prefix`` selects the runs: ``witness-h1`` (MUMPS), ``witness-gamg-h1`` (conjugate gradients on
    algebraic multigrid; also compared with the MUMPS runs of the same mesh)."""

    runs = {}
    for f in sorted(Path(witness_dir).glob(f"{prefix}-n*.json")):
        runs[f.stem.split("-")[-1]] = json.loads(f.read_text())
    if "n1" not in runs:
        return {"passed": False, "why": "no one-process witness"}
    rows = runs["n1"]["rows"]
    ring, heat, block = rows
    checks = {
        "hoop_at_bore_mean": abs(ring["hoop_at_bore_MPa"]["mean"] / ring["hoop_at_bore_MPa"]["expected"] - 1.0),
        "radial_displacement_mean": abs(ring["radial_displacement_at_bore_mm"]["mean"] / ring["radial_displacement_at_bore_mm"]["expected"] - 1.0),
        "heated_ring_axial": max(abs(heat["axial_MPa"][k] / heat["axial_MPa"]["expected"] - 1.0) for k in ("min", "max")),
        "free_block_von_mises_over_E_alpha_dT": block["largest_von_mises_MPa"] / block["scale_E_alpha_dT_MPa"]}
    limits = {"hoop_at_bore_mean": 0.02, "radial_displacement_mean": 0.01, "heated_ring_axial": 0.01,
              "free_block_von_mises_over_E_alpha_dT": 0.001}
    out = {"rule": "params/head-stress-convergence-rule.json, solver_witness", "mesh_size_mm": runs["n1"]["mesh_size_mm"],
           "dofs": [ring["dofs"], block["dofs"]],
           "checks": {k: {"value": float(f"{v:.3g}"), "limit": limits[k], "passed": bool(v <= limits[k])} for k, v in checks.items()}}

    def numbers(d, path=""):
        if isinstance(d, dict):
            for k, v in d.items():
                if k not in ("relative_residual", "dofs"):
                    yield from numbers(v, f"{path}/{k}")
        elif isinstance(d, list):
            for i, v in enumerate(d):
                yield from numbers(v, f"{path}[{i}]")
        elif isinstance(d, (int, float)) and not isinstance(d, bool):
            yield path, float(d)

    scale = 1.0e-6 * 100.0      # values below 1e-6 of the witness's own load scale (100 MPa) count as equal
    for n, run in runs.items():
        if n == "n1":
            continue
        a, b = dict(numbers(rows)), dict(numbers(run["rows"]))
        worst = max((abs(a[k] - b[k]) / max(abs(a[k]), abs(b[k])) if max(abs(a[k]), abs(b[k])) > scale else 0.0) for k in a)
        out["checks"][f"same_on_1_and_{n[1:]}_processes"] = {"value": float(f"{worst:.3g}"), "limit": 1e-6, "passed": bool(worst <= 1e-6)}
    if prefix != "witness-h1":
        direct = Path(witness_dir) / "witness-h1-n1.json"
        if direct.exists():
            a = dict(numbers(json.loads(direct.read_text())["rows"]))
            for n, run in runs.items():
                b = dict(numbers(run["rows"]))
                worst = max((abs(a[k] - b[k]) / max(abs(a[k]), abs(b[k])) if max(abs(a[k]), abs(b[k])) > scale else 0.0) for k in a)
                out["checks"][f"against_mumps_on_{n[1:]}_processes"] = {"value": float(f"{worst:.3g}"), "limit": 1e-6, "passed": bool(worst <= 1e-6)}
    # Out of core: the same factorisation with the factors on disk, against in core on the same mesh.
    incore = Path(witness_dir) / "witness-h2-n1.json"
    for f in (sorted(Path(witness_dir).glob("witness-ooc-h2-n*.json")) if prefix == "witness-h1" else []):
        a = dict(numbers(json.loads(incore.read_text())["rows"])) if incore.exists() else {}
        b = dict(numbers(json.loads(f.read_text())["rows"]))
        worst = max((abs(a[k] - b[k]) / max(abs(a[k]), abs(b[k])) if max(abs(a[k]), abs(b[k])) > scale else 0.0) for k in a) if a else float("inf")
        out["checks"][f"out_of_core_on_{f.stem.split('-')[-1][1:]}_processes_against_in_core"] = {
            "value": float(f"{worst:.3g}"), "limit": 1e-6, "passed": bool(worst <= 1e-6), "mesh_size_mm": 2.0}
    out["passed"] = all(c["passed"] for c in out["checks"].values()) and len(runs) > 1
    out["processes_run"] = sorted(int(n[1:]) for n in runs)
    return out


def sha256_of(path) -> str:
    import hashlib

    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def solver_evidence(work, crosscheck_dir) -> dict:
    """Why the levels were solved iteratively, and the check that admits it on the head's own geometry."""

    work = Path(work)
    out = {"direct_estimates_L0": {}, "head_crosscheck": None}
    for f in sorted(work.glob("estimate-L0-np*.json")):
        m = json.loads(f.read_text())["mumps"]
        out["direct_estimates_L0"][f.stem.split("-")[-1]] = {k: m[k] for k in (
            "estimated_factor_entries", "estimated_flops", "estimated_MB_in_core_max_process", "estimated_MB_in_core_all_processes",
            "estimated_MB_out_of_core_max_process", "estimated_MB_out_of_core_all_processes") if k in m}
    stopped = work / "ooc-stopped-L0-np2.json"
    out["direct_out_of_core_L0_stopped"] = json.loads(stopped.read_text()) if stopped.exists() else None
    d = out["direct_estimates_L0"]
    if "np1" in d and "np4" in d:
        st = out["direct_out_of_core_L0_stopped"]
        out["why_not_direct"] = (
            f"the MUMPS Cholesky of L0 needs {d['np1']['estimated_factor_entries']:.3g} factor entries and {d['np1']['estimated_flops']:.2g} "
            f"flops: {d['np1']['estimated_MB_in_core_all_processes'] / 1000:.1f} GB in core on 1 process and "
            f"{d['np4']['estimated_MB_in_core_all_processes'] / 1000:.1f} GB on 4, above the 12 GB cap of this host. " + (
                f"Out of core on 2 processes ({st['analysis']['estimated_MB_out_of_core_all_processes'] / 1000:.1f} GB in memory) it was "
                f"stopped after {st['wall_s_at_stop']:,.0f} s with {100 * st['share_written']:.0f} % of its "
                f"{st['factor_bytes_expected'] / 1e9:.1f} GB of factors written: disk-bound on this host, and L1 and L2 are larger"
                if st else "Out of core it is disk-bound on this host (the stopped attempt of 2026-12-02 is not repeated)"))
    c = Path(crosscheck_dir) if crosscheck_dir else None
    if c and (c / "unit-T6-mumps.npz").exists() and (c / "unit-T6-gamg.npz").exists():
        a, b = np.load(c / "unit-T6-mumps.npz"), np.load(c / "unit-T6-gamg.npz")
        sa, sb = json.loads((c / "solve-T6-mumps.json").read_text()), json.loads((c / "solve-T6-gamg.json").read_text())
        rows = {}
        for k in a.files:
            va, vb = von_mises(a[k].astype(np.float64)), von_mises(b[k].astype(np.float64))
            rows[k] = {"peak_von_mises_per_unit": round(float(va.max()), 4),
                       "largest_von_mises_difference_over_peak": float(f"{np.abs(va - vb).max() / va.max():.3g}"),
                       "gamg_iterations": sb["cases"][k].get("iterations"), "gamg_relative_residual": float(f"{sb['cases'][k]['relative_residual']:.3g}")}
        worst = max(r["largest_von_mises_difference_over_peak"] for r in rows.values())
        out["head_crosscheck"] = {"mesh": "T6 trial mesh of the same reference surface: 6 mm surface, tetrahedra up to 8 mm",
                                  "dofs": sa["dofs"], "processes": sa["processes"], "mumps": sa["mumps"], "cases": rows,
                                  "largest_difference_over_peak": worst, "limit": 1e-6, "passed": bool(worst <= 1e-6)}
    return out


def numbered_locations(full, base) -> list:
    """Every studied location once, numbered in the order the rule chose them (cold first), with the cases it serves."""

    out = []
    for key, verts in full["locations"].items():
        for v in verts:
            mm = [round(float(x), 2) for x in base["xyz"][v]]
            hit = [n for n in out if n["vertex_L0"] == int(v)]
            if hit:
                hit[0]["cases"].append(key)
            else:
                out.append({"number": len(out) + 1, "vertex_L0": int(v), "location_mm": mm, "cases": [key]})
    return out


def write_record(params, levels, full, record, work, witness_dir, crosscheck_dir="") -> None:
    """params/head-stress-screen.json: every number of the screen that the README quotes, written by code."""

    work = Path(work)
    lc = load_case(params)
    props = json.loads((params / "head-alloy-properties.json").read_text())["candidates"]
    lv_rows = []
    for lv in levels:
        rep = lv["report"]
        name = lv["name"]
        tets = json.loads((work / f"tets-{name}.json").read_text()) if (work / f"tets-{name}.json").exists() else {}
        rem = json.loads((work / f"remesh-{name}.json").read_text()) if (work / f"remesh-{name}.json").exists() else {}
        lv_rows.append({"name": name, "surface_size_mm": rem.get("size_mm"),
                        "zones": {"spheres": len(rem.get("zones", [])), "sizes_mm": sorted({z["size_mm"] for z in rem.get("zones", [])})},
                        "self_intersection_repairs": len(rem.get("repairs", [])), "surface_faces": rem.get("faces"),
                        "vertices": tets.get("nodes", int(len(lv["xyz"]))), "tets": tets.get("tets"), "dofs": rep["dofs"],
                        "minSICN_p1": tets.get("minSICN_p1"), "volume_mm3": tets.get("volume_mm3"),
                        "processes": rep["processes"], "mumps": rep.get("mumps"),
                        "solve_wall_s": rep.get("wall_s_this_run"), "memory": rep.get("memory"),
                        "largest_relative_residual": max(c["relative_residual"] for c in rep["cases"].values()),
                        "unit_npz_sha256": sha256_of(work / f"unit-{name}.npz"), "level_npz_sha256": sha256_of(work / f"level-{name}.npz"),
                        "net_applied_force_N": rep.get("net_applied_force_N")})
    status_count = {}
    for key, rows in full["cases"].items():
        for r in rows:
            status_count[r["status"]] = status_count.get(r["status"], 0) + 1
    rec = {
        "schema": "935-cad-twin-head-stress-screen/1",
        "issues": [703, 704, 705],
        "rules": ["params/mechanical-load-case.json", "params/head-alloy-properties.json", "params/head-stress-convergence-rule.json",
                  "params/alloy-compromise-rule.json"],
        "rules_written_before_results": "commit 8597675c (2026-11-22); hypotheses renumbered H21 to H26 on 2026-12-02 without other change",
        "claims": ("a linear elastic screen under declared hypotheses (H21 to H26): stud preload, gas pressure and the uncorrelated "
                   "heat-path field, on a body whose every corner is rounded by a declared 0.5 mm Gaussian. It qualifies no alloy, "
                   "process or part and releases nothing; a cylinder head is a highly loaded engine part and needs documented "
                   "professional review (Wolfe Classics, by owner decision of 2026-11-22) and physical validation before any use"),
        "solver": {"code": "DOLFINx 0.11 (pinned image dolfinx/dolfinx@sha256:58b27e84a2f26b98ce2d9ccc537b0ee6a59e2fcfdf386626d5ed9ddf43425ece)",
                   "element": "P2 displacement on straight (P1-geometry) tetrahedra",
                   "linear_solver": ("conjugate gradients on PETSc GAMG (smoothed aggregation, the six rigid-body modes as near null space, "
                                     "Chebyshev-Jacobi smoothing), stopped at |b - A x| / |b| <= 1e-10, on 4 processes"),
                   "why_not_direct": "see why_not_direct below, computed from the MUMPS analyses and the stopped run",
                   "admitted_by": ["the solver witness on 1 and 4 processes, and against MUMPS on the same mesh (witness_gamg)",
                                   "the head's own geometry: GAMG against MUMPS in core on the coarse T6 mesh (head_crosscheck)"],
                   "note": "issue #703's prompt named CalculiX; the convergence rule committed before any result chose DOLFINx P2 and this witness"},
        "witness": witness_acceptance(witness_dir, params),
        "witness_gamg": witness_acceptance(witness_dir, params, "witness-gamg-h1"),
        **solver_evidence(work, crosscheck_dir),
        "levels": lv_rows,
        "zones": {"count": len(full["zones"]), "studied_locations": len({v for locs in full["locations"].values() for v in locs}),
                  "spheres_about_each_location": [{"radius_mm": r, "size_mm": s} for r, s in ZONE_SPHERES],
                  "hold_exclusion_mm": HOLD_EXCLUSION_MM,
                  "hold_exclusion_why": "the two point holds carry the in-plane resultant of each load case (net_applied_force_N) as a point force, "
                                        "a singularity of the model; vertices within this distance are left out of the peak search (code of 2026-11-22, before any result)"},
        "numbered_locations": numbered_locations(full, levels[0]),
        "status_count": status_count,
        "zones_match_the_meshed_spheres": full.get("zones_match_the_meshed_spheres"),
        "cases": full["cases"],
        "candidates": full["candidates"],
        "support": full["support"],
        "sensitivity": full["sensitivity"],
        "near_point_holds_MPa_L0_L1_L2": full["near_point_holds_MPa_L0_L1_L2"],
        "guide_press_fit": full["guide_press_fit"],
        "seat_insert_hot_check": full["seat_insert_hot_check"],
        "ranking": full["ranking"],
        "modulus_sources": {c["id"]: c["modulus_GPa"]["source"] if "source" in c["modulus_GPa"] else c["modulus_GPa"].get("hypothesis") for c in props},
        "loads": {"preload_kN": lc["studs"]["preload_kN"]["value"], "peak_pressure_MPa": lc["gas"]["peak_pressure_MPa"]["value"],
                  "gas_force_kN": round(loads_of(lc)["gas_force_per_stud_kN"] * lc["studs"]["count"]["value"], 2),
                  "total_preload_kN": round(lc["studs"]["preload_kN"]["value"] * lc["studs"]["count"]["value"], 2)},
    }
    record.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"record written: {record}")


def record_cmd(params, work, witness_dir, thermal_dir, record, crosscheck_dir="") -> None:
    """The screen, then the record. The locations are chosen on L0 again (deterministic); the spheres they
    give must be the spheres the L1 and L2 surfaces were remeshed with."""

    full = screen(params, work, Path(work) / "screen", thermal_dir)
    for name in ("L1", "L2"):
        used = json.loads((Path(work) / f"remesh-{name}.json").read_text())["zones"]
        again = json.loads((Path(work) / "screen" / f"zones-{name}.json").read_text())
        full.setdefault("zones_match_the_meshed_spheres", {})[name] = used == again
    write_record(Path(params), read_levels(work), full, Path(record), work, witness_dir, crosscheck_dir)


def render(params, work, record, media) -> None:
    """media/head-stress.png: the finest level coloured by von Mises stress (cold assembly from above and
    below, the pick's hot firing from below), the studied locations numbered as in the record and coloured
    by convergence class, and each location's peak against the mesh size. Off-screen PyVista: run with
    GALLIUM_DRIVER=llvmpipe LIBGL_ALWAYS_SOFTWARE=1 PYOPENGL_PLATFORM=egl under xvfb-run."""

    import hashlib

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullFormatter, NullLocator
    import pyvista as pv

    params, work, media = Path(params), Path(work), Path(media)
    rec = json.loads(Path(record).read_text())
    lc = load_case(params)
    props = {c["id"]: c for c in json.loads((params / "head-alloy-properties.json").read_text())["candidates"]}
    pick = rec["ranking"]["pick"] or rec["ranking"]["order"][0]
    lv = np.load(work / "level-L2.npz")
    un = np.load(work / "unit-L2.npz")
    U = {k: un[k].astype(np.float64) for k in un.files}
    xyz, faces = lv["xyz"], lv["faces"]
    cold, _, hot = case_tensors(U, props[pick], lc)
    number = {tuple(n["location_mm"]): n["number"] for n in rec["numbered_locations"]}
    colour = {"converged": "#1b9e3e", "not_converged": "#f0a000", "diverging": "#d62020"}
    surf = pv.PolyData(xyz, np.hstack([np.full((len(faces), 1), 3), faces]).ravel())
    above = [(-140.0, 170.0, 430.0), (0.0, 0.0, 20.0), (0.0, 1.0, 0.0)]
    below = [(200.0, -260.0, -300.0), (0.0, 0.0, 20.0), (0.0, 0.0, 1.0)]
    mid_z = 20.0      # between the deck face (z about 2 mm) and the nut seats (z about 38 mm)
    panels = [("cold assembly, from above", cold, "cold_assembly", above, lambda z: z > mid_z, 1.0),
              ("cold assembly, from below", cold, "cold_assembly", below, lambda z: z <= mid_z, 1.35),
              (f"hot firing, {pick}, from below", hot, f"hot_firing:{pick}", below, lambda z: z <= mid_z, 1.35)]
    from matplotlib.colors import ListedColormap
    greys = ListedColormap(plt.get_cmap("Greys")(np.linspace(0.08, 1.0, 256)))
    shots = []
    for label, sig, key, cam, facing, zoom in panels:
        vm = von_mises(sig)
        top = float(np.percentile(vm, 99.5))
        pl = pv.Plotter(off_screen=True, window_size=(820, 700))
        pl.set_background("white")
        m = surf.copy()
        m.point_data["von Mises (MPa)"] = vm
        pl.add_mesh(m, scalars="von Mises (MPa)", cmap=greys, clim=(0.0, top), smooth_shading=True,
                    scalar_bar_args={"title": "MPa", "color": "black", "vertical": True, "position_x": 0.86,
                                     "position_y": 0.2, "height": 0.6, "width": 0.08, "fmt": "%.0f"})
        pts, labels = [], []
        for row in rec["cases"][key]:
            pl.add_mesh(pv.Sphere(radius=3.5, center=row["location_mm"]), color=colour[row["status"]])
            if facing(row["location_mm"][2]):    # a label shows through the body: only on the side the camera sees
                pts.append(row["location_mm"])
                labels.append(str(number[tuple(row["location_mm"])]))
        if pts:
            pl.add_point_labels(np.asarray(pts, dtype=float), labels, font_size=26, text_color="black", shape_color="white",
                                shape_opacity=0.8, always_visible=True, show_points=False)
        pl.camera_position = cam
        pl.camera.zoom(zoom)
        shots.append((f"{label}\nvon Mises, grey scale to {top:.0f} MPa (99.5th percentile)", pl.screenshot(return_img=True)))
        pl.close()
    fig = plt.figure(figsize=(15.0, 11.0), dpi=90)
    gs = fig.add_gridspec(2, 2)
    for k, (label, img) in enumerate(shots):
        ax = fig.add_subplot(gs[k // 2, k % 2])
        ax.imshow(img)
        ax.set_axis_off()
        ax.set_title(label, fontsize=11)
    ax = fig.add_subplot(gs[1, 1])
    h = [3.5, 1.75, 0.875]
    for key, style in (("cold_assembly", "o-"), (f"hot_firing:{pick}", "s--")):
        rows = sorted(rec["cases"][key], key=lambda r: r["peak_MPa"][-1])
        for k, row in enumerate(rows):
            ax.plot(h, row["peak_MPa"], style, color=colour[row["status"]], ms=6)
            ax.annotate(str(number[tuple(row["location_mm"])]), (h[-1], row["peak_MPa"][-1]), xytext=(7, -12 + 9 * k),
                        textcoords="offset points", fontsize=10)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.invert_xaxis()
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_minor_formatter(NullFormatter())
    top_peak = max(max(r["peak_MPa"]) for rows in rec["cases"].values() for r in rows)
    ticks = [t for t in (50, 75, 100, 150, 200, 300, 400, 500, 600, 800) if t <= 1.2 * top_peak]
    ax.set_yticks(ticks)
    ax.set_yticklabels([str(t) for t in ticks])
    ax.set_xticks(h)
    ax.set_xticklabels(["L0, 3.5", "L1, 1.75", "L2, 0.875"])
    ax.set_xlim(4.2, 0.7)
    ax.set_xlabel("surface size at the location (mm)")
    ax.set_ylabel("peak von Mises within 3 mm of the location (MPa)")
    ax.set_title(f"peaks at the studied locations (numbers as in the record)\ncircles: cold assembly; squares: hot firing, {pick}",
                 fontsize=11)
    for st, c in colour.items():
        ax.plot([], [], "o", color=c, label=st.replace("_", " "))
    ax.legend(loc="best", fontsize=10)
    ax.grid(True, which="major", alpha=0.3)
    fig.suptitle("935 head: linear elastic screen under declared hypotheses (H21 to H26), not a qualification\n"
                 "spheres: studied locations; green converged, amber not converged, red diverging (a singular corner)", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = media / "head-stress.png"
    fig.savefig(out, dpi=90)
    plt.close(fig)
    prov_path = media / "provenance.json"
    text = prov_path.read_text()
    prov = json.loads(text)
    data = out.read_bytes()
    prov["images"]["head-stress.png"] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    prov["inputs"]["head_stress_screen_sha256"] = hashlib.sha256(Path(record).read_bytes()).hexdigest()
    prov["colours"]["head stress"] = ("grey scale: von Mises stress of the finest level (L2), to its 99.5th percentile; spheres: studied "
                                      "locations, numbered as in params/head-stress-screen.json, green converged, amber not converged, "
                                      "red diverging (a singular corner)")
    indent = 1 if text.startswith('{\n "') else 2       # keep the file's own layout
    prov_path.write_text(json.dumps(prov, indent=indent, ensure_ascii=False) + "\n")
    print(f"{out}: {len(data)} bytes")


def kuhn_tets(nodes_shape):
    """Six tetrahedra per hexahedral cell of a structured (ni, nj, nk) node grid, all split along the same
    diagonal so that neighbouring cells conform. Node (i, j, k) has index (i * nj + j) * nk + k."""

    ni, nj, nk = nodes_shape
    idx = np.arange(ni * nj * nk).reshape(ni, nj, nk)
    corner = {}
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                corner[(a, b, c)] = idx[a:ni - 1 + a, b:nj - 1 + b, c:nk - 1 + c].ravel()
    tets = []
    for perm in ((0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)):
        path = [(0, 0, 0)]
        for axis in perm:
            step = list(path[-1])
            step[axis] = 1
            path.append(tuple(step))
        tets.append(np.stack([corner[q] for q in path], axis=1))
    return np.concatenate(tets)


def oriented(xyz, tets):
    p = xyz[tets]
    vol = np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), p[:, 3] - p[:, 0])
    tets = tets.copy()
    tets[vol < 0] = tets[vol < 0][:, [0, 2, 1, 3]]
    return tets


def witness(out, size="1.0", solver="mumps") -> None:
    """Closed forms for the solver path: a thick cylinder under pressure, its free expansion, a free block
    with a linear temperature. Run with mpirun; rank 0 writes OUT."""

    from mpi4py import MPI

    comm = MPI.COMM_WORLD
    h = float(size)
    nu = 0.33
    a, b, height, p = 10.0, 30.0, 10.0, 100.0
    rows = []

    xyz = tets = faces = groups = None
    if comm.rank == 0:
        # quarter ring on a structured polar grid: radial cells graded toward the bore, h at the bore
        nr, nt, nz = int(round(2.0 * (b - a) / h)), int(round(0.5 * np.pi * a / h * 2.0)), max(2, int(round(height / h)))
        rr = a + (b - a) * np.linspace(0.0, 1.0, nr + 1) ** 1.6
        th = np.linspace(0.0, 0.5 * np.pi, nt + 1)
        zz = np.linspace(0.0, height, nz + 1)
        R, TH, Z = np.meshgrid(rr, th, zz, indexing="ij")
        xyz = np.column_stack([(R * np.cos(TH)).ravel(), (R * np.sin(TH)).ravel(), Z.ravel()])
        tets = oriented(xyz, kuhn_tets(R.shape))
        faces = boundary_faces(tets)
        c, n, _ = face_geometry(xyz, faces)
        r = np.hypot(c[:, 0], c[:, 1])
        groups = np.full(len(faces), 6, dtype=np.int32)                      # outer
        groups[(r < a + 1e-6 + 0.01 * a) & (np.einsum("ij,ij->i", n[:, :2], c[:, :2]) < 0)] = 1   # bore
        groups[(np.abs(c[:, 0]) < 1e-9) & (n[:, 0] < -0.99)] = 2           # x = 0
        groups[(np.abs(c[:, 1]) < 1e-9) & (n[:, 1] < -0.99)] = 3           # y = 0
        groups[(np.abs(c[:, 2]) < 1e-9) & (n[:, 2] < -0.99)] = 4           # z = 0
        groups[(np.abs(c[:, 2] - height) < 1e-9) & (n[:, 2] > 0.99)] = 5   # z = h
    el = Elastic(xyz, tets, faces, groups, 6, nu, solver=solver)
    el.fix(component_faces=[(0, 2), (1, 3), (2, 4), (2, 5)])
    el.factorise()
    n_dofs = el.dofs
    s_case, rel = el.solve(pressures={1: p})
    sig = el.vertex_stress()
    bore_ids = None
    if comm.rank == 0:
        rr = np.hypot(xyz[:, 0], xyz[:, 1])
        bore_ids = np.flatnonzero((rr < a + 1e-6) & (xyz[:, 0] > 1.0) & (xyz[:, 1] > 1.0))
    bore_ids = comm.bcast(bore_ids, root=0)
    disp = el.displacement_at(bore_ids)
    if comm.rank == 0:
        A, B = p * a * a / (b * b - a * a), p * a * a * b * b / (b * b - a * a)
        x, y = xyz[bore_ids, 0], xyz[bore_ids, 1]
        cth, sth = x / np.hypot(x, y), y / np.hypot(x, y)
        s = sig[bore_ids]
        s_rr = s[:, 0] * cth ** 2 + s[:, 1] * sth ** 2 + 2 * s[:, 3] * cth * sth
        s_tt = s[:, 0] * sth ** 2 + s[:, 1] * cth ** 2 - 2 * s[:, 3] * cth * sth
        u_r = disp[:, 0] * cth + disp[:, 1] * sth
        u_exact = (1 + nu) / E_REF * ((1 - 2 * nu) * A * a + B / a)
        rows.append({"case": "thick cylinder, internal pressure, plane strain", "dofs": int(n_dofs),
                     "pressure_MPa": p, "radii_mm": [a, b],
                     "hoop_at_bore_MPa": {"expected": float(A + B / a ** 2), "mean": float(s_tt.mean()),
                                          "min": float(s_tt.min()), "max": float(s_tt.max())},
                     "radial_at_bore_MPa": {"expected": -p, "mean": float(s_rr.mean())},
                     "axial_MPa": {"expected": float(2 * nu * A), "mean": float(s[:, 2].mean())},
                     "radial_displacement_at_bore_mm": {"expected": float(u_exact), "mean": float(u_r.mean())},
                     "relative_residual": float(rel)})
    # Free expansion of the same ring, held between its end planes: sigma_zz = -E alpha dT, nothing else.
    dT = 100.0
    el.set_temperature(np.full(el.n_nodes, T_REF + dT) if True else None)
    s_case, rel = el.solve(thermal=True)
    sig = el.vertex_stress()
    if comm.rank == 0:
        expected = -E_REF * ALPHA_REF * dT
        rows.append({"case": "uniform heating of the ring held between its end planes", "dT_K": dT,
                     "axial_MPa": {"expected": expected, "min": float(sig[:, 2].min()), "max": float(sig[:, 2].max())},
                     "largest_other_component_MPa": float(np.abs(sig[:, [0, 1, 3, 4, 5]]).max()),
                     "relative_residual": float(rel)})

    # A free block under a linear temperature: compatible strain, no stress. Held at three vertices (3-2-1).
    L, W, H = 20.0, 10.0, 10.0
    xyz = tets = faces = groups = None
    corners = None
    if comm.rank == 0:
        g = [np.linspace(0.0, d, max(2, int(round(d / h))) + 1) for d in (L, W, H)]
        X, Y, Z = np.meshgrid(*g, indexing="ij")
        xyz = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        tets = oriented(xyz, kuhn_tets(X.shape))
        faces = boundary_faces(tets)
        groups = np.ones(len(faces), dtype=np.int32)
        corners = [int(np.argmin(np.linalg.norm(xyz - np.array(q), axis=1))) for q in ((0, 0, 0), (L, 0, 0), (0, W, 0))]
    corners = comm.bcast(corners, root=0)
    el = Elastic(xyz, tets, faces, groups, 1, nu, solver=solver)
    el.fix(vertices=[(corners[0], (0, 1, 2)), (corners[1], (1, 2)), (corners[2], (2,))])
    el.factorise()
    xs = comm.bcast(xyz[:, 0] if comm.rank == 0 else None, root=0)
    el.set_temperature(T_REF + 5.0 * xs + 2.0 * comm.bcast(xyz[:, 2] if comm.rank == 0 else None, root=0))
    s_case, rel = el.solve(thermal=True)
    sig = el.vertex_stress()
    if comm.rank == 0:
        rows.append({"case": "free block, temperature linear in x and z (20 to 140 K above reference)", "dofs": int(el.dofs),
                     "largest_von_mises_MPa": float(von_mises(sig).max()),
                     "scale_E_alpha_dT_MPa": E_REF * ALPHA_REF * 120.0, "relative_residual": float(rel)})
        Path(out).write_text(json.dumps({"schema": "935-cad-twin-head-stress-witness/1", "processes": comm.size,
                                         "mesh_size_mm": h, "element": "P2 tetrahedra on P1 geometry",
                                         "solver": solver, "solver_note": "mumps: one Cholesky factorisation, unit cases as right-hand sides; gamg: conjugate gradients on algebraic multigrid, relative tolerance 1e-10",
                                         "rows": rows}, indent=2) + "\n")
        print(json.dumps(rows, indent=1))


def main(argv) -> None:
    commands = {"thermal": thermal, "solid": solid, "remesh": remesh, "tetmesh": tetmesh, "witness": witness,
                "prepare": prepare_level, "solve": solve_level, "screen": screen, "record": record_cmd,
                "render": render}
    if len(argv) < 2 or argv[1] not in commands:
        raise SystemExit(__doc__)
    commands[argv[1]](*argv[2:])


if __name__ == "__main__":
    main(sys.argv)
