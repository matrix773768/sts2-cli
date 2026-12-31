"""A separate T worker only for completing a current-turn proposal. Never used as the controller."""
from forge import *
import native_ext as extension
def look(tag):return extension.source('reval')
def overlay_short(s,tag):
    t=extension.host_overlay(s,tag)
    return once(t,'            if cut==Some(steps) || (tracking && v.combat.is_some()', '''            if let Some(limit)=job["por"]["look"]["resource"]["short_turn"].as_u64(){
                if cut.is_some_and(|k|steps>k) && v.combat.is_some_and(|b|b.turn as u64>limit){
                    if queued.is_empty()&&expected.is_null(){break "ProposalReturned".into();}
                }
            }
            if cut==Some(steps) || (tracking && v.combat.is_some()''')
if __name__=='__main__':make('gshort',look=look,host=overlay_short,combo=nb.combo)
