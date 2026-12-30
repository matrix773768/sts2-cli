"""Only pass current entry information to the existing TREE-8 outer callback."""
from corerun import *
import types,build10,make8
def build(tag):
    verify()
    def overlay(text):
        relay=make8.relay(text)
        return build10.once(relay,'"key":stamp,"enc":encounter,',
           '"key":stamp,"snapshot":if steps==entry_step{ov_fights.last()}else{None},'
           '"before":if steps==entry_step{Some(&inventory)}else{None},"hp":entry_hp,"enc":encounter,')
    code=build10.build.__code__
    fun=types.FunctionType(code,dict(globals(),SOURCE=OUT/'build/src',BASE=OUT/'build',
         TARGET=build10.TARGET,overlay=overlay,looksource=lambda _:b'// The external combat host is immutable.\n'))
    fun(tag)
if __name__=='__main__':build(sys.argv[1])
