"""935 B trial. Integrate the 44 solids and screen rotation under explicit assumptions."""
import argparse
import json
from pathlib import Path

import numpy as np
from hub_load import CARDS, cards, digest
from hub_results import SPEEDS

BASE = "a53b1d153d0af1e69f5da1e8ee40ccf4f4bf28d034c45f1ff778bd40724d5160"
METAL = {"Wheel", "Hub", "Carrier", "Cover", "Retainer", "ClampRing"}
INPUT = {"Hub","Washer","Nut","Retainer","StrapAC","Screw1","Screw2","Screw3","Screw4",
         *(k+i for k in ("Stud","Cap","Sleeve") for i in "AC")}


def ingredients(base,trial):
    a = base/"corrected/assembly.json"
    change = json.loads((trial/"bearing/bearing-screen.json").read_text())
    if (digest(a)!=BASE or change["assembly_sha256"]!=BASE or change["fit_verified"]
            or change["manufacturing_authorized"]):
        raise ValueError("wrong mounting trial")
    around = change["surrounding"]
    static = json.loads((base/"checks/checks.json").read_text())
    if (static["assembly_sha256"]!=BASE or static["interference_pairs"] or static["drive_inside"]
            or static["drive_crossings"] or len(around["sampled_approach"])!=45
            or any(r["first_hits_mm"] for r in around["sampled_approach"].values())
            or any(r["inside"] or r["intersecting_pairs"] for r in around["drive"].values())
            or len(around["cross_pairs_mm3"])!=195 or len(change["trial_overlap_mm3"])!=10
            or any(abs(v)>1e-8 for s in (around["cross_pairs_mm3"],change["trial_overlap_mm3"])
                   for v in s.values())):
        raise ValueError("check interferences")
    parts = json.loads(a.read_text())["parts"] | change["trial_assets"]
    if len(parts)!=44 or set(parts) != set(around["sampled_approach"])-{"Drive"}:
        raise ValueError("incomplete assembly")
    for name, row in parts.items():
        folder = trial/"bearing" if name in change["trial_assets"] else base/"corrected"
        path = folder/(name+".stl")
        if digest(path)!=row["sha256"] or not row["mesh_pass"] or row["bodies"]!=1:
            raise ValueError("changed solid "+name)
        yield name,path,row


def integrate(tri):
    """Signed tetrahedron sums about the shaft axis. Input mm, unit density."""
    vol,polar = 0.,0.
    moment = np.zeros(3)
    for i in range(0,len(tri),40000):
        t = tri[i:i+40000].astype(float)
        v = np.einsum("ij,ij->i",t[:,0],np.cross(t[:,1],t[:,2]))/6
        vol += v.sum()
        moment += v@t.sum(axis=1)/4
        r = t[:,:,:2]
        polar += v@((r*r).sum(axis=(1,2))+(r.sum(axis=1)**2).sum(axis=1))/20
    if vol<=0 or polar<=0 or not np.isfinite([vol,polar,*moment]).all():
        raise ValueError("invalid mass integral")
    return dict(volume_mm3=vol,centre_mm=(moment/vol).tolist(),polar_mm5=polar)


def geometry(base,trial):
    import manifold3d as m
    from assemble import solid, binary_triangles
    from mount_screen import envelope
    drive = base/"input/drive.npz"
    if digest(drive)!=json.loads((base/"input/inputs.json").read_text())["drive_frame_sha256"]:
        raise ValueError("wrong scan")
    with np.load(drive) as scan:
        upper = envelope(scan["v"],scan["f"],False,.05)
    lower = np.full(len(upper),np.inf)
    parts = {}
    for name,path,meta in ingredients(base,trial):
        tri = binary_triangles(path.read_bytes())
        summary = integrate(tri)
        if not np.isclose(summary["volume_mm3"],meta["signed_volume_mm3"],rtol=1e-7):
            raise ValueError("volume mismatch")
        parts[name] = dict(summary,sha256=meta["sha256"])
        vertices = tri.reshape(-1,3).astype(float)
        if np.max(np.linalg.norm(vertices[:,:2],axis=1))>=140:
            raise ValueError("truncated radial sweep")
        low = envelope(vertices,np.arange(len(vertices)).reshape(-1,3),True,.05)
        lower = np.minimum(lower,low)
        if name=="Wheel":
            rim = float(np.linalg.norm(vertices[:,:2],axis=1).max())
            wheel = solid(path)[0]
            tips = wheel-m.Manifold.cylinder(140,92,circular_segments=360,center=True)
            blades = []
            for body in tips.decompose():
                mesh = body.to_mesh64()
                blades.append(integrate(mesh.vert_properties[mesh.tri_verts]))
            if len(blades)!=9 or tips.status()!=m.Error.NoError:
                raise ValueError("check blade boundaries")
    return dict(parts=parts,blade_segments=blades,rim_mm=rim,
                axial_bound_outside_r13p1_mm=float((lower-upper)[262:].min()))


