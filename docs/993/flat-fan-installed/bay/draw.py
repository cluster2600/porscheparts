"""Show the actual OpenFOAM velocity section and the sensitivity to inlet geometry."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

from duct import domain, mid, here
from reduce import vectors, sha

base,output=map(Path,sys.argv[1:])
data=json.loads((here/"results.json").read_text())
ink="#17324b"
fig=plt.figure(figsize=(13,7),facecolor="white")
fig.text(.045,.92,"993 Turbo    /    How much room does the inlet need?",color=ink,size=19,weight="bold")
fig.text(.046,.865,"Side feed to fan mouth    •    Same imposed 1.990 m³/s in each trial    •    Air speed at Y ≈ 0 mm, 7 mm mesh, step 500",color=ink,size=11)
for n,key in enumerate(("extended","raised")):
    c=data[key]["cases"][2]
    h=c["mesh"]["roof_mm"]
    path=base/("deep" if n==0 else key)/"fine/500/U"
    assert sha(path)==c["final_u_sha256"]
    x,y,z,fluid=domain(7,h,94)
    u=np.full((*fluid.shape,3),np.nan)
    u[fluid]=vectors(path)
    assert np.isfinite(u[fluid]).all()
    v=u[:,0,:,:]
    ax=fig.add_axes([.055,.538-.347*n,.51,.255])
    ax.set_title(f"{h-294} mm above the fan    /    Standard side openings",loc="left",size=11,color=ink,weight="bold")
    ax.set_facecolor("#54657a")
    ax.set_aspect("equal")
    mesh=ax.pcolormesh(x,z,np.linalg.norm(v,axis=2),cmap="viridis",vmin=0,vmax=85)
    ax.quiver(mid(x)[::4],mid(z)[::3],v[::3,::4,0],v[::3,::4,2],color="white",scale=1050,width=.0035,alpha=.85)
    ax.plot([89.3,150],[294,294],"--",lw=2,color="#fb936a")
    ax.set_ylim(164,381)
    if n==0: ax.axhspan(336,381,color="#dfe9ef")
    ax.set_ylabel("Z (mm)")
    if n: ax.set_xlabel("Distance from fan axis (mm)")
    ax.spines[["right","top"]].set_visible(False)
cb=fig.colorbar(mesh,cax=fig.add_axes([.087,.076,.44,.018]),orientation="horizontal",extend="max")
cb.set_label("Air speed (m/s)   •   Dashed line marks the fan mouth",size=10)
ax=fig.add_axes([.646,.30,.312,.47])
ax.set_title("Total pressure deficit at the mouth (Pa)",color=ink,size=11,loc="left",weight="bold",pad=14)
ax.grid(axis="y",alpha=.2)
ax.set_axisbelow(True)
for key,label,color in zip(("extended","wide","raised","both"),("Base","Wide","Raised","Both"),("#314e72","#b85a25","#057b74","#83549b")):
    values=[c["history"][-1]["mouth"]["loss_pa"] for c in data[key]["cases"]]
    ax.plot(range(4),values,"o-",lw=2,color=color)
    ax.text(3.10,values[-1],f"{label}   {values[-1]:.0f}",va="center",size=10,color=color,weight="bold")
ax.set_xticks(range(4),["12 mm","9 mm","7 mm","6 mm"])
ax.set_xlim(-.1,4.55)
ax.set_ylim(0,1450)
ax.axhline(data["path_budget_pa"],ls=":",c=ink)
ax.text(.04,126,"Network allowance  78 Pa",color=ink,size=9)
ax.spines[["top","right","left"]].set_visible(False)
fig.text(.642,.205,"Wide    /    Side openings 660 mm instead of 332 mm\nRaised   /    Upper gap 84 mm instead of 42 mm",color=ink,linespacing=1.6,size=10)
fig.text(.642,.097,"Screening only. No measured bay dimensions,\nrotating blades or cooler discharge.",color="#954329",weight="bold",size=10)
fig.savefig(output,dpi=155)
