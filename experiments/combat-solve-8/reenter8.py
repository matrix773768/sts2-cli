from howl8 import *
def force(tag,label):
    bind8();preflight();p=Probe('g3');ok=[];bad=[]
    name='HowlFromBeyond'
    try:
        with worker8(tag)as u:
            for card in ['Cinder','TrueGrit']:
                n=0
                for sd in risk7.domain('diagnostic')[:600]:
                    x=risk7.case(sd,'MAWLER_NORMAL',[card]);x['control'].update(potions=[ATT],remove=list(range(9,-1,-1)))
                    f,=p(**x)
                    i=next(i for i,d in enumerate(f['detail'])if d.startswith('DrinkPotion'))
                    offer,=p(actions=[i])
                    opts=[c[0]for c in offer['board']['choice']['options']]
                    if name not in opts:continue
                    try:
                        rec=attempt(p,u,dict(name=name,pick=opts.index(name)),x,card)
                        if not rec:continue
                        ok.append(rec)
                        n+=rec['auto']
                        if n>=5:break
                    except Exception as ex:
                        cur=ex.__traceback__;bag={}
                        while cur:
                            if cur.tb_frame.f_code.co_name in ('attempt','act'):bag.update(cur.tb_frame.f_locals)
                            cur=cur.tb_next
                        bad.append(dict(request=x,error=traceback.format_exc()[-1300:],**{k:bag[k]for k in ('events','f','nf')if k in bag}))
                        if len(bad)<=2:print(bad[-1]['error'][-210:])
                        if u.p.poll()is not None:u.__init__(tag)
                        if len(bad)>6:break
    finally:p.close()
    print(len(ok),len(bad),Counter((t['source'],t['auto'])for t in ok))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad))
if __name__=='__main__':force(*sys.argv[1:])
