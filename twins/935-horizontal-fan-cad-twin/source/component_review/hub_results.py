"""Recover and check independent torque and spin bases before linear superposition."""
import argparse
from itertools import islice
import json
from pathlib import Path

import numpy as np
from hub_load import HUBS, CARDS, OMEGA, TORQUE, cards, digest

SPEEDS = (3000,6000,9000,12000)
MOMENTS = (5,10,20)


def centrifugal(x,tet,volume,rho,omega):
    # Straight C3D10 four-point rule, as in 935 assess_conforming_fea.py.
    b = np.full((4,4),.138196601125011)
    np.fill_diagonal(b,.585410196624968)
    edge = [(0,1),(1,2),(0,2),(0,3),(1,3),(2,3)]
    shape = np.column_stack([b*(2*b-1)]+[4*b[:,i]*b[:,j] for i,j in edge])
    loads = np.zeros_like(x)
    forces = (shape.T@b/4@x[tet[:,:4]])*(volume*rho*omega**2)[:,None,None]
    np.add.at(loads,tet,forces)
    loads[:,2] = 0
    return loads


def read_fields(path,meta,fixed):
    u,rf,stress,modes = [],[],[],[]
    def read(n,cols):
        next(stream)
        a = np.loadtxt(list(islice(stream,n)))
        if a.shape != (n,cols) or not np.isfinite(a).all():
            raise ValueError("incomplete solver output")
        return a

    with path.open() as stream:
        for line in stream:
            label = "".join(line.split())
            if label=="EIGENVALUEOUTPUT":
                for _ in range(4):
                    next(stream)
                result = read(6,5)
                if np.any(result[:,3]<=0) or np.any(result[:,4]!=0):
                    raise ValueError("invalid eigenvalues")
                modes.append(result[:,3].tolist())
                if len(modes)==2:
                    break  # Modal fields must never be used for static stress.
            elif label.startswith("displacements("):
                a = read(meta["nodes"],4)
                if not np.array_equal(a[:,0],np.arange(1,len(a)+1)):
                    raise ValueError("displacement node order")
                u.append(a[:,1:])
            elif label.startswith("forces("):
                a = read(meta["fixed"],4)
                if not np.array_equal(a[:,0],fixed+1):
                    raise ValueError("reaction node order")
                rf.append(a[:,1:])
            elif label.startswith("stresses("):
                a = read(4*meta["cells"],8)
                if (not np.array_equal(a[:,0],np.repeat(np.arange(1,meta["cells"]+1),4))
                        or not np.array_equal(a[:,1],np.tile(np.arange(1,5),meta["cells"]))):
                    raise ValueError("Gauss point order")
                stress.append(a[:,2:])
    if any(len(v)!=2 for v in (u,rf,stress)) or len(modes)!=2*int(meta["modal"]):
        raise ValueError("missing static or modal basis")
    return u,rf,stress,modes


def equilibrium(x,load,fixed,rf):
    # CCX prints the internal nodal forces at restraints, including any body load there.
    free = load.copy()
    free[fixed] = 0
    force_scale = np.linalg.norm(free,axis=1).sum()
    moment = np.cross(x,free)
    moment_scale = np.linalg.norm(moment,axis=1).sum()
    if min(moment_scale,force_scale)<=0:
        raise ValueError("empty load")
    force_error = np.linalg.norm(free.sum(axis=0)+rf.sum(axis=0))/force_scale
    mr = np.cross(x[fixed],rf).sum(axis=0)
    moment_error = np.linalg.norm(moment.sum(axis=0)+mr)/moment_scale
    if max(force_error,moment_error)>1e-4:
        raise ValueError(("unbalanced basis",force_error,moment_error))
    return dict(force_error=force_error,moment_error=moment_error,reaction_z_Nmm=mr[2])


def mises(s):
    xx,yy,zz,xy,xz,yz = s.T
    return np.sqrt(.5*((xx-yy)**2+(yy-zz)**2+(zz-xx)**2)+3*(xy**2+xz**2+yz**2))


