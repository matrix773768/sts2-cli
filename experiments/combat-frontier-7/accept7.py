"""Execute only the fixed experiment from the single prospective lock."""
from hub7 import *
from f7_pilot import ring,proof
def main(step='measure'):
    import archive7 as store
    plan=checkpins('FROZEN')
    ensureprep()
    assert not g and state()['left']>0
    def scope(secondary):
        if secondary:return ('safety',','.join(plan['otherArms']),plan['moreRuns'],plan['reviewExtra'])
        return ('locked',','.join(plan['arms']),plan['rounds'],plan['review'])
    if step in ('measure','core','backup'):
        store.inputs()
        for sec in ([False,True]if step=='measure'else[step=='backup']):
            group,arms,names,review=scope(sec)
            for j,label in enumerate(names):
                print(state()['at'],label,arms,flush=True)
                ring(label,group,arms,j)
    elif step in ('check','checkmore'):
        group,arms,names,review=scope(step=='checkmore')
        proof(review,group,arms,*names)
        script='replica7.py'if step=='checkmore'else'scores7.py'
        subprocess.run([sys.executable,'-B','-X','utf8',str(X/script)],check=True,cwd=X)
    else:raise ValueError(step)
    print(state(),flush=True)
if __name__=='__main__':main(*sys.argv[1:])
