"""Read only. Rebuild the eligible sample counts using the public donor coordinates."""
from audit import Reader
from diversity import *
import gc
def counts():
    if not __debug__:raise RuntimeError("assertions required")
    manifest=read(L/'manifest.json')
    for ref in manifest['ledger'].values():open_pin(ref)
    index=read(Z/'index.json');pool=load(index['groups']);bank=Reader()
    unresolved={(row['id'],row['t']) for row in read(Z/'pricing.json')['checks'] if len(row['offers'])!=1}
    seen=Counter();classes=defaultdict(set);units=Counter();donors=defaultdict(set)
    with np.load(open_pin(index['components'])) as arrays:
        native=arrays['native'];cut=arrays['quarantine']
    for ref in pool['parts']:
        for g in load(ref)['rows']:
            i=g['group'];first=0;prefix=set()
            for off,pay,skip in g['events']:
                src,t,act,f,kind,*_=bank.menu(off)
                if kind==1 and (src,t) in unresolved and not first:first=f
                prefix.add(src)
                if f in (15,16,30) and not first:donors[f].update(prefix)
            assert first==cut[i]
            for j,p in enumerate(g['proposals']):
                for s in p['snaps']:
                    f=s[1];ok=not first or first>f
                    if f!=16:assert bool(native[4*i+j,int(f==30)])==ok
                    if not ok:continue
                    for scope in ['all']+(['main'] if p['arm']==g['main'] else []):
                        k=(f,scope);seen[k]+=1
                        classes[k].add(s[-2])
                    if f==30 and g['main']==p['arm']:units[p['arm']]+=1
    out=[dict(floor=f,pool=s,eligible=seen[f,s],canonical=len(classes[f,s]),sources=len(donors[f]))
         for f,s in sorted(seen)]
    assert sum(row['eligible'] for row in out if row['pool']=='all' and row['floor']!=16)==read(L/'review.json')['valid']
    return dict(floors=out,selected_30=units)
if __name__=='__main__':
    gc.disable();print(counts())
