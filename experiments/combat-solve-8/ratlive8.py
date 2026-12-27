"""Stress replacement at capacity with forced legal native interventions."""
from scope8 import *
import risk7
def exercise(tag,label,number):
    preflight();bind8()
    p=Probe('g3');logs=[];bad=[];tr=Counter()
    try:
        with worker8(tag)as u:
            for j,sd in enumerate(risk7.domain('diagnostic')[:int(number)]):
                q=risk7.case(sd,'TWO_TAILED_RATS_NORMAL', ['SwordBoomerang','TwinStrike','PommelStrike','Anger','StrikeIronclad+'])
                q['control'].update(potions=['FirePotion','VulnerablePotion'],relics=['Anchor','HornCleat','CaptainsWheel','SelfFormingClay'])
                tape=[];f=nf=s=None
                try:
                    f,=p(**q);g=Game8(f);s=g.init
                    for turn in range(48):
                        rows=compare8(g,s,u,f)
                        active=swarm8.active(s);tr['live'+str(len(active))]+=1
                        tr['seen'+str(s[244])]+=1
                        def priority(a):
                            if s[244]<5:return 10 if a==0 else 0
                            if a==118 or a==119:return 85+(a==119)
                            if a>=102:return 80
                            if a in [0,83,91]:return int(a==0)
                            return 50 if a<=64 and g.data[(a-1)//4][3]else 1
                        a=max(sorted(rows),key=priority)
                        i=rows[a]
                        tape.append([a,i,sha(raw(f))])
                        nf,=p(actions=[i])
                        y,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
                        if a>=102:tr['target5.'+('second'if a==119 else 'first'if a==118 else 'card')]+=1
                        tape[-1].extend([str(w),str(d),c])
                        s,f=y,nf
                        if y is None:break
                    logs.append(dict(q=q,tape=tape,terminal=s is None))
                except Exception:
                    err=traceback.format_exc()
                    if len(bad)<4:print('failure',j,len(tape),err[-340:])
                    bad.append(dict(q=q,tape=tape,f=f,nf=nf,s=list(map(str,s or [])),error=err[-800:]))
                    if u.p.poll()is not None:u.__init__(tag)
    finally:p.close()
    print(len(logs),len(bad),tr)
    save('fixture/'+label+'.gz',dict(tag=tag,ok=logs,failed=bad,events=dict(tr)))
if __name__=='__main__':exercise(*sys.argv[1:])
