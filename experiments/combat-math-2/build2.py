"""Compile an isolated, pinned wide kernel. W0 and every challenger include the same timing fix."""
from cm2 import *
one=builder.one
def rules(n):
    text=(M/f'build/{"w8" if n==8 else "w4"}/code.rs').read_text('utf8')
    # Only 1..3 denote Neow's Fury picks. No other class uses this countdown.
    text=one(text,'if act==81{z.x[CHOICE]=0;fan(z);return o}',
     'if act==81{if (1..=3).contains(&s.x[CHOICE]){z.x[D]+=z.x[RAGE]}z.x[CHOICE]=0;fan(z);return o}')
    text=one(text,'if z.x[CHOICE]==0{fan(z)}\n        return o',
     'if z.x[CHOICE]==0{if (1..=3).contains(&s.x[CHOICE]){z.x[D]+=z.x[RAGE]}fan(z)}\n        return o')
    text=one(text,'20=>{exhaust=true;if z.r!=0{z.x[CHOICE]=2+c.up}}',
     '20=>{exhaust=true;if z.r!=0{z.x[CHOICE]=2+c.up;z.x[D]-=z.x[RAGE]}}')
    return text
def generate(opt,n):
    s=rules(n)
    if opt=='base':return s
    from patch2 import tune
    return tune(s,opt)
def build(tag,opt,n):
    path=Z2/'build'/tag;safe()
    text=generate(opt,n)
    path.mkdir(parents=True,exist_ok=False)
    src=path/'code.rs';save(src,text.encode())
    args=read(M/'build/w8/meta.json')['args'][:-3]
    assert hashfile(Path(args[0]))==opening2()['toolchain']
    exe=path/'math.exe'
    args+=[str(src),'-o',str(exe)]
    t=time.monotonic()
    with (path/'log.txt').open('xb')as f:
        r=subprocess.run(args,cwd=path,env=dict(os.environ,PATH=str(Path(args[0]).parent)+os.pathsep+os.environ['PATH']),stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:
        print((path/'log.txt').read_text('utf8',errors='replace')[:1700]);r.check_returncode()
    meta=dict(binary=hashfile(exe),src=hashfile(src),opt=opt,args=args,seconds=time.monotonic()-t,at=now(),
         state_bytes=160,limbs=n,wide=True,source=src2())
    save(path/'meta.json',meta)
    print(tag,meta['seconds'],meta['binary'],flush=True)
if __name__=='__main__':
    for item in sys.argv[1:]:
        tag,opt,n=item.split(':');build(tag,opt,int(n))
