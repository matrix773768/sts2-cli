"""Only this stage joins the two frozen discoveries."""
from diagnostics11 import *
from rp_tests11 import validate
from rp_entry11 import opening_summary
import subprocess

def report():
    docs,inputs,locks=panel()
    worlds,cov=prepare(docs,inputs,locks)
    d=stats(evaluate(worlds))
    d.update(diagnose(docs,worlds,locks))
    d['coverage']=cov
    costs,errors=audits(['PN','A','B'])
    d.update(costs)
    meta=dict(worlds=len([w for w in worlds if w['shared']]),questions=sum(t['eligible'] for t in cov),
        assigned=len(docs['roots']['subjects']),tests=official(d),case_pool=locks[0]['flip_count'],
        prefix_worlds=sum(t['pre_A'] and t['pre_B'] for t in cov)/2,
        use='all worlds historical after closing. No production policy update.')
    return worlds,d,errors,meta

def reference_test(worlds,d):
    f=R/'check.json'
    if not f.exists():
        tmp=R/'check.stage'
        print(subprocess.check_output([sys.executable,'-B',str(HERE/'rp11_reference.py'),'--npz',str(R/'panel.npz'),
            '--out',str(tmp)],text=True)[:420],flush=True)
        assert validate(d,fast(tmp),worlds)==72
        tmp.rename(f)
    return validate(d,fast(f),worlds)

if __name__=='__main__':
    gate(350000000,False)
    gc.disable()
    if sys.argv[1]=='report':
        worlds,d,errors,meta=report()
        print('sample',meta,flush=True)
        save_panel(npz_data(worlds))
        print('independent checks',reference_test(worlds,d),flush=True)
        publish(d)
        put('unresolved.json',errors)
        put('coverage.json',meta)
    elif sys.argv[1]=='opening':
        data,folds,locks=panel()
        world,_=prepare(data,folds,locks)
        rows=opening_summary(data,world)
        publish(dict(opening=rows))
        print('openings',len(rows),sum(t['battles'] for t in rows))
    else:raise ValueError
