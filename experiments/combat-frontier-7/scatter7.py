"""Change the *internal* random stream, keep the same public prefix and the original outside world.
Choose the first disagreement without reading the settlement. All valuations are offline."""
from hub7 import *
def first(name,files):
    runs=[get(W/source/m/(name+'.gz'))['result']['world']for source,m in files]
    for grp in zip(*(w['search_log']for w in runs)):
        options=[x['f6']for x in grp];words=[x['commit']for x in options]
        if words[1:]==words[:-1]:continue
        current=grp[0];u=options[0];j=current['step']
        prefix=runs[0]['tape'][:j];pool=u['offer']['words']
        for x,w in zip(grp,runs,strict=True):
            assert x['step']==j and w['tape'][:j]==prefix
            assert x['f6']['offer']['words']==pool and x['f5']['commit']==current['f5']['commit']
            assert x['options']==current['options'] and x.get('scores')==current.get('scores')
        ids=[p['pick']for p in options]
        counts=Counter(ids)
        k=next(t for t,n in counts.most_common()if t!=ids[0])
        rivals=[ids[0],k]
        def extract(a):
            d=a['result7']
            return dict(choose=a['pick'],votes=[[(x['values'][x['job']['indices'].index(i)]
                if i in x['job']['indices']else None)for i in rivals]for x in d['steps']])
        return dict(id=name,j=j,turn=current['turn'],scope='unstable',prefix=prefix,words=[pool[q]for q in rivals],
                    tags=[u['offer']['kinds'][q]for q in rivals],indices=rivals,notes=list(map(extract,options)),
                    support=[counts[i]for i in rivals],breadth=len(counts))
    assert all(w['tape']==runs[0]['tape']for w in runs)
def make():
    files=[('swells','Wave0_2_0_6')]+[('robustness',f'U_0_{k}_6')for k in range(1,5)]
    rows=[]
    for n,(r,b)in enumerate(panel('hard')):
        z=first(r['id'],files)
        if z:rows.append(dict(z,cell=r['cell'],donor=r['donor']))
        if n%30==0:print(n,len(rows),flush=True);pulse('disagree')
    rows.sort(key=lambda x:sig(['switch',x['id']]))
    for k,u in enumerate(rows):u['index']=k
    print(len(rows),Counter(t['breadth']for t in rows))
    log(H/'varying.json',dict(group='hard',rows=rows,arms=files))
    stamp('VARIANCE',dict(seeds=list(range(5)),selection='first unequal commitment against the modal other arm, no payment filters',
        evaluation='conditioned on same public prefix, both followed by Wave0_2_0_6, 96 pairs, fresh family 41. development only, one pair per entry.',
        diagnostic='same neural and POR probes, held fixed budgets and fresh tickets. Observe spread, bias and wrong commitments.'),
        extra=[H/'varying.json',H/'perf/robustness.gz'],modules=['venture7.py','scatter7.py'])
if __name__=='__main__':make()
