"""Matched legal lab interventions. Use the same master for a family, no filtering."""
from reach5 import *
import randomqa5 as reg
from trial import reserved,identity

def fresh_sets():
    seen=reserved()
    for domain,count in [('development',5450),('challenge',1)]:
        for s in itertools.islice(masters(domain),count):seen.update((s,identity(s)['low32']))
    for domain in ['validation','confirmation']:
        for q in read(J/f'registry/{domain}.gz')['clusters']:seen.update((q['master'],q['private']['low32']))
    for _,s,_ in read(J/'transfer/lock.json')['cases']:seen.update((s,identity(s)['low32']))
    for q in [J/'grid/plan.json',*(J/'panels').glob('*/plan.json')]:
        for v in read(q)['rows']:
            seen.update((v['s'],identity(v['s'])['low32']))
    for s in masters('projection'):
        u=identity(s)['low32']
        if s==u or s in seen or u in seen:continue
        seen.update((s,u))
        yield s
def groups2():
    for kind,target in [('solo','FUZZY_WURM_CRAWLER_WEAK'),('mix','FUZZY_WURM_CRAWLER_WEAK'),('pair',IDS[7])]:
        def expand(pair):
            yield 'base',dict(add=[])
            for k in [32,34,36,37,38,39,40,41,42,43]:
                if k==40 and pair:continue
                for up in range(1 if k==36 else 2):
                    yield KINDS[k]+'+'*up,dict(add=[[KINDS[k],up]])
            for relic in ['Orichalcum','OrnamentalFan']:yield relic,dict(add=[],relics=[relic])
            for other in ['ExplosiveAmpoule','SwiftPotion']:yield 'Block-'+other,dict(add=[],potions=['BlockPotion',other])
        entries=[]
        for label,c in expand(kind=='pair'):
            if kind=='mix':c['add'].append(['ShrugItOff',0])
            entries.append((label,c))
        yield kind,target,entries
    for i in [0,4,7,18,19,6,16,17,11,'FUZZY_WURM_CRAWLER_WEAK','NIBBITS_WEAK','SEAPUNK_WEAK','SLUDGE_SPINNER_WEAK','SHRINKER_BEETLE_WEAK','TOADPOLES_WEAK','SLIMES_WEAK']:
        enc=IDS[i] if isinstance(i,int)else i
        entries=[('base',dict(add=[])),('Bash+',dict(add=[],upgrade=[9]))]
        for card in ['PommelStrike','SetupStrikeCard','Peck','ShrugItOff']:
            entries.append((card,dict(add=[[card,0]])))
        yield enc,enc,entries
def register(tag,ver,groups,limit,cap,depth=18):
    rows=[];seq=fresh_sets()
    for key,enc,panel in groups:
        s=next(seq)
        for label,ctrl in panel:
            ctrl=dict(ctrl,enc=enc)
            rows.append(dict(name=tag+'-'+key+'-'+label,group=key,mechanism=label,s=s,control=ctrl))
    assert len(set(r['name']for r in rows))==len(rows)
    cfg=dict(version=ver,tag=tag,rows=rows,limit=limit,cap=cap,depth=depth,at=now(),src=hashfile(HOME/'panel5.py'),solver=read(J/f'build/{ver}/meta.json')['src'])
    store(J/f'panels/{tag}/plan.json',cfg)
    print(len(rows),ver,tag,now(),flush=True)
def series6(v,f,plan,until):
    k=v['name'];tag=plan['tag'];ver=plan['version']
    t=2;best=None;hist=[]
    while t<=plan['depth']:
        if time.monotonic()>until or left()<3300:return None
        while ram()[1]<5900_000_000 and left()>3300 and time.monotonic()<until:time.sleep(12)
        if left()<3300 or time.monotonic()>until:return None
        safe(10e9)
        a=layer(k,f,1,t,tag,plan['limit'],'panel',ver,plan['cap'])
        hist.append((t,a['status']))
        if a['status']in ('lower','equal','interval'):best=hist[-1]
        if a['status']=='equal' or 'solve'not in a or 'stop'in a['solve']:break
        if a['solve']['memo']>=plan['cap']*.95 or a['solve']['nodes']>=plan['limit']*.9:break
        t+=2 if a['solve']['nodes']<plan['limit']//5 and a['solve']['memo']<plan['cap']//4 else 1
    return dict(best=best,hist=hist)
def one_worker(tag,worker,n,window):
    dest=J/'panels'/tag
    until=time.monotonic()+window;cfg=read(dest/'plan.json');ver=cfg['version']
    lab=Probe('g3');m=Machine(ver)
    for ix,q in enumerate(cfg['rows']):
        if ix%n!=worker or time.monotonic()>until or left()<3500:continue
        safe(10e9)
        k=q['name'];dst=dest/f'results/{k}.json'
        if dst.exists():continue
        try:
            pre=now();f=front(q,lab,m);g=Game(f)
            native=read(J/f'grid/native/{k}.gz')
            row=series6(q,f,cfg,until)
            if row is None:break
            store(dst,dict(at=now(),st=pre,key=k,src=hashfile(J/f'grid/native/{k}.gz'),hp=g.hp,loss=native['actual']['loss'],dead=native['actual']['dead'],**row))
            print(k,row['best'],now(),flush=True)
        except (AssertionError,ValueError,KeyError,IndexError,RuntimeError):
            msg=traceback.format_exc()
            store(dest/f'errors/{k}-{time.time_ns()}.json',dict(at=now(),error=msg))
            print(k,msg[-300:],flush=True)
            if m.p.poll()is not None:m=Machine(ver)
    lab.close();m.close()
def distribute(tag,n,window):
    assert 1<=n<=6
    ps=[subprocess.Popen([sys.executable,'-B',__file__,'one',tag,str(k),str(n),str(window)])for k in range(n)]
    codes=[p.wait()for p in ps]
    print(tag,codes,now(),flush=True)
    assert not any(codes)
if __name__=='__main__':
    if sys.argv[1]=='plan':register('r2','m8a',groups2(),120000000,1150000)
    if sys.argv[1]=='run':distribute(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
    if sys.argv[1]=='one':one_worker(sys.argv[2],*map(int,sys.argv[3:]))
