"""Incremental, deny by default. No writes to parent modules or game data on disk."""
from drive_ss import *
from types import SimpleNamespace
from wide1 import old,joint,facts,OBTAIN
NEW={'WeakPotion':25,'VulnerablePotion':26}
RELIC={'RedMask','SmallCapsule','BagOfPreparation'}
EASY={0,4,7,18,19,100,101,102,103,104,105,106,108,110,112,124,125,126}
def add_codes():
    # Shared parent public encoder and projection dictionaries, process local.
    for k,n in NEW.items():
        assert math5.SINGLE.get(n,k)==k and math5.POT_CODE.get(k,n)==n
        math5.POT_CODE[k]=n;math5.SINGLE[n]=k
class Extended(Game):
    def __init__(self,f):
        super().__init__(f)
        if 'RedMask' in dict(f['board']['relics']):
            assert self.enemy in EASY
            for j,e in enumerate(f['board']['enemies']):
                p=dict(e['powers'])
                v=p.get('Weak',0)
                assert v in (0,1)
                self.x[9+j if j<3 else 60]=v
                if self.enemy in (0,18):self.x[14]=p.get('Artifact',0)
            self.init=(*self.init[:3],*self.x)
            self.start=(*self.start[:3],*self.x)
    def label(self,a):
        if (84<=a<=86 or a==92)and self.x[26]in (25,26):
            return math5.SINGLE[self.x[26]]+':'+str(a-84 if a!=92 else 3)
        return super().label(a)
def classify(f):
    # Evaluate all inventory axes even when the legacy adapter refused early.
    b=f['board'];k={c['kind']for c in f['deck']};rel=set(dict(b['relics']))
    p=set(b['potions']);z=set();added=set()
    try:view=facts(f)[0]
    except wide1.EXCEPTIONS:view=f;z.add('mapping.facts')
    e,c,o,finite=old.inventory(view)
    o-={'relic.'+r for r in OBTAIN}
    if b['energy']==4:o.discard('relic.Lantern')
    if p&NEW.keys():
        added.add('B')
        if len(b['potions'])!=1:z.add('mixed-potions')
    if RELIC&rel:
        added.add('C')
        o-={'relic.'+r for r in RELIC}
        if 'BagOfPreparation'in rel:
            if len(b['hand'])==7 and not any(b[j]for j in ('discard','play','exhaust','top','bottom')):c.discard('zones')
            else:z.add('opening-seven')
    z.update(c|e|o)
    if {'NeowsFury','RageCard'}<=k and ('FeelNoPainCard'in k or 'OrnamentalFan'in rel):z.add('timing.pending-rage')
    i=math5.FOES.get(math5.ids(b),-1)
    try:
        g=Extended(f);i=g.enemy
    except wide1.EXCEPTIONS as exc:
        g=SimpleNamespace(enemy=i,x=[0]*159+[int(any(map(wide1.sown,f['deck'])))])
        z.add('binding.'+traceback.extract_tb(exc.__traceback__)[-1].name)
    more=joint(f,g,finite)
    if 'joint.roster-effects'in more and i in (105,106,107):
        risky=k&{'Bloodletting','BloodWall','Breakthrough','Hemokinesis','BurningPact','TrueGrit','FeelNoPainCard','InfernoCard'}
        if not risky and not rel&{'GremlinHorn','RazorTooth'}:
            added.add('A');more.remove('joint.roster-effects')
    if p&NEW.keys():
        if i in EASY and len(b['potions'])==1 and not k&{'ViciousCard'}:more.discard('joint.consumable')
        else:z.add('target-debuff')
    if 'RedMask'in rel and i not in EASY:z.add('red-roster')
    z.update(more)
    if not isinstance(g,Extended):return sorted(z),False,sorted(added)
    try:
        check.project(g,g.init,b)
        check.menu(g,f)
    except wide1.EXCEPTIONS as exc:z.add('projection.'+traceback.extract_tb(exc.__traceback__)[-1].name)
    return sorted(z),not any(t.startswith(('mapping.','binding.','projection.'))for t in z),sorted(added)
