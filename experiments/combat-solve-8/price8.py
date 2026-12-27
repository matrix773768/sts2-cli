"""Paired physical plays from a hand containing the same attack at different prices."""
from walk8 import *
import risk7
def run(tag,label):
    preflight();bind8();p=Probe('g3');ok=[];bad=[];events=Counter()
    try:
        with worker8(tag)as u:
            for name in ['PerfectedStrike','SetupStrikeCard','Uppercut','PommelStrike','Thunderclap','TwinStrike','IronWave','Bash']:
                add=['ExpectAFight+',name]+([name]if name!='Bash'else [])
                n=0
                for sd in risk7.domain('diagnostic')[:310]:
                    q=risk7.case(sd,'MAWLER_NORMAL',add);q['control']['potions']=['SwiftPotion','EnergyPotion']
                    f,=p(**q);h=Counter(c['kind']for c in f['board']['hand'])
                    if not(h['ExpectAFight'] and h[name]==1):continue
                    g=Game8(f);sel=g.sale
                    assert sel,(name,g.names)
                    a=1+4*g.slot(next(c for c in f['board']['hand']if c['kind']=='ExpectAFight'))
                    menu=compare8(g,g.init,u,f)
                    f1,=p(actions=[menu[a]])
                    v=compare8(g,edge8(g,g.init,a,u,f['board']['hp'],f1)[0],u,f1)
                    f2,=p(actions=[v[82]])
                    pair=[c for c in f2['board']['hand']if c['kind']==name]
                    if len(pair)!=2 or len(set(c['cost']for c in pair))!=2:continue
                    n+=1
                    for direction in [-1,1]:
                        f,=p(**q);s=g.init;tape=[];nf=None
                        try:
                            for j in range(14):
                                b=f['board'];menu=compare8(g,s,u,f)
                                if j<3:act=[a,82,82][j]
                                else:
                                    options={1+4*g.slot(c):c['cost']for c in b['hand']if c['kind']==name and 1+4*g.slot(c)in menu}
                                    if j==3:assert len(options)==2
                                    if options:
                                        act=min(options,key=lambda i:direction*options[i])
                                        events['plays'+str(options[act])]+=1
                                        if b['turn']>=3:events['recycled']+=1
                                    else:act=0
                                tape.append([act,menu[act],sha(raw(f))])
                                nf,=p(actions=[menu[act]]);s,c,w,d=edge8(g,s,act,u,b['hp'],nf)
                                tape[-1].extend([c,str(w),str(d)])
                                if s is None:break
                                f=nf
                                if f['board']['turn']>5:compare8(g,s,u,f);break
                            ok.append(dict(q=q,name=name,direction=direction,tape=tape))
                        except Exception:
                            bad.append(dict(q=q,name=name,direction=direction,tape=tape,f=f,nf=nf,error=traceback.format_exc()[-1200:]))
                            print(name,direction,bad[-1]['error'].splitlines()[-1][:120])
                    if n==2:break
                print('witnesses',name,n)
    finally:p.close()
    print(len(ok),len(bad),events)
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=bad,events=dict(events)))
if __name__=='__main__':run(*sys.argv[1:])
