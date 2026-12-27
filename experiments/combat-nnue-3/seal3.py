"""Preflight, seal and verify. No new experiments or overwrites at close."""
from env3 import *
import re,ast
from light3 import check

def inventory(folder,skip):
    out={}
    for f in sorted(folder.rglob('*')):
        if f==folder/skip or '__pycache__' in f.parts or not f.is_file():continue
        assert f.resolve()==f and folder in f.parents
        out[f.relative_to(folder).as_posix()]=[f.stat().st_size,digest(f)]
    return out
def parents():
    old=history('closed.json')
    assert pin(PREV/'closed.json')=='5383a1942835186180d9bdd095bcee63e652d299a4e160e6a353d41d2941283b'
    files={ROOT.parent/k:h for k,h in old['inputs'].items()}
    for k,(_,h) in old['code'].items():files[P2/k]=h
    for k,(_,h) in old['docs'].items():
        if k in ['ROSTER.csv','EVENTS.csv','BATTLES.csv','NATIVE.csv','MENUS.csv','SOURCE.json']:
            files[ROOT/'docs/combat-nnue-2'/k]=h
    for k in ['r2/full.exe','r2/experiment.rs','real/source.gz','dev.gz','enhancedNet/C.pt','enhancedNet/PC.bin',
            'enhancedNet/model.json','enhancedNet/C.json','screen/22250.gz',
            *[f'L/{i}.gz' for i in ['228','22250','25674','17210']]]:
        files[PREV/k]=old['private'][k][1]
    files[PREV/'closed.json']=pin(PREV/'closed.json')
    for f,h in files.items():assert digest(f)==h,str(f)
    return {f.relative_to(ROOT.parent).as_posix():h for f,h in files.items()}
def validate():
    assert OUT.name=='run01'
    from series3 import valid,sel
    cfg=valid()
    spec=get('lock.json')
    assert cfg['base']==BASE and pin(DOC/'DESIGN.md')==cfg['design'] and pin(DOC/'ROSTER.csv')==cfg['roster']
    assert pin(OUT/'kit/COMBAT-NNUE-3.md')==cfg['kit']
    assert pin(OUT/'kit/paired_nnue3.py')==pin(HOME/'paired_nnue3.py')
    assert pin(HOME/'physical3.py')==spec['driver'] and pin(HOME/'disagree3.py')==spec['diagnostic']
    for f,h in cfg['files'].items():
        if f in ('src/iteration.rs','sources3.py'):
            original=OUT/'as-locked'/f
            assert pin(original)==h and original.read_bytes()==(HOME/f).read_bytes()[:-1]+b'\r\n'
            assert original.read_text('utf8')==(HOME/f).read_text('utf8')
        else:assert pin(HOME/f)==h
    import compile3
    assert compile3.source()==(OUT/'v1/experiment.rs').read_text('utf8')
    assert len(get('cold/conditional.gz'))==3712 and not any(r['unresolved'] or r['net']!=r['charge'] for r in get('cold/conditional.gz'))
    for f in HOME.glob('*.py'):ast.parse(f.read_text('utf8'))
    for f in [HOME/'README.md',*DOC.glob('*.md')]:
        for link in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            if not link.endswith('RECEIPT.json'):assert (f.parent/link).is_file(),link
    metric=check(DOC)
    docs={}
    for arm in ['bank','F2','G2','F3','G3a','G3b','G3c']:
        d=OUT/'full'/arm
        v=get('cold/'+arm+'.json')
        assert v['source']==pin(d/'receipt.json') and v['reader']==pin(OUT/'reader/full.exe')
        assert v['details']==pin(OUT/'cold'/(arm+'.gz'))
        for f,h in get(d/'receipt.json')['files'].items():assert digest(d/f)==h
        docs[arm]=v['summary']
    assert len(get('cold/training.json'))==128 and get('cold/admission.json')['verified']==176
    math={}
    for g in ['L','R','H']:
        for r in sel(g,cfg):
            f=r['rank']
            assert get(f'cold/{g}/{f}.json')['sha']==pin(OUT/g/(f+'.gz'))
        math[g]=get(f'cold/{g}/summary.json')
    assert metric['unique_battles']==sum(r['runs'] for r in math.values())
    native=get('cold/native/summary.json')
    assert native['runs']==metric['native']
    for i in range(1,len(cfg['physical'])+1):
        assert get(f'cold/native/{i}.gz')['sha']==pin(OUT/f'native/{i}.gz')
    jobs=[read(f) for f in sorted((OUT/'jobs').glob('*.json'))]
    assert all(j['active']==0 and j['free']>=100e9 for j in jobs)
    return dict(light=metric,math=math,physical=native,independent=docs,lineage=get('cold/lineage.json'),jobs=dict(count=len(jobs),
        failed=[j['args'] for j in jobs if j['result']],min_free=min(j['free'] for j in jobs),peak=max(j['peak'] for j in jobs),active=0))
def main(mode):
    assert mode in ['check','seal','verify']
    if mode!='verify':guard()
    result=validate()
    spec=dict(inputs=parents(),code=inventory(HOME,''),docs=inventory(DOC,'RECEIPT.json'),private=inventory(OUT,'closed.json'))
    buf=(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode()
    record=dict(task='COMBAT-NNUE-3',level='L+',scope='DEV only. No deployment or promotion.',base=BASE,
         local=OUT.relative_to(ROOT.parent).as_posix(),manifest=sha(buf),design=pin(OUT/'design.json'),plan=pin(OUT/'lock.json'),
         models=get('lock.json')['weights'],counts={k:len(v) for k,v in spec.items()},
         bytes=sum(z[0] for z in spec['private'].values()),**result)
    print(mode,record['manifest'],record['counts'],record['bytes'],record['jobs'],record['light'])
    if mode=='seal':
        env1.write(DOC/'RECEIPT.json',record)
        save('closed.json',buf)
    if mode=='verify':
        assert read(DOC/'RECEIPT.json')==record and (OUT/'closed.json').read_bytes()==buf
if __name__=='__main__':main(sys.argv[1])