def mass(geom,material):
    # Approximate the 81 g NSK bearing by a uniform annulus. Split it and the
    # flexible disc evenly for the two-inertia study. Unknown loads are excluded.
    total = wheel_mass = ji = jo = 0.
    breakdown = {}
    for name,shape in geom["parts"].items():
        rho = material["density_g_cm3"] if name in METAL else 7.85
        if name=="Coupling":
            rho = 1.15
        elif name=="Bearing":
            rho = 81000/shape["volume_mm3"]
        kg = shape["volume_mm3"]*rho*1e-6
        inertia = shape["polar_mm5"]*rho*1e-12
        fraction = .5 if name in ("Coupling","Bearing") else float(name in INPUT)
        total += kg
        ji += fraction*inertia
        jo += (1-fraction)*inertia
        if name=="Wheel":
            wheel_mass = kg
        breakdown[name] = dict(kg=kg,J_kg_m2=inertia,input_share=fraction)
    return dict(kg=total,wheel_kg=wheel_mass,input_J=ji,output_J=jo,parts=breakdown)


def torsion(ji,jo,k):
    """Return the nonrigid eigenfrequency and the fixed-input limit, in Hz."""
    if min(ji,jo,k)<=0 or not np.isfinite([ji,jo,k]).all():
        raise ValueError("expected positive inertias and connected stiffness")
    return np.sqrt(k*(1/ji+1/jo))/(2*np.pi),np.sqrt(k/jo)/(2*np.pi)


def spinning(geometry,material,stiffness):
    values = mass(geometry,material)
    ji,jo = values["input_J"],values["output_J"]
    blade_mr = np.array([v["volume_mm3"]*np.linalg.norm(v["centre_mm"][:2])
                         for v in geometry["blade_segments"]])*material["density_g_cm3"]*1e-9
    speed = []
    for rpm in SPEEDS:
        omega = rpm*np.pi/30
        speed.append(dict(rpm=rpm,shaft_Hz=rpm/60,blade_pass_Hz=9*rpm/60,
                          tip_m_s=omega*geometry["rim_mm"]/1000,
                          energy_J=.5*(ji+jo)*omega**2,
                          per_g_mm_N=1e-6*omega**2,
                          blade_outboard_force_N=[float(op(blade_mr)*omega**2) for op in (min,max)]))
    modes = []
    for e,k in sorted(stiffness.items()):
        for scale in (0,1,10,100):
            freq,locked = torsion(ji*(1+scale),jo,k)
            modes.append(dict(E_MPa=e,k_Nm_rad=k,extra_input_J_multiple=scale,
                              mode_Hz=freq,fixed_input_Hz=locked,
                              order_1_rpm=60*freq,order_9_rpm=60*freq/9))
    return dict(mass=values,rotation=speed,bonded_modes=modes)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("components",type=Path)
    cli.add_argument("trial",type=Path)
    a = cli.parse_args()
    geom = geometry(a.components,a.trial)
    disc = a.trial/"disc/result.json"
    data = json.loads(disc.read_text())
    if (data["assembly_sha256"]!=BASE or data["final_relative_change"]>.01
            or data["measured_stiffness_Nm_rad"] is not None
            or data["source_sha256"]!=digest(Path(__file__).with_name("disc_load.py"))):
        raise ValueError("unexpected disc study")
    stiffness = {row["E_MPa"]:row["stiffness_Nm_rad"] for row in data["scenarios"]}
    receipt = dict(geometry=geom,source_sha256=digest(Path(__file__)),cards_sha256=digest(CARDS),
                   disc_sha256=digest(disc),bearing_sha256=digest(a.trial/"bearing/bearing-screen.json"),
                   calibrated=False,physical_fit=False,safe_speed_rpm=None,manufacturing_authorized=False,
                   scenarios={row["id"]:spinning(geom,row,stiffness) for row in cards()})
    with (a.trial/"spin.json").open("x") as f:
        json.dump(receipt,f,indent=2,allow_nan=False)


if __name__ == "__main__":
    main()
