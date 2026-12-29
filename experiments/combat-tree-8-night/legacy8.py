"""Calibration and reference on PANEL-ACCESS-1 DEV only, no new role for history."""
from math8 import *
def obtain():
    a=t.authorized();view=t.access.load_dev()
    meta=read(t.D/'DOMAIN.json')
    assert meta['data']==digest(t.D/'SCOPE.csv')
    menu={r['rank']for r in t.csvread(t.D/'SCOPE.csv')if r['menu']=='1'}-{'5786','24978','24986'}
    assert len(menu)==6571
    tab=Counter();selected=[];used=set()
    for r in a:
        t.access.require_dev(view,r['entry'],r['donor'])
        tab[r['room'],r['rank']in menu,ft.blocked(r)]+=1
    for k,n in [('Normal',160),('Weak',64)]:
        pool=[r for r in a if r['room']==k and r['rank']in menu and not ft.blocked(r)]
        for r in sorted(pool,key=lambda r:sha(('night8/math/'+t.key(r)).encode())):
            if r['donor']in used:continue
            selected.append(r);used.add(r['donor']);n-=1
            if not n:break
        assert n==0
    return dict(assets=inputs(),scope=meta['data'],dev=[[k,b,h,n]for (k,b,h),n in sorted(tab.items())],
            note='DEV. Prior S8 menu applicability only. Distinct donors, hash order, no selection on outcome.',
            rank=[r['rank']for r in selected],keys=[t.key(r)for r in selected]),selected
def run():
    verify()
    lock,rows=obtain()
    if not (OUT/'legacy.json').exists():save('legacy.json',lock)
    assert get('legacy.json')==lock
    info('role audit',lock['dev'])
    data=t.b.actual(rows)
    c=Counter()
    with closing(E58())as h,closing(m.Probe('g3'))as cold:
        t.b.admits(rows,data,h.u)
        for i,r in enumerate(rows):
            key=f'legacy/{i:03}.gz'
            if (OUT/key).exists():continue
            x=data[r['entry']]
            rec=h.quote(x['request'],'legacy')
            if 'error'not in rec:
                m.receipt(cold,x,rec);assert rec['bills']==rec['paid']and rec['off']==0
                assert rec['hashes'][0]==r['public']
                c[r['room']]+=1
            else:info('math gap',i,rec['error'][-220:])
            save(key,orjson.dumps(dict(i=i,r=r['rank'],room=r['room'],donor=t.donor(r),
                req=x['request'],ref=rec,public=r['public']),option=orjson.OPT_NON_STR_KEYS))
            if i%32==31:info(i+1,c)
    info(c)
if __name__=='__main__':run()
