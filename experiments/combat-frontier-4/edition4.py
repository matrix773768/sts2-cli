from new4 import *
from pilot4 import options,run
TAG='oak'
CONFIG={m:options(i,advance=42,live=3,bonus=3)for i,m in enumerate(('H','Q','R','F'),1)}
F=CONFIG['F']
def finalsrc():
    src=sources();p=src['project.rs'];m=src['planner.rs']
    # No recoding of live stack keys on return from allocation::value.
    m=change(m,'memo:BTreeMap<Vec<u8>,f64>,','pending:Vec<Vec<u8>>,memo:BTreeMap<Vec<u8>,f64>,')
    m=change(m,'memo:BTreeMap::new()','pending:vec![],memo:BTreeMap::new()')
    m=change(m,'        None\n    }\n    fn remember','        self.pending.push(key);None\n    }\n    fn remember')
    m=change(m,'self.memo.insert(menu_code(s),b.total);','self.memo.insert(self.pending.pop().unwrap(),b.total);')
    m=change(m,'let z=plan.t;', 'assert!(plan.pending.is_empty());let z=plan.t;')
    # Timed identical queries. The two books start separately and see only
    # public inputs along the F path, no outcomes or cross-reads.
    m=change(m,'let mut history=vec![];', 'let mut history=vec![];let mut other=project::Ledger::default();')
    m=change(m,'let mut p=decide(&d,&f,cfg,&mut ledger);','''let mut alt=cfg;alt.research=3;
            let paired=q["paired"]==true;
            let reverse=q["back"]==true;
            let first=if paired && reverse{Some(decide(&d,&f,alt,&mut other))}else{None};
            let mut p=decide(&d,&f,cfg,&mut ledger);
            if paired{
                let (a,v)=first.unwrap_or_else(||decide(&d,&f,alt,&mut other));
                assert_eq!(p.1["work"],v["work"]);
                p.1["comparison"]=json!({"a":a,"value":v["value"],"rank":v["rank"],"ledger":v["ledger"],"time":v["time"]});
            }''')
    # The first decision after an externally forced diagnostic word can
    # inherit the calibrated root book. No real action needs to be predicted.
    m=change(m,'(i as usize,json!({"forced":true}))','''let mut info=json!({"forced":true});
            if q["visit"]==true{
                let (sim,_)=fresh(&d,0x34225);
                ledger.open(&sim,b,cfg);info["ledger"]=ledger.report();
            }
            (i as usize,info)''')
    # Evidence for re-observed card families. Don't generalize enemy block,
    # single-use counters or ambient damage into a reusable attack bonus.
    p=change(p,'let raw=e.hp-u.hp+e.block-u.block;','''let raw=e.hp-u.hp+e.block-u.block;
            let comparable=u.block<=e.block && power(&e.powers,"Artifact")==0 &&
                !e.powers.iter().any(|(k,_)|matches!(k.as_str(),"BackAttackLeft"|"BackAttackRight"|"Slow"|"Skittish"|"Intangible"|"Imbalanced"));''')
    p=change(p,'if base.hit>0 && raw>0','if comparable && base.hit>0 && raw>0')
    p=change(p,'delta[0]=(correction.round() as i32).clamp(-base.hit,26);useful=true;', '''if correction.abs()<0.75 || c.kind=="PerfectedStrike"{
                    delta[0]=(correction.round() as i32).clamp(0,26);useful=true;
                }''')
    p=change(p,'if base.guard>0 && new.block>=old.block','if base.guard>0 && new.block>=old.block && new.block-old.block<=base.guard+power(&old.powers,"Dexterity")+3')
    # A successful upgrade to the attack template requires both a native
    # witness and the same number of Strike tags in the live inventory.
    p=change(p,'origin:usize,early:bool,delta:', 'strikes:usize,origin:usize,early:bool,delta:')
    p=change(p,'fn declared(b:', '''fn tagged(b:&Board)->usize{
        let tagged=|c:&CardFact|c.tags=="CardTags(1)";
        b.hand.iter().chain(&b.discard).chain(&b.top).chain(&b.bottom).chain(&b.play).filter(|c|tagged(c)).count()+
            b.bag.iter().filter(|(c,_)|tagged(c)).map(|(_,n)|*n).sum::<usize>()
    }
    fn declared(b:''')
    p=change(p,'Entry{origin:self.epoch','Entry{strikes:tagged(b),origin:self.epoch')
    p=change(p,'if shift||!declared(b,c){','if shift||!declared(b,c)||c.kind=="PerfectedStrike"&&k.strikes!=tagged(b){')
    p=change(p,'if !self.epoch_stuff.iter()', 'if c.kind=="PerfectedStrike" && y.strikes!=tagged(b) || !self.epoch_stuff.iter()')
    # Alternate skipping to higher windows and following a paid prefix.
    p=change(p,'!early && epoch%2==1','(early && (depth+epoch)%3==1 || !early && epoch%2==1)')
    # Independent public inquiry streams for counterfactual monitoring.
    p=change(p,'let gap=b.hand.iter()', 'let gap=b.hand.iter().chain(&b.discard)')
    p=change(p,'use std::cell::Cell;','use std::cell::Cell;')
    # Price a meaningful use of a retained witness separately from raw reads.
    p=change(p,'if !revealed{for u in &live{ledger.count(u)}}','if !revealed{for u in &live{if u.fee<=b.energy{ledger.count(u)}}}')
    p=change(p,'for u in &third{ledger.count(u)}','for u in &third{if u.fee<=b.max_energy{ledger.count(u)}}')
    p=change(p,'for u in &h{ledger.count(u)}','for u in &h{if u.fee<=energy{ledger.count(u)}}')
    src.update({'planner.rs':m,'project.rs':p})
    return src
if __name__=='__main__':
    if sys.argv[1]=='build':compile_version(TAG,finalsrc())
    if sys.argv[1]=='dev':
        run('field',TAG,dict(CONFIG,O=K,A=dict(K,cols=27)),[33]+[j for j in range(47)if j!=33])
    if sys.argv[1]=='history':
        run('cases',TAG,dict(F=F,V=dict(F,erase=True)),[38,7,15,52,54,13,22,29,62],True)
