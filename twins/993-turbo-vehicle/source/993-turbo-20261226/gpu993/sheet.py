"""Regenerate locally with uv run --offline --no-project --with reportlab python sheet.py"""
import csv
import hashlib
import json
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

base = Path(__file__).resolve().parent
def read(name):
    return (base / name).read_text(encoding="utf8")

v, cfg, usd = (json.loads(read(name)) for name in ("verified.json", "inputs.json", "usd-check.json"))
rows = list(csv.DictReader(read("scenarios.csv").splitlines()))
r = rows[cfg["nominal_index"]]
samples = list(csv.DictReader(read("drive.csv").splitlines()))
gpu = v["cuda"]
t, d, _ = v["nominal"][0]
assert len(rows) == v["scenario_count"] == 6561 and gpu["experiments"] == 7*len(rows)
assert gpu["levels"] == [2,8,32] and "RTX 4080" in gpu["device"]
assert "PASS GPU return and cleanup" in read("receipt.txt")
assert hashlib.sha256((base/"drive.csv").read_bytes()).hexdigest() == usd["sha256"]["drive.csv"]
assert len(samples) == usd["samples"] == v["drive_samples"] and not usd["composition_errors"]
assert float(r["drive_s"]) == t == usd["duration_s"] and d == usd["distance_m"]
assert [float(r[f"gear{i}_window_s"]) for i in range(1,7)] == [x[2] for x in v["nominal"][1:]]
assert [min(float(x["drive_s"]) for x in rows),max(float(x["drive_s"]) for x in rows)] == [v[k][0][0] for k in ("minimum","maximum")]
names = ["Mass", "Rolling circumference", "Drivetrain efficiency", "Drag area", "Rolling resistance", "Rotating inertia", "Tyre grip", "Torque curve"]
ranges = ["1,575–1,840 kg","1.92–1.96 m","80–90%","0.60–0.72 m²","0.010–0.018","3–9%","0.8–1.0","3 profiles"]
sensitivity = []
for field,name,span in zip(cfg["grid"],names,ranges):
    times = [float(x["drive_s"]) for x in rows if all(x[k] == r[k] for k in cfg["grid"] if k != field)]
    assert len(times) == 3
    sensitivity.append((max(times)-min(times),name,span,min(times),max(times)))
sensitivity.sort(reverse=True)
assert sensitivity[0][1]=="Drivetrain efficiency"
assert cfg["shift_rpm"]==6250 and cfg["shift_s"]==.25 and float(r["mass_kg"])==1670
assert [cfg["windows_kmh"][i] for i in range(2,6)] == [[105,122],[145,158],[188,197],[235,255]]

for alias,name in (("R","Arial"),("B","Arial Bold"),("D","DIN Alternate Bold")):
    fm.registerFont(TTFont(alias, f"/System/Library/Fonts/Supplemental/{name}.ttf"))
c = canvas.Canvas(str(base/"results.pdf"),pagesize=A4,invariant=1)
c.setTitle("993 Turbo  /  Six-speed acceleration study")
c.setAuthor("Porscheparts • Private engineering study")
W,H=A4
ink,teal,rust,grey,paper,rule,light = map(HexColor,(
    "#102532","#006E69","#A84B22","#445C65","#FAF9F5","#CBD6D5","#E6F1EF"))
def txt(x,y,s,sz=10,font="R",col=ink,align=0):
    width=fm.stringWidth(s,font,sz)
    x-=align*width
    assert x>=24 and x+width<=W-24 and 18<y<H-14, s
    c.setFillColor(col)
    c.setFont(font,sz)
    c.drawString(x,H-y,s)
def para(x,y,s,w,stop,sz=10.2,leading=14,col=grey):
    for line in simpleSplit(s,"R",sz,w):
        assert y<=stop,(s,y)
        txt(x,y,line,sz,"R",col)
        y+=leading
def rect(x,y,w,h,col):
    c.setFillColor(col)
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def line(x,y,x2,y2,col=rule,lw=.6):
    c.setStrokeColor(col)
    c.setLineWidth(lw)
    c.line(x,H-y,x2,H-y2)
def dot(x,y,col,radius=2.1):
    c.setFillColor(col)
    c.circle(x,H-y,radius,stroke=0,fill=1)
