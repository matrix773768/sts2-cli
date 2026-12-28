"""Supplementary independent checks of delayed draws, choices and forced fees."""
from coldroot import *
from dataclasses import replace
import puretree,lawproof
def collect2():
    for k in ['46_8','5_8']:
        v=get(f'pressure43/{k}-v128.gz')
        take('paused',k,'v43',v['initial'],Setup(**v['cfg']),v['calls'][0]['offers'],'extra')
    for k in ['19706','11162','3714','11490']:
        r,=[r for r in get('touch/pool.gz')['items']if r['rank']==k]
        take('chosen',k,'v41',r,replace(limb(58),por=8003),folder='extra')
def confirm():
    data=[];laws=[]
    for f in sorted((OUT/'cold/extra').glob('*.gz')):
        guard()
        v=get(f);z=puretree.inspect(v)
        print(f.stem,z.get('pauses',0),z['transactions'],z['laws'],flush=True)
        with lawproof.observe(v['build'])as u:rows=lawproof.process(u,v)
        data.append(dict(key=v['key'],pauses=z.pop('pauses',0),**z))
        laws.extend(dict(key=v['key'],**q)for q in rows)
    assert len(data)==6 and sum(z['pauses']for z in data)>0
    table('COLD-EXTRA.csv',data);table('COLD-EXTRA-LAWS.csv',laws)
def unchanged():
    records=[]
    for f in sorted((OUT/'cold/raw').glob('*.gz')):
        guard()
        v=get(f)
        z=puretree.inspect(v)
        assert 'pauses'not in z
        records.append([f.stem,z['checks']])
    print(len(records),sum(t[1]for t in records))
    save('cold/regcheck.json',dict(counts=records,version=pin(HOME/'puretree.py')))
if __name__=='__main__':globals()[sys.argv[1]]()
