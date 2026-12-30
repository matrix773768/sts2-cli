"""Audit the difference between having played EndTurn, resolving a prompt,
and a real new turn with free action choices. Only observed probability flows."""
from traceledger import *
def reached(tree,detail,policy,j):
    z=Counter();turn0=detail[0]['turn']
    def rec(i,h,p,seen):
        edge=tree[i][4][h];incoming=detail[i]['paths'][h][1]
        end=incoming[-1]=='EndTurn'
        if not edge[-1]:return
        for w,real,via,b,k,*_ in edge[-1]:
            q=p*real
            if q<=0. or k<0:continue
            child=detail[k];nextTurn=child['turn']>turn0
            sequence=child['paths']
            prompt=all(x[1][0].startswith('CombatResolveChoice')for x in sequence)
            free=len(sequence)>1
            attempted='end'in seen or end
            local={'end':end,'after_end':attempted and free,'advanced':nextTurn,
                'futureFree':nextTurn and free,'normalFree':nextTurn and free and not prompt,
                'samePrompt':attempted and not nextTurn and free and prompt,
                'firstPrompt':end and not nextTurn and prompt,
                'nextHand':nextTurn and bool(child['hand'])and not prompt,
                'nextAttackIntent':nextTurn and child['threat']>0,
                'preHitPositive':nextTurn and child['hp']<detail[0]['hp'],
                'moreThanOne':child['turn']>turn0+1}
            flags={k for k,v in local.items()if v and k not in seen}
            for s in flags:z[s]+=q
            rec(k,policy[k],q,seen|flags)
    rec(0,j,1.,set())
    assert z['normalFree']<=z['futureFree']+1e-8 and z['futureFree']<=z['advanced']+1e-8
    return z
def summarize():
    ref=get('verify/backups.gz')
    base={(x['key'],x['m'],x['stage']):x for x in ref['data']}
    fields='end after_end advanced futureFree normalFree samePrompt firstPrompt nextHand nextAttackIntent preHitPositive moreThanOne'
    out=[];records=[]
    for name,h in ref['manifest'].items():
        f=OUT/'detail/hf'/(name+'.gz')
        assert digest(f)==h
        item=read(f);s=item['s'];tree=item['trace']['tree'];detail=s['details']
        for m in (2,12):
            acts,_,_=policy(tree,m)
            for j,k in [(1,'search'),(2,'commit')]:
                c=reached(tree,detail,acts,ledger(item)[m][j])
                old=base[name,m,k]
                for a,b in [('after_end','next'),('advanced','turn'),('end','ended')]:near(c[a],old[b],1e-7)
                records.append(dict(key=name,m=m,stage=k,cell=old['cell'],donor=old['donor'],**{key:c[key]for key in fields.split()}))
    for (m,k),rows in groups(records,'m stage'):
        for group in ['all','Boss','other']:
            vals=[v for v in rows if group=='all'or v['cell'].endswith('Boss')==(group=='Boss')]
            out.append(dict(mode=m,stage=k,group=group,n=len(vals),**brief(vals,fields),
                near_zero=sum(x['normalFree']<.01 for x in vals),prompt_big=sum(x['samePrompt']>.50 for x in vals)))
    output('EVENTS',out)
    if not (OUT/'verify/event.gz').exists():save('verify/event.gz',orjson.dumps(records))
    else:assert records==get('verify/event.gz')
    print([x for x in out if x['group']=='all'])
if __name__=='__main__':summarize()
