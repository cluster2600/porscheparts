"""Add the review shape to a copy of the verified drive. Keep original inputs immutable."""
from pathlib import Path
from html import escape
import base64,csv,hashlib,json
import numpy as np
import trimesh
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
v,f=mesh.vertices,mesh.faces
colors=mesh.visual.vertex_colors[:,:3]
assert np.all(np.isfinite(v)) and np.allclose(mesh.bounds,q['review_mesh']['bounds_mm'],atol=.01)
points=[[float(row[k+'_mm']) for k in 'xyz'] for row in records('landmarks.csv')+records('features.csv') if row.get('method')!='reflected front']
assert len(points)==48
for name in ('993-Turbo.html','vehicle.usda','drive.csv','systems.json'):
    assert hashlib.sha256((run/name).read_bytes()).hexdigest()+'  '+name in read(run/'SHA256SUMS')
notes={
'body':('The provisional museum-car exterior uses three photos, estimated cross sections and a mirrored side. Swiss approval also allows alternative aero kits. The handbook gives a turning diameter of 11.74 m. At gross mass it lists 100 mm clearance and approach, departure and breakover angles of 10°, 10.5° and 12.5°.', 'FR p. 132 · CH remarks 1–4 · Valder137, CC BY 2.0'),
'brakes':('Replacement catalogues corroborate front 322 × 32 mm and rear 322 × 28 mm disc sizes. Confirm installed offsets and caliper envelopes separately.', 'Brembo 09.C883.11 · Zimmermann cross-reference'),
'transmission':('Nominal manual transmission and differential fill is about 4.3 L. The separate front differential is about 0.6 L.', 'FR p. 127'),
'engine':('The workshop manual gives six rod replacement groups for later M64/60 production. No individual rod group is assigned.', 'WSM p. 101'),
'awd':('Rear drive is direct. The front viscous coupling reacts to speed differences. A rear differential lock and wheel-selective ABD also intervene.', 'Porsche Newsroom · AWD milestones'),
'exhaust':('The Swiss record includes an acoustic enclosure beneath the engine. Its surface is missing from this model.', 'CH 1PF316 fields 78–79'),
'performance':('The Swiss approval lists 290 km/h. The 255 km/h replay limit is a calculation cutoff. In a separate US road test, the model differs from the recorded 60–100 and 100–140 mph times by +0.50 s and −0.58 s.', 'CH 1PF316 · MotorTrend 1996 US Turbo')}
systems=json.loads(read(run/'systems.json'))
for row in systems:
    if row['id'] in notes:
        text,source=notes[row['id']]
        row['known']+=' '+text
        row['source']+=' · '+source
    if row['id']=='body':row['status']='Photo estimate'
Path('systems.json').write_text(json.dumps(systems,ensure_ascii=False,indent=2)+'\n')

