"""Orthographic views and a registered section of the CPU installation study."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from pxr import Usd,UsdGeom
import trimesh

from geometry.install import read, sha
import depth993

out=Path(sys.argv[1])
data=read(out/"results.json")
assert sha(out/"bay.usdc")==data["files"]["bay.usdc"]
stage=Usd.Stage.Open(str(out/"bay.usdc"))
models={}
inks={}
for prim in stage.GetDefaultPrim().GetChildren():
    obj=UsdGeom.Mesh(prim)
    n=prim.GetName()
    v=np.asarray(obj.GetPointsAttr().Get(),dtype=float)*1000
    f=np.asarray(obj.GetFaceVertexIndicesAttr().Get(),dtype=np.int64).reshape(-1,3)
    assert f.min()>=0 and f.max()<len(v)
    models[n]=trimesh.Trimesh(v,f,process=False)
    inks[n]=np.array(obj.GetDisplayColorAttr().Get()[0])
assert set(models)==set(data["groups"])


def project(mode):
    w,h=2100,1570
    eye=np.array([.53,-.92,.65] if mode!="drive" else [.74,-.75,.50])
    eye/=np.linalg.norm(eye)
    right=np.cross([0,0,1],eye)
    right/=np.linalg.norm(right)
    basis=np.stack([right,np.cross(eye,right),eye],axis=1)
    points={}
    for n,m in models.items():
        g=data["groups"][n]
        if n.startswith(("Sidewall","Crosswall")): continue
        if mode=="drive" and g!="drive" and n!="rotor": continue
        if mode=="open" and n=="Lid": continue
        v=m.vertices.copy()
        if mode=="open":
            if g=="cooler":
                if n.endswith(("_L","_R")):
                    v[:,0]+=205 if n.endswith("_R") else -205
                v[:,2]+=35
            if n in ("Bell","Spinner"): v[:,2]+=195
        if mode=="lid" and n=="Lid": v[:,2]+=185
        if mode=="drive" and n=="rotor": v[:,2]+=60
        points[n]=v@basis
    lower=np.min([v.min(axis=0) for v in points.values()],axis=0)
    upper=np.max([v.max(axis=0) for v in points.values()],axis=0)
    scale=.963*min(w/(upper[0]-lower[0]),h/(upper[1]-lower[1]))
    depth=np.full((h,w),-1e6)
    rgb=np.ones((h,w,3))
    for n,v in points.items():
        screen=np.ascontiguousarray((v-(upper+lower)/2)*scale+[w/2,h/2,0])
        m=models[n]
        normals=m.face_normals@basis
        shade=.39+.57*np.clip(normals@[-.35,.76,.545],0,1)+.15*np.maximum(normals[:,2],0)
        depth993.paint(screen,np.ascontiguousarray(m.faces),np.clip(shade[:,None]*inks[n],0,1),depth,rgb)
    assert (depth>-1e6).sum()>w*h*.05
    return rgb


ink="#172f48"
teal="#08736c"
fig=plt.figure(figsize=(14,9.4))
fig.text(.04,.953,"993 TURBO     /     M64/60        •        300 MM FLAT FAN        /        REVISION 02",size=11,color=teal,weight="bold")
fig.text(.04,.892,"Central fan inlet and twin side intercoolers",size=23,weight="bold",color=ink)
fig.text(.04,.853,"PicoGK packaging study    •    Exploded views use display offsets. Section D retains the assembly coordinates.",color=ink,size=11)
for mode,pos,title in [
    ("open",[.015,.416,.515,.365],"A    Side packs moved out and fan inlet lifted"),
    ("lid",[.508,.416,.477,.365],"B    Installed stack with lid lifted"),
    ("drive",[.015,.05,.43,.308],"C    Dedicated drive with rotor lifted")]:
    ax=fig.add_axes(pos)
    ax.imshow(project(mode),origin="lower")
    ax.axis("off")
    ax.set_title(title,loc="left",size=11,color=ink,weight="bold")
ax=fig.add_axes([.445,.097,.522,.267])
for n,m in models.items():
    lines=trimesh.intersections.mesh_plane(m,[0,1,0],[0,.37,0])
    if len(lines):
        ax.add_collection(LineCollection(lines[:,:,[0,2]],colors=inks[n],linewidths=1.1))
ax.set(xlim=(-584,584),ylim=(-295,552),aspect="equal",ylabel="Z (mm)",xlabel="Transverse X (mm)")
ax.set_title("D    Section through the central pair",loc="left",weight="bold",size=11,color=ink)
ax.tick_params(labelsize=8)
ax.spines[["right","top"]].set_visible(False)
ax.axhline(300,color="#ab4229",ls="--",lw=1)
ax.grid(alpha=.13)
fig.text(.037,.023,"Study geometry only. Mounts, seals, retention and vehicle fit remain open.",color=ink,size=10)
fig.text(.68,.023,"Dashed line    /    assumed 300 mm height",color="#ab4229",size=10)
fig.savefig(out/"assembly.png",dpi=152)
