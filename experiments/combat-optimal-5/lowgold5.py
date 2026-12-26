"""Fill the low end of the tested two-target range before closure."""
from threshold5 import *
def low(hits):
    assert 1<=hits<=3 and left()>1935
    setup()
    f=state('duo',0,20*hits)
    assert reach5.width5(Gold(f),18,1)in (8,16)
    reach5.layer(f'low-{hits}',f,1,18,'lowgold',76300000,'lowgold','coinB',2230000)
def show():
    rows=[]
    for h in range(1,4):
        p=J/f'reach/lowgold/low-{h}/18/result.json'
        z=evidence5.norm(p);assert z['root']==sha(raw(state('duo',0,20*h)))and z['open']==1
        if z['signature']:assert hashfile(p.parent/read(p)['file'])==z['signature']
        rows.append(z)
        print(h,z['status'],z['lo'],z['up'])
    sheet('LOWGOLD',rows)
if __name__=='__main__':
    if sys.argv[1]=='report':show()
    else:low(int(sys.argv[1]))
