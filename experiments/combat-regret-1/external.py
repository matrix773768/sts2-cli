"""No new-engine calls here. Check public candidates through the original physical-slot oracle,
and cross old depth-specific Bellman certificates against the new state-only ones."""
from aggregate import *
import tools7 as prior7
from copy import deepcopy
def reprice(g,ix,q,z,rr,support):
    rd=Reader(support,rr)
    n=q['n'];arms=q['a']
    sample=z['RC'][-n:]
    sets=[];nt=0
    for j,a in enumerate(arms):
        path0=list(a[19].to_bytes(a[20],'little'))
        fee,d,law=rd.segment(tuple(q['s']),path0)
        assert fee*Q==sample[j][2]
        if sample[j][3]:
            assert len(law)==sample[j][4]and sum(law.values())==d
        sets.append({u:F(w,d)for u,w in law.items()})
        nt+=len(law)
    k=q['idx']
    for j,s in enumerate(sets):
        if not sample[j][3]or not sample[k][3]:continue
        common=sum(min(p,sets[k].get(u,0))for u,p in s.items())
        assert sample[j][9]==int(common*1000000)
    return nt
def check():
    pins();pop=rows('dev');refs=[];pairs=[];flags=Counter()
    with ref()as helper,prior7.serve('g')as p:
        for ix,h in [(0,2),(0,1),(4,1),(5,4),(6,2),(12,5),(15,3),(23,5),(33,4),(6,3),(2,1)]:
            row,qs=read('dev',ix);q=qs[h];r=pop[row['i']];s=q['s']
            z=get(f'directed/{ix}.gz')['results'][h];a=point(q,z)
            mass=reprice('dev',ix,q,z,r,helper)
            flags['physical_states']+=mass;flags['candidates']+=q['n']
            pairs.append(dict(ix=ix,h=h,menu=q['n'],edges=mass))
            rd=Reader(helper,r)
            for b,t,cap in [(12,0,500),(14,1,2200)]:
                v=prior7.band(p,r,s,cap,760,3,b,t,INF,2)
                cnt=prior7.checkband(rd,s,b,t,v)
                lo,hi=v['O7'][0][:2];assert lo<=a['U']and a['L']<=hi
                if hi==lo:flags['closed']+=1
                if lo==hi==a['L']==a['U']:flags['agree']+=1
                refs.append(dict(ix=ix,h=h,b=b,t=t,prior_lo=lo,prior_hi=hi,observed_lo=a['L'],observed_hi=a['U'],stats=cnt))
                flags.update(cnt)
                if hi!=INF and flags['negative']<10:
                    for kind in range(2):
                        bad=deepcopy(v)
                        row=next(k for k in bad['V']if k[0:2]==[b,t]and k[7:]==s)
                        if kind==0:row[2]=255
                        else:row[5]+=1
                        try:prior7.checkband(rd,s,b,t,bad)
                        except (AssertionError,KeyError):flags['negative']+=1
                        else:raise AssertionError('tampered reference accepted')
            print(ix,h,flags['legal'],flags['negative'])
    assert len(refs)==22 and flags['agree']>0 and flags['negative']>=4
    save('qa/external.gz',dict(counters=flags,cross=refs,common=pairs));print(flags)
if __name__=='__main__':check()
