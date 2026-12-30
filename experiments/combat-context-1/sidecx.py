"""Post-hoc case study on each first changed natural commitment. Never feed the main estimator."""
from nativecx import *
from fixedcx import locked
def preregister():
    cfg=locked()
    assert len(get('choices.json')['items'])==64
    plan=[]
    for index,r in enumerate(get('sample.json')['check']):
        name=r['id'];x=get('native/main/'+name+'.gz')
        z=x['runs']
        a,b=[z[m]['result']for m in ('same','V4')]
        step=0;idx=0
        while step<min(len(a['tape']),len(b['tape'])):
            aa,bb=[q['rows'][step]['s']for q in (a,b)]
            menu=[q[0]for q in aa['menu']]
            assert [q[0]for q in bb['menu']]==menu
            picks=[menu.index(menu[q['j']])for q in (aa,bb)]
            prefix=a['tape'][:step]
            assert prefix==b['tape'][:step]
            if picks[0]!=picks[1]:
                for j,h in zip(picks,(a,b)):
                    assert menu[j]==h['tape'][step:step+len(menu[j])]
                serial=(0xdf<<56)+(cfg['domain']<<44)+((64+index)<<28)
                plan.append(dict(r=r,id=name,idx=idx,at=step,turn=a['rows'][step]['t'],prefix=prefix,
                     menu=menu,ids=picks,start=serial,hash=digest(OUT/'native/main'/f'{name}.gz')))
                break
            seq=menu[picks[0]]
            assert seq and all(seq==t['tape'][step:step+len(seq)]for t in (a,b))
            step+=len(seq);idx+=1
        else:assert a['tape']==b['tape']
    info('extra DEV diagnostics',len(plan),save('post.json',dict(at=now(),plan=plan,columns=32,
         rule='All first native same vs V4 commitment changes. No eligibility in locked inference.',
         freeze=digest(OUT/'freeze.json'))))
def query_step(z):
    q=req(z['r']);q['prefix']+=z['prefix']
    return q
def threshold():
    # The third (fit-only) timing discontinuity is deterministic on the recorded columns.
    x=get('native/main/w0331Boss.gz')['runs'];rows=[]
    first=x['same']['result']['rows'][28]['s']['columns']
    for m in ['same','V4','fit']:
        s=x[m]['result']['rows'][28]['s']
        assert s['columns'][:72]==first and s['risk'][0][0]==0
        prior=(s['menu'][2][2]-s['menu'][0][2])*.001
        for stage,k in enumerate([24,48,64]):
            values=[]
            for line in s['columns']:
                if line[0]!=stage:continue
                hp={j:h+48*int(h>0)for j,h in zip(line[2::2],line[3::2],strict=True)}
                values.append(hp[2]-hp[0])
            if not values:continue
            assert len(values)==k
            mean=statistics.mean(values);se=statistics.stdev(values)/math.sqrt(k)
            score=mean-.13*min(12,max(0,prior))-.18*se-.28
            rows.append(dict(id='w0331Boss',action=28,m=m,stage=stage,n=k,gap=prior,du=mean,
                      se=se,score=score,keep=int(score>0),committed=s['j']))
            if stage==1:assert (score>0)==(m=='fit')
    assert len(rows)==7
    export('PHASE.csv',rows)
def judge(lane,total):
    locked()
    w=get('post.json')
    with conf(),closing(Client('judge1'))as host:
        for item in w['plan']:
            name=item['id']
            for i in range(0,w['columns'],4):
                if i//4%int(total)!=int(lane):continue
                path=f'explain/{name}-{i:02}.gz'
                if (OUT/path).is_file():continue
                start=item['start']+(i<<12)
                z=host.wide(query_step(item),cont_ss=item['ids'],serial_ss=start,step_d=item['idx'],roll_ss=False,n_ss=4)
                assert z['menu']==item['menu']and z['ids']==item['ids']and len(z['runs'])==4 and z['start']==start
                save(path,orjson.dumps(z));info(name,i)
def audit():
    locked();w=get('post.json');rows=[]
    all_serial={x['start']+(i<<12)for x in get('choices.json')['items']for i in range(16)}
    for item in w['plan']:
        name=item['id']
        assert digest(OUT/'native/main'/f'{name}.gz')==item['hash']
        cols=[]
        for i in range(0,w['columns'],4):
            z=get(f'explain/{name}-{i:02}.gz')
            assert z['menu']==item['menu'] and z['ids']==item['ids'] and not z['roll'] and z['start']==item['start']+(i<<12)
            assert len(z['runs'])==4
            cols.extend(z['runs'])
        j=int(sha(raw(['cold-post',name]))[:8],16)%len(cols)
        with conf(),closing(Client('judge1'))as host:
            z=host.wide(query_step(item),cont_ss=item['ids'][::-1],serial_ss=item['start']+(j<<12),
                step_d=item['idx'],n_ss=1,roll_ss=False,diff_ss=True,audit_salt=298713)
            assert z['menu']==item['menu']
            for k,slot in enumerate(item['ids']):
                orig=cols[j][k];cold=z['runs'][0][1-k]
                assert orig[:7]==cold[:7] and cold[8][0][0]==item['menu'][slot]
            p='explain/'+name+'-proof.gz'
            if not (OUT/p).exists():save(p,orjson.dumps(z))
        vals=[]
        for k,(a,b)in enumerate(cols):
            serial=item['start']+(k<<12)
            assert serial not in all_serial and max(a[4],b[4])<4096
            all_serial.add(serial)
            u=lambda s:s[0]+48*int(s[0]>0)
            change=u(b)-u(a);vals.append(change)
            rows.append(dict(id=name,step=item['at'],turn=item['turn'],decision=item['idx'],col=k,original=item['ids'][0],
                             alternative=item['ids'][1],hp=a[0],hp4=b[0],paid=a[1],paid4=b[1],pot=a[5],pot4=b[5],
                             du=change,cold=int(k==j)))
        info('post',name,len(vals),statistics.mean(vals),statistics.stdev(vals)/math.sqrt(len(vals)))
    export('POST.csv',rows)
    threshold()
if __name__=='__main__':
    op=sys.argv[1]
    if op=='plan':preregister()
    if op=='run':lanes(3,'lane')
    if op=='lane':judge(*sys.argv[2:])
    if op=='audit':audit()
