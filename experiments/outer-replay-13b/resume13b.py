"""Single incident recovery. Keep original controls, files, time limit, workers, keys and sample order."""
from lab13b import *
from rp_seal12 import jobs
from hashlib import sha256

def receipt_check():
    spec=fast(JOB/'design/K1-questions.json.gz')
    assert spec['phase']=='K1' and len(spec['tasks'])==11996
    files=sorted((JOB/'samples/K1').glob('*/*.receipt'))
    m={t['id']:i for i,t in enumerate(spec['tasks'])}
    seen=set()
    h=sha256()
    for f in files:
        z=fast(f);q=z['t'];i=m[q['id']]
        assert q==spec['tasks'][i] and i not in seen
        assert [v['a'] for v in z['rows']]==[0,1,2,3]
        assert open_pin(z['payload'])==f.with_suffix('.gz')
        h.update(sha(f).encode())
        seen.add(i)
    assert seen==set(range(3443)) and h.hexdigest()=='bda78183391152b5424a7a894665df452c436203b384b696fc330b0e25fcc40e'
    return h.hexdigest()

def resume():
    marker=JOB/'stop.json'
    assert not (JOB/'closed.json').exists() and not (JOB/'finish-watch.json').exists()
    assert not (JOB/'batches/K1.json.gz').exists() and not (JOB/'model').exists()
    assert sha(marker)=='d55cb366c51d66f793693ad2d04c0b3069ea56bdcc29dca80440b91ecc69aca4'
    assert sha(RULE)=='559611ca729c9e8b36358774a7a1d25c020395d09919da88b105bad655c7b71d'
    assert read(marker)['stage']=='rp_meter13' and power()
    verify()
    for k,h in read(RULE)['scripts'].items():assert sha(DIR/k)==h
    log=jobs()
    failed,=[v for v in log if v['exit']]
    assert failed['module']=='rp_panels13' and failed['args']=='train'
    path=next((JOB/'tasks'/failed['name']).glob('*.log'))
    assert 'AssertionError: 115198238720' in path.read_text(encoding='utf8')
    assert not any(r['final'] or r['forced'] for r in log)
    check=receipt_check()
    # Credit only the already written, independently hashed prefix and 643 MB of the allocated trajectory budget.
    newbytes=(47984-3443*4+34816)*70000
    remaining_fixed=int(5.5e9)-643109012
    requirement=FLOOR+SAFE+EXTERNAL+newbytes+remaining_fixed
    observed=[]
    for i in range(13):
        available=shutil.disk_usage(JOB).free
        print(now().isoformat(),available,requirement,flush=True)
        assert available>requirement and power() and now()<CUTOFF
        observed.append(available)
        if i<12:time.sleep(5)
    assert min(observed)>observed[0]-25000000
    report=dict(incident=read(marker),fingerprint=sha(marker),resume=now().isoformat(),prefix=3443,labels=13772,
              receipt_sha256=check,rule=sha(RULE),job=failed['name'],min_at_pause=min(r['free_min'] for r in log),
              lock=sha(JOB/'design/K1-questions.json.gz'),newbytes=newbytes,fixed=remaining_fixed,required=requirement,observed=observed)
    marker.rename(JOB/'paused-by-meter.json')
    put5(JOB/'resumption.json',report)
    print('Original incident preserved',sha(JOB/'paused-by-meter.json'),gate(2200000000))
if __name__=='__main__':resume()
