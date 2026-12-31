"""Paired-target pilot under the exact OP4 start distributions."""
from trial import *
devpairs=[(7,0),(8,0),(7,1),(7,4),(8,4),(7,19)]
tests='D00,D10,D11,D21,M21'
def pairhp(i,a):return ['.'.join(r['root'].split('.')[1:3])for r in roots(i,a)]
def rootcost(i,a):
    return [(h,float(F(v['lower'])))for h,v in zip(pairhp(i,a),roots(i,a))]
def readscore(raw,i,a,h):
    prices=dict(rootcost(i,a));result=[]
    for x in csv.reader(raw.splitlines()):
        if x[0]!='SCORE':continue
        vals=dict(zip('arm x y J tail count segments turns bid initial d1 d2 first second simultaneous raw kept tables layers cache memo calls quotes wall cpu'.split(),x[1:],strict=True))
        hp=vals['x']+'.'+vals['y']
        r=prices[hp]
        result.append(dict(i=i,a=a,h=h,**vals,ref=r,R=None if float(vals['tail'])else float(vals['J'])-r))
    assert all(x['R']==None or x['R']>=-1e-6 for x in result)
    return result
def pilot(name='duo1'):
    items=[]
    for i,a in devpairs:
        for op in ('bench','flow'):
            for name0 in [tests]:
                path=namepath(name+'-dev',op,i,a)
                u=pairhp(i,a)[0]
                raw=execute(name,op,i,a,24,13,2 if op=='bench'else 1,name0,path,u)
                if op=='bench':
                    print('bench',i,a,[(r[1],round(int(r[7])/1e6,2))for r in csv.reader(raw.splitlines())if r[4]=='0'],flush=True)
                else:
                    b=readscore(raw,i,a,13)
                    items+=b
                    print('score',i,a,[(x['arm'],round(x['R'],5)if x['R']!=None else x['tail'],x['count'],round(int(x['wall'])/1e9,3))for x in b],flush=True)
    save(W/f'{name}-dev.csv',items)
if __name__=='__main__':pilot(*sys.argv[1:])
