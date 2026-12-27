
from backtrack8 import *
def run(tag,src,label):
    bind8()
    review={r['rank']:r for r in read(Z/f'backtrack/{src}.gz')['rows']if r['status']=='unresolved'}
    failed={k:t for k,h,a,t in booked(label)if k in review}
    with worker8(tag)as u:
        for r,f in frames():
            k=r['rank']
            if k not in review:continue
            assert key(r)==review[k]['key']
            v=review[k];g=Game8(restored(r,f));t=failed[k];s=list(map(int,v['s']));a=t['codes'][len(v['trace'])]
            b=v['nf'].get('board')
            print(k,v['before'],v['after'])
            print('action',a,'rest',v['failed'],v['error'][-175:])
            if not b:continue
            print('before zones',[(c['kind'],n)for c,n in v['f']['board']['bag']])
            print('after zones',[(c['kind'],n)for c,n in b['bag']],[(c['kind'],c['level'])for c in b['discard']])
            cost,draw,turn,d,opts=u.step(g,tuple(s),a)
            of=Counter();where=[];bg=(g.bin(b['hand']),g.bin(b['top'])+sum(g.bit(c)*n for c,n in b['bag']),g.bin(b['discard']))
            for w,y in opts:
                try:project8(g,y,b);of['match']+=1
                except Exception as ex:
                    frame=traceback.extract_tb(ex.__traceback__)[-1]
                    of[frame.line[:95]]+=1
                    how=sum((p^q).bit_count()for p,q in zip(bg,y[:3]))
                    where.append((how,frame.line,str(ex)[:130],y,w))
            print(cost,draw,d,len(opts),of.most_common(4))
            print('data',g.data,'s',[(i,x)for i,x in enumerate(s[3:])if x])
            for how,line,msg,y,w in sorted(where)[:5]:
                print(how,line,msg,y[:3],w,[(i,x)for i,x in enumerate(y[3:])if x])
if __name__=='__main__':run(*sys.argv[1:])
