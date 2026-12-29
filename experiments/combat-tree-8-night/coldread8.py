"""Verifier independent of the scoring ledger. No calls to a playing policy, no recovery of missing rows."""
from blind8 import *
def settlement(z):
    p=z['proof'];a=z['arm'];t=z['tape'];w=p['settlement'if a=='P'else'binding']
    if a=='P':assert p['actual']and p['outside']and max(z['steps'],default=0)<=192
    assert w['status']=='verified'and w['win']==z['won']==(z['settled']>0)
    assert w['hp']==z['settled']and w['potions']==z['drink']
    v=p['trace'];b=p['boundary'];j=v['entries'][-1][0]
    assert v['entries'][-1][-1]==w['entry']
    assert v['actions'][-len(t):]==[[j+i,idx]for i,idx in enumerate(t)]
    assert v['settlements'][-1]==[j+len(t)-1,z['settled']]
    assert b['steps']==j+len(t)and b['death']==(not w['win'])
    moves=w['actions']
    assert len(moves)==len(t)==len(z['fees'])==len(z['projection'])-1
    assert sum(map(lambda s:s.startswith('DrinkPotion'),moves))==z['drink']
    assert sum(map(lambda s:s.startswith('DiscardPotion'),moves))==z['discard']
    assert sum(z['fees'])==z['paid']and min(z['fees'])>=0
    if 'rows'in z:
        assert [r['op']for r in z['rows']]==moves and [r['a']for r in z['rows']]==t
        assert [sum(k-l for k,l in r['paid']if k>l)for r in z['rows']]==z['fees']
    return j
def physical_replay(probe,req,z):
    frames=probe(**req,actions=z['tape'],init=True)
    assert len(frames)==len(z['projection'])and frames[-1]['settled']==z['settled']
    assert [g.sha(g.raw(q))for q in frames]==z['projection']
    ops=z['proof'].get('settlement',z['proof'].get('binding'))['actions']
    for i,idx in enumerate(z['tape']):
        q,r=frames[i:i+2]
        assert 0<=idx<len(q['detail']) and q['detail'][idx]==ops[i] and r['index']==idx
        assert sum(x-y for x,y in r['paid']if x>y)==z['fees'][i]
        if 'rows'in z:
            v=z['rows'][i]
            assert v['t']==q['board']['turn'] and v['hp']==q['board']['hp']and r['paid']==v['paid']
    return frames[0]
def branches(z,c):
    # Recompute probabilities and identities using the wire offsets, independently of metrics8.
    if 'math'in z:
        m=z['math'];assert m['tape']==z['tape']and m['paid']==z['fees']and m['law']and not m['off']
        assert len(m['law'])==len(z['tape'])and all(0<i<=n for i,n in m['law'])
        c['E58']+=1;c['law_reveals']+=sum(x!=y for x,y in m['law'])
        for r in m['quotes']:
            assert not r['sampled']and r['m']==len(r['report']['M'])==len(r['report']['F'])
            assert r['quote']==r['report']['F'][r['j']][-1]
            for j,q in enumerate(r['report']['M']):
                assert q[0]==j and len(q)==65
                stopped=[sum(q[k+depth]for k in (10,19,28,37))for depth in range(9)]
                assert min(stopped)>=0 and abs(sum(stopped)-10**12)<=10000
                for d in range(1,9):
                    assert abs(sum(stopped[:d])+q[1+d]-10**12)<=10000
                if r['auto']:
                    assert abs(q[-1]+q[-2]-1000*r['report']['F'][j][-1])<=10**7
                c['math_candidates']+=1
        return
    if 'rows'not in z:assert z['arm']=='P';return
    t=z['tape'];c['tree']+=1;todo=0
    for step,r in enumerate(z['rows']):
        q=r['s'];assert 0<=r['a']<r['menu']
        if todo:
            assert q=={'committed':True};todo-=1;c['committed']+=1
        elif q.get('forced'):c['forced']+=1
        else:
            n=q['n'];m=len(q['menus'])
            assert n==(6 if z['arm']=='D'else 8) and 2<=m<=12 and len(q['q'])==m and q['count'][6]==n*m
            a=q['winner'];b=q['rival'];route=q['menus'][a]
            assert a!=b and route==t[step:step+len(route)]and route and q['legal']>=2
            todo=len(route)-1
            assert all(y['t']==r['t']for y in z['rows'][step:step+todo+1])
            prices=[u[3]for u in q['q']]
            assert [prices[a],prices[b]]==sorted(prices)[:2]
            assert all(abs(h-k)<1e-7 and abs(h)<1e4 for h,k in zip(prices,q['shortlist'][2],strict=True))
            assert [p for p,_ in q['evidence']]==[a,b]
            for p,y in q['evidence']:
                assert all(sum(y[k])==n for k in ('depth','first','times'))
                assert 0<=y['sum'][6]+y['sum'][7]<=n
                assert y['sum'][14]==n-y['depth'][0]-y['depth'][1]
                c['observed_scenarios']+=n
            picks,levels,marks=q['window']
            if picks:
                assert len(set(picks))==n//2==len(picks)==len(levels)and set(levels)=={4}
                assert len(marks)==n and set(picks)<=set(range(n))
                assert len(q['expanded'])==m
                c['deep']+=m*len(picks);c['retained']+=m*(n-len(picks))
            else:assert not q['expanded']and all(x[2]==x[3]for x in q['q'])
            c['multiple']+=1;c['scenarios']+=m*n
        assert r['queue']==todo
    assert todo==0
