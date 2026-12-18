from trajectory import *
def scan(arg):
    phase,j,p,version=arg
    safe(True);dest=Z/phase/'reading'/version/f'{j:04}.json.gz'
    if dest.exists():
        data=obj(dest);assert data['index']==p;return pin(dest)
    b=load(p);rows=[]
    for ref,c in zip(b['refs'],b['rows'],strict=True):
        entry=extract(verified(ref,c),c)
        entry.update(bundle=ref,proof=p);rows.append(entry)
    return put(dest,dict(index=p,rows=rows))
def main(phase):
    safe(True);p=Z/phase/'verified.json'
    v=sig([sha(D1/'trajectory.py'),sha(D1/'rp_read.py'),sha(C1/'effects.py'),sha(C1/'evidence.py')])[:16]
    blocks=[];counts=Counter()
    with ProcessPoolExecutor(4,initializer=gc.disable) as pool:
        for i,q in enumerate(pool.map(scan,[(phase,j,f,v) for j,f in enumerate(read(p)['parts'])])):
            blocks.append(q);counts.update(r['status'] for r in load(q)['rows'])
            if i%48==0:print(i,counts,flush=True)
    print(put(Z/phase/'analysis.json',dict(version=v,index=pin(p),blocks=blocks,counts=counts)))
if __name__=='__main__':main(sys.argv[1])
