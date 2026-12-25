"""Compile a label-free, multi-fight roster from locally audited bindings."""
import argparse, csv, hashlib, json
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]/'panel'/'fixed-1024.csv'
PIN = '3b37b292a75073e9f24c3e3a7779e1b855ca068a36a13afcc8ef2b1a3e516285'
TIERS = (128,512,1024,2048,4096,8192,16384,32768)
CELLS = [(a,r) for a in ('1','2') for r in ('Weak','Normal','Elite','Boss')]
FIELDS = 'origin world_key j act room enc entry_key source_ref deep_i'.split()
OUT = ['rank'] + FIELDS + ['stratum']

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def digest(key):
    return hashlib.sha256(('panel12-world|'+key).encode()).digest()

def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def plan(path,limit=32768):
    require(limit in TIERS[3:],'unsupported tier')
    require(hashlib.sha256(BASE.read_bytes()).hexdigest()==PIN,'base roster changed')
    base = list(read(BASE))
    deep = {}
    fresh = defaultdict(list)
    pair,keys = set(),set()
    with path.open(encoding='utf-8-sig',newline='') as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames==FIELDS,'use the exact label-free header in PANEL.md')
        for line,r in enumerate(reader,2):
            w,j,k = r['world_key'],r['j'],r['entry_key']
            require(None not in r and all(r[t] and r[t]==r[t].strip() for t in FIELDS[:-1]),f'incomplete row {line}')
            require(j.isascii() and j.isdecimal() and str(int(j))==j,f'invalid j {line}')
            require((r['act'],r['room']) in CELLS,f'unknown cell {line}')
            require((w,j) not in pair and k not in keys,f'duplicate fight {line}')
            pair.add((w,j))
            keys.add(k)
            if r['origin']=='deep1':
                i=r['deep_i']
                require(i and i not in deep,f'duplicate or missing deep_i {line}')
                deep[i]=r
            else:
                require(r['origin']=='od1-fresh' and r['deep_i']=='',f'invalid origin or deep_i {line}')
                fresh[w].append(r)
    require(set(deep)=={r['i'] for r in base},'map every archived DEEP-1 entry once')
    chosen,aliases=[],{}
    for b in base:
        r=deep[b['i']]
        require(all(r[t]==b[t] for t in ('j','act','room','enc')),'base metadata mismatch')
        require(aliases.setdefault(b['ancestor'],r['world_key'])==r['world_key'],'split ancestor')
        chosen.append(dict(r,stratum=b['stratum'],rank=len(chosen)+1))
    require(len(aliases)==len(set(aliases.values())) and not (set(aliases.values()) & fresh.keys()),'world overlap')
    # Same random donor permutation for every cell. Keep all distinct fights
    # per donor while a quota is open, even multiple fights in one room type.
    need=limit//8-128
    cells={c:[] for c in CELLS}
    for w in sorted(fresh,key=lambda v:(digest(v),v)):
        for r in sorted(fresh[w],key=lambda t:hashlib.sha256(t['entry_key'].encode()).digest()):
            bucket=cells[r['act'],r['room']]
            if len(bucket)<need:
                bucket.append(r)
        if all(len(v)==need for v in cells.values()):
            break
    missing={str(c):need-len(v) for c,v in cells.items() if len(v)<need}
    require(not missing,f'shortfall without replacement {missing}')
    for i in range(need):
        for c in CELLS:
            chosen.append(dict(cells[c][i],stratum='L',rank=len(chosen)+1))
    return chosen

def write(dest,rows):
    dest.mkdir(parents=True,exist_ok=False)
    audit={}
    for n in TIERS:
        if n>len(rows):
            break
        block=rows[:n]
        require(Counter((r['act'],r['room']) for r in block)=={c:n//8 for c in CELLS},'bad quotas')
        worlds=Counter(r['world_key'] for r in block)
        name=dest/f'bound-{n}.csv'
        with name.open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=OUT)
            w.writeheader()
            w.writerows(block)
        audit[n]=dict(sha256=hashlib.sha256(name.read_bytes()).hexdigest(),per_cell=n//8,
                      donors=len(worlds),mean=n/len(worlds),max_per_donor=max(worlds.values()),
                      fights_per_donor_hist=dict(sorted(Counter(worlds.values()).items())),
                      sources=dict(Counter(r['origin'] for r in block)),
                      encounters=len({r['enc'] for r in block}))
        print(n,'entries',n//8,'per cell',len(worlds),'donors',round(n/len(worlds),2),'fights/donor')
    # Execution order for a cold run. For upgrades drop cached ranks first.
    with (dest/'replay-order.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=OUT)
        w.writeheader()
        w.writerows(sorted(rows,key=lambda r:(r['world_key'],int(r['j']))))
    (dest/'index.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('pool',type=Path)
    arg.add_argument('dest',type=Path)
    arg.add_argument('--limit',type=int,choices=TIERS[3:],default=32768)
    a=arg.parse_args()
    write(a.dest,plan(a.pool,a.limit))
