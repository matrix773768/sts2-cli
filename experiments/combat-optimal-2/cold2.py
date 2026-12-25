"""Offline, no asset or runtime reads. Recompile from the light tree and solve."""
from reader2 import *
import tempfile
def compile_local(d,name):
    tool=W/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin'
    opts=[];env=dict(os.environ)
    if (tool/'rustc.exe').is_file():
        rust=str(tool/'rustc.exe')
        env['PATH']=str(tool)+os.pathsep+env['PATH']
        opts=['-C','linker='+str(next(tool.parent.rglob('*gcc.exe')))]
    else:rust='rustc'
    code=(X/'kernel.rs').read_text('utf8')
    if name=='reader':
        code=code[:code.index('fn hands(')]+code[code.index('#[derive(Copy,Clone,Debug,Default,Hash'):code.index('// S0 S1 B0')]+(X/'reverse.rs').read_text('utf8')
    code=code.replace('N:usize=8','N:usize=16')
    src=d/(name+'.rs');src.write_text(code,'utf8')
    exe=d/(name+'.exe')
    subprocess.run([rust,'--edition=2021','-A','warnings','-O','-C','overflow-checks=on',*opts,str(src),'-o',str(exe)],env=env,check=True)
    return subprocess.Popen([exe],stdin=-1,stdout=-1)
def csvrows(name):
    with (D/(name+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def main():
    start=time.monotonic()
    assert __debug__
    rr=csvrows('ROOTS');opens=csvrows('OPENING')
    with tempfile.TemporaryDirectory()as tmp:
        z=DP.__new__(DP);z.p=compile_local(Path(tmp),'solver')
        y=Reverse.__new__(Reverse);y.p=compile_local(Path(tmp),'reader')
        for i,a in cases():
            if '--all'not in sys.argv and i:continue
            rs=[q for q in rr if int(q['i'])==i and int(q['a'])==a]
            t=int(rs[0]['t']);prev=layer(z,i,a,t-1);res=layer(z,i,a,t)
            assert not ok(prev)and ok(res)
            expected={x['root']:x['lower']for x in rs}
            assert len(rs)==len(expected)==len(roots(i))
            assert {k:l for k,(l,u,m)in res['v'].items()}==expected==y.cell(a,roots(i),t)['v']
            lookup={(q['root'],q['hand']):q for q in opens if int(q['i'])==i and q['deck']==DECKS[a]}
            count=0
            for g in roots(i):
                rows,n=draws(a,False,deck(a));v=F(0)
                for h,b,w in rows:
                    r=lookup[rid(g),hand(h)];count+=1
                    l,u,m,k,c,_,menu,_=z.call(0,a,t,g,b,h,3,0,True)
                    assert l==u==r['lower']==r['upper'] and F(r['weight'])==F(w,n)
                    assert set(menu)==set(segments(a,g,h))
                    ties={show(path) for path,(_,left,right)in menu.items()if right==u}
                    assert r['pick'] in ties==set(r['proven'].split('|'))
                    assert not any(left==u!=right for _,left,right in menu.values())
                    v+=w*F(l)/n
                assert v==F(expected[rid(g)])
            assert count==len(lookup)
            print(cell(i,a),t,count,'OK',round(time.monotonic()-start,2),flush=True)
        z.close();y.close()
if __name__=='__main__':main()
