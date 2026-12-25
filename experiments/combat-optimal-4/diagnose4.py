from cert4 import *
from paired4 import boot,stats
CATEGORIES='optimal available prefix absent deviated unclear unresolved'.split()
def classify(p):
    if not p['resolved']or p['hit']=='unknown':return 'unresolved'
    if p['hit']=='opt':return 'optimal'
    if p['selection'] is not None and not p['selection'][2]:return 'deviated'
    if p['complete']:return 'available'
    if p['prefix']:return 'prefix'
    if p['pool']=='miss':return 'absent'
    return 'unclear'
def decisions(strict=True):
    detail=[];parts=[];fail=[];counts=Counter()
    for i in order:
        for a in g2:
            f=records(i,a)
            if not strict and not f.exists():continue
            raw0=read(f)
            for arm in 'PW':
                data=[x for x in raw0['rows']if x['arm']==arm]
                pop=[r for r in read(K/'design.json')['paired']if r[1]==i]
                assert [x['s']for x in data]==[p[0]for p in pop]
                n=len(data);ps=[p for x in data for p in x['log']];by=Counter();cost=defaultdict(F);totals=[]
                for x in data:
                    y=read(dst(x['s'],i,a))[arm]
                    logs={r['step']:r for r in y['w']['log']}
                    assert x['digest']==y['digest']and x['win']==y['win']
                    path=F(0)
                    for j,p in enumerate(x['log']):
                        log=logs.get(p['off'])
                        group=classify(p);counts[group]+=1;by[group]+=1
                        v=F(p['value']);u=high(p['upper']);l,h=interval(p['Q'])
                        assert str(max(F(0),l-u))==p['lo']and str(h-v)==p['hi']
                        lo=F(p['lo']);path+=lo;cost[group]+=lo
                        if p['after']:by['after']+=1;cost['after']+=lo
                        if group=='unresolved':fail.append(dict(i=i,a=a,arm=arm,master=x['s'],index=j,lo=p['lo'],hi=p['hi']))
                        if p['pool']=='opt':by['pool_opt']+=1
                        if p['complete']:by['full_opt']+=1
                        if p['selection']is not None:
                            by['logged']+=1
                            if p['selection'][1]=='opt':
                                by['selected']+=1;by['honored']+=int(p['selection'][2]);by['converted']+=int(p['hit']=='opt')
                            if not p['selection'][2]:by['diverged']+=1
                            if group=='available'and p['selection'][1]=='miss':by['wrong_pick']+=1;cost['wrong_pick']+=lo
                        if not p['n']:by['empty']+=1
                        if not log:by['unlogged']+=1
                        elif not p['n']and log['stats'].get('reference_stop')=='mechanism_rng':by['rng']+=1;cost['rng']+=lo
                        if p['pool']=='unknown':by['uncertain']+=1
                    totals.append(float(path))
                amount=stats(totals,boot(i,pop))
                row=dict(i=i,a=a,arm=arm,n=n,deaths=sum(1-x['win']for x in data),segments=len(ps),miss=sum(p['hit']=='miss'for p in ps),resolved=sum(p['resolved']for p in ps),pool=by['pool_opt'],complete=by['full_opt'],prefix_only=by['pool_opt']-by['full_opt'],selected_logged=by['logged'],selected_opt=by['selected'],honored_opt=by['honored'],executed_opt=by['converted'],deviations_total=by['diverged'],no_candidates=by['empty'],no_log=by['unlogged'],unknown_pool=by['uncertain'],post_draw=by['after'],post_draw_miss=sum(p['after']and p['hit']=='miss'for p in ps),post_draw_hp=float(cost['after']/n),mechanism_rng=by['rng'],mechanism_hp=float(cost['rng']/n),wrong_pick=by['wrong_pick'],wrong_pick_hp=float(cost['wrong_pick']/n),path_gap_L=amount['mean'],lo95=amount['lo'],hi95=amount['hi'],path_gap_U=float(sum(high(p['hi'])for p in ps)/n))
                for k in CATEGORIES:row.update({k:by[k],k+'_hp':float(cost[k]/n)})
                detail.append(row)
                for post in (False,True):
                    for k in CATEGORIES:
                        w=[p for p in ps if p['after']==post and classify(p)==k]
                        if not w:continue
                        parts.append(dict(i=i,a=a,arm=arm,post_draw=int(post),category=k,count=len(w),total_L=sum(F(p['lo'])for p in w),total_U=sum(high(p['hi'])for p in w),per_fight_L=float(sum(F(p['lo'])for p in w)/n)))
    print(counts,len(fail),now(),flush=True)
    return dict(DECISIONS=detail,PARTS=parts,UNRESOLVED=fail)
def casefile():
    out=[]
    for a,s,j in [(1,1480124,2),(10,1309768,2),(22,201065,8)]:
        x=next(x for x in read(records(0,a))['rows']if x['arm']=='P'and x['s']==s)
        p=x['log'][j];t=p['depth']
        g,h,b,e,d=p['start'];g,h,b=map(tuple,(g,h,b))
        z=DP('k'+str(width(a,t)));r=Both(a,t)
        def test(g,h,b,e,d,draw,w,n):
            l,u,_,path,c,st,menu,bit=z.call(1,a,t,g,b,h,e,d,True)
            value,opts,_=r.go(g,b,h,e,d)
            assert l==u and [l,u]==value and opts==groups(menu)
            act=p['act']if draw=='before'else x['log'][j+1]['act']if list(h)==x['log'][j+1]['start'][1]else []
            out.append(dict(i=0,a=a,s=s,turn=p['turn'],off=p['off'],t=t,enemy=g[1],hand=hand(h),bag=hand(b),energy=e,block=d,observed=draw,weight=F(w,n),actual=show(act),opt=show(path),optimal_segments='/'.join(show(q)for q,y in menu.items()if y[2]==u),V=l,actual_Q=menu[tuple(act)][1]if act else ''))
            return F(l)
        val=test(g,h,b,e,d,'before',1,1)
        if a!=1:
            c,targets,n,_=boundary(a,g,h,b,e,d,['R'])
            assert val==sum(w*test(v,h2,b2,e2,d2,hand(sub(h2,change(h,7,-1))),w,n)for dt,v,b2,h2,e2,d2,w in targets)/n+c
        z.close();r.close()
    return out
if __name__=='__main__':
    if len(sys.argv)>1:table('TURN',casefile())
    else:
        for k,v in decisions().items():
            if v:table(k,v)
            else:(D/(k+'.csv')).open('x',newline='').write('i,a,arm,master,index,lo,hi\n')
