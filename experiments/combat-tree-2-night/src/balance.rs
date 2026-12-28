// The first table is captured only after pricing all accepted routes.
    // Limit the lead of an active route over a close, still live rival.
    // Never copy a price, prune a move, or replace a probability.
    fn balance(&self,q:&[Track2],lead:usize,anchor:&[f64],first:usize,style:usize)->usize{
        let root=&self.nodes[0];
        let limit=if style==256{0.6}else{5.0};
        let mut fav=lead;
        let mut worst=0.;
        let now=(anchor[lead]-root.acts[lead].v)*0.001;
        let work=q[lead].used as f64;
        let quantum=(self.cfg.fuel as f64/90.).clamp(170_000.,850_000.);
        // Only intervene when work is concentrating. A protected rival
        // still competes in the normal queue when the above test fails.
        if work<quantum || (anchor[lead]-anchor[first])*0.001>limit && root.win!=lead{return lead}
        for (i,t) in q.iter().enumerate(){
            if i==lead || t.todo.is_empty() || root.acts[i].lo>root.hi+1e-6{continue}
            let delta=(anchor[i]-anchor[first]).max(0.)*0.001;
            let diff=(root.acts[i].v-root.price()).max(0.)*0.001;
            let credit=if style==256{
                if delta>limit{continue}
                0.94
            }else{
                // If other branches get cheaper as we open them, a low-work
                // action may not have had the same opportunity yet.
                let jump=(now-(anchor[i]-root.acts[i].v)*0.001).clamp(0.,20.);
                if delta>limit || diff>1.65+jump+0.6*delta{continue}
                (0.57+0.38*(jump/6.).min(1.))/(1.+delta*0.42)
            };
            let deficit=credit*work-t.used as f64-quantum;
            if deficit>worst{fav=i;worst=deficit}
        }
        fav
    }
    fn pending_damage(&self,s:&State)->i64{
        // Trigger is deterministic conditional on reaching the relevant
        // boundary, but lethal, death, escape and phase changes can intervene.
        // This discount is a ranking estimate, never an admissible bound.
        let x=&s.x;
        if x[296]==0{return 0}
        let discount=i64::from(x[295])*47+i64::from(x[302])*68+i64::from(x[303])*90;
        let mut worth=0;
        for j in 0..5{
            let life=i64::from(x[HP[j]]);
            if life==0{continue}
            let cap=(life-7).max(0);
            let damage=(i64::from(x[296])*discount/100).min(cap);
            worth+=damage*if self.data.p.game.enemy==202 && j<2{150}else{355};
        }
        worth
    }
