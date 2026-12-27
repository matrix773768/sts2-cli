// Propose is local to one Game. DFS ignores style and reaches the same
// best win (the winning rank uses only spent, uses, length, path).
// As generation_view never changes g.enemy, offer may consult the base
// Game here. Its only Game-dependent call is telegraph(enemy, state).
// Do not replay after an alternative scan or for non-study styles.
if self.can_share && self.root==s && self.cap==cap && cap==180
    && self.audit.is_none() && !self.include_disposals && matches!(self.style,0|2) {
    if self.style==0 {
        for v in &mut self.queue { *v=offer(self.game,&s,v.f,0); }
        if let Some(v)=self.win {self.win=Some(offer(self.game,&s,v.f,0));}
        self.can_share=false;
    }
    return;
}
self.can_share=self.style==2 && cap==180 && self.audit.is_none() && !self.include_disposals;
