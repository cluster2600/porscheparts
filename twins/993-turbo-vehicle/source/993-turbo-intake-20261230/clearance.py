"""Axial gap between the proxy valve faces and an axisymmetric crown. Display check only."""
import csv
import json
import numpy as np

import engine
import scene
import systems

def screen():
    # At a fixed valve-face chord the dome is highest at x=0, since height drops with radius.
    # The flat front face is the critical surface. The 4 mm thickness extends away from it.
    angles=np.arange(721)
    pin=np.array([engine.motion(t)[0] for t in angles])
    columns={'deg_from_firing':angles}
    lifts=np.loadtxt('lift.csv',delimiter=',',skiprows=1,usecols=(2,3)).T
    summary={}
    for (kind,(dia,_,alpha)),h in zip(systems.valves.items(),lifts,strict=True):
        a=np.radians(abs(alpha))
        chord=np.linspace(-dia/2,dia/2,1001)
        y=systems.seat_y-h[:,None]*np.cos(a)-chord*np.sin(a)
        z=23.5-h[:,None]*np.sin(a)+chord*np.cos(a)
        assert np.max(abs(z))<scene.dome[-1][0]
        crown=np.interp(abs(z),*np.array(scene.dome).T)
        gap=(y-pin[:,None]-crown).min(axis=1)
        old=gap-(systems.seat_y-206)
        assert min(old)<0<min(gap)
        columns[kind+'_at_206_mm']=old.round(6)
        columns[kind+'_at_210_mm']=gap.round(6)
        summary[kind]=dict(before_mm=round(float(old.min()),4),after_mm=round(float(gap.min()),4),
                           critical_deg=int(gap.argmin()),measured_mm=None)
    with open('crown_screen.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(columns);w.writerows(zip(*columns.values()))
    return summary

if __name__=='__main__':print(json.dumps(screen()))
