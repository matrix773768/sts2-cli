"""Relink only the experiment executable. Always check the archived rlibs."""
from lab import *
from build9 import once
from cost9 import STAMP
def source(key):
    k='src/bin/'+key;p=A4/'source'/k
    assert digest(p)==nine.get('build/a4/inputs.json')['src'][k]
    return p.read_text('utf8')
def get_inputs():
    names='tree9.rs e58.rs kernel9.rs por9.rs nn9.rs nativefacts.rs memory5.inc facts5.rs definitions5.rs online5.rs'.split()
    return {k:source(k)for k in names}
def compile_bin(tag,files):
    verify();guard(True)
    assert tag.isidentifier()
    base=OUT/'bin'/tag
    assert not base.exists()
    base.mkdir(parents=True)
    for k,s in files.items():
        assert Path(k).name==k
        write(base/k,s.encode())
    meta=nine.get('review/a4/meter2/bind.json')
    args=meta['cmd'][:-1];assert args[0]==str(TOOL/'rustc.exe')
    args[args.index('-o')+1]='tree9.exe'
    for k,h in meta['external'].items():
        name,=[x for x in args if x.startswith(k+'=')]
        assert digest(Path(name.split('=',1)[1]))==h
    args+=['tree9.rs']
    t=time.perf_counter()
    p=subprocess.run(args,cwd=base,env=env(),capture_output=True)
    write(base/'log.txt',p.stderr)
    if p.returncode:
        print(p.stderr.decode('utf8',errors='replace')[:2600]);raise RuntimeError(tag)
    info(tag,time.perf_counter()-t,save('bin/'+tag+'/pin.json',dict(exe=digest(base/'tree9.exe'),source={k:digest(base/k)for k in files},args=args,
        parent=meta['external'],model=digest(build9.network()),generator=src_hash())))
def survey():
    v=get_inputs()
    v['tree9.rs']=once(v['tree9.rs'],'mod e58;','mod e58;mod scan;')
    v['kernel9.rs']=once(v['kernel9.rs'],'pub math:u64','pub scan:scan::Probe,pub math:u64')
    s=v['e58.rs']
    s=once(s,'let initial=menu(&p.s);','let initial=menu(&p.s);')
    s=once(s,'let order=por9::choices','w.scan.begin(&p,&view,parent,depth,reach,branch);let order=por9::choices')
    s=once(s,'let y=edge(w,&cur,&op,None,fee)?;', '''let at=Instant::now();
   let y=edge(w,&cur,&op,None,fee)?;
   w.scan.path(&path,ns(at));''')
    s=once(s,'x.select();Ok(x)','x.select();w.scan.end();Ok(x)')
    s=once(s,'let cost=z.pos.spent;', '''self.w.scan.law(&pre,&z.pos,z.law.due,z.law.choices,prob,lane,i,j);
   let cost=z.pos.spent;''')
    s=once(s,'let q=json!({"kind":kind','let q=json!({"scan":t.w.scan.finish(),"kind":kind')
    v['e58.rs']=s
    v['scan.rs']=(HOME/'scan.rs').read_text()
    compile_bin('survey',v)
if __name__=='__main__':survey()
