"""Nonlinear fixed basis, followed by a learned linear residual head.
No assigned outcomes, private identity, game future or rollouts are features.
"""
import numpy as np
def design(h):
    l,r,b,c,p,m,i=h
    if p is None:return None
    hp,e,shield,hit,foe,num,atk,defend,draw,boost,free,strength,dex,n,discard,top,stock=p['x']
    prices=sorted(t[2]for t in m)
    spread=(prices[1]-b if len(m)>1 else 0.)
    gap=hit-defend
    items=[1.,hp/60,e/3,shield/12,hit/20,foe/200,num/3,atk/26,defend/20,draw/2,
           boost/2,free/3,strength/5,dex/4,n/5,discard/10,top/2,stock/10,
           min(30,spread)/15,len(m)/3,len(m[i][0])/4,float(m[i][4]),float(m[i][5]),
           m[i][6]/10,min(2.,c/8.),float(gap>0),float(hit>=hp),float(atk>=foe),float(e==0),
           max(0.,foe-atk)/100,max(0.,gap)/16,float(foe<=35),max(0,hp-b)/40,
           min(25,max(0.,b-hp))/25,float(b==0),min(b/10,2),max(b-175,0)/20,b/90]
    x=np.clip(items,-4,4)
    return np.r_[x,x[1:-1]**2*.3,x[1:-1]*x[-1],x[1:-1]*max(x[-1]-1.,0.),x[1:-1]*x[21]]
def pred(v,coef):
    if v[4] is None:return 0.
    return max(-v[2],min(128.+v[4]['x'][0]-v[2],float(design(v)@coef)))
