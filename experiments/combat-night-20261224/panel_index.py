"""Publish only fingerprints and aggregate index facts; leave launch keys local."""
from nbase import *
from ncp import csvtext
import csv
def run():
    p=T/'pool/b2';d=read(p/'done.json');q=read(p/'verified.json')
    assert q['sha']==fh(p/'done.json') and q['count']['indexed']==32768
    v=p/'bound-v12';f=v/'index.json'
    rows=read(f);assert d['files'][f.name]==fh(f)
    table=[];counts=[];levels={}
    for tier,t in rows.items():
        f=v/f'bound-{tier}.csv'
        assert fh(f)==d['files'][f.name]==t['sha256']
        x=Counter();enc=Counter();owners=defaultdict(set)
        with f.open(newline='',encoding='utf-8-sig')as h:
            for j,r in enumerate(csv.DictReader(h),1):
                assert int(r['rank'])==j
                key=r['act'],r['room'],r['enc']
                x[r['world_key']]+=1
                owners['.'.join(key[:2])].add(r['world_key'])
                enc[key]+=1
        assert sum(x.values())==int(tier)==t['per_cell']*8
        hist={str(k):v for k,v in sorted(Counter(x.values()).items())}
        assert hist==t['fights_per_donor_hist']
        assert sorted([*k,vv]for k,vv in enc.items())==d['tiers'][tier]
        levels[tier]=enc
        for k,b in owners.items():counts.append(dict(tier=int(tier),cell=k,distinct=len(b),count=t['per_cell']))
        table.append(dict(entries=int(tier),per_cell=t['per_cell'],donors=t['donors'],fights_per_donor=t['mean'],
           max_per_donor=t['max_per_donor'],freq=hist,encounters=t['encounters'],sha256=t['sha256']))
    coverage=[]
    for a,r,e,n,z in q['coverage']:
        assert levels['32768'][a,r,e]==z
        coverage.append(dict(act=a,room=r,encounter=e,eligible=n,**{k:v[a,r,e]for k,v in levels.items()}))
    snap=T/'restore/snap5/passed.gz';a=read(snap)
    assert all(x['hot']==x['cold']for x in a['rows'])
    assert len({(x['origin'],tuple(x['cell']))for x in a['rows']})==16
    receipt=dict(source=q['sha'],scan=d['scanned'],coverage=d['coverage'],summary=q['count'],samples=fh(snap),
                 controls=len(a['rows']),increment=sum(0<x['reuse'][0]<x['steps']for x in a['rows']),script=fh(Path(__file__)))
    print(receipt)
    for k,rows in [('PANEL-SIZES',table),('PANEL-CELLS',counts),('PANEL-ENCOUNTERS',coverage)]:receipt[k]=put(D/(k+'.csv'),csvtext(rows))
    put(D/'PANEL-INDEX.json',receipt)
if __name__=='__main__':run()
