"""Ablations on later environment keys within the same engineering worlds."""
from joint7 import *
import child7 as child
def script(p,r,key,opt,b,m=0,s=None,verbose=False):
    cfg=old.cfg(m,b);cfg[-1]=((abs(opt)+(512 if verbose else 0))<<16)+(32768 if opt<0 else 0)
    v=ask(p,r,'supp7',[*cfg,key,int(s!=None),*(s or [])])
    if s==None:assert old.check(v)and v['B'][0][3]==sum(t in DRINK for t in flat(v))
    return v
def start(arm,p,r,key,b,m=0):
    if arm=='tree':return game(p,r,key,param(),b,m,0)
    if arm=='legacy':return joint(p,r,key,param(),b,m)
    if arm=='dual':return joint(p,r,key,exact_low(),b,m)
    if arm=='speed':return game(p,r,key,adaptive()['fast'],b,m,0)
    if arm=='modest':return game(p,r,key,adaptive()['low'],b,m,0)
    if arm=='rank':return game(p,r,key,rank_plan(),b,m,0)
    if arm=='early':return game(p,r,key,adaptive()['skip'],b,m,0)
    if arm.startswith('c:'):
        flags,live=child.plans7()[arm[2:]]
        return child.play(p,r,key,flags,b,m,exec_now=live)
    if arm.startswith('i:'):return script(p,r,key,int(arm[2:]),b,m)
    raise ValueError(arm)
def define():
    out={}
    for b in (24,58):
        names=['tree','i:8','i:93','i:349','i:-93','i:7','i:263','i:-7','c:low','c:both','c:debit']
        if b==58:names+=['dual','legacy','speed','modest','rank','early']
        for a in names:out[str(b)+'_'+a]=(b,a)
    for b in [52,62,66,72,78]:out[str(b)+'_tree']=(b,'tree')
    return out
def dev(tag,n):
    pins();n=int(n)
    plans=define();a=group('pilot');at=elapsed();d=OUT/'holddev'/tag
    save(d/'plan.json',dict(n=n,first=8,arms=plans,tag=tag))
    def worker(w,items):
        with serve(tag)as p:
            game(p,a[0],0,param(),8)
            for ix in items:
                f=d/f'{ix}.gz'
                if f.is_file():continue
                i=ix%24;k=8+ix//24;r=a[i];key=limit_key(r,k)
                games={}
                for name in rotate(list(plans),ix):
                    b,arm=plans[name]
                    v=start(arm,p,r,key,b);games[name]=v
                cross(games['58_tree'],games['58_dual'],games['58_legacy'])
                for label in ('speed','modest','rank','early','legacy'):cross(games['58_tree'],games['58_'+label])
                save(f,dict(i=i,k=k,key=key,games=games))
                if ix%48==0:print(ix,round(elapsed()-at),watch())
    schedule(range(n),6,worker);summarize(tag)
def summarize(tag):
    d=OUT/'holddev'/tag;plan=get(d/'plan.json')
    data=[get(d/f'{i}.gz')for i in range(plan['n'])]
    summaries=[]
    for u,(b,arm)in plan['arms'].items():
        comp=24 if b==24 else 58
        ref=str(comp)+'_tree'
        pairs=[(x['games'][ref],x['games'][u])for x in data]
        ts=[z for _,v in pairs for z in v.get('Z7',[])]
        cs=[z for _,v in pairs for z in v.get('C7',[])]
        diff=[a['B'][0][0]-x['B'][0][0]for a,x in pairs]
        worlds=[sum(diff[i::24])/len(diff[i::24])for i in range(24)]
        triggers=[y['T'][take(y)][4]for _,y in pairs if take(y)!=None]
        val=mean(diff);k=max(range(24),key=lambda i:abs(worlds[i]))
        row=dict(key=u,ref=ref,arm=arm,b=b,n=len(pairs),avg=mean(v['B'][0][0]for _,v in pairs),net=val,up=sum(i>0 for i in diff),down=sum(i<0 for i in diff),
            w_up=sum(y>0 for y in worlds),w_down=sum(y<0 for y in worlds),drop=mean(y for i,y in enumerate(worlds)if i!=k),
            changed=sum(flat(a)!=flat(v)for a,v in pairs),dose=sum(v['B'][0][3]-a['B'][0][3]for a,v in pairs),ms=mean(v['wall']/1e6 for _,v in pairs),
            cpu=mean(v['cpu']/1e6 for _,v in pairs),probes=sum(z[1]for z in ts)+sum(z[5]for z in cs),proof=sum(z[6]for z in ts)+sum(z[7]for z in cs),
            prior=triggers.count(6),new=triggers.count(1),fixed=triggers.count(5),other=triggers.count(3),
            bill=sum(z[5]for z in ts)+sum(z[9]for z in cs))
        summaries.append(row);print(u,row['changed'],sum(diff),row['up'],row['down'],round(row['ms']),row['new'],row['fixed'],row['prior'])
    table('FOLLOW_'+tag+'.csv',summaries)
if __name__=='__main__':dev(*sys.argv[1:])
