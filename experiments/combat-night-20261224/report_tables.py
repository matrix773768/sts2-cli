"""Summarize independently checked source ledgers, with the acceptance rule frozen before late.
No new encounters, no runtime model updates, no inferred interpolation."""
from nbase import *
from ncp import csvtext
from statistics import fmean
import csv,io,math
curves=('a1','ah1','curve1','hard1','joint1','learn1','learnhard','head1','headhard','twins','twinhard','h11','ad1','adh','ladder','late','latelink')
panels=('f1','f2','f3','f4','f5','f6')
def fmt(q):
    return {k:(float(f'{x:.10g}') if type(x)==float else x)for k,x in q.items()}
def trim(q):
    for k,v in q.items():
        if isinstance(v,str)and '.' in v:
            try:q[k]=float(f'{float(v):.9g}')
            except ValueError:pass
    return q
def dump(name,rows):
    assert rows
    return put(D/(name+'.csv'),csvtext([trim(fmt(x)) for x in rows]))
def extract(file):
    with file.open(encoding='utf-8-sig',newline='')as f:
        yield from csv.DictReader(f)
def ancestry(study,xs,curve):
    manifest=read(curve/'index.json')
    path=T/'roots'/study;proof=read(path/'main/second.gz')
    assert manifest['sources']==fh(path/'main/second.gz')
    assert proof['proof']==fh(path/'done.gz')and not proof['disagreement']
    for n,digest in manifest['files'].items():
        f=curve/(n+'.csv')
        assert fh(f)==digest
        for x in extract(f):
            assert x['study']==study
            if n!='slices' or study in ('late','latelink','joint1','ad1','adh','ladder'):xs[n].append(x)
    return proof
def proofmap(path):
    v=read(path/'verified.json')
    m=read(path/'paired/main.json')
    z=read(path/'paired/independent.json')
    assert m['inputs']==fh(path/'verified.json')and z['inputs']==fh(path/'paired/main.json')
    assert v['results']==fh(path/'matrix.gz') and z['billing']==fh(path/'paired/ordering.csv')
    return v,m,z
def totals(path):
    tag=path.name
    v,m,z=proofmap(path);p=path/'paired'
    rows=list(extract(p/'slices.csv'))
    groups={(x['base'],x['test']):x for x in rows if x['group']=='all'}
    result=[];table=[]
    for pair,d in sorted(m['scores'].items()):
        a,b=pair.split('-');g=groups[a,b];u=d['summary']
        witness=z['stats'][pair]
        assert witness['n']==u['n']==int(g['n'])
        assert int(g['plus'])==witness['rescue']and int(g['minus'])==witness['dropped']
        for slt in ('main','world',*sorted(u['by_cell'])):
            point=u[slt]if slt in ('world','main')else u['by_cell'][slt]
            q=dict(study=tag,base=a,test=b,weight=slt)
            for k in ('hp','rescued_net','saved_potions','policy_ms','worker_s','steps'):
                lo,hi=u['intervals'].get(slt,{}).get(k,[None,None])
                q[k]=point[k];q[k+'_lo']=lo;q[k+'_hi']=hi
            table.append(q)
        fig=dict(study=tag,base=a,test=b,n=u['n'],donors=u['donors'],unresolved=len(d['missing']),
            reps=u['draws'],all_cells=int(u['all_cells']),invalid_boot=u['main_empty'],delta=u['main']['hp'],
            lo=u['intervals']['main']['hp'][0],hi=u['intervals']['main']['hp'][1],
            world=u['world']['hp'],boss=u['by_cell']['2.Boss']['hp'],base_death=g['ref_deaths'],death=g['test_deaths'],
            rescue=witness['rescue'],drop=witness['dropped'],saved=u['main']['saved_potions'],win=u['main']['rescued_net'],
            more_ms=u['main']['policy_ms'],cpu_s=u['main']['worker_s'],better=g['better'],worse=g['worse'],equal_tape=g['same'],
            largest=d['remove']['largest'],leave_out=d['remove']['excl'])
        result.append(fig)
    rate=m['time'];e=rate['seconds']
    timing=dict(study=tag,entries=v['entries'],attempts=v['attempts'],unresolved=v['unresolved'],arms=len(m['arms']),
        new=rate['new'],qualified=rate['qualified'],cache=rate['reused'],missing_groups=rate['no_meter'],active_s=e['work'],
        total_s=e['total'],cpu_s=e['cpu'],job_cpu_s=e['used'],active_qps=rate['rate'],job_qps=rate['rate_job'],donor_p95=rate['donor_p95'])
    arms=[dict(study=tag,**x)for x in extract(p/'arms.csv')if not x['group'].startswith('enc/')or tag in ('f5','f6')]
    return dict(STATUS=[timing],DELTA=result,INTERVALS=table,COUNTS=arms,
        SLICES=[dict(study=tag,**x)for x in rows if tag in ('f5','f6')or not x['group'].startswith('enc/')],
        ORDERS=list(extract(p/'ordering.csv')))
