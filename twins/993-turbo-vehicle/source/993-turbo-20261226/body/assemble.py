"""Add the review shape to a copy of the verified drive. Keep original inputs immutable."""
from pathlib import Path
from html import escape
import base64,csv,hashlib,json
import numpy as np
import trimesh
from display import wheel_set
from pxr import Usd,UsdGeom,Sdf,Vt

run=Path('../gpu993')
def read(name):return Path(name).read_text()
def records(name):
    with open(name,newline='') as f:return list(csv.DictReader(f))
def dump(obj):return json.dumps(obj,separators=(',',':'),allow_nan=False,ensure_ascii=False).replace('<',r'\u003c')
def packed(data,dtype):return base64.b64encode(np.ascontiguousarray(data,dtype=dtype).tobytes()).decode()
def vec3(a):return Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(a,dtype='<f4'))

obs=json.loads(read('observations.json'))
q=json.loads(read('quality.json'))
mesh=trimesh.load('body-mm.ply',process=False)
assert len(mesh.vertices)==q['review_mesh']['vertices'] and len(mesh.faces)==q['review_mesh']['triangles']
pair=trimesh.load('mirrors-mm.ply',process=False)
wheels=list(wheel_set())
v=mesh.vertices
assert np.all(np.isfinite(v)) and np.allclose(mesh.bounds,q['review_mesh']['bounds_mm'],atol=.01)
points=[[float(row[k+'_mm']) for k in 'xyz'] for row in records('landmarks.csv')+records('features.csv') if row.get('method')!='reflected front']
assert len(points)==48
for name in ('993-Turbo.html','vehicle.usda','drive.csv','systems.json'):
    assert hashlib.sha256((run/name).read_bytes()).hexdigest()+'  '+name in read(run/'SHA256SUMS')
notes={
'body':('The provisional museum-car exterior uses three photos, 63 seam points, estimated cross sections and a mirrored side. A fourth photograph tests the front-right projection. Swiss approval also allows alternative aero kits. The handbook gives a turning diameter of 11.74 m. At gross mass it lists 100 mm clearance and approach, departure and breakover angles of 10°, 10.5° and 12.5°.', 'FR p. 132 · CH remarks 1–4 · Valder137, CC BY 2.0'),
'fuel':('US dynamometer records for 1996 and 1997 repeat 17.4 US mpg combined. The two test cycles cannot establish full-load fuel flow.', 'US EPA Test Car List · 1996 line 360, 1997 line 353'),
'brakes':('Replacement catalogues corroborate front 322 × 32 mm and rear 322 × 28 mm disc sizes. Confirm installed offsets and caliper envelopes separately.', 'Brembo 09.C883.11 · Zimmermann cross-reference'),
'transmission':('Nominal manual transmission and differential fill is about 4.3 L. The separate front differential is about 0.6 L.', 'FR p. 127'),
'engine':('The workshop manual gives six rod replacement groups for later M64/60 production. The firing sequence is 1–6–2–4–3–5. The interactive 720° cycle assumes a replacement rod length of 127 mm. Factory rod centres remain unknown.', 'WSM p. 101 · FR p. 124 · Pauter 993'),
'awd':('Rear drive is direct. The front viscous coupling reacts to speed differences. A rear differential lock and wheel-selective ABD also intervene.', 'Porsche Newsroom · AWD milestones'),
'exhaust':('The Swiss record includes an acoustic enclosure beneath the engine. Its surface is missing from this model.', 'CH 1PF316 fields 78–79'),
'performance':('The Swiss approval lists 290 km/h. The 255 km/h replay limit is a calculation cutoff. In a separate US road test, the model differs from the recorded 60–100 and 100–140 mph times by +0.50 s and −0.58 s. Nine fifth-to-sixth shift scenarios all miss the 4.8 s 130–140 mph test by at least 0.37 s.', 'CH 1PF316 · MotorTrend 1996 US Turbo')}
systems=json.loads(read(run/'systems.json'))
for row in systems:
    if row['id'] in notes:
        text,source=notes[row['id']]
        row['known']+=' '+text
        row['source']+=' · '+source
    if row['id']=='body':row['status']='Photo estimate'
Path('systems.json').write_text(json.dumps(systems,ensure_ascii=False,indent=2)+'\n')

def exchange():
    parts=trimesh.Scene()
    for label,source in [('PhotoEstimate',mesh),('MirrorEstimates',pair)]+[(a,m.copy().apply_translation(t)) for a,t,m in wheels]:
        glb=source.copy()
        glb.metadata.update(credit=obs['credit'],photos=[i['page'] for i in obs['source']],
                            scope='Unmeasured exterior with schematic display wheels, assumed symmetry and underside. No fitment or aerodynamic use.')
        c=glb.visual.vertex_colors[:,:3]/255.
        glb.visual.vertex_colors=np.rint(255*np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)).astype(np.uint8)
        glb.apply_transform([[.001,0,0,0],[0,0,.001,0],[0,-.001,0,0],[0,0,0,1]])
        parts.add_geometry(glb,node_name=label,geom_name=label)
        if label=='MirrorEstimates':parts.export('exterior.glb')
    parts.export('993-Turbo.glb')
    reloaded=trimesh.load('993-Turbo.glb',force='scene',process=False)
    assert np.allclose(reloaded.bounds,parts.bounds) and set(reloaded.geometry)==set(parts.geometry)

