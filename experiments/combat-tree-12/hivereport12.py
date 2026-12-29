"""Repeat the same accounting and compare only like-for-like observations."""
import compare12 as compare
import report12 as report
import dual12
import sensitivity12
from env12 import *
import types
DIR=OUT/'hive'
def later(k):return get(k if k.startswith('tests/')else 'hive/'+k)
def earlier(k):return get('repair/'+k)
def export(f,v):report.export('B7_'+f,v)
def run():
    verify()
    assert later('freeze.json')['parent']==digest(OUT/'repair/freeze.json')
    assert earlier('review.gz')['lock']==digest(OUT/'repair/freeze.json')
    bindings=dict(vars(report),OUT=DIR,get=later,write=lambda p,d:write(DOC/('B7_'+p.name),d),export=export)
    types.FunctionType(report.run.__code__,bindings)()
    types.FunctionType(compare.compare.__code__,dict(vars(compare),get=earlier,second=later,export=export))()
    def read7(f):
        if f==DOC/'B6_SLOTS.csv':f=DOC/'B7_SLOTS.csv'
        return table(f)
    types.FunctionType(dual12.run.__code__,dict(vars(dual12),export=export,table=read7))()
    data=read7(DOC/'B7_SLOTS.csv')
    export('SENSITIVITY.csv',[sensitivity12.sensitivity(data,g,c)for g in ('all','legacy','fresh')
           for c in ('all','A1','A2','1Boss','2Boss')])
    survey=get('hive/scan3.json')['records']
    pilot=get('hive/pilot.json')['rows']
    assert len(survey)==131 and len(pilot)==10
    dev=[]
    for a in survey:
        z=next((q for q in pilot if (a['cell'],a['j'])==(q['cell'],q['j'])),{})
        assert bool(z)!=bool(a['bars'])
        dev.append(dict(cell=a['cell'],enc=a['enc'],j=a['j'],reasons='|'.join(a['bars']),hp=z.get('hp',''),
               actions=z.get('actions',''),hash=z.get('hash','')))
    export('DEV.csv',dev)
    fam=[]
    for enc in sorted({v['enc']for v in survey}):
        v=[r for r in data if r['enc']==enc]
        compact=[r for r in v if r['codec']=='M']
        ok=[r for r in compact if r['status']=='complete']
        labels=Counter(r['constraints'].split('|')[0]for r in v if r['codec']=='H')
        fam.append(dict(enc=enc,dev=sum(a['enc']==enc for a in survey),dev_ok=sum(a['enc']==enc for a in pilot),
             historical=len(v),admitted=len(compact),complete=len(ok),extended=len(v)-len(compact),wins=sum(int(r['T_won'])for r in ok),
             blockers='|'.join(f'{k} ({n})'for k,n in labels.most_common(8))))
    export('HIVE.csv',fam)
    info(fam)
if __name__=='__main__':run()
