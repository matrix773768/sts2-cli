from scope7 import *
def breadth(tag):
    from lock7 import locked
    locked();pins()
    scan=read(Z/f'scan/{tag}.gz')
    ix={r['rank']:r for r in pins()}
    sub=[ix[v['rank']]for v in scan if v['pp'] and not v['blocks']]
    data=actual(sub);out=[]
    with worker7(tag)as u:
        for r in sub:
            g=Game7(data[r['entry']]['f']);poolcheck(u,g)
            s=g.init;a=next(t for t in u.menu(g,s)if ppdrink(s,t))
            witness=[];seen={};t0=clock2(u)
            for i in range(18):
                ids=[65+(i+k)%18 for k in range(3)]
                rank,d,*t=map(int,u.call(g,'offer',s,a,*ids))
                assert d==4896 and u.menu(g,t)==[98,99,100,101]
                for j in range(4):
                    fee,_,_,den,[(w,y)]=u.step(g,t,98+j)
                    assert den==w==1 and fee==0 and y[27]==0
                    k=ids[j]if j<3 else 0
                    assert y[139]==k
                    if k in seen:assert y==seen[k]
                    seen[k]=y
                    if k:
                        v=view7(g,y)
                        assert y[41]and v.data[y[41]-1]==list(powers7().values())[k-65]
                        assert 88 in u.menu(g,y)
                        cost,_,_,total,[(mass,z)]=u.step(g,y,88)
                        assert cost==0 and total==mass==1 and z[21]==y[21]and z[41]==0
                        assert u.menu(g,z)
                    else:assert not y[41]and y[:3]==s[:3]
                    q,rep=u.plan(g,y,2)
                    assert q['path'][0]in u.menu(g,y)
                    witness.append([rank,j,k,sha(raw(list(map(str,y)))),q['path'],q['value'],q['edges'],len(rep)])
            assert len(seen)==19
            out.append(dict(rank=r['rank'],key=sha(raw([r['entry'],r['donor']])),a=a,witness=witness,**cost2(t0,clock2(u))))
    print(len(out),sum(len(v['witness'])for v in out))
    save('breadth.gz',out)
if __name__=='__main__':breadth(sys.argv[1])
