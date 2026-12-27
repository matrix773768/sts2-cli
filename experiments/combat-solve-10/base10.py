"""Isolated SOLVE-10 adapter. The SOLVE-9 modules are imported read-only."""
from guard10 import HERE,ROOT,OUT
import sys,subprocess,time,json,os,hashlib,gzip
from pathlib import Path
from collections import Counter,defaultdict
S9=HERE.parent/'combat-solve-9'
D9=ROOT/'docs/combat-solve-9'
Z9=OUT.parents[1]/'combat-solve-9/run01'
DOC=ROOT/'docs/combat-solve-10'
EXE=OUT/'target/release/solve-ten.exe'
sys.path.insert(1,str(S9))
import common9 as c
c.OUT,c.DOC,c.EXE=OUT,DOC,EXE
from common9 import authorized,access,hashfile,raw,Z,D,frames,read,key,libs,final_admit8,bind8,worker8,load,store,csvread,table,sha,inputs,eligible,verify_all
import battle9 as b
assert b.OUT==OUT and b.EXE==EXE and b.DOC==DOC
def owners():
    old={q['donor']for q in csvread(D/'FINAL-CERT.csv')}
    for n in ('TEST','EXTRA'):
        old.update(v['donor']for v in load(D9/(n+'-LOCK.json'))['sample'][1:])
    assert len(old)==271
    return old
def donor(row):return sha(row['donor'].encode())[:16]
def bucket(tag,n,w,taken):
    assert hashfile(D/'SCOPE.csv')==read(D/'DOMAIN.json')['data']
    admitted={v['rank']for v in csvread(D/'SCOPE.csv')if v['menu']=='1'}-{'5786','24978','24986'}
    groups=defaultdict(list)
    for r in authorized():
        if r['rank']in admitted:groups[r['room'],r['enc']].append(r)
    picked=[]
    for j in range(max(n,w)):
        for (room,enc),items in sorted(groups.items()):
            if j>=(n if room=='Normal'else w):continue
            choices=[v for v in items if donor(v)not in taken]
            if not choices:continue
            t=min(choices,key=lambda v:sha(raw([tag,j,key(v)])))
            picked.append(t['rank']);taken.add(donor(t))
    return picked
def info(rows):
    return [dict(rank=x['rank'],donor=donor(x),room=x['room'],enemy=x['enc'],key=key(x)) for x in rows]
def get(ids):
    pool={x['rank']:x for x in authorized()}
    data=[pool[k]for k in ids]
    assert not set(ids)&{'5786','24978','24986'}
    return data
def roots(label):
    return load('admission/'+label+'.json')
def solve(h,mode,g,s,params):
    msg=' '.join(map(str,[mode,*g.code,*s,*params]))
    h.stdin.write(msg+'\n');h.stdin.flush()
    rows=[]
    while True:
        line=h.stdout.readline()
        if not line:raise RuntimeError('solver exit')
        if line.strip()=='end':break
        name,*tail=line.split()
        rows.append((name,tuple(map(int,tail))))
    return rows
