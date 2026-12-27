"""Immutable light receipt and external manifest. No jobs run on the closed slot."""
from env4 import *
import re,ast,zipfile
from light4 import check
def inventory(folder,skip):
    out={}
    for f in sorted(folder.rglob('*')):
        if f==folder/skip or '__pycache__' in f.parts or not f.is_file():continue
        assert f.resolve()==f and folder in f.parents
        out[f.relative_to(folder).as_posix()]=[f.stat().st_size,digest(f)]
    return out
def parents():
    assert pin(Z3/'closed.json')==C3
    old=get(Z3/'closed.json')
    files={ROOT.parent/k:h for k,h in old['inputs'].items()}
    files[Z3/'closed.json']=C3
    for name,f in [('code',P3),('private',Z3),('docs',ROOT/'docs/combat-nnue-3')]:
        for path,(_,h) in old[name].items():files[f/path]=h
    for f,h in files.items():assert digest(f)==h,str(f)
    return {f.relative_to(ROOT.parent).as_posix():h for f,h in files.items()}
def validate():
    from series4 import valid,sel
    cfg=valid();plan=get('lock.json')
    assert OUT.name=='run01' and cfg['base']==BASE and plan['nominee']=='Focusa'
    assert all(pin(HOME/x)==h for x,h in plan['scripts'].items())
    assert plan['driver']==pin(HOME/'physical4.py')
    for f,h in cfg['pilot'].items():assert pin(DOC/f)==h
    for f in HOME.glob('*.py'):ast.parse(f.read_text('utf8'))
    for f in [HOME/'README.md',*DOC.glob('*.md')]:
        for link in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            if not link.endswith('RECEIPT.json'):assert (f.parent/link).is_file(),link
    independent=read(DOC/'AUDIT.json')
    for group in ['L','R','H']:
        for r in sel(group,cfg):
            rank=r['rank']
            assert get(f'cold/{group}/{rank}.json')['sha']==pin(OUT/group/(rank+'.gz'))
    for i in range(1,len(cfg['physical'])+1):
        assert get(f'cold/native/{i}.gz')['sha']==pin(OUT/f'native/{i}.gz')
    jobs=[read(f) for f in sorted((OUT/'jobs').glob('*.json'))]
    assert all(j['active']==0 and j['free']>=100e9 and j['peak']<j['limit'] for j in jobs)
    clocks=dict(n=len(jobs),peak=max(j['peak'] for j in jobs),min_free=min(j['free'] for j in jobs),
           failed=[v['args'] for v in jobs if v['result']],first=jobs[0]['at'],last=jobs[-1]['at']+jobs[-1]['elapsed'])
    # A full independent CSV replay is cached before closure, keyed by the table bytes.
    stamp=get('review/light.json')
    assert stamp['key']==lightkey()
    assert stamp['counts']['unique_battles']==144224 and stamp['counts']['native']==independent['native']['runs']
    return dict(light=stamp['counts'],audit=independent,jobs=clocks)
def lightkey():
    return sha(raw({f.name:digest(f) for f in sorted(DOC.glob('*.csv'))+[HOME/'paired4.py',HOME/'light4.py']}))
def light():
    result=check(DOC)
    save('review/light.json',dict(key=lightkey(),counts=result))
    print(result)
def export(spec,rec):
    dest=ROOT.parent/'COMBAT-NNUE-4-results.zip'
    pair=[(HOME,x) for x in spec['code']]+[(DOC,x) for x in [*spec['docs'],'RECEIPT.json']]
    files={str((root/name).relative_to(ROOT).as_posix()):root/name for root,name in pair}
    for f in ['PC.bin','model.json']:files['research/Focusa/'+f]=OUT/'Focusa'/f
    assert not dest.exists()
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for k,f in files.items():z.write(f,k)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and len(z.infolist())==len(files)
        for k,f in files.items():assert z.read(k)==f.read_bytes()
        assert sha(z.read('research/Focusa/PC.bin'))==rec['models']['Focusa']
    print(dest,dest.stat().st_size,pin(dest))
def main(mode):
    if mode=='light':return light()
    assert mode in ('preview','seal','verify','export')
    result=validate()
    spec=dict(inputs=parents(),code=inventory(HOME,''),docs=inventory(DOC,'RECEIPT.json'),private=inventory(OUT,'closed.json'))
    buf=(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode()
    record=dict(task='COMBAT-NNUE-4',level='XL',scope='DEV only. No deployment or promotion.',base=BASE,
         local=OUT.relative_to(ROOT.parent).as_posix(),manifest=sha(buf),design=pin(OUT/'design.json'),plan=pin(OUT/'lock.json'),
         models=get('lock.json')['weights'],counts={k:len(v) for k,v in spec.items()},
         bytes=sum(z[0] for z in spec['private'].values()),**result)
    print(mode,record['manifest'],record['counts'],record['bytes'],record['jobs']['n'],record['light'])
    if mode=='seal':
        env1.write(DOC/'RECEIPT.json',record)
        save('closed.json',buf)
    if mode in ('verify','export'):
        assert read(DOC/'RECEIPT.json')==record and (OUT/'closed.json').read_bytes()==buf
        if mode=='export':export(spec,record)
if __name__=='__main__':main(sys.argv[1])
