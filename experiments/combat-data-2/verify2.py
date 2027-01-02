"""Cold FULL in a process which owns no Plan. Cross-check three observers at every event."""
from native2 import *
from multiprocessing.util import Finalize
import gc
def setup():
    global src,ver,obs,trace
    src=boot();src.h.setup()
    ver=src.h.pv.Verify()
    obs=Pipe(F11);trace=Pipe(PR)
    for v in (ver,obs,trace):Finalize(None,v.close,exitpriority=31)
    gc.collect();gc.freeze()
    return os.getpid()
def admit(t,frame):
    b=board(t)
    assert frame['enc'][:3]==[b['enc'],b['room'],b['boss']] and frame['board']['hp']==b['entry']
    assert frame['deck']==b['public']['deck'] and frame['detail']
    assert sig([b['public'],frame['board'],b['expected']['before']])==t['opening']
    return b
def preflight(pr,t):
    b=board(t)
    x=pr(seed=b['seed'],prefix=b['prefix'],tape=[],depth=0,trace=True)
    assert x['end']is None and not x['trail']
    start=x['nodes'][0]
    assert start['m'] and sig([b['public'],start['b'],b['expected']['before']])==t['opening']
    assert start['b']['hp']==b['entry']
    return sig([start['b'],start['m'],start['masked']])
def slotter():
    known={}
    def slots(ids,b):
        if len(ids)!=len(b['enemies'])or len(set(ids))!=len(ids):return None
        return [known.setdefault(i,len(known)) for i in ids]
    return slots
def compact(t,z,proof,a,z4,facts,plan,elapsed_s):
    """No global slot, world identifier, terminal status or later draw enters a public board."""
    w=z['result']['world'];s,=w['settled'];u=proof['native'];frames=proof['frames']
    hp=u['settled'];n=len(u['tape'])
    assert hp==a['end']==z4['end']==s['hp'] and len(z4['trail'])==len(a['trail'])==n and n
    assert not z4['nodes'] and not z4['unresolved']
    binding=u['proof']['binding']
    assert binding['cs']==s['cs'] and binding['after']==s['after']
    assert all(c['n']==[0,0,0,0]and not c['paths'] for c in a['cuts'])
    assert [[c['i'],c['c']]for c in a['cuts']]==s['cs']==[[y['i'],b]for y in z4['trail']for b,_,_ in y['cuts']]
    actions=[];cuts=[];starts=[];states=[];slots=slotter();writes=[];stream=[]
    def flush(rows):
        for key,prior,after,*_ in rows:
            if key=='rep9d_hp':writes.append([prior,after])
    for i,(v,frame,(op,paid))in enumerate(zip(z4['trail'],frames[:-1],a['trail'],strict=True)):
        j=v['a'];before=frame['board'];w0=len(writes)
        assert v['i']==i and j==u['tape'][i]and v['masked']!=j
        assert v['m']==frame['detail']and v['b']==before and op==v['m'][j]
        assert op==binding['actions'][i]
        states.append([before,slots(v['ids'],before),v['m'],v['masked']])
        actions.append([j,op]);stream.append(['action',i])
        for h,(b,events,ids) in enumerate(v['cuts']):
            flush(events)
            k=len(cuts);c=a['cuts'][k];assert c['before']==len(writes)-w0
            assert b['phase']=='PlayerTurnStart'and not b['terminal']
            # Native driver returns one externally accessible menu after all internal effects.
            d=None;kind='skipped'
            if h==len(v['cuts'])-1:
                if i+1==n:kind='terminal'
                else:
                    nf=frames[i+1];public=nf['board']
                    if c['d'] is not None:
                        assert c['d']['board']==public and c['d']['menu']==nf['detail']
                    if public['turn']==b['turn']and nf['detail']:
                        d=i+1;kind='pending' if public['choice']is not None else 'play'
                    else:kind='no_choice'
            if d is None and kind in ('skipped','terminal'):assert c['d'] is None
            starts.append(len(writes))
            cuts.append(dict(i=k,step=i,event=len(stream),slot=slots(ids,b),state=b,d=d,kind=kind,
                             extra=bool(b['turn']!=b['round']),write=len(writes)))
            stream.append(['cut',k])
        flush(v['events'])
        assert writes[w0:]==paid==frames[i+1]['paid']
        assert before['hp']==(writes[w0][0] if w0<len(writes)else (frames[i+1]['board']['hp']if i+1<n else hp))
        actions[-1].append(len(writes))
    assert len(cuts)==len(s['cs'])
    ends=starts+[len(writes)]
    for k,c in enumerate(cuts):
        h=c['state']['hp'];next_hp=hp if k+1==len(cuts)else cuts[k+1]['state']['hp']
        seq=writes[ends[k]:ends[k+1]]
        loss=sum(max(0,x-y)for x,y in seq);heal=sum(max(0,y-x)for x,y in seq)
        assert loss-heal==h-next_hp
        c.update(y=h-hp,delta=h-next_hp,next=(k+1 if k+1<len(cuts)else 'T'),loss=loss,heal=heal)
    assert sum(max(0,x-y)for x,y in writes)==u['paid']
    status=w['status']
    assert (status=='Death')==(hp==0)
    meta=z['meta']
    record=dict(version=1,plan=plan,split='train',ancestor=t['donor'],entry=t['occurrence'],battle=sig([plan,t['occurrence']]),
        source=t['src'],cell=t['cell'],floor=t['floor'],enc=t['enc'],initial=t['public'],initial_before=t['before'],states=states,actions=actions,
        cuts=cuts,writes=writes,hp_T=hp,result='win' if u['won']else 'death',status=status,drink=u['drink'],discard=u['discard'],
        loss=u['paid'],heal=sum(max(0,y-x) for x,y in writes),native_count=len(a['cuts']),full=True,
        parent={key:t[key]for key in ('id','ordinal','shard','receipt','master','start','opening')},
        witnesses=dict(binding=sig(binding),lift=sig(u['proof']['trace']),boundary=sig(u['proof']['boundary']),
            frames=sig(frames),labels=sig(a),trace=sig(z4),nativeC=sig(s['cs']),issued=sig(meta),
            menu=sig([frames[0]['board'],frames[0]['detail'],z4['trail'][0]['masked']]),forecast=meta['picks'],checks=dict(facts)))
    record['proof']=sig(record)
    return record
