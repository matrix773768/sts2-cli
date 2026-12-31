"""Post-episode evidence. No calls to the new generator or decision callback."""
from lab_f6 import *
import math
def words(l):
    return l.get('f6',l['f5'])['commit']
def routecheck(z,frames):
    w=z['result']['world'];total=w['tape']
    at=len((z.get('offline')or {}).get('audit_force',[]))
    assert [f['index']for f in frames[1:]]==total
    for i,(j,k,label)in enumerate(w['settled'][0]['actions']):
        assert j==i and frames[i]['detail'][k]==label and k==total[i],('binding',i)
    metrics=Counter()
    for l in w['search_log']:
        j=l['step']
        assert j==at and l['stats']['invalid']==0,(at,j,l['stats'])
        path=words(l)
        events=[r['prefix']+[r['reveal_action']]for r in l['prefixes']if 'event'in r]
        for barrier in events:
            assert not(len(path)>len(barrier)and barrier==path[:len(barrier)]),('reveal',j)
        assert path and total[j:j+len(path)]==path,('queue',j)
        at+=len(path)
        if path in events:metrics['reveal']+=1
        u=l.get('f6')
        if not u or not u.get('offer'):continue
        offer=u['offer'];options=offer['words'];kinds=offer['kinds']
        assert len(set(map(tuple,options)))==len(options) and options[0]==l['f5']['commit']
        assert path==options[u['pick']]
        metrics['compared']+=int(len(options)>1)
        metrics['changed']+=int(u['pick']>0)
        for k,(word,kind) in enumerate(zip(options,kinds,strict=True)):
            if kind=='prepared':assert word in events and len(word)>1
            if kind=='immediate':assert word in events and len(word)==1
            if kind=='legacy':assert any(x['actions']==word for x in l['options'])
            if kind in ('pay','stop'):
                e=offer['witness'][k]
                assert e['path']==word[:-1]and e['energy']>=1 and e['block']>=e['attack']
                assert (word[-1]in e['spend'])if kind=='pay'else(word[-1]==e['stop'])
                if k==u['pick']:
                    v=frames[at-1]['board']
                    assert (v['energy'],v['block'])==(e['energy'],e['block'])
                    if kind=='pay':assert frames[at-1]['detail'][word[-1]].startswith('PlayCard')
            metrics['offer_'+kind]+=1
            metrics['take_'+kind]+=int(k==u['pick'])
        cfg=z['cfg']
        if 'price'not in u:
            assert len(options)==1 and not u['pick']
            continue
        p=u['price'];ns=len(u['keys']);period=u['perm']
        assert ns%period==0 and period in (1,2,6)
        assert u['keys']==[cfg['key']+j*100003+(t//period)*1794329 for t in range(ns)]
        values=[]
        for samples in p['evidence']:
            assert len(samples)==ns
            prices=[]
            for r in samples:
                if 'error'in r:
                    metrics['missing']+=1
                    continue
                metrics['samples']+=1
                metrics['steps']+=r['spent']
                if r['terminal']is not None and r['c']is not None:metrics['late_terminal']+=1
                expected=r['terminal']if r['c']is None or cfg['late']and r['terminal']is not None else r['c']
                assert math.isfinite(expected)and expected==r['score']
                prices.append(expected)
            values.append(st.fmean(prices)if len(prices)==ns else None)
        assert all((x==y or x is not None and y is not None and abs(x-y)<1e-11)
                   for x,y in zip(values,p['values'],strict=True))
        best=max((i for i in range(len(values))if values[i]!=None),key=lambda i:values[i],default=0)
        override=best if values[0]!=None and values[best]-values[0]>cfg['margin']else 0
        assert override==p['pick']==u.get('shadow',u['pick']) and p['raw']==best
        if 'shadow'in u:assert cfg['fixed']and u['pick']==0
    assert at==len(total)
    return metrics
def prove(p,z):
    t=tick();w=z['result']['world'];b=z['b']
    entry=verified(z['case'],p.probe)
    assert entry['prefix']==b
    u=dict(tape=w['tape'],won=w['status']!='Death',settled=w['settled'][0]['hp'])
    p.independent(entry,u)
    assert u['proof']['boundary']['end']==w['ov_end']
    frames=p.probe(**pv.hdr(b),init=True,actions=u['tape'])
    assert frames[0]['board']==w['audit_root_public']['board']
    stats=routecheck(z,frames)
    return dict(native=u,frames=frames,metrics=stats,wall=tick()-t)
def check(name,modes,folder='',list_only=False):
    guard(True)
    if not list_only:setup()
    count=Counter()
    with ExitStack()as stack:
        if not list_only:p=stack.enter_context(closing(pv.Verify()))
        for file in sorted((W/name/modes[0]).glob('*.gz')):
            for mode in modes:
                z=get(W/name/mode/file.name)
                if mode in ('C','R'):
                    base=ROOT/'paired/c'/file.name
                    if not base.exists():base=ROOT/'bench1/c'/file.name
                    if base.is_file():
                        mismatch=compare.first(get(base),z)
                        assert mismatch==None,(file.name,mismatch)
                if not list_only:
                    result=prove(p,z)
                    count.update(result['metrics'])
                    record(W/folder/mode/file.name,result)
                count['episodes']+=1
                count['roots']+=len(z['result']['world']['search_log'])
            print(file.stem,flush=True)
        if not list_only:record(HOST/(folder+'.json'),dict(counters=count,loaded=p.c.lab.proc_events))
    print(count)
if __name__=='__main__':check(*sys.argv[1:],list_only=len(sys.argv)==3)
