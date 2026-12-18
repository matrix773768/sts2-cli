"""Verification after chunk publication. Includes synthetic, no-step pre-room serialization."""
from audit import *
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():
    global rdr
    gc.disable();rdr=Reader()
def check(ref,offset,expected):
    groups=load(ref)['rows'];c=Counter();wires=[];keys=[]
    assert len(groups)==len(expected)
    for j,g in enumerate(groups):
        assert g['group']==j+offset and g['main']==expected[j]
        assert [r['arm'] for r in g['proposals']]==list(ARMS)
        menus=rdr.roll(g)
        for p in g['proposals']:
            c.update(rdr.check(g,p,menus))
            for s in p['snaps']:
                if s[1]==16:continue
                wires.append(s);keys.append([g['group'],p['arm'],s[1]])
    issues,digest=rdr.gate(wires)
    return dict(source=ref,n=len(groups),ops=c['steps'],attempt=len(wires),issues=[[keys[i],msg] for i,msg in issues],response=digest)
def part(arg):
    stage,j,ref,roles0=arg
    safe();dest=Z/(stage+'-audit')/sha(D/'audit.py')[:8]/f'{j:04}.json'
    if dest.exists():
        assert read(dest)['source']==ref
        return pin(dest)
    return put(dest,check(ref,j*512,roles0))
def main(stage):
    safe();meta=read(Z/(stage+'.json'));n=load(meta['lock'])['n'];assign=roles(n)
    assert sig(assign)==load(meta['lock'])['assignment']
    if stage=='pilot':
        probe=Reader()
        tests=negative(probe,load(meta['parts'][0])['rows'][:32])
        print('rejected',tests,flush=True)
    else:tests=read(Z/'pilot-test.json')['negative']
    refs=[];totals=Counter();issues=[];tm=time.perf_counter()
    with ProcessPoolExecutor(min(5,len(meta['parts'])),initializer=setup) as pool:
        for i,ref in enumerate(pool.map(part,[(stage,j,r,assign[j*512:(j+1)*512]) for j,r in enumerate(meta['parts'])]),1):
            res=load(ref);refs.append(ref)
            for k in ('n','ops','attempt'):totals[k]+=res[k]
            issues.extend(res['issues'])
            if i%16==0 or i==1:print(i,totals,len(issues),round(time.perf_counter()-tm,2),free(),flush=True)
    assert totals['n']==n and totals['attempt']==8*n
    print(totals,len(issues),dump(Z/(stage+'-test.json'),dict(parts=refs,ok=True,counts=totals,
                     negative=tests,issues=issues,code=sha(D/'audit.py'))))
if __name__=='__main__':main(sys.argv[1])
