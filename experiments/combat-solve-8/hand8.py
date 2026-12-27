"""Check put-backs with forced singletons and ordered draws, star stock, Doom guards."""
from auto8 import *
def rows():
    for e in ('MAWLER_NORMAL','SLIMES_NORMAL','CUBEX_CONSTRUCT_NORMAL'):
        for lv in ['','+']:
            for name,before,after in [
                ('PhotonCut',[],['StrikeIronclad','StrikeIronclad','PommelStrike','DefendIronclad','Bash']),
                ('PhotonCut',['BattleTrance'],['DefendIronclad','DefendIronclad']),
                ('PhotonCut',['DefendIronclad'],['DefendIronclad']),
                ('PhotonCut',[],[]),
                ('PhotonCut',['BattleTrance'],[]),
                ('DeathsDoor',[],['Anger','DefendIronclad','Bash']),
                ('DeathsDoor',['BlightStrike'],['Anger']),
                ('SolarStrike',[],['SolarStrike','Anger','DefendIronclad'])]:
                yield e,name,lv,before,after
def run(tag,label):
    preflight();bind8()
    p=Probe('g3');ok=[];failed=[]
    try:
        with worker8(tag)as u:
            for enc,name,lv,before,after in rows():
                q=risk7.case(risk7.domain('diagnostic')[0],enc,before+[name+lv]+after)
                q['control'].update(remove=list(range(9,-1,-1)),potions=['EnergyPotion'])
                f,=p(**q);tape=[];calls=[];observed=[];verified=[]
                nf=None;step=-1
                def rec():return dict(q=q,tape=tape,calls=calls,name=name+lv,enc=enc,verified=verified,observed=observed)
                try:
                    g=Game8(f);s=g.init
                    for step in range(24):
                        b=f['board'];menu=f['detail']
                        m=compare8(g,s,u,f);observed.append([b['turn'],len(b['hand']),b['block'],b['stars'],s[27],s[376]])
                        if b['choice']:a=sorted(m)[-1];c='pick'
                        else:
                            j=next((j for j,v in enumerate(menu)if v.startswith('DrinkPotion')),None)
                            if j is None:
                                order=before+[name]+after
                                j=next((action(f,n)for n in order if action(f,n)is not None),menu.index('EndTurn'))
                            d=menu[j];c=b['hand'][int(re.search(r'\d+',d).group())]['kind']if d.startswith('PlayCard')else d.split()[0]
                            a=next(t for t in m if m[t]==j)
                        nf,=p(actions=[m[a]]);calls.append(c);tape.append(m[a])
                        v,loss,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
                        verified.append([a,sha(raw(nf)),loss,str(w),str(d)])
                        if 'board'not in nf:break
                        f=nf;s=v
                    ok.append(rec())
                except Exception:
                    if u.p.poll()is not None:u.__init__(tag)
                    failed.append(dict(rec(),i=step,f=f,nf=nf,error=traceback.format_exc()[-1400:]))
    finally:p.close()
    print(len(ok),len(failed),[(x['name'],x['enc'],x['i'])for x in failed[:8]])
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
