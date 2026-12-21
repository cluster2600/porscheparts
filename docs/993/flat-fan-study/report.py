"""Reduce the last 100 SIMPLE iterations and independently sum the final face fluxes."""
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np

ports = ["feed","L1","L2","L3","R1","R2","R3"]


def numbers(text):
    return np.fromstring(text.split("\n(\n",1)[1].split("\n)",1)[0],sep=" ")


def feed_pressure(case, step, feed_flux):
    pressure = numbers((case/str(step)/"p").read_text())
    mesh = case/"constant/polyMesh"
    first = int(re.search(r"feed .*?startFace (\d+)",(mesh/"boundary").read_text())[1])
    owners = numbers((mesh/"owner").read_text()).astype(int)[first:first+len(feed_flux)]
    static = np.average(pressure[owners],weights=-feed_flux)
    return len(pressure),static


def reduce_case(case, ports=ports):
    log = (case/"run.log").read_text()
    assert "Mesh OK." in (case/"mesh.log").read_text() and log.strip().endswith("End")
    history = np.stack([np.loadtxt(case/"postProcessing"/k/"0/surfaceFieldValue.dat") for k in ports])
    assert np.all(history[:,:,0] == np.arange(5,501,5)) and np.isfinite(history).all()
    end = history[:,-20:,1]
    avg = end.mean(axis=1)
    assert avg[0] < 0 and min(avg[1:]) > 0
    phi = (case/"500/phi").read_text()
    face_flux = [numbers(phi.split("\n    "+key+"\n")[1]) for key in ports]
    assert np.allclose([q.sum() for q in face_flux],end[:,-1],atol=1e-7)
    cells,static = feed_pressure(case,500,face_flux[0])
    return dict(cells=cells, mean_m3_s=dict(zip(ports,avg)),
                max_balance_pct=100*max(abs(end.sum(axis=0)/end[0])),
                max_window_shift_pct=100*max(abs((end[:,:10].mean(axis=1)-end[:,10:].mean(axis=1))/avg)),
                static_feed_pa_at_density_1=static,
                reverse_outlet_m3_s=sum(-q[q<0].sum() for q in face_flux[1:]),
                last_phi_sha256=hashlib.sha256((case/"500/phi").read_bytes()).hexdigest())


if __name__ == "__main__":
    root = Path(sys.argv[1])
    results = {}
    for n in ("270","300"):
        model = json.loads((root/(n+".json")).read_text())
        folder = root/n
        topo = json.loads((folder/"readback.json").read_text())
        for name, props in topo.items():
            assert props["open_or_nonmanifold"] == 0 and props["regions"] == 1 and props["min_triangle"] > 0
            props["sha256"] = hashlib.sha256((folder/(name+".stl")).read_bytes()).hexdigest()
        results[n] = dict(model=model, solids=topo, installed_flow_verified=False)
        for prefix, key in (("c","direct"), ("w","expanded")):
            cases = [reduce_case(root/f"{prefix}{n}-{h}") for h in (12,8,6)]
            q = np.array([list(c["mean_m3_s"].values()) for c in cases])
            assert np.allclose(-q[:,0],model["points"][1]["flow"])
            diff = max(abs(q[-2]/q[-1]-1))*100
            results[n][key] = dict(cases=cases, max_fine_change_pct=diff,
                              outlet_checks_pass=bool(diff<3 and all(c["max_balance_pct"]<.1 and
                              c["max_window_shift_pct"]<1 for c in cases)))
            print(n, q, diff)
    (root/"results.json").write_text(json.dumps(results, indent=2,allow_nan=False)+"\n")
