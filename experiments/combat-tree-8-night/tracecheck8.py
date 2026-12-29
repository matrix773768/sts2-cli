"""Reconcile arm-invariant information, selected sets, ranking and first action differences from saved files."""
from blind8 import *
from post8 import report,receipt,check_light
from summary8 import blob
def compare():
    f=locked()
    b=defaultdict(Counter);integrity=Counter();ties=[]
    for d in entries():
        if d['slot']%128==0:check_light()
        group={a:blob(arm_file(d,a))for a in d['play']}
        if any(r['status']!='FULL'for r in group.values()):continue
        z={a:q['result'] for a,q in group.items()}
        if 'U'not in z:z['U']=z['T']
        # Equal complete histories must have identical observation hashes, actual fees and names.
        for i,a in enumerate(d['play']):
            for j in range(i):
                h=d['play'][j];v,w=z[a],z[h]
                n=0
                for x,y in zip(v['tape'],w['tape']):
                    if x!=y:break
                    n+=1
                assert v['projection'][:n+1]==w['projection'][:n+1]
                assert v['fees'][:n]==w['fees'][:n]
                integrity['compared']+=1;integrity['same_moves']+=n;integrity['same_obs']+=n+1
                if v['tape']==w['tape']:
                    assert all(v[k]==w[k]for k in ['won','settled','paid','drink','discard'])
                    integrity['entire']+=1
        p=z['K'];r=z['R']
        for i,(v,w) in enumerate(zip(p['rows'],r['rows'])):
            assert all(v[k]==w[k]for k in ('k','hp','t','menu'))
            x=v['s'];y=w['s']
            if 'winner'not in x:
                assert x==y and v['a']==w['a']
                continue
            assert x['menus']==y['menus']and x['base']==y['base']
            assert x['shortlist'][:2]==y['shortlist'][:2]and x['window'][2]==y['window'][2]
            assert x['count'][:8]==y['count'][:8]
            assert [a[:3]for a in x['q']]==[a[:3]for a in y['q']]
            k=x['window'][0];j=y['window'][0];n=len(set(k)-set(j))
            assert j==[0,1,2,3]and len(k)==4
            movement=max(abs(t[3]-u[3])for t,u in zip(x['q'],y['q'],strict=True))
            if not n:
                assert movement<1e-8
                if x['winner']!=y['winner']:ties.append([d['id'],i,movement])
            sw=x['winner']!=y['winner']
            for scope in ['All',d['cell']]:
                for row in [n,'all']:
                    c=b[scope,row];c.update(roots=1,sets_different=int(n>0),order_only=int(not n and k!=j),
                        reordered=int(k!=j),moves=int(movement>1e-7),flip=int(sw),first=int(sw and v['a']!=w['a']),
                        same_base_k=int(x['winner']==x['base'][0]),same_base_r=int(y['winner']==x['base'][0]),
                        only_k=int(sw and y['winner']==x['base'][0]),only_r=int(sw and x['winner']==x['base'][0]))
                    if sw:
                        c.update(rescue=int(p['won']and not r['won']),lost=int(r['won']and not p['won']),
                            delta=p['settled']-r['settled'],plus=int(p['settled']>r['settled']),minus=int(p['settled']<r['settled']))
            if sw:break
    out=[]
    for scope in ['All',*CELLS]:
        for n in ['all',0,1,2,3,4]:
            rec=b[scope,n]
            if rec:
                out.append(dict(scope=scope,replaced=n,**dict(rec),per_flip=round(rec['delta']/rec['flip'],5)if rec['flip']else''))
    info('paired readback',integrity,'ties',ties[:2]);info(out[0],out[1])
    assert out[0]['flip']==962 and out[0]['reordered']==6302 and out[0]['roots']==11243
    receipt('review/alignment.json',dict(integrity=integrity,order_only_changes=ties))
    report('ALIGNMENT.csv',out)
if __name__=='__main__':compare()
