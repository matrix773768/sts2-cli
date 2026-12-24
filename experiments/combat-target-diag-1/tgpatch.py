from pobase import *
def sub(s,x,y):
 assert s.count(x)==1,(s.count(x),x[:100])
 return s.replace(x,y)
def observe():
 base=Q/'build/core/simulation'
 old=read(GUARD.parent/'pin.json')['new']
 new={}
 for k,h in old.items():
  b=(GUARD/k).read_bytes();assert sha(b)==h
  if k=='crates/sts2-core/src/lib.rs':b+=b'\n'+(HERE/'measure.rs').read_bytes()
  elif k=='crates/sts2-core/src/combat_loop.rs':
   m='let result = perform_intent(state, enemy_uid, intent);'
   s=sub(b.decode(),m,'crate::tg_mark(state,1,enemy_uid.0.get(),0);'+m+'crate::tg_mark(state,2,enemy_uid.0.get(),0);')
   m='state.player.current_hp -= modified_hp_loss;'
   b=sub(s,m,m+'crate::tg_mark(state,3,0,rep9d_before);').encode()
  elif k=='crates/sts2-core/src/hooks.rs':
   m='state.player.current_hp -= modified;'
   b=sub(b.decode(),m,m+'crate::tg_mark(state,4,0,rep9d_before);').encode()
  elif k=='crates/sts2-core/src/damage.rs':
   m='let (hp_loss, blocked, just_died, pre_hp, post_hp) = {'
   s=b.decode();pos=s.index('};',s.index(m))+2
   b=(s[:pos]+'\n    if just_died {crate::tg_mark(state,5,target.0.get(),pre_hp);}\n'+s[pos:]).encode()
  if (base/k).exists():assert fh(base/k)==sha(b)
  else:
   f=access(base/k);f.parent.mkdir(parents=True,exist_ok=True)
   with f.open('xb')as out:out.write(b)
  new[k]=sha(b)
 put(base.parent/'pin.json',dict(old=old,new=new))
 return base
def overlay(src,label):
 base=observe()
 key='src/bin/collect.rs'
 s=(src/key).read_text('utf8')
 manifest=(src/'Cargo.toml').read_text('utf8')
 assert manifest.count(GUARD.as_posix())==2
 edits={'Cargo.toml':manifest.replace(GUARD.as_posix(),base.as_posix()).encode()}
 env=(src/'src/environment.rs').read_text('utf8')+"""
impl Environment {
 pub fn tg_ids(&self)->(Vec<u32>,Vec<u32>,i32){
   let s=self.rm.combat.as_ref().unwrap();
   (s.player.hand.iter().map(|x|x.0.get()).collect(),self.roster_identity().unwrap(),sts2_core::tg_side(s))
 }
}
"""
 edits['src/environment.rs']=env.encode()
 edits['src/bin/tg.rs']=(HERE/'observe.rs').read_bytes()
 s='#[path="tg.rs"] mod tg;\n'+s
 m='let mut outer_root=Value::Null;'
 s=sub(s,m,m+"""
        if let Some(t)=job["target_tape"].as_array() {
          assert!(live.is_none() && !train);
          report.push(tg::replay(d,t,job));continue;
        }
 """)
 # Classify on a fresh public speculative copy, even with the extra Hive guard.
 m='    sts2_core::REP12_KNOWN.with(|count|count.replace(0));'
 s=sub(s,m,'''    let known=sts2_core::REP12_KNOWN.with(|count|count.replace(0));
    if known>0 && before.view().combat.is_some_and(|b|b.enemies.iter().any(|e|e.kind.contains("Entomancer")||e.powers.iter().any(|(k,n)|k=="PersonalHive"&&*n>0))){return "unknown_draw";}''')
 if not label.startswith('scan'):
  import bindpatch
  s=bindpatch.patch(s,edits)
 edits[key]=s.encode()
 return edits
