"""Bind the audited RP12 libraries to a NEW guarded process root before any worker imports."""
from pathlib import Path
import sys,os,time,shutil
DIR=Path(__file__).resolve().parent
TWELVE=DIR.with_name('outer-replay-12')
sys.path.insert(0,str(TWELVE))
import domain12 as d
OLD12=d.JOB
OLD13=OLD12.parents[1]/'outer-replay-13a/main'
BASE13='54f9bbecb54fa309ec93c5871e9c43e3c664098a'
POLICY13='8833d1c57bc553f31c9f96a2a8f9960481f1ae06569a44b87e6798c845b97973'
origin=OLD12.parents[1]/'outer-replay-13b/main'
start=d.datetime.fromisoformat('2026-12-17T13:48:04+08:00')
end=start+d.timedelta(hours=3)
for md in (d,d.base,d.base.env,d.base.infra):
    md.JOB=origin
    md.START=start
    md.END=end
    md.HERE=DIR
    md.FLOOR=110000000000
d.HEAD=d.base.HEAD=BASE13
d.CONTRACT=d.base.CONTRACT=DIR/'reference/REPLAY13B.md'
d.DATA=d.PRED=d.LOCK=d.CUTOFF=end-d.timedelta(minutes=21)
d.DRAIN=end-d.timedelta(minutes=4)
sys.path.insert(0,str(DIR))
from domain12 import *
from rp_pool5 import put5
from rp_register7 import fast
from rp_pool12 import PLAN,RULE,DOSE
from rp_meter12 import measure
import subprocess
OUT=DIR/'results'
assert JOB==origin and JOB!=OLD12 and HERE==DIR and not (JOB/'fallback.json').exists()
def verify():
    assert sha(POLICY)==POLICY13
    assert sha(CONTRACT)=='526d28fb6bd7694ee2eb7360f338fb43b0968d06c127c1c685fde6585f0a4875'
    assert sha(OLD12/'closed.json')=='57d19c65a8782b5ea6fd7bab11d07b73f765a8a78e518bd92e81ee8b7bff424f'
    assert sha(OLD13/'closed.json')=='55fc630627d95d68aea2381d7b80807234f75a6f267ce562b7e48f27013e9642'
    for p,x in [(TWELVE,OLD12),(DIR.with_name('outer-replay-13a'),OLD13)]:
        seal=read(x/'closed.json')
        assert not seal['active_after'] and seal['manifest']==sha(p/'results/manifest.json')
        hashes=seal['code'] if x==OLD12 else read(p/'results/sources.json')
        assert all(sha(p/k)==h for k,h in hashes.items())
    assert sha(OLD12/'inventory.json.gz')==read(OLD12/'closed.json')['inventory']
    return sealed()
def init():
    gate()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip()==HEAD
    assert sha(DIR/'reference/history.csv')==sha(DIR/'rerun-history.csv')
    spec=verify()
    verify_backend()
    for stage,config in [('stage2',spec),('stage7b',read(SEVENTH/'stage7b/backend.json')),('stage8b',read(EIGHTH/'stage8b/backend.json'))]:
        assert config==read(OLD12/stage/'backend.json')
        for key in ['collector','proof3']:
            if key in config:open_pin(config[key])
        f=JOB/stage/'backend.json'
        if not f.exists():save(f,config)
        assert read(f)==config
    audit=read(JOB/'start.json')
    assert audit['base']==HEAD and audit['start']==START.isoformat()
    if 'policy' not in audit:
        save(JOB/'timing.json',audit)
        audit.update(contract=sha(CONTRACT),policy=sha(POLICY),deadline=END.isoformat(),cutoff=CUTOFF.isoformat(),backend=BACKEND,
            power=power(),processors=os.cpu_count(),python=sys.version)
        # Complete own initial timestamp with certified identities, before any dispatch.
        p=JOB/'init.stage'
        p.write_bytes(orjson.dumps(audit))
        p.replace(JOB/'start.json')
    print('bound',JOB,START,CUTOFF,END,power(),gate(),os.cpu_count())
def guarded():
    module=sys.argv[1]
    if module=='init':return init()
    assert module.startswith('rp_') and (DIR/(module+'.py')).is_file()
    gate(2200000000,False)
    assert sha(POLICY)==POLICY13 and read(JOB/'stage2/backend.json')==read(OLD12/'stage2/backend.json')
    # rp_env subtracts three minutes when constructing the hard Windows job deadline.
    base.END=(DRAIN if module in ('rp_inspect13','rp_review13','rp_report13','rp_meter13') else CUTOFF)+timedelta(minutes=3)
    sample0=base.sample
    def sample13(m,name):
        s=sample0(m,name)
        if s['free_bytes']<=FLOOR+SAFE+EXTERNAL and not (JOB/'stop.json').exists():save(JOB/'stop.json',dict(stage=name,time=now().isoformat()))
        return s
    base.sample=sample13
    main(*sys.argv[1:])
if __name__=='__main__':guarded()
