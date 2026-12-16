"""CPU-only, prescribed small end rotation of synthetic F3 shells."""
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
IMAGE = "sha256:c9772ae9223a4f800a3ceda77d2494e67e34c8526eb0f204b3c8e052266641b4"
INPUT_SHA = "774de04ca9fcc3513b5040ee053aa56bc3687d9167d70e439ddd43b6bcb5c8a3"
THETA = 0.001
NU = 0.30
TIMEOUT = 90
CASES = ("closed", "opening", "opening_divider", "open", "open_divider")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def parameters():
    f = HERE / "inputs.json"
    if not f.exists():
        f = HERE.parent / "aperture/inputs.json"
    require(sha(f) == INPUT_SHA, "F3 dimensions or elastic reference changed")
    p = json.loads(f.read_text())
    bounds = p["mesh_extents_XYZ_mm"]
    require(bounds["C2/Cover"] == [[449,1818],[-165,165],[446,464]]
            and bounds["C2/Side_L"] == [[449,1818],[139,165],[197,446]]
            and p["lid_edges_at_y0_mm"] == [449,860,1100,1818]
            and p["lid_edges_at_x980_mm"] == [-165,-133,133,165]
            and p["thickness_mm"] == 3, "Incompatible geometry")
    return p["reference"]["G_MPa"]


def grid(breaks, size):
    pts = []
    for a, b in zip(breaks, breaks[1:]):
        count = max(2, math.ceil((b-a)/size))
        pts.extend(a + (b-a)*j/count for j in range(count))
    return pts + [breaks[-1]]


def mesh(case, size):
    require(case in CASES and 6 <= size <= 80, "Unsupported case or element size")
    x = grid((449, 860, 1100, 1818), size)
    y = grid((-163.5, -133, 133, 163.5), size)
    z = grid((198.5, 295.5, 462.5), size)
    pts, elements = {}, []
    area = 0

    def node(point):
        key = tuple(round(u, 9) for u in point)
        return pts.setdefault(key, len(pts)+1)

    def strip(path, omit=False):
        nonlocal area
        for a,b in zip(x, x[1:]):
            for (y1,z1),(y2,z2) in zip(path, path[1:]):
                if omit and 860 <= a < b <= 1100 and -133 <= y1 < y2 <= 133:
                    continue
                area += (b-a)*math.hypot(y2-y1,z2-z1)
                c,ym,zm = (a+b)/2, (y1+y2)/2, (z1+z2)/2
                corners = [(a,y1,z1),(b,y1,z1),(b,y2,z2),(a,y2,z2)]
                mid = [(c,y1,z1),(b,ym,zm),(c,y2,z2),(a,ym,zm)]
                elements.append([node(p) for p in corners+mid])

    for side in (-163.5, 163.5):
        strip([(side,v) for v in z])
    strip([(v,198.5) for v in y])
    has_lid = case in ("closed", "opening", "opening_divider")
    cut = case.startswith("opening")
    divider = case.endswith("_divider")
    if has_lid:
        strip([(v,462.5) for v in y], cut)
    if divider:
        strip([(v,295.5) for v in y])
    check = 1369*(528+327*(1+has_lid+divider)) - 240*266*cut
    require(abs(area-check) < 1e-4 and elements, "Shell area mismatch")
    return pts, elements, check


