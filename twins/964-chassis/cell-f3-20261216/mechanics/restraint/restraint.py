"""Distributed axial test springs on both F3 end contours. Numerical study only."""
from collections import defaultdict
import importlib.util
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "finite"
SPEC = importlib.util.spec_from_file_location("finite_tunnel", BASE / "solve.py")
fe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fe)
require = fe.require
REFERENCE = "5abf370dd67bac2a59175d88811e738c1b16ed778c41f4f7ac6edd8c751f8a06"
FIXTURE = """*HEADING
AXIAL
*NODE,NSET=ALLN
1,0.,0.,0.
2,10.,0.,0.
3,20.,0.,0.
*ELEMENT,TYPE=SPRING2,ELSET=A
1,1,2
*ELEMENT,TYPE=SPRING2,ELSET=B
2,2,3
*SPRING,ELSET=A
1,1
150.
*SPRING,ELSET=B
1,1
300.
*STEP
*STATIC
*BOUNDARY
1,1,3
2,2,3
3,2,3
*CLOAD
3,1,3.
*NODE PRINT,NSET=ALLN
U
RF
*EL PRINT,ELSET=A,TOTALS=ONLY
ELSE
*END STEP
"""


def audit():
    require(fe.sha(BASE/"result.json") == REFERENCE, "Review changed finite results")
    ref = json.loads((BASE/"result.json").read_bytes())
    require(fe.sha(BASE/"solve.py") == ref["script_sha256"]
            and fe.parameters() == ref["G_MPa"], "Review changed finite inputs")
    source = HERE.parents[1] / "interfaces.json"
    require(fe.sha(source) == "1fed42b1c0b820faa320653a349fa71bd4c1ba4443f9e730366bddc46fb61520"
            and not json.loads(source.read_bytes())["functional_geometry_admitted"],
            "Review new interface data")
    return ref


def weights(bc, perimeter_only):
    # Simpson weights per quadratic end edge. Shared corners receive both counts.
    w = defaultdict(float)
    for x in (449,1818):
        end = {n:(y,z) for n,(station,y,z,*_) in bc.items() if station == x}
        def edge(coord, level):
            chain = sorted((p[1-coord],n) for n,p in end.items() if p[coord] == level)
            require(len(chain)%2 == 1 and len(chain)>=3, "Invalid end chain")
            for i in range(0,len(chain)-1,2):
                (a,n),(b,m),(c,k) = chain[i:i+3]
                require(a < b < c and abs(a+c-2*b) < 1e-7, "Midpoint mismatch")
                w[n] += (c-a)/6
                w[m] += (c-a)*2/3
                w[k] += (c-a)/6

        for y in (-163.5,163.5):
            edge(0,y)
        for z in (198.5,462.5):
            edge(1,z)
        divider = not perimeter_only and any(z==295.5 and abs(y)<163.5 for y,z in end.values())
        if divider:
            edge(1,295.5)
        require(abs(sum(w.get(n,0) for n in end)-(1182+327*divider))<1e-6, "End length mismatch")
    return w


def deck(case, pitch, factor, perimeter_only=False):
    require(case in ("opening","opening_divider") and 0 < factor <= 1e6, "Invalid trial")
    data, count, elements, _, bc = fe.deck(case, pitch, fe.THETA, False)
    # Keep the shell deck intact except for replacing its axial reference pin.
    lines = data.decode().splitlines()
    pin, = (n for n,p in bc.items() if p[:3]==(449,-163.5,198.5))
    lines.remove(f"{pin},1,1")
    k = 2*(1+fe.NU)*fe.parameters()*3/1369*factor
    w = weights(bc, perimeter_only)
    groups = defaultdict(list)
    tether = {}
    points = []
    for i,(n,length) in enumerate(sorted(w.items()),1):
        x,y,z,*_ = bc[n]
        anchor = count+i
        points.append(f"{anchor},{x+(-100 if x==449 else 100)},{y},{z}")
        stiffness = round(length*k,10)
        tether[anchor] = (n,stiffness)
        groups[stiffness].append(f"{elements+i},{n},{anchor}")
    i = lines.index("*ELEMENT,TYPE=S8R,ELSET=ALLE")
    lines[i:i] = points
    springs = []
    for j,(stiffness,ids) in enumerate(groups.items()):
        springs.extend([f"*ELEMENT,TYPE=SPRING2,ELSET=S{j}",*ids,
                        f"*SPRING,ELSET=S{j}","1,1",f"{stiffness:.11e}"])
    i = lines.index("*STEP")
    lines[i:i] = springs
    lines.insert(lines.index("*NODE PRINT,NSET=ALLN"), "ANCHORS,1,3")
    i = lines.index("*STEP")
    lines[i:i] = [
        "*NSET,NSET=ANCHORS,GENERATE",f"{count+1},{count+len(tether)},1"]
    return ("\n".join(lines)+"\n").encode(),count,bc,tether


