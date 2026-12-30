"""Only instrument paid pilot columns. Keep the incumbent's entire decision."""
from resourceenv import HOME
from build10 import once
def host(x):
    x=once(x,'let mut queued=std::','let mut rm=look10::Memory::default();let mut queued=std::')
    return once(x,'&proposal,&job["por"]["look"]','&proposal,&job["por"]["look"],&mut rm')
def render(s,tag):
    s=s.replace('\r\n','\n')
    s=once(s,'fn mix(', (HOME/'resource.rs').read_text('utf8')+'\nfn mix(')
    s=once(s,'steps:&mut usize)->Option<i32>{','steps:&mut usize,mut trail:Option<&mut Trail>,mut intent:Option<&[Value]>,hit:&mut usize)->Option<i32>{')
    s=once(s,'let mut turn=f.view().combat?.turn;', '''let mut turn=f.view().combat?.turn;
    let origin=turn;
    let mut free=0;
    let mut reveals=0;''')
    s=once(s,'            *priorities.first()?','''            let first=*priorities.first()?;
            let mut selected=first;
            if let Some(log)=trail.as_deref_mut(){
                log.capture(v,first,i,origin,free,reveals);
                if v.menu.len()-usize::from(v.masked.is_some())>=2 {free+=1;}
            }
            if let Some(uses)=intent{
                if let Some((j,k))=bind_use(v,uses){
                    selected=j;
                    *hit=k+1;
                    intent=None;
                }
            }
            selected''')
    s=once(s,'        f=advance(&mut d,&f,a)?;', '''        let before=(b.turn,b.hand.len(),b.bag.iter().map(|p|p.1).sum::<usize>(),b.choice.is_some());
        f=advance(&mut d,&f,a)?;
        if let Some(log)=trail.as_deref_mut(){
            if let Some(n)=f.view().combat{
                if n.turn!=before.0||n.hand.len()>before.1||n.bag.iter().map(|p|p.1).sum::<usize>()<before.2||(!before.3&&n.choice.is_some()){
                    reveals+=1;
                }
                log.wound(n.hp);
            }
        }''')
    s=once(s,'base:&[usize],cfg:&Value)','base:&[usize],cfg:&Value,rm:&mut Memory)')
    s=once(s,'    let pilot=num("pilot");','''    let pilot=num("pilot");
    let spec=&cfg["resource"];
    let scan=can_scan(step,spec,rm);
    let mut book=if scan{(0..plans.len()).map(|_|(0..pilot).map(|_|Trail::default()).collect::<Vec<_>>()).collect::<Vec<_>>()}else{vec![]};''')
    s=once(s,'for plan in &plans{','for (j,plan) in plans.iter().enumerate(){')
    s=once(s,'plan,num("cap"),&mut steps)','plan,num("cap"),&mut steps,if scan{Some(&mut book[j][k])}else{None},None,&mut 0)')
    for j in ('0','challenger'):
        old='&plans['+j+'],num("cap"),&mut steps)'
        s=once(s,old,old[:-1]+',None,None,&mut 0)')
    s=once(s,'    let chosen=(best!=0).then(||plans[best].path.clone());\n    (chosen,json!', '    let mut receipt=json!')
    s=once(s,'"teststat":teststat}))','''"teststat":teststat});
    let mut path=plans[best].path.clone();
    if spec.is_object()&&clipped==0&&trials==pilot {
        if let Some(note)=resolve(root,v,step,&plans,best,&outcomes,&book,salt,spec,rm,&mut path){
            receipt["resource"]=note;
        }
    }
    ((path!=plans[0].path).then_some(path),receipt)''')
    if tag!='r1':
        s=once(s,'Some("scan"|"one")','Some("scan"|"one"|"panel")')
        s=once(s,'    if !m.pending.is_empty(){\n        let start=m.from;', '''    if step==0&&matches!(s["mode"].as_str(),Some("panel"|"study")){
        return Some(diagnostic(root,v,step,plans,a,out,book,salt,s,path))
    }
    if !m.pending.is_empty(){
        let start=m.from;''')
        s+='\n'+(HOME/'observe.rs').read_text('utf8')
    if tag not in ('r1','r2'):
        s=once(s,'0x1df304fc240157e9','0x8b5d007a421fcec3')
        s=once(s,'                let rnd=(mix(salt', '''                if s["weighted"]==true{
                    let (x,_) = delta(&out[j],&out[a],46.);
                    val+= (2.5*x.clamp(-18.,9.)).round() as i32;
                }
                let rnd=(mix(salt''')
        s=once(s,'        for l in 0..num_r(s,"replay",2){','''        let mut replay_order=vec![k];
        if marks.len()>1&&!one{replay_order.push(marks[1][0].as_u64()? as usize)}
        for off in 1..out[a].len(){
            let q=(k+off)%out[a].len();
            if !replay_order.contains(&q){replay_order.push(q);}
        }
        for l in 0..num_r(s,"replay",2){''')
        s=once(s,'            let ix=if one{k}else if l<marks.len(){marks[l][0].as_u64()? as usize}else{(k+l)%out[a].len()};',
           '            let ix=if one{k}else{replay_order[l]};')
        s=once(s,'            let n=if l==0{1}else{uses.len()};',
           '            let n=if l==0&&s["joint"]!=true{1}else{uses.len()};')
        s=once(s,'        let valid=cols.len()==num_r(s,"replay",2);','''        let mut score=score;
        if s["weighted"]==true{
            let rough=out[j].iter().zip(&out[a]).map(|(&x,&y)|u(x)-u(y)).sum::<i32>();
            // Full initial cost plus a shrunk estimate of the additional effect.
            let n=cols.len() as i32;
            score=n*(rough/2)+4*(sums[3]-sums[1])+2*(sums[3]-sums[0]);
        }
        let valid=cols.len()==num_r(s,"replay",2);''')
    return s
