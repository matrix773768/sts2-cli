"""Bind every segment before any continuation columns are available."""
from hostactive import *
def design(study):
    if study=='medium':
        cfg=get('questions.json')
        return cfg['keys'],cfg['modes']+['known','blank'],cfg['seeds'],cfg['select'],cfg['score']
    from lockactive import locked
    w=locked();assert study=='trial'
    return [k for r in get('plan.json')['roots']for k in r['keys']],w['modes'],w['seeds'],w['select'],w['score']
def publish(study):
    verify()
    keys,arms,z,nsel,nscore=design(study)
    seq=[];cols=set();tot=Counter()
    for i,k in enumerate(keys):
        src=f'{study}/{k}.gz';r=get(src);x=r['runs'];chosen={};rawpre={}
        menu=tokens(x['same']['s'])
        for m in arms:
            s=x[m]['s']
            assert tokens(s)==menu
            j=menu.index(menu[s['j']])
            assert menu[j][0]==x[m]['action']
            chosen[m]=j;rawpre[m]=menu.index(menu[pre(s)])
        samples=sorted(set(chosen.values()))
        if len(samples)==1:samples=[]
        # A forced prefix is keyed by the public decision prefix, path and continuation index.
        bindings={str(t):sha(raw([r['r']['prefix'],r['r']['at'],r['r']['idx']+1,menu[t]]))for t in samples}
        base=[y+(i<<26)for y in z]
        for j,n in enumerate((nsel,nscore)):
            for d in range(n):
                index=base[j]+(d<<12);assert index not in cols and index%4096==0
                cols.add(index)
        seq.append(dict(r=r['r'],key=k,bindings=bindings,ids=samples,pre=rawpre,post=chosen,menu=menu,starts=base,input=digest(OUT/src)))
        tot['changed']+=bool(samples);tot['paths']+=len(samples)
    assert keys==[r['key']for r in seq] and len(keys)==len(set(keys))
    info(study,len(seq),tot,save(study+'-bound.json',dict(at=now(),items=seq,n=[nsel,nscore],modes=arms,totals=tot,judge=HISTORY['bin/judge1/pin.json'])))
def tasklist(study,kind,total):
    data=get(study+'-bound.json')
    assert digest(ss.OUT/'bin/judge1/pin.json')==data['judge']
    chunks=[];weights={'1Boss':6,'1Elite':4,'2Boss':8,'2Elite':6,'2Normal':4,'1Weak':1,'1Normal':2,'2Weak':3}
    for t in data['items']:
        if not t['ids']:continue
        for batch,n in enumerate(data['n']):
            for off in range(0,n,4):
                if kind=='again'and off!=4*(int(sha(raw([t['key'],batch,64981]))[:8],16)%(n//4)):continue
                cnt=1 if kind=='again'else 4
                chunks.append((len(t['ids'])*weights[t['r']['cell']],t,batch,off,cnt))
    laneset=[[]for _ in range(total)];load=[0]*total
    for weight,*item in sorted(chunks,key=lambda x:-x[0]):
        worker=load.index(min(load));load[worker]+=weight;laneset[worker].append(item)
    return laneset
def loc(study,kind,key,batch,off):return f'{study}-{kind}/{key}-{batch}-{off:02}.gz'
def deals(study,kind,lane,total):
    pn.old.time=pn.Stems();cfg=get(study+'-bound.json')
    tasks=tasklist(study,kind,int(total))[int(lane)]
    if study=='trial':
        from lockactive import locked
        locked()
    with conf(),closing(Wide('judge1'))as reader:
        cache={}
        for ix,(t,batch,off,cnt) in enumerate(tasks):
            key=t['key'];r=t['r'];dest=loc(study,kind,key,batch,off)
            if (OUT/dest).exists():continue
            guard()
            assert t['input']==digest(OUT/f'{study}/{key}.gz')
            if key not in cache:cache[key]=message(r)
            st=t['starts'][batch]+(off<<12)
            order=t['ids'];flags={}
            if kind=='again':
                order=order[::-1];flags=dict(audit_salt=17787456,diff_ss=True)
            z=reader.wide(cache[key],step_d=r['idx'],cont_ss=order,serial_ss=st,n_ss=cnt,roll_ss=False,**flags)
            assert z.get('menu')==t['menu']and z['ids']==order and z['start']==st,(key,str(z)[:230])
            assert len(z['runs'])==cnt and all(len(c)==len(order)for c in z['runs'])
            if kind=='again':
                earlier=get(loc(study,'score',key,batch,off))['runs'][0]
                assert all(q[:7]==v[:7]and q[8][0][0]==t['menu'][i]for q,v,i in zip(z['runs'][0],earlier[::-1],order,strict=True))
            save(dest,orjson.dumps(z))
            if ix%3==0:info(study,kind,key,batch,off,ix,len(tasks))
if __name__=='__main__':
    task,*args=sys.argv[1:]
    if task=='bind':publish(*args)
    elif task=='lane':deals(*args)
    elif task in ('score','again'):lanes(3,'lane',args[0],task)
