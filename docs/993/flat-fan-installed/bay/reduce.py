"""Recheck boundary flux and distinguish the extraction plane from the fan plane."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from report import feed_pressure, numbers


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


here=Path(__file__).resolve().parent
source=here.parent/"geometry/inlet.json"
side=json.loads(source.read_text())["side"]
rho=side["rho_kg_m3"]


def vectors(path):
    raw=path.read_text().split("\n(\n",1)[1].split("\n)",1)[0]
    return np.fromstring(raw.replace("("," ").replace(")"," "),sep=" ").reshape(-1,3)


def fan_plane(case):
    # Internal horizontal faces on the annular duct mouth. Owners are below neighbours.
    mesh=case/"constant/polyMesh"
    points=vectors(mesh/"points")
    raw=(mesh/"faces").read_text().split("\n(\n",1)[1].split("\n)",1)[0]
    faces=np.fromstring(raw.replace("4("," ").replace(")"," "),sep=" ",dtype=int).reshape(-1,4)
    owner=numbers((mesh/"owner").read_text()).astype(int)
    other=numbers((mesh/"neighbour").read_text()).astype(int)
    faces=faces[:len(other)]
    at_z=np.all(np.isclose(points[faces,2],.294),axis=1)
    radii=np.linalg.norm(points[faces,:2].mean(axis=1),axis=1)
    at=at_z&(radii>.0893)&(radii<.15)
    a,b=owner[:len(other)][at],other[at]
    assert np.all(a<b)
    dz=94/round(94/json.loads((case/"input.json").read_text())["h_target_mm"])
    return a,b,at,6/(6+dz)


def plane(case,step,section):
    a,b,at,weight=section
    p=numbers((case/str(step)/"p").read_text())
    u=vectors(case/str(step)/"U")
    q=-numbers((case/str(step)/"phi").read_text())[at]
    assert abs(4*q.sum()/side["q_m3_s"]-1)<.005
    vel=weight*u[a]+(1-weight)*u[b]
    total=weight*p[a]+(1-weight)*p[b]+.5*(vel**2).sum(axis=1)
    return dict(loss_pa=-rho*np.average(total,weights=q),
                return_pct=-100*q[q<0].sum()/q.sum(),net_m3_s=4*q.sum())


def check(case,extended,start=0):
    meta=json.loads((case/"input.json").read_text())
    meta.setdefault("extraction_mm",294)
    assert meta["extraction_mm"]==(200 if extended else 294)
    assert "Mesh OK." in (case/"mesh.log").read_text() and (case/"run.log").read_text().strip().endswith("End")
    patches=["feed","window"]
    history=np.stack([np.loadtxt(case/"postProcessing"/key/str(start)/"surfaceFieldValue.dat") for key in patches])
    assert np.isfinite(history).all() and np.all(history[:,:,0]==start+np.arange(5,501,5))
    tail=history[:,-20:,1]
    balance=100*max(abs(tail.sum(axis=0)/tail[0]))
    assert np.allclose(4*tail[0],side["q_m3_s"])
    section=fan_plane(case) if extended else None
    rows=[]
    for n in range(start+300,start+501,100):
        path=case/str(n)/"phi"
        text=path.read_text()
        f,w=[numbers(text.split("\n    "+key+"\n")[1]) for key in patches]
        assert np.allclose([f.sum(),w.sum()],history[:,(n-start)//5-1,1])
        assert len(f)==meta["feed_faces"] and len(w)==meta["window_faces"] and f.min()>0
        cells,static=feed_pressure(case,n,f)
        assert cells==meta["cells"]
        loss=-rho*(static+.5*meta["speed_m_s"]**2)
        record=dict(step=n,extraction_loss_pa=loss,window_reverse_pct=100*w[w>0].sum()/f.sum())
        if extended:
            record["mouth"]=plane(case,n,section)
        rows.append(record)
    drift=100*abs(rows[-2]["extraction_loss_pa"]/loss-1)
    return dict(mesh=meta,final_phi_sha256=sha(path),final_p_sha256=sha(path.with_name("p")),
                final_u_sha256=sha(path.with_name("U")),
                max_imbalance_pct=balance,extraction_shift_pct=drift,history=rows)


def reduce(base):
    report=dict(status="imposed_fresh_flow_diagnostic",installed_verified=False,
                source_sha256=sha(source),flow_m3_s=side["q_m3_s"],rho_kg_m3=rho,
                path_budget_pa=side["existing_path_allowance_pa"])
    for key in ("direct","extended","wide","raised","both","settle"):
        path=base/{"direct":"","extended":"deep"}.get(key,key)
        cases=[]
        grids=["coarse","medium","fine"]
        if key not in ("direct","settle"):
            grids.append("refined")
        for name in grids:
            if key=="settle":
                for field in ("phi","U","p","nut","omega","k"):
                    assert sha(path/name/"500"/field)==sha(base/"raised"/name/"500"/field)
            cases.append(check(path/name,key!="direct",500 if key=="settle" else 0))
        for c in cases:
            assert c["mesh"]["roof_mm"]==(378 if key in ("raised","both","settle") else 336)
            assert abs(c["mesh"]["window_m2"]/side["section_area_m2"]-(2 if key in ("wide","both") else 1))<.04
        p=[row["history"][-1]["extraction_loss_pa"] for row in cases]
        change=100*abs(p[-2]/p[-1]-1)
        report[key]=dict(cases=cases,extraction_change_pct=change,extraction_checks_pass=bool(change<3 and all(
            row["max_imbalance_pct"]<.1 and row["extraction_shift_pct"]<1 for row in cases)))
        if key!="direct":
            ends=[row["history"][-1]["mouth"]["loss_pa"] for row in cases]
            report[key]["mouth_change_pct"]=100*abs(ends[-2]/ends[-1]-1)
            report[key]["mouth_9_to_7_pct"]=100*abs(ends[1]/ends[2]-1)
            report[key]["mouth_shifts_pct"]=[100*abs(row["history"][-2]["mouth"]["loss_pa"]/v-1)
                                              for row,v in zip(cases,ends)]
            report[key]["mouth_checks_pass"]=bool(report[key]["mouth_change_pct"]<3 and
                max(report[key]["mouth_shifts_pct"])<1 and max(c["max_imbalance_pct"] for c in cases)<.1)
    return report


if __name__=="__main__":
    print(json.dumps(reduce(Path(sys.argv[1])),indent=2,allow_nan=False))
