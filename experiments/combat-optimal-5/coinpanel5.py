"""Matched HP, paired version, card and upgrade cost for gold-linked hits."""
from wealth5 import *
import stencil5 as st
def env():
    setup()
    def config(x):return Gold,'coinB',['MyShinies']
    ns=dict(vars(st),setup=config)
    for fn in (st.plan,st.go,st.levels,st.report):
        src=inspect.getsource(fn)
        src=src.replace("('WX','LS')","('COIN',)").replace("3250","2530").replace("HOME/'stencil5.py'","HOME/'coinpanel5.py'").replace("'STENCIL","'COIN")
        src=src.replace("for folder in ['diff','generated/tests']:assert not read(J/f'{folder}/{qa}.json')['bad']","assert not read(J/'diff/coinRB.json')['bad'];qa='coinRB'")
        exec(src,ns)
    return ns
if __name__=='__main__':
    ns=env()
    if sys.argv[1]=='plan':
        ns['plan']('COIN');st.setup=ns['setup'];st.live('COIN')
    if sys.argv[1]=='go':ns['go']('COIN',*map(int,sys.argv[2:]))
    if sys.argv[1]=='report':ns['report'](True)
