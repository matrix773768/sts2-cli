"""Independent complete runs. Preserve Legacy outside, U5313 fallback and P-A/K2."""
from rp_arena_co import *
import rp_collect,review1 as rv
def roster(role):
    s=TRAIN[0];arms=[('W',96,0),('ALL',96,s),('ALL',32,s)]
    n=8 if role=='demo' else plan()['j']
    return [(role,t,sorted(arms,key=lambda v:key('full',t,v))) for t in ids()[role][:n]]
def run(seed,arms):
    out={}
    for v in arms:
        paired.select(W);nv.LAB.co=v;nv.LAB.extract={}
        a=nv.LAB.evaluation_world(seed,'Adapt')
        a.update(lanes=dict(nv.LAB.calls),network=nv.LAB.ids[W],policy_ns=nv.LAB.policy_ns)
        assert valid(a,W) and a['status'] in ('Death','Boss2Clear'),str(a.get('error'))[-350:]
        rp_collect.same(a['world'],paired.TRACE.run(seed,a['world']['tape']))
        for z in a['world']['search_log']:
            if 'co' in z:
                cfg=z['co'];assert cfg['actor']==v[2] and cfg['limit']==v[1] and z['stats']['steps']<=v[1]
        out[label(v)]=a
    assert len({pair_check(out['W96'],a) for a in out.values()})==1
    return out
def task(t):
    role,s,arms=t;p=Z/role/'games'/f'{s}.gz'
    if p.exists():return pin(p)
    a=run(s,arms)
    return put(p,dict(s=s,arms=a,order=[list(v) for v in arms]))
def verify(item):
    (role,s,arms),ref=item;orig=load(ref);new=run(s,arms[::-1]);assert orig['s']==s
    rows=[]
    for name,b in new.items():
        a=orig['arms'][name];w=a['world'];n=b['world']
        assert a['network']==b['network']==WEIGHT['hash']
        assert set(a['proof'])==set(b['proof'])
        assert all(a['proof'][k]==b['proof'][k] for k in a['proof'] if k not in ('actual_s','outside_s','b_proof_s','c_proof_s'))
        for family in ('b_receipts','c_receipts'):
            assert nv.without_times(a['result'][family])==nv.without_times(b['result'][family])
        assert all(w[k]==n[k] for k in ('tape','settled','ov_end','act2_milestones'))
        assert nv.without_times(w['search_log'])==nv.without_times(n['search_log'])
        row=rv.journey(a,W,s);row['name']=name;row['policy']=a['policy_ns']/1e9
        row['queries']=sum('co' in l for l in w['search_log'])
        assert bool(row['queries'])==bool(row['reached'])
        rows.append(row)
    return dict(seed=s,rows=rows)
def main(role,check):
    p=Z/role;seq=roster(role);refs=models(role)
    design=stable(p/'whole-order.json.gz',dict(seq=seq,refs={str(k):v for k,v in refs.items()}))
    if not check:
        out,t=runpool(seq,task,natural,(refs,),workers=8,batch=16)
        print(put(p/'games.json',dict(design=design,records=out,size=sum(x['bytes'] for x in out),**t)))
    else:
        src=read(p/'games.json');assert src['design']==design
        out,t=runpool(list(zip(seq,src['records'],strict=True)),verify,natural,(refs,),workers=8,batch=16)
        print(put(p/'games-full.json.gz',dict(source=pin(p/'games.json'),rows=out,**t)))
if __name__=='__main__':main(sys.argv[1],len(sys.argv)>2)
