"""Sealed independent menu, natural prediction, physical battle and optional Act I evaluation."""

import itertools
import sys
import time
from collections import defaultdict
from statistics import mean

import numpy as np
import torch

from rg_contract import ASSET, OUT, RAW, PREV, RESERVE, SPLITS, bindings, read, seal, sha, write
from rg_runtime import root_entries, p
from rg_fit import natural_cache, weights
from fv_learning import error_summary, prediction
from fv_model import Inventory, Residual
from objectives import diagnostics, make_menus, menu_prediction
from rg_produce import effect_profile, load_menus
from fv_score import Scorer
import fv_panel
from fv_panel import clustered, comparison

fv_panel.OUT=OUT
fv_panel.RAW=RAW
fv_panel.RESERVE=RESERVE

CONTRASTS={
    'BN-FB':{'BN':1,'FB':-1}, 'CN-FC':{'CN':1,'FC':-1},
    'B0-BN':{'B0':1,'BN':-1}, 'C0-CN':{'C0':1,'CN':-1},
    'B0-FB':{'B0':1,'FB':-1}, 'C0-FC':{'C0':1,'FC':-1},
    'B1-B0':{'B1':1,'B0':-1}, 'C1-C0':{'C1':1,'C0':-1}, 'C1-B1':{'C1':1,'B1':-1},
    'C0-B0':{'C0':1,'B0':-1}, 'interaction':{'C1':1,'C0':-1,'B1':-1,'B0':1},
    'B1-A':{'B1':1,'A':-1}, 'C1-A':{'C1':1,'A':-1},
}


def main_weights():
    result=read(OUT/'fit-main.json')
    assert result['complete']
    x={k:v['weight'] for k,v in result['selected'].items()}
    frozen=read(PREV/'evaluation-seal.json')['weights']
    x.update(FB=frozen['B'],FC=frozen['C'])
    return x


def rename(name):
    return name[-1] if name in ('FB','FC') else name[0]


def battle_stage(stage, split, count, order, pins):
    entries=root_entries(split,count)
    ledger=[]
    for arm in order:
        native_name=arm if arm in ('A','O64') else rename(arm)
        short=f'{stage}-{arm}'
        model={native_name:pins[arm]} if arm in pins else {}
        fv_panel.battles(short,entries,(native_name,),model)
        receipt=read(OUT/(short+'.json'))['arms'][native_name]
        pack=read(ASSET/receipt['artifact']['path'])
        assert pack['verified']
        rows=[]
        for obj in pack['files']:
            shard=read(ASSET/obj['path'])
            assert shard['verified'] and shard['weights']==model
            rows.extend(shard['rows'])
        ledger.append((arm,rows,receipt['clock'],receipt['artifact']))
        write(OUT/(stage+'.json'),dict(fv_panel.summarize(ledger,False),weights=pins,
              sources=split,worlds_requested=count))
    assert len(ledger)==len(order)


def battle_tape_diagnosis():
    ledger=read(OUT/'battle-confirm.json')
    policies={}
    for label,v in ledger['arms'].items():
        manifest=read(ASSET/v['artifact']['path'])
        policies[label]=[row for f in manifest['files'] for row in read(ASSET/f['path'])['rows']]
    summary={}
    for challenger,control in [('C1','C0'),('C1','B1'),('C1','A'),('B1','A')]:
        differences=[]
        for a,b in zip(policies[control],policies[challenger],strict=True):
            assert (a['world'],a['offset'])==(b['world'],b['offset'])
            if a['actions']==b['actions']:
                assert a['hp']==b['hp'] and a['potions']==b['potions']
                continue
            first=next((i for i,(x,y) in enumerate(zip(a['actions'],b['actions'])) if x!=y),
                       min(len(a['actions']),len(b['actions'])))
            differences.append(dict(world=a['world'],floor=a['floor'],encounter=a['enc'],first_action_index=first,
                HP=[a['hp'],b['hp']],drinks=[a['potions'],b['potions']],
                prefix=a['archive_prefix'],trace=[a['actions'],b['actions']]))
        summary[challenger+'-'+control]=dict(physical_changes=len(differences),
             changed_HP=sum(x['HP'][0]!=x['HP'][1] for x in differences),details=differences)
    file=RAW/'battle-tape-differences.json.gz'
    write(file,summary)
    write(OUT/'battle-tape-differences.json',dict(raw=bindings(file),summary={
        arm:{k:v for k,v in rec.items() if k!='details'} for arm,rec in summary.items()}))


