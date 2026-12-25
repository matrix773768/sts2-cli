from plan4 import *
import multiprocessing as mp
def curve(i,a,tag='global'):
    return K/tag/cell(i,a)
def steps(i,a):
    return [3,5,7,8,9,10,11,12,13,14,15,16,18,20,22,24,26,28,30,32]
def cap(a,t):
    return (720720*scale(a))**t*100000<2**1536
def loadpath(i,a,tag='global'):
    return [read(p)for p in sorted(curve(i,a,tag).glob('d*.json'))]
def gap(r):
    return max((math.inf if u=='inf'else F(u)-F(l))for l,u,m in r['v'].values())
def compute(i,a):
    folder=curve(i,a)
    if (folder/'stop.json').exists():return
    reason='depth'
    for t in steps(i,a):
        f=folder/f'd{t:02}.json'
        if not cap(a,t):reason='width';break
        if f.exists():y=read(f)
        else:
            guard(11e9)
            z=DP('k'+str(width(a,t)))
            y=layer(z,i,a,t);z.close()
            put(f,dict(y,i=i,a=a,engine='k'+str(width(a,t)),at=now()))
        if not gap(y):reason='equal';break
        if y['peak']>6.5e9 or y['stats'][9]>4000000:reason='memory';break
    put(folder/'stop.json',dict(reason=reason,t=y['t'],at=now()))
    print(cell(i,a),y['t'],reason,float(gap(y)),round(y['peak']/1e6),now(),flush=True)
def jobs(tag):
    if tag=='new':return [(i,a)for i in (0,4)for a in [0,1,4,2]+g4[4:]if (i,a)in cases()]
    if tag=='anchor':return [(7,a)for a in [0,1,4,2,7,10,22]]
    if tag=='sea':return [(19,a)for a in [0,1,4,2,7,10,22]]
    if tag=='extra':return [(7,a)for a in g4[7:]]
    return [(i,a)for i,a in cases()if not(curve(i,a)/'stop.json').exists()]
if __name__=='__main__':
    with mp.Pool(int(sys.argv[2]),maxtasksperchild=3)as p:p.starmap(compute,jobs(sys.argv[1]),chunksize=1)
