"""Negative trigger test, deliberately recycle Bash. Separate from completion arms."""
from real1 import *
def prefer(g,s,m,v,j):
    for name in ('Bash','DefendIronclad'):
        for a in v:
            if g.label(a).startswith(name):return a,None
    return (0 if 0 in v else v[0]),None
def main():
    assert pinned(frozen())
    cases1=cases('dev0','build','dev');data=inputs('build',[x['rank']for x in cases1])
    p=Bound(authorized('build')[2]);machine=Wide('w4');out=[];seen=Counter()
    try:
        for r in cases1:
            x=data[r['rank']];p.bind(x);inp=x['request'];item=dict(entry=r['entry']);out.append(item)
            states=[]
            def observe(f,g,s,m,actions):
                for a,idx in actions.items():
                    if not g.label(a).startswith('Bash'):continue
                    before=s[21];assert s[-1]in (0,1)
                    off=tuple(s[:-1])+(0,)
                    price,n,t,d,[(w,y)]=m.step(g,s,a)
                    _,_,_,_,[(_,z)]=m.step(g,off,a)
                    if any(y[3:6]):assert y[21]==z[21]+s[-1]and not y[-1]and not z[-1]
                    states.append((before,s[-1],a))
            try:
                row=walk(p,machine,inp,prefer,Game,observe)
                seq=p(**inp,actions=row['tape']);casts=[]
                for j,x in enumerate(row['states']):
                    if x['label'].startswith('Bash'):
                        assert int(x['state'][-1])==int(not casts)
                        casts.append([j,seq[j]['board']['energy'],seq[j+1].get('board',{}).get('energy')])
                item.update(course=row,casts=casts,alternatives=states)
                seen['count']+=len(casts);seen['repeat']+=max(0,len(casts)-1)
                seen['repeated_entries']+=int(len(casts)>=2)
            except Exception:
                item['error']=traceback.format_exc()[-800:];seen['errors']+=1
                print(item['error'][-260:])
    finally:p.close();machine.close()
    print(len(out),seen,flush=True)
    put1('qa/sown.gz',dict(rows=out,counts=seen))
if __name__=='__main__':main()
