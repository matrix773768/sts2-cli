"""Historical replay and eligibility counts, with no unfiltered grid traversal."""
from envcx import *
from statistics import mean
from sparse import bins,focus
from predictss import encode,plan
from revealss import decode
from collections import defaultdict
from tickets import redact
def hand(b):
    if b['end']or not b['pub']['h']:return None
    return tuple(sorted(tuple(c)for c in b['pub']['h']))
def masks(a,seed):
    unique=defaultdict(list)
    for i,(*_,b)in enumerate(a['rows']):
        if hand(b):unique[hand(b)].append(i)
    ids=list(unique.values())
    rand=random.Random(seed)
    rand.shuffle(ids)
    n=(len(ids)+3)//4
    target=sorted(j for group in ids[:n]for j in group)
    pool=[rand.choice(group)for group in ids[n:]]
    assert len(pool)==len(set(map(lambda i:hand(a['rows'][i][-1]),pool)))
    assert not {hand(a['rows'][i][-1])for i in target}&{hand(a['rows'][i][-1])for i in pool}
    return target,pool
def costdiff(pred,y):
    if abs(y)<1.e-8:return 0.
    return max(0.,-y if pred>1.e-8 else y)
def replay(g,key,x):
    from statistics import mean
    arms=x['data']['arms']
    old=historical('restricted/'+g+'12/'+key+'.gz')
    assert old['hash']==manifest()['run01/grid/'+g+'48/'+key+'.gz']['sha256']
    rows=[]
    for t,sm,n,sels,ids,ys,out in old['views']:
        if (sm,n)!=('uniform',3):continue
        goal=[];est=[];over=[]
        for j,a in enumerate(arms):
            sel=focus(a,t)
            paid=[redact(a)[l]for l in sel]
            assert sel==sels[j] and plan(encode(paid),3,'uniform').tolist()==ids[j]
            b=[a['rows'][i][-1]for i in sel]
            y=[b[i]['deep']-b[i]['base']for i in ids[j]]
            assert y==ys[j]
            tab=decode(dict(rows=[a['rows'][q]for q in sel],full=False))
            dy=mean(y)if y else 0.
            by=mean(b[i]['base']for i in ids[j])if y else 0.
            base=sum(w*(z['base']+z['via'])for w,p,z in tab)
            assert abs(base-out[j][0])<1e-7
            changes={k:0. for k in ('draw','mean','fit','cross')}
            for i,(w,p,z)in enumerate(tab):
                if i in ids[j]:
                    r=y[ids[j].index(i)];v=p*r+(w-p)*min(3.,max(-3.,r))
                    for k in changes:changes[k]+=v
                elif not z['end']:
                    within=.5*(by-z['base'])if y else 0.
                    for k,d in [('mean',dy),('fit',dy+within),('cross',within+(mean(ys[1-j]) if y and ys[1-j]else 0.))]:
                        changes[k]+=w*max(-z['base'],d)
            assert all(abs(changes[k]-out[j][1][k])<1e-7 for k in changes),(key,t,j,changes,out[j])
            est.append({k:base+v for k,v in changes.items()})
            hidden=[i for l,i in enumerate(bins(a))if l%4!=t]
            over.append(sum(i in sel for i in hidden)/36)
            cost=lambda b:b['via']+b['deep']
            goal.append(sum(w*cost(b)for w,p,b in decode(a))if a['full']else mean(cost(a['rows'][i][-1])for i in hidden))
        for m in est[0]:
            d=est[0][m]-est[1][m];label=goal[0]-goal[1];r=costdiff(d,label)
            rows.append(dict(g=g,key=key,rotation=t,m=m,abs=abs(d-label),miss=int(r>1e-8),regret=r,over=mean(over)))
    assert len(rows)==16
    return rows
