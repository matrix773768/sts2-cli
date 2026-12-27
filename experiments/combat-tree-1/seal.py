"""Recheck before sealing, and again before offline export."""
from main_tree import *
import ast, zipfile, re
from light import check
from probe_build import measured,shared
from micro_build import source_micro
from proof_build import proof_source
from narrow_build import narrow_source,full_source,src
def inventory(root,exclude=''):
    out={}
    for f in sorted(root.rglob('*')):
        if f==root/exclude or not f.is_file() or '__pycache__' in f.parts:continue
        assert f.resolve()==f and root in f.parents
        out[f.relative_to(root).as_posix()]=[f.stat().st_size,digest(f)]
    return out
def parents():
    assert digest(Z4/'closed.json')==C4 and digest(Z3/'closed.json')==C3
    old=get(Z4/'closed.json')
    refs={ROOT.parent/k:v for k,v in old['inputs'].items()}
    refs[Z4/'closed.json']=C4;refs[Z4/'pool.gz']=old['private']['pool.gz'][1]
    for f in [ROOT/'docs/combat-solve-10/OPT.csv',HOME.parent/'storage-5/guard5.py']:
        refs.setdefault(f,digest(f))
    assert refs[G1]==G1HASH and refs[Z3/'closed.json']==C3
    for f,h in refs.items():assert digest(f)==h,str(f)
    return {k.relative_to(ROOT.parent).as_posix():v for k,v in refs.items()}
def generated():
    assert (OUT/'proof/reader.rs').read_bytes()==proof_source().encode()
    for name,t in [('v1',src),('full1',full_source),('narrow',narrow_source)]:
        s=t()
        assert (OUT/name/'experiment.rs').read_bytes()==s.encode()
        tag={'v1':'massS','full1':'massF','narrow':'massW'}[name]
        s=s.replace('fn replay_t(',(HOME/'src/mass.rs').read_text()+'\nfn replay_t(')
        s=s.replace('if cmd!="forest"{','if cmd!="forest"{if auto && mode!="E2"{inspect_t(&q)}')
        s=s.replace('for (y,child) in &b.children{','if flags&4==0{continue} for (y,child) in &b.children{')
        assert (OUT/tag/'experiment.rs').read_bytes()==s.encode(),tag
    for name,build in [('probe',measured),('share',shared)]:
        for suffix in ['Tree','Old']:assert (OUT/(name+suffix)/'experiment.rs').read_bytes()==build(suffix=='Old').encode()
    assert (OUT/'paired/experiment.rs').read_bytes()==source_micro().encode()
def validate():
    plan=checkplan()
    assert not (OUT/'hold').exists() and plan['tier']=='L+' and plan['base']==BASE
    assert all(pin(OUT/'single'/k)==h for k,h in plan['previous_records'].items())
    generated()
    for f in HOME.glob('*.py'):ast.parse(f.read_text('utf8'))
    for f in [HOME/'README.md',*DOC.glob('*.md')]:
        for link in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            if link!='RECEIPT.json':assert (f.parent/link).is_file(),link
    for i,r in enumerate(roster()):
        k=r['rank']
        if i<10:assert get(f'cold/native/{i+1}.gz')['sha']==pin(OUT/f'native/{i+1}.gz')
        stamps=get(f'review/{k}.json')
        assert stamps['files']==[pin(OUT/('many' if j else 'solo')/f'{k}-{j}.gz') for j in range(8)]
    for r in csv.DictReader((DOC/'TREE_CHECK.csv').read_text().splitlines()):
        assert r['digest']==pin(OUT/f"proofs/{r['rank']}-{r['arm']}.gz")
    for k,n in {'solo':28,'many':196,'native':12,'eval':364,'legacy':240,'menus':168,'speed':168,'speedback':168,'micro':28,'common':28}.items():
        assert len([f for f in (OUT/k).iterdir() if f.is_file()])==n,k
    records=[get(x) for x in sorted((OUT/'jobs').glob('*.json'))]
    assert records and all(x['active']==0 and x['peak']<x['limit'] and x['free']>100e9 for x in records)
    light=check(DOC)
    audit={k:get(f'review/{k}.json') for k in ['math','cross','fast']}
    audit['native']=get('cold/native/summary.json')
    assert audit['math']['runs']==light['math']==2912 and audit['native']['runs']==light['native_including_repeat']==84
    assert audit['fast']['runs']==light['shared_native']==77 and len(set(get('review/admit.json')))==28
    assert light['trees']==58 and light['reprice']==38656 and light['labels']==327
    return dict(light=light,replay=audit,jobs=dict(n=len(records),peak_per_job=max(x['peak'] for x in records),
            min_free=min(x['free'] for x in records),failed_attempts=[x['args'] for x in records if x['result']]))
def export(spec):
    dst=ROOT.parent/'COMBAT-TREE-1-results.zip'
    files={(f/k).relative_to(ROOT).as_posix():f/k for f,ks in [(HOME,spec['code']),(DOC,[*spec['docs'],'RECEIPT.json'])] for k in ks}
    with zipfile.ZipFile(dst,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for k,f in files.items():z.write(f,k)
    with zipfile.ZipFile(dst) as z:
        assert z.testzip() is None and len(z.infolist())==len(files)
        for k,f in files.items():assert z.read(k)==f.read_bytes()
    print(dst,dst.stat().st_size,pin(dst))
def main(mode):
    assert mode in ('preview','seal','verify','export')
    audit=validate()
    package=dict(inputs=parents(),code=inventory(HOME),docs=inventory(DOC,'RECEIPT.json'),private=inventory(OUT,'closed.json'))
    buf=(json.dumps(package,indent=2,sort_keys=True)+'\n').encode()
    record=dict(task='COMBAT-TREE-1',level='L+',base=BASE,scope='DEV only, no promotion',local=OUT.relative_to(ROOT.parent).as_posix(),
        manifest=sha(buf),counts={k:len(v) for k,v in package.items()},bytes=sum(v[0] for v in package['private'].values()),
        g1=G1HASH,plan=pin(OUT/'main.json'),previous=pin(OUT/'lock.json'),**audit)
    print(mode,record['manifest'],record['counts'],record['bytes'],audit['jobs'],audit['light'])
    if mode=='seal':
        env1.write(DOC/'RECEIPT.json',record)
        save('closed.json',buf)
    if mode in ('verify','export'):
        assert read(DOC/'RECEIPT.json')==record and (OUT/'closed.json').read_bytes()==buf
        if mode=='export':export(package)
if __name__=='__main__':main(sys.argv[1])
