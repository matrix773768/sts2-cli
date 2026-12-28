"""Bounded local archive. Re-read with 'verify'. Writes only this experiment."""
from env5 import *
import zipfile
BUNDLE=ROOT.parent/'COMBAT-NNUE-5-results.zip'
def inventory(base,ignore=()):
    out={}
    for f in sorted(base.rglob('*')):
        if not f.is_file():continue
        assert f.resolve()==f and base in f.resolve().parents
        k=f.relative_to(base).as_posix()
        if k not in ignore:
            assert not k.endswith(('.part','.pyc'))
            out[k]=[f.stat().st_size,digest(f)]
    return out
def resources():
    jobs=[get(f)for f in sorted((OUT/'jobs').glob('*.json'))]
    assert jobs and all(q['active']==0 for q in jobs)
    times=sorted((v['at']+d,i,sign*v['peak'])for i,v in enumerate(jobs)for sign,d in [(1,0),(-1,v['elapsed'])])
    live=maximum=0
    for _,i,d in times:live+=d;maximum=max(live,maximum)
    return dict(receipts=len(jobs),failed=sum(v['result']!=0 for v in jobs),active=sum(v['active']for v in jobs),
        disk_min=min(v['free']for v in jobs),peak_job=max(v['peak']for v in jobs),overlap_bound=maximum,
        limit_per_job=max(v['limit']for v in jobs),allocated=max(get(v)['mem']for v in (OUT/'weights').glob('*/meta.json')),
        reserved=max(get(v)['reserve']for v in (OUT/'weights').glob('*/meta.json')))
def ready():
    import ast
    check_v2()
    p=get('lock.json')
    assert get('final-read.json')['lock']==digest(OUT/'lock.json')
    for f,h in p['integrity'].items():assert digest(OUT/f)==h
    for n,h in p['code'].items():
        if n!='job.py':assert digest(HOME/n)==h
    for n,h in p['trained'].items():assert digest(OUT/f'weights/{n}/model.bin')==h
    for f in HOME.glob('*.py'):ast.parse(f.read_text('utf8'))
    assert len(tab('FIELD.csv'))>=120 and len(tab('RARE.csv'))==55
    assert len(tab('ALIGNED.csv'))==32 and len(tab('WITNESSES.csv'))==204
    assert len(tab('ALIAS.csv'))==918 and len(tab('EXCLUDED.csv'))==42
    assert get('review-replay.json')['physical']['steps']==11382
    assert get('backup/read1/result.json')['roots']==18
    old=get('independent.json');assert old['panel_trials']==20 and old['max_p'][0]<20
    code=inventory(HOME)
    for f in code:assert f.endswith(('.py','.rs','.md','.gitattributes'))
    return p,code
def exports(lock):
    paths=['start.json','origin.json','lock.json','support.json','independent.json','backup/read1/result.json',
           'review-replay.json','final-read.json','tap-test.json','quotes/summary.gz','quotes/route.gz',
           'cold64.gz','boundary.gz','matches.gz','calib/pilot.gz','data/twin/parts.json','native-registry.gz',
           'audit/plan.csv','audit/seed-51.csv','audit/seed-173.csv']
    for name in lock['trained']:
        paths.extend(['weights/'+name+'/'+f for f in ('meta.json','model.bin','hist.gz')]+['cold/cpu1/'+name+'.json'])
    for sp in ['transfer','review']:
        paths.append(sp+'/selection.gz')
        for name in ('math-','native-'):
            paths.extend(['data/'+name+sp+'/x.'+suffix for suffix in ('bin','gz')]+['quotes/'+name+sp+'.gz'])
        for folder in ('reveal','static','plays','real'):
            paths.extend(f.relative_to(OUT).as_posix()for f in sorted((OUT/sp/folder).glob('*.gz')))
    for folder in ('field','case','history/diag1'):
        paths.extend(f.relative_to(OUT).as_posix()for f in sorted((OUT/folder).glob('*.gz')))
    return sorted(set(paths))
def checkzip(path):
    with zipfile.ZipFile(path)as z:
        assert z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        manifest=json.loads(z.read('files.json'))
        assert set(manifest)==set(z.namelist())-{'files.json'}
        for n,h in manifest.items():assert sha(z.read(n))==h,n
        return len(manifest)
def create():
    guard();p,code=ready();assert not BUNDLE.exists()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==BASE
    assert subprocess.check_output(['git','branch','--show-current'],cwd=ROOT).decode().strip()==get('start.json')['branch']
    for name in ['REPORT.md','AUDIT.md','METHOD.md','CASES.md','EVIDENCE.md','TABLES.md']:assert (DOC/name).is_file()
    priv=inventory(OUT,['closed.json'])
    core=dict(base=BASE,lock=digest(OUT/'lock.json'),start=get('start.json'),tier='L+',models=p['trained'],
        audit=get('final-read.json'),stats=get('independent.json'),resources=resources(),
        run='sts2-assets/experiment-logs/combat-nnue-5/run01',evidence_sha=sha(raw(priv)),
        files=len(priv),bytes=sum(v[0]for v in priv.values()),code_sha=sha(raw(code)),zip=BUNDLE.name)
    save(DOC/'RECEIPT.json',(json.dumps(core,ensure_ascii=False,indent=2)+'\n').encode())
    docs=inventory(DOC)
    listing={**{'experiments/combat-nnue-5/'+n:HOME/n for n in code},
             **{'docs/combat-nnue-5/'+n:DOC/n for n in docs},
             **{'evidence/'+n:OUT/n for n in exports(p)}}
    index={}
    with zipfile.ZipFile(BUNDLE,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for name,f in listing.items():
            data=f.read_bytes();h=sha(data)
            if name.startswith('evidence/'):assert h==priv[name[9:]][1]
            z.writestr(name,data);index[name]=h
        z.writestr('files.json',raw(index))
    assert checkzip(BUNDLE)==len(listing)
    assert inventory(HOME)==code and inventory(DOC)==docs
    assert watch()>100_000_000_000
    proof=dict(**core,closed_at=now(),code=code,docs=docs,private=priv,free=watch(),
                package=dict(name=BUNDLE.name,n=len(index),bytes=BUNDLE.stat().st_size,sha=digest(BUNDLE)))
    sig=save('closed.json',proof)
    print(sig,proof['package'],proof['files'],proof['bytes'],watch())
def verify():
    lock,code=ready()
    q=get('closed.json')
    assert inventory(DOC)==q['docs']and code==q['code']
    assert inventory(OUT,['closed.json'])==q['private']and sha(raw(q['private']))==q['evidence_sha']
    assert checkzip(BUNDLE)==q['package']['n'] and digest(BUNDLE)==q['package']['sha']
    assert resources()==q['resources']
    print('verified',digest(OUT/'closed.json'),q['package'],q['resources'],watch(),now())
if __name__=='__main__':{'create':create,'verify':verify,'resources':lambda:print(resources(),watch(),now())}[sys.argv[1]]()
