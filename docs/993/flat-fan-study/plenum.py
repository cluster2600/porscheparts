"""Structured six-port surrogate downstream of a deswirled annular discharge."""
import json
from pathlib import Path
import sys

import numpy as np

case = Path(sys.argv[2])
data = json.loads(Path(sys.argv[1]).read_text())
g = json.loads((Path(__file__).parents[3]/"twins/993-installed-cooling-f1/study-r2d.json").read_text())["geometry"]
h = int(sys.argv[3])
assert h in (12, 8, 6)
nx, ny, nz = 528//h, 384//h, 144//h
point = data["points"][1]
wide = sys.argv[4:] == ["wide"]
assert wide or len(sys.argv) == 4
inner, outer, port = (60,180,54) if wide else (data["hub"],data["radius"],g["outlet_radius_mm"])
case.mkdir()

def put(path, text, kind="dictionary"):
    p = case/path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"FoamFile\n{{ version 2.0; format ascii; class {kind}; object {p.name}; }}\n"+text+"\n")

def listing(items):
    return str(len(items))+"\n(\n"+"\n".join(map(str,items))+"\n)\n"

mesh = "constant/polyMesh/"
z,y,x = np.indices((nz+1,ny+1,nx+1))
pts = np.stack((x*h-264,y*h-192,z*h),axis=-1).reshape(-1,3)
put(mesh+"points",listing(["(%.7f %.7f %.7f)"%tuple(v) for v in pts*.001]),"vectorField")
v = np.arange(len(pts)).reshape(z.shape)
corners = np.stack([v[k:nz+k,j:ny+j,i:nx+i].ravel() for k in (0,1)
                    for i,j in ((0,0),(1,0),(1,1),(0,1))],axis=1)
ids = np.arange(len(corners)).reshape(nz,ny,nx)
faces, owner, neighbour = [], [], []
patch = {key:[] for key in ["feed","L1","L2","L3","R1","R2","R3","walls"]}
vel = []
profile = point["exit_profile"]
for axis, pos, neg in ((2,[1,2,6,5],[0,4,7,3]),(1,[3,7,6,2],[0,1,5,4]),(0,[4,5,6,7],[0,3,2,1])):
    src = np.moveaxis(ids,axis,0)
    a = src[:-1].ravel()
    faces.extend(corners[a][:,pos])
    owner.extend(a)
    neighbour.extend(src[1:].ravel())
    for group, order in ((src[0],neg),(src[-1],pos)):
        for cell in group.ravel():
            face = corners[cell,order]
            x,y,z = pts[face].mean(axis=0)
            r = np.hypot(x,y)
            key = "walls"
            if z == 144 and inner <= r <= outer:
                key = "feed"
                station = np.sqrt(data["hub"]**2+(r*r-inner**2)/(outer**2-inner**2)*(data["radius"]**2-data["hub"]**2))
                vel.append(np.interp(station,[e["radius_mm"] for e in profile],[e["axial_velocity_m_s"] for e in profile]))
            if z == 0:
                for j, cy in enumerate(g["outlet_y_mm"]):
                    if np.hypot(abs(x)-g["outlet_x_mm"], y+120-cy) <= port:
                        key = ("L" if x<0 else "R")+str(j+1)
            patch[key].append((cell,face))
order = np.lexsort((neighbour, owner))
faces = np.asarray(faces)[order].tolist()
owner = np.asarray(owner)[order].tolist()
neighbour = np.asarray(neighbour)[order].tolist()
boundary = []
for key, pairs in patch.items():
    assert pairs
    kind = "wall" if key=="walls" else "patch"
    boundary.append(f"{key} {{ type {kind}; nFaces {len(pairs)}; startFace {len(faces)}; }}")
    for cell,face in pairs:
        faces.append(face)
        owner.append(cell)
put(mesh+"faces",listing(["4(%d %d %d %d)"%tuple(face) for face in faces]),"faceList")
put(mesh+"owner",listing(owner),"labelList")
put(mesh+"neighbour",listing(neighbour),"labelList")
put(mesh+"boundary",listing(boundary),"polyBoundaryMesh")
speed = np.array(vel)*point["flow"]/(sum(vel)*(h*.001)**2)
inlet = "fixedValue; value nonuniform List<vector>\n"+listing(["(0 0 %.9g)"%-u for u in speed])
for field,dim,initial,feed,wall,out in [
    ("U","1 -1","(0 0 -4)",inlet,"noSlip","pressureInletOutletVelocity; value uniform (0 0 0)"),
    ("p","2 -2","0","zeroGradient","zeroGradient","fixedValue; value uniform 0"),
    ("k","2 -2","8","fixedValue; value uniform 15","kqRWallFunction; value uniform 8","inletOutlet; inletValue uniform 8; value uniform 8"),
    ("omega","0 -1","400","fixedValue; value uniform 500","omegaWallFunction; value uniform 400","inletOutlet; inletValue uniform 400; value uniform 400"),
    ("nut","2 -1","0.001","calculated; value uniform 0","nutkWallFunction; value uniform 0","calculated; value uniform 0")]:
    bc = "".join(k+" { type "+(feed if k=="feed" else wall if k=="walls" else out)+"; }\n" for k in patch)
    put("0/"+field,f"dimensions [0 {dim} 0 0 0 0]; internalField uniform {initial};\nboundaryField\n{{\n"+bc+"}\n",
        "volVectorField" if field=="U" else "volScalarField")
put("constant/transportProperties","transportModel Newtonian; nu 2.1e-5;")
put("constant/turbulenceProperties","simulationType RAS; RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }")
put("system/controlDict","""application simpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime 500;
deltaT 1; writeControl timeStep; writeInterval 100; writeFormat ascii; writePrecision 10;
runTimeModifiable false; functions {
"""+"".join(f'{k} {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); regionType patch; name {k}; operation sum; fields (phi); writeFields false; writeControl timeStep; writeInterval 5; log false; }}\n' for k in patch if k!="walls")+"}")
put("system/fvSchemes","""ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes { default none; div(phi,U) bounded Gauss upwind; div(phi,k) bounded Gauss upwind;
div(phi,omega) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; } snGradSchemes { default corrected; }
wallDist { method meshWave; }""")
put("system/fvSolution",'''solvers {
p { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.03; }
"(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.05; }
}
SIMPLE { nNonOrthogonalCorrectors 0; }
relaxationFactors { fields { p 0.3; } equations { U 0.65; k 0.6; omega 0.6; } }''')
