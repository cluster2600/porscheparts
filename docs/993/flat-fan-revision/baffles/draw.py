"""Plot the checked guide section and the six-port response using only CPU rendering."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Circle,Ellipse
import numpy as np
import trimesh

base=Path(__file__).resolve().parent
guide,output=map(Path,sys.argv[1:])
fit=json.loads((base/"fit.json").read_text())["parts"]["R"]
assert sha256(guide.read_bytes()).hexdigest()==fit["checked_sha256"]
m=trimesh.load_mesh(guide)
ring,=m.section([0,0,1],[0,0,30.13]).discrete
result=json.loads((base/"results.json").read_text())
before=base.parents[1]/"flat-fan-shroud/flow/results.json"
assert sha256(before.read_bytes()).hexdigest()==result["baseline_sha256"]
old=json.loads(before.read_text())["layouts"]["split"]["cases"][-1]
new=result["variants"]["swept"]["cases"][-1]
fig=plt.figure(figsize=(12,5.65))
ink,accent,muted="#17324b","#05857f","#697f95"
fig.text(.05,.92,"993 Turbo   /   Central sleeve guides",size=19,color=ink,weight="bold")
fig.text(.05,.855,"Two mirrored guides    •    Same 2,366 L/s feed and six outlet areas    •    6 mm grid    •    No engine resistance",size=11,color=ink)
ax=fig.add_axes([.045,.17,.365,.58])
ax.set_aspect("equal")
ax.add_patch(Ellipse((205,0),148,112,fc="#edf3f6",ec=muted,ls="--"))
ax.add_patch(Circle((215,0),34,ec=muted,fc="white",ls="--"))
ax.add_patch(Circle((215,0),30,ec=ink,fc="#9badbf"))
ax.add_patch(Circle((215,0),26,ec=ink,fc="white"))
ax.add_patch(Circle((215,0),23,ec=ink,fc="#f7cd84"))
ax.fill(*ring[:,:2].T,color=accent)
ax.text(215,0,"Ø46",ha="center",va="center",color=ink)
ax.annotate("Guide",xy=(173,1),xytext=(141,31),color=accent,weight="bold",
            arrowprops=dict(arrowstyle="->",color=accent))
ax.set(xlim=(125,285),ylim=(-60,60),xlabel="X (mm)",ylabel="Y (mm)")
ax.set_title("Right middle outlet, projected from above",loc="left",size=11,weight="bold",color=ink)
ax=fig.add_axes([.50,.23,.46,.52])
ax.set_title("Mean flow per outlet (L/s)",loc="left",size=11,weight="bold",color=ink)
ports=["L1","L2","L3","R1","R2","R3"]
for c,name,color in [(old,"Split",muted),(new,"Split with guides",accent)]:
    ax.plot(ports,[1000*c["mean_m3_s"][k] for k in ports],"o-",color=color,lw=2,label=name)
ax.axhline(1000*old["flow"]/6,ls=":",color=ink)
ax.set_ylim(378,414)
ax.grid(alpha=.15)
ax.legend(frameon=False,loc="upper center",ncol=2,bbox_to_anchor=(.5,-.08))
for a in fig.axes:
    a.spines[["right","top"]].set_visible(False)
fig.text(.05,.052,"Section at Z 30.13 mm. Dashed outline marks the exit.",size=10,color=ink)
fig.text(.50,.052,f'Pressure demand rises by {new["required_pa"]-old["required_pa"]:.0f} Pa at the imposed flow.',size=10,color=ink)
fig.savefig(output,dpi=155)
