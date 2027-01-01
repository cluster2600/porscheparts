"""Read the immutable metric reference, in local crank coordinates for comparison."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from pxr import Usd, UsdGeom as G

here=Path(__file__).resolve().parent
old=here.parent/'993-turbo-mounts-20261230'
def digest(p):return sha256(p.read_bytes()).hexdigest()
source=old/'EngineInBody.usdc'
assert digest(source)=='c95aa382bf222ee32783df6ad84e1851923fac26f043f14ac1587b705b8a5c5a'
evidence=json.loads((old/'evidence.json').read_text())
origin=np.array(evidence['engine_study_translation_mm'])
support='/Turbo/Engine/SupportStudy/'
def meshes(path=source):
    s=Usd.Stage.Open(str(path))
    assert G.GetStageMetersPerUnit(s)==1 and G.GetStageUpAxis(s)=='Z'
    cache=G.XformCache(0)
    for p in s.Traverse():
        if not p.IsA(G.Mesh):continue
        m=G.Mesh(p)
        xf=np.array(cache.GetLocalToWorldTransform(p))
        v=(np.asarray(m.GetPointsAttr().Get(0),dtype=float)@xf[:3,:3]+xf[3,:3])*1000-origin
        assert set(m.GetFaceVertexCountsAttr().Get())=={3}
        yield str(p.GetPath()),v,np.array(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
