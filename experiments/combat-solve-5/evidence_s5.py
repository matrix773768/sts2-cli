from batch_s5 import *
def diagnose(tag):
    # Predetermined: first affordable FightMe, otherwise wait, first live target.
    sub=[r for r in panel() if r['role']=='debug' and r['target']=='strength.intent']
    data=actual(sub);lab=Host();items=[]
    try:
        with service(tag)as u:
            for r in sub:
                x=data[r['entry']];lab.load(x,r)
                frame=check.history(lab(**x['request'])[0],x['request'])
                g=fresh(frame,tag);s=g.init;tape=[];cast=False
                note=dict(case=r['case'],enemy=g.enemy,steps=tape)
                for j in range(7):
                    hp=frame['board']['hp']
                    acts=check.compare(g,s,u,frame)
                    v=[a for a in acts if 1<=a<=64 and g.tags[(a-1)//4][0]==56]
                    a=min(v)if v and not cast else 0
                    nf,=lab(actions=[acts[a]])
                    step=dict(label=g.label(a),idx=acts[a],public=sha(raw(frame)),next=sha(raw(nf)),paid=nf['paid'],cost=u.step(g,s,a)[0])
                    tape.append(step)
                    if a:cast=True
                    try:y,c,w,d=check.audit_edge(g,s,a,u,hp,nf)
                    except Exception:
                        note['failure']=traceback.format_exc()[-500:];break
                    step['match']=[c,w,d]
                    if not y or (cast and not a):break
                    frame=nf;s=y
                note.update(cast=cast)
                print(note['case'],g.enemy,cast,[(d['label'],d['cost'],d['paid'])for d in tape],bool(note.get('failure')))
                items.append(note)
    finally:lab.close()
    save('witness-'+tag+'.gz',items)
def freeze0():
    q=read(Z/'quotes/b0-primary.gz')
    assert sum('quote'in x for x in q)==2997 and not any('failure'in x for x in q)
    assert libs()==read(D4s/'LOCK.json')['library']and driver()==read(D4s/'LOCK.json')['driver']
    files=[p for p in Z.rglob('*')if p.is_file() and 'monitor'not in p.parts and p.name!='lock-b0.json']
    launch=[k for k in panel()if k['role']!='transfer']
    reviewed=[read(Z/f"cold/b0/{k['case']}.gz")for k in launch]
    assert all(('failed'not in t)==(i<19)for i,t in enumerate(reviewed))
    lock=dict(at=now(),base=BASE,binary=BINARY,search=CONFIG,library=libs(),driver=driver(),sources={p.name:hashfile(p) for p in H.glob('*.py')},assets={p.relative_to(Z).as_posix():hashfile(p)for p in files},
        tier='L+',why='6 pilot full, low cost, 19/19 replay, paired dispatch. Repair shared attack strength and general second item binding. 39 distinct donors, 8 transfer held through B1 lock.')
    save('lock-b0.json',lock);save(D/'B0.json',lock)
if __name__=='__main__':
    diagnose(sys.argv[1])
    if sys.argv[1]=='b0':freeze0()
