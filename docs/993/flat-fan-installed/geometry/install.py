"""Build the private CPU-only installation review. Never publish the donor scan."""
import hashlib
import json
from pathlib import Path
import sys

import igl
import numpy as np
from pxr import Usd, UsdGeom, Vt
import trimesh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FAN = HERE.parents[1]/"flat-fan-shroud"
COOL = ROOT/"twins/993-intercooler/750-hp/hot-weather"
GLB_TO_Z = trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0])
DONOR = "2902b51795cbb5103d41b46dc2fd91afd452f9820ed6d98ba0a274358aaf92ba"
COLOURS = dict(Barrel="7093ad", Head="a4bece", Runner="159580", Divider="235269", Case="657c90",
               Exhaust="bc7845", Turbo="914930", CamCover="374b60", Alternator="8c9aa1",
               Grille="34435a", Sidewall="46627a", Crosswall="46627a")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def check_inputs(donor):
    contract = read(ROOT/"twins/993-installed-cooling-f1/interface-contract.json")
    assert not contract["functional_acceptance"] and all(i["measured_geometry"] is None for i in contract["interfaces"])
    assert sha(donor)==DONOR and read(donor.with_name("clearance.json"))==read(FAN/"installation/clearance.json")
    receipt = read(COOL/"derived/review.json")
    assert sha(COOL/"derived/layout.glb")==receipt["output_hashes"]["layout.glb"]
    assert sha(COOL/"layout-input.json")==receipt["generation"]["input_sha256"]
    assert read(COOL/"layout-input.json")["assumptions"]["available_envelope_mm"]==[1100,700,300]
    return dict(donor_glb_sha256=DONOR,cooler_glb_sha256=receipt["output_hashes"]["layout.glb"],
                source_sha256=sha(HERE/"Program.cs"),interfaces={i["id"]:None for i in contract["interfaces"]},
                fit_verified=False,airflow_verified=False,manufacturing_authorized=False)


def prototypes(folder, report):
    models = {}
    report["prototypes"]={}
    for name, colour in COLOURS.items():
        path = folder/(name+".stl")
        raw = trimesh.load_mesh(path)
        raw.update_faces(raw.area_faces>0)
        raw.remove_unreferenced_vertices()
        assert raw.is_volume and raw.body_count==1 and raw.area_faces.min()>0
        models[name]=raw
        raw.visual.face_colors=[*bytes.fromhex(colour),255]
        report["prototypes"][name]=dict(sha256=sha(path),triangles=len(raw.faces),
              volume_mm3=raw.volume,bounds_mm=raw.bounds.tolist())
    for name,count in (("Barrel",9),("Head",12)):
        mesh=models[name]
        # At 56 mm from the axis the ray cuts the fins only.
        points = np.column_stack((np.arange(110,301,.25),np.full(764,56.),np.full(764,-66.)))
        inside=igl.signed_distance(points,mesh.vertices,mesh.faces,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]<0
        assert np.count_nonzero(np.diff(inside))==2*count
        report["prototypes"][name]["fins_observed"]=count
    return models


