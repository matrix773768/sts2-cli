"""Paths and read-only historical controls for FRONTIER-2. Run with python -B."""
from pathlib import Path
import sys, os, subprocess, shutil, csv, hashlib, time, json, collections, statistics, datetime, itertools, math, gzip
from fractions import Fraction as F
E=Path(__file__).resolve().parent
R=E.parents[1]
D=R/'docs'/E.name
W=R.parent/E.name
OLD=E.parent/'combat-frontier-1'
DOC=R/'docs'/OLD.name
AW=R.parent/OLD.name
TOOL=R.parent/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin'
HEAD='5554f49059d380bb5e0c9a1013ab783b39c5ba47'
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while block:=f.read(1048576):h.update(block)
    return h.hexdigest()
def rows(p):
    with p.open('r',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(p,lst):
    lst=list(lst);assert lst,p
    with p.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(lst[0]),lineterminator='\n')
        w.writeheader();w.writerows(lst)
def read(p):return json.loads(p.read_text('utf8'))
def dump(p,z):p.write_text(json.dumps(z,ensure_ascii=False,indent=2)+'\n','utf8')
def free():return shutil.disk_usage(R).free
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def ready(start=True):
    assert __debug__ and free()>(75 if start else 72)*10**9
    W.mkdir(exist_ok=True)
    assert not (W/'closed.json').exists()
def lock(label,plan,extra=()):
    ready()
    path=D/(label+'.json')
    assert not path.exists()
    files=[*sorted(E.glob('*.py')),*sorted(E.glob('*.rs')),*sorted(E.glob('*.inc')),*extra]
    data={str(x.relative_to(R.parent)).replace('\\','/'):digest(x) for x in files}
    dump(path,dict(base=HEAD,utc=now(),free=free(),plan=plan,sha256=data))
    print(label,digest(path))
def roots(i,a):
    n=4 if i>=5 else 3
    j=(0,4,7,19)[i-5] if i>=5 else i
    rs=[x for x in rows(R/'docs'/f'combat-optimal-{n}'/'ROOTS.csv') if int(x['i'])==j and int(x['a'])==a]
    assert rs and sum(F(x['weight'])for x in rs)==1,(i,a)
    assert all(x['status']=='EXACT' and x['lower']==x['upper'] for x in rs)
    return rs
def ref(i,a):return sum(F(r['lower'])*F(r['weight'])for r in roots(i,a))
def health(i,a):return ','.join(x['root'].split('.')[1]for x in roots(i,a))
def checkold():
    import zipfile
    ready()
    count=0
    for loc,manifest in ((R,DOC/'SHA256SUMS'),(AW,AW/'evidence.sha256'),(R.parent/'CombatLab25',R.parent/'CombatLab25/COMBAT-FRONTIER-1-LIGHT.sha256')):
        for line in manifest.read_text('utf8').splitlines():
            h,k=line.split(None,1)
            assert digest(loc/k)==h,(k,h,digest(loc/k))
            count+=1
    with zipfile.ZipFile(AW/'evidence.zip') as z:
        assert z.testzip() is None
        for k in ('L-roots.csv','X-roots.csv','L-cuts.csv','X-cuts.csv'):
            [file]=[f for f in z.namelist() if Path(f).name==k]
            assert z.read(file)==(AW/k).read_bytes()
    out=[]
    for c,(i,a) in enumerate([(2,k)for k in (2,5,3,4)]+[(j,k)for j in (5,6) for k in (0,7,10)],20):
        l=c<24
        v='L' if l else 'X'
        points=rows(AW/(v+'-roots.csv'))
        cuts=rows(AW/(v+'-cuts.csv'))
        hp=roots(i,a)
        rs=[]
        changes=[]
        for x in hp:
            h=x['root'].split('.')[1]
            if l:
                [sel]=[y for y in rows(DOC/'KEY.csv')if int(y['cell'])==c and y['hp']==h and y['selected']=='1']
                mode='K'+sel['pick']
            else:mode='A2'
            def match(y):return int(y['cell'])==c and y['hp']==h and int(y['budget'])==(6 if l else 7) and y['mode']==mode
            [p]=[y for y in points if match(y)]
            cut=[y for y in cuts if match(y)]
            assert sorted(int(y['depth'])for y in cut)==([12,16] if l else [22,25])
            assert all(float(y['resid'])==0 and abs(float(y['ref_error']))<1e-10 for y in cut)
            assert p['weight']==x['weight'] and float(p['unfinished'])==0
            f=F(p['loss'])-F(x['lower']);assert f>=0
            if l:assert abs(float(f)-float(sel['sim']))<1e-10
            changes.append(abs(float(cut[1]['loss'])-float(cut[0]['loss'])))
            rs.append(f*F(x['weight']))
        opt=ref(i,a)
        val=sum(rs)+opt
        [y]=[r for r in rows(DOC/('RESULTS-'+v+'.csv'))if int(r['cell'])==c and r['mode']==('A1' if l else 'A2') and int(r['budget'])==(6 if l else 7)]
        assert abs(float(y['ref'])-float(opt))<1e-9
        if not l:assert abs(float(y['loss'])-float(val))<1e-9
        out.append(dict(cell=f'F{c}',enemy=hp[0]['enc'],deck=hp[0]['deck'],method='sim6'if l else 'A2-7',n=len(hp),opt=float(opt),J=float(val),R=float(sum(rs)),unfinished=0,depth_change=max(changes)))
    save(D/'HISTORY.csv',out)
    print(count,'hashes',sum(x['R']for x in out[:4]),sum(x['R']for x in out[4:]))
    for r in out:print(r['cell'],r['opt'],r['J'],r['R'])
    for k,j in ((2,3),(5,6),(8,9)):print([out[k][f]-out[j][f]for f in ('opt','J','R')])
    files=[Path.home()/'Downloads'/name for name in ('COMBAT-FRONTIER-2-NIGHT.md','frontier2-addendum.md')]
    dump(D/'INTAKE.json',dict(start='2026-12-30T16:02:46Z',deadline='2026-12-31T02:02:46Z',utc=now(),base=HEAD,verified=count,space=free(),sha256={p.name:digest(p) for p in files+[AW/'evidence.zip',DOC/'SHA256SUMS',AW/'bundle/COMBAT-FRONTIER-ARCHITECTURE.md']}))
if __name__=='__main__':checkold()
