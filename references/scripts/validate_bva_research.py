#!/usr/bin/env python3
import csv,re,subprocess,sys,datetime
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with (root/'pact-tera/appeals-research.csv').open(encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
ids=set()
for x in rows:
 assert x['issue_id'] not in ids;ids.add(x['issue_id'])
 assert re.fullmatch(r'A?\d{8}',x['citation_number'])
 datetime.date.fromisoformat(x['decision_date'])
 assert re.fullmatch(r'https://www\.va\.gov/vetapp\d+/Files\d+/'+x['citation_number']+r'\.txt',x['official_url'])
 assert x['outcome'] in {'Granted','Denied','Remanded','Readjudication denied','Other'}
 assert x['tera_conceded'] in {'Yes','No','Not explicit'}
 assert x['privacy_reviewed']=='yes' and re.fullmatch('[a-f0-9]{64}',x['source_sha256'])
 assert all(x[k].strip() for k in ['condition','medical_rationale','lesson_learned','decision_basis','exposure_confirmed'])
 assert x['outcome']!='Remanded' or x['remand_reason']
subprocess.run([sys.executable,str(root/'scripts/generate_bva_index.py'),'--check'],check=True)
print(f'BVA validation OK: {len(rows)} issues')
