"""Alternatives for the combined strategy, never trained on transfer."""
from more2 import *
TAG='v30'
def limb(b=100,m=40,g=4,d=7,w=3):
    return search(w=w,d=d,group=g,cost=b*1000,mode=m)
def versions():
    return {'Verify':limb(m=42),'Gate':limb(m=41),'Guided':limb(m=45),'Round':limb(m=46),'NoExtra':limb(m=47),
            'More':limb(m=48),'Detail':limb(g=8),'Low':limb(24),'Middle':limb(58),'Longer':limb(240),
            'Thick':limb(100,40,4,1,10),'Tree2':limb(100,40,4,2),'Tree3':limb(100,40,4,3)}
def check(label=TAG):
    with service(label)as h,service('v28a')as old:
        tests=[]
        for r in rootset(['5777','30210','163','4658','17986','27010','21450']):
            a=quote2(old,r,selections()['extra'],33)
            v=quote2(h,r,limb(),97)
            assert len(v['R2'])==len(v['U'])
            for k in ['U','L','M','F','V','J2']:assert a[k]==v[k]
            assert all(y[0]==u[0]for u,y in zip(v['U'],v['R2'],strict=True))
            e=quote2(h,r,limb(24),97)
            assert e['U']==v['U'][:len(e['U'])]
            for m in [42,45,46,47,48]:
                q=quote2(h,r,limb(20,m),101)
                for j in range(len(q['M'])):dist2(q,j)
            tests.append([r['rank'],len(e['U']),len(v['U']),v['U'][-1][6:10]])
            print(tests[-1],flush=True)
    save(label+'/checks.json',tests)
def run(tag=TAG):
    spec=get('range1/lock.json')
    collect('range4',tag,versions(),rootset(),spec['how'],7,spec['stream'],prefix=spec['prefix'],skip=spec['skip'])
def report():
    clust2.write('range4',{r['rank']:r['donor']for r in rootset()},['D1','extra'],'CROWN-LIVE',extra=['range0','range2'])
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
