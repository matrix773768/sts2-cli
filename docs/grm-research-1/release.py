"""One-time packaging in the original working directory. No training and no Git mutations."""
from lab import *
import re, stat, zipfile
from operating import check_protection, verify_processes, jobs
from inventory import leaves
from verify_release import receipts, verify_index, guarded, local_recount, examples, digest
from verify_cards import verify_local
from freeze import prepare
from urllib.parse import unquote

DEST = R/'docs/grm-research-1'
TEMP = R/'docs/.grm-research-1.partial'
ZROOT = E/'grm-research-1/release'
ZIP = ZROOT/'GRM-RESEARCH-1-light.zip'
COVER = {'MANIFEST.json', 'SEAL.json'}
BRANCH = 'research/m1-rep-9d2a'
REL = 'docs/grm-research-1/'

def fixed():
    assert R.resolve() == R and X.resolve() == X and D.resolve() == D
    assert (R/'docs').resolve() == R/'docs'
    for p in (TEMP, DEST):
        assert p.parent == R/'docs' and p.resolve().parent == R/'docs' and p.resolve() == p
    assert ZROOT.resolve() == ZROOT and ZROOT.parent == D.parent and ZROOT != D
    assert ZIP.resolve() == ZIP and ZIP.parent == ZROOT
    assert git('branch','--show-current') == BRANCH and git('rev-parse','HEAD') == HEAD
    assert left() > 0
    return safety()

def work_files():
    items = {}
    for path in leaves(X):
        key = path.relative_to(X).as_posix()
        if key.startswith('tmp/'):
            assert path.suffix == '.lock' and path.stat().st_size == 0
            continue
        if key in COVER:
            continue
        assert path.is_file() and not key.endswith(('.partial','.pt','.exe','.pyc','.dll','.key'))
        assert path.suffix in ('.md','.cpp','.cs','.csv','.json','.jsonl','.gz','.py','.png','.sha256') or key in ('.gitattributes','handoff/SHA256SUMS')
        assert path.stat().st_size < 5_000_000
        items[key] = [path.stat().st_size, digest(path)]
    return items

def smoke(data):
    for name, values in data.items():
        p = X/name
        if p.suffix == '.py':
            compile(p.read_bytes(), name, 'exec')
        if p.suffix == '.json':
            js(p)
        if p.suffix != '.md':
            continue
        for link in re.findall(r'\]\(([^ )]+)\)', p.read_text('utf8')):
            if link.startswith(('http://','https://','#')):
                continue
            relative = unquote(link.split('#')[0])
            if relative.startswith('../'):
                target = (DEST/relative).resolve()
                assert target == SD/'REPORT.md' and target.is_file()
                continue
            key = (p.parent/relative).resolve().relative_to(X).as_posix()
            assert key in data or key in COVER,(p,key)
    # Successful reads and deliberate failures. All corrupt inputs are in memory.
    k = 'plan.json'
    n,h = data[k]
    assert verify_index(X,{k:[n,h]}) == [1,n]
    for operation in (lambda:verify_index(X,{k:[n+1,h]}),
                      lambda:verify_index(X,{k:[n,'0'*64]}),
                      lambda:guarded(X,'tmp/../plan.json')):
        try:
            operation()
        except AssertionError:
            pass
        else:
            raise RuntimeError('Invalid input accepted')
    assert local_recount(X) == js('readback.json')['scores']
    assert examples(X) == js('readback.json')['examples']
    assert js('card-examples.json')['verifier'] == fh('verify_cards.py')
    verify_local(js('card-examples.json'))
    print('source and link checks passed',len(data),sum(v[0] for v in data.values()))

