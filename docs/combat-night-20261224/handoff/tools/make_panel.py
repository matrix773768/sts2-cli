"""Build nested DEEP-1 development rosters without exposing policy outcomes."""
import argparse, csv, gzip, hashlib, json
from collections import Counter
from pathlib import Path

PIN = '9c34575ca6c810dfd0d982610895d66e63079de0c128ff0c33737cb27f48a601'
FIELDS = ['i','ancestor','j','act','room','stratum','enc']
ROOMS = ('Weak','Normal','Elite','Boss')
def check(ok, msg):
    if not ok: raise ValueError(msg)
def order(i):
    return hashlib.sha256(f'fixed-v1.1|deep-1|{i}'.encode()).digest()
def build(path):
    buf=path.read_bytes()
    check(hashlib.sha256(buf).hexdigest()==PIN,'paired.gz differs from DEEP-1 archive')
    rows=[{k:r[k] for k in FIELDS} for r in json.loads(gzip.decompress(buf))['fight']]
    check(len(rows)==len({r['i'] for r in rows})==len({(r['ancestor'],r['j']) for r in rows})==1024,'non-unique identity')
    groups=[(a,k) for a in (1,2) for k in ROOMS]
    pool={(a,k,s):[r for r in rows if (r['act'],r['room'],r['stratum'])==(a,k,s)] for a,k in groups for s in 'LP'}
    check(all(len(v)==64 for v in pool.values()),'unbalanced source')
    hits=Counter()
    seen=Counter()
    sizes=Counter((r['act'],r['room'],r['stratum'],r['enc']) for r in rows)
    chosen=[]
    for t in range(64):
        for a,k in groups:
            for s in ('LP' if t%2==0 else 'PL'):
                g=(a,k,s)
                def priority(r):
                    e=r['enc']
                    h=hits[a,k,e]
                    deficit=(t+1)*sizes[a,k,s,e]-64*hits[a,k,s,e]
                    return (h>0,-deficit,seen[r['ancestor']],order(r['i']))
                r=min(pool[g],key=priority)
                pool[g].remove(r)
                seen[r['ancestor']]+=1
                hits[a,k,r['enc']]+=1
                hits[a,k,s,r['enc']]+=1
                chosen.append(dict(rank=len(chosen)+1,**r))
    check(len({r['enc'] for r in chosen[:512]})==62,'coverage')
    return chosen
def save(dest,rows):
    dest.mkdir(exist_ok=False,parents=True)
    for n in (128,512,1024):
        block=rows[:n]
        with (dest/f'fixed-{n}.csv').open('x',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=['rank']+FIELDS)
            w.writeheader()
            w.writerows(block)
        print(n,'entries',len({r['ancestor'] for r in block}),'ancestors',len({r['enc'] for r in block}),'encounters')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paired',type=Path)
    parser.add_argument('dest',type=Path,help='new directory')
    args=parser.parse_args()
    save(args.dest,build(args.paired))
