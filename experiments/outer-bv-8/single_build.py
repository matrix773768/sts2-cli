"""Native single-combat entry for the live ALL96 actor, proof process and independent tape reader."""
from bv import *
CD=ROOT/'combat-diversity-2/main/build'
BASE_DIR=U/'assay'
def inject(t,live,series):
    path=t/'src/outer_build.rs'
    s=path.read_text('utf8')
    draft=(E.with_name('outer-replay-6')/'rp_draft6.rs').read_text('utf8')
    a=draft.index('    if !spec.is_object()')
    b=draft.index('    let items=',a)
    draft=draft[:a]+'''    if spec["domain"]!="bv8" || spec["adjacent"]!=true {return Err("bv8_domain");}
'''+draft[b:]
    draft=od.patch(draft,'v.run.act!=3','it["act"]!=v.run.act')
    draft=draft.replace('fixed-glory-1','bv8')
    key='    let original=driver.environment();'
    s=od.patch(s,key,'''    let (driver,frame,details)=rp6_draft(driver,frame,q)?;
'''+key)
    key='    let start_hp=match q["hp"].as_str() {'
    s=od.patch(s,key,'''    if q["hp"]=="full" {
        for i in (0..rs.potions.len()).rev(){
            if rs.potions[i]!=sts2_core::potions::PotionKind::FairyInABottle {
                rs.remove_potion_from_belt(i);
            }
        }
    }
'''+key)
    s=od.patch(s,'"entry_hp":start_hp,"source":inventory(original,&frame)','"entry_hp":start_hp,"draft":details,"source":inventory(original,&frame)')
    path.write_text(s+'\n'+draft,encoding='utf8')
    env=t/'src/environment.rs'
    k='        let (mut p,a)=Self::pre(q);'
    code=od.patch(env.read_text('utf8'),k,'''        if q["bv8"]==true {
            let src=Self::cd_base(q["origin"].as_u64().unwrap() as u32);
            let driver=crate::entity_input::Driver::from_environment(src);
            let (driver,_,root)=crate::outer_build::prepare(driver,q,&[]).unwrap();
            let mut p=driver.environment().clone();
            assert!(p.rm.phase()==Phase::Combat);
            p.opening=true;
            p.history.clear();
            INFO.with(|v|*v.borrow_mut()=root);
            READY.with(|v|*v.borrow_mut()=Some((q.clone(),p.clone())));
            Self::reset_tap();
            return p
        }
'''+k)
    env.write_text(code,encoding='utf8')
    if not live:return
    if int(series)>=2:
        trace=t/'src/bin/retrace.rs'
        trace.write_text(od.patch(trace.read_text('utf8'),'v.run.act>=2','v.run.act>=1'),encoding='utf8')
    # Keep task A so ordinary C quotes and act-specific controller logic stay on.
    c=t/'src/bin/collect.rs'
    k='let fight_end=(practice || outer_battle) && ended;'
    c.write_text(od.patch(c.read_text('utf8'),k,'let fight_end=(practice || outer_battle || job["bv8_one"]==true) && ended;'),encoding='utf8')
def build(role,series):
    safe()
    live=role=='live'
    name='rep22_act2_1' if live else 'rep22_act2_proof'
    if live:
        prev=load(CO/'build.json');src=CO/'build'/prev['source']
        assert od.inventory(src)==prev['code']
    else:
        ref=load(CD/'active.json')['proofs'][name]
        assert digest(A/ref['path'])==ref['sha256']
        prev=load(CD/f'ready-{name}.json')
        src=CD/prev['dir']
        assert digest(src/'src/environment.rs')==prev['environment']
        base=load(CD/(name+'.json'))['changed']
        roots=od.inventory(src)
        assert set(roots)==set(base) and {k for k in roots if roots[k]!=base[k]}=={'src/environment.rs'}
    root=BASE_DIR/(role+series)
    root.mkdir(parents=True,exist_ok=False)
    t=root/'source'
    origin=od.inventory(src)
    shutil.copytree(src,t)
    inject(t,live,series)
    tree=od.inventory(t)
    diff=sorted(k for k in tree if tree[k]!=origin[k])
    want={'src/environment.rs','src/outer_build.rs'}
    if live:want.add('src/bin/collect.rs')
    if live and int(series)>=2:want.add('src/bin/retrace.rs')
    assert set(diff)==want,diff
    tools=R.parent/'infra3a-tools'
    tool=next((tools/'build-rustup/toolchains').glob('*/bin'))
    dst=BASE_DIR/('target-'+role)
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(dst),
             CARGO_HOME=str(tools/'build-cargo'),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    bins=[name]+(['preflight','retrace'] if live else [])
    args=[tool/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked','--release','-j','5',
          '--features','rep3-probe',*[v for b in bins for v in ('--bin',b)],'--manifest-path',t/'Cargo.toml']
    with (root/'build.log').open('xb') as f:
        subprocess.run(args,check=True,env=env,stdout=f,stderr=subprocess.STDOUT)
    assert od.inventory(src)==origin and od.inventory(t)==tree
    out={}
    for n in bins:
        p=root/(n+'.exe')
        shutil.copyfile(dst/'release'/p.name,p)
        out[n]=dict(path=p.relative_to(A).as_posix(),bytes=p.stat().st_size,sha256=digest(p))
    put(root/'build.json',dict(source=src.relative_to(A).as_posix(),parent=sig(origin),code=tree,changed=diff,bins=out))
    print('compiled',role,series,diff,flush=True)
def main(role,series):
    assert role in ('live','proof') and series.isdigit()
    with mutex(role):build(role,series)
if __name__=='__main__':run(main)
