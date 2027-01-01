"""Independent physical-ticket permutation, cold-cache order and tamper tests."""
from lab8 import *
def physical():
    import join8 as j,truth7 as tr
    from swap_f6 import paired
    from contextlib import ExitStack
    cases=[]
    for c in CELLS:
        src=[get(W/'testJoin/Joint'/(r['id']+'.gz'))for r,b in j.ordered_lab()if r['cell']==c]
        pool=[(x,l)for x in src for l in x['result']['world']['search_log']if 'join8'in l['f6'].get('result7',{})]
        a=next((q for q in pool if q[1]['step']==0),pool[0])
        b=next((q for q in pool if q[1]['turn']>=3),pool[-1])
        for x,l in [a,b]:
            step=l['step'];cases.append((x['case']['id'],x['b'],x['result']['world']['tape'][:step]))
    config=j.cfg('Joint');results=[]
    j.h.setup()
    with ExitStack()as ctx:
        probe=ctx.enter_context(closing(j.h.port.Paired()))
        e=j.attach(ctx)
        for n,(name,b,prefix)in enumerate(cases):
            j.SERVICE.memo.clear()
            base=None;signs=[];ends=[]
            for i in (0,1,2):
                key=740800000000000+n*1000000+i*9343
                x=e.run(b,config,dict(audit_force=prefix,resalt_at=len(prefix),resalt_key=key))
                w=x['world'];l=w['search_log'][0];assert l['step']==len(prefix)
                sig=j.h.sig(tr.stable(l))
                if base is None:base=sig
                assert sig==base
                tape=w['tape'];f=paired(probe,b,tape,len(prefix),key)
                assert f[-1]['settled']==w['settled'][0]['hp']
                signs.append(sig);ends.append(j.h.sig([x.get('board')for x in f[len(prefix)+1:]]))
                log(W/'hidden'/f'{n}-{i}.gz',dict(key=key,tape=tape,first=l,root=f[len(prefix)],end=f[-1]))
            results.append(dict(case=name,step=len(prefix),equal=len(set(signs))==1,differentObserved=len(set(ends))))
            print(n,results[-1],flush=True)
        assert not e.identity()['denied']
        log(H/'hidden.json',dict(when=guard(),identity=e.identity()))
    table('PERMUTE',results)
def mathcheck():
    import wire8 as w,independent8 as ext
    from price8 import exact,op,request,launch
    exe=W/'bin/proto.exe'
    # Genuine four-entry exact batch: reverse processing changes the memo population.
    pair=[(39,47),(39,48),(39,49),(40,47)]
    a=3;d=op.deck(a);b=sum(v<<(6*k)for k,v in enumerate(d))
    data=w.line(w.DUAL,w.sea(24),pair[0],b-64**3,b,mode='loop',vanish=63<<18,
        extra=[x for p in pair[1:]for x in p],reverse=True)
    data,m,t=launch(exe,data.encode())
    with gzip.open(W/'long/D21/3-0-4.gz')as f:orig=f.read()
    def mapping(d):return sorted(x for x in d.splitlines()if x.startswith(b'P '))
    assert mapping(data)==mapping(orig)
    stream=io.BytesIO(data)
    for p in pair[::-1]:exact(a,p,stream)
    rejected=0
    for i in [2,17,18,20]:
        s=bytearray(orig);j=s.index(10);cols=s[:j].split()
        cols[i]=b'99999999'
        try:exact(3,pair[0],io.BytesIO(b' '.join(cols)+s[j:]))
        except (AssertionError,KeyError,IndexError,ValueError):rejected+=1
    assert rejected==4
    # Both cache policies, on the same visible deck; includes living second target, active draw.
    qs=[]
    for cache in (True,False):
        for life in (9,16,25):
            a=w.pack([0,0,0,1,1,1,6]);hand=w.pack([6,1,1,1,0])
            qs.append(w.line(w.DUAL,w.sea(3),(life,12),a,a-hand,cache=cache,mode='act',extra=[hand,3,0,0,0]))
    raw=subprocess.check_output([exe],input=''.join(qs).encode()).decode().splitlines()[::2]
    assert [x.split()[:-1]for x in raw[:3]]==[x.split()[:-1]for x in raw[3:]]
    log(D/'ORDER.json',dict(rejected=rejected,reverse=len(mapping(orig)),seconds=t,peak=m,cache=raw))
if __name__=='__main__':physical()if sys.argv[1]=='physical'else mathcheck()
