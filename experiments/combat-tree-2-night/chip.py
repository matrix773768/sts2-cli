from devrun import *
from inspect2 import code
def plan(label,mode=5):
    mode=int(mode)
    r=oldrows()['30210'];folder=f'chips/{label}-{mode}'
    with service(label)as h:
        for group in [0,1]:
            for b in [1,15000,60000,100000,240000,600000,1200000]:
                f=f'{folder}/g{group}-{b}.gz'
                cfg=Setup(mode=mode,depth=6,groups=group,fuel=b)
                if not (OUT/f).exists():save(f,quote2(h,r,cfg,33))
                v=get(f);d=decode(v);k=d['j']
                p=sorted((t[-1]/1e9,code(t))for t in v['F'])
                print(group,b,d['m'],d['work'],d['total']//10**6,d['issue'],path(d),code(v['F'][k]),' '.join(str((round(x,3),a))for x,a in p[:2]))
if __name__=='__main__':plan(*sys.argv[1:])
