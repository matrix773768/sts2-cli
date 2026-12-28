fn forced_finish(&mut self,f:Front)->Front{
        let g=self.data.p.game;
        let m=f.m;
        // A single living opponent, no pending draw, Sword Boomerang.
        // Exclude spawn and revival profiles up front.
        if m.turn || m.draw!=0 || m.state.x[FORK]!=43 || m.state.x[CHOICE]!=0 ||
            !matches!(g.enemy,120..=127|201|203|204|205|206) ||
            HP.iter().filter(|&&k|m.state.x[k]>0).count()!=1{return f}
        let view=generation_view(g,&m.state).expect("profile");
        let here=view.as_ref().unwrap_or(g);
        let (d,v)=branches(here,m,false);
        self.z.hard+=1;
        self.z.fuel+=3600+300*v.len()as u64;
        assert_eq!(v.iter().map(|r|r.1).sum::<u64>(),d);
        if v.len()!=1 || v[0].1!=d{return f}
        let s=v[0].0;
        if s.x[135]!=0 || s.x[FORK]!=0 || s.x[CHOICE]!=0{return f}
        if s.won(){
            if loss(&s){return f}
            let mut t=f;
            t.m.state=s;
            return t
        }
        let view=generation_view(g,&s).unwrap();
        let here=view.as_ref().unwrap_or(g);
        let mut commands=[0u8;96];
        if legal(here,s,&mut commands)!=1 || commands[0]!=0{return f}
        self.z.hard+=1;
        self.z.fuel+=620;
        let u=play(here,s,0);
        if !u.turn{return f}
        let mut t=short_front(u,0);
        t.spent+=f.spent;
        t
    }
