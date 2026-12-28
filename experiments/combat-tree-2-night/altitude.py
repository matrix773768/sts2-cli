from tier2 import *
def run(tag='v16',dst='inland'):
    plan=get('terrace/plan.json')
    tasks=[(r,k)for r in rootset()for k in ['A','P']if get('terrace/'+r['rank']+'-'+k+'.gz')['census']['depth']<2]
    c={a:replace(Setup(**v),fuel=40000000,safety=3000000)for a,v in plan['arms'].items()}
    keep(dst+'/spec.json',dict(exe=pin(executable(tag)),arms={k:asdict(v)for k,v in c.items()},
                jobs=[[r['rank'],a]for r,a in tasks],stage=pin(OUT/'terrace/plan.json')))
    def work(i,j,item):
        r,a=item;x=r['rank'];name=f'{dst}/{x}-{a}.gz'
        if not (OUT/name).exists():
            with service(tag)as h:
                v=folded(h,r,c[a],1)
                old=get('terrace/'+x+'-'+a+'.gz')
                if old['census']['depth']==1:assert v['F']==old['F']
                save(name,v)
                q=v['census']
                print(x,a,q['depth'],q['stop'],q['menus'],q['elapsed']//10**6,flush=True)
    parallel(enumerate(tasks),4,work)
def recap(dst='inland'):
    counts=Counter();out=[]
    for r in rootset():
        x=r['rank']
        for k in ['A','P']:
            f=x+'-'+k+'.gz'
            v=get((dst if (OUT/dst/f).exists()else 'terrace')+'/'+f)
            z=v['census'];d=decode(v)
            labels=assess(x,v)
            first=d['j'];best=z['index']
            counts[(k,r['room'],z['depth'])]+=1
            head=dict(rank=x,room=r['room'],arm=k,larger=int((OUT/dst/f).exists()),accepted=z['depth'],first=first,choice=best,d1Issue=d['issue'],d2Issue=z['stop'],
                wall_ms=z['elapsed']/1e6,menus=z['menus']or d['work'],n1=d['work'],raw=d['raw']+z['raw'],reset=z['refresh'],reuse=z['reuse'],parents=z['parents'])
            if z['depth']==2:
                q=v['Y'][best]
                head.update(D1=d['quote']/1e9,D2=q[1]/1e9,shift=first!=best,reach=q[2]/1e12,terminal=q[3]/1e12,paid=q[4]/1e9,loss1=labels[first],loss2=labels[best],gain=labels[first]-labels[best])
            out.append(head)
    print(counts)
    table('INLAND.csv',out)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
