"""Spot the first offending transition in a sealed supplemental trial."""
from timed8 import locked as selection8
from backtrack8 import replay as trace8
from roll8 import *
import traceback
def scan(group,idx,label,*alt):
    bind8();idx=int(idx)
    origin,arm,rows,order=selection8(group)
    tag=alt[0]if alt else origin
    r=order[idx]
    store=read(Z/f'paired/{group}/{idx}.gz')
    assert store['key']==rows[idx]['key']==key(r)
    z=store['results'][arm];x=actual([r])[r['entry']]
    p=Life();c=Probe('g3')
    try:
        with worker8(tag)as u:
            d=trace8(x,z,p,c,u,'prefix')
            print(r['rank'],d['status'],[(k.get('name'),k['code'])for k in d['trace']])
            if d['status']!='matched':
                print('old',d['before'],'new',d['after'])
                if d['parts']:
                    g=Game8(restored(r,x['f']))
                    b=d['nf']['board']
                    for w,t in d['parts'][1:]:
                        y=tuple(map(int,t))
                        print(w,[(j,n)for j,n in enumerate(y)if n])
                        try:project8(g,y,b)
                        except Exception as e:
                            d['projection']=traceback.format_exc()[:3600]
                            print([(q.filename.split('\\')[-1],q.lineno,q.line)for q in traceback.extract_tb(e.__traceback__)[-5:]],str(e)[:180])
            else:print(d['last'])
            save(f'backtrack/{label}.gz',dict(tag=tag,rank=r['rank'],j=idx,key=key(r),trial=d))
    finally:p.close();c.close()
if __name__=='__main__':scan(*sys.argv[1:])
