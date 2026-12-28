"""Post-lock fixes for visible native counterexamples. Kept out of the v35 comparison."""
from build1 import replace as patch
def engine(files,local):
    # The parent has gone. Reusing lane zero must not move the former
    # occupant's strength, temporary drain or potion effects to child zero.
    s=files['enemies.rs']
    k='    m.state.x[FORK] = 0;\n    m.draw = m.state.x[NEST];'
    s=patch(s,k,'    new_host(&mut m.state);\n'+k)
    files['enemies.rs']=s+'\n'+local('rebind')
    s=files['events.rs']
    s=patch(s,'    assert_eq!(z.x[0],0);\n    z.x[PH]=2;', '    assert_eq!(z.x[0],0);\n    new_host(&mut z);\n    z.x[PH]=2;')
    k='        let damage = (self.base as u32 * factor as u32 * scale / 400).min(255) as u8;'
    s=patch(s,k,'''        // This volley starts after the play counter was incremented.
        // All its random hits observe the same pre-play Slow.
        let slow=if i==120{y.x[SLOW].saturating_sub(1)as u32}else{0};
        let damage=(self.base as u32 * factor as u32 * scale * (10+slow) / 4000).min(255)as u8;''')
    files['events.rs']=s
    s=files['actions.rs']
    k='                    (raw as u32 * mul as u32 * vulnerability(&s, target) / 400).min(255) as u8'
    s=patch(s,k,'''                    let bonus=if g.enemy==120{s.x[SLOW]as u32}else{0};
                    (raw as u32 * mul as u32 * vulnerability(&s, target)*(10+bonus)/4000).min(255) as u8''')
    files['actions.rs']=s
    s=files['forced.rs']
    k='            let mut y = s;\n            if y.x[CHEAP]!=0{'
    s=patch(s,k,'''            if g.enemy==BEAST && s.x[RINGING]==2 {
                // The Shuffle pick has already occurred. In this profile
                // the vetoed attack is an ordinary non-exhausting print.
                assert!(matches!(c.kind,0|2|13|24|26|39|43|50|56));
                let mut t=s;take(&mut t.h,k);add(&mut t.r,k);
                if t.x[CHEAP]==k as u8+1{t.x[CHEAP]=0;}
                parts.push((n,1,vec![(t,1)]));
                continue
            }
'''+k)
    files['forced.rs']=s+'\n'+local('veto')
    files['falls.rs']=patch(files['falls.rs'],'DRAIN,BOOST,FOE_STR,SHRINK8','DRAIN,DOOMED,BOOST,FOE_STR,SHRINK8')
    # A revived Giant loses the old Demise counter along with the other debuffs.
def apply(w):
    previous=w.shrink_hit
    def base(i,x,j):
        if i==120:return (0,0,15+x[13])[x[12]]
        if i==121:return (19,4)[x[12]]+x[13]
        if i==122:return (16,16,11,8)[x[12]]+x[13]
        if i==123:return (18+x[67],4,0,0)[x[12]]
        return previous(i,x,j)
    w.shrink_hit=base
    before=w.project8
    def view(g,s,b):
        if g.enemy==206 and 'PowderedDemise'in g.original_pots:
            e,=b['enemies']
            assert dict(e['powers']).get('Demise',0)==s[194],(s[194],e)
            b=dict(b,enemies=[dict(e,powers=[a for a in e['powers']if a[0]!='Demise'])])
        return before(g,s,b)
    w.project8=w.check.project=w.wire7.project7=view