def seal_confirmation():
    f=read(OUT/'fit-main.json')
    b=read(OUT/'battle-dev.json')
    assert f['complete'] and {'A','B0','B1','C0','C1'}<=b['arms'].keys()
    choices={}
    for arm in ('B1','C1'):
        h=comparison(b,arm,'A')['hp']['mean']
        normalized=f['selected'][arm]['dev']['score']
        choices[arm]=dict(battle_gain=h,fit_score=normalized)
    top=max(choices,key=lambda n:(choices[n]['battle_gain'],-choices[n]['fit_score']))
    other='C1' if top=='B1' else 'B1'
    pin=main_weights()
    return seal('confirm-seal.json',dict(weights=pin,steps={k:d['step'] for k,d in f['selected'].items()},
         equal_step=f['latest'],supporting_development=choices,chosen=top,
         selection_rule='larger observed mean dev battle HP among B1 and C1, then smaller dev score',
         battle_arms=['A',top,top[0]+'0',other,'O64'],battle_worlds=96,act_worlds=1024,
         fixed_threshold=.10,battle_threshold=.25,battle_lower=0,relative_lower=-.05,win_lower_point=-.01,
         menu_confirmation={'worlds':144,'limit':768,'independent_repeat':True}))


def assemble_models(pins):
    return {arm:weights(arm,pin).eval() for arm,pin in pins.items()}


def equal_model(pin):
    file=ASSET/pin['path']
    assert sha(file)==pin['sha256']
    ck=torch.load(file,weights_only=False,map_location='cpu')
    ms={}
    for name,state in ck['models'].items():
        model=Residual().eval()
        model.load_state_dict(state)
        ms[name]=model
    return ck['step'],ms


def paired_rows(worlds,all_stats):
    available=set(all_stats)
    pairs={}
    for label,signs in CONTRASTS.items():
        if not signs.keys()<=available:continue
        fields={}
        for field in ('pick','regret','gap_mae','gap_square','center','common','sign'):
            ds=[]
            ws=[]
            for i,w in enumerate(worlds):
                values=[(s,all_stats[k][field][i]) for k,s in signs.items()]
                if all(v is not None for _,v in values):
                    ds.append(sum(s*v for s,v in values));ws.append(w)
            if ws:fields[field]=clustered(ws,ds)
        pairs[label]=fields
    return pairs


def decision_changes(by):
    comparisons={}
    for label,signs in CONTRASTS.items():
        if len(signs)!=2 or not signs.keys()<=by.keys():continue
        challenger=next(k for k,s in signs.items() if s==1)
        control=next(k for k,s in signs.items() if s==-1)
        a,b=by[control],by[challenger]
        amounts=[n-o for i,j,o,n in zip(a['index'],b['index'],a['pick'],b['pick'],strict=True) if i!=j]
        comparisons[label]=dict(changed=len(amounts),better=sum(x>0 for x in amounts),
            worse=sum(x<0 for x in amounts),same=sum(x==0 for x in amounts),mean_changed=mean(amounts) if amounts else None)
    return comparisons


def mechanism_layers(roots):
    layers=defaultdict(list)
    missing=dict(unpriced=0,absent=0,live=0)
    for i,root in enumerate(roots):
        cand=root['candidates']
        packets=[x['packet'] for x in cand if not x['board'].get('terminal')]
        missing['live']+=len(packets)
        missing['absent']+=sum(p is None or p.get('setup') is None for p in packets)
        missing['unpriced']+=sum((g['legal'] or 0)>len(g['actions']) or any(a['effect'] is None for a in g['actions'])
                                 for p in packets if p for g in p['groups'])
        views=[p for p in packets if p]
        profiles=[effect_profile(p) for p in views]
        if any(p.get('guaranteed_top') for p in views):
            layers['known_top'].append(i)
        def lethal(p):
            return {(g['card']['kind'],a['target'],e['slot'])
                    for g in p['groups'] for a in g['actions'] if a['effect']
                    for e in a['effect']['enemies'] if e['alive_change']<0}
        deaths=[lethal(p) for p in views]
        if any(deaths) and len({frozenset(z) for z in deaths})>1:
            layers['lethal_difference'].append(i)
        def conditioned(p):
            s=p.get('setup') or {}
            return (dict(s.get('powers',[])).get('Strength',0),tuple(
                dict(e['powers']).get('Vulnerable',0) for e in s.get('enemies',[])))
        power=[conditioned(p) for p in views]
        if any(s or any(v) for s,v in power) and len(set(power))>1:
            layers['strength_or_vulnerability_difference'].append(i)
        if any(abs(a[k][0]-b[k][0])>.02 for a,b in itertools.combinations(profiles,2) for k in a.keys()&b.keys()):
            layers['availability_difference'].append(i)
        if any(a[k][2]!=b[k][2] for a,b in itertools.combinations(profiles,2) for k in a.keys()&b.keys()):
            layers['target_effect_difference'].append(i)
        if root['deployable']:layers['deployable'].append(i)
        first={c['trace'][0] for c in cand}
        if len(first)<len(cand):layers['same_first_distinct_routes'].append(i)
    layers['all']=list(range(len(roots)))
    return layers,missing


