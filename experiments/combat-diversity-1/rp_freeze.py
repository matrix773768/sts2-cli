"""Outcome-blind complete permutations, B representatives and budget ladder."""
from cd import *
ARMS6=FOUR+('natural','original')
def code(v):return digest('sample',v)
def ordered(pool,tag):
    pilot=sorted(pool,key=lambda i:digest('pilot',tag,i))[:16]
    other=set(pool)-set(pilot)
    return pilot,sorted(other,key=lambda i:digest('A',tag,i))
def record(r):
    start=time.perf_counter();cpu=time.process_time()
    syn=load(r['groups']);nat=load(r['eligible'])
    sn={i:[p,j] for i,p,j,m in syn};na={u:[p,j] for u,p,j,*rest in nat}
    order=[ordered(sn,'groups'),ordered(na,'natural')]
    ids=defaultdict(list);timing={};counts=[];plans={};detail={}
    for arm in ('open','natural'):
        available=[[i,*m[-1]] for i,p,j,m in syn] if arm=='open' else [[u,h,m] for u,p,j,h,_,m,*_ in nat]
        avoid=set(order[int(arm=='natural')][0])
        for tag in FOCUS:
            key=arm+'-'+tag;t=time.process_time()
            selected=[row for row in available if row[2].get(tag)]
            hs=defaultdict(list)
            for i,h,m in selected:
                if i not in avoid:hs[h].append(i)
            chosen=[min(hs[h],key=lambda i:digest('B-rep',arm,h,i)) for h in sorted(hs,key=lambda h:digest('B-draw',key,h))]
            plans[key]=chosen[:64]
            counts.append(dict(source=arm,mechanism=tag,all=len(available),paired=len(selected),distinct=len({v[1] for v in selected}),
                          eligible_distinct=len(hs),retrieve_cpu=time.process_time()-t))
    keys=set();sample_keys=set()
    for tag,seq in zip(('synthetic','natural'),order):
        for i in sum(seq,[]):
            x,y=streams(tag,i);assert x not in keys and y not in sample_keys
            keys.add(x);sample_keys.add(y)
    print(counts,flush=True)
    return dict(syn={str(i):v for i,v in sn.items()},nat=na,order=order,B=plans,census=counts,seconds=time.perf_counter()-start,cpu=time.process_time()-cpu)
def streams(tag,i):
    # Permutation of indices under an affine map. Synthetic and natural namespaces are disjoint.
    k=i if tag=='synthetic' else 65536+int(i,16)
    return ((k*2654435761+41021813)&4294967295,int(digest('battle',tag,i)[:15],16))
def assignment(arm,i,readers,stage):
    natural=arm not in FOUR
    stream,key=streams('natural' if natural else 'synthetic',i)
    unit=digest('assignment',arm,i)[:20]
    return dict(unit=unit,arm=arm,i=i,loc=readers['nat' if natural else 'syn'][str(i)],stage=stage,search=stream,key=key)
def sequence(f,n,stage):
    pairs=[o[int(stage!='pilot')][:n] for o in f['order']]
    seq=[]
    for g,u in zip(*pairs,strict=True):
        for a in sorted(ARMS6,key=lambda k:digest(stage,'interleave',g,k)):
            seq.append(assignment(a,g if a in FOUR else u,f,stage))
    return seq
def main():
    safe()
    m=read(Z/'roster.json');p=record(m)
    design=dict(version=SALT,roster=pin(Z/'roster.json'),rules=m['rules'],sampler=sha(Path(__file__)),hash='sorted OD1 fields with copies, order hash separately',
        primary='entry pair + native effect on both sides with provenance + C strictly after + FULL settlement, union per battle',
        exhaust='native exhaust pile push to FeelNoPain gain, DarkEmbrace actual draw, AshenStrike uses exact UID still present',
        block='positive source block to Juggernaut damage, BodySlam block-based damage or Barricade prevention; ambiguous mixed stock bounded',
        identity='permanent link ID and no generated ambiguity; report lower bound, later C judged by native hook order',
        B='same entry reused; select unique canonical per cell after pilot, at most 64',
        scales=[2048,1024,512,256],reserve=900,margin=1.25,workers=6,bootstrap=10000,
        failures='retain all issued, no substitutions, unidentified cases unknown',maps=stable(Z/'maps.json.gz',p))
    f=load(design['maps']);pilot=sequence(f,16,'pilot')
    assert len({v['unit'] for v in pilot})==96
    design['pilot']=pilot
    print(put(Z/'design.json',design))
    emit('design.json',dict(lock=pin(Z/'design.json'),**{k:v for k,v in design.items() if k!='pilot'}))
    table('stock.csv',f['census'])
if __name__=='__main__':main()
