"""Offline POR-2 development audit, Python 3.10+, standard library only."""
import csv, gzip, hashlib, json, math, sys
from pathlib import Path
from collections import defaultdict, Counter
from statistics import fmean
HERE = Path(__file__).resolve().parent
D = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'data'
OUT = Path(sys.argv[2]) if len(sys.argv)>2 else HERE/'audit'
OUT.mkdir(exist_ok=True,parents=True)
def require(ok, msg):
    if not ok: raise ValueError(msg)
def get(name):
    data=(D/name).read_bytes()
    return json.loads(gzip.decompress(data) if name.endswith('.gz') else data)
def table(name):
    with (D/name).open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def write(name, rows):
    with (OUT/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def near(x,y):
    require(math.isclose(x,float(y),abs_tol=1e-9),[x,y])
manifest=json.loads((HERE/'INPUTS.json').read_text(encoding='utf8'))
for name,(n,digest) in manifest.items():
    raw=(D/name).read_bytes()
    require(len(raw)==n and hashlib.sha256(raw).hexdigest()==digest,name)
data=get("paired.gz")
require(data['lock']==manifest['protocol.json'][1],"protocol lock")
arms=('Safe','I','II','IL','IIL')
by=defaultdict(dict); seeds={}; donors={}
for i,seed,arm,donor,entries in data["fights"]["rows"]:
    require(seeds.setdefault(i,seed)==seed and donors.setdefault(i,donor)==donor and arm not in by[i],i)
    by[i][arm]=entries
require(len(set(seeds.values()))==len(by)==384,"AF ancestors")
require(all(set(g)==set(arms) and len({len(v) for v in g.values()})==1 for g in by.values()),'arm coverage')
pairs=table('fpair.csv')
summary=[]
for row in get('results.json')['fight']:
    if row['panel']!='AF':continue
    a=row['arm']; blocks=[v[a] for v in by.values() if v[a]]
    require(not any(r is None for b in blocks for r in b),"unsettled")
    near(sum(map(len,blocks)),row['total'])
    near(fmean(fmean(r[1] for r in b) for b in blocks),row['hp'])
    near(sum(r[0] for b in blocks for r in b),row['won'])
for r in pairs:
    if r['panel']!='AF' or r['subset']!='all':continue
    a,b=r['arm'],r['ref']
    delta=[[tuple(x-y for x,y in zip(u,v,strict=True)) for u,v in zip(g[a],g[b],strict=True)] for g in by.values() if g[a]]
    flat=[v for g in delta for v in g]
    for k,col in enumerate(('win','hp','drinks','cpu','turns','actions')):
        near(fmean(fmean(v[k] for v in g) for g in delta),r[col])
    subs=[s for s in pairs if s['panel']=='AF' and s['arm']==a and s['ref']==b and s['subset'] in ('targets/multi','targets/single')]
    require(len(subs)==2,'strata')
    for field,value in [('battles',len(flat)),('recovered',sum(v[0]>0 for v in flat)),('lost',sum(v[0]<0 for v in flat))]:
        near(value, r[field]);near(value, sum(int(s[field]) for s in subs))
    for s in subs:
        summary.append({k:s[k] for k in ['subset','arm','ref','ancestors','battles','recovered','lost','hp','hp95L','hp95H','win']})
write('strata-parent.csv',summary)
roots=defaultdict(dict)
for r in get("root-data.gz"):
    i,j=map(int,r['id'].split('.'))
    require(i<32 and seeds[i]==r['seed'] and j==r['idx'] and r['arm'] not in roots[i,j],r['id'])
    roots[i,j][r['arm']]=r
require(set(roots)=={(i,j) for i in range(32) for j in range(len(by[i]['Safe']))},'AP/AF keys')
for s in table("roots.csv"):
    if s['ref']!='all':continue
    a=s['arm']
    for k in ('legal','changed','deepMiss','deepAdded','instantMiss','native','high','admitted'):
        near(sum(t[a][k] for t in roots.values()),s[k])
follow=get('followthrough.json')
new={r['key']:r for r in follow['new']}
cases=get('case-data.json')['records']
known={r['id']:len(r['enemy']) for r in cases}
queue=[]
for (i,j),g in sorted(roots.items()):
    key=f'{i}.{j}'
    x,y,p=g['I'],g['II'],g['Safe']
    require(all(v['entry']==p['entry'] for v in g.values()),key)
    flags=[]
    if x['first']!=y['first']:flags.append('I_II_open_diff')
    if y['deepMiss']:flags.append('II_missing_deep_vs_Safe')
    if key in new:
        n=new[key]
        require(y['first']==n['tape'][0] and n['seed']==seeds[i],key)
        require(all(by[i][a][j][1]==n['hp'][a] for a in arms),key)
        flags.append('new_full' if n['path'] else 'new_not_first' if not n['first'] else 'new_prefix')
    queue.append(dict(id=key,seed=seeds[i],idx=j,donor=donors[i],entryHP=p['entry'],enemyCountExampleOnly=known.get(key,''),
      Safe=p['first'],I=x['first'],II=y['first'],IL=g['IL']['first'],IIL=g['IIL']['first'],
      I_hp=by[i]['I'][j][1],II_hp=by[i]['II'][j][1],II_deep_missing=y['deepMiss'],II_deep_added=y['deepAdded'],
      flags='|'.join(flags)))
write("AP-replay-index.csv",queue)
boss=[]
for r in follow['boss']['losses']:
    i,j=r['i'],r['entry']
    require(r['seed']==seeds[i] and all(by[i][a][j][1]==r['outcomes'][a] for a in arms),r)
    boss.append(dict(ancestor=i,seed=seeds[i],idx=j,encounter=r['monster'],**r['outcomes']))
write("boss-loss-examples.csv",boss)
totals=Counter()
for q in queue:
    changed=q['I']!=q['II']; hp_diff=q['I_hp']!=q['II_hp']
    totals['first_diff' if changed else 'first_same']+=1
    if hp_diff:totals['hp_changed_first_diff' if changed else 'hp_changed_first_same']+=1
    if q['II_deep_missing']:totals['missing_deep']+=1
    if q['II_deep_missing'] and not changed:totals['missing_deep_first_same']+=1
counts=dict(inputs=len(manifest),AF_ancestors=len(by),AF_entries=sum(len(g['Safe'])for g in by.values()),
    AF_runs=data['fights']['count'],AP_roots=len(roots),new_lines=len(new),new_first_match=sum(n['first'] for n in new.values()),
    new_full_match=sum(n['path'] for n in new.values()),boss_examples=len(boss),**totals)
print(json.dumps(counts,indent=2))
(OUT/'audit.json').write_text(json.dumps(counts,indent=2)+'\n',encoding='utf8')
