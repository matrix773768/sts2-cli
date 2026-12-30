"""Independent, post hoc reconstruction of the two intervention experiments."""
from activeenv import *
from statistics import mean,stdev
from math import sqrt
import recount10
def value(h,bonus=48):
    assert h is not None and h>=0
    return h+(bonus if h else 0)
def nomination(a,b):
    change=[abs(x-y)for x,y in zip(a,b,strict=True)]
    return change.index(max(change))+1 if max(change)>=2 else 0
def byside(a,b,bonus):
    assert len(a)==len(b)and all(len(z)==2 for z in a+b)
    u,v=[mean(value(y[i],bonus)-value(x[i],bonus)for x,y in zip(a,b,strict=True))for i in range(2)]
    prior,after=[mean(value(z[0],bonus)-value(z[1],bonus)for z in x)for x in (a,b)]
    assert abs(after-prior-u+v)<1.e-8
    return dict(left=u,right=v,relative=u-v,base=prior,new=after)
def murows():
    rows=[]
    for t in get('pairs.json')['items']:
        id=t['r']['id'];p=get(f'junction/pilot/{id}.gz');c=p['chosen']
        assert c==nomination(*p['hits'])
        a=get(f'junction/mu/{id}.gz')
        orig=a['0']['data']
        z=get(f'junction/judge/{id}.gz')['data']
        assert z['start']!=orig['start']and p['data']['start']not in (z['start'],orig['start'])
        assert len(z['runs'])==16 and all(len(v['data']['runs'])==34 for v in a.values())
        q=mean(value(pair[0][0])-value(pair[1][0])for pair in z['runs'])
        for name,k in [('actual',0),('defense',2),('nominated',c),('native',t['native_kind'])]:
            x=a[str(k)]['data'];counts=[0,0]
            for ix,(_,note)in enumerate(x['observations']):
                j=ix%2;i=ix//2
                u=x['runs'][i][j];v=orig['runs'][i][j]
                assert u[8][0][0]==v[8][0][0]==t['plans'][j]
                if note:
                    step,stamp,obs=note
                    assert obs['kind']==k-1 and obs['base']!=obs['alternative']
                    assert u[8][:step]==v[8][:step]and u[8][step][0]==[obs['alternative']]and v[8][step][0]==[obs['base']]
                    sig=14695981039346656037
                    for seq,_,_ in u[8][:step]:
                        for code in seq:sig=((sig^code)*1099511628211)%(1<<64)
                    assert stamp==sig
                    counts[j]+=1
                else:assert u[:7]==v[:7]and u[8]==v[8]
            pair=byside(*[[[item[0]for item in row]for row in y['runs']]for y in (orig,x)],48)
            rows.append(dict(entry=id,cell=t['r']['cell'],step=t['step'],method=name,kind=k,trigger_a=counts[0],
                trigger_b=counts[1],**pair,b7=q,error_before=abs(pair['base']-q),error_after=abs(pair['new']-q),
                agree_before=int(pair['base']*q>0),agree_after=int(pair['new']*q>0),wall_ms=a[str(k)]['wall']/1e6))
    return rows
def native(batch):
    rec=[];c=Counter()
    cfg=ten.get('freeze.json')['cfg']
    for f in sorted((OUT/'entrance'/batch/'main').glob('*.gz')):
        d=get(f.relative_to(OUT));r=d['r'];a=d['runs']
        for name in ('T','off','fix','pair','defend','extend'):
            if name not in a:continue
            x=a[name]['result']
            if x['backend']=='native':
                cfg1=cfg if name!='extend'else dict(cfg,look=dict(cfg['look'],samples=52))
                c.update(recount10.tree(x,cfg1))
                if name=='off':
                    prev=a['T']['result']['log']
                    for pre,post in zip(prev,x['log'],strict=True):
                        assert pre[0]==post[0]and pre[4]=={k:v for k,v in post[4].items()if k!='cx'}
            else:
                assert x['backend']=='v30'
                recount10.anchor(x,a['T']['result'])
                c['v30']+=1
        x=a['pair']['result'];y=a['fix']['result']
        assert x['tape']==y['tape']and x['settled']==y['settled']
        for u,v in zip(x.get('log',[]),y.get('log',[]),strict=True):
            b=u[-1];t=v[-1]
            assert u[:2]==v[:2]and all(b[k]==t[k] for k in b if k!='cx')
            if 'cx'not in b:continue
            z=b['cx'];j=b['challenger'];ticket=z['rule']
            assert z['pilot']==t['cx']['pilot']and z['picked']==t['cx']['picked']
            assert ticket==(nomination(z['pilot'][0],z['pilot'][j])if j else 0)
            c['nominated']+=int(ticket>0)
            c['triggered']+=sum(z['picked'])
            res=dict(entry=r['id'],cell=r['cell'],step=u[0],turn=u[1],challenger=j,rule=ticket,
               pilot=b['n'],calls=z['calls'],eligible=z['spots'],trigger_a=z['picked'][0],trigger_b=z['picked'][1],
               clipped=b['clipped'],final=b['best'],original=b['best'],left=0.,right=0.,relative=0.,base=None,new=None)
            if ticket and not b['clipped']:
                assert len(z['original'])==len(z['alternative'])==34
                assert b['test']==[list(v)for v in zip(*z['alternative'])]
                res.update(byside(z['original'],z['alternative'],46))
                votes=[value(k,46)-value(h,46)for h,k in z['original']]
                fee=.6+.2*stdev(votes)/sqrt(34)+(.8 if b['agreed']is None or b['options'][j][2]<0 else 0)
                res['original']=j if mean(votes)+min(0,b['options'][j][1])*.45>fee else 0
                c['changed']+=int(res['original']!=b['best'])
            elif ticket:
                res.update(left=None,right=None,relative=None,original=None)
            rec.append(res)
    return rec,c
if __name__=='__main__':
    a,c=native('dev');print(c)
    rows=murows()
    for m in ('actual','defense','nominated','native'):
        x=[r for r in rows if r['method']==m]
        print(m,len(x),[round(mean(t[k]for t in x),3)for k in ('left','right','relative','error_before','error_after','agree_before','agree_after')])
