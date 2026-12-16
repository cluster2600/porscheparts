"""Compare three ideal 1.5 mm pitch female profiles to the original tip, then to PicoGK."""
import argparse
import json
from pathlib import Path

import numpy as np
from hub_load import CASE, digest


def gap(phase, radius, shift, nominal):
    """Truncated 60 degree metric profile at basic diameters, zero tolerance."""
    pitch = 1.5
    wave = abs((phase-shift+pitch/2)%pitch-pitch/2)
    depth = np.sqrt(3)*pitch/2
    bore = nominal/2-.375*depth+np.sqrt(3)*(pitch/4-wave)
    return np.clip(bore,nominal/2-.625*depth,nominal/2)-radius


def fit(points,nominal):
    # Maximise the worst signed radial distance, then count all crossings.
    x,y,z = points.T
    phi = z-1.5*np.arctan2(y,x)/(2*np.pi)
    r = np.hypot(x,y)
    offsets = np.arange(300)*.005
    g = gap(phi[:,None],r[:,None],offsets,nominal)
    i = np.argmax(g.min(axis=0))
    return dict(diameter_mm=nominal,phase_mm=offsets[i],worst_gap_mm=g[:,i].min(),
                inside=int((g[:,i]<0).sum()),fewest_inside=int((g<0).sum(axis=0).min()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--verify",action="store_true")
    a = cli.parse_args()
    case = a.base/"input/inputs.json"
    original = a.base/"input/drive.npz"
    if digest(case)!=CASE or digest(original)!=json.loads(case.read_text())["drive_frame_sha256"]:
        raise ValueError("changed scan")
    with np.load(original) as d:
        v = d["v"]
    z = v[:,2]
    sample = v[(z>=28.27)&(z<36.27)&(np.hypot(*v[:,:2].T)>8)]
    if len(sample)!=5214:
        raise ValueError("changed tip")
    rows = [fit(sample,nominal) for nominal in (18,20,22)]
    if not a.verify:
        a.out.mkdir(mode=0o700,parents=True,exist_ok=False)
        with (a.out/"profile.json").open("x") as f:
            json.dump(dict(trials=rows,n=len(sample),case=CASE,source_sha256=digest(Path(__file__)),
                           selected=None,manufacturing_authorized=False),f,indent=2)
        return
    import igl
    from assemble import solid
    if rows!=json.loads((a.out/"profile.json").read_text())["trials"]:
        raise ValueError("different analytical study")
    runs = []
    for level in ("2","1","05"):
        for row in rows:
            path = a.out/("s"+level)/("M"+str(row["diameter_mm"])+".stl")
            part,removed = solid(path)
            if len(part.decompose())!=1:
                raise ValueError("disconnected nut")
            obj = part.to_mesh64()
            sd = igl.signed_distance(sample,np.ascontiguousarray(obj.vert_properties),
                                     obj.tri_verts.astype(np.int64),igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
            if not np.isfinite(sd).all():
                raise ValueError("missing distances")
            runs.append(dict(pitch_mm=float("0."+level),nominal_mm=row["diameter_mm"],
                             inside=int((sd<0).sum()),deep=int((sd<-.2).sum()),
                             sha256=digest(path),volume_mm3=part.volume(),removed=removed))
    with (a.out/"pico.json").open("x") as f:
        json.dump(dict(profile_sha256=digest(a.out/"profile.json"),runs=runs,
                       accepted_specification=None,manufacturing_authorized=False),f,indent=2)


if __name__=="__main__":
    main()
