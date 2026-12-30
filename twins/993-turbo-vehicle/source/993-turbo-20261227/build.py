"""Reproduce a private, unscaled comparison of two independent vehicle frames."""
from pathlib import Path
import base64
import csv
import hashlib
import json
import os
import numpy as np

os.umask(0o077)
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
BODY = OUT.parent / "993-turbo-20261226/body"
CHASSIS = ROOT / "twins/964-chassis"
RAW = Path(os.environ["TWIN_964_SCAN"])
CACHE = Path(os.environ["TWIN_964_REVIEW"])
inputs = {}

def read(path, expected=None):
    with path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if expected and digest != expected:
        raise ValueError(f"Unexpected input hash for {path.name}")
    key = str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else path.name
    inputs[key] = digest
    if path.suffix == ".json":
        return json.loads(path.read_text())

def table(name, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def documents():
    summary = read(CHASSIS / "993-body-network-20261104/analysis.json")
    floor, drawing, contract, manual = [read(ROOT / i["path"], i["sha256"]) for i in summary["inputs"]]
    values = {r["value_id"]: r for r in manual["declared_values"]}
    roles = {r["id"]: r["role"] for r in contract["points"]}
    rows = []
    for p in summary["pair_inventory"]:
        refs = [values[key] for key in p["candidate_964_value_ids"]]
        a = [p["span_mm"], p["printed_half_tolerance_mm"]]
        b = [r["numeric_values"] for r in refs]
        assert (a in b) == p["same_nominal_and_tolerance"] and not p["geometry_interchangeability_verified"]
        rows.append(dict(point=p["id"], feature=roles[p["id"]], span_mm=a[0], tolerance_mm=a[1],
                         candidate=p["semantic_964_candidate"], manual_mm=" / ".join(f"{n} ± {t}" for n,t in b),
                         models=" / ".join(str(r["details"].get("model_year_group") or "") for r in refs),
                         result="Same span" if a in b else "Different" if refs else "Unpaired",
                         source_993=p["value_id"], source_964=" / ".join(p["candidate_964_value_ids"])))
    assert len(rows) == 18 and sum(p["result"] == "Same span" for p in rows) == 13
    table("manual-spans.csv",rows)
    read(CHASSIS / "monocoque/component-review-20261029/review.json")
    with (BODY / "pf-all.csv").open() as f:
        pet = [r for r in csv.DictReader(f) if r["number"] in {"993 501 501 00", "993 504 043 00"}]
    assert len(pet) == 4 and all((r["figure"],r["position"]) == ("801-20","1") if r["number"] == "993 501 501 00" else (r["figure"],r["position"]) == ("801-70","7") for r in pet)
    table("pet-rows.csv",pet)
    return rows

def source():
    pose = read(CHASSIS / "derived/scan-recalage-20260925.json")
    audit = read(CHASSIS / "dimensional-correction-20261106/scan-floor-audit.json")
    assert not pose["structural_datums_registered"] and pose["source_sha256"] == audit["original_OBJ_sha256"]
    read(RAW,pose["source_sha256"])
    for name in ("verts_vehicle.npy","faces.npy"):
        read(CACHE/name,pose["outputs"][name])
    v = np.load(CACHE/"verts_vehicle.npy")
    f = np.load(CACHE/"faces.npy")
    assert v.shape == (2400031,3) and np.isfinite(v).all()
    assert f.shape == (4684929,3) and f.min() == 0 and f.max() < len(v)
    crop = next(p for p in audit["patches"] if p["name"] == "CombinedExteriorInspectionCrops")
    keep = np.zeros(len(f),bool)
    for a,b,c,d,e,g in crop["selection_bounds_provisional_frame_mm"]:
        ok = ((v >= [a,c,e]) & (v <= [b,d,g])).all(axis=1)
        keep |= ok[f].all(axis=1)
    ids = np.flatnonzero(keep).astype("<i4")
    assert len(ids) == crop["source_face_count"] == 142794
    assert hashlib.sha256(ids.tobytes()).hexdigest() == crop["source_face_ids_i32_sha256"]
    return v, f, keep

def body_sections():
    for line in (BODY/"SHA256SUMS").read_text().splitlines():
        h, name = line.split("  ",1)
        if name in ("sections.csv","body-mm.ply","pf-all.csv","pdf/verified-data.json"):
            read(BODY/name,h)
    assert all(str((BODY/n).relative_to(ROOT)) in inputs for n in ("sections.csv","body-mm.ply","pf-all.csv","pdf/verified-data.json"))
    stations = {}
    with (BODY/"sections.csv").open() as src:
        for r in csv.DictReader(src):
            loops = stations.setdefault(int(r["station_x_mm"]),{})
            loop = loops.setdefault(int(r["loop"]),[])
            assert int(r["point"]) == len(loop)
            loop.append([float(r["y_mm"]),float(r["z_mm"])])
    assert len(stations)==86 and all(l[0]==l[-1] for s in stations.values() for l in s.values())
    return {x:np.vstack([np.stack((l[:-1],l[1:]),axis=1) for l in loops.values()]) for x,loops in stations.items()}

def section(v,f,lo,hi,x):
    # Half-open edges avoid double counting a shared vertex in the cutting plane.
    ids = np.flatnonzero((lo <= x) & (hi > x))
    tri = v[f[ids]].astype(float)
    a,b = tri, np.roll(tri,-1,axis=1)
    cross = (a[:,:,0] <= x) != (b[:,:,0] <= x)
    assert np.all(cross.sum(1)==2)
    a,b = a[cross],b[cross]
    t = (x-a[:,0]) / (b[:,0]-a[:,0])
    yz = (a[:,1:] + t[:,None]*(b[:,1:]-a[:,1:])).reshape(-1,2,2)
    valid = (yz[:,0]!=yz[:,1]).any(1)
    return ids[valid],yz[valid]

def hits(lines,y):
    a,b = lines.transpose(1,0,2)
    i = np.flatnonzero((a[:,0] <= y) != (b[:,0] <= y))
    t = (y-a[i,0])/(b[i,0]-a[i,0])
    return i,a[i,1]+t*(b[i,1]-a[i,1])

def encoded(array, dtype):
    return base64.b64encode(np.asarray(array,dtype=dtype).tobytes()).decode()

def compare(v,f,mask,body):
    xx = v[f,0]
    lo,hi = xx.min(1),xx.max(1)
    del xx
    views,probes,stats = [],[],[]
    with (OUT/"scan-segments.csv").open("w") as file:
        file.write("station_x_mm,face_index_0,y1_mm,z1_mm,y2_mm,z2_mm,audited_floor_crop\n")
        for x,shell in body.items():
            ids,lines = section(v,f,lo,hi,x)
            inside = mask[ids]
            assert len(ids) and np.isfinite(lines).all()
            np.savetxt(file, np.column_stack([ids,lines.reshape(-1,4),inside]),fmt=f"{x},%d,%.6f,%.6f,%.6f,%.6f,%d")
            samples = []
            if -1400 < x < -700:
                for y in [-425,-375,-325,-275,-225,225,275,325,375,425]:
                    i,z = hits(lines[inside],y)
                    _,b = hits(shell,y)
                    assert len(b) >= 2
                    hit = len(i)==1
                    rec = dict(x_mm=x,y_mm=y,scan_hits=len(i),face_index_0=int(ids[inside][i[0]]) if hit else None,
                               z964_mm=round(float(z[0]),5) if hit else None,z993_model_mm=round(float(min(b)),5),
                               dz_mm=round(float(z[0]-min(b)),5) if hit else None)
                    probes.append(rec)
                    samples.append(rec)
            stats.append(dict(x_mm=x,segments=len(ids),crop_segments=int(inside.sum()),shell_segments=len(shell),
                              single_hits=sum(p["scan_hits"]==1 for p in samples),attempts=len(samples)))
            views.append(dict(x=x,probes=samples,shell=encoded(shell,"<f4"),scan=encoded(lines[~inside],"<f4"),crop=encoded(lines[inside],"<f4")))
    table("stations.csv",stats)
    table("floor-probes.csv",probes)
    good = [p for p in probes if p["dz_mm"] is not None]
    assert len(probes)==140 and good and -1136 in body
    # Remove only the descriptive linear trend in the differences. No coordinate is moved.
    abc = np.array([[1,p["x_mm"]+1050,p["y_mm"]] for p in good])
    dz = np.array([p["dz_mm"] for p in good])
    fit,_,rank,_ = np.linalg.lstsq(abc,dz,rcond=None)
    assert rank==3
    residual = dz-abc@fit
    summary = dict(stations=len(views),segments=sum(s["segments"] for s in stats),floor_triangles=int(mask.sum()),
                   attempts=len(probes),usable=len(good),missing=sum(p["scan_hits"]==0 for p in probes),
                   multiple=sum(p["scan_hits"]>1 for p in probes),min_median_max_mm=np.percentile(dz,[0,50,100]).tolist(),
                   trend_intercept_at_minus1050_x_slope_y_slope=fit.tolist(),detrended_rms_mm=float(np.sqrt(np.mean(residual**2))),
                   largest_absolute_residual_mm=float(abs(residual).max()),true_993_floor_xyz=None,registration_uncertainty_mm=None)
    return views,summary

def scene(v,f,mask):
    import trimesh
    from pxr import Usd, UsdGeom, UsdShade, Vt, Sdf, Gf
    stage = Usd.Stage.CreateInMemory()
    root = UsdGeom.Xform.Define(stage,"/Comparison").GetPrim()
    stage.SetDefaultPrim(root)
    UsdGeom.SetStageMetersPerUnit(stage,0.001)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    root.SetDocumentation("Private visual study. Provisional tyre frame and photo frame. Zero verified attachment coordinates. No fit, clearance or aerodynamic use.")
    def paint(prim,name,color,alpha):
        mat = UsdShade.Material.Define(stage,"/Comparison/"+name)
        sh = UsdShade.Shader.Define(stage,mat.GetPath().AppendChild("Surface"))
        sh.CreateIdAttr("UsdPreviewSurface")
        sh.CreateInput("diffuseColor",Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
        sh.CreateInput("opacity",Sdf.ValueTypeNames.Float).Set(alpha)
        sh.CreateInput("roughness",Sdf.ValueTypeNames.Float).Set(0.64)
        mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),"surface")
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)
    def mesh(name,points,triangles,color,opacity):
        m = UsdGeom.Mesh.Define(stage,"/Comparison/"+name)
        m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(points,np.float32)))
        m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(triangles.ravel().astype(np.int32)))
        m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(triangles),3,np.int32)))
        m.CreateExtentAttr([Gf.Vec3f(*points.min(0).tolist()), Gf.Vec3f(*points.max(0).tolist())])
        m.CreateSubdivisionSchemeAttr("none")
        m.CreateDoubleSidedAttr(True)
        m.CreateDisplayColorAttr([color])
        m.CreateDisplayOpacityAttr([opacity])
        paint(m.GetPrim(),name+"Material",color,opacity)
        return m
    scan = mesh("Donor964_OpenScan",v,f,(0.06,0.43,0.42),1.)
    crop = UsdShade.MaterialBindingAPI(scan.GetPrim()).CreateMaterialBindSubset("FloorCandidates",Vt.IntArray.FromNumpy(np.flatnonzero(mask).astype(np.int32)))
    paint(crop.GetPrim(),"Inspection",(.98,.43,.055),1.)
    shell = trimesh.load_mesh(BODY/"body-mm.ply", process=False)
    mesh("Turbo993_PhotoEstimate",shell.vertices,shell.faces,(.22,.44,.80),.22)
    stage.GetRootLayer().Export(str(OUT/"Comparison.usdc"))
    stage = Usd.Stage.Open(str(OUT/"Comparison.usdc"))
    assert UsdGeom.GetStageMetersPerUnit(stage)==.001 and UsdGeom.GetStageUpAxis(stage)=="Z"
    for name,points,faces in [("Donor964_OpenScan",v,f),("Turbo993_PhotoEstimate",shell.vertices,shell.faces)]:
        m=UsdGeom.Mesh.Get(stage,"/Comparison/"+name)
        assert np.array_equal(np.array(m.GetPointsAttr().Get()),points.astype(np.float32))
        assert np.array_equal(np.array(m.GetFaceVertexIndicesAttr().Get()),faces.ravel())
    assert np.array_equal(np.array(UsdGeom.Subset.Get(stage,crop.GetPath()).GetIndicesAttr().Get()),np.flatnonzero(mask))
    return shell

