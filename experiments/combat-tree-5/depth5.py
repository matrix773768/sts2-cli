from play5 import *
def deeper():
    pins()
    with serve()as p:
        for i in range(12):
            d=get(f'pilot/dev/{i}.gz')['games'];b=d['B']
            r=group('dev')[i];roots=old.roots(get(f'pilot/base/{i}.gz')['v'])
            res={}
            for bit in [4,2]:
                h=first(b,bit)
                if h==None or str(h)in res:continue
                y=band(p,r,roots[h]['s'],6)
                print(i,h,[(j[1],round(j[20]/Q,3),round(j[21]/Q,3)if j[21]!=INF else 'inf',round(j[25]/1e6))for j in y['R']])
                res[str(h)]=y
            save(f'pilot/depth/{i}.gz',res)
if __name__=='__main__':deeper()
