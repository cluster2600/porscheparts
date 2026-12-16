"""Generate an offline transfer plot from the fixed 38 mm comparison set."""
import json
from pathlib import Path

runs = json.loads(Path(__file__).with_name("result.json").read_text())["runs"]
print("""<svg xmlns="http://www.w3.org/2000/svg" width="1320" height="558" viewBox="0 0 1320 558">
<title>Rotation at the top of the tunnel with and without bulkheads</title>
<rect width="1320" height="558" fill="#f4f7f9"/>
<g font-family="Helvetica, Arial, sans-serif" fill="#152c37">
<text x="42" y="39" font-size="16" letter-spacing="1.4" font-weight="bold" fill="#00746c">964 F3  /  CARRERA 2     •     LOWER CELL</text>
<text x="42" y="87" font-size="34" font-weight="bold">How much twist reaches the tunnel?</text>
<text x="42" y="121" font-size="20">The sill ends impose the same rotation in both cases. The walls change how the floor loads the tunnel.</text>
<text x="42" y="176" font-size="17" font-weight="bold">Crown rotation as a share of the imposed twist</text>
<g font-size="16" fill="#445f6f">""")
stations = [449,860,1100,1818]
xs = [111+700*(x-449)/1369 for x in stations]
for x,mm in zip(xs,stations):
    print(f'<text x="{x}" y="486" text-anchor="middle">{mm:,}</text>')
for v in range(0,101,25):
    y = 454 - v*2.48
    print(f'<path d="M111 {y} h700" stroke="#cbd7dd"/><text x="92" y="{y+6}" text-anchor="end">{v}%</text>')
print(f'<rect x="{xs[1]}" y="206" width="{xs[2]-xs[1]}" height="248" fill="#163344" opacity=".055"/>')
print('<text x="382" y="523">Station X (mm)</text><text x="382" y="230" text-anchor="middle">Opening</text></g>')
for wall,colour,label,y in (("ported","#00776c","With ported walls",225),("none","#be5221","Without walls",365)):
    values = runs[f"{wall}_opening_0_38_free"]["crown_chord"]
    pts = list(zip(xs,[454-v*248 for v in values]))
    xy = " ".join(f"{x},{z}" for x,z in pts)
    print(f'<polyline points="{xy}" fill="none" stroke="{colour}" stroke-width="4"/>')
    for x,z in pts:
        print(f'<circle cx="{x}" cy="{z}" r="6" fill="{colour}"/>')
    print(f'<g transform="translate(886 {y})"><text font-size="21" font-weight="bold">{label}</text>')
    print(f'<text y="53" font-size="44" font-weight="bold" fill="{colour}">{100*(values[-1]-values[0]):.1f}%</text>')
    print('<text y="82" font-size="17" fill="#445f6f">End-to-end change at the crown</text></g>')
print('<text x="886" y="506" fill="#445f6f" font-size="16">38 mm mesh · Free axial motion</text><text x="886" y="530" fill="#445f6f" font-size="16">No divider · Synthetic shell model</text></g></svg>')
