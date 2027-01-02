"""Reconstruct an individual first-stage change directly from the sealed public menu."""
from play13 import *
from features13 import NAMES
from native2 import PR,Pipe
from effects13 import PAIRS
@torch.inference_mode()
def example(i,pr):
    _,r,t=check_source()[0][i];x=archived(i,r,t)
    live=read(path('actual',i))['arms'];common=read(path('common',i))['arms']
    job,msg=x['old'][0]
    seen=[];changes=[]
    for a,j in enumerate(job['indices']):
        for k,col in enumerate(msg['columns']):
            row=col[a]
            if row.get('error') or row.get('hp')is not None:continue
            b=row['bound'];card,zone,(status,_,_,_)=dl.single(b)
            p=len(seen);seen.append(dl.key(b))
            v={}
            for arm in ('H16','H0'):
                tag,index=live[arm]['decision']['steps'][0]['source'][p]
                v[arm]=live[arm]['prices'][0][2][index]
                assert tag=='new' and v[arm]==common[arm]['prices'][0][2][p] and live[arm]['prices'][0][1][index]==seen[-1]
                actual=live[arm]['decision']['steps'][0]['evidence'][a][k]['score']
                assert abs(actual-v[arm])<=1e-8
            if status=='ok':
                changes.append((j in [live[n]['pick']for n in ARMS],abs(v['H16']-v['H0']),p,j,k,b,v))
    if not changes:return None
    _,_,p,j,k,b,v=max(changes)
    cards,z,law=dl.single(b);q=Frame([b],True)
    tensors=q.args([0],16,domain=13007);h=ar.a.engines['H16'].m
    info=h(tensors,inspect=True)
    assert abs(b['hp']-info['y'].item()-v['H16'])<.0003 and abs(b['hp']-info['y0'].item()-v['H0'])<.0003
    def pretty(a):
        c=cards[a-1];return c['kind']+('+'*c['level'])
    hands=[[pretty(i)for i in row if i] for row in tensors['hands'][0].tolist()]
    windows=[(j,n,row.tolist())for j,rows in enumerate(tensors['w'][0])for n,row in zip(NAMES,rows)if row[0]]
    records=read(path('ticket',i))['rows']
    assignment=stage('choices')['rows'][i]
    world=ar.src.entry(r);evidence={}
    for a in ARMS:
        u=live[a];s=u['decision']
        bundle=[row for row in records if row['side']==assignment['arms'][a]]
        assert len(bundle)==16
        row=bundle[0]
        trial=pr(seed=world['seed'],prefix=world['prefix'],tape=row['tape'],fork=[t['step'],row['key']],depth=0,trace=True)
        tr=trial['trail'][t['step']:t['step']+len(u['commit'])]
        assert [x['a']for x in tr]==u['commit'] and trial['end']==row['hp']
        evidence[a]=dict(word=u['commit'],moves=[x['m'][x['a']]for x in tr],index=u['pick'],initial=s['initial'],
            focus=s.get('focus'),values=s['values'],first=s['steps'][0]['values'],prior=s.get('prior'),reason=s.get('reason'),
            tickets=[[t['key'],t['hp']]for t in bundle],mean=sum(t['hp']for t in bundle)/16)
    return dict(i=i,ref=t,enc=world['enc'],public=b,hash=seen[p],menu=j,column=k,p=p,attribution=v,
        hands=hands,ids=tensors['hands'][0].tolist(),Z=info['z'][0].tolist(),windows=windows,
        query=[t[0].tolist()for t in info['q']],read=info['r'][0].tolist(),weights=info['weights'][0].tolist(),
        L0=info['y0'].item(),L16=info['y'].item(),decisions=evidence)
def examples():
    src,a=boot();load_net(['H0','H16']);torch.set_num_threads(1)
    data=read(W/'outcome/fixed.gz')
    choices={};refs=Counter()
    with closing(Pipe(PR))as pr:
        for u,v in PAIRS:
            for sign in [1,-1]:
                def gap(r):return sign*(sum(r['hp'][u])-sum(r['hp'][v]))
                for r in sorted(data['rows'],key=gap,reverse=True):
                    if gap(r)<=0:break
                    d=example(r['i'],pr)
                    if d:
                        choices[r['i']]=d;refs[u+'-'+v+'/'+str(sign)]=r['i']
                        break
        if not choices:
            def distance(r):
                f=read(path('common',r['i']))['arms']
                return max([abs(x-y)for x,y in zip(f['H0']['c'],f['H16']['c'])if x!=None and y!=None]or [0])
            for r in sorted(data['rows'],key=distance,reverse=True):
                d=example(r['i'],pr)
                if d:choices[r['i']]=d;break
    assert choices
    save(W/'checked/examples.gz',dict(items=choices,refs=refs))
    print(refs)
    for i,v in choices.items():
        print(i,v['enc'],v['menu'],v['hands'][0],v['attribution'],[(n,t['index'],t['mean'])for n,t in v['decisions'].items()])

