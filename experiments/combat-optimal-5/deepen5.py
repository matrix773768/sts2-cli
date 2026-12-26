"""Fresh proof attempts for every open real development problem after m10a."""
from reach5 import *
# One level beyond each independently verified floor. Preserve every earlier cap.
START=[(11345,10),(32345,7),(19929,5),(32329,5),(18650,4),(14170,4),(6570,5),(12137,3),(18658,4),(15490,3),(5946,5),(32337,4),(5954,3),(593,4),(5938,3),(18002,3),(15498,2),(23434,2),(28066,2)]
def work(worker,n,seconds,tag='deeper'):
    until=time.monotonic()+seconds
    limit=640000000
    roots=START[worker::n]
    for delta in range(11):
        for k,first in roots:
            t=first+delta
            dest=J/f'reach/{tag}/{k}'
            if (dest/'ended.json').exists():continue
            while ram()[1]<7500000000 and time.monotonic()<until and left()>5500:time.sleep(20)
            if time.monotonic()>=until or left()<5500:return
            safe(10e9)
            f=real(k);bits=width5(Game(f),t,0)
            if bits==0:a={'status':'width'}
            else:
                print('work',k,t,bits,now(),flush=True)
                a=layer(str(k),f,0,t,tag,limit,'real','ac'+str(bits),{8:3490000,16:3190000,32:1640000}[bits])
            if a['status']not in ['interval','lower','feasible']or a['solve']['memo']>=a['memory']*.95:
                store(dest/'ended.json',dict(depth=t,last=a['status'],at=now()))
if __name__=='__main__':
    if sys.argv[1]=='worker':work(*map(int,sys.argv[2:]))
    elif sys.argv[1]=='run':
        n,window=map(int,sys.argv[2:])
        assert 0<n<=4
        ps=[subprocess.Popen([sys.executable,'-B',__file__,'worker',str(k),str(n),str(window)])for k in range(n)]
        status=[p.wait()for p in ps]
        print(status,now());assert not any(status)