def sample_dev(name,size):
    v=get('study/'+name+'/study.json');assert v['access']=='DEV'
    c=Counter()
    with closing(g.Probe('g3'))as probe:
        for cell,j,i,u in v['targets'][:size]:
            frame=None;rec=get('study/%s/%s/%04d.gz'%(name,cell,j));req=sample('dev',i,u)[0]
            for a,x in rec['arms'].items():
                assert settlement(x)==len(req['prefix'])
                branches(x,c)
                f=physical_replay(probe,req,x)
                if frame is not None:assert f==frame
                frame=f;c['full']+=1
    info('dev cold',c)
def review(stride=1,start=0,stop=100000,reserve=750):
    f=locked();bundle=restore1.load_locked(PIN);seq=entries();pin=digest(OUT/'freeze.json')
    assert stride>0 and 0<=start<len(seq)and reserve>=600
    base='checkpoints/cold'
    code=digest(__file__);tot=Counter();t0=time.time()
    # Only the frequency of redundant cold G3 replay depends on remaining time.
    # All physical trials already had G3 and three native checks before a FULL receipt.
    with closing(g.Probe('g3'))as probe:
        for k,d in enumerate(seq[start:stop],start):
            path=f'{base}/{k:04}.gz'
            if (OUT/path).is_file():continue
            if remain()<reserve:info('cold reserve',k);break
            guard()
            if d['source']=='eb':
                r=restore1.trusted_entry(bundle,d['id'])
                assert r['public']==d['public']and r['donor']==d['donor']
                req=hdr(r['prefix']);initial=r['frame']
            else:
                req,_=sample('fixed',d['i'],d['j']);initial=None
            outcomes={};times=[];count=Counter()
            for a in d['play']:
                file=OUT/arm_file(d,a)
                if not file.exists():outcomes[a]=dict(status='missing',sha='');continue
                tag=get(mark(d,a));p=read(file)
                assert tag['lock']==pin and tag['slot']==p['slot']==k and tag['arm']==p['arm']==a
                assert tag['id']==d['id']==p['id'] and d['donor']==p['donor']
                issued=datetime.fromisoformat(tag['at']);ret=datetime.fromisoformat(p['at'])
                assert datetime.fromisoformat(f['at'])<=issued<=ret
                times.append(issued)
                out=outcomes[a]=dict(status=p['status'],sha=digest(file))
                if p['status']!='FULL':continue
                x=p['result']
                assert x['arm']==a and settlement(x)==len(req['prefix'])
                assert x['proof']['trace']['world']==req['seed']
                count['full']+=1;count['actions']+=len(x['tape']);count['paid']+=x['paid']
                count['wins']+=x['won'];count['deaths']+=not x['won']
                branches(x,count)
                if a=='T'or k%stride==0:
                    first=physical_replay(probe,req,x)
                    if initial is not None:assert initial==first
                    initial=first
                    if d['source']!='eb':assert g.sha(g.raw(first))==p['public']
                    out['cold']=True;count['replay_'+a]+=1;count['replay_actions']+=len(x['tape'])
            assert times==sorted(times)
            save(path,orjson.dumps(dict(slot=k,code=code,policy=pin,records=outcomes,totals=count,at=now())))
            tot.update(count)
            if k%256==255 or k==len(seq)-1:info('cold audit',k+1,round(time.time()-t0),tot['full'],tot['replay_actions'])
    info('readback',tot)
if __name__=='__main__':
    if sys.argv[1]=='dev':sample_dev(sys.argv[2],int(sys.argv[3]))
    elif sys.argv[1]=='review':review(*map(int,sys.argv[2:]))
    else:raise ValueError('stage')
