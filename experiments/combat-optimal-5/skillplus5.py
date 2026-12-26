"""Additional conditioned menu. Original 8 and middle 13 values reused
only on identity of the complete public state. All triples remain counted."""
from forgeqa5 import *
from packing5 import pack_build
import skill5 as mid
from skill5 import base,reader
import choose5
from reach5 import layer,ram,width5
HERE=J/'generated/more25'
NEW=extras()+['Cascade']
def plan(ver,run):
    for key in ['generated/tests','diff']:
        for tag in ['fg1',run]:
            assert not read(J/f'{key}/{tag}.json')['bad']
    rows=read(mid.HERE/'plan.gz')['rows']
    for v in rows:
        v['menu']+=NEW
        assert len(set(v['menu']))==26
    store(HERE/'plan.gz',dict(ver=ver,at=now(),rows=rows,new=NEW,code=hashfile(HOME/'skillplus5.py')))
def one(cfg):
    p=Probe('g3');m=Machine(read(HERE/'plan.gz')['ver']);a=stamp(m)
    try:
        root,log=choose5.begin(p,cfg['inp'],cfg['kind'],cfg['mode'])
        f=choose5.commit(p,m,root,log,cfg['kind'],choose5.static_cards(cfg['kind']))
        row=choose5.finish(p,m,f,base.wider)
        b=stamp(m)
        return dict(root=root,log=log,trajectory=row),dict(at=now(),wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],src=m.meta['src'])
    finally:p.close();m.close()
def live():
    choose5.TOOLS=mid.PRIOR[:-1]+mid.NEW+NEW
    base.DATA=HERE;base.one=one;base.runtime()
    for q in read(HERE/'plan.gz')['rows']:
        k=q['k'];a,b=[read(h/f'live/{k}.gz')for h in [HERE,mid.HERE]]
        assert a['root']==b['root']and a['log']['names']==b['log']['names']
def run(seconds):
    base.DATA=HERE;rows=read(HERE/'plan.gz')['rows']
    until=time.monotonic()+seconds
    for k in ('FUZZY','19913','NIBBITS'):
        v=next(e for e in rows if e['k'].startswith(k))
        assert (HERE/f"live/{v['k']}.gz").exists()
        for name in NEW:
            key=v['k']+'-'+name;dest=J/f'reach/more25/{key}/end.json'
            if dest.exists():continue
            f=base.conditional(v,name);g=Game(f)
            t=1;levels=[]
            limit=91000000 if name!='Cascade'else 19000000
            while t<=17:
                while ram()[1]<7800000000 and left()>5800 and time.monotonic()<until:time.sleep(20)
                if left()<=5800 or time.monotonic()>until:return
                w=width5(g,t,0)
                if not w:break
                safe(15e9)
                x=layer(key,f,0,t,'more25',limit,'skill25','sy'+str(w),2920000)
                levels.append([t,x['status']])
                if x['status']not in ['lower','interval','feasible']or x['solve']['nodes']>limit*.8:break
                t+=2 if t>=3 and x['solve']['nodes']<limit//8 else 1
            store(dest,dict(k=v['k'],card=name,levels=levels,at=now()))
def report():
    base.DATA=HERE;reader.DATA=HERE
    pairs=[reader.analyze(v,lambda c:'offer'if c in mid.PRIOR else 'skills' if c in mid.NEW else 'more25')for v in read(HERE/'plan.gz')['rows']]
    sheet('SKILL25',[a for a,b in pairs]);publish('SKILL25-PROOF.json',[b for a,b in pairs])
    for a,b in pairs:print(a)
if __name__=='__main__':
    if sys.argv[1]=='plan':plan(*sys.argv[2:])
    if sys.argv[1]=='live':live()
    if sys.argv[1]=='build':
        for w in [8,16,32]:
            if not (J/f'build/sy{w}/meta.json').exists():pack_build('sy'+str(w),w)
    if sys.argv[1]=='run':run(int(sys.argv[2]))
    if sys.argv[1]=='report':report()
