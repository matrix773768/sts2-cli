"""Price all five public observations of each INKLETS line. Identify the revealed type by hand count."""
from study import *
from measure import hp
def hand(y,j):return (y[0]>>(j*8))&255
def run():
    lock();ix=189;h=2;x,qs=read('panel',ix);q=qs[h];r=rows('panel')[x['i']]
    assert r['enc']=='INKLETS_NORMAL'and r['code'][1]==11
    z=get('cases/full/189.gz');out=[];details=[]
    labels={0:'Strike',1:'Defend',4:'PommelStrike',6:'BattleTrance',7:'NimbleDefend+'}
    with serve('b')as p,ref()as alt:
        rd=Reader(alt,r)
        for route in (z['old'][q['idx']],z['winners'][0]):
            paid,d,law=rd.segment(tuple(q['s']),route);total=F();n=len(z['all']);idx=[b[0]for b in z['all']].index(route)
            assert not paid and d==8 and len(law)==5
            for y,w in law.items():
                new=[j for j in range(11) if hand(y,j)>hand(q['s'],j)-sum((m-1)//4==j for m in route)]
                assert len(new)==1
                menu=rd.menu(y)
                rec=dict(n=len(menu),idx=0,s=list(y),a=[[0]*19+[a,1] for a in menu])
                v=solve(p,r,rec,MILLION,1,1200)
                c=v['RC'][-len(menu):];L=v['RS'][-1][3];U=min([v['RS'][-1][4]]+[row[6]for row in c])
                best=[u for u,b in zip(menu,c)if b[6]==U]
                print(route,new,w,L/Q,hp(U),best)
                out.append(dict(first=' '.join(map(str,route)),draw=labels[new[0]],weight=w,den=d,hp_left=y[3],hp_right=y[4],
                        energy=y[21],lo=L/Q,hi=hp(U),best_first=' '.join(map(str,best))))
                details.append(dict(route=route,draw=new,law=w,state=y,legal=menu,cert=v))
                total+=F(L*w,d)
            root=z['solutions']['RC'][-n+idx]
            assert total<=root[6]
            print('reconstructed',str(total/Q),root[5]/Q,hp(root[6]))
    table('INKLETS.csv',out);save('cases/ink.gz',details)
if __name__=='__main__':run()
