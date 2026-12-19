"""Patch only the research copy. The parent working tree, native and stop flag remain read-only."""
from base_or import *
import od_build as od
def augment(t):
    od.overlay(t)
    p=t/'src/outer_value.rs'
    s=patch(p.read_text('utf8'),'opts: &Value, cards: &Value, epsilon: u8,','opts: &Value, cards: &Value, epsilon: u8, ordinary_extra:bool,')
    s=patch(s,'        _ => true,\n    }) || v.run.relics','        RunAction::DiscardPotion {..} if ordinary_extra => false,\n        _ => true,\n    }) || v.run.relics')
    p.write_text(s,encoding='utf8')
    p=t/'src/bin/collect.rs'
    s=p.read_text('utf8')
    s=patch(s,'&opts,&cards,ov_epsilon,&mut ov_rng','&opts,&cards,ov_epsilon,od && job["or_pc"]==true,&mut ov_rng')
    s=patch(s,'od && job["od_cards"]==true && ov_decision["kind"]=="card"',
          'od && job["or_menu"]==true && (ov_decision["kind"]=="route" || ov_decision["kind"]=="rest")')
    s=patch(s,'"offers":v.run.card_reward,"bundle":v.run.card_reward_bundles,"enchant":v.run.card_reward_enchants,',
              '"nodes":v.map,"rest":v.run.rest_options,')
    p.write_text(s,encoding='utf8')
if __name__=='__main__':
    guard()
    assert digest(Y/'closed.json')==T['prior'] and digest(P/'results/exclude.csv')==T['exclude']
    od.build(U,augment)
