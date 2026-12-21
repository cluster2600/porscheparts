"""Map the signed OpenFOAM face fluxes against the provisional six bank footprints."""
import hashlib
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np
from compare import faces

root = Path(sys.argv[1])
cases = json.loads((root/"results.json").read_text())["layouts"]
ink="#14283d"
fig, axes = plt.subplots(1,2,figsize=(12,6.4),facecolor="white")
fig.subplots_adjust(left=.035,right=.965,bottom=.235,top=.77,wspace=.07)
fig.text(.035,.935,"993 TURBO     /     300 MM FLAT FAN                                      OPENFOAM    •    6 MM GRID    /    5.95 kW SHAFT MODEL",
         fontsize=10,color="#29726f",weight="bold")
fig.text(.035,.862,"Where the cooling air exits the shroud",fontsize=22,color=ink,weight="bold")
fig.text(.035,.808,"Each dashed ring marks a provisional Ø104 mm bank footprint. White centres reserve space for the intake.",
         fontsize=11,color=ink)
for ax,(layout,label,trial) in zip(axes,[("split","A    Split sleeves","matched"),("tuned","B    Wider exits","corrected")]):
    data=cases[layout]["trials"][trial]
    assert data["stable"] and abs(data["pressure_residual_pct"])<1
    tag=layout+"-"+trial+"6"
    assert hashlib.sha256((root/tag/"500/phi").read_bytes()).hexdigest()==data["last_phi_sha256"]
    ax.set_aspect("equal")
    ax.set_xlim(-383,383)
    ax.set_ylim(-205,205)
    ax.axis("off")
    for key,xy,flux in faces(root/tag):
        side=-1 if key.startswith("L") else 1
        x,y=side*205,(int(key[1])-2)*120
        speed=flux/(.006**2)
        field=np.full((60,110),np.nan)
        i,j=np.rint(xy/6+[54.5,29.5]).astype(int).T
        field[j,i]=speed
        assert np.count_nonzero(np.isfinite(field))==len(flux)
        im=ax.imshow(field,origin="lower",extent=(-330,330,-180,180),cmap="viridis",vmin=0,vmax=80,interpolation="none")
        ax.add_patch(Circle((x,y),52,fill=False,ec="white",lw=2.7))
        ax.add_patch(Circle((x,y),52,fill=False,ec=ink,ls="--",lw=1.25))
        ax.text(side*333,y+11,key,ha="center",size=10,color="#587080",weight="bold")
        ax.text(side*333,y-16,f'{data["mean_m3_s"][key]*1000:.0f}',ha="center",size=12,color=ink,weight="bold")
    ax.text(0,105,"EXIT TOTAL",ha="center",size=9,color="#587080")
    ax.text(0,63,f'{data["flow"]*1000:,.0f} L/s',ha="center",size=15,color=ink,weight="bold")
    ax.text(0,-23,"OVER RINGS",ha="center",size=9,color="#587080")
    ax.text(0,-65,f'{1000*sum(data["projected_final_m3_s"].values()):,.0f} L/s',ha="center",size=15,color="#146960",weight="bold")
    ax.set_title(label,loc="left",size=13,color=ink,weight="bold")
bar=fig.colorbar(im,cax=fig.add_axes([.29,.182,.42,.018]),orientation="horizontal",extend="both")
bar.outline.set_visible(False)
bar.ax.tick_params(labelsize=9,length=2)
fig.text(.035,.18,"Exit speed normal to face (m/s)",size=10,color=ink)
fig.text(.035,.075,"Outlet labels show mean L/s. Colours and footprint sums use the final flux field. Positive flow points down.",size=10,color=ink)
fig.text(.035,.036,"Diagnostic projection only. The gap, seals and fin passages still need measured geometry.",size=10,color="#7d4130")
fig.savefig(root/"outlets.png",dpi=160)
