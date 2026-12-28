"""Budgeted verification of a fixed, isolated actor, after computing the optimum.
No bounds, weights or origin identifiers travel to the decision service.
"""
import matron_eval as me
from matron_eval import *
from make2 import b,code,patch

def compile(tag='ml6'):
    d=OUT/tag;d.mkdir(parents=True)
    lib=OUT/'v55c/libcombat_math_engine.rlib'
    x=OUT/'ml5/proof.rs'
    assert pin(x)==get('ml5/proof.json')['code'] and pin(lib)==get('ml5/proof.json')['lib']
    s=code(x)
    s=patch(s,'let mut done=Score::default();','''let mut done=Score::default();
    let mut suspend=Score::default();let mut unresolved=0u128;''')
    s=patch(s,'let (mut before,mut after)=(done,done);','''let mut before=done;before.add(suspend,1);let mut after=before;
        let mut omitted=0;''')
    s=patch(s,'println!("Q {}",write_state(actual(b,st,h,hp,r)));',
            '''let f=now[&((st,bg),h,hp)]*r.n as u128;
                    println!("Q {} {} {}",f*v.w,f*p.den[i+1],write_state(actual(b,st,h,hp,r)));''')
    s=patch(s,'let (m,word)=if mode=="oracle"', '''if mode!="oracle"&&replies[active-1]==0{
                    // No assumption about how the actor would behave there.
                    // Absorb only the upper envelope. No terminal successes.
                    omitted+=1;
                    suspend.w+=w*v.w;suspend.r+=w*v.r;unresolved+=w*p.den[i+1];
                    before.w+=w*v.w;before.r+=w*v.r;
                    after.w+=w*v.w;after.r+=w*v.r;
                    continue
                }
                let (m,word)=if mode=="oracle"''')
    s=patch(s,'if largest>0{println!', '''println!("CLIP {} {omitted} {unresolved} {} {}",i+1,suspend.w,suspend.r);
        if largest>0{println!''')
    s=patch(s,'assert!(now.is_empty() && expected==done);','''assert!(now.is_empty() && expected.w==done.w+suspend.w && expected.r==done.r+suspend.r);
    assert!(done.w+unresolved<=p.den[0]);''')
    save(d/'proof.rs',s.encode())
    b.compile_one(d,'proof',['--extern','combat_math_engine='+str(lib.resolve()),'proof.rs','-o','proof.exe'])
    save(d/'proof.json',dict(code=pin(d/'proof.rs'),exe=pin(d/'proof.exe'),lib=pin(lib),start=sha(root())))

def clip(arm,dst,workers='1',eps='200',cap='100000',base='mat-pass',tag='ml6',check='0'):
    # eps is per million of *opening optimal win probability* per layer.
    # cap limits the number of requests per layer, not an error promise.
    start=time.time()
    cfg,v=expand(arm)
    init=v['initial']
    seen={tuple(v['steps'][row['index']]['s']):row for row in v['calls']}
    exe=OUT/tag/'proof.exe'
    assert pin(exe)==get(tag+'/proof.json')['exe']
    prefix=f'{dst}/{arm}'
    old=f'{base}/{arm}'
    keep(prefix+'/plan.json',dict(host=pin(executable('v50')),info=pin(HOME/'matron_clip.py'),
        cfg=asdict(cfg),oracle=pin(exe),root=sha(root()),arm=arm,base=base,eps=int(eps),cap=int(cap),
        purpose='Fixed policy evaluation. The decision service sees only state, configuration and game.'))
    workers=int(workers)
    with ExitStack()as stack:
        pool=[stack.enter_context(service('v50'))for _ in range(workers)]
        tp=stack.enter_context(ThreadPoolExecutor(workers))
        p=stack.enter_context(subprocess.Popen([exe,'22','walk'],cwd=exe.parent,stdin=-1,stdout=-1))
        def distribute(j):
            return [one(pool[j],cfg,init,seen,ids[k])for k in active[j::workers]]
        p.stdin.write(root());p.stdin.flush()
        ids=[];weight=[];chance=[];turn=0;lines=[]
        omitted=upper=unk=0
        try:
            for binary in p.stdout:
                if binary.startswith(b'Q '):
                    _,u,c,s=binary.rstrip().split(b' ',3)
                    weight.append(int(u));chance.append(int(c));ids.append(s);continue
                line=binary.decode().strip()
                if line.startswith('ISSUE'):
                    _,j,n=line.split();j=int(j);n=int(n)
                    assert n==len(ids) and j==turn+1
                    guard();path=OUT/prefix/f'a{j}.gz';tick=time.time()
                    sh=sha(b'\n'.join(ids));budget=0
                    if j==1:best=sum(weight)
                    order=sorted(range(n),key=lambda k:-weight[k])
                    rest=sum(weight);s=0
                    while s<min(n,int(cap)) and rest>best*int(eps)//1000000:
                        rest-=weight[order[s]];s+=1
                    if path.exists():taken=get(path)['used']
                    elif (OUT/old/f'a{j}.gz').is_file() and not upper:taken=n
                    else:taken=s
                    active=sorted(order[:taken])
                    ys=[None]*n
                    if path.exists() or ((OUT/old/f'a{j}.gz').is_file() and not upper):
                        saved=path.exists()
                        z=get(path if saved else OUT/old/f'a{j}.gz')
                        assert z['id']==sh and len(z['rows'])==n
                        ys=z['rows']
                        assert [i for i,row in enumerate(ys)if row]==active
                        for idx in active[::499]:assert one(pool[0],cfg,init,seen,ids[idx])==ys[idx]
                        if not saved:
                            assert not int(check)
                            save(path,dict(id=sh,rows=ys,used=taken,elapsed=z['elapsed'],shared=old))
                    else:
                        assert not int(check)
                        print(arm,'pricing',j,taken,n,rest/best,'elapsed',round(time.time()-start),flush=True)
                        for a,calls in enumerate(tp.map(distribute,range(workers))):
                            assert len(active[a::workers])==len(calls)
                            for k,y in zip(active[a::workers],calls):ys[k]=y
                        save(path,dict(id=sh,rows=ys,used=taken,elapsed=time.time()-tick,cpu_slots=workers))
                    skipped=order[taken:]
                    omitted=len(skipped)
                    upper+=sum(weight[k]for k in skipped);unk+=sum(chance[k]for k in skipped)
                    turn=j;ids=[];chance=[];weight=[]
                    p.stdin.write((' '.join(str(r[0])if r else '0' for r in ys)+'\n').encode());p.stdin.flush()
                if line.startswith(('F ','A ','G ','CLIP ','FINAL')):
                    if line.startswith(('F ','CLIP ','FINAL')):print(arm,line,flush=True)
                    lines.append(line)
                    if line.startswith('F '):
                        keep(prefix+f'/f{turn}.json',line)
                        if not upper and (OUT/old/f'f{turn}.json').exists():assert get(f'{old}/f{turn}.json')==line
                    if line.startswith('CLIP '):
                        assert list(map(int,line.split()[1:5]))==[turn,omitted,unk,upper]
                    if line.startswith('FINAL'):
                        keep(prefix+'/receipt.json',lines)
            assert p.wait()==0 and lines[-1].startswith('FINAL ')
        finally:
            if p.poll()is None:p.kill()
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
