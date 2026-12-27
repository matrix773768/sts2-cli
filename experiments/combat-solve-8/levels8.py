"""Read printed combat parameters from isolated, legal G3 controls."""
from scope8 import *
import risk7
def collect():
    preflight();bind8()
    earlier=read(math5.J/'generated/levels.gz')['v1']
    names=set(k.rstrip('+')for r in read(Z/'census.gz')if not r['hold']for k in r['deck'])
    names-=set('AscendersBane Slimed Dazed PoorSleep Clumsy Injury Infection'.split())
    ordered=sorted(names)
    seed=risk7.domain('diagnostic')[0]
    q=Probe('g3')
    entries={}
    try:
        for lv in (0,1):
            ls={}
            for n in range(0,len(ordered),6):
                group=ordered[n:n+6]
                inp=risk7.case(seed,'SHRINKER_BEETLE_WEAK',[x+'+'*lv for x in group])
                f,=q(**inp)
                extra=f['deck'][11:]
                assert [c['kind']for c in extra]==group
                for c in extra:
                    ls[c['kind']]=c
            entries[str(lv)]=ls
    finally:q.close()
    matched=[]
    for k in set(entries['1'])&set(earlier):
        assert math5.val(earlier[k])==math5.val(entries['1'][k]),k
        matched.append(k)
    save('printed.gz',dict(levels=entries,seed=seed,checked=sorted(matched)))
    print(len(ordered),len(matched),[k for k,c in entries['1'].items()if not c['level']])
if __name__=='__main__':collect()
