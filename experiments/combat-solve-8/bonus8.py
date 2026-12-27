from auto8 import *
def stream():
    for n in range(3):
        for c in ['Bash','Uppercut','Shockwave','Thunderclap']:
            yield c,n,[c+'+'*int(n==2)],['UnsettlingLamp'],[]if n==1 else ['WeakPotion']
        for c in ['BottledPotential','FruitJuice']:
            yield c,n,[],[],[c]
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];bad=[];events=Counter()
    try:
        with worker8(tag)as u:
            for c,n,cards,relics,pots in stream():
                for sd in risk7.domain('diagnostic')[n:n+190]:
                    q=risk7.case(sd,'CUBEX_CONSTRUCT_NORMAL' if n==1 else 'MAWLER_NORMAL',cards)
                    q['control'].update(relics=relics,potions=pots)
                    f,=p(**q)
                    if cards and action(f,c)is None:continue
                    if n==2 and not cards and action(f,'StrikeIronclad')is None:continue
                    s=nf=None;tape=[]
                    try:
                        g=Game8(dict(f,tail_armed=1));s=g.init;cast=False
                        for j in range(22):
                            v=compare8(g,s,u,f)
                            i=None
                            if not cards and n==2 and j==0:i=action(f,'StrikeIronclad')
                            if i is None:i=next((i for a,i in v.items()if f['detail'][i].startswith('DrinkPotion')),None)
                            if i is None and cards and not cast:
                                i=action(f,c)
                                if i is not None:cast=True
                            if i is None:i=v[0]
                            code=next(a for a in v if v[a]==i);tape.append([code,i,sha(raw(f))])
                            nf,=p(actions=[i]);y,bill,w,d=edge8(g,s,code,u,f['board']['hp'],nf)
                            tape[-1].extend([bill,str(w),str(d)])
                            if y is None:break
                            if y[307]<s[307]:events['captured']+=1
                            if code==84 and y[307]:events['kept']+=1
                            if y[124]>s[124]:events['max']+=1
                            if not cards and c=='BottledPotential' and code==82:
                                assert len(nf['board']['hand'])==5;events['shuffle']+=1
                            s,f=y,nf
                        ok.append(dict(q=q,case=c,n=n,tape=tape))
                    except Exception:
                        err=traceback.format_exc()[-1300:]
                        print('fail',c,n,j if s else -1,err.splitlines()[-1][:96])
                        bad.append(dict(q=q,case=c,n=n,tape=tape,f=f,nf=nf,error=err))
                    break
    finally:p.close()
    print(len(ok),len(bad),events)
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad,events=dict(events)))
if __name__=='__main__':run(*sys.argv[1:])
