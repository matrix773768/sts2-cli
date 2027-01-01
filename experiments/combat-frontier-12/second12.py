"""Independent arithmetic reader. Reads only original runs, tickets, manifest, replays and public schemas."""
from lab12 import *
import numpy as np
def drawweights(tags,book,fixed):
    donors=book['donors'];seq=book['indices'];n=len(donors)
    assert len(seq)==10000 and all(0<=k<n for v in seq[:3] for k in v)
    one=np.eye(n,dtype=float)
    count=np.zeros((len(seq)+1,n))
    count[0]=1
    ix=np.asarray(seq)
    for j in range(n):count[1:]+=one[ix[:,j]]
    cells=sorted({r[1]for r in tags.values()})
    if fixed:cells=['fixed']
    groups=defaultdict(lambda:defaultdict(list))
    for i,key in enumerate(book['keys']):
        d,c=tags[key]
        groups['fixed'if fixed else c][donors.index(d)].append(i)
    def estimate(values):
        rates=[]
        for c in cells:
            grouped=groups[c]
            d=list(grouped)
            effect=np.asarray([st.fmean(float(values[j]) for j in grouped[v])for v in d])
            C=count[:,d]
            # Each selected donor supplies all its roots, without reweighting a
            # small donor to equal a large one in the fixed-root estimand.
            if fixed:C=C*np.array([len(grouped[v])for v in d])
            div=C.sum(1)
            rates.append((C@effect)/np.where(div>0,div,np.nan))
        total=np.asarray(rates).mean(axis=0)
        assert np.array_equal(np.isfinite(total),book['valid'])
        good=np.asarray(sorted(z for z in total[1:]if np.isfinite(z)))
        def quantile(p):
            i=math.floor(p*(len(good)-1));part=p*(len(good)-1)-i
            return (1-part)*good[i]+part*good[i+1]
        return [total[0],quantile(.025),quantile(.975)]
    return estimate
def read_match(p):
    x=read(p)
    if 'control'in x:
        r=x['control'];return r['settled'],r['tape'],r['whole']/1.e9
    z=x['result'];world=z['world']
    hp=world['settled'][0]['hp'];assert (hp>0)==world['settled'][0]['win']
    assert abs(z['outer7']/1e9-z['wall'])<1e-5
    return hp,world['tape'],z['outer7']/1e9
def compare(a,b):
    x=abs(np.asarray(a)-b).max()
    if x>=1e-7:raise ValueError((a,b))
    return x
def matches(panel):
    conf=read(W/'confirmed.json')
    draws=read(W/f'stat/{panel}_draws.gz')
    scorer=drawweights(conf[panel],draws,False)
    tables=read(W/f'stat/{panel}.gz')
    rev={('TREE10'if m=='T'else 'Extra'if m=='Extra2'else 'ExtraE'if m=='Extra12'else m):m for m in conf['arms'][panel]}
    by=defaultdict(dict);err=[];seen=set();cost=Counter();time_diff=[]
    for v in rows(W/f'{panel}.csv'):
        u=v['id'];met=v['method'];k=rev[met]
        i=next(j for j in ('0','1')if (W/(('fw'if panel=='hard'else 'sf')+j)/k/(u+'.gz')).exists())
        tags=['fw'+i,'bw'+i]if panel=='hard'else ['sf'+i,'sb'+i]
        a,b=[read_match(W/t/k/(u+'.gz'))for t in tags]
        assert a[:2]==b[:2] and a[0]==int(v['hp'])
        assert (u,k)not in seen
        seen.add((u,k));by[met][u]=a[0]
        delta=compare((a[2]+b[2])*.5,float(v['seconds']));time_diff.append(delta)
        cost[met]+=(a[2]+b[2])/2
        if k=='Compat':assert a[:2]==read_match(W/tags[0]/'P'/(u+'.gz'))[:2]
    assert len(seen)==len(conf['arms'][panel])*len(conf[panel])
    for k in by:
        err.append(compare(tables['perf'][k]['total'],cost[k]))
    load=lambda m:np.array([by[m][k] for k in draws['keys']])
    out={m:scorer(load(m))for m in by}
    for m in by:err.append(compare(out[m],tables['perf'][m]['hp']))
    for label,value in tables['comp'].items():
        a,b=label.split('-');x=load(a);y=load(b)
        err.append(compare(scorer(x-y),value['delta']))
        err.append(compare(scorer((x>0).astype(int)-(y>0).astype(int)),value['wins']))
        assert sum((x>0)&(y==0))==value['rescue'] and sum((x==0)&(y>0))==value['lost']
    if panel=='hard':
        cp=read(W/'stat/cross.gz');pairs={};none=0
        for r in rows(W/'swap.csv'):
            u=r['id'];q=by['Plan'][u];d=by['B12'][u]
            b,c=[read_match(W/f'cross/{g}/{u}.gz')[0]for g in ['BN','NB']]
            assert [q,b,c,d]==[int(r[k])for k in ('y00','y01','y10','y11')]
            pairs[u]=[st.mean((c-q,d-b)),st.mean((b-q,d-c))]
            assert pairs[u][0]+pairs[u][1]==d-q
            if not cp['cross']['NB'][u]['calls']:none+=1
        for i,k in enumerate(['first','later']):
            err.append(compare(scorer([pairs[r][i]for r in draws['keys']]),cp[k]))
    result=dict(rows=len(seen),cost=cost,hp=out,max_error=max(err),clock_error=max(time_diff))
    print(panel,len(seen),max(err),max(time_diff))
    save(W/f'review/{panel}.json',result)
