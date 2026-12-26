"""Fresh policy walks after certification. No blind-arm trajectory is used."""
from attaincheck5 import *
import attaincheck5 as ac,inspect
def replay(file):
    d=file.parent
    if (d/'native.gz').exists():return
    x=read(file);k=x['case']['k'];t=x['case']['depth']
    assert x['policy']==hashfile(d/'policy.txt')and x['case']['frame']==sha(raw(real(k)))
    source=inspect.getsource(ac.check)
    source='def check(k):\n'+source[source.index('    f=real(k)'):]
    source=source.replace('choice.txt','policy.txt').replace("x['exact']","x['audit']").replace("attaincheck5.py","replay5.py")
    env=dict(vars(ac),d=d,x=x,t=t)
    exec(source,env)
    env['check'](k)
def walk(root):
    for p in sorted((J/root).glob('*/*/result.json')):
        x=read(p)
        if x['status']not in ('interval','equal'):continue
        replay(p)
        if x['status']=='equal':
            v=x['case'];k=v['k'];src=read(J/'rescue/plan.json')['jobs']
            h=next(z['h']for z in src if z['k']==k)
            f=p.parent/'floor.json'
            if f.exists():continue
            z=floor5.evaluate(real(k),h,0,2100000,89000000,'m40b')
            if 'value'in z:assert z['value']==v['lower']
            store(f,z)
            print(k,z.get('value'),z.get('stop'),now(),flush=True)
if __name__=='__main__':
    for root in sys.argv[1:]:walk(root)
