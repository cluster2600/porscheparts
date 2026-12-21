"""Compare six exit fluxes on three grids, then check the stage at the inferred load."""
import json
from pathlib import Path
import sys
import re

import numpy as np

from prepare import study, model, row, rho, rematch
from match import budget, match
from report import feed_pressure, numbers, ports, reduce_case

checks = json.loads((study/"checks.json").read_text())
nominal = model["points"][1]


def faces(folder):
    """Recover the six exit patches in solver order for flux integration and plots."""
    mesh = folder/"constant/polyMesh"
    vertices = (mesh/"points").read_text().split("\n(\n",1)[1].split("\n)",1)[0]
    points = np.fromstring(vertices.replace("(","").replace(")",""),sep=" ").reshape(-1,3)*1000
    lines = (mesh/"faces").read_text().split("\n(\n",1)[1].splitlines()
    boundary = (mesh/"boundary").read_text()
    phi = (folder/"500/phi").read_text()
    for port in ports[1:]:
        n,start = map(int,re.search(port+r" .*?nFaces (\d+); startFace (\d+)",boundary).groups())
        ids = np.fromstring(" ".join(line[2:-1] for line in lines[start:start+n]),dtype=int,sep=" ").reshape(n,4)
        xyz = points[ids]
        assert np.all(xyz[:,:,2]==0)
        flux = numbers(phi.split("\n    "+port+"\n")[1])
        assert len(flux)==n
        yield port, xyz.mean(axis=1)[:,:2], flux


def projected(folder,h):
    # shortcut: project onto R2d bank outlines until explicit seals and fin passages exist.
    inside = {}
    for port,xy,flux in faces(folder):
        centre = [(-205 if port[0]=="L" else 205),120*(int(port[1])-2)]
        x,y = (xy-centre).T
        def overlap(n):
            a = ((np.arange(n)+.5)/n-.5)*h
            return (np.hypot(x[:,None,None]+a[:,None], y[:,None,None]+a)<52).mean(axis=(1,2))
        q = float(flux@overlap(32))
        assert 0<q<=flux.sum() and abs(flux@overlap(16)-q)<.001*flux.sum()
        inside[port]=q
    return inside


def measure(root, layout, pitch, trial=None):
    tag = layout + ("-"+trial if trial else "") + str(pitch)
    folder = root/tag
    data = json.loads((folder/"input.json").read_text())
    assert (data["layout"],data["h_mm"],data.get("trial")) == (layout,pitch,trial)
    assert data["source_sha256"] == checks[layout+"-1"]["air"]["checked_sha256"]
    assert "OPENFOAM=2406" in (folder/"run.log").read_text()
    result = reduce_case(folder)
    assert data["cells"] == result["cells"] and np.isclose(-result["mean_m3_s"]["feed"],data["flow"])
    assert data.get("left_pa",0) == (250 if trial=="bank" else 0)
    assert data.get("swirl_deg",0) == (5 if trial=="swirl" else 0)
    p = (folder/"0/p").read_text()
    for port in ports[1:]:
        value = re.search(port+r" .*?uniform ([-.0-9e+]+);",p)[1]
        assert np.isclose(float(value)*rho,data.get("left_pa",0) if port[0]=="L" else 0)
    if trial not in ("matched","corrected"):
        assert data["flow"] == nominal["flow"]
    speed = (folder/"0/U").read_text().split("\n(\n",1)[1].split("\n)",1)[0]
    u = np.fromstring(speed.replace("(","").replace(")",""),sep=" ").reshape(-1,3)
    w = -u[:,2]
    assert np.allclose(np.linalg.norm(u[:,:2],axis=1)/w,np.tan(np.radians(data.get("swirl_deg",0))))
    assert min(w)>0 and np.isclose(w.sum()*(pitch*.001)**2,data["flow"])
    assert np.isclose(.5*np.average((u*u).sum(axis=1),weights=w),data["kinetic_m2_s2"])
    demand = rho*(result["static_feed_pa_at_density_1"]+data["kinetic_m2_s2"])
    feed = numbers((folder/"400/phi").read_text().split("\n    feed\n")[1])
    _,p400 = feed_pressure(folder,400,feed)
    change = 100*abs(rho*(p400+data["kinetic_m2_s2"])/demand-1)
    q = [result["mean_m3_s"][p] for p in ports[1:]]
    return dict(data,**result,projected_final_m3_s=projected(folder,pitch),required_pa=demand,spread_pct=100*np.ptp(q)/np.mean(q),
                min_l_s=1000*min(q), pressure_snapshot_change_pct=change,
                stable=bool(change<1 and result["max_balance_pct"]<.1 and result["max_window_shift_pct"]<1))


def compare(root, layout):
    cases = [measure(root,layout,h) for h in (10,8,6)]
    medium,fine = cases[1:]
    change = 100*max(abs(q/fine["mean_m3_s"][k]-1) for k,q in medium["mean_m3_s"].items())
    delta = 100*abs(medium["required_pa"]/fine["required_pa"]-1)
    shadow = 100*max(abs(q/fine["projected_final_m3_s"][k]-1) for k,q in medium["projected_final_m3_s"].items())
    passed = bool(change<3 and delta<3 and all(c["stable"] for c in cases))
    result = dict(cases=cases, max_flow_change_pct=change, pressure_change_pct=delta,
                  projected_change_pct=shadow,
                  numerical_screen_pass=passed, additional_load_pa={}, trials={})
    if passed:
        for extra in (0,250,500,1000):
            c = dict(fine, static_feed_pa_at_density_1=fine["static_feed_pa_at_density_1"]+extra/rho)
            point = match(model,c,row)
            assert np.isclose(point["required_pa"],fine["required_pa"]+extra)
            result["additional_load_pa"][str(extra)] = point
    return result


if __name__=="__main__":
    root = Path(sys.argv[1])
    layouts = {key:compare(root,key) for key in ("low","tall","oval","split","tuned")}
    for name, result in layouts.items():
        if not result["numerical_screen_pass"]:
            continue
        trials = ("matched","swirl","bank") if name in ("oval","split","tuned") else ("matched",)
        if name=="tuned":
            trials+=("corrected",)
        for trial in trials:
            c = measure(root,name,6,trial)
            if trial in ("matched","corrected"):
                point = (rematch(root/"tuned-matched6") if trial=="corrected" else
                         match(model,result["cases"][-1],row,include_point=True)["point"])
                for key in ("flow","rpm"):
                    assert np.isclose(point[key],c[key])
                assert np.isclose(point["pressure_pa"],c["available_pa"])
                c["pressure_residual_pct"] = 100*(c["required_pa"]/c["available_pa"]-1)
            result["trials"][trial] = c
    print(json.dumps(dict(installed_flow_verified=False,solver="OpenFOAM v2406 simpleFoam kOmegaSST",
                     density_kg_m3=rho,shaft_budget_w=budget,nominal_available_pa=nominal["pressure_pa"],
                     layouts=layouts),indent=2,allow_nan=False))
