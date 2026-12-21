"""Section the PicoGK apertures and screen two independent inlet circuits at fixed flow."""
import json
from math import asin, pi, sqrt
from pathlib import Path
import sys

import numpy as np
import trimesh

from install import COOL, HERE, read, sha


def section(path, source, axis, centre, count):
    assert sha(path)==source["sha256"]
    mesh=trimesh.load_mesh(path)
    assert mesh.is_volume and len(mesh.faces)==source["triangles"]
    normal=np.eye(3)[axis]
    areas=[]
    for offset in (-3.7,-1.5,.07,1.5,3.7):
        rings=mesh.section(normal,normal*(centre+offset)).discrete
        assert len(rings)==count+1
        total=[]
        for loop in rings:
            assert np.allclose(loop[0],loop[-1])
            x,y=np.delete(loop,axis,axis=1).T
            total.append(abs(x@np.roll(y,1)-y@np.roll(x,1))/2)
        areas.append(sum(sorted(total)[:-1]))
    # Voxel rounding opens the lip. Check the parallel throat separately.
    assert np.ptp(areas[1:-1])/min(areas)<.001
    assert min(areas[0],areas[-1])>=.999*min(areas[1:-1])
    return np.array(areas)


def screen(name, measured, analytical, density, mass, pressure):
    assert abs(min(measured)/analytical-1)<.005 and min(density,mass,pressure)>0
    area=min(measured)*1e-6
    q=mass/density
    speed=q/area
    head=.5*density*speed**2
    return dict(circuit=name,section_area_m2=area,analytic_area_m2=analytical*1e-6,
                samples_mm2=measured.round(3).tolist(),rho_kg_m3=density,mass_kg_s=mass,q_m3_s=q,speed_m_s=speed,dynamic_pa=head,
                existing_path_allowance_pa=pressure,k_limit=pressure/head,
                max_inlet_only_q_m3_s_at_k1=area*sqrt(2*pressure/density),
                min_area_m2_at_k1=q*sqrt(density/(2*pressure)),
                example_remaining_pa={str(k):pressure-k*head for k in (0,1,2)})


def run(folder):
    ref=read(HERE/"results.json")
    src=ref["prototypes"]
    assert sha(HERE/"Program.cs")==ref["source_sha256"] and not ref["fit_verified"]
    side=section(folder/"Sidewall.stl",src["Sidewall"],0,556,1)
    lid=section(folder/"Grille.stl",src["Grille"],2,520,42)
    # Four rounded corners per panel trim only the last 14 mm of the end slots.
    corner=24*14-.5*(14*sqrt(24**2-14**2)+24**2*asin(14/24))
    path=HERE.parent/"thermal/results.json"
    thermal=read(path)
    assert thermal["installed_verified"] is False
    track,=[c for c in thermal["layouts"]["split"]["steady"] if c["duty"]=="track" and c["ambient_c"]==45]
    assert track["engine_rpm"]==track["fan_rpm"]==6500 and track["road_kmh"]==250
    air=read(COOL.parent/"requirements.json")["assumed"]
    rho=air["ambient_pressure_pa"]/(air["gas_constant_j_kg_k"]*(273.15+track["ambient_c"]))
    fresh=track["fan_kg_s"]-track["recirculated_kg_s"]-track["charge_cooler_entrained_kg_s"]
    cooler=track["charge_cooler"]
    budget=cooler["fan_total_pressure_pa"]-cooler["core_pressure_loss_pa"]
    return dict(geometry_sha256=sha(HERE/'results.json'),air_sha256=sha(COOL.parent/'requirements.json'),
                status="fixed_flow_examples_only",thermal_sha256=sha(path),airflow_verified=False,
                side=screen("engine_fresh_only",2*side,2*(332*136-(4-pi)*22**2),rho,fresh,track["bay_pa"]),
                lid=screen("cooler",lid,2*(21*400*20-4*corner),rho,cooler["cooling_flow_kg_s"],budget))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2,allow_nan=False))