def assemble(raw, donor, report):
    meshes={}
    for scene_path,transform in [(donor,GLB_TO_Z),(COOL/"derived/layout.glb",np.eye(4))]:
        scene=trimesh.load_scene(scene_path)
        for name in scene.graph.nodes_geometry:
            if name.startswith("Reservation_"):
                continue
            matrix,key=scene.graph[name]
            mesh=scene.geometry[key].apply_transform(transform@matrix).apply_scale(1000)
            if scene_path!=donor:
                mesh.apply_translation([0,-349.8,336])
            meshes[name.replace("-","_")]=mesh
    assert len(meshes)==51 and np.isclose(meshes["shroud"].bounds[1,2],174,atol=.1)
    for name in ("Case","Alternator","Grille"):
        meshes[name]=raw[name]
    for sign,side in ((-1,"L"),(1,"R")):
        for name in ("CamCover","Exhaust","Turbo","Sidewall","Crosswall"):
            axis=1 if name=="Crosswall" else 0
            flip=np.eye(4)
            flip[axis,axis]=sign
            meshes[name+"_"+side]=raw[name].copy().apply_transform(flip)
        for name in ("Barrel","Head","Runner","Divider"):
            centres = [-180,-60,60,180] if name=="Divider" else [-118,0,118] if name=="Runner" else [-120,0,120]
            for i,y in enumerate(centres,1):
                matrix=np.diag([float(sign),1,1,1])
                matrix[1,3]=y
                meshes[f"{name}_{side}{i}"]=raw[name].copy().apply_transform(matrix)
    assert len(meshes)==90
    cooler = np.array([mesh.bounds for name,mesh in meshes.items() if name.startswith(("core_","charge_","common_"))])
    limits = np.stack([cooler[:,0].min(0),cooler[:,1].max(0)])
    assert np.allclose(limits,[[-535,-349.8,336],[535,349.8,486]],atol=.01)
    studs=max(m.bounds[1,2] for n,m in meshes.items() if n.startswith("Unsupported"))
    assert abs(studs-313.25)<.01
    report["packaging_mm"]=dict(cooler_bounds=limits.tolist(),gap_to_grille=raw["Grille"].bounds[0,2]-limits[1,2],
        nominal_side_gap=550-limits[1,0],nominal_end_gap=350-limits[1,1],
        gap_to_studs=limits[0,2]-studs,stud_overrun=studs-300,core_overrun=limits[1,2]-300)
    # Positive penetration witnesses can reject placements. They cannot prove clearance.
    hits={}
    for source,target in [("Drive_disconnected","Case"),("Alternator","shroud"),
                          ("Turbo_R","Exhaust_R"),("Runner_R2","Head_R2")]:
        m=meshes[target]
        d=igl.signed_distance(meshes[source].vertices,m.vertices,m.faces,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
        assert np.isfinite(d).all()
        hits[source+"_vs_"+target]=dict(vertices=len(d),inside_beyond_1mm=int(np.sum(d < -1)),min_vertex_mm=float(d.min()))
    report["obstruction_trials"]=hits
    assert hits["Drive_disconnected_vs_Case"]["inside_beyond_1mm"]>0
    return meshes


def export(meshes,out,report, *, description="Unmeasured packaging hypotheses. Drive intersects case. No functional connections."):
    glb=trimesh.Scene()
    path=out/"bay.usdc"
    stage=Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageMetersPerUnit(stage,1.)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    root=UsdGeom.Xform.Define(stage,"/Study").GetPrim()
    root.SetDocumentation(description)
    stage.SetDefaultPrim(root)
    glb.metadata["status"]=root.GetDocumentation()
    for name,m in meshes.items():
        m.apply_scale(.001)
        glb.add_geometry(m,geom_name=name,node_name=name,transform=GLB_TO_Z.T)
        usd=UsdGeom.Mesh.Define(stage,"/Study/"+name)
        usd.CreateSubdivisionSchemeAttr("none")
        usd.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(m.vertices,dtype=np.float32)))
        usd.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(m.faces),3,dtype=np.int32)))
        usd.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(m.faces.ravel().astype(np.int32)))
        rgb=m.visual.main_color[:3]/255.
        usd.CreateDisplayColorAttr([tuple(float(c) for c in rgb)])
    stage.GetRootLayer().Save()
    glb.export(out/"bay.glb")
    loaded=trimesh.load_scene(out/"bay.glb")
    assert set(loaded.geometry)==set(meshes) and np.allclose(loaded.bounds,glb.bounds,atol=1e-6)
    saved=Usd.Stage.Open(str(path),load=Usd.Stage.LoadAll)
    assert UsdGeom.GetStageMetersPerUnit(saved)==1. and UsdGeom.GetStageUpAxis(saved)=="Z"
    for name,m in meshes.items():
        obj=UsdGeom.Mesh.Get(saved,"/Study/"+name)
        assert np.allclose(np.array(obj.GetPointsAttr().Get()),m.vertices,atol=1e-7)
        assert np.array_equal(np.array(obj.GetFaceVertexIndicesAttr().Get()),m.faces.ravel())
    report["objects"]=len(meshes)
    report["scene_bounds_z_up_m"]=np.stack([np.min([m.bounds[0] for m in meshes.values()],axis=0),
                                              np.max([m.bounds[1] for m in meshes.values()],axis=0)]).tolist()
    (out/"private.json").write_text(json.dumps({p.name:sha(p) for p in (path,out/"bay.glb")},indent=2)+"\n")


if __name__=="__main__":
    folder,donor,out=map(Path,sys.argv[1:])
    report=check_inputs(donor)
    out.mkdir(mode=0o700,exist_ok=False)
    raw=prototypes(folder,report)
    meshes=assemble(raw,donor,report)
    print(report["obstruction_trials"],flush=True)
    export(meshes,out,report)
    (out/"results.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
