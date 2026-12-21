"""Render assumed envelopes using a CPU buffer. Exclude all donor meshes."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from pxr import Usd, UsdGeom
import trimesh

import depth993
from install import COLOURS, sha, read

out=Path(sys.argv[1])
assert sha(out/"bay.usdc")==read(out/"private.json")["bay.usdc"]
stage=Usd.Stage.Open(str(out/"bay.usdc"))
colours=dict(COLOURS,rotor="327695",stator="536478",shroud="edab4a",core="8bafbe",
             charge="328f8b",common="328f8b")
models={}
for prim in stage.GetDefaultPrim().GetChildren():
    name=prim.GetName()
    if name.split("_")[0] not in colours:
        continue
    mesh=UsdGeom.Mesh(prim)
    v=np.array(mesh.GetPointsAttr().Get(),float)*1000
    f=np.array(mesh.GetFaceVertexIndicesAttr().Get(),dtype=np.int64).reshape(-1,3)
    assert f.min()>=0 and f.max()<len(v)
    models[name]=trimesh.Trimesh(v,f,process=False)
assert len(models)==47
ink="#18324b"
teal="#127570"
red="#bd4831"

def image(mode,width,height):
    eye=np.array([.46,-.84,.58 if mode=="engine" else .34])
    eye=eye/np.linalg.norm(eye)
    ex=np.cross([0,0,1],eye)
    ex/=np.linalg.norm(ex)
    basis=np.stack([ex,np.cross(eye,ex),eye],axis=1)
    depth=np.full((height,width),-1e6)
    rgb=np.ones((height,width,3))
    for name,m in models.items():
        kind=name.split("_")[0]
        upper=kind in ("charge","common","core","Grille")
        if kind in ("Sidewall","Crosswall") or (mode=="engine" and upper):
            continue
        v=m.vertices.copy()
        if mode=="engine":
            if kind in ("shroud","rotor","stator"):
                v[:,2]+=175
            v[:,2]-=54
            scale=width/1190
        else:
            if kind=="Grille":
                v[:,2]+=180
            v[:,2]-=206
            scale=width/1920
        screen=(v@basis)*scale+[width/2,height/2,0]
        normals=m.face_normals@basis
        shade=.43+.52*np.clip(normals@[-.35,.76,.545],0,1)+.19*np.maximum(normals[:,2],0)
        colour=np.array(list(bytes.fromhex(colours[kind])))/255
        faces=np.ascontiguousarray(m.faces)
        depth993.paint(screen,faces,np.clip(shade[:,None]*colour,0,1),depth,rgb)
    assert (depth>-1e6).sum()>width*height*.1
    assert max(depth[0].max(),depth[-1].max(),depth[:,0].max(),depth[:,-1].max())==-1e6
    return rgb

fig=plt.figure(figsize=(14,8.8),facecolor="white")
fig.text(.045,.949,"993 TURBO    /    M64/60        •        INSTALLATION STUDY      01",color=teal,weight="bold",size=11)
fig.text(.045,.882,"Cooling system and engine bay",color=ink,weight="bold",size=25)
fig.text(.045,.835,"Assumed dimensions in mm. Mechanical connections omitted. The raised lid exceeds the provisional space.",color=ink,size=12)
ax=fig.add_axes([.025,.10,.53,.66])
ax.imshow(image("engine",2100,1750),origin="lower")
ax.axis("off")
ax.set_title("A    Fan and shroud lifted 175 mm for inspection",loc="left",size=13,color=ink,weight="bold")
ax=fig.add_axes([.575,.418,.40,.338])
ax.imshow(image("stack",1640,1160),origin="lower")
ax.axis("off")
ax.set_title("B    Core and lid trial    /    lid lifted 180 mm",loc="left",size=12,color=ink,weight="bold")
ax=fig.add_axes([.575,.102,.39,.28])
for name,m in models.items():
    kind=name.split("_")[0]
    cut=trimesh.intersections.mesh_plane(m,[0,1,0],[0,.37,0])
    if len(cut):
        ax.add_collection(LineCollection(cut[:,:,[0,2]],colors="#"+colours[kind],linewidths=.85))
ax.set_xlim(-580,580)
ax.set_ylim(-289,548)
ax.set_aspect("equal")
ax.axhline(300,color=red,ls="--",lw=1)
ax.text(-525,251,"Z 300",color=red,weight="bold",size=8)
ax.set_title("C    Transverse section    /    trial positions",loc="left",size=11,color=ink,weight="bold")
ax.spines[["top","right"]].set_visible(False)
ax.set_yticks([-200,0,300,510])
ax.tick_params(labelsize=8)
ax.grid(alpha=.10)
fig.text(.045,.065,"Intake sleeves   /   six finned stations   /   two exhaust collectors",color=teal,size=11,weight="bold")
fig.text(.045,.027,"No registered vehicle datum. Drive, upper hardware and donor scan excluded from these views.",color=ink,size=10)
fig.text(.575,.027,"Core top Z 486    •    186 mm over the shared-height trial",color=red,size=10,weight="bold")
fig.savefig(out/"packaging.png",dpi=152)

# Private drive sections stay with the donor bytes, outside version control.
fig,ax=plt.subplots(figsize=(11,6.5),layout="constrained")
for name,colour,label in (("Case",ink,"Case hypothesis"),("shroud","#be7811","Shroud"),
                          ("stator","#627287","Stator"),("Drive_disconnected",red,"Lowered donor drive")):
    obj=UsdGeom.Mesh.Get(stage,"/Study/"+name)
    m=trimesh.Trimesh(np.array(obj.GetPointsAttr().Get(),float)*1000,
                      np.array(obj.GetFaceVertexIndicesAttr().Get()).reshape(-1,3), process=False)
    lines=trimesh.intersections.mesh_plane(m,[1,0,0],[.37,0,0])
    assert len(lines)
    ax.add_collection(LineCollection(lines[:,:,[1,2]],color=colour,lw=1.7,label=label))
ax.set(xlim=(-355,315),ylim=(-232,320),xlabel="Longitudinal Y (mm)",ylabel="Height Z (mm)",aspect="equal")
ax.grid(alpha=.10)
ax.set_title("993    /    Longitudinal section    •    Lowered drive intersects crankcase",color=ink,weight="bold")
ax.legend(frameon=False,loc="upper left")
ax.annotate("Interference",xy=(102,-82),xytext=(160,-148),color=red,weight="bold",
            arrowprops=dict(arrowstyle="->",color=red))
fig.savefig(out/"private-drive.png",dpi=160)
