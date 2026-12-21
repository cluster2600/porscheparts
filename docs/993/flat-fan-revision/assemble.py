"""Replace the trial drive and cooler, then check the assembled 993 concept in the shroud frame."""
from pathlib import Path
from itertools import combinations
import json
import sys

import numpy as np
from pxr import Usd, UsdGeom, UsdUtils, Sdf
import trimesh
from trimesh.collision import CollisionManager

from geometry.install import read, sha, export

here=Path(__file__).resolve().parent
colours={"drive":"c06a32","cooler":"278f91","intake":"4175a0","baffles":"b74924",
         "Bell":"39688b","Lid":"516a7e","Spinner":"d1dce1","Belt":"263343",
         "RotorWeb":"c27938","Core":"56899c","Inlet":"bf703f","Outlet":"1d998b",
         "Collector":"166c70","Discharge":"476a7a","Collar":"345568","stator":"3c637c",
         "rotor":"248087","shroud":"e9a33b","Carrier":"617585"}


def assemble(previous,root):
    scene_hash=sha(previous)
    assert scene_hash==read(here.parent/"flat-fan-installed/geometry/lift.json")["assembly_sha256"]
    stage=Usd.Stage.Open(str(previous))
    assert UsdGeom.GetStageUpAxis(stage)=="Z" and UsdGeom.GetStageMetersPerUnit(stage)==1
    meshes={}
    groups={}
    for prim in stage.GetDefaultPrim().GetChildren():
        name=prim.GetName()
        if name.startswith(("Drive_","Unsupported_","core_","charge_","common_","Grille")):
            continue
        obj=UsdGeom.Mesh(prim)
        m=trimesh.Trimesh(np.array(obj.GetPointsAttr().Get(),float)*1000,
                         np.array(obj.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)
        m.visual.face_colors=[*np.rint(np.array(obj.GetDisplayColorAttr().Get()[0])*255).astype(int),255]
        meshes[name]=m
        groups[name]="base"
    assert len(meshes)==41
    receipts={}
    for group,file,count in [("drive","results",16),("cooler","geometry",11),
                             ("baffles","fit",2),("intake","results",3)]:
        record=here/group/(file+".json")
        source=read(record)
        receipts[group]=sha(record)
        if group!="intake":
            assert scene_hash==source.get("assembly_sha256",source.get("scene_sha256"))
        files=sorted((root/group/"final").glob("*.stl"))
        assert len(files)==count
        for path in files:
            name=path.stem
            part=source["parts"][name[-1] if group=="baffles" else name]
            key={"intake":"output_sha256","baffles":"checked_sha256"}.get(group,"sha256")
            assert sha(path)==part[key] and name not in meshes
            m=trimesh.load_mesh(path)
            assert m.is_volume and m.body_count==1 and len(m.faces)==part["triangles"]
            meshes[name]=m
            groups[name]=group
    for name,mesh in meshes.items():
        colour=colours.get(name.split("_")[0],colours.get(groups[name]))
        if colour:
            mesh.visual.face_colors=[*bytes.fromhex(colour),255]
    return meshes,groups,dict(scene_sha256=scene_hash,sources=receipts,groups=groups,
                              installed_verified=False,manufacturing_authorized=False)


def audit(meshes,groups):
    manager=CollisionManager()
    for name,mesh in meshes.items():
        if groups[name]!="base":
            manager.add_object(name,mesh)
    contacts=set(manager.in_collision_internal(return_names=True)[1])
    for name,mesh in meshes.items():
        if groups[name]=="base":
            for n in manager.in_collision_single(mesh,return_names=True)[1]:
                contacts.add(tuple(sorted((n,name))))
    pairs=[(a,b) for a,b in combinations(meshes,2) if groups[a]!="base" or groups[b]!="base"]
    assert len(pairs)==1808
    expected={("Bell","Lid")}
    for side in "LR":
        expected.update({("Collar_"+side,"Core_"+side),("Core_"+side,"Discharge_"+side),
                         ("Collector","Outlet_"+side)})
    assert {tuple(sorted(c)) for c in contacts}==expected
    for a,b in expected:
        va,vb=meshes[a].bounds[:,2],meshes[b].bounds[:,2]
        assert min(va[1],vb[1])==max(va[0],vb[0])
    return dict(new_pairs_checked=len(pairs),triangle_contacts=sorted(sorted(c) for c in contacts))


def package(out,groups):
    for name in ("assembled","exploded"):
        path=out/"bay.usdc"
        stage=Usd.Stage.Open(str(path))
        if name=="exploded":
            source=out/"exploded.usdc"
            for prim in list(stage.GetDefaultPrim().GetChildren()):
                n=prim.GetName()
                if n.startswith(("Sidewall","Crosswall","Lid")):
                    stage.RemovePrim(prim.GetPath())
                    continue
                z={"shroud":110,"stator":170,"rotor":250,"Bell":325,"Spinner":325}.get(n,0)
                if groups[n]=="baffles": z=110
                x=0
                if groups[n]=="cooler":
                    z=100
                    if n.endswith(("_L","_R")):
                        x=180 if n.endswith("_R") else -180
                if z: UsdGeom.Xformable(prim).AddTranslateOp().Set((x/1000,0,z/1000))
            stage.GetDefaultPrim().SetDocumentation("Exploded review. Display offsets in metres. Lid and walls hidden.")
            assert stage.GetRootLayer().Export(str(source))
            path=source
        target=out/(name+".usdz")
        assert UsdUtils.CreateNewUsdzPackage(Sdf.AssetPath(str(path)),str(target))
        saved=Usd.Stage.Open(str(target))
        prims=saved.GetDefaultPrim().GetChildren()
        assert len(prims)==(73 if name=="assembled" else 68)
        assert UsdGeom.GetStageMetersPerUnit(saved)==1 and UsdGeom.GetStageUpAxis(saved)=="Z"
        for prim in prims:
            src=stage.GetPrimAtPath(prim.GetPath())
            assert UsdGeom.Xformable(prim).GetLocalTransformation()==UsdGeom.Xformable(src).GetLocalTransformation()
            assert UsdGeom.Mesh(prim).GetPointsAttr().Get()==UsdGeom.Mesh(src).GetPointsAttr().Get()
            assert UsdGeom.Mesh(prim).GetFaceVertexIndicesAttr().Get()==UsdGeom.Mesh(src).GetFaceVertexIndicesAttr().Get()


if __name__=="__main__":
    previous,root,out=map(Path,sys.argv[1:])
    out.mkdir(mode=0o700)
    meshes,groups,data=assemble(previous,root)
    data.update(audit(meshes,groups))
    print(data["triangle_contacts"],flush=True)
    export(meshes,out,data,description="Unmeasured 993 cooling layout. No certified attachments, motion or performance.")
    package(out,groups)
    data["files"]={p.name:sha(p) for p in sorted(out.glob("*.usd*"))}
    (out/"results.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
