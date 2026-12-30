"""Only the continuation experiment changes. The original screen and holdout are preserved."""
from activeenv import *
import build10
once=build10.once
def source(_):
    x=build10.looksource('confirm1').decode()
    assert x.encode()==(ten.OUT/'build/confirm1/look10.rs').read_bytes()
    x=once(x,'fn simulate(', (HOME/'nativepoint.rs').read_text('utf8')+'\nfn simulate(')
    x=once(x,'cap:usize,steps:&mut usize)->Option<i32>{','''cap:usize,steps:&mut usize,
            collect:&mut PilotRecord,rule:&mut Trigger,mode:usize)->Option<i32>{
    let mut fired=false;let mut seen=[false;3];''')
    x=once(x,'*priorities.first()?', 'intervene(v,&priorities,&path,collect,rule,&mut fired,&mut seen,mode)?')
    x=once(x,'let mut challenger=0;','''let mut challenger=0;
    let mode=cfg["ctx2"].as_u64().unwrap_or(0)as usize;
    let mut log=plans.iter().map(|_|PilotRecord::default()).collect::<Vec<_>>();
    let mut off=Trigger::default();
    let mut blank=PilotRecord::default();
    let mut change=[Trigger::default(),Trigger::default()];
    let mut original=vec![];
    let mut alternative=vec![];
    let mut saved_steps=0;
    let mut locked=0;
    let mut control=Trigger{locked:true,..Default::default()};''')
    x=once(x,'for plan in &plans{\n                let Some(h)=simulate(d.clone(),f.clone(),plan,num("cap"),&mut steps)',
        'for (pos,plan) in plans.iter().enumerate(){\n                let Some(h)=simulate(d.clone(),f.clone(),plan,num("cap"),&mut steps,&mut log[pos],&mut off,mode)')
    x=once(x,'if challenger==0{break}', '''if challenger==0{break}
                locked=nominate(&log[0],&log[challenger],mode);
                for side in &mut change{side.kind=locked;side.locked=true;}''')
    x=once(x,'''let left=simulate(d.clone(),f.clone(),&plans[0],num("cap"),&mut steps);
            let right=simulate(d,f,&plans[challenger],num("cap"),&mut steps);''',
    '''if mode==1&&locked!=0{
                let l=simulate(d.clone(),f.clone(),&plans[0],num("cap"),&mut saved_steps,&mut blank,&mut control,0);
                let r=simulate(d.clone(),f.clone(),&plans[challenger],num("cap"),&mut saved_steps,&mut blank,&mut control,0);
                original.push([l,r]);
            }
            let apply=if locked==0{0}else{mode};
            let left=simulate(d.clone(),f.clone(),&plans[0],num("cap"),&mut steps,&mut blank,&mut change[0],apply);
            let right=simulate(d,f,&plans[challenger],num("cap"),&mut steps,&mut blank,&mut change[1],apply);
            if mode==1&&locked!=0{alternative.push([left,right]);}''')
    x=once(x,'"challenger":challenger,"test":test,"teststat":teststat', '''"challenger":challenger,"test":test,"teststat":teststat,
       "cx":{"mode":mode,"rule":locked,"calls":log.iter().map(|v|v.seen).sum::<usize>(),
         "spots":log.iter().map(|v|v.eligible).sum::<usize>(),"pilot":log.iter().map(|v|v.hits).collect::<Vec<_>>(),
         "picked":[change[0].triggered,change[1].triggered],"extra":saved_steps,
         "example":[&change[0].example,&change[1].example],"original":original,"alternative":alternative,
         "sources":if mode==1{json!([&log[0].examples,&log[challenger].examples])}else{Value::Null}}''')
    return x.encode()
def make(tag):
    b=OUT/'transfer'
    src=dict(globals(),BASE=b,SOURCE=b/'src',TARGET=build10.TARGET,looksource=source,overlay=build10.overlay)
    fun=types.FunctionType(build10.build.__code__,dict(src,save=lambda k,v:save(k.replace('build/','transfer/',1),v)))
    fun(tag)
if __name__=='__main__':make(sys.argv[1])
