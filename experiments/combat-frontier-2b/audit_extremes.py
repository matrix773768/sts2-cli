"""Full paired public-action traces at the extremes of the registered 21 cells."""
from resume import *
from op4cache import op
def review():
    safe()
    rows_out=[]
    for case in ('best','worst'):
        actual=read(W/'review'/'assignment.json')[case]
        delta,a,s,d,t=actual
        tag=W/'op4'/f'Q-{a:02}.gz'
        assert read(tag.with_suffix('.ok'))['sha']==digest(tag)
        with gzip.open(tag)as f:
            records=orjson.loads(next(f))['events']
            kept=[r for r in records if r[0]==s and r[1]in ('T','D21')]
            ids={r[5]for r in kept}
            states={}
            for line in f:
                z=orjson.loads(line)
                if z[0]in ids:states[z[0]]=z
        lookup={k:[r for r in kept if r[1]==k]for k in ('T','D21')}
        assert set(states)==ids
        common=0
        for i,j in zip(*lookup.values()):
            assert i[5]==j[5]and j[6]==i[-1]
            if i[6]!=j[6]:break
            common+=1
        for m,plan in lookup.items():
            for i,(seed,method,num,turn,offset,j,w,c,dead,opts,proposal)in enumerate(plan):
                _,_,(g,h,b,e,z),_,val,hi,_,top,price=states[j]
                menu={k:(paid,F(v))for k,paid,v,r in price}
                assert val==hi and min(v for _,v in menu.values())==F(val)
                assert i==num and menu[w][0]==c
                word=op.word(w)
                cost,outs,n,l=op.boundary(a,tuple(g),tuple(h),tuple(b),e,z,word)
                assert l==len(word)and cost==c and (not outs or n==sum(row[-1]for row in outs))
                rows_out.append(dict(case=case,a=a,master=s,m=m,hp=d if m=='D21'else t,step=i,first=int(i==common),
                    shared=int(i<=common),turn=turn+1,state=j,left=g[1],right=g[2],hand=op.hand(tuple(h)),bag=op.hand(tuple(b)),
                    energy=e,guard=z,word=op.show(word),best=op.show(op.word(top)),paid=c,value=float(menu[w][1]),
                    future=float(menu[w][1]-c),regret=float(menu[w][1]-F(val)),support=len(outs),mass=n))
            print(case,m,common,sum(r[7]for r in plan),sum(r['regret']for r in rows_out if r['case']==case and r['m']==m))
    save(DOC/'LIVE-EXTREMES.csv',rows_out)
if __name__=='__main__':review()
