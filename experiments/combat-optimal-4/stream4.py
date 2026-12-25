from global4 import *
import ctypes as ct
def avail():
    m=(ct.c_uint64*8)();m[0]=64
    assert ct.windll.kernel32.GlobalMemoryStatusEx(m)
    return min(m[2],m[4])
def ctag(a,t):
    n=deck(a)[6]+deck(a)[7]
    bits=((720720*scale(a))**t*100000).bit_length()
    return 'c'+str(next(x for x in ([8,11]if n==0 else [11,14,17]if n==1 else[17,23,24])if bits<64*x))
def suite(i,a,tag,levels,compare=False):
    folder=curve(i,a,tag)
    if (folder/'stop.json').exists():return
    last=None;reason='depth'
    for t in levels:
        if not cap(a,t):reason='width';break
        f=folder/f'd{t:02}.json'
        if f.exists():
            y=read(f)
        else:
            guard(10e9)
            cfg=ctag(a,t)
            if cfg!=last:
                if last:z.close()
                z=DP(cfg);mode=1;last=cfg
            else:mode=0
            y=layer(z,i,a,t,mode)
            if compare:
                ref=read(curve(i,a)/f'd{t:02}.json')
                assert y['v']==ref['v']
            put(f,dict(y,i=i,a=a,engine=cfg,reset=mode,at=now()))
        if not gap(y):reason='equal';break
        if y['peak']>6.5e9 or y['stats'][9]>4000000:reason='memory';break
    if last:z.close()
    put(folder/'stop.json',dict(reason=reason,t=y['t'],at=now()))
    print('complete',cell(i,a),y['t'],reason,float(gap(y)),round(sum(v['wall']for v in loadpath(i,a,tag))/1e9,1),round(y['peak']/1e6),int(avail()/1e6),now(),flush=True)
def batch(j,n):
    items=[a for a in g4 if a not in g2]
    for a in items[j::n]:
        if (curve(7,a)/'stop.json').exists():continue
        while avail()<3.3e9:time.sleep(12)
        suite(7,a,'global',[3,5,7,9,11,13,15,17,19,21,23,25,27,29,31])
if __name__=='__main__':
    if sys.argv[1]=='test':
        for i,a in [(7,0),(19,1),(7,4)]:suite(i,a,'cache-test',[r['t']for r in loadpath(i,a)],True)
    else:batch(int(sys.argv[1]),int(sys.argv[2]))
