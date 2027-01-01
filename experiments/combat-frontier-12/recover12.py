"""Legal DEV supplements. Same reveal, same headbutt, different explicit discard bindings."""
from native12 import *
from law12 import action,pressure
def mine():
    res=[];seen=set();cnt=Counter()
    with closing(Probe())as pr:
        for i in range(360):
            for j,k in enumerate(['w1112Elite','w1112Boss']):
                v=read(W/f'natural/dev/{k}.gz') if i==0 else saved[j]
                if not i and not j:saved={}
                saved[j]=v
                if cnt[k]>=10:continue
                turn=i%2;r=v['records'][turn]
                base=v['tape'][:r['start']]
                ticket=[len(base)-1,1250000000000000+1000*j+i]
                get=lambda tail:pr(k,base+tail,fork=ticket)
                d=get([])
                if not d['nodes']:continue
                root=d['nodes'][0]
                def options(x,kind):
                    return [a for a,m in enumerate(x['m'])if a!=x['masked']and action(x['b'],m)==kind]
                first=options(root,'Headbutt')
                if not first or not options(root,'PommelStrike'):continue
                a=first[0];s=get([a])
                if not s['nodes']:continue
                pending=s['nodes'][0]
                if not pending['b']['choice']or pending['b']['choice']['kind']!='PutBack':continue
                alts=[];used=set()
                for option,t in enumerate(pending['b']['choice']['options']):
                    if t[0]in used:continue
                    used.add(t[0])
                    y=get([a,option])
                    if not y['nodes']:continue
                    b=y['nodes'][0];draw=options(b,'PommelStrike')
                    if not draw or not b['b']['top']:continue
                    u=get([a,option,draw[0]])
                    if not u['nodes']:continue
                    after=u['nodes'][0]
                    assert b['b']['top'][0]['kind']==t[0]
                    h=after['b']['hand'];old=len(b['b']['hand'])
                    if len(h)<old or h[old-1]['kind']!=t[0]:continue
                    ok=bool(options(after,t[0]))
                    alts.append(dict(option=option,draw=draw[0],card=t[0],can=ok,b=b,after=after,events=u['trail'][-1]['events']))
                pair=next(([x,y]for x in alts for y in alts if x['can'] and not y['can']),None)
                if not pair or sig(root['b'])in seen:continue
                seen.add(sig(root['b']));cnt[k]+=1
                res.append(dict(k=k,s=base,ticket=ticket,first=a,root=root,pending=pending,pair=pair))
                print(i,k,len(res),[x['card']for x in pair],flush=True)
            if min(cnt[v['id']]for v in saved.values())>7:break
    print(cnt)
    save(W/f'review/retrieve{len(res)}.gz',res)
if __name__=='__main__':mine()

