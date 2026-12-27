"""Tabulate audited DEV evidence. Never use prior prices for the new choices."""
import csv
import gzip
import json
import statistics as stats
from collections import Counter
from fractions import Fraction as F
from settle import OUT, DEST, ROOT, sha, write, write_table, UNIT

OLD=ROOT/'docs/combat-solve-8'
def load(p):
    with p.open('r',encoding='utf-8-sig',newline='')as f:
        return list(csv.DictReader(f))

def hp(n):
    return F(int(n),UNIT)

def present(row):
    return row['status'] in ('pass','wide')

def timings(rows):
    good=[r for r in rows if present(r)]
    passed=[r for r in good if r['status']=='pass']
    return dict(n=len(rows),finite=len(good),passed=len(passed),raw_pass=sum(int(r['coarse_pass'])for r in good),
        first_pass=sum(int(r['initial_pass'])for r in good),cost_over_two=sum(F(r['ev'])>2 for r in passed),
        local_over_two=sum(F(r['over_two_mass'])>0 for r in passed),
        covered_pass=sum(F(r['macro_mass'])>0 for r in passed),
        max_reserve_used=str(max((F(r['tail_spend'])for r in good),default=0)),
        max_roundoff=str(max((F(r['roundoff'])for r in good),default=0)),
        kept=sum(int(r['kept'])for r in good),built=sum(int(r['built'])for r in good),
        median_kept=stats.median(int(r['kept'])for r in good) if good else None,
        median_work=stats.median(int(r['built'])for r in good) if good else None,
        median_ms=stats.median((int(r['plan_ns'])+int(r['repair_ns']))/1e6 for r in good) if good else None,
        total_ms=sum(int(r['plan_ns'])+int(r['repair_ns']) for r in good)/1e6,
        full_with_lower_ms=sum(int(r['plan_ns'])+int(r['repair_ns'])+int(r['lower_ns'])for r in good)/1e6,
        mean_ev=stats.mean(float(F(r['ev']))for r in good)if good else None)

def compare(primary,free,explicit):
    """Compare all arms on every root. Shared floors are diagnostic only."""
    f={int(r['j']):r for r in free}
    e={int(r['j']):r for r in explicit}
    assert len(f)==len(free)==len(primary)==240
    assert len(e)==len(explicit)==240
    pairs=[]
    common=[]
    same_roots=[]
    costs=[]
    full_costs=[]
    control_ratios=[]
    verdicts=Counter()
    direct=Counter()
    for b in sorted(primary,key=lambda r:int(r['j'])):
        j=int(b['j'])
        a=f[j]
        c=e[j]
        assert a['rank']==b['rank'] and a['level']=='1' and b['level']=='3'
        assert c['rank']==a['rank'] and c['level']=='0'
        for r in (a,b,c):
            assert r['cap']=='18000' and r['lower_cap']=='42000' and r['style']=='2'
            assert r['edits']=='80' or (r['folder']=='compareC' and r['status'] in ('open','pass'))
            assert r['status'] in ('open','wide','pass')
        verdicts[a['status']+'_'+b['status']]+=1
        direct[c['status']+'_'+a['status']]+=1
        both=max([int(r['low']) for r in (a,b) if present(r)],default=0)
        best=max(both,int(c['low'] or '0'))
        row=dict(j=j,rank=b['rank'],room=b['room'],group=b['group'],shared_L=best,pair_L=both)
        for key,r in [('full',c),('free',a),('bank',b)]:
            row[key+'_source']=r['folder']
            row[key+'_status']=r['status']
            row[key+'_L']=r['low']
            row[key+'_U']=r['u1']
            row[key+'_ev']=r['ev']
            row[key+'_built']=r['built'] or r['nodes0']
            row[key+'_shared']=int(present(r) and int(r['u1'])<=best+2*UNIT)
            if key!='full':row[key+'_pair']=int(present(r) and int(r['u1'])<=both+2*UNIT)
            if present(r):
                assert hp(best)<=F(r['ev'])<=hp(r['u1'])
        if present(a) and present(b):
            costs.append(F(b['ev'])-F(a['ev']))
            same_roots.append(j)
        if all(present(r) for r in (a,b,c)):
            common.append(j)
            full_costs.append(F(a['ev'])-F(c['ev']))
        if a['rules0']==b['rules0']=='0' and a['nodes0']==b['nodes0']=='18000':
            control_ratios.append(int(b['plan_ns'])/int(a['plan_ns']))
        pairs.append(row)
    write_table(DEST/'MATCHED.csv',pairs)
    arms={'full':explicit,'free':free,'bank':primary}
    return dict(matrix_free_bank=verdicts,matrix_full_free=direct,
        gained_vs_full=[r['j']for r in pairs if r['free_status']=='pass' and r['full_status']!='pass'],
        lost_vs_full=[r['j']for r in pairs if r['full_status']=='pass' and r['free_status']!='pass'],
        common=len(common),common_free_bank=len(same_roots),bank_better=sum(z<0 for z in costs),
        free_vs_full=dict(lower=sum(z<0 for z in full_costs),same=full_costs.count(0),
                          higher=sum(z>0 for z in full_costs)),
        capped_no_rules=len(control_ratios),median_bank_to_free_ns=stats.median(control_ratios),
        same=costs.count(0),bank_worse=sum(z>0 for z in costs),mean_delta=float(sum(costs)/len(costs)),
        by_arm={k:dict(shared=sum(r[k+'_shared']for r in pairs),
                pair=sum(r[k+'_pair']for r in pairs) if k!='full'else None,
                alone=[r['j']for r in pairs if r[k+'_status']=='pass'and
                    sum(r[m+'_status']=='pass'for m in arms)==1],
                full=timings(v),common=timings([r for r in v if int(r['j'])in common]),
                all_work=sum(int(r['built']or r['nodes0'])for r in v),
                all_ms=sum(int(r['plan_ns'])+int(r['repair_ns']or '0') for r in v)/1e6)
                for k,v in arms.items()})

