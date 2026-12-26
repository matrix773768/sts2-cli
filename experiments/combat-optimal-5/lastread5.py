"""Late batches have their own local receipt, after the main lock checks."""
from opt import *
from fractions import Fraction as F
def check():
    table=lambda name:list(spec.read(DOC/(name+'.csv')))
    spent={}
    for tag in ['fy1','fy2','coin1','coin2']:
        u=read(J/f'generated/sequence/{tag}/test.json')
        spent[tag]=[u['count'],u['length'],sum(u['issues'].values())]
    assert spent['fy2']==[7800,110731,0]and spent['coin2']==[7000,100581,0]
    for tag in ['coinR','coinRB']:
        u=read(J/f'diff/{tag}.json')
        assert not u['bad']
        spent[tag]=[u['count'],u['actions']]
    assert len(table('LATE'))==155 and all(q['proof']=='equal'and q['upper']==q['lower'] for q in table('LATE'))
    rows=table('THRESHOLD');assert len(rows)==37
    compare={}
    for v in rows:
        assert v['proof']=='equal'and v['lower']==v['upper']
        ix=v['group'],int(v['hits'])
        assert compare.setdefault(ix,v['lower'])==v['lower']
    for v in table('COIN'):
        if v['group']=='alone'and v['card']=='MyShinies':assert v['lower']==compare['alone',9 if int(v['upgrade'])else 4]
    for v in table('COIN-DEEP'):
        if v['k'].endswith('+'):assert v['lower']==compare['duo',9]
        if v['k'].endswith('MyShinies'):assert v['lower']==compare['duo',4]
    assert len(table('LOWGOLD'))==3
    for v in table('LOWGOLD'):
        assert F(v['lo'])>F('42.811')
    rows=table('SPINES')
    assert len(rows)==19 and all(v['proof']=='equal'and v['lower']==v['upper'] for v in rows)
    assert min(int(r['hits'])for r in rows if F(r['lower'])<F(rows[0]['lower']))==14
    assert len(table('ORDER39'))==8
    assert len(table('SEQUENTIAL'))==2
    s=read(J/'review-final.json')
    assert s['src']==hashfile(HOME/'review5.py')
    print(spent,now(),left(),flush=True)
    return dict(at=now(),elapsed=time.monotonic()-MONO,main=hashfile(J/'review-final.json'),outcomes=spent,src=hashfile(HOME/'lastread5.py'),
        tables={k:hashfile(DOC/(k+'.csv'))for k in ('LATE','ORDER39','SEQUENTIAL','COIN','COIN-DEEP','LOWGOLD','SPINES','THRESHOLD')})
if __name__=='__main__':
    x=check()
    if 'publish'in sys.argv:print(store('late-review.json',x))
