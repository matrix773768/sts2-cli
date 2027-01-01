"""Dev-only depth and chance checks plus legal mechanism-specific training states."""
from panels12 import *
import itertools
def steps(group):
    for p in sorted((W/'natural'/group).glob('*.gz')):
        yield read(p)
def supplemental(group):
    # Real mid-turn boards. No change to the natural distribution.
    guard()
    count=Counter();seen=set();t=time.monotonic()
    with closing(Probe())as pr:
        for v in steps(group):
            k=v['id']
            for i,x in enumerate(v['full']['trail']):
                b=x['b'];sigb=sig(b)
                if sigb in seen:continue
                pw=dict(b['powers']);h=[c['kind']for c in b['hand']]
                reason='Vigor' if pw.get('Vigor') else 'pending' if b['choice']else 'Headbutt'if 'Headbutt'in h and b['discard']else 'draw' if 'PommelStrike'in h else 'growth' if 'DemonFormCard'in h else None
                if not reason or count[reason]>=(32 if group=='dev'else 72):continue
                seen.add(sigb)
                seq=v['tape'][:i]
                raw=pr(k,seq,3,1536)
                f=raw['nodes'];assert f[0]['b']==b
                q=queries(b)
                if reason in ('Headbutt','pending')and b['discard']:
                    q.extend([Q(3,'toTop',subject=b['discard'][0]['kind'],unit='indicator')])
                a=evaluate(f,q,raw['unresolved'])
                count.update([reason])
                count['top']+=any(q0.op=='toTop' and d['hits']!=[]for q0,d in zip(q,a))
                save(W/f'mechanism/{group}/{sigb}.gz',dict(id=k,donor=v['donor'],prefix=seq,reason=reason,nodes=f,
                    trunc=raw['unresolved'],qs=list(map(list,q)),ans=a))
    print(group,count,time.monotonic()-t,flush=True)
def deepen():
    # Keep the first pass intact. Hash order is independent of the answer.
    guard()
    requests=[];out=[]
    for z in read(W/'labels/dev.gz'):
        for j,a in enumerate(z['rows']):
            if a['status']=='unknown':requests.append((sig([12031,z['root'],j]),z,j))
    with closing(Probe())as pr:
        for key,z,j in sorted(requests)[:40]:
            p=read(W/f"natural/dev/{z['id']}.gz");s=p['tape'][:z['start']]
            r=next(y for y in p['records']if y['start']==len(s))
            q=queries(r['c'])[j]
            t=pr(z['id'],s,3,8192)
            results=[]
            for limit in (2,384,len(t['nodes'])):
                a=evaluate(t['nodes'][:limit],[q],t['unresolved'] or len(t['nodes'])>limit)[0]
                results.append(a)
            assert all(set(a['hits'])<=set(results[-1]['hits'])for a in results)
            assert results[1]['status']=='unknown'
            out.append(dict(id=z['id'],s=s,q=list(q),status=results,trunc=t['unresolved'],n=len(t['nodes']),sha=sig(t['nodes'])))
    print('unresolved',len(requests),Counter(z['status'][-1]['status'] for z in out),flush=True)
    save(W/'deepened.gz',out)
def identity(c):
    return sig({k:v for k,v in c.items() if c['kind']!='Stomp' or k not in ('cost','cost_modifiers')})
def chance():
    guard()
    plans=[]
    for v in steps('dev'):
        for i,x in enumerate(v['full']['trail']):
            b=x['b'];n=sum(n for c,n in b['bag'])
            if b['choice']or b['top']or b['bottom']or n<2 or dict(b['powers']).get('NoDraw'):continue
            for j,m in enumerate(x['m']):
                if not m.startswith('PlayCard')or j==x['masked']:continue
                c=b['hand'][index(m)]
                if c['kind']!='PommelStrike' or c['level'] or len(b['hand'])>9:continue
                if any('PersonalHive'in dict(e['powers']) for e in b['enemies']):continue
                plans.append((v['id'],v['tape'][:i],b,j,c))
                break
    t=time.monotonic()
    done=[];seen=set()
    with closing(Probe())as pr:
        for i,(k,s,b,act,c)in enumerate(plans):
            assert sig(b)not in seen
            seen.add(sig(b));dist={identity(c):n for c,n in b['bag']};support={}
            assert len(dist)==len(b['bag'])
            for trial in range(240):
                key=1220000000000000+i*1000+trial
                row=pr(k,s+[act],fork=[len(s),key])
                if not row['nodes']:break
                y=row['nodes'][0]['b']
                if len(y['hand'])!=len(b['hand']):break
                word=identity(y['hand'][-1])
                if word not in dist:break
                if word in support:
                    assert y==support[word]['nodes'][0]['b']
                    continue
                # One card consumed and exactly this publicly observed card removed from the bag.
                bag=Counter(dist);bag[word]-=1
                if bag!=Counter({identity(cc):n for cc,n in y['bag']}):break
                fresh=pr(k,s+[act],depth=2,cap=4096,fork=[len(s),key])
                assert not fresh['unresolved']
                qs=[Q(1,'joint',damage=6,block=5,depth=2),Q(2,'maxBlock',damage=6,depth=2)]
                support[word]=dict(key=key,n=dist[word],nodes=fresh['nodes'],ans=evaluate(fresh['nodes'],qs))
                if len(support)==len(dist):break
            if support.keys()==dist.keys()and len(dist)>=2:
                N=sum(dist.values())
                z=weighted([(x['n']/N,bool(x['ans'][1]['hits']),x['ans'][1]['value']or 0)for x in support.values()])
                save(W/f'exact/active_{i}.gz',dict(k=k,prefix=s,act=act,b=b,support=support,truth=z))
                done.append([k,len(s),len(dist),N,trial,z])
    print('active',len(done),time.monotonic()-t,flush=True)
    save(W/'active.json',done)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])

