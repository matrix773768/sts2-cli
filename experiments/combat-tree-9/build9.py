"""Offline specialization: keep archived host immutable, bind exact input bytes."""
from local9 import *
from make8 import network
BASE=OUT/'build'
SRC=BASE/'source'
SIM9=BASE/'rules'
def once(text,key,rep):
    assert text.count(key)==1,(key,text.count(key))
    return text.replace(key,rep)
def changed(k,s):
    if k.endswith('/dotnet_rng.rs'):
        key='fn next_int_untraced(&mut self, low: i32, high: i32) -> i32 {'
        s=once(s,key,key+'''
        if let Some(i)=crate::lattice9::uniform((i64::from(high)-i64::from(low)+1)as u64){return (i64::from(low)+i as i64)as i32}
        ''')
        sig='pub fn shuffle_for<T>(&mut self, version: crate::GameVersion, lst: &mut [T]) {'
        s=once(s,sig,sig+' if crate::lattice9::active(){self.shuffle(lst);return}')
        key='pub fn next_u64(&mut self) -> u64 {'
        s=once(s,key,key+' assert!(!crate::lattice9::active(),"unpartitioned float");')
    if k.endswith('/monster_ai.rs'):
        key='if total <= 0.0 {'
        a=s.index(key,s.index('let total = weights.iter().map(|&w| f64::from(w)).sum::<f64>() as f32;'))
        s=s[:a]+'''if let Some(i)=crate::lattice9::branch(&weights,total.max(0.)){return rb.branches[i].state_id}
        '''+s[a:]
    if k.endswith('/card_effects.rs'):
        key='let prev = state.resolving_card.replace(card_uid);'
        a=s.index(key,s.index('pub fn dispatch_for_card('))
        s=s[:a]+'''if crate::lattice9::active(){
           if matches!(card_id, CardId::StrikeIronclad|CardId::DefendIronclad|CardId::Bash){
            crate::algebra9::effect(state,card_uid,card_id,target);
            return EffectResult::Resolved;
           }
           return crate::lattice9::borrow(||format!("replay/{card_id:?}"),||{
            let prev=state.resolving_card.replace(card_uid);let value=dispatch(state,card_id,target);
            state.resolving_card=prev;value
           })
        }
        '''+s[a:]
    if k.endswith('/potions/all.rs'):
        s=once(s,'let roll = rng.next_float_f32();','let roll = sts2_core::lattice9::rarity().unwrap_or_else(||rng.next_float_f32());')
    if k.endswith('/combat_loop.rs'):
        s+='\n'+(HERE/'roster9.rs').read_text('utf8')+'\n'
        # Static lowering of the single-seat registration/payment/finish template.
        # No RunManager, legal actor, apply, or general play_card on this path.
        a=s.index('fn play_card_resolved(')
        b=s.index('}',s.index('finish_card_play(state, &mut fin)',a))+1
        body=s[a:b].replace('fn play_card_resolved','pub(super) fn formula9')
        body=once(body,'let _result = crate::card_effects::dispatch_for_card(state, card_uid, card.card_id, target_uid);',
                  'crate::algebra9::effect(state,card_uid,card.card_id,target_uid);')
        s+='\n'+body+'\n'
    if k=='crates/sts2-core/src/lib.rs':
        s+='\npub mod lattice9;\npub mod algebra9;\n'
        key='fn draw_into_hand_with_flag(&mut self, n: i32, from_hand_draw: bool) -> usize {'
        s=once(s,key,key+' if n>0{lattice9::draw(n);}')
    return s
def put(p,data):
    if not p.exists() or p.read_bytes()!=data:
        assert BASE in p.parents and p.resolve()==p
        p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
def stage():
    import re
    receipt=old.get('native/input.json')
    assert digest(old.OUT/'native/input.json')==old.get('native/dune1/build.json')['base']
    r={}
    for key,h in receipt['rules'].items():
        data=(SIM/key).read_bytes();assert sha(data)==h
        if key.endswith('.rs'):data=changed(key,data.decode()).encode()
        put(SIM9/key,data);r[key]=sha(data)
    for f in ('lattice9.rs','algebra9.rs'):
        key='crates/sts2-core/src/'+f
        put(SIM9/key,(HERE/f).read_bytes());r[key]=digest(HERE/f)
    d=old.OUT/'native/source'
    for f in d.rglob('*'):
        if not f.is_file():continue
        k=f.relative_to(d);data=f.read_bytes()
        if k.name=='Cargo.toml':
            data=once(data.decode().replace(SIM.as_posix(),SIM9.as_posix()),'name="tree8"','name="tree9"').replace('src/bin/tree8.rs','src/bin/tree9.rs').encode()
            assert data.count(SIM9.as_posix().encode())==2
        put(SRC/k,data)
    for f in HERE.glob('*.rs'):
        if f.name not in ('algebra9.rs','lattice9.rs'):put(SRC/'src/bin'/f.name,f.read_bytes())
    return dict(rules=r,src={f.relative_to(SRC).as_posix():digest(f) for f in SRC.rglob('*') if f.is_file()})
def build(tag):
    guard(True);assert tag.isidentifier();v=stage()
    args=get('start.json')['args'];args[-1]=str(SRC/'Cargo.toml');args[-3]='tree9'
    args[args.index('-j')+1]='3'
    tool=Path(args[0]).parent
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(BASE/'target'),
        CARGO_HOME=str(BASE/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    out=BASE/tag;out.mkdir()
    save(f'build/{tag}/inputs.json',dict(v,args=args,overlay=pins()))
    with (out/'build.log').open('xb')as fp:
        result=subprocess.run(args,cwd=out,stdout=fp,stderr=-2,env=env)
    if result.returncode:
        print((out/'build.log').read_text('utf8',errors='replace')[-3300:]);result.check_returncode()
    exe=out/'tree9.exe';shutil.copyfile(BASE/'target/release/tree9.exe',exe)
    info(tag,save(f'build/{tag}/pin.json',dict(input=digest(out/'inputs.json'),exe=digest(exe),model=digest(network()),at=now())))
def binary(tag):
    pin=get(f'build/{tag}/pin.json');p=BASE/tag/'tree9.exe'
    assert digest(p)==pin['exe'] and digest(network())==pin['model']
    return p
if __name__=='__main__':build(sys.argv[1])
