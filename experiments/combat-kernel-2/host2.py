"""Private experiment roots. Never grant write paths to historical runs."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1];K1=HERE.parent/'combat-kernel-1';D1=HERE.parent/'combat-deep-lethal-1'
sys.path.insert(0,str(K1))
import common25 as base
from common25 import *
OLD=K;DEEP=DL;K=L/'combat-kernel-2/run01'
base.DL=base.K=K
KIT=W/'CombatLab25/kit/COMBAT-KERNEL-2'
docs=REPO/'docs/combat-kernel-2'
import bench25 as bb
bb.K=K
bb.ARMS.update(V=('N2816m28',35),H=('N2816m28',99))
def exe(label):
    p=OLD if label=='legacy' else DEEP if label in ('e2','e3','e4')else K
    return read(p/'build'/('fast'if label=='legacy'else label)/'meta.json')['binary']
def prepare(tag,label,**kw):
    assert tag.isalnum()
    p=K/tag;spec=dict(label=label,version=exe(label),**kw)
    if not p.exists():prep(p,spec['version'],spec)
    else:assert spec=={k:v for k,v in read(p/'start.json').items()if k!='at'}
    return p
def strict(a,b):
    if not pair_eq(a,b):return False
    for l,r in zip(a['world']['search_log'],b['world']['search_log'],strict=True):
        for k in ('nplan',):
            def unprofile(x):
                if type(x)==dict:return {i:unprofile(v)for i,v in x.items()if i not in ('micro','hv','timing','ns','time')and not i.endswith(('_ns','_us','_s'))}
                if type(x)==list:return [unprofile(y)for y in x]
                return x
            if unprofile(l.get(k))!=unprofile(r.get(k)):return False
    return True
def screen():
    # only published partition metadata, never screened labels or any retained result
    pools=read(DEEP/'open.json')['groups']
    def members(tag):
        f=DEEP/(tag+'.gz')
        assert fh(f)==pools[tag][0]
        keys={r['world_key']for r in read(f)}
        assert len(keys)==pools[tag][2]
        return keys
    reserved=members('eligible')|members('whole')
    development=members('dev');assert not development & reserved
    return reserved,development
def backroots():
    return read(DEEP/'devscan/roots.gz')+read(DEEP/'additional/roots.gz')
BACK=[('scout','25-0-0'),('scout','19-0-0'),('ladders','34-3-3'),('ladders','61-1-2'),('extended','131-0-0'),('six','69-0-6'),('six','129-0-6'),('scout','35-0-0'),('scout','35-0-2'),('extended','120-0-0'),('six','67-0-6'),('six','156-0-6')]
def ancestor(*args):
    return subprocess.check_output(['git','-C',str(REPO),*args]).decode('utf8').strip()
def opening():
    assert not K.exists()
    at=ensure(12e9)
    assert ancestor('rev-parse','HEAD').startswith('a62b9fae')
    assert ancestor('rev-parse','HEAD^').startswith('6e655ef2')
    assert read(R/'experiments/storage-4/receipt.json')['seal']==fh(W/'storage-4/closed.json')
    refs={}
    for path in [K1,D1]:
        doc=REPO/'docs'/path.name
        for ln in (doc/'SHA256SUMS.txt').read_text('utf8').splitlines():
            digest,rel=ln.split('  ');assert fh(REPO/rel)==digest,rel
        spec=read(path/'manifest.json')
        for obj in spec['files'].values():assert fh(A/obj['path'])==obj['sha256']
        refs[path.name]=[fh(doc/'SHA256SUMS.txt'),fh(path/'manifest.json')]
    pre=nf.runtime('n12')
    assert pre==read(OLD/'open.json')['runtime']
    for label in ('legacy','e2','e3','e4'):
        ref=exe(label);assert fh(A/ref['path'])==ref['sha256']
    pool,rows=panel()
    reserved,historical=screen()
    old={v['world_key']for v in read(OLD/'pilot.gz')}
    extra={backroots()[int(n.split('-')[0])]['row']['world_key'] for _,n in BACK}
    assert extra<=historical
    allowed=[r for r in rows if r['world_key']not in reserved]
    pilots=old|extra
    # Balance all eight panels, reserving scarce donor clusters. Choices use only keys and room counts.
    def counts(keys):return Counter(cell(r)for r in allowed if r['world_key']in keys)
    pops={r['world_key']for r in allowed}
    stock=counts(pops)
    by={m:counts({m})for m in pops}
    while True:
        got=counts(pilots)
        if all(got[c]>=8 for c in stock):break
        def key(m):
            score=sum(min(max(0,8-got[c]),by[m][c])/(stock[c]-got[c])for c in stock if got[c]<8)
            return score,-sum(max(0,by[m][c]-max(0,8-got[c]))/stock[c]for c in stock),sig(['k2',m])
        pilots.add(max(pops-pilots,key=key))
    pilot=split(allowed,8,pops-pilots,'K2dev')
    left=counts(pops-pilots);maxsize=min(left.values())
    hold=split(allowed,maxsize,pilots,'K2roster')
    for m in pops:
        typ,i,seed,file,digest,size=pool[m]
        p=U/file if typ=='od1-fresh' else eng.DEEP/'runs/supplyfight'/file
        assert p.stat().st_size==size and fh(p)==digest
    meta=dict(at=now(),disk=at,anchors=refs,base=ancestor('rev-parse','HEAD'),source=git('rev-parse','HEAD'),status=ancestor('status','-sb'),old=git('status','-sb'),pool=fh(B/'verified.json'),runtime=pre,
        ac=subprocess.check_output(['powercfg','/getactivescheme']).decode('utf8','replace'),topology=pohost.topology(),storage=[fh(W/'storage-4'/x)for x in ('closed.json','reconciled.json')],
        kits={f.name:fh(f)for f in KIT.iterdir()},excluded=[len(reserved),sig(sorted(reserved))],exposure=dict(K1dev=len(old),D1dev=len(historical),available=len(pops),old_reserved=len(old&reserved),back=sorted(extra),dev=sorted(pilots-reserved)),stock=stock,remaining=left,
        pilots=emit(K/'pilot.gz',pilot),hold=emit(K/'hold.gz',hold),code=fh(Path(__file__)),first=pilot[0],mid='P FULL search log at index floor(len/2) when >0. Replay the previous actions. Inner cuts interleaved in three forward/reverse pairs after warmup.')
    emit(K/'open.json',meta);print(at,stock,left,len(pops),len(pilots-reserved),pilot[0])
if __name__=='__main__':opening()
