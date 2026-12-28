"""Post-specified contrast prompted by the r gap. Never used to choose any main arm."""
from anchor2 import *
import traceback
DST='anchors'
NAME='v35p'
PROG=LOG/'combat-solve-8/run01/build/end8/service.exe'
def locked():
    keep(DST+'/spec.json',dict(lock=pin(OUT/'transfer.json'),baseline=pin(PROG),pilot=pin(OUT/'anchors/examples.gz'),
        observation=pin(DOC/'PHYSICAL-PAIRS.csv'),external=pin(executable(EXEC)),choice=pin(executable(NAME)),
        args=[56,256,180,107,212],program=[pin(HOME/(s+'.py'))for s in ['anchorbatch2','anchor2']],
        rows=len(roots()),conditions=K,tail=asdict(limb(58)),reference='frozen r vs v30 E58, D1 and E100. Same sealed execution salts. No replacement, descriptive after opening transfer. No time claims.',
        cross='For differing executed first segments, evaluate each suffix policy after the other initial segment. Cache identical public calls only in offline assessment.',
        failures='96 decisions max. Retain rejected conditions. Group within donor first. Keep both room types separate.'))
    print(pin(OUT/DST/'spec.json'),flush=True)
def view(h,r,s):
    v=quote2(h,r,limb(58),0,s)
    d=decode(v)
    return dict(path=list(d['word'].to_bytes(d['length'],'little')),options=[list(f[2].to_bytes(f[3],'little'))for f in v['F']],
                best=d['j'],stamp=d['state'],quote=d['quote'])
def runrow(r,u,executor,policy,previous):
    x=r['rank'];file=DST+'/'+x+'.gz'
    if (OUT/file).is_file():return
    assert not r['state'][124]
    g=SimpleNamespace(code=r['code']);init=tuple(r['state'])
    cache={'r':{},'E':{}}
    def query(s,arm):
        c=cache[arm]
        if s not in c:c[s]=actor(u,g,s)if arm=='r'else view(policy,r,s)
        return c[s]
    ix={a:query(init,a)for a in cache}
    if x in previous:
        old=get('oldmatch/'+str(previous[x])+'.gz')['results']
        assert old['r']['quotes'][0]['path']==ix['r']['path'] and old['S']['quotes'][0]['path']==ix['E']['path']
    different=ix['r']['path']!=ix['E']['path']
    log=[]
    def finish(lead,tail,salt):
        y=init;key=salt;paid=0;steps=[]
        for i in range(96):
            p=query(y,tail if i else lead)['path']
            out,y=apply(executor,g,y,p,i,key)
            before,bill,last,won,key,draw,turn=out
            paid+=bill;steps.append([before,p,bill,draw,turn])
            if won:break
        return dict(won=won,paid=paid,last=last,tape=steps)
    for i in range(K):
        guard()
        f='solo'if i==0 else'batch'
        data=get(f'transfer/{f}/{x}-{i}.gz')
        z=data['runs'];salt=data['salt']
        assert salt==number(SALT,r['key'],i)
        echo=folded(executor,g,init,salt,z['E58'])
        old=z['E58']['steps'][0];assert ix['E']['path']==list(old[3].to_bytes(old[4],'little'))
        row=dict(ix=i,echo=echo)
        try:
            row['rr']=finish('r','r',salt)
            if different:
                row['rE']=finish('r','E',salt)
                row['Er']=finish('E','r',salt)
            assert all(q['won']for q in (row['rr'],row.get('rE',row['rr']),row.get('Er',row['rr'])))
        except (AssertionError,ValueError,KeyError,IndexError,RuntimeError) as e:
            row['error']=traceback.format_exc()[-600:]
        log.append(row)
    totals=Counter(q['won']for q in (v.get('rr',{})for v in log)if 'won'in q)
    save(file,dict(head=ix,data=log,x=x,changed=different,calls={k:len(c)for k,c in cache.items()}))
    print(x,int(different),totals,sum('error'in q for q in log),flush=True)
def collect2(workers='6'):
    t=setup();locked()
    pool=iter(roots())
    prev={r['rank']:i for i,r in enumerate(group(),1)}
    def work(k):
        with t.worker8('end8')as u,service(EXEC)as exe,service(NAME)as hot:
            assert Path(u.p.args[0])==PROG
            for r in pool:runrow(r,u,exe,hot,prev)
    with ThreadPoolExecutor(int(workers))as tpool:list(tpool.map(work,range(int(workers))))
def report():
    locked();data=[];summary=[];echo=errors=0
    for r in roots():
        x=r['rank'];v=get(DST+'/'+x+'.gz');p=v['head']
        counts=defaultdict(list)
        for a in v['data']:
            i=a['ix'];folder='solo'if i==0 else'batch'
            z=get(f'transfer/{folder}/{x}-{i}.gz')['runs']
            echo+=a['echo']
            if 'error'in a:errors+=1;continue
            rr=a['rr']['paid'];own=z['E58']['paid']
            charges={'E58':rr-own,'E100':rr-z['E100']['paid'],'D1':rr-z['D1']['paid'],'Rotate':rr-z['Rotate']['paid'],
                'swap_E':a['rE']['paid']-own if v['changed']else 0,'swap_r':rr-a['Er']['paid']if v['changed']else 0}
            charges['tail_E']=charges['E58']-charges['swap_E'];charges['tail_r']=charges['E58']-charges['swap_r']
            for k,t in dict(charges,r=rr,own=own).items():counts[k].append(t)
        assert counts
        data.append(dict(room=r['room'],donor=r['donor'],rank=x,n=len(counts['r']),different=int(v['changed']),
            RinE=int(p['r']['path']in p['E']['options']),EinR=int(p['E']['path']in p['r']['options']),
            r_first=' '.join(map(str,p['r']['path'])),e_first=' '.join(map(str,p['E']['path'])),
            **{k:fmean(v)for k,v in counts.items()}))
    for room in ['Normal','Weak']:
        for lens in ['all','different','same']:
            a=[t for t in data if t['room']==room and (lens=='all'or t['different']==int(lens=='different'))]
            if not a:continue
            meta=dict(room=room,scope=lens,pairs=sum(t['n']for t in a),different=sum(t['different']for t in a),
                 r_in_E=sum(t['RinE']for t in a),E_in_r=sum(t['EinR']for t in a),r=fmean(q['r']for q in a),E58=fmean(q['own']for q in a))
            for k in charges:
                row=dict(meta,arm=k,**boot({t['donor']:t[k]for t in a}))
                summary.append(row)
                if lens=='all':print(room,k,*[round(row[y],4)for y in ('r','E58','gain','ci025','ci975','drop')])
    print('echo',echo,'skipped',errors)
    table('ANCHORS-PAIRS.csv',data);table('ANCHORS.csv',summary)
    save(DST+'/recap.json',dict(rows=len(data),echo=echo,errors=errors))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