def validate():
    fixed()
    assert not any(p.exists() for p in (TEMP,DEST,ZIP))
    assert not any((X/f).exists() for f in COVER)
    base = check_protection()
    assert not git('diff','--cached','--name-only')
    assert all(fh(X/'handoff'/n)==h for n,h in js('base.json')['handoff'].items())
    assert fh('events.jsonl') == js('operating.json')['inputs']
    assert fh('EXTERNAL.json.gz') == js('inventory.json')['external']
    assert fh('verify_release.py') == js('readback.json')['verifier']
    assert fh('verify_metrics.py') == js('statistics-verified.json')['verifier']
    assert fh('verify_weights.py') == js('weights-readback.json')['verifier']
    assert sum(y[1] for y in js('weights-readback.json')['counts'].values()) == 1928640
    assert js('training-verified.json')['induction_rebuilt']==70
    assert js('restoration-verified.json')['matched']==21
    assert fh('control_proof.py') == js('control-lock.json')['script']
    assert js('control-audit.json')['passed'] == js('readback.json')['rows'] == js('statistics-verified.json')['rows'] == 3023328
    assert js('control-audit.json')['complete']
    assert all(fh(k+'.json')==Path(k+'.sha256').read_text().split()[0]for k in ['plan','freeze'])
    f = js('freeze.json')
    assert {k:v for k,v in f.items() if k!='at'} == prepare()
    for p in X.glob('*.json'):
        v = js(p)
        if not isinstance(v,dict): continue
        for part in ('code','files','scripts','sources'):
            m = v.get(part)
            if not isinstance(m,dict): continue
            for name,h in m.items():
                if not isinstance(h,str) or not re.fullmatch('[0-9a-f]{64}',h):continue
                if name.endswith(('.py','.cpp','.cs','.md')) and '/' not in name and '\\' not in name:
                    assert (X/name).is_file() and digest(X/name)==h,(p,name)
    ext = unpack('EXTERNAL.json.gz')
    assert ext['scope']==D.relative_to(W).as_posix()
    assert set(ext['files']) == {p.relative_to(D).as_posix() for p in leaves(D)}
    entries = js('inventory.json')
    assert len(ext['files'])==entries['files']==14477
    assert sum(z[0] for z in ext['files'].values())==entries['bytes']==1306432055
    smoke(work_files())
    rows, hosts, _ = jobs()
    procs = verify_processes(rows)
    assert len(rows) == js('operating.json')['processes']['ledger_closed'] == 403
    print('protected, registered, no live experiment',procs,now(),round(left()))
    return base,procs,min(t['disk'] for t in hosts)

def close():
    base, procs, minimum = validate()
    assert left()>650
    assert js('STATE.json')['phase']=='archive' and not js('STATE.json')['closed']
    state('closed','flat bind bind96','Complete. Read-only verification and local packaging only. No pending training.',0,True)
    local = work_files()
    manifest = dict(schema=1,study='GRM-RESEARCH-1',local=local,external_sha=fh('EXTERNAL.json.gz'))
    h = put('MANIFEST.json',manifest)
    health = fixed()
    item = dict(study='GRM-RESEARCH-1',version='1.1',at=now(),start=START.isoformat(),deadline=END.isoformat(),
                elapsed_s=round(36000-left(),3),remaining_s=round(left(),3),parent=base['head'],branch=BRANCH,
                manifest=h,local_count_bytes=[len(local),sum(z[0] for z in local.values())],
                external_count_bytes=[14477,1306432055],plan=fh('plan.json'),freeze=fh('freeze.json'),
                protected=True,bv9='parked',legacy='unchanged',deployment=False,processes=procs,
                health=health,minimum_disk_bytes=min(minimum,health['disk']),original_handoff=js('base.json')['zip'],
                main=local_recount(X),accepted_replays=js('readback.json')['rows'],read_only=True)
    print('seal',put('SEAL.json',item),item)
    assert receipts(X)[0]==item['local_count_bytes']

def names():
    local = js('MANIFEST.json')['local']
    assert local == work_files()
    return sorted(set(local)|COVER)

def zipcheck(z, members):
    assert z.resolve().parent==ZROOT
    with zipfile.ZipFile(z,'r') as bundle:
        assert bundle.namelist()==members
        assert bundle.testzip() is None
        for k in members:
            assert bundle.read(k)==(X/k).read_bytes(),k
    return digest(z)

