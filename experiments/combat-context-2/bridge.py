"""Diagnostic overlay on judge1. Arbitrary legal deterministic prefix and a single optional change in actual mu."""
from compileactive import build,once
from activeenv import *
def source():
    directory=ss.OUT/'bin/judge1';v={}
    for k,h in read(directory/'pin.json')['generated'].items():
        assert digest(directory/k)==h
        v[k]=(directory/k).read_text('utf8')
    p=v['por12.rs']+'\nuse serde_json::{Value,json};\n'+(HOME/'nativepoint.rs').read_text('utf8')+'''
pub fn repair(b:&Board,ops:&[super::kernel9::Binding],path:&[usize],rank:&[usize],kind:usize,
              fired:&mut bool,hits:&mut[bool;3])->(usize,Value){
    let m:Vec<_>=ops.iter().map(|x|x.run).collect();
    let v=View{combat:Some(b),menu:&m,masked:None};
    let mut log=PilotRecord::default();
    let mut rule=Trigger{kind,locked:kind<4,..Default::default()};
    let selected=intervene(v,rank,path,&mut log,&mut rule,fired,hits,2).unwrap();
    (selected,rule.example)
}
'''
    v['por12.rs']=p
    t=v['tree9.rs'];old=(ss.HOME/'continuation.rs').read_text('utf8').strip()
    x=once(old,'let mut report=vec![];','''let mut report=vec![];
    let forced:Vec<Vec<usize>>=if q["pairs"].is_array(){serde_json::from_value(q["pairs"].clone()).unwrap()}else{vec![]};
    let kind=q["intervene"].as_u64().unwrap_or(0)as usize;
    let mut observations=vec![];''')
    x=once(x,'let mut path=pool.fronts[slot].seq.clone();','''let mut path=if forced.is_empty(){pool.fronts[slot].seq.clone()}else{forced[slot].clone()};
            let mut fired=false;
            let mut hits=[false;3];
            let mut spot=V::Null;
            let mut from=0;''')
    x=once(x,'path=vec![por12::list(&board(&player.s),&ops,&history)[0]];', '''let b=board(&player.s);
                        let rank=por12::list(&b,&ops,&history);
                        let (a,mark)=if kind==0||fired{(rank[0],V::Null)}
                            else{por12::repair(&b,&ops,&history,&rank,kind,&mut fired,&mut hits)};
                        if !mark.is_null(){spot=json!([j,stamp,mark]);}
                        path=vec![a];''')
    x=once(x,'let ops=menu(&player.s);\n                    let op=', '''if j==0{from=acts;}
                    let ops=menu(&player.s);
                    let op=''')
    x=once(x,'if acts>=400{break}','if acts>=400||(rollout&&acts-from>=128){break}')
    x=once(x,'if rollout{\n                let native=', '''observations.push(json!([hits,spot]));
            if rollout&&forced.is_empty()&&(kind==0||kind==4){
                let native=''')
    x=once(x,'"checks":w.checks','"observations":observations,"checks":w.checks')
    v['tree9.rs']=once(t,old,x)
    return v
if __name__=='__main__':build(sys.argv[1],source())