def evaluation_rows(roots,table,groups,panel,models, strata):
    preds={a:menu_prediction(panel,m,rename(a),table,groups) for a,m in models.items()}
    preds['A']=panel.old.numpy()
    report={}
    chosen={}
    for name,indices in strata.items():
        if not indices:continue
        truth=panel.targets.numpy()[indices]
        valid=panel.valid.numpy()[indices]
        legal=panel.legal.numpy()[indices]
        worlds=[roots[i]['job']['seed'] for i in indices]
        subset=type('MenuView',(),dict(targets=torch.from_numpy(truth),valid=torch.from_numpy(valid),
                                     legal=torch.from_numpy(legal)))()
        scores={}
        by={}
        for arm,v in preds.items():
            scores[arm],by[arm]=diagnostics(v[indices],subset)
        report[name]=dict(metrics=scores,paired=paired_rows(worlds,by),choices=decision_changes(by),worlds=len(set(worlds)))
        if name=='all':chosen=by
    return report,preds,chosen


def menu_evaluation(split,pins,target='selected',matched=None,ablate=False):
    roots=load_menus(split)
    state=Inventory()
    panel=make_menus(roots,state)
    table=torch.as_tensor(np.asarray(state.table,np.float32))
    groups=max(2,1+int(table[:,0].max().item()))
    layers,missing=mechanism_layers(roots)
    models=assemble_models(pins) if matched is None else matched
    results,pred,chosen=evaluation_rows(roots,table,groups,panel,models,layers)
    saved=RAW/f'menu-{split}-{target}-predictions.json.gz'
    write(saved,dict(predictions={k:v.tolist() for k,v in pred.items()},index=chosen,
        ids=[[r['job']['seed'],len(r['job']['prefix'])] for r in roots]))
    result=dict(metrics=results,missing=missing,roots=len(roots),raw=bindings(saved),
                data=read(OUT/f'labels-{split}.json')['index'],policy_weights=pins)
    if split=='confirm':
        k=read(OUT/'labels-confirm.json')['primary']
        truth=panel.targets.numpy()
        out=np.zeros_like(truth)
        valid_repeat=[]
        for i,r in enumerate(roots):
            labels=[c['labels'] for c in r['candidates']]
            ids=[str(j) for j in range(k,2*k)]
            if not all(l[j]['status']=='verified' for l in labels for j in ids):continue
            valid_repeat.append(i)
            for j,l in enumerate(labels):out[i,j]=mean(l[s]['hp'] for s in ids)
        if valid_repeat:
            panel.targets=torch.from_numpy(out)
            score,_,_=evaluation_rows(roots,table,groups,panel,models,{'all':valid_repeat})
            result['independent_repeat']=dict(roots=len(valid_repeat),**score['all'])
            if target=='selected':
                inspect=[]
                packed={i:[tag for tag in ('known_top','lethal_difference','strength_or_vulnerability_difference',
                                         'availability_difference','target_effect_difference') if i in layers.get(tag,[])]
                        for i in valid_repeat}
                for i,tags in packed.items():
                    if not tags:continue
                    a,b=chosen['B1']['index'][i],chosen['C1']['index'][i]
                    if a==b:continue
                    root=roots[i]
                    before,after=root['candidates'][a],root['candidates'][b]
                    inspect.append(dict(world=root['job']['seed'],step=len(root['job']['prefix']),enc=root['job']['enc'],
                       tags=tags,old=before['trace'],new=after['trace'],primary_gain=float(truth[i,b]-truth[i,a]),
                       repeat_gain=float(out[i,b]-out[i,a]),scores={k:[float(v[i,a]),float(v[i,b])] for k,v in pred.items()}))
                result['mechanism_diagnostic_cases']=inspect
    if ablate:
        controls=[dict(r,candidates=[dict(c,packet=None) for c in r['candidates']]) for r in roots]
        masked=make_menus(controls,state)
        blinded=menu_prediction(masked,models['C1'],'C',table,groups)
        normal=pred['C1']
        a,ap=diagnostics(blinded,panel)
        b,base=diagnostics(normal,panel)
        n=len(roots)
        result['development_ood_mask']=dict(
            scope='C1 received raw-state context in place of the frozen probe packet. Diagnostic distribution shift.',
            normal=b,masked=a,changed=sum(x!=y for x,y in zip(base['index'],ap['index'],strict=True)),roots=n,
            mean_abs_difference=float(np.mean(np.abs((normal-blinded)[panel.valid.numpy()]))))
    write(OUT/f'menu-{split}-{target}.json',result)
    return result


