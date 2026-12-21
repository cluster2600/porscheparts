"""Local USDZ review copies. Preserve the original private stage and coordinates."""
from pathlib import Path
import sys

from pxr import Sdf, Usd, UsdGeom, UsdUtils

from install import read, sha

folder,output=map(Path,sys.argv[1:])
path=folder/"bay.usdc"
assert sha(path)==read(folder/"private.json")[path.name]
output.mkdir(mode=0o700)
for name,count in (("installed",90),("exploded",37)):
    scene=Usd.Stage.Open(str(path))
    root=scene.GetDefaultPrim()
    target=output/(name+".usdz")
    source=path
    if name=="exploded":
        for prim in list(root.GetChildren()):
            part=prim.GetName().split("_")[0]
            if part in ("Unsupported","Drive","Sidewall","Crosswall","Grille","charge","common","core"):
                scene.RemovePrim(prim.GetPath())
            elif part in ("shroud","rotor","stator"):
                UsdGeom.Xformable(prim).AddTranslateOp().Set((0.,0.,.32 if part=="rotor" else .175))
        root.SetDocumentation("Exploded study in metres. Shroud and stator lifted 175 mm. Rotor lifted 320 mm. Drive and bay omitted.")
        source=output/"exploded.usdc"
        assert scene.GetRootLayer().Export(str(source))
    assert UsdUtils.CreateNewUsdzPackage(Sdf.AssetPath(str(source)),str(target))
    loaded=Usd.Stage.Open(str(target))
    assert UsdGeom.GetStageMetersPerUnit(loaded)==1 and UsdGeom.GetStageUpAxis(loaded)=="Z"
    prims=loaded.GetDefaultPrim().GetChildren()
    print(name,len(prims),sha(target))
    assert len(prims)==count and all(p.IsA(UsdGeom.Mesh) for p in prims)
    for p in prims:
        src=scene.GetPrimAtPath(p.GetPath())
        assert UsdGeom.Xformable(p).GetLocalTransformation()==UsdGeom.Xformable(src).GetLocalTransformation()
        assert UsdGeom.Mesh(p).GetPointsAttr().Get()==UsdGeom.Mesh(src).GetPointsAttr().Get()
        assert UsdGeom.Mesh(p).GetFaceVertexIndicesAttr().Get()==UsdGeom.Mesh(src).GetFaceVertexIndicesAttr().Get()