def readings(text, count):
    def parse(rows):
        rows = [line.split() for line in rows.splitlines()[1:] if line.strip()]
        values = {int(n): (float(x),float(y),float(z)) for n,x,y,z in rows}
        require(len(rows)==count and values.keys()==set(range(1,count+1))
                and all(math.isfinite(v) for row in values.values() for v in row), "Incomplete nodes")
        return values
    u,f = text.split("displacements (")[1].split("forces (")
    f,*e = f.split("total internal energy for set ")
    return parse(u),parse(f),{s.split()[0]:float(s.splitlines()[2]) for s in e}


def control(text):
    u,f,e = readings(text,3)
    require(all(math.dist(u[i],(x,0,0)) < 1e-8 and math.dist(f[i],(r,0,0)) < 1e-8
                for i,x,r in ((1,0,-3),(2,.02,0),(3,.03,3)))
            and abs(e["A"]-.03) < 1e-8, "Series control failed")
    return {"travel_mm":u[3][0],"ground_N":f[1][0],"A_N_mm":e["A"]}


def response(text, count, bc, tether):
    u,f,e = readings(text,count+len(tether))
    torque = {449:0.,1818:0.}
    resultant = [0.,0.,0.]
    for n,(x,y,z,uy,uz) in bc.items():
        require(math.dist(u[n][1:],(uy,uz))<1e-6, "End rotation mismatch")
        torque[x] += y*f[n][2]-(z-330.5)*f[n][1]
        resultant[1] += f[n][1]
        resultant[2] += f[n][2]
    # RF on shell end nodes includes internal spring forces. Only count ground in X.
    springs = 0.
    for a,(n,k) in tether.items():
        require(u[a]==(0.,0.,0.) and f[a][1:]==(0.,0.), "Anchor mismatch")
        resultant[0] += f[a][0]
        springs += f[a][0]**2/(2*k)
    t = torque[1818]
    require(t>0 and e["ALLE"]>0 and springs>0, "Nonpositive response")
    residual = max(abs(t*fe.THETA/(2*(e["ALLE"]+springs))-1),
                   abs(sum(torque.values())/t),math.hypot(*resultant)*163.5/t)
    require(residual<1e-5, "Energy, torque or resultant mismatch")
    if "AXIAL" in e:
        require(abs(e["AXIAL"]/springs-1)<1e-5, "Spring energy disagreement")
    return {"equivalent_N_m2":round(t*1369/(1e6*fe.THETA),4),
            "rear_N_mm":round(t,6), "shell_N_mm":e["ALLE"], "springs_N_mm":round(springs,9),
            "max_residual":float(f"{residual:.4g}"),"anchors":len(tether)}


