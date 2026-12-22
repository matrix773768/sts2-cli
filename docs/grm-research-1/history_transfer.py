"""Apply induced string composition to published pre-challenge GRM-5 language."""
from history_run import *
from factor import best_table,infer
def category(q):
    return (q[0],q[1],int(q[2]>=0),q[6],q[7])
def fill_corner(table,query,fallback):
    if query in table:return table[query],0
    votes=Counter()
    for j in range(len(query)):
        for alt,v in table.items():
            if sum(a!=b for a,b in zip(alt,query))!=1 or alt[j]==query[j]:continue
            for r,b in table.items():
                if r[j]!=query[j]:continue
                key=r[:j]+(alt[j],)+r[j+1:]
                if key not in table:continue
                a=table[key]
                # Learn the effect of varying only this coordinate, retaining common context.
                p=0
                while p<min(len(a),len(b))and a[p]==b[p]:p+=1
                s=0
                while s<min(len(a),len(b))-p and a[-1-s]==b[-1-s]:s+=1
                u=a[p:len(a)-s];new=b[p:len(b)-s]
                if not u:continue
                locations=[i for i in range(len(v)) if v[i:i+len(u)]==u]
                if len(locations)==1:
                    i=locations[0]
                    votes[v[:i]+new+v[i+len(u):]]+=1
    return (min(votes,key=lambda c:(-votes[c],len(c),c)),sum(votes.values()))if votes else(fallback,0)
def evaluate(p,rows,mapping):
    out=[]
    for i in range(0,len(rows),256):
        rr=rows[i:i+256]
        progs=[mapping[category(q)]for q,w,y in rr]
        b=p.Batch(rr);m=p.VM(b.q,b.n,b.hidden,64,True)
        for t in range(max(map(len,progs))):
            a=np.array([z[t]if t<len(z)else p.END for z in progs])
            m.step(a,np.zeros(len(rr)),np.ones(len(rr)))
        m.finish()
        out.append(np.column_stack((m.ans,m.fail,m.cost[:,0],b.y,p.matches(b.y,m.ans,m.fail))))
    return np.concatenate(out)
def go():
    pin=pins();p=engine()
    import mentor
    from functools import partial
    fold={};meta={};records={};cases=[]
    for l in range(6):
        for kind in ('train','dev'):
            file='curriculum/'+kind+str(l)+'.gz'
            assert fh(P/file)==js(S/'MANIFEST.json')['external'][file][1]
            meta[file]=fh(P/file)
            rows=unpack(P/file)
            if kind=='dev':
                records[l]=rows[:512];continue
            # One full program per new public category. No gold program for a test query.
            for idx,(q,w,y)in enumerate(rows):
                label=category(q)
                if label in fold:continue
                code=mentor.program(q,idx%2)
                for j in range(2,len(code)):
                    if code[j] in (p.OP['*'],p.OP['+']) and max(code[j-1],code[j-2])<10:
                        code[j-2:j]=sorted(code[j-2:j])
                fold[label]=tuple(code)
        if l<2:continue
        cost,tree=best_table(fold)
        assert all(infer(tree,k)==v for k,v in fold.items())
        old=panels()[0];seen=sum((records[j]for j in range(l+1)),[])
        unknown=(old+seen)
        whole=sorted({category(q)for q,w,y in unknown})
        absent=set(k for k in whole if k not in fold)
        assert len(absent)==18 and all(k in fold for k in map(lambda v:category(v[0]),seen))
        plain={k:fold[min(fold,key=lambda z:(sum(a!=b for a,b in zip(z,k)),z))] for k in whole}
        global0={k:infer(tree,k)for k in whole}
        local={k:fill_corner(fold,k,global0[k])[0]for k in whole}
        orig=evaluate(p,seen,fold)
        assert orig[:,-1].all()
        for tag,mapping in [('table',plain),('factor',global0),('corner',local)]:
            v=evaluate(p,old,mapping)
            hits=v[:,-1].reshape(-1,5,2)
            cases.append(dict(level=l,mode=tag,demonstrations=len(fold),labels=sum(map(len,fold.values())),known=len(seen),known_hits=int(orig[:,-1].sum()),unseen_pairs=len(hits)*4,both=int(hits[:,1:].all(-1).sum()),single=int(hits[:,1:].sum()),failed=int((v[:,1]!=0).sum()),mean_queries=float(v[:,2].mean()),price=cost))
            for flag in [0,1]:
                sub=hits[np.array([q[6] for q,w,y in old[::10]])==flag,1:]
                cases[-1]['pairs_order%d'%flag]=len(sub)*4
                cases[-1]['both_order%d'%flag]=int(sub.all(-1).sum())
            print(l,tag,len(fold),len(seen),round(cases[-1]['both']/10.24,2))
            put(H/('cross-%d-%s.gz'%(l,tag)),dict(predictions=v.tolist(),mapping=sorted(mapping.items()),tree=tree,labels=sorted(fold.items())))
    table('history-transfer',cases)
    put('history-transfer.json',dict(pin=pin,files=meta))
if __name__=='__main__':
    with job('history-transfer'):go()