def natural_evaluation(pins,tag='selected',matched=None):
    source,_=natural_cache('holdout')
    panel=source['panels']['confirm']
    table=source['table']
    groups=max(2,1+int(table[:,0].max().item()))
    preds={'A':panel.old.numpy()}
    for a,m in (assemble_models(pins) if matched is None else matched).items():
        preds[a]=prediction(m,rename(a),panel,table,groups)
    errors={k:v-panel.targets.numpy() for k,v in preds.items()}
    strata=defaultdict(list)
    for i,(_,_,_,r,e,t,d,_) in enumerate(panel.metadata):
        room=r if r in ('Elite','Boss') else 'ordinary'
        for k in ('all',room,'enc/'+e,'turn/'+('1-2' if t<=2 else '3-4' if t<=4 else '5+'),
                  'deck/'+('≤12' if d<=12 else '13-16' if d<=16 else '17+')):
            strata[k].append(i)
    report={}
    for label,indices in strata.items():
        report[label]={a:error_summary(err[indices]) for a,err in errors.items()}
    worlds=[r[0] for r in panel.metadata]
    contrasts={}
    for label,signs in CONTRASTS.items():
        if signs.keys()<=errors.keys():
            score=sum(s*np.abs(errors[k]) for k,s in signs.items())
            contrasts[label]=clustered(worlds,score.tolist())
    write(OUT/f'natural-{tag}.json',dict(metrics=report,contrasts=contrasts,worlds=len(set(worlds)),
          battles=panel.counts['battles'],C=len(panel.metadata),weights=pins))


def historical(pins):
    pin=read(PREV/'historical-case.json')['raw']
    file=ASSET/pin['path']
    assert sha(file)==pin['sha256']
    stored=read(file)
    rows=[r for r in stored if r['turn']==4]
    archives=read(ASSET/read(PREV/'protocol.json')['historical_source']['path'])
    decks=[a['deck'] for a in archives if a['turn']==4]
    assert len(rows)==4 and all(d==decks[0] for d in decks)
    structure=[dict(job={'seed':4015134112,'prefix':[]},deck=decks[0],candidates=[
         dict(board=r['board'],packet=r['packet'],old=r['scores']['A'],target=r['actual']) for r in rows])]
    inv=Inventory()
    panel=make_menus(structure,inv)
    table=torch.as_tensor(np.asarray(inv.table,np.float32))
    groups=max(2,1+int(table[:,0].max().item()))
    output={}
    for name,model in assemble_models(pins).items():
        y=menu_prediction(panel,model,rename(name),table,groups)[0]
        residue=y-panel.old.numpy()[0]
        output[name]=dict(W=y.tolist(),residual=residue.tolist(),centered_residual=(residue-residue.mean()).tolist())
    write(OUT/'historical-phrog.json',dict(source=pin,rows=[dict(plan=r['plan'],actual=r['actual'],old=r['scores']['A']) for r in rows],
          arms=output,role='historical diagnosis only'))