def extend(s,stage):
    assert stage in ('b','final')
    def change(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a,s.count(a))
        s=s.replace(a,b)
    change('if s.x[POT]==FIRE{','if matches!(s.x[POT],FIRE|25|26){')
    change('!matches!(s.x[POT],2|FAIRY)','!matches!(s.x[POT],2|25|26|FAIRY)')
    change('&&s.x[POT]==2&&','&&matches!(s.x[POT],2|25|26)&&',2)
    change('consume(&mut o,act);','consume(g,&mut o,act);')
    change('fn consume(z:&mut Move','fn consume(g:&Game,z:&mut Move')
    change('1=>for k in 0..4{s.hit(k,10)},',"""1=>for k in 0..4{s.hit(k,10)},
        25|26=>{
            let j=if a==92{3}else{(a-84)as usize};
            assert!(s.x[loc(HP,j)]>0);
            if matches!(g.enemy,0|18)&&s.x[GATE]!=0{s.x[GATE]-=1}
            else{s.x[loc(if kind==25{WEAK}else{VUL},j)]+=3}
        }""")
    if stage=='final':
        s+=(Hss/'lane2.rs').read_text()
        change('self.mode!=0&&simple(self.g,&s)','self.mode!=0&&simple2(self.g,&s)')
        change('if usable(self.g,hot,act)','if active(self.g,&s,hot,act)')
        change('let m=short(self.g,s,act);','let m=crate::hot(self.g,s,act);')
        change('if usable(&game,simple(&game,&s),a){same_move(m,short(&game,s,a))}','')
        change('if cmd=="step"{','''if cmd=="route"{
            let a=num(&mut x);assert!(m1[..n].contains(&a));
            return Ok(u8::from(active(&game,&s,simple2(&game,&s),a)).to_string())
        }
        if cmd=="step"{''')
        change('seen:HashMap<State,u32>', 'seen:HashMap<(State,u8),u32>')
        change('self.seen.get(&s)','self.seen.get(&(s,len))')
        change('self.seen.insert(s,spent)','self.seen.insert((s,len),spent)')
    return s
def release(r,stage):
    return not r['remaining'] and set(r['added'])<=set(stage)
def update(stage):
    rows=panel_rows();add_codes()
    refs={r['entry']:r for r in rows}
    for part,j,x in openings():
        row=refs[x['r']['entry_key']]
        assert sha(raw(x['f']))==row['public']
        z,c,a=classify(x['f'])
        assert bool(row['wide'])==(not z and not a),(row['rank'],row['blocks'],z,a)
        row.update(remaining=z,checked=c,added=a)
    putss('map-'+stage+'.gz',rows)
    for side in ('Weak','Normal'):
        sub=[r for r in rows if r['room']==side]
        print(stage,side,Counter(''.join(r['added']) for r in sub if release(r,stage)),Counter(tuple(r['remaining'])for r in sub if r['checked']and r['remaining']).most_common(8))
def schedule():
    auth()
    assert all([len(read(Zss/f'pilot/{k}.gz'))==3 for k in PILOTSS])
    plan=dict(baseline=BASEss,kit='68ec3af7ccb409b733183a7b6ee11e6151d4edf63ef801ea6036f602bef278f6',
        panel=hashfile(access.RECEIPT),survey=hashfile(Zss/'survey.gz'),split=hashfile(M/'panel-split.csv'),
        order=['adaptation','A roster-effects','B targeted debuffs','C opening relics','migration'],at=now(),tier='L+',
        why='6/6 U,D,checked D full. Single battle wall under 0.1s and worker tree peak 255176704 B. 56 unique entries incl 6 pilots. Single job, repeat on fixed small subset, FULL+cold replay, no expansion.',
        counts=[16,8,8,8,16],pilot=PILOTSS,groups=['build','probe'],configs=dict(width=4,picks=3),stop='56 unique. No replacements or confirmation.')
    putss('plan.json',plan)
if __name__=='__main__':
    if sys.argv[1]=='plan':schedule()
    else:update(sys.argv[1])
