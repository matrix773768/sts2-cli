"""Delay the drink trigger until the full automatic chain. Keep exact row order."""
from tnenv import *
from build1 import replace as patch
def engine(files,local):
    s=files['chance.rs']
    k='    let mut v = vec![];\n    for (w, d, row) in parts {'
    s=patch(s,k,'''    let mut v = vec![];
    let n=parts.iter().map(|(_,_,mass)|mass.len()).sum::<usize>();
    let mut index=if n>=72{vec![0usize;(2*n).next_power_of_two()]}else{vec![]};
    for (w, d, row) in parts {''')
    s=patch(s,'merge(&mut v, s, n * w * (common / d))','weighted_append(&mut v,&mut index,s,n*w*(common/d))')
    s=patch(s,'CASCADE => collect_chain(g, s, &mut vec![], k, verify),','''CASCADE =>{
            let (den,mut rows)=collect_chain(g,s,&mut vec![],k,verify);
            if k==TYPES && s.x[DRINK_WAIT]!=0{
                for (u,_) in &mut rows{after_pick(u)}
            }
            (den,rows)
        },''')
    files['chance.rs']=s+'\n'+local('compact')
    files['items.rs']=patch(files['items.rs'],'s.x[TRINKET] > 0 && matches!(s.x[CHOICE], REDRAW | INSANITY)','s.x[TRINKET] > 0 && (kind==43 || matches!(s.x[CHOICE], REDRAW | INSANITY))')