def page(n,heading,section):
    rect(0,0,W,H,paper)
    rect(38,30,18,5,rust)
    txt(65,36,"993 TURBO    /    "+section,9,"B",teal)
    txt(557,36,"PRIVATE     •     25 DEC 2026",8.5,"B",grey,1)
    txt(38,82,heading,32,"D")
    line(38,792,557,792)
    txt(38,811,"993T-CH-1PF316-18     /     M64/60     /     G64.51     /     REFERENCE MODEL",8.3,"B",grey)
    txt(557,811,f"0{n}   /   02",9,"B",rust,1)

page(1,"Acceleration through six gears","LONGITUDINAL SIMULATION")
para(38,106,"The reference car starts in first at 4,500 rpm. Five upshifts take it from 39.8 to 255 km/h on level ground. The endpoint is a simulation cutoff. The run excludes a standing start.",519,130,11,15)
rect(38,143,519,77,ink)
for x,value,label in [(53,f"{t:.2f} s","NOMINAL TIME"),(202,f"{d:,.0f} m","DISTANCE"),(332,f'{v["minimum"][0][0]:.2f}–{v["maximum"][0][0]:.2f} s',"ALL SCENARIOS  /  RANGE")]:
    txt(x,181,value,26,"D",paper)
    txt(x,203,label,8.4,"B",light)
txt(38,253,"Through the five upshifts",18,"D")
txt(557,253,f'CASE {r["id"]}    /    {len(samples)} SAMPLES',8.4,"B",grey,1)
X=lambda s: 78 + 468*float(s["time_s"])/30
V=lambda s: 466 - 155*float(s["speed_kmh"])/270
N=lambda s: 568 - 74*(float(s["rpm"])-3000)/3500
for i in range(1,7):
    seg=[s for s in samples if int(s["gear"])==i]
    a,b=X(seg[0]),X(seg[-1])
    if i>1:
        rect(prev,296,a-prev,272,HexColor("#F0E2D8"))
    prev=b
    txt((a+b)/2,300,str(i),9,"B",ink,.5)
txt(38,300,"GEAR",8,"B",grey)
txt(38,279,"ROAD SPEED   /   km/h",8.5,"B",teal)
txt(38,486,"ENGINE   /   rpm",8.5,"B",rust)
for j in range(0,31,5):
    x=78+468*j/30
    line(x,308,x,466)
    line(x,494,x,568)
    txt(x,584,str(j),8.5,"R",grey,.5)
for y,val in [(466-155*n/270,str(n)) for n in range(0,251,50)]+[(568-74*(n-3000)/3500,f"{n:,}") for n in (3000,4500,6000)]:
    txt(68,y+3,val,8.5,"R",grey,1)
    line(78,y,546,y)
def path(data,Y,col,width,fill=False):
    p=c.beginPath()
    p.moveTo(X(data[0]),H-Y(data[0]))
    for s in data[1:]:
        p.lineTo(X(s),H-Y(s))
    if fill:
        p.lineTo(X(data[-1]),H-466)
        p.lineTo(X(data[0]),H-466)
        p.close()
    c.setStrokeColor(col)
    c.setFillColor(col)
    if fill: c.setFillAlpha(.095)
    c.setLineWidth(width)
    c.drawPath(p,stroke=int(not fill),fill=int(fill))
c.saveState()
path(samples,V,teal,0,True)
c.restoreState()
path(samples,V,teal,2.2)
for i in range(1,7):
    seg=[s for s in samples if int(s["gear"])==i]
    path(seg,N,rust,1.8)
    s=seg[-1]
    dot(X(s),V(s),teal,2.8)
    txt(X(s)-1,V(s)-8,f'{float(s["speed_kmh"]):.0f}',9,"B",teal,.5)
txt(310,603,"Elapsed time (s)",9,"B",grey,.5)
rect(38,617,7,9,HexColor("#E8C9B8"))
txt(52,625,"Each shaded shift lasts 0.25 s. The model leaves rpm blank while the clutch is open.",9.5,"R",grey)
line(38,644,557,644)
txt(38,670,"Why the curve flattens",15.5,"D")
txt(307,670,"Reference assumptions",15.5,"D")
end=samples[-1]
para(38,692,f'At 255 km/h, drag absorbs {float(end["drag_N"]):,.0f} N of the {float(end["tractive_N"]):,.0f} N driving force. Rolling resistance takes another {float(end["rolling_N"]):.0f} N. Acceleration falls from {float(samples[0]["accel_m_s2"]):.2f} to {float(end["accel_m_s2"]):.2f} m/s² between the endpoints.',246,764)
para(307,692,"The 1,670 kg case assumes half payload, 1.94 m rolling circumference, 85% drive efficiency, 0.66 m² drag area and shifts at 6,250 rpm. Grip caps wheel force. The torque curve uses the handbook peaks.",250,764)
txt(38,779,"Porsche WKD 993 030 96, pp. 124–125, 131, 133–134, 139    /    inputs.json    /    drive.csv",8.7,"R",grey)
c.showPage()

