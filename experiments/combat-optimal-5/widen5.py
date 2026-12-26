"""Re-run the eight difficult one-enemy contrasts with the wider exact scale."""
from grid5 import *
def plan2():
    rr=[read(p)for p in sorted((J/'grid/records/batch1').glob('*.json'))]
    return [r['case']for r in rr if r['case']['group']!='duo'and r['status']!='equal']
def retry(v):
    name=v['name'];tag='wide';ver='w32' if 'Ashwater'not in name else 'w16'
    data=read(J/f'grid/native/{name}.gz');f=data['frame']
    old=[read(p)for p in sorted((J/f'profile/batch1/{name}').glob('*.json'))]
    q=[x for x in old if 'stop'not in x['r']]
    start=q[-1]['depth']if q else 2
    if 'Anger' in name:start=min(start,5)
    steps=sorted(set([start]+[t for t in [3,4,5,6,7,8,9,10,12,14]if t>start]))
    # Keep a full extra allocation margin for rehashes. The reader process is separate.
    series(ver,tag,name,f,steps,115000000,1700000,1)
    rows=[read(p)for p in sorted((J/f'profile/{tag}/{name}').glob('*.json'))]
    for x in q:
        for y in rows:
            if x['depth']==y['depth']and 'stop'not in y['r']:
                assert [x['r'][k]for k in ['lo','up']]==[y['r'][k]for k in ['lo','up']]
    t=next((x['depth']for x in reversed(rows)if 'stop'not in x['r']),1)
    sol=certify(ver,tag,name,f,t,1,135000000,1700000,3400000)
    print('review',name,sol['status'],t,now(),flush=True)
def all8():
    cases=plan2();assert len(cases)==8
    for case in cases:
        if left()<3000 or ram()[1]<7.5e9:break
        retry(case)
if __name__=='__main__':all8()
