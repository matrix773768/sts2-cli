"""Pre-lock verification of the full wiring, using only the engineering roster."""
from audit7 import *
def preview():
    pins();a=group('pilot');plan=details(66);c=Counter()
    with serve(TAG)as p,old.serve('v35p')as tr,ref()as alt,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6:
        for i,k in [(0,0),(1,2),(7,4),(23,3)]:
            games={};r=a[i];key=limit_key(r,k)
            for name,(opt,b,m) in plan.items():
                if i!=0 and name not in EXT:continue
                v=start(opt,p,r,key,b,m);games[name]=v;validate(name,v,plan[name],c)
                ss=trace(tr,r,key,v)
                h=take(v)
                if h==None:continue
                if source(v)==6:
                    t=inherited(p6,v1,alt,r,ss[h],b,m,v,h,ss)
                else:
                    z=plan7(name,plan[name]);t=confirm(p,v1,alt,r,ss[h],z,b,m,v['J7'][-1],(v,h,ss))
                c['confirmed']+=1;c['legal']+=t['counts']['legal']
            validpairs(games);print(i,c)
    save('check/preview.json',c)
if __name__=='__main__':preview()
