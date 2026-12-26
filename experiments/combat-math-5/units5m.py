from ctx5 import *
from native5m import Port
from oracle5m import test_known
import valid3
def units():
    p=Probe('g3');u=Port()
    try:
        rows=[]
        for j,k,at in [(4,'C1',28),(5,'K1',28)]:
            x=read(Z5/f'pairs/{j}.gz')
            row=x['runs'][k]['row']
            part=next(t for t in row['parts']if t['at']==at)
            st=roots3.state(part['root']);q=test_known(u,12,st);m=q['masks']
            assert m['1']['K']['K']==(3 if j==4 else 0)
            if j==4:assert m['0']['K']['K']==0
            for mask,sel in m.items():
                path=[live3.WORDS.index(t)for t in sel['K']['path']]
                a=valid3.witness(p,u,x['inp'],[z['code']for z in row['edges'][:at]]+path,False)
                assert raw(a['log'][at]['z'])==raw(st)and sum(z['paid']for z in a['log'][at:])==sel['K']['K']
                rows.append(dict(kind='FULL tape unit',id=j,state=st,mask=mask,choice=sel['K'],at=at,proof=a))
        for i,(l,r,h,b)in enumerate([(6,12,[3,2,0,0,0,0,0,0,0,0],[1,1,1,0,0,0,0,1,0,0]),
                                     (8,6,[0,4,0,0,0,0,0,1,0,0],[1,0,1,0,0,0,0,0,0,0])]):
            st=((7,l,r,0,0,2,3,0,0,0,0),tuple(h),tuple(b),3,0)
            ans=test_known(u,4,st)
            if i==0:assert set(ans['masks'])==set('0123')
            else:assert {z['death']for z in ans['opt']['K']}=={1,2}
            rows.append(dict(kind='constructed R',state=st,id=i,answer=ans))
        put5('units.gz',rows)
        lite=[]
        for r in rows:
            def vec(x):return ' '.join(map(str,x))if x else ''
            if 'proof'in r:
                choices=[r['choice']];tape=vec(r['proof']['tape'][r['at']:])
            else:
                choices=r['answer']['opt']['K']if r['id']==1 else [v['K']for v in r['answer']['masks'].values()]
                tape=''
            for z in choices:
                g,h,b,e,d=r['state']
                lite.append(dict(kind=r['kind'],id=r['id'],g=vec(g),h=vec(h),b=vec(b),energy=e,block=d,mask=z['death'],
                    path=vec(z['path']),tape=tape,p=z['p'],draw=z['draw'],paid=z['K'],blood=z['blood'],guard=z['guard'],hit=z['hit'],after=vec(z['survivors']),tail=z['tail']))
        table(D5/'UNITS.csv',lite)
        print([(v['id'],v['mask'],v['path'],v['paid'])for v in lite])
    finally:u.close();p.close()
if __name__=='__main__':units()
