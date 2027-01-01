"""Independent Plan ticket streams. Store inputs before starting protected host."""
from source11 import *
def make(g,maxi):
    seq=[]
    for i,r,t in jobs(g):
        if i>=maxi:break
        seq.append((r,t['prefix'],[t['words'][a]for a in t['indices'][:2]],t['root']))
    return seq
def produce(name,seq,columns,offset,part,parts):
    ready=[(i,r,entry(r),s,w,k)for i,(r,s,w,k)in enumerate(seq) if i%parts==part and not (W/name/(k+'.gz')).exists()]
    start=guard();t=time.monotonic();total=0
    with closing(n.start())as host:
        for i,r,b,s,ws,k in ready:
            rows=[]
            for u in range(columns):
                key=1120000000000000+offset*1000000000000+i*1000003+u*193
                for a in list(range(len(ws)))[::1-2*(u%2)]:
                    pre=s+ws[a]
                    x=host.run(b,j.cfg('Plan'),dict(audit_force=pre,resalt_at=len(s),resalt_key=key))
                    v=x['world']
                    assert v['tape'][:len(pre)]==pre and (not v['search_log']or v['search_log'][0]['step']==len(pre))
                    rows.append(dict(a=a,u=u,key=key,hp=v['settled'][0]['hp'],tape=v['tape'],s=x['wall']))
                    total+=1
            store(W/name/(k+'.gz'),dict(id=r['id'],root=k,i=i,step=len(s),words=ws,rows=rows))
            if (i//parts)%8==0:print(name,part,i,total,round(time.monotonic()-t,2),flush=True)
        assert not host.identity()['denied']
    log(H/f'{name}{part}_{time.time_ns()}.json',dict(start=start,end=guard(False),tickets=total,seconds=time.monotonic()-t))
def fan(prog,args,n):
    guard();tag=str(time.time_ns());ps=[]
    with __import__('contextlib').ExitStack() as ctx:
        for a in range(n):
            dst=H/f'{prog[:-3]}{args[0]}_{tag}_{a}.log'
            out=ctx.enter_context(dst.open('xb'))
            ps.append(subprocess.Popen([sys.executable,'-B','-u',prog,*args,str(a),str(n)],stdout=out,stderr=-2,cwd=E))
        print(tag,[p.pid for p in ps],flush=True)
        codes=[p.wait()for p in ps];assert not any(codes),codes
if __name__=='__main__':
    if sys.argv[1]=='fan':fan(sys.argv[2],sys.argv[3:-1],int(sys.argv[-1]))
    else:
        g,maxi,cols,i,p=sys.argv[1:]
        produce('fresh'+g,make(g,int(maxi)),int(cols),['train','dev'].index(g),int(i),int(p))
