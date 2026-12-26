"""Second reader. Rebind physical tapes to public menus. No use of walk/course."""
from real1 import *
def verify_native(lab,inp,rec,new,m):
    b,e=rec['start'],rec['end']
    assert len(b)==len(e)==5 and all(x<=y for x,y in zip(b,e))
    assert e[0]-b[0]==rec['wall'] and sum(e[1:4])-sum(b[1:4])==rec['cpu']
    r=rec['row'];tape=r['tape'];seq=lab(**inp,actions=tape)
    assert [f['index']for f in seq[1:]]==tape and len(tape)<=180
    initial=check.history(seq[0],inp)
    g=(Game if new else math5.Game)(initial);s=g.init
    hp=initial['board']['hp'];g.maxhp=initial['board']['max_hp']
    assert g.code==r['key']
    loss=0;calls=0;stops=Counter();visits=0;segments=0
    for x,f,nf in zip(r['states'],seq[:-1],seq[1:],strict=True):
        assert sha(raw(f))==x['public'] and tuple(map(int,x['state']))==s
        menu=check.compare(g,s,m,f)
        a=x['action'];assert sorted(menu)==x['menu'] and menu[a]==nf['index']==x['idx'] and g.label(a)==x['label']
        q=x['quote']
        if q:
            assert q[-1]['answer']['act']==a
            for j,t in enumerate(q):
                if new:assert (t['t'],t['limit'])==[(2,120000),(1,300000),(1,1800000)][j]
                v=t['answer']
                if j+1<len(q):
                    assert 'act'not in v
                    stops[v['stop']]+=1
                else:
                    assert v['lo']==v['up']
                    visits+=v['nodes']
            calls+=len(q)
        else:assert len(menu)==1
        y,paid,w,d=check.audit_edge(g,s,a,m,hp,nf)
        assert nf['paid']==x['paid'] and (w,d,paid)==(x['weight'],x['den'],x['price']) and 0<w<=d
        assert paid==sum(max(0,j-k)for j,k in nf['paid'])
        segments+=int(d>1)
        loss+=paid;hp=nf['board']['hp'] if 'board'in nf else nf['settled'];s=y
    assert s is None and 'board'not in seq[-1]and hp==r['settled'] and int(hp==0)==r['dead']
    assert r['terminal']==sha(raw(seq[-1]))and loss==r['loss']
    return dict(tape=sha(raw(tape)),steps=len(tape),loss=loss,dead=int(not hp),segments=segments,calls=calls,stops=stops,
        visits_completed=visits,cpu=rec['cpu'],wall=rec['wall'],board=sha(raw(initial['board'])),physical=sha(raw(seq)))
def pref(part):
    root=M/'dev0'/f'{part}-main-P';d=read(root/'done.json');by={}
    for j,h in enumerate(d['shards']):
        p=root/f'{j}.gz';assert hashfile(p)==h
        for z in read(p):
            k=z['entry'];assert k not in by;by[k]=z
    return by
def verify_p(p,inp,z):
    assert z['end'][1]-z['start'][1]-z['env']==z['cpu'] and z['end'][0]-z['start'][0]==z['wall']
    assert z['full']['verified']and z['full']['verification']=='FULL'
    world=z['full']['world']
    assert world['por']['cap']==192 and all(q['stats']['steps']<=192 for q in world['search_log'])
    seq=p(**inp,actions=world['tape'])
    assert z['trace']==sha(raw(seq))and z['init']==sha(raw(seq[0]))and z['board']==sha(raw(seq[0]['board']))
    assert seq[0]['board']==world['audit_root_public']['board']and 'board'not in seq[-1]
    assert [f['index']for f in seq[1:]]==world['tape']
    assert (seq[-1]['settled']==0)==bool(z['dead'])
    assert z['loss']==sum(max(0,i-j) for v in seq[1:]for i,j in v['paid'])
    return {k:z[k]for k in ('trace','loss','dead','cpu','wall','board')}
def cert(part):
    t=time.monotonic();lock=frozen();assert pinned(lock)
    rows=results('dev0',part,'main');ps=pref(part)
    ix={x['meta']['entry']:x for x in rows}
    assert set(ps)=={k for k,x in ix.items()if any(x['meta'][v]['admit']for v in ('old','new'))}
    pts=inputs(part,[ix[k]['meta']['rank']for k in ps])
    _,_,guard=authorized(part)
    p=Bound(guard);machines={'old':math5.Machine('m40b'),'new':Wide('w4')}
    out=[];counts=Counter()
    try:
        for meta in cases('dev0',part,'main'):
            k=meta['entry'];x=ix[k];assert meta==x['meta']
            assert not set(x['ok'])&set(x['fail'])
            assert set(x['ok'])|set(x['fail'])=={v for v in machines if meta[v]['admit']}
            result=dict(entry=k,ok={},fail=sorted(x['fail']));out.append(result)
            if k not in ps:continue
            z=pts[meta['rank']];assert z['r']['entry_key']==k and z['r']['world_key']==ps[k]['world_key']==meta['world_key']
            p.bind(z);inp=z['request']
            result['P']=verify_p(p,inp,ps[k]);counts['P']+=1
            assert result['P']['board']==sha(raw(z['f']['board']))
            for v,m in machines.items():
                assert screen(z['f'],v=='new')==meta[v]
                if v in x['ok']:
                    q=verify_native(p,inp,x['ok'][v],v=='new',m)
                    assert q['board']==result['P']['board']
                    result['ok'][v]=q;counts[v]+=1
    finally:
        for x in [p,*machines.values()]:x.close()
    print('cold',part,len(out),counts,time.monotonic()-t,flush=True)
    put1(f'read/{part}.gz',dict(rows=out,counts=counts,lock=hashfile(M/'freeze.json')))
def unseen():
    lab=Probe('g3');m=Wide('w4');out=[]
    try:
        for x in read(M/'qa/after.gz')['rows']:
            if 'actual'in x:out.append(verify_native(lab,x['inp'],x['actual'],True,m))
    finally:
        m.close();lab.close()
    print('unseen',len(out),flush=True);put1('read/after.gz',out)
if __name__=='__main__':
    for part in sys.argv[1:]:
        if part=='unseen':unseen()
        else:cert(part)
