from delta import *
import host
def slim(w):
    logs=[]
    for x in w['search_log']:
        v={k:x[k]for k in ['step','turn','chosen','count','scores','por_decision','stats','actor','score_only','proposer','chance_override','legal']if k in x}
        v['options']=[a['actions']for a in x['options']]
        logs.append(v)
    return dict(log=logs,por=w['por'],steps=w['steps'],world=w['world'],status=w['status'],tape=w['tape'],end=[(v['win'],v['hp'])for v in w['settled']],raw_digest=sha(raw(w)))
def one(lab,s,k,i,a,idx):
    n=seed(s,i,a);f=lab.start(n);g=origin(i,a,f);assert rid(g)==k
    t={};initial=f['board']
    snap(a,f,0)
    for arm in (['P','W']if idx%2==0 else ['W','P']):
        w,perf=host.play(n,arm)
        assert w['world']==n and w['steps']==len(w['tape'])and w['audit_root_public']['board']==initial
        assert w['por']['cap']==(192 if arm=='P'else 2816)and not w['por']['counts'][0]
        assert all(x['stats']['steps']<=w['por']['cap']for x in w['search_log'])
        t[arm]=dict(**slim(w),time=perf)
    return dict(i=i,a=a,master=s,k=k,hand=hand(counts(initial['hand'])),init=sha(raw(f)),**t)
def file(s,i,a):return K/f'pairs/{i}/{s}-{a}.gz'
def worker(j,total,tag):
    assert read(K/'lock.json')['design']==hashfile(K/'design.json')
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
