"""Original ticket only. Pass the exact native prefix to locked KERNEL-2 P.
The extended encounter fields are collected from its audited entry, never a suffix.
The G3 replay independently checks the actual entry, tape and settlement."""
from roster3 import *
import traceback
def run(host,r,probe):
    from clocks8 import stamp,duration
    c=host.c
    entry=coords(r)
    f,=probe(**entry)
    pos,act,enc,hp,_,floor,_=get(B/f"arrival/arrive/{r['index']}.gz")['fights'][r['slot']]
    b=f['board']
    assert pos==r['offset']and act==1 and enc==f['enc'] and b['hp']==hp and enc[:2]==[r['enc'],r['room']]
    # The engine validates the actual job against floor, encounter and room.
    v=dict(seed=r['seed'],act=act,enc=enc[0],floor=floor,room=enc[1],boss=enc[2],entry=hp,prefix=entry['prefix'],
        expected=dict(floor=floor,enc=enc[0],room=enc[1],boss=enc[2]),public=dict(deck=f['deck']))
    engine=host.engine;real=engine.run
    def check(q,*args,**kw):
        w,z=real(q,*args,**kw)
        if q.get('por_entry'):
            pub,=w['ov_fights']
            u=pub['entry']
            assert u['deck']==f['deck'] and w['audit_root_public']['board']==b
            assert u['hp']==hp and u['act']==1 and u['floor']==floor
            v['expected']['before']=[u['max'],u['gold'],u['relics'],u['potions']]
            v['public']=u
        return w,z
    engine.run=check
    try:result=host.baseline(v)
    finally:engine.run=real
    seq=probe(**entry,actions=result['tape'])
    assert seq[0]==f and seq[-1]['settled']==result['settled']
    paid=[q['paid'] for q in seq[1:]]
    details=[f0['detail'][i]for f0,i in zip(seq[:-1],result['tape'],strict=True)]
    result.update(loss=sum(max(0,x-y) for row in paid for x,y in row),events=paid,moves=details,drink=sum(m.startswith('DrinkPotion') for m in details))
    return result
def test(name):
    t=base()
    h=t.b.Price();p=t.b.Probe('g3')
    try:
        for j,r in enumerate(get('tune.gz')['rows'][:6]):
            try:
                res=run(h,r,p)
                print(j,res['loss'],res['settled'],res['drink'],res['clock']['wall']/1e6)
                save(f'{name}/{j}.gz',res)
            except Exception:
                traceback.print_exc();break
    finally:h.engine.close();p.close()
if __name__=='__main__':test(sys.argv[1])
