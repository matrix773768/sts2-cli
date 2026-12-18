"""Cold review from separate public inputs and final receipts, before sealing."""
from review import *
def main():
    safe()
    check()
    for key in ('251b8ea6d16307aa','0bb91d3b9e710174','12e5e88228f82a12'):
        replay(key,'confirm')
    rec=obj(OUT/'receipts.json.gz')
    assert len(rec)==8695
    for q in rec:
        if q['quote']!=None:assert (q['score']-q['quote']>1)==q['override']
        if q['deployed']!=None:assert q['actual']==q['top_first']
    for x in v.rows('features'):
        assert x['base']!=x['plus_one'] and x['turn_plus_one']==x['base']
    for x in v.rows('revives'):
        if x['C_step']:assert x['original']==x['with_zero']!=x['with_one']
    cases=v.rows('roots');keys=v.rows('keys');bounds=v.rows('endpoints')
    assert len(cases)==len(bounds)==210
    assert len(keys)==896
    assert len({r['ancestor'] for r in cases})==196
    assert not any(r['card']=='Pyre' and float(r['delta'])>0 for r in cases if r['panel']=='confirm')
    assert not any(r['c_fairy']!='0' or r['a_fairy']!='0' for r in keys)
    n0=sum(int(x['c_tail'])+int(x['a_tail']) for x in keys)
    assert n0==len(v.rows('revives'))
    emit('review.json',dict(replayed=3,ancestors=196,roots=len(cases),pairs=len(keys),quotes=len(rec),
                            paired=pin(Z/'echo.json'),review=sha(CE/'review.py'),verified=True))
if __name__=='__main__':main()
