"""CPU-only plot of uncalibrated six-branch temperature sensitivities."""
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from matrix import duty, solve

result=json.loads((Path(__file__).parent/"results.json").read_text())
layouts=result["layouts"]
ink="#14283d"
teal="#05746c"
ochre="#ab4a1e"
plt.rcParams.update({"font.size":11,"axes.labelcolor":ink,"text.color":ink,
                     "xtick.color":ink,"ytick.color":ink,"axes.edgecolor":"#b1c4cf"})
fig,(a,b)=plt.subplots(1,2,figsize=(12,5.9))
fig.subplots_adjust(left=.075,right=.974,bottom=.237,top=.715,wspace=.25)
fig.text(.045,.927,"993 TURBO    /    300 MM FLAT FAN                  CPU THERMAL NETWORK     •     UNCALIBRATED",weight="bold",color=teal)
fig.text(.045,.844,"A small change in leakage can reverse the ranking",size=21,weight="bold")
fig.text(.045,.792,"Track scenario     /     45°C ambient     /     6,500 rpm at 1:1     /     250 km/h     /     110 kW to the six thermal nodes")
for ax in (a,b):
    ax.spines[["right","top"]].set_visible(False)
    ax.grid(axis="y",color="#d4dfe4",lw=.7)
    ax.set_axisbelow(True)

for layout,label,colour in (("split","Split",teal),("tuned","Wider",ochre)):
    c=layouts[layout]["steady"][-1]
    assert c["ambient_c"]==45 and c["duty"]=="track" and not c["model_flags"]
    a.plot(result["ports"],c["head_c"],"o-",color=colour,label=label,lw=2)
a.set_title("A     Equal bypass at 10%",loc="left",size=13,pad=12,weight="bold")
a.set_ylabel("Head and barrel node (°C)")
a.set_ylim(174,193)
a.legend(frameon=False,ncols=2,loc="upper left")

x=np.linspace(10,25,31)
y=[max(solve("tuned",duty[-1],45,bypass=f/100)["head_c"]) for f in x]
cross=result["tuned_bypass_at_split_temperature"]*100
ref=max(layouts["split"]["steady"][-1]["head_c"])
assert np.all(np.diff(y)>0) and abs(np.interp(cross,x,y)-ref)<.01
b.axhline(ref,color=teal,lw=2)
b.plot(x,y,color=ochre,lw=2)
b.scatter([cross],[ref],color=ink,zorder=4)
b.annotate(f"Tie at {cross:.1f}%",xy=(cross,ref),xytext=(10.6,197),
           arrowprops={"arrowstyle":"->","color":ink},weight="bold")
b.text(24.6,ref-2.2,"Split fixed at 10%",color=teal,ha="right")
b.text(24.6,y[-1]+1.5,"Wider",color=ochre,ha="right")
b.set_title("B     More bypass in the wider design",loc="left",size=13,pad=12,weight="bold")
b.set_ylabel("Hottest node (°C)")
b.set_xlabel("Air bypassing the fins in the wider design (%)")
b.set_xlim(10,25)
b.set_ylim(181,207)
fig.text(.045,.085,"Temperatures assume the same heat input and transfer law at each station. Port labels follow the shroud study.")
fig.text(.045,.040,"The split case exceeds the provisional fan budget by 33 W. Fin losses, leakage and thermal conductance need measurements.",color=ochre,size=10)
fig.savefig(sys.argv[1],dpi=160)