def deck(case, size, theta, restrained):
    require(0 < abs(theta) <= 0.002, "Small nonzero rotation in radians required")
    pts, elements, area = mesh(case, size)
    lines = ["*HEADING", "F3 assumption only", "*NODE,NSET=ALLN"]
    lines.extend(f"{n},{x},{y},{z}" for (x,y,z),n in pts.items())
    lines.append("*ELEMENT,TYPE=S8R,ELSET=ALLE")
    lines.extend(str(i)+","+",".join(map(str,e)) for i,e in enumerate(elements,1))
    lines.extend(["*MATERIAL,NAME=ISO", "*ELASTIC", f"{2*(1+NU)*parameters():.11g},{NU}",
                  "*SHELL SECTION,ELSET=ALLE,MATERIAL=ISO", "3.", "*STEP", "*STATIC", "*BOUNDARY"])
    prescribed = {}
    for (x,y,z),n in pts.items():
        if x in (449,1818):
            if restrained or (x,y,z) == (449,-163.5,198.5):
                lines.append(f"{n},1,1")
            r = 0 if x == 449 else theta
            prescribed[n] = (x,y,z,-r*(z-330.5),r*y)
            lines += [f"{n},2,2,{-r*(z-330.5):.12g}", f"{n},3,3,{r*y:.12g}"]
    lines.extend(["*NODE PRINT,NSET=ALLN", "U", "RF", "*EL PRINT,ELSET=ALLE,TOTALS=ONLY", "ELSE", "*END STEP"])
    return ("\n".join(lines)+"\n").encode(), len(pts), len(elements), area, prescribed