def pack():
    reports={};xs=defaultdict(list);checks={};cs=[];trajectories=[]
    for study in curves:
        proof=ancestry(study,xs,T/'curves'/study)
        checks[study]=dict(hash=fh(T/'curves'/study/'index.json'),unresolved=len(proof['skip']),conflict=proof['disagreement'])
        for name,x in proof['links'].items():cs.append(dict(study=study,arm=name,**x))
        p=T/'roots'/study;done=read(p/'done.gz');meta=read(p/'lock.json')
        trajectories.append(dict(study=study,source=meta['source'],binary=meta['build'],positions=meta['size'],arms=len(meta['order']),
            missing=len(proof['skip']),workers=meta['n'],cpu=done['cpu'],work=done['wall'],total=done['elapsed'],job=done['job'],
            raw_checks=len(proof['full_raw']),stamp=checks[study]['hash']))
    xs['equality']=cs;xs['time']=trajectories
    for name,rows in xs.items():reports['ROOT-'+name.upper()]=dump('ROOT-'+name.upper(),rows)
    groups=defaultdict(list)
    for tag in panels:
        for k,v in totals(T/'fixed'/tag).items():groups[k].extend(v)
        checks[tag]=dict(hash=fh(T/'fixed'/tag/'paired/independent.json'))
    for name,rows in groups.items():reports['FIXED-'+name]=dump('FIXED-'+name,rows)
    raw=T/'roots/late';evidence=read(raw/'cold.json')
    assert fh(raw/'win-gaps.csv')==evidence['gaps']
    reports['WIN-GAPS']=put(D/'WIN-GAPS.csv',(raw/'win-gaps.csv').read_bytes())
    reports['CRITERIA']=dump('CRITERIA',score())
    put(D/'TABLES.json',dict(readers=checks,tables=reports,main=fh(T/'root-freeze.json'),
        extraction=fh(Path(__file__)),note='intervals describe these panels. Only primary common roots of late are held out from our fitting.'))
    print(reports)
