"""Read-only tally of scoped data, paired job records, checkpoint and process ownership."""
from lab import *
from freeze import active
from verify_release import digest
def classify(tag):
    if tag.endswith('-live')or '-live-' in tag or tag=='final-freeze':return 'exam'
    if 'dress' in tag:return 'rehearsal'
    a=tag.split('-')[0]
    for label,parts in (
        ('formal','recheck fit bind'),
        ('controls','memory sparse adapt associate dev rename equiv'),
        ('history','history historical more'),
        ('native','cards card native turn latent junction response recover multi'),
        ('continuous','five reuse'),
        ('weak supervision','weak'),
        ('numbers','guide inverse cohort eval search peel ag query alias aggregate sum total semantic'),
        ('full enumeration','exact pool tournament compose'),
        ('composition','fork bridge eight'),
        ('release','offline asset independent transfer statistics')):
        if a in parts.split():
            if label=='formal' and ('300' in tag or 'dev'in tag):return 'controls'
            return label
    return 'engineering'
def running():
    # Snapshot of process handles that could still belong to our experiment. Never signal an unrelated PID.
    cmd="""$items=@(Get-Process -Name python,pythonw,trace0,trace1,ExactRead,ExactPool,ShapeScope,clauses -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,@{Name='started';Expression={if($_.StartTime){$_.StartTime.ToString('o')}}});ConvertTo-Json -InputObject $items -Compress"""
    return json.loads(subprocess.check_output(['powershell.exe','-NoLogo','-NonInteractive','-Command',cmd]))
def check_protection():
    x=protected()
    assert x==js('base.json')['base']
    assert git('diff','HEAD','--','configs/rep-outer-official.json','docs/grm-5','docs/grm-5-diag-1')==''
    assert not active()
    eng=js('native-lock.json')
    assert [digest(E/f'grm-4/main/trace{j}.exe')for j in (0,1)]==eng['engines']
    assert eng['g4']==digest(R/'docs/grm-4/MANIFEST.json')
    assert not (X/'PAUSE').exists()
    return x
def jobs():
    items=[json.loads(a)for a in (X/'events.jsonl').read_bytes().splitlines()]
    status=[json.loads(a)for a in (X/'progress.jsonl').read_bytes().splitlines()]
    hosts=[v['health']for v in status]
    pairs=[];openings={};clock=[]
    for e in items:
        b='start'in e
        r=e['start'if b else'end']
        hosts.append(r)
        key=e['job'],r['pid']
        if b:
            assert key not in openings
            openings[key]=r
        else:
            old=openings.pop(key)
            start=datetime.datetime.fromisoformat(old['at']).timestamp()
            clock.append((start,start+e['seconds']))
            pairs.append(dict(activity=classify(key[0]),job=key[0],pid=key[1],start=old['at'],end=r['at'],wall_s=e['seconds'],cpu_s=e['cpu'],ac=r['ac'],free_bytes=r['disk'],peak_rss=r['peak'],error=e['issue']))
    assert not openings and all(a['ac']==1 and a['disk']>1.e11 for a in hosts)
    busy=0;end=0
    for a,b in sorted(clock):
        busy+=max(0,b-max(end,a))
        end=max(end,b)
    return pairs,hosts,busy
def verify_processes(pairs):
    observed=running()
    current=os.getpid()
    owned={v['pid']for v in pairs}
    slow=[p for p in observed if p['Id']in owned and p['Id']!=current]
    unresolved=[]
    for t in slow:
        if not t['started']:unresolved.append(t);continue
        age=datetime.datetime.fromisoformat(t['started'])
        end=max(datetime.datetime.fromisoformat(p['end'])for p in pairs if p['pid']==t['Id'])
        if age<=end+datetime.timedelta(seconds=1):unresolved.append(t)
    assert not unresolved
    return dict(ledger_closed=len(pairs),unique_parent_pids=len(owned),matched_active=0,reused_ids=len(slow),other_names=Counter(p['ProcessName']for p in observed if p['Id']!=current),check_pid=current)
def operating():
    base=check_protection()
    evidence=js('inventory.json')
    assert evidence['external']==fh('EXTERNAL.json.gz')
    pairs,hosts,busy=jobs()
    procs=verify_processes(pairs)
    by=[]
    for kind in sorted({v['activity']for v in pairs}):
        group=[e for e in pairs if e['activity']==kind]
        by.append(dict(scope=kind,jobs=len(group),wall_s=sum(v['wall_s']for v in group),cpu_s=sum(v['cpu_s']for v in group),errors=sum(bool(v['error'])for v in group)))
    def field(f,q):return sum(float(r[q])for r in readtab(f))
    kids=dict(exact=field('exact-cost','child_cpu'),tournament=field('tournament-resources','cpu'),fork=field('fork-resources','cpu_cs'),fork_check=field('fork-resources','check_cpu'))
    logs=[]
    for p in sorted((D/'learn').glob('*/*/stats.jsonl')):logs.extend(json.loads(t)['memory']for t in p.read_bytes().splitlines())
    mem=dict(train=max(logs),cohort=field_max('cohort-cost','gpu'),curriculum=field_max('five-ledger','mem'),router=field_max('reuse-cost','peak'))
    summary=dict(measured=now(),elapsed_s=36000-left(),deadline=END.isoformat(),health=safety(),safety_checks=len(hosts),low_bytes=min(r['disk']for r in hosts),min_free_ram=min(r['ram']for r in hosts),largest_process_peak=max(r['peak']for r in hosts),gpu_peaks=mem,bv9='parked; owner absent; status and request unchanged',initial=base,
        all_ac=all(r['ac']==1 for r in hosts),processes=procs,job_seconds=sum(r['wall_s']for r in pairs),union_approx_s=busy,python_process_seconds=sum(r['cpu_s']for r in pairs),known_child_cpu_s=kids,issues=sum(bool(r['error'])for r in pairs),
        inventory=fh('inventory.json'),inputs=fh('events.jsonl'),rows=table('operations',pairs),aggregates=table('operations-groups',by))
    print(put('operating.json',summary))
    print({k:v for k,v in summary.items()if k not in ('initial','rows','inputs','inventory','aggregates')})
def field_max(name,column):return max(int(v[column]) for v in readtab(name))
if __name__=='__main__':operating()
