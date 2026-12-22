"""Learn how long an observed energy discount lasts. Only public planned orders."""
from tabletop import *
from collections import Counter
def apply_discount(rule,pending,kind,cost):
    eligible=kind in pending and cost>0
    payment=max(0,cost-rule[0]) if eligible else cost
    policy=rule[1]
    drop=eligible if policy=='once'else policy=='adjacent'
    return payment,(() if drop else pending)
def explore():
    local=js(GAME/'probe'/'card-local.json')
    effects={int(k):v['special']for k,v in local['parameters'].items()if v['special']}
    found={};deck0=js(GAME/'deck.json');trace=[]
    for code,types in effects.items():
        actor=next(k for k,a in deck0.items()if a[0]==code)
        assert len(types)==1
        candidates=list(product((1,2,3),('adjacent','once','turn')))
        # original calibration observed cost changes only for skills with cost 1
        follows=[k for k,c in deck0.items()if local['kinds'][str(c[0])]==types[0] and not k.endswith('+')and c[1] in (1,2)]
        zero=next(k for k,c in deck0.items()if local['kinds'][str(c[0])]==types[0] and c[1]==0)
        pool=[(k,)for k in follows]+[(i,j)for i in ['StrikeIronclad','DefendIronclad',zero]for j in follows]
        pred=[]
        for rule in candidates:
            predicted=[]
            for v in pool:
                en=7-deck0[actor][1]
                seq=[]
                remaining=tuple(types)
                for w in v:
                    a=deck0[w]
                    spend,remaining=apply_discount(rule,remaining,local['kinds'][str(a[0])],a[1])
                    en-=spend;seq.append(en)
                predicted.append(tuple(seq))
            pred.append(predicted)
        kept=list(range(len(candidates)));k=0
        while len(kept)>1:
            gain=[]
            for l,v in enumerate(pool):
                cnt=Counter(pred[i][l]for i in kept)
                gain.append((len(kept)**2-sum(c*c for c in cnt.values()),-len(v),-l))
            score,_,neg=max(gain)
            if score==0:break
            j=-neg
            cards=[deck0[actor]]+[deck0[n] for n in pool[j]]
            command=cmd(190999000+code*16+k,cards,[7,80,0,0,0,0,0,0,0])
            dest=f'probe/discount-{code}-{k}'
            put(GAME/dest/'selected.json',dict(cmd=command,pred=[pred[i][j] for i in kept],index=kept))
            tree=dual(dest,[command],'tree')[0]
            energy={str(t[0]):t[3]for t in tree}
            actual=tuple(energy['123'[:u]] for u in range(2,len(cards)+1))
            kept=[i for i in kept if pred[i][j]==actual]
            trace.append(dict(actor=actor,step=k+1,selected='.'.join(pool[j]),actual=str(actual),agree=str([candidates[i]for i in kept])))
            print(trace[-1]);k+=1
            if not kept:break
        found[code]=candidates[min(kept)]if kept else (1,'adjacent')
    table('turn-duration',trace)
    put(GAME/'probe'/'duration.json',found)
if __name__=='__main__':
    with job('turn-duration'):explore()
