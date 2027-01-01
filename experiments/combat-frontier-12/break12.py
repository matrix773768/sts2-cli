"""Perturb original records in memory, then retry the original. No mutation of capture files."""
from lab12 import *
from checks12 import exercise,enforce
from measures12 import code
import copy
def run():
    sys.path.insert(0,str(B/'checks'))
    import verify12 as verify
    tests={}
    base=verify.rows
    def reject(label,table,fn,change):
        def task(corrupt):
            def fetch(root,name,fields):
                allrows=list(base(root,name,fields))
                if name==table and corrupt:change(allrows)
                return iter(allrows)
            verify.rows=fetch
            try:return fn()
            finally:verify.rows=base
        tests[label]=exercise(task,[True],[False])
    booklet=verify.book();manifest=read(W/'confirmed.json')
    f=lambda:verify.fixed(W,booklet,manifest)
    p=lambda:verify.panels(W,booklet,manifest)
    reject('fixed_pairing','tickets.csv',f,lambda a:a.pop(0))
    reject('shared_stream','tickets.csv',f,lambda a:a[0].update(world=a[0]['world']+'-new'))
    reject('whole_panel','hard.csv',p,lambda a:a.pop(0))
    reject('reverse_order','short.csv',p,lambda a:a[0].update(reverse_ok='0'))
    reject('swap_identity','swap.csv',p,lambda a:a[1].update(later='10801'))
    reject('budget_accounting','hard.csv',p,lambda a:a[1].update(seconds='0'))
    reject('same_semantics','p4.csv',lambda:verify.p4(W),lambda a:a[1].update(contract='wrong'))
    reject('gradient_off','p4_delta.csv',lambda:verify.p4(W),lambda a:a[0].update(used='0'))
    reject('family_coverage','families.csv',lambda:verify.families(W,booklet),
        lambda a:[x.update(online_used='0')for x in a if x['family']=='Q3'])
    reject('independent_ablations','training.csv',lambda:verify.training(W,booklet),
        lambda a:a.pop(next(i for i,r in enumerate(a)if r['arm']=='noZ')))
    # FULL tape corruption against the independent proof, without calling a policy.
    from source11 import truth7
    first=read(W/'panels/hard0.gz')[0][0]['id']
    cold=read(W/f'cold/fw0/{first}.gz')
    row=next(x for x in cold['rows']if x['method']=='B12')
    proof=cold['proofs'][row['share']]
    original=read(W/f'fw0/B12/{first}.gz')
    for key in ('tape','settled'):
        z=copy.deepcopy(original)
        w=z['result']['world']
        if key=='tape':w['tape'][0]+=1
        else:w['settled'][0]['hp']+=1
        tests[key]=exercise(truth7.validate_native,[z,proof],[original,proof])
    print('mutants rejected',sorted(tests))
    save(W/'review/perturb.json',tests)
if __name__=='__main__':run()
