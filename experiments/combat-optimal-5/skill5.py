"""More legal Skill Potion options in the three original development starts.
Separate search version and locked action set. Match prior bounds by class."""
import genstudy5 as base
import genreport5 as reader
import choose5
from rockqa5 import *
from reach5 import layer,ram,width5
from packing5 import pack_build
PREV=J/'generated/phase1'
HERE=J/'generated/more21'
PRIOR=list(choose5.TOOLS)+['Skip']
NEW=new_set()
def plan():
    for f in ['diff/ch2','diff/rk2','generated/tests/rk2']:
        assert not read(J/(f+'.json'))['bad']
    assert set(read(J/'generated/tests/rk2.json')['counts'])==set(NEW)
    rows=[v for v in read(PREV/'plan.gz')['rows']if v['kind']=='SkillPotion']
    for q in rows:
        assert set(q['menu'])==set(PRIOR)
        q['menu']=PRIOR+NEW
    assert len(rows)==3 and len(NEW)==13
    store(HERE/'plan.gz',dict(rows=rows,at=now(),ver='m33b',extra=NEW,code=hashfile(HOME/'skill5.py')))
def one(cfg):
    p=Probe('g3');m=Machine('m33b');a=stamp(m)
    try:
        root,log=choose5.begin(p,cfg['inp'],cfg['kind'],cfg['mode'])
        f=choose5.commit(p,m,root,log,cfg['kind'],choose5.static_cards(cfg['kind']))
        row=choose5.finish(p,m,f,base.wider)
        b=stamp(m)
        return dict(root=root,log=log,trajectory=row),dict(at=now(),wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],src=m.meta['src'])
    finally:p.close();m.close()
def live():
    choose5.TOOLS=PRIOR[:-1]+NEW
    base.DATA=HERE;base.one=one;base.runtime()
    for q in read(HERE/'plan.gz')['rows']:
        k=q['k']
        u,v=[read(path/f'live/{k}.gz')for path in [PREV,HERE]]
        assert u['root']==v['root'] and u['log']['names']==v['log']['names']
def expand(start,n,seconds):
    until=time.monotonic()+seconds
    base.DATA=HERE
    rows=read(HERE/'plan.gz')['rows']
    order=[next(v for v in rows if v['k'].startswith(t))for t in ('FUZZY','19913','NIBBITS')]
    for ix,(v,nm) in enumerate(itertools.product(order,NEW)):
        if ix%n!=start:continue
        k=v['k'];key=k+'-'+nm;dest=J/f'reach/skills/{key}/end.json'
        if dest.exists():continue
        assert (HERE/f'live/{k}.gz').exists()
        f=base.conditional(v,nm);g=Game(f);t=1;choices=[]
        limit=148000000 if not k.isdigit()else 58000000
        while t<=18:
            while ram()[1]<8300000000 and time.monotonic()<until and left()>5600:time.sleep(20)
            if time.monotonic()>until or left()<=5600:return
            w=width5(g,t,0)
            if w==0:break
            safe(15e9)
            out=layer(key,f,0,t,'skills',limit,'skill21','sx'+str(w),3150000)
            choices.append([t,out['status']])
            if out['status']not in ['lower','interval','feasible'] or out['solve']['nodes']>=limit*.83:break
            if k.isdigit() and t>=6:break
            t+=2 if t>=3 and not k.isdigit()and out['solve']['nodes']<limit//4 else 1
        store(dest,dict(card=nm,k=k,levels=choices,at=now()))
def summary():
    base.DATA=HERE;reader.DATA=HERE
    pairs=[reader.analyze(v,lambda c:'offer'if c in PRIOR else 'skills')for v in read(HERE/'plan.gz')['rows']]
    sheet('SKILL21',[a for a,b in pairs]);publish('SKILL21-PROOF.json',[b for a,b in pairs])
    for a,_ in pairs:print(a)
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    if sys.argv[1]=='live':live()
    if sys.argv[1]=='build':
        for w in [8,16,32]:
            if not (J/f'build/sx{w}/meta.json').exists():pack_build('sx'+str(w),w)
    if sys.argv[1]=='go':expand(*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':summary()
