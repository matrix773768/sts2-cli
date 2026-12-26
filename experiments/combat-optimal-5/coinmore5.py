"""Extend the paired pre-deal roots under the identical numerical and
legality contract. Never mix the extra runtime into the first pass."""
from coinpanel5 import *
import evidence5
CASES=['COIN-duo-Base','COIN-duo-MyShinies','COIN-duo-MyShinies+']
def extend(k,t):
    setup()
    f=read(J/f'stencil/paths/{k}.gz')['frame']
    assert f['board']['gold']==99
    if left()<2490:return
    if reach5.width5(Gold(f),t,1)not in (8,16):return
    assert reach5.ram()[1]>8000000000
    reach5.layer(k,f,1,t,'coinmore',115000000,'coinmore','coinB',2980000)
def summary():
    rows=[];steps=[]
    for k in CASES:
        t=read(J/f'stencil/paths/{k}.gz')
        arr=[]
        for d in ['stencil','coinmore']:
            for p in sorted((J/f'reach/{d}/{k}').glob('*/result.json')):
                z=evidence5.norm(p)
                assert z['root']==sha(raw(t['frame'])) and z['open']==1
                if z['signature']:assert hashfile(p.parent/read(p)['file'])==z['signature']
                arr.append(z);steps.append(z)
        r=evidence5.combine(arr);print(k,r['proof'],r['lower_value'],r['upper_value'])
        rows.append(dict(k=k,**r))
    sheet('COIN-DEEP',rows);sheet('COIN-HISTORY',steps)
if __name__=='__main__':
    if sys.argv[1]=='go':extend(CASES[int(sys.argv[2])],int(sys.argv[3]))
    if sys.argv[1]=='report':summary()
