"""Outcome-blind, paired sampling from RP13B membership.json.gz.
No engine, files created only at explicit output; index is 1-based.
"""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import gzip,hashlib,json,random

PIN='9939fddb4969f1a9599f6d6ba3621cb27b0dd4341bca94e430dd475cd314db70'

def h(*s):
    return hashlib.sha256(json.dumps(s,separators=(',',':'),ensure_ascii=True).encode()).digest()

def paired(items,salt):
    # Match counts exactly in every source x act x 4-floor band x enemy cell.
    # Region is implied only if the enemy is region-specific; audit separately.
    step=lambda r:(r['source'],r['act'],(r['floor']-1)//4,r['enemy'])
    target=Counter(step(r) for r in items[:len(items)//2])
    groups=defaultdict(list)
    for r in items:
        groups[step(r)].append(r)
    priority={i:h('world',salt,i) for i in {r['seed'] for r in items}}
    ids={r['index']:h('row',salt,r['index']) for r in items}
    taken=Counter()
    wide,dense=[],[]
    # Both schedules use identical cell order and within-cell shuffling.
    for cell in sorted(target,key=lambda k:(len(groups[k]),h('cell',salt,k))):
        seq=groups[cell]
        n=target[cell]
        dense.extend(sorted(seq,key=lambda r:(priority[r['seed']],ids[r['index']]))[:n])
        # Re-sort after each round, taking at most one from each least-exposed world.
        remaining=seq[:]
        for _ in range(n):
            j=min(range(len(remaining)),key=lambda i:(taken[remaining[i]['seed']],
                 priority[remaining[i]['seed']],ids[remaining[i]['index']]))
            v=remaining.pop(j)
            wide.append(v)
            taken[v['seed']]+=1
    def flatten(rows):
        assert Counter(step(r) for r in rows)==target
        assert len(set(r['index'] for r in rows))==len(rows)
        worlds=Counter(r['seed'] for r in rows)
        # Same order of strata at every input position in the paired subpools.
        ordered=sorted(rows,key=lambda r:(step(r),ids[r['index']]))
        return dict(indices=[r['index'] for r in ordered],worlds=len(worlds),
            concentration_count=len(rows)**2/sum(n**2 for n in worlds.values()),
            max_density=max(worlds.values()),distinct_builds=len(set(r['build'] for r in rows)),
            distinct_post=len({x for r in rows for x in r['post']}))
    w,d=map(flatten,(wide,dense))
    return dict(salt=salt,wide=w,dense=d,
        shared=len(set(w['indices'])&set(d['indices'])),ratio=w['worlds']/d['worlds'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',nargs='?',type=Path)
    p.add_argument('output',nargs='?',type=Path)
    args=p.parse_args()
    if args.source is None and args.output is None:
        rnd=random.Random(14)
        rows=[dict(seed=i,enemy=str(j%3),source=str(i%2),act=1,floor=j,build=i,post=[j])
              for i in range(100) for j in range(1,9)]
        rnd.shuffle(rows)
        for k,r in enumerate(rows,1):
            r['index']=k
        a=paired(rows,1401)
        assert a==paired(rows,1401) and a['ratio']>1.2
        print('Synthetic pairing passed',a['wide']['worlds'],a['dense']['worlds'])
        return
    if not (args.source and args.output):
        p.error('Supply both source and output')
    if hashlib.sha256(args.source.read_bytes()).hexdigest()!=PIN:
        raise ValueError('incorrect RP13B member list')
    with gzip.open(args.source,'rt',encoding='utf8') as f:
        rows=json.load(f)
    assert len(rows)==23992 and all(i==r['index'] for i,r in enumerate(rows,1))
    assert len({r['seed'] for r in rows})==3253
    plans=[paired(rows,salt) for salt in (1401,1402)]
    for z in plans:
        print(z['salt'],z['wide']['worlds'],z['dense']['worlds'],z['shared'],z['ratio'])
    with args.output.open('x',encoding='utf8') as f:
        json.dump(dict(source_sha256=PIN,plans=plans),f,sort_keys=True,separators=(',',':'))
if __name__=='__main__':
    main()
