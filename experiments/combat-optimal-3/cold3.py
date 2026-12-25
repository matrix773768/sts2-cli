"""Offline, no asset or runtime reads. Recompile from the light tree and solve."""
from evidence3 import *
from cycleproof import construct,build,roots3,solve
from upper3 import upper
from lower3 import evaluate,code3,source3
import tempfile
def compile_local(d,name):
    tool=W/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin'
    opts=[];env=dict(os.environ)
    if (tool/'rustc.exe').is_file():
        rust=str(tool/'rustc.exe')
        env['PATH']=str(tool)+os.pathsep+env['PATH']
        opts=['-C','linker='+str(next(tool.parent.rglob('*gcc.exe')))]
    else:rust='rustc'
    code=code3()if name=='lb'else source3(name)
    src=d/(name+'.rs');src.write_text(code,'utf8')
    exe=d/(name+'.exe')
    subprocess.run([rust,'--edition=2021','-A','warnings','-O','-C','overflow-checks=on',*opts,str(src),'-o',str(exe)],env=env,check=True)
    return exe
def obj(cls,exe):
    x=cls.__new__(cls);x.p=subprocess.Popen([exe],stdin=-1,stdout=-1)
    return x
def finite(i,a,t,z,y,expected,op):
    v=layer(z,i,a,t)
    assert ok(v)and {k:l for k,(l,u,m)in v['v'].items()}==expected==y.cell(a,roots(i),t)['v']
    for g in roots(i):
        d,n=draws(a,0,deck(a));total=F(0)
        for h,b,w in d:
            x=op[rid(g),hand(h)]
            l,u,m,p,c,st,menu,bits=z.call(0,a,t,g,b,h,3,0,True)
            assert l==u==x['value']and F(w,n)==F(x['weight'])
            assert set(menu)==set(segments(a,g,h))
            assert {show(p)for p,(c,q,v)in menu.items()if v==u}==set(x['proven'].split('|'))
            assert not any(q==l!=v for c,q,v in menu.values())
            total+=F(l)*w/n
        assert total==F(expected[rid(g)])
def stationary(temp,expected,op):
    i,a,t=4,22,10
    z=obj(DP,compile_local(temp,'k17'));layer(z,i,a,t)
    d=build(z,i,a,t,roots3(i,a));v,A,m=solve(d)
    policy={k:(A[k][0]if k in A else d[k][1],str(x))for k,x in v.items()}
    pot=[[list(g),list(b),str(v[k])]for k in A for g,b,h,e,bk in [k]if h is None]
    assert {rid(g):str(v[k])for k in roots3(i,a)for g in [k[0]]}==expected
    assert all(k in A for k in roots3(i,a))
    graph,actions,_=construct(z,policy,d);z.close()
    doc=dict(a=a,graph=graph,op=actions,stationary={k:[x,x,'0']for k,x in expected.items()})
    result=upper(doc)
    for (r,h),row in op.items():
        y=actions[r+'/'+h];assert row['value']==y['value']
        assert set(row['proven'].split('|'))=={show(p)for p,c,l,u in y['menu']if u==y['value']}
    print('proper',result['vertices'],flush=True)
    print('independent backup',evaluate(pot,compile_local(temp,'lb'),False)['counts'],flush=True)
def main():
    assert __debug__
    rr=rows('ROOTS');actions=rows('OPENING');start=time.monotonic()
    with tempfile.TemporaryDirectory()as tmp:
        d=Path(tmp);all_cells='--all'in sys.argv
        ids=cases(True)if all_cells else [(0,j)for j in ([0,1,7,10,19] if '--fuzzy'not in sys.argv else range(32))]
        if not all_cells and '--cycles'in sys.argv:ids.append((4,22))
        z=obj(DP,compile_local(d,'k24'if all_cells else 'k16'));y=obj(Reverse,compile_local(d,'r25'if all_cells else 'r17'))
        for i,a in ids:
            group=[r for r in rr if int(r['i'])==i and int(r['a'])==a]
            expected={r['root']:r['lower']for r in group};t=int(group[0]['t'])
            assert len(group)==len(expected)==len(roots(i))
            op={(r['root'],r['hand']):r for r in actions if int(r['i'])==i and int(r['a'])==a}
            assert len(op)==len(roots(i))*len(draws(a,False,deck(a))[0])
            if t:finite(i,a,t,z,y,expected,op)
            else:stationary(d,expected,op)
            print(i,DECKS[a],len(op),'OK',round(time.monotonic()-start,2),flush=True)
        z.close();y.close()
if __name__=='__main__':main()
