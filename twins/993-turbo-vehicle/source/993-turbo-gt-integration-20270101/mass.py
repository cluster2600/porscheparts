"""Local component ledger. Only bounded skin or pad estimates count as partial masses."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Enable assertions for input checks')

def rows(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))

items = json.loads((ROOT/'components.json').read_text())
layers = rows('shell_layers.csv')
wheels = rows('drive_wheels.csv')
models = {'GTSleeper': '0', 'GTAlternative': '1'}
if any(r['model']=='GTFlatFan' for r in items):
    models['GTFlatFan'] = '0'
rims = {'Wheels': 'hollow_Al', 'MagnesiumWheels': 'solid_Mg'}
keys = {(r['model'], r['id']) for r in items}
assert len(keys) == len(items) == 50*len(models) and keys == {(m, r['id']) for m in models for r in items}
assert len({(r['alternative'], r['id'], r['name']) for r in layers}) == len(layers) == 28
assert len({(r['construction'], r['corner']) for r in wheels}) == len(wheels) == 8

ledger = []
for item in items:
    model, key, active = item['model'], item['id'], item['active']
    assert type(active) is bool and item['verified_mass_kg'] is None
    entry = dict(model=model, id=key, active=active, label=item['label'],
                 basis='unknown' if active else 'inactive', source=item['report'],
                 estimated_partial_kg=None, gross_proxy_only_kg=None,
                 measured_stock_kg=None, measured_installed_kg=None, verified_saving_kg=None)
    subset = [r for r in layers if r['id']==key and r['alternative']==models[model]]
    if subset:
        assert active and key not in rims
        for r in subset:
            assert not r['measured_assembly_kg'] and any(p.endswith('/'+r['name']) for p in item['paths'])
            estimated = float(r['area_m2'])*float(r['trial_thickness_mm'])*float(r['density_kg_m3'])/1000
            assert abs(estimated-float(r['skin_or_pad_kg'])) < .00001
        entry.update(basis='cut fibre' if key=='Acoustics' else 'skin only', source='shell_layers.csv',
                     estimated_partial_kg=round(sum(float(r['skin_or_pad_kg']) for r in subset),6))
    if model=='GTFlatFan' and key=='Spoiler':entry.update(basis='uncut reference skin only')
    if key in rims and active:
        subset = [r for r in wheels if r['construction']==rims[key]]
        assert {r['corner'] for r in subset} == {'FrontL','FrontR','RearL','RearR'}
        assert all(not r['measured_wheel_mass_kg'] and not r['verified_mass_saving_kg'] for r in subset)
        entry.update(basis='four rim proxies, exclude from totals', source='drive_wheels.csv',
                     gross_proxy_only_kg=round(sum(float(r['gross_proxy_kg']) for r in subset),6))
    ledger.append(entry)

for model in models:
    group = [r for r in ledger if r['model']==model]
    assert sum(r['estimated_partial_kg'] is not None for r in group)==7
    assert sum(r['gross_proxy_only_kg'] is not None for r in group)==1
    assert sum(not r['active'] for r in group)==1

with (ROOT/'mass.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=ledger[0])
    w.writeheader()
    w.writerows(ledger)
print(f'{len(ledger)} component records, {7*len(models)} partial estimates, {len(models)} excluded rim sensitivities, 0 measured savings.')
