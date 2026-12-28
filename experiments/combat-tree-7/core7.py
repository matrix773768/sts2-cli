from tools7 import *
def smoke(tag):
    pins();report=[];ct=Counter()
    with serve(tag)as p,ref()as alt:
        for label,r,s,budget,(l,h)in diag():
            if label not in ('53','126','72','392-1520+2','478','231'):continue
            rd=Reader(alt,r)
            for style,target in ((0,INF),(15,1),(15,Q+h if h<INF else 10*Q)):
                v=band(p,r,s,3800,420,style,14,1,target,2);o=v['O7'][0]
                assert o[0]<=h and o[1]>=l
                ct.update(checkband(rd,s,14,1,v));ct['verified']+=1
                report.append([label,style,target,o,v['M7'][0][2]])
            z=band(p,r,s,0)
            assert z['O7'][0][:2]==[0,INF]
            if label=='392-1520+2':
                shallow=band(p,r,s,700,88,0,12,0,INF,2)
                assert report[-3][3][:2]==[0,0]and shallow['M7'][0][2]==25
                ct.update(checkband(rd,s,12,0,shallow));ct['verified']+=1
        for i in (76,609):
            y=prev(f'legacy/{i}.json');r=dict(code=y['code'],state=y['s'])
            rd=Reader(alt,r)
            for level,(b,t,c,d)in enumerate([(12,0,700,88),(14,1,1800,112),(16,2,9000,420)],1):
                v=band(p,r,y['s'],c,d,0,b,t,INF,2)
                o=v['O7'][0]
                assert o[0]<=prev(f'pilot/t{i}.gz')['O'][0][2] and o[1]>=prev(f'pilot/t{i}.gz')['O'][0][1]
                ct.update(checkband(rd,y['s'],b,t,v));ct['verified']+=1
                report.append([i,b,t,o,v['M7'][0][2]])
    save('check/core-'+tag+'.json',dict(stats=ct,rows=report));print(ct)
def compare(tag):
    pins();ls=list(diag());at=elapsed()
    (OUT/'tactical').mkdir(exist_ok=True)
    def worker(w):
        with serve(tag)as p:
            for label,r,s,budget,(l,h)in ls[w::4]:
                dest=f'tactical/{label}.gz'
                if (OUT/dest).exists():continue
                base=old.roots(old.play(p,r,0,0,budget,flags=9,state=s))[0]
                v=pilot.game(p,r,0,pilot.config('P',70000,1,4,1000,2),log=1,state=s,budget=budget)
                b0=next((z for z in v.get('A6',[])if z[1]==base['idx']),None)
                cut=b0[7]if b0 else base['c']*Q
                rows=[]
                for b,t,cap in ((12,0,2800),(14,1,8000),(16,2,24000),(18,3,64000)):
                    for style,goal in [(0,INF),(3,INF),(15,max(cut,1)),(13,max(cut,1)),(14,max(cut,1))]:
                        z=band(p,r,s,cap,840,style,b,t,goal);o=z['O7'][0]
                        assert o[0]<=h and o[1]>=l
                        rows.append(dict(b=b,t=t,cap=cap,style=style,goal=goal,lo=o[0],hi=o[1],best=o[2],meter=z['M7'][0],ns=z['ns']))
                save(dest,dict(id=label,base=base,price=v,cut=cut,rows=rows))
                print(label,round(elapsed()-at,2))
    with ThreadPoolExecutor(4)as pool:list(pool.map(worker,range(4)))
    out=[]
    for label,r,s,budget,(l,h)in ls:
        a=get(f'tactical/{label}.gz')
        for style in [0,3,15,13,14]:
            rows=[t for t in a['rows']if t['style']==style]
            first=next((t for t in rows if t['hi']<a['cut']),None)
            upper=min(t['hi']for t in rows);lower=max(t['lo']for t in rows)
            out.append(dict(id=label,style=style,base=ratio(a['cut']),L=ratio(lower),U=ratio(upper),exact=int(upper==lower),
                strict=int(upper<a['cut']),first=first['b']if first else '',work=sum(t['meter'][2]for t in rows if not first or t['b']<=first['b']),
                ms=sum(t['ns']for t in rows if not first or t['b']<=first['b'])/1e6))
    table('TARGET.csv',out)
    for style in [0,3,15,13,14]:
        r=[u for u in out if u['style']==style]
        print(style,sum(u['strict']for u in r),sum(u['exact']for u in r),sum(u['work']for u in r),round(sum(u['ms']for u in r)))
if __name__=='__main__':
    for cmd in sys.argv[2:]:globals()[cmd](sys.argv[1])
