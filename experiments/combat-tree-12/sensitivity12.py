"""Donor-wise checks outside the original bootstrap implementation."""
from env12 import *
from itertools import product
def reversal(weights):
    # Equal probability for either sign of the whole paired donor difference.
    # Integer multiplicities, with zero clusters factored out.
    counts=Counter({0:1})
    for w in weights:
        if w==0:continue
        nxt=Counter()
        for k,n in counts.items():
            nxt[k+w]+=n;nxt[k-w]+=n
        counts=nxt
    return sum(n for d,n in counts.items()if abs(d)>=abs(sum(weights)))/sum(counts.values())
def sensitivity(data,group,cell):
    buckets=defaultdict(lambda:[0,0,0])
    for a in data:
        if group!='all'and group!=a['group']:continue
        if cell not in ('all',a['cell'],'A'+a['cell'][0]):continue
        v=buckets[a['group'],a['donor']]
        v[0]+=int(a['T_won'])-int(a['P_won'])
        v[1]+=int(a['T_hp'])-int(a['P_hp'])
        v[2]+=1
    dw,dh,n=map(list,zip(*buckets.values(),strict=True))
    wt,ht,count=sum(dw),sum(dh),sum(n)
    low_w=min((wt-x)/(count-k)for x,k in zip(dw,n))
    low_h=min((ht-x)/(count-k)for x,k in zip(dh,n))
    return dict(group=group,cell=cell,n=count,donors=len(dw),net=wt,gain_hp=round(ht/count,6),
        positive=sum(v>0 for v in dw),negative=sum(v<0 for v in dw),
        flip_p_win=round(reversal(dw),8),one_removed_win_low=round(100*low_w,5),one_removed_hp_low=round(low_h,6))
def run():
    verify()
    assert reversal([1,-1,0])==1
    for weights in ([1,1,1,1,0,1],[2,3,-1,2,-2],[0,0,0]):
        exact=sum(abs(sum(a*b for a,b in zip(weights,side)))>=abs(sum(weights)) for side in product([-1,1],repeat=len(weights)))
        assert reversal(weights)==exact/2**len(weights)
    summary=[]
    for label in ('','B6_'):
        data=table(DOC/(label+'SLOTS.csv'))
        results=table(DOC/(label+'PAIRED.csv'))
        for group in ['legacy','fresh','all']:
            for cell in ['all','A1','A2','1Boss','2Boss']:
                a=sensitivity(data,group,cell)
                b,=[z for z in results if z['group']==group and z['cell']==cell]
                assert int(b['n'])==a['n'] and int(b['donors'])==a['donors']
                assert int(b['wins'])-int(b['P_wins'])==a['net']
                assert abs(a['gain_hp']-float(b['gain']))<=1e-6
                summary.append(dict(version='b6'if label else 'b5',**a))
                if cell=='all':info(summary[-1])
    write(DOC/'SENSITIVITY.csv',csvbytes(summary))
if __name__=='__main__':run()
