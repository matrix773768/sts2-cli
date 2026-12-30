"""Falsification check of missing alternatives. No change to the locked candidate tree."""
from buildro import setup,build,once,source
if __name__=='__main__':
    v=setup(source())
    v['wide12.rs']=once(v['wide12.rs'],'let width=if root{15}else{3};',
            'let width=if root{15}else if self.ro.small{8}else{3};')
    build('broad',v)
