"""Verify clearances in the supplied split envelope and export only the two guides."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import igl
import numpy as np
import trimesh
from pxr import Usd, UsdGeom

here=Path(__file__).resolve().parent


def fit(root,assembly):
    source=assembly/"bay.usdc"
    digest=sha256(source.read_bytes()).hexdigest()
    assert digest==json.loads((here.parents[1]/"flat-fan-installed/geometry/lift.json").read_text())["assembly_sha256"]
    stage=Usd.Stage.Open(str(source))
    assert UsdGeom.GetStageUpAxis(stage)=="Z" and UsdGeom.GetStageMetersPerUnit(stage)==1.
    folder=root/"final"
    folder.mkdir()
    case=json.loads((root/"run/swept/split6/input.json").read_text())
    targets=stage.GetDefaultPrim().GetChildren()
    assert len(targets)==90
    out=dict(assembly_sha256=digest,fit_verified=False,parts={})
    for side,sign in (("L",-1),("R",1)):
        file=root/"raw/swept"/("Guide_"+side+".stl")
        ref=case["guides"][side]
        assert sha256(file.read_bytes()).hexdigest()==ref["source"]
        mesh=trimesh.load_mesh(file)
        raw=len(mesh.faces)
        mesh.update_faces(mesh.area_faces>0)
        mesh.remove_unreferenced_vertices()
        assert mesh.is_volume and mesh.body_count==1
        output=folder/file.name
        mesh.export(output)
        m=trimesh.load_mesh(output)
        assert m.is_volume and m.body_count==1 and np.isclose(m.volume,ref["volume_mm3"])
        assert m.area_faces.min()>0 and np.allclose(mesh.triangles,m.triangles)
        distances={}
        for target in targets:
            obstacle=UsdGeom.Mesh(target)
            v=np.array(obstacle.GetPointsAttr().Get(),float)*1000
            if np.any((v.min(axis=0)>m.bounds[1])|(v.max(axis=0)<m.bounds[0])):
                continue
            f=np.array(obstacle.GetFaceVertexIndicesAttr().Get(),np.int64).reshape(-1,3)
            assert trimesh.Trimesh(v,f,process=False).is_volume
            d=igl.signed_distance(m.vertices,v,f,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
            assert d.min()>0
            distances[target.GetName()]=d.min()
        assert "shroud" in distances
        # Keep the radial bond allowance across each triangular face, not just its vertices.
        axis=np.array([[sign*215.,0,0]])
        xy=m.vertices.copy()
        xy[:,2]=0
        radius=float(np.sqrt(igl.point_mesh_squared_distance(axis,xy,m.faces)[0][0]))
        assert radius>30.45
        out["parts"][side]=dict(checked_sha256=sha256(output.read_bytes()).hexdigest(),
                                collapsed_removed=raw-len(m.faces),triangles=len(m.faces),
                                bounds_mm=m.bounds.tolist(),volume_mm3=m.volume,
                                min_vertex_mm=distances,min_axis_mm=radius)
    return out


if __name__=="__main__":
    print(json.dumps(fit(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
