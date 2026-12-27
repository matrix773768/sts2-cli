"""Freeze public development stops reached by an existing policy before proof queries."""
from roll8 import *
from story8 import point
def run(tag,label,arm,*sources):
    bind8();out=[];p=Life()
    try:
        with worker8(tag)as u:
            for source in sources:
                schedule=read(Z/f'paired/{source}/0.gz')['schedule']
                v,pool,data=inputs(schedule)
                for j,r in enumerate(pool):
                    if j==0:continue
                    x=data[r['entry']];row=read(Z/f'paired/{source}/{j}.gz')
                    assert row['key']==key(r)
                    f=open_live(p,x['request']);g=Game8(f);s=g.init
                    ref=row['results'][arm];i=0
                    for qn,q in enumerate(ref['quotes']):
                        out.append(dict(source=source,j=j,rank=r['rank'],room=r['room'],q=qn,id=key(r),state=list(map(str,s)),
                            constraint='finite'if s[124]else'open',old=v['rows'][j]['old'],code=g.code,hand=point(f),path=q['path'],
                            health=sum(s[k+3]for k in (0,1,2,57,233)),accessed=sha(raw(f))))
                        for a in q['path']:
                            menu=compare8(g,s,u,f);assert menu[a]==ref['tape'][i]
                            nf,=p(actions=[menu[a]])
                            s,cost,w,d=advance(g,s,a,u,f['board']['hp'],nf,[0]*3)
                            assert [w,d]==ref['law'][i] and cost==ref['bills'][i]
                            f=nf;i+=1
                    assert s is None and i==len(ref['tape'])
                print(source,len(out),timestamp(),flush=True)
    finally:p.close()
    save('stops/'+label+'.gz',dict(tag=tag,policy=arm,stops=out))
    print(Counter((v['room'],v['constraint'])for v in out))
if __name__=='__main__':run(*sys.argv[1:])
