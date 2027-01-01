"""Counterfactual preselected pairs, never credited as whole-fight changes."""
from hub7 import *
import math
def paired(group,sample):
    data=get(H/(group+'.json'))
    directory=H/'jobs'/('check'+sample+'.json')
    proof=get(directory);assert proof['group']==group and proof['step']==1
    counts=Counter();out=[];seen=set()
    for o in data['rows']:
        k=o['index'];p=get(W/sample/f'{k:04}.gz')
        assert p['o']==o and p['mode']=='Wave0_2_0_6'
        both=p['samples'];m=len(both);counts['n']+=m*2
        d=[y['hp']-x['hp']for x,y in both]
        a=st.fmean(d);se=st.stdev(d)/math.sqrt(m)
        h=[st.fmean(col[i]['hp']for col in both)for i in (0,1)]
        u=[sum(col[i]['win']for col in both)for i in (0,1)]
        s=[sum(col[i]['wall']for col in both)for i in (0,1)]
        assert max(abs(a-h[1]+h[0]),abs(h[1]-h[0]-a))<1e-8
        for mask in o['masks']:
            rates=o.get('hp',{})
            if rates:
                natural=rates['L_full_0_6']-rates[mask]
                assert (o['id'],mask)not in seen
                seen.add((o['id'],mask))
            else:natural=''
            out.append(dict(origin=group,idx=k,id=o['id'],step=o['j'],turn=o['turn'],mask=mask,
                alt=o['tags'][0],full=o['tags'][1],left='.'.join(map(str,o['words'][0])),
                right='.'.join(map(str,o['words'][1])),n=m,hpa=h[0],hpb=h[1],delta=a,se=se,
                left95=a-1.96*se,right95=a+1.96*se,better=int(a>1.96*se+1.e-6),worse=int(a< -1.96*se-1.e-6),
                wa=u[0],wb=u[1],secondsA=s[0],secondsB=s[1],actual=natural))
    assert counts['n']==proof['states']['samples']
    return out
def summary(data):
    groups=defaultdict(list)
    for x in data:groups[x['origin'],x['mask']].append(x)
    out=[]
    for (source,m),xs in sorted(groups.items()):
        ids=defaultdict(list)
        for x in xs:ids[x['id']].append(x)
        f=st.fmean
        out.append(dict(panel=source,mask=m,n=len(xs),fights=len(ids),pairs=sum(t['n']for t in xs),
            mean=f(t['delta']for t in xs),first=f(min(z,key=lambda t:t['step'])['delta']for z in ids.values()),
            distinct=f(f(x['delta']for x in z)for z in ids.values()),up=sum(t['better']for t in xs),down=sum(t['worse']for t in xs),
            realized=sum(t['actual']for t in xs)if source=='offers'else ''))
    return out
if __name__=='__main__':
    data=paired('offers','offerEval')+paired('masks','revalueMask')
    report=summary(data)
    for r in report:print(r['mask'],r['n'],r['fights'],round(r['first'],3),r['up'],r['down'],r['realized'])
    table('EFFECT',data);table('EFFECT_SUM',report)
    stamp('ATTRIBUTION',dict(meaning='exploratory. conditional full minus ablation, different hypotheses may use the same pair.',
          natural='only the first divergence in an autonomous arm compared with the full arm. Masks are local replays on V.'),
          extra=[D/'EFFECT.csv',D/'EFFECT_SUM.csv',H/'offers.json',H/'jobs/checkofferEval.json',H/'jobs/checkrevalueMask.json'],
          modules=['utility7.py','offers7.py'])
