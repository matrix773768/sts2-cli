"""New conditions for explanatory examples. No selection or reweighting of primary results."""
from strongss import *
PICKS='w0711Elite-0,w0082Normal-0,w0472Boss-0,w0751Boss-1,w0592Boss-0,w0472Boss-2,w0021Boss-1'.split(',')
PAIR=('hf@2@2','hf@12@2')
if __name__=='__main__':
    assert not any(read(p)['domain']==61 for p in (OUT/'cont').glob('*/plan.json'))
    orders=[]
    for e in get('cont/hc/plan.json')['rows']:
        if e['r']['key']not in PICKS:continue
        e['items']={k:e['items'][k]for k in PAIR}
        e['ids']=[e['items'][k][0]for k in PAIR]
        assert len(set(e['ids']))==2
        orders.append(e)
    assert len(orders)==len(PICKS)
    register_rows(orders,'spot',61,','.join(PAIR),'held')
