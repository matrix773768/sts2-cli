"""Apply source-checked isolated overlays to K1 n12. Release and audit share the native rulebook."""
from host2 import *
from kbuild25 import edit,overlay,build
def narrow(src,profile):
    overlay(src,profile)
    # Derive the hot read set directly from the existing projection so field encodings stay identical.
    f=src/'src/public.rs';x=f.read_text('utf8')
    baseview=x[x.index('pub fn board(s:'):];baseview=baseview[:baseview.index('\n}\n')+3]
    v=edit(baseview,'pub fn board(','pub(crate) fn search_board(')
    a=v.index('    let mut bag');b=v.index('    Board {',a)
    v=v[:a]+'''    let hand=zone(&p.hand);
    if s.pending_choice.is_some()||hand.iter().any(|c|c.kind=="PerfectedStrike"){return board(s)}
'''+v[b:]
    v=edit(v,'hand: zone(&p.hand),','hand,')
    for l,r in [('discard','discard'),('exhaust','exhaust'),('top','pinned_top'),('bottom','pinned_bottom')]:
        v=edit(v,f'{l}: zone(&p.{r}),',l+':vec![],')
    v=edit(v,'bag: bag.into_iter().collect(),','bag:vec![],')
    f.write_text(x+'\n'+v,'utf8')
    f=src/'src/entity_input/frame.rs'
    x=f.read_text('utf8')+'''
impl Driver {
    pub fn vstep(&mut self, prior:&Frame, actor:usize)->Result<Frame,Outcome>{
        if prior.key!=self.env.physical_key(){return Err(Outcome::Illegal)}
        let slot=prior.native_index(actor).ok_or(Outcome::Illegal)?;
        let a=prior.menu[slot];
        if self.nav.repeat_streak!=0 || prior.masked.is_some() || prior.combat.is_none() || self.env.rm.phase()!=Phase::Combat {
            return self.step(prior,actor)
        }
        self.env.apply_public_action(a,prior.combat.as_ref())?;
        let r=&self.env.rm;
        let reuse=matches!(a,RunAction::PlayCard{..}|RunAction::DrinkPotion{..}|RunAction::EndTurn);
        if r.phase()!=Phase::Combat || r.combat.is_none() || r.combat.as_ref().unwrap().pending_choice.is_some(){
            return Ok(self.project(reuse.then_some(prior)))
        }
        let menu=r.get_available_actions();
        let visible=public::search_board(r.combat.as_ref().unwrap());
        // Private to the planner. No feedback to the model, actual Driver, or public C boundary.
        Ok(Frame{key:self.env.physical_key(),run:if reuse {prior.run.clone()}else{Arc::new(RunFacts::project_run(r,false))},
            combat:Some(visible),menu,history:vec![],map:prior.map.clone(),offers:Default::default(),targets:vec![],masked:None})
    }
}
'''
    f.write_text(x,'utf8')
    f=src/'src/bin/collect.rs';x=f.read_text('utf8')
    x=edit(x,'let mut bench=kernel::Tape::new','''let use_v=k&32!=0;
    if use_v{assert!(nq.mode==28 && por::cfg().variant==6 && por::cfg().mode==2 && por::cfg().anchor==0 &&
        !nq.detail && !nq.measure && light::plain());}
    let mut bench=kernel::Tape::new''')
    x=edit(x,'||branch.step(&before,local)','||if use_v{branch.vstep(before,local)}else{branch.step(&before,local)}')
    f.write_text(x,'utf8')
    f=f.with_name('light.rs')
    f.write_text(f.read_text('utf8')+'''
pub(super) fn plain()->bool{ RUN.with_borrow(|x|{let o=x.opt;o.mode==0&&!o.inspect&&!o.teacher&&!o.reduce}) }
''','utf8')
    f=f.with_name('kernel.rs');x=f.read_text('utf8')
    x=edit(x,'fn time<F:', '''fn reduced(actual:&Frame,fresh:&Frame)->bool{
    let a=actual.view();let b=fresh.view();
    if a.combat.is_none() || !a.targets.is_empty() || a.combat.unwrap().choice.is_some(){return same(actual,fresh)}
    let mut restored=b.combat.unwrap().clone();
    if !restored.hand.iter().any(|c|c.kind=="PerfectedStrike"){
        restored.discard.clear();restored.exhaust.clear();restored.bag.clear();restored.top.clear();restored.bottom.clear();
    }
    a.run==b.run && a.menu==b.menu && a.map==b.map && a.masked==b.masked && a.combat==Some(&restored)
}
fn time<F:''')
    x=edit(x,'assert!(same(&fresh, &e.f),','assert!(reduced(&e.f,&fresh),')
    x=edit(x,'assert!(same(x, y),','assert!(reduced(x,y),')
    f.write_text(x,'utf8')
sys.modules['vproject2']=sys.modules[__name__]
if __name__=='__main__':
    if sys.argv[1]=='v':fn=narrow
    elif sys.argv[1]=='h':
        from hotbuild2 import hot as fn
    else:
        from testing2 import test_overlay as fn
    build(K,sys.argv[2],fn,'--profile'in sys.argv)
