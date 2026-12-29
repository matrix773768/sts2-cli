"""Identical public roots. No information from a future tape is used by planning."""
from driver2 import *
CFG={'b':(0,4),'value':(5,4),'reach':(6,4),'both':(7,4),'bounds':(4,4),'k8':(7,8),'k16':(7,16),'mfull':(16,4)}
def once_at(host,r,q,wire,**kw):
    if r['arm']=='M':return host.replay(wire,r['idx'])
    a=host.wide(q,once=True,step_d=r['idx'],**kw)
    assert 's'in a,a.get('gap')
    return a
def compare(r,a):
    u=get('base/'+r['id']+'.gz')['result']
    if r['arm']=='M':
        b=u['math']['quotes'][r['idx']]
        for name in ('j','path','word','quote','fee','nodes','work'):
            assert orjson.loads(orjson.dumps(a[name]))==b[name],(r['key'],name,a[name],b[name])
        for name in ('F','L','M','U12','R12'):assert orjson.loads(orjson.dumps(a['report'].get(name)))==b['report'].get(name),(r['key'],name)
    else:
        b=u['rows'][r['at']]
        assert a['a']==b['a']
        for name in ('menu','j','nodes','fuel','risk','columns','atoms','swaps'):
            assert b['s'][name]==a['s'][name],(r['key'],name,str(b['s'][name])[:80],str(a['s'][name])[:80])
def single(group,tag,cfg,num,flags,width,arms='MH',detail=0,prices=0,**kwargs):
    track=OUT/'runtime'/f'{time.time_ns()}.jsonl'
    track.parent.mkdir(exist_ok=True)
    seed=track.with_suffix('.stream')
    if prices:kwargs.update(D2_SEED_FILE=str(seed))
    offset=0;n=0
    with setting(D2=flags,D2_K=width,D2_OUT=str(track),D2_TRACE=detail,D2_PRICE=prices,**kwargs),closing(Client(tag))as host:
        for r,q,wire in roots(group):
            if r['arm']not in arms:continue
            n+=1
            if num and n>num:break
            file='trial/'+cfg+'/'+r['key']+'.gz'
            if (OUT/file).exists():continue
            if prices:
                # Domain-separated Monte Carlo stream, assigned by registration order only.
                pos=2*panel(group).index({k:r[k]for k in panel(group)[0]})+int(r['stage']=='mid')
                j=(4096 if group=='confirm'else 0)+pos
                seed.write_text(str(0x3caa000000000000+(j<<32)),'ascii')
            a=once_at(host,r,q,wire,fuel=580*int(kwargs.get('H_BUDGET',100)))
            with track.open('rb')as fp:
                fp.seek(offset);line=fp.readline();assert not fp.read();offset=fp.tell()
            z=orjson.loads(line)
            ix=a['j']if r['arm']=='M'else a['s']['j']
            assert ix==z['post']
            if flags in (0,256) and width==4:compare(r,a)
            save(file,orjson.dumps(dict(key=r['key'],variant=cfg,tag=tag,flags=flags,k=width,params=kwargs,trace=z,
                 ns=a['ns'],ans=a if 's'in a else dict(j=ix,path=a['path'],report=a['report']))))
            if n<3 or n%10==0:info(cfg,r['key'],z['idx'],r['idx'],z['pre'],ix,z['work'][1],round(a['ns']/1e6,2))
def record(r,c):
    return get('trial/'+c+'/'+r['key']+'.gz')
def trial(group,cfg,tag='probe',num='0'):
    guard(True);verify_sources()
    for c in cfg.split(','):
        single(group,tag,c,int(num),*CFG[c],arms='MH'if c=='b'else'M'if c=='mfull'else'H')
if __name__=='__main__':trial(*sys.argv[1:])
