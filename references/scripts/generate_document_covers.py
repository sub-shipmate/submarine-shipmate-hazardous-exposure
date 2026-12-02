#!/usr/bin/env python3
"""Generate first-page JPEGs for already archived public PDFs only. Requires Poppler (pdftoppm)."""
from pathlib import Path
import csv, subprocess, sys
ROOT=Path(__file__).resolve().parents[2]
REFS=ROOT/'references'
def rows(path):
    with path.open(newline='',encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def documents():
    for r in rows(REFS/'reference-manifest.csv'):
        if r.get('archive_path'): yield ROOT/r['archive_path'] if r['archive_path'].startswith('references/') else REFS/r['archive_path']
    for r in rows(REFS/'pact-tera/source-register.csv'):
        if r['publication_status']=='archive': yield REFS/'pact-tera/pdfs'/r['uploaded_filename']
def cover(pdf):
    return ROOT/'assets/document-covers'/pdf.relative_to(REFS).with_suffix('.jpg')
def main():
    for pdf in documents():
        dest=cover(pdf)
        if '--check' in sys.argv:
            if not dest.is_file() or not dest.stat().st_size: raise SystemExit(f'Missing cover: {dest}')
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-scale-to','480','-jpeg','-jpegopt','quality=82',str(pdf),str(dest.with_suffix(''))],check=True)
    print('Document covers: PASS' if '--check' in sys.argv else 'Document covers generated')
if __name__=='__main__': main()