def check_transport(z):
    """Recover exact sender floats only on a cold audit retry. No rounding for ranks."""
    import math,statistics
    def wire(x,y):
        # No structural or non-floating differences. Allow only adjacent decimal
        # parse results on the wire. Verify all *source* stage means exactly.
        if type(x)is dict:
            assert type(y)is dict and x.keys()==y.keys()
            for k in x:wire(x[k],y[k])
        elif type(x)is list:
            assert type(y)is list
            for a,b in zip(x,y,strict=True):wire(a,b)
        elif type(x)is float:
            assert type(y)is float and math.isfinite(x)and (x==y or math.nextafter(x,y)==y)
        else:assert x==y and type(x)is type(y)
    sent=z['outbound']
    log=[a for a in z['result']['world']['search_log']if 'result7'in a['f6']]
    original=sig([[a['step'],a['f6']['result7']]for a in log])
    for (step,r),a in zip(sent,log,strict=True):
        assert step==a['step']
        wire(r,a['f6']['result7'])
        for stage in r['steps']:
            for v,col in zip(stage['values'],stage['evidence'],strict=True):
                assert v==(None if any('error'in m for m in col)else statistics.fmean(m['score']for m in col))
        a['f6']['result7']=r
    return [original,sig(sent)]
def verify(t,payload,plan,cfg,menu):
    begin=time.perf_counter()
    z=orjson.loads(payload);assert z['mode']=='Plan' and z['cfg']==cfg and not z['offline']
    b=z['b'];q=src.h.pv.hdr(b)
    frame,=ver.probe(**q,init=True)
    assert b==admit(t,frame)
    entry=dict(prefix=b,frame=frame)
    proof=src.truth7.cold(ver,entry,b,z)
    transport=check_transport(z)if 'outbound'in z else None
    facts=src.truth7.validate_native(z,proof)
    tape=proof['native']['tape']
    a=obs(**q,tape=tape,solve=False)
    z4=trace(**q,tape=tape,depth=0,trace=True)
    rec=compact(t,z,proof,a,z4,facts,plan,0)
    if transport:
        rec['witnesses']['binary64']=transport
        del rec['proof'];rec['proof']=sig(rec)
    assert rec['witnesses']['menu']==menu
    return orjson.dumps(rec),z['meta'],z['dt'],time.perf_counter()-begin


def offline(*args):
    try:return verify(*args)
    except Exception:
        import traceback
        return None,traceback.format_exc(),0.,0.
