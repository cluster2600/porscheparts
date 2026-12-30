"""Conditional packaging model only. No backfill into the reference branch."""
import csv
import json
from math import dist, hypot, sqrt

import ezdxf
import numpy as np
import trimesh as tm
from pxr import Usd, UsdGeom
from scipy.optimize import least_squares

from references import OUT, check, write_csv


def donor_rear(v, side):
    """Fit the exposed rod, then intersect it approximately with two transverse axes."""
    x, y, z = v.T
    b = side*y
    corridor = (abs(x+2220+.08*b)<24) & (abs(z-445+.275*b)<24)
    keep = corridor & (((305<b)&(b<375)) | ((485<b)&(b<530)))
    held = corridor & (270<b) & (b<300)
    def error(p,u,t,h):
        a, c, m, n, r = p
        dx, dz = u-a-m*t, h-c-n*t
        return np.sqrt(dx**2+dz**2-(m*dx+n*dz)**2/(1+m*m+n*n))-r
    fit = least_squares(error, [-2220,445,-.08,-.275,15], args=(x[keep],b[keep],z[keep]),loss='soft_l1')
    residual = abs(error(fit.x,x[held],b[held],z[held]))
    assert len(residual)>250 and np.quantile(residual,.95)<2
    a, c, m, n, r = fit.x
    mad = np.median(abs(fit.fun))
    assert fit.success and keep.sum()>1000 and 14<r<17 and mad<1
    def section(b0, width, radius, tol):
        cx, cz = a+m*b0, c+n*b0
        sample = (abs(b-b0)<width) & (abs(np.hypot(x-cx,z-cz)-radius)<tol)
        xx, zz = x[sample], z[sample]
        circle = least_squares(lambda q: np.hypot(xx-q[0],zz-q[1])-q[2],
                               [cx,cz,radius],loss='cauchy',f_scale=2)
        i, k, rad = circle.x
        station = ((i-a)*m+(k-c)*n)/(m*m+n*n)
        miss = hypot(i-a-m*station,k-c-n*station)
        assert circle.success and len(xx)>500 and abs(rad-radius)<tol and miss<6
        return dict(points=len(xx),circle_xzr_mm=circle.x.tolist(),station_mm=station,miss_mm=miss)
    inner, outer = section(135,15,54,10), section(675,25,310,20)
    first, last = inner['station_mm'], outer['station_mm']
    length = (last-first)*sqrt(1+m*m+n*n)
    assert 450<length<620
    xc,zc,_ = outer['circle_xzr_mm']
    rho = np.hypot(x-xc,z-zc)
    annulus = b[(685<b)&(b<730)&(110<rho)&(rho<140)]
    assert len(annulus)>500
    return dict(side=side,vertices=int(keep.sum()),held_out_vertices=len(residual),
                held_out_median_p95_mm=np.percentile(residual,[50,95]).tolist(),rod_x0_z0_dx_db_dz_db_radius=fit.x.tolist(),
                hub_annulus_mm=float(np.median(annulus)),hub_inset_proxy_mm=np.median(annulus)-last,
                median_abs_residual_mm=mad,inner=inner,outer=outer,span_mm=length,
                longitudinal_step_mm=-m*(last-first))


def sample(v):
    # The two front windows are on the outboard bosses, away from the cover recesses.
    x, y, z = v.T
    windows = dict(front=[(-166,-382),(-161,388)], outer=[(-1737,-210),(-1737,230)],
                   CD=[(-1736,-132),(-1736,144)], EF=[(-1697,-132),(-1697,144)])
    rows = {}
    for name, pair in windows.items():
        means = []
        for u, w in pair:
            pts = v[(x-u)**2+(y-w)**2<18**2]
            cap = pts[pts[:,2]<=np.percentile(pts[:,2],5)+2]
            assert len(cap)>40
            means.append(cap.mean(axis=0))
        rows[name] = dict(patches_mm=np.array(means).tolist(),mean_mm=np.mean(means,axis=0).tolist(),
                          width_mm=means[1][1]-means[0][1])
    assert abs(rows['front']['width_mm']-770)<6
    assert abs(rows['outer']['width_mm']-436)<5
    for key in ('CD','EF'):
        assert abs(rows[key]['width_mm']-278)<1
    edges = []
    for side in (-1,1):
        window = ((-1650<x)&(x<-1530)&(34<side*y)&(side*y<50)&(297<z)&(z<330))
        assert window.sum()>200
        edges.append(float(np.percentile(x[window],98)))
    assert abs(edges[0]-edges[1])<5
    return dict(rows=rows,case_edge_x_mm=edges,rear=[donor_rear(v,s) for s in (-1,1)])


