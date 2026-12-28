"""Conditional menu choices. The audit adapter still checks every raw option."""
from hardships import *
from build1 import replace as patch
MARKET=['SkillPotion','ColorlessPotion']
def books():
    return [LOG/f'combat-optimal-5/run01/generated/offers/{name}.gz' for name in MARKET]
@lru_cache(None)
def cards():
    w=env()
    out={}
    for source,n,start in zip(books(),[27,51],[96,128]):
        d=get(source)
        assert sorted(d['cards'])==d['expected'] and len(d['expected'])==n
        for i,name in enumerate(d['expected']):
            c=d['cards'][name]
            assert c['kind']==name
            info=w.math5.val(c) if name in w.math5.KINDS else None
            out[start+i]=(name,info)
    return out
def authority():
    s=[9,86,79,15,7,32,41,28,10,18,81,103,104,105,106,107,108,109,110,111,112,113,114,115,16,117]
    return {i:v for i,(name,v)in cards().items() if v and v[0]in s}
def patch_engine(files,source):
    body='\n        '.join(f'{i}=>{(v[0],*v[2:])}, // {cards()[i][0]}' for i,v in authority().items())
    m=patch(source,'/* CATALOG */',body)
    s=files['generation.rs']
    k='POWER_FORK => Some(POWER_MENU_COUNT),'
    s=patch(s,k,k+'\n        BLUE_FORK=>Some(BLUE_DEALS),WHITE_FORK=>Some(WHITE_DEALS),')
    k='fn result_at(id: u8) -> Result<Card, Fault> {'
    s=patch(s,k,k+'\n    if id>=96{return catalog_at(id)}')
    k='    let ids = if den == MENU_COUNT {'
    s=patch(s,k,'''    let ids = if den==BLUE_DEALS {menu_at(ticket,27,95)?}
    else if den==WHITE_DEALS{menu_at(ticket,51,127)?}
    else if den == MENU_COUNT {''')
    k='    if ids[0] >= 65 {\n        power_rank(ids)?;'
    s=patch(s,k,'''    if ids[0]>=96{
        market_rank(if ids[0]>=128{WHITE_DEALS}else{BLUE_DEALS},ids)?;
    }else if ids[0] >= 65 {
        power_rank(ids)?;''')
    s=patch(s,'if ids[0] >= 65 {\n        prune_history','if (65..=82).contains(&ids[0]) {\n        prune_history')
    k='    event(Event::ResumeChoice);'
    s=patch(s,k,'    if ids[0]>=96{post_drink(&mut s)}\n'+k)
    files['generation.rs']=s+'\n'+m
    files['powers.rs']=patch(files['powers.rs'],'s.x[EDGE] >= 65','(65..=82).contains(&s.x[EDGE])')
    s=files['items.rs']
    s=patch(s,'|30..=50);','|30..=52);')
    s=patch(s,'if s.x[BUCKLE] > 0 && s.x[POT] == 0 {','if s.x[BUCKLE] > 0 && s.x[POT] == 0 && (!matches!(kind,BLUE|WHITE) || a==83 || a==91) {')
    s=patch(s,'if s.x[TRINKET] > 0 && matches!', 'if matches!(kind,BLUE|WHITE){return}\n    if s.x[TRINKET] > 0 && matches!')
    k='        ATTACK_POTION => {'
    files['items.rs']=patch(s,k,'''        BLUE | WHITE => {
            s.x[FORK]=if kind==BLUE{BLUE_FORK}else{WHITE_FORK};z.draw=1;
        }
'''+k)
def patch_driver(s):
    s=patch(s,'den != MENU_COUNT && den != POWER_MENU_COUNT','!matches!(den,MENU_COUNT|POWER_MENU_COUNT|BLUE_DEALS|WHITE_DEALS)')
    k='        let ticket = if den == MENU_COUNT {'
    s=patch(s,k,'''        let ticket = if matches!(den,BLUE_DEALS|WHITE_DEALS){market_rank(den,ids)}
        else if den == MENU_COUNT {''')
    k='    if cmd == "offer" {'
    return patch(s,k,'''    if cmd=="resolve" {return Ok(pickup(&game,s).ok_or("no offer")?.to_string())}
    if cmd=="compress" {
        let a=num(&mut x); assert!(m1[..n].contains(&a));
        let m=play(&game,s,a);
        let (d,v)=resolve_market(&game,m).ok_or("no market")?;
        let mut t=format!("{d} {}",v.len());
        for (q,w) in v{t.push_str(&format!(" {} {w}",q.x[136]))}
        return Ok(t)
    }
'''+k)
def patch_host(v):
    k='            let (den,v)=branches(self.t.p.game,h.m,false);'
    v=patch(v,k,'''            let (den,v)=resolve_market(self.t.p.game,h.m)
                .unwrap_or_else(||branches(self.t.p.game,h.m,false));''')
    # A real pick is its own commitment, after the offer is public. There is
    # no optimizer at this policy boundary. The opponent does not move.
    k='fn inventory(p: &mut Propose, s: State, width: usize, cap: usize) -> Option<Vec<Front>> {'
    v=patch(v,k,k+'''
    if let Some(a)=pickup(p.game,s) {
        let m=play(p.game,s,a);
        return Some(vec![Front{carry:seed_mem(&s),m,spent:0,path:a as u128,len:1,turns:0}])
    }''')
    k='    p.style = 0;\n    for o in p.alternatives(s, width + 1, cap) {'
    v=patch(v,k,'''    let slot=if matches!(s.x[26],51|52){82}else if matches!(s.x[158],51|52){87}else{0};
    if s.x[24]==0 && slot>0 && out[0].path!=slot as u128 {
        let m=play(p.game,s,slot);
        out.push(Front{carry:seed_mem(&s),m,spent:0,path:slot as u128,len:1,turns:0});
        if out.len()>width{return Some(out)}
    }
'''+k)
    k='s.x[121] != 0 || matches!(g.enemy,'
    v=patch(v,k,'s.x[121] != 0 || s.x[377]==200 || matches!(g.enemy,')
    k='(future+delta-i64::from(items(s))*1600).max(0)'
    v=patch(v,k,'(future+delta-i64::from(items(s))*1600-if matches!(x[FORK],BLUE_FORK|WHITE_FORK){5800}else{0}).max(0)')
    return v

