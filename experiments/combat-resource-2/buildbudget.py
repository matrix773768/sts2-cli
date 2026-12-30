"""Checked local overlay of the frozen native tree."""
from budgetenv import *
import build10
once=build10.once
BASE=OUT/'build'
def source(tag):
    x=build10.looksource('confirm1')
    assert x==(ten.OUT/'build/confirm1/look10.rs').read_bytes()
    if tag=='plain':return x
    import funding
    return funding.render(x.decode(),tag).encode()
def overlay(s):
    x=build10.overlay(s)
    assert x.encode()==(ten.OUT/'build/confirm1/collect.rs').read_bytes()
    if sys.argv[1]=='plain':return x
    import funding
    return funding.host(x)
def binary(tag):return types.FunctionType(build10.binary.__code__,dict(vars(build10),BASE=BASE))(tag)
def make(tag):
    env=dict(globals(),SOURCE=BASE/'src',TARGET=build10.TARGET,looksource=source)
    if tag=='plain':fun=types.FunctionType(build10.build.__code__,env)
    else:
        import inspect,funding
        env['energy']=funding.energy
        x=once(inspect.getsource(build10.build),'        put(k,v)',"        if k=='src/environment.rs':v+=energy.encode()\n        put(k,v)")
        exec(x,env)
        fun=env['build']
    fun(tag)
if __name__=='__main__':make(sys.argv[1])