def fixed():
    roster=read(W/'confirmed.json')['fixed']
    draws=read(W/'stat/fixed_draws.gz');score=drawweights(roster,draws,True)
    out=read(W/'stat/fixed.gz')
    action=defaultdict(dict);truth=defaultdict(dict)
    for r in rows(W/'picks.csv'):action[r['root']][r['method']]=r['action']
    for r in rows(W/'tickets.csv'):
        assert r['world'] not in truth[r['root'],r['action']]
        truth[r['root'],r['action']][r['world']]=int(r['hp'])
    sets=set();ret=defaultdict(dict);noise=[];err=[]
    for i,r in enumerate(read(W/'tasks/fixed.json')):
        k=r['root'];assert r['i']==i
        raw=read(W/f'trials/fixed/{k}.gz')
        assert raw['r']==r
        original=read(W/f'capture/fixed/{k}.gz')
        picks={a:d['pick']for a,d in original['records'].items()}
        assert picks==r['picks']
        assert set(r['actions'])==set(picks.values())|{r['nearest'],r['random']}
        for method,j in picks.items():
            a=r['actions'].index(j)
            assert sig([k,r['words'][a]])==action[k][method]
        worlds={}
        for obs in raw['rows']:
            j=obs['a'];w=str(obs['key'])
            assert obs['hp']==truth[k,sig([k,r['words'][j]])][w]
            assert (w,j)not in sets
            sets.add((w,j))
            assert obs['tape'][:len(r['prefix'])+len(r['words'][j])]==r['prefix']+r['words'][j]
            worlds.setdefault(w,{})[r['actions'][j]]=obs['hp']
        assert len(worlds)==16 and all(len(z)==len(r['actions'])for z in worlds.values())
        for method,j in picks.items():ret[method][k]=[worlds[w][j]for w in sorted(worlds)]
        if i<8:
            extra=read(W/f'trials/dense/{k}.gz')
            assert all(str(t['key'])not in worlds for t in extra['rows'])and len(extra['rows'])==32*len(r['words'])
            noise.append(len(extra['rows']))
    recomputed={}
    for key,v in out['comparisons'].items():
        a,b=key.split('-')
        delta=[];win=[]
        for k in draws['keys']:
            u,t=ret[a][k],ret[b][k]
            delta.append(st.fmean(i-j for i,j in zip(u,t,strict=True)))
            win.append(st.fmean(int(i>0)-int(j>0) for i,j in zip(u,t,strict=True)))
        recomputed[key]=score(delta)
        err.extend([compare(recomputed[key],v['delta']),compare(score(win),v['wins'])])
    print('fixed',len(sets),sum(noise),max(err))
    save(W/'review/fixed.json',dict(tickets=len(sets),dense=sum(noise),deltas=recomputed,max_error=max(err)))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='fixed':fixed()
        else:matches(arg)
