"""Read chance intervention traces using the independent keyed reader.
The broad study has generation, injuries and shuffles; never substitute the small no-shuffle shortcut."""
from nbase import *
import chancecheck as cc
from ncp import csvtext
import numpy as np
def broad(s,label,row,raw):
    if label!='draw':return
    end=len(s['force'])
    stage=raw['world']['night']
    assert s['paths'][label]['witness']['kind']=='unknown_draw'and len(s['paths'][label]['path'])==1
    before=next(t for t in stage if t['step']==end)
    after=next((t for t in stage if t['step']==end+1),None)
    assert before==s['pub']
    row.update(card=s['paths'][label]['witness']['card'],before_hand=len(before['board']['hand']),
             after_hand=len(after['board']['hand'])if after else None)
def report(tag):
    p=T/'chance'/tag;k=read(T/'chance/frozen/plans_draw.json')
    assert k['plans']==fh(p.parent/'frozen/plans_draw.gz')
    s=read(p/'spec.gz');assert s['roots']==read(p.parent/'frozen/plans_draw.gz')
    assert s['domain']=='plans_draw'and s['n']==k['draws']
    cc.adddraw=broad;cc.readall(tag)
    data=read(p/'records.gz');rows=[]
    for r in s['roots']:
        key=f"{r['root']}/{r['i']}/";x=data[key+'P'];y=data[key+'draw']
        cols=np.array([[a['loss']-b['loss'],b['win']-a['win'],a['resource']-b['resource'],a['now']-b['now'],a['next']-b['next']]
            for a,b in zip(x,y,strict=True)],float)
        test0=int(cols[1::2,0].mean()>0);test1=int(cols[::2,0].mean()>0)
        change=np.array([test0,test1]*(len(x)//2))[:,None]
        z=change*cols
        metrics=['save','win','drink','now','next']
        rows.append(dict(study=r['root'],master=r['row']['master'],id=r['i'],cell=r['row']['cell'],enc=r['row']['enc'],
            card=y[0]['card'],selected=change.mean(),positive_odd=test0,positive_even=test1,
            **{w:float(v)for w,v in zip(metrics,cols.mean(0))},**{'oof_'+w:float(v)for w,v in zip(metrics,z.mean(0))},
            draw_branches=len({q['observed']for q in y}),draw_actions=len({str(q['action']) for q in y}),
            plus=int((cols[:,0]>0).sum()),minus=int((cols[:,0]<0).sum()),delta_ms=float(np.mean([b['price']-a['price']for a,b in zip(x,y)]))/1e6))
    assert len(rows)==k['observations']
    rng=np.random.default_rng(231203);sums={}
    for mode in ['a1','ah1']:
        v=[q for q in rows if q['study']==mode];names=sorted({q['master']for q in v})
        ix=np.array([names.index(q['master']) for q in v]);n=len(names)
        sam=rng.integers(n,size=(8192,n))
        w=np.bincount((sam+np.arange(8192)[:,None]*n).ravel(),minlength=n*8192).reshape(-1,n)[:,ix]
        out=dict(roots=len(v),donors=n)
        for field in ('save','win','now','next','drink','oof_save','oof_win','oof_drink','selected'):
            a=np.array([q[field]for q in v]);qty=(w@a)/w.sum(1)
            out[field]=[float(a.mean()),*np.quantile(qty,[.025,.975]).tolist()]
        sums[mode]=out;print(mode,'roots',len(v),out['save'],out['oof_save'],out['oof_win'])
    put(p/'opportunities.csv',csvtext(rows));put(p/'paired.json',dict(sums=sums,study=k,check=fh(Path(__file__))))
if __name__=='__main__':report(sys.argv[1])
