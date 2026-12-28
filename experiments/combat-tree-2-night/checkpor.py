"""Plan generation on the *same* public successor states from TREE-1 D1.
No transfer columns enter calibration. Price differences are not outcomes."""
from baseline import *
from statistics import mean,median
FIELDS_POR='alg trials quotes sum term gen price net calls dfs edge count atoms combos legal trial fallback instant illegal forced alt'.split()
def harvest(ids,n=64):
    rows=oldrows()
    with service(Z/'shareTree')as h:
        for key in ids:
            name=f'porframes/{key}.gz'
            if (OUT/name).exists():continue
            r=rows[key]
            f=branch(h,r,'D1',flags=12)
            assert not f['D'][0][28]
            pick={}
            for i,*s in f['P']:
                if not i:continue
                assert f['N'][i][0]==i
                pick.setdefault(tuple(s),i)
            v=sorted(pick,key=lambda s:number('TREE2-INNER',key,f['N'][pick[s]][3]))[:n]
            assert v
            pos={pick[s]:i for i,s in enumerate(v)}
            ref=defaultdict(list)
            for i,j,*cell in f['F']:
                if i in pos:ref[pos[i]].append(cell)
            save(name,dict(rank=key,key=r['key'],basis=pin(Z/'shareTree/full.exe'),unique=len(pick),states=v,
                    menus=[ref[j]for j in range(len(v))]))
            print(key,len(pick),len(v),flush=True)
def handle(h,r,states,i,count=1,audit=False):
    v=send(h,'por',r,i,count,int(audit),len(states),*(x for s in states for x in s))
    z=dict(zip(FIELDS_POR,v['J'][0],strict=True))
    assert z['trials']==len(states)*count
    return z,v.get('F')
def run(label,tag,ids,repeat=4):
    rows=oldrows()
    with service(label)as h:
        algs=[0,1,2,3,5,10,11]
        for m,key in enumerate(ids):
            file=OUT/tag/(key+'.gz')
            if file.exists():continue
            f=get('porframes/'+key+'.gz')
            r=rows[key];states=f['states'];out={}
            for alg in algs[m%len(algs):]+algs[:m%len(algs)]:
                code,all_=handle(h,r,states,alg,1,True)
                groups=[[] for s in states]
                for j,i,k,*v in all_:
                    assert i==len(groups[j])
                    groups[j].append([k,*v])
                for ix,group in enumerate(groups):
                    assert group and group[0][0]==min(range(len(group)),key=lambda j:group[j][7])
                    if alg==10:
                        assert [a[1:7]for a in group]==[b[:6]for b in f['menus'][ix]]
                        assert [a[7]*10**6 for a in group]==[b[6]for b in f['menus'][ix]]
                times=[handle(h,r,states,alg,repeat)[0] for _ in range(3)]
                for timing in times:assert timing['sum']==code['sum']*repeat
                out[alg]=dict(bench=times,menus=groups,stats=code)
            save(file,dict(label=label,models=out,source=pin(OUT/f'porframes/{key}.gz')))
            print(key,'ok',flush=True)
def profile(tag,ids,title):
    data=[]
    for key in ids:
        z=get(tag+'/'+key+'.gz')['models']; ref=z['10']['menus']
        for a,v in z.items():
            k=v['stats'];u=k['trials'];same=0;recall=0;diff=[];loss=[];lethal=0;miss=0
            for b,c in zip(ref,v['menus'],strict=True):
                w=b[b[0][0]];q=c[c[0][0]]
                same+=int(w[1:3]==q[1:3])
                recall+=int(any(w[3:7]==p[3:7]and w[8:10]==p[8:10]for p in c))
                diff.append(q[7]-w[7]);loss.append(max(0,q[7]-w[7]))
                if w[6] and not w[3]:
                    lethal+=1
                    miss+=int(not q[6]or q[3]>0)
            r=dict(key=key,model=a,n=u,candidates=k['quotes'],fallback=k['fallback'],exact=k['instant'],illegal=k['illegal'],
              raw=k['edge']+k['trial'],subset=k['combos'],match=same,recall=recall,kill=lethal,miss=miss,
              gap=sum(diff)/1000,positive=sum(loss)/1000,maxLoss=max(loss)/1000)
            for k in ['gen','price','net']:
                r[k]=median(t[k]for t in v['bench'])/v['bench'][0]['trials']*u
            data.append(r)
    out=[]
    for alg in sorted({r['model']for r in data},key=int):
        batch=[r for r in data if r['model']==alg]
        add=lambda k:sum(v[k]for v in batch)
        n=add('n')
        rec=dict(model=alg,n=n,**{k:add(k)/n for k in ['candidates','raw','subset','match','recall','gap','positive']},
                **{k:add(k) for k in ['fallback','exact','illegal','kill','miss']},
                **{k+'_us':add(k)/n/1000 for k in ['gen','price','net']},maxLoss=max(v['maxLoss']for v in batch))
        out.append(rec)
        print(alg,*[round(rec[k],3)for k in 'candidates raw recall gen_us price_us gap positive maxLoss miss'.split()])
    table(title+'-DETAIL.csv',data);table(title+'.csv',out)
if __name__=='__main__':
    task,*args=sys.argv[1:]
    if task=='harvest':harvest(args or CASES)
    if task=='run':run(args[0],args[1],args[2:]or CASES)
    if task=='profile':profile(args[0],args[2:]or CASES,args[1])