def check_probes(v,f,mask,shell):
    # Independent vertical rays on triangle XY coordinates. No section endpoints reused.
    def rays(points,faces,x,y):
        t = points[faces].astype(float)
        low,high = t[:,:,:2].min(1),t[:,:,:2].max(1)
        for a,b in zip(x,y):
            candidates = np.flatnonzero(((low <= [a,b]) & (high >= [a,b])).all(1))
            o,p,q = t[candidates].transpose(1,0,2)
            basis = np.stack((p-o,q-o),axis=2)
            ok = np.abs(np.linalg.det(basis[:,:2]))>1e-12
            weights = np.linalg.solve(basis[ok,:2], ([a,b]-o[ok,:2])[:,:,None])[:,:,0]
            take = (weights>=-1e-9).all(1) & (weights.sum(1)<=1+1e-9)
            heights = o[ok,2]+np.sum(weights*basis[ok,2],axis=1)
            yield candidates[ok][take],heights[take]
    with (OUT/"floor-probes.csv").open() as file:
        data = list(csv.DictReader(file))
    xy = np.array([[float(p["x_mm"]),float(p["y_mm"])] for p in data])
    floor = np.flatnonzero(mask)
    scan_rays = rays(v,f[mask],*xy.T)
    body_rays = rays(shell.vertices,shell.faces,*xy.T)
    errors = []
    for rec,(idx,z),(_,body_z) in zip(data,scan_rays,body_rays,strict=True):
        assert len(idx)==int(rec["scan_hits"])
        if len(idx)==1:
            assert floor[idx[0]]==int(rec["face_index_0"]) and abs(z[0]-float(rec["z964_mm"]))<0.00001
        else:
            assert not rec["dz_mm"]
        errors.append(abs(min(body_z)-float(rec["z993_model_mm"])))
    assert max(errors)<0.01
    return float(max(errors))

