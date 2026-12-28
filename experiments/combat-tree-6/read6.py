"""Read-only single-key reproduction using the archived binaries. No job or ledger writes."""
from verify6 import *
def one(pos,name):
    z=lock();i,k,key,world,entry=z['grid'][pos];r=get('pool.gz')[i]
    assert name in labels(i,k) and (i,k)==divmod(pos,4)
    q=get(f'math/{pos}.gz');v=q['games'][name];assert q['world']==world and q['entry']==entry
    with serve(TAG)as p,old.serve('v35p')as tr:
        x=execute(p,r,key,name)
        assert x['B']==v['B'] and old.tape(x)==old.tape(v)
        ss=prior.replay(tr,r,key,x)
        assert all(code(s)==t[14]for s,t in zip(ss,x['T'],strict=True))
        print('replay',pos,name,entry,r['enc'],x['B'][0],len(ss))
        arm,var=name.split('-')
        if var not in ('H','P','T'):return
        assert [j[:-1]for j in x.get('J',[])]==[j[:-1]for j in v.get('J',[])]
        for j in x.get('J',[]):
            if j[4]==1:
                with ref()as alt:
                    stats,y,keys,graph=attest(p,alt,r,ss[j[0]],PROGRAM[var],arm,j)
                    replayed(x,ss,j[0],keys,graph)
                    print('verified',j[0],stats)
            elif j[4]:print('estimate',j[0],j[2],j[3])
if __name__=='__main__':
    n=int(sys.argv[1]);assert 0<=n<512
    one(n,sys.argv[2])
