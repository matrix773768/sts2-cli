"""Keep internal hypothetical C separate from new independently realised C."""
from play121 import *
from observe121 import Probe
from reader121 import lookup
from fixed11 import same
from net121 import encode
CASE='w1002Elite_0'
@torch.inference_mode()
def board(m,b,deck):
    obs=net.run(m,[b],net.static(deck))
    return {k:obs[k][0].numpy()for k in ('query','new','bound','mu','z')}
def history(model,root):
    rec=read(W/f'decisions/{root}.gz')
    x=read(old.W/f'fixed/{root}.gz');job,msg=x['old'][0]
    stage=rec['arms']['M']['trace']['f6']['result7']
    a=rec['arms']['Plan']['pick'];b=rec['arms']['M']['pick']
    baseline=same(x,net.Quotes(model))
    assert baseline['pick']==stage['pick']
    chosen={}
    for idx in sorted({a,b}):
        leaves=[]
        for j,col in enumerate(msg['columns']):
            if col[idx]['hp']is not None:continue
            c=col[idx]['bound'];v=board(model,c,msg['deck'])
            quote=stage['steps'][0]['evidence'][idx][j]['score']
            assert abs(v['mu'][0]*80-quote)<.0002
            leaves.append(dict(j=j,q=v,c=sig(c),powers=c['powers'],hp=c['hp'],value=quote))
        chosen[idx]=leaves
    first=chosen[b][0]
    key=first['c']
    class Perturb(net.Quotes):
        def prices(self,bs,deck,depth):
            ans=super().prices(bs,deck,depth)
            for i,c in enumerate(bs):
                if sig(c)==key and depth==1:
                    t=torch.zeros(1,len(PUBLIC),3);t[0,13,0]=.25
                    r=net.run(self.m,[c],net.static(deck),change=t)
                    ans[i]=r['mu'][0,0].item()*80
            return ans
    shifted=same(x,Perturb(model))
    assert shifted['c'][b]!=baseline['c'][b]
    return dict(id=x['r']['id'],words=x['t']['words'],a=a,b=b,leaves=chosen,base=baseline,changed=shifted)
def trainlink():
    q=PUBLIC[13]
    assert q['subject']=='Strength'and q['window']==1
    line=read(BASE/'models/M120/train.gz')['steps']
    src=BASE/'tensors/train/time'
    keys=read(src/'keys.gz');ask=read(src/'queries.gz');truth=np.load(src/'y.npy',mmap_mode='r')
    exp=[];found=[]
    for it in line:
        for i in it['req']['time']:
            if keys[i][1]!='C':continue
            for j,a in enumerate(ask[i]):
                if encode(q,'C')==encode(a,'C'):
                    exp.append([it['step'],i,j,keys[i],truth[i,j].tolist()])
                    if truth[i,j,0]:found.append(exp[-1])
    assert found
    return dict(task=q,n=len(exp),positive=len(found),first=found[0])
@torch.inference_mode()
def samples(pr,r,models):
    k=r['id'];hp=[];notes=[];deck=rt.a.entry(read(old.H/'index.json')[k])['public']['deck']
    for y in read(W/f"tickets/accept/{r['root']}.gz")['rows']:
        seq=y['tape'];s=len(r['prefix'])
        native=pr(k,seq,trace=True,fork=[s,y['key']])
        assert native['end']==y['hp']
        i=y['side'];word=r['actions'][i];names=[]
        for j in range(s,s+len(word)):
            tr=native['trail'][j];act=tr['m'][tr['a']]
            names.append([act,tr['b']['hand'][int(act.split(': ')[1].split(',')[0])]['kind']if act.startswith('PlayCard')else None])
        col=dict(side=i,key=y['key'],actions=names,terminal=y['hp'],native=sig(native),word=word)
        at=lookup(native,s,1,'C');goal=lookup(native,s,2,'D')
        if at:
            c=at[0]['b'];col.update(c=sig(c),hp=c['hp'],powers=c['powers'])
            col['prediction']={a:board(m,c,deck)for a,m in models.items()}
            if goal:
                d=goal[0]['b']
                power=dict(d['powers']).get('Strength',0)
                col.update(stock=power,truth=int(power>0),step=goal[2])
        notes.append(col)
    return notes
@torch.inference_mode()
def run():
    guard();models={a:loadmodel(a)for a in ('N','M')};history0=history(models['M'],CASE)
    link=trainlink();focus=[]
    with closing(Probe('pr4'))as pr:
        for job in read(W/'rosters/accept.gz'):
            k=job['root'];dest=W/f'examples/{k}.gz'
            if dest.exists():raw=read(dest)
            else:
                raw=samples(pr,job,models);save(dest,raw)
            direct=read(old.W/f'fixed/{k}.gz')
            trial=direct['old'][0][1]['columns']
            for side,word in enumerate(job['actions']):
                ix=direct['t']['words'].index(word)
                origins={sig(t[ix]['bound'])for t in trial if t[ix].get('bound')}
                y=[v for v in raw if v['side']==side and 'truth'in v]
                matched=[v for v in y if v['c']in origins]
                def errors(choices):
                    if not choices:return None
                    return [(a,np.mean([(v['truth']-v['prediction'][a]['new'][13][0])**2 for v in choices]))for a in models]
                focus.append([k,side,len(y),len(matched),errors(y),errors(matched)])
            guard(False)
    print(link,history0['base']['c'][history0['b']],history0['changed']['c'][history0['b']])
    print([x for x in focus if x[0]==CASE],sum(x[3]for x in focus))
    save(W/'results/chain.gz',dict(training=link,internal=history0,actual=focus))
@torch.inference_mode()
def exactlinks():
    model=loadmodel('M')
    for k in ('w0662Elite_0','w1911Elite_0'):
        x=history(model,k)
        b=x['b']
        first=x['leaves'][b][0]
        rows=read(W/f'examples/{k}.gz')
        obs=next(z for z in rows if z['c']==first['c']and 'truth'in z)
        assert abs(first['q']['new'][13,0]-obs['prediction']['M']['new'][13][0])<1.e-6
        print(k,first['c'],x['base']['c'][b],x['changed']['c'][b],x['base']['values'][b],x['changed']['values'][b],obs['stock'],flush=True)
        save(W/f'results/link_{k}.gz',dict(pricing=x,key=obs['key'],label=obs['stock']))
if __name__=='__main__':globals()[sys.argv[1] if len(sys.argv)>1 else 'run']()
