"""Fresh natural donors only, never an evaluation arm."""
from co import *
import rp_trip1 as tt,review1 as rv,rp_cascade1 as cascade,paired
tt.Z=Z;tt.safe=safe
def produce(role):
    n=64 if role in ('pilot','dev') else plan()['h']*4
    if role=='confirm':assert (Z/'final.json').is_file()
    seq=[(role,'donor',s,['P0']) for s in ids()[role][:n]]
    dest=Z/role
    order=stable(dest/'donor-design.json.gz',dict(seq=seq,refs={}))
    out,t=runpool(seq,tt.trip,setup,({},),workers=8,batch=32)
    parents=[[k[2],ref,items or [],status=='ok'] for k,(ref,status,items) in zip(seq,out,strict=True)]
    print(put(dest/'trips.json.gz',dict(parents=parents,order=order,n=n,size=sum(r[1]['bytes'] for r in parents),**t)))
def examine(t):
    role,s,ref,listed,ok,hashes=t
    kind='natural' if hashes else 'donor'
    v=cascade.cold((kind,s,ref))
    if not ok:
        assert not listed and v['error']==ref
        return dict(cold=v,issue=load(ref)['failure'],seed=s)
    if hashes:
        report=rv.whole((s,ref,hashes))
    else:
        import rp_collect,rp_eligibility
        x=load(ref);assert s==x['seed'] and x['task']==[role,'donor',s,['P0']]
        rec=x['record'];a=rec['data'];w=a['world'];report=rv.journey(a,'P0',s)
        if x['ok']:
            rp_collect.same(w,paired.TRACE.run(s,w['tape']))
            assert report['status'] in ('Death','Boss2Clear')
        else:
            z,stop=rp_eligibility.recover(x,paired.TRACE);assert stop==x['truncated'] and z==listed
            report['truncated']=stop
        assert listed==[[i,r['room'],r['start'],r['encounter']] for i,r in enumerate(rec['entries'])]
        for i,r in enumerate(rec['entries']):
            assert r['job']['prefix']==w['tape'][:r['start']] and r['job']['seed']==s
            assert any(t['entry']==r['public'] and t['step']==r['start'] for t in w['ov_fights'])
        report['cpu']=x['cpu_ns']/1e9
    report['cold']=v
    return report
def trips(role):
    src=Z/role/'trips.json.gz';x=obj(src);t=load(x['order'])
    refs={}
    assert refs==t['refs'] and [s for s,*_ in x['parents']]==ids()[role][:x['n']]
    hashes={}
    tasks=[(role,s,ref,k,ok,hashes) for s,ref,k,ok in x['parents']]
    out,perf=runpool(tasks,examine,rv.init,(),workers=7,batch=32)
    print(put(Z/role/'verified.json.gz',dict(source=pin(src),rows=out,n=x['n'],hashes=hashes,**perf)))

if __name__=='__main__':
    (produce if len(sys.argv)==2 else trips)(sys.argv[1])
