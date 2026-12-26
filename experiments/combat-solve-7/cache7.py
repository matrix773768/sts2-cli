"""A compact commuting root with an actual transposition and no budget cuts."""
from lock7 import *
def run():
    locked();r=chosen7()[17];g=Game7(actual([r])[r['entry']]['f'])
    urow=[];short=[]
    with worker7('b1')as u:
        t=list(g.init);i=g.names.index('StrikeIronclad');j=g.names.index('DefendIronclad')
        t[:3]=[(1<<(8*i))+(1<<(8*j)),3<<(8*i),0];t[3]=15;t[29]=t[161]=t[158]=t[167]=0
        for lane in [None,164,159]:
            y=t[:]
            if lane:y[lane]=1 if lane==164 else 6
            moves=u.menu(g,y);arms=[]
            for a,b in [(1+4*i,1+4*j),(1+4*j,1+4*i)]:
                _,_,_,_,[(_,v)]=u.step(g,y,a)
                _,_,_,_,[(_,x)]=u.step(g,v,b)
                arms.append(x)
            assert arms[0]==arms[1]and moves==u.menu(g,y)
            for mode in [0,2,3]:
                q,rep=u.plan(g,y,mode)
                short.append([lane,mode,q['hits'],q['edges'],q['truncated'],q['path'],q['value']])
                urow.append(dict(lane=lane,mode=mode,q=q,events=u.events[-1],mass=[list(map(str,v))for v in rep]))
    print(short)
    save('cache.gz',urow)
if __name__=='__main__':run()
