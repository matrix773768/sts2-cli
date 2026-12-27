"""Transformation and repeated-hit controls, distinct from the replay corpus."""
from auto8 import *
def run_case(p,u,x,kind):
    f,=p(**x);g=Game8(f);s=g.init;tape=[];hits=[]
    for _ in range(30):
        menu=compare8(g,s,u,f)
        b=f['board']
        def pick(i):
            t=f['detail'][i]
            if t.startswith('DrinkPotion'):return 500
            if not t.startswith('PlayCard'):return 0 if t=='EndTurn'else -1
            c=b['hand'][int(re.search(r'\d+',t).group())]
            if kind=='rock':
                if c['kind']=='PrimalForce':
                    return 200 if any(int(v['tags'][9:-1])&1 for v in b['hand'])and sum(v['kind']=='PerfectedStrike'for v in b['hand'])<3 else -1
                if c['kind']=='PerfectedStrike'and any(a[2]=='PrimalForce' for a in tape):return 180
                return -1
            j=re.search(r'Some\((\d+)\)',t)
            if j:return (180 if c['kind']!='StrikeIronclad'else 120)-b['enemies'][int(j[1])]['hp']
            return -1
        i=max(menu.values(),key=pick);a=next(t for t in menu if menu[t]==i)
        t=f['detail'][i];nm=b['hand'][int(re.search(r'\d+',t).group())]['kind']if t.startswith('PlayCard')else t.split()[0]
        nf,=p(actions=[i])
        y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
        tape.append([a,i,nm,s[354],c,str(w),str(d),sha(raw(nf))])
        if nf.get('board')and nm not in ('PrimalForce','EndTurn','DrinkPotion'):
            h=[e['hp']for e in b['enemies']];n=[e['hp']for e in nf['board']['enemies']]
            hits.append((nm,s[354],h,n,dict(nf['board']['powers'])))
        if y is None:break
        s,f=y,nf
    return dict(x=x,tape=tape,hits=hits,kind=kind)
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];failed=[]
    try:
        with worker8(tag)as u:
            for name in ('PrimalForce','PrimalForce+','SetupStrikeCard','TwinStrike','PommelStrike','AshenStrike'):
                rock=name.startswith('PrimalForce')
                for j,sd in enumerate(risk7.domain('diagnostic')[:10]):
                    q=risk7.case(sd,'MAWLER_NORMAL'if rock else 'SLIMES_NORMAL',[name]*2+(['PerfectedStrike']*2+['PerfectedStrike+']if rock else [name+'+']*2))
                    if rock:q['control']['remove']=[9,8,7]
                    else:q['control'].update(potions=['SoldiersStew'],relics=['Shuriken'if j%2 else 'Kunai'])
                    try:ok.append(run_case(p,u,q,'rock' if rock else 'stew'))
                    except Exception as exc:
                        d=exc.__traceback__.tb_next.tb_frame.f_locals
                        failed.append(dict(x=q,error=traceback.format_exc()[-1450:],**{k:d[k]for k in ('f','nf','tape','hits')if k in d}))
                        if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(failed),Counter((a[2],bool(a[3]))for z in ok for a in z['tape']if a[2]not in ('EndTurn','DrinkPotion')))
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
