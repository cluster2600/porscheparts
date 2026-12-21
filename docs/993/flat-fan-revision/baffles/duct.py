"""Insert PicoGK guides into the earlier split plenum without changing any patch."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import igl
import numpy as np
from scipy.ndimage import label
import trimesh

from prepare import mask, write_mesh, write_fields, study, model, ports, match, row
from compare import measure, rho


def generate(source, guides, folder, h, trial=None):
    assert h in (10,8,6)
    ref=json.loads((study/"checks.json").read_text())["split-1"]["air"]
    base=json.loads((study/"flow/results.json").read_text())["layouts"]["split"]
    assert base["numerical_screen_pass"]
    prior,=[c for c in base["cases"] if c["h_mm"]==h]
    fluid,x,y,z,volume=mask(source,ref,h)
    assert fluid.sum()==prior["cells"]
    def mid(a):
        return (a[1:]+a[:-1])/2
    Z,Y,X=np.meshgrid(mid(z),mid(y),mid(x),indexing="ij")
    report={}
    for sign,side in ((-1,"L"),(1,"R")):
        path=guides/("Guide_"+side+".stl")
        m=trimesh.load_mesh(path)
        m.update_faces(m.area_faces>0)
        m.remove_unreferenced_vertices()
        assert m.is_volume and m.body_count==1
        v=m.vertices
        r=np.hypot(v[:,0]*sign-215,v[:,1])
        assert r.min()>30 and v[:,2].min()>4 and v[:,2].max()<60
        points=np.stack((X,Y,Z),axis=-1)
        ix=((points>m.bounds[0])&(points<m.bounds[1])).all(axis=-1)
        distance=igl.signed_distance(points[ix],v,m.faces,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
        assert np.isfinite(distance).all()
        solid=np.zeros_like(fluid)
        solid[ix]=distance<0
        assert not (solid&~fluid).any() and label(solid)[1]==1
        fluid &= ~solid
        displaced=h*h*(np.diff(z)@solid.sum(axis=(1,2)))
        report[side]=dict(source=sha256(path.read_bytes()).hexdigest(),volume_mm3=m.volume,
                          raster_mm3=displaced,cells_removed=int(solid.sum()))
    assert label(fluid)[1]==1 and label(fluid[0])[1]==6 and label(fluid[-1])[1]==1

    def identify(cx,cy,cz):
        if cz==z[-1]: return "feed"
        if cz==0: return ("L" if cx<0 else "R")+str(round(cy/120)+2)
        return "walls"

    patch,feed,cells=write_mesh(folder,fluid,x,y,z,ports,identify)
    point=model["points"][1]
    if trial=="matched":
        reference=measure(folder.parent,"split",h)
        assert reference["stable"] and reference["guides"]==report
        point=match(model,reference,row,include_point=True)["point"]
    profile=point["exit_profile"]
    speed=np.interp(np.hypot(feed[:,0],feed[:,1]),[e["radius_mm"] for e in profile],
                    [e["axial_velocity_m_s"] for e in profile])
    speed*=point["flow"]/(speed.sum()*(h*.001)**2)
    swirl=5 if trial=="swirl" else 0
    bank=250 if trial=="bank" else 0
    tangent=np.tan(np.radians(swirl))*speed
    uv=feed[:,[1,0]]*[-1,1]*(tangent/np.hypot(feed[:,0],feed[:,1]))[:,None] if swirl else None
    write_fields(folder,patch,speed,transverse=uv,left_pressure=bank/rho)
    areas={k:len(patch[k])*h*h for k in ports}
    kinetic=float(.5*((speed**2+tangent**2)*speed).sum()/speed.sum())
    assert areas==prior["area_mm2"]
    if not trial:
        assert np.isclose(kinetic,prior["kinetic_m2_s2"])
    nominal=ref["volume_mm3"]-sum(v["volume_mm3"] for v in report.values())
    measured=volume-sum(v["raster_mm3"] for v in report.values())
    receipt=dict(layout="split",h_mm=h,cells=cells,source_sha256=ref["checked_sha256"],
                 volume_error_pct=100*(measured/nominal-1),flow=point["flow"],
                 kinetic_m2_s2=kinetic,area_mm2=areas,guides=report)
    if trial:
        receipt.update(trial=trial,swirl_deg=swirl,left_pa=bank,rpm=point["rpm"],available_pa=point["pressure_pa"])
    (folder/"input.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__=="__main__":
    assert sys.argv[5:] in ([],["--matched"],["--swirl"],["--bank"])
    generate(*map(Path,sys.argv[1:4]),int(sys.argv[4]),sys.argv[5][2:] if sys.argv[5:] else None)