page(2,"What changes the result?","SENSITIVITY AND VERIFICATION")
span,name,_,low,high=sensitivity[0]
para(38,106,f"Drivetrain efficiency has the largest effect over the tested ranges. Increasing it from 80% to 90% cuts the rolling run from {high:.3f} to {low:.3f} s, a {span:.2f} s difference with all other inputs at nominal.",519,132,11,15)
txt(38,157,"One input at a time",17,"D")
txt(557,157,"TIME TO 255 km/h     /     SECONDS",8.4,"B",grey,1)
for x,label in [(38,"INPUT"),(179,"TESTED RANGE"),(296,"FASTER"),(469,"SLOWER"),(557,"SPAN")]:
    txt(x,181,label,8.1,"B",grey,1 if x>=469 else 0)
Y=lambda s:296+173*(s-26)/7
txt(Y(t),181,f"{t:.2f}",8.1,"B",ink,.5)
line(38,189,557,189)
line(Y(t),190,Y(t),367,grey,.7)
for j,(diff,name,span,low,high) in enumerate(sensitivity):
    y=204+j*22
    txt(38,y,name,9.8,"B" if j==0 else "R")
    txt(179,y,span,9.6,"R",grey)
    line(Y(low),y-3,Y(t),y-3,teal,3.6)
    line(Y(t),y-3,Y(high),y-3,rust,3.6)
    dot(Y(low),y-3,teal,1.9)
    dot(Y(high),y-3,rust,1.9)
    txt(557,y,f"{diff:.2f} s",9.8,"B",ink,1)
line(38,368,557,368)
para(38,384,"Each bar spans three settings with the other seven inputs fixed. The centre line marks the nominal run. The full grid combines all eight inputs. Its extremes have no statistical confidence level.",519,403,9.8,13)
txt(38,431,"Comparison with the Porsche acceleration graph",17,"D")
rect(38,443,519,22,ink)
for x,label in [(49,"GEAR"),(189,"SPEED  /  km/h"),(292,"MODEL  /  s"),(434,"GRAPH  /  s"),(545,"DIFFERENCE  /  s")]:
    txt(x,458,label,8.3,"B",paper,0 if x==49 else 1)
for i,(reading,margin) in enumerate(((1.5,.4),(1.4,.4),(1.5,.4),(6.6,.8)),3):
    a,b=cfg["windows_kmh"][i-1]
    predicted=v["nominal"][i][2]
    y=481+(i-3)*21
    txt(49,y,str(i),10.5,"B")
    for x,s in [(189,f"{a}–{b}"),(292,f"{predicted:.2f}"),(434,f"{reading:.1f} ± {margin:.1f}"),(545,f"{predicted-reading:+.2f}")]:
        txt(x,y,s,10,"B" if x==292 else "R",teal if x==292 else ink,1)
    line(38,y+6,557,y+6)
para(38,567,"Porsche WKD 993 030 96, PDF p. 136. The graph times are separate visual estimates. The ± values allow for line thickness. Differences are model minus graph. All four fall inside the reading allowances. These comparisons cannot establish accuracy on a particular car.",519,599,9.7,13)
txt(38,630,"Computation and checks",16.5,"D")
txt(310,630,"What to measure next",16.5,"D")
err=v["max_error_s_m_window_s"][-1]
para(38,650,f'Docker ran CUDA on the RTX 4080. Each of 6,561 scenarios had one six-gear run and six fixed-gear pulls at 2, 8 and 32 steps per 25 rpm bin. The finest pass took {gpu["cuda_event_ms"][-1]:.1f} ms on the GPU. Independent Mac quadrature with analytic coasting differed by at most {err[0]*1e6:.2f} µs and {err[1]*1e3:.3f} mm on that pass.',249,755,9.9,13.5)
para(310,650,"Identify one car and record its mass, rolling circumference, road load and drivetrain losses. Compare synchronised speed, rpm, gear, boost and wheel torque against runs held out from calibration. The model omits turbo lag, axle-specific slip and measured clutch dynamics. Physical calibration remains open.",247,755,9.9,13.5)
txt(38,779,"Evidence     /     receipt.txt     •     scenarios.csv     •     verified.json     •     usd-check.json",8.7,"R",grey)
c.showPage()
c.save()
