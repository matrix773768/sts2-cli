"""Post-hoc on-policy review. Only cold-replayed tapes enter this offline file."""
from source11 import *
from data11 import process,answers
from fit11 import Witness,torch
from net11 import pack,load,online
import numpy as np
@torch.inference_mode()
def run():
    torch.set_num_threads(1)
    m=load(read(H/'models/main_KB_110.json'));k=load(read(H/'models/main_KA_110.json'))
    w=Witness(32);w.load_state_dict(torch.load(H/'models/main_KB_110.offline',weights_only=True));w.eval()
    examples=[];gains=[];coverage=[];snap=[]
    cross={r['id']:r for r in rows(D/'CROSS.csv')}
    with closing(Probe())as lab:
        for idx,(r,b)in enumerate(read(H/'panel-hard.gz')):
            name=r['id'];start=int(cross[name]['firstDiff'])
            for arm in ('Plan','KB'):
                old=read(W/f'forward{idx%2}'/arm/(name+'.gz'))['result']['world']
                trace=lab(b,old['tape'])
                assert old['settled'][0]['hp']==trace['end']
                logs={l['step']:l['f6']for l in old['search_log']}
                raw=list(process(trace))
                if not raw:continue
                bs=[v['c']for v,label in raw];values=pack(bs)
                mu,var,proc,_,p,*_=online(m,*values);alt=online(k,*values)
                for i,(v,label)in enumerate(raw):
                    at=v['i']+1;d=v['d'];entry=dict(id=name,step=at,arm=arm,after=int(start>=0 and at>start),cell=r['cell'])
                    n=float(mu[i,0])*80;other=float(alt[0][i,0])*80
                    pred=float(proc[i,4])*25;z=float(alt[2][i,4])*25;target=label[4]*25
                    gains.append(dict(**entry,settled=trace['end'],KB=n,KA=other,paid2=target,predicted=pred,alt=z,
                        valueError=abs(n-trace['end']),payError=abs(pred-target),altError=abs(z-target)))
                    if at not in logs or not d:continue
                    f=logs[at];words=f.get('offer',{}).get('words',[f['commit']])
                    t=f['pick']if 'pick'in f else 0
                    assert words[t]==f['commit']
                    y,g,act=answers(v)
                    if not y[0][3]:continue
                    ok={tuple(path)for path,a,blk,en,*_ in v['paths']if a>=6 and blk>=5 and en>=0}
                    hit=lambda q:any(tuple(q[:len(v)])==v for v in ok)
                    first={v[0]for v in ok}
                    ids=[j for j,a in enumerate(d['menu'])if a.startswith('PlayCard')and d['mask']!=j]
                    assert {ids[a]for a in np.flatnonzero(g[0]>0)}==first
                    decisive=bool(first)and len(ids)>len(first)
                    top=-1
                    if decisive:
                        x,h,_=pack([d['board']])
                        _,_,_,_,_,a,u=m(torch.from_numpy(x),torch.from_numpy(h),torch.from_numpy(values[2][i:i+1]))
                        logits=w(a,u,torch.from_numpy(act[None]))[0,0].numpy()
                        top=ids[int(logits[:len(ids)].argmax())]
                    coverage.append(dict(**entry,multi=int(len(words)>1),possible=int(bool(ok)),decisive=int(decisive),
                       p3=float(p[i,0,0]),W=int(top in first),menuFirst=int(any(word[0]in first for word in words)),
                       Wcovered=int(any(word[0]==top for word in words)),menuStop=int(any(hit(word)for word in words)),
                       choseFirst=int(words[t][0]in first),choseStop=int(hit(words[t])),realized=int(hit(old['tape'][at:at+2]))))
                    if arm=='Plan'and start<0 and len(words)>1 and abs(z-target)-abs(pred-target)>3 and not examples:
                        examples.append(dict(**entry,C=v['c'],D=d,choice=f,paid=target,pred=pred,alt=z))
            if idx%25==0:print(idx,flush=True);guard(False)
    table('ADOPTION',coverage);table('VISITS',gains);store(W/'proof/unchanged.gz',examples)
    print(len(coverage),len(gains),len(examples))
if __name__=='__main__':run()
