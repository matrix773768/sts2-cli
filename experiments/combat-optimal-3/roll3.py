from play3 import *
def worker(j,total,tag):
    assert read(K/'lock.json')['fill_before_confirmation']['lists_and_namespaces']==hashfile(K/'design.json')
    path=K/f'hosts/{tag}-{j}';host.boot(path)
    lab=Lab()
    items=read(K/'design.json')['pairs']
    done=0;st=time.perf_counter()
    for idx,(s,i,k,h)in enumerate(items):
        if idx%total!=j:continue
        for ii,a in cases():
            if i!=ii:continue
            dest=file(s,i,a)
            if dest.exists():
                r=read(dest);assert r['master']==s and r['k']==k and r['i']==i and r['a']==a
                continue
            v=one(lab,s,k,i,a,idx+a)
            if not a:assert v['init']==h
            put(dest,v);done+=1
            if not done%100:print(j,done,now(),round(time.perf_counter()-st,1),flush=True)
    lab.close();print('done',j,done,now(),flush=True)
if __name__=='__main__':
    if len(sys.argv)==3:
        n=int(sys.argv[1]);ps=[subprocess.Popen([sys.executable,'-B',__file__,str(i),str(n),sys.argv[2]])for i in range(n)]
        assert not any([p.wait()for p in ps])
    else:worker(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3])
