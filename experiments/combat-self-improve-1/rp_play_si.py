"""One native trajectory per root and producer. No choice hook or intervention."""
from si import *
from rp_roots_si import order,request,checkroot,ent
import rp_fight as rt
import arena,gc
def prepare(refs):
    global live
    live=refs
    original=arena.setup
    def boot(_):
        original(refs)
    rt.Z=Z
    inside(rt.Z/'work')
    arena.setup=boot
    rt.setup()
    arena.setup=original
    inside(rt.slot)
    assert arena.nv.LAB.ids[W]==WEIGHT['hash']
    for n,r in refs.items():
        assert arena.tensor_id(arena.nv.LAB.lanes[n].sc.model)==arena.nv.LAB.ids[n]
def process(args):
    mode,g,t,versions=args
    q,_=request(t);v=rt.pre.ask(q)
    assert sig(v)==t['root']
    checkroot(t,v);rt.slot.write_bytes(packed(q));job=rt.job_for(q,v)
    out={}
    for name in versions:
        target=path(mode,g)/'raw'/name/f"{t['entry']}.gz"
        if target.exists():
            old=obj(target)
            assert old['generation']==g and old['root']==t['root']
            if old['a']:assert old['a']['tensor']==arena.nv.LAB.ids[name]
            out[name]=pin(target)
            continue
        faults=[]
        for attempt in range(2):
            tick=rt.meter();arena.nv.last_answer=None
            try:
                a=arena.battle(job,name);w=a['world']
                assert a['certified'] and a['tensor']==arena.nv.LAB.ids[name]
                assert w['audit_root_public']==dict(board=v['opening'],menu=v['legal'],masked=v['mask'],deck=v['entry']['deck'])
                assert not any('ce1' in l for l in w['search_log'])
                assert all(s['verified'] for b in a['info']['b_receipts'] for s in b['samples'])
                break
            except Exception:
                err=traceback.format_exc();br=arena.nv.LAB.bridge
                diag=(br.work/'stderr').read_bytes().decode('utf8','replace')
                z=put(path(mode,g)/'faults'/f"{t['entry']}-{time.time_ns()}.gz",dict(name=name,t=t,partial=arena.nv.last_answer,error=err,stderr=diag))
                print('unresolved',name,z,flush=True);faults.append(z);a=None
                if 'panicked' not in diag and not arena.nv.last_answer:raise
                arena.setup(live)
        out[name]=put(target,dict(generation=g,entry=t['entry'],root=t['root'],a=a,cpu_ns=rt.meter()-tick if a else None,faults=faults))
    return out
def main(mode,num):
    safe();g=int(num);p=path(mode,g);refs=sources(mode,g)
    rows=order(mode,g);seq=[(mode,g,t,sorted(refs,key=lambda n:key('production',t['entry'],n))) for t in rows]
    design=stable(p/'before.json',dict(generation=g,roots=pin(p/'roots.json'),refs=refs,prior=pin(path(mode,g-1)/'learn.json') if g>1 else None,
            permutation=sig([v[3] for v in seq])))
    out,t=runpool(seq,process,prepare,(refs,),workers=8,batch=128 if mode!='pilot' else 32)
    count=sum(map(len,out))
    assert count==len(rows)*len(refs)
    raw=stable(p/'packets.json.gz',out)
    print(put(p/'played.json',dict(design=design,raw=raw,n=count,size=sum(v['bytes'] for r in out for v in r.values()),**t)))
if __name__=='__main__':main(*sys.argv[1:])
