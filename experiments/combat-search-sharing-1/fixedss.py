"""Post-schedule comparisons and separate conditional continuation books."""
from gridss import *
def sample(group,limit=0,all_steps=False):
    v=[x for x in positions(group,all_turns=all_steps)if x['arm']=='H']
    return v[:int(limit)]if int(limit)else v
def basekey(r,c=0):
    serial=(r['i']*64+r['j'])*512+r['idx']
    assert r['j']<64 and r['idx']<512 and serial<1<<23 and 0<=c<8
    return ((0x40+c)<<56)^(serial<<32)
def seedvalue(r,c):
    # 37 low bits reserved for k * 0x124682f, k<4096. The key uses 23 bits.
    assert 0<=c<8
    serial=(basekey(r)>>32)&0xffffff
    return ((4+c)<<60)^(serial<<37)
def diag(tag,group,series,limit,fuel,flags,more,validate,lane,total):
    check()
    config=orjson.loads(more)if more.startswith('{')else {
       'SS1_LAYOUT':int(more[0]),'SS1_PICK':int(more[1]),
       'SS1_K':int(more[2]),'SS1_WIDTH':int(more[3:])}
    bad=Counter()
    with conf(int(flags),SS1_PANEL=1,**config),closing(Client(tag))as host:
        for i,r in enumerate(sample(group,limit)):
            if i%int(total)!=int(lane):continue
            k=f"fixed/{series}/{r['key']}.gz"
            if (OUT/k).exists():continue
            q=query(r)
            a=host.wide(q,once=True,step_d=r['idx'],fuel=int(fuel),inspect=bool(int(validate)))
            if 's'not in a:raise RuntimeError(str(a.get('gap','missing data'))[:300])
            s=a['s'];idx={v[0]:v for v in s['ss']}
            assert s['j']==idx[2][2]
            assert all(abs(v[2]/1000.-d)<1.e-7 for v,d in zip(s['menu'],idx[2][3],strict=True))
            if int(validate):
                b=host.wide(q,once=True,step_d=r['idx'],fuel=int(fuel),audit_salt=111)['s']
                assert all(b[x]==s[x]for x in ('menu','j','fuel','columns','nodes','risk'))
                assert all(u[:7]==v[:7] and u[8:]==v[8:]for u,v in zip(b['ss'],s['ss'],strict=True))
            bad['n']+=1
            for m,row in idx.items():
                if row[1]!=idx[2][1]:bad['before'+str(m)]+=1
                if row[2]!=idx[2][2]:bad['after'+str(m)]+=1
            save(k,orjson.dumps(dict(r=r,tag=tag,fuel=int(fuel),flags=int(flags),extra=config,
                 checked=bool(int(validate)),s=s,ns=a['ns'],first=a['entry']['first']['board'])))
            if bad['n'] in (1,10) or bad['n']%30==0:info(lane,r['key'],bad['n'],bad['before4'],bad['after4'])
    info(lane,{k:bad[k] for k in ('n','before1','before3','before4','after4','after8','after9')})
def prices(group,series,limit,n,c,lane,total):
    check()
    tmp=OUT/'books'/f'{time.time_ns()}-{os.getpid()}.jsonl'
    tmp.parent.mkdir(exist_ok=True)
    seed=tmp.with_suffix('.base')
    offset=0;count=0;ns=0
    assert 0<int(n)<=4096
    with setting(D2=6415,D2_K=4,D2_FUEL=100,D2_TRACE=0,D2_PRICE=n,D2_OUT=str(tmp),
                 D2_SEED_FILE=str(seed)),closing(Client('e2'))as host:
        for i,r in enumerate(sample(group,limit)):
            if i%int(total)!=int(lane):continue
            k=f"price/{series}/{r['key']}.gz"
            if (OUT/k).exists():continue
            t=seedvalue(r,int(c))
            seed.write_text(str(t),'ascii')
            a=host.wide(query(r),once=True,step_d=r['idx'],fuel=58000)
            with tmp.open('rb')as d:
                d.seek(offset);x=orjson.loads(d.readline());offset=d.tell();assert not d.read()
            s=a['s']
            finite,base,book=x['book']
            assert finite and base==t and len(book)==int(n)
            assert all(len(z)==len(s['menu'])for z in book)
            assert s['j']==x['post']
            save(k,orjson.dumps(dict(r=r,s=s,ns=a['ns'],trace=x,seed=t,count=int(n),domain=int(c))))
            ns+=a['ns'];count+=1
            if count in (1,5)or count%20==0:info(lane,count,r['key'],round(ns/count/1.e6,3))
    info('done',lane,count,round(ns/1.e9,2))
if __name__=='__main__':
    command,*args=sys.argv[1:]
    if command=='run':lanes(int(args[-1]),*args[:-1])
    elif command=='diag':diag(*args)
    elif command=='prices':prices(*args)
    else:raise ValueError(command)
