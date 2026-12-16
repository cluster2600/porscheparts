"""Conditional 935 hub comparison. Gmsh solid, linear C3D10, CalculiX. N, mm, s, tonne."""
import argparse
import hashlib
import json
from pathlib import Path
import os
import subprocess

import numpy as np


CASE = "410cc18da20232227047c1722a24f24fa32800c1080e86475d0e906e3372ccb7"
HUBS = {"final1c": "dea4393fde4fc280aafceef23a0eb2dcb0d6106a0386c1f11e7a105277081693",
        "bearing": "a26c90aa24f481029e726cc050f115d4c6a378ab9554aab33d1bade7232d8349",
        "corrected": "1be581071af46dd0f8a28354579f4720a7f60e07edc7542ad7cc036fd47c8003"}
CARDS = Path(__file__).resolve().parents[3]/"fan-alloy-comparison-f0/materials.json"
OMEGA = 12000*np.pi/30
TORQUE = 20000.


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def cards():
    if digest(CARDS) != "5e725520e6661bce3901b2435ae0a5bb9095a432ce0d6ef073256574f7ff8b8b":
        raise ValueError("changed screening assumptions")
    return json.loads(CARDS.read_text())["materials"]


def hub(occ, case, variant):
    """Reconstruct the PicoGK parameters with one area-equivalent smooth bore."""
    def disc(r, z0, z1, xy=(0., 0.)):
        return (3, occ.addCylinder(*xy, z0, 0, 0, z1-z0, r))

    def sector(ri, ro, angle, half, z0, z1):
        tool = (3, occ.addCylinder(0, 0, z0, 0, 0, z1-z0, ro, angle=np.radians(2*half)))
        occ.rotate([tool], 0, 0, 0, 0, 0, 1, np.radians(angle-half))
        return occ.cut([tool], [disc(ri,z0-1,z1+1)])[0][0]

    b = case["b_deg"]
    a = np.radians(b-90)
    u = np.array([np.cos(a),np.sin(a)])
    studs = np.outer([-1.,1.],u)*case["stud_radius"]
    # Smooth the trial's short remnant of the old 29.75 land into its new 29 mm shoulder.
    if variant == "bearing":
        land, tip = 29., 33.4
        rings = [disc(25.8,14.25,15.3),disc(27.45,15,24.3),disc(land,24,26.27)]
    else:
        land, tip = 29.75, 35.60
        rings = [disc(26.68,14.25,26.27),disc(land,24.27,26.27)]
    body = occ.fuse([disc(17.5,.20,15)],rings)[0]
    if variant == "corrected":
        body = occ.cut(body,[sector(18.85,33,t,28,13,27) for t in [b,b+180]])[0]
    # Collapse the 0.05 mm ledge on the 0.40 mm high neck to avoid sliver cells.
    jaws = []
    for t in [b-90,b+90]:
        jaws += [sector(19.4,land,t,25,26.27,27.5),sector(19.4,tip,t,25,26.67,40.27)]
    for jaw in jaws:
        body = occ.fuse(body,[jaw])[0]
    bore = np.sqrt(np.mean(np.square(case["shaft_profile"])))
    cuts = [disc(bore,0,30)]
    for t in np.radians([-8,82,172,262]):
        cuts.append(disc(2.26,12,20.8,23.25*np.array([np.cos(t),np.sin(t)])))
    cuts.extend(disc(2.82,31.25,45,c) for c in studs)
    result = occ.cut(body,cuts)[0]
    occ.synchronize()
    if len(result)!=1:
        raise ValueError("disconnected hub")
    return occ.getMass(*result[0]), bore, studs


def distribute(x, triangles, centres, moment):
    """Uniform traction on opposed bore facets. Only midside nodes carry P2 face resultants."""
    force = np.zeros_like(x)
    axis = centres[1]/np.linalg.norm(centres[1])
    tangent = np.array([-axis[1],axis[0],0.])
    for sign, c in zip((-1,1),centres):
        xyz = x[triangles[:,:3]]
        dist = np.linalg.norm(xyz[:,:,:2]-c,axis=2)
        side = (np.abs(dist-2.82)<1e-5).all(axis=1) & (xyz[:,:,2].max(axis=1)>31.25001)
        tri = triangles[side]
        if not len(tri):
            raise ValueError("no stud side")
        a,b,d = x[tri[:,:3]].transpose(1,0,2)
        area = np.linalg.norm(np.cross(b-a,d-a),axis=1)/2
        np.add.at(force,tri[:,3:].ravel(),sign*tangent*np.repeat(area/area.sum()/3,3)[:,None])
    force *= moment/np.cross(x,force)[:,2].sum()
    if np.linalg.norm(force.sum(axis=0))>1e-7:
        raise ValueError("unbalanced couple")
    return force


