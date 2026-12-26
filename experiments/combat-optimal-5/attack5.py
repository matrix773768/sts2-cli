"""A second menu, separate from the first offer study. Reuse earlier
proofs only for identical child contracts and public fingerprints."""
import genstudy5 as base
import genreport5 as reader
import choose5
from arsenalqa5 import *
from reach5 import layer,ram,width5
from packing5 import pack_build
HERE=J/'generated/all33'
PREV=J/'generated/phase1'
PRIOR=list(choose5.PICKS)+['Skip']
NEW=sorted(set(all_cards())-set(PRIOR))
def plan():
    for f in ['diff/a1','generated/tests/a1','generated/stress/s27']:
        assert not read(J/(f+'.json'))['bad']
    rows=[v for v in read(PREV/'plan.gz')['rows']if v['kind']=='AttackPotion']
    for q in rows:q['menu']=['Skip']+all_cards()
    assert len(rows)==5 and len(NEW)==14
    store(HERE/'plan.gz',dict(rows=rows,at=now(),ver='m27',extra=NEW,source=hashfile(HOME/'attack5.py')))
def one(cfg):
    p=Probe('g3');m=Machine('m27');a=stamp(m)
    try:
        root,log=choose5.begin(p,cfg['inp'],cfg['kind'],cfg['mode'])
        f=choose5.commit(p,m,root,log,cfg['kind'],choose5.static_cards(cfg['kind']))
        row=choose5.finish(p,m,f,base.wider)
        b=stamp(m)
        return dict(root=root,log=log,trajectory=row),dict(at=now(),wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],src=m.meta['src'])
    finally:p.close();m.close()
def live():
    choose5.PICKS=all_cards()
    base.DATA=HERE;base.one=one;base.runtime()
    for q in read(HERE/'plan.gz')['rows']:
        k=q['k']
        u,v=[read(path/f'live/{k}.gz')for path in [PREV,HERE]]
        assert u['root']==v['root'] and u['log']['names']==v['log']['names']
def expand(start,n,seconds):
    until=time.monotonic()+seconds
    base.DATA=HERE
    rows=read(HERE/'plan.gz')['rows']
    order=[next(v for v in rows if v['k'].startswith('FUZZY'))]+[v for v in rows if v['k'].isdigit()]+[v for v in rows if v['k'].startswith('NIBBITS')]
    for ix,(v,nm) in enumerate(itertools.product(order,NEW)):
        if ix%n!=start:continue
        k=v['k'];key=k+'-'+nm;dest=J/f'reach/arsenal/{key}/end.json'
        if dest.exists():continue
        assert (HERE/f'live/{k}.gz').exists()
        f=base.conditional(v,nm);g=Game(f);t=1;choices=[]
        limit=165000000 if not k.isdigit()else 37000000
        while t<=18:
            while ram()[1]<8300000000 and time.monotonic()<until and left()>6000:time.sleep(20)
            if time.monotonic()>until or left()<=6000:return
            w=width5(g,t,0)
            if w==0:break
            safe(15e9)
            out=layer(key,f,0,t,'arsenal',limit,'all33','ax'+str(w),3850000)
            choices.append([t,out['status']])
            if out['status']not in ['lower','interval','feasible'] or out['solve']['nodes']>=limit*.85:break
            if k.isdigit() and t>=4:break
            t+=2 if t>=3 and not k.isdigit()and out['solve']['nodes']<limit//4 else 1
        store(dest,dict(card=nm,k=k,levels=choices,at=now()))
def summary():
    base.DATA=HERE;reader.DATA=HERE
    pairs=[reader.analyze(v,lambda c:'offer'if c in PRIOR else 'arsenal')for v in read(HERE/'plan.gz')['rows']]
    sheet('ALL33',[a for a,b in pairs]);publish('ALL33-PROOF.json',[b for a,b in pairs])
    for a,_ in pairs:print(a)
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    if sys.argv[1]=='live':live()
    if sys.argv[1]=='build':
        for w in [8,16,32]:
            if not (J/f'build/ax{w}/meta.json').exists():pack_build('ax'+str(w),w)
    if sys.argv[1]=='go':expand(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':summary()
