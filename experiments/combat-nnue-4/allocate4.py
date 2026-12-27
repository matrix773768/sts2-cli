"""Matched production CPU. Scheduling never reads pilot outcomes from the transfer panel."""
from collect4 import *
def masks(m,price,mid):
    # Prices include the fee. Keep four nonterminal alternatives where possible.
    ids=[k for k,f in enumerate(m['f']) if f[0]>=0]
    order=sorted(ids,key=lambda j:price[j][0])
    assert m['g']==min(price,key=lambda j:price[j][0])
    if len(order)<=4:return sum(1<<j for j in order)
    first=list(dict.fromkeys(([0] if 0 in ids else [])+order[:2]))
    others=[k for k in order if k not in first]
    first+=others[:3-len(first)]
    first+=[min((k for k in order if k not in first),key=lambda k:number('probe4',mid,k))]
    return sum(1<<j for j in first)
def scout():
    ms,_,(fit,_),_=data()
    ts=stamp()
    vals=results('prices')
    risk=[];bits={}
    for mid in fit:
        m=ms[mid];p=vals[mid]
        mask=masks(m,p,mid)
        if mask.bit_count()<2:continue
        top=sorted(v[0] for v in p.values())
        # Focus on live decisions with plausible alternative, model versus mu,
        # high predicted payment. No previous vote or outcome enters this list.
        gap=(top[1]-top[0])/1000
        score=(1 if m['g']!=0 else 0)+1.7/(1+gap)+min(top[0]/8000,1.5)
        risk.append((score,mid))
        bits[mid]=mask
    queue=[mid for _,mid in sorted(risk,key=lambda q:(-q[0],number('risk4',q[1])))]
    rnd=list(bits)
    priority=[];seen=set()
    # Interleave a uniform fifth. Deduplicate without reusing any selection labels.
    it=iter(queue);ex=iter(rnd)
    for j in range(len(bits)):
        gen=ex if j%5==4 else it
        x=next(v for v in gen if v not in seen)
        priority.append(x);seen.add(x)
    save('scout.gz',dict(order=priority,random=rnd,bits=bits))
    tm=duration(ts,stamp())
    save('scout.json',tm)
    print('scout',len(bits),tm)
def requests(arm):
    ms,_,(fit,_),_=data()
    cfg=trials['base']
    if arm[0]=='B':
        n=int(arm[1:])
        return [(j,0,n) for j in fit],cfg,0
    if arm=='Only':
        return [(j,0,4) for j in fit],trials['A'],0
    assert arm in ('Rand','Focus')
    s=get('scout.gz')
    return [(j,s['bits'][str(j)],4) for j in s['random' if arm=='Rand' else 'order']],trials['A'],1
def read_arm(arm):return get('budget/'+arm+'.json')
def labels(arm):
    return [k for k in read_arm(arm)['parts']]
def values(arm):
    out={}
    for part in labels(arm):
        v=results(part)
        assert out.keys().isdisjoint(v)
        out.update(v)
    return out
def produce(arm):
    opt,cf,pair=requests(arm)
    shared=0.
    target=None
    if arm not in ['B8','B4']:
        target=read_arm('B8')['cpu']
        if arm in ('Rand','Focus'):
            # B4 already returns prices. Additionally charge the separately measured scout.
            shared=read_arm('B4')['cpu']+costs('prices')['cpu']+get('scout.json')['cpu']/1e9
    cold=shared
    pos=0
    parts=[]
    rates={'B16':45,'B32':81,'B64':141,'Only':110,'Rand':80,'Focus':100}
    rate=rates.get(arm,1)/1000
    while pos<len(opt):
        if target:
            rem=target-cold
            if rem<target*.018:break
            batch=max(48,int(min(target*.32,rem*.92)/rate))
        else:batch=len(opt)
        req=opt[pos:pos+batch]
        label=arm+'-'+str(len(parts))
        collect(label,req,cf,'outer4' if arm.startswith('B') else 'improve4',pair=pair)
        part=costs(label);parts.append(label)
        pos+=len(req);cold+=part['cpu']
        rate=(cold-shared)/pos
    msg=dict(arm=arm,menus=pos,parts=parts,cpu=cold,shared=shared,target=target,ratio=cold/target if target else 1,
             wall=sum(costs(v)['wall'] for v in parts),n=opt[0][2],cfg=cf,pair=pair)
    save('budget/'+arm+'.json',msg)
    print('allocation',msg,flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]:
        if a=='scout':scout()
        else:produce(a)