def usd_mesh(stage,path,source):
    v,f=source.vertices,source.faces
    colors=source.visual.vertex_colors[:,:3]
    m=UsdGeom.Mesh.Define(stage,path)
    m.GetPrim().SetDocumentation(q['review_mesh']['assumptions']+' '+obs['credit'])
    m.GetPrim().CreateAttribute('source:pages',Sdf.ValueTypeNames.StringArray).Set([item['page'] for item in obs['source']])
    m.CreateSubdivisionSchemeAttr().Set('none')
    m.CreatePointsAttr().Set(vec3(v))
    m.CreateExtentAttr().Set(vec3(mesh.bounds))
    m.CreateFaceVertexCountsAttr().Set(Vt.IntArray.FromNumpy(np.full(len(f),3,np.int32)))
    m.CreateFaceVertexIndicesAttr().Set(Vt.IntArray.FromNumpy(f.flatten().astype(np.int32)))
    m.CreateNormalsAttr().Set(vec3(mesh.vertex_normals))
    m.SetNormalsInterpolation('vertex')
    m.CreateDisplayColorPrimvar('vertex').Set(vec3((colors/255.)**2.2))
    return m

def stage():
    out=Path('993-Turbo.usdc')
    s=Usd.Stage.Open(str(run/'vehicle.usda'))
    car=s.GetPrimAtPath('/Drive/Car')
    for row in systems:
        sys=s.GetPrimAtPath('/Drive/Systems/'+row['id'])
        for k in ['known','source','status']:sys.GetAttribute('evidence:'+k).Set(row[k])
    for child in ['PublishedExtents','Centreline','FrontTrackProjection','RearTrackProjection']:
        UsdGeom.Imageable(car.GetChild(child)).CreateVisibilityAttr().Set('invisible')
    usd_mesh(s,'/Drive/Car/PhotoEstimate',mesh)
    usd_mesh(s,'/Drive/Car/MirrorEstimates',pair)
    pt=UsdGeom.Points.Define(s,'/Drive/Car/PhotoObservations')
    pt.CreatePointsAttr().Set(vec3(points))
    pt.CreateWidthsAttr().Set([22.])
    pt.SetWidthsInterpolation('constant')
    pt.CreateDisplayColorPrimvar('constant').Set([(1.,.65,.015)])
    pt.CreatePurposeAttr().Set('guide')
    for name,t,m in wheels:
        hub=car.GetChild(name)
        hub.GetAttribute('xformOp:translate').Set(tuple(t))
        gauge=hub.GetChild('Gauge')
        for mark in ('Ring','Index'):
            UsdGeom.Imageable(gauge.GetChild(mark)).CreateVisibilityAttr().Set('invisible')
        display=usd_mesh(s,str(gauge.GetPath())+'/Display',m)
        display.GetPrim().SetDocumentation('Rotation symbol only. Assumed graphic radius of 305 mm. Effective rollout 1.94 m. No hub survey.')
    assert s.GetRootLayer().Export(str(out))
    result=Usd.Stage.Open(str(out))
    assert not result.GetCompositionErrors()
    root=result.GetPrimAtPath('/Drive/Car')
    assert root.GetAttribute('vehicle:fitmentClaim').Get() is False
    assert len(root.GetChild('PhotoEstimate').GetAttribute('points').Get())==len(v)
    assert len(root.GetAttribute('xformOp:translate').GetTimeSamples())==445
    for row in records(run/'drive.csv'):
        t=float(row['time_s'])*120
        assert abs(root.GetAttribute('drive:speed_kmh').Get(t)-float(row['speed_kmh']))<1e-5
    print('OpenUSD verified',out.stat().st_size)