def combine():
    # All tables below are outputs of settle.py. Record exact source blobs too.
    tables={'metrics':'COMPARISON','more':'ADDITIONAL','selected':'DIAGNOSTIC',
            'paidD':'LOWER','redoneD':'REPLAY','symbolsD':'SYMBOLS','reference':'REFERENCE'}
    for name,base in tables.items():
        write(DEST/(base+'.csv'),(OUT/(name+'.csv')).read_bytes())
    raw=load(DEST/'COMPARISON.csv')+load(DEST/'ADDITIONAL.csv')+load(DEST/'DIAGNOSTIC.csv')+load(DEST/'REFERENCE.csv')
    for z in raw:
        p=OUT/z['folder']/(z['j']+'-'+z['level']+'.gz')
        assert z['sha256']==sha(p.read_bytes())
    index={(r['folder'],int(r['j']),int(r['level'])):r for r in raw}
    assert len(index)==len(raw)
    for j in (90,241):
        left,right=[json.loads(gzip.decompress((OUT/part/f'{j}-1.gz').read_bytes())) for part in ('replayE','restE')]
        assert left['witness']==right['witness'] and left['symbol'][0]==0 and right['symbol'][0]==1
        assert index['replayE',j,1]['status']==index['restE',j,1]['status']=='pass'
    old=load(OLD/'FINAL-CERT.csv')
    primary=[r for r in raw if r['folder']in ('bankD','extraD')]
    assert len(old)==256 and len(primary)==len({r['j']for r in primary})==240
    by_id={int(v['j']):v for v in primary}
    lower=load(DEST/'LOWER.csv')+load(DEST/'REPLAY.csv')
    extra=Counter()
    for r in lower:
        j=int(r['j'])
        assert r['rank']==by_id[j]['rank']
        extra[j]=max(extra[j],int(r['lower']))
    fin=[]
    for prev in old:
        j=int(prev['j'])
        result=dict(j=j,rank=prev['rank'],room=prev['room'],r_cert=prev['finite_certificate'],r_ev=prev['actual'])
        if j not in by_id:
            assert prev['status']=='finite'
            fin.append(dict(result,status='life',post='life'))
            continue
        x=by_id[j]
        assert x['rank']==prev['rank'] and x['room']==prev['room']
        result.update(status=x['status'],group=x['group'],enemy=x['enemy'],ev=x['ev'],U=x['u1'],L=x['low'],
                      proof=x['sha256'],toll=x['tail_spend'],macro_mass=x['macro_mass'],over_two_mass=x['over_two_mass'])
        choices=[v for v in (x,index.get(('depthD',j,3)))if v and present(v)]
        if choices:
            best=min(choices,key=lambda a:int(a['u1']))
            lo=max([extra[j]]+[int(v['low'])for v in choices])
            u=int(best['u1'])
            assert hp(lo)<=F(best['ev'])<=hp(u)
            result.update(post='pass'if u-lo<=2*UNIT else 'wide',post_U=u,post_L=lo,post_version=best['folder'],
                          post_ev=best['ev'],post_gap=str(hp(u-lo)))
        else:result.update(post='open')
        fin.append(result)
    write_table(DEST/'PANEL.csv',fin)
    sums={}
    matched=[]
    for group in ['known','hard']:
        for label,folder,k in [('full','compareC',0),('free','compareC',1),('post','seriesC',2),('bank','bankD',3)]:
            a=[r for r in raw if r['folder']==folder and int(r['level'])==k and r['group']==group]
            sums[group+'_'+label]=timings(a)
        # An already passed or open upper triggers zero proposals in either run.
        base=[r for r in raw if r['folder']=='compareC'and r['level']=='1' and r['group']==group]
        fair=[index['fairE',int(r['j']),1] if r['status']=='wide' else r for r in base]
        matched+=fair
        assert {int(a['j'])for a in fair if a['status']=='pass'}=={
            int(a['j'])for a in primary if a['group']==group and a['status']=='pass'}
        sums[group+'_free_repaired']=timings(fair)
    matched.extend(r for r in raw if r['folder']in ('addE','restE') and r['level']=='1')
    explicit=[r for r in raw if r['level']=='0' and (r['folder']in ('fullE','addE')
          or (r['folder']=='compareC'and r['status']!='wide'))]
    paired_control=compare(primary,matched,explicit)
    totals=timings(primary)
    for name in ['extra','Normal','Weak']:
        sums[name]=timings([r for r in primary if name in (r['group'],r['room'])])
    refs=[r for r in primary if r['group']=='known']
    assert len(refs)==64
    paired={}
    for key,data in [('free',matched),('bank',primary),('full',explicit)]:
        diff=[F(r['ev'])-F(old[int(r['j'])-1]['actual'])for r in data if r['group']=='known']
        assert len(diff)==64
        paired[key]=dict(avg=float(sum(diff)/len(diff)),same=diff.count(0),more=sum(y>0 for y in diff),
                         less=sum(y<0 for y in diff),max=float(max(diff)))
    paired['free_equal']=sum(F(index['compareC',int(r['j']),1]['ev'])==
                             F(index['compareC',int(r['j']),0]['ev'])for r in refs)
    post=Counter(r['post'] for r in fin)
    post_changed=[r['j']for r in fin if r['status']!='pass'and r['post']=='pass']
    comp=load(DEST/'SYMBOLS.csv')
    for r in comp:
        case=index[r['folder'],int(r['j']),3]
        assert case['sha256']==r['source'] and present(case)
    cmp=[r for r in comp if r['folder']!='depthD']
    assert len(cmp)==totals['finite']
    checks=[r for r in raw if r['folder']=='checkE']
    for r in checks:
        assert r['ev']==by_id[int(r['j'])]['ev']
    symbol=dict(replayed=len(comp),base=len(cmp),compressed_cases=sum(int(r['compressed'])>0 for r in cmp),
                total_full_s=sum(int(r['full_check_ns'])for r in cmp)/1e9,
                total_compact_s=sum(int(r['compact_check_ns'])for r in cmp)/1e9,
                paired_n=len(checks),paired_atom_check_s=sum(int(r['physical_ns'])for r in checks)/1e9,
                paired_symbol_check_s=sum(int(r['symbol_ns'])for r in checks)/1e9)
    cold=json.loads((OUT/'coldE.json').read_bytes())
    for r in cold:
        case=by_id[r['j']]
        assert r['pin']==case['sha256'] and case['ev']==r['ev']
    stats_cold={k:sum(r.get(k,0)for r in cold)for k in ('nodes','actions','first','second','rejects')}
    stats_cold['roots']=len(cold)
    lost=Counter('cycle' if int(r['cycles']) else 'nodes' if r['cap']==r['nodes0'] else 'other'
                 for r in primary if not present(r))
    summary=dict(base='3020494ef73272f0a92622a038e923388bf17331',overall=totals,groups=sums,
                 delta_r=paired,post=post,new=post_changed,symbol=symbol,cold=stats_cold,open=lost,
                 matched=paired_control)
    write(DEST/'SUMMARY.json',(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
    print(totals,paired,post,post_changed,symbol,lost)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    combine()