def mounts(d, scan):
    source = OUT.parents[1]/'twins/964-chassis/owner-frame-data-20261105/source-coordinates.csv'
    check(source,'5f89fbab6cca8b1759373b5bbcc51a61440a88509492ac3225182c43fda46ab8')
    with source.open() as f:
        mi = {(r['point'],r['state']):r for r in csv.DictReader(f) if r['family']=='Mi'}
    def height(key, state='bolt_head'):
        return float(mi[key,state]['height'])
    def seat(key):
        return height(key,'frame_surface_parts_removed')
    pr = {p['point']:p for p in d['pairs']}
    s = {k:p['drawing_s_mm'] for k,p in pr.items()}
    # Unprinted stations, 300 dpi plate picks on workshop III 37–38. See study notes.
    for key,px,lo,hi,u,w in [('P4',1127,'P3','P5',1016,1266.5),('P6',1285,'P3','P5',1016,1266.5),
                             ('P15',627.5,'P13','P14',380,799),('P16',1117,'P14','P17',799,1126.5)]:
        assert s[key] is None
        s[key] = s[lo]+(px-u)*(s[hi]-s[lo])/(w-u)
    f,h,cd,ef = (np.array(scan['rows'][key]['mean_mm']) for key in ('front','outer','CD','EF'))
    expected = float(mi['H','bolt_head']['x'])-float(mi['G','hole_center']['x'])-d['P12_aft_of_P19_mm']
    residual = {name:pt[0]-h[0]-expected for name,pt in [('CD',cd),('EF',ef)]}
    assert abs(residual['CD'])<5 and abs(residual['EF'])>30
    origins = [f[0]+s['P5'],cd[0]+s['P12'],ef[0]+s['P12']]
    x0 = np.mean(origins[:2])
    alt = np.mean(origins[::2])
    # Triples give nominal, lower and upper scenarios. Differences across frames are hypotheses.
    delta = {q['label']:np.array([q['abs_dz_mm'],q['abs_dz_min_mm'],q['abs_dz_max_mm']]) for q in d['offsets']}
    def less(base,offset):
        return base-offset[[0,2,1]]
    base = np.array([144,134,164])  # 4S illustration plus a standard-height alternative
    z = {}
    z['P5'] = base+np.array([seat('D')-height('D'),72,82])
    z['P6'] = base+seat('E')-height('D')+[0,-20,20]
    z['P12'] = base+height('H')-height('D')+cd[2]-h[2]+[seat('H')-height('H'),22,36]
    z['P22'] = z['P12']+delta['R']
    z['P19'] = less(z['P22'],delta['P'])
    z['P18'] = z['P19']+height('F','hole_center')-height('G','hole_center')
    z['P3'] = z['P18']+delta['N']
    z['P4'] = z['P3']+[455,425,485]
    z['P13'] = less(z['P22'],delta['T'])
    z['P14'] = z['P13']+delta['S']
    z['P15'] = z['P13']+[350,300,400]
    z['P16'] = z['P22']+[0,-50,50]
    z['P17'] = z['P19']+[265,215,315]
    points = []
    for k,p in pr.items():
        tol = {'P4':10,'P6':10,'P15':25,'P16':25}.get(k,0)
        smin = p['drawing_s_min_mm'] if p['drawing_s_min_mm'] is not None else s[k]-tol
        smax = p['drawing_s_max_mm'] if p['drawing_s_max_mm'] is not None else s[k]+tol
        for side,sign in [('L',1),('R',-1)]:
            points.append(dict(status='estimate',point=k,side=side,feature=p['feature'],
                station_method='plate interpolation' if tol else p['basis'],s_mm=s[k],
                x_mm=x0-s[k],y_mm=sign*p['drawing_half_span_mm'],z_mm=z[k][0],
                alt_ef_x_mm=alt-s[k],x_low_mm=min(origins)-7-smax,x_high_mm=max(origins)+7-smin,
                z_low_mm=z[k][1],z_high_mm=z[k][2],half_span_tolerance_mm=p['tolerance_mm']/2))
        assert z[k][1]<=z[k][0]<=z[k][2]
    xyz = {(p['point'],p['side']):[p[key+'_mm'] for key in 'xyz'] for p in points}
    checks = {}
    for q in d['offsets']:
        a,b = xyz[q['start'],'L'],xyz[q['end'],'R']
        residuals = [dist(a,b)-q['direct_mm'],dist(a[:2],b[:2])-q['horizontal_mm']]
        assert max(map(abs,residuals))<=q['tolerance_each_mm']
        checks[q['label']] = residuals
    return points,dict(x0_mm=x0,alternative_x0_mm=alt,front_CD_EF_zero_mm=origins,
        expected_row_step_mm=expected,row_residuals_mm=residual,direct_and_plan_residual_mm=checks)

