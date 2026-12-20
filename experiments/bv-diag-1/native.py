"""Overlay only the entry path on the two pinned BV8 trees."""
from base import *
HOOK=r'''
thread_local! {
    pub(crate) static DIAG:std::cell::RefCell<Option<CdValue>>=const{std::cell::RefCell::new(None)};
}
pub(crate) fn diag_before(rs:&mut sts2_core::runstate::RunState,act:u8){
    if let Some(q)=DIAG.with(|v|v.borrow_mut().take()){
        od_before(rs,act);
        assert_eq!(act,2);
        assert_eq!(q["enc"],rs.generated_rooms[1].boss_id);
        if q["original"]!=true {
            if q["hp"]=="full" {
                for i in (0..rs.potions.len()).rev(){
                    if rs.potions[i]!=sts2_core::potions::PotionKind::FairyInABottle {
                        rs.remove_potion_from_belt(i);
                    }
                }
                rs.current_hp=rs.max_hp;
            }else{assert_eq!(q["hp"],"actual");}
            rs.rng=RunRngSet::new_for(rs.game_version,q["key"].as_u64().unwrap());
        }
    }
}
'''
BOSS=r'''
    if let Some(edge)=q["edge"].as_u64(){
        assert_eq!(requested_act,2);
        assert!(frame.view().combat.is_none());
        let mut source=inventory(driver.environment(),&frame);
        crate::environment::od_begin(false);
        crate::environment::DIAG.with(|v|assert!(v.borrow_mut().replace(q.clone()).is_none()));
        let (driver,start)=replay(driver,&[json!(edge)])?;
        let row=crate::environment::od_take().ok_or("no_boss_boundary")?;
        for k in ["hp","max","gold","floor","belt","act","potions","boss"]{source[k]=row[k].clone();}
        source["potion_slots"]=row["slots"].clone();
        source["native_counters"]=row["counts"].clone();
        let cards=row["deck"].as_array().unwrap();
        source["deck"]=json!(cards.iter().map(|x|&x[1]).collect::<Vec<_>>());
        source["instances"]=json!(cards.iter().map(|x|&x[0]).collect::<Vec<_>>());
        let hp=&source[if q["hp"]=="full" {"max"} else {"hp"}];
        let actual=driver.environment().encounter().unwrap();
        assert_eq!(actual.0,q["enc"]);
        let root=json!({"entry_hp":hp,"source":source,"boundary":row,
          "entered":inventory(driver.environment(),&start),"initial":public_frame(&start),
          "encounter":actual.0,"room":actual.1});
        return Ok((driver,start,root))
    }
'''
DONOR=r'''
        if j==1 && spec["donor"].is_number(){
            let donor=spec["donor"].as_u64().unwrap() as u32;
            driver=Driver::from_environment(Environment::cd_base(donor));
            step=0;
        }
'''
def overlay(t):
    src=t/'src'
    env=src/'environment.rs'
    s=od.patch(env.read_text('utf8'),'    fn cd_base(', '    pub(crate) fn cd_base(')
    env.write_text(s+'\n'+(D.with_name('outer-deploy-1')/'entrance.rs').read_text('utf8')+HOOK,'utf8')
    f=src/'setup.rs'
    key='    let pct = hp_floor(0);'
    f.write_text(od.patch(f.read_text('utf8'),key,key+'''
    if room==RoomType::Boss {crate::environment::diag_before(rs,act);}'''),'utf8')
    f=src/'outer_build.rs'
    key='    let (driver,frame,details)=rp6_draft(driver,frame,q)?;'
    s=od.patch(f.read_text('utf8'),key,BOSS+key)
    k='        if j>0 {(driver,frame)=replay(driver,gap)?;}'
    s=od.patch(s,k,DONOR+k)
    s=od.patch(s,'n==0 || v.menu.len()!=n+1','n!=3 || v.menu.len()!=n+1')
    f.write_text(s,'utf8')
def build(role,series):
    src=U/'assay'/role/'source'
    owner=load(src.parent/'build.json')
    origin=od.inventory(src)
    assert origin==owner['code']
    root=W/'native'/series/role
    root.mkdir(parents=True)
    t=root/'source'
    shutil.copytree(src,t)
    overlay(t)
    tree=od.inventory(t)
    diff=sorted(k for k in tree if tree[k]!=origin[k])
    assert diff==['src/environment.rs','src/outer_build.rs','src/setup.rs']
    tools=R.parent/'infra3a-tools'
    tool=next((tools/'build-rustup/toolchains').glob('*/bin'))
    dst=root.parent/('target-'+role)
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(dst),
             CARGO_HOME=str(tools/'build-cargo'),TMP=str(root),TEMP=str(root),
             CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    args=[tool/'cargo.exe','--config',tools/'local.toml','build','--offline','--locked','--release','-j','5',
          '--features','rep3-probe',*[v for b in owner['bins'] for v in ('--bin',b)],'--manifest-path',t/'Cargo.toml']
    with (root/'build.log').open('xb') as f:
        subprocess.run(args,check=True,env=env,stdout=f,stderr=subprocess.STDOUT)
    assert od.inventory(src)==origin and od.inventory(t)==tree
    out={}
    for n in owner['bins']:
        p=root/(n+'.exe')
        shutil.copyfile(dst/'release'/p.name,p)
        out[n]=dict(path=p.relative_to(A).as_posix(),bytes=p.stat().st_size,sha256=digest(p))
    put(root/'build.json',dict(parent=sig(origin),code=tree,changed=diff,bins=out,script=digest(Path(__file__))))
    print('compiled',role,series,diff,stamp(),flush=True)
if __name__=='__main__':supervise(build)
