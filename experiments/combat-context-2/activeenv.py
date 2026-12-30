"""One writer. Import only read interfaces from previous research."""
from pathlib import Path
import sys
HERE2=Path(__file__).resolve().parent
sys.path.insert(1,str(HERE2.parent/'combat-context-1'))
import envcx as cx
from envcx import *
HOME=HERE2
DOC=ROOT/'docs'/HOME.name
OUT=LOG/HOME.name/'run01'
HEAD='dba20db407781e1c39d37d790980d4065ed8258e'
NAT=LOG/'combat-tree-10-natural-512'
CLOSE='279285af5f9ccdcc5bc67711b278b6f0904dd2db02ebd0f890ee2fed796903a3'
NATR='ea23973e93122e82c141fa57db866022a68665e62ee59def0964fac726d59213'
WGT='7366b3ee3db89dade28ab2f3c2f0d83bb70c95d9b2cadcb320bca9e15c42f09d'
WEIGHTS=cx.OUT/'model/group.json'
REGRESS={58,74,183}
def bind(f):return types.FunctionType(f.__code__,globals(),f.__name__,f.__defaults__)
for fn in [d2.guard,d2.save,d2.get,d2.export,d2.code,d2.rustenv]:
    globals()[fn.__name__]=bind(fn)
def verify():
    bind(cx.verify)()
    assert digest(cx.OUT/'closed.json')==CLOSE
    assert digest(cx.OUT/'inventory.gz')==cx.get('closed.json')['manifest']['sha256']
    assert digest(NAT/'reserved.json')==NATR
    assert digest(WEIGHTS)==WGT
    assert digest(ten.OUT/'freeze.json')=='56055f7644a8a32886d0d5b9e8bbd4e02275de570f98e051787f29df85cb1dfd'
    assert digest(ten.OUT/'closed.json')=='2e13d9ddf1110e91ac87d9ae59bd5b0ca84d2158d8d03da995aab7dfca926dbd'
    assert not any(k.startswith('CTX2_')for k in os.environ)
def archive(k):
    assert digest(cx.OUT/k)==cx.get('inventory.gz')['run01/'+k]['sha256']
    return cx.get(k)
def rolebook():
    import panelss as panel
    alias=panel.register8.ids.four
    book=nine.old.get('registry.json');x=book['worlds']
    assert book['use'].startswith('dev unrestricted research')
    dev=x['dev'];ids=set().union(*(alias(q)for q in dev))
    assert len(ids)==4*len(dev)==768
    for k,q in x.items():
        if k!='dev':assert not any(alias(w)&ids for w in q)
    assert digest(NAT/'reserved.json')==NATR
    nat=read(NAT/'reserved.json')['worlds']
    assert len(nat['paired'])==512
    assert not any(alias(w)&ids for g in nat.values()for w in g)
    prev=archive('roles.json')
    assert set(prev['excluded'])=={r['i']for r in ro.get('sample.json')['split']['retest']}
    marks=set(prev['online_exclude'])|REGRESS
    split={};owners={};prefix={};seen=set()
    for name,rows in prev['groups'].items():
        split[name]={}
        for k,r in rows.items():
            i=r['i']
            if i in marks:continue
            assert r['id']==k and r['donor']==sha(raw(dev[i]))[:16]
            assert prefix.setdefault(r['prefix'],i)==i and owners.setdefault(i,name)==name
            assert (i,r['j'])not in seen;seen.add((i,r['j']))
            split[name][k]=r
    assert set(owners)==set(range(192))-marks
    assert all(k in ('e','t','h')for k in split)
    return dict(groups=split,blocked=sorted(marks),regression=sorted(REGRESS),reserved=NATR,aliases=len(ids),
        prior=digest(cx.OUT/'roles.json'),roles=REG,available=Counter(owners.values()),source=book['use'])
def start():
    verify();guard(True)
    assert not git('diff','--cached','--name-only')
    for k,h in cx.get('freeze.json')['code'].items():assert digest(cx.HOME/k)==h,k
    for k,h in cx.get('freeze.json')['files'].items():assert digest(cx.OUT/k)==h,k
    for d in [E2]+[ss.OUT/'bin'/k for k in ('release1','judge1','grid2')]+[cx.OUT/'bin'/k for k in ('mguard','view2')]:
        p=read(d/'pin.json')
        assert digest(d/'tree9.exe')==p['exe']
        for k,h in p['generated'].items():assert digest(d/k)==h
    st=d2.get('start.json')
    for k,h in st['deps'].items():assert digest(H/k)==h
    for k,n in [('rules','rules'),('src','source')]:
        for f,h in read(H/'b7/inputs.json')[k].items():assert digest(H/n/f)==h
    assert subprocess.check_output([TOOL/'rustc.exe','-Vv'],text=True)==st['rustc']
    import panelss as ps
    assert digest(ps.hp.ft.G1)==BIND['weights'] and digest(ps.hp.live.b9.network())==BIND['model']
    assert digest(H/'b7/pin.json')==BIND['build']
    assert digest(NAT/'run01/closed.json')=='6868c6e39e468bd91e16b1463ef743db441bb44627a6d3d6408af89281b1fb9c'
    book=rolebook()
    if not (OUT/'roles.json').exists():save('roles.json',book)
    assert book==get('roles.json')
    info(book['available'],{g:dict(Counter(v['cell']for v in b.values()))for g,b in book['groups'].items()})
    folder=Path.home()/'Downloads'
    kit=folder/'COMBAT-CONTEXT-2.zip';add=folder/'COMBAT-CONTEXT-2-ADDENDUM.txt'
    assert digest(kit)=='90d9a5f24d5ed78fc5b18b2bfd7dfa7506267936bd481a9cb472b09e7a521701'
    assert digest(add)=='0facf73fa4001bd314cc6a4ac3560ab8d8ef76ed5a712c97f860b83c20be8026'
    write(OUT/'kit/ADDENDUM.txt',add.read_bytes())
    with zipfile.ZipFile(kit)as z:
        for line in z.read('COMBAT-CONTEXT-2/SHA256SUMS').decode().splitlines():
            h,k=line.split();buf=z.read('COMBAT-CONTEXT-2/'+k)
            assert sha(buf)==h and OUT in (OUT/'kit'/k).resolve().parents
            write(OUT/'kit'/k,buf)
    c=OUT/'kit/checks';checks={}
    for f,args in [('test_protocol',[]),('score_forks',[c/'toy.jsonl']),('check_history',[cx.DOC])]:
        checks[f]=subprocess.check_output([sys.executable,'-B','-X','utf8',c/(f+'.py'),*args],encoding='utf8')
    assert json.loads(checks['check_history'])==read(c/'history_expected.json')
    info(now(),watch(),save('start.json',dict(at=now(),head=HEAD,resources=guard(True),initial=git('status','--short'),
       checks=checks,kit=digest(kit),supplement=digest(add),scope='TREE8 DEV only. Historical retest only. No training. NoSL.',
       code=code(),deps=st['deps'],rustc=st['rustc'],roles=digest(OUT/'roles.json'),model=WGT,cx=CLOSE,tree10=digest(ten.OUT/'freeze.json'),
       b7=PIN,same=HISTORY['bin/release1/pin.json'],judge=HISTORY['bin/judge1/pin.json'],config=BIND['config'])))
if __name__=='__main__':start()