@torch.inference_mode()
def contrast():
    # Post hoc diagnostic only: pair the simulation uniforms when the two public
    # leaves differ in discard order only AND neither needs a reshuffle.
    from features13 import ZONES
    src,a=boot();load_net(['H16']);m=a.engines['H16'].m
    rows=[]
    for i,r,t in check_source()[0]:
        s=read(path('actual',i))['arms']
        j,k=[s[n]['pick']for n in ('H0','H16')]
        if j==k:continue
        x=archived(i,r,t);job,msg=x['old'][0]
        bs=[col[j]['bound'] for col in msg['columns']]+[col[k]['bound']for col in msg['columns']]
        h=len(bs)//2;why=[]
        for u,v in zip(bs[:h],bs[h:]):
            fields=[z for z in u if u[z]!=v[z]]
            same=Counter(map(raw,u['discard']))==Counter(map(raw,v['discard']))
            c,z,(ok,f,p,n)=dl.single(u)
            why.append([fields,same,ok,bool(set(z[4])&set(f+p)),n,len(p)])
        assert all(f==['discard'] and same and ok=='ok'and not uses for f,same,ok,uses,_,_ in why)
        q=Frame(bs,True)
        def estimate(domain):
            args=q.args(list(range(2*h)),16,domain=domain)
            z,y=m(args)
            vals=torch.tensor([b['hp']for b in bs]).float()-y
            return [(y[:h]-y[h:]).double().mean().item(),(z[:h]-z[h:]).double().mean().item(),
                    float(vals[:h].mean()),float(vals[h:].mean())]
        raw_bank=estimate(13007)
        diagnostic=[estimate(131000+u)for u in range(128)]
        keys=list(q.keys);q.keys[h:]=keys[:h]
        paired=[estimate(131000+u)for u in range(128)]
        assert max(abs(v[0])for v in paired)<.0003
        first=read(path('ticket',i))['rows'];sides=stage('choices')['rows'][i]['arms']
        paired_hp=[[next(z['hp']for z in first if z['side']==sides[n]and z['key']==key)
                     for n in ARMS] for key in stage('choices')['rows'][i]['keys']]
        row=dict(i=i,root=t['root'],arms=[j,k],fields=why,original=raw_bank,uniform=paired,
            independent=diagnostic,hp=paired_hp,domain=[131000,131127],keys=keys,
            branches=[t['words'][u]for u in (j,k)])
        rows.append(row)
        print(i,why[0],raw_bank,'iid mean sd positive',np.mean(diagnostic,0)[0],np.std(diagnostic,0)[0],
              sum(x[0]>0 for x in diagnostic),'paired peak',max(abs(x[0])for x in paired),'HP',np.mean(paired_hp,0))
    save(W/'checked/order.gz',rows)

def swing():
    # Every nonzero settlement change in H16-H0. Read the first different
    # physical decision and its actual follow-up turns, without retuning.
    from cold13 import source
    panel=read(W/'outcome/whole.gz');first=read(W/'checked/reach.gz')['first']
    out=[]
    with closing(Pipe(PR))as probe:
        for item in panel['rows']:
            i=item['i']
            if item['hp']['H0']==item['hp']['H16']:continue
            g=source('whole',i)
            d,=[x for x in first if x['pair']=='H16-H0' and x['i']==i]
            step=d['step'];arms={}
            for n in ARMS:
                w=g[n]['result']['world'];b=g[n]['b']
                replay=probe(seed=b['seed'],prefix=b['prefix'],tape=w['tape'],depth=0,trace=True)
                assert replay['end']==item['hp'][n][0]
                log=[]
                for y in replay['trail'][step:]:
                    h=y['b'];a=y['m'][y['a']]
                    kind=None
                    if a.startswith('PlayCard'):
                        j=int(a.split('hand_idx: ')[1].split(',')[0]);kind=h['hand'][j]['kind']
                    log.append([y['i'],h['turn'],h['hp'],kind,a])
                t=next((l for l in w['search_log']if l['step']==step),None)
                arms[n]=dict(choices=log,root=replay['trail'][step]['b'],f=t['f6'] if t else None,
                    curve=[[i,y['turn'],y['hp'],[e['hp']for e in y['enemies']]]for i,y in w['settled'][0]['cs']],
                    score=replay['end'],tape=w['tape'])
                print(i,n,log[:4],arms[n]['curve'])
            assert arms['H0']['root']==arms['H16']['root']
            out.append(dict(i=i,source=d,arms=arms))
    save(W/'checked/swing.gz',out)
