"""Predicates are in gatebook order. Recompute from the local run, never trust a PASS flag."""
from lab12 import *
import numpy as np
def collect():
    def local(name):return read(W/name)
    def v(name):return read(W/'review'/name)
    def s(name):return read(W/f'stat/{name}.gz')
    clauses={}
    def add(n,c,t,src,run,bad,review,summary,cmd):
        assert len(set([run,bad,review]))==3
        clauses[f'G{n:02}']=dict(counts=c,checks=t,sources=src,execution=run,counterexample=bad,
             independent=review,summary=summary,cmd=cmd)
    start=local('start.json');train=local('training.json');seal=local('confirmed.json');picks=local('choices.json')
    checks=v('rejections.json')['bad'];damage=v('perturb.json')
    history=v('old.json');orig=local('reference.json')
    sr=orig['rows'];tests={r['id']for r in sr}
    assert all({r['arm'] for r in sr if r['id']==k}=={'KB','Plan','Adapter'}for k in tests)
    assert all(any(r['depth'].get(k,0)>0 for r in sr)for k in ('1','3'))
    assert len(history['assess'])==15 and start['split']['aliases']==768
    for r in sr:
        if r['arm']=='Plan':
            p=next(a for a in sr if a['id']==r['id']and a['arm']=='Adapter')
            assert r['hp']==p['hp']and r['tape']==p['tape']and r['entry']==p['entry']
    add(1,[len(tests),len({r['cell']for r in sr})],
        [max(x['error']for x in sr)<=.0002 and orig['max_error']<=.0002 and checks['public_parity'],
         start['stamp']['clock']<train['stamp']['clock']<seal['stamp']['clock']<picks['stamp']['clock']and
           train['start']==digest(W/'start.json') and picks['confirm']==digest(W/'confirmed.json'),checks['missing_weights']],
        'lab12.py baseline12.py confirm12.py','reference.json history.json lock.json choices.json','review/rejections.json','review/old.json review/restore.json',
        'Historical DEV. %s Plan and adapter and KB replay sets. Cold max %.8f HP.'%(len(tests),orig['max_error']),'baseline12.compare, lineage12.old_scores')
    trace=local('trace/uses.gz')
    shift=v('diagnostics.json')['stats']['shift']
    kinds=local('inputs/value_train/shape.json')['counts'];use=local('models/KB_120_full/run.json')['exposure']
    assert all(use[g] and kinds[g]for g in ['N','G','V','T'])
    extra=local('evidence/beta.json')['stats']
    assert extra['both_residual'][0]>0 and len(trace['records'])==55 and shift['n']*2==len(list((W/'proof/shift').glob('*')))
    add(2,[len({'N','G','V'}&set(kinds))+int(extra['both_residual'][0]>0),
         sum(bool(x)for x in [local('labels/dev.gz'),list((W/'mechanism/dev').glob('*')),v('transfer.gz')['rows']]),shift['n']],
        [checks['donor_alias'],trace['counter']['swaps']>=4 and checks['hidden_swap'],checks['stream_overlap'],
            checks['post_reveal_leak']and all(checks[k]for k in ('time','rank','future_order')),checks['duplicated_world']],
        'shift12.py dataset12.py trace12.py','deviations.gz trace/uses.gz inputs/value_train/shape.json','review/rejections.json',
        'review/diagnostics.json review/sampling.gz','Matched training-world deviations %s. Only protected DEV splits.'%shift['n'],'price12.check shift, supply12.diagnostics')
    rel=v('relations.gz');sw=v('swaps.json');trans=v('transfer.gz');runs=v('training.json');guided=v('cost_pairs.gz')
    ledger=v('ledger.gz');cl=ledger['counts'];pairs=rel['pairs'];ev=v('evidence.gz')
    assert len(guided)>=8 and all(x[4][0]!=x[4][1]for x in guided)
    chain=next(iter(pairs.values()))[0]['records'][0]
    pilots=[local(f'pilot/{k}_120.json')for k in ('Full','Pool','Hier','Cross')]
    assert all(a['params']and len(a['ms'])>=4 for a in pilots)
    assert 'noInteract'in [r['arm']for r in runs]
    add(3,[sum(bool(chain[k])for k in ['update','route']),len(chain['attention']),len(pairs),min(len(u)for u in pairs.values()),len(pilots)],
        [checks['relation_cut']and chain['entity']!=chain['update'],trans['multi'] and max(trans['valid_rebinding'])<.0002 and max(trans['broken'])>.0002,
         sw['position'],trans['copies']and train['preflight']['order']<.0002,trans['tag_collisions']==0 and v('pure.gz')['log']],
        'net12.py relations12.py train12.py','review/relations.gz review/cost_pairs.gz pilot/Cross_120.json','review/swaps.json review/rejections.json',
        'review/transfer.gz review/pure.gz','Four paired legal relation cohorts, held combinations %d. Seven-hash collision test separate.'%len(trans['rows']),'relations12.run, binding12.transform')
    a=v('families.gz');groups={r[1]:r for r in a['rows']if r[0]=='dev'}
    family=[r for r in rows(W/'families.csv')if r['split']=='dev']
    laws=v('law.gz')
    assert all(any(r['family']==f'Q{j}'and r['online_used']=='1'for r in family) for j in range(1,7))
    nontrivial=[]
    for key,c in laws['coverage'].items():
        ok={k[1] for k,u in laws['pairs']if k[0]==key}
        assert len(ok)>=2,key
        nontrivial.append(min(c['impossible'],c['solved']))
    kb=local('models/KB_120_full/run.json')
    add(4,[len(groups),min(nontrivial),sum(r[-1]>0 for r in groups.values())],
        [damage['family_coverage']and all(r[4]>=24 and min(r[5],r[4]-r[5])>=6 for r in groups.values()),
            all(checks[f'Q{i}horizon']and checks[f'Q{i}target']for i in range(1,7)),len(trans['primary'])>=32,
            all(kb['counts'][f'Q{i}_grad']>0 for i in range(1,7)),len(trans['brier'])==6 and len(trans['rows'])>=24],
        'questions12.py solve12.py net12.py fit12.py','families.csv trace/uses.gz models/KB_120_full/run.json',
        'review/perturb.json review/rejections.json','review/families.gz review/law.gz review/transfer.gz',
        'Six families. %s raw DEV query reconstructions. Held-out C combinations %s.'%(laws['stats']['queries'],len(trans['rows'])),'law12.dev, measures12.family, binding12.transform')
    ch=rel['challenge'];full=v('chance.gz')
    assert all(len({sig([x['k'],x['pre']])for x in values})>=8 for values in ch.values())
    assert all(abs(sum(r['p']for r in group['branches'])-1)<1e-8 for group in full['start']+full['active'])
    assert all(len(group['branches'])>=2 for group in full['start']+full['active'])
    add(5,[len(ch),min(map(len,ch.values())),len(full['active'])+len(full['start']),int(bool(full['start']))+int(bool(full['active']))],
        [checks['truncation']and len(local('deepened.gz'))>=32,checks['nonanticipation']and full['active'],checks['measure_mass'],
         damage['settled']and ch['kill']and ch['phase'],len(local('offline/w.gz')['cold'])>=128],
        'probe.rs build12.py native12.py mechanisms12.py solve12.py','active.json deepened.gz witness_dev.json',
        'review/perturb.json review/rejections.json','review/relations.gz review/chance.gz review/law.gz',
        'Exact hand multiplicities for %s pre-draw and %s active supports.'%(len(full['start']),len(full['active'])),'exact12.run, relations12.run')
    r=local('p4_dev.gz');ht=Counter(t['kind']for t in r);rect=v('physical.gz')
    before=v('p4.json');types=Counter(t['result']for t in rect)
    assert before['sides']==16*(len(local('p4_train.gz'))+len(r)) and 'noP4'in [r['arm']for r in runs]
    add(6,[before['train'],len(r),len({x['donor']for x in r}),len(ht),min(ht.values()),types['rectangle'],types['flip']],
        [kb['counts']['p4_grad']>0 and all(kb['sums']['p4_'+str(i)]>0 for i in range(3)),
         kb['counts']['p4_disabled_other_diff']==0 and damage['gradient_off'],damage['same_semantics'],checks['sign_reversal'],
         all(sum(t['ref_a'])==sum(t['ref_b'])==t['total']for t in rect if t['result']=='rectangle')],
        'pairs12.py dataset12.py fit12.py supply12.py','p4.csv p4_delta.csv models/KB_120_full/run.json','review/perturb.json review/rejections.json',
        'review/p4.json review/p4_scores.gz review/physical.gz','P4 sides %s, rectangles %s, flips %s.'%(before['sides'],types['rectangle'],types['flip']),'review12.independent_p4, physical12.raw')
    w=v('action.json');res=w['results']['requery']
    assert all(z['n']==res['n']for z in w['results'].values())
    add(7,[res['n'],len(w['types']),res['multi'],sum(res[x]>0 for x in ('success4','success'))],
        [checks['multiple_solutions'] and kb['grad']['W']>0,w['after_reveal']and w['changed'],res['pending'],
         all(len(set(x['checks']))==1 for x in trace['records'])and sum(len(x['checks'])>1 for x in trace['records'])>=4],
        'test_w12.py witness12.py trace12.py','offline/w.gz trace/uses.gz','review/rejections.json','review/action.json review/chance.gz',
        'Offline W at 4 and 12 trials: %d / %d successes of %d.'%(res['success4'],res['success'],res['n']),'lineage12.auxiliary')
    var=v('variance.json');vs=var['groups']
    add(8,[len({x[0] for x in ledger['checked']}),len({x[2]for x in ledger['checked']}),sum(x['n']>=8 for x in vs),sum(x['n']>=32 for x in vs)],
        [cl['heal']and cl['active']and cl['nonledger']==0,cl['victory']and cl['loss'],cl['rebinding'],checks['variance_backup'] and
         any(o['total'][1]>o['within'] for o in full['start']),len(var['scores'])==3],
        'dataset12.py train12.py panels12.py','variance.gz inputs/value_dev/shape.json','review/rejections.json review/perturb.json',
        'review/variance.json review/ledger.gz review/chance.gz','Verified %s process windows and %s repeated public groups.'%(cl['windows'],len(vs)),'accounts12.ledger, accounts12.variance')
    b=v('bindings.gz')
    assert max(map(abs,b['changes']['neutral']['hp']))<.0002
    add(9,[len(b['addresses']),sum(max(map(abs,b['changes'][str(i)]['hp']))>.0002 for i in range(1,7)),len(sw['learned'])],
        [checks['joint_permute'] and max(b['errors'])<.0002,sw['wrong_binding'],sw['learned'][2][1]['old'][2]==0 and sw['learned'][0][1]['old'][2]>.0002,
         len(v('counter.gz'))>=5,sw['learned'][1][1]['old'][2]>.0002],
        'net12.py binding12.py counterfact12.py','intervention.json review/bindings.gz audit_only/counter.gz',
        'review/swaps.json review/rejections.json','review/counter.gz review/chance.gz review/transfer.gz',
        'Same-representation answer intervention and independent continuations on %d complete C laws.'%len(full['start']),'mutants12.run, counterfact12.verify')
    n=ev['census'];m=ev['online'];bad=ev['faults']
    add(10,[n['planning'],n['simulation'],n['joint'],len(ev['branches']),len(extra)//2,len(set(k.split('_')[-1] for k in extra)),m['planning'],m['sim'],m['joint']],
        [bad[k]for k in ('f7_both_mismatch','pressure18_mismatch','sibling_state','wrong_subject','wrong_horizon','wrong_unit','wrong_policy','stream_reuse','double_spend','stale_version')]+[extra['none_residual'][0]==0 and n['strict']>=1],
        'contracts12.py bridge12.py evidence12.py runtime12.py','evidence/fit.gz evidence/beta.json pilot/testE.gz',
        'review/rejections.json','review/evidence.gz review/stock.gz','Actual overlap %d. Strict residual subset %d.'%(n['joint'],n['strict']),'proof12.compare, example12.report')
    main=set(read(B/'gatebook.json')['train_main']);pairs0=[{v['seed']for v in runs if v['arm']==m and v['dose']=='full'} for m in ['KA','KB','K0']]
    add(11,[len(set(r['arm']for r in runs)&main),len(set.intersection(*pairs0)),len({r['dose']for r in runs}),min(r['checkpoints']for r in runs)],
        [checks['seed_pairing'],len(v('sampling.gz'))==len(runs),checks['no_half_leak'],len(set(r['weights_sha256']for r in runs))==21,
         damage['independent_ablations'] and len(local('stat/learning.json')['runs'])==21],
        'fit12.py train12.py schedule12.py','training.csv models/KB_120_full/used.gz','review/perturb.json review/rejections.json',
        'review/sampling.gz review/training.json stat/learning.json','%s independently scored trained snapshots. Half cohort 50 donors.'%len(runs),'lineage12.verify_runs, effect12.run')
    roster=local('tasks/fixed.json');df=v('fixed.json');dh=v('hard.json');ds=v('short.json')
    extra_stats=v('supplement.gz')
    assert all(t['roots']==t['executed']==len(roster)for t in extra_stats['flow'].values())
    assert all(t['cap']['spent']<=30 for t in extra_stats['cap'].values())
    costs=s('hard');ss=s('short')
    assert dh['rows']==len(costs['perf'])*len(seal['hard'])and ds['rows']==len(ss['perf'])*len(seal['short'])
    assert v('realignment.json')['same_picks']==len(roster)
    assert all(abs(dh['cost'][m]-r['total'])<.00001 for m,r in costs['perf'].items())
    dense=list((W/'proof/dense').glob('*.gz'));fixed=list((W/'proof/fixed').glob('*.gz'))
    for files,count in ((dense,df['dense']),(fixed,df['tickets'])):
        assert sum(len(read(p)['rows'])for p in files)==count
    assert len(fixed)==len(roster)
    assert len(list((W/'audit_only/first').glob('*.gz')))==len(local('audit_only/first.json'))>=2
    cold={}
    for prefix in ('fw0','fw1','sf0','sf1','cross'):
        cold[prefix]=sum(len(read(p)['rows'])for p in (W/'cold'/prefix).glob('*.gz'))
    assert cold['fw0']+cold['fw1']==dh['rows'] and cold['sf0']+cold['sf1']==ds['rows']
    n=min(len(s(k+'_draws')['indices'])for k in ('hard','short','fixed'))
    add(12,[len(roster),min(r['cols']for r in roster),len(dense),min(read(p)['r']['cols']for p in dense),
         len(seal['hard']),len({r[0]for r in seal['hard'].values()}),len(seal['short']),cold['cross'],n],
        [damage[t]for t in ('fixed_pairing','whole_panel','reverse_order','swap_identity','shared_stream','budget_accounting')],
        'arena12.py price12.py settle12.py inference12.py follow12.py case12.py','hard.csv short.csv tickets.csv picks.csv swap.csv stat/cross.gz stat/hard.gz stat/short.gz stat/fixed.gz',
        'review/perturb.json review/align_failure.json','review/hard.json review/short.json review/fixed.json review/realignment.json audit_only/divergent.gz review/supplement.gz',
        'Plan tickets %s + %s. Hard %s rows. Short %s rows. Paired raw bootstraps.'%(df['tickets'],df['dense'],dh['rows'],ds['rows']),'second12.matches, second12.fixed')
    rec=v('restore.json');git=v('git.json')
    add(13,[len(rows(B/'TRACE.csv')),len(clauses)+1],
        [len(rec['rejected'])==5 and damage['settled'] and damage['tape'],max(d['max_error']for d in [dh,ds,df])<1e-7,
         cold['cross']==2*len(seal['hard']),git['index']and all(p.endswith(('.py','.rs','/.gitattributes'))for p in git['index']),
         rec['artifact']==seal['weights']['KB_120_full']and rec['updates']>0 and rec['reverse']<=.0002],
        'archive12.py second12.py restore12.py gates12.py verify_gate12.py','confirmed.json choices.json review/git.json audit_only/first.json',
        'review/perturb.json review/restore.json','review/restore.json review/short.json review/hard.json review/fixed.json',
        'Separate raw readers and native replay. Cold E12 settlement %s, hash-checked isolation.'%rec['end'],'archive12.verify, restore12.verify')
    return clauses
