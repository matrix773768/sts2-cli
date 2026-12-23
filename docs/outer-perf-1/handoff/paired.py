"""Offline paired block arithmetic. Does not run jobs or authorize deployment."""
import argparse
import csv
import json
import re
from decimal import Decimal as D
from pathlib import Path

def require(flag, message):
    if not flag:
        raise ValueError(message)

def summarize(rows):
    groups = {}
    seen_panels = set()
    configs = {}
    for r in rows:
        block, order, arm = (r[k].strip() for k in ('pair','order','arm'))
        require(block and order in ('BC','CB') and arm in ('B','C'), 'bad pair/order/arm')
        group = groups.setdefault(block,{})
        require(arm not in group, 'duplicate arm')
        for k in ('panel','config','semantics'):
            require(re.fullmatch('[a-f0-9]{64}',r[k]), 'bad digest '+k)
        require(configs.setdefault(arm,r['config']) == r['config'], 'arm configuration drift')
        n,q,u = (int(r[k]) for k in ('issued','qualified','unresolved'))
        s = D(r['seconds'])
        require(n == q+u and q>0 and u>=0, 'bad counts')
        require(s.is_finite() and s>0, 'bad seconds')
        require(r['audit']=='PASS', 'independent audit missing or failed')
        group[arm]=(order,r['panel'],r['semantics'],n,q,u,s)
    require(len(groups)>=2, 'need both orders')
    require(len(set(configs.values())) == 2, 'indistinguishable configurations')
    out=[]
    for key,g in groups.items():
        require(set(g)=={'B','C'}, 'missing arm')
        b,c=g['B'],g['C']
        require(b[:-1]==c[:-1], 'assignment, disposition or semantics differ in '+key)
        require(b[1] not in seen_panels, 'duplicate panel')
        seen_panels.add(b[1])
        out.append((key,b[0],b[3],b[4],b[5],b[-1],c[-1]))
    def total(data):
        require(data, 'missing execution order')
        n,q,u,tb,tc=[sum(row[i] for row in data) for i in range(2,7)]
        return dict(pairs=len(data),issued_per_arm=n,qualified_per_arm=q,unresolved_per_arm=u,
                    B_seconds=float(tb),C_seconds=float(tc),B_rate=float(q/tb),C_rate=float(q/tc),
                    speedup_pct=float(100*(tb/tc-1)))
    return dict(configs=configs,overall=total(out),
                by_order={o:total([x for x in out if x[1]==o]) for o in ('BC','CB')},
                by_pair=[dict(pair=x[0],order=x[1],**total([x])) for x in out])

def capacity(rate,hours='9',base=32768):
    rate,hours=D(str(rate)),D(str(hours))
    require(all(z.is_finite() and z>0 for z in (rate,hours)) and hours<=10, 'bad rate/hours')
    n=int(rate*hours*3600)
    return dict(effective_hours=float(hours),new_before_disk_and_block_limits=n,total=base+n)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv_path',type=Path)
    ap.add_argument('--sustained',help='Separately measured sustained qualified worlds/s')
    args=ap.parse_args()
    with args.csv_path.open(encoding='utf-8-sig',newline='') as f:
        result=summarize(csv.DictReader(f))
    if args.sustained:
        result['scenarios']=[capacity(args.sustained,h) for h in ('9','10')]
    print(json.dumps(result,indent=2,allow_nan=False))