def write_new(p, buf, root):
    assert p.resolve()==p and root in p.parents
    with p.open('xb') as f:
        f.write(buf)
        f.flush()
        os.fsync(f.fileno())

def packet(members):
    ZROOT.mkdir(exist_ok=True)
    part=ZROOT/(ZIP.name+'.partial')
    if not ZIP.exists():
        if not part.exists():
            with zipfile.ZipFile(part,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as out:
                for k in members:
                    out.writestr(k,(X/k).read_bytes())
        zipcheck(part,members)
        assert part.resolve().parent==ZIP.resolve().parent==ZROOT and not ZIP.exists()
        part.rename(ZIP)
    h=zipcheck(ZIP,members)
    record=ZROOT/(ZIP.name+'.sha256')
    b=(h+'  '+ZIP.name+'\n').encode()
    if not record.exists():
        temp=ZROOT/(record.name+'.partial')
        if not temp.exists():write_new(temp,b,ZROOT)
        assert temp.read_bytes()==b and temp.resolve().parent==record.resolve().parent==ZROOT
        temp.rename(record)
    assert record.read_bytes()==b
    print('zip',ZIP.stat().st_size,h)

def same(root,members):
    assert root in (DEST,TEMP) and root.resolve()==root and root.parent==R/'docs'
    assert sorted(p.relative_to(root).as_posix() for p in leaves(root))==members
    assert all((root/k).read_bytes()==(X/k).read_bytes()for k in members)
    assert receipts(root)[0]==js('SEAL.json')['local_count_bytes']

def publish():
    fixed()
    assert not DEST.exists() and not TEMP.exists()
    check_protection()
    receipts(X)
    members=names()
    packet(members)
    fixed()
    check_protection()
    TEMP.mkdir()
    for k in members:
        dest=TEMP/k
        dest.parent.mkdir(parents=True,exist_ok=True)
        write_new(dest,(X/k).read_bytes(),TEMP)
    same(TEMP,members)
    fixed()
    assert TEMP.resolve()==TEMP and DEST.resolve()==DEST and TEMP.parent==DEST.parent==R/'docs'
    assert not DEST.exists() and TEMP.is_dir()
    TEMP.rename(DEST)
    same(DEST,members)
    print('published',len(members),sum((DEST/k).stat().st_size for k in members),now(),round(left()))

def stage_check():
    fixed()
    members=names()
    same(DEST,members)
    base=js('base.json')['base']
    snapshot=protected()
    assert snapshot['head']==base['head'] and snapshot['files']==base['files']
    assert git('diff','--name-only')==''
    assert sorted(l for l in snapshot['dirty'].splitlines() if l.startswith('??'))==sorted(base['dirty'].splitlines())
    assert git('diff','HEAD','--','configs/rep-outer-official.json','docs/grm-5','docs/grm-5-diag-1')==''
    for j,h in enumerate(js('native-lock.json')['engines']):assert digest(E/f'grm-4/main/trace{j}.exe')==h
    def indexed(*args):return subprocess.check_output(['git','--no-optional-locks','-C',R,*args]).decode().rstrip('\0').split('\0')
    assert sorted(indexed('diff','--cached','--name-only','-z')) == sorted(REL+k for k in members)
    algo=git('rev-parse','--show-object-format')
    assert algo in ('sha1','sha256')
    matched=0
    for line in indexed('ls-files','--stage','-z','--',REL):
        a,key=line.split('\t',1)
        mode,h,number=a.split()
        assert mode=='100644' and number=='0' and key.startswith(REL)
        b=(R/key).read_bytes()
        assert hashlib.new(algo,b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,key
        matched+=1
    assert matched==len(members)
    assert not git('diff','--cached','--check')
    assert zipcheck(ZIP,members)==Path(str(ZIP)+'.sha256').read_text().split()[0]
    print('verified staged bytes',matched,algo,verify_processes(jobs()[0]),safety(),round(left()))

if __name__=='__main__':
    {'check':validate, 'seal':close, 'publish':publish, 'staged':stage_check}[sys.argv[1]]()
