// Split a gap without moving probability outside it. The previous owner keeps
// half of each remaining side. Work staged here can be abandoned until commit.
pub type GapD=(f64,f64,usize);
impl Store{
 pub fn cut_d(&mut self,path:usize,r:f64,k:usize)->Option<(Row,usize,Vec<GapD>)>{
    let mut gaps=self.gaps.get(&path)?.clone();
    let index=gaps.iter().position(|&(l,h,_)|r>l&&r<h)?;
    let (a,b,owner)=gaps.swap_remove(index);
    let f=&self.fronts[path];
    let mut e=edge(&mut self.w,&f.before,&f.op,Some(r),0.).expect("conditional cut");
    let z=&e.law;
    assert!(z.p>0. && z.lo<=r+1e-10 && z.lo+z.p>=r-1e-10);
    let l=z.lo.clamp(a,b);
    let h=(z.lo+z.p).clamp(l,b);
    let left=(a+l)*0.5;let right=(h+b)*0.5;
    for (u,v,j) in [(a,left,owner),(left,l,k),(h,right,k),(right,b,owner)]{
        if v>u{gaps.push((u,v,j))}
    }
    let via=e.pos.spent-f.before.spent+if e.pos.s.is_over&&!e.pos.s.player_won{DEATH}else{0.};
    e.pos.spent=0.;
    let row=Row{id:self.states.len(),real:h-l,p:right-left,via,turn:matches!(f.op.run,Action::EndTurn)};
    self.states.push(e.pos);
    if self.trace{self.cuts.push(json!([path,k,owner,a,b,r,z.lo,z.p,l,h,left,right]))}
    Some((row,owner,gaps))
 }
}
