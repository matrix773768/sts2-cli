"""Isolated same seed fixtures. Scripted continuations, no contribution to real coverage."""
from tests6 import *
def inputs():
    data=read(Z/'lead.gz')['arms']
    for v in data:
        if v['source']!='potion':continue
        for k in ('skip','self','tangle','double','full','late'):
            if k=='self' and v['name']not in ('TearAsunder','Spite','Stomp','AshenStrike','Thrash'):continue
            inp=copy.deepcopy(v['inp']);ctrl=inp['control'];name=v['name']
            if k=='self':ctrl['add']=[['Breakthrough',0]]*7
            if k=='double':
                if name=='Rampage' or name=='Thrash':continue
                ctrl['add']=[[name,0]]*5
            if k=='tangle':ctrl['enc']='VINE_SHAMBLER_NORMAL'
            if k=='full':
                ctrl['potions']=['SwiftPotion','AttackPotion'];ctrl['relics']=['BagOfPreparation']
            yield inp,k,v
def probe(u,p,inp,k,v):
    f,=p(**inp);g=Game6(f);s=g.init;tape=[];events=[]
    def take(a):
        nonlocal f,s
        b=f['board'];ix=compare(g,s,u,f)[a]
        tape.append(ix)
        nf,=p(actions=[ix]);y,c,w,d=edge(g,s,a,u,b['hp'],nf)
        if y:compare(g,y,u,nf)
        events.append([sha(raw(f)),a,ix,w,d,sha(raw(nf))])
        f,s=nf,y
    def card(name):
        menu=compare(g,s,u,f)
        return [a for a,i in menu.items()if i in playcard(f,name)]
    if k=='full':
        take(82);assert len(f['board']['hand'])==10
    if k=='self':
        hits=card('Breakthrough')
        if not hits:return None
        take(hits[0])
    if k=='late':take(0)
    if k=='tangle':
        for j in range(4):
            if dict(f['board']['powers']).get('Tangled'):break
            take(0)
        assert dict(f['board']['powers']).get('Tangled')
    take(82)
    opts=offered(f['board']);assert opts[v['pick']]==ids([v['name']])[0]
    take(101 if k=='skip'else 98+v['pick'])
    if k=='full':
        assert f['board']['discard'][-1]['kind']==v['name']
        take(0)
    if k!='skip'and s:
        acts=card(v['name'])
        if acts:
            act=next((i for i in acts if i>=88),acts[0]);take(act)
            if s and f['board']['choice']:take(next(iter(compare(g,s,u,f))))
    return dict(k=k,name=v['name'],inp=inp,tape=tape,events=events)
def run(tag):
    parent6();p=Probe('g3');ok=[];errors=[]
    try:
        with worker(tag)as u:
            for inp,k,v in inputs():
                if k=='tangle'and any(z['k']==k and not z['tape']for z in errors):continue
                try:
                    row=probe(u,p,inp,k,v)
                    if row:ok.append(row)
                except Exception:
                    tb=sys.exc_info()[2];attrs={}
                    while tb:
                        if tb.tb_frame.f_code.co_name in ('probe','take'):attrs.update(tb.tb_frame.f_locals)
                        tb=tb.tb_next
                    err=dict(k=k,name=v['name'],inp=inp,tape=attrs.get('tape'),f=attrs.get('f'),nf=attrs.get('nf'),error=traceback.format_exc()[-1700:])
                    errors.append(err)
                    if sum(o['k']==k for o in errors)<=1:print(k,v['name'],err['error'][-660:])
                    if u.p.poll()is not None:break
    finally:p.close()
    print('done',Counter(v['k']for v in ok),'fail',Counter(v['k']for v in errors))
    save('stress/'+tag+'.gz',dict(ok=ok,errors=errors))
if __name__=='__main__':run(sys.argv[1])
