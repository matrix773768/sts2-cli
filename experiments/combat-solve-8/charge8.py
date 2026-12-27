from auto8 import *
def test(tag,label):
    preflight();bind8();p=Probe('g3');cases=[];bad=[];dist=Counter()
    try:
        with worker8(tag)as u:
            for c in ['Havoc','Cascade','DistilledChaos']:
                for name in ['Breakthrough','Hemokinesis','Bloodletting','BloodWall','Offering']:
                    seen=set()
                    for sd in risk7.domain('diagnostic')[:400]:
                        q=risk7.case(sd,'MAWLER_NORMAL',[name]+([]if c=='DistilledChaos'else[c]))
                        q['control']['potions']=['DistilledChaos']if c=='DistilledChaos'else []
                        f,=p(**q);b=f['board']
                        i=action(f,c)if c!='DistilledChaos'else next(i for i,d in enumerate(f['detail'])if d.startswith('DrinkPotion'))
                        if i is None or name in [h['kind']for h in b['hand']]:continue
                        nf,=p(actions=[i]);paid=sum(max(0,p0-p1)for p0,p1 in nf['paid'])
                        if paid in seen:continue
                        seen.add(paid)
                        try:
                            g=Game8(f);s=g.init;v=compare8(g,s,u,f);a=next(k for k in v if v[k]==i)
                            _,_,_,den,opts=u.step(g,s,a)
                            law=Counter()
                            for n,y in opts:law[y[138]]+=n
                            assert len(law)==2 and 0 in law and paid in law
                            k=1 if c=='Havoc'else 3
                            size=sum(n for card,n in b['bag'])
                            assert law[0]*size==den*(size-k),(law,den,size,k)
                            y,bill,w,d=edge8(g,s,a,u,b['hp'],nf)
                            assert bill==paid and y is not None and y[138]==0
                            compare8(g,y,u,nf)
                            dist[c,bool(paid)]+=1
                            cases.append(dict(q=q,i=i,paid=paid,w=w,d=d,distribution=sorted(law.items()),outcome=sha(raw(nf))))
                        except Exception:
                            err=traceback.format_exc()[-1000:];print(c,name,paid,err[-126:])
                            bad.append(dict(q=q,i=i,nf=nf,error=err))
                            if u.p.poll()is not None:u.__init__(tag)
                        if len(seen)==2:break
    finally:p.close()
    print(len(cases),len(bad),dist)
    save('fixture/'+label+'.gz',dict(tag=tag,ok=cases,failed=bad))
if __name__=='__main__':test(*sys.argv[1:])
