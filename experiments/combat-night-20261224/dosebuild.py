"""n12. FIFO through native step 96, then adjust remaining time once. Fixed predecessor and comparison controls."""
from nbase import *
import earlybuild,nbuild
from stopping_data import Z
def collect(s):
    s=earlybuild.collect(s)
    def sub(a,b):
        nonlocal s
        s=nbuild.edit(s,a,b)
    sub('matches!(nq.mode,28..=30)','matches!(nq.mode,28..=32)')
    sub('let queue_mode=matches!(nq.mode,5|6|8|9|10|11|13..=18|20..=27);',
        '''let queue_mode=matches!(nq.mode,5|6|8|9|10|11|13..=18|20..=27|33..=36);
    let mut limit=limit;
    let mut assigned=Value::Null;
    let fifo=match nq.mode{33=>96,34=>192,_=>nq.work};''')
    sub('nq.mode>=20 && out.transitions<nq.work','nq.mode>=20 && out.transitions<fifo')
    sub('agenda.push(other_node,nq.mode,','agenda.push(other_node,match nq.mode{33..=35=>24,36=>25,_=>nq.mode},')
    sub('actions.push(next);out.transitions+=1;', '''if out.transitions==96 && matches!(nq.mode,31..=34) {
                // Board observation is public at the initial position. All 96
                // transitions have finished; no execution beyond the frontier.
                (limit,assigned)=front::pick_cap(&origin,&out.choices,limit,nq.mode,nq.work);
            }
            actions.push(next);out.transitions+=1;''')
    sub('extra["repeats"]=json!(repeats.counters());','''extra["repeats"]=json!(repeats.counters());
            if matches!(nq.mode,31..=34){
                assert_eq!(!assigned.is_null(),out.transitions>96);
                extra["allocation"]=assigned;
            }''')
    return s
def run(tag):
    p=Z/'stopping/D0'
    spec=read(p/'fit.json');assert spec['script']==fh(p/'tree.rs') and spec['spec']==fh(p/'spec.json')
    save=nbuild.fitted
    nbuild.fitted=lambda:save()+'\n'+(H/'early.rs').read_text('utf8')+'\n'+(H/'dosing.rs').read_text('utf8')+'\n'+(p/'tree.rs').read_text('utf8')
    nbuild.collect=collect
    nbuild.run(tag)
if __name__=='__main__':
    collect((nbuild.SRC/'source/src/bin/collect.rs').read_text('utf8'))
    print('n12 resolved')