def run(directory):
    cid = directory.resolve() / "container.cid"
    command = ["docker","run","--pull=never","--rm","--cidfile",str(cid),"--network=none","--read-only",
               "--cpus=1","--memory=3g","--memory-swap=3g","--pids-limit=256","--cap-drop=ALL",
               "--security-opt=no-new-privileges","--tmpfs=/tmp:rw,nosuid,size=64m",
               "--mount",f"type=bind,src={directory.resolve()},dst=/job","--workdir=/job",
               "--env","OMP_NUM_THREADS=1","--env","OPENBLAS_NUM_THREADS=1",
               "--env","CCX_NPROC_RESULTS=1","--env","CCX_NPROC_EQUATION_SOLVER=1",
               "--entrypoint","/usr/bin/ccx",IMAGE,"-i","model"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        if cid.exists() and re.fullmatch("[a-f0-9]{64}", cid.read_text().strip()):
            subprocess.run(["docker","rm","--force",cid.read_text().strip()], capture_output=True, timeout=30)
        raise
    log = done.stdout+"\n"+done.stderr
    (directory/"log.txt").write_text(log)
    require(done.returncode == 0, "Solver failed, inspect log")


def parse(text, count, prescribed, theta, locked):
    def rows(data):
        entries = [line.split() for line in data.splitlines() if line.strip()]
        values = {int(n): (float(x),float(y),float(z)) for n,x,y,z in entries}
        require(len(entries) == count and values.keys() == set(range(1,count+1))
                and all(math.isfinite(v) for row in values.values() for v in row),
                "Incomplete nodal output")
        return values

    u, f = text.split("displacements (")[1].split("forces (")
    f, e = f.split("total internal energy")
    displacement = rows(u.split("\n",1)[1])
    reaction = rows(f.split("\n",1)[1])
    energy = float(e.split("\n",1)[1].strip())
    torques = {449: 0.0, 1818: 0.0}
    resultant = [0.,0.,0.]
    for n,(x,y,z,uy,uz) in prescribed.items():
        require(math.dist(displacement[n][1:],(uy,uz)) < 1e-6, "End rotation mismatch")
        fx,fy,fz = reaction[n]
        torques[x] += y*fz - (z-330.5)*fy
        for j,force in enumerate((fx,fy,fz)):
            resultant[j] += force
    max_axial = max(abs(displacement[n][0]) for n in prescribed)
    require((max_axial < 1e-6) == locked, "Unexpected axial end constraint")
    torque = torques[1818]
    require(math.isfinite(energy) and energy > 0 and torque*theta > 0, "Invalid energy or torque")
    checks = [abs(torque*theta/(2*energy)-1), abs(sum(torques.values())/torque),
              math.sqrt(sum(v*v for v in resultant))*163.5/abs(torque)]
    require(max(checks) < 1e-5, "Energy, torque or translational residual exceeded")
    return {"ELSE_N_mm": energy, "rear_torque_N_mm": round(torque,7),
            "max_axial_end_displacement_mm": max_axial,
            "equivalent_N_m2": round(torque*1369/theta/1e6,6),
            "relative_residuals": [float(f"{v:.4g}") for v in checks]}


def study(root, replay=False):
    results = {}
    for locked in (False,True):
        mode = "locked" if locked else "free"
        for case in CASES:
            for size in (55,35,24,18):
                if size == 18 and not case.startswith("opening"):
                    continue
                rotations = [THETA]
                if (case, size, locked) == ("opening",35,False):
                    rotations.append(-THETA/2)
                for theta in rotations:
                    key = f"{case}_{size}_{mode}" + ("_reverse" if theta < 0 else "")
                    directory = root / key
                    data,nodes,elements,area,bc = deck(case,size,theta,locked)
                    inp, dat = directory/"model.inp", directory/"model.dat"
                    if not replay:
                        directory.mkdir(parents=True, exist_ok=False)
                        inp.write_bytes(data)
                        run(directory)
                    require(inp.read_bytes() == data, "Input deck changed")
                    log = (directory/"log.txt").read_text()
                    require(all(t in log for t in ("CalculiX Version 2.21","Job finished","Using up to 1 cpu"))
                            and "*ERROR" not in log and "*WARNING" not in log, "Invalid solver log")
                    result = parse(dat.read_text(),nodes,bc,theta,locked)
                    results[key] = {"elements":elements, "nodes":nodes, "area_mm2":area, **result,
                                    "inp_sha256":sha(inp), "dat_sha256":sha(dat)}

    def stiffness(case, size, mode):
        return results[f"{case}_{size}_{mode}"]["equivalent_N_m2"]

    reverse = results["opening_35_free_reverse"]
    forward = results["opening_35_free"]
    require(abs(4*reverse["ELSE_N_mm"]/forward["ELSE_N_mm"]-1) < 1e-5
            and abs(2*reverse["rear_torque_N_mm"]/forward["rear_torque_N_mm"]+1) < 1e-5,
            "Failed reversal or amplitude check")
    bredt = 4*parameters()*(327*264)**2*3/(2*(327+264))/1e6
    require(abs(stiffness("closed",24,"free")/bredt-1) < 0.01, "Closed shell unit control")
    require(stiffness("open",24,"free") < 0.001*bredt, "Unexpected closed-path stiffness in U")
    changes = {}
    for mode in ("free", "locked"):
        aperture = stiffness('opening',18,mode)
        divided = stiffness('opening_divider',18,mode)
        changes[mode] = {
            "opening_change_24_to_18_pct":round(100*(aperture/stiffness("opening",24,mode)-1),4),
            "divider_change_24_to_18_pct":round(100*(divided/stiffness("opening_divider",24,mode)-1),4),
            "divider_gain_at_18_pct":round(100*(divided/aperture-1),4)}
    return {"scope":"F3 idealised finite tunnel only. No vehicle or joint prediction.",
            "script_sha256":sha(Path(__file__)), "inputs_sha256":INPUT_SHA,
            "solver":"CalculiX 2.21", "image":IMAGE, "G_MPa":parameters(), "nu":NU,
            "theta_rad":THETA, "reverse_theta_rad":-THETA/2, "length_mm":1369,
            "closed_Bredt_N_m2":bredt, "sensitivity":changes,
            "residual_order":["energy","torque","force"], "residual_limit":1e-5,
            "max_relative_residual":max(max(r["relative_residuals"]) for r in results.values()),
            "vehicle_torsion_Nm_per_degree":None, "manufacturing_authorised":False,
            "strength_evaluated":False, "runs":results}


if __name__ == "__main__":
    if len(sys.argv) not in (2,3) or len(sys.argv)==3 and sys.argv[2] != "--replay":
        sys.exit("Usage: solve.py FRESH_RAW_DIRECTORY [--replay]")
    root = Path(sys.argv[1])
    replay = len(sys.argv) == 3
    require(replay or not root.exists(), "Choose a new raw directory")
    print(json.dumps(study(root,replay), indent=2, allow_nan=False))
