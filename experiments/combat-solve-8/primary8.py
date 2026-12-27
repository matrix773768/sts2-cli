"""Post-freeze audit of prices at the existing 256 primary openings.
Never selects rows by outcome. No mutation of timed records or candidate."""
import traceback
from timed8 import locked as selection8
from policy8 import evaluate as exact8
from policyread8 import review as witness8
from floor8 import below as lower8
from roll8 import *
from inter8 import subject
from fractions import Fraction as F
from collections import Counter
def drawcases():
    bind8()
    tag,a,rows,ordered=selection8('transfer')
    actuals=read(Z/'study/valid-transfer.gz')['items']
    requested={r['rank']:i for i,r in enumerate(ordered)if i}
    pool={}
    with worker8(tag)as u:
        for r,f in frames():
            if r['rank']not in requested:continue
            i=requested[r['rank']];v=actuals[i-1]
            assert v['key']==key(r)==rows[i]['key'] and v['j']==i
            x=dict(rank=v['rank'],key=v['key'],room=v['room'],old=v['old'],donor=v['donor'],j=i)
            if not v['done']:x.update(status='unverified')
            else:
                z=read(Z/f'paired/transfer/{i}.gz')['results'][a];g=Game8(restored(r,f));s=g.init
                q,_=quote(g,s,u,a,0)
                assert q['path']==z['quotes'][0]['path']and z['hashes'][0]==r['public']
                x.update(state=list(map(str,s)),code=g.code,path=q['path'],status='finite'if s[124]else'eligible')
            pool[i]=x
    out=[pool[i]for i in range(1,257)]
    save('stops/primary.gz',dict(tag=tag,arm=a,rows=out))
    print('primary',Counter(x['status']for x in out),timestamp(),flush=True)
def files(k,j):return Z/f'policytrial/primary{k}/{j}.gz'
def location(k,j):return Z/f'proof/primary{k}/{j}.gz'
def scan(mode,k,seconds):
    preflight()
    k=int(k);reader=mode=='review';assert mode in ('review','price') and k in (1,2)
    source=read(Z/'stops/primary.gz');tag=source['tag'];a=source['arm']
    assert a==read(Z/'freeze.json')['arm']
    cap,soft=(360,.6)if k==1 else (2400,3.)
    current=Counter();start=NS();until=start+int(seconds)*10**9
    with worker8(tag)as u:
        for v in source['rows']:
            i=v['j'];dest=location(k,i)if reader else files(k,i)
            if dest.exists()or v['status']!='eligible':continue
            if k==2 and (not files(1,i).exists()or read(files(1,i))['status']not in ('work','seconds')):continue
            if reader and not files(k,i).exists():continue
            if NS()>until:break
            x=dict(tag=tag,arm=a,key=v['key'],j=i,level=k)
            try:
                if reader:
                    doc=read(files(k,i))
                    assert all(doc[n]==x[n]for n in x)
                    if doc['status']!='complete':continue
                    at=NS()
                    p=witness8(u,doc,v)
                    review_ns=NS()-at
                    log=[];lo=F();g,s=subject(v)
                    for cfg in ((0,16000,420),(1,16000,420),(2,16000,420),(3,54000,600),(4,120000,1200)):
                        if lo==p or (cfg[0]>2 and p-lo<=2):break
                        z=lower8(u,g,s,cfg);log.append(z)
                        lo=max(lo,F(z['low'],z['unit']))
                        assert 0<=lo<=p
                    x.update(receipt=hashfile(files(k,i)),review_ns=review_ns,steps=log,price=str(p),lower=str(lo),
                             width=str(p-lo),status='equal'if lo==p else'within'if p-lo<=2 else'wide')
                else:x.update(exact8(u,v,a,cap,soft),cap=cap,soft=soft)
            except Exception:
                x.update(status='error',error=traceback.format_exc()[-1200:])
                print('unverified',i,x['error'][-140:],flush=True)
                if u.p.poll()is not None:u.__init__(tag)
            save(dest,x);current[x['status']]+=1
            if sum(current.values())%32==0:print(mode,k,i,current,round((NS()-start)/1e9,2),timestamp(),flush=True)
    print(mode,k,current,round((NS()-start)/1e9,2),timestamp(),flush=True)
def summary():
    preflight()
    src=read(Z/'stops/primary.gz')
    output=[]
    for v in src['rows']:
        j=v['j']
        r={t:v[t]for t in ('j','rank','room','donor','old')}
        label=v['status']
        r.update(first='',retry='',calls=0,price='',lower='',gap_max='',worst='',turns='',status=label if label!='eligible'else'untested',price_s=0,verify_s=0,bounds_s=0)
        for k in (1,2):
            p=files(k,j);q=location(k,j)
            if not p.is_file():continue
            z=read(p)
            assert z['j']==j and z['key']==v['key'] and z['arm']==src['arm']
            assert label=='eligible'and (k==1 or r['first']in ('work','seconds'))
            status=z['status']
            r['first'if k==1 else'retry']=status;r['calls']+=z.get('calls',0);r['price_s']+=z.get('elapsed',0.)
            r['status']=status
            if status=='complete':
                if not q.exists():r['status']='unread';continue
                check=read(q);r['status']=check['status']
                if r['status']=='error':continue
                assert check['receipt']==hashfile(p)and check['price']==z['price']and check['key']==v['key']
                e=F(z['price']);lo=max([F()]+[F(t['low'],t['unit'])for t in check['steps']])
                assert lo==F(check['lower']) and 0<=lo<=e and str(e-lo)==check['width']
                assert r['status']==('equal'if e==lo else'within'if e-lo<=2 else'wide')
                r.update(price=str(e),lower=str(lo),gap_max=str(e-lo),worst=z['worst'],turns=z['horizon'],verify_s=check['review_ns']*1e-9,
                         bounds_s=sum(t['elapsed'] for t in check['steps'])*1e-9)
        output.append(r)
    assert len(output)==256
    for name,subset in [('all',output),('Normal',[r for r in output if r['room']=='Normal']),('Weak',[r for r in output if r['room']=='Weak']),
                        ('new',[r for r in output if not r['old']]),('old',[r for r in output if r['old']])]:
        print(name,len(subset),Counter(t['status']for t in subset))
    print([sum(t[k] for t in output)for k in ('calls','price_s','verify_s','bounds_s')])
    csv8(D/'OPENINGS.csv',output)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='cases':drawcases()
    elif cmd=='table':summary()
    else:scan(*sys.argv[1:])
