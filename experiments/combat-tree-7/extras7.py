"""Separate readback of both supplemental studies. Uses raw totals and joint resampling, no score7 helper."""
from numeric7 import *
def audit():
    pins()
    primary=digest(OUT/'lock.json');plan=get('debit/plan.json');oldplan=get('side/plan.json')
    assert digest(OUT/'debit/plan.json')=='0c53aa6ef64145175c3fc5b1a8353640a4b461b1f07fb4c0e08dec3afe144f3d'
    assert digest(OUT/'side/plan.json')=='b9ae3719f8b6b4aef9150c8f4a8e7e1fad00ea616273ead68459e5200fb8fc1d'
    assert oldplan['authority']==plan['lock']==primary
    assert digest(HOME/'debit7.py')==plan['program'] and digest(HOME/'attribution7.py')==oldplan['locked']
    roster=past('pool.gz');n=plan['n'];total=Counter()
    assert n==1024 and len({u[2]for u in plan['keys']}-{u[2]for u in get('lock.json')['grid']})==1024
    def read(v):
        rows=v['T'];moves=b''.join(r[1].to_bytes(r[2],'little')for r in rows)
        paid=sum(r[3]for r in rows);drinks=sum(a in {82,84,85,86,87,92,94,95,96,97,118,119}for a in moves)
        assert v['B'][0][0]==paid and v['B'][0][1]==1
        total['actions']+=len(moves);total['segments']+=len(rows)
        return paid,moves,drinks,v['wall'],sum(a in {83,91}for a in moves)
    reports=[]
    for mode,src,limit,pairs in [('DEBIT','debit',n,plan['contrasts']),('MODE42','side',512,oldplan['compare'])]:
        items=[];table0=tab(mode+'.csv')
        for j in range(limit):
            k,i=divmod(j,128);r=roster[i]
            x=get(f'{src}/games/{j if src=="debit" else 512+j}.gz')
            if src=='debit':
                assert plan['keys'][j]==[i,k,number('tree7','control-2',r['entry'],k),r['entry']]
                assert (x['ix'],x['i'],x['k'],x['key'])==(j,i,k,plan['keys'][j][2])
                assert set(x['games'])==set(plan['labels'])
            else:
                assert x['ix']==j+512 and oldplan['keys'][j]==get_key(r,i,k+4)
                assert set(x['games'])==set(oldplan['program'])
            y={a:read(v)for a,v in x['games'].items()}
            total[mode]+=len(y)
            if src=='debit':
                assert y['T'][:3]==y['Tc'][:3]and y['T'][4]==y['Tc'][4]
                for a in y:assert y[a][2]==x['games'][a]['B'][0][3]
            items.append(y)
        assert pairs==[[r['arm'],r['base']]for r in table0]
        for r,(a,b)in zip(table0,pairs):
            u=[x[b][0]-x[a][0]for x in items]
            y=[sum(u[j::128])/(limit//128)for j in range(128)]
            lo,hi=ci(y)
            c=dict(mean=sum(u)/limit,low=lo,high=hi,changed=sum(x[b][1]!=x[a][1]for x in items),
                old=sum(x[b][0]for x in items)/limit,new=sum(x[a][0]for x in items)/limit)
            a1,a2,d,s0,s1=('gain','harm','dose_delta','old_ms','new_ms')if src=='debit'else('plus_tapes','minus_tapes','dose','base_ms','ms')
            c[a1]=sum(n>0 for n in u);c[a2]=sum(n<0 for n in u);c[d]=sum(x[a][2]-x[b][2]for x in items)
            c[s0]=sum(x[b][3]for x in items)/limit/1e6;c[s1]=sum(x[a][3]for x in items)/limit/1e6
            for key,t in c.items():require(r[key],t)
            if src=='debit':assert int(r['paid'])==sum(u)
            total['pairs']+=1
            reports.append(dict(study=mode,arm=a,base=b,drop_delta=sum(x[a][4]-x[b][4]for x in items)))
        for r in tab('SIDE-NATIVE.csv') if src=='side'else []:
            games=[get(f'side/native/{i}.gz')['games'] for i in range(32)]
            arm=r['arm'];ys=[q[arm]for q in games]
            for key,amount in dict(paid=sum(v['loss']for v in ys)/32,life=sum(v['settled']for v in ys)/32,
                doses=sum(v['drink']for v in ys),ratio=max(q[arm]['clock']['wall']/q['P']['clock']['wall']for q in games),
                deaths=sum(v['death']for v in ys),steps=sum(len(v['moves'])for v in ys)).items():require(r[key],amount)
            total['side_native']+=len(ys)
    assert total['DEBIT']==get('check/debit.json')['games']==9216 and total['MODE42']==get('check/attribution.json')['games']==3072
    assert total['pairs']==19 and total['side_native']==128
    table('EXTRA-ITEMS.csv',reports)
    print(total);save('check/extras.json',total)
def get_key(r,i,k):
    return [i,k,number('tree7','locked',r['entry'],k),r['master'],r['entry']]
if __name__=='__main__':audit()
