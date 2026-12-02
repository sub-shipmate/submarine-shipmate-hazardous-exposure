#!/usr/bin/env python3
"""Local-only BVA collection. Explicit URL inputs; no search crawling."""
import argparse, datetime, hashlib, re, sqlite3, time, urllib.request, urllib.error, tarfile
from pathlib import Path
URL=re.compile(r'https://www\.va\.gov/vetapp\d+/Files\d+/(A?\d{8})\.txt',re.I)
FOOT=re.compile(r'20\.1303|nonprecedential',re.I)
def decode(b):
    try: return b.decode('utf-8-sig').replace('\r\n','\n')
    except UnicodeDecodeError: return b.decode('cp1252').replace('\r\n','\n')
def inspect(b,c):
    t=decode(b); m=re.search(r'^Citation Nr:\s*(\S+)',t,re.M); d=re.search(r'^Decision Date:\s*(\d{2}/\d{2}/\d{2})',t,re.M)
    if not m or m[1]!=c or not d or not FOOT.search(t): raise ValueError('Missing matching citation, date or footer')
    return t,datetime.datetime.strptime(d[1],'%m/%d/%y').date().isoformat()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',type=Path,default=Path.home()/'github/bva-research'); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('add-urls');a.add_argument('files',nargs='+',type=Path)
    a=sub.add_parser('download');a.add_argument('--limit',type=int,default=20);a.add_argument('--delay',type=float,default=5)
    sub.add_parser('import-existing');a=sub.add_parser('search');a.add_argument('query');sub.add_parser('stats');a=sub.add_parser('export');a.add_argument('output',type=Path)
    args=p.parse_args(); root=args.archive.resolve(); repo=Path(__file__).resolve().parents[2]
    if root==repo or repo in root.parents: p.error('Archive must be outside public repository')
    root.mkdir(parents=True,exist_ok=True);raw=root/'raw';norm=root/'normalized';raw.mkdir(exist_ok=True);norm.mkdir(exist_ok=True)
    db=sqlite3.connect(root/'bva_research.sqlite3');db.execute('CREATE TABLE IF NOT EXISTS sources (citation TEXT PRIMARY KEY,url TEXT NOT NULL)');db.execute('CREATE TABLE IF NOT EXISTS documents (citation TEXT PRIMARY KEY,date TEXT,sha256 TEXT)');db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS fulltext USING fts5(citation UNINDEXED,body)')
    def urls(files):
        for f in files:
            for m in URL.finditer(f.read_text(encoding='utf-8')):
                old=db.execute('SELECT url FROM sources WHERE citation=?',(m[1],)).fetchone()
                if old and old[0]!=m[0]: raise ValueError('Conflicting URL for '+m[1])
                db.execute('INSERT OR IGNORE INTO sources VALUES (?,?)',(m[1],m[0]))
        db.commit()
    def index(f):
        b=f.read_bytes();c=f.stem;t,d=inspect(b,c);h=hashlib.sha256(b).hexdigest();old=db.execute('SELECT sha256 FROM documents WHERE citation=?',(c,)).fetchone()
        if old and old[0]!=h: raise ValueError('Original changed: '+c)
        (norm/f.name).write_text(t,encoding='utf-8');db.execute('INSERT OR REPLACE INTO documents VALUES (?,?,?)',(c,d,h));db.execute('DELETE FROM fulltext WHERE citation=?',(c,));db.execute('INSERT INTO fulltext VALUES (?,?)',(c,t));db.commit()
    if args.cmd=='add-urls': urls(args.files)
    elif args.cmd=='import-existing':
        urls([f for f in [root/'bva-urls-combined.txt',root/'bva-urls.txt'] if f.exists()]);bad=0
        for f in sorted(raw.glob('*.txt')):
            try: index(f)
            except (ValueError,UnicodeError) as e: print(f'REJECT {f.name}: {e}');bad+=1
        if bad: raise SystemExit(1)
    elif args.cmd=='download':
        if args.limit<1 or args.delay<5: p.error('Positive limit and delay >=5 seconds required')
        count=0
        for c,u in db.execute('SELECT citation,url FROM sources ORDER BY citation').fetchall():
            f=raw/(c+'.txt')
            if f.exists(): index(f);continue
            if count>=args.limit: break
            if count: time.sleep(args.delay)
            count+=1;print('Downloading',u,flush=True)
            try:
                with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'ShipmateBVAResearch/1.0'}),timeout=20) as resp:
                    if not URL.fullmatch(resp.geturl()) or resp.geturl()!=u: raise ValueError('Unexpected redirect')
                    b=resp.read(5_000_001)
                    if len(b)>5_000_000: raise ValueError('Size limit exceeded')
                inspect(b,c);tmp=f.with_suffix('.part');tmp.write_bytes(b);tmp.replace(f);index(f)
            except (OSError,ValueError,UnicodeError) as e: raise SystemExit(f'Stopped at {c}: {e}. Respect any server restrictions before retrying.')
    elif args.cmd=='search':
        for c,d in db.execute('SELECT documents.citation,date FROM fulltext JOIN documents ON fulltext.citation=documents.citation WHERE fulltext MATCH ? ORDER BY date DESC',(args.query,)): print(c,d)
    elif args.cmd=='export':
        output=args.output.resolve()
        if output==repo or repo in output.parents: p.error('Export must be outside repository')
        docs=db.execute('SELECT citation,sha256 FROM documents ORDER BY citation').fetchall();links=[];checks=[]
        for c,h in docs:
            f=raw/(c+'.txt');assert hashlib.sha256(f.read_bytes()).hexdigest()==h;checks.append(f'{h}  raw/{c}.txt');u=db.execute('SELECT url FROM sources WHERE citation=?',(c,)).fetchone()
            if u: links.append(u[0])
        import io
        with tarfile.open(output,'x:gz') as tar:
            for c,h in docs: tar.add(raw/(c+'.txt'),arcname=f'raw/{c}.txt')
            for name,lines in [('SHA256SUMS.txt',checks),('bva-urls-combined.txt',links)]:
                b=('\n'.join(lines)+'\n').encode();info=tarfile.TarInfo(name);info.size=len(b);tar.addfile(info,io.BytesIO(b))
        print(output)
    print('Indexed decisions:',db.execute('SELECT count(*) FROM documents').fetchone()[0],'; known URLs:',db.execute('SELECT count(*) FROM sources').fetchone()[0])
if __name__=='__main__': main()
