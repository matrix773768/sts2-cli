"""Independent portable audit of the published event stream. Python 3.10+, standard library."""
import sys, gzip, json, math, hashlib
from collections import Counter, deque
from pathlib import Path
from statistics import fmean
HERE=Path(__file__).resolve().parent
DOC=HERE.parents[1]/'docs/combat-trace-1'
def read(path):
    b=path.read_bytes()
    return json.loads(gzip.decompress(b)if b[:2]==b'\x1f\x8b'else b)
def audit(d):
    assert __debug__
    n=d['stats']['steps'];s=d['states'];menu=d['actions'];cards=d['cards']
    events=d['events'];root=d['root'];queue=deque();results=[];stops=Counter();toll=Counter();prefixes={():0}
    steps={};m={0:root};rank={};bids={};waiting=[];dropped=[];cuts={};candidates=[];pending=0;merge=0;uncertain=0
    step=visits=tries=0;now=None;finish=False;selected=None;sc=None;winner=None;price=None;rows=0
    commit=None;cond=None;plays=[];started=False;first={};forced=None;start=None;record={};best=-math.inf
    def snapshot():
        opened=Counter(x['first'] for x in steps.values())
        return dict(branches=dict(sorted(opened.items())),pending=len(queue),denied=len(dropped),
            active=now is not None,stops=dict(stops),admitted=len(candidates),attempts=tries,continuation=forced)
    def validate(st,code):
        v=s[st];assert 0<=code<len(v['menu']) and code!=v['mask']
        kind,i,t=menu[v['menu'][code]]
        assert v['enemy']['hp']>0 and t in (None,0)
        if kind=='card':
            assert 0<=i<len(v['hand']) and len(v['instances'])==len(set(v['instances']))==len(v['hand'])
            z=cards[v['hand'][i]];assert z['cost']<=v['energy'] and z['cost']>=0
        elif kind in ('drink','discard'):assert i in v['slots'] or i<len(v['potions'])
        elif kind=='choice':assert v['choice'] and (i is None or 0<=i<len(v['choice']['options']))
        else:assert kind=='end' and not v['choice']
        return kind
    def order(node,order):
        state=s[m[node]];o=bids[node]
        assert o['stage']==(3 if node else 1) and len(o['ranks'])==len(state['menu'])
        expected=sorted((i for i in range(len(o['ranks'])) if state['mask']!=i),key=lambda k:(-o['ranks'][k],k))
        assert expected==o['order']==order
        for k in order:validate(m[node],k)
    for eid,e in enumerate(events,1):
        t=e['type'];assert e['event_id']==eid
        if not finish and step and step%48==0 and t in ('pop','step') and step not in cuts:cuts[step]=snapshot()
        if t=='step':step+=1
        assert step==e['at']
        if finish:assert t in ('conditions','score','prices','local','commit','play')
        if t=='combo':
            assert e['path']==(steps[step]['path']if step else []) and step not in bids
            bids[step]=e
        elif t=='init':
            assert step==0 and not started and root==e['state'];started=True
            order(0,e['order']);rank=dict((i,j) for j,i in enumerate(e['order']))
            for i,j in rank.items():queue.append([0,i,j,j==0])
        elif t=='pop':
            assert not now and not waiting and forced is None
            tries+=1;start=step+1
            assert queue.popleft()==[e['parent'],e['code'],e['rank'],e['ref']]
            assert e['size']==len(queue) and e['n']==tries
            now=(e['parent'],e['code']);forced=list(now)
            current=e
        elif t=='step':
            assert not waiting and now and e['n']==tries and e['size']==len(queue)
            code=e['code'];p=e['parent'];path=tuple(e['path'])
            assert [p,code]==forced and p<step and m[p]==e['pre'] and code==e['local']
            assert path[-1]==code and path[0]==e['first'] and path[:-1] in prefixes and prefixes[path[:-1]]==p
            assert len(path)==e['depth'] and path not in prefixes
            assert rank[path[0]]==current['rank'] and step<=e['limit']
            visits+=int(bool(s[m[p]]['choice']))
            validate(m[p],code);toll[path[0]]+=1;first.setdefault(path[0],step)
            steps[step]=e;prefixes[path]=step;forced=None
        elif t=='after':
            assert step not in m;m[step]=e['state']
        elif t=='order':
            order(step,e['order']);no=e['order'][1:]
            assert e['size']==len(queue)
            k=min(len(no),max(0,e['limit']-len(queue)))
            assert e['take']==k;waiting=no[:k]
            dropped.extend([step,i]for i in no[k:]);forced=[step,e['order'][0]]
        elif t=='push':
            j=waiting.pop(0);assert e['code']==j
            (queue.appendleft if e['front']else queue.append)([step,j,current['rank'],False])
        elif t=='stop':
            assert now and not waiting and forced is None and e['size']==len(queue) and e['path']==steps[step]['path']
            why=e['why'];stops[why]+=1
            if why=='C':m[step]=e['state'];assert not s[m[step]]['menu']
            if why=='terminal':assert e['hp']==64
            if why.startswith('budget'):assert step==n and step in m
            if why in ('mechanism_rng','unknown_draw'):assert step not in m
            results.append(dict(start=start,end=step,parent=now[0],path=e['path'],why=why))
            now=None
        elif t=='merge':
            assert results[-1]['why']=='C' and 0<=e['id']<len(candidates);merge+=1
        elif t=='admit':
            assert e['id']==len(candidates) and e['path']==results[-1]['path'] and results[-1]['why'] in ('C','terminal')
            assert results[-1]['end']==step
            candidates.append(step);uncertain+=int(e['ambiguous'])
            results[-1]['id']=e['id']
        elif t=='finish':
            assert step==n and not now and not waiting and not forced
            assert e['queue']==list(queue)
            cut=stops['budget']+stops['budget_pending']
            pending=sum(bool(s[m[p]]['choice'])for p,*_ in queue)+stops['budget_pending']
            assert e['pending']==pending and e['budget']==len(queue)+len(dropped)+cut==d['stats']['budget_frontiers']
            for p,i,*_ in list(queue)+dropped:
                validate(m[p],i)
                assert tuple((steps[p]['path']if p else [])+[i]) not in prefixes
            assert len({(p,c)for p,c,*_ in list(queue)+dropped})==len(queue)+len(dropped)
            cuts[step]=snapshot();finish=True
        elif t=='conditions':
            assert cond is None and e['codes'][0]==next(iter(rank))
            cond=e
            for k,ls in zip(e['codes'],e['rows'],strict=True):
                validate(root,k);assert len(ls)==2
                for a in ls:assert a['stop']=='FirstC' and a['steps']==len(a['path']) and a['path'][0]==k
                rows+=len(ls)
        elif t=='score':
            assert sc is None
            sc=e['values'];assert len(sc)==len(candidates)>=2
            for i,v in enumerate(sc):
                assert math.isfinite(v)
                if v>best:record[candidates[i]]=i;best=v;winner=i
            assert winner==e['best'] and e['rows']==stops['C']-merge and e['forwards']==int(e['rows']>0)
            if stops['terminal']:assert sc==[64,64]
            selected=winner
        elif t=='local':
            h=e['head'];near=[i for i,x in enumerate(sc)if best-x<=.5]
            assert e['arm']=='RL' and h['eligible']==near and winner==e['old']==h['old'] and not h['H']
            assert len(h['f'])==len(near)
            selected=max(near,key=lambda i:(h['f'][near.index(i)],sc[i],-i))
            assert selected==e['new']==h['new']
        elif t=='prices':
            assert e['codes']==cond['codes'] and e['rows']==rows
            assert [fmean(t)for t in e['samples']]==e['values']
            if e['lane']=='B':
                assert e['decision']==selected and e['applied']==(best-e['values'][0]>1)
            else:
                assert selected is None
                k=max(range(len(e['values'])),key=lambda j:e['values'][j])
                price=e['codes'][k if e['values'][k]-e['values'][0]>1 else 0]
                assert price==e['decision']
        elif t=='commit':
            assert commit is None and e['actor']==next(iter(rank)) and e['id']==selected
            path=[price] if selected is None else steps[candidates[selected]]['path']
            assert path==e['path'];commit=e
        elif t=='play':
            assert commit and e['index']==len(plays)
            plays.append(e['code'])
        else:raise AssertionError(t)
    z=d['stats']
    assert finish and n==sum(toll.values()) and tries==sum(stops.values())==z['attempts']
    assert stops==z['stops'] and plays==commit['path']
    assert len(first)==len(rank)==z['legal']==z['admitted']==z['root_tried']
    assert stops['C']+stops['terminal']==len(candidates)+merge and stops['terminal']==z['terminal']
    assert pending==z['frontier_pending'] and uncertain==z['uncertain_kept'] and merge==z['duplicates']
    assert not z['invalid'] and not z['known_draws'] and visits==z['pending_visits']
    assert stops['unknown_draw']+stops['mechanism_rng']==z['chance'] and stops['unknown_draw']==z['unknown_draw']
    assert results[0]['why']==z['reference_stop'] and z['has_reference']==(results[0]['why']in ('C','terminal'))
    assert len(results)==tries
    res=dict(steps=n,branches=dict(toll),stops=dict(stops),checkpoints=cuts,attempts=tries,
        ids=candidates,rows=rows,denied=len(dropped),queue=len(queue),highs=record,best=winner,selected=selected,played=plays)
    return res,results,steps,m
def run(path):
    data=read(path);assert data['schema']=='COMBAT-TRACE-1/1'
    assert set(data['runs'])=={'AP','BP','BW48','CP','CW48','DP','ARef'}
    return {k:audit(d)[0] for k,d in data['runs'].items()}
if __name__=='__main__':
    path=Path(sys.argv[1]) if len(sys.argv)>1 else DOC/'TRACE.json.gz'
    x=run(path)
    for k,r in x.items():print(k,r['steps'],r['stops'],r['queue'],r['denied'],r['highs'],r['played'])
    print('OK',hashlib.sha256(path.read_bytes()).hexdigest())
