"""CPU velocity field sections and independent flow/area consistency check."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np

from bay.reduce import vectors
from passage import section, here
from reduce import run

root, meshes, output = map(Path,sys.argv[1:])
data = json.loads((here/"results.json").read_text())
assert data==run(root)
ink="#1c344a"
fig=plt.figure(figsize=(13,6.7),facecolor="white")
fig.text(.048,.928,"993 Turbo    /    Can the assumed fins pass the requested air?",weight="bold",color=ink,size=18)
fig.text(.049,.874,"Left   ·   CFD at 30 m/s nominal slot speed, fine grid, iteration 500.     Right   ·   Independent 45 °C track scenario.",size=11,color=ink)
for n,part in enumerate(("Barrel","Head")):
    fluid,x,y,z,*_=section(meshes,part,3,False)
    field=np.full(fluid.shape,np.nan)
    speed=vectors(root/"air"/f"{part}-3-30"/"500/U")
    assert len(speed)==fluid.sum() and np.isfinite(speed).all()
    field[fluid]=-speed[:,2]
    ax=fig.add_axes([.044+.174*n,.23,.164,.54])
    ax.set_facecolor("#435569")
    mesh=ax.pcolormesh(y,z,field[:,:,-1],cmap="RdBu_r",norm=TwoSlopeNorm(0,-10,40))
    ax.set_aspect("equal")
    ax.set_title(part+"   /   "+("5" if n==0 else "13")+" mm",size=11,color=ink,pad=10,weight="bold")
    ax.set_xticks([0,29,58])
    ax.set_yticks([-140,-100,-60,-20,10])
    if n==0: ax.set_ylabel("Height Z (mm)")
    else: ax.tick_params(labelleft=False)
    ax.set_xlabel("Y (mm)")
    ax.tick_params(labelsize=9)
cb=fig.colorbar(mesh,cax=fig.add_axes([.065,.114,.295,.022]),orientation="horizontal",extend="both")
cb.set_label("Downward velocity (m/s)    ·    Blue indicates return")
ax=fig.add_axes([.48,.23,.475,.54])
ports=list(data["track_45C_assumed_demand"]["split"])
ax.set_title("Area required at 60 m/s per station (mm²)",color=ink,loc="left",size=12,weight="bold",pad=10)
ax.set_axisbelow(True)
ax.grid(axis="x",alpha=.22)
ax.axvspan(0,1788,color="#e4ebef")
ax.axvline(1788,color=ink,lw=1.1)
ax.text(870,2.45,"Assumed\n1,788",ha="center",va="center",weight="bold",color=ink)
for j,(name,group) in enumerate(data["track_45C_assumed_demand"].items()):
    areas=[group[k]["area_at_60_mm2"] for k in ports]
    h=np.arange(6)+.30*(j-.5)
    bars=ax.barh(h,np.array(areas)-1788,left=1788,height=.24,color=["#087d81","#cd7331"][j],label=["Split","Wider"][j])
    ax.bar_label(bars,labels=[f"{a:,.0f}" for a in areas],padding=4,size=9,color=ink)
ax.set_xlim(0,6770)
ax.set_yticks(np.arange(6),ports)
ax.invert_yaxis()
ax.spines[:].set_visible(False)
ax.legend(loc="upper center",bbox_to_anchor=(.5,-.10),frameon=False,ncol=2)
fig.text(.48,.079,"60 m/s is a comparison point. Actual open area and losses are unknown.",size=10,color=ink)
fig.savefig(output,dpi=160)
