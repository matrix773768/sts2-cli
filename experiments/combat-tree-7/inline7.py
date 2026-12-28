"""Counterfactual early menu substitution. No authority to treat the final root as certified."""
from adapt7 import *
from attest7 import word
def inline(p,r,key,opt,b=58,m=0,s=None):
    cfg=old.cfg(m,b);cfg[-1]=opt<<16
    v=ask(p,r,'supp7',[*cfg,key,int(s!=None),*(s or [])])
    if s==None:assert old.check(v)and sum(x in DRINK for x in flat(v))==v['B'][0][-1]
    assert len(v['T'])==len(v['Z7']) and all(len(u)==23 and u[0]==j for j,u in enumerate(v['Z7']))
    return v
def smoke(tag):
    pins();records=[];ct=Counter()
    with serve(tag)as p,ref()as alt,old.serve('v1',MODELS)as base,old.serve('v35p')as tr:
        for lab,r,s,b,_ in diag():
            if lab not in ('392','392-1520+2','53','313','72','478','dev4-2-58-1'):continue
            rd=Reader(alt,r)
            z=old.play(base,r,0,0,b,flags=9,state=s)
            for options in [0,3,7,31,79]:
                v=inline(p,r,0,options+512 if options else 0,b,s=s)
                if options==0:assert v['H']==z['H'] and v['A']==z['A']
                for i,root,after,w,n,edges,*x in v.get('I7',[]):
                    path0=word(w,n);assert not (set(path0)&(DRINK|DROP))
                    fee,d,law=rd.segment(tuple(x),path0)
                    assert fee==0 and d==sum(law.values())and all(won(y)for y in law)
                    ct['checked']+=1;ct['root']+=root;ct['after']+=after
                assert len(v.get('I7',[]))==v['Z7'][0][6]
                records.append([lab,options,v])
                print(lab,options,v['Z7'][0][6:12],v['T'][0][1:4])
        r=group('pilot')[0]
        for x in (0,3,9,7,77):
            v=inline(p,r,limit_key(r,0),x);trace(tr,r,limit_key(r,0),v)
            if x==0:assert old.tape(v)==old.tape(get('scan/0-0.gz')['games']['58'])
    print(ct);save('check/inline'+tag+'.gz',dict(rows=records,counts=ct))
def plans():
    return dict(B=0,reference=8,first=3,late=7,miss=1+4+16+64,edge=1+16+64,
                both=1+4+8+16+64,active=1+8+16+64,free=1+16+64+256,large=1+4+16+32+64+128)
def sample(tag,name,n,b,workers):
    pins();n=int(n);b=int(b);workers=int(workers)
    a=group('pilot');at=elapsed();d=OUT/'inline'/name
    conf=plans();save(d/'plan.json',dict(n=n,b=b,arms=conf,engine=tag))
    def worker(w,items):
        with serve(tag)as p:
            inline(p,a[0],0,0,8)
            for ix in items:
                f=d/f'{ix}.gz'
                if f.is_file():continue
                i=ix%24;k=ix//24;r=a[i];key=limit_key(r,k)
                games={u:inline(p,r,key,conf[u],b)for u in rotate(list(conf),ix)}
                if k<8:assert old.tape(games['B'])==old.tape(get(f'scan/{i}-{k}.gz')['games'][str(b)])
                save(f,dict(i=i,k=k,key=key,games=games))
                if ix%48==0:print(name,ix,round(elapsed()-at),watch())
    schedule(range(n),workers,worker)
    data=[get(d/f'{i}.gz')for i in range(n)]
    results=[]
    for u,opts in conf.items():
        pairs=[(q['games']['B'],q['games'][u])for q in data]
        ts=[z for _,v in pairs for z in v['Z7']]
        diff=[a['B'][0][0]-x['B'][0][0]for a,x in pairs]
        row=dict(name=name,variant=u,b=b,opt=opts,n=n,paid=mean(v['B'][0][0]for _,v in pairs),net=mean(diff),up=sum(i>0 for i in diff),down=sum(i<0 for i in diff),
           changed=sum(flat(a)!=flat(v)for a,v in pairs),dose=sum(v['B'][0][3]-a['B'][0][3]for a,v in pairs),ms=mean(v['wall']/1e6 for _,v in pairs),
           cpu=mean(v['cpu']/1e6 for _,v in pairs),probes=sum(z[1]for z in ts),edges=sum(z[2]for z in ts),proof=sum(z[6]for z in ts),at_root=sum(z[7]for z in ts),
           novel=sum(z[8]for z in ts),denied=sum(z[9]for z in ts),replayed=sum(z[11]for z in ts),core_ms=sum(z[13]for z in ts)/n/1e6,
           cut=sum(z[12]for z in ts),menus=sum(z[15]for z in ts),expansions=sum(z[16]for z in ts))
        results.append(row);print(u,row['changed'],sum(diff),row['up'],row['down'],round(row['ms']),row['proof'],row['novel'])
    table(f'INLINE_{name}.csv',results)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
