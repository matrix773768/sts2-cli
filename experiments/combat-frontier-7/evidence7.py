"""Independent, standard library evidence reader. Never imports a selector or the runner."""
from collections import Counter
from statistics import fmean
from math import isfinite
from hashlib import sha256
import json

def same(xs,ys):
    return all(x==y or (x is not None and y is not None and abs(x-y)<1e-9)
               for x,y in zip(xs,ys,strict=True))
def rank(v,m=1.,rounded=False):
    valid=[i for i,x in enumerate(v)if x is not None]
    normalize=(lambda v:round(v,5)) if rounded else (lambda v:v)
    if 0 not in valid:return 0
    b=max(valid,key=lambda i:normalize(v[i]))
    return b if normalize(v[b]-v[0])>m else 0
def legacy(u,cfg,j,stats):
    price=u.get('price')
    if not price:
        assert len(u['offer']['words'])==1
        return 0
    per=u['perm'];n=len(u['keys'])
    assert per in (1,2,6)and n%per==0 and n>=cfg['samples']
    assert u['keys']==[cfg['key']+j*100003+(k//per)*1794329 for k in range(n)]
    means=[]
    for col in price['evidence']:
        assert len(col)==n
        values=[]
        for x in col:
            if 'error'in x:
                stats['unresolved']+=1;continue
            val=x['terminal'] if x['terminal']is not None else x['c']
            assert isfinite(val)and val==x['score']
            stats['samples']+=1
            if x['terminal']is not None and x['c']is not None:stats['afterC']+=1
            values.append(val)
        means.append(fmean(values)if len(values)==n else None)
    assert same(means,price['values'])
    assert price['pick']==rank(means,cfg['margin'])
    return price['pick']
def check_stage(stage,order,measure,words,cfg,j,board,stats):
    job=stage['job'];keys=job['keys'];focus=job['indices'];n=len(keys)
    assert len(set(focus))==len(focus)and n>0 and 0<=job['depth']<=16
    assert measure[0][0:2]==[n,n*len(focus)]and measure[0][-1]>0 and measure[1]>0
    h=sum(y[1]for y in board['bag'])
    block=(2 if h==2 else 6 if h==3 else 1)if order==0 else 1
    if order==0:
        assert n==((cfg['samples']+block-1)//block)*block
        assert focus==list(range(len(words)))and job['depth']==1 and not job['policy']
    delta=keys[0][0]-cfg['key']-j*100003
    assert delta%10000000019==0 and delta>=0
    family=delta//10000000019
    assert keys==[[keys[0][0]+(k//block)*1794329,k%block if block>1 else None]for k in range(n)]
    assert order>0 or family==0
    leaf=steps=0
    means=[]
    for idx,col in zip(focus,stage['evidence'],strict=True):
        assert len(col)==n and 0<=idx<len(words)
        s=[]
        for x in col:
            steps+=x['n']
            assert x.get('outer',x['n'])<=job['cap']
            if 'error'in x:
                assert x['error']=='cap'and (x['n']==job['cap'] or
                    any(y.get('error')=='cap'and y['n']==224 for row in x['recourse']['inner']for y in row))
                if 'recourse'in x:leaf+=sum('ref'in y for row in x['recourse']['inner']for y in row)
                stats['unresolved']+=1;continue
            assert x['n']>=len(words[idx]) and isfinite(x['score'])
            if x['hp']is None:
                assert job['depth']and 'c_hp'in x
                if 'recourse'in x:
                    from grid7 import checkfold
                    assert job['policy']==cfg['style']>=300
                    leaf+=checkfold(x,cfg['decision'],stats)
                else:leaf+=1
            else:
                assert x['hp']>=0 and x['score']==x['hp']
                stats['afterC']+=int('c_hp'in x)
                stats['terminal']+=1
            if 'tape'in x:assert x['tape'][:len(words[idx])]==words[idx]
            if 'reopened'in x:
                _,a,b,c,d=x['reopened'];assert 0<=d<=a and b>=a and c>=b
                stats.update(subworlds=b,substeps=c,responses=d,probes=a)
            s.append(x['score'])
        means.append(fmean(s)if len(s)==n else None)
    assert stage['n']==steps and leaf==stage['cCount']and same(means,stage['values'])
    sources=stage.get('source',[])
    if sources:assert len(sources)==leaf
    if job.get('pack7'):
        h,k=stage['transport']
        assert h==leaf>=k>=0 and cfg['compact']
        stats.update(wireBoards=h,wireDistinct=k)
    for name,i in sources:
        assert name in ('new','C')and i>=0
        stats['reuse']+=name=='C'
    stats.update(steps=steps,samples=n*len(focus),C=leaf)
    row=[None]*len(words)
    for k,y in zip(focus,means,strict=True):row[k]=y
    return family,row
def early(cfg,a,values,stats):
    stages=a['steps'];threshold=cfg['margin']
    if not stages:return 0
    net=values[0];first=rank(net,threshold)
    if len(stages)==1:
        if 'values'in a:assert same(net,a['values'])
        return first
    assert a['initial']==first
    if cfg.get('core',cfg['design'])=='paired':
        from grid7 import replay_blend
        cost=replay_blend(cfg,a,values)
        if a.get('reason')=='limit':return first
        assert same(cost,a['values'])
        return rank(a['values'],threshold)
    dr=values[1];w=cfg['weight']
    price=[c*(1-w)+t*w if c is not None and t is not None else None for c,t in zip(net,dr)]
    if price[0]is None:return first
    mode=cfg.get('core',cfg['design'])
    if mode in ('wave','early','panel','supply','entry'):
        assert len(values)==2 and not cfg['confirm']
        if cfg.get('abstain')and all(x==0 for x in stages[1]['values']):
            assert a['reason']=='flat'
            return 0 if cfg['abstain']==1 else first
        assert same(price,a['values'])
        return rank(price,threshold)
    if a.get('reason')=='limit':
        assert sum(v is not None for v in price)<2
        return first
    assert same(price,a['prior'])
    winner=rank(price,threshold,mode=='second')
    assert winner==a['base']
    if mode in ('joint','reopen','complement'):
        from credit7 import allocation
        allocation(cfg,a,values,stats)
    stats['confirmed']+=len(values)>2
    if len(values)==2:
        assert same(price,a['values'])
        return winner
    checked=a['focus']
    for s in stages[2:]:assert s['job']['indices']==checked
    if mode=='complement':
        grade=[None]*len(price)
        rule=cfg['blend']
        for i in checked:
            if any(t[i]is None for t in values):continue
            u=values[2][i]
            if rule=='more':
                dose=len(stages[2]['job']['keys'])
                grade[i]=net[i]*.4+.6*((dr[i]*6+u*dose)/(dose+6))
            elif rule=='dual':grade[i]=net[i]*.4+.3*(dr[i]+u)
            elif rule=='deep':grade[i]=net[i]*.2+.4*(dr[i]+u)
            else:
                v=values[3][i]
                weights={'equal':(.25,)*4,'same':(.15,.25,.3,.3),'mix':(.15,.25,.3,.3),'late':(0.,.25,.25,.5)}[rule]
                grade[i]=sum(h*t for h,t in zip(weights,[net[i],dr[i],u,v]))
        if grade[winner]is None or grade[0]is None:return winner
        assert same(grade,a['values'])
        top=rank(a['values'],cfg['threshold'],True)
        return winner if top and top!=winner and grade[top]<grade[winner]+.35 else top
    if mode=='second':
        assert len(values)==3
        n=len(stages[2]['job']['keys'])
        for i in checked:
            t=values[2][i];b=cfg['blend'];roll=cfg['roll']
            if t is None:continue
            if b=='pool':price[i]=net[i]*.4+.6*(dr[i]*roll+n*t)/(roll+n)
            elif b=='triple':price[i]=.2*net[i]+.4*(dr[i]+t)
            elif b=='half':price[i]=.4*net[i]+.3*(dr[i]+t)
            elif b=='late':price[i]=.2*net[i]+.8*t
            else:raise AssertionError(b)
        assert same(price,a['values'])
        # Use the exact serialized arithmetic result only after reconstructing the score.
        return rank(a['values'],threshold,True)
    if mode in ('joint','reopen'):
        extra=[None]*len(price)
        for i in checked:
            v=[stage[i]for stage in values[2:]]
            if None in v:continue
            if len(v)==2:extra[i]=.18*net[i]+.22*dr[i]+.32*v[0]+.28*v[1]
            elif cfg['query'][0]=='D'or mode=='reopen':extra[i]=.2*net[i]+.35*dr[i]+.45*v[0]
            elif cfg['query']=='RR':
                n=len(stages[2]['job']['keys']);r=cfg['roll']
                extra[i]=.4*net[i]+.6*(dr[i]*r+n*v[0])/(r+n)
            else:extra[i]=.4*net[i]+.2*dr[i]+.4*v[0]
        if extra[0]is None or extra[winner]is None:return winner
        assert same(extra,a['values'])
        q=rank(extra,threshold,True)
        return winner if q and q!=winner and extra[q]<extra[winner]+.35 else q
    raise AssertionError(mode)
def estimate(u,cfg,j,b,stats,rule=early):
    a=u['result7'];stages=a['steps'];words=u['offer']['words']
    values=[];families=set()
    assert len(stages)or len(words)==1
    for k,(s,meas)in enumerate(zip(stages,u['network7'],strict=True)):
        family,row=check_stage(s,k,meas,words,cfg,j,b,stats)
        assert family not in families
        families.add(family);values.append(row)
        if cfg.get('core',cfg['design']) in ('panel','complement'):
            job=s['job']
            assert family==(k if k<2 else k+1)
            assert job['cap']==(64 if k==0 else 224)
            assert bool(job.get('pack7'))==bool(job['depth']and cfg.get('compact')and not job['detail'])
            if k==1:
                assert job['depth']==0 and job['policy']==cfg['policy']and len(job['keys'])==cfg['roll']
                assert job['indices']==[i for i,t in enumerate(values[0])if t is not None]
    if stages and cfg.get('core',cfg['design']) in ('panel','complement'):
        # A sampled terminal exit is a heuristic. Check that the reported shortcut
        # was actually available, and no incomplete branch silently won.
        accessible=sum(v is not None for v in values[0])
        ended=any(all(x.get('hp',0) and x['hp']>0 for x in col)for col in stages[0]['evidence'])
        reason=a.get('reason')
        if values[0][0]is None:assert reason=='incomplete'and len(stages)==1
        elif ended:assert reason=='win'and len(stages)==1
        elif accessible<=1:assert reason in ('alone','none')and len(stages)==1
        else:assert len(stages)>=2
        if cfg['design']=='complement'and len(stages)>2:
            assert reason in ('unexamined','contest')
            assert (reason=='contest')==all(row[i]is not None for row in values for i in (a['base'],0))
    decision=rule(cfg,a,values,stats)
    assert decision==a['pick'],(j,decision,a['pick'])
    if a.get('windows'):stats['hint']+=1
    if len(a['steps'])>1:stats['continuation']+=1
    if a.get('base',decision)!=decision:stats['switched']+=1
    return decision
def guard_path(path,barriers,tape,j):
    assert path and tape[j:j+len(path)]==path,'unbound'
    assert all(not(len(path)>len(evt)and path[:len(evt)]==evt)for evt in barriers),'beyond-reveal'
def routes(z,frames,rule=early):
    w=z['result']['world'];tape=w['tape'];cfg=z['cfg']
    assert frames[0]['detail']==w['audit_root_public']['menu']and frames[0]['board']==w['audit_root_public']['board']
    assert len(frames)==len(tape)+1
    at=len((z.get('offline')or {}).get('audit_force',[]));stats=Counter()
    assert [f['index']for f in frames[1:]]==tape
    assert w['settled'][0]['actions']==[[t,a,frames[t]['detail'][a]]for t,a in enumerate(tape)]
    for l in w['search_log']:
        j=l['step'];b=frames[j]['board'];raw=frames[j]['detail']
        assert l['stats']['steps']<=cfg['limit']and l['stats']['invalid']==0 and j==at
        assert l['baseline_binding']['action']==raw[l['actor']]
        # The inherited collect.rs names the round field "turn". A bonus
        # player turn can increase board.turn while board.round stays fixed.
        assert b['round']==l['turn']
        stats['extra_turn_offset']+=b['round']!=b['turn']
        stats.update(roots=1,walk=l['stats']['steps'],old=l['count'],pending=int(l['pending_root']))
        assert l['count']==len(l['options'])
        u=l.get('f6')
        assert (u is not None)==bool(cfg['mode'])
        path=(u or l['f5'])['commit']
        events=[r for r in l['prefixes']if r.get('event')]
        barriers=[r['prefix']+[r['reveal_action']]for r in events]
        guard_path(path,barriers,tape,j)
        if path in barriers:
            stats['reveal']+=1
            stats['barrier_'+events[barriers.index(path)]['event']]+=1
        at+=len(path)
        if not u or not u.get('offer'):
            if u:assert u['outcome']=='single'and path==l['f5']['commit']
            continue
        o=u['offer'];words=o['words']
        assert words[0]==l['f5']['commit'] and u['offers']==len(words)==len(set(map(tuple,words)))<=16
        pick=u['pick']
        assert words[pick]==path
        stats.update(multi=int(len(words)>1),offers=len(words),edits=int(pick!=0))
        for k,(p,kind,t)in enumerate(zip(words,o['kinds'],o['witness'],strict=True)):
            assert 0<=p[0]<len(raw)
            if k:assert not raw[p[0]].startswith('DiscardPotion')
            assert all(not(len(p)>len(evt)and p[:len(evt)]==evt)for evt in barriers)
            if kind in ('prepared','immediate','settle'):
                assert p in barriers
                assert (kind=='immediate')==(len(p)==1)
                if k==pick:
                    assert frames[at-1]['detail'][p[-1]]==t[1]['action']
            elif kind=='restore':
                assert l['options'][t[0]]['actions']==p and abs(l['scores'][t[0]]-t[1])<1e-6
            elif kind=='supply':assert l['options'][t[1]]['actions']==p
            elif kind=='expose':
                assert len(p)==1 and raw[p[0]]==t['action']
                assert p in barriers or cfg['extra']=='rank'
            elif kind in ('setup','front'):
                assert len(p)==1 and raw[p[0]]==t['action']and p[0]in l['f5']['ranked']
            elif kind=='legacy':assert p in [x['actions']for x in l['options']]
            elif kind in ('pay','stop'):
                assert t['energy']>0 and t['block']>=t['attack']and t['path']==p[:-1]
                assert (p[-1]in t['spend'])if kind=='pay'else p[-1]==t['stop']
                if k==pick:
                    y=frames[at-1]['board']
                    assert y['energy']==t['energy']and y['block']==t['block']
            else:assert k==0 and kind=='incumbent'
            stats['offered_'+kind]+=1
            stats['taken_'+kind]+=int(k==pick)
        answer=estimate(u,cfg,j,b,stats,rule)if cfg.get('market')else legacy(u,cfg,j,stats)
        assert answer==pick
    assert at==len(tape)
    return stats
