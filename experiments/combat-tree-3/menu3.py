"""Expose the v35p/NNUE5 exact root menu + POR3 continuation, no leaf pruning."""
from env3 import *
def build(tag):
    pins()
    d=OUT/'menu'/tag;d.mkdir(parents=True)
    src=B/'math/net3'
    meta=get(src/'meta.json')
    assert digest(src/'serve.rs')==meta['src']
    for n in ['definitions5','facts5','online5']:
        f=V5/f'{n}.rs'
        assert digest(f)==digest(src/f.name)
        save(d/f.name,f.read_bytes())
    lib=src/'libcombat_math_engine.rlib'
    assert digest(lib)==meta['lib']
    text=one((src/'serve.rs').read_text('utf8'),'"encode5"=>dump5', '''"book3"=>{
            let cfg=Config2::read(&mut x);
            let root=num::<u32>(&mut x)!=0;
            let s=read_state(&mut x);
            let mut q=Search2::blank(&g,s,&net,cfg);
            let id=q.intern(s);
            if let Some(k)=q.price_list(id,root){
                for a in &q.menus[k]{
                    let f=a.f;
                    let c=if root && s.x[CHOICE]==REDRAW{boundary(&g,s,f)}else{f};
                    println!("K {} {} {} {} {} {} {} {} {} {}",f.path,f.len,c.path,c.len,f.spent,f.m.draw,
                        f.m.turn as u8,f.m.state.won()as u8,a.b as i64,price5(&g,f,5)as i64);
                }
                println!("W {} {}",q.data.p.w.edges,q.por.edges);
            }
        },
        "encode5"=>dump5''')
    save(d/'serve.rs',text.encode())
    from build5 import compile5
    cmd=compile5(d,'build',['--cfg','full','--extern','combat_math_engine='+str(lib),'serve.rs','-o','serve.exe'])
    print(save(d/'meta.json',dict(sha=digest(d/'serve.exe'),cmd=cmd,source=digest(d/'serve.rs'),parent=meta['src'])))
@contextmanager
def serve(tag):
    exe=(OUT/'menu'/tag if tag!='net3'else B/'math/net3')/'serve.exe'
    assert digest(exe)==get(exe.parent/'meta.json')['sha']
    with subprocess.Popen([exe,G1],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=weights()))as p:
        try:yield p
        finally:
            if p.poll()is None:p.stdin.close()
            assert p.wait()==0
def weights():return os.pathsep.join(str(B/f'weights/a{i}/model.bin')for i in [51,173])
def req(p,g,s,cmd,params):
    q=(' '.join(map(str,[cmd,*g.code,*g.init,*params,*s]))+'\n').encode()
    p.stdin.write(q);p.stdin.flush();out=defaultdict(list)
    while True:
        line=p.stdout.readline()
        if not line:raise RuntimeError('menu engine')
        a,*v=line.split()
        if a==b'Z':return dict(out)
        out[a.decode()].append(list(map(int,v)))
def cfg(model=0,b=58,flag=0):return [40,3+model*100,7,4,b*1000,0,60000,flag]
def book(p,g,s,root):
    z=req(p,g,s,'book3',[*cfg(),int(root)])
    return [dict(path=unpackword(a,b),commit=unpackword(c,d),cost=h,draw=i,turn=j,win=k,g1=l,math=m)
        for a,b,c,d,h,i,j,k,l,m in z.get('K',[])]
def vine(p,g,s,arm,inspect=False):
    mode,budget={'E':(0,58),'M':(5,50),'m':(6,50)}[arm]
    z=req(p,g,s,'vine',[*cfg(mode,budget,128 if inspect else 0),0,0])
    a=z['D'][0]
    assert not a[22]
    return dict(path=unpackword(a[3],a[4]),ix=a[2],n=a[1],F=z['F'],head=a[:10],L=z.get('L'),M=z.get('M'),steps=a[21],raw=z if inspect else None)
if __name__=='__main__':build(sys.argv[1])