def score():
    lock=read(T/'root-freeze.json');assert fh(T/'root-freeze.json')==fh(D/'FINAL-LOCK.json')
    assert fh(D/'DECISION.md')==lock['decision']
    for file,k in lock['reading'].items():assert fh(H/file)==k
    for tag,y in lock['fixed'].items():
        panel=read(T/'fixed'/tag/'spec.json')
        assert panel['count']==y['size'] and set(panel['arms'])==set(y['arms'])
    frozen=lock['practical'];path=T/'roots/late';cfg=read(path/'lock.json')
    assert cfg['order']==lock['args'][6].split(',') and cfg['size']==int(lock['args'][3])
    assert cfg['codes']==lock['codes']and cfg['cfg']==lock['configuration']
    cold=read(path/'cold.json')
    assert cold['primary']==fh(path/'done.gz')
    stats=read(path/'main/groups.gz')
    test=read(path/'main/second.gz')
    assert test['summary']==fh(path/'main/groups.gz')and not test['disagreement']
    linked=T/'roots/latelink'
    witness=read(linked/'main/second.gz');assert not witness['disagreement']
    first=read(linked/'lock.json')
    assert first['indices']==list(range(lock['front']))
    fronts=defaultdict(Counter)
    for name,threshold,g in read(linked/'main/front.json'):fronts[name].update(g)
    fixed={}
    for level in ('f4','f5','f6'):
        d=T/'fixed'/level
        info,m,_=proofmap(d)
        prices={q['arm']:float(q['cost']) for q in extract(d/'paired/arms.csv')if q['group']=='all'}
        fixed[level]=prices,m['scores'],info
    baseline=stats['P']['all'];wref=stats['W']['all']
    rows=[]
    def ratio(p,q):return p/q if q else None
    for name in sorted(stats,key=lambda v:stats[v]['all']['cost']):
        r=stats[name]['all'];front=fronts[name]
        complete=not test['skip']and r['roots']==cfg['size']and not r['invalid']
        def greater(x,y,k):return bool(y and x/y>=frozen[k])
        criteria=dict(complete=complete,
           w_only=greater(r['found'],r['exclusive'],'min_exclusive'),hold=bool(r['had']and r['lost']/r['had']<=frozen['max_lost']),
           near=greater(r['near_any'],r['has_c'],'min_near'),win=bool(r['w_win']and not (r['lose_win'] or r['worse_win'])),
           reveal=greater(r['bare_keep'],r['bare'],'min_reveal'),
           frontier=not witness['skip'] and greater(front['no_worse'],front['groups'],'min_match_front'))
        strict=bool(complete and r['target'] and r['target']==r['hit'])
        level=next((v for v in ('f5','f4')if name in fixed[v][0]),None)
        longest=next((v for v in ('f6','f5','f4')if name in fixed[v][0]),None)
        fc=fs=fw=fp=ww=hp=win=pot=bp=None
        if level:
            times,scores,meta=fixed[level];fw=times[name]/times['W'];fp=times[name]/times['P']
            ww=(times['W']-times[name])/1e6
            if name=='W':hp=win=pot=bp=0.
            elif name=='P':
                s=scores['P-W']['summary'];rd=s['intervals']['main']
                hp,win,pot=[-rd[k][1]for k in ('hp','rescued_net','saved_potions')]
                bp=-s['by_cell']['2.Boss']['hp']
            else:
                s=scores['W-'+name]['summary'];rd=s['intervals']['main']
                hp,win,pot=[rd[k][0]for k in ('hp','rescued_net','saved_potions')]
                bp=s['by_cell']['2.Boss']['hp']
        if longest:
            t=fixed[longest][0];fc=t[name]/1e6;fs=t[name]/t['P']
        criteria.update(sample=bool(level and not fixed[level][2]['unresolved']),
            hp=hp is not None and hp>=frozen['min_hp_lo'],survival=win is not None and win>=frozen['min_net_win_lo'],
            consumption=pot is not None and pot>=frozen['min_item_lo'],boss=bp is not None and bp>=frozen['min_final_boss_point'])
        able=all(criteria.values())
        cost=r['cost']/baseline['cost'];cp=(wref['cost']-r['cost'])/r['roots']/1e6
        assert math.isclose(r['cost_avg'],r['cost']/r['roots']/1e6)
        low,high=frozen['cpu_band']
        rows.append(dict(arm=name,roots=r['roots'],strategy_ms=r['cost_avg'],vs_P=cost,vs_W=r['cost']/wref['cost'],
          propose_vs_P=r['proposal']/baseline['proposal'],propose_vs_W=r['proposal']/wref['proposal'],
          near_P=int(low<=cost<=high),hit=r['hit'],target=r['target'],found=r['found'],exclusive=r['exclusive'],
          lost=r['lost'],had=r['had'],near=r['near_any'],scored=r['has_c'],win_miss=r['lose_win'],worse_hp=r['worse_win'],
          retained=r['bare_keep'],direct=r['bare'],front_match=front['no_worse'],front_total=front['groups'],
          pass_strict=int(strict),pass_practical=int(able),missed=' '.join(k for k,x in criteria.items()if not x),
          pair=level,paired_vs_P=fp,paired_vs_W=fw,hp_lower=hp,net_win_lower=win,saved_lower=pot,boss2=bp,
          largest=longest,largest_cpu_ms=fc,largest_ratio=fs,largest_near=int(low<=fs<=high)if fs else None,
          potential_ms_per_decision=max(0.,cp)if able else None,potential_ms_per_fight=max(0.,ww)if able else None))
    return rows
if __name__=='__main__':pack()