def stage():
    out=Path('993-Turbo.usdc')
    s=Usd.Stage.Open(str(run/'vehicle.usda'))
    car=s.GetPrimAtPath('/Drive/Car')
    for row in systems:
        sys=s.GetPrimAtPath('/Drive/Systems/'+row['id'])
        for k in ['known','source','status']:sys.GetAttribute('evidence:'+k).Set(row[k])
    for child in ['PublishedExtents','Centreline','FrontTrackProjection','RearTrackProjection']:
        UsdGeom.Imageable(car.GetChild(child)).CreateVisibilityAttr().Set('invisible')
    m=UsdGeom.Mesh.Define(s,'/Drive/Car/PhotoEstimate')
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
    pt=UsdGeom.Points.Define(s,'/Drive/Car/PhotoObservations')
    pt.CreatePointsAttr().Set(vec3(points))
    pt.CreateWidthsAttr().Set([22.])
    pt.SetWidthsInterpolation('constant')
    pt.CreateDisplayColorPrimvar('constant').Set([(1.,.65,.015)])
    pt.CreatePurposeAttr().Set('guide')
    for axle,width in [('Front',225),('Rear',285)]:
        for side in ['Left','Right']:
            wheel=UsdGeom.Cylinder.Define(s,'/Drive/Car/'+axle+side+'/TyreSymbol')
            wheel.CreateAxisAttr().Set('Y')
            wheel.CreateHeightAttr().Set(width-8)
            wheel.CreateRadiusAttr().Set(305)
            wheel.CreateDisplayColorPrimvar('constant').Set([(.016,.02,.026)])
            wheel.GetPrim().SetDocumentation('Schematic tyre. No loaded radius or surveyed hub.')
            gauge=car.GetChild(axle+side).GetChild('Gauge')
            UsdGeom.Xformable(gauge).AddTranslateOp().Set((0,width/2*(1 if side=='Left' else -1),0))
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
    payload=dict(vertices=packed(v,'<f4'),normals=packed(mesh.vertex_normals,'<f4'),faces=packed(f,'<u4'),
                 colors=packed(colors,'u1'),points=points)
    view=read('viewer.template.html')
    assert view.count('__BODY__')==1
    decoded.update(frame=view.replace('__BODY__',dump(payload)),systems=systems)
    head=head.replace('Interactive vehicle reference frame and engine schematic','Interactive approximate exterior · 993 Turbo')
    head=head.replace('The box marks the documented outside dimensions. Wheel heights and body contours are unmeasured.',
                      'Exterior estimated from three museum photos. Wheels are schematic. The simulation uses an assumed drag area.')
    head=head.replace('data-page="compare"', 'data-page="evidence">Body evidence</button><button data-page="compare"')
    details=''
    for row in records('pf.csv'):
        details+='<tr>'+''.join('<td>'+escape(row[k])+'</td>' for k in ['item','number','figure','position','pdf_en_page','applicability'])+'</tr>'
    assert details.count('<tr>')==12
    credits=' · '.join('<a target="_blank" rel="noopener noreferrer" href="'+escape(p['page'])+'">'+label+'</a>' for p,label in zip(obs['source'],['Side','Front left','Rear left']))
    block=f"""<section hidden id="evidence"><h2>What the photographs establish</h2>
<p class="intro">The 1997 museum car supplies the visible shape. The Swiss reference supplies wheel spacing and overall limits. The individual car’s build and load are unknown. The model assumes symmetry, interpolates the panels and closes unseen areas. It cannot establish clearances, manufacture or airflow.</p>
<div class="metrics"><article><small>Length · handbook 4,245 mm</small><strong>4,215 mm</strong></article><article><small>Width · constrained to 1,795 mm</small><strong>1,795 mm</strong></article><article><small>Roof height · handbook 1,285 mm</small><strong>1,260 mm</strong></article></div>
<div class="panel"><h3>Which features can I inspect?</h3>
<p class="intro">Select Markers in the replay for 20 triangulated body features and 28 paired grille shadows. The 13 estimates made by reflecting frontal details are excluded from these markers. Clay shows how much of the detail comes from projected colour.</p>
<p class="intro">Five body features withheld from camera fitting missed their positions in the front photograph by 2.6–19.1 pixels. The raw silhouette was 405 mm too wide. The 20 body landmarks sit a median 16 mm from the mesh, with a maximum gap of 68 mm near the lower rear edge of the door. The 28 grille points indicate shadows, not measured air passages. The width above reflects an imposed limit. No absolute tolerance is established.</p>
<small>Photographs by Valder137, Porsche Museum, 9 June 2013 · {credits} · <a href="https://creativecommons.org/licenses/by/2.0/">CC BY 2.0</a>. Adapted for surface reconstruction and colour projection.</small></div>
<div class="panel" style="margin-top:18px"><h3>Body records · PorscheFanatics × Porsche PET</h3>
<p class="intro">The English and German Porsche catalogues list these 12 service references. Local KAT 17 matches all 12. The US index matches seven. Confirm the installed revision before using any reference.</p>
<div class="table"><table><thead><tr><th>Item</th><th>Porsche number</th><th>Figure</th><th>Position</th><th>PDF page</th><th>Variant</th></tr></thead><tbody>{details}</tbody></table></div></div></section>"""
    head=head.replace('<footer>',block+'<footer>')
    assert head.count('data-page="evidence"')==1 and head.count('<section ')==5
    output=head+'systems,frame}='+dump(decoded)+raw[end:]
    Path('993-Turbo-3D.html').write_text(output)
    print('Browser bytes',len(output.encode()))

if __name__=='__main__':
    stage()
    browser()