def summary(runs,ref):
    rows = []
    for k in LEVELS:
        row = {"factor":k}
        for case in CASES:
            def value(p):
                return runs[f"{p}_{k}_{case}"]["equivalent_N_m2"]
            for p in PITCHES:
                lo,hi = [ref["runs"][f"{case}_{p}_{mode}"]["equivalent_N_m2"]
                         for mode in ("free","locked")]
                require(lo*.99999<value(p)<hi*1.00001, "Outside end controls")
                if k==LEVELS[0] or k==LEVELS[-1]:
                    endpoint = lo if k==LEVELS[0] else hi
                    require(abs(value(p)/endpoint-1)<.001, "Failed endpoint control")
            row[case] = value(18)
            row[case+"_24_18_pct"] = round(100*(value(18)/value(24)-1),4)
        def gain(v):
            return round(100*(v/row["opening"]-1),4)
        row["gain_pct"] = gain(row["opening_divider"])
        if k in (1,10):
            for p in PITCHES:
                val = runs[f"{p}_{k}_perimeter"]["equivalent_N_m2"]
                require(runs[f"{p}_{k}_opening"]["equivalent_N_m2"]<val<=runs[f"{p}_{k}_opening_divider"]["equivalent_N_m2"],
                        "Matched perimeter ordering")
            row["matched_perimeter_gain_pct"] = gain(runs[f"18_{k}_perimeter"]["equivalent_N_m2"])
        rows.append(row)
    for case in CASES:
        for p in PITCHES:
            values = [runs[f"{p}_{k}_{case}"]["equivalent_N_m2"] for k in LEVELS]
            require(all(a<b for a,b in zip(values,values[1:])), "Nonmonotone response")
    return rows


LEVELS = (.0001,.1,1,10,100,10000,1000000)
PITCHES = (35,24,18)
CASES = ("opening","opening_divider")


def spring_print(data):
    ne = len(fe.mesh("opening",35)[1])
    ns = len(weights(fe.deck("opening",35,fe.THETA,False)[-1],False))
    probe = data.decode().replace("*STEP",f"*ELSET,ELSET=AXIAL,GENERATE\n{ne+1},{ne+ns},1\n*STEP")
    return probe.replace("*END STEP","*EL PRINT,ELSET=AXIAL,TOTALS=ONLY\nELSE\n*END STEP").encode()


def study(root,replay=False):
    ref = audit()
    runs = {}
    def execute(key,data):
        d = root / key
        inp,dat = d/"model.inp",d/"model.dat"
        if not replay:
            d.mkdir(parents=True)
            inp.write_bytes(data)
            fe.run(d)
        log = (d/"log.txt").read_text()
        require(inp.read_bytes()==data and all(t in log for t in
                ("CalculiX Version 2.21","Job finished","Using up to 1 cpu"))
                and "*ERROR" not in log and "*WARNING" not in log, "Invalid run "+key)
        runs[key] = {"inp_sha256":fe.sha(inp),"dat_sha256":fe.sha(dat)}
        return dat.read_text()

    runs_control = control(execute("series_load",FIXTURE.encode()))
    for p in PITCHES:
        for k in LEVELS:
            for case in CASES+(("perimeter",) if k in (1,10) else ()):
                outer = case=="perimeter"
                data,n,bc,t = deck("opening_divider" if outer else case,p,k,outer)
                key = f"{p}_{k}_{case}"
                r = response(execute(key,data),n,bc,t)
                runs[key].update(r)
                if key=="35_1_opening":
                    raw = execute("independent",spring_print(data))
                    require("total internal energy for set AXIAL" in raw and response(raw,n,bc,t)==r,
                            "Independent spring energy control failed")
                    runs_control["direct_spring_ELSE_N_mm"] = readings(raw,n+len(t))[2]["AXIAL"]
    return {"scope":"Synthetic end restraint only", "script_sha256":fe.sha(Path(__file__)),
            "reference_sha256":REFERENCE,"image":fe.IMAGE,"theta_rad":fe.THETA,
            "unit_factor_N_mm2":2*(1+fe.NU)*fe.parameters()*3/1369,
            "vehicle_torsion_Nm_per_degree":None,"strength_evaluated":False,
            "manufacturing_authorised":False, "controls":runs_control,
            "sensitivity_at_18_mm":summary(runs,ref),"runs":runs}


if __name__=="__main__":
    require(len(sys.argv)==2 or len(sys.argv)==3 and sys.argv[2]=="--replay",
            "Usage: restraint.py FRESH_RAW_DIRECTORY [--replay]")
    root = Path(sys.argv[1])
    replay = len(sys.argv)==3
    require(replay or not root.exists(), "Choose a fresh raw directory")
    print(json.dumps(study(root,replay),indent=2,allow_nan=False))
