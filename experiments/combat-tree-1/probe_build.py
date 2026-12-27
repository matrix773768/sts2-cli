from share_build import *
def measured(is_old):
    s=original(is_old)
    def change(key,rep):
        nonlocal s
        s=b.replace(s,key,rep)
    change("struct Propose<'a> {",(HOME/'src/probe.rs').read_text()+"\nstruct Propose<'a> { measure:Probe,")
    change('root: s,\n            w: Work::default(),','measure:Probe::default(), root: s,\n            w: Work::default(),')
    change('fn inventory(p: &mut Propose, s: State,','fn inventory_raw(p: &mut Propose, s: State,')
    change('fn cheap10(p: &mut Propose, s: State)','fn cheap_raw(p: &mut Propose, s: State)')
    change('self.w.nodes += 1;', '''self.w.nodes += 1;
        if self.measure.scans==0{self.measure.visits.push((s,paid));}
        else{assert!(self.measure.visits[self.measure.index]==(s,paid));}
        self.measure.index+=1;''')
    key='fn at(&mut self, s: State, cap: usize) {'
    change(key,key+' assert!(self.measure.role!=0); self.measure.index=0;')
    key='self.visit(s, 0, 0, 0, seed_mem(&s))'
    change(key,key+';self.collected()')
    key='let v = offer(g, &self.root, f, self.style);'
    change(key,'self.measure.wins+=1;'+key)
    key='let m = play(view.as_ref().unwrap_or(g), t, a);'
    change(key,'BOUNDARY_STEPS.set(BOUNDARY_STEPS.get()+1);'+key)
    # Includes default cache misses, but excludes outright plan hits.
    key='let a = self.default(s)?;'
    change(key,'assert!(self.p.begin(s,4));self.p.measure.hit=self.cheap.contains_key(&s) as u64;'+key)
    key='let mut menu = inventory(&mut self.p, s, self.c.width.saturating_sub(1), 180)?;'
    change(key,key+'self.p.finish(menu.len());')
    if not is_old:
        key='fn mu_status(p:&mut Propose,s:State)->Option<(Front,bool,bool)>{'
        change(key,key+'''
    assert!(p.begin(s,3));
    let x=mu_raw(p,s);
    p.finish(1);x
}
fn mu_raw(p:&mut Propose,s:State)->Option<(Front,bool,bool)>{''')
    return s
if __name__=='__main__':
    for old in [True,False]:print(len(measured(old)))
