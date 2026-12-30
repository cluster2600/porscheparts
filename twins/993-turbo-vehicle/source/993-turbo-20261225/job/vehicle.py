"""Build a documentary reference frame. No physical surfaces or mounted parts."""
import json
from pathlib import Path

data = json.loads(Path("profile.json").read_text(encoding="utf-8"))
d = data["envelope_mm"]
nose = d["front_overhang"]
rear = -d["wheelbase"]
tail = rear - d["rear_overhang"]
half = d["width"] / 2
height = d["height"]
if nose - tail != d["length"] or any(v is not None for v in data["unknowns"].values()):
    raise ValueError("Check the longitudinal chain and unregistered quantities")

def lines(name, segments, color, width):
    points = [p for segment in segments for p in segment]
    return f'''    def BasisCurves "{name}"
    {{
        uniform token type = "linear"
        uniform token wrap = "nonperiodic"
        int[] curveVertexCounts = {[2] * len(segments)}
        point3f[] points = {points}
        float[] widths = [{width}] (interpolation = "constant")
        color3f[] primvars:displayColor = [{color}] (interpolation = "constant")
    }}
'''

stage = f'''#usda 1.0
(
    defaultPrim = "TurboReference"
    metersPerUnit = 0.001
    upAxis = "Z"
)
def Xform "TurboReference"
{{
    custom string vehicle:profile = "{data['id']}"
    custom string vehicle:frame = "{data['axes']}"
    custom string vehicle:scope = "Published spans only. Line widths are graphical. No shell, hub heights, engine pose or fit."
    custom string vehicle:sources = "Porsche WKD 993 030 96 pp129,132 and ASTRA 1PF316"
    custom bool vehicle:fitmentClaim = false
'''
edges = [((tail,y,z), (nose,y,z)) for y in (-half,half) for z in (0,height)]
edges += [((x,-half,z), (x,half,z)) for x in (tail,nose) for z in (0,height)]
edges += [((x,y,0), (x,y,height)) for x in (tail,nose) for y in (-half,half)]
stage += lines("PublishedExtents", edges, (0.12,0.34,0.55), 8)
stage += lines("Centreline", [((tail,0,0), (nose,0,0))], (0.4,0.52,0.6), 5)
for axle, x in (("front", 0), ("rear", rear)):
    a = data["summer"][axle]
    w = data["winter_crosscheck_only"][axle]
    if a["track_mm"] + 2*a["ET_mm"] != w["track_mm"] + 2*w["ET_mm"]:
        raise ValueError(f"{axle} track and offset disagree across wheel packages")
    y = a["track_mm"] / 2
    marks = [((x,-y,0),(x,y,0)), ((x-75,y,0),(x+75,y,0)), ((x-75,-y,0),(x+75,-y,0))]
    stage += lines(axle.title()+"TrackProjection", marks, (0.98,0.28,0.07), 14)
Path("993-turbo.usda").write_text(stage + "}\n", encoding="utf-8")
