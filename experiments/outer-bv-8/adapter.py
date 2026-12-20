"""Only add card callbacks to the exact official P2 collector source."""
from bv import *
def overlay(tree):
    import legal_or
    legal_or.exposed(tree)
    frozen=load(OR/'legal/build.json')
    assert od.inventory(tree)==frozen['code']
    assert frozen['binary']['sha256']==load(CFG)['collector']['sha256']
    f=tree/'src/bin/collect.rs'
    body=f.read_text('utf8')
    body=od.patch(body,'(ov_decision["kind"]=="route" || ov_decision["kind"]=="rest")',
        '(ov_decision["kind"]=="route" || ov_decision["kind"]=="rest" || (job["od_cards"]==true && ov_decision["kind"]=="card"))')
    body=od.patch(body,'"nodes":v.map,"rest":v.run.rest_options,','''"nodes":v.map,"rest":v.run.rest_options,
                    "offers":v.run.card_reward,"bundle":v.run.card_reward_bundles,"enchant":v.run.card_reward_enchants,''')
    f.write_text(body,encoding='utf8')
def main(name):
    with mutex(name):
        assert name=='build' and not (U/'build.json').exists()
        od.build(U,overlay)
        a,b=load(OR/'legal/build.json'),load(U/'build.json')
        assert [k for k in a['code'] if a['code'][k]!=b['code'][k]]==['src/bin/collect.rs']
if __name__=='__main__':run(main)
