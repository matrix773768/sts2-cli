"""Separate evidence reader. No planner, trial runner, selector or table writer."""
from ctxss import *
import access,ctx
def run():
    assert git('rev-parse','HEAD')==BASEss and not git('diff','--name-only')
    assert git('branch','--show-current')=='research/m1-rep-9d2a'
    dev=access.load_dev();assert len(dev)==8192 and len(set(dev.values()))==2401
    f=read(Zss/'lock.json');assert f==read(Dss/'LOCK.json')
    for path,h in f['dependencies'].items():assert hashfile(W/path)==h
    for path,h in f['code'].items():assert hashfile(Hss/path)==h
    assert hashfile(access.RECEIPT)==read(Zss/'plan.json')['panel']
    assert not (ctx.DL/'lock.json').exists()
    def csvs(name):
        with (Dss/(name+'.csv')).open(encoding='utf8',newline='')as inp:return list(csv.DictReader(inp))
    menus=read(Zss/'menu.gz');assert not menus['issues']
    positive={k for k,a,b,h in menus['positive'] if a>=b>0}
    roles={r['entry']:r for r in ctx.math1.read(M/'panel-split.csv')}
    cohort=read(Zss/'set-ABC.gz')
    assert sha(raw(cohort))==f['identities']
    assert len(cohort)==len({r['donor']for r in cohort})==56
    assert len({raw([r['enc'],r['cards'],r['pots'],r['rels']])for r in cohort})==56
    chosen={r['entry']:r for r in cohort}
    donors={};stages=Counter();staged=read(Zss/'ledger.gz')
    assert len(staged)==8192
    for r,(entry,donor,status,evidence) in zip(read(Zss/'map-ABC.gz'),staged,strict=True):
        access.require_dev(dev,entry,donor)
        assert (entry,donor)==(r['entry'],r['donor'])
        assert roles.pop(entry)==dict(entry=entry,world_key=donor,room=r['room'],part=r['part'])
        assert donors.setdefault(donor,r['part'])==r['part']
        assert not r['rrb'] and status['J']=='unconnected'
        ok=r['rank']in positive
        assert ok==bool(not r['remaining']) and (status['ABC']!='refused')==ok
        assert r['wide']==int(ok and not r['added'])
        stages[r['room'],'wide']+=r['wide']
        stages[r['room'],'new']+=ok
        if entry not in chosen:
            assert evidence is None and status['ABC']in ('refused','untried')
        else:
            assert chosen[entry]==r and ok and status['ABC']=='win'and evidence['result']=='win'
            assert status['adapter']==('win'if r['wide']else'refused')
            stages[r['room'],'win']+=1
    assert not roles and len(donors)==2401 and len(positive)==1749
    dispatch=Counter();proof=read(Zss/'reviewed.json')
    names=csvs('BATTLES');billing=csvs('BILLING');root=csvs('ROOTS')
    assert len(names)==56 and len(billing)==224 and len(root)==291
    for r,row in zip(cohort,names,strict=True):
        k=r['rank'];p=Zss/f'cold/{k}.gz';cert=read(p)
        assert hashfile(p)==row['cold']==proof['cold'][k]
        charges=[x for x in billing if x['case']==row['case']]
        assert len(charges)==4 and len({x['receipt'] for x in charges})==1
        primary=read(Zss/f'run/{k}.gz')
        if r['wide']:assert primary['adapter']['tape']==primary['D']['tape']
        for idx,side in enumerate(('run','reverse')):
            pair=read(Zss/f'{side}/{k}.gz')
            for arm in 'UD':
                rec=pair[arm];after=rec['after'];before=rec['before']
                times=[a-b for a,b in zip(after,before,strict=True)]
                assert min(times)>=0 and sum(times[1:4])==rec['cpu']
                [item]=[x for x in charges if x['arm']==arm and int(x['trial'])==idx+1]
                assert float(item['cpu_ms'])*1e6==rec['cpu'] and item['receipt']==rec['full']['fingerprint']
                assert rec['states']==primary['D']['states']and rec['tape']==primary['D']['tape']
                dispatch[side,arm]+=rec['cpu']
        z=primary['D'];qs=z['quotes']
        assert len(qs)==int(row['calls'])
        assert all(0<=q['unseen']<=q['den']and q['closed']>0 and not q['open']for q in qs)
        assert [a for q in qs for a in q['path']]==[t['action']for t in z['states']]
        assert len(cert['events'])==int(row['steps'])==len(z['tape'])
        assert sum(v[1]for v in cert['events'])==int(row['physical_hot'])
        assert sum(v[4]for v in cert['events'])==int(row['loss'])==sum(max(a-b,0)for x in z['full']['paid']for a,b in x)
        segs=[x for x in root if x['case']==row['case']]
        assert ''.join(x['route']for x in segs)==row['route']
        for metric in ('nodes','edges','fast','hits','rows','drawn','truncated','discarded'):
            assert sum(int(v[metric])for v in segs)==sum(q[metric]for q in qs)==int(row[metric])
    for k in csvs('POWER'):
        v=cohort[int(k['case'][1:])-1]
        cert=read(Zss/('cold/'+v['rank']+'.gz'))['refs'][k['arm']]
        assert all(int(k[n])==cert[n] for n in ('loss','dead','drink','discard','card_loss'))
    for r in read(Zss/'compat.gz'):
        assert len({(x['q']['path'],x['q']['estimate'],x['q']['edges'])for x in r['runs'].values()})==1
    assert len(csvs('COST'))==20 and len(csvs('J'))==18
    assert len(csvs('PROFILE'))==16 and len(csvs('JOINT'))==6222
    totals=csvs('ENCOUNTERS')
    for t in totals[-3:]:
        for k in ('n','wide','ABC','tested','new','kept','wins','denied'):
            assert sum(int(x[k])for x in totals[:-3]if t['room']in ('ALL',x['room']))==int(t[k])
    assert set(hashfile(p)for p in (Zss/'pilot').glob('*.gz'))|set(hashfile(p)for p in (Zss/'try').glob('*.gz'))==set(f['stage_sha'])
    data=dict(files=srcss(),lock=hashfile(Zss/'lock.json'),csv={p.name:hashfile(p)for p in Dss.glob('*.csv')},
        totals={str(k):v for k,v in stages.items()},cpu_ns={str(k):v for k,v in dispatch.items()},
        evidence={k:hashfile(Zss/k)for k in ('reviewed.json','menu.gz','bounds.gz','profile.gz','ledger.gz')},
        rows=len(names),quotes=len(root),access=hashfile(access.RECEIPT),training=0,at=now())
    print(data['totals'],data['cpu_ns'])
    putss(Dss/'REVIEW.json',data)
if __name__=='__main__':run()