def mesh(case, variant, size):
    import gmsh as g
    g.initialize()
    try:
        g.option.setNumber("General.Terminal",0)
        g.option.setNumber("General.NumThreads",1)
        g.model.add("hub")
        exact,bore,centres = hub(g.model.occ,case,variant)
        for key,val in {"MeshSizeMin":size*.65,"MeshSizeMax":size,"MeshSizeFromCurvature":0,
                        "SecondOrderLinear":1,"MinimumCirclePoints":10,"Optimize":1}.items():
            g.option.setNumber("Mesh."+key,val)
        m = g.model.mesh
        m.generate(3)
        m.setOrder(2)
        tags,pts,_ = m.getNodes()
        idx = np.full(int(max(tags))+1,-1,dtype=int)
        idx[tags] = np.arange(len(tags))
        x = pts.reshape(-1,3)
        e,f = m.getElementsByType(11)
        faces = idx[m.getElementsByType(9)[1].reshape(-1,6)]
        tet = idx[f.reshape(-1,10)]
        # Last two edges of a Gmsh TET10 are 34,24. CalculiX expects 24,34.
        tet[:,[8,9]] = tet[:,[9,8]]
        q = m.getElementQualities(e,"minSICN")
        version = g.__version__
    finally:
        g.finalize()
    corners = x[tet[:,:4]]
    volume = np.linalg.det(corners[:,1:]-corners[:,0:1])/6
    edges = np.array([[0,1],[1,2],[2,0],[0,3],[1,3],[2,3]])
    if (np.min(volume)<=0 or q.min()<.10 or len(np.unique(tet))!=len(x)
            or not np.allclose(corners[:,edges].mean(axis=2), x[tet[:,4:]], atol=1e-7)):
        raise ValueError("bad quadratic connectivity or nonpositive Jacobian")
    radial = np.linalg.norm(x[faces[:,:3],:2],axis=2)
    fixed = np.unique(faces[(abs(radial-bore)<1e-5).all(axis=1)])
    if not len(fixed) or np.ptp(x[fixed,2]) < 26:
        raise ValueError("missing support")
    force = distribute(x,faces,centres,TORQUE)
    stats = dict(gmsh=version, nodes=len(x), cells=len(tet), size_mm=size, min_sicn=float(q.min()),
                 exact_mm3=exact, mesh_mm3=volume.sum(), fixed=len(fixed), bore_mm=bore,
                 mesh_error=abs(volume.sum()/exact-1))
    return x,tet,fixed,force,volume,stats


def deck(folder,x,tet,fixed,force,material,modal):
    with (folder/"hub.inp").open("x") as out:
        print("*HEADING\n935 conditional bore clamp\n*NODE,NSET=ALLN",file=out)
        for i,(a,b,c) in enumerate(x,1):
            print(f"{i},{a:.11g},{b:.11g},{c:.11g}",file=out)
        print("*ELEMENT,TYPE=C3D10,ELSET=BODY",file=out)
        for i,row in enumerate(tet+1,1):
            print(i,*row,sep=",",file=out)
        print("*NSET,NSET=FIX",file=out)
        for r in range(0,len(fixed),12):
            print(*(fixed[r:r+12]+1),sep=",",file=out)
        print("*SOLID SECTION,ELSET=BODY,MATERIAL=TEST\n*MATERIAL,NAME=TEST\n*ELASTIC",file=out)
        print(f"{material['young_modulus_GPa']*1000},0.33\n*DENSITY",file=out)
        print(f"{material['density_g_cm3']*1e-9:.9g}\n*BOUNDARY\nFIX,1,3",file=out)
        if modal:
            print("*STEP\n*FREQUENCY\n6\n*END STEP",file=out)
        for spin in (False,True):
            print("*STEP\n*STATIC",file=out)
            if spin:
                print(f"*CLOAD,OP=NEW\n1,1,0.\n*DLOAD\nBODY,CENTRIF,{OMEGA**2:.10g},0,0,0,0,0,1",file=out)
            else:
                print("*CLOAD",file=out)
                for i,j in np.argwhere(force!=0):
                    print(f"{i+1},{j+1},{force[i,j]:.10g}",file=out)
            print("*NODE PRINT,NSET=ALLN\nU\n*NODE PRINT,NSET=FIX\nRF\n*EL PRINT,ELSET=BODY\nS\n*END STEP",file=out)
        if modal:
            print("*STEP,PERTURBATION\n*FREQUENCY\n6\n*END STEP",file=out)


def prepare(root,folder,variant,size,solver,modal=True):
    case = root/"input/inputs.json"
    ref = (folder.parent.parent if variant=="bearing" else root)/variant/"Hub.stl"
    check = json.loads(ref.with_suffix(".json").read_text())
    if (digest(case)!=CASE or digest(ref)!=HUBS[variant] or check["sha256"]!=digest(ref)
            or not check["mesh_pass"] or check["bodies"]!=1):
        raise ValueError("wrong inputs")
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    x,tet,fixed,force,volume,row = mesh(json.loads(case.read_text()),variant,size)
    stl = check["signed_volume_mm3"]
    if abs(row["exact_mm3"]/stl-1)>.01 or row["mesh_error"]>.03:
        raise ValueError(("geometry drift",row,stl))
    deck(folder,x,tet,fixed,force,cards()[0],modal)
    np.savez(folder/"mesh.npz",x=x,tet=tet,fixed=fixed,force=force,volume=volume)
    row.update(stl_mm3=stl, variant=variant, stl_sha256=digest(ref), deck_sha256=digest(folder/"hub.inp"),
               mesh_sha256=digest(folder/"mesh.npz"), solver_sha256=digest(solver), modal=modal)
    (folder/"mesh.json").write_text(json.dumps(row,indent=2))
    print(row,flush=True)
    env = dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",VECLIB_MAXIMUM_THREADS="1")
    with (folder/"solve.log").open("x") as log:
        subprocess.run([str(solver),"-i","hub"],cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    log = (folder/"solve.log").read_text()
    if "*ERROR" in log or "Job finished" not in log:
        raise ValueError("incomplete solve")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("root","output","solver"):
        parser.add_argument(k,type=Path)
    parser.add_argument("variant",choices=HUBS)
    parser.add_argument("size",type=float)
    parser.add_argument("--static-only",action="store_true")
    args = parser.parse_args()
    prepare(args.root,args.output,args.variant,args.size,args.solver.resolve(),not args.static_only)
