"""Observe random strikes across the mercenary's lethal Surprise."""
from auto8 import *
def sample(p,sd,name):
    q=risk7.case(sd,'GREMLIN_MERC_NORMAL',[name]);q['control']['remove']=[9,8,7,6,5,4,3]
    f,=p(**q);tape=[];frames=[f];amount=None
    for _ in range(18):
        if 'board'not in f:break
        b=f['board'];hp=b['enemies'][0]['hp']
        card=action(f,name.rstrip("+"))
        if hp<=11 and card is not None:i=card
        elif hp>11 and action(f,'StrikeIronclad')is not None:i=action(f,'StrikeIronclad')
        else:i=f['detail'].index('EndTurn')
        nf,=p(actions=[i]);frames.append(nf);tape.append(i)
        if hp>0 and nf.get('board',{}).get('enemies')and len(nf['board']['enemies'])==3:
            amount=[hp,i==card,[e['max_hp']-e['hp']for e in nf['board']['enemies'][1:]]]
            if i!=card:return
        f=nf
        if amount and len(tape)>=16:break
    if amount:return dict(name=name,inp=q,tape=tape,amount=amount,frames=frames)
def run(tag,label):
    bind8();preflight();p=Probe('g3');ok=[];failed=[]
    try:
        with worker8(tag)as u:
            for name in ['SwordBoomerang','SwordBoomerang+','RipAndTear','RipAndTear+']:
                n=0
                for sd in risk7.domain('diagnostic')[:150]:
                    q=sample(p,sd,name)
                    if not q:continue
                    n+=1
                    try:
                        g=Game8(q['frames'][0]);s=g.init;events=[]
                        for j,(f,i,nf)in enumerate(zip(q['frames'][:-1],q['tape'],q['frames'][1:],strict=True)):
                            menu=compare8(g,s,u,f);a=next(a for a in menu if menu[a]==i)
                            s,bill,w,d=edge8(g,s,a,u,f['board']['hp'],nf);events.append([a,i,w,d])
                            if s:compare8(g,s,u,nf)
                        ok.append(dict(q,events=events))
                    except Exception:
                        failed.append(dict(q,j=j,error=traceback.format_exc()[-1500:]))
                        if u.p.poll()is not None:u.__init__(tag)
                    if n>=12:break
    finally:p.close()
    print(len(ok),len(failed),Counter((t['name'],t['amount'][0],sum(t['amount'][2]))for t in ok+failed))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
