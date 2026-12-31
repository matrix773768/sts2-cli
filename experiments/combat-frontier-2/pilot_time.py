from trial import *
def timegrid(tag,exe,n,order):
    q=[]
    for h,modes in order:
        for i,a in dev:
            raw=execute(exe,'bench',i,a,15,h,n,modes,namepath(tag,f'cost{h}',i,a))
            data=list(csv.reader(raw.splitlines()))
            for name in modes.split(','):
                d=[r for r in data if r[3]==name]
                assert len(d)==n and all(r[0]=='BENCH'for r in d)
                q.append(dict(i=i,a=a,h=h,mode=name,mean=statistics.mean(int(r[8])*1e-6 for r in d),
                   med=statistics.median(int(r[8])*1e-6 for r in d),wall=statistics.mean(int(r[9])*1e-6 for r in d)))
            print(i,a,h,[round(r['mean'],3)for r in q[-len(modes.split(',')):]],flush=True)
    save(W/f'{tag}-clock.csv',q)
if __name__=='__main__':timegrid('pilot-ts','dev2',10,[(7,'A1,A2,clock,F21'),(12,'F21,F31,F22,F33')])
