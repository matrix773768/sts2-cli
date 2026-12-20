"""Independent cold reader. Reconstruct each public choice without donor outcomes or future supply."""
import prepare as prep
from prepare import *
from ledger import P,frozen,prior
from statistics import mean
import registry
sys.path.insert(0,str(E/'OUTER-BV-8-v2'))
import bv8_ref
def reconstruct(state,t,seen,cards,base):
    assert len(cards)==3
    opponents=pub.targets(state)
    xs=[labels8.features(dict(state,deck=state['deck']+[x]),t,seen) for x in cards]+[labels8.features(state,t,seen)]
    n,_,_=prep.reader.estimate(xs,opponents)
    a=n[...,0].mean(axis=0)
    rows={j:(y[0],sum(y[1:4])/3.,y[-1]) for j,y in enumerate(a)}
    pick,losses=bv8_ref.choose(rows,base,3,t)
    return pick,list(losses.values()),sig(xs)
def gverify(v,ct):
    r=v['r'];x=r['start']
    # Only immutable state and public offers reach reconstruct.
    pick,losses,_=reconstruct(r['public'],x['t'],r['seen'],x['historical'],x['L'])
    assert pick==r['A'] and losses==r['scores']
    assert rng('other',r['rc']['seed'],x['step']).choice([j for j in range(4) if j!=pick])==r['B']
    assert r['L']==x['L'] and r['rc']['hash']==manifest()[r['rc']['path']][1]
    ct['first']+=1
    assert r['stage']==stage(x['act'],x['t'])
    for m,(pair,d) in enumerate(zip(v['pairs'],r['suffix'],strict=True)):
        source=load(W/'public'/d['path'])
        path=U/d['path']
        assert path.name==f"{d['seed']}-L.gz" and digest(path)==manifest()[d['path']][1]==source['rc']['hash']
        anchor=source['menus'][d['anchor']]
        assert (x['stage'],x['region'])==(anchor['stage'],anchor['region'])
        assert anchor['t']==d['t']
        i=d['anchor']+1
        future=[item for item in source['menus'][i:] if item['act']==x['act']]
        if r['horizon']=='fixed':
            assert d['h']==r['h']<=r['requested']
            future=future[:r['h']]
        else:
            end=source['entries'][str(x['act'])]
            assert all(item['step']<end['step'] for item in future)
        assert len(future)==d['h'] and pair['steps']==[q['step'] for q in future]
        assert pair['supply']==sig([[item['cards'],item['enchant']] for item in future])
        ct['suffix']+=1
        for tag in 'AB':
            plan=pair[tag]
            q=plan['q']
            assert (q['enc'],q['origin'],q['prefix'],q['hp'])==(x['boss'],r['rc']['seed'],r['prefix'],'full')
            assert q['rp6']['donor']==d['seed']
            assert [j['step'] for j in q['rp6']['items']]==[x['step']]+pair['steps']
            start=preview(condition(q,r['keys'][m][0]))
            validate(plan,q,start)
            tr=start['fields']['trace'];draft=tr['draft']
            assert plan['endpoint']==tr['source']
            ct['endpoint']+=1
            state=r['public'];prev=0
            for j,(menu,row,spec) in enumerate(zip([x]+future,draft['audit'],q['rp6']['items'],strict=True)):
                cards=check_menu(menu,row['checks'])
                assert row['step']==menu['step']
                if not j:
                    assert cards==x['historical'] and spec['gap']==[]
                    choice=r[tag]
                else:
                    assert spec['gap']==source['tape'][prev:menu['step']]
                    prev=menu['step']
                    action=plan['moves'][j-1]
                    assert cards==action['cards'] and action['t']==menu['t']
                    choice,losses,h=reconstruct(state,menu['t'],r['seen'],cards,3)
                    assert losses.count(min(losses))==1
                    assert (choice,losses,h)==(action['pick'],action['scores'],action['input'])
                    ct['reveals']+=1
                    ct['drift']+=sum(u!=v for u,v in zip(menu['historical'],cards))
                assert row['pick']==spec['pick']==choice
                if choice!=3:state=dict(state,deck=state['deck']+[cards[choice]])
                ct['skip']+=int(choice==3)
            assert state['deck']==tr['source']['deck']
            assert pub.resource(state)==pub.resource(tr['source']) and state['native_counters']==tr['source']['native_counters']
def bverify(plan,ct,old):
    for a in 'LP':
        r=plan['r'];v=plan['evidence'][a]
        b=v['boundary'];p=v['source']
        assert b['boss']==p['boss']==r['boss'] and v['progress']==1.
        assert p['native_counters']==b['counts'] and not any(x[0]=='PetrifiedToad' for x in b['counts'])
        assert b['deck']==[list(x) for x in zip(p['instances'],p['deck'],strict=True)]
        for key in ('max','hp','gold','potions','act','floor','belt','ascension'):assert p[key]==b[key]
        assert p['potion_slots']==b['slots'] and p['act']==2 and p['ascension']==10
        target=plan['tasks']['R_'+a]
        q=target['q']
        assert q['origin']==r['world'] and q['enc']==r['boss']
        assert sig([q['origin'],q['prefix']+[q['edge']]])==r['arms'][a]['prefix']
        assert r['arms'][a]['rc']['hash']==manifest()[f"confirm/{r['world']}-{a}.gz"][1]
        unchanged=preview(condition(dict(q,original=True),r['keys'][0]))
        assert sig(unchanged)==v['original'] and unchanged['fields']['trace']['boundary']==b
        assert unchanged['opening']['hp']==old[r['world']][a]['opening']
        assert b['hp']==old[r['world']][a]['hp']
        assert plan['tasks']['N_'+a]['q']==dict(q,hp='full')
        xs=[labels8.features(s,1.,v['history']) for s in [labels8.standardize(p),p]]
        assert sig(xs)==v['features'] and v['targets']==pub.targets(p)
        n,y,_=prep.reader.estimate(xs,pub.targets(p))
        for tag,preds in [('N',n[:,0,-1]),('R',y[:,1,-1])]:
            z=plan['pred'][tag+'_'+a]
            assert preds[:,0].tolist()==z['loss3'] and (1-preds[:,1]).tolist()==z['win3']
            assert abs(mean(z['loss3'])-z['loss'])<1e-10 and abs(mean(z['win3'])-z['win'])<1e-10
        ct['boundaries']+=1
def audit(mode):
    reg=load(RES/'registration.json')
    assert sig(reg['pins'])==sig(registry.pins())
    assert registry.allocation()==load(RES/'keys.json.gz')
    assignments=frozen()
    scores,old=prior()
    boot()
    result=Counter()
    for unit in 'BG':
        for j,r in enumerate(assignments[unit.lower()]):
            if j%32==0:safe()
            plan=load(P/(r['id']+'.gz'))
            if unit=='B':bverify(plan,result,old)
            else:gverify(plan,result)
        print(unit,dict(result),stamp(),flush=True)
    assert result['boundaries']==result['endpoint']==1024 and result['first']==128
    p=RES/'input-check.json'
    if p.exists():assert load(p)==result
    else:put(p,result)
if __name__=='__main__':supervise(audit)
