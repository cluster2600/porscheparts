"""Frozen CH 1PF316 simulation grid, assembled on the Mac before dispatch."""
import hashlib, itertools, json, math, struct
from pathlib import Path

profile = Path("../job/profile.json").read_bytes()
assert hashlib.sha256(profile).hexdigest() == "f4f5b6274e4cb48b7aa2b0ba3f79485a8e5a2cea3b2a6124420813e95de45da0"
car = json.loads(profile)
engine, box, mass = (car[k] for k in ("engine", "transmission", "mass_kg"))
assert car["id"]=="993T-CH-1PF316-18" and engine["type"]=="M64/60" and box["type"]=="G64.51"
assert engine["torque_rpm"]==4500 and engine["power_rpm"]==5750
assert [round(a/b,2) for a,b in box["teeth_forward"]]==box["printed_ratios"]
ratios = [a/b * box["rear_final"][0]/box["rear_final"][1] for a,b in box["teeth_forward"]]
nodes = [3000,3500,4000,4500,5000,5500,5750,6000,6250]
rated = engine["power_kW"]*1000*60/(2*math.pi*5750)
peak = engine["torque_Nm"]
# Handbook pp.124 and 134. Piecewise linear, no extrapolation.
curves = {
    "plot":[505,525,535,535,527,503,483,460,425],
    "anchored":[505,525,535,peak,527,503,rated,460,425],
    "chord":[505,525,535,peak,peak+.4*(rated-peak),peak+.8*(rated-peak),rated,460,425]
}
windows = [(42,50),(74,87),(105,122),(145,158),(188,197),(235,255)]
grid = {
    "mass_kg":[mass["EEC_70_156"],(mass["DIN"]+mass["permitted_gross"])/2,mass["permitted_gross"]],
    "circ_m":[1.92,1.94,1.96], "efficiency":[.80,.85,.90], "CdA_m2":[.60,.66,.72],
    "Crr":[.010,.014,.018], "rot_fraction":[.03,.06,.09], "mu":[.80,.90,1.00],
    "curve":list(curves)
}
cases = list(itertools.product(*grid.values()))
base = len(cases)//2
assert cases[base] == (1670,1.94,.85,.66,.014,.06,.90,"anchored")
levels = [2,8,32]
def pack():
    records=bytearray()
    for *values, key in cases:
        row=values + curves[key] + ratios + [a for a,b in windows] + [b for a,b in windows]
        records.extend(struct.pack("<34d",*row))
    return bytes(records)

if __name__=="__main__":
    for c in grid["circ_m"]:
        for gear,((a,b),q) in enumerate(zip(windows,ratios),1):
            assert 4500<=a*q/(.06*c)<b*q/(.06*c)<=5750,(gear,c)
    # Worst wheel demand and smallest tractive force over the full domain.
    for j,q in enumerate(ratios):
        for n in nodes:
            v=n*1.96/60/q
            if j==5 and v>255/3.6: v=255/3.6
            net=min(425*2*math.pi*q*.80/1.96,.80*1575*9.80665)-(.5*1.225*.72*v*v+1840*9.80665*.018)
            assert net>0,(j,n,net)
    ptx=Path("pull.ptx").read_bytes()
    assert b".visible .entry simulate(" in ptx and b".extern " not in ptx
    Path("inputs.bin").write_bytes(pack())
    settings=dict(profile=car["id"],grid=grid,gear_ratios_including_final=ratios,
                  rpm=nodes,curves_Nm=curves,windows_kmh=windows,levels=levels,nominal_index=base,
                  shift_rpm=6250,shift_s=.25,air_density_kg_m3=1.225,gravity=9.80665,cutoff_kmh=255,
                  start_rpm=4500,band_stop_rpm=5750,bin_rpm=25,admission="Documented reference, straight-line simulation only")
    Path("inputs.json").write_text(json.dumps(settings,indent=2)+"\n")
    print("Input and force bounds passed",len(cases),base)
