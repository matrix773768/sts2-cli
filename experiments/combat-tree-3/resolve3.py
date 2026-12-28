"""Post-run receipt for rejected P wrappers only. Never replace a booked row."""
from condition3 import *
def failed():
    for f in sorted((OUT/'plays').glob('*/*-0.gz')):
        q=get(f)['results']['P']
        if 'error'in q:yield f.parent.name,int(f.stem.split('-')[0]),q
def check(name):
    rows=list(failed());print([(k,i)for k,i,z in rows])
    if not rows:return
    t=base();h=t.b.Price();p=Host('n1');cold=t.b.Probe('g3')
    try:
        condition=conditional(h,get('tune.gz')['rows'][4],p,0)
        for k,i,z in rows:
            r=get('roster.gz')['data'][k][i]
            real=h.engine.run
            extra={}
            def sample(q,*args,**kw):
                w,re=real(q,*args,**kw)
                if q.get('por_entry'):
                    entry=w['ov_fights'][0]['entry']
                    b=w['audit_root_public']['board']
                    extra.update(before=entry['hp'],actual=b['hp'],maximum=b['max_hp'],floor=entry['floor'],relics=b['relics'],
                        status=w['status'],limits=w['por']['cap'],tape=w['tape'])
                return w,re
            h.engine.run=sample
            try:
                res=conditional(h,r,p,0)
                live=cold(**coords(r),actions=res['tape'])
                assert live[0]['board']['hp']==extra['actual']and [v['paid']for v in live[1:]]==res['events'] and live[-1]['settled']==res['settled']
                extra['proof']='G3'
                print(k,i,extra['before'],extra['actual'],extra['relics'])
                save(f'{name}/{k}-{i}.gz',dict(original=z,extra=extra,result=res))
            except Exception:
                print(k,i,extra,traceback.format_exc()[-340:])
            finally:h.engine.run=real
    finally:h.engine.close();p.close();cold.close()
if __name__=='__main__':check(sys.argv[1])
