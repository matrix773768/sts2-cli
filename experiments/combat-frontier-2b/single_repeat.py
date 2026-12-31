"""Restore execute's optional HP argument lost by the wrapper before its first timing."""
from audit_time import *
def repeat_once():
    assert trial.execute.__defaults__==(None,)
    for i,a in meter.grid:
        original=read(A/f'timing1-time-{i}-{a}.run')['cmd']
        assert trial.health(i,a)==original[3]
    src=once(inspect.getsource(single),'return old(*args)','return old(*args,None)')
    env=dict(globals())
    exec(src,env)
    env['single']()
if __name__=='__main__':repeat_once()
