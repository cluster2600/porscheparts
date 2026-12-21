"""Check separate drive solids and the unregistered 300 mm split assembly in mm."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys

import igl
import numpy as np
from pxr import Usd, UsdGeom, Gf
import trimesh
from trimesh.collision import CollisionManager

here=Path(__file__).resolve().parent
installed=here.parents[1]/"flat-fan-installed"
root=here.parents[3]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(folder,scene,output):
    contract=root/"twins/993-installed-cooling-f1/interface-contract.json"
    inputs=json.loads(contract.read_text())
    assert not inputs["functional_acceptance"] and all(v["measured_geometry"] is None for v in inputs["interfaces"])
    assert digest(scene)==json.loads((installed/"geometry/lift.json").read_text())["assembly_sha256"]
    stage=Usd.Stage.Open(str(scene))
    assert UsdGeom.GetStageMetersPerUnit(stage)==1 and UsdGeom.GetStageUpAxis(stage)=="Z"
    report=dict(status="unregistered_envelopes",fit_verified=False,manufacturing_authorized=False,
                torque_transfer_verified=False,scene_sha256=digest(scene),source_sha256=digest(here/"Program.cs"),
                contract_sha256=digest(contract),parts={})
    output.mkdir(mode=0o700)
    drive={}
    for path in sorted(folder.glob("*.stl")):
        m=trimesh.load_mesh(path)
        m.update_faces(m.area_faces>0)
        m.remove_unreferenced_vertices()
        target=output/path.name
        m.export(target)
        m=trimesh.load_mesh(target)
        assert m.is_volume and m.body_count==1 and m.area_faces.min()>0
        drive[path.stem]=m
        report["parts"][path.stem]=dict(sha256=digest(target),triangles=len(m.faces),volume_mm3=m.volume,
                                       bounds_mm=m.bounds.tolist())
    assert len(drive)==16
    def read_mesh(name):
        mesh=UsdGeom.Mesh.Get(stage,"/Study/"+name)
        assert UsdGeom.Xformable(mesh).GetLocalTransformation()==Gf.Matrix4d(1.)
        return trimesh.Trimesh(np.array(mesh.GetPointsAttr().Get(),float)*1000,
                               np.array(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)
    # Every retained mesh is checked against all drive parts for boundary crossings.
    obstacles=[p.GetName() for p in stage.GetDefaultPrim().GetChildren()
               if not p.GetName().startswith(("Unsupported","Drive_"))]
    assert len(obstacles)==47
    manager=CollisionManager()
    for name,m in drive.items():
        manager.add_object(name,m)
    collisions=manager.in_collision_internal(return_names=True)
    if collisions[0]:
        raise ValueError(str(collisions[1]))
    distances={}
    for name in obstacles:
        other=read_mesh(name)
        assert not manager.in_collision_single(other), name
        if name in ("shroud","Case","stator","rotor"):
            gap,part=manager.min_distance_single(other,return_name=True)
            assert gap>0 and other.is_volume
            # A boundary crossing test alone would miss fully nested solids.
            pts=np.array([b.vertices[0] for b in drive.values()])
            assert np.all(igl.signed_distance(pts,other.vertices,other.faces,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]>0)
            distances[name]=dict(gap_mm=gap,part=part)
            if name=="rotor":
                # A linear projection on each triangle bounds radius everywhere on that face.
                faces=other.triangles[:,:,:2]
                directions=faces.mean(axis=1)
                directions/=np.linalg.norm(directions,axis=1)[:,None]
                lower=float(np.min(np.sum(faces*directions[:,None,:],axis=2)))
                radius=float(np.linalg.norm(drive["RotorWeb"].vertices[:,:2],axis=1).max())
                assert lower>radius and drive["RotorWeb"].bounds[0,2]>240
                report["web_to_drum_all_angles_min_mm"]=lower-radius
    # The independent input/output shaft supports, wheels and web must not nest.
    for a,b in itertools.permutations(drive.values(),2):
        p=b.vertices[:1]
        if np.all(p>=a.bounds[0]) and np.all(p<=a.bounds[1]):
            assert igl.signed_distance(p,a.vertices,a.faces,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0][0]>0
    report.update(scene_clearances=distances,drive_pairs=120,scene_pairs=16*len(obstacles))
    return report


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
