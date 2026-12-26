from machine2 import *
import statistics
def metrics(rows):
    for v in rows[0]['runs']:
        print(v,end=' ')
        for j in range(4):
            xs=[r['runs'][v]for r in rows if r['cell']==j]
            if not xs:continue
            qs=[x['answer']for x in xs]
            print((sum(x['wall']for x in xs)//1000000,sum(q.get('nodes',0)for q in qs),sum('act'not in q for q in qs)),end=' ')
        print(flush=True)
def batch(name,n,tags,t=2,limit=1400000,cap=90000,start=0):
    p=Probe('g3');pool={k:Solver(k,'wl'if k=='w'else'cl'if k=='c'and (Z2/'build/cl/meta.json').exists()else None)for k in tags}
    rows=[];mismatches=[];begin=time.monotonic()
    try:
        for u in pool.values():
            f,=p(**req(domain('dev')[539],0,0));quote(u,f)
        for j,s in enumerate(domain('dev')[start:start+n]):
            i=ORDER[j%4]
            for cell in range(4):
                inp=req(s,i,cell);f,=p(**inp)
                row=dict(master=s,enc=i,cell=cell,input=public_digest(f,t,limit,cap),runs={});rows.append(row)
                for tag in (tags if (j+cell)%2==0 else tags[::-1]):
                    u=pool[tag];x=quote(u,f,t,limit,cap)
                    if tag not in ('w','prior')and 'act'in x['answer']:x['stats']=u.last()
                    row['runs'][tag]=x
                valid=set(signature(v['answer']) for v in row['runs'].values()if 'act'in v['answer'])
                if len(valid)>1:mismatches.append((j,i,cell))
            if (j+1)%16==0:print('progress',name,j+1,time.monotonic()-begin,now(),flush=True)
    finally:
        for u in pool.values():u.close()
        p.close()
    save(f'pilot/{name}.gz',dict(depth=t,limit=limit,cap=cap,rows=rows,seconds=time.monotonic()-begin,differences=mismatches))
    metrics(rows);assert not mismatches,mismatches[:10]
if __name__=='__main__':
    name,n,tags,*rest=sys.argv[1:]
    batch(name,int(n),tags.split(','),*map(int,rest))
