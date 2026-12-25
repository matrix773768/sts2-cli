"""n11 exact-order overlays on n10. No mutation of any parent or installed policy."""
from nbase import *
import nbuild
old_collect=nbuild.collect
def collect(s):
    s=old_collect(s)
    def sub(a,b):
        nonlocal s
        s=nbuild.edit(s,a,b)
    sub('let mut registry=front::Registry::default();','''let mut registry=front::Registry::default();
    let mut repeats=front::Repeated::default();''')
    sub('let skip_tail=nq.mode==19 &&','let skip_tail=(nq.mode==19 || matches!(nq.mode,28..=30)) &&')
    sub('let mut state=None;let mut end=None;let stop;', '''let mut state=None;let mut end=None;let stop;
        let mut repeated=None;''')
    sub('end=Some(out.card_table.encode(spire_engine::public::boundary_board(&s)));state=Some(s);', '''if nq.mode>=29{
                               repeated=repeats.before(&s,&exact);
                           }
                           if repeated.is_none() || nq.mode==30{
                               end=Some(out.card_table.encode(spire_engine::public::boundary_board(&s)));
                           }
                           state=Some(s);''')
    sub('if reference {out.reference_stop=stop;}\n        if let Some(value)=end{','''if reference {out.reference_stop=stop;}
        if let Some(i)=repeated{
            assert!(state.is_some() && !reference);
            if nq.mode==30{
                assert_eq!(end.as_ref().unwrap(),&out.choices[i]["end"]);
            }else{
                assert!(end.is_none());
                out.duplicates+=1;
                continue
            }
        }
        if let Some(value)=end{''')
    sub('if equivalent{out.duplicates+=1;continue}', '''if nq.mode>=29{assert_eq!(repeated.is_some(),equivalent);}
            if equivalent{out.duplicates+=1;continue}''')
    sub('out.choices.push(json!({"actions":actions,"end":value,"rank":node.rank,"reference":reference}));',
        '''if nq.mode>=28{out.choices.push(front::moved(actions,value,node.rank,reference));}
            else{out.choices.push(json!({"actions":actions,"end":value,"rank":node.rank,"reference":reference}));}''')
    sub('log["prefixes"]=json!(out.prefixes);','log["prefixes"]=if nq.mode>=28{Value::Array(out.prefixes)}else{json!(out.prefixes)};')
    sub('if nq.mode>=13{extra["mlp"]', '''if nq.mode>=29{
            assert_eq!(repeats.hits,out.duplicates);
            extra["repeats"]=json!(repeats.counters());
        }
        if nq.mode>=13{extra["mlp"]''')
    return s
def run(tag):
    save=nbuild.fitted
    nbuild.fitted=lambda:save()+'\n'+(H/'early.rs').read_text('utf8')
    nbuild.collect=collect
    nbuild.run(tag)
if __name__=='__main__':
    collect((nbuild.SRC/'source/src/bin/collect.rs').read_text('utf8'))
    print('all n11 anchors resolved')
