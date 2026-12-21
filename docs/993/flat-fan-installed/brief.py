"""Private CPU review booklet. The drive section must remain outside version control."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

base=Path(__file__).resolve().parent
private,output=map(Path,sys.argv[1:])
if output.exists() or output.resolve().is_relative_to(base.parents[2]):
    raise ValueError("Choose a new private PDF outside the repository")
pages=[
    ("Assembly",base/"geometry/packaging.png","Change the drive and inlet layout before selecting the wheel.",
     "The 300 mm study combines a split shroud and six trial fin packs. The cooler alone ends 186 mm above the\nassumed height allowance. No surveyed 993 bay or production mounting frame is available."),
    ("Transmission",private/"private-drive.png","Moving the 935 drive upward cannot resolve this clash.",
     "Across a 145 mm lift, the scan always intersects the trial case or shell. The lower position leaves a 101 mm\ngap below the upper joint. Locate a new carrier from the actual case bosses, crank and shaft axes."),
    ("Fan inlet",base/"bay/inlet.png","Room to turn helps more than larger side windows.",
     "At fixed flow, both changes reduce the 6 mm pressure deficit by 60%. The last two grids differ by 7.3%, above\nthe 3% criterion. Test a separate inlet path. Raising the cooler further would conflict with the lid."),
    ("Six cooling stations",base/"air/sections.png","The requested flow lies outside the fin tests.",
     "The thermal model implies 182–201 m/s through the assumed slots. The CFD sweep covers 30 and 60 m/s.\nMeasure open area, leakage and pressure loss through each bank before assigning cylinder flows."),
    ("Thermal sensitivity",base/"thermal/sensitivity.png","Sealing can change which shroud performs better.",
     "Thirty steady cases and six shutdown examples use uncalibrated heat loads. Compare the stock and flat fans\nat matched duty and shaft power. Reserve separate sessions for calibration and independent validation.")]
with PdfPages(output,metadata={"Title":"993 Turbo | 300 mm flat fan installation review"}) as pdf:
    for n,(label,path,decision,note) in enumerate(pages,1):
        fig=plt.figure(figsize=(12,8.5))
        fig.text(.052,.948,"993 TURBO     /     M64/60      •      "+label.upper(),weight="bold",size=10,color="#147670")
        fig.text(.948,.948,f"PRIVATE     /     CPU STUDY      {n:02}   /   05",ha="right",color="#8e482d",size=9,weight="bold")
        ax=fig.add_axes([.035,.222,.93,.68])
        ax.imshow(plt.imread(path),interpolation="none")
        ax.axis("off")
        fig.add_artist(plt.Line2D([.052,.948],[.202,.202],color="#cedae1",lw=1))
        fig.text(.052,.148,decision,size=16,color="#15354b",weight="bold")
        fig.text(.052,.068,note,linespacing=1.5,size=11,color="#29475f")
        pdf.savefig(fig)
        plt.close(fig)
