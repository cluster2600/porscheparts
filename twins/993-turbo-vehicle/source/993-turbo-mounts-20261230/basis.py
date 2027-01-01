"""Pin the external evidence before creating any display geometry."""
from pathlib import Path
import csv, json, hashlib, os

here = Path(__file__).resolve().parent
repo = here.parents[1]
study = here.parent / "993-turbo-intake-20261230"
contract = repo / "twins/993-engine-mount-system-f0/interface-contract.json"
manual = here.parent/"993-turbo-estimates-20261229/review/workshop-III.pdf"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with p.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def save(name,d):
    (here/name).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
def table(name,data):
    with (here/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)

def audit():
    pet = Path(os.environ["TWIN_993_PET"])
    assert sha(contract)=="b2974142e7053df6d63875f7968630158c97c130eb84cda56b9f17491ad0ca30"
    c=json.loads(contract.read_text())
    assert c['variant']=='993_Turbo' and not c['functional_geometry_produced']
    joints=c['interfaces']
    assert len(joints)==6 and joints['bracket_to_engine']['attachment_sites'] is None
    assert all(j[k] is None for j in joints.values() for k in ['centres_mm','axes','bore_diameters_mm','mating_faces','datums','tolerances','measurement_evidence'])
    group=[x for x in rows(Path(os.environ['TWIN_993_BOM'])) if x['page']=='116' and x['plate']=='109-00' and 1459<=int(x['bom_id'])<=1466]
    assert [r['part_number']for r in group]==['99311502153','99311510352','90007504002','90007551701','N0110106','N10155210','99337504905','90037805509']
    assert [int(x['qty'])for x in group]==[1,1,4,4,4,4,2,4]
    points={x['point']+x['side']:x for x in rows(study/'mounts.csv') if x['point'] in ('P16','P22')}
    for label,width in [('P16',748),('P22',640)]:
        assert float(points[label+'L']['y_mm'])-float(points[label+'R']['y_mm'])==width
        assert points[label+'L']['status']=='estimate'
    a=json.loads((study/'vehicle.json').read_text())
    assert a['engine_measured_transform'] is None
    assert sha(study/'Vehicle.usdc')=='4f044fa70405f4b67510097ca12b75190159e3c8f9d42deff217e46417fd5f57'
    out=dict(variant='MY97 Swiss reference M64/60 G64.51',parts=c['parts'],
             load_path=['crankcase','bracket 18','carrier 17','left and right mounting 21','body'],
             controlling_contract=c['status'],interfaces=joints,
             certified_fit=False,manufacturing_authorized=False,dynamics_authorized=False,
             hardware_pet=group,
             body_reference_spans_mm=dict(P16=[748,1],P22=[640,1]),
             drawing_scope='Workshop III 5-9 and 5-11. Body reference spans only. No Turbo mounting interface measurements.',
             current_study_points=points,engine_study_translation_mm=a['engine_translation_estimate_mm'],
             sha256={p.name:sha(p)for p in [contract,pet,manual,study/'Vehicle.usdc',study/'mounts.csv']})
    save('evidence.json',out)
    print('Six independent measurement records retained. Physical fit and dynamic release blocked.')
if __name__=='__main__': audit()
