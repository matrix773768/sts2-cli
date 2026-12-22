"""Summarize finite-language, guide and interface controls, counting both sides jointly."""
from lab import *
def run():
    cols=('method','width','shots','endpoint','extra')
    cohort=defaultdict(list)
    z=[];reader=[]
    for file in sorted((D/'cards').glob('*.gz')):
        rows=unpack(file)
        atoms=get_np(file.with_suffix('.npz'))
        expected=atoms['hit' if file.stem=='share'else 'both'].reshape(-1,128)
        assert len(rows)==len(expected)
        for r,truth in zip(rows,expected):
            if file.stem=='share':
                v=dict(method='prior-'+r['mode'],width=0,shots=r['n'],endpoint=r['ep'],extra=0,seed=r['seed'],fold=r['fold'],group=r['group'],both=r['success'],total=r['count'],changed=r['changed'],on_changed=r['changed_hit'])
            else:v=r
            assert int(truth.sum())==v['both']
            k=tuple(v[j]for j in cols)
            cohort[k].append(v)
    for k,chunk in sorted(cohort.items()):
        base=dict(zip(cols,k));ids=sorted(set(t['seed']for t in chunk))
        assert len(ids)==7
        for seed in ids+[None]:
            part=[r for r in chunk if seed is None or seed==r['seed']]
            summary=dict(**base,seed=seed or 'pool',rows=len(part),correct=sum(t['both']for t in part),n=sum(t['total']for t in part),changed=sum(t['changed']for t in part),changed_correct=sum(t['on_changed']for t in part))
            if seed is None:z.append(summary)
            else:reader.append(summary)
    table('card-summary',z);table('card-order',reader)
    for x in z:
        if x['shots']==128 and x['extra']==0 and x['width']in (0,4):
            print(x['method'],x['endpoint'],x['correct'],x['n'],x['changed_correct'],x['changed'])
if __name__=='__main__':
    with job('native-cards-aggregate'):run()
