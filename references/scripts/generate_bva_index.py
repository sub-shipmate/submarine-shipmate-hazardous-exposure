#!/usr/bin/env python3
import csv,json,argparse
from pathlib import Path
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
with (root/'pact-tera/appeals-research.csv').open(encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
assert all(x['privacy_reviewed']=='yes' for x in rows), 'Unreviewed record'
text=json.dumps(rows,ensure_ascii=False,indent=2)+'\n'
p=root/'bva-decisions/decisions.json'
if args.check: assert p.read_text()==text,'Stale BVA index'
else: p.write_text(text,encoding='utf-8')
print('BVA index OK')
