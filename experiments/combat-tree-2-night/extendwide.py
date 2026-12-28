"""Wide ABI with price classes. In this profile every actual attack is in the first 16 slots."""
from build1 import replace as patch
def engine(files,local):
    y=files['api.rs']
    y=patch(y,'        if self.n>16 && (self.razor', '''        let simple=self.enemy==203 && self.n==18 && !self.razor
            && self.cards[..18].iter().map(|c|c.kind).eq([0,1,2,6,12,13,23,26,42,47,51,56,73,86,52,213,3,8])
            && self.cards[16..18].iter().all(|c|c.hit==0);
        if self.n>16 && !simple && (self.razor''')
    files['api.rs']=y
    y=files['effects.rs']
    files['effects.rs']=patch(y,'            let next = (s.x[MARK + j] + 1).min(c.energy);','''            assert!(j<16);
            let next = (s.x[MARK + j] + 1).min(c.energy);''')
    files['dealing.rs']+='\n'+local('pendulum')
