"""Post hoc check on other previously seen donors. No incumbent changes."""
from duel2 import *
def panel():
    fam=unlocked()
    ordered={k for k,r,a,s,v in slices(fresh(NAT))if a=='Tree'and abi(r['frame'])==BASE}
    for k in get('south/lock.json')['keys']:
        if k in PILOT:continue
        path='strata57'if k in ('49_5','49_6','60_6')else'south'
        if get(f'{path}/{k}-Tree.gz')['ok']:ordered.add(k)
    c=Counter();result=[]
    for k in sorted(ordered,key=lambda x:tuple(map(int,x.split('_')))):
        r=fam[k];enc=r['prefix']['enc']
        c[enc]+=1
        if r['prefix']['room']=='Boss'or c[enc]<=2:result.append(k)
    assert not set(result)&set(highbank.select()+PILOT)
    return result
def run():trial(panel(),'Open,Pair','duel-compare',script='dueltransfer')
def tableit():log('duel-compare','DUEL-COMPARE')
if __name__=='__main__':globals()[sys.argv[1]]()
