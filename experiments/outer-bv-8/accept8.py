"""Final cross-checks of lineage, raw assignments, reference tables and statistics before archival."""
from bv import *
from evidence8 import filecheck
from collections import Counter
import public8 as pub,labels8
import zipfile
def alias(folder,s,step):
    a=load(U/f'{folder}/{s}-L.gz');w=a['world']
    row=next(v for v in pub.candidates(a) if v['step']==step)
    hdr=next(v for v in a['query'] if v['step']==step)
    q=pub.query(w,row,hdr)
    p=pub.visible(q)
    t=pub.progress(p,q['nodes'])
    inputs=[labels8.features(x,t,q['seen']) for x in pub.builds(p,row['ov']['candidates'])]
    return dict(seed=s,step=step,history=q['seen'],inputs=sig(inputs),law=sig(inputs[0]['bag']),
             prefix=sig(w['tape'][:step]),map=sig(q['nodes']))
def common():
    seen={v[2]:v[:2] for f in (U/'catalog/training').glob('*.gz') for v in load(f)['menus']}
    hits={(s,t,key) for z in load(U/'reconciliation/confirm.gz').values() for s,k,t,key in z['keys'] if key in seen}
    out=[]
    for s,t,key in sorted(hits):
        new=alias('confirm',s,t);old=alias('training',*seen[key])
        assert all(new[name]!=old[name] for name in ['law','seed','inputs','prefix','map'])
        out.append(dict(id=key,confirmation=new,training=old))
    return out
def compare_tables():
    lock=load(OUT/'confirmation-lock.json')
    keys=lock['seeds']
    assert keys==roles()['confirm'][:lock['count']]
    assert int(lock['capacity_rate']*(lock['seconds']-180)/4)//64*64==len(keys)
    assert keys==[int(r['world']) for r in readcsv(OUT/'roster.csv')]
    stats=load(OUT/'paired.json')
    linked=load(OUT/'boss.json')
    results={}
    for metric,v in stats.items():
        a=readcsv(OUT/(metric+'.csv'))
        assert [int(r['world']) for r in a]==keys
        for k in ARMS:
            agg=Counter(r[k] for r in a)
            assert agg['?']==v['arms'][k]['unknown'] and agg['1']==v['arms'][k]['yes']
        for pair,m in v['pairs'].items():
            flip=Counter((r[pair[0]],r[pair[2]]) for r in a)
            assert flip['1','0']==m['rescues'] and flip['0','1']==m['losses']
            assert sum(q for p,q in flip.items() if '?' not in p)==m['complete']
            assert abs((m['rescues']-m['losses'])*100/m['complete']-m['diff_pp'])<1e-10
        results[metric]=len(a)
    info=load(OUT/'behavior.json')
    for k in ARMS:
        d=info['arms'][k]
        assert d['n']==len(keys)
        for j in ['1','2']:
            b=d['boss']['act/'+j]
            assert stats['reach'+j]['arms'][k]['yes']==b['reach']
            assert stats['clear'+j]['arms'][k]['yes']==b['won']
    for pair,z in linked.items():
        count=sum(z['enemy/'+h]['net'] for h in ('THE_INSATIABLE_BOSS','KAISER_CRAB_BOSS','KNOWLEDGE_DEMON_BOSS'))
        assert count==z['act/2']['net']
    return results
def main():
    from produce8 import pinned
    frozen=pinned()
    protect()
    assert not (U/'stop').exists()
    zip_path=Path.home()/'Downloads/OUTER-BV-8-handoff-v2.zip'
    assert digest(zip_path)==load(U/'start.json')['zip']
    with zipfile.ZipFile(zip_path) as f:
        files={Path(k).name:hashlib.sha256(f.read(k)).hexdigest() for k in f.namelist() if not k.endswith('/')}
    assert files=={p.name:digest(p) for p in H.iterdir() if p.is_file()}
    checks=[]
    for script,args in [(H/'bv8_ref.py',[]),(H/'bv8_check.py',['--test']),(E/'tests8.py',[])]:
        result=subprocess.run([sys.executable,'-X','utf8','-B',script,*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
        checks.append([script.name,result.stdout.decode().strip()])
    proof=load(OUT/'training-tensor-check.json')
    recheck=load(OUT/'recheck-training.json')
    training=load(OUT/'learning-lock.json')
    assert sum(recheck['seen'].values())+sum(proof['active'].values())==training['population']['n']
    for mode in ('training','dev','confirm'):
        assert digest(U/'reconciliation'/(mode+'.gz'))==load(OUT/('recheck-'+mode+'.json'))['digest']
    model=load(OUT/'trained.json')
    for rec in model['seeds']:
        assert rec['resumed_steps']==8 and rec['final']['cache']==training['cache']
        assert all(f['unique']==f['available'] for k,f in rec['exposure'].items() if k[0] in 'NR')
        for point in rec['curve']:
            assert digest(U/f"models/main/{rec['seed']}/{point['step']}.pt")==point['sha']
    z=load(OUT/'regret-lock.json')
    assert all(digest(OUT/k)==v for k,v in z['hashes'].items())
    refs=[load(p) for p in (U/'blocks/confirm').glob('*.gz')]
    n=len(load(OUT/'confirmation-lock.json')['seeds'])
    assert len(refs)==n//64 and sum(q['count'] for q in refs)==4*n
    log=load(OUT/'resources.json')
    assert log['telemetry']['min_free']>=100000000000 and list(log['telemetry']['ac'])==['1']
    assert all(x['count']==x['passed'] for x in log['retry'])
    assert not (U/'partial-confirm').exists()
    report=dict(attachment=files,tests=checks,confirmation=compare_tables(),aliases=common(),
        registration=digest(OUT/'registration.json'),models=model['frozen'],frozen=frozen['parent'],variants='LFPT',
        all_cold=sum(load(OUT/'recheck-confirm.json')['seen'].values()),reverse=load(U/'blocks/reverse/00000.gz')['count'],
        time=stamp(),elapsed=elapsed(),free=shutil.disk_usage(U).free,post_commit='git status and commit hash only')
    put(OUT/'checks.json',report)
    print('passed',report['all_cold'],report['reverse'],len(report['aliases']),stamp())
if __name__=='__main__':main()
