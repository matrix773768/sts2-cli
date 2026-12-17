"""Independent source roles. Ordinary origins only; fixed prefixes, deterministic windows."""
from lab13b import *
from rp_pool12 import origins,identity,old_domains,poolmap,FIX,SOURCE
from rp_recover12 import index,recover
from rp_native12 import KEYS
import check12
from collections import Counter
def partition():
    prior,enc=old_domains()
    for f in (NINE,TEN,ELEVEN):
        cfg=read(f/'results/config.json')
        assert cfg['historical']['hash']==sig(prior) and cfg['historical']['enc_hash']==sig(enc)
        prior+=cfg['canon']
    archive=read(OLD12/'design/partition.json')
    assert sig(prior)==archive['digest'] and sig(enc)==archive['encoder_hash']
    past=prior+enc+archive['canon']
    assert all(identity(v['seed'])==v for v in archive['canon'])
    order={}
    for j,(role,n) in enumerate([('pilot',96),('trial',4),('train',2100),('held',160),('transfer',24)]):
        start=1853000000+100000*j
        order[role]=sorted(range(start,start+n),key=lambda s:sig(['13b',HEAD,role,s]))
    fresh=list(map(identity,sum(order.values(),[])))
    for k in ('seed','master','low32','canon'):
        vals={v[k] for v in fresh}
        assert len(vals)==len(fresh) and not vals&{v[k] for v in past},k
    return dict(order=order,canon=fresh,head=HEAD,policy=sha(POLICY),contract=sha(CONTRACT),identity=FIX,
        history=sig(past),old=len(prior),reserved12=len(archive['canon']),enc=len(enc),ranges=archive['ranges'],
        absolute='act=1+i%2; slot=(i//2)%2; first legal in assigned window; no substitutions')
def setup():
    cfg=partition()
    if not PLAN.exists():put5(PLAN,cfg)
    assert cfg==read(PLAN) and check12.ROOT==OLD12
    if KEYS.exists():return
    phases=['PN','PO','K1','K3','dev','A','B','TA','TB']
    assert check12.registered(phases)==38936
    old=fast(OLD12/'design/prior.json.gz')
    eng=set(old['keys']);act=set(old['actors'])
    for g in phases:
        x=fast(OLD12/'design'/f'{g}-questions.json.gz')
        eng.update(t['key'] for t in x['keys']);act.update(t['actor'] for t in x['keys'])
    act.update(t['seed'] for t in read(OLD12/'design/partition.json')['canon'])
    put5(KEYS,dict(keys=sorted(eng),actors=sorted(act),registered=phases))
    print('prior',len(eng),len(act),'worlds',len(cfg['canon']),flush=True)
def make(group,count,n):
    if not (SOURCE/group/'manifest.json.gz').exists():
        origins(group,n,read(PLAN)['order'][group][:count],CUTOFF)
    assert len(fast(SOURCE/group/'manifest.json.gz')['items'])==count
    if group in ('pilot','train'):
        index(group,n)
        recover(group,n)
if __name__=='__main__':
    gate(2200000000)
    if sys.argv[1]=='pilot':
        setup()
        for g in ('pilot','trial'):make(g,len(read(PLAN)['order'][g]),12)
    else:
        rules=read(RULE)
        for g in sys.argv[1:]:
            if rules['count'][g]:make(g,rules['count'][g],12)
