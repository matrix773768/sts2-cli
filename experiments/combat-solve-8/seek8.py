"""Subset oracle and cold native replay of every offered item, including duplicate kinds."""
from auto8 import *
from math import comb
from itertools import combinations
def trials(tag,label,levels=None):
    preflight();bind8()
    p=Probe('g3');ok=[];fails=[];seen=Counter()
    try:
        with worker8(tag)as u:
            for lv in ['','+']:
                for n in [0,1,2,3,4,7,10]:
                    count0=0
                    for sd in risk7.domain('diagnostic')[:120]:
                        req=risk7.case(sd,'MAWLER_NORMAL',['SeekerStrike'+lv]+['PommelStrike']*max(0,n-7))
                        if levels:
                            req=risk7.case(sd,'MAWLER_NORMAL',['SeekerStrike'+lv,'DefendIronclad+','StrikeIronclad+']+['PommelStrike','PommelStrike+','Bash+'][:max(0,n-9)])
                        req['control']['remove']=[9,8,7,6,5,4,3,2,1][:max(0,(9 if levels else 7)-n)]
                        f,=p(**req)
                        i=action(f,'SeekerStrike')
                        if i is None:continue
                        b=f['board'];size=sum(k for _,k in b['bag'])
                        if size!=n:continue
                        g=Game8(f);s=g.init
                        try:
                            a=next(k for k,v in compare8(g,s,u,f).items()if v==i)
                            _,_,_,d,law=u.step(g,s,a)
                            if n>1:
                                physical=[g.slot(c)+1 for c,k in b['bag']for _ in range(k)]
                                ref=Counter(tuple(sorted(t))for t in combinations(physical,min(3,n)))
                                got={tuple(k for k in y[311:314]if k):w for w,y in law}
                                assert d==comb(n,min(3,n))and len(got)==len(law)and got==ref
                            else:assert d==len(law)==1
                            nf,=p(actions=[i]);y,_,w,d=edge8(g,s,a,u,b['hp'],nf)
                            assert y is not None
                            m=compare8(g,y,u,nf)
                            chosen=[]
                            if n>1:
                                opts=nf['board']['choice']['options']
                                assert len(opts)==min(3,n)
                                kinds=[opt[2]['kind'] for opt in opts]
                                forms=[(opt[2]['kind'],opt[2]['level'])for opt in opts]
                                if len(set(kinds))<len(set(forms)):
                                    seen['same-two-grades']+=1
                                    for c in kinds:assert [k for a,k in forms if a==c]==sorted(k for a,k in forms if a==c)
                                for j,opt in enumerate(opts):
                                    item=opt[2]
                                    z,=p(**req)
                                    assert z==f
                                    r,=p(actions=[i]);assert r==nf
                                    code=65+g.slot(item);assert code in m
                                    z,=p(actions=[j])
                                    after,_,_,_=edge8(g,y,code,u,r['board']['hp'],z)
                                    compare8(g,after,u,z)
                                    chosen.append([code,j,sha(raw(z))]);seen['clicked']+=1
                                    if j!=m[code]:seen['equivalent']+=1
                            seen[str(n)]+=1
                            ok.append(dict(req=req,opening=sha(raw(f)),i=i,n=n,lv=lv,w=w,d=d,rows=len(law),chosen=chosen))
                        except Exception:
                            fails.append(dict(req=req,n=n,err=traceback.format_exc()[-1400:]))
                            print(n,fails[-1]['err'].splitlines()[-1][:70]);break
                        count0+=1
                        if count0==4:break
    finally:p.close()
    save('fixture/'+label+'.gz',dict(ok=ok,failed=fails,seen=dict(seen)))
    print(len(ok),len(fails),seen)
if __name__=='__main__':trials(*sys.argv[1:])
