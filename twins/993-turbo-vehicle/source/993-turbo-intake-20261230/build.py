"""Run from this private snapshot directory."""
import csv
import json
import calibration
import inventory
import clearance
from pathlib import Path
import engine
import replay
import scene
import systems

data=engine.export()
data['systems']=systems.model
model=json.loads(Path('model.json').read_text())
model['systems']=data['systems']

data['sources']=json.loads(Path('sources.json').read_text())
data['pet']=list(csv.DictReader(Path('pet.csv').read_text().splitlines()))
data['objects'],data['valveFrames'],data['audit'],data['coverage'],data['routes'],data['wires']=scene.build(data['pet'])
model['coverage']=data['coverage']
data['placements']=list(csv.DictReader(Path('assembly24.csv').open()))
def records(name):
    with Path(name+'.csv').open() as f:
        return list(csv.DictReader(f))

data['circuits']={k:records(k) for k in ('dme','wiring_body','body_extra','vehicle_front','vehicle_other','supplemental','additions','brake_audio','lighting96','conflict_traces','continuation','additions2')}
with Path('circuits.csv').open('w') as f:
    writer=csv.DictWriter(f, ['group', *data['circuits']['dme'][0]])
    writer.writeheader()
    for group,rows in data['circuits'].items():
        writer.writerows(dict(group=group,**r) for r in rows)
data['decisions']=records('decisions')
# Follow only numbered intermediate connectors within the MY97 workshop set.
traces=data['circuits']['conflict_traces']
data['pinPaths']={}
for pin in sorted({r['source_pin'] for r in data['circuits']['dme']},key=int):
    pending=[('DME',pin)]
    found=[]
    while pending:
        node=pending.pop()
        for i,r in enumerate(traces):
            if i in found or r['variant']!='MY97 Turbo workshop':continue
            pair=[(r['source'],r['source_pin']),(r['target'],r['target_pin'])]
            if node not in pair:continue
            found.append(i)
            name,contact=pair[1-pair.index(node)]
            if name.startswith('X') and contact.isdigit():pending.append((name,contact))
    if found:data['pinPaths'][pin]=found
data['connections']=records('hose_connections')
data['mounts']=records('mount_screen')
data['nearby']=[r for r in records('hose_wiring') if r['screen']!='separated']
data['drawings']=records('vehicle_sheets')
data['locations']=records('plug_grid')+records('component_grid')
model['electrical']=data['electrical']=dict(
    tables={name:name+'.csv' for name in data['circuits']},bundles='bundles.csv',points='bundle_stations.csv',
    diagrams='vehicle_sheets.csv',pair_screen='wiring_pairs.csv',locations=['plug_grid.csv','component_grid.csv'],
    register='circuits.csv',decisions='decisions.csv',whole_car='Vehicle.html',continuous='continuous.csv',
    conductor_continuity_verified=None,installed_harness=None)
model['interfaces']=data['interfaces']=dict(hose_ends='hose_connections.csv',mounts='mount_screen.csv',
    hose_to_wire='hose_wiring.csv',rotation='rotating_screen.csv',surveyed_xyz_mm=None)
data['bench']=calibration.export()
model['crown_display_test']=data['crown_display_test']=clearance.screen()
print(data['crown_display_test'])
data['inventory']=inventory.export(data['objects'],data['pet'],data['audit'])
model['calibration']=data['calibration']=dict(inputs=data['bench']['params'],sweep='rpm.csv',warm_pull='warm_pull.csv',lift='lift.csv',register='assembly.csv',catalogue='pet.csv',row_audit='pet_gaps.csv',details='details.csv',reviewed='assembly24.csv',routes='routes.csv',stations='stations.csv',crown_check='crown_screen.csv')
Path('model.json').write_text(json.dumps(model,indent=2)+'\n')
data['replay']=replay.compare(engine.torque)
# Sensitivity to assumed volumetric efficiency at one handbook condition only.
pressure=(1.013+data['boost_gauge_bar']['handbook_4_or_5_near_4000'])*1e5
density=pressure/(287.05*(273.15+40))
flow=data['swept_cc']*1e-6*4000/120
data['air']=[dict(ve=ve,per_turbo_g_s=1000*ve*density*flow/2) for ve in (.8,.9,1.)]
html=Path('viewer.in').read_text()
assert html.count('=DATA;')==1
Path('index.html').write_text(html.replace('=DATA;','='+json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')+';'))
print(len(data['objects']),'mesh groups. Drive replay',data['replay'][-1]['new_s'],'s')
