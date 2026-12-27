from walk8 import *
import risk7
def cases():
    for kind in ('GamblersBrew','GamblingChip'):
        for n in [0,1,3,5,7]:yield kind,n
    for n in range(9):yield 'TouchOfInsanity',n
    for n in range(6):yield 'GigantificationPotion',n
def run(tag,label):
    preflight();bind8()
    p=Probe('g3');ok=[];bad=[];tr=Counter()
    try:
        with worker8(tag)as u:
            for mode,n in cases():
                draw=mode=='GamblersBrew' and n==7
                chip=mode=='GamblingChip';touch=mode=='TouchOfInsanity'
                q=risk7.case(risk7.domain('diagnostic')[n+11],'MAWLER_NORMAL',['TwinStrike','PommelStrike']if not touch else ['Anger','Whirlwind'])
                q['control'].update(potions=[]if chip else (['SwiftPotion']if draw else [])+[mode],relics=['GamblingChip']+(['BagOfPreparation']if n==7 else [])if chip else [])
                tape=[];f=nf=s=None
                try:
                    f,=p(**q);g=Game8(f);s=g.init
                    for j in range(18):
                        menu=compare8(g,s,u,f);b=f['board']
                        picked=(b['choice']or{}).get('picked',[])
                        if s[27]==19:
                            a=81 if len(picked)>=n else min(menu)
                            if a==81:tr['commit'+str(len(picked))]+=1
                            if len(menu)==2 and a!=81:tr['last-class']+=1
                        elif s[27]==20:a=sorted(menu)[n%len(menu)]
                        elif s[29]:a=82
                        elif touch:
                            h=b['hand']
                            seen=any([0,1]in c['cost_modifiers']for c in h)
                            if b['turn']>=3 and seen:tr['reappeared']+=1
                            if seen and sum(c['kind']==math5.KINDS[g.tags[s[283]-1][0]]for c in h)>1:tr['coexist']+=1
                            a=next((k for k in menu if 1<=k<=64 and (k-1)//4==s[284]-1),0)
                        elif mode=='GigantificationPotion':
                            a=next((k for k in menu if 1<=k<=64 and g.data[(k-1)//4][3]),0)
                        else:a=0
                        i=menu[a];tape.append([a,i,sha(raw(f))])
                        nf,=p(actions=[i])
                        y,c,w,d=edge8(g,s,a,u,b['hp'],nf)
                        tape[-1].extend([str(w),str(d),c])
                        s,f=y,nf
                        if y is None:break
                        if b['turn']>=5:compare8(g,s,u,f);break
                    ok.append(dict(mode=mode,n=n,q=q,tape=tape))
                except Exception:
                    err=traceback.format_exc()
                    if len(bad)<3:print('failure',mode,n,len(tape),err[-230:])
                    bad.append(dict(q=q,tape=tape,f=f,nf=nf,s=list(map(str,s or [])),error=err[-1200:]))
                    if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(ok),len(bad),tr)
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad,events=dict(tr)))
if __name__=='__main__':run(*sys.argv[1:])
