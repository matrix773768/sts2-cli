"""Post-clock work. Each receipt is content-checked on replay. Separate pools for pricing and proof."""
from lab12 import *
from concurrent.futures import ThreadPoolExecutor
def call(name):
    guard()
    file=W/'cost'/(name.replace(' ','_')+'_'+str(time.time_ns())+'.log')
    print('begin',name,file.name,flush=True)
    with file.open('xb')as f:
        cp=subprocess.run([sys.executable,'-B','-u',*name.split()],stdout=f,stderr=subprocess.STDOUT,cwd=E)
    print('done',name,cp.returncode,flush=True)
    if cp.returncode:raise RuntimeError((name,file.read_text(errors='replace')[-1024:]))
def split(job,n):
    with ThreadPoolExecutor(n)as pool:
        active=[]
        for i in range(n):
            # The historical host allocates a timestamp-named directory.
            if i:time.sleep(1.5)
            active.append(pool.submit(call,f'{job} {i} {n}'))
        for task in active:task.result()
def panel():
    for cmd in ['fixed12.py prepare fixed','fixed12.py capture fixed']:split(cmd,2)
    if not (W/'choices.json').exists():
        if not (W/'scope.json').exists():call('realign12.py record')
        split('realign12.py replay',2)
        call('realign12.py check')
    else:assert read(W/'choices.json')['confirm']==digest(W/'confirmed.json')
def label():
    for g in ('fixed','dense'):split('price12.py run '+g,3)
def proof():
    for g in ('fixed','dense'):split('price12.py check '+g,3)
def replay():
    for side,back,group in [('fw','bw','hard'),('sf','sb','short')]:
        with ThreadPoolExecutor(2)as pool:
            list(pool.map(call,[f'cold12.py {group}{i} {side}{i} {back}{i}'for i in range(2)]))
def shoot():
    split('preload12.py',2)
    split('cold12.py hard cross -',2)
def cohort(*tasks):
    with ThreadPoolExecutor(len(tasks))as pool:
        children=[pool.submit(x)for x in tasks]
        for t in children:t.result()
def run():
    assert all((W/'matches'/f'{s}{j}'/'order.json').exists()for s in ('fw','bw','sf','sb')for j in range(2))
    for k,h in read(W/'confirmed.json')['code'].items():assert digest(E/k)==h
    cohort(panel,replay)
    cohort(label,shoot)
    proof()
if __name__=='__main__':globals()[sys.argv[1]]()
