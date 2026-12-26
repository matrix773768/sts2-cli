"""Retry the open real-mechanism combinations in decreasing depth order.
Only the proof engine changes, never the actual policy or source rows."""
from stretch5 import *
def again(tag,j,n,seconds):
    from evidence5 import norm
    scope=read(J/f'stretch/{tag}.json')
    until=time.monotonic()+seconds
    for d in [1,2,3,4]:
        for k,base,group in scope['rows'][j::n]:
            path=J/f'reach/{tag}/{k}'
            if (path/'ended.json').exists():continue
            if d>1 and not(path/f'{base+d-1:02}/result.json').exists():continue
            while ram()[1]<8600000000 and time.monotonic()<until and left()>5100:time.sleep(21)
            if time.monotonic()>until or left()<5100:return
            safe(14e9)
            f=read(J/f'grid/native/{k}.gz')['frame']
            q=norm(J/f'reach/{group}/{k}/{base:02}/result.json')
            assert q['open']==1 and q['root']==sha(raw(f))
            t=base+d;w=width5(Game(f),t,1)
            if w:
                z=layer(k,f,1,t,tag,125000000,'extra-'+group,'sy'+str(w),3800000)
                if 'value'in z.get('low',{}):assert Fraction(q['lo'])<=Fraction(z['low']['value'])
            else:z=dict(status='width')
            print(k,t,z['status'],now(),flush=True)
            if z['status']not in ('interval','lower')or z['solve']['nodes']>92000000:
                store(path/'ended.json',dict(status=z['status'],at=now(),t=t))
if __name__=='__main__':
    if sys.argv[1]=='plan':register('sh3',['pa','r3','dock'])
    if sys.argv[1]=='run':again('sh3',*map(int,sys.argv[2:]))
