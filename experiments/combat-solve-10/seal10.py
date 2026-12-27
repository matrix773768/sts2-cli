"""Close only this run. Verify the local artifact and all indexed external evidence."""
from base10 import *
from datetime import datetime
from zipfile import ZipFile, ZIP_DEFLATED
from collections import Counter
from statistics import mean
import shutil, subprocess, re, xml.etree.ElementTree as ET

KIT=Path('C:/Users/31830/Downloads/COMBAT-SOLVE-10.zip')
PACKAGE=ROOT.parent/'COMBAT-SOLVE-10-results.zip'
FOLDERS=('kit','admission','pilot','first','diag','trial','small','costs','rejected','match','matched','curve',
         'hosts','cold','observed','trace','later','later_first','mask','neural','wide')
def git(*args):
    return subprocess.check_output(['git','-C',ROOT,*args]).decode('utf8').strip()
def normal(p):return p.read_bytes().replace(b'\r\n',b'\n')
def lightweight():
    files={}
    for base in (DOC,HERE):
        for p in sorted(base.rglob('*')):
            if not p.is_file():continue
            assert p.resolve()==p and p.stat().st_size<2000000
            assert p.suffix in ('.py','.rs','.lock','.toml','.md','.svg','.csv','.json','.txt') or p.name=='.gitattributes',p
            files[p.relative_to(ROOT).as_posix()]=normal(p)
    return files
def private():
    files=[EXE,OUT/'target/release/examples/probe.exe']
    for folder in FOLDERS:
        files.extend(p for p in (OUT/folder).rglob('*')if p.is_file())
    files.extend(p for p in OUT.iterdir() if p.is_file() and p.name not in ('local.lock','receipt.json','index.json'))
    assert all(p.resolve()==p and OUT in p.parents for p in files)
    return {p.relative_to(OUT).as_posix():[p.stat().st_size,hashfile(p)] for p in sorted(files)}
def monitor():
    data=[];faults=[];logs=sorted(OUT.glob('watch-*.jsonl'))
    for p in logs:
        args,*events,end=map(json.loads,p.read_text().splitlines())
        assert events and all(e['decision']=='GO' and not e['breach']for e in events)
        assert events[-1]['phase']=='end' and events[-1]['snapshot']['job']['active']==0
        if end['exit']:faults.append(args)
        data.extend(events[-1]['minutes'].values())
    return dict(jobs=len(logs),nonzero=faults,active_at_exit=0,holds=0,
        min_free=min(min(row['free'].values())for row in data),
        min_ram=min(row['ram']for row in data),peak_commit_fraction=max(row['commit']for row in data),
        peak_job=max(row['peak']for row in data))
def confirm():
    assert __debug__
    s=load('start.json')
    assert hashfile(KIT)==s['kit']
    for line in (OUT/'kit/SHA256SUMS').read_text().splitlines():
        value,name=line.split()
        assert hashfile(OUT/'kit'/name)==value
    assert hashfile(EXE)==load('matched/lock.json')['binary']==load('curve/lock.json')['binary']
    assert not (OUT/'hold').exists()
    counts=Counter(load(DOC/'REVIEW.json'))
    counts.update(load(DOC/'RATIONAL.json')['diagnostic'])
    stats=load(DOC/'COLD.json')
    assert counts['results']==len(csvread(DOC/'PAIRS.csv'))==sum(t['results']for t in stats.values())
    assert counts['repeat']==len(csvread(DOC/'REPEATS.csv'))==sum(t.get('repeat',0)for t in stats.values())
    assert counts['actions']==sum(t['actions']for t in stats.values())
    for name in ['trial','matched','curve']:
        lock=load(name+'/lock.json')
        assert lock==load(DOC/(name.upper()+'-LOCK.json'))
        assert lock['frozen']==hashfile(Z/'build/end8/service.exe')
        assert lock['weights']==hashfile(DOC/'WEIGHTS.txt')
        if name!='trial':
            assert hashfile(DOC/'DESIGN.md')==lock['protocol']
            for path,h in lock['code'].items():assert hashfile(HERE/path)==h,path
        for i,r in enumerate(lock['sample'][1:],1):
            assert hashfile(OUT/name/(str(i)+'.gz'))==load(f'cold/{name}/{i}.gz')['sha']
    assert len(csvread(DOC/'PREFIX.csv'))==63
    assert len(csvread(DOC/'NN-CONTROL.csv'))==84
    assert (DOC/'WIDE.csv').exists() and (DOC/'LATER.csv').exists()
    for p in DOC.glob('*.svg'):ET.parse(p)
    for p in DOC.glob('*.csv'):
        rows=csvread(p)
        assert rows and all(None not in r for r in rows),p
    for path,buf in lightweight().items():
        p=ROOT/path
        if p.suffix=='.py':compile(buf,str(p),'exec')
        if p.suffix=='.md':
            for target in re.findall(r'\]\(([^)]+)\)',buf.decode('utf8')):
                dest=target.split('#')[0]
                if p.parent==DOC and dest=='RECEIPT.json' and not (OUT/'receipt.json').exists():
                    continue  # Written only after the preflight, required on both verification passes.
                assert not dest or (p.parent/dest).is_file(),(p,dest)
    return counts

