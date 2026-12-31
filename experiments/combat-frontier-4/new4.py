from base4 import *
def sources():
    src=base()
    m=src['planner.rs']
    p=src['project.rs']
    src['window.rs']=(X/'window.rs').read_text('utf8')
    m=change(m,'mod allocation;','mod allocation;\nmod window;')
    m=change(m,'struct Config{','struct Config{research:usize,advance:usize,bonus:usize,live:usize,far:usize,fade:bool,')
    m=change(m,'Self{salt:par','''Self{research:par("research",0)as usize,advance:par("advance",0)as usize,
          bonus:par("bonus",0)as usize,live:par("live",0)as usize,far:par("far",2)as usize,
          fade:q["fade"]==true,salt:par''')
    m=change(m,"struct Plan<'a>{","struct Plan<'a>{ledger:&'a project::Ledger,")
    m=change(m,'s.prior.as_ref());','s.prior.as_ref(),self.ledger);')
    m=change(m,'f:&Frame,cfg:Config)->','f:&Frame,cfg:Config,ledger:&mut project::Ledger)->')
    m=change(m,'let mut plan=Plan{anchor:b,','ledger.open(&sim,b,cfg);let mut plan=Plan{ledger,anchor:b,')
    m=change(m,'(best.act,json!({"rank"','let mut info=json!({"rank"')
    m=change(m,'z.menu_ns]}))','z.menu_ns]});info["ledger"]=ledger.report();(best.act,info)')
    m=change(m,'for z in 0..180{','let mut ledger=project::Ledger::default();\n    let mut history=vec![];\n    for z in 0..180{')
    m=change(m,'let p=decide(&d,&f,cfg);','''let mut shadow=if q["check"]==true{Some(ledger.clone())}else{None};
            let mut p=decide(&d,&f,cfg,&mut ledger);
            if q["rebuild"]==true {
                let (u,_)=fresh(&d,0x34225);
                history.push(u);
                let mut rebuilt=project::Ledger::default();
                let tick=Instant::now();
                let mut probes=0;
                for at in &history[..history.len()-1]{
                    let (dd,ff)=fresh(at,0x34225);
                    rebuilt.open(&dd,ff.view().combat.unwrap(),cfg);
                    probes+=rebuilt.edges+rebuilt.before;rebuilt.report();
                }
                let rebuild=tick.elapsed().as_nanos()as u64;
                let result=decide(&d,&f,cfg,&mut rebuilt);
                let mut x=result.1["ledger"].clone();let mut y=p.1["ledger"].clone();
                x["ns"]=Value::Null;y["ns"]=Value::Null;assert_eq!(x,y);
                assert_eq!(result.0,p.0);
                for key in ["rank","work","value","detail"]{assert_eq!(result.1[key],p.1[key])}
                p.1["reconstruction"]=json!([probes,rebuild,result.1["time"],result.1["ledger"]["ns"]]);
            }''')
    m=change(m,'let copy=decide(&test,&h,cfg);','''let copy=decide(&test,&h,cfg,shadow.as_mut().unwrap());
                let mut x=copy.1["ledger"].clone();let mut y=p.1["ledger"].clone();
                x["ns"]=Value::Null;y["ns"]=Value::Null;assert_eq!(x,y);''')
    p=change(p,'pub struct Unit{','pub struct Unit{source:u32,age:usize,early:bool,diff:bool,exit:bool,')
    p=change(p,'"Thunderclap"=>1,_=>0}}','''"Thunderclap"=>1,_=>0},exit:c.card_type=="Power"||c.keywords.contains("Exhaust"),..Default::default()}''')
    p=change(p,'struct Mix{','struct Mix{out:u64,')
    p=change(p,'for c in h{','for (slot,c)in h.iter().enumerate(){')
    p=change(p,'w.power+=c.setup;','if c.exit{w.out|=1<<slot}w.power+=c.setup;')
    p=change(p,'pub prices:Vec','pub service:Vec<[f64;4]>,pub prices:Vec')
    m=change(m,'"prices":v.prices','"service":v.service,"prices":v.prices')
    p=change(p,'prior:Option<&Board>)->Forecast','prior:Option<&Board>,ledger:&Ledger)->Forecast')
    p=change(p,'let mut targets=tasks(b);','''if cfg.research>0{return plan4(b,anchor,cfg,prior,ledger)}
    let mut targets=tasks(b);''')
    # Identical current-pressure and phase treatment. Insert the survey books
    # and a separate conditional window evaluator into this copy only.
    start=p.index('pub fn forecast(')
    a=p[start:p.index('    let stock=Stock::new(origin);')].replace('pub fn forecast','fn plan4')
    a=change(a,'if cfg.research>0{return plan4(b,anchor,cfg,prior,ledger)}','ledger.quotes.set(ledger.quotes.get()+1);')
    a=change(a,'unit(c,true)','ledger.price(c,b,true)')
    a+= (X/'planning.rs').read_text('utf8')
    p+='\n'+(X/'survey.rs').read_text('utf8')+'\n'+a
    src.update({'planner.rs':m,'project.rs':p})
    return src
if __name__=='__main__':compile_version(sys.argv[1],sources())
