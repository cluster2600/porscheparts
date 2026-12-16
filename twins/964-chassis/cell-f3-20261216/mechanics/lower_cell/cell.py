"""F3 C2 lower cell fixture. Synthetic global twist only. Uses retained CPU CalculiX."""
import argparse
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
F3 = HERE.parents[1]
UPSTREAM = {
    "build.py": "c18c922bdd47e476bf9c53c4e1ba601e1fab53b95dde0eb268de8b599fee7298",
    "parameters.json": "32adc34faa9950cde7550587417b7fd01511df1a597a08becc023c5d61b50dd8",
    "interfaces.json": "1fed42b1c0b820faa320653a349fa71bd4c1ba4443f9e730366bddc46fb61520",
    "clearance.json": "026e88f87773a038dc6931f881713cccdf5aa7721ff97c5a4177c2efa9c34726",
    "mechanics/finite/solve.py": "f4d72c09659adc37fbb7ce2378948ceda7a13c198e4e9c16a731f892687679bc",
    "mechanics/finite/result.json": "5abf370dd67bac2a59175d88811e738c1b16ed778c41f4f7ac6edd8c751f8a06",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(file):
    return sha256(file.read_bytes()).hexdigest()


def audit():
    for file, digest in UPSTREAM.items():
        require(sha(F3/file) == digest, "Changed F3 input " + file)
    config = json.loads((F3/"parameters.json").read_text())
    poses = json.loads((F3/"interfaces.json").read_text())
    require(config["donor_registration"] is None and not config["manufacturing_release"]
            and poses["source_to_scan_transform"] is None and not poses["functional_geometry_admitted"],
            "Review vehicle evidence before changing scope")
    require([config[k] for k in ("floor_half_width", "sill_width", "sill_height", "tunnel_width",
            "tower_opening")] == [632,155,215,330,[240,266]], "Unexpected packaging")
    files = json.loads((F3/"clearance.json").read_text())["sha256"]
    require(sha(F3.parents[2]/"parts/964-central-cell-f3/derived/cell.step") == files["cell.step"],
            "Missing or changed baseline STEP")
    ref = json.loads((HERE.parent/"finite/result.json").read_text())
    require(ref["script_sha256"] == UPSTREAM["mechanics/finite/solve.py"]
            and ref["length_mm"] == 1369 and not ref["strength_evaluated"], "Review shell controls")
    return {"decision":"Assumed mid-surfaces for global fixture comparisons only",
            "qualified_scan_contacts":poses["qualified_metric_contacts"],
            "local_peak_stress_admitted":False, "vehicle_stiffness_admitted":False,
            "cell_step_sha256":files["cell.step"], "sources": UPSTREAM}


audit()
spec = importlib.util.spec_from_file_location("f3_shells", HERE.parent/"finite/solve.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
G = base.parameters()
LENGTH = 1369


def grid(stations, pitch):
    # Common breakpoints at every aperture and every shared panel edge.
    values = []
    for a,b in zip(stations, stations[1:]):
        n = max(1, math.ceil((b-a)/pitch))
        values.extend(round(a+(b-a)*k/n, 8) for k in range(n))
    return values+[stations[-1]]


def mesh(pitch, lid, divider, walls):
    require(12 <= pitch <= 60 and lid in ("open","opening","closed")
            and walls in ("none","solid","ported"), "Unknown cell case")
    x = grid([449,860,1100,1818],pitch)
    y = grid([-784,-632,-283,-207,-163.5,-133,-36,36,133,163.5,207,283,632,784],pitch)
    z = grid([164.5,198.5,234,270,295.5,376.5,462.5],pitch)
    points, elems, groups = {}, [], {}
    def node(coord):
        return points.setdefault(coord,len(points)+1)

    def panel(name, axis, pos, a, b, omit=lambda u,v:False):
        begin, area = len(elems), 0
        def vertex(u,v):
            p = [u,v]
            p.insert(axis,pos)
            return node(tuple(p))
        for u,U in zip(a,a[1:]):
            for v,V in zip(b,b[1:]):
                m,n = (u+U)/2,(v+V)/2
                if omit(m,n):
                    continue
                elems.append([vertex(u,v),vertex(U,v),vertex(U,V),vertex(u,V),
                              vertex(m,v),vertex(U,n),vertex(m,V),vertex(u,n)])
                area += (U-u)*(V-v)
        groups[name] = [begin+1,len(elems),round(area,5)]

    centre = [v for v in y if abs(v) <= 163.5]
    floor = [v for v in y if abs(v) <= 632]
    panel("floor",2,198.5,x,floor)
    for sign, side in ((-1,"R"),(1,"L")):
        across = [v for v in y if sign*v>=632]
        for label,level in (("top",376.5),("base",164.5)):
            panel(label+side,2,level,x,across)
        for label,d in (("inner",632),("outer",784)):
            panel(label+side,1,sign*d,x,[v for v in z if v<=376.5])
        panel("web"+side,1,163.5*sign,x,[v for v in z if v>=198.5])
    if lid != "open":
        panel("lid",2,462.5,x,centre,lambda u,v: lid=="opening" and 860<u<1100 and abs(v)<133)
    if divider:
        panel("divider",2,295.5,x,centre)
    if walls != "none":
        # The slot groups two service bores on each side. Extending the rod hole
        # to the partition plane avoids an unresolved 3.5 mm strip at its edge.
        for name,station,top in (("front",449,735),("rear",1818,760)):
            def hole(u,v):
                return name=="rear" and walls=="ported" and (
                    (abs(u)<36 and 295.5<v<376.5) or (207<abs(u)<283 and 234<v<270))
            panel(name,0,station,floor,[v for v in z if v>=198.5]+grid([462.5,top],pitch)[1:],hole)
    return points,elems,groups


def deck(pitch, lid, divider, walls, locked, theta=.001):
    require(0 < abs(theta) <= .001, "Small twist required")
    points, elems, groups = mesh(pitch,lid,divider,walls)
    lines = ["*HEADING","F3 lower cell numerical fixture","*NODE,NSET=ALLN"]
    lines.extend(f"{n},{x},{y},{z}" for (x,y,z),n in points.items())
    lines.append("*ELEMENT,TYPE=S8R,ELSET=ALLE")
    lines.extend(f"{i},"+",".join(map(str,e)) for i,e in enumerate(elems,1))
    lines.extend(["*MATERIAL,NAME=ISO","*ELASTIC",f"{2.6*G:.11g},0.30",
                  "*SHELL SECTION,ELSET=ALLE,MATERIAL=ISO","3.","*STEP","*STATIC","*BOUNDARY"])
    fixed = {}
    for (x,y,z),n in points.items():
        if x in (449,1818) and abs(y)>=632 and z<=376.5:
            if locked or (x,y,z)==(449,-784,164.5):
                lines.append(f"{n},1,1")
            r = theta if x==1818 else 0
            uy,uz = -r*(z-330.5),r*y
            fixed[n] = (x,y,z,uy,uz)
            lines += [f"{n},2,2,{uy:.12g}", f"{n},3,3,{uz:.12g}"]
    lines.extend(["*NODE PRINT,NSET=ALLN","U","RF","*EL PRINT,ELSET=ALLE,TOTALS=ONLY","ELSE","*END STEP"])
    return ("\n".join(lines)+"\n").encode(),points,elems,groups,fixed


def case(root,pitch,lid="opening",divider=False,walls="ported",locked=False,theta=.001,replay=False):
    key = f"{walls}_{lid}_{int(divider)}_{pitch}_{'fixed' if locked else 'free'}" + ("_reverse" if theta<0 else "")
    path = root/key
    data,points,elems,groups,fixed = deck(pitch,lid,divider,walls,locked,theta)
    inp, dat = path/"model.inp",path/"model.dat"
    if not replay:
        path.mkdir(parents=True)
        inp.write_bytes(data)
        base.run(path)
    require(inp.read_bytes()==data, "Deck mismatch")
    log = (path/"log.txt").read_text()
    require(all(t in log for t in ("CalculiX Version 2.21","Job finished","Using up to 1 cpu"))
            and "*ERROR" not in log and "*WARNING" not in log, "Inspect solver log")
    text = dat.read_text()
    result = base.parse(text,len(points),fixed,theta,locked)
    # Normalize force closure on the sill arm instead of the isolated tunnel arm.
    result["relative_residuals"][2] = round(result["relative_residuals"][2]*784/163.5, 12)
    require(max(result["relative_residuals"]) < 1e-5, "Check force closure at sill arm")
    z_lines = text.split("displacements (")[1].split("forces (")[0].splitlines()[1:]
    uz = {int(line.split()[0]):float(line.split()[-1]) for line in z_lines if line.strip()}
    def chord(z):
        return [round((uz[points[x,163.5,z]]-uz[points[x,-163.5,z]])/(327*theta),8)
                for x in (449,860,1100,1818)]

    area = LENGTH*(1264+4*(152+212)+2*264+327*((lid!="open")+divider))
    area -= 240*266*(lid=="opening")
    area += 1264*(536.5+561.5)*(walls!="none") - (72*81+2*76*36)*(walls=="ported")
    require(abs(sum(v[2] for v in groups.values())-area) < 1e-3, "Unexpected panel area")
    return key,dict(pitch_mm=pitch, lid=lid, divider=divider, walls=walls, locked=locked,
                    theta_rad=theta, nodes=len(points),elements=len(elems),
                    area_mm2=area, foot_chord=chord(198.5), crown_chord=chord(462.5),
                    grips=len(fixed), **result,inp_sha256=sha(inp),dat_sha256=sha(dat))


def cases():
    for p in (52,38,30):
        for fixed in (False,True):
            for divider in (False,True):
                yield p,"opening",divider,"ported",fixed,.001
    for wall,lid in (("none","opening"),("solid","opening"),("ported","open"),("ported","closed")):
        for divider in (False,True):
            yield 38,lid,divider,wall,False,.001
    yield 38,"opening",False,"ported",False,-.0005


def study(root, replay=False):
    if not replay:
        root.mkdir(parents=True)
    runs = dict(case(root,*args,replay=replay) for args in cases())
    gains = {}
    mesh_change = []
    for name,row in runs.items():
        if not row["divider"] and row["theta_rad"]>0:
            other = runs[name.replace("_0_", "_1_")]
            require(other["area_mm2"]-row["area_mm2"] == LENGTH*327, "Divider area")
            gains[name] = round(100*(other["equivalent_N_m2"]/row["equivalent_N_m2"]-1),6)
        if row["pitch_mm"] == 30:
            for pitch in (38,52):
                ref = runs[name.replace("_30_", f"_{pitch}_")]
                require(ref["area_mm2"]==row["area_mm2"], "Changed geometry on refinement")
                if pitch==38:
                    mesh_change.append(abs(row["equivalent_N_m2"]/ref["equivalent_N_m2"]-1))
    require(max(mesh_change)<.01, "Refine principal cases")
    fwd, rev = (runs["ported_opening_0_38_free"+suffix] for suffix in ("","_reverse"))
    require(abs(fwd["rear_torque_N_mm"]/rev["rear_torque_N_mm"]+2)<1e-5
            and abs(fwd["ELSE_N_mm"]/rev["ELSE_N_mm"]-4)<1e-5
            and math.dist(fwd["crown_chord"],rev["crown_chord"])<1e-5, "Reversal mismatch")
    return {**audit(), "script_sha256":sha(Path(__file__)), "image":base.IMAGE,
            "G_MPa":G, "length_mm":LENGTH, "thickness_mm":3, "chord_x_mm":[449,860,1100,1818],
            "max_relative_residual":max(max(row["relative_residuals"]) for row in runs.values()),
            "largest_38_to_30_change_pct":round(max(mesh_change)*100,6),
            "divider_gain_pct":gains, "runs":runs}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--replay",action="store_true",help="Verify existing private results offline")
    args = parser.parse_args()
    print(json.dumps(study(args.directory,args.replay),indent=2,allow_nan=False))
