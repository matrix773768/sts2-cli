"""Final inventory, byte check and local delivery. Run directly after all jobs exit."""
from tnenv import *
from datetime import datetime
import ast,re,zipfile
import light2
from proofguard import LOCKS
def stamp():return datetime.now().astimezone().isoformat()
def inventory(folder,exclusion=''):
    assert folder.is_dir() and folder.resolve()==folder
    out={};todo=[folder]
    while todo:
        sub=todo.pop()
        with os.scandir(sub)as it:
            for f in it:
                if f.name=='__pycache__':continue
                stat=f.stat(follow_symlinks=False)
                assert not(getattr(stat,'st_file_attributes',0)&0x400),f.path
                p=Path(f.path)
                if f.is_dir(follow_symlinks=False):todo.append(p);continue
                if p==folder/exclusion:continue
                assert f.is_file(follow_symlinks=False)
                out[p.relative_to(folder).as_posix()]=[stat.st_size,digest(p)]
    return out
def readtab(name):
    return list(csv.DictReader((DOC/(name+'.csv')).open(encoding='utf8')))
def everything():
    assert OUT.name=='run01' and not(OUT/'hold').exists()
    refs=get('parents.json')
    assert len(refs)>=5000
    assert all(digest(OUT/n)==v for n,v in LOCKS.items())
    for path,h in refs.items():
        f=ROOT.parent/path
        assert digest(f)==h,f
    return dict(inputs=refs,code=inventory(HOME),docs=inventory(DOC,'RECEIPT.json'),private=inventory(OUT,'closed.json'))
def resources():
    jobs=[get(p)for p in sorted((OUT/'jobs').glob('*.json'))]
    start=get('start.json')
    assert jobs and all(r['active']==0 and 0<r['peak']<r['limit']and r['free']>100e9 for r in jobs)
    assert all(r['at']+r['elapsed']<start['end'] for r in jobs)
    assert start['base']==BASE and start['pre_free']>100e9
    return dict(count=len(jobs),failures=[j['args']for j in jobs if j['result']],
        last_exit_epoch=max(j['at']+j['elapsed']for j in jobs),min_free=min(j['free']for j in jobs),
        peak_per_job=max(j['peak']for j in jobs),max_active_on_return=max(j['active']for j in jobs))
def verify_paths():
    for p in HOME.glob('*.py'):ast.parse(p.read_text('utf8'),str(p))
    textfiles=[HOME/'README.md',*DOC.glob('*.md')]
    allowed=['REPORT','RUNBOOK','MATRON','AUDIT','TRANSFER','NORTH','SOUTH','INVENTORY','NODES']
    assert all((DOC/(name+'.md')).is_file()for name in allowed)
    for p in textfiles:
        for link in re.findall(r'\]\(([^)]+)\)',p.read_text('utf8')):
            file=(p.parent/link.split('#')[0]).resolve()
            if file!=DOC/'RECEIPT.json':assert file.is_file(),(p,link)
    for p in [*HOME.glob('*.py'),*(HOME/'src').glob('*.rs'),*textfiles]:
        bits=p.read_bytes()
        assert b'\r'not in bits and bits.endswith(b'\n')
        assert all(s.rstrip(b'\t ')==s for s in bits.splitlines()),p
    for p in DOC.glob('*.csv'):
        assert all(not s.endswith((b' ',b'\t'))or s.endswith(b'AssertionError ')for s in p.read_bytes().splitlines()),p
    assert len(readtab('RECIPES'))==22 and sum(int(q['failed'])for q in readtab('RECIPES'))==68
    assert len(readtab('LAYOUT'))==7 and sum(int(q['failed'])for q in readtab('LAYOUT'))==22