def display(b):
    c=b['choice']
    assert c['kind']=='AddGeneratedFreeToHand' and c['skip']and not c['picked']
    names=[o[0] for o in c['options']]
    assert len(names)==len(set(names))==3
    return names
def ranks(b,base,n):
    names=display(b)
    allowed=[cards()[k][0]for k in range(base,base+n)]
    ids=[];r=0
    for name in names:
        k=allowed.index(name)
        r=r*len(allowed)+k;allowed.pop(k)
        ids.append(next(i for i in range(base,base+n)if cards()[i][0]==name))
    return ids,r
def grant(g,s):
    if s[27]==18 or s[139]<96 or not getattr(g,'market',False):return g
    name,v=cards()[s[139]]
    assert v and s[139]in authority() and not s[140]
    b=copy.copy(g)
    b.count=Counter(g.count);b.count[v[0]]+=1
    if v[:2]not in g.tags:
        b.tags=g.tags+[v[:2]];b.names=g.names+[name];b.data=g.data+[v]
    else:assert v in g.data
    return b
@lru_cache(None)
def install():
    w=env()
    for i,p in enumerate(MARKET,51):
        w.ITEMS8[p]=i;w.math5.POT_CODE[p]=i;w.math5.SINGLE[i]=p
    project=w.project8;compare=w.compare8;edge=w.edge8
    cards()
    def view(g,s,b):
        if not getattr(g,'market',False):return project(g,s,b)
        if s[27]==18:
            i,n=(96,27)if s[139]<128 else (128,51)
            assert ranks(b,i,n)[0]==list(s[139:142])
            x=list(s);x[27]=0;x[139:142]=[0]*3
            return project(g,tuple(x),dict(b,choice=None))
        child=grant(g,s)
        if s[139]:
            name=cards()[s[139]][0]
            assert name=='Prowess' or any(c['kind']==name for c in w.math5.keys(b)+b['play']+b['top']+b['exhaust'])
        return project(child,s,b)
    def check(g,s,u,f):
        if not getattr(g,'market',False):return compare(g,s,u,f)
        if s[27]==18:
            view(g,s,f['board'])
            assert f['detail']==['CombatResolveChoice { option: Some('+str(j)+') }'for j in range(3)]+['CombatResolveChoice { option: None }']
            assert u.menu(g,s)==[98,99,100,101]
            return {98+i:i for i in range(4)}
        if not s[139]:return compare(g,s,u,f)
        if g.enemy==140:
            view(g,s,f['board'])
            v=w.swarm8.translate(grant(g,s),s,f,w.wire6.menu)
            assert sorted(v)==u.menu(g,s)
            return v
        # Keep the base game on the wire. Only the native projector expands it.
        old=w.view7
        try:
            w.view7=lambda g,s:grant(g,s)
            return compare(g,s,u,f)
        finally:w.view7=old
    def step(g,s,a,u,hp,nf):
        if (a==82 and s[29]in (51,52)) or (a==87 and s[161]in (51,52)):
            b=nf['board'];assert hp==b['hp'] and not nf['paid']
            i,n=(96,27)if s[29 if a==82 else 161]==51 else (128,51)
            ids,t=ranks(b,i,n)
            ticket,den,*row=map(int,u.call(g,'offer',s,a,*ids))
            assert t==ticket and n*(n-1)*(n-2)==den
            view(g,row,b)
            return tuple(row),0,1,den
        if g.enemy==140 and s[139]>=96 and not s[27] and getattr(g,'market',False):
            return edge(grant(g,s),s,a,u,hp,nf)
        return edge(g,s,a,u,hp,nf)
    w.project8=w.check.project=w.wire7.project7=view
    w.compare8=check;w.edge8=step
    return w
def binding(f):
    w=install()
    b=f['board']
    pots=b['potions']
    assert 1<=len(pots)<=2 and sum(q in MARKET for q in pots)==1,'multiple menus'
    assert not set(pots)&{'LiquidMemories','PowerPotion','AttackPotion','TouchOfInsanity','BlessingOfTheForge','DistilledChaos','Duplicator','BottledPotential','DropletOfPrecognition'},'overlapping suspend'
    assert not {'ExpectAFight'}&{c['kind']for c in f['deck']}or 'HellraiserCard'not in {c['kind']for c in f['deck']}
    g=w.Game8(f)
    assert not (g.gen or g.pp or g.razor or g.touch or g.variants or g.sale or g.tangled),'slot conflict'
    assert len(g.data)<16,'no spare'
    assert not any(g.count[k]for k in [40,51,94,99,125,126,135]),'suspend or cost index'
    g.market=True
    return g
