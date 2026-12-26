"""A G3 variant emitting an audit of observed plays in the authorized prefix only."""
from build_extra import *
def memory(src):
    extra(src)
    p=src/'src/bin/lab.rs';v=p.read_text('utf8')
    v=replace_one(v,'let q:Value=serde_json::from_str(&line.unwrap()).unwrap();','''let q:Value=serde_json::from_str(&line.unwrap()).unwrap();
        let mut past=vec![];''')
    v=replace_one(v,'f=d.step(&f,k).unwrap();','''if q["history"]==true{
                        let view=f.view();
                        if let Some(b)=view.combat{
                            let clicked=match view.menu[k]{
                                RunAction::PlayCard{hand_idx,..}=>json!([b.hand[hand_idx].kind,b.hand[hand_idx].card_type]),
                                _=>json!(null),
                            };
                            past.push(json!({"action":clicked,"held":b.relics.iter().any(|r|r.0=="TuningFork"),"pos":past.len(),"turn":b.turn}));
                        }
                    }
                    f=d.step(&f,k).unwrap();''')
    v=replace_one(v,'if q["init"]==true{log.push(view(d,f))}','''if q["init"]==true{
            let mut start=view(d,f);
            if q["history"]==true{start["history"]=json!(past)}
            log.push(start)
        }''')
    p.write_bytes(v.encode())
def derive(k,domain='dev'):
    from trial import Probe
    lab=Probe('g4')
    params=read(J/f'coverage/{domain}-prefix/{k}.gz')
    f=lab(**params,history=True)[0]
    assert f['board']==read(J/f'coverage/{domain}/{k}.gz')['init']['board']
    log=f['history']
    plays=[e['action']for e in log if e['held']and e['action']]
    assert not any(name in ['Havoc','StampedeCard','Mayhem']for name,t in plays)
    n=sum(t=='Skill'for name,t in plays)
    print(k,len(plays),n,plays[:15])
    lab.close()
    store(f'ledger/{domain}/{k}.gz',dict(at=now(),rank=k,domain=domain,log=log,skills=n,source=sha(raw(params))))
if __name__=='__main__':
    if sys.argv[1]=='build':
        build5.patch=memory
        build('g4')
    else:derive(int(sys.argv[1]))