def validate():
    verify_paths()
    ex=get('curtain.json');cold=get('cold/last.json')
    assert len(ex['cases'])==18 and sum(ex['nodes'].values())==265
    assert len(ex['rejected'])==len(get('cold/rejected.json'))==9
    assert cold['reader']==pin(HOME/'puretree.py') and len(cold['trees'])==32
    for z in cold['trees']:assert digest(OUT/z['path'])==z['digest']
    assert digest(G1)==G1HASH
    assert get('north/lock.json')['quarantine']==['44_6']and not get('south/lock.json')['quarantine']
    origin=get('cold/old-final/total.json')['totals']
    assert origin['runs']==536 and origin['commands']==7145 and origin['decisions']==2074
    assert get('cold/forward.json')['decisions']==1102
    assert get('mat-check/native.gz')['paid']==60 and get('mat-check/witness.gz')['hp']==18
    import matron_bound,matron_report
    matron_report.main('verify','mat-pass/Leaf,mat-pass/Press,mat-pass/Rotate')
    matron_bound.main('verify')
    import matron_late,matron_integrity
    matron_late.result('verify')
    matron_integrity.inspect()
    return dict(light=light2.check(DOC),shadow=len(ex['cases']),node_rejects=len(ex['rejected']),reader=cold['stats'],
        native=origin,tree_rejects=len(get('cold/rejected.json')),jobs=resources())
def export(pack):
    dst=ROOT.parent/'COMBAT-TREE-2-NIGHT-results.zip'
    files={(root/name).relative_to(ROOT).as_posix():root/name for root,group in
           [(HOME,pack['code']),(DOC,[*pack['docs'],'RECEIPT.json'])]for name in group}
    # Local, lightweight public records only. Exclude all executables, model
    # weights, native prefix traces and the separate private identity table.
    files['public/TREE2.public.jsonl.gz']=OUT/'taste/public.jsonl.gz'
    if not dst.exists():
        with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=7)as z:
            for name,p in sorted(files.items()):z.write(p,name)
    with zipfile.ZipFile(dst)as z:
        assert z.testzip()is None and len(z.infolist())==len(files)
        for name,p in files.items():assert z.read(name)==p.read_bytes(),name
    print('bundle',dst,len(files),dst.stat().st_size,digest(dst))
def main(mode):
    assert mode in ('preview','seal','verify','export','scope')
    at=time.time();free=watch()
    if mode=='scope':
        data=inventory(OUT,'closed.json')
        print('local',len(data),sum(n for n,h in data.values()),'time',time.time()-at)
        return
    if mode=='seal':assert free>100e9 and time.time()<get('start.json')['end'] and not(OUT/'closed.json').exists()
    checks=validate()
    pack=everything()
    buf=raw({k:dict(sorted(v.items()))for k,v in pack.items()})+b'\n'
    brief=dict(task='COMBAT-TREE-2-NIGHT',base=BASE,scope='A10 Ironclad Act 1 DEV. No promotion, no training',
        local=OUT.relative_to(ROOT.parent).as_posix(),inputs=LOCKS,start=get('start.json'),
        previous=C1,public_nodes=digest(OUT/'taste/public.jsonl.gz'),g1=G1HASH,manifest=sha(buf),
        counts={k:len(v)for k,v in pack.items()},bytes={k:sum(n for n,h in pack[k].values())for k in ('code','docs','private')},
        **checks)
    print(mode,brief['manifest'],brief['counts'],brief['bytes'],checks['jobs']['count'],checks['jobs']['min_free'],flush=True)
    if mode=='seal':
        rec=dict(brief,sealed=stamp(),free_before_write=watch())
        env1.write(DOC/'RECEIPT.json',rec)
        save('closed.json',buf)
    if mode in ('verify','export'):
        rec=read(DOC/'RECEIPT.json')
        assert {k:v for k,v in rec.items()if k not in ('sealed','free_before_write')}==brief
        assert (OUT/'closed.json').read_bytes()==buf
        if mode=='export':export(pack)
    print('wall',round(time.time()-at,2),'free',free,watch(),'time',stamp())
if __name__=='__main__':main(sys.argv[1])
