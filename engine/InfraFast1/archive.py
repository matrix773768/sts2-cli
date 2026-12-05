"""Inventory completed jobs and their exact local assets after the last Job has drained."""
import gzip
import hashlib
import json
import os
import platform
import re
import sys
import time
from importlib.metadata import version
from collections import Counter
from datetime import datetime
from pathlib import Path

from fast1_paths import ARMS, ASSET, BUILD, HERE, OUT, PINS, RAW, REPO, save, sha
from guard import win


def read(path):
    return json.loads(path.read_bytes())


def bind(path,root):
    return dict(path=path.relative_to(root).as_posix(),bytes=path.stat().st_size,sha256=sha(path))


def verified(path,pin):
    assert path.stat().st_size==pin['bytes'] and sha(path)==pin['sha256'],path


def local_pin(path):
    entry=bind(path,REPO)
    if path.suffix in ('.md','.py','.rs','.json'):
        entry['git_lf_sha256']=hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    return entry


def check_links(path,ledger):
    for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf8')):
        if target.startswith(('https://','#')):
            continue
        dest=(path.parent/target.split('#',1)[0]).resolve()
        assert dest==ledger or dest.exists(),(path,target)


def inventory():
    ledger=OUT/'archive.json'
    if ledger.exists():
        raise FileExistsError(ledger)
    deadline=datetime.fromisoformat(os.environ['FAST1_DEADLINE']).timestamp()
    allowed={deadline}
    if (OUT/'time-budget.json').is_file():
        budget=read(OUT/'time-budget.json')
        initial=datetime.fromisoformat(budget['initial_deadline']).timestamp()
        final=datetime.fromisoformat(budget['final_deadline']).timestamp()
        assert deadline==final and final-initial==60*budget['extension_minutes']
        allowed.add(initial)
    receipts=[]
    for p in sorted((OUT/'jobs').glob('*.json')):
        job=read(p)
        assert job['deadline'] in allowed and job['stop']<job['deadline']
        assert job['active_after']==0 and (RAW/job['log']).is_file()
        current=win.process_identity(job['pid'])
        old=job.get('process_identity')
        # Earlier revisions recorded PID and Job active count, before adding a creation stamp.
        assert old is None or current!=old
        receipts.append(dict(path=p.relative_to(OUT).as_posix(),module=job['module'],args=job['args'],
                        exit=job['exit'],active_after=job['active_after'],forced=job['forced'],
                        pid=job['pid'],identity=old,current_pid_identity=current,
                        log=(RAW/job['log']).relative_to(ASSET).as_posix()))
    assert receipts and any(j['module']=='report' and j['exit']==0 for j in receipts)
    successful={(j['module'],tuple(j['args'])) for j in receipts if j['exit']==0}
    recovered=[j['path'] for j in receipts if j['exit']!=0 and (j['module'],tuple(j['args'])) in successful]
    assert len(recovered)==sum(j['exit']!=0 for j in receipts),'An unsuccessful stage has no successful rerun'
    for stage in ('validate','review_replay','review_book','compact_study'):
        assert any(j['module']==stage and j['exit']==0 for j in receipts),stage
    for p in (REPO/'docs/m1-infra-fast-1-results.md',REPO/'experiments/m1-rep-12h-night/physical-decision-review.md',
              OUT/'scaling.png',OUT/'verified-curves.json',OUT/'compact-curves.json',
              OUT/'compact-scaling.png',OUT/'regressions.json'):
        assert p.stat().st_size>100
    files=[bind(p,ASSET) for p in sorted(RAW.rglob('*')) if p.is_file()]
    builds=read(OUT/'build.json')
    for arm,entry in builds.items():
        binary=ASSET/entry['binary']
        assert sha(binary)==entry['sha256']
        files.append(bind(binary,ASSET))
        for rel,h in entry['modified'].items():
            name='rep12a1-default-v1' if arm=='A32' else 'rep12f-v1'
            source=BUILD/name/rel
            assert sha(source)==h
            files.append(bind(source,ASSET))
    if (OUT/'build-compact.json').is_file():
        for arm,entry in read(OUT/'build-compact.json').items():
            binary=ASSET/entry['binary']
            assert sha(binary)==entry['sha256']
            files.append(bind(binary,ASSET))
            for rel,h in entry['modified'].items():
                src=BUILD/'compact-source'/ARMS[arm][0]/rel
                assert sha(src)==h
                if rel=='src/bin/fast1_public_cards.rs':
                    expected=(HERE/'public_cards.rs').read_text(encoding='utf8').rstrip('\n')+'\n\n'
                    assert src.read_bytes()==expected.encode('utf8')
                files.append(bind(src,ASSET))
    prior=OUT/'build-pre-actor.json'
    if prior.exists():
        from build import collector,without_logit_probe
        for arm,entry in read(prior).items():
            copy=BUILD/'pre-actor-bin'/Path(entry['binary']).name
            assert sha(copy)==entry['sha256']
            files.append(bind(copy,ASSET))
            tag=ARMS[arm][0]
            for rel,expected in entry['modified'].items():
                src=ASSET/'engine-builds'/tag/'engine'/rel
                assert sha(src)==entry['source'][rel]
                content=(collector(src.read_text(encoding='utf8'),arm=='O64',False)
                         if rel.endswith('/collect.rs') else without_logit_probe((BUILD/tag/rel).read_text(encoding='utf8')))
                dest=BUILD/'pre-actor-source'/tag/rel
                if not dest.exists():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_text(content,encoding='utf8')
                assert sha(dest)==expected
                files.append(bind(dest,ASSET))
    idx=OUT/'asset-index.json.gz'
    payload=json.dumps(files,ensure_ascii=False,separators=(',',':')).encode()
    idx.write_bytes(gzip.compress(payload,6,mtime=0))
    pins=[*PINS['assets'].values(),PINS['native_future']['executable']]
    pins.extend(read(REPO/'experiments'/name/'build.json')['executable']
                for name in ('m1-rep-12g','m1-rep-12h-night'))
    pins.append(read(REPO/'experiments/m1-rep-12b-night/tape-audit-gate.json')['binary'])
    meter=ASSET/'engine-builds/infra-fast-meter-v1/target/release/rep12c.exe'
    assert sha(meter)==read(OUT/'layers.json')['meter']
    pins.append(bind(meter,ASSET))
    pins.extend(p['weight'] for p in read(OUT/'physical-review-index.json')['weights'].values() if 'weight' in p)
    pins.append(read(REPO/'experiments/m1-rep-12h-night/diagnosis-h2.json')['raw'])
    review=REPO/'experiments/m1-rep-12h-night/failure-review.md'
    refs=set(re.findall(r'\]\(\.\./\.\./\.\./sts2-assets/(experiment-logs/rep12h-night-v1/[^)]+\.gz)\)',
                        review.read_text(encoding='utf8')))
    assert refs
    pins.extend(bind(ASSET/path,ASSET) for path in sorted(refs))
    for p in pins:
        assert sha(ASSET/p['path'])==p['sha256']
    local=[*sorted(HERE.glob('*.py')),*sorted(HERE.glob('*.rs')),HERE.parent/'ComboNight/tape_audit.py',
           OUT.parent/'README.md',REPO/'docs/m1-infra-fast-1-results.md',
           *[REPO/'experiments/m1-rep-12h-night'/f for f in ('failure-review.md','physical-decision-review.md')],
           *[p for p in sorted(OUT.rglob('*')) if p.is_file() and p!=ledger]]
    assert len({p['path'] for p in files})==len(files)
    for path in local:
        if path.suffix=='.md':
            check_links(path,ledger)
    assert time.time()<deadline
    environment=dict(os=platform.platform(),python=sys.version,cpu_count=os.cpu_count(),
                     packages={k:version(k) for k in ('numpy','orjson','torch','Pillow')},
                     service_torch={d:read(OUT/'service'/f'online-A32-16-{d}-shadow.json')['torch']
                                    for d in ('cpu','cuda')})
    save(ledger,dict(version=1,run=OUT.name,base='3565da2b56b2918f2d10d34ab36f5976051f6d53',
        deadline=datetime.fromtimestamp(deadline).astimezone().isoformat(),
        archived=datetime.now().astimezone().isoformat(),archive_index=bind(idx,REPO),
        external_files=len(files),external_bytes=sum(p['bytes'] for p in files),pins=pins,
        local=[local_pin(p) for p in local],receipts=receipts,receipt_exit_counts=Counter(j['exit'] for j in receipts),
        environment=environment,recovered_attempts=recovered,remaining_in_jobs=sum(j['active_after'] for j in receipts),trained_steps=0,
        spire_source='192d5c650e8156481db515c67fc5fa182e6c7a13'))
    print(ledger,len(files),len(receipts))


def verify():
    ledger=read(OUT/'archive.json')
    idx=REPO/ledger['archive_index']['path']
    verified(idx,ledger['archive_index'])
    for pin in ledger['local']:
        path=REPO/pin['path']
        if 'git_lf_sha256' in pin:
            assert local_pin(path)['git_lf_sha256']==pin['git_lf_sha256'],path
        else:
            verified(path,pin)
    for pin in json.loads(gzip.decompress(idx.read_bytes())):
        verified(ASSET/pin['path'],pin)
    for pin in ledger['pins']:
        assert sha(ASSET/pin['path'])==pin['sha256']
    for j in ledger['receipts']:
        assert j['active_after']==0 and (j['identity'] is None or win.process_identity(j['pid'])!=j['identity'])
    print('Verified',ledger['external_files'],'external files and',len(ledger['receipts']),'drained Jobs')


if __name__=='__main__':
    verify() if '--verify' in sys.argv else inventory()
