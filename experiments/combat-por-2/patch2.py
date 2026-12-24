"""Restricted build overlay on the hash-checked parent. Only speculation is modified."""
from pobase import *
def sub(s,x,y):
 assert s.count(x)==1,(s.count(x),x[:128])
 return s.replace(x,y)
def protect():
 base=A/'engine-builds/rep12a1-v1/simulation'
 out=Q/'build/guarded/simulation'
 suffix='\n    if sts2_core::REP12_OPEN.with(|a|a.get()) { sts2_core::rep12_random_barrier(); }'
 edits={
 'crates/sts2-core/src/lib.rs':('pub fn insert_card_into_draw_pile(&mut self, uid: CardUid, random_position: bool) {',
 '\n        if random_position && REP12_OPEN.with(|v|v.get()) { rep12_random_barrier(); }'),
 'crates/sts2-content/src/cards/defect/flak_cannon.rs':('pub(crate) fn play_flak_cannon(state: &mut CombatState, _t: Option<CreatureUid>) -> EffectResult {',suffix),
 'crates/sts2-content/src/cards/fool/arrows.rs':('pub(crate) fn play_florescence(state: &mut CombatState, _t: Option<CreatureUid>) -> EffectResult {',suffix)}
 original={};modified={}
 for p in sorted(base.rglob('*')):
  if not p.is_file():continue
  assert p.resolve()==p.absolute()
  k=p.relative_to(base).as_posix()
  data=p.read_bytes()
  original[k]=sha(data)
  if k in edits:
   x,mod=edits.pop(k);data=sub(data.decode(),x,x+mod).encode()
  if (out/k).is_file():assert fh(out/k)==sha(data)
  else:
   q=access(out/k);q.parent.mkdir(exist_ok=True,parents=True);q.write_bytes(data)
   assert fh(q)==sha(data)
  modified[k]=sha(data)
 assert not edits and len([k for k in original if original[k]!=modified[k]])==3
 put(out.parent/'pin.json',dict(old=original,new=modified))
 return base,out
def overlay(src):
 base,out=protect()
 manifest=(src/'Cargo.toml').read_text('utf8')
 assert manifest.count(base.as_posix())==2
 result={'Cargo.toml':manifest.replace(base.as_posix(),out.as_posix()).encode()}
 key='src/bin/collect.rs'
 s=(src/key).read_text('utf8')
 # Reobserve even a previously pinned draw after possible top disruption, incl. C interruptions.
 l=s.index('            // v0.113 transfers');r=s.index('            match moved {',l)
 s=s[:l]+'''            if drawn>0 && before.view().combat.is_some_and(|b| b.enemies.iter().any(|e|
                 e.kind.contains("Entomancer")||e.powers.iter().any(|(k,n)|k=="PersonalHive"&&*n>0))) {
                PLAN_C.with(|v|v.borrow_mut().take());
                stop="unknown_draw";out.chance+=1;out.unknown_draw+=1;
                out.prefixes.push(json!({"prefix":&actions[..actions.len()-1],"reveal_action":next,
                    "reference":reference,"event":stop,"binding":binding}));break;
            }
'''+s[r:]
 # Paired fixture never touches the real driver. Re-salt only its hidden part.
 mark='let b=v.combat.unwrap();let open=job["open"]==true;'
 s=sub(s,mark,mark+'''
            let mut twin;
            let d=if job["por"]["alternate"]==true {
                twin=Driver::from_environment(d.environment().paired_world(771241499+(steps as u64)));
                let inspect=twin.observe();assert_eq!(inspect.view().combat,v.combat);assert_eq!(inspect.view().menu,v.menu);
                &twin
            }else{&d};
 ''')
 # Forensic-only direct one-step classifications on ALL historical prefix positions.
 mark='let idx=p.actions.iter().position(|a|a[2] as usize==native)'
 mark2='profile.prefix_ns=replay_clock.elapsed().as_nanos() as u64;'
 s=sub(s,mark2,mark2+'''
        if let Some(action)=job["por"]["classify"].as_u64(){
            let i=action as usize;
            report.push(json!({"step2":classify_chance(&d,i),"search_log":[],"board2":frame.view().combat,
                 "binding2":audit_binding(frame.view(),i),"status":"Probe","world":seed}));
            continue;
        }''')
 s=sub(s,'#[path="por.rs"] mod por;', '#[path="por.rs"] mod por;\n#[path="light.rs"] mod light;')
 s=sub(s,'por::begin(&job["por"]);','por::begin(&job["por"]);light::begin(&job["por"]);')
 s=sub(s,'episode["por"]=por::finish();','episode["por"]=por::finish();episode["por"]["light"]=light::finish();')
 s=sub(s,'por::rank(v,kind,&[])','light::rank(v,kind,&[])')
 s=sub(s,'por::rank(after.view(),3,&actions)','light::rank(after.view(),3,&actions)')
 m='por::observation::after(branch.environment(),&actions,uid);'
 s=sub(s,m,'light::differential(before.view(),next,after.view());'+m)
 result['src/bin/light.rs']=(HERE/'light.rs').read_bytes()
 assert fh(Q/'i-lock.json')==fh(X/'i-lock.json')
 result['src/bin/cert.rs']=(HERE/'cert.rs').read_bytes()
 result['src/bin/routes.rs']=(HERE/'routes.rs').read_bytes()
 m='src/environment.rs'
 result[m]=((src/m).read_text('utf8')+"""
impl Environment{
    // Opaque handles for equality only, never scored, sorted or emitted as features.
    pub fn por_identity(&self)->([Option<sts2_core::CardUid>;10],[Option<sts2_core::CreatureUid>;8]){
        let s=self.rm.combat.as_ref().unwrap();
        (std::array::from_fn(|i|s.player.hand.get(i).copied()),std::array::from_fn(|i|s.enemy_uids.get(i).copied()))
    }
}
""").encode()
 s=sub(s,'let mut redirected=false;', 'let mut routes=light::Router::new(root,parent.1.view());let mut redirected=false;')
 m='actions.push(next);out.transitions+=1;'
 s=sub(s,m,m+'routes.visit(before.view(),&branch,&actions,next);')
 s=sub(s,'light::rank(after.view(),3,&actions)','routes.after(after.view(),&branch,&actions)')
 m='queue.push_back(Frontier{parent:parent.clone(),path:actions.clone(),next:other,reference:false,rank:node.rank});'
 s=sub(s,m,'''let other_node=Frontier{parent:parent.clone(),path:actions.clone(),next:other,reference:false,rank:node.rank};
                            if routes.scheduled(&actions,other){queue.push_front(other_node)}else{queue.push_back(other_node)}''')
 m='por::forget();*out.stops'
 s=sub(s,m,'routes.observe_stop(&actions,stop);'+m)
 m='exact.push(state);out.choices.push('
 s=sub(s,m,'routes.label(&actions,out.choices.len(),state.is_some());'+m)
 m='out.frontier_pending+=queue.iter().filter'
 s=sub(s,m,'routes.done();'+m)
 result[key]=s.encode()
 return result
