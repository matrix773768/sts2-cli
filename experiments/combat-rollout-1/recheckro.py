"""Fresh processes replay commitments, perturb hidden order, then recompute paired sample returns."""
from trialsro import *
import lockro
def runs(tag,lane,total):
    lock=lockro.locked(tag);check()
    with ExitStack()as ctx:
        players={m:ctx.enter_context(closing(Client('broad' if m=='G8'else tag)))for m in lock['methods']}
        ok=Counter()
        for i,r in enumerate(roots('retest')):
            if i%int(total)!=int(lane):continue
            k=r['key']
            out=f'repeat/{k}.json'
            if (OUT/out).exists():continue
            a=get('path/retest/'+k+'.gz')
            logs={}
            for m,config in lock['methods'].items():
                h=players[m]
                with environment(**config,rev=1):
                    y=once(h,r,audit_salt=122221)
                x=a['runs'][m]
                assert eq(x['s'])==eq(y['s'])and x['a']==y['a'],(m,k)
                logs[m]=dict(slot=y['s']['j'],first=y['a'],evidence=sha(raw(eq(y['s']))))
            save(out,dict(r=r,logs=logs,source=digest(OUT/'path/retest'/(k+'.gz'))))
            ok.update(roots=1,decisions=len(logs))
            if ok['roots']%5==0:info(lane,ok)
def repeat_b7(lane,total):
    plan=get('judge/retest/book.json')
    with conf(),closing(Client('judge1'))as ref:
        for i,e in enumerate(plan['rows']):
            if i%int(total)!=int(lane):continue
            r=e['r'];key=r['key']
            out=f'back/{key}.gz'
            if (OUT/out).exists():continue
            original=get('judge/retest/'+key+'-0000.gz')
            n=len(original['runs'])
            k=int(sha(raw(['replay',key]))[:10],16)%n
            z=ref.wide(query(r),cont_ss=e['ids'][::-1],serial_ss=e['serial']+(k<<12),
                   step_d=r['idx'],roll_ss=False,n_ss=1,diff_ss=True,audit_salt=35701)
            assert z['menu']==e['menu']and z['ids']==e['ids'][::-1]
            assert [x[:7]for x in z['runs'][0]]==[x[:7]for x in original['runs'][k][::-1]],key
            save(out,orjson.dumps(dict(k=k,z=z)))
            info(key,k)
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='run':lanes(3,*args)
    else:dict(blind=runs,score=repeat_b7)[cmd](*args)
