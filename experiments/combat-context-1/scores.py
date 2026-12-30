"""Scoring is not imported into the restricted prediction worker."""
from sendcx import *
def analyse(g,version):
    eligible(g)
    path=OUT/'receipts'/version
    c=read(path/'commit.json')
    assert c['orders']==digest(OUT/f'orders/{g}.gz')
    book=get(f'orders/{g}.gz')
    assert c['rows'].keys()==book.keys()
    dens=[];sparse=[];witness=[];times=[];motion=[]
    for key,plan in book.items():
        f=path/(key+'.gz')
        assert digest(f)==c['rows'][key]
        z=read(f);assert z['order']==sha(orjson.dumps(plan))
        times.append(z['elapsed'])
        x=source(g,key);a=x['data']['arms'];d=x['r']
        assert tasks(g,key,a)==plan
        assert z['input']==sha(orjson.dumps([packet(a[j],s,t)for j,u,h,k,s,t in plan]))
        meta=dict(key=key,donor=d['donor'],cell=d['cell'],closed=int(all(b['full']for b in a)))
        v={};methods=defaultdict(set)
        for desc,outputs in zip(plan,z['pred'],strict=True):
            j,u,h,k,s,t=desc
            methods[k].update(outputs)
            v[j,u,h,k]=(s,t,outputs)
        for j,b in enumerate(a):
            for i,(_,_,w,_,q) in enumerate(b['rows']):
                if q['end']:continue
                motion.append([q['fixed1']-q['base'],q['one']-q['fixed1'],q['deep']-q['one'],w])
        for k in KS:
            if k not in methods:continue
            for j,b in enumerate(a):
                s,t,outputs=v[j,0,0,k]
                if not t:continue
                enough=int(all(len(v[l,0,0,k][0])==k for l in (0,1)))
                bq=lambda i:b['rows'][i][-1]
                ws=[b['rows'][i][2] for i in t];w=sum(ws)
                acts=[bq(i)for i in s]
                change=[u['deep']-u['base']for u in acts]
                valid=int(len(s)>1 and max(change)-min(change)>1.e-7)
                av=int(any(max(q['bills'])-min(q['bills'])>1.e-7 for q in acts))
                for m,(pred,best)in outputs.items():
                    price=bias=bad=reg=wrong=flipped=close=use=action=0.
                    for i,dy,l,weight in zip(t,pred,best,ws,strict=True):
                        q=bq(i)
                        e=q['base']+dy-q['deep'];err=max(0.,q['bills'][l]-q['deep'])
                        price+=weight*abs(e);bias+=weight*e
                        bad+=weight*(abs(e)>10);reg+=weight*err
                        wrong+=weight*(err>1e-8)
                        flipped+=weight*(l!=q['first'])
                        if abs(q['base']-q['deep'])<=.5 and q['chosen']!=q['first']:
                            close+=weight;use+=weight*(err<=1e-8);action+=weight*err
                        if k==3 and m in ['V4D','V3','V4','V2','fit'] and enough:
                            witness.append([key,j,i,m,dy,q['base'],q['deep'],q['first'],l,q['chosen'],err,weight])
                    dens.append(dict(**meta,m=m,j=j,k=k,actual=len(s),both=enough,valid=valid,act_control=av,
                        mass=w,mae=price/w,bias=bias/w,big=bad/w,contribution=price,miss=wrong/w,regret=reg/w,
                        changed=flipped/w,small=close/w,smallok=use/w,smallreg=action/w))
            if k>8:continue
            for u in range(4):
                base=[];goal=[];phys=[];proxy=[];cash=[];counts=[];cost=[];times1=[]
                for j,b in enumerate(a):
                    s,t,out=v[j,u,1,k];counts.append(len(s))
                    subset=focus(b,u)
                    tab=decode(dict(rows=[b['rows'][i]for i in subset],full=False))
                    line={i:q for i,q in zip(subset,tab)}
                    cost.append(sum(r.get('times',[0])[0]for w,p,r in tab)*1e-6)
                    times1.append(sum(sum(line[i][2]['times'][1:])for i in s)*1e-6)
                    root=sum(w*(q['base']+q['via'])for w,p,q in tab)
                    for i in s:
                        w,p,q=line[i]
                        delta=q['deep']-q['base'];root+=p*delta+(w-p)*min(3.,max(-3.,delta))
                    base.append(root)
                    physical=sum(line[i][1]for i in t)
                    phys.append(physical);proxy.append(sum(line[i][0]-line[i][1]for i in t))
                    # Historical quadrature sensitivity; final real-menu tests use independent b7.
                    goal.append(sum(w*(q['deep']+q['via'])for l,h,w,xx,q in b['rows']))
                    estimates={}
                    for m in sorted(methods[k]|{'oracle'}):
                        if m=='oracle':r=[line[i][2]['deep']-line[i][2]['base']for i in t]
                        else:r=out[m][0]if t else []
                        p1=sum(line[i][1]*y for i,y in zip(t,r,strict=True))
                        g1=sum((line[i][0]-line[i][1])*y for i,y in zip(t,r,strict=True))
                        estimates[m]=(p1,g1)
                    cash.append(estimates)
                y=goal[0]-goal[1];b0=base[0]-base[1]
                for m in cash[0]:
                    p=cash[0][m][0]-cash[1][m][0];g1=cash[0][m][1]-cash[1][m][1]
                    for dest in (['p','g','all']if k==3 and '_'not in m else ['p']):
                        pred=b0+(p if dest!='g'else 0)+(g1 if dest!='p'else 0)
                        loss=costdiff(pred,y)
                        sparse.append([key,u,k,m,dest,y,b0,p,g1,pred,abs(pred-y),loss,int(loss>1e-8),
                            int((pred>1.e-8)!=(b0>1.e-8)),mean(counts),min(counts),mean(phys),mean(proxy),sum(cost),sum(times1)])
    keys0='key mask k m dest goal baseline point extra est abs regret miss changed actual small p g shallow deep'.split()
    save('results/'+version+'.gz',orjson.dumps(dict(g=g,commit=digest(path/'commit.json'),dense=dens,fields=keys0,sparse=sparse,
                                                       witness=witness,times=times,motion=motion)))
    info(len(book),len(dens),len(sparse),len(witness),mean(times))
    show(dens,keys0,sparse)
def show(dens,cols,sparse):
    a=defaultdict(list);t=defaultdict(list)
    for r in dens:
        if r['k']==3 and r['both']:a[r['m']].append(r)
    for row in sparse:
        if row[2]==3 and row[4]=='p':t[row[3]].append(dict(zip(cols,row)))
    for m in sorted(t):
        if '_'in m:continue
        rr=a[m];u=t[m]
        print(m,len(rr),*(round(mean(r[k]for r in rr),4)for k in ['mae','regret','miss']if rr),
           '|',*(round(mean(r[k]for r in u),5)for k in ['abs','regret','miss','changed']))
if __name__=='__main__':analyse(*sys.argv[1:])
