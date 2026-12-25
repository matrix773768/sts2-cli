"""Standalone reconstruction from the light tree. No production runtime or archive."""
from pair4 import *
from duet4 import *
from cache4 import cached
import tempfile
def build_in(folder,tag):
    exe=folder/(tag+'.exe')
    if exe.exists():return exe
    tool=W/'infra3a-tools/build-rustup/toolchains/stable-x86_64-pc-windows-gnu/bin'
    env=dict(os.environ);args=[]
    if (tool/'rustc.exe').exists():
        env['PATH']=str(tool)+os.pathsep+env['PATH'];rust=str(tool/'rustc.exe')
        args=['-C','linker='+str(next(tool.parent.rglob('*gcc.exe')))]
    else:rust='rustc'
    src=folder/(tag+'.rs')
    code=cached(tag)if tag[0]=='c'else source4(tag)
    src.write_bytes(code.encode())
    subprocess.run([rust,'--edition=2021','-O','-A','warnings','-C','overflow-checks=on',*args,str(src),'-o',str(exe)],env=env,check=True)
    return exe
def engine(cls,exe,a,t):
    z=cls.__new__(cls);z.a=a;z.t=t;z.new=True
    z.p=subprocess.Popen([exe],stdin=-1,stdout=-1)
    return z
def run(folder,i,a,t,target):
    tag='k'+str(width(a,t))
    if i in (7,19):tag='c'+str(width(a,t))
    cold=engine(DP,build_in(folder,tag),a,t)
    scalar=layer(cold,i,a,t)
    cold.close()
    pair=engine(Both,build_in(folder,btag(a,t)),a,t)
    for g in roots(i):
        y,_,_=pair.go(g,deck(a))
        assert scalar['v'][rid(g)][:2]==y
        if target:assert target[rid(g)]==y
        print(i,a,t,rid(g),*y,flush=True)
    pair.close()
    if target:assert set(target)==set(scalar['v'])
    if not target and (D/'DEPTH.csv').exists():
        row=next((r for r in csv.DictReader((D/'DEPTH.csv').open())if (int(r['i']),int(r['a']),int(r['t']))==(i,a,t)),None)
        if row:
            vals=list(scalar['v'].values());n=len(vals)
            assert F(row['L'])==sum(F(x[0])for x in vals)/n and high(row['U'])==sum(high(x[1])for x in vals)/n and high(row['worst'])==gap(scalar)
def local(args):
    i,a=map(int,args[:2])if args else (0,0)
    if len(args)>2:t=int(args[2]);target=None
    else:
        rows=[x for x in csv.DictReader((D/'ROOTS.csv').open())if int(x['i'])==i and int(x['a'])==a]
        assert rows
        t=int(rows[0]['t']);target={x['root']:[x['lower'],x['upper']]for x in rows}
    with tempfile.TemporaryDirectory(prefix='optimal4_')as d:run(Path(d),i,a,t,target)
if __name__=='__main__':local(sys.argv[1:])