def shafts(summary, scan, points):
    d = summary['verification']['drawing']
    widths = {p['point']:p for p in d['pairs']}
    refs = summary['reference']['catalogue']['shaft_references']
    rear = scan['rear']
    dx = np.mean([r['longitudinal_step_mm'] for r in rear])
    y_in = np.mean([r['inner']['station_mm'] for r in rear])
    inset = np.mean([r['hub_inset_proxy_mm'] for r in rear])
    # PET 401-10 and 501-05. Project four image picks along the axle to cancel uniform foreshortening.
    picks = [[(117,289),(229,251),(606,122),(620,117)],[(78,416),(200,374),(620,226),(634,221)]]
    lengths, audit = [], {}
    def add(key,side,kind,a,b,low,high):
        length = dist(a,b)
        assert 0<low<length<high
        lengths.append(dict(status='estimate',shaft=key,side=side,endpoints=kind,
               length_mm=length,low_mm=low,high_mm=high,
               x1_mm=a[0],y1_mm=a[1],z1_mm=a[2],x2_mm=b[0],y2_mm=b[1],z2_mm=b[2]))
    for i,w in enumerate(summary['wheels']):
        label = w['axle'].title()
        assert refs[i]['axle']==label
        scale = refs[i]['catalogue_length_mm']
        tip,outside,inside,end = np.array(picks[i],float)
        axis = end-tip
        total = np.linalg.norm(axis)
        joint_px = (inside-outside)@axis/total
        span = scale*joint_px/total
        # Move each joint by 12 px, each end by 6 px and vary the total by 20 mm.
        lo = (scale-20)*(joint_px-24)/(total+12)
        hi = (scale+20)*(joint_px+24)/(total-12)
        tip_to_outer = scale*(outside-tip)@axis/total**2
        if i:
            # Rear station comes from the donor; forward step is transferred, droop is not.
            yi,yo = y_in,y_in+sqrt(span**2-dx**2)
        else:
            yo = w['wheel_plane_abs_y_mm']+10-tip_to_outer
            yi = yo-span
        assert 80<yi<220 and 560<yo<w['wheel_plane_abs_y_mm']
        trial = hypot(w['wheel_plane_abs_y_mm']-w['rotor_height_mm']-inset-y_in,i*dx)
        audit[label] = dict(pet_px=picks[i],axial_fraction=joint_px/total,scale_mm=scale,
                            donor_stack_scenario_mm=trial,
                            tip_to_outer_mm=tip_to_outer,assumed_or_implied_tip_overhang_mm=yo+tip_to_outer-w['wheel_plane_abs_y_mm'])
        x,z = w['x_mm'],w['display_unloaded_z_mm']
        for side,sign in [('L',1),('R',-1)]:
            a,b = [x+i*dx,sign*yi,z],[x,sign*yo,z]
            add(label,side,'inner to outer CV centre',a,b,lo,hi)
            assert abs(span-dist(a,b))<1e-6
    front,back = widths['P5'],widths['P12']
    advance = np.mean(scan['case_edge_x_mm'])-scan['rows']['CD']['mean_mm'][0]
    alternative = np.mean(scan['case_edge_x_mm'])-scan['rows']['EF']['mean_mm'][0]
    support = back['drawing_s_mm']-front['drawing_s_mm']
    assert 100<alternative<advance<170
    # Effective central span at the assumed casing interfaces. No 964 prop shaft was measured.
    a = [next(p['x_mm'] for p in points if p['point']=='P5'),0,summary['wheels'][0]['display_unloaded_z_mm']]
    b = [a[0]-support+advance,0,summary['wheels'][1]['display_unloaded_z_mm']+10]
    lo = back['drawing_s_min_mm']-front['drawing_s_max_mm']-advance-120
    hi = back['drawing_s_max_mm']-front['drawing_s_min_mm']-alternative+120
    add('Centre','C','front to rear coupling plane proxy',a,b,lo,hi)
    audit['Centre'] = dict(support_run_mm=support,advance_mm=advance,EF_advance_mm=alternative,
                   alternative_run_mm=support-alternative,net_spline_allowance_mm=0,
                   hypothetical_tip_to_tip_mm=[dist(a,b),lo-60,hi+60])
    return lengths,audit


