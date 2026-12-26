"""Increase the exact horizon for unclosed observed starts, after native evaluation."""
from reach5 import *
def run_real(j,n,tags,tag,ver='m5',amount=240000000):
    rows=[]
    for q in tags:
        for p in sorted((J/'ceilings/r1'/q).glob('*.json')):
            a=read(p)
            if a['status']!='equal':rows.append((a['rank'],a['depth'],p))
    for k,d,p in rows[j::n]:
        if left()<=3400:return
        while ram()[1]<7e9 and left()>3400:time.sleep(20)
        if left()<=3400:return
        print('start',k,d+1,now(),flush=True)
        series5(str(k),real(k),0,d+1,tag,amount,'real',ver)
def run_trance():
    k='draw-BattleTrance+'
    f=read(J/f'grid/native/{k}.gz')['frame']
    series5(k,f,1,15,'trance',150000000)
if __name__=='__main__':
    if sys.argv[1]=='real':run_real(int(sys.argv[2]),int(sys.argv[3]),sys.argv[4].split(','),sys.argv[5],sys.argv[6])
    else:run_trance()
