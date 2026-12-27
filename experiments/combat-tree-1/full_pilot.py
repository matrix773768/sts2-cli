from full import *
def scout():
    def worker(k):
        out=[]
        with service(FULL) as h:
            arms=['D1','U640','C640','R640','C160']
            for i,r in list(enumerate(pilot()))[k::6]:
                order=i%len(arms)
                for a in arms[order:]+arms[:order]:
                    t=cpu(h)
                    b=battle_full(h,r,a,number('scout-tree',r['key']))
                    b['cpu']=cpu(h)-t
                    save('scout/'+r['rank']+'-'+a+'.gz',b)
                    out.append(dict(rank=r['rank'],room=r['room'],a=a,**account(b,a)))
                print('scout',i,r['rank'],[(v['a'],round(v['cpu']),v['paid'],v['failed']) for v in out[-5:]],flush=True)
        return out
    with ThreadPoolExecutor(6) as run:
        out=sum(run.map(worker,range(6)),[])
    table('FULL_PILOT.csv',out)
    for a in ['D1','U640','C640','R640','C160']:
        v=[r for r in out if r['room']=='Normal' and r['a']==a]
        print(a,*[round(mean(q[k] for q in v),3) for k in ['ms','cpu','work','paid','d0return','failed']])
if __name__=='__main__':scout()
