from second3 import *
def revision(mod,proj):
    mod=patch(mod,'cols:usize,erase','cols:usize,bridge:bool,wave:bool,erase')
    mod=patch(mod,'proof:q["proof"]','bridge:q["bridge"]==true,wave:q["wave"]==true,proof:q["proof"]')
    mod=patch(mod,'if (s.layer>=self.cfg.layers||b.turn!=self.anchor.turn)',"""let narrow=b.energy==0 || s.f.view().menu.len()<=3;
        let extend=self.cfg.bridge && s.layer>=self.cfg.layers && s.layer<self.cfg.layers+2
            && b.turn==self.anchor.turn && (narrow || (s.layer==self.cfg.layers && b.enemies.iter().any(|e|e.hp>0 && e.hp<=12)));
        if !extend && (s.layer>=self.cfg.layers||b.turn!=self.anchor.turn)""")
    mod=patch(mod,'let mut options=index(&s.f);','''let mut options=index(&s.f);
        if self.cfg.bridge && s.layer>=self.cfg.layers && s.f.view().combat.unwrap().choice.is_none(){
            self.t.extra+=1;
        }''')
    mod=patch(mod,'edges:usize,','extra:usize,edges:usize,')
    mod=patch(mod,'z.renewal,z.skipped]','z.renewal,z.skipped,z.extra]')
    proj=patch(proj,'let targets=tasks(b);',"""let mut targets=tasks(b);
    let mut later=0;
    if cfg.wave{
        for (u,live) in targets.iter_mut().zip(b.enemies.iter().filter(|v|v.hp>0)){
            later+=power(&live.powers,"Infested").max(0);
            let extra=power(&live.powers,"Strength") as f64;
            u.pressure=(u.pressure+0.6*extra).max(4.);
            if live.consecutive>0 && u.due>0{
                u.pressure=0.55*u.pressure+0.45*u.due as f64;
            }
        }
    }""")
    proj=patch(proj,'let v=now+values.iter()',"""// If present, the exposed host has a public second-wave debt.
            // Don't let the relaxed problem claim a free win by not spawning it.
            let debt=if later>0{let mut born=vec![(19,5.25);later as usize];remaining(&mut born,next)}else{0.};
            if debt>0.{
                for x in &mut values{*x+=debt}
                for x in &mut prices{x[2]+=debt}
            }
            let v=now+values.iter()""")
    return mod,proj
def build3c():
    script=inspect.getsource(variant).replace("    code=inspect.getsource(assemble)","    mod,proj=revision(mod,proj)\n    code=inspect.getsource(assemble)")
    env=dict(globals());exec(script,env);env["variant"]('bridge')
if __name__=='__main__':build3c()
