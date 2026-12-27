"""Challenge all the free-Combat choices and both pick orders of redraw."""
from auto8 import *
def trial(p,u,q,kind,order):
    f,=p(**q);g=Game8(f);s=g.init;tape=[];nf=None
    touched=0
    for step in range(21):
        b=f['board'];m=compare8(g,s,u,f)
        if step==0 and kind=='Stomp'and order:
            j=action(f,'StrikeIronclad')
            if j is None:return
            a=next(k for k in m if m[k]==j)
        elif step==0 and kind=='brew':
            j=action(f,'ExpectAFight')
            if j is None:return
            a=next(k for k in m if m[k]==j)
        elif any('DrinkPotion'in f['detail'][j]for j in m.values()):
            a=next(k for k,j in m.items()if 'DrinkPotion'in f['detail'][j])
        elif s[27]==19:
            if s[285]>=order:a=81
            else:a=next(k for k in m if k!=81)
        elif s[27]==20:
            picks=[k for k in m if g.names[k-65].rstrip('+')==kind]
            if not picks:return
            a=picks[0]
        else:
            free=[k for k in m if 1<=k<=64 and (k-1)//4==getattr(g,'free_at',None)]
            if free:a=free[0];touched+=1
            else:a=0
        j=m[a];nf,=p(actions=[j])
        tape.append([a,j,sha(raw(nf))])
        y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
        tape[-1].extend([c,str(w),str(d)])
        if y is None:break
        s,f=y,nf
    return dict(q=q,kind=kind,order=order,tape=tape,touched=touched)
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];bad=[]
    try:
        with worker8(tag)as u:
            for kind in ('Stomp','StrikeIronclad','DefendIronclad','Inflame','TwinStrike','brew'):
                for order in (range(5)if kind=='brew'else range(2)):
                    n=0
                    for sd in risk7.domain('diagnostic')[:30]:
                        adds=['ExpectAFight','Uppercut']if kind=='brew'else ['Stomp']+([kind]if kind not in ('Stomp','StrikeIronclad','DefendIronclad')else [])
                        q=risk7.case(sd,'MAWLER_NORMAL',adds)
                        q['control'].update(remove=[9,8,7,6,4,3,2],potions=['GamblersBrew'if kind=='brew'else 'TouchOfInsanity'],relics=['ReptileTrinket'])
                        try:
                            res=trial(p,u,q,kind,order)
                            if not res:continue
                            ok.append(res)
                        except Exception as exc:
                            z=exc.__traceback__.tb_next.tb_frame.f_locals
                            bad.append(dict(kind=kind,order=order,q=q,error=traceback.format_exc()[-1600:],**{k:z[k]for k in ('tape','f','nf','a')if k in z}))
                            if u.p.poll()is not None:u.__init__(tag)
                        n+=1
                        if n>=4:break
    finally:p.close()
    print(len(ok),len(bad),Counter(t['kind']for t in ok),Counter((t['kind'],t['touched'])for t in ok))
    for t in bad[:2]:print(t['kind'],t['order'],t.get('a'),t['error'][-140:])
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad))
if __name__=='__main__':run(*sys.argv[1:])
