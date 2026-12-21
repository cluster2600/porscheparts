"""Cross sections through the private diagnostic scene. Never export these to a public site."""
import json
from pathlib import Path
import sys

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
import numpy as np
import trimesh

out = Path(sys.argv[1])
receipt = json.loads((out/"installation.json").read_text())
dx = receipt["intake_offset_xy_mm"][0]
offset = receipt["cases"]["low"]["vertical_mismatch_mm"]
scene = trimesh.load_scene(out/"rejected-assembly.glb")
assert len(scene.geometry) == 53
colours = {"shroud":"#bd780f", "stage":"#273445", "intake":"#bd2445", "drive":"#1d6ebb",
           "joint":"#008673", "banks":"#748798"}
fig, axes = plt.subplots(2,1,figsize=(12,11.5),layout="constrained")
for name, mesh in scene.geometry.items():
    mesh.apply_transform(scene.graph[name][0])
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
    mesh.apply_scale(1000)
    category = {"Intake":"intake","Drive_observed":"drive","shroud":"shroud",
                "rotor":"stage","stator":"stage"}.get(name, "banks" if name.startswith("Bank") else "joint")
    for j, ax in enumerate(axes):
        if category==("drive" if j==0 else "intake"):
            continue
        # Keep the two alternatives separate for legibility. Offset away from exact symmetry facets.
        normal = np.eye(3)[1-j]
        lines = trimesh.intersections.mesh_plane(mesh,normal,.2*normal)
        if len(lines):
            ax.add_collection(LineCollection(lines[:,:,[j,2]],colors=colours[category], linewidths=1.35))
for ax in axes:
    ax.set_aspect("equal")
    ax.set_ylim(-115,345)
    ax.set_ylabel("Height above shroud base (mm)")
    ax.spines[["top","right"]].set_visible(False)
    ax.axhline(0,color="#777777",ls=":",lw=.8)
    ax.grid(alpha=.11)
axes[0].set_xlim(-365,365)
axes[0].set_xlabel("Transverse X (mm)")
axes[0].set_title("A    Central intake runners and shroud wells",loc="left",weight="bold")
axes[0].annotate("",xy=(292,121),xytext=(292-dx,121),arrowprops={"arrowstyle":"<->","color":"#bd2445"})
axes[0].text(292-dx/2,132,f"{dx:.0f} mm",ha="center",color="#bd2445")
axes[1].set_xlim(-420,310)
axes[1].set_xlabel("Longitudinal Y (mm)")
axes[1].set_title("B    Donor drive with the clamp centred on the new rotor band",loc="left",weight="bold")
axes[1].annotate("",xy=(-351,offset),xytext=(-351,0),arrowprops={"arrowstyle":"<->","color":"#1d6ebb"})
axes[1].text(-362,offset/2,f"{offset:.0f} mm",ha="center",va="center",rotation=90,color="#1d6ebb")
axes[1].plot([-355,-285],[offset,offset],color="#1d6ebb",ls=":",lw=1)
fig.suptitle("993 Turbo    /    Low shroud fit study    •    Both placements rejected",fontsize=16,weight="bold")
fig.legend(handles=[Line2D([],[],color=c,label=l,lw=2.4) for c,l in zip(colours.values(),
           ["Shell","Fan and stator","Intake concept","Drive scan","Joint trial","Bank envelopes"])],
           ncols=6,loc="outside lower center",frameon=False)
fig.savefig(out/"sections.png",dpi=150)
