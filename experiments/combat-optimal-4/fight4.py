from plan4 import *
def dst(s,i,a,tag='paired'):return K/tag/f'{cell(i,a)}-{s}.gz'
def run_one(lab,s,i,k,h,a,arm):
    n=seed(s,i,a)
    f=lab.start(n);g=origin(i,a,f)
    assert rid(g)==k and (a!=0 or sha(raw(f))==h)
    w,z=host.play(n,arm)
    assert w['audit_root_public']['board']==f['board'] and w['world']==n
    assert not w['por']['counts'][0]and w['por']['cap']==(192 if arm=='P'else 2816)
    assert all(r['stats']['steps']<=w['por']['cap']for r in w['search_log'])
    x=slim(w);v=lab(seed=n,init=True,actions=x['tape']);c=Counter();gg,l,H=replay(n,v,c)
    assert v[0]==f and gg==g and x['steps']==len(v)-1 and x['end']==[(bool(c['win']),v[-1]['settled'])]
    assert c['death']+c['win']==1 and l==(70-x['end'][0][1] if c['win']else 64)
    return dict(arm=arm,n=n,master=s,i=i,a=a,k=k,init=sha(raw(f)),digest=sha(raw(v)),history=sha(raw(H)),loss=l,win=c['win'],c=c,w=x,time=z)
def checklock():
    l=read(K/'lock.json')['confirmation_lock']
    assert l['sample_lists']['sha']==hashfile(K/'design.json')
    assert l['code_and_weights']['native']==hashfile(native())
    assert l['code_and_weights']['cfg']==[host.bb.config('P'),host.bb.config('RC')]
def batch(idx,n,cold=False):
    host.boot(K/f'hosts/{idx}-{time.time_ns()}');checklock();lab=Lab()
    for j,(s,i,k,h) in enumerate(read(K/'design.json')['paired']):
        if j%n!=idx:continue
        for a in g2:
            f=dst(s,i,a,'cold' if cold else 'paired')
            if f.is_file():continue
            if cold and not dst(s,i,a).is_file():raise ValueError('first pass missing')
            rows=[run_one(lab,s,i,k,h,a,arm)for arm in ('PW'if (a+j+int(cold))%2 else 'WP')]
            if cold:
                previous=read(dst(s,i,a))
                for x in rows:
                    b=previous[x['arm']]
                    for field in ['digest','init','history','loss','win','c','k','master','a','n']:assert raw(x[field])==raw(b[field])
                    for field in ['steps','tape','end','world','status']:assert raw(x['w'][field])==raw(b['w'][field])
                    for o,p in zip(x['w']['log'],b['w']['log'],strict=True):
                        for field in ['chosen','scores','options','step','actor','score_only']:assert o.get(field)==p.get(field)
                put(f,{x['arm']:[x['digest'],x['history'],x['loss'],x['w']['raw_digest']]for x in rows})
            else:put(f,{x['arm']:x for x in rows})
        if j%20<n:print(idx,j,i,cold,now(),flush=True)
    lab.close();print('done',idx,cold,now(),flush=True)
if __name__=='__main__':
    if len(sys.argv)==2:
        n=int(sys.argv[1])
        for mode in ['collect','audit']:
            jobs=[subprocess.Popen([sys.executable,'-B',__file__,str(j),str(n),mode])for j in range(n)]
            assert not any([p.wait()for p in jobs])
    else:batch(int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]=='audit')
