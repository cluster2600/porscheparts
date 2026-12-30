"""Embed only local GPU outputs and the reviewed register. No requests at runtime."""
from pathlib import Path
import csv, json
from html import escape

def convert(path, start):
    with open(path, newline='') as f:
        rd=csv.reader(f)
        next(rd)
        return [[round(float(v or 0),8) for v in row[start:]] for row in rd]

def engine_rows():
    root=Path("../job/twins")
    parts=json.loads((root/"m64-engine-system/bom/m64-bom-v1.json").read_text())["parts"]
    zones=json.loads((root/"omniverse-engine-assembly/assembly-engine-v1.json").read_text())["zones"]
    paths={p["bom_id_local"]:[] for p in parts}
    for z in zones:
        for item in z["items"]:
            for key in item["bom_lines"]:
                paths[key].append(z["prim"]+"/"+item["prim"])
    assert len(paths)==len(parts)==57 and [k for k,v in paths.items() if not v]==["M64B-CY-001"]
    assert sum(p["evidence"]["interfaces"]=="missing" for p in parts)==40
    for p in parts:
        key=p["bom_id_local"]
        status=[p["evidence"][k] for k in ("identity","dims","interfaces","loads")]
        cells=[key,p["name"],p["part_number"] or "—",*status,", ".join(paths[key]) or "No separate marker"]
        yield "<tr>"+"".join("<td>"+escape(s.replace("measured_source","manual"))+"</td>" for s in cells)+"</tr>"

data=dict(rows=convert("drive.csv",0),cases=convert("scenarios.csv",9),
          inputs=json.loads(Path("inputs.json").read_text()),systems=json.loads(Path("systems.json").read_text()),
          frame=Path("frame.html").read_text())
assert len(data["rows"])==445 and len(data["cases"])==6561 and len(data["systems"])==20
assert all(len(row)==20 for row in data["cases"])
assert abs(data["cases"][3280][0]-data["rows"][-1][3])<1e-7
src=Path("replay.template.html").read_text()
assert src.count("=DATA;")==src.count("<!--ENGINE-->")==1
src=src.replace("<!--ENGINE-->","".join(engine_rows()))
obj=json.dumps(data,separators=(',',':'),allow_nan=False,ensure_ascii=False).replace('<',r'\u003c')
Path("993-Turbo.html").write_text(src.replace("=DATA;","="+obj+";"))
