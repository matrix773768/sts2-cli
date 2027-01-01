"""Independent counter and second observer. No model or policy imports in the counting path."""
from lab10 import *
STAGES=('train','dev','noise','fixed','plan')
def records(stage,k):
    return get(W/'labels'/stage/(k+'.gz'))['records']
def count():
    verify('PREDICT')
    menu=rows(D/'menu.csv');picks=rows(D/'picks.csv')
    idx={x['donor']:x['group']for x in rows(D/'SPLIT.csv')}
    src=get(H/'index.json')
    by=defaultdict(set);fixed={}
    for r in picks:by[r['root']].add(int(r['candidate']))
    timing=[];issued=set();allkeys=set();tally=Counter()
    bases=set()
    for stage,part in zip(STAGES,(1,2,3,4,6)):
        group={'noise':'dev','plan':'fixed'}.get(stage,stage)
        plan=verify(stage.upper()+'JOB');jobs=get(W/'jobs'/(stage+'.gz'))
        if stage=='fixed':
            assert {x['root']:set(x['indices'])for x in jobs}==dict(by)
            assert sig(jobs)==verify('PREDICT')['requests']
        if stage=='plan':assert sig(jobs)==verify('PREDICT')['plan']
        count=Counter();worker=0;donors=set()
        for i,x in enumerate(jobs):
            k=x['root'];j=x['step'];r=src[x['case']];donors.add(r['donor'])
            assert group==idx[r['donor']]==r['split']
            assert len(x['prefix'])==j
            f=get(W/'features'/(k+'.gz'))
            assert sig(f)==x['input']and sig(f['public']['board'])==x['base'] and f['words']==x['words']
            for b in f['public']['events']:
                w=b['prefix']+[b['reveal_action']]
                assert not any(v[:len(w)]==w and len(v)>len(w)for v in x['words'])
            if stage in ('train','dev','fixed'):
                assert x['base'] not in bases
                bases.add(x['base'])
            if stage=='fixed':
                assert [(v['donor'],v['cell'],int(v['candidate']),v['commitment'])for v in menu if v['root']==k]==[
                    (r['donor'],r['cell'],i,' '.join(map(str,w)))for i,w in enumerate(x['words'])]
            d=get(W/'labels'/stage/(k+'.gz'));assert d['index']==i and sig(x)==d['request']
            yy=d['records'];worker+=d['times']
            assert sorted((v['a'],v['u'])for v in yy)==sorted(itertools.product(x['indices'],range(x['columns'])))
            streams=set()
            for v in yy:
                a=v['a'];w=x['words'][a]
                assert v['key']==(850+part)*10**12+800003*i+7877*v['u']
                streams.add(v['key'])
                assert v['steps']==len(v['tape'])and v['tape'][:len(w)]==w and v['board']==x['base']
                assert v['won']==int(v['hp']>0) and 0<=v['hp'] and 0<=v['paid']and v['drinks']>=0
                if stage=='fixed':
                    key=(k,a,v['u']);assert key not in fixed
                    fixed[key]=dict(root=k,candidate=a,world=v['u'],hp=v['hp'],won=v['won'])
                count.update(dict(tickets=1,won=v['won'],paid=v['paid'],drinks=v['drinks'],act=v['s'],replay=v['replay']))
            assert len(streams)==x['columns'] and allkeys.isdisjoint(streams)
            allkeys.update(streams)
            n=len(x['indices'])
            count.update(dict(worlds=len(streams),measured=n,pairs=n*(n-1)//2,menu=len(x['words']),full=int(n==len(x['words']))))
        assert count['tickets']==plan['ticks']and len(jobs)==plan['roots']
        timing.append(dict(stage=stage,roots=len(jobs),donors=len(donors),worker=round(worker,5),**count))
    table('LABELS',timing)
    table('results',[fixed[k]for k in sorted(fixed)])
    print('unique worlds',len(allkeys),'outcomes',len(fixed))
def verify_native(stage):
    from bridge_f10 import h,prefix
    from swap_f6 import paired
    t=tick(stage+'read',True);cases=get(H/'index.json');replayed=[];samples=[]
    jobs=get(W/'jobs'/(stage+'.gz'));data={a['case']:prefix(cases[a['case']])for a in jobs}
    with closing(h.port.Paired())as obs:
        for n,q in enumerate(jobs):
            k=q['root'];b=data[q['case']];j=len(q['prefix'])
            yy=records(stage,k)
            if stage in ('train','dev','noise')and n%12:continue
            for y in yy:
                tape=q['prefix']+y['tape']
                frames=paired(obs,b,tape,j,y['key'])
                assert frames[-1]['settled']==y['hp'] and len(frames)==len(tape)+1
                actions=[s['detail'][a]for s,a in zip(frames[j:],tape[j:])]
                assert y['proof']==sig([frames[-1],actions])and sig(frames[j]['board'])==q['base']
                paid=[sum(max(0,x-z)for x,z in f['paid'])for f in frames[j+1:]]
                assert sum(paid)==y['paid'] and sum('DrinkPotion' in v for v in actions)==y['drinks']
                a=y['a'];p=len(q['words'][a])
                replayed.append([k,a,y['u'],sum(paid[:p]),sum(paid[p:]),y['hp'],y['proof']])
                if stage=='fixed' and y['u']==0:
                    samples.append(dict(root=k,a=a,actions=actions,frames=frames[j:]))
            if n%10==0:tick(stage+'read')
    if samples:log(W/'sample0.gz',samples)
    log(W/'rechecked'/(stage+'.gz'),replayed)
    log(H/('observer'+stage+'.json'),dict(start=t,end=tick(stage+'read'),n=len(replayed)))
    print(stage,len(replayed),flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:count()
    else:
        for k in sys.argv[1:]:verify_native(k)
