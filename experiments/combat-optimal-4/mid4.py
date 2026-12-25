from cert4 import *
from online4 import inspect_menu,hit,avail
def mid():
    rows=[];plan=read(K/'design.json')['paired']
    for i in (0,4):
        for a in (1,10):
            data=read(records(i,a))['rows']
            for s,_,k,_h in [r for r in plan if r[1]==i][:4]:
                [x]=[p for p in data if p['s']==s and p['arm']=='P']
                log=[q for q in x['log']if q['turn']>=2]
                if not log:
                    rows.append(dict(i=i,a=a,k=k,s=s,reached=0,lo='0',hi='0'));continue
                f=K/f'mid/{cell(i,a)}-{s}.gz'
                if not f.exists():
                    assert not log[0]['after']
                    g,h,b,e,d=log[0]['start']
                    assert e==3 and d==0
                    z=None;tag=None;levels=[]
                    while avail()<1.4e9:time.sleep(10)
                    begin=tick()
                    for t in list(range(1,13))+list(range(14,31,2)):
                        if tag!=width(a,t):
                            if z:z.close()
                            tag=width(a,t);z=DP('k'+str(tag))
                        st=tick(z.p)
                        r=inspect_menu(a,tuple(g),tuple(h),e,d,z.call(1,a,t,g,b,h,e,d,True))
                        r.update(elapsed(st,z.p),t=t,cumulative=tick()[0]-begin[0]);levels.append(r)
                        if hit('E3',r):break
                    z.close()
                    put(f,dict(s=s,k=k,i=i,a=a,levels=levels,opening=log[0]['start']))
                r=read(f)['levels'][-1]
                assert F(r['L'])<=hi(log[0]['upper'])and hi(r['U'])>=F(log[0]['value'])
                rows.append(dict(i=i,a=a,k=k,s=s,reached=1,lo=str(sum(F(p['lo'])for p in log)),hi=str(sum(hi(p['hi'])for p in log)),hand=hand(log[0]['start'][1]),bag=hand(log[0]['start'][2]),n=len(log),t=r['t'],upper=r['U'],epsilon=r['epsV'],ms=r['cumulative']/1e6,met=hit('E3',r),E3_move=r['action'],actual=show(log[0]['act']),optimal=show(log[0]['opt'])))
    return rows
if __name__=='__main__':
    data=mid();table('MID',data);print(len(data),now())
