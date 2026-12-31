"""Expanded reconstruction using frozen telemetry and restored competitors. Diagnostic only."""
from lab_f6 import *
def summ(g):
    return [sum(round(16*row[k])for row in g)/(16*len(g))for k in ('gain','lost','missO','missN','delta')]
def run(write):
    data=[];added=[];rows=[];qty=Counter()
    for path in sorted((W/'roots/J').glob('*.gz')):
        id=path.stem
        run=get(path)['result']['world']
        other=get(W/'rest/J'/path.name)['result']['world']
        assert run['tape']==other['tape']
        auto=get(W/'realized/N'/path.name)['result']['world']
        common=True;first='';change=0
        for l,h in zip(run['search_log'],other['search_log'],strict=True):
            f=l['f6'];z=h['f6'];step=l['step']
            assert step==h['step']and f['commit']==z['commit']
            if not f.get('offer'):continue
            assert f['price']==z['price']
            pl=f['offer']['offline'];more=z['offer']['offline']
            assert pl['keys']==more['keys']
            assert set(map(tuple,more['joint']))==set(map(tuple,pl['old']))-set(map(tuple,pl['joint']))
            words=pl['joint']+more['joint'];outcomes=f['offline']+z['offline']
            joint=dict(zip(map(tuple,words),outcomes,strict=True))
            assert len(joint)==len(outcomes)
            def avg(w,t):
                a=joint[w];assert len(a)==24 and all(tuple(x['tape'][:len(w)])==w for x in a)
                return sum(x['hp']for x in (a[:8]if t==0 else a[8:]))/(8 if not t else 16)
            for y in more['joint']:
                v=joint[tuple(y)]
                if any('error'in x for x in v):
                    qty['unresolved']+=1;continue
                added.append(dict(id=id,j=step,path='.'.join(map(str,y)),train=avg(tuple(y),0),test=avg(tuple(y),1),
                    wins=sum(r['won']for r in v[8:]),drink=sum(r['potions']for r in v[8:])))
            old=list(map(tuple,pl['old']));new=list(map(tuple,f['offer']['words']))
            assert not any(x is None for x in f['price']['values'])
            allw=list(dict.fromkeys(old+new));assert new[0]==old[0]
            qty['old']+=len(old);qty['new']+=len(new);qty['joint']+=len(allw)
            qty['extra']+=len(more['joint'])*24
            best=[max(menu,key=lambda w:avg(w,0))for menu in (old,new,allw)]
            sel=new[f['shadow']];changed=sel!=old[0]
            if changed and common:
                first=step;common=False
                assert auto['tape'][:step]==run['tape'][:step]
                assert auto['tape'][step:step+len(sel)]==list(sel)
            change+=changed
            n=l['count'];group=('0'if n==0 else '1'if n==1 else 'many')+('-full'if l['stats']['steps']==192 else '-free')
            for t in (0,1):
                o,a,b,u,v=[avg(w,t)for w in best+[old[0],sel]]
                assert v-u==(b-o)-(b-a)+(o-u)-(a-v)
                data.append(dict(id=id,j=step,group=group,test=t,changed=int(changed),O=len(old),N=len(new),J=len(allw),
                    bestO='.'.join(map(str,best[0])),bestN='.'.join(map(str,best[1])),bestJ='.'.join(map(str,best[2])),
                    gain=b-o,lost=b-a,missO=o-u,missN=a-v,delta=v-u))
        a,b=[r['settled'][0]['hp']for r in (run,auto)]
        rows.append(dict(id=id,changed=change,first=first,C=a,N=b,delta=b-a))
    assert len(data)==538 and len(added)==5211 and not qty['unresolved']
    print(qty,len(added))
    for t in (0,1):
        for group in ['all','changed','0-full','0-free','many-full','many-free','1-free']:
            g=[x for x in data if x['test']==t and (group=='all'or x['group']==group or group=='changed'and x['changed'])]
            print(t,group,len(g),*[round(x,4)for x in summ(g)])
    print('real',sum(x['delta']for x in rows),sum(x['first']!=''for x in rows))
    if write:
        table('REST',added);table('BROAD',data);table('HISTORY',rows)
if __name__=='__main__':run('write'in sys.argv)
