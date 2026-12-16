"""Parametric F3 component envelopes. No donor-coordinate transform or hard points."""
import argparse
import json
from pathlib import Path

from build123d import Compound, Face, Plane, Solid, Wire, export_step

from interfaces import audit

HERE = Path(__file__).resolve().parent


def box(x0, x1, y0, y1, z0, z1):
    return Solid.make_box(x1-x0, y1-y0, z1-z0, Plane((x0, y0, z0)))


def tube(x0, x1, y, z, radius):
    return Solid.make_cylinder(radius, x1-x0, Plane((x0, y, z), z_dir=(1, 0, 0)))


def section(points, y, width, radius, fixed=()):
    """Round the selected XZ corners, then extrude in the transverse direction."""
    wire = Wire.make_polygon([(x, y, z) for x, z in points])
    corners = [v for v in wire.vertices() if (v.X, v.Z) not in fixed]
    return Solid.extrude(Face(wire.fillet_2d(radius, corners)), (0, width, 0))


def assembly(parts, title, path):
    for name, body in parts.items():
        if len(body.solids()) != 1 or not body.is_valid or body.volume <= 0:
            raise ValueError(f"Invalid study envelope {name}")
        body.label = name
    compound = Compound(children=list(parts.values()), label=title)
    if not export_step(compound, path, write_pcurves=False, timestamp="2026-12-16T00:00:00"):
        raise ValueError(f"STEP export failed for {title}")


def build(out):
    if audit()["functional_geometry_admitted"]:
        raise ValueError("Review new interface evidence first")
    p = json.loads((HERE / "parameters.json").read_text())
    if p["donor_registration"] is not None or p["manufacturing_release"]:
        raise ValueError("Provisional packaging only")
    out.mkdir(exist_ok=False, parents=True)
    x0, x1, bottom = p["floor_start"], p["floor_end"], p["floor_bottom"]
    a, b, h = 449, 1818, p["floor_half_width"]
    floor = bottom + p["floor_depth"]
    top = floor + p["tunnel_height"]
    web = top - p["cover_depth"]
    t = p["tunnel_width"]/2
    inner = t - p["tunnel_web"]
    outer = h + p["sill_width"]
    low = bottom + p["sill_height"]
    z, ys = p["service_centre_z"], p["service_centres_y"]
    ports = [tube(400, 1900, y, z, p["duct_port_radius"]) for y in ys]
    services = {name: tube(540, 1860, y, z, 14)
                for name, y in zip(("BrakeFuel", "Wiring", "Park_L", "Park_R"), ys, strict=True)}
    assembly(services, "ServiceReservations", out / "services.step")
    # Preserve the independently recorded September clearance fixtures, including
    # the nested tube and shaft envelopes. Neither is a manufactured component.
    assembly({"Rod": tube(710, 2010, 0, 335, 21), "Tower": box(870,1090,-125,125,340,520)},
             "C2", out / "drive_c2.step")
    assembly({"Tube": tube(-170,1980,0,310,75), "Shaft": tube(-170,1980,0,310,52.5),
              "Guide": tube(-40,1850,92,392,16), "Diff": box(-285,45,-215,215,165,405),
              "Axle": Solid.make_cylinder(45,1510,Plane((0,-755,310),z_dir=(0,1,0)))},
             "C4", out / "drive_c4.step")

    # The removable lid is installed after the core is lifted. Platen and cheek
    # blocks are access gauges with flat contact faces, not a production mould.
    assembly({"Mandrel": box(a+5,b-5,-inner+3,inner-3,floor+3,web-3),
              "Platen": box(x0,x1,-h,h,bottom-70,bottom),
              "Cheek_L": box(620,1550,outer,outer+55,bottom+10,low-10),
              "Cheek_R": box(620,1550,-outer-55,-outer,bottom+10,low-10)},
             "TrialTools", out / "tools.step")
    # Sill ends rise to the pillar feet. The floor is a single exact slab.
    sill = [(350,bottom),(1910,bottom),(1910,760),(1740,760),
            (1580,low),(560,low),(500,735),(350,735)]
    roof = [(392,735),(866,1215),(981,1266),(1408,1272),(1557,1232),
            (1898,760),(1826,760),(1519,1185),(1400,1219),(988,1213),
            (900,1174),(463,735)]
    cell = {"Floor": box(x0,x1,-h,h,bottom,floor),
            "Header_F": box(969,1016,-644,644,1219,1256),
            "Header_R": box(1365,1412,-644,644,1224,1262)}
    for s, suffix in ((1,"_L"),(-1,"_R")):
        def span(lo, hi):
            return sorted((s*lo,s*hi))

        cell["Sill"+suffix] = section(sill,s*h,s*(outer-h),54,
                                      [sill[i] for i in (0,1,2,7)])
        cell["Roof"+suffix] = section(roof,s*644,s*48,118, [roof[i] for i in (0,5,6,11)])
        cell["Side"+suffix] = box(a,b,*span(inner,t),floor,web)
        # All service passages remain within the lower panels. Each channel
        # has a continuous bore independent of the rotating package.
        def panel(points, radius):
            panel = section(points, s*t, s*(h-t), radius, [points[0],points[1]])
            return panel.cut(*[c for c, y in zip(ports,ys) if y*s > 0])

        cell["Foot"+suffix] = panel([(a,floor),(746,floor),(716,304),(a,411)],28)
        for i, x in enumerate((880,1320),1):
            cell[f"Support{i}"+suffix] = panel(
                [(x-55,floor),(x+55,floor),(x+36,308),(x-36,308)],16)
        cell["Ramp"+suffix] = panel([(1440,floor),(b,floor),(b,643),
                                     (1716,643),(1510,313),(1440,294)],24)
    for drive in ("C2","C4"):
        cover = box(a,b,-t,t,web,top)
        front = box(411,a,-h,h,floor,735)
        rear = box(b,1862,-h,h,floor,760).cut(*ports)
        if drive == "C2":
            u,v = (d/2 for d in p["tower_opening"])
            opening = box(980-u,980+u,-v,v,web-1,top+1)
            opening = opening.fillet(12,[e for e in opening.edges() if e.bounding_box().size.Z > 0])
            cover = cover.cut(opening)
            rear = rear.cut(tube(1800,1900,0,335,36))
        else:
            bores = [tube(400,1900,0,310,p["c4_port_radius"]),
                     tube(400,1900,92,392,p["guide_port_radius"])]
            front, rear = front.cut(*bores), rear.cut(*bores)
        cell.update(Front=front, Rear=rear, Cover=cover)
        assembly(cell, "Assumed"+drive, out / ("cell.step" if drive=="C2" else "c4.step"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    build(parser.parse_args().dir)
