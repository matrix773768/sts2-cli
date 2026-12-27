from auto8 import *
def stream():
    for n in range(6):yield 'LizardTail',n,[],['LizardTail'],[]
    for c in ['ThrummingHatchet','TheBombCard']:
        for k in [0,1]:
            yield c,k,[c+'+'*k],[],[]
            yield c,k+2,[c+'+'*k,'PommelStrike'],[],['SwiftPotion']
    yield 'TheBombCard',4,['TheBombCard','TheBombCard'],[],['EnergyPotion']
    for c in ['BeetleJuice','ShacklingPotion']:
        yield c,0,[],[],[c]
        yield c,1,[],[],[c]
        yield c,2,[],[],['WeakPotion',c]
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];bad=[];events=Counter()
    try:
        with worker8(tag)as u:
            for c,n,cards,relics,pots in stream():
                for sd in risk7.domain('diagnostic')[n:n+190]:
                    q=risk7.case(sd,'CUBEX_CONSTRUCT_NORMAL' if pots and n==1 else 'MAWLER_NORMAL',cards)
                    q['control'].update(relics=relics,potions=pots)
                    f,=p(**q)
                    if cards and action(f,c)is None:continue
                    if c=='TheBombCard' and n==4 and sum(t['kind']==c for t in f['board']['hand'])<2:continue
                    s=nf=None;tape=[]
                    try:
                        g=Game8(dict(f,tail_armed=1));s=g.init;cast=False
                        for j in range(22):
                            v=compare8(g,s,u,f)
                            i=None
                            if c=='TheBombCard'and n==4:
                                if j>0:i=action(f,c)
                            elif cards and not cast:i=action(f,c);cast=True
                            if i is None:i=next((i for a,i in v.items()if f['detail'][i].startswith('DrinkPotion')),v[0])
                            code=next(a for a in v if v[a]==i);tape.append([code,i,sha(raw(f))])
                            nf,=p(actions=[i]);y,bill,w,d=edge8(g,s,code,u,f['board']['hp'],nf)
                            tape[-1].extend([bill,str(w),str(d)])
                            if y is None:break
                            if s[296]>y[296]:events['revived']+=1
                            if s[297]and not y[297]:
                                h=nf['board']['hand'];assert any(card['kind']==c for card in h)
                                events['returned']+=1
                            if s[306]and code==0:events['detonated']+=s[306]
                            if y[304]:events['shackled']+=1
                            if y[300]:events['shrunken']+=1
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
