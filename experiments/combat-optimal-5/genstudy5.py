"""Opening-offer experiment: real execution precedes any counterfactual solve.
Integrate over legal distinct triples, with the option to decline. Cards not
admitted to the action menu remain in the probability space.
"""
from choose5 import *
from panel5 import fresh_sets
from reach5 import layer,width5,ram
DATA=J/'generated/phase1'
def plan():
    assert not read(J/'generated/tests/pick2.json')['bad']
    rows=[];seq=fresh_sets()
    for k,(kind,mode) in REALT.items():
        rows.append(dict(k=str(k),kind=kind,mode=mode,inp=prefix(k),s=0))
    for enc in ['FUZZY_WURM_CRAWLER_WEAK',IDS[7]]:
        sd=next(seq)
        for kind in ['AttackPotion','SkillPotion']:
            inp=dict(seed=seed(sd,0,0),init=True,control=dict(enc=enc,add=[],potions=[kind]))
            rows.append(dict(k=enc+'-'+kind,kind=kind,mode='',inp=inp,s=sd))
    for v in rows:v['menu']=['Skip']+allowed(v['kind'])
    store(DATA/'plan.gz',dict(rows=rows,at=now(),protocol='prescribed setup, consume potion, rank admitted offers and skip by mode3 horizon1. Conditional exact analysis offline only.',code=hashfile(HOME/'genstudy5.py'),ver='m23b'))
    store('panels/choices/plan.json',dict(rows=[dict(s=r['s'],name=r['k']) for r in rows if r['s']]))
    print(len(rows),sum(len(v['menu'])for v in rows))
def one(cfg):
    p=Probe('g3');m=Machine('m23b');a=stamp(m)
    try:
        root,log=begin(p,cfg['inp'],cfg['kind'],cfg['mode'])
        catalog=static_cards(cfg['kind'])
        f=commit(p,m,root,log,cfg['kind'],catalog)
        row=finish(p,m,f,wider)
        b=stamp(m)
        return dict(root=root,log=log,trajectory=row),dict(at=now(),wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],src=m.meta['src'])
    finally:p.close();m.close()
def runtime():
    cfg=read(DATA/'plan.gz')
    for item in cfg['rows']:
        k=item['k'];target=DATA/f'live/{k}.gz'
        if target.exists():continue
        raw,t=one(item)
        again,t2=one(item)
        def sans_time(v):
            if isinstance(v,dict):return {a:sans_time(b)for a,b in v.items()if a not in ('wall','cpu','peak','ns','solve_ns')}
            if isinstance(v,list):return [sans_time(w)for w in v]
            return v
        assert sans_time(raw)==sans_time(again)
        store(target,dict(k=k,meta=t,second=t2,cold=again,**raw))
        print(k,raw['log']['names'],raw['log']['pick'],raw['trajectory']['loss'],raw['trajectory']['dead'],now(),flush=True)
def conditional(item,kp):
    k=item['k'];before=read(DATA/f'live/{k}.gz')['root']
    card=static_cards(item['kind']).get(kp)
    assert (card is None)==(kp=='Skip')
    return public(before,card)
def sequence():
    cfg=read(DATA/'plan.gz')['rows']
    pairs=[]
    for q in [4,5,0,1,2,3,6,7]:
        p=cfg[q];assert (DATA/f"live/{p['k']}.gz").exists()
        for card in p['menu']:pairs.append((p,card))
    return pairs
def try_one(tag,v,card,until):
    key=v['k']+'-'+card
    dest=J/f'reach/{tag}/{key}'
    if (dest/'end.json').exists():return
    f=conditional(v,card);g=Game(f)
    choices=[];game=v['k']
    simple=game.startswith('FUZZY')
    limit=90000000 if simple or game.isdigit() else 140000000
    cap=2850000 if simple else 3450000
    t=1
    while t<=17:
        while ram()[1]<7500000000 and left()>5700 and time.monotonic()<until:time.sleep(20)
        if left()<=5700 or time.monotonic()>=until:return
        w=width5(g,t,0)
        if w==0:break
        safe(13e9)
        out=layer(key,f,0,t,tag,limit,'offer','gb'+str(w),cap)
        choices.append((t,out['status']))
        if out['status']not in ('lower','interval','feasible'):break
        if out['solve']['nodes']>=limit*.75:break
        if not simple and game.isdigit()and t>=4 and out['status']=='interval':break
        t+=2 if t>=3 and out['solve']['nodes']<limit//6 else 1
    store(dest/'end.json',dict(v=v['k'],card=card,history=choices,at=now()))
def run(worker,n,seconds):
    until=time.monotonic()+seconds
    for v,card in sequence()[worker::n]:
        if time.monotonic()>=until or left()<=5700:return
        try_one('offer',v,card,until)
if __name__=='__main__':
    if sys.argv[1]=='plan':plan()
    elif sys.argv[1]=='live':runtime()
    elif sys.argv[1]=='worker':run(*map(int,sys.argv[2:]))
    elif sys.argv[1]=='run':
        n=int(sys.argv[2]);assert 1<=n<=4
        ps=[subprocess.Popen([sys.executable,'-B',__file__,'worker',str(j),*sys.argv[2:]])for j in range(n)]
        codes=[p.wait()for p in ps];print(codes,now());assert not any(codes)
