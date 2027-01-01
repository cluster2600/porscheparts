"""Cross-check generated reports, both USD variants and the local viewer."""
import csv, json, math, re
from pathlib import Path
from hashlib import sha256
from urllib.parse import unquote, urlparse
from pxr import Usd
if not __debug__:raise RuntimeError('Assertions required')
def rows(name):
    with open(name+'.csv') as f:return list(csv.DictReader(f))
def data(name):return json.loads(Path(name+'.json').read_text())
s=Usd.Stage.Open('GTSleeper.usdz')
def study(key):return s.GetPrimAtPath('/Turbo/GT/Driveline'+key)
assert study('').GetAttribute('study:releaseBlocked').Get()
assert len(rows('upgrades'))==9 and data('awd')['verified_capacity_Nm'] is None
assert data('awd')['peak_duration_s'] is None and data('awd')['peak_frequency_Hz'] is None
assert sha256(Path('GTSleeper.usdc').read_bytes()).hexdigest()==data('powertrain-combined')['source_sha256']
assert len(rows('sweep'))+len(rows('internal'))==114
assert len(rows('seats'))==5 and len(rows('blades'))==546
assert not data('induction-sweep')['contacts']
assert len(rows('flywheel_case'))==964
assert sum(int(r['contact']) for r in rows('flywheel_case'))==482
added={r['against'] for r in rows('clutch_fit') if r['change_from_gt02']=='added'}
assert added=={'CaseL0/ShellL','CaseL0/RibsL'}
assert all(r['standard'] for r in rows('clutch_fit') if r['against'] in added)
assert len(rows('awd_pulse'))==18 and len(rows('awd_duty'))==12
for T in (712,890):
    base=[r for r in rows('awd_comparison') if int(r['input_Nm'])==T and r['configuration']=='G64.51']
    assert len(base)==24
    for record in rows('upgrades'):
        assert not record['verified_capacity_Nm'] and record['capacityVerified']=='False'
        node=study('/'+record['component'])
        key='maxAt%dNm'%T
        assert node.GetAttribute('study:'+key).Get()==float(record[key])==max(float(r[record['station']]) for r in base)
        if record['component'].endswith('Shafts'):
            assert node.GetAttribute('study:bias75At%dNm'%T).Get()>float(record[key])
    for r in base:
        comp=next(x for x in rows('awd_loads') if float(x['clutch_demand_Nm'])==T and x['gear']==r['gear'] and x['front_fraction']==r['front_fraction'])
        assert comp['coupling_and_tube_Nm']==r['coupling_Nm'] and comp['rear_heavy_61pct_Nm']==r['rear_61pct_Nm']
        assert float(comp['listing_minus_demand_Nm'])==1300-T
    angle=next(r for r in data('shafts')['first_gear_loads'] if r['crank_Nm']==T)
    assert round(max(float(r['rear_61pct_Nm']) for r in base),2)==angle['rear_high_61pct_0pct_front_Nm']
    assert round(max(float(r['front_equal_Nm']) for r in base),2)==angle['front_equal_40pct_front_Nm']
    heat=study('/Coupling').GetAttribute('study:kWAt100rpmF40First%d'%T).Get()
    assert math.isclose(heat,T*(42/11)*.4*math.pi/300,abs_tol=1e-6)
assert len(rows('coupling'))==486 and len(rows('shafts'))==72
assert len(Path('ui.log').read_text().splitlines())==46
links=set(re.findall(r'href="([^"]+)"',Path('page.in').read_text()))
for page in Path('.').glob('*.md'):links.update(re.findall(r'\]\(([^)]+)\)',page.read_text()))
local=[link for link in links if not link.startswith(('http','#')) and link!='SHA256SUMS']
local+=list({r['report'] for r in rows('upgrades')})
for link in local:assert Path(unquote(urlparse(link).path)).is_file(),link
print('Checked',len(local),'local links, 9 component records, both GT loads, release block, clutch contacts, motion and induction reports.')
