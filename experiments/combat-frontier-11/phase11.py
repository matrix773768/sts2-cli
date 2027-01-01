"""Stages after timed rings. Each ticket is immutable and recoverable by full root."""
from lab11 import *
def runner(spec):
    guard();t=time.monotonic()
    args=spec.split()
    path=H/'logs'/f"later_{time.time_ns()}_{args[0]}.log"
    print(spec,path.name,flush=True)
    with path.open('xb')as f:
        p=subprocess.run([sys.executable,'-B','-u',*args],cwd=E,stdout=f,stderr=-2)
    print(p.returncode,round(time.monotonic()-t,2),path.read_text(errors='replace')[-430:],flush=True)
    p.check_returncode()
def stage(g):
    specs={
      'capture':['fixed11.py collect test 0 1','fixed11.py replay test','generate.py fan fixed11.py collect fixed 4','fixed11.py replay fixed'],
      'audit':['schedule.py audit '+ ' '.join(f'cold11.py,{name}{k},{group}{k},{front}{k},{back}{k}'for name,group,front,back in [('cold','hard','forward','backward'),('light','short','brief','check')]for k in (0,1)),
        'measure11.py hard','measure11.py short'],
      'tickets':['generate.py fan tickets11.py price Plan16 5','generate.py fan tickets11.py price Plus32 5','generate.py fan tickets11.py price Tree4 3'],
      'cross':['generate.py fan swap11.py go 4','generate.py fan cold11.py recheck hard cross - 4','measure11.py cross'],
      'truth':['generate.py fan check_price.py Plan16 5','generate.py fan check_price.py Plus32 4','generate.py fan check_price.py Tree4 3','price_report.py','moments11.py'],
      'other':['unit11.py','knowledge11.py','exact11.py run','exact11.py price']}
    for s in specs[g]:runner(s)
if __name__=='__main__':
    for g in sys.argv[1:]:stage(g)
