"""Effect-isolation experiment. Same HP and master per cohort, pre-deal solves."""
from proof5 import *
from gearqa5 import *
from trial import reserved,identity
from resource5 import ram
def configs(family):
    yield 'Base',dict(add=[])
    for k in [0,1,2]:
        yield f'{KINDS[k]}+',dict(add=[],upgrade=[[0,5,9][k]])
    for k in [0,5]:yield f'minus{k}',dict(add=[],remove=[k])
    for k in range(4,32):
        if not KINDS[k]or k==25:continue
        for up in (0,1):
            yield KINDS[k]+'+'*up,dict(add=[[KINDS[k],up]])
    for pot in POTS[1:]:
        if family=='draw'and pot=='LiquidMemories':continue
        yield pot,dict(add=[],potions=[pot])
    for rel in ['Akabeko','StrikeDummy','LetterOpener','Anchor','BronzeScales','EmberTea']:
        yield rel,dict(add=[],relics=[rel])
def plan():
    seen=reserved()
    for domain,count in [('development',5450),('challenge',1)]:
        for s in itertools.islice(masters(domain),count):seen.update((s,identity(s)['low32']))
    for domain in ['validation','confirmation']:
        for q in read(J/f'registry/{domain}.gz')['clusters']:seen.update((q['master'],q['private']['low32']))
    for _,s,_ in read(J/'transfer/lock.json')['cases']:seen.update((s,identity(s)['low32']))
    ss=masters('projection')
    rows=[]
    for group in ['alone','draw','duo']:
        for s in ss:
            u=identity(s)['low32']
            if s!=u and s not in seen and u not in seen:break
        seen.update((s,u))
        for label,ctl0 in configs(group):
            ctl0.update(enc=('NIBBITS_NORMAL'if group=='duo'else 'FUZZY_WURM_CRAWLER_WEAK'))
            if group=='draw':ctl0['add'].append(['ShrugItOff',0])
            rows.append(dict(name=group+'-'+label,group=group,mechanism=label,s=s,control=ctl0))
    store('grid/plan.json',dict(rows=rows,at=now(),seen=sha(raw(sorted(seen))),version='m4a'))
    print(Counter(x['group']for x in rows))
def front(v,p,m):
    name=v['name'];dest=J/f'grid/native/{name}.gz'
    if not dest.exists():
        ctrl=dict(seed=seed(v['s'],0,0),init=True,control=v['control'])
        z=p(**ctrl)[0];root=Game(z)
        f=play(p,m,ctrl,fast)
        cold(p,m,ctrl,f)
        store(dest,dict(case=v,inputs=ctrl,frame=z,actual=f,hp=root.hp,at=now()))
    return read(dest)['frame']
def trial(v,ver,tag,limit,cap,opening):
    k=v['name']; row=read(J/f'grid/native/{k}.gz');assert v==row['case']
    z=row['frame']
    steps=[2,3,4,5,6,8,10,12,16]
    series(ver,tag,k,z,steps,limit,cap,opening)
    rows=[read(p)for p in sorted((J/f'profile/{tag}/{k}').glob('*.json'))]
    t=next((x['depth']for x in reversed(rows)if 'stop'not in x['r']),1)
    return certify(ver,tag,k,z,t,opening,limit*2,cap,2500000)
def run(group,op,n,j,window):
    cfg=read(J/'grid/plan.json')
    ver=cfg['version'];tag='batch'+str(op)
    lab=Probe('g3');m=Machine(ver)
    until=time.monotonic()+window
    for ix,q in enumerate([v for v in cfg['rows']if v['group']==group]):
        if ix%n!=j or left()<3000 or time.monotonic()>until:continue
        safe(9e9)
        if ram()[1]<5e9:break
        key=q['name'];dst=J/f'grid/records/{tag}/{key}.json'
        if dst.exists():continue
        try:
            started=now();f=front(q,lab,m);g=Game(f)
            v=trial(q,ver,tag,40000000,650000,op)
            summary=dict(st=started,case=q,at=now(),hp=g.hp,engine=v['rules'],t=v['depth'],status=v['status'],peak=v['peak'],states=v['primary'].get('nodes'),fraction=v['primary'].get('lo'),tag=tag)
            store(dst,summary);print(key,v['status'],v['depth'],now(),flush=True)
        except (ValueError,AssertionError,KeyError,IndexError):
            tb=traceback.format_exc()
            store(f'grid/errors/{tag}/{key}-{time.time_ns()}.json',dict(case=q,trace=tb,at=now()))
            print(key,tb[-290:],flush=True)
            if m.p.poll()is not None:m=Machine(ver)
    lab.close();m.close()
def launch(group,op,n,window):
    assert 0<n<=5
    ps=[subprocess.Popen([sys.executable,'-B',__file__,'part',group,str(op),str(n),str(j),str(window)])for j in range(n)]
    codes=[p.wait()for p in ps];print(codes,now(),flush=True)
    assert not any(codes)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='plan':plan()
    elif cmd=='part':run(sys.argv[2],*map(int,sys.argv[3:]))
    elif cmd=='go':launch(sys.argv[2],*map(int,sys.argv[3:]))