def scan(g):
    ordered=sorted(keys(g),key=lambda k:sha(raw(['cx1',k])))
    if g=='e':
        a=[];counts=Counter()
        for k in ordered:
            cell=k[4:].split('-')[0]
            if counts[cell]<2:
                a.append(k);counts[cell]+=1
            if len(a)==12:break
        ordered=a+[k for k in ordered if k not in a]
    tables=[];replays=[];witness=[];variants=Counter();views=[];equality=[]
    for rank,key in enumerate(ordered):
        x=source(g,key)
        variants[(x['tag'],x['data']['ref'],x['n'])]+=1
        arms=x['data']['arms']
        d=x['r']
        row=dict(g=g,key=key,id=d['id'],donor=d['donor'],cell=d['cell'],i=d['i'],idx=d['idx'],at=d['at'],
              tag=x['tag'],fuel=x['data']['ref'],ms=x['ns']/1e6,pair=int(len(arms)==2),full=int(len(arms)==2 and all(a['full']for a in arms)),k=-1,
              live=0,empty=0,terminal=0,menus=0,flips=0,smallflip=0,groups=0,pilot=int(g=='e'and rank<12),
              file=manifest()[f'run01/grid/{g}48/{key}.gz']['sha256'])
        tables.append(row)
        if not row['pair']:continue
        m=[]
        for side,a in enumerate(arms):
            assert abs(sum(t[2]for t in a['rows'])-1)<1e-7
            t,pool=masks(a,41)
            m.append(len(pool))
            row['groups']+=len(pool)+len({hand(a['rows'][i][-1])for i in t})
            for i,(lo,hi,f,q,b)in enumerate(a['rows']):
                assert lo-1e-9<=q<=hi+1e-9 and 0<=f<=1+1e-9
                if a['full']:assert abs(hi-lo-f)<1e-9
                if b['end']:row['terminal']+=1;continue
                row['live']+=1
                if not hand(b):row['empty']+=1
                assert len(b['pub']['x'])==17 and len(b['menu'])==len(b['bills'])
                for prices,j,v in [([q[2]for q in b['menu']],b['first'],b['base']),(b['bills'],b['chosen'],b['deep'])]:
                    assert abs(min(prices)-v)<1.1e-11 and prices[j]==v
                change=b['deep']-b['base']
                flip=b['first']!=b['chosen']
                row['menus']+=int(len(b['menu'])>1);row['flips']+=flip;row['smallflip']+=int(flip and abs(change)<.5)
                if flip and abs(change)<.5 and g=='e':
                    w=b['first'];u=b['chosen']
                    witness.append(dict(key=key,side=side,index=i,change=change,adv=b['bills'][w]-b['deep'],first=w,best=u,
                        menu=b['menu'],bills=b['bills'],pub=b['pub']))
        row['k']=min(m)
        if g!='t':replays.extend(replay(g,key,x))
    for tag,ref,n in variants:
        pin=historical('bin/'+tag+'/pin.json')
        assert all(digest(ss.OUT/'bin'/tag/k)==v for k,v in pin['generated'].items())
        assert digest(ss.OUT/'bin'/tag/'tree9.exe')==pin['exe']
    for s in ([tables[:12],tables]if g=='e'else[tables]):
        info(g,len(s),variants,len({q['donor']for q in s if q['pair']}),[sum(q['k']>=k for q in s)for k in [0,1,2,3,4,8,16,32]],
           [sum(q[k]for q in s)for k in ['live','empty','groups','menus','flips','smallflip']],mean(q['ms']for q in s))
    for m in sorted({v['m']for v in replays}):
        v=[q for q in replays if q['m']==m]
        info(m,len(v),[round(mean(q[k]for q in v),7)for k in ['abs','miss','regret','over']])
    if witness:
        witness.sort(key=lambda a:-a['adv'])
        info(witness[0])
    save('counts/'+g+'.gz',orjson.dumps(dict(rows=tables,replay=replays,witness=witness)))
if __name__=='__main__':scan(*sys.argv[1:])
