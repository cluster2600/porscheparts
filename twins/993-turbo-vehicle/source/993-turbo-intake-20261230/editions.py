"""Recheck the 180 cases in a second Porsche edition without including either PDF in the model."""
import csv
import re
import subprocess
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

reference=Path('../993-turbo-calibration-20261229/pet_gaps.csv')
if __name__=='__main__':
    catalogue=Path(sys.argv[1])
    assert sha256(catalogue.read_bytes()).hexdigest()=='5af146705620b21b6cdff3b23d6216f7e780254b89361d57e3a2ca88d3f1d9fb'
    pages=subprocess.check_output(['pdftotext','-layout',str(catalogue),'-'],text=True).split('\f')
    plates=defaultdict(list)
    for i,p in enumerate(pages,1):
        m=re.search(r'993\s+1998\s+\d+\s+\d+\s+(\d{3}-\d{2})',p[:900])
        if m: plates[m[1]].append((i,re.sub(r'\s+','',p)))
    with reference.open() as src, open('edition_check.csv','w',newline='') as dest:
        out=csv.writer(dest)
        out.writerow(['pet_row','plate','part_number','pdf_2010_same_plate_pages','pf_hits'])
        for r in csv.DictReader(src):
            if r['status']!='detail':continue
            plate=r['plate']
            part=r['part_number']
            assert plates[plate] and part
            hits=[str(i) for i,s in plates[plate] if part in s]
            out.writerow([r['pet_row'],plate,part,' '.join(hits),r['pf_hits']])
