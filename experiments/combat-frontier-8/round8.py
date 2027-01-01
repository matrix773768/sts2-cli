"""Resident clocks exactly as in F7. Independent controller and reference hosts."""
from join8 import *
import join8,ring7 as ring,matches7 as matches
import inspect
OPTIONS=['P','T','Fast','Plan','Joint','Extra']
def panel(group):
    if group=='f6pilot':return subset('pilot')[:1]
    if group=='small':return subset('pilot')
    assert group=='confirm'
    return get(H/'confirm.gz')
def lock():
    verify('PAIRS');v=get(H/'testJoin.json')
    assert v['flip']['Joint']>0
    exclude=set(get(D/'BASE.json')['plan']['lab']+get(D/'BASE.json')['plan']['reserve']+[r['donor']for r,b in subset('case')])
    roster=[(r,b)for r,b in subset('held')if r['donor']not in exclude]
    assert not any(r['i']==125 for r,b in roster)
    ids=Counter(r['cell']for r,b in roster)
    log(H/'confirm.gz',roster)
    pin('FINAL',dict(ids=ids,donors=len(set(r['donor']for r,b in roster)),primary='Joint',arms=OPTIONS,
        denominator='four equal cells, donor mean inside, deaths=0, separate wins. TECH void not imputed. Paired donor cluster replacement across cells, 20000 draws seed 880224.',
        elapsed='Rotated then reverse. Matched resident wall through settlement before archival. Ratio max of paired two-pass means, disclose single pass. Extra ordinary +1 style 14 each confirm finalist. Joint gap at most .75 intervention, >.25 to switch.',
        thresholds='Extra within 10% total, largest <=20 P. Both vs Plan and Extra lower CI>0 to establish own benefit. Challenge vs T >=1 HP lower>0 win point nonnegative and speed.',
        methods={m:cfg(m)for m in OPTIONS[2:]},pilot=v['wall'],preflight='Small four cells exclusively lab, separate clocks.',
        historical='F7 DEV hard only. Exclude 125 and donor aliases before inspection. No training. Prior exposure to F7 results.'),
        [H/'confirm.gz',D/'RANK.json',D/'PAIRS.json',E/'round8.py',E/'join8.py',H/'testJoin.json',H/'build/f8/f5.exe',
         Z/'safety.gz',F7/'ring7.py',F7/'matches7.py',F7/'decision7.py',F7/'f7_projector.py'])
    print('locked',ids)
def pulse(label,start=False):return tick(label,start)
def worker(*args):
    matches.version=cfg
    matches.panel=panel
    matches.guard=lambda start=False:guard(start)
    matches.state=lambda:guard(False)
    with ExitStack()as ctx:
        class Watch(ring.Watch):
            def close(self):pass
            def run(self,*a):
                join8.SERVICE.memo.clear()
                return super().run(*a)
        matches.launch=lambda tag:Watch(attach(ctx))
        matches.worker(*args)
def run(tag,group,reverse):
    assert tag.isidentifier()
    verify('FINAL');verify('RANK')
    # Substitute only the child entrypoint. No edits to earlier experiments.
    src=inspect.getsource(ring.run);target="str(X/'ring7.py')"
    assert src.count(target)==1
    ns=dict(vars(ring),panel=panel,pulse=pulse,X=E)
    exec(src.replace(target,"str(X/'round8.py')"),ns)
    ns['run'](tag,'f8',group,','.join(OPTIONS),reverse)
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    elif sys.argv[1]=='worker':worker(*sys.argv[2:])
    else:run(*sys.argv[1:])
