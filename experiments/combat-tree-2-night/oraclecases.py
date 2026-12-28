from optlocal import *
def redraw():
    rows=oldrows();r=rows['30210']
    with lifted()as m,host()as u:
        g=adapt(r)
        for t in [3,4]:
            name=f'rw{t}'
            v=certificate(m,u,g,g.init,t,name,cap=900000,limit=140000000,dual=t==3)
            print(name,summary(v),v['v'].get('nodes'),v.get('lo'))
def candidate(m,u,g,init,acts,N,cap=120000,limit=8000000):
    s=tuple(init);fee=0
    for j,a in enumerate(acts):
        c,d,t,z,rows=matches(m,u,g,s,a)
        fee+=c
        if j+1<len(acts):
            assert t==d==0 and len(rows)==1
            s=rows[0][1]
    result=dict(acts=acts,fee=fee,draw=d,turn=t,den=z,T=N)
    answers=[];vals={};lo=Fr(fee);hi=Fr(fee)
    for w,y in rows:
        if y not in vals:
            if y[3]==0:vals[y]=dict(lo='0',up='0')
            else:vals[y]=m.solve(g,y,N-t,cap=cap,limit=limit)
        v=vals[y];answers.append(dict(w=w,state=y,v=v))
        if 'stop'in v:
            result.update(stop=v['stop'])
            return dict(result,records=answers)
        lo+=Fr(v['lo'])*w/z
        if hi is not None:
            hi=hi+Fr(v['up'])*w/z if v['up']!='inf'else None
    return dict(result,lo=str(lo),up=str(hi)if hi is not None else 'inf',records=answers)
def nochoice():
    rows=oldrows();r=rows['30210']
    with lifted()as m,host()as u:
        g=adapt(r)
        v=get('scout/30210-D1.gz')
        for j,f in enumerate(v['F']):
            if code(f)[0]!=81:continue
            out=f'compare/pass{j}.gz'
            if not (OUT/out).exists():
                ans=candidate(m,u,g,g.init,code(f),3)
                save(out,ans)
            a=get(out);print(j,a.get('lo'),a.get('up'),a.get('stop'))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
