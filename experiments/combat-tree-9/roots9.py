"""Development only. All old DEV cells use the same physical restore and v30 probe."""
from local9 import *
def dev():
    from plan8 import cohort
    return cohort('dev',192)
def sample(p):
    from plan8 import sample
    return sample('dev',*p)[0]
def audit():
    from math8 import E58,ft,rules,wire8,layers8
    from make8 import binary,network
    from dataclasses import asdict
    groups=dev()
    env=dict(os.environ,T8_HORIZON_MODEL=str(network()))
    with subprocess.Popen([binary('dune1')],stdin=-1,stdout=-1,env=env) as obs,closing(E58()) as h:
        info('v30',h.assets,asdict(ft.limb(58)))
        out=[]
        for cell in CELLS:
            rows=[]
            for j,p in enumerate(groups[cell][:16]):
                req=sample(p)
                obs.stdin.write(orjson.dumps(dict(req,probe=True))+b'\n');obs.stdin.flush()
                v=orjson.loads(obs.stdout.readline());f=v['first']
                b=f['board'];deck=f['deck'];rel=set(dict(b['relics']));pots=set(b['potions']);cards={a['kind'] for a in deck}
                flags=dict(legacy_route=cell not in ('1Weak','1Normal'),opening=b['turn']!=1 or b['phase']!='PlayerPlayPhase' or b['choice'] or any(b[k] for k in ('top','bottom','play','discard','exhaust')) or not 5<=len(b['hand'])<=8,
                    belt=len(b['potions'])>2 or b['potion_slots']!=list(range(len(b['potions']))),finite=not 0<b['hp']<=b['max_hp']<=120,
                    memory=rel&(rules.NEED|{'LizardTail','VexingPuzzlebox'}),generation=pots&(wire8.HEALTH|{'PowerPotion','AttackPotion','DistilledChaos'}),
                    producer=cards&{'Feed','StampedeCard','HellraiserCard','Havoc','Cascade','InfernalBlade','NotYet','ExpectAFight'},
                    deck=len(deck)>22,enemies=len(b['enemies'])>3,stars=b['stars'],printing=any(x['cost_modifiers']or x['replay']or x['level']>1 for x in deck),
                    layer=any(layers8.base_card(x)!=x for x in deck),roster=rules.math5.FOES.get(rules.math5.ids(b)) is None)
                bars=[k for k,t in flags.items() if t]
                result=h.quote(req)
                gate=result.get('pass_to_native') or (['error'] if result.get('error') else [])
                if not gate:
                    again=h.quote(req)
                    assert all(again[k]==result[k] for k in ('tape','paid','law','death','settled'))
                rec=dict(cell=cell,j=j,enc=v['enc'][0],pos=p,public=sha(raw(f)),flags=bars,gate=gate,menu=len(f['menu']),deck=len(deck),enemies=len(b['enemies']))
                save(f'dev/old/{cell}-{j}.gz',orjson.dumps(dict(summary=rec,old=result,entry=v)))
                rows.append(rec)
            out+=rows
            info(cell,Counter((r['gate'] or ['v30'])[0] for r in rows),Counter(t for r in rows for t in r['flags']))
        obs.stdin.close()
        info(save('dev/survey.json',dict(assets=h.assets,config=asdict(ft.limb(58)),rows=out)))
if __name__=='__main__':audit()
