"""Use OpenFOAM cell centres for the internal axial station reconstruction."""
from pathlib import Path
import re
import sys
import json

import numpy as np
from report import numbers
from bay.reduce import vectors,sha,side,rho
from sector import angle,levels,source


def reduce_one(case,first,linear):
    meshlog=(case/"mesh.log").read_text()
    assert "Mesh OK." in meshlog and (case/"run.log").read_text().rstrip().endswith("End")
    assert ("linearUpwind" in (case/"system/fvSchemes").read_text())==linear
    meta=json.loads((case/"input.json").read_text())
    assert meta["source_sha256"]==sha(source)
    n=meta["n"]
    mesh=case/"constant/polyMesh"
    for file in ("points","faces","owner","neighbour","boundary"):
        assert sha(mesh/file)==sha(first/"constant/polyMesh"/file)
    points=vectors(mesh/"points")
    raw=(mesh/"faces").read_text().split("\n(\n",1)[1].split("\n)",1)[0]
    faces=np.fromstring(raw.replace("4("," ").replace(")"," "),sep=" ",dtype=int).reshape(-1,4)
    mouth=np.flatnonzero(np.all(np.isclose(points[faces,2],.294),axis=1))
    assert mouth.tolist()==meta["mouth"] and len(mouth)==n
    lo=numbers((mesh/"owner").read_text()).astype(int)[mouth]
    hi=numbers((mesh/"neighbour").read_text()).astype(int)[mouth]
    z=numbers((first/"0/Cz").read_text())
    assert len(z)==5*n*n and np.all(z[lo]<.294) and np.all(z[hi]>.294)
    weight=(z[hi]-.294)/(z[hi]-z[lo])
    # Sector face area is sin(angle)/2 times the squared-radius difference.
    factor=2*np.pi/np.sin(angle)
    patches=("feed","window")
    h=np.stack([np.loadtxt(case/"postProcessing"/k/"0/surfaceFieldValue.dat") for k in patches])
    assert np.all(h[:,:,0]==np.arange(5,501,5)) and np.isfinite(h).all()
    end=h[:,-20:,1]
    assert np.allclose(end[0]*factor,side["q_m3_s"])
    history=[]
    for step in (300,400,500):
        path=case/str(step)
        p=numbers((path/"p").read_text())
        u=vectors(path/"U")
        phi=(path/"phi").read_text()
        q=-numbers(phi)[mouth]
        assert abs(factor*q.sum()/side["q_m3_s"]-1)<.001
        assert np.allclose([numbers(phi.split("\n    "+k+"\n")[1]).sum() for k in patches],h[:,step//5-1,1])
        vel=u[lo]*weight[:,None]+u[hi]*(1-weight[:,None])
        static=weight*p[lo]+(1-weight)*p[hi]
        total=static+.5*(vel**2).sum(1)
        history.append(dict(step=step,flow_m3_s=q.sum()*factor,return_pct=-100*q[q<0].sum()/q.sum(),
                            static_deficit_pa=-rho*np.average(static,weights=q),
                            total_deficit_pa=-rho*np.average(total,weights=q)))
    return dict(n=n,cells=len(z),speed_m_s=meta["speed"],area_m2=meta["section_m2"],
                max_non_orthogonality_deg=float(re.search("non-orthogonality Max: ([.0-9]+)",meshlog)[1]),
                history=history,max_balance_pct=100*max(abs(end.sum(0)/end[0])),
                snapshot_shift_pct=100*abs(history[-2]["total_deficit_pa"]/history[-1]["total_deficit_pa"]-1),
                sha256={k:sha(path/k) for k in ("p","U","phi")})


def run(base):
    out=dict(status="inlet_only",installed_verified=False,rho_kg_m3=rho,source_sha256=sha(source),
             requested_m3_s=side["q_m3_s"])
    for mode in ("first","second"):
        cases=[reduce_one(base/mode/str(n),base/"first"/str(n),mode=="second") for n in levels]
        loss=[c["history"][-1]["total_deficit_pa"] for c in cases]
        grid=100*abs(loss[-2]/loss[-1]-1)
        stable=all(c["snapshot_shift_pct"]<1 and c["max_balance_pct"]<.1 for c in cases)
        out[mode]=dict(cases=cases,grid_change_pct=grid,screen_pass=bool(stable and grid<3))
    return out


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2,allow_nan=False))
