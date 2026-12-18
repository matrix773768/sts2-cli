"""Fresh process, reverse order and cold weights, same worlds and exact FULL answers."""
from arena import *
def repeat(ref):
    guard(late=True)
    prev=obj(open_pin(ref));item=prev['item'];root=load_entry(item)
    out={}
    for name in reversed(item['order']):
        ans=battle(root,name);src=prev['answers'][name]
        equivalent(ans,src)
        assert ans['lanes']==src['lanes'] and ans['proof']==src['proof']
        assert ans['resource_proof']==src['resource_proof']
        out[name]=ans
    path=R/'repeat'/(unique(item)+'.json.gz')
    if not path.exists():put(path,dict(raw=ref,repeat=out))
    return dict(original=ref,replayed=pin(path),models=len(out),key=unique(item))
def main():
    results=read(R/'played.json');fr=obj(open_pin(results['frozen']));verify_code(read(LOCK)['code'])
    pairs=list(zip(fr['entries'],results['raw'],strict=True))
    panel=[]
    for g in TIERS:
        candidates=[(sig(['CT1-cold',unique(v)]),r) for v,r in pairs if v['room']==g]
        panel.extend([r for _,r in sorted(candidates)[:4]])
    with ProcessPoolExecutor(4,initializer=setup,initargs=(fr['models'],)) as pool:
        records=list(pool.map(repeat,panel))
    emit('replay.json',records)
    print(len(records),sum(q['models'] for q in records),flush=True)
if __name__=='__main__':main()
