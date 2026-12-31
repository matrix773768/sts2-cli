"""Independent counterfactual native checks of reserve proposals. Stop after the first changed commitment."""
from contrast_f5 import *
from time import perf_counter_ns as tick

def actions(l):return {tuple(v['actions'])for v in l['options']}
def evaluate(log,extra):
    idx=log.get('chosen',log.get('chance_override'))
    if idx is not None:return log['scores'][idx],'open'
    if 'additional'in extra:
        e=extra['additional']
        return e['values'][e['actions'].index(e['chosen'])],'contest'if 'option'in e else 'free'
    if 'c_receipts'in extra:
        e=extra['c_receipts']
        return next((e['estimates'].get(o['id'])for o in e['candidates']if o['path'][0]==e['chosen']),None),'first'
    if 'b_receipts'in extra:return extra['b_receipts']['quote'],'B'
    return None,'single'
def inspect_routes(probe,group_name,original,change,detail,roots):
    case=change['case']['id']
    b=change['b'];a,w=[z['result']['world']for z in (original,change)]
    old,new=map(group,(original,change))
    for x,y in zip(a['search_log'],w['search_log']):
        guard()
        j=x['step'];assert y['step']==j and a['tape'][:j]==w['tape'][:j]
        assert x['f5']['ranked']==y['f5']['ranked']
        f=y['f5'];nominated={tuple(i['path']+[i['end']]):i for i in f['witnesses']if i['promoted']}
        baseline,typ=evaluate(x,old[j])
        before=actions(x);after=actions(y)
        changed=x['f5']['commit']!=f['commit']
        priced='scores'in y
        comparison=priced and (y['has_reference']or new[j].get('b_receipts',{}).get('quote')is not None)
        roots.append(dict(group=group_name,id=case,j=j,eligible=int(f['eligible']),checks=f['checks'],hits=len(f['witnesses']),
            nominated=len(nominated),kept=len(set(nominated)&after),
            new=len(after-before),displaced=len(before-after),duplicate0=x['stats']['duplicates'],duplicate1=y['stats']['duplicates'],
            unknown=int(f['eligible']and not f['witnesses']),different=int(changed),steps0=x['stats']['steps'],steps1=y['stats']['steps'],
            cost=f['query_ns'],time0=x['generation_ns'],time1=y['generation_ns'],price0=baseline,source=typ))
        for k,o in enumerate(y['options']):
            path=tuple(o['actions'])
            if path in before or path not in nominated:continue
            z=nominated[path]
            start=tick()
            frames=probe(**pv.hdr(b),actions=a['tape'][:j]+list(path),init=True)
            cost=tick()-start
            assert len(frames)==j+len(path)+1
            mid=frames[-2];bb=mid['board'];mm=mid['detail']
            threat=sum(r['attack'][0]*r['attack'][1] for r in bb['enemies']if r['hp']>0 and r['attack'])
            assert bb['energy']==z['energy']>=1 and bb['block']==z['block']>=threat==z['attack']>0
            assert bb['hand']==z['hand'] and bb['choice']is None and bb['round']==frames[j]['board']['round']
            assert mm[path[-1]]=='EndTurn' and all(mm[i].startswith('PlayCard')for i in z['spend'])
            assert [r['index']for r in frames[j+1:]]==list(path)
            paid=sum(max(0,i-t)for i,t in frames[-1]['paid'])
            win=y.get('chosen',y.get('chance_override'))==k
            score=y['scores'][k]if priced else None
            executed=win and w['tape'][j:j+len(path)]==list(path)
            detail.append(dict(group=group_name,id=case,j=j,k=k,path='.'.join(map(str,path)),attack=threat,block=bb['block'],energy=bb['energy'],
                hp=bb['hp'],usable=len(z['spend']),verified=1,paidAtEnd=paid,quoted=int(priced),comparable=int(comparison),quote=score,old=baseline,source=typ,
                delta=score-baseline if priced and baseline!=None else '',novelEnd=int(o['end'] not in [i['end']for i in x['options']]),
                chosen=int(win),executed=int(executed),why='accepted'if win else 'singleton'if not priced else 'no base'if not comparison else
                'B hold'if 'b_receipts'in new[j]and not new[j]['b_receipts']['applied']else 'D replaced'if y.get('por_replaced')==k else 'rank/order',
                full_ns=cost,frame=sig(frames[j:])))
        if changed:break
def run():
    setup()
    detail=[];roots=[]
    with closing(pv.g.Probe('g3'))as g:
        for name in ('survey','cases','paired'):
            for p in sorted((W/name/'p').glob('*.gz')):
                inspect_routes(g,name,get(W/name/'c'/p.name),get(p),detail,roots)
            print(name,len(roots),len(detail),flush=True)
    assert any(q['executed']for q in detail)and any(q['comparable']and not q['chosen']for q in detail)
    table('PROPOSALS',detail)
    table('RESERVE',roots)
if __name__=='__main__':run()
