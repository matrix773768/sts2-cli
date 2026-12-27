"""Controlled audit on exactly the S42 state. Only vary the required root
threshold. For every tighter target perform a new construction and cold read."""
import split8 as core
from fractions import Fraction as F
import sys
original=core.root
targets={'near':F(2),'one':F(1),'half':F(1,2),'tight':F(0)}
def threshold(label):
    tag,v,price,need=original()
    aim=price-targets[label]
    requested=-(-aim.numerator*core.UNIT//aim.denominator)
    assert requested>=need
    if label=='near':assert requested==need
    return tag,v,price,requested
def summary():
    rows=[]
    for label,eps in targets.items():
        tag,v,price,required=threshold(label)
        x=core.read(core.path(label));y=core.read(core.Z/f'proof/review42-{label}.gz')
        assert y['checked']==core.hashfile(core.path(label))
        assert x['key']==v['key']==y['key'] and x['target']==required
        assert F(x['upper'])==price and F(y['lower'])==F(x['lower'],core.UNIT)
        assert x['cfg']==[0,12000,1600] and F(y['gap'])==price-F(y['lower'])
        z=x['stats']
        row=dict(rank=v['rank'],label=label,epsilon=str(eps),upper=str(price),requested=required,
                 lower=y['lower'],gap=y['gap'],hit=int(F(y['gap'])<=eps),build_ns=x['elapsed'],check_ns=y['elapsed'],
                 root_choices=len(x['frontier']),actions=z['actions'],outcomes=z['outcomes'],not_followed=z.get('skipped',0),
                 leaves=z.get('continuations',0),keys=z.get('keys',0),positive=x['positive'],reviewed=y['stats'].get('fresh',0),
                 bounded=z.get('tail_cut',0)+z.get('path_cut',0),proof=y['checked'])
        rows.append(row);print(label,float(F(y['lower'])),float(F(y['gap'])),row['hit'],row['leaves'],row['keys'],row['bounded'])
    core.csv8(core.D/'TARGETS.csv',rows)
if __name__=='__main__':
    op=sys.argv[1]
    if op=='table':summary()
    else:
        name=sys.argv[2];assert name in targets and name!='near'
        core.root=lambda:threshold(name)
        if op=='build':core.build(name,'0','12000','65')
        elif op=='read':core.review(name)
        else:raise ValueError(op)
