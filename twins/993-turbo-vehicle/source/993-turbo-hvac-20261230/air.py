"""Test full-face volumes next to the projected coils. No external duct is assumed."""
from routes import *
def test():
    obs=objects()
    obs.update(stress(obs))
    del obs['Loom/LeftLamps']
    path=guide()[1]
    old=path.copy()
    old[5:7,0]=[490,515]
    rows=[]
    extra=[]
    for mode,key in [('GTS','QuadPass'),('Split','Cierzo360')]:
        parts=revised()[mode]
        coil=np.array(parts[key],float)
        for depth,side,inset in product([25,50],['nose','aft'],[0,25]):
            b=coil.copy()
            b[0]+=b[3] if side=='nose' else -depth
            b[3]=depth
            b[1:3]+=inset
            b[4:]-=2*inset
            distances=assess(b,obs)
            distances.update({k:boxgap(b,np.array(q,float)) for k,q in parts.items() if k!=key})
            new=closest(path,{'lamp':box(b)})['lamp']
            distances['LampGuide']=new
            hits=[k for k,gap in distances.items() if gap<.001]
            nearest=min(distances,key=distances.get)
            rows.append(dict(system=mode,side=side,trial_depth_mm=depth,inset_mm=inset,closest=nearest,
                         minimum_mm=round(distances[nearest],3),contacts='|'.join(hits),
                         gap_72_mm=round(distances['72'],3),gap_92_mm=round(distances['92'],3),
                         previous_wire_mm=round(closest(old,{'lamp':box(b)})['lamp'],3),
                         new_wire_mm=round(new,3),**stack(b),verified_mm=None))
            extra.append(dict(system=mode,part=f'{side}{depth}_inset{inset}',**dict(zip(('x','y','z','dx','dy','dz'),b))))
    csvout('air_space.csv',rows)
    csvout('air_boxes.csv',extra)
    # Reference energy balance through the external coil, ignoring heat leaks and fan heat.
    r=[]
    for name,heat in [('GTS_cool',1120*(2.4+1)),('GTS_heat',1120*(2.4-1)),
                      ('E_Duo_cool',3000+2560),('Split_cool',3000+1430)]:
        for delta in (10,15,20):
            flow=heat/(1.2*1005*delta)
            r.append(dict(case=name,thermal_W=round(heat),air_delta_K=delta,ideal_air_m3_h=round(flow*3600,1),
                         GTS_face_m_s=round(flow/(.36*.275),2) if name.startswith('GTS') else None,
                         inset_speed_m_s=round(flow/(.32*.225),2) if name.startswith('GTS') else None,actual_flow_m3_h=None))
    csvout('external_air.csv',r)
if __name__=='__main__':test()
