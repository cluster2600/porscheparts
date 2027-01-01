"""Check the private handoff against its tables and actual exports."""
import csv,json,hashlib,re
from pathlib import Path
from collections import Counter
from urllib.parse import unquote
from build import PRE,ITEMS

if not __debug__:raise RuntimeError('Enable assertions')
def read(name):return json.loads(Path(name+'.json').read_text())
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def digest(p):
    with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()

for f in ['brief.json','awd.json','awd_comparison.csv','upgrades.csv','performance.json','learning.json','learning_importance.csv','Standard.usdc','Standard.usdz']:
    assert digest(Path(f))==digest(PRE/f),f
assert len(read('brief'))==73
parts=read('components')
index={(p['model'],p['id']):p for p in parts}
assert len(index)==len(parts)==150
assert len(set(r['id'] for r in parts if r['active']))==50
for name in ['GTSleeper','GTAlternative','GTFlatFan']:
    model=[r for r in parts if r['model']==name]
    assert {p['id'] for p in model}==set(ITEMS)
    assert [p['id'] for p in model if not p['active']]==(['Wheels'] if name=='GTAlternative' else ['MagnesiumWheels'])
    for p in model:
        assert p['paths'] and Path(p['report']).is_file()
        assert all(p[k] is None for k in ['verified_mass_kg','verified_mounts','verified_limits'])
for table in ['coverage','mass']:
    data=rows(table)
    assert len(data)==150 and {(r['model'],r['id']) for r in data}==set(index)
    for r in data:assert r['active']==str(index[r['model'],r['id']]['active'])
for tbl,n in dict(engine_sim=2370,engine_pairs=27,awd_comparison=96,drive_contacts=6,shell_parts=116,
                  shell_joins=60,circuit_review=1115,electrical_budget=90,branches=18,heater_flow=9,
                  start_load=9,instruments=601,sweep=40,internal=74,flat_speeds=1185,flat_motion=241,
                  flat_ties=48,cooling_loads=1290,cooling_road=31,cooling_gears=7740,tie_search=6188,fixture_targets=51).items():
    assert len(rows(tbl))==n,tbl
assert not any(int(r['contact_count']) for r in rows('engine_pairs'))
assert sum(bool(r['input_Nm']) for r in rows('engine_sim'))==1290
assert all(not r['family_k16_rpm'] and not r['verified_turbo_speed_rpm'] for r in rows('engine_sim'))
assert all(r['remove_authorized']=='False' and not r['verified_gt_pin'] for r in rows('circuit_review'))
assert any(r['assumed_A']=='100' and r['after_shedding_margin_A']=='-20' for r in rows('electrical_budget'))
assert not any(r['body_crossing']!='0' for r in rows('shell_parts'))
assert min(int(r['forward_fold_deg']) for r in rows('shell_fold') if r['mesh_contact']=='1' and r['against']=='ControlsRim' and r['side']=='L')==50
assert read('powertrain-combined')['source_sha256']==digest(Path('GTSleeper.usdc'))
assert read('powertrain-combined')['unresolved_contacts']==0 and not read('induction-sweep')['contacts']
assert read('awd')['capacity_verified'] is False
assert Counter(r['design'] for r in rows('contacts') if r['against']=='/Turbo/Exterior/body')=={'GTSleeper':7,'GTAlternative':7,'GTFlatFan':10}
assert all(not r['actual_GT_X_mm'] and not r['actual_GT_Y_mm'] and not r['actual_GT_Z_mm'] for r in rows('fixture_targets'))
assert all(r['first_static_contact'] for r in rows('tie_search'))
rear=read('rear_intake')
assert rear['archive_sha256']==digest(Path('GTFlatFan.usdz'))
assert [r['matched_edges'] for r in rear['seams']]==[128,64,64]
assert all(r['max_model_error_mm']<.001 for r in rear['seams'])
assert all(rear[q] is None for q in ['verified_clearance_mm','flow_kg_s','pressure_drop_Pa','power_change_kW'])
cool=read('cooling_results')
assert cool['archive_sha256']==rear['archive_sha256']
assert cool['shell_overlap_before_after_mm2'][1]==0 and cool['clear_probe_diameter_mm']==65
assert cool['measured_surface_Cp'] is None and 130<cool['adverse_trial_reversal_kmh']<140
assert cool['bores_over_annulus'] and cool['delivered_flow_kg_s'] is None
assert rear['cooling_port_seat_error_mm']<.001 and rear['deck_net_mm2']['total']>110000
assert [round(p['duty_kW'],2) for p in cool['peak_unit_K']]==[40.76,49.04]
assert all(abs(p['deck_L_s']+p['windows_L_s']-cool['fan_trial_L_s'])<1e-6 for p in cool['parallel_cases'])
# Check signed branch pressure and continuity independently after rounding the CSV.
for point in rows('cooling_road'):
    for label,cp in [('adverse',-.2),('equal',0),('favourable',.2)]:
        rate=float(point[label+'_L_s'])
        suction=float(point[label+'_suction_Pa'])
        velocity=rate*1000/cool['two_cooling_bores_mm2']
        assert abs(2*cool['density_kg_m3']*velocity*abs(velocity)-suction-cp*float(point['q_Pa']))<.0001
        assert abs(cool['deck_only_unit_K_Pa']*(1-rate/cool['fan_trial_L_s'])**2-suction)<.0001
fan=read('flat_results')
assert fan['contact_pistons']==['piston1','piston2','piston4','piston5'] and fan['crank_poses_with_tie_contact']==241
assert not fan['release'] and fan['source_mechanical_meshes_unchanged']==114
assert len(rows('flat_interfaces'))==fan['fan_external_review_pairs']
assert '482 pulley poses' in Path('flat_alternator.log').read_text()
assert 'Verified archive contents' in Path('verification.log').read_text()
for browser in ['chromium','webkit']:
    log=Path('ui.log').read_text()
    for msg in ['50 groups with all meshes','mobile inspector passed','GTFlatFan Windows','GTFlatFan Bridge','GTFlatFan guides','GTFlatFan throats','GTFlatFan grille','road speed 0, 200, 300 km/h and reset passed']:
        assert browser+' '+msg in log
for p in Path('.').glob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',p.read_text()):
        if link.startswith('http') or link=='SHA256SUMS':continue
        assert Path(unquote(link.split('#')[0].removeprefix('file://'))).exists(),(p,link)
print('Verified 73 entries, all 50 studies, four configurations, performance and contact evidence, browser results and local links.')
