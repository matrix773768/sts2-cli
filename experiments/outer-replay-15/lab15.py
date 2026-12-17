"""Bind the RP12 process-tree supervisor and native clients before importing any worker."""
from pathlib import Path
import os,sys,time,shutil,subprocess
HOME=Path(__file__).resolve().parent
R12=HOME.with_name('outer-replay-12')
R13=HOME.with_name('outer-replay-13b')
R14=HOME.with_name('outer-replay-14')
sys.path.insert(0,str(R12))
import domain12 as d
J12=d.JOB
J13=J12.parents[1]/'outer-replay-13b/main'
J14=J12.parents[1]/'outer-replay-14/main'
workspace=J12.parents[1]/'outer-replay-15/main'
start=d.datetime.fromisoformat('2026-12-17T19:30:36+08:00')
end=start+d.timedelta(hours=3)
for md in (d,d.base,d.base.env,d.base.infra):
    md.JOB=workspace
    md.START=start
    md.END=end
    md.HERE=HOME
    md.FLOOR=110000000000
d.HEAD=d.base.HEAD='433a349e304e4259242004a416090a888fba8173'
d.CONTRACT=d.base.CONTRACT=HOME/'reference/REPLAY15.md'
d.DATA=d.PRED=d.LOCK=d.CUTOFF=end-d.timedelta(minutes=25)
d.DRAIN=end-d.timedelta(minutes=4)
sys.path.insert(0,str(HOME))
from domain12 import *
from rp_pool5 import put5
from rp_register7 import fast
from rp_pool12 import PLAN,RULE,DOSE
from rp_meter12 import measure
from rp_table12 import RES,emit,publish,table,array
assert JOB==workspace and HERE==HOME and JOB!=J12 and not (JOB/'fallback.json').exists()
META=read(JOB/'start.json')
def elapsed():return time.monotonic()-META['mono']
def fixed():
    assert META['clean'] and META['base']==HEAD and META['policy']==sha(POLICY)=='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
    assert sha(CONTRACT)=='adc9618bd8849afb7a5686d48dbd8883eceb566e40ce87b2e103036bb7590599'
    assert sha(HOME/'reference/historical_check.txt')==sha(HOME/'historical-replay.txt')
    for line in (HOME/'reference/SHA256SUMS.txt').read_text().splitlines():
        h,n=line.split()
        assert sha(HOME/'reference'/n)==h
    for x,y,h in [(R12,J12,'57d19c65a8782b5ea6fd7bab11d07b73f765a8a78e518bd92e81ee8b7bff424f'),
                  (R13,J13,META['rp13b']),(R14,J14,META['rp14'])]:
        assert sha(y/'closed.json')==h
        info=read(y/'closed.json')
        assert not info['active_after'] and info['manifest']==sha(x/'results/manifest.json')
        assert all(sha(x/k)==v for k,v in info['code'].items())
    assert sha(J14/'closed.json')=='20a70d2cba0f8b660a78034c5325ba91a3fb5f83eb29af6a6814cd1ad57cd734'
def initialize():
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=HOME,text=True).strip()==HEAD
    gate(2200000000)
    fixed()
    stage2=sealed()
    verify_backend()
    for stage,config in [('stage2',stage2),('stage7b',read(SEVENTH/'stage7b/backend.json')),('stage8b',read(EIGHTH/'stage8b/backend.json'))]:
        assert config==read(J12/stage/'backend.json')==read(J13/stage/'backend.json')
        for key in ['collector','proof3']:open_pin(config[key])
        path=JOB/stage/'backend.json'
        if not path.exists():save(path,config)
        assert read(path)==config
    if 'contract' not in META:
        save(JOB/'initial.json',META)
        tmp=JOB/'start.stage'
        tmp.write_bytes(orjson.dumps(dict(META,contract=sha(CONTRACT),deadline=END.isoformat(),cutoff=CUTOFF.isoformat(),
             backend=BACKEND,power=power(),python=sys.version)))
        tmp.replace(JOB/'start.json')
    print('bound',START,CUTOFF,END,power(),gate(),elapsed(),flush=True)
def dispatch():
    name=sys.argv[1]
    if name=='init':return initialize()
    fixed()
    assert name.startswith('rp_') and (HERE/(name+'.py')).is_file()
    late=name in ('rp_meter15','rp_verify15','rp_report15','rp_review15','rp_recheck15')
    gate(1100000000,not late)
    assert read(JOB/'stage8b/backend.json')==read(J12/'stage8b/backend.json')
    base.END=(DRAIN if late else CUTOFF)+timedelta(minutes=3)
    original=base.sample
    def meter(m,k):
        rec=original(m,k)
        if rec['free_bytes']<=FLOOR+SAFE+EXTERNAL and not (JOB/'stop.json').exists():
            save(JOB/'stop.json',dict(time=now().isoformat(),stage=k))
        return rec
    base.sample=meter
    main(*sys.argv[1:])
if __name__=='__main__':dispatch()