def recover(folder):
    meta = json.loads((folder/"mesh.json").read_text())
    log = (folder/"solve.log").read_text()
    if (meta["deck_sha256"]!=digest(folder/"hub.inp") or meta["mesh_sha256"]!=digest(folder/"mesh.npz")
            or meta["stl_sha256"]!=HUBS[meta["variant"]] or meta["min_sicn"]<.1
            or "*ERROR" in log or "Job finished" not in log or "Version 2.23" not in log):
        raise ValueError("unverified solver inputs or run")
    with np.load(folder/"mesh.npz") as mesh:
        x,t,v,fixed,force = [mesh[k] for k in ["x","tet","volume","fixed","force"]]
    materials = cards()
    rho = materials[0]["density_g_cm3"]
    spin = centrifugal(x,t,v,rho*1e-9,OMEGA)
    u,rf,s,modes = read_fields(folder/"hub.dat",meta,fixed)
    balance = [equilibrium(x,load,fixed,reaction) for load,reaction in zip((force,spin),rf)]
    if abs(balance[0]["reaction_z_Nmm"]+TORQUE)>.01:
        raise ValueError("torque check failed")
    angle = np.sum(u[0]*force)/TORQUE
    if angle<=0:
        raise ValueError("nonpositive compliance")
    # A volume-weighted upper quantile, never the peak at a re-entrant corner.
    weights = np.repeat(v/4,4)
    results = []
    for mat in materials:
        for rpm in SPEEDS:
            ratio = mat["density_g_cm3"]/rho*(rpm/12000)**2
            for nm in MOMENTS:
                disp = (u[0]*(nm/20)+u[1]*ratio)*(materials[0]["young_modulus_GPa"]/mat["young_modulus_GPa"])
                vm = mises(s[0]*(nm/20)+s[1]*ratio)
                order = vm.argsort()
                p95 = vm[order[np.searchsorted(np.cumsum(weights[order]),.95*v.sum())]]
                results.append(dict(material=mat["id"],rpm=rpm,torque_Nm=nm,vm_p95_MPa=p95,
                                    vm_rms_MPa=np.sqrt(np.average(vm**2,weights=weights)),
                                    max_u_mm=np.linalg.norm(disp,axis=1).max()))
    return dict(mesh=meta,results_sha256=digest(folder/"hub.dat"),checks=balance,
                twist_rad=angle,stiffness_Nm_rad=TORQUE/1000/angle,aluminium_modes_Hz=modes,
                scenarios=results)


def compare(coarse,fine):
    rows = {}
    for field in ("vm_p95_MPa","vm_rms_MPa","max_u_mm"):
        rows[field] = max(abs(a[field]/b[field]-1) for a,b in zip(coarse["scenarios"],fine["scenarios"]))
    rows["stiffness"] = abs(coarse["stiffness_Nm_rad"]/fine["stiffness_Nm_rad"]-1)
    rows["ordered_modes"] = float(np.max(abs(np.array(coarse["aluminium_modes_Hz"])/
                                              np.array(fine["aluminium_modes_Hz"])-1)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("out",type=Path)
    a = parser.parse_args()
    report = dict(mechanical_validation=False,manufacturing_authorized=False,safe_speed_rpm=None,
                  cards_sha256=digest(CARDS),post_sha256=digest(Path(__file__)),
                  generator_sha256=digest(Path(__file__).with_name("hub_load.py")),variants={})
    for variant in HUBS:
        tiers = sorted((recover(f) for f in a.root.glob(variant+"-*") if f.is_dir()),
                       key=lambda r:-r["mesh"]["size_mm"])
        if len(tiers)<3 or len(set(t["mesh"]["size_mm"] for t in tiers))!=len(tiers):
            raise ValueError("expected at least three distinct levels")
        change = compare(tiers[-2],tiers[-1])
        print(variant,change,flush=True)
        report["variants"][variant] = dict(tiers=tiers,last_change=change,
            within_screen=bool(all(v<(.02 if k=="ordered_modes" else .05) for k,v in change.items())))
    with a.out.open("x") as stream:
        json.dump(report,stream,indent=2,allow_nan=False)


if __name__ == "__main__":
    main()
