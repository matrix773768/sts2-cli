"""Final isolated trial reconstruction and loader test. No checkpoints published."""
from night import *
from recheck import main as recheck

if __name__=='__main__':
    gate(1200000000,True)
    from conditional_mc import check
    print(check(),flush=True)
    recheck()
    if not sys.argv[1:]:
        from learn_example import exercise
        for arm in ('P0','P1-MC','P1-TD'):
            gate(1200000000,True)
            exercise(policy=arm)
