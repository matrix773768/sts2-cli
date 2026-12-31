"""Reprice every real T alternative through the next complete deal only."""
from online import *
from centre import cases,load_q,locations
QREF=W/'refresh'
def build():
    safe();QREF.mkdir(exist_ok=True)
    src=once(text(),'        "test"=>{','''        "menus"=>{
            let mut c=PairActor::new(i,a,end,"D21");
            for line in io::stdin().lock().lines(){
                let t=line.unwrap();
                let mut row=t.split_whitespace();
                let s=pair_state(&row.by_ref().take(30).map(|x|x.parse().unwrap()).collect::<Vec<u8>>());
                for item in row{
                    let k=opening(s,item.parse().unwrap());
                    let mut cost=k.paid as f64;
                    if let Some(g)=consume(8,a,s,k,|t,p|cost+=p*c.pick(t).quote){
                        cost+=c.pre(g,2)
                    }
                    print!("{:.12} {:.12} ",cost,cost+c.one(s,k))
                }
                println!();io::stdout().flush().unwrap()
            }
        },
        "test"=>{''')
    f=QREF/'refresh.rs'
    if not f.exists():f.write_bytes(src.encode())
    assert f.read_bytes()==src.encode()
    env=dict(vars(instrument),ready=safe,W=A,QREF=QREF)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=QREF/'),env)
    if not (QREF/'prefix.exe').exists():env['build']('prefix',f)
    stamp('LOCK-REFRESH',dict(cells=BATCH,focus='same real T menus as CENTRE. All candidate-control differences conditioned on fixed observable state',
        method='TRANSPORT.md',n=66),[f,QREF/'prefix.exe',DOC/'LOCK-TRANSPORT.json',DOC/'TRANSPORT.md'])
def table(a):
    safe()
    code=QREF/'prefix.exe'
    assert digest(code)==read(DOC/'LOCK-REFRESH.json')['hashes'][code.relative_to(R.parent).as_posix()]
    f=QREF/f'{a}.npy'
    if f.with_suffix('.ok').exists():assert read(f.with_suffix('.ok'))['sha']==digest(f);return
    t=time.perf_counter()
    states,idx=cases(a);arr=load_q(a);vals=[];err=0.;mem=0
    with subprocess.Popen([code,'menus','8',str(a),'1.1','0','13','0','D21'],stdin=-1,stdout=-1)as p:
        try:
            for j,seed,(_,_,part,_)in arr:
                z,st=states[j][:2]
                line=(*vector(z,st),*[x[0]for x in part])
                p.stdin.write((' '.join(map(str,line))+'\n').encode());p.stdin.flush()
                v=np.fromstring(p.stdout.readline().decode(),sep=' ').reshape(len(part),2)
                err=max(err,np.max(np.abs(v[:,0]-np.array([r[2]for r in part]))))
                assert err<1e-8
                vals.extend(v[:,1]);mem=max(mem,peak(p));assert mem<5.5e9
                if len(vals)%127<5:safe(False)
        finally:p.stdin.close()
        assert p.wait()==0
    with f.open('xb')as g:np.save(g,np.array(vals))
    dump(f.with_suffix('.ok'),dict(a=a,sha=digest(f),n=len(vals),peak=mem,error=err,elapsed=time.perf_counter()-t))
    print(a,len(vals),mem,round(time.perf_counter()-t,2),err,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    else:
        for a in BATCH[int(sys.argv[1])::int(sys.argv[2])]:
            if now()<HAND:table(a)
