"""Digitise the 911 Turbo ink on WKD 993 030 96 p.134. No extrapolation."""
from pathlib import Path
from PIL import Image
from scipy.ndimage import distance_transform_edt
import hashlib, io, subprocess, csv, sys
import numpy as np

def trace(path=Path.home()/'Downloads/P993-Manuel de Bord.pdf'):
    expected='830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError('Manual changed. Recheck page calibration.')
    data=subprocess.check_output(['pdftoppm','-scale-to','2479','-singlefile','-f','134','-l','134','-png',str(path)])
    pix=np.asarray(Image.open(io.BytesIO(data)).convert('L'))<125
    assert pix.shape==(1742,2479)
    # Trace the centres of thick strokes, excluding the fine grid.
    y,x=np.where(distance_transform_edt(pix)>=2.8)
    keep=(x>395)&(x<1255)&(y>360)&(y<1490)
    x,y=x[keep],y[keep]
    # Skewed scan. Measured x anchors every 500 rpm at y=370/1440.
    xt=np.array([287,359,432,503.5,574,646.5,719,791.5,864.5,936.5,1009,1081,1152.5,1224,1294.5])
    xb=np.array([291,364,437,508,579,651,723,796,869,941,1013,1085,1156,1227,1298])
    # Y anchors at x=365/1215 every 50 Nm or 20 kW.
    yl=np.array([306,377.5,447.5,518.5,588.5,656.5,727.5,800.5,872,943.5,1014.5,1086.5,1157.5,1229.5,1301.5,1371.5,1442,1514])
    yr=np.array([305,376,446.5,516.5,587.5,656.5,727.5,799.5,871,943.5,1014.5,1085.5,1157,1228.5,1300.5,1371.5,1441.5,1514])
    rpm=np.array([np.interp(u,xt+(xb-xt)*(v-370)/1070,np.arange(15)*500) for u,v in zip(x,y)])
    val=np.array([np.interp(v,yl+(yr-yl)*(u-365)/850,np.arange(850,-1,-50)) for u,v in zip(x,y)])
    for n in (1100,*range(1250,6251,125)):
        values=np.sort(val[abs(rpm-n)<40])
        groups=[g for g in np.split(values,np.flatnonzero(np.diff(values)>8)+1) if len(g)>=4]
        # The lines meet near 3750. Both readings there come from one stroke.
        assert len(groups)==(1 if n==3750 else 2),(n,groups)
        tq=groups[-1 if n<3750 else 0].mean()
        kw=groups[0 if n<3750 else -1].mean()*.4
        yield {'rpm':n,'ink_Nm':round(float(tq),1),'ink_kW':round(float(kw),1),'merged_stroke':int(n==3750)}

if __name__=='__main__':
    rows=list(trace())
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
