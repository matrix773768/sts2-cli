"""Small ordered queue. Never advances over an incomplete identity."""
from numeric_eval import *
def run_series(items,reserve=8400):
    for arg in items:
        if (X/'PAUSE').exists() or left()<reserve:break
        p=arg.split(',')
        m=p[0]
        if m=='train':
            _,kind,seed,top=p;seed=int(seed)
            s=path(kind,seed)
            if not (s/'49152.json').exists():
                with job('guide-%s-%d'%(kind,seed)):
                    fit(kind,seed,49152,int(top),reserve)
                if not (s/'49152.json').exists():break
            assert js(s/'recipe.json')['top']==int(top)
            restore(kind,seed,49152,'cpu')
        elif m=='cards':
            from cards import run_one
            _,kind,seed,step,width=p
            if not (D/'cards'/f'{kind}-{seed}-{step}-w{width}.npz').exists():
                with job('cards-'+kind+'-'+seed+'-'+step+'-'+width):run_one(kind,int(seed),int(step),int(width),'cuda')
        else:
            _,kind,seed,step=p
            s=D/'numeric'/('-'.join(p))
            if (s/'result.json').exists():continue
            with job('eval-'+'-'.join(p)):run(kind,int(seed),int(step),'cuda',m)
if __name__=='__main__':run_series(sys.argv[1:])
