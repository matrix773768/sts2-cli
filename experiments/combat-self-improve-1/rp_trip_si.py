from si import *
import rp_trip1 as tt
tt.Z=Z;tt.safe=safe
def versions(role,g=0):
    mode='pilot' if role in ('pilot','demo') else 'main'
    names={W:WEIGHT['ckpt']};seeds0=seeds(mode)
    if role in ('whole','demo'):
        last=2 if role=='demo' else plan()['g']
        for a in 'FS':
            n=tag(a,last,seeds0[0]);names[n]=done(mode,last)['final'][n]['ref']
    elif role=='dev':
        if g>1:names={}
        names.update({k:v['ref'] for k,v in done(mode,g)['final'].items()})
    else:
        last=2 if role=='pilot' else plan()['g']
        for h in sorted({1,last//2,last}):
            names.update({k:v['ref'] for k,v in done(mode,h)['final'].items()})
    return names
def start(refs):
    global current
    current=refs;setup(refs)
def run(t):
    out=tt.trip(t)
    if out[1]=='error':setup(current)
    return out
def main(role):
    safe();natural=role in ('demo','whole')
    if role=='confirm':assert read(Z/'freeze.json')['refs']==versions(role)
    if role=='whole':assert read(Z/'confirm/test.json')['models']==versions('confirm')
    refs=versions(role) if natural else {}
    kind='natural' if natural else 'donor'
    names=list(refs) if natural else ['P0']
    n={'pilot':64,'demo':16}.get(role)
    if n==None:n=plan()[dict(dev='dev_donors',confirm='confirm_donors',whole='whole_starts')[role]]
    index=ids()[role][:n];assert len(set(index))==n
    seq=[(role,kind,s,sorted(names,key=lambda x:key('trip',s,x))) for s in index]
    prior=stable(Z/role/'trip-order.json.gz',dict(refs=refs,seq=seq))
    out,perf=runpool(seq,run,start,(refs,),batch=16 if role in ('demo','pilot') else 64)
    counts=Counter();parents=[]
    for s,(ref,status,z) in zip(index,out,strict=True):
        counts[status]+=1
        if z!=None:counts.update(set(row[1] for row in z))
        parents.append([s,ref,z or [],status=='ok'])
    print(counts,flush=True)
    print(put(Z/role/'trips.json.gz',dict(parents=parents,order=prior,n=n,counts=counts,size=sum(r[1]['bytes'] for r in parents),**perf)))
    if counts['error']:print('retained technical failures',counts['error'],flush=True)
if __name__=='__main__':main(sys.argv[1])
