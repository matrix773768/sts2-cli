"""One-slot physical arrow tapes. Supplying '-' makes a raw observation only."""
from auto8 import *
def run(tag,label):
    preflight();bind8()
    p=Probe('g3');ok=[];failed=[]
    try:
        for name in ['BlossomShot','HobblingShot','HeavyShot','RainShot','Omnislice']:
            for e in ['MAWLER_NORMAL','SLIMES_NORMAL','CUBEX_CONSTRUCT_NORMAL','CORPSE_SLUGS_NORMAL']:
                for lv in ('','+'):
                    sd=risk7.domain('diagnostic')[0]
                    q=risk7.case(sd,e,[name+lv,name+lv,'TwinStrike+','Anger','DefendIronclad'])
                    q['control'].update(remove=[9,8,7,6,5,4,3,2,1,0],potions=['EnergyPotion','EnergyPotion'])
                    f,=p(**q);frames=[f];tape=[];calls=[]
                    for step in range(20):
                        b=f['board'];menu=f['detail']
                        i=next((j for j,v in enumerate(menu)if v.startswith('DrinkPotion')),None)
                        if i is None:
                            order=[name,'DefendIronclad','TwinStrike','Anger']if b['turn']in (1,3)else ['TwinStrike','Anger',name,'DefendIronclad']
                            i=next((action(f,n)for n in order if action(f,n)is not None),menu.index('EndTurn'))
                        d=menu[i];c=b['hand'][int(re.search(r'\d+',d).group())]['kind']if d.startswith('PlayCard')else d.split()[0]
                        nf,=p(actions=[i]);calls.append(c);tape.append(i);frames.append(nf)
                        if 'board'not in nf:break
                        f=nf
                    rec=dict(name=name+lv,enc=e,q=q,tape=tape,calls=calls)
                    if tag=='-':
                        if not lv and e in ('MAWLER_NORMAL','CUBEX_CONSTRUCT_NORMAL')and name in ('BlossomShot','HobblingShot'):
                            for j,c in enumerate(calls[:10]):
                                b=frames[j+1].get('board')
                                if not b:break
                                v=b['enemies'][0]
                                print(e,c,b['energy'],b['block'],b['powers'],v['hp'],v['powers'])
                        ok.append(dict(rec,frames=frames));continue
                    with worker8(tag)as u:
                        g=Game8(frames[0]);s=g.init;vis=[]
                        try:
                            for i,(f,nf,j)in enumerate(zip(frames[:-1],frames[1:],tape,strict=True)):
                                m=compare8(g,s,u,f)
                                # Physically identical duplicates share the first legal representative.
                                if j in m.values():a=next(t for t in m if m[t]==j)
                                else:raise AssertionError((j,m))
                                v,c,w,d=edge8(g,s,a,u,f['board']['hp'],nf)
                                vis.append([a,sha(raw(nf)),c,str(w),str(d),list(s[371:374])])
                                s=v
                            ok.append(dict(rec,verified=vis))
                        except Exception as exc:
                            failed.append(dict(rec,i=i,f=f,nf=nf,error=traceback.format_exc()[-1100:],verified=vis))
    finally:p.close()
    print(len(ok),len(failed),[(x['name'],x['enc'],x['i'])for x in failed[:4]])
    save('fixture/'+label+'.gz',dict(tag=tag,ok=ok,failed=failed))
if __name__=='__main__':run(*sys.argv[1:])