def write_dxf(points,lengths):
    # True 3D points and endpoint lines only. Deliberately separate from the 2D repair DXF.
    doc = ezdxf.new('R2010')
    doc.units = ezdxf.units.MM
    doc.header['$PDMODE'] = 34
    doc.header['$PDSIZE'] = 20
    model = doc.modelspace()
    for p in points:
        layer = 'EST_'+p['point']+'_'+p['side']
        doc.layers.add(layer,color=30)
        model.add_point([p[k+'_mm'] for k in 'xyz'],dxfattribs={'layer':layer})
    for r in lengths:
        layer = 'EST_'+r['shaft']+'_'+r['side']
        doc.layers.add(layer,color=4)
        a,b = [[r[k+i+'_mm'] for k in 'xyz'] for i in '12']
        model.add_line(a,b,dxfattribs={'layer':layer})
    dest = OUT/'Estimated-993.dxf'
    doc.saveas(dest)
    checkdoc = ezdxf.readfile(dest)
    assert not checkdoc.audit().has_errors and checkdoc.units==4
    assert len(checkdoc.modelspace().query('POINT'))==26 and len(checkdoc.modelspace().query('LINE'))==5


def estimate(summary):
    previous = OUT.parent/'993-turbo-sources-20261229'/'evidence.json'
    check(previous,'9dadca5e7976a80a0c3995261e41389dede0e974355ef419309ccf9f1d3ea94d')
    assert (OUT/'evidence.json').read_bytes()==previous.read_bytes()
    assert summary['verification']['drawing']['body_to_vehicle'] is None
    assert summary['reference']['axle_shaft_lengths_mm'] is None
    stage = Usd.Stage.Open(str(OUT.parent/'993-turbo-20261227'/'Comparison.usdc'))
    v = np.asarray(UsdGeom.Mesh.Get(stage,'/Comparison/Donor964_OpenScan').GetPointsAttr().Get(),dtype=float)
    assert v.shape==(2400031,3)
    scan = sample(v)
    points, pose = mounts(summary['verification']['drawing'],scan)
    lengths, audit = shafts(summary,scan,points)
    model = dict(status='estimate',reference_sha256='9dadca5e7976a80a0c3995261e41389dede0e974355ef419309ccf9f1d3ea94d',
        use='Packaging hypotheses only. Scenarios are not confidence or manufacturing limits.',
        axes=summary['axes'],donor=scan,pose=pose,mounts=points,shafts=lengths,shaft_basis=audit)
    write_csv('estimated-mounts.csv',points)
    write_csv('estimated-shafts.csv',lengths)
    (OUT/'estimates.json').write_text(json.dumps(model,indent=2,allow_nan=False)+'\n')
    write_dxf(points,lengths)
    overlay = []
    for p in points:
        center = [p[k+'_mm'] for k in 'xyz']
        dot = tm.creation.icosphere(subdivisions=2,radius=30).apply_translation(center)
        overlay.append(('Est_'+p['point']+'_'+p['side'],'ffb54d',dot))
    for r in lengths:
        a,b = [[r[k+i+'_mm'] for k in 'xyz'] for i in '12']
        rod = tm.creation.cylinder(radius=13,segment=[a,b],sections=24)
        ends = [tm.creation.icosphere(subdivisions=2,radius=25).apply_translation(p) for p in [a,b]]
        overlay.append(('Est_'+r['shaft']+'_'+r['side'],'54e4d1',tm.util.concatenate([rod,*ends])))
    assert len(overlay)==31
    return model,overlay
