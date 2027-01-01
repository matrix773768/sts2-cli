"""Closed lineage and retrospective index to pre-existing immutable S, M and CONFIRM locks."""
from lab11 import *
def run():
    s,m,c=[verify(k) for k in ('S','M','CONFIRM')]
    reg=Z.parents[1]/'combat-tree-8-night/run01/registry.json'
    assert digest(reg)=='89131a950727a45fc77ef88f29ea72ad75a6f69f73fb4f06ff797a0df2ab2e78'
    book=read(reg)
    assert book['use'].startswith('dev unrestricted research')
    assert len({str(i) for r in book['worlds']['dev'] for i in r.values()})==768
    split=rows(OLDD/'SPLIT.csv')
    assert len({x['donor']for x in split})==192
    table('SPLIT',split)
    refs=[
     ('rep12a-v1','m1-rep-12a-results.md',862588,'MC reports'),
     ('rep12j-hard-learn','m1-rep-12j-hard-learn-results.md',90811,'hard transfer'),
     ('rep12-temp-2a','m1-rep-12-temp-2a-results.md',555568,'alternative route design'),
     ('rep17-capacity-1e','m1-rep-17-capacity-1e-results.md',1720000,'approx C, B40 reference'),
     ('combat-train-1','combat-train-1-results.md',246377,'W40 TD reference'),
     ('combat-frontier-2b','combat-frontier-2b/CONTROL.md','','continuation comparison'),
     *[(f'combat-frontier-{i}',f'combat-frontier-{i}/REPORT.md','','runtime, split or audit')for i in range(7,11)]]
    inventory=[]
    for k,path,n,role in refs:
        p=H.parents[1]/k;f=D.parent/path
        inventory.append(dict(source=k,topExists=p.is_dir(),report=path,sha=digest(f)if f.exists()else 'not under this name',
            historicalC=n,role=role,usedDirectly='see SOURCES'if k.endswith('-10')else 'no legacy rows',
            reason='F10 ancestry only, external aliases and label contracts not established for mixing'if not k.endswith('-10') else 'verified DEV only'))
    table('INVENTORY',inventory)
    exposure=[]
    for g in ('train','dev'):
        ih={r['id']:r for r in records(g)}
        meta=read(W/f'tensors/main/{g}.gz');assert all(ih[t[1]]['donor']==t[2] for t in meta)
        for a in ('T','N','G','V'):
            v=[r for r in meta if r[3]==a]
            if not v:continue
            pairs=Counter((r[0],r[5])for r in v if not r[6])
            exposure.append(dict(group=g,origin=a,policy='TREE-10'if a=='T'else'Plan',version=digest(COLD/'input.json'),
              states=len(v),entities=len(set(x[-1]for x in v)),donors=len(set(x[2]for x in v)),ids=len(set(x[1]for x in v)),
              roots=len(set(x[0]for x in v)),worlds=len(pairs),matchedFirst=sum(n-1 for n in pairs.values()),
              process=len(v),terminal=True))
    table('SOURCES',exposure)
    out=read(W/'brief/RUN_LOCK.template.json')
    d=read(D/'CONFIRM.json')
    out.update(status='INDEX_OF_S_M_CONFIRM_NOT_NEW_PREREGISTRATION',actual_head=BASE,build_hashes=[digest(H/'build/lab/manifest.json'),digest(COLD/'input.json')],
       public_projection_version=digest(E/'public11.py'),lock_time=d['start']['at'],lock_chain={k:digest(D/f'{k}.json')for k in ['S','M','CONFIRM']},
       changes_before_confirmation=['bounded sentinel, CAP=64','second-act tie W40 activations retained',c['candidate']])
    out['fit'].update(chosen_encoder='Hier',train_seed_list=s['seeds'],deployment_seed=110,selected_weights_hash=digest(H/'models/main_KB_110.pt'),
        train_budget_and_checkpoint_rule=m['model'],absolute_pair_process_moment_correction_weights=m['design'],source_counts_N_G_V_E=exposure,
        MC_TD_contract='settled native HP only',baseline_weights='fresh, no teacher score labels',actual_data_fractions=[.5,1.],
        evidence_sources='independent two-hand stress, offline Plan conditional futures',ability_and_witness_loss_weights=m['design'],
        paired_initialization_and_batch_hash=digest(E/'fit11.py'),stage_source_and_cost_by_arm='LEARNING.csv',ability_readback_and_process_controls='MODEL.md',
        train_graph_and_export_hashes='M.json and CONFIRM.json')
    out['event_contract'].update(process_label_schema_hash=digest(E/'data11.py'),arrival_and_missingness_contract='CAPABILITY.md',
        amount_on_infeasible='conditional undefined, unconditional I*amount zero')
    out['sources_and_split'].update(legacy_assets_with_eligibility='INVENTORY.csv',history_exposure_and_alias_audit=digest(reg),
       donor_partition_hash=digest(OLDD/'SPLIT.csv'),isolation_and_exclusions=s['group'],confirmation_freshness='historical DEV only',
       repeat_policy_and_condition_schema=c['fixed'],capability_sources_and_exposure_audit='SOURCES.csv',witness_eval_panel_hash=digest(W/'tensors/main/dev.gz'),
       legal_replay_and_opaque_fields_audit='REVIEW.md',mechanism_shift_panel_hash='not a separate cohort')
    out['targets'].update(primary_policy_hash=digest(H/'build/f8/f5.exe'),branch_and_candidate_policy_bridge=c['fixed'])
    out['confirm'].update(locked_arms_and_controls=c['hard'],fixed_root_list_and_union_rule=c['fixed'],moment_panel_and_bin_edges='>=8 first C, HP<40 train stratum, descriptive prediction quartiles',
        whole_fight_and_short_fight_manifests='CONFIRM.json',independent_stream_manifest=c['fixed'],repeated_timing_protocol=c['clocks'],review_coverage='all fights and conditional outcomes',
        permitted_fallbacks='none on unsupported C',technical_failure_policy=c['clocks'],primary_feasibility_metric_and_panel=m['report'],paired_reporting_and_multiplicity=c['secondary'],
        unknown_and_proof_counts='CAPABILITY.md',predeclared_failure_branch=m['model'])
    out['limits'].update(wall_clock_and_seal_reserve='no time ceiling, full local audit',resource_limits=s['budget'])
    out['ability'].update(query_schema_hash=digest(E/'data11.py'),public_query_generator_hash=digest(E/'public11.py'),
       deployment_query_budget=7,window_stop_and_binding_rules=s['question'],partial_bounds_and_unknown_rule='exclude incomplete panels',
       optimal_vs_satisfying_action_masks='any admissible success',witness_replay_coverage='CAPABILITY.md',W_trial_budget=4,
       inference_pruning_audit='REVIEW.md',differential_reference_trace='external proof_dev.json')
    log(D/'RUN_LOCK.json',out)
    print([(r['origin'],r['states'],r['matchedFirst'])for r in exposure])
if __name__=='__main__':run()
