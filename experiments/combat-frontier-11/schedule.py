"""Stages and receipts. Training programs do not read fixed outcomes."""
from lab11 import *
import contextlib
def lock():
    verify('S')
    p=H/'models'
    metrics={x.name:get(x)['metrics'] for x in p.glob('bounded*.json')}
    assert len(metrics)==4
    hist=read(H/'maintrain.json')
    assert hist['tot']['traj']==12160+309+336+1024+640
    plan=dict(parent=digest(D/'S.json'),architecture='Hier best aggregate Brier + P2, Full slower, Pool better overall MC on T-only partial data, Plan head untrained on pilot. bounded sentinel fix applied to every model.',arch='Hier',width=32,steps=960,pre=540,
        train=hist,pilot=metrics,
        design='K0 base. KA and KB both pre+Q retention. KB-only W pre. Same init, exposure, schedule (0.003x.32 at .72), independent W RNG, seeds 110/111/112. Main seed 110. Primary head Plan, separate T. HP/80, var/6400. MC + .55 difference + .25 rolling process + .30 moment + .03 Q. W=.4. Unsolved masked.',
        model='Select within arm at step 1, 240,480,960 by DEV pooled MAE + .6 Plan-source MAE + .3 sampled pair MAE. Never use historical fixed or battle. Hard cases diagnostic only. Freeze failure at nonfinite or incompatible head: disclose, use KA then K0.',
        report='P3 question 6/5 front damage and absolute block, Brier first of seven. W any satisfying play. Explicit unmasked, known-only support and conditional m1/m2. Kpre/Kjoint and half fraction optional. Claim no label savings without same total cost.',
        deployment='Hard pair Plan-Leaf[KB] minus Plan, paired donors 4 cells, lower >0 and +.5 HP win point nonnegative. KB-KA fixed +.25 and lower>0 after primary. Full cold all. Existing historical DEV regression. P compatible and extra separately.')
    pin('M',plan,[D/'S.json',H/'wire.json',H/'proof_dev.json',H/'build/lab/manifest.json',E/'fit11.py',E/'net11.py',E/'public11.py',E/'data11.py',*sorted((W/'tensors/main').glob('*'))])
def run(tag,specs):
    guard()
    with contextlib.ExitStack()as ctx:
        ps=[]
        for task in specs:
            args=task.split(',')
            out=H/'logs'/f'{tag}_{time.time_ns()}_{args[0]}.txt'
            out.parent.mkdir(exist_ok=True)
            f=ctx.enter_context(out.open('xb'))
            proc=subprocess.Popen([sys.executable,'-X','utf8','-B','-u',*args],cwd=E,stdout=f,stderr=-2)
            print(out.name,proc.pid,flush=True);ps.append(proc)
        codes=[t.wait()for t in ps]
        assert not any(codes),codes
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    elif sys.argv[1]=='main':
        for arm in ('KB','KA','K0'):
            run(arm,[f'fit11.py,main,{seed},{arm}'for seed in [110,111,112] if not(H/f'models/main_{arm}_{seed}.json').exists()])
    else:run(sys.argv[1],sys.argv[2:])