def prepare(close=False):
    s=load('start.json')
    assert git('rev-parse','HEAD')==s['head'] and git('branch','--show-current')=='research/m1-rep-9d2a'
    assert git('rev-parse','3020494^{commit}')=='3020494ef73272f0a92622a038e923388bf17331'
    counts=confirm()
    watch=monitor()
    index=private()
    files=lightweight()
    assert not PACKAGE.exists()
    assert not (OUT/'receipt.json').exists() and not (DOC/'RECEIPT.json').exists()
    assert watch['min_free']>75*10**9
    print(watch,counts,len(index),sum(v[0] for v in index.values()),len(files))
    if not close:return
    manifest=store('index.json',index)
    now=datetime.now().astimezone().replace(microsecond=0)
    receipt=dict(start=s,closed=now.isoformat(),seconds=int((now-datetime.fromisoformat(s['start'])).total_seconds()),
        final_free=shutil.disk_usage(OUT).free,monitor=watch,rows=counts,
        branch=git('branch','--show-current'),solver=hashfile(EXE),r=load('matched/lock.json')['frozen'],
        inputs=hashfile(OUT.parents[1]/'combat-tail-lab/public.gz'),old_commit='3020494ef73272f0a92622a038e923388bf17331',
        dev_only=True,output=OUT.relative_to(ROOT.parent).as_posix(),private_index=manifest,
        private_files=len(index),private_bytes=sum(v[0] for v in index.values()),
        files_lf={name:sha(buf) for name,buf in files.items()})
    seal=store(DOC/'RECEIPT.json',json.dumps(receipt,ensure_ascii=False,indent=2).encode()+b'\n')
    store('receipt.json',dict(index=manifest,light=seal,stamp=receipt['closed']))
    print('receipt',seal,receipt['seconds'],receipt['final_free'])
def check():
    receipt=load(DOC/'RECEIPT.json')
    cover=load('receipt.json')
    assert hashfile(DOC/'RECEIPT.json')==cover['light']
    assert hashfile(OUT/'index.json')==cover['index']==receipt['private_index']
    assert private()==load('index.json') and monitor()==receipt['monitor']
    assert confirm()==receipt['rows']
    files=lightweight()
    assert {n:sha(buf) for n,buf in files.items() if not n.endswith('/RECEIPT.json')}==receipt['files_lf']
    return files
def package(write=False):
    files=check()
    if write:
        listing=git('ls-files','--stage','--','docs/combat-solve-10','experiments/combat-solve-10').splitlines()
        assert len(listing)==len(files)
        for line in listing:
            mode,oid,stage,name=line.split()
            buf=files[name]
            assert stage=='0' and hashlib.sha1(f'blob {len(buf)}\0'.encode()+buf).hexdigest()==oid,name
        sums=''.join(f'{sha(v)}  {n}\n'for n,v in sorted(files.items()))
        with ZipFile(PACKAGE,'x',compression=ZIP_DEFLATED,compresslevel=9)as z:
            for name,buf in files.items():z.writestr(name,buf)
            z.writestr('SHA256SUMS',sums)
    with ZipFile(PACKAGE)as z:
        assert z.testzip() is None and set(z.namelist())==set(files)|{'SHA256SUMS'}
        for name,buf in files.items():assert z.read(name)==buf
        for pair in z.read('SHA256SUMS').decode().splitlines():
            h,n=pair.split()
            assert h==sha(files[n])
    print('verified',len(files),PACKAGE.stat().st_size,hashfile(PACKAGE),shutil.disk_usage(OUT).free)
if __name__=='__main__':
    cmd=sys.argv[1]
    assert cmd in ('dry','close','package','check')
    if cmd in ('dry','close'):prepare(cmd=='close')
    else:package(cmd=='package')