def browser():
    old=read(run/'993-Turbo.html')
    head,raw=old.split('systems,frame}=')
    decoded,end=json.JSONDecoder().raw_decode(raw)
    assert len(decoded['rows'])==445 and len(decoded['cases'])==6561
    def shape(m):
        return dict(vertices=packed(m.vertices,'<f4'),normals=packed(m.vertex_normals,'<f4'),faces=packed(m.faces,'<u4'),
                    colors=packed(m.visual.vertex_colors[:,:3],'u1'))
    payload=shape(mesh)
    payload.update(points=points,mirrors=shape(pair),wheels=[dict(centre=t,**shape(m)) for _,t,m in wheels])
    view=read('viewer.template.html')
    assert view.count('__BODY__')==1
    decoded.update(frame=view.replace('__BODY__',dump(payload)),systems=systems)
    head=head.replace('Interactive vehicle reference frame and engine schematic','Interactive approximate exterior · 993 Turbo')
    head=head.replace('The box marks the documented outside dimensions. Wheel heights and body contours are unmeasured.',
                      'Exterior estimated from three museum photos. Wheels are schematic. The simulation uses an assumed drag area.')
    details=''
    for row in records('pf.csv'):
        details+='<tr>'+''.join('<td>'+escape(row[k])+'</td>' for k in ['item','number','figure','position','pdf_en_page','applicability'])+'</tr>'
    assert details.count('<tr>')==12
    credits=' · '.join('<a target="_blank" rel="noopener noreferrer" href="'+escape(p['page'])+'">'+label+'</a>' for p,label in zip(obs['source'],['Side','Front left','Rear left']))
    block=f"""<section hidden id="evidence"><h2>What the photographs establish</h2>
<p class="intro">The 1997 museum car supplies the visible shape. The Swiss reference supplies wheel spacing and overall limits. The individual car’s build and load are unknown. The model assumes symmetry, interpolates the panels and closes unseen areas. It cannot establish clearances, manufacture or airflow.</p>
<div class="metrics"><article><small>Length · handbook 4,245 mm</small><strong>4,215 mm</strong></article><article><small>Width · limit 1,795 mm</small><strong>1,792 mm</strong></article><article><small>Roof height · handbook 1,285 mm</small><strong>1,260 mm</strong></article></div>
<div class="panel"><h3>Which features can I inspect?</h3>
<p class="intro">Select Markers in the replay for 20 triangulated body features and 28 paired grille shadows. The 13 estimates made by reflecting frontal details are excluded from these markers. Clay shows how much of the detail comes from projected colour.</p>
<p class="intro">Five body features withheld from camera fitting missed their positions in the front photograph by 2.6–19.1 pixels. The raw silhouette was 405 mm too wide. The median over 20 landmarks fell from 15.8 to 10.6 mm after using seven as surface controls. On the other 13 the median increased from 12.9 to 17.6 mm. The largest gap fell from 67.7 to 52.5 mm at the lower rear corner of the door. The 28 grille points are shadows. Air passages remain unmeasured.</p>
<p class="intro">The extra seam traces give 63 paired points on the two door edges, tail lamp and A-pillar. Lateral mismatch on 21 withheld points fell from 17.5 to 6.0 mm at the median. Nearby points on those same curves informed the fit. The right side assumes symmetry and the wheel recesses accommodate the display wheels. The reflected mirror-tip estimate misses the three-view housing by 116 mm. Physical tolerance remains unknown.</p>
<small>Photographs by Valder137, Porsche Museum, 9 June 2013 · {credits} · <a href="https://creativecommons.org/licenses/by/2.0/">CC BY 2.0</a>. Adapted for surface reconstruction and colour projection.</small></div>
<div class="panel" style="margin-top:18px"><h3>Body records · PorscheFanatics × Porsche PET</h3>
<p class="intro">The English and German Porsche catalogues list these 12 service references. Local KAT 17 matches all 12. The US index matches seven. Confirm the installed revision before using any reference.</p>
<div class="table"><table><thead><tr><th>Item</th><th>Porsche number</th><th>Figure</th><th>Position</th><th>PDF page</th><th>Variant</th></tr></thead><tbody>{details}</tbody></table></div></div></section>"""
    charts=read('inspection.html')
    areas=records('areas.csv')[-1]
    for i,key in enumerate(['shell_m2','with_mirrors_m2','with_display_wheels_m2'],1):
        charts=charts.replace('__AREA'+str(i)+'__',format(float(areas[key]),'.3f'))
    charts=charts.replace('__PHOTO__',base64.b64encode(Path('photos/right.jpg').read_bytes()).decode())
    charts=charts.replace('__PAGE__',escape(json.loads(read('right.json'))['source']))
    charts=charts.replace('__ENGINE__',escape(read('engine/index.html')))
    info=dict(slices=json.loads(read('sections.json')),projection=json.loads(read('projection.json')),
              spots=records('right-check.csv'),intervals=records('road/intervals.csv'),shifts=records('road/shifts.csv'),
              energy=records('road/balance.csv')[-1],epa=records('epa/us.csv')[0])
    assert len(info['slices'])==86 and len(info['spots'])==24 and len(info['shifts'])==9
    menu=''.join('<button data-page="'+key+'">'+label+'</button>' for key,label in
                 [('slices','Sections'),('photo','Photo check'),('evidence','Body evidence'),('cycle','M64 cycle'),('intervals','Road tests')])
    head=head.replace('<button data-page="compare">',menu+'<button data-page="compare">')
    head=head.replace('RTX 4080 &nbsp; / &nbsp; Offline simulation &nbsp; / &nbsp; 25 Dec 2026','RTX 4080 · 25 Dec 2026')
    head=head.replace('<footer>',charts+block+'<footer>')
    assert head.count('data-page="evidence"')==1 and head.count('<section ')==9
    extra=read('inspection.js').replace('__REVIEW__',dump(info))
    tail=raw[end:]
    assert tail.count('</script>')==1
    output=head+'systems,frame}='+dump(decoded)+tail.replace('</script>',extra+'</script>')
    Path('993-Turbo-3D.html').write_text(output)
    print('Browser bytes',len(output.encode()))

if __name__=='__main__':
    exchange()
    stage()
    browser()