def plan(v,f,mask):
    # Depth image from below. The small display splats do not enter the intersection calculations.
    import io
    from PIL import Image
    from scipy.ndimage import gaussian_filter, minimum_filter
    h,w=1000,1800
    cols,rows = np.rint((v[:,:2]+[3500,1200])/2.5).astype(int).T
    assert (cols>=0).all() and max(cols)<w and (rows>=0).all() and max(rows)<h
    depth = np.full((h,w),np.inf,np.float32)
    np.minimum.at(depth,(rows,cols),v[:,2])
    floor_pts = np.unique(f[mask])
    crop = np.full_like(depth,np.inf)
    np.minimum.at(crop,(rows[floor_pts],cols[floor_pts]),v[floor_pts,2])
    depth = minimum_filter(depth,3)
    inside = np.isfinite(depth)
    selected = (depth == minimum_filter(crop,3)) & inside
    z = np.where(inside,depth,0)
    smooth = gaussian_filter(z,1.1)/np.maximum(gaussian_filter(inside.astype(float),1.1),1e-5)
    dy,dx=np.gradient(smooth/2.5)
    light = (1.1+.52*dy+.40*dx)/np.sqrt(1+dx*dx+dy*dy)
    shade = np.clip(.44+.46*light+.075*(smooth-z),.24,1.24)
    palette = np.where(selected[:,:,None],[255,167,68],[112,207,202])
    rgb = np.where(inside[:,:,None],palette*shade[:,:,None],[14,30,40])
    result = io.BytesIO()
    Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(result,"PNG")
    return base64.b64encode(result.getvalue()).decode()

if __name__=="__main__":
    sections = body_sections()
    spans = documents()
    v,f,mask=source()
    views,summary=compare(v,f,mask,sections)
    shell=scene(v,f,mask)
    summary["body_section_vs_ray_max_mm"]=check_probes(v,f,mask,shell)
    summary["nominal_units"]="mm, provisional donor frame"
    summary["interpretation"]="964 exterior candidate minus 993 photo closure. No verified registration, interchangeability, clearance or inferred Turbo floor."
    summary["inputs_sha256"]=inputs
    (OUT/"comparison.json").write_text(json.dumps(summary,indent=2)+"\n")
    template=(OUT/"viewer.html.in").read_text()
    html=template.replace("@@PLAN@@",plan(v,f,mask)).replace("@@VIEWS@@",json.dumps(views,separators=(",",":")))
    html=html.replace("@@SPANS@@",json.dumps(spans)).replace("@@RESULT@@",json.dumps(summary))
    assert "@@" not in html
    (OUT/"index.html").write_text(html)
    print(summary)
