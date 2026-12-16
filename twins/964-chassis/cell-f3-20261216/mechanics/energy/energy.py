"""Replay the load cases with extra panel energy prints. Only output sets change."""
from hashlib import sha256
import argparse
from collections import defaultdict
import importlib.util
import json
import math
from pathlib import Path
import re

m = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("coupled",m/"coupled/solve.py")
mix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mix)
cell = mix.load()
require = cell.require

uniform=json.loads((m/"lower_cell/result.json").read_bytes())
coupled=json.loads((m/"coupled/result.json").read_bytes())
require(uniform["script_sha256"]==cell.sha(m/"lower_cell/cell.py")
        and coupled["baseline_result_sha256"]==cell.sha(m/"lower_cell/result.json")
        and coupled["script_sha256"]==cell.sha(m/"coupled/solve.py"), "Check baseline")

def partition(by_name):
    groups = defaultdict(float)
    for name,value in by_name.items():
        if name.endswith(("L","R")) and name[:-1] in ("top","base","inner","outer"):
            group = "sills"
        elif name in ("webL","webR","lid","divider"):
            group = "tunnel"
        elif name in ("front","rear"):
            group = "bulkheads"
        else:
            require(name=="floor", "Unclassified panel")
            group = name
        groups[group] += value
    return groups


def deck(p, lock, lid, div):
    d = div is not None
    key=mix.key(p,lock,div)
    deck,points,elems,panels,bc=cell.deck(p,"opening",d,"ported",lock)
    ref=uniform["runs"][key]
    require(ref["inp_sha256"]==sha256(deck).hexdigest(), "Source deck changed")
    if lid!=1 or (d and div!=1):
        ref,=[r for r in coupled['runs'] if r['baseline']==key and r['lid_ratio']==lid and r['divider_ratio']==div]
        key+=f"_{lid}_{div}"
        deck=mix.deck(cell,p,lock,lid,div)[0]
    require(ref["inp_sha256"]==sha256(deck).hexdigest(), "Material sets changed")
    labels={k:"P"+k.upper() for k in panels}
    sets="".join(f"*ELSET,ELSET={labels[k]},GENERATE\n{a},{b},1\n" for k,(a,b,_) in panels.items())
    prints="".join(f"*EL PRINT,ELSET={label},TOTALS=ONLY\nELSE\n" for label in labels.values())
    require(sum(b-a+1 for a,b,_ in panels.values())==len(elems), "Panel range mismatch")
    extra=deck.decode().replace("*STEP\n",sets+"*STEP\n").replace("*END STEP",prints+"*END STEP").encode()
    return key,extra,points,labels,bc,ref


def energies(raw, replay, pitch, lock, lid, divider):
    key,extra,points,labels,bc,ref = deck(pitch,lock,lid,divider)
    path=raw/key
    if not replay:
        path.mkdir(parents=True)
        (path/"model.inp").write_bytes(extra)
        cell.base.run(path)
    require((path/"model.inp").read_bytes()==extra, "Output deck changed")
    log=(path/"log.txt").read_text()
    require(all(x in log for x in ("CalculiX Version 2.21","Job finished","Using up to 1 cpu"))
            and not re.search(r"\*(ERROR|WARNING)",log), "Invalid solver log")
    dat=(path/"model.dat").read_text()
    initial=dat.split("total internal energy for set P")[0]
    check=cell.base.parse(initial,len(points),bc,.001,lock)
    require(abs(check["equivalent_N_m2"]/ref["equivalent_N_m2"]-1)<1e-6, "Torque mismatch")
    def parse(s):
        entries=s.split()
        return entries[0],float(entries[-1])
    by_label=dict(parse(s) for s in dat.split("total internal energy for set ")[1:])
    require(set(by_label)==set(labels.values())|{"ALLE"} and len(by_label)==dat.count("total internal energy for set "),
            "Incomplete or duplicate outputs")
    e={k:by_label[v] for k,v in labels.items()}
    total=by_label["ALLE"]
    err=abs(math.fsum(e.values())/total-1)
    require(err<1e-5 and all(math.isfinite(x) and x>=0 for x in e.values())
            and abs(total/ref["ELSE_N_mm"]-1)<1e-6, "Energy balance failed")
    groups = partition(e)
    pct={g:round(100*energy/total,6) for g,energy in groups.items()}
    require(set(pct)=={"sills","floor","tunnel","bulkheads"}, "Missing group")
    return key,dict(source_deck=ref["inp_sha256"],inp_sha256=cell.sha(path/"model.inp"),dat_sha256=cell.sha(path/"model.dat"),
                    k_N_m2=check["equivalent_N_m2"],by_panel_N_mm=e,total_N_mm=total,check_error=err,shares_pct=pct)


def cases():
    for p in (30,38):
        for locked in (False,True):
            for div in (None,1):
                yield p,locked,1,div
        for lid,div in ((.01,None),(.01,1),(1,.01),(.01,.01)):
            yield p,False,lid,div


def study(raw,replay):
    if not replay:
        raw.mkdir(parents=True)
    runs = dict(energies(raw,replay,*args) for args in cases())
    require(len(runs)==16, "Missing output")
    for k,r in runs.items():
        if "_30_" in k:
            coarse=runs[k.replace("_30_","_38_")]
            r["max_change_38_to_30_pp"]=max(abs(r["shares_pct"][z]-coarse["shares_pct"][z])
                                            for z in r["shares_pct"])
    return dict(scope="Comparative shell strain energy only, no component torque or strength inference",
                image=cell.base.IMAGE,script_sha256=cell.sha(Path(__file__)),runs=runs)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path",type=Path)
    cli.add_argument("--replay",action="store_true")
    args = cli.parse_args()
    print(json.dumps(study(args.path,args.replay),indent=2,allow_nan=False))
