from chip import *
def test(label,values,mode='5',group='0'):
    r=oldrows()['30210']
    with service(label)as h:
        for size in map(int,values.split(',')):
            for b in (30000,120000,520000,1800000):
                cfg=Setup(mode=int(mode),por=size,depth=5,groups=int(group),fuel=b)
                q=f'chipper/{label}-{mode}-{group}-{size}-{b}.gz'
                if not (OUT/q).exists():save(q,quote2(h,r,cfg,32))
                v=get(q);d=decode(v);k=d['j'];order=sorted([(f[-1]/1e9,code(f))for f in v['F']])
                print(size,b,d['total']//10**6,d['issue'],[(round(u,3),x)for u,x in order[:2]],next((j,round(x,3))for j,(x,a)in enumerate(order)if a==[65,70,81]))
if __name__=='__main__':test(*sys.argv[1:])
