"""Read only observed current menus; no access to outcomes in the decoder."""
from activeenv import *
from rootreport import out,pack
from tally import load
import re
from statistics import mean
def decode():
    rows=[]
    for study in ('medium','trial'):
        for t in get(study+'-bound.json')['items']:
            if not t['ids']:continue
            trial=get('bindings/'+study+'/'+t['key']+'.gz')
            assert trial['raw']==t['input']and trial['bindings']==t['bindings']
            for j in t['ids']:
                evidence=trial['labels'][str(j)];seq=t['menu'][j]
                assert [x['code']for x in evidence]==seq
                for i,e in enumerate(evidence):
                    assert e['prefix_hash']==sha(raw(seq[:i]))
                    b=e['visible'];op=e['op'];cost=level=None
                    pos=re.search(r'hand_idx: ([0-9]+)',op);med=re.search(r'potion_slot: ([0-9]+)',op)
                    if pos:
                        x=b['hand'][int(pos[1])];kind=x['kind'];cost=x['cost'];level=x['level']
                    elif med:kind=b['potions'][int(med[1])]
                    else:kind=op.split()[0]
                    rows.append(dict(study=study,key=t['key'],slot=j,index=i,turn=b['turn'],hp=b['hp'],energy=b['energy'],
                        code=e['code'],name=kind,upgrade=level,cost=cost,operation=op,boundary=int(i==len(seq)-1)))
    out('BINDINGS',rows)
def evaluate(ts,pool):
    score=[];high=[];select=[];available=[];picked=[];agree=0
    for t in ts:
        a=t['post']['same'];items=list(dict.fromkeys(t['post'][m]for m in pool))
        assert items[0]==a
        available.append(len(items)>1)
        pick,scored=t['totals']
        val=lambda g,j:mean(g[j])if g else 0
        b=max(items,key=lambda j:val(pick,j))
        c=max(items,key=lambda j:val(scored,j))
        picked.append(a!=b)
        select.append(val(pick,b)-val(pick,a));score.append(val(scored,b)-val(scored,a))
        high.append(val(scored,c)-val(scored,a))
        agree+=int(b==c and a!=b)
    return dict(roots=len(ts),reachable=sum(available),selected=sum(picked),same_choice=agree,select_gain=mean(select),
        independent_gain=mean(score),same_score_best=mean(high),benefit=sum(v>0 for v in score),loss=sum(v<0 for v in score))
def report():
    decode();rows=[]
    for study in ('medium','trial'):
        ts=load(study)
        single=['same','mass','fit','state','action','joint','open']
        if study=='medium':single+=['known','blank']
        for kind,pool in [('single_no_stop',single),('single_stop',['same','stop',*single[1:]]),
             ('active',single+['mass4','open4','joint4']),('all',get(study+'-bound.json')['modes'])]:
            x=dict(study=study,group=kind,**evaluate(ts,pool))
            info(x);rows.append(x)
    out('OPPORTUNITY',rows)
if __name__=='__main__':report()
