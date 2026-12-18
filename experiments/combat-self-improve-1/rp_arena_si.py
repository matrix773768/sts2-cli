"""One blind natural roster, fixed across dev generations. Independent version lanes."""
from rp_trip_si import *
import rp_ring1 as rr,arena
rr.key=key;rr.Z=Z;rr.safe=safe
def battle(arg):
    phase,item,repeat=arg
    safe(repeat)
    name=arena.unique(item)
    dest=Z/phase/('reverse' if repeat else 'arena')/(name+'.json.gz')
    if dest.exists():
        x=obj(dest);assert x['item']==item;return pin(dest)
    q=arena.load_entry(item);out={};fail={};base=None
    order=item['order'][::-1] if repeat else item['order']
    for n in order:
        try:
            a=arena.battle(q,n)
            root=a['world']['audit_root_public']
            if base==None:base=root
            assert root==base and a['tensor']==arena.nv.LAB.ids[n]
            bad=[r for z in a['info']['b_receipts'] for r in z['samples'] if not r['verified']]
            if bad:fail[n]=[[r.get('status'),r.get('rejected_public_fields')] for r in bad]
            out[n]=a
        except Exception:
            fail[n]=traceback.format_exc()[-1200:]
            print('unresolved',name,n,fail[n][-400:],flush=True)
            setup(tt_si_refs)
    assert out
    return put(dest,dict(item=item,answers=out,issues=fail,order=order))
def launch(refs):
    global tt_si_refs
    tt_si_refs=refs
    setup(refs)
def panel(role,g):
    return role if role!='dev' else ('dev/g%02d'%g)
def measure(role,g=0):
    p=Z/role;phase=panel(role,g);q=Z/phase
    refs=versions(role,g)
    if role=='confirm':assert refs==read(Z/'freeze.json')['refs']
    if role=='dev':assert read(path('main',g)/'gradient.json')['source']==pin(path('main',g)/'learn.json')
    n=16 if role=='pilot' else plan()['dev_per_room' if role=='dev' else 'final_per_room']
    src=p/'trips.json.gz';parent=obj(src)
    assert [s for s,*_ in parent['parents']]==ids()[role][:parent['n']]
    seq=rr.roster(parent,refs,n)
    design=stable(q/'test.json',dict(models=refs,target=n,donors=pin(src),slate=stable(q/'slate.json.gz',seq),size=len(seq)))
    out,timing=runpool([(phase,r,False) for r in seq],battle,launch,(refs,),workers=8,batch=32)
    print(put(q/'arena.json',dict(raw=out,**timing,design=design,n=len(seq)*len(refs),size=sum(x['bytes'] for x in out))))
def reverse(phase):
    p=Z/phase
    f=read(p/'arena.json');order=load(read(p/'test.json')['slate'])
    by={arena.unique(v):r for v,r in zip(order,f['raw'],strict=True)}
    check=[]
    for room in TIERS:
        check.extend(sorted((v for v in order if v['room']==room),key=lambda v:key('reverse',room,v['seed']))[:4])
    assert len(check)==8
    refs=versions(phase)
    answers,t=runpool([(phase,v,True) for v in check],battle,launch,(refs,),workers=4,batch=8,late=True)
    for x,r in zip(check,answers,strict=True):
        a,b=load(by[arena.unique(x)]),load(r)
        assert a['item']==b['item']==x and a['order']==b['order'][::-1] and a['issues']==b['issues']
        assert sorted(a['answers'])==sorted(b['answers'])==sorted(refs)
        for n,c in a['answers'].items():
            v=b['answers'][n];arena.equivalent(c,v)
            assert c['proof']==v['proof'] and c['lanes']==v['lanes']
            assert c['world']['audit_root_public']==v['world']['audit_root_public']
    print(stable(p/'reverse.json',dict(count=8*len(refs),raw=answers,base=pin(p/'arena.json'),**t)))

if __name__=='__main__':
    r=sys.argv[1]
    if sys.argv[-1]=='reverse':reverse(r)
    else:measure(r,int(sys.argv[2]) if len(sys.argv)>2 else 0)
