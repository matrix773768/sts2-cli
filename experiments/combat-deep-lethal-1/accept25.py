"""Keyed FULL continuations. Open only after each planning roster has been frozen."""
from context25 import *
from roster25 import gather
def init(folder,slots):
    global base,contract,roots,plans
    base=folder;contract=read(base/'start.json')
    q=DL/contract['plan']
    assert fh(q/'frozen.gz')==contract['pinned']
    plans=read(q/'frozen.gz');p=read(q/'start.json')
    roots=read(DL/p['roster'])[:len(plans)]
    initialize(folder,slots,True)
def followup(pub,z):
    # Only inspect the current decision and the current observed menu.
    # If P would defer a deterministic victory, protect its best proven terminal alternative.
    if z.get('pending_root'):return None
    wins=[q for q in z['options']if q['end'].get('terminal')and q['end']['hp']>0]
    if not wins:return None
    choice=z.get('chance_override',z.get('chosen'))
    if choice is not None and z['options'][choice]['end'].get('terminal') and z['options'][choice]['end']['hp']>0:return None
    best=max(wins,key=lambda q:q['end']['hp'])
    return best['actions']
def response(v,start,turn):
    w=v['world'];obs={q['step']:q for q in w['night']}
    for z in w['search_log']:
        j=z['step'];assert j>=start
        p=obs[j]
        if p['board']['round']<turn+1:continue
        if p['board']['round']!=turn+1 or sum(e['hp']>0 for e in p['board']['enemies'])!=1:break
        win=followup(p,z)
        if win:return w['tape'][start:j]+win
        break
    return []
def suffix(b,s,i,h,plan):
    seed=int(sig(['DL1/full/v1',contract['domain'],s['row']['entry_key'],i,h])[:15],16)
    pub=s['pub'];tape=s['force'];play=plan['arms']
    by=defaultdict(list)
    for k,q in play.items():by[tuple(q)].append(k)
    receipts=[];actions={};answers={};rolled={}
    def run(seq):
        q=tuple(seq)
        if q in actions:return actions[q]
        a=nc.keyed(b,tape,list(seq),seed,pub,more=dict(nshare=True))
        j=len(receipts);actions[q]=j;receipts.append(dict(seq=list(seq),value=a))
        return j
    for seq,labels in sorted(by.items()):
        j=run(seq);a=receipts[j]['value'];k=j
        if a['verified'] and any(tag not in ('P','W')for tag in labels):
            add=response(a,len(tape)+len(seq),pub['board']['round'])
            if add:
                k=run(list(seq)+add)
                w=receipts[k]['value']
                assert w['verified'] and w['world']['settled'][0]['win']
        for tag in labels:
            rolled[tag]=j;answers[tag]=j if tag in ('P','W')else k
    return dict(index=i,condition=h,key=seed,initial=rolled,final=answers,receipts=receipts,plan=plan['h'],origin=sig(s))
def work(job):
    m,x,rows=job;source=xp.getdata(x);out=[]
    for i,r in rows:
        s=roots[i];assert s['row']==r and plans[i]['m']==m
        b=bound(r,source,x);files=[]
        for h in range(contract['conditions']):
            ensure(5e9);f=base/'raw'/str(i)/(str(h)+'.gz')
            if f.exists():
                v=read(f);assert v['plan']==plans[i]['h']and v['condition']==h and v['origin']==sig(s)
            else:emit(f,suffix(b,s,i,h,plans[i]),level=3)
            files.append(fh(f))
        out.append([i,files])
    return publish(base,job,out)
def run(tag,build,plan,count,n):
    p=DL/plan;q=read(p/'start.json')
    roots=read(DL/q['roster'])[:len(read(p/'frozen.gz'))]
    assert sig(roots)==q['root_hash']
    if not q['dev']:
        lock=read(DL/'lock.json')
        assert lock['conditions']==int(count)and lock['roots']==sig(roots)and lock['build']==build
        assert (p/'verified.json').exists()
    f=spec(tag,build,dict(domain='dev'if q['dev']else 'confirm',plan=plan,pinned=fh(p/'frozen.gz'),
        verifier=nc.KEXE,conditions=int(count),code=fh(Path(__file__))))
    launch(f,work,jobs_for([s['row']for s in roots]),int(n),init,reserve=5e9)
    print('stored',elapsed_store(f))
if __name__=='__main__':run(*sys.argv[1:])
