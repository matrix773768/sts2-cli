"""Exploratory reprice of already executed endpoints, no new nomination.
Restore all first-hand combinations, also allow a more detailed second hand.
Clocks are diagnostic and capped separately from the online calls."""
from supply9 import *
from lock_f9 import MAIN
def lock():
    verify('FINAL')
    sel=[int(x['n'])for x in rows(D/'DELTA.csv')if x['arm']=='D1E1'and x['ref']=='D0E0'and int(x['move'])]
    assert len(sel)==16
    pin('UNPACK',dict(roots=sel,purpose='After looking at fixed-menu outcomes. Reprice the two already confirmed choices, same four worlds, no reselection. Do not interpret as new acceptance.',
        layers='restore full first only, then allow 12 typed events second, 350k per. Compare with the F8 public stress as well as the new cycle. Preserve failed calls.'),
        [D/'FINAL.json',D/'DELTA.csv',E/'swapcheck9.py',W/'picks.json'])
def cost(pipe,source,info):
    raw,conf=source.split('|');q=raw.split()
    assert q[13]=='2'and q[16]=='40000'
    q[13]='0';q[16]='350000'
    f=conf.split()
    f[0]='0'
    if info=='more':f[1]='112'
    return pipe.ask(' '.join(q)+'|'+' '.join(f)+'\n')
def run():
    plan=verify('UNPACK')
    invoices=[]
    with closing(Client())as pipe:
        for n in plan['roots']:
            target=W/f'fine/{n}.gz'
            if target.exists():invoices.extend(get(target));continue
            m=get(W/f'paired/{n}.gz')['plan'];o=m['o'];r=get(W/f'fixed/{n}.gz')
            d=get(U/'measure/Plan'/(o['id']+'.gz'))
            cap=d['capture'][str(o['step'])]
            logs=[]
            for side in ('D0E0','D1E1'):
                a=m['best'][side]
                for k in ['D1E0','D1E1']:
                    for col,b in enumerate(cap):
                        x=b[a]
                        if x['hp']is not None:
                            for code in ('first','more'):logs.append(dict(n=n,k=k,pick=side,col=col,mode=code,base=x['hp'],value=x['hp'],steps=0,states=0))
                            continue
                        pipe.memo.clear()
                        z=estimate(pipe,x,MAIN,'both'if k=='D1E1'else'off')
                        assert z['wire']==r[k]['worlds'][col][a]['wire']
                        source=next(iter(pipe.memo))
                        for code in ('first','more'):
                            u=cost(pipe,source,code)
                            logs.append(dict(n=n,k=k,pick=side,col=col,mode=code,base=z['score'],value=x['bound']['hp']-u[0] if u[0]!=None else None,
                                    steps=z['states'],states=u[1]))
                        guard()
            log(target,logs);invoices.extend(logs)
            print(n,len(logs),sum(r['value']==None for r in logs),flush=True)
            pipe.memo.clear();tick('fine')
    table('FINE',invoices)
    actual={int(t['n']):float(t['avg'])for t in rows(D/'DELTA.csv')if t['arm']=='D1E1'and t['ref']=='D0E0'}
    out=[]
    for n in plan['roots']:
        row=dict(n=n,actual=actual[n])
        for k in ['D1E0','D1E1']:
            for mode in ('first','more'):
                x=[r for r in invoices if (r['n'],r['k'],r['mode'])==(n,k,mode)]
                delta=lambda key:st.fmean(r[key]for r in x if r['pick']=='D1E1')-st.fmean(r[key]for r in x if r['pick']=='D0E0')
                row[k]=delta('base')
                row[k+mode]=delta('value')if all(r['value']!=None for r in x)else None
        out.append(row)
    table('FINEGAP',out)
if __name__=='__main__':(lock if sys.argv[1]=='lock'else run)()
