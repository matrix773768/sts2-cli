"""Roll forward one exact layer at a time on previously memory-limited roots.
Use a hard node cap per layer and never escalate because of a lucky value.
"""
from packing5 import *
SERIES=[
 [(19929,6),(32329,6),(6570,5),(5946,5),(593,4),(32337,4),(28850,5),(18002,3),(12137,4),(5938,5),(5954,3)],
 [(27978,3),(28738,3),(22354,3),(28842,2),(11234,2),(932,3),(28834,2),(6978,2),(22362,2),(23434,3),(15490,3)]]
def economy(j,timer):
    assert read(J/'accel/mem1/tested.json')['ver']=='eco32'
    assert not read(J/'diff/e17a.json')['bad']
    tag='ec'+str(j)
    until=time.monotonic()+timer
    # 'memo' counts resident compact entries, not total distinct states.
    for delta in range(10):
        for k,base in SERIES[j]:
            t=base+delta
            dst=J/f'reach/{tag}/{k}/ended.json'
            if dst.exists():continue
            while time.monotonic()<until and left()>6200 and ram()[1]<8500_000_000:time.sleep(20)
            if time.monotonic()>=until or left()<=6200:return
            safe(15e9)
            f=real(k);n=width5(Game(f),t,0)
            if n:
                print(tag,k,t,n,now(),flush=True)
                a=layer(k,f,0,t,tag,285000000,'real','eco'+str(n),7120000)
            else:a=dict(status='width')
            if a['status']not in ('lower','interval','feasible')or a['solve']['nodes']>=260000000:
                store(dst,dict(at=now(),status=a['status'],t=t))
if __name__=='__main__':economy(*map(int,sys.argv[1:]))
