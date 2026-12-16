"""Compare ideal YZ profiles at one scale, using calculated GJ ranges."""
import json
from pathlib import Path

data = json.loads(Path("result.json").read_bytes())["cases"]
print("""<svg width="1652" height="548" viewBox="0 0 1652 548" xmlns="http://www.w3.org/2000/svg">
<title>Ideal sections through the 964 C2 tunnel, X = 980 mm</title>
<rect width="1652" height="548" fill="#f5f8fa"/>
<g font-family="Helvetica, Arial, sans-serif" fill="#152a3c">
<text x="36" y="44" fill="#00776c" font-size="15" font-weight="bold" letter-spacing="1">964   /   F3      •      CARRERA 2      /      X = 980 mm</text>
<text x="36" y="86" font-size="31" font-weight="bold">What carries shear beside the shifter?</text>
<text x="36" y="115" font-size="17">All profiles share the same scale. Orange marks the C2 tower and rod reservations. Dark lines show ideal 3 mm walls.</text>""")
for n,(k,label,sub) in enumerate([("bare","Bare U","Lid removed"),("strips","Aperture","Two attached 32 mm lips"),("cells","Side boxes","Two sealed 26 mm webs"),("lower_box","Lower box","C2 only · Tool conflict"),("closed","Closed reference","Clashes with the tower")]):
    h=data[k]["height_mm"]
    print(f'<g transform="translate({38+322*n},0)"><text y="165" font-weight="bold" font-size="21">{label}</text>')
    print(f'<text y="189" fill="#435d70" font-size="16">{sub}</text>')
    print('<g transform="translate(0,450) scale(.76,-.76)">')
    print('<rect x="40" y="143" width="250" height="180" fill="#ffe1c3" stroke="#d97614" stroke-width="1.5"/>')
    print(f'<path d="M1.5 {h} V1.5 H328.5 V{h}" fill="none" stroke="#152a3c" stroke-width="3"/>')
    print('<circle cx="165" cy="138" r="21" fill="#ffb361" stroke="#d97614" stroke-width="1.5"/>')
    if k=="lower_box":
        print('<rect y="97" width="330" height="3" fill="#00776c"/>')
    if k=="closed":
        print('<rect y="264" width="330" height="3" fill="#152a3c"/>')
    if k=="strips":
        print('<path d="M0 265.5 h32 M298 265.5 h32" stroke="#152a3c" stroke-width="3"/>')
    if k=="cells":
        print('<path d="M0 247.5 h24.5 V3 M330 247.5 h-24.5 V3" fill="none" stroke="#00776c" stroke-width="3"/>')
    print('</g>')
    lo,hi=data[k]["GJ_N_m2"]
    text=f"{lo:,.1f}–{hi:,.1f}" if hi<500 else f"{lo:,.0f}–{hi:,.0f}"
    print(f'<text y="480" font-size="18" font-weight="bold">{text} N·m²</text></g>')
print('<text x="36" y="525" fill="#435d70" font-size="16">Free warping of uniform profiles only. The short opening, adjoining panels, joints and vehicle stiffness remain unresolved.</text></g></svg>')
