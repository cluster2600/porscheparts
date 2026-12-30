"""Private component-finding index. PET line text remains candidate evidence."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import re
import subprocess

HERE=Path(__file__).resolve().parent
PET=Path.home()/'Documents/993-Turbo-Restomod-Research/2026-10-02-multilingual/missions/11-en-data/assets/pet-993-en.pdf'
PF=HERE.parent/'993-turbo-20261226/body/pf-all.csv'
for path,digest in [(PET,'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa'),
                    (PF,'9f2d154c4d112ccaae8bc1d15a88f97237399a9c7424f8f2253f093ea58c50a5')]:
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('Check changed source '+path.name)

groups=('1','2','301-00','301-05','403-01','403-02','403-03','403-04',
        '801-15','801-25','807-15','813-15','813-20','901-','902-','903-','906-','907-')
with PF.open() as f:
    refs=Counter((r['figure'].removesuffix('R'),''.join(r['number'].split())) for r in csv.DictReader(f))

def classify(model,context,description):
    m=model.upper().replace('M.64','M64')
    turbo=r'\bTURBO\b|M64\.(?:\d\d/)*60\b|G64\.51\b'
    other=r'\bCARRERA\b|M64\.(?!60\b)|G(?:50|64)\.(?!51\b)|\bTARGA\b|\bCABRIO\b'
    if re.search(r'\bNOT (?:FOR )?TURBO\b',description.upper()):
        return 'other_explicit'
    if re.search(turbo,m) or ('M64.' in m and re.search(r'/60\b',m)):
        return 'mixed' if re.search(other,m) else 'turbo_explicit'
    if re.search(other,m):
        return 'other_explicit'
    if re.search(turbo,context) or re.search(other,context) or 'Turbocharger' in context:
        return 'mixed'
    return 'unspecified'

pages=subprocess.check_output(['pdftotext','-layout',str(PET),'-'],text=True).split('\f')
rows=[]
counts=Counter()
prev=None
for page,p in enumerate(pages,1):
    if 'Part Number' not in p or 'Illustration:' not in p:continue
    lines=p.splitlines()
    plate=lines[0].split()[-1]
    if not plate.startswith(groups):continue
    counts[page]=0
    if prev!=plate:
        context=[]
        row=None
    prev=plate
    header=lines[4]
    a,b,c,d,e=[header.index(k) for k in ['Part','Description','Remark','Qty','Model']]
    for j,line in enumerate(lines[5:],5):
        # On page 350 Poppler shifts the columns mid-table and joins position 9 to 901.
        if page==350 and j>=35:
            b=26
            if line.startswith('      9901 '):line=line.replace('9901 ','9 901 ',1)
        if 'Kat 017' in line or not line.strip():continue
        # Poppler shifts some part numbers left. Only the prefix up to Description is positional.
        prefix=' '.join(line[:b].split())
        desc,remark,qty,model=[s.strip() for s in (line[b:c],line[c:d],line[d:e],line[e:])]
        if prefix:
            match=re.fullmatch(r'(?:(\(?\d{1,3}[A-Z]?\)?|-|>>)(?: |$))?(?:([A-Z0-9]{1,3} \d{2,3} \d{3}(?: [A-Z0-9]{1,2})?(?: [A-Z0-9]{3})?|-)(?: ([A-Z][a-z]))?)?',prefix)
            if not match: raise ValueError((page,line))
            pos,number,shift=match.groups()
            if shift:desc=shift+desc
            number=(number or '').replace(' ','').strip('-')
            row=dict(page=page,plate=plate,position=pos or '',part_number=number,description=desc,
                     remark=remark,qty=qty,model=model,evidence='',pf_hits=refs[plate,number] if number else 0,
                     plate_context=' '.join(context))
            rows.append(row)
            counts[page]+=1
        elif row is None:
            context.append(' '.join(line.split()))
        else:
            for field,value in [('description',desc),('remark',remark),('model',model)]:
                if value:row[field]=(row[field]+' '+value).strip()
            if qty:row['remark']=(row['remark']+' [continuation qty '+qty+']').strip()
for row in rows:
    row['evidence']=classify(row['model'],row['plate_context'],row['description'])
assert len(counts)==121 and min(counts.values())>0 and len(rows)==2897
assert all(row['description'] for row in rows if row['part_number'])
for pg,part,qty,status in [(33,'99310096460','1','turbo_explicit'),(54,'99310540902','6','mixed'),
        (55,'99310541952','6','turbo_explicit'),(67,'96410701114','1','unspecified'),
        (106,'99311033053','1','mixed'),(144,'99312301352','1','mixed'),
        (580,'99310700553','1','turbo_explicit')]:
    [check]=[r for r in rows if r['page']==pg and r['part_number']==part]
    assert check['evidence']==status and check['qty']==qty and check['pf_hits']>0
assert sum(bool(r['pf_hits']) for r in rows)==2486
print('Pages',len(counts),'plates',len(set(r['plate'] for r in rows)),'rows',len(rows),'numbers',sum(bool(r['part_number']) for r in rows))
print(Counter(r['evidence'] for r in rows))
print('same-plate PF',sum(bool(r['pf_hits']) for r in rows))
with (HERE/'pet.csv').open('w',newline='') as file:
    writer=csv.DictWriter(file,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
