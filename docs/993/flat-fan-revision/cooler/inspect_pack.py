"""Read back the side-pack surfaces. Input and outputs stay in the private workspace."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys

import numpy as np
from pxr import Usd, UsdGeom
import trimesh

here=Path(__file__).resolve().parent
prior=here.parents[1]/"flat-fan-installed"


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def hole(m,axis,location):
    n=np.eye(3)[axis]
    loops=m.section(n,n*location).discrete
    assert len(loops)==2
    areas=[]
    for loop in loops:
        assert np.allclose(loop[0],loop[-1])
        x,y=np.delete(loop,axis,axis=1).T
        areas.append(abs(x@np.roll(y,1)-y@np.roll(x,1))/2)
    return min(areas)


def run(folder,scene,out):
    evidence=json.loads((prior/"geometry/lift.json").read_text())
    assert sha(scene)==evidence["assembly_sha256"] and not evidence["fit_verified"]
    stage=Usd.Stage.Open(str(scene))
    assert UsdGeom.GetStageMetersPerUnit(stage)==1 and UsdGeom.GetStageUpAxis(stage)=="Z"
    bounds={}
    for prim in stage.GetDefaultPrim().GetChildren():
        if prim.GetName().split("_")[0] in ("Unsupported","Drive","Grille","charge","core","common"):
            continue
        assert not UsdGeom.Xformable(prim).GetOrderedXformOps()
        pts=np.array(UsdGeom.Mesh(prim).GetPointsAttr().Get(),dtype=float)*1000
        bounds[prim.GetName()]=np.array([pts.min(axis=0),pts.max(axis=0)])
    assert len(bounds)==41
    names={f"{k}_{side}" for k in ("Core","Collar","Inlet","Outlet","Discharge") for side in "LR"}|{"Collector"}
    assert names=={p.stem for p in folder.glob("*.stl")}
    out.mkdir(mode=0o700)
    result={}
    for name in sorted(names):
        src=folder/(name+".stl")
        dst=out/src.name
        m=trimesh.load_mesh(src)
        raw=len(m.faces)
        m.update_faces(m.area_faces>0)
        m.remove_unreferenced_vertices()
        m.export(dst)
        m=trimesh.load_mesh(dst)
        assert m.is_volume and m.body_count==1 and min(m.area_faces)>0
        assert m.euler_number==(-2 if name=="Collector" else 2 if name.startswith("Core") else 0)
        boxes=[m.bounds]
        if name.startswith("Discharge"):
            # Two disjoint face sets avoid a false overlap of the ramp box with the runners.
            tri=m.triangles
            ramp=np.abs(tri[:,:,0]).min(axis=1)>348
            boxes=[np.stack([q.min(axis=(0,1)),q.max(axis=(0,1))]) for q in (tri[ramp],tri[~ramp])]
        gaps=[np.max(np.maximum(b[0]-a[1],a[0]-b[1])) for b in bounds.values() for a in boxes]
        assert min(gaps)>1
        rec=dict(raw_sha256=sha(src),sha256=sha(dst),triangles=len(m.faces),dropped=raw-len(m.faces),
                 bounds_mm=m.bounds.tolist(),volume_mm3=m.volume,old_scene_axis_gap_mm=min(gaps))
        if name.startswith("Core"):
            assert np.allclose(m.extents,[317.4,470,180],atol=.01)
        elif name.startswith("Discharge"):
            rec["exit_mm2"]=hole(m,0,541.1 if name.endswith("R") else -541.1)
            assert abs(rec["exit_mm2"]/(328*132-(4-np.pi)*20**2)-1)<.01
        elif name.startswith(("Inlet","Outlet")):
            rec["port_mm2"]=hole(m,2,304.1)
            assert abs(rec["port_mm2"]/(np.pi*40**2)-1)<.02
        elif name=="Collector":
            rec["exit_mm2"]=hole(m,2,165.1)
            assert abs(rec["exit_mm2"]/(2*np.pi*40**2)-1)<.01
            # All collector triangles that could be under the drain pans stay inside |X| < 210.
            tri=m.triangles
            assert np.max(abs(tri[tri[:,:,1].min(axis=1)<=235,:,0]))<210
            assert np.max(abs(np.asarray(m.vertices)[m.vertices[:,2]>294,0]))<420
        result[name]=rec
    for n,p in itertools.combinations(result,2):
        a,b=(np.array(result[k]["bounds_mm"]) for k in (n,p))
        if n=="Collector" and p.startswith("Discharge"):
            continue
        assert np.max(np.maximum(a[0]-b[1],b[0]-a[1]))>=-.001,(n,p)
    assert abs(result["Collector"]["bounds_mm"][1][2]-result["Outlet_R"]["bounds_mm"][0][2])<.01
    return dict(status="unregistered_layout_only",fit_verified=False,manufacturing_authorized=False,
                scene_sha256=sha(scene),source_sha256=sha(here/"Program.cs"),voxel_mm=2,parts=result)


if __name__=="__main__":
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
