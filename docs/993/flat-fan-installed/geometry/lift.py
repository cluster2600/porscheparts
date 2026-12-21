"""Cover the axial lift interval with penetration witnesses in the assembly frame."""
import json
from pathlib import Path
import sys

import igl
import numpy as np
from pxr import Usd, UsdGeom
import trimesh

from install import FAN, HERE, read, sha


def sweep(folder, shell):
    private = folder/"bay.usdc"
    assert sha(private) == read(folder/"private.json")[private.name]
    assert read(folder/"results.json") == read(HERE/"results.json")
    ref = read(FAN/"installation/clearance.json")
    assert sha(shell) == ref["cases"]["split-1"]["checked_shell_sha256"]
    stage = Usd.Stage.Open(str(private))
    assert UsdGeom.GetStageMetersPerUnit(stage)==1 and UsdGeom.GetStageUpAxis(stage)=="Z"
    def vertices(name):
        mesh = UsdGeom.Mesh.Get(stage,"/Study/"+name)
        return np.array(mesh.GetPointsAttr().Get(),dtype=float)*1000
    case = UsdGeom.Mesh.Get(stage,"/Study/Case")
    housing = trimesh.Trimesh(vertices("Case"),np.array(case.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    drive = vertices("Drive_disconnected")
    assert len(drive)==ref["cases"]["split-1"]["drive_vertices"]
    assert np.isclose(drive[:,2].max(),ref["drive_max_z_mm"])
    top = ref["unsupported_offset_mm"]
    heights = np.linspace(0,top,int(np.ceil(top/2))+1)
    radius = np.diff(heights).max()/2
    # Every 500th vertex is sufficient to witness interference. Never infer fit from a miss.
    samples = drive[::500]+heights[:,None,None]*np.array([0,0,1])
    depth = {}
    for name,mesh in (("case",housing),("shell",trimesh.load_mesh(shell))):
        assert mesh.is_volume
        dist = igl.signed_distance(samples.reshape(-1,3),mesh.vertices,mesh.faces,
                                   igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0].reshape(len(heights),-1)
        assert np.isfinite(dist).all()
        depth[name] = -dist.min(axis=1)
    # At most half a step from a tested placement. Every point moves by |delta z|.
    bound = np.maximum(depth["case"],depth["shell"]).min()-radius
    assert bound>0 and depth["case"][0]>0 and depth["shell"][-1]>0
    return dict(fit_verified=False,axial_translation_only=True,assembly_sha256=sha(private),
                shell_sha256=sha(shell),sampled_vertices=len(samples[0]),max_offset_mm=radius,
                min_witness_penetration_mm=bound,
                samples=[dict(lift_mm=h,case_depth_mm=c,shell_depth_mm=s)
                         for h,c,s in zip(heights,depth["case"],depth["shell"],strict=True)])


if __name__=="__main__":
    print(json.dumps(sweep(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
