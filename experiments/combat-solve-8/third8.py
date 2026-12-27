"""Last card, pre-hit counters and post-hit grants with physically redrawn attacks."""
from auto8 import *
def one(p,u,x,name,relic):
    f,=p(**x);g=Game8(f);s=g.init;tape=[];attacks=0;acts=[]
    for n in range(30):
        choices=compare8(g,s,u,f)
        b=f['board'];want=name
        if 'Top'not in relic and attacks+1 != (10 if relic=='PenNib'else 3):want='StrikeIronclad'
        ix=action(f,want)
        if ix is None or ('Top'in relic and b['turn']==1 and name!='Cinder'):ix=f['detail'].index('EndTurn')
        a=next(a for a,i in choices.items()if i==ix)
        if a:attacks+=1
        before=[s[181],s[182],s[187],s[20],s[35]]
        nf,=p(actions=[ix]);y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
        tape.append([sha(raw(f)),a,ix,b['turn'],c,w,d,sha(raw(nf))])
        if a and want==name:
            acts.append([attacks,before,len(b['hand']),[e['hp']for e in b['enemies']],[(e['hp'])for e in nf.get('board',{}).get('enemies',[])],len(nf.get('board',{}).get('hand',[]))])
        f,s=nf,y
        if not s:break
        if acts:
            compare8(g,s,u,f)
            if 'Top'in relic or len(tape)>=22 or len(acts)>1:break
            if attacks>=11:break
    return dict(relic=relic,name=name,request=x,acts=acts,tape=tape)
def run(tag,label):
    bind8();preflight();p=Probe('g3');ok=[];bad=[]
    try:
        with worker8(tag)as u:
            for relic in ('PenNib','Shuriken','Kunai','UnceasingTop'):
                for name in ('SwordBoomerang','RipAndTear')+ (('Cinder','Pillage')if relic=='UnceasingTop' else ()):
                    for sd in risk7.domain('diagnostic')[:5]:
                        x=risk7.case(sd,'MAWLER_NORMAL',[name])
                        x['control'].update(relics=[relic],remove=list(range(9,-1 if relic=='UnceasingTop'else 2,-1)))
                        try:ok.append(one(p,u,x,name,relic))
                        except Exception as ex:
                            ctx=ex.__traceback__.tb_next.tb_frame.f_locals
                            bad.append(dict(relic=relic,name=name,request=x,trace=traceback.format_exc()[-1450:],**{k:ctx[k]for k in ('tape','acts','f','nf')if k in ctx}))
                            if len(bad)<4:print(relic,name,len(ctx.get('tape',[])),bad[-1]['trace'][-165:])
                            if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(bad),Counter((t['relic'],t['name'],bool(t['acts']))for t in ok))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad))
if __name__=='__main__':run(*sys.argv[1:])