def encoder_gate():
    roots=load_menus('dev',compact=True)[:48]
    frozen=read(PREV/'evaluation-seal.json')['weights']
    inv=Inventory()
    panel=make_menus(roots,inv)
    table=torch.as_tensor(np.asarray(inv.table,np.float32))
    groups=max(2,1+int(table[:,0].max().item()))
    models=assemble_models(frozen)
    pred={arm:menu_prediction(panel,net,arm,table,groups) for arm,net in models.items()}
    pred['A']=panel.old.numpy()
    sc=Scorer(frozen)
    diffs=defaultdict(float)
    terminal=0
    for i,r in enumerate(roots):
        cs=r['candidates']
        served,_=sc.scores(dict(c_menu=[dict(end=c['board']) for c in cs],deck=r['deck'],
                               future_packets=[c['packet'] for c in cs]),('A','B','C'))
        for j,c in enumerate(cs):
            if c['board'].get('terminal'):
                terminal+=1
                assert all(x[j]==c['board']['hp'] for x in served.values())
            for a in served:
                diffs[a]=max(diffs[a],float(abs(pred[a][i,j]-served[a][j])))
    assert max(diffs.values())<.0001 and terminal>0
    seal('encoder-gate.json',dict(passed=True,roots=len(roots),candidates=int(panel.valid.sum()),
        terminal=terminal,max_difference=dict(diffs),source=read(OUT/'labels-dev.json')['index']))


def act_decision(sealed):
    who=sealed['chosen']
    m=read(OUT/'menu-confirm-selected.json')['metrics']['deployable']['paired'][who+'-A']['pick']
    b=read(OUT/'battle-confirm.json')
    actual=comparison(b,who,'A')
    relative=comparison(b,who,who[0]+'0')
    checks=dict(menu=m['mean']>=sealed['fixed_threshold'],battle=actual['hp']['mean']>=sealed['battle_threshold'],
          real_lower=actual['hp']['ci95'][0]>=sealed['battle_lower'],matched=relative['hp']['ci95'][0]>=sealed['relative_lower'],
          win=actual['win']['mean']>=sealed['win_lower_point'],wall_headroom=time.time()<RESERVE-25*60)
    first=SPLITS['act'][0]
    allowed=seal('act-decision.json',dict(start=first,worlds=sealed['act_worlds'],checks=checks,proceed=all(checks.values()),
          menu=m,battle=actual,relative=relative,arms=['A',who,'O64']))
    if not allowed['proceed']:
        print('Act I sealed',checks,flush=True);return
    data=[]
    for arm in allowed['arms']:
        inner=arm if arm in ('A','O64') else rename(arm)
        w={inner:sealed['weights'][arm]} if arm in sealed['weights'] else {}
        res=fv_panel.acts(f'act-{arm}',inner,first,allowed['worlds'],fv_panel.Scorer(w),w)
        data.append((arm,*res[1:]))
        write(OUT/'act.json',dict(fv_panel.summarize(data,True),seal=allowed))


def main(phase):
    torch.set_num_threads(1)
    if phase=='seal':return seal_confirmation()
    if phase=='encoder':return encoder_gate()
    if phase=='dev-battle':
        return battle_stage('battle-dev','battle_dev',40,['A','B0','B1','C0','C1','O64'],main_weights())
    if phase=='dev-menus':return menu_evaluation('dev',main_weights(),ablate=True)
    sealed=read(OUT/'confirm-seal.json')
    pins=sealed['weights']
    if phase=='offline':
        menu_evaluation('confirm',pins)
        natural_evaluation(pins)
        step,nets=equal_model(sealed['equal_step'])
        menu_evaluation('confirm',{},f'equal-{step}',nets)
        natural_evaluation({},f'equal-{step}',nets)
        return historical(pins)
    if phase in ('repeat','zero'):
        fit=read(OUT/f'fit-{phase}.json')
        step,nets=equal_model(fit['latest'])
        return menu_evaluation('confirm',{},f'{phase}-equal-{step}',nets)
    if phase=='battle':
        return battle_stage('battle-confirm','battle',sealed['battle_worlds'],sealed['battle_arms'],pins)
    if phase=='battle-tapes':return battle_tape_diagnosis()
    if phase=='act':return act_decision(sealed)
    raise ValueError(phase)


if __name__=='__main__':
    main(sys.argv[1])
