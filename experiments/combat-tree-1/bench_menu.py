"""Post-lock diagnostic. Re-run solo on the same condition. Rotate before
and after and leave all candidate and decision budgets untouched."""
from menus import *
def run(reverse=False):
    checkplan()
    label='speedback' if reverse else 'speed'
    folder=OUT/label;folder.mkdir(exist_ok=True)
    with pair('share') as new,hosts() as h:
        old={a:h[OLD if a in ['G1','E2'] else NARROW if a.startswith('W') else FULL] for a in ARMS_M}
        for a in ARMS_M:
            for u in (old,new):command(u[a],get('old.gz')[0],a,47215)
        for i,r in enumerate(roster()):
            guard()
            salt=number('complete-outer',r['key'],0)
            tar=group(r,0)
            for k in range(len(ARMS_M)):
                a=ARMS_M[(i+k)%len(ARMS_M)]
                f=f"{label}/{r['rank']}-{a}.gz"
                if (OUT/f).exists():continue
                report={}
                for flag in ([(i+k)%2,1-(i+k)%2][::-1] if reverse else [(i+k)%2,1-(i+k)%2]):
                    u=(old,new)[flag][a]
                    cpu0=cpu(u);st=now()
                    v=command(u,r,a,salt)
                    wall=now()-st;process=cpu(u)-cpu0
                    equal(v,tar[a],a,flag)
                    report[['plain','shared'][flag]]=dict(z=v,wall=wall,cpu=process)
                save(f,report)
            print('solo',i,r['rank'],flush=True)
def tab():
    values=[];av=[]
    for i,r in enumerate(roster()):
        rank=r['rank'];m=group(r,0)
        for a in ARMS_M:
            v=get(f'speed/{rank}-{a}.gz')
            rec=dict(room=r['room'],rank=rank,arm=a,first=next(iter(v)),paid=m[a]['paid'])
            for name,d in v.items():
                x=d['z'];equal(x,m[a],a,name=='shared')
                q=describe(dict(paid=x['B'][0][0],won=1,steps=[y[:len(EXTRA)] if a in ['D1','C640'] else y for y in x['D']],
                     ns=x['ns'],wall=d['wall'],cpu=d['cpu']),a)
                for k in ['ms','cpu','generate','net','edges','trunc','calls']:
                    rec[name+'_'+k]=q[k]
            rec['speedup']=rec['plain_ms']/rec['shared_ms']
            values.append(rec)
    for k in ['Normal','Weak']:
        for a in ARMS_M:
            subset=[r for r in values if r['arm']==a and r['room']==k]
            rec=dict(room=k,arm=a,n=len(subset),**{key:mean(z[key] for z in subset) for key in list(subset[0])[5:-1]})
            rec.update(factor=rec['plain_ms']/rec['shared_ms'],med=median(z['speedup'] for z in subset),
                 faster=sum(z['speedup']>1 for z in subset),edge_cut=1-rec['shared_edges']/rec['plain_edges'])
            av.append(rec)
            print(k,a,round(rec['factor'],3),rec['faster'])
    table('SPEED.csv',values);table('SPEED_AVG.csv',av)
def pool_times():
    results=[];av=[]
    for r in roster():
        for a in ARMS_M:
            n=r['rank']
            trial=[get(f'{folder}/{n}-{a}.gz') for folder in ['speed','speedback']]
            assert list(trial[0])==list(trial[1])[::-1]
            rec=dict(room=r['room'],rank=n,arm=a)
            b=group(r,0)[a]
            for z in trial:
                for key in z:equal(z[key]['z'],b,a,key=='shared')
            for name in ['plain','shared']:
                first,last=[v[name] for v in trial]
                rec[name+'_ab']=first['wall']/1e6;rec[name+'_ba']=last['wall']/1e6
                rec[name]=(first['wall']+last['wall'])/2e6
                rec[name+'_cpu']=(first['cpu']+last['cpu'])/2e6
            rec['factor']=rec['plain']/rec['shared']
            results.append(rec)
    for kind in ['Normal','Weak']:
        for a in ARMS_M:
            data=[v for v in results if v['arm']==a and v['room']==kind]
            q=dict(room=kind,arm=a,n=len(data),**{k:mean(z[k] for z in data) for k in list(data[0])[3:-1]})
            q.update(factor=q['plain']/q['shared'],median=median(z['factor'] for z in data),faster=sum(z['factor']>1 for z in data))
            av.append(q)
            print(kind,a,round(q['factor'],3))
    table('SWAP.csv',results);table('SWAP_AVG.csv',av)
if __name__=='__main__':
    if 'reverse' in sys.argv:run(True);pool_times()
    else:run();tab()
